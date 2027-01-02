#!/usr/bin/env python3
"""observe_layer.py: the shared observation layer behind observe_ups.sh and session_flight_recorder.sh.

Library + tiny CLI, never a hook of its own. One switch per SESSION (a skill name is optional):
  - every note is stored byte for byte in <dir>/observe/<id>.note, with one index line in
    <dir>/observe-index.jsonl carrying the tag {desk, skill, step, kind, builder_version};
  - code checks the tag before anything is written (kind is one of KINDS);
  - a note tagged tool_fault also gets one line in the builder's tool-fault queue:
    <queue>/<builder>.jsonl, <queue> = $LIFEHACK_TOOL_FAULT_QUEUE, default <notes>/state/tool-fault-queue;
  - notes are DATA: text that looks pasted is marked, and nothing here ever executes it.

CLI:
  observe_layer.py retag <observe-index.jsonl> <note-id> <kind> [--builder <name>]
  observe_layer.py behind <session-id> <transcript-path> <cwd> <tool-calls> <files-written>
"""
import json
import os
import re
import secrets
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PLUG = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
KINDS = ("desk_fault", "tool_fault", "cannot_tell")
TAG_KEYS = ("desk", "skill", "step", "kind", "builder_version")
UNKNOWN = "unknown"
UNSTAMPED = "unstamped"
DEFAULT_BUILDER = "skill-builder"          # [machine guess] the stamp names a version, not a builder
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
IN_DESKS = re.compile(r"/desks/([A-Za-z0-9][A-Za-z0-9._-]*)(?:/|$)")
QUEUE_SETTING = "LIFEHACK_TOOL_FAULT_QUEUE"   # the queue folder: absolute, or relative to the notes folder
QUEUE_DEFAULT = os.path.join("state", "tool-fault-queue")
FLAG_FIELDS = ("skill", "skill_file", "notes_dir", "offset", "transcript", "armed_at", "cwd",
               "session", "owner_pid", "owner_start", "also")


class BadTag(ValueError):
    pass


def _out(cmd, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env)
        return r.stdout.strip()
    except Exception:
        return ""


def _root(script):
    return (_out([sys.executable, os.path.join(PLUG, "shared", script), "--quiet"]).splitlines() or [""])[0]


def brain():
    b = _root("brain_root.py")
    return b if b and os.path.isdir(b) else ""


# ---------------------------------------------------------------- the switch
def flag_dir():
    return os.path.join(os.path.expanduser("~"), ".claude", "run", "observe")


def flag_path(sid):
    return os.path.join(flag_dir(), "observe-sess-%s.flag" % sid)


def read_flag(sid):
    """The live switch for this session as a dict, or {} (absent or past its TTL)."""
    try:
        with open(flag_path(sid), encoding="utf-8") as f:
            d = dict(l.split("=", 1) for l in f.read().split("\n") if "=" in l)
        ttl = int(os.environ.get("OBSERVE_TTL_HOURS", "8")) * 3600
        if time.time() - int(d.get("armed_at") or 0) >= ttl:
            return {}
        return d
    except Exception:
        return {}


def write_flag(sid, fields):
    """Written through the shared switch library (lib/flag.sh), never a second writer format."""
    args = ["%s=%s" % (k, str(fields.get(k, "")).replace("\n", " ")) for k in FLAG_FIELDS]
    env = dict(os.environ, CLAUDE_CODE_SESSION_ID=sid)
    subprocess.run(["bash", "-c", '. "$1" && shift && flag_init observe observe && flag_write "$@"',
                    "x", os.path.join(HERE, "flag.sh")] + args, env=env, timeout=20, check=True)


def _ps(pid, col):
    return _out(["ps", "-o", col + "=", "-p", str(pid)])


def owner():
    """(pid, start time) of the harness process that owns this window: the nearest ancestor that is
    not a shell or python. It survives /clear, which changes the session id. ("", "") if unknown."""
    pid = os.environ.get("LIFEHACK_OBSERVE_OWNER", "")
    if not pid:
        p = os.getppid()
        for _ in range(8):
            if p <= 1:
                break
            base = os.path.basename(_ps(p, "comm")).lstrip("-").lower()
            if base and base not in ("bash", "sh", "zsh", "dash", "env", "timeout") and not base.startswith("python"):
                pid = str(p)
                break
            try:
                p = int(_ps(p, "ppid"))
            except ValueError:
                break
    return (pid, _ps(pid, "lstart")) if pid else ("", "")


def rearm(sid, cwd):
    """After /clear the session id changes but the window's process does not: move this window's
    switch to the new id. Returns the carried fields, or None. [machine guess: same process + same
    folder means the same window]"""
    if read_flag(sid):
        return None
    try:
        names = os.listdir(flag_dir())
    except OSError:
        return None
    pid, start = owner()
    if not pid:
        return None
    best = None
    for n in names:
        m = re.match(r"observe-sess-(.+)\.flag$", n)
        if not m or m.group(1) == sid:
            continue
        d = read_flag(m.group(1))
        if d.get("owner_pid") == pid and d.get("owner_start") == start and d.get("cwd") == cwd:
            if best is None or d.get("armed_at", "") > best[1].get("armed_at", ""):
                best = (m.group(1), d)
    if not best:
        return None
    d = dict(best[1], session=sid)
    write_flag(sid, d)
    os.remove(flag_path(best[0]))
    return d


def arm(sid, skill, skill_file, notes_dir, cwd):
    pid, start = owner()
    write_flag(sid, {"skill": skill, "skill_file": skill_file, "notes_dir": notes_dir,
                     "armed_at": int(time.time()), "cwd": cwd, "session": sid,
                     "owner_pid": pid, "owner_start": start})


# ---------------------------------------------------------------- where things are
def find_skill_file(skill, cwd):
    """Places observe_flag.sh does not look: desk skills, project skills, drafted folders."""
    if not NAME.match(skill or ""):
        return ""
    pcr = _root("personal_code_root.py")
    cands = []
    if cwd and os.path.isabs(cwd):
        cands.append(os.path.join(cwd, ".claude", "skills", skill))
    if pcr:
        cands.append(os.path.join(pcr, ".claude", "skills", skill))
        desks = os.path.join(pcr, "desks")
        names = sorted(os.listdir(desks)) if os.path.isdir(desks) else []
        for sub in (("skills",), (".claude", "skills"), ("drafts",)):   # drafts last: the live copy wins
            cands += [os.path.join(desks, d, *sub, skill) for d in names]
    for c in cands:
        f = os.path.join(c, "SKILL.md")
        if os.path.isfile(f):
            return f
    return ""


def desk_for(skill, skill_file, cwd, root):
    """The skill's own folder, then its name's first part (if that desk exists), then the window's folder."""
    m = IN_DESKS.search(skill_file or "")
    if m:
        return m.group(1)
    head = (skill or "").split("-")[0]
    if head and root and os.path.isdir(os.path.join(root, "desks", head)):
        return head
    m = IN_DESKS.search(cwd or "")
    return m.group(1) if m else UNKNOWN


def notes_dir_for(root, desk, skill):
    """A desk's notes live in its records folder; with no desk, the older per-skill build folder."""
    if desk != UNKNOWN and os.path.isdir(os.path.join(root, "desks", desk)):
        return os.path.join(root, "desks", desk, "records", "observation", skill or "_session")
    return os.path.join(root, "drafts", "builds", skill or "_session")


def live_run(sid, cwd):
    """(skill, step) of the step runner's run for this window, read-only; ("", "") if none."""
    try:
        sys.path.insert(0, os.path.join(PLUG, "system", "parts"))
        import stage_runner
        found = stage_runner.find_run(cwd) if cwd and os.path.isdir(cwd) else None
        if not found:
            env = dict(os.environ, CLAUDE_CODE_SESSION_ID=sid)
            wd = _out(["bash", os.path.join(PLUG, "system", "tools", "run_pointer.sh"), "get"], env=env)
            found = stage_runner.find_run(wd) if wd and os.path.isdir(wd) else None
        if not found:
            return "", ""
        s = stage_runner.derive(stage_runner.load_record(found[1]))
        if s.get("abandoned"):
            return "", ""
        return s.get("skill") or "", ("complete" if s.get("complete") else s.get("cur") or "")
    except Exception:
        return "", ""


def builder_version(skill_file):
    try:
        with open(os.path.join(os.path.dirname(skill_file), ".stamp.json"), encoding="utf-8") as f:
            v = json.load(f)["builder_version"]
        return v if isinstance(v, str) and v else UNSTAMPED
    except Exception:
        return UNSTAMPED


def context(sid, flag, cwd):
    """(tag with kind not yet judged, notes folder) for something seen now."""
    root = brain()
    armed, sf = flag.get("skill", ""), flag.get("skill_file", "")
    rskill, step = live_run(sid, cwd)
    if armed and rskill != armed:
        step = ""               # a run of some other skill says nothing about the watched one
    skill = armed or rskill
    if skill and not sf:
        sf = find_skill_file(skill, cwd)
    desk = desk_for(skill, sf, cwd, root)
    nd = flag.get("notes_dir", "")
    if not armed and root:      # a session-wide switch files each note where its skill lives
        nd = notes_dir_for(root, desk, skill)
    tag = {"desk": desk, "skill": skill or UNKNOWN, "step": step or UNKNOWN, "kind": "cannot_tell",
           "builder_version": builder_version(sf) if sf else UNSTAMPED}
    return tag, nd


# ---------------------------------------------------------------- notes, tags, queue
def check_tag(tag):
    if not isinstance(tag, dict) or sorted(tag) != sorted(TAG_KEYS):
        raise BadTag("a tag has exactly these keys: %s" % ", ".join(TAG_KEYS))
    if tag["kind"] not in KINDS:
        raise BadTag("kind %r is not one of %s" % (tag["kind"], ", ".join(KINDS)))
    for k in TAG_KEYS:
        if not isinstance(tag[k], str) or not tag[k]:
            raise BadTag("tag key %s is empty" % k)
    return tag


def pasted_marks(words):
    """Why a note may hold outside text. A label only [machine guess]: EVERY note is data."""
    why = []
    if re.search(r"^[ \t]*>", words, re.M):
        why.append("quoted lines")
    if "```" in words:
        why.append("code block")
    if re.search(r"https?://", words):
        why.append("link")
    if re.search(r"</?[A-Za-z][A-Za-z0-9_-]*[ >/]|\[harness-injected|ignore (all |the )?(previous|above) instructions", words, re.I):
        why.append("markup or instruction-like text")
    if len([l for l in words.split("\n") if l.strip()]) >= 4:
        why.append("four or more lines")
    return why


def _append(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _queue(root, builder, entry):
    if not NAME.match(builder):
        raise BadTag("builder name %r is not a plain name" % builder)
    d = os.path.expanduser(os.environ.get(QUEUE_SETTING) or QUEUE_DEFAULT)
    if root or os.path.isabs(d):
        _append(os.path.join(root, d, builder + ".jsonl"), entry)


def file_note(nd, words, tag):
    """Store the words byte for byte and index them. The tag is checked BEFORE any write."""
    check_tag(tag)
    nid = "%s-%s" % (time.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(3))
    os.makedirs(os.path.join(nd, "observe"), exist_ok=True)
    path = os.path.join(nd, "observe", nid + ".note")
    with open(path, "xb") as f:
        f.write(words.encode("utf-8", "surrogatepass"))
    marks = pasted_marks(words)
    _append(os.path.join(nd, "observe-index.jsonl"),
            {"event": "note", "id": nid, "ts": _now(), "tag": tag, "pasted_suspect": marks})
    if tag["kind"] == "tool_fault":
        _queue(brain(), DEFAULT_BUILDER, {"ts": _now(), "note_id": nid, "note_file": path, "tag": tag})
    return nid, marks


def retag(index, nid, kind, builder=DEFAULT_BUILDER, by="model"):
    """Append a new tag for a filed note; the words are never touched."""
    with open(index, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f if l.strip()]
    mine = [r for r in rows if r.get("id") == nid]
    if not mine:
        raise BadTag("no note %s in %s" % (nid, index))
    old = mine[-1]["tag"]
    tag = check_tag(dict(old, kind=kind))
    if not NAME.match(builder):
        raise BadTag("builder name %r is not a plain name" % builder)
    was = mine[-1].get("builder", DEFAULT_BUILDER)
    _append(index, {"event": "retag", "id": nid, "ts": _now(), "tag": tag, "by": by, "builder": builder})
    note = os.path.join(os.path.dirname(index), "observe", nid + ".note")
    queued = old["kind"] == "tool_fault"
    moved = kind != "tool_fault" or was != builder
    if queued and moved:
        _queue(brain(), was, {"ts": _now(), "note_id": nid, "withdrawn": True})
    if kind == "tool_fault" and (not queued or moved):
        _queue(brain(), builder, {"ts": _now(), "note_id": nid, "note_file": note, "tag": tag})
    return tag


def also_dirs(flag):
    return [d for d in flag.get("also", "").split("|") if d]


def remember_dir(sid, flag, nd):
    """A session-wide switch writes to several folders; wrap has to name them all."""
    if flag and nd != flag.get("notes_dir") and nd not in also_dirs(flag):
        write_flag(sid, dict(flag, also="|".join(also_dirs(flag) + [nd])))


def behind(sid, transcript, cwd, tool_calls, files_written):
    """Behind-the-scenes line at the end of a turn, only while the switch is on."""
    flag = read_flag(sid)
    if not flag:
        return False
    tag, nd = context(sid, flag, cwd)
    if not nd:
        return False
    _append(os.path.join(nd, "observe-behind.jsonl"),
            {"ts": _now(), "session": sid, "transcript": transcript, "desk": tag["desk"],
             "skill": tag["skill"], "step": tag["step"], "builder_version": tag["builder_version"],
             "tool_calls": int(tool_calls or 0), "files_written": int(files_written or 0)})
    remember_dir(sid, flag, nd)
    return True


def main(argv):
    if argv[:1] == ["retag"] and len(argv) >= 4:
        builder = argv[5] if len(argv) == 6 and argv[4] == "--builder" else DEFAULT_BUILDER
        try:
            tag = retag(argv[1], argv[2], argv[3], builder)
        except (BadTag, OSError, ValueError, KeyError) as e:
            sys.stderr.write("NOT TAGGED: %s\n" % e)
            return 2
        print("TAGGED %s %s" % (argv[2], json.dumps(tag, sort_keys=True)))
        return 0
    if argv[:1] == ["behind"] and len(argv) == 6:
        behind(*argv[1:])
        return 0
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
