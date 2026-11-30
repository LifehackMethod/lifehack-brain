#!/usr/bin/env python3
"""sb_spec.py -- the skill builder's spec helpers in code (round 2d: the records applier, reporter and receipt check are gone).
Imported by sb_start.py (the per-turn bars, the turns log, and the bar check: does a bar in the window's LAST reply match what code
gave? -- decision-trees step 8, 2026-11-29: it ran at Stop in end_of_turn_checks.sh before, now it runs at the person's NEXT prompt and
reports a mismatch on that same turn, so only a run's very last reply goes unchecked); `python3 sb_spec.py stop <sid>` (payload on stdin)
still runs the same compare by hand; `checked <run folder>` is run by the one checker (next-check) as its last command. No AI in this file.

WHY (2d): the spec is now written by ONE writer helper per answered round that edits draft-spec.md directly (its brief:
prompts/subagents/spec-writer.md); code no longer parses records, keeps evidence files, reports "spec changed" or checks receipts.
What stays is what code must do and an AI must not: draw the bars (scripts/page_bar.py, scripts/completion.py), keep the person's
words, and keep a copy to compare against.
  log_turn():     append the person's words, verbatim, to <run folder>/turns.md and write the window's last reply to
                  last-reply.md, so the writer and the checker see what he said and what he was answering (sb_start.per_turn).
  mark_checked(): copy draft-spec.md to draft-spec.checked.md, the baseline the next check compares against (the checker's
                  last command).

State (under ~/.claude/run/observe/, per session; never in the plugin or the person's notes):
  spec-sess-<sid>.flag     wd=<run folder>   present = a skill-builder run is live in this session
  spec-given-<sid>.json    the bar lines handed to the model this turn (the next prompt's bar check compares the reply with them)
  spec-checked-<sid>.txt   the prompt id the bar check last ran for (the hook is registered twice; one check per prompt)
  spec-mismatch-<sid>.txt  one-shot note for the next turn's line
In the run folder: draft-spec.md (written by the writer helper, and by the compiler at step 6), turns.md, last-reply.md,
draft-spec.checked.md, and waves/ (helper briefs and outputs).
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
import time

SKILL = "skill-builder"
FORM_REL = os.path.join("system", "templates", "skill-spec-form", "skill-spec.md")
HEADER = (
    "> **Kept by the writer helper** (one per answered round, round 2d 2026-11-27; it edits this file directly) and compiled "
    "clean at step 6; the main window never writes this file. A line the person has not confirmed ends with a label (machine guess until he confirms); "
    "a confirmed line is never deleted without his words, and a replaced line is kept beneath marked (superseded <date>). The "
    "working section at the top is for drafting only and is deleted when the spec is made official.\n\n"
)
PAGE_RE = re.compile(r"·\s*(?:page \d+ of \d+|all \d+ pages done)")
FIG_RE = re.compile(r"[▰▱]{10} \d+% ·")


# ------------------------------------------------------------------ paths and small helpers


def od():
    return os.path.join(os.path.expanduser("~"), ".claude", "run", "observe")


def _p(kind, sid, ext=""):
    return os.path.join(od(), "spec-%s-%s%s" % (kind, sid, ext))


def flag_path(sid):
    return os.path.join(od(), "spec-sess-%s.flag" % sid)


def _read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return default


def _write_atomic(path, text):
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _json(path):
    try:
        return json.loads(_read(path) or "null")
    except ValueError:
        return None


def _log(what, e):
    """A failure is never silent: one tagged line on stderr and in ~/.claude/run/observe/spec-errors.log."""
    msg = "sb_spec.py: %s failed: %s: %s" % (what, type(e).__name__, " ".join(str(e).split())[:200])
    print(msg, file=sys.stderr)
    try:
        os.makedirs(od(), exist_ok=True)
        with open(os.path.join(od(), "spec-errors.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass  # allow-silence: the log itself is unwritable and the line is already on stderr; nothing further to say
    return msg


def _rm(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def _plug(hooks):
    return os.path.realpath(os.path.join(hooks, "..", ".."))


def _skill_scripts(plug):
    for rel in (".claude/skills/skill-builder/scripts", "skills/skill-builder/scripts"):
        p = os.path.join(plug, rel)
        if os.path.isdir(p):
            return p
    return ""


def _load(plug, name):
    d = _skill_scripts(plug)
    if not d:
        raise ImportError("the skill builder's scripts folder was not found")
    spec = importlib.util.spec_from_file_location("sbs_" + name, os.path.join(d, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def claim(kind, sid, pid):
    """True for the FIRST caller per (kind, session, prompt). A window that loads the plugin AND has the repo's own settings
    registers a hook twice, and both copies run on one prompt; the second must not start a second run or print a second line."""
    if not pid or not sid:
        return True
    try:
        os.makedirs(od(), exist_ok=True)
        mine = "spec-lock-%s-%s-%s" % (kind, sid, re.sub(r"[^A-Za-z0-9_-]", "_", pid))
        for f in os.listdir(od()):   # one lock per kind and session: the previous prompt's lock goes, this prompt's stays
            if f.startswith("spec-lock-%s-%s-" % (kind, sid)) and f != mine:
                _rm(os.path.join(od(), f))
        fd = os.open(os.path.join(od(), mine), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return True
    except FileExistsError:
        return False
    except OSError as e:
        _log("claim lock", e)
        return True


def flag_wd(sid):
    for line in _read(flag_path(sid)).splitlines():
        if line.startswith("wd="):
            return line[3:].strip()
    return ""


def ensure_spec(plug, wd):
    """Create <wd>/draft-spec.md from the skill-spec when missing (the first-fill shell). True when the file exists."""
    path = os.path.join(wd, "draft-spec.md")
    if os.path.isfile(path):
        return True
    form = _read(os.path.join(plug, FORM_REL))
    if not form:
        return False
    try:
        _write_atomic(path, HEADER + form)
        return True
    except OSError:
        return False


def activate(plug, wd, sid):
    """A skill-builder run is live in this session: make the draft spec and set the flag. Never raises."""
    try:
        if not sid:
            return
        os.makedirs(od(), exist_ok=True)
        ensure_spec(plug, wd)
        _write_atomic(flag_path(sid), "wd=%s\nat=%d\n" % (wd, int(time.time())))
    except Exception as e:
        _log("activate (draft spec / flag)", e)


def deactivate(sid):
    for kind, ext in (("sess", ".flag"), ("given", ".json"), ("mismatch", ".txt"), ("checked", ".txt")):
        _rm(_p(kind, sid, ext))


def run_active(hooks, wd, sid):
    try:
        import sb_start
        rc, st = sb_start._status(hooks, wd, sid)
        return bool(rc == 0 and st and st.get("skill") == SKILL and not st.get("complete") and not st.get("abandoned"))
    except Exception as e:
        _log("run status check", e)
        return False


def bar_lines(plug, wd):
    """The lines the model must print exactly: each page-bar section in pages.json, then the completion figure."""
    out = []
    try:
        pb = _load(plug, "page_bar")
        data = _json(os.path.join(wd, "pages.json")) or {}
        for name, sec in (data.get("sections") or {}).items():
            try:
                out.append("PAGE BAR (from code, section %s; print it only on screens of that section): %s" % (name, pb.render(sec)))
            except Exception as e:
                _log("page bar section %s" % name, e)
                out.append("PAGE BAR (from code, section %s): unavailable (%s); show no bar" % (name, type(e).__name__))
    except Exception as e:
        _log("page bars", e)
        out.append("PAGE BAR (from code): unavailable (%s); show no page bar" % type(e).__name__)
    try:
        fig = _load(plug, "completion").figure_line(_read(os.path.join(wd, "draft-spec.md")))
        out.append("FIGURE (from code): %s" % fig if fig else "FIGURE (from code): none this turn (no figure line, keep the heading)")
    except Exception as e:
        _log("completion figure", e)
        out.append("FIGURE (from code): unavailable (%s); show no figure line" % type(e).__name__)
    return out


def _bar_values(lines):
    vals = []
    for l in lines:
        m = re.match(r"^(?:PAGE BAR|FIGURE) \(from code[^)]*\):\s*(.+)$", l)
        if m and not m.group(1).startswith("none this turn"):
            vals.append(m.group(1).strip())
    return vals


def turn_lines(hooks, wd, sid, tp="", pid=""):
    """Lines appended to the per-turn RUN line (sb_start.per_turn): the bars and, once, a bar mismatch. With the transcript path,
    the window's last reply is checked against the bars handed out last turn BEFORE this turn's bars replace them."""
    out = []
    try:
        if tp:
            _check_last_reply(hooks, wd, sid, tp, pid)
        bl = bar_lines(_plug(hooks), wd)
        out += bl
        try:
            _write_atomic(_p("given", sid, ".json"), json.dumps(_bar_values(bl)))
        except OSError as e:
            _log("bars given file", e)
        out.append("Print these bar lines exactly as given, never typed from memory; if one is missing, show no bar.")
        mm = _read(_p("mismatch", sid, ".txt")).strip()
        if mm:
            out.append("BAR MISMATCH: %s Tell the person in one line, then print the given lines exactly." % mm)
            _rm(_p("mismatch", sid, ".txt"))
    except Exception as e:
        out.append("per-turn bars unavailable: %s" % _log("turn lines", e)[:160])
    return out


def _strip(s):
    return s.strip().strip("`_>| ").strip()


def _transcript_entries(tp):
    try:
        raw = open(tp, "rb").read()
    except OSError:
        return []
    out = []
    for line in raw.split(b"\n"):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _text_of(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _is_prompt(d):
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return False
    txt = _text_of((d.get("message") or {}).get("content")).strip()
    return bool(txt) and not txt.startswith(("[harness-injected", "<command-", "<local-command", "<system-reminder>"))


def _last_reply(tp, cap=6000):
    """The window's own words in its LAST reply (every assistant text after the transcript's final person message): the
    questions the person is now answering. The current prompt is not in the transcript yet when the prompt hook runs."""
    SR = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
    entries = _transcript_entries(tp) if tp else []
    last = max([i for i, d in enumerate(entries) if _is_prompt(d)] or [-1])
    texts = []
    for d in entries[last + 1:]:
        if d.get("type") == "assistant" and not d.get("isSidechain"):
            t = SR.sub("", _text_of((d.get("message") or {}).get("content"))).strip()
            if t:
                texts.append(t)
    body = "\n\n".join(texts)
    return body[-cap:] if len(body) > cap else body


def log_turn(wd, pid, prompt, tp):
    """Append the person's words verbatim to <wd>/turns.md (once per prompt id) and write the window's last reply to
    <wd>/last-reply.md. Called for every ordinary prompt of a live run; never raises."""
    try:
        if not isinstance(prompt, str) or not prompt.strip():
            return
        path = os.path.join(wd, "turns.md")
        mark = "### turn %s" % (pid or "-")
        if pid and mark in _read(path):
            return   # the twin copy of this hook already logged this prompt
        with open(path, "a", encoding="utf-8", newline="") as f:
            f.write("%s · %s\n%s\n\n" % (mark, time.strftime("%Y-%m-%d %H:%M:%S"), prompt.rstrip()))
        _write_atomic(os.path.join(wd, "last-reply.md"), _last_reply(tp) if tp else "")
    except Exception as e:
        _log("turn log", e)


def mark_checked(wd):
    """The checker's last command: the spec as it stands becomes the baseline the next check compares against."""
    text = _read(os.path.join(wd, "draft-spec.md"))
    if not text:
        return "nothing to copy: no draft-spec.md in %s" % wd
    _write_atomic(os.path.join(wd, "draft-spec.checked.md"), text)
    return "checked copy saved: draft-spec.checked.md"


def check_reply(hooks, wd, sid, reply):
    """Does a bar in this reply match what code gave (spec-given) or gives now (bar_lines)? Writes a one-shot note for the next
    per-turn line, or clears it. Never raises."""
    try:
        plug = _plug(hooks)
        accepted = [_strip(a) for a in (_json(_p("given", sid, ".json")) or [])]
        accepted += [_strip(a) for a in _bar_values(bar_lines(plug, wd))]
        bad = []
        for line in (reply or "").splitlines():
            s = _strip(line)
            is_page = bool(PAGE_RE.search(s) and re.search(r"[✅▶⬜]", s))
            if is_page or FIG_RE.search(s):
                if not any(s == a or s.endswith(a) for a in accepted if a):
                    bad.append((is_page, s))
        if bad:
            is_page, s = bad[0]
            want = [a for a in accepted if a and (bool(PAGE_RE.search(a)) == is_page)]
            _write_atomic(_p("mismatch", sid, ".txt"), "the last reply showed '%s' but code gave %s." % (
                s[:140], ("'%s'" % want[0][:140]) if want else "no such bar this turn"))
        else:
            _rm(_p("mismatch", sid, ".txt"))
    except Exception as e:
        _log("bar check", e)


def _check_last_reply(hooks, wd, sid, tp, pid=""):
    """Prompt-time bar check: the last reply comes from the transcript (as log_turn reads it). One check per prompt id, because
    the prompt hook is registered twice and the second copy would compare against the bars the first one just handed out."""
    try:
        if pid and _read(_p("checked", sid, ".txt")).strip() == pid:
            return
        if pid:
            _write_atomic(_p("checked", sid, ".txt"), pid)
        check_reply(hooks, wd, sid, _last_reply(tp))
    except Exception as e:
        _log("bar check (last reply)", e)


def stop_check(hooks, sid, payload_text):
    """By-hand form of the bar check (`sb_spec.py stop <sid>`, Stop payload on stdin): the reply is the payload's last message."""
    try:
        wd = flag_wd(sid)
        if not wd:
            return
        check_reply(hooks, wd, sid, json.loads(payload_text).get("last_assistant_message") or "")
    except Exception as e:
        _log("stop check (bars)", e)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    hooks = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        if cmd == "stop" and len(argv) > 2:
            stop_check(hooks, argv[2], sys.stdin.read())
        elif cmd == "flag-wd" and len(argv) > 2:
            print(flag_wd(argv[2]))
        elif cmd == "active" and len(argv) > 2:   # active <sid>: exit 0 when a live run is flagged for this session (else clear the flag)
            wd = flag_wd(argv[2])
            if wd and os.path.isdir(wd) and run_active(hooks, wd, argv[2]):
                return 0
            deactivate(argv[2])
            return 1
        elif cmd == "checked" and len(argv) > 2:   # checked <run folder>: the checker's last command
            print(mark_checked(argv[2]))
        else:
            print("usage: sb_spec.py stop <sid> | flag-wd <sid> | active <sid> | checked <run folder>", file=sys.stderr)
            return 2
    except Exception as e:
        print("sb_spec.py: %s: %s" % (type(e).__name__, str(e)[:200]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
