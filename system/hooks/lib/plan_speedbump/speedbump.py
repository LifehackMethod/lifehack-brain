#!/usr/bin/env python3
"""Decide whether a tool call adds a phase heading to any plan in <notes>/plans; if so inject a reminder.
Also speaks, without blocking, when a plan write adds a stop for the person that shows no approval of theirs.
Blocks the third phase-adding write since the last real result (DATA FIRST; one open DATA RUN is free).
Blocks on a new phase after a DATA line with no real result unless its heading says DATA RUN. A counted stall
(stall_check.py) never blocks: it adds one short note, once per stall, at the write that records the second "none".
The method's front page goes on any plan write by a reader (session, or sub-agent) that has not had the current text.
It is never sent cut: when it does not fit whole it is held, and goes on a later write of the plan.
Any error lets the write through.
A new LAB / LABORATORY / ROUND heading or a new end-of-round line brings the method's front page or its one-line check
only: it never refuses, and asks for no kinds.
A new phase, lab or round heading, DATA line or hand-off heading also echoes the plan's frame and STATE block, or asks for
them (once per plan per day). A write that changes or removes one of the person's quoted lines in the frame is noted.
At a round close (a DONE LINES CLOSED line), an adoption line or a hand-off it also asks the window to spawn a reader and a
separate verifier (reader/); a plain DATA line does not.
A new phase or round heading, or a rewritten current question in the STATE block, in a plan that has a frame asks for ONE
frame-check reader (frame_check.py): its brief is
written by code from the fixed text in reader/FRAME-CHECK.md plus the plan's frame and STATE block, never by the window.
The ask is made once; a reading not logged on a "FRAME CHECK DONE" line by the next phase write is named once there.
A logged verdict gets the one line that follows it. A new phase also gets one line naming what the plan lacks of the
phase card (the frame with its precedence line, real thing and mode, what checks each thing, the launch contract, findings page, done
line; frame_check.ITEMS) when a method document is named. The gated goal-inference rule goes out with the method page.
Beside the whole page the ask (in its short form), then the rule, go only if each fits whole, and the phase-card line
only in the room everything else leaves; the rest waits for a later write of the plan.
All of it is text only."""
import collections
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))
POINTER = os.path.join("config", "method-sop.md")   # in the notes folder; optional


def notes_root():
    """The person's notes folder, asked of shared/brain_root.py; None if not set or not readable."""
    sys.path.insert(0, os.path.join(PLUGIN, "shared"))
    import brain_root
    source, path = brain_root.resolve_brain_root()
    return path if source and source != "permission-denied" else None


def method_sop(notes):
    """The method document the person named: the first line of <notes>/config/method-sop.md that is not blank
    or a # comment, relative to the notes folder or absolute. None when they named none."""
    try:
        with open(os.path.join(notes, POINTER), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    return os.path.join(notes, os.path.expanduser(line))
    except OSError:
        pass
    return None


N = PLANS = None   # set by main(): no notes folder, nothing to watch

TEXT = ("SPEED BUMP ({plan}): New phase: data first \u2014 produce a real result before adding checks; checks scale to the stakes.\n"
        "End each phase with `DATA (Phase N): <result file> | none` and `DONE LINES CLOSED (Phase N): <ids> | none`.")

# said when two phase-end records in a row closed no done line; it never blocks
STALL_NOTE = ("Two rounds have closed nothing. Before the next round, write in the plan how many runs of the starting version "
              "pass each done line that is still open, counted from files. If the starting version does not pass its own test, "
              "the job is finding a first working version, not improving one.")

# the data rule: the phase-end line naming the real result file, and the heading words that answer "none"
# also bold, numbered, "Round" and "DATA (...) :" lines; group 2 is "Phase 3" or "Round 2"
DATA_LINE = re.compile(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|__)?(DATA \(((?:Phase|Round) [^)\n]+)\)"
                       r"(?:\*\*|__)?[ \t]*:(?:\*\*|__)?[ \t]*(\S[^\n]*?))[ \t]*$")
DATA_RUN = re.compile(r"\bDATA RUN\b", re.I)
LABEL = re.compile(r"^ {0,3}#{1,3}[ \t]+[*_\[]*phase[ \t]+((?:[a-z]\d+(?-i:[a-z])?|\d+[a-z]?)(?:\.\d+)*)\b", re.I)

# a markdown heading line, #..###, containing PHASE or Phase
HEADING = re.compile(r"^ {0,3}#{1,3}[ \t]+.*(?:PHASE|Phase).*$", re.M)

# Bash: the same heading anywhere in the command text (a literal backslash-n ends it)
IN_COMMAND = re.compile(r"(?:(?<![#\w{])|(?<=\\n))#{1,3}[ \t]+(?:(?!\\n)[^\n])*?(?:PHASE|Phase)")
# a whole file name ending .plan.md (not x.plan.md.bak-...), with the folder written just before it, if any
NAME = r"(?:([^/\s\"'=;&|<>()]*)/)?(?<![\w.\-])([\w\-][\w.\-]*\.plan\.md)(?![\w.\-])"


def headings(text):
    return collections.Counter(h.strip() for h in HEADING.findall(text or ""))


def is_plan_name(name):
    n = name.lower()
    return n.endswith(".plan.md") and ".bak" not in n and ".plan.archive" not in n


def in_plans(folder):
    if os.path.realpath(folder) == os.path.realpath(PLANS):
        return True
    try:
        return os.path.samefile(folder, PLANS)
    except OSError:
        return False


def target_of(path, cwd):
    """The real path of the plan this file_path names, or None."""
    if not path:
        return None
    p = os.path.expanduser(path)
    if not os.path.isabs(p):
        p = os.path.join(cwd or os.getcwd(), p)
    p = os.path.realpath(p)
    return p if is_plan_name(os.path.basename(p)) and in_plans(os.path.dirname(p)) else None


def current(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except FileNotFoundError:
        return ""


def proposed(tool, ti, before):
    """The plan's text after this file tool call, as far as it can be worked out."""
    if tool == "Write":
        return ti.get("content") or ""
    after = before
    for e in (ti.get("edits") if tool == "MultiEdit" else [ti]) or []:
        old = e.get("old_string") or ""
        if old and old in after:
            after = after.replace(old, e.get("new_string") or "", -1 if e.get("replace_all") else 1)
    return after


def file_tool_adds_phase(tool, ti, path):
    before = current(path)
    if tool == "Write":
        return bool(headings(ti.get("content")) - headings(before))
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    after = before
    for e in edits or []:
        old, new = e.get("old_string") or "", e.get("new_string") or ""
        if old and old in after:
            after = after.replace(old, new) if e.get("replace_all") else after.replace(old, new, 1)
        elif headings(new) - headings(old) - headings(before):
            return True
    return bool(headings(after) - headings(before))


def named_plans(cmd, cwd):
    """Plan names in a command that point at <notes>/plans. A folder other than plans/ rules a mention out."""
    found = []
    for folder, name in re.findall(NAME, cmd):
        here = bool(cwd) and in_plans(cwd)
        exists = os.path.isfile(os.path.join(PLANS, name))
        if folder == "plans":
            ok = True
        elif folder in ("", ".") or folder.startswith("$"):
            ok = here or exists
        else:
            ok = False
        if ok and is_plan_name(name) and name not in found:
            found.append(name)
    return found


# a heredoc poured into a stall brief: its body is the brief, not a plan write
BRIEF_HEREDOC = re.compile(r"(\bcat[ \t]*>[ \t]*[\"']?[^\n\"';&|<>]*\.STALL-[\w\-]+\.md[\"']?[ \t]*<<-?[ \t]*([\"']?)(\w+)\2[ \t]*\n)"
                           r".*?^[ \t]*\3[ \t]*$", re.M | re.S)


def bash_writes_phase(cmd, cwd):
    """The name of the plan the command writes a phase into, or None."""
    cmd = BRIEF_HEREDOC.sub(r"\1\3", cmd)
    if not IN_COMMAND.search(cmd):
        return None
    for name in named_plans(cmd, cwd):
        if writes_to(cmd, name):
            return name
    return None


def writes_to(cmd, name):
    # the name, or a shell variable that was assigned a path ending in it
    one = r"(?<![\w.\-])" + re.escape(name) + r"(?![\w.\-])"
    ref = one
    names = re.findall(r"\b([A-Za-z_]\w*)=[\"']?[^\n;&|]*?" + one, cmd)
    if names:
        ref = r"(?:%s|\$\{?(?:%s)\b\}?)" % (one, "|".join(map(re.escape, names)))
    writes = (
        r">>?\|?[ \t]*[\"']?[^|;&<>\n\"']*" + ref,                       # redirect onto it
        r"\btee\b[^;&|\n]*" + ref,
        r"\b(?:cp|mv)\b[^;&|\n]*" + ref + r"[\"']?[ \t]*(?=$|[;&|\n)<]|\d?>)",  # it is the destination
    )
    if any(re.search(w, cmd) for w in writes):
        return True
    if re.search(r"\b(?:sed|perl)\b[^\n;&|]*[ \t](?:-[A-Za-z]*i|--in-place)", cmd):
        return True
    # python counts only when the plan itself is what it writes to, never when it only names the plan
    return bool(re.search(r"\bpython[\d.]*\b", cmd)) and py_writes(cmd, name)


# a Python name, not the same letters inside a path or a string ("brief" in '/tmp/brief.txt')
BOUND = r"(?<![\w.$/\-'\"])%s(?![\w\-/]|\.\w*[\"'])"


def py_writes(cmd, name):
    """True when Python code in this command writes to the plan `name`: the plan, or a name bound to it (a variable
    assigned its path, sys.argv or os.environ when the command passes the plan in), is the target of an open() for
    writing, of .write_text / .write_bytes / .open('w'), the destination of a shutil copy or move or os.replace/rename,
    or the file of an in-place fileinput. A command that only cites the plan's path (a brief, a print, a read) does not
    write it (2027-01-01: helpers that merely named a plan were logged as writing it)."""
    one = r"(?<![\w.\-])" + re.escape(name) + r"(?![\w.\-])"
    refs = [one, r"\bsys\.argv\b", r"\bos\.environ\b", r"\bos\.getenv\("]
    bound = set()
    for _ in range(4):   # a name bound to a name bound to the plan
        ref = "(?:%s)" % "|".join(refs + [BOUND % re.escape(v) for v in sorted(bound)])
        more = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)[ \t]*=(?!=)[^\n;]*?" + ref, cmd)) - bound
        if not more:
            break
        bound |= more
    ref = "(?:%s)" % "|".join(refs + [BOUND % re.escape(v) for v in sorted(bound)])
    mode = r"[ \t]*(?:mode[ \t]*=[ \t]*)?[rbuf]{0,2}[\"'](?:[wax]|r\+)"
    shapes = (
        r"\bopen\((?:(?!\bopen\()[^\n]){0,240}?" + ref + r"(?:(?!\bopen\()[^\n,]){0,240}?(?:\)[^\n,]{0,40})?," + mode,
        r"\bopen\((?:(?!\bopen\()[^\n]){0,240}?" + ref + r"[^\n()]*?\bmode[ \t]*=[ \t]*[rbuf]{0,2}[\"'](?:[wax]|r\+)",
        ref + r"[\"'\])\s]*\.(?:write_text|write_bytes)\(",
        ref + r"[\"'\])\s]*\.open\(" + mode,
        # the destination: after the call's first comma and before its closing parenthesis (one level of nesting)
        r"\b(?:shutil\.(?:copy\w*|move)|os\.(?:replace|rename))\((?:[^\n()]|\([^\n()]*\))*?,(?:[^\n()]|\([^\n()]*\))*?" + ref,
    )
    if any(re.search(s, cmd) for s in shapes):
        return True
    return bool(re.search(r"\bfileinput\b", cmd) and re.search(r"\binplace[ \t]*=[ \t]*(?:True|1)\b", cmd)
                and re.search(ref, cmd))


def data_lines(text):
    """[(line, phase, value)] for every filled DATA line outside ``` fences, in file order."""
    found, fence = [], False
    for line in (text or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else DATA_LINE.match(line)
        if m and "<" not in m.group(3):
            found.append((m.group(1), m.group(2).strip(), m.group(3).rstrip("*")))
    return found


def result_paths(value):
    """Where the file a DATA value names could be."""
    quoted = re.search(r"`([^`]+)`", value) or re.search(r"\]\(<?([^)>]+)>?\)", value)
    v = (quoted.group(1) if quoted else value).strip().strip("\"'")
    # the whole value first (paths hold spaces and brackets), then without a trailing note
    tries = [v, re.split(r"[ \t]+(?:\(|\u2014|\u2013|--|#)", v)[0].strip().rstrip(".,;")]
    return [os.path.join(N, os.path.expanduser(t)) for t in tries if t]


def result_file(value):
    """(True if the DATA value names an existing file, where it was looked for)."""
    full = result_paths(value)
    return any(os.path.isfile(f) for f in full), (full[-1] if full else N)


def real_results(text, plan):
    """{(phase, file)} for the DATA lines that record a real result: a file that is there, holds something, sits in
    the notes folder (the plan's project is inside it) and is not a plan file (this plan or another)."""
    home, own = os.path.realpath(N) + os.sep, os.path.realpath(plan)
    found = set()
    for _, phase, value in data_lines(text):
        for f in map(os.path.realpath, result_paths(value)):
            if f.startswith(home) and f != own and not is_plan_name(os.path.basename(f)) and os.path.isfile(f) and os.path.getsize(f):
                found.add((phase.lower(), f))
    return found


def command_headings(cmd):
    """The phase headings written out in a Bash command, each cut at its line end."""
    cmd = BRIEF_HEREDOC.sub(r"\1\3", cmd)
    return [re.split(r"\n|\\n", cmd[m.start():])[0].strip() for m in IN_COMMAND.finditer(cmd)]


def new_phases(before, after, cmd):
    """Headings this write adds for a phase the plan has no heading for yet, in order."""
    if cmd is not None:
        added = command_headings(cmd)
    else:
        extra = headings(after) - headings(before)
        added = [h.strip() for h in HEADING.findall(after or "") if h.strip() in extra]
    known = {m.group(1).lower() for h in headings(before) for m in [LABEL.match(h)] if m}
    return [h for h in added if not (LABEL.match(h) and LABEL.match(h).group(1).lower() in known)]


def data_check(plan, before, after, cmd):
    """("deny", reason), ("warn", text) or None for the data rule."""
    added = new_phases(before, after, cmd)
    if not added:
        return None
    lines = data_lines(after) or data_lines(before)
    if not lines:
        return "warn", (" NO DATA LINE in this plan yet: at the end of each phase write, on its own line, "
                        "`DATA (Phase N): <path to the real result file> | none`.")
    line, phase, value = lines[-1]
    if DATA_RUN.search(added[0]):
        return None
    if re.match(r"[`*_\"']*none\b", value, re.I):
        why = "says none"
    else:
        exists, where = result_file(value)
        if exists:
            return None
        why = "names a file that does not exist (looked for %s)" % where
    return "deny", (
        "DATA STOP: the last DATA line of %s %s: %s  The new phase is not written yet. Way forward, either one: "
        "(1) make this phase a data run: repeat this write with DATA RUN in the new phase's heading (for example "
        "`## Phase N: DATA RUN, <what it produces>`); or (2) if a real result file exists, FIRST, as its own edit, change that "
        "line to `DATA (%s): <path to the file, full or relative to %s>`, then repeat this write. "
        "Editing a DATA line is never blocked." % (plan, why, line, phase, N))


DATA_FIRST = ("DATA FIRST: this is the third test design since the last real result in this plan, so nothing was written. "
              "Run the smallest real thing first. %s Then design. A roadmap counts once only when written in a single edit.")
RESULT_LINE = "end it with `DATA (Phase %s): <result file>` (an existing, non-empty file in the notes folder)."
NEXT_STEP = ("A DATA RUN may be added alone: in one edit that adds only this phase, write a heading of the form "
             "`## Phase <x>: DATA RUN, <what it produces>`, run it, and " + RESULT_LINE % "<x>")
OPEN_STEP = "Phase %s is already an open DATA RUN: do not add another. Run it and " + RESULT_LINE
# a string a Bash command only looks for, never writes
LITERAL_ARG = r'''("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')'''
LOOKED_FOR = re.compile(LITERAL_ARG + r"(?=[ \t]+(?:not[ \t]+)?in\b)")
COMPARED = re.compile(r"(\bre\.\w+\([ \t]*r?|[=!]=[ \t]*|\.(?:count|find|rfind|index|startswith|endswith|split)\([ \t]*r?)" + LITERAL_ARG)
OPENED_TO_WRITE = re.compile(r"\bopen\([ \t]*([^,\n]+?),[ \t]*(?:mode=)?[\"'][wax]")


def writes_elsewhere(cmd, cwd):
    """True when every file a command opens to write is spelled out and is no plan, and no shell line pours into one."""
    targets = OPENED_TO_WRITE.findall(cmd)
    return (bool(targets) and all(re.fullmatch(r"[\"'][^\"']*(?<!\.plan\.md)[\"']", t) for t in targets)
            and not re.search(r"write_text|shutil\.|os\.(?:replace|rename)", cmd) and not bash_added(cmd, cwd, True)[0])


def phase_sections(text):
    """[(label, the words under the heading)] for every phase heading, fences left out of the headings."""
    import kinds
    lines = text.split("\n")
    heads = [(i, m.group(1).lower()) for i, line in enumerate(kinds.unfenced(text).split("\n"))
             if HEADING.match(line) for m in [kinds.LEAD.match(line)] if m]
    ends = [i for i, _ in heads[1:]] + [len(lines)]
    return [(label, " ".join(lines[i + 1:end]).split()) for (i, label), end in zip(heads, ends)]


def renamed(before, after):
    """{old label: new label} for headings relabelled in place: same position, same words under them, the old label
    gone and the new one not there before. A phase rewritten under a new label is a new design, not a rename."""
    old, new = phase_sections(before), phase_sections(after)
    held, kept = {l for l, _ in old}, {l for l, _ in new}
    return {a: b for (a, body), (b, now) in zip(old, new) if a not in kept and b not in held and body == now}


def phase_heads(text):
    """[(label, says DATA RUN)] for the phase headings of this text, fences left out."""
    import kinds
    return [(m.group(1).lower(), bool(DATA_RUN.search(line))) for line in kinds.unfenced(text).split("\n")
            if HEADING.match(line) for m in [kinds.LEAD.match(line)] if m]


def design_count(tool, ti, path, cwd):
    """(refusal or None, record) for DATA FIRST. Counted at write time, per plan, in a small file beside the seen
    file: one for each write that adds phases, however many it lays out; back to 0 at a write that adds a DATA line
    naming a real result (real_results). A write adding only DATA RUN phases is free while no earlier one lacks its DATA line.
    No state, or state that cannot be read, is 0, so a plan's history never counts. record() saves the new count;
    it is called only when the write is not refused."""
    nothing = None, lambda: None
    if tool == "Bash":
        cmd = ti.get("command") or ""
        if writes_elsewhere(cmd, cwd):
            return nothing
        ti = {"command": COMPARED.sub(r"\1''", LOOKED_FOR.sub("''", cmd))}
    write = anchor_write(tool, ti, path, cwd)
    if not write:
        return nothing
    plan, _, lines, after = write
    before = current(plan)
    recorded = (real_results(after, plan) | real_results("\n".join(lines), plan)) - real_results(before, plan)
    held = {label for label, _ in phase_heads(before)}
    # Bash: only what the command puts in counts (its added lines and the edit as read), never what it mentions
    written = "\n".join(lines) + "\n" + after if tool == "Bash" else after
    moved = renamed(before, after)
    new = list(dict((label, run) for label, run in phase_heads(written)
                    if label not in held and label not in moved.values()).items())
    if not recorded and not new and not moved:
        return nothing
    store = os.path.join(os.path.dirname(os.environ.get("KINDS_SEEN")
                                         or os.path.expanduser("~/.cache/plan-speedbump/kinds-seen.json")), "data-first.json")
    key = os.path.realpath(plan)

    def load():
        try:
            with open(store, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    try:
        count, runs = int(load()[key]["designs"]), [str(r) for r in load()[key]["runs"]]
    except (KeyError, TypeError, ValueError):
        count, runs = 0, []
    runs = [moved.get(r, r) for r in runs]

    def record(value):
        def save():
            try:
                data = load()
                data[key] = value
                os.makedirs(os.path.dirname(store), exist_ok=True)
                with open(store + ".new", "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                os.replace(store + ".new", store)
            except OSError as e:
                log("datafirst", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
        return save

    if recorded:
        return None, record({"designs": 0, "runs": []})
    closed = {m.group(1).lower() for _, phase, _ in data_lines(after) or data_lines(before)
              for m in [re.match(r"Phase ([\w.\-]*\w)", phase)] if m}
    open_runs = [r for r in runs if r not in closed]
    added_runs = [label for label, run in new if run]
    design = len(added_runs) < len(new) or len(added_runs) > (0 if open_runs else 1)
    if design and count + 1 >= 3:
        step = OPEN_STEP % ((open_runs[0].upper(),) * 2) if open_runs else NEXT_STEP
        return DATA_FIRST % step, lambda: None
    return None, record({"designs": count + design, "runs": runs + added_runs})


def stall_response(plan, path, after, cmd=None, refusal=None):
    """The hook's answer for a phase write into this plan: the reminder, or a data refusal."""
    out = {"hookEventName": "PreToolUse", "additionalContext": TEXT.replace("{plan}", plan)}
    try:
        import stall_check
        found = stall_check.records(current(path))
        if after is not None:
            found.update(stall_check.records(after))
        status, last = stall_check.verdict(found)
        if status == "UNKNOWN":
            out["additionalContext"] += (' STALL COUNT: fewer than two phase-end records in this plan. At the end of each phase write, '
                                         'on its own line in the ledger: "' + stall_check.FORMAT + '" (lessons do not count).')
    except Exception as e:
        log("stall", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    if refusal:
        return {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": refusal}
    try:
        data = data_check(plan, current(path), after, cmd)
        if data and data[0] == "deny":
            return {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": data[1]}
        if data:
            out["additionalContext"] += data[1]
    except Exception as e:
        log("data", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return out


def stall_note(write, when, call_id):
    """STALL_NOTE when this write starts a stall (the last two records did not both say none, and now do); else ''."""
    try:
        if not write or "close" not in when or (call_id and not first_flag("stall-%s" % call_id)):
            return ""
        path, after, _, _ = write
        import stall_check
        verdict = lambda text: stall_check.verdict(stall_check.records(text))[0]
        return STALL_NOTE if verdict(after) == "STALLED" and verdict(current(path)) != "STALLED" else ""
    except Exception as e:
        log("stall", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return ""


# the stop list: item 7 of the method's front page, read live; this copy only when it cannot be read
STOP_LIST = ("Stops for the person exist only for: (1) a clash with the frame; (2) anything hard to undo or leaving the "
             "computer (a push, a delete, a send): prepare it, do not take it, and keep other work going; (3) a stall: two "
             "rounds in a row in which no done line closes; (4) a check-in Enver himself put in the frame or approved when "
             "the plan was locked; (5) step back: the same check fails twice in a row with a new finding; (6) the small "
             "and medium rounds both fail; also a standing order of his (such as 'pause') or a limit held by code.")


def stop_item(sop):
    """The front page's paragraph that starts "**7.", or '' if it cannot be found."""
    try:
        import kinds
        with open(sop, encoding="utf-8", errors="replace") as fh:
            lines = [l.rstrip() for l in fh.read().splitlines()]
        start = lines.index(kinds.FRONT_HEAD)
    except (OSError, TypeError, ValueError, ImportError):
        return ""
    para = []
    for line in lines[start + 1:]:
        if line == "---" or (para and not line.strip()):
            break
        if para or line.startswith("**7."):
            para.append(line)
    return "\n".join(para).strip()


def stop_list(sop):
    item = stop_item(sop)
    if not item:
        log("stoplist", "fallback", "no **7. paragraph on the front page of %s" % (sop or "(no method document named)"))
    return item or STOP_LIST


# a plan line that makes the work stop, wait or look for the person. Narrow on purpose: a false alarm costs more than a miss
SELF_STOP = re.compile(
    r"\b(?:(?:his|enver['\u2019]s|the person['\u2019]s) look\b"
    r"|for his (?:look|go|yes|answer|approval|review)\b"
    r"|wait(?:s|ing)? (?:for|on) (?:him|enver|his)\b"
    r"|hold(?:s|ing)? (?:for|until) (?:his|enver)\b"
    r"|check-?in (?:with|for) (?:enver|him|the person)\b"
    r"|(?:enver|he) (?:looks|reviews|approves) (?:after|before)\b"
    r"|his call\b)", re.I)
# "do not wait for him", in the same clause, is the opposite of a stop
NEGATED = re.compile(r"(?:\b(?:no|not|never|without)\b|n['\u2019]t\b)[^.;:,\u2014]{0,30}$", re.I)
# his approval shown on the line, his quoted words, or the line quoting this very message
SHOWN = re.compile(
    r"approved at the lock|\b(?:enver|he) approved\b|\b(?:his|enver['\u2019]s) word\b|RULING \(Enver"
    r"|\bEnver\b[,:]?\s*(?:\d{4}-\d\d-\d\d)?\s*(?:said|says|ruled|wrote)?\s*[:,]?\s*[\"\u201c]"
    r"|[\"\u201d]\s*[(\[\u2014\u2013-]+\s*Enver\b"
    r"|PLAN SPEED BUMP|this plan line adds a stop|it should not have stopped", re.I)


# a ledger or record entry, not a plan step: a line that opens with a date, or sits under a record heading
DATED = re.compile(r"^\s*(?:[-*]\s+)?\d{4}-\d\d-\d\d\b")
ANY_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*)$")
RECORD = re.compile(r"\b(?:LEDGER|STORY|LOG|RULINGS)\b", re.I)
PHASE_TITLE = re.compile(r"^[*_\[]*phase\b", re.I)   # "Phase 3: build the log reader" is a plan section


def enter(stack, line):
    """Keep `stack` as the [(level, is a record section)] of the headings the text is under after `line`."""
    m = ANY_HEADING.match(line)
    if m:
        level = len(m.group(1))
        stack[:] = [h for h in stack if h[0] < level]
        stack.append((level, bool(RECORD.search(m.group(2))) and not PHASE_TITLE.match(m.group(2))))


def open_sections(text):
    """The headings the end of `text` is under: where an append lands."""
    stack, fence = [], False
    for line in (text or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence:
            enter(stack, line)
    return stack


def self_made_stop(lines):
    """The first of these added lines that writes a stop for the person without showing his approval, or None."""
    for line in lines:
        if not SHOWN.search(line) and any(not NEGATED.search(line[:m.start()]) for m in SELF_STOP.finditer(line)):
            return line.strip()
    return None


def added_lines(before, after, under=(), records=False):
    """The lines of `after` that `before` does not hold, leaving out ``` fences and what is inside them.
    Dated lines are left out too, and lines in a record section unless `records`; `under` is the headings `after`
    starts under."""
    import kinds
    old, found, stack = collections.Counter(before.splitlines()), [], list(under)
    lines = after.splitlines()
    fenced = kinds.fenced_lines(lines) or set()   # a fence left open: every line counts
    for i, line in enumerate(lines):
        if i not in fenced:
            enter(stack, line)
        if old[line]:
            old[line] -= 1
        elif i not in fenced and not DATED.match(line) and (records or not any(record for _, record in stack)):
            found.append(line)
    return found


HEREDOC = re.compile(r"^([^\n]*?<<-?[ \t]*([\"']?)(\w+)\2[^\n]*)\n(.*?)^[ \t]*\3[ \t]*$", re.M | re.S)
PRINTED = re.compile(r"\b(?:echo|printf)\b((?:[ \t]+(?:'[^']*'|\"(?:\\.|[^\"\\])*\"|[^\s;&|<>'\"]+))+)")


def bash_added(cmd, cwd, records=False):
    """(plan name, lines) the command pours into a plan by heredoc, echo or printf. Other ways of writing are
    left alone: a sed or python command also carries the OLD text, which this write does not add.
    With `records`, record sections count, and an overwrite adds only what the plan does not already hold."""
    names = named_plans(cmd, cwd)
    if not names:
        return None, []
    assigns = "".join(a + "\n" for a in re.findall(r"\b[A-Za-z_]\w*=[\"']?[^\n;&|]*?\.plan\.md[\"']?", cmd))
    shell = HEREDOC.sub(r"\1", cmd)
    pieces = [(m.group(1), m.group(4)) for m in HEREDOC.finditer(cmd)]
    for m in PRINTED.finditer(shell):
        rest = re.split(r"[;&\n]", shell[m.end():])[0]
        quoted = [a or b for a, b in re.findall(r"'([^']*)'|\"((?:\\.|[^\"\\])*)\"", m.group(1))]
        pieces.append((m.group(0) + rest, "\n".join(quoted).replace("\\n", "\n")))
    for name in names:
        text = current(os.path.join(PLANS, name))
        end = open_sections(text)
        lines = [l for how, body in pieces if writes_to(assigns + how, name)
                 for l in added_lines(text if records and not appends(how) else "", body,
                                      end if appends(how) else (), records)]
        if lines:
            return name, lines
    return None, []


def appends(how):
    return bool(re.search(r">>|\btee\b[^;&|\n]*[ \t](?:-[A-Za-z]*a|--append)", how))


# besides a new phase, what brings the method's front page back: a lab or round heading, or a line closing a round
ROUND_HEADING = re.compile(r"^ {0,3}#{1,3}[ \t]+[^A-Za-z\n]*(?:THE[ \t]+)?(?:LAB|LABORATORY|ROUND)\b", re.I)
ROUND_END = re.compile(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|__)?(?:DATA|DONE LINES CLOSED) \((?![^\n]*:[*_]*[ \t]*<)")


# a plan edited by Python or sed -i: the new text sits in string literals, so it is read from the command text
LITERAL = re.compile(r'("""|\'\'\')(.*?)\1'                                   # triple quoted
                     r'|"((?:\\.|[^"\\\n])*)"' + r"|'((?:\\.|[^'\\\n])*)'", re.S)
SEARCHED = re.compile(r"\b(?:replace|index|rindex|find|rfind|count|split|rsplit|partition|startswith|endswith)\([ \t\n]*[rbfu]{0,2}$")
PY_WRITE = re.compile(r"open\([^\n)]*,[ \t]*(?:mode=)?[\"'](?:[wax]|r\+)|\.write_text\(|(?<!stdout)(?<!stderr)\.write\(|\.dump\(")
SED_EDIT = re.compile(r"\bsed\b[^\n;&|]*[ \t](?:-[A-Za-z]*i|--in-place)")
SED_SWAP = re.compile(r"^[^s\n]{0,40}?\bs([/|#,@])(?:\\.|(?!\1).)*\1((?:\\.|(?!\1).)*)\1")
SED_ADD = re.compile(r"^[\d$,]*(?:/(?:\\.|[^/])*/)?[ \t]*[aic]\\?[ \t\n]*")


def literals(code, depth=0):
    """The string literals of this code with \\n turned into line breaks, leaving out what is only searched for."""
    for m in LITERAL.finditer(code):
        if SEARCHED.search(code[max(0, m.start() - 40):m.start()]):
            continue
        body = next(g for g in m.groups()[1:] if g is not None)
        text = body.replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")
        yield text
        if not depth and LITERAL.search(text):   # python -c "... 'text' ..."
            yield from literals(body, 1)


def code_edit(cmd, cwd):
    """The plan a Python or sed -i edit puts a new lab or round heading or end-of-round line into, or None.
    A line the plan already holds (the old side of a replace, carried-over text) does not count."""
    sed = bool(SED_EDIT.search(cmd))
    parts = script_parts(cmd, cwd)
    if not parts:
        return None
    names, codes = parts[0], parts[1]
    texts = [t for code in codes for t in literals(code)]
    if sed:
        swapped = []
        for t in texts:
            m = SED_SWAP.match(t)
            swapped.append(m.group(2) if m else SED_ADD.sub("", t))
        texts = swapped
    path = os.path.join(PLANS, names[0])
    held = current(path)
    for text in texts:
        for line in added_lines("", text, records=True):
            if (ROUND_HEADING.match(line) or ROUND_END.match(line)) and line.strip() not in held:
                return path
    return None


def script_parts(cmd, cwd):
    """(plan names, python bodies and shell text to read strings from, is sed) for a Python or sed -i edit of a plan;
    None when the command is not one."""
    names = named_plans(cmd, cwd)
    sed = bool(SED_EDIT.search(cmd))
    bodies = [m.group(4) for m in HEREDOC.finditer(cmd) if "python" in m.group(1)]
    shell = HEREDOC.sub(r"\1", cmd)
    python = bool(re.search(r"\bpython[\d.]*\b", shell)) and bool(PY_WRITE.search("\n".join(bodies + [shell])))
    if python and not sed:   # Python that writes only elsewhere and merely names a plan edits no plan
        names = [n for n in names if py_writes(cmd, n)]
    if not names or not (python or sed):
        return None
    return names, (bodies + [shell]) if python else [shell], sed and not python


def script_strings(code, sed):
    """[(text, only searched for)] for the string literals of this code, \\n read as a line break. Literals that sit
    side by side (or joined by +) are one text, as the script would build it; a sed script gives what it puts in."""
    found, end = [], None
    for m in LITERAL.finditer(code):
        body = next(g for g in m.groups()[1:] if g is not None)
        if re.search(r"(?:^|\s)-c\s*$", code[:m.start()]):   # python -c "... 'text' ..."
            found += script_strings(body.replace('\\"', '"'), False)
            end = None
            continue
        if sed:
            swap = SED_SWAP.match(body)
            body = swap.group(2) if swap else SED_ADD.sub("", body)
        text = body.replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")
        if sed:
            text = re.sub(r"(?m)\\+$", "", text)
        searched = bool(SEARCHED.search(code[max(0, m.start() - 40):m.start()]))
        if end is not None and re.fullmatch(r"[\s+\\]*", code[end:m.start()]) and searched == found[-1][1]:
            found[-1] = (found[-1][0] + text, searched)
        else:
            found.append((text, searched))
        end = m.end()
    return found


def anchored_phase(before, anchors, sections):
    """The heading of the phase holding the first of these texts found once in the plan; "" when it is found outside
    every phase; None when none is found."""
    lines = before.split("\n")
    for anchor in anchors:
        anchor = anchor.strip()
        if len(anchor) < 4:
            continue
        whole = [i for i, l in enumerate(lines) if l.strip() == anchor]
        if len(whole) == 1:
            at = sum(len(l) + 1 for l in lines[:whole[0]])
        elif before.count(anchor) == 1:
            at = before.index(anchor)
        else:
            continue
        for heading, section in sections:
            start = before.find(section)
            if start <= at < start + len(section):
                return heading
        return ""
    return None


def script_change(before, parts, plan):
    """(written, after) for a Python or sed edit: the text it puts in, where headings and Kinds lines are looked for, and
    the plan with each Kinds line it adds to a phase already there (None when it adds none). The phase is the one
    whose heading comes before the line in the same string, else the one holding another of the script's strings,
    else the only phase still waiting for its answer."""
    import kinds
    codes, sed = parts[1], parts[2]
    strings = [s for code in codes for s in script_strings(code, sed)]
    new = [t for t, searched in strings if not searched and t.strip() and t.strip() not in before]
    sections = kinds.new_sections(before, "")
    held = {kinds.phase_key(plan, h): h for h, _ in sections}
    adds = {}
    for n, text in enumerate(new):
        heading = None   # None: no heading above; "": under one that is not a phase
        for line in kinds.unfenced(text).split("\n"):
            if kinds.ANY_HEAD.match(line):
                heading = line.strip() if kinds.HEAD.match(line) else ""
                continue
            if not kinds.DECLARED.match(line.rstrip("\r")):
                continue
            if heading:
                target = held.get(kinds.phase_key(plan, heading))   # not held: a new phase, read from `written`
            else:
                others = [l for l in text.split("\n") if not kinds.DECLARED.match(l)]
                others += [l for t, searched in strings if searched for l in t.split("\n")]
                others += [l for t, searched in strings if not searched and t != text for l in t.split("\n")]
                target = anchored_phase(before, others, sections)
                if target is None:
                    seen = kinds._seen()
                    waiting = [h for k, h in held.items() if "ask::" + k in seen and "declared::" + k not in seen]
                    target = waiting[0] if len(waiting) == 1 else None
            if target:
                adds.setdefault(target, []).append(line.strip())
    after = before
    for heading, section in sections:
        if heading in adds:
            top, _, rest = section.partition("\n")
            kept = [l for l in rest.split("\n") if not kinds.DECLARED.match(l)]
            after = after.replace(section, "\n".join([top] + adds[heading] + kept), 1)
    # a line of its own keeps each string's headings and Kinds lines from running into the next string
    return "\n# -\n".join(new), after if adds else None


def round_plan(tool, ti, path, cwd):
    """The plan this write adds a lab or round heading, or an end-of-round line, to; else None. Adds text only."""
    try:
        if tool == "Bash":
            cmd = ti.get("command") or ""
            name, lines = bash_added(cmd, cwd, records=True)
            path = os.path.join(PLANS, name) if name else None
            if not any(ROUND_HEADING.match(l) or ROUND_END.match(l) for l in lines):
                return code_edit(cmd, cwd)
        elif path:
            before = current(path)
            lines = added_lines(before, proposed(tool, ti, before), records=True)
        else:
            return None
        return path if any(ROUND_HEADING.match(l) or ROUND_END.match(l) for l in lines) else None
    except Exception as e:
        log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return None


# besides a phase or a lab or round heading, what brings the anchor: a DATA line or a hand-off heading
DATA_ADDED = re.compile(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|__)?DATA \((?![^\n]*:[*_]*[ \t]*<)")
HANDOFF_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+.*\bHAND[- ]?OFF\b", re.I)


CLOSED_ADDED = re.compile(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|__)?DONE LINES CLOSED \((?![^\n]*:[*_]*[ \t]*<)")
# a claim that a version is adopted: an "ADOPTED:" label (at the start of a line or of a sentence), or a heading that
# says ADOPTED or "is adopted". The plan's own structure only; "NOT ADOPTED" and an unfilled template are no claim
ADOPTED_LINE = re.compile(
    r"^(?: {0,3}#{1,6}[ \t]+(?:(?!\b(?:NOT|[Nn]ot)\b).)*?(?:\bADOPTED\b|\b(?:is|are) (?:now )?adopted\b)"
    r"|[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:.*?[.)](?:\*\*|__)?[ \t]+)?(?:\*\*|__)?(?:ADOPTED|Adopted)(?:\*\*|__)?"
    r"[ \t]*(?:\([^)\n]*\))?[ \t]*:(?![*_]*[ \t]*(?:<|none\b|nothing\b)))")
TESTS_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+.*\b(?:TESTS|TEST LIST)\b", re.I)


# one replace call with both strings written out. Any other pair of strings is a guess: a searched literal
# (.startswith(">")) paired with the next string in the script rewrote the predicted plan, and the anchor note then
# named a line that never changed (2027-01-01)
_QUOTED_ARG = r'''("""[\s\S]*?"""|'\'\'[\s\S]*?'\'\'|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')'''
REPLACE_CALL = re.compile(r"\.replace\([ \t\n]*[rbu]{0,2}%s[ \t\n]*,[ \t\n]*[rbu]{0,2}%s[ \t\n]*[,)]" % (_QUOTED_ARG, _QUOTED_ARG))


def unquoted(literal):
    n = 3 if literal[:3] in ('"""', "'''") else 1
    return literal[n:-n].replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")


def bash_edited(cmd, before, name, parts):
    """The plan as a Bash command leaves it, as far as it can be read: a heredoc that overwrites it, or a python
    replace with both strings written out. Otherwise unchanged."""
    after = before
    for m in HEREDOC.finditer(cmd):
        how = m.group(1)
        if "python" not in how and writes_to(how, name) and not appends(how):
            after = m.group(4) + "\n"
    for code in (parts[1] if parts and not parts[2] else []):
        for m in REPLACE_CALL.finditer(code):
            old = unquoted(m.group(1))
            if old:
                after = after.replace(old, unquoted(m.group(2)), 1)
    return after


def anchor_write(tool, ti, path, cwd):
    """(plan path, the plan to find the anchor in, lines the write adds, the plan as edited), or None when it writes
    no plan. For a Bash command the first text is the edited plan plus any added line it lacks."""
    if tool == "Bash":
        cmd = ti.get("command") or ""
        name, lines = bash_added(cmd, cwd, records=True)
        parts = None if name else script_parts(cmd, cwd)
        if parts:
            name = parts[0][0]
        if not name:
            found = named_plans(cmd, cwd)
            name = found[0] if found and writes_to(cmd, found[0]) else None
        if not name:
            return None
        path = os.path.join(PLANS, name)
        before = current(path)
        if parts:
            lines = [l for code in parts[1] for text, searched in script_strings(code, parts[2]) if not searched
                     for l in added_lines("", text, records=True) if l.strip() and l.strip() not in before]
        edited = bash_edited(cmd, before, name, parts)
        held = set(edited.split("\n"))
        return path, edited.rstrip("\n") + "\n" + "\n".join(l for l in lines if l not in held) + "\n", lines, edited
    if not path:
        return None
    before = current(path)
    after = proposed(tool, ti, before)
    return path, after, added_lines(before, after, records=True), after


def moments(tool, ti, path, cwd):
    """(what the write is, its new phase or not, the moments it marks): write is anchor_write's tuple or None."""
    try:
        write = anchor_write(tool, ti, path, cwd)
        if not write:
            return None, False, []
        plan, _, lines, _ = write
        import kinds
        before = current(plan)
        known = {kinds.phase_key(plan, h) for h, _ in kinds.new_sections(before, "")}
        phase = any(kinds.phase_key(plan, h) not in known for h, _ in kinds.new_sections("\n".join(lines), ""))
        when = [w for w, found in (("handoff", (HANDOFF_HEADING,)), ("tests", (ROUND_HEADING, TESTS_HEADING)),
                                   ("data", (DATA_ADDED,)), ("close", (CLOSED_ADDED,)),
                                   ("adopt", (ADOPTED_LINE,)))
                if any(r.match(l) for l in lines for r in found)]
        return write, phase, when
    except Exception as e:
        log("anchor", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return None, False, []


# the auto reader: at a round close, an adoption or a hand-off, ask the window for a fresh reader and a separate verifier
READER_MOMENTS = ("close", "handoff", "adopt")
PHASE_LABEL = re.compile(r"DONE LINES CLOSED \(([^)\n]*)\):[ \t*_]*(none\b)?", re.I)
READER = ('AUTO READER (never blocks; after this write): spawn a helper (model sonnet) with "Follow {dir}/READER.md on '
          '{plan}". If it flags anything, spawn a second, new sonnet helper with "Follow {dir}/VERIFIER.md on {plan}. '
          'Findings: <paste them>". Act only on VERIFIED findings; in the plan ledger log each and whether you acted, on a '
          'line starting "READER DONE:" (also when nothing is flagged). If a helper limit, load cap or pause order blocks it '
          'now, never skip it: add a line "READER DEFERRED: <why>" and run it as soon as they allow.')
OWED = ('READER OWED since {since} (never blocks): if it is not already running and no helper limit, load cap or pause order '
        'blocks it now, spawn a sonnet helper with "Follow {dir}/READER.md on {plan}", any findings to a second new one with '
        '"Follow {dir}/VERIFIER.md on {plan}. Findings: <paste them>"; act only on VERIFIED, then add a "READER DONE:" line.')
READ_DONE = re.compile(r"\bREADER DONE:")   # the declared line that pays an owed reading


def reader_text(write, when, call_id, session=None):
    """The one line asking for a reading, the one line saying a reading is still owed, or ''.
    A hand-off or an adoption is always asked for; a round close once per plan and phase in a session, and once more if the
    phase's line later names a done line (a win). A reading asked for stays
    owed, on every later write of the plan, until a write adds a "READER DONE:" line: a blocked reading waits, it is never
    dropped. A plan with no frame and STATE block gets none (there is nothing to read against). Once per tool call."""
    try:
        if not write:
            return ""
        path, after, lines, _ = write
        import kinds
        seen = kinds._seen()
        prefix = "owed::%s::" % os.path.realpath(path)
        owed = {k for k in seen if k.startswith(prefix)}
        done = len(READ_DONE.findall(after)) > len(READ_DONE.findall(current(path)))
        moment = bool(set(when) & set(READER_MOMENTS)) and bool(kinds.anchor_parts(after, path))
        if not (owed or moment) or (call_id and not first_flag("reader-%s" % call_id)):
            return ""
        paid = set()
        if done:
            paid, owed = owed, set()
        if moment and session and not {"handoff", "adopt"} & set(when):
            keys = {"reader::%s::%s::%s%s" % (session, os.path.realpath(path), m.group(1).strip().lower(),
                                             "" if m.group(2) else "::win")
                    for line in lines for m in [PHASE_LABEL.search(line)] if m}
            moment = not keys or not keys <= seen
            seen = seen | keys
        since = min(owed)[len(prefix):] if owed else None
        if moment and not owed:
            first = next((l.strip(" -*#")[:50] for l in lines
                          if any(r.match(l) for r in (HANDOFF_HEADING, CLOSED_ADDED, ADOPTED_LINE))), "this write")
            seen = seen | {"%s%s, \u00ab%s\u00bb" % (prefix, datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), first)}
        kinds._remember(seen - paid)
        here = os.path.join(HERE, "reader")
        if moment:
            return READER.format(dir=here, plan=path) + (" A reading is already owed since %s: one run covers both." % since
                                                         if since else "")
        return OWED.format(since=since, dir=here, plan=path) if owed else ""
    except Exception as e:
        log("reader", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return ""


def anchor_text(write, phase, when, page, call_id, session=None, taken=0):
    """The anchor parts (kinds.py, for fit) for this write: a note when it changes or removes one of his earlier lines,
    and the echo or ask at a moment: the method page in this call (`page`), a new phase, a hand-off, tests, a result or
    round close, or the session's first write of this plan. [] for an ordinary edit and on any error. Once per tool
    call."""
    try:
        if not write:
            return []
        path, after, _, edited = write
        import kinds
        when = [w for w in when if w != "adopt"]   # an adoption line asks for a reader only; it brings no echo
        changed = kinds.anchor_changed(current(path), edited)
        if kinds.first_write(path, session):
            when = ["first"] + when
        if not (page or phase or when or changed) or (call_id and not first_flag("anchor-%s" % call_id)):
            return []
        shape = "page" if page else "phase" if phase else "moment"
        echo = kinds.anchor(after, path, when, shape, taken) if page or phase or when else []
        return ([(changed, kinds.NEVER, path)] if changed else []) + echo
    except Exception as e:
        log("anchor", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return []


def has_page(front):
    """Whether this front-page text is the whole method page, not the one-line check."""
    try:
        import kinds
        return kinds.FRONT_INTRO in front
    except Exception:  # allow-silence: kinds.py that cannot load gave no front text either
        return False


def owed_now(phase, when, page):
    """Whether this write is a moment for lists an earlier call could not send."""
    return not page and "handoff" not in when and bool(phase or set(when) & {"tests", "data", "close"})


def joined(before, anchor, after):
    """All the text this call adds, in order, within the hook's limit (kinds.fit). `before` and `after` are
    (text, cut rank name, pointer) around the anchor parts; on any error, the texts as they are."""
    try:
        import kinds
        ranked = lambda parts: [(t, getattr(kinds, r), p) for t, r, p in parts]
        return kinds.fit(ranked(before) + anchor + ranked(after))
    except Exception as e:
        log("fit", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return "\n\n".join(t.strip() for t, _, _ in before + anchor + after if t.strip())


def front_text(headings, path, round_end, marks, who=""):
    """kinds.front for this write; '' on any error."""
    try:
        import kinds
        sop = method_sop(N)
        return kinds.front(headings, path, sop, lambda: stop_list(sop), stop_item(sop), round_end, marks, who)
    except Exception as e:
        log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return ""


def page_body(front):
    """The method page inside this front text, without its intro line; "" when the text is not the page."""
    if not has_page(front):
        return ""
    import kinds
    return front.strip()[len(kinds.FRONT_INTRO):].strip()


def asking(reader):
    """The reader line when it asks for a reading now; "" for the repeated line that only says one is still owed."""
    return "" if reader.startswith("READER OWED") else reader


def page_gate(front, write, words_must, *must):
    """(the front text to send, whether the page goes). The page goes only whole: with the texts that must go now (`must`,
    a changed-words note, and the newest words when this write is a phase or a moment) it has to fit the limit, else it is
    held and owed to the plan. A page too long to ever go whole is the one that is still sent cut."""
    try:
        body = page_body(front)
        if not body:
            return front, False
        import kinds
        if len(body) <= kinds.LIMIT and write:
            path, after, _, edited = write
            texts = [kinds.anchor_changed(current(path), edited), kinds.newest(after, path) if words_must else ""]
            if len("\n\n".join(t.strip() for t in list(must) + texts + [body] if t.strip())) > kinds.LIMIT:
                kinds.owe_page(path, True)
                return "", False
        return front, True
    except Exception as e:
        log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return "", False


def owed_page(front, write, marks, call_id, who=""):
    """`front`, or the page an earlier write of this plan held back."""
    try:
        import kinds
        if front or not write or not kinds.page_owed(write[0]) or (call_id and not first_flag("page-%s" % call_id)):
            return front
        return front_text(None, write[0], False, marks, who)
    except Exception as e:
        log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return front


def plan_template(sop):
    """The name of the person's plan template: a file ending PLAN-TEMPLATE.md in the folder of their method document
    (the one whose name starts most like the method document's). '' with none."""
    try:
        folder, name = os.path.split(sop)
        found = [f for f in os.listdir(folder) if f.upper().endswith("PLAN-TEMPLATE.MD")]
        return max(found, key=lambda f: len(os.path.commonprefix([f, name])))[:120] if found else ""
    except (OSError, TypeError):
        return ""


def frame_due(tool, ti, write, call_id, reader="", front=""):
    """frame_check.due() for this write: the frame check to ask for at a new phase or round heading, the launch-items
    line at a new phase, and the line that follows a verdict the write logs. None when it writes no plan, when this tool
    call was already answered, and on any error.
    When the auto reader asks in the same call (`reader`), the two asks are made one reading. When the whole method page
    is in the call (`front`) and the ask would not fit beside it and the newest words, fewer of the newest words are
    shown in this call (never under 200 characters), so the ask is made at the write that adds the phase."""
    try:
        if not write or (call_id and not first_flag("frame-%s" % call_id)):
            return None
        import kinds
        import frame_check
        sop = method_sop(N)
        said = (ti.get("command") or "").replace("\\n", "\n").split("\n") if tool == "Bash" else ()
        hints = [m.group(0) for line in said for m in [re.search(r"FRAME CHECK DONE[^\"']*", line)] if m]
        due = frame_check.due(write[0], current(write[0]), write[1], bool(sop and os.path.isfile(sop)), hints,
                              plan_template(sop))
        if asking(reader):
            due.with_reader()
        body = page_body(front)
        if due.asks and body:
            room = kinds.LIMIT - len(body) - len(due.asks[-1]) - 8
            if 200 <= room < kinds.PHASE_WORDS:
                due.words_cap, kinds.PHASE_WORDS = kinds.PHASE_WORDS, room
        return due
    except Exception as e:
        log("framecheck", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return None


def frame_beside(due, front, page, write, words_must, reader, *must):
    """(the goal-inference rule, the frame-check ask, the launch-items line) for this call. With no method page in the
    call all of them go. Beside the whole page the ask in its short form, then the rule (the page's own text already
    carries it), go only if each fits whole with the page and what this moment must say; the launch-items line is
    settled later, by with_launch(). What does not go waits for a later write of the plan. The rule is due when the
    page goes, or when an earlier page left it behind."""
    try:
        if not due:
            return "", "", ""
        import kinds
        import frame_check
        path, after, _, edited = write
        due.rule = frame_check.rule(after, path) if page or due.rule_owed else ""
        if not page:
            kinds.PHASE_WORDS = getattr(due, "words_cap", kinds.PHASE_WORDS)   # the page is not in this call after all
            return due.rule, due.asks[0] if due.asks else "", due.launch
        texts = [asking(reader)] + list(must) + [kinds.anchor_changed(current(path), edited),
                                                 kinds.newest(after, path) if words_must else "", page_body(front)]
        used, out = len("\n\n".join(t.strip() for t in texts if t.strip())), []
        for pick in (due.asks[-1] if due.asks else "", due.rule):
            pick = pick if pick and used + 2 + len(pick) <= kinds.LIMIT else ""
            used += len(pick) + 2 if pick else 0
            out.append(pick)
        return out[1], out[0], due.launch
    except Exception as e:
        log("framecheck", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return "", "", ""


def with_launch(build, launch, page):
    """All the text of this call: build(launch), or build("") when the launch-items line does not fit whole beside a
    method page. Beside the page it takes only the room everything else leaves; it never pushes another text out."""
    text = build("")
    if not launch:
        return text
    try:
        import kinds
        if page and len(text) + 2 + len(launch) > kinds.LIMIT:
            return text
    except Exception as e:
        log("framecheck", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
        return text
    return build(launch)


def frame_settle(due, text):
    """Record which of the frame-check texts went out whole in `text`, and log what was asked, held, done or not done."""
    try:
        for status, note in (due.settle(text) if due else ()):
            log("framecheck", status, note)
    except Exception as e:
        log("framecheck", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))


def make_room(front, reader, reminder, anchor, others, words_must):
    """(front, reader, reminder, anchor) with what may be left out beside a whole page dropped, in this order, until all
    fits: the still-owed reader line, the reminder, the page's intro line, the anchor's heading, and the newest words when
    nothing calls for them now."""
    try:
        import kinds
        body = page_body(front)
        over = lambda: len("\n\n".join(t.strip() for t in [a[0] for a in anchor] + [reader, reminder, front] + others
                                        if t.strip())) > kinds.LIMIT
        if not body or len(body) > kinds.LIMIT:
            return front, reader, reminder, anchor
        if over() and not asking(reader):
            reader = ""
        if over():
            reminder = ""
        if over():
            front = "\n\n" + body
        if over():
            anchor = [a for a in anchor if a[0] != kinds.ANCHOR_ECHO]
        if over() and not words_must:
            anchor = [a for a in anchor if a[1] not in (kinds.CUT_WORDS, kinds.CUT_STATE)]
    except Exception as e:
        log("fit", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return front, reader, reminder, anchor


def settle(marks, front, text, path=None):
    """Tell kinds.py whether the whole page (or the one-line check) is in `text`; a page that went whole is no longer
    owed. On any error nothing is recorded."""
    try:
        import kinds
        if front.strip():
            whole = (page_body(front) or front.strip()) in text
            kinds.settle(marks, whole)
            if whole and path and page_body(front):
                kinds.owe_page(path, False)
    except Exception as e:
        log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))


def settle_lists(sent, text):
    """Tell kinds.py what went out, so only whole lists are recorded; on any error nothing is recorded."""
    try:
        import kinds
        kinds.settle_lists(sent, text)
    except Exception as e:
        log("kinds", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))


def first_flag(call_id):
    """False when this tool call was already flagged: a hook registered twice runs twice on one call."""
    if not call_id:
        return True
    try:
        base = os.environ.get("SPEEDBUMP_LOG") or os.path.expanduser("~/.cache/plan-speedbump/fires.log")
        folder = os.path.join(os.path.dirname(base) or ".", "flagged")
        os.makedirs(folder, exist_ok=True)
        os.close(os.open(os.path.join(folder, re.sub(r"\W", "_", str(call_id))[:120]), os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return False
    except OSError as e:
        log("selfmade", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return True


SELF_MADE = ("PLAN SPEED BUMP: this plan line adds a stop for Enver that the plan wrote for itself: \u00ab{line}\u00bb. {stops} "
             "If this line is none of these, remove it or make it a note: at the end of a round, check this list yourself; "
             "if no stop applies, start the next round and send the report while it runs. If you are blocked, pause and ask "
             "the coordinator, never Enver. (Enver, 2026-12-26: \"it should not have stopped ... the most it can do is "
             "pause and ask the lead coord for help if it's blocked.\")")


def self_made_check(tool, ti, path, cwd):
    """(plan name, message) when this plan write adds a self-made stop, else (None, ''). Adds text only."""
    try:
        if tool == "Bash":
            plan, lines = bash_added(ti.get("command") or "", cwd)
        elif path:
            before = current(path)
            plan, lines = os.path.basename(path), added_lines(before, proposed(tool, ti, before))
        else:
            return None, ""
        line = self_made_stop(lines)
        if line:
            return plan, SELF_MADE.replace("{stops}", stop_list(method_sop(N))).replace("{line}", line[:200])
    except Exception as e:
        log("selfmade", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return None, ""


def kinds_text(tool, ti, path, cwd, phase_write, call_id, sent, write=None):
    """The known-mistakes text (kinds.py) for this write: new phases when it adds one, and Kinds lines added to or
    changed on phases already there; '' on any error. Once per tool call, so a second registration adds nothing."""
    try:
        cmd = (ti.get("command") or "") if tool == "Bash" else ""
        parts = script_parts(cmd, cwd) if tool == "Bash" else None
        if not path and tool == "Bash" and "kinds" in cmd.lower() and (parts or appends(cmd)):
            name = parts[0][0] if parts else bash_added(cmd, cwd)[0]
            path = os.path.join(PLANS, name) if name else None
        owed_now = write is not None   # the caller passes the write only at a moment for owed lists
        if owed_now and not path:
            path = write[0]
        if not path or (call_id and not first_flag("kinds-%s" % call_id)):
            return ""
        before, after = current(path), None
        if tool == "Bash":
            written = cmd.replace("\\n", "\n") if phase_write else ""
            name, lines = bash_added(cmd, cwd) if appends(cmd) else (None, [])
            if name == os.path.basename(path):
                after = before.rstrip("\n") + "\n" + "\n".join(lines) + "\n"
            elif parts and os.path.basename(path) in parts[0]:
                written, after = script_change(before, parts, os.path.basename(path))
        else:
            after = proposed(tool, ti, before)
            written = after if phase_write else ""
        import kinds
        if owed_now and after is None:
            after = write[1]
        return kinds.block(written, before, os.path.basename(path), after, sent, owed_now)
    except Exception as e:
        log("kinds", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return ""


# ── what a Bash command ADDED, read from the plan on disk (2027-01-01) ──
# A window appended a round with `printf '\n' >> plan; cat ROUND1-DRAFT.md >> plan`. Reading the command, the hook saw a
# blank line; once the round was in the plan it was never new again, so no frame check was asked. Reading a command can
# only guess; the plan on disk is what it did. So at a Bash call that names a plan, the plan as it is now is kept with
# what the command text already told the hook; at the session's next call the plan on disk is compared with it, and a
# phase or round heading or a rewritten current question the command text did not show brings the frame check, as a
# write the hook read would have. The command text still decides WHICH plans to keep.
ONDISK_HEAD = "PLAN SPEED BUMP (read from %s on disk after your last command changed it):"
ONDISK_TTL = 3600        # a kept plan no call came back for (the session ended) is dropped after an hour
ONDISK_OTHERS = 300      # a sibling sub-agent's kept plan this old is dropped by any call of the session
ONDISK_FRESH = 1.0       # a kept plan this young, its plan unchanged, is left for a call running beside it
# a command that could change a file: a redirect onto one (not 2>, >&2 or ->), tee, cp, mv, rsync, dd, install,
# sed -i, perl -i, or python. Reading (cat, grep, head) keeps nothing, so another window's write is never blamed on it.
COULD_WRITE = re.compile(r"(?<![\d&>\-])>>?(?![&>])|\b(?:tee|cp|mv|rsync|dd|install)\b|\bpython[\d.]*\b"
                         r"|\b(?:sed|perl)\b[^\n;&|]*[ \t](?:-[A-Za-z]*i|--in-place)")


def ondisk_dir():
    base = os.environ.get("SPEEDBUMP_LOG") or os.path.expanduser("~/.cache/plan-speedbump/fires.log")
    return os.path.join(os.path.dirname(base) or ".", "ondisk")


def ondisk_key(p):
    """The file-name prefix for this session and sub-agent; None with no session id (nothing to come back to)."""
    if not p.get("session_id"):
        return None
    safe = lambda x: re.sub(r"[^A-Za-z0-9_-]", "_", str(x))[:80]
    return "%s.%s." % (safe(p["session_id"]), safe(p.get("agent_id") or "-"))


def ondisk_changes(before, after):
    """(phase and round keys, current-question key, verdict lines) that `after` adds to `before`, as frame_check reads them."""
    import frame_check
    keys = [s[0] for s, _ in frame_check.changed_steps(before, after)]
    old_q, new_q = frame_check.question(before), frame_check.question(after)
    if new_q and old_q and new_q[0] != old_q[0]:
        keys.append(new_q[0])
    done = list((collections.Counter(frame_check.done_lines(after)) - collections.Counter(frame_check.done_lines(before))).elements())
    return keys, done


def ondisk_keep(p, ti, write):
    """At a Bash call that names plans: keep each plan as it is now, with what the hook read out of the command text
    (`write`, anchor_write's tuple or None). Never raises."""
    try:
        key = ondisk_key(p)
        cmd = ti.get("command") or ""
        names = named_plans(cmd, p.get("cwd")) if key and COULD_WRITE.search(cmd) else []
        if not names:
            return
        import hashlib
        folder = ondisk_dir()
        os.makedirs(folder, mode=0o700, exist_ok=True)
        now = datetime.datetime.now().timestamp()
        for f in os.listdir(folder):
            try:
                if now - os.path.getmtime(os.path.join(folder, f)) > ONDISK_TTL:
                    os.remove(os.path.join(folder, f))
            except OSError:
                pass
        said = [m.group(0).strip() for line in cmd.replace("\\n", "\n").split("\n")
                for m in [re.search(r"FRAME CHECK DONE[^\"'\n]*", line)] if m]
        for name in names:
            path = os.path.realpath(os.path.join(PLANS, name))
            before = current(path)
            told = write[1] if write and os.path.realpath(write[0]) == path else before
            keys, done = ondisk_changes(before, told)
            out = os.path.join(folder, key + hashlib.sha256(path.encode("utf-8")).hexdigest()[:12] + ".json")
            try:
                mtime = os.stat(path).st_mtime_ns
            except OSError:
                mtime = None
            fd = os.open(out + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # the plan's text: owner only
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"plan": path, "before": before, "keys": keys, "done": done + said, "mtime": mtime}, fh)
            os.replace(out + ".new", out)
    except Exception as e:
        log("ondisk", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))


def ondisk_due(p):
    """At any call of the session: [(plan path, frame_check.Due)] for each kept plan whose file on disk now holds a phase
    or round heading, a rewritten current question or a logged verdict that the command text did not show. Each kept
    plan is compared once and let go. Never raises."""
    found = []
    try:
        key = ondisk_key(p)
        folder = ondisk_dir()
        names = os.listdir(folder) if key and os.path.isdir(folder) else []
        now = datetime.datetime.now().timestamp()
        session = key.split(".", 1)[0] + "." if key else None
        for f in names:   # a sibling sub-agent's leftover: it will not come back for it
            if session and f.startswith(session) and not f.startswith(key):
                try:
                    if now - os.path.getmtime(os.path.join(folder, f)) > ONDISK_OTHERS:
                        os.remove(os.path.join(folder, f))
                except OSError:
                    pass
        kept = sorted(f for f in names if key and f.startswith(key) and f.endswith(".json"))
        for f in kept:
            where = os.path.join(folder, f)
            try:
                if now - os.path.getmtime(where) < ONDISK_FRESH:   # a call running beside the one that kept it
                    with open(where, encoding="utf-8") as fh:
                        peek = json.load(fh)
                    try:
                        unchanged = os.stat(peek.get("plan") or "").st_mtime_ns == peek.get("mtime")
                    except OSError:
                        unchanged = peek.get("mtime") is None
                    if unchanged:
                        continue
                claimed = "%s.claimed-%d" % (where, os.getpid())
                os.rename(where, claimed)   # only one call can claim it; a parallel call finds it gone
                with open(claimed, encoding="utf-8") as fh:
                    held = json.load(fh)
                os.remove(claimed)
            except (OSError, ValueError):
                continue
            path, before = held.get("plan") or "", held.get("before") or ""
            after = current(path) if path else ""
            if after == before or not after:
                continue
            keys, done = ondisk_changes(before, after)
            unseen = [k for k in keys if k not in (held.get("keys") or [])]
            told = collections.Counter(held.get("done") or [])
            fresh = [d for d in done if not any(d.endswith(t) or t.endswith(d) for t in told)]
            if not unseen and not fresh:
                continue
            import frame_check
            sop = method_sop(N)
            due = frame_check.due(path, before, after, bool(sop and os.path.isfile(sop)), (), plan_template(sop))
            if not fresh:   # the verdict was in the command text: the hook already answered it
                due.verdict = ""
                due.notes = [n for n in due.notes if n[0] != "done"]
            if not any(k.startswith("phase ") and "/" not in k for k in unseen):
                due.launch_due, due.launch = False, ""
            if due.asks or due.verdict or due.launch:
                found.append((path, due))
                log("ondisk", "changed", "%s %s" % (os.path.basename(path), ",".join(unseen + (["verdict"] if fresh else []))))
    except Exception as e:
        log("ondisk", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return found


def ondisk_text(found, room):
    """The text for the plans read on disk, each whole or not at all, within `room` characters: the long ask, else the
    short one. What does not fit is not sent and stays owed to the plan (frame_check records it as held)."""
    parts = []
    for path, due in found:
        for ask in (due.asks or [""]):
            text = "\n".join(t for t in (ONDISK_HEAD % os.path.basename(path), due.verdict, ask, due.launch) if t)
            if len(text) + 2 <= room:
                parts.append(text)
                room -= len(text) + 2
                break
    return "\n\n".join(parts)


def with_ondisk(out, found):
    """The hook's output with the on-disk text put first, then what went out recorded. `out` is the hookSpecificOutput
    this call made, or None."""
    try:
        import kinds
        if not found:
            return out
        mine = out.get("additionalContext") or out.get("permissionDecisionReason") or "" if out else ""
        text = ondisk_text(found, kinds.LIMIT - len(mine))
        if text:
            if out is None:
                out = {"hookEventName": "PreToolUse", "additionalContext": text}
            elif "permissionDecisionReason" in out:
                out["permissionDecisionReason"] = text + "\n\n" + out["permissionDecisionReason"]
            else:
                out["additionalContext"] = text + ("\n\n" + mine if mine else "")
            log("ondisk", "fired")
        for _, due in found:
            frame_settle(due, text)
    except Exception as e:
        log("ondisk", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    return out


LOG_WHO = ["-", "-"]   # the session id and the plan's file name, the last two columns of every log line


def log(tool, status, note=""):
    try:
        path = os.environ.get("SPEEDBUMP_LOG") or os.path.expanduser("~/.cache/plan-speedbump/fires.log")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\t".join([now, tool, status, note] + [re.sub(r"\s", " ", w) for w in LOG_WHO]) + "\n")
    except Exception:  # allow-silence: this is the logger itself; a log that cannot be written must not change the hook's answer
        pass


def main():
    tool = "?"
    out, late, p = [], [], {}
    try:
        p = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
        tool = str(p.get("tool_name") or "?")
        ti = p.get("tool_input") or {}
        LOG_WHO[0] = str(p.get("session_id") or "-")
        global N, PLANS
        N = notes_root()
        if not N:
            return
        PLANS = os.path.join(N, "plans")
        late = ondisk_due(p)   # what the session's last command did to a plan, read on disk
        path = after = write = None
        if tool == "Bash":
            plan = bash_writes_phase(ti.get("command") or "", p.get("cwd"))
            path = os.path.join(PLANS, plan) if plan else None
        elif tool in ("Edit", "Write", "MultiEdit"):
            path = target_of(ti.get("file_path"), p.get("cwd"))
            plan = os.path.basename(path) if path and file_tool_adds_phase(tool, ti, path) else None
        else:
            plan = None
        ended = round_plan(tool, ti, path, p.get("cwd"))
        LOG_WHO[1] = os.path.basename(path or ended or "-")
        call = p.get("tool_use_id")
        # who holds the method page in its context: a sub-agent shares its parent's session id but not its context
        who = "/".join(str(x) for x in (p.get("session_id"), p.get("agent_id")) if x) if p.get("session_id") else ""
        flagged, stop_text = self_made_check(tool, ti, path, p.get("cwd"))
        if stop_text and not first_flag(p.get("tool_use_id")):
            stop_text = ""
        lists = os.path.join(HERE, "lists")
        marks, sent = [], []   # what the front page and the lists record, only once they have gone out whole
        refusal, record = None, lambda: None
        try:   # DATA FIRST: every plan write, since a DATA line alone resets the count
            if first_flag(call and "datafirst-%s" % call):
                refusal, record = design_count(tool, ti, path, p.get("cwd"))
        except Exception as e:
            log("datafirst", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
        if plan:
            if tool != "Bash":
                after = proposed(tool, ti, current(path))
            answer = stall_response(plan, path, after, (ti.get("command") or "") if tool == "Bash" else None, refusal)
            if "permissionDecision" not in answer:   # a refusal carries nothing more
                record()
                front = extra = stop = ""
                anchor = []
                try:   # the method's front page (kinds.py); adds text only
                    cmd = (ti.get("command") or "") if tool == "Bash" else None
                    ends = ended == path and first_flag(call and "front-%s" % call)
                    front = front_text(new_phases(current(path), after, cmd), path, ends, marks, who)
                except Exception as e:
                    log("front", "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
                write, phase, when = moments(tool, ti, path, p.get("cwd"))
                stall = stall_note(write, when, call)
                reader = reader_text(write, when, call, p.get("session_id"))
                front = owed_page(front, write, marks, call, who)
                due = frame_due(tool, ti, write, call, reader, front)
                verdict = due.verdict if due else ""
                words_must = bool(phase or when)
                front, page = page_gate(front, write, words_must, asking(reader), stall, stop_text, verdict)
                rule, ask, launch = frame_beside(due, front, page, write, words_must, reader, stall, stop_text, verdict)
                # known-mistakes list for the build kind being planned (kinds.py)
                extra = kinds_text(tool, ti, path, p.get("cwd"), True, call, sent,
                                   write if owed_now(phase, when, page) else None)
                if extra:
                    got = re.search(r"build kind \(([^)]*)\)", extra)
                    log(tool, "kind", got.group(1) if got else "asked")
                if stop_text:   # a stop the plan wrote for itself
                    stop = stop_text
                    log(tool, "selfmade", flagged)
                anchor = anchor_text(write, phase, when, page, call, p.get("session_id"), len(reader))
                if anchor:
                    log(tool, "anchor")
                if reader:
                    log(tool, "reader")
                if stall:
                    log(tool, "stall")
                front, reader, reminder, anchor = make_room(front, reader, answer["additionalContext"], anchor,
                                                            [stall, stop, verdict, ask, rule], words_must)
                answer["additionalContext"] = with_launch(lambda line: joined(   # beside the method page, the lists wait
                    [(reader, "NEVER", path), (verdict, "NEVER", path), (ask, "NEVER", path), (line, "NEVER", path)], anchor, [
                    (stall, "NEVER", path), (reminder, "NEVER", path), (front, "CUT_FRONT", method_sop(N) or path),
                    (rule, "NEVER", path), ("" if page else extra, "CUT_KINDS", lists), (stop, "NEVER", path)]), launch, page)
                settle(marks, front, answer["additionalContext"], path)
                settle_lists(sent, answer["additionalContext"])
                frame_settle(due, answer["additionalContext"])
            out.append(answer)
            log(tool, "blocked" if "permissionDecision" in answer else "fired")
        else:
            record()
            write, phase, when = moments(tool, ti, path, p.get("cwd"))
            if write:
                LOG_WHO[1] = os.path.basename(write[0])
            # any write of a plan brings the page to a reader that has not had it, whatever headings the plan uses
            target = ended or (write[0] if write and who else None)
            front = (front_text(None, target, bool(ended), marks, who)
                     if target and first_flag(call and "front-%s" % call) else "")
            stall = stall_note(write, when, call)
            reader = reader_text(write, when, call, p.get("session_id"))
            front = owed_page(front, write, marks, call, who)
            due = frame_due(tool, ti, write, call, reader, front)
            verdict = due.verdict if due else ""
            words_must = bool(phase or when)
            front, page = page_gate(front, write, words_must, asking(reader), stall, stop_text, verdict)
            rule, ask, launch = frame_beside(due, front, page, write, words_must, reader, stall, stop_text, verdict)
            extra = kinds_text(tool, ti, path, p.get("cwd"), False, call, sent,
                               write if owed_now(phase, when, page) else None)
            anchor = anchor_text(write, phase, when, page, call, p.get("session_id"), len(reader))
            front, reader, _, anchor = make_room(front, reader, "", anchor, [stall, stop_text, verdict, ask, rule], words_must)
            text = with_launch(lambda line: joined(
                [(reader, "NEVER", ""), (verdict, "NEVER", ""), (ask, "NEVER", ""), (line, "NEVER", "")], anchor,
                [(stall, "NEVER", ""), (front, "CUT_FRONT", method_sop(N) or ""), (rule, "NEVER", ""),
                 (stop_text, "NEVER", ""), ("" if page else extra, "CUT_KINDS", lists)]), launch, page)
            settle(marks, front, text, write[0] if write else None)
            settle_lists(sent, text)
            frame_settle(due, text)
            if text:
                out.append({"hookEventName": "PreToolUse", "additionalContext": text})
                if stall:
                    log(tool, "stall")
                if stop_text:
                    log(tool, "selfmade", flagged)
                if extra and not page:
                    log(tool, "kind", "late")
                if front:
                    log(tool, "front", "round" if ended else "write")
                if anchor:
                    log(tool, "anchor")
                if reader:
                    log(tool, "reader")
        if tool == "Bash":
            ondisk_keep(p, ti, write)
    except Exception as e:
        log(tool, "error", "%s: %s" % (type(e).__name__, str(e)[:160].replace("\n", " ")))
    answer = with_ondisk(out[0] if out else None, late)
    if answer:
        print(json.dumps({"hookSpecificOutput": answer}))


if __name__ == "__main__":
    main()
    sys.exit(0)
