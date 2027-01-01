#!/usr/bin/env python3
"""Both-ways tests of the frame + STATE ask, echo and append-only note, through the real hook: speedbump.sh on temp plans.
Usage: test_plan_speedbump_anchor.py [speedbump.py to test; default the one beside this file]"""
import json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = tempfile.mkdtemp()
os.environ["SPEEDBUMP_KINDS"] = "1"   # the known-mistakes lists are off by default; the cases that send them turn them on
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
shutil.copy(TARGET, LIB + "/speedbump.py")
# these fixtures add phase after phase with no result: DATA FIRST is off in this copy (tested in _data.py)
with open(LIB + "/speedbump.py", "a+", encoding="utf-8") as fh:
    fh.seek(0)
    code = fh.read()
    fh.truncate(0)
    fh.write(code.replace("def third_design(before, after, cmd):\n", "def third_design(before, after, cmd):\n    return False\n"))
for f in ("stall_check.py", "kinds.py", "frame_check.py"):
    shutil.copy(HERE + "/" + f, LIB)
shutil.copytree(HERE + "/reader", LIB + "/reader")
shutil.copytree(HERE + "/lists", LIB + "/lists")
PLAN = PLANS + "/t.plan.md"
open(PLAN, "w", encoding="utf-8").write("# t\n\n## Phase 1: start\n\nEND\n")
NOTPLAN = NOTES + "/notes.md"
open(NOTPLAN, "w", encoding="utf-8").write("# notes\n\nEND\n")


def hook(tool, **ti):
    out = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti}),
                         capture_output=True, text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json")).stdout
    return json.loads(out)["hookSpecificOutput"].get("additionalContext", "") if out.strip() else None


def edit(path, body):
    return hook("Edit", file_path=path, old_string="END", new_string=body + "\nEND")


ASK, ECHO = "This plan has no frame with a STATE block under it", "THE ANCHOR (his words; does this still answer it?)"
ANCHOR = ("## THE PLAN'S FRAME\n\n2026-12-28: \"make it lighter\"\n\n### STATE\n\n**Current:** the open line\n"
          "- **His newest words:** \"make it lighter\"\n\n")
DATA = "DATA (Phase 1): none"
HANDOFF = "### HAND-OFF 2026-12-28 (to a fresh window)"


def plan_file(name, body=""):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "## Phase 1: start\n\nText.\n\nEND\n")
    return path


cases = []


def check(name, out, ok):
    cases.append((name, out, ok))


asks = lambda o: bool(o) and ASK in o and ECHO not in o
echoes = lambda o: bool(o) and o.count(ECHO) == 1 and ASK not in o and "make it lighter" in o and "the open line" in o
phase_echo = lambda o: bool(o) and o.count(ECHO) == 1 and ASK not in o and "make it lighter" in o and "the open line" not in o
quiet = lambda o: not o or (ASK not in o and ECHO not in o)

TRIGGERS = (("a phase", "## Phase 2: next"), ("a LAB heading", "## LAB 2: try"), ("a ROUND heading", "### ROUND 3"),
            ("a DATA line", DATA), ("a HAND-OFF heading", HANDOFF))
for i, (name, body) in enumerate(TRIGGERS):
    check("no anchor: %s -> the ask" % name, edit(plan_file("no%d" % i), body), asks)
    check("anchor: %s -> the echo, once" % name, edit(plan_file("yes%d" % i, ANCHOR), body),
          phase_echo if name == "a phase" else echoes)

p = plan_file("once")
check("the ask fires...", edit(p, DATA), asks)
check("...once per plan per day", edit(p, HANDOFF), quiet)
check("...and another plan still gets it", edit(plan_file("once2"), DATA), asks)
day = open(T + "/seen.json", encoding="utf-8").read()
open(T + "/seen.json", "w", encoding="utf-8").write(re.sub(r"(anchor::[^\"]*::)\d{4}-\d\d-\d\d", r"\g<1>2000-01-01", day))
check("...and again on another day", edit(p, DATA), asks)

for name, body in (("ordinary text", "a note about the work"), ("a plain heading", "## Notes"),
                   ("a DATA template", "DATA (Phase N): <result file> | none"), ("DATA mentioned mid-line", "write the DATA (Phase 1) line")):
    check("ordinary edit (%s) with an anchor -> no echo" % name, edit(plan_file("o" + str(len(cases)), ANCHOR), body), quiet)
    check("ordinary edit (%s) without -> no ask" % name, edit(plan_file("o" + str(len(cases))), body), quiet)
check("a retitled phase is not a new phase",
      hook("Edit", file_path=plan_file("re", ANCHOR), old_string="## Phase 1: start", new_string="## Phase 1: begin"), quiet)
check("non-plan file -> nothing", edit(NOTPLAN, DATA), lambda o: o is None)
check("a fenced frame is only an example -> ask", edit(plan_file("fen", "```\n## FRAME\n### STATE\n```\n\n"), DATA), asks)
for i, (name, body) in enumerate((("a frame with no STATE", "## THE FRAME\n\n\"x\"\n\n"), ("a STATE with no frame", "## STATE\n\nx\n\n"),
                                   ("a STATE further off", "## FRAME\n\n\"x\"\n\n## Notes\n\n## STATE\n\ny\n\n"),
                                   ("an old ANCHOR heading alone", "## THE ANCHOR\n\n\"x\"\n\n"),
                                   ("a phase heading saying done", "## Phase 0: done\n\n### STATE\n\ny\n\n"))):
    check("%s -> ask" % name, edit(plan_file("miss%d" % i, body), DATA), asks)
for i, body in enumerate(("## Frame v2\n\n\"make it lighter\"\n\n## State\n\nthe open line\n\n",
                          "## This plan's desired outcome\n\n\"make it lighter\"\n\n**STATE**\nthe open line\n\n",
                          "### FRAME v2\n\n\"make it lighter\"\n\n### STATE (directly under the frame; updated every round)\n\nthe open line\n\n",
                          "### FRAME v2: in force from Phase 2\n\n\"make it lighter\"\n\n### STATE (directly under the frame)\n\nthe open line\n\n",
                          "## DONE\n\n\"make it lighter\"\n\nSTATE: the open line\n\n",
                          "### THE PLAN'S FRAME\n\nold\n\n### THE FRAME'S WORDS AND STATE\n\n#### HIS WORDS\n\"make it lighter\"\n\n#### STATE\nthe open line\n\n")):
    check("frame and STATE shape %d -> echo" % i, edit(plan_file("shape%d" % i, body), DATA), echoes)
check("the echo stops at the next heading", edit(plan_file("stop", ANCHOR + "## Elsewhere\n\nsecret-line\n\n"), DATA),
      lambda o: echoes(o) and "secret-line" not in o)
check("Write tool adding frame, STATE and a phase -> echo",
      hook("Write", file_path=PLANS + "/w.plan.md", content="# t\n\n" + ANCHOR + "## Phase 1: go\n"), phase_echo)
check("Bash heredoc DATA line -> echo", hook("Bash", command="cat >> '%s' <<'E'\n%s\nE" % (plan_file("bh", ANCHOR), DATA)), echoes)
check("Bash echo HAND-OFF heading, no anchor -> ask", hook("Bash", command="echo '%s' >> '%s'" % (HANDOFF, plan_file("be"))), asks)
check("python edit adding a DATA line -> echo",
      hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\ns=open(p).read()\nopen(p,'w').write(s.replace('END', '%s\\nEND'))\nE"
           % (plan_file("py", ANCHOR), DATA)), echoes)
check("Bash that only reads the plan -> nothing", hook("Bash", command="grep 'DATA (' '%s'" % plan_file("rd", ANCHOR)), lambda o: o is None)


def raw_edit(path, old, new):
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Edit", "cwd": T, "tool_input": {"file_path": path, "old_string": old, "new_string": new}}),
                       env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    return r.returncode, r.stdout


def raw(path, body):
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Edit", "cwd": T, "tool_input": {"file_path": path, "old_string": "END", "new_string": body + "\nEND"}}),
                       env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    return r.returncode, r.stdout


for name, path in (("ask", plan_file("nb1")), ("echo", plan_file("nb2", ANCHOR))):
    check("never blocks (%s)" % name, raw(path, DATA), lambda r: r[0] == 0 and "permissionDecision" not in r[1] and ("ANCHOR" in r[1] or "STATE block" in r[1]))
blocked = plan_file("deny", ANCHOR + "DATA (Phase 1): none\n\n")
check("a write the data rule refuses carries no anchor text", raw(blocked, "## Phase 2: next"),
      lambda r: "deny" in r[1] and ECHO not in r[1])

WHEN = {"handoff": "copy his ask word for word", "tests": "never on a prediction",
        "data": "including those that didn't move"}
for body, want in ((HANDOFF, "handoff"), ("## LAB 2: try", "tests"), ("### ROUND 3", "tests"), ("### The tests", "tests"),
                   (DATA, "data"), ("## Phase 2: next", None)):
    check("condition with %r: %s only" % (body, want), edit(plan_file("c%d" % len(cases), ANCHOR), body),
          lambda o, want=want: (echoes(o) if want else phase_echo(o)) and all((v in o) == (k == want) for k, v in WHEN.items()))
check("no anchor: the ask carries no condition", edit(plan_file("cn"), DATA),
      lambda o: asks(o) and not any(v in o for v in WHEN.values()))

CHANGED = "An earlier line of his in the anchor was changed or removed"
HIS = ('## DESIRED OUTCOME\n\n> make it lighter\n\n2026-12-28: "never guess"\n\n'
       '### STATE\n\nCurrent question: does "this one" hold?\n\n')
noted = lambda line: lambda o: bool(o) and CHANGED in o and line in o and "append-only" in o
silent = lambda o: not o or CHANGED not in o


def change(path, old, new):
    return hook("Edit", file_path=path, old_string=old, new_string=new)


check("a '>' line changed -> named", change(plan_file("a1", HIS), "make it lighter", "make it heavier"), noted("make it lighter"))
check("a quoted line removed -> named", change(plan_file("a2", HIS), '2026-12-28: "never guess"\n', ""), noted("never guess"))
check("the whole frame removed -> named", change(plan_file("a3", HIS), HIS, ""), noted("make it lighter"))
check("a new line of his appended -> no note", change(plan_file("a4", HIS), "> make it lighter", "> make it lighter\n> and smaller"), silent)
check("the STATE block rewritten -> no note", change(plan_file("a5", HIS), 'does "this one" hold?', 'does "that one" hold?'), silent)
check("an edit outside the frame -> nothing", change(plan_file("a6", HIS), "Text.", "Other."), quiet)
p = plan_file("a7", HIS)
check("Write tool dropping a line -> named",
      hook("Write", file_path=p, content=open(p, encoding="utf-8").read().replace("> make it lighter\n", "")), noted("make it lighter"))
check("Bash heredoc overwrite dropping the frame -> named",
      hook("Bash", command="cat > '%s' <<'E'\n# t\n\nnew text\nE" % plan_file("a8", HIS)), noted("make it lighter"))
check("python replace of his line -> named",
      hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\ns=open(p).read()\n"
           "open(p,'w').write(s.replace('make it lighter', 'make it heavier'))\nE" % plan_file("a9", HIS)), noted("make it lighter"))
# the 2027-01-01 false alarm: a script that rewrites a quoted block from another file. Its searched strings and its other
# strings are no replace pair, so nothing is predicted and no note may go out
RECOPY = ("python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\nl=open(p).read().split('\\n')\n"
          "i=[n for n,x in enumerate(l) if x.startswith(\"> make it\")][0]\nassert i, 'one copy'\nj=i\nwhile l[j].startswith(\">\"): j+=1\n"
          "open(p,'w').write(\"\\n\".join(l[:i]+['> make it lighter']+l[j:]))\nE")
check("python block re-copy it cannot predict -> no note", hook("Bash", command=RECOPY % plan_file("a12", HIS)), silent)
check("a real replace beside searched strings, then an append -> named",
      hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\nt=open(p).read()\nassert t.startswith('# t')\n"
           "t=t.replace(\"> make it lighter\",\n            \"> make it heavier\")\nt+='- a note\\n'\nopen(p,'w').write(t)\nE"
           % plan_file("a13", HIS)), noted("make it lighter"))
check("Bash append -> no note", hook("Bash", command="echo 'a note' >> '%s'" % plan_file("a10", HIS)), silent)
check("the note never blocks", raw_edit(plan_file("a11", HIS), "make it lighter", "x"),
      lambda r: r[0] == 0 and CHANGED in r[1] and "permissionDecision" not in r[1])

# ── shaped like real plans (their headings and labels, invented words) ──
PREAMBLE = "**Status: LOCKED.** Written for this plan.\n**Confirmation:** his yes: YES, his words: \"locked. go\"\n\n"
LINE_WORDS = '- **His newest words (verbatim, dated, append-only):** 01-02 "first ask"; 01-03 "latest ask"'
ONE_LINE = ("## THIS PLAN'S DESIRED OUTCOME (approved)\n\nThe job reaches real use.\n\n"
            "### STATE (the middle layer under the frame; the frame above is his)\n- **Current question:** does it hold?\n"
            + LINE_WORDS + "\n- **Open lines:** real use.\n\n## DONE (yes or no)\n\n"
            "1. He approved it in his words: \"lead on\". **NOT YET.**\n\n## DONE PHASE: THE FIRST CUT\n\n"
            "Ended on \"good enough\". PARKED.\n\n")
LISTED = ("### THE PLAN'S FRAME (the only canon)\n\n" + PREAMBLE + "**Desired outcome:** a cheaper recipe.\n\n"
          "### STATE (directly under the frame)\n\n**(1) The current question (one line):**\nWhich order is cheapest?\n\n"
          "**(2) His newest words that bear on the current work (verbatim, dated; only ever added to):**\n"
          "- 01-02: \"first ask\"\n- 01-03: \"latest ask\"\n\n**(3) What changed:** nothing.\n\n")


def order(*marks):
    return lambda o: bool(o) and all(m in o for m in marks) and [o.index(m) for m in marks] == sorted(o.index(m) for m in marks)


# fix 1: the echo leads with his newest words and STATE, not the frame's preamble
check("fix 1, one-line words: they lead, then STATE; no frame on a hand-off", edit(plan_file("f1a", ONE_LINE), HANDOFF),
      lambda o: order(ECHO, "latest ask", "### STATE", "Open lines")(o) and "The job reaches real use" not in o)
check("fix 1, listed words: they lead, then STATE; no frame's preamble", edit(plan_file("f1b", LISTED), HANDOFF),
      lambda o: order(ECHO, "latest ask", "Which order is cheapest", "What changed")(o) and "Status: LOCKED" not in o)
check("fix 1, a result: the frame comes after STATE when it fits", edit(plan_file("f1c", ONE_LINE), DATA),
      order(ECHO, "latest ask", "### STATE", "The job reaches real use"))

# fix 2: an echo at its moment stays under 3,000 characters
items = "".join("- 01-02 item %03d: \"%s\"\n" % (i, "ask " * 20) for i in range(30))
BIG = LISTED.replace("nothing.", "nothing.\n" + "change " * 600 + "STATE-TAIL").replace("a cheaper recipe.", "a cheaper recipe.\n" + "frame " * 600)
KINDS = sorted(f[:-3] for f in os.listdir(LIB + "/lists") if f.endswith(".md"))[:3]
KINDS_LINE = "Kinds: " + ", ".join(KINDS)
check("fix 2: a hand-off is the newest words and STATE, no frame, under 3,000", edit(plan_file("f2a", BIG), HANDOFF),
      lambda o: bool(o) and len(o) <= 3000 and "latest ask" in o and "Which order is cheapest" in o and "frame frame" not in o
      and "(cut here; read the rest in " in o and "[HIGH]" not in o)
many = "".join("- 01-02 item %03d: \"%s\"\n" % (i, "ask " * 20) for i in range(150))
check("fix 2: words too long by themselves lose the OLDEST first", edit(plan_file("f2b", LISTED.replace('- 01-02: "first ask"\n', many)), HANDOFF),
      lambda o: bool(o) and len(o) <= 3000 and "latest ask" in o and "item 149" in o and "item 000" not in o and "His newest words" in o)
check("fix 2: the same for words on one line",
      edit(plan_file("f2c", ONE_LINE.replace('01-02 "first ask"', '01-02 "oldest ' + "ask " * 3000 + '"')), HANDOFF),
      lambda o: bool(o) and len(o) <= 3000 and "latest ask" in o and "oldest" not in o and "His newest words" in o)

# the method page goes out whole beside the newest words only
os.makedirs(NOTES + "/config")
open(NOTES + "/config/method-sop.md", "w", encoding="utf-8").write("sop.md\n")


def method(words, unit="methodword "):
    open(NOTES + "/sop.md", "w", encoding="utf-8").write("## Front page (read in full every time)\n\n"
                                                         + unit * words + "PAGE-END\n\n---\n")


def apply(path, body):
    """The write the hook ran ahead of."""
    text = open(path, encoding="utf-8").read().replace("END\n", body + "\n\nEND\n", 1)
    open(path, "w", encoding="utf-8").write(text)


def fire(path, body):
    out = edit(path, body)
    apply(path, body)
    return out


TAGS = ["[%s]" % k for k in KINDS]
method(700)   # 7,700 characters, about the real page
p = plan_file("m1", BIG.replace('- 01-02: "first ask"\n', items))
o = fire(p, "## Phase 2: next\n\n" + KINDS_LINE)
check("phase write: the page whole and the newest words; no STATE, frame or lists", o,
      lambda o: bool(o) and len(o) <= 9500 and "PAGE-END" in o and "latest ask" in o and "item 000" not in o
      and "earlier ones are in the plan" in o and "STATE-TAIL" not in o and "frame frame" not in o and "[HIGH]" not in o
      and "FRAME CHECK OWED FOR THIS PHASE (Phase 2)" in o)   # since the frame check: its ask takes the reminder's room
check("...a status edit after it adds nothing", change(p, "Text.", "Text one."), lambda o: o is None)
check("...a hand-off carries no lists and no page", fire(p, HANDOFF),
      lambda o: bool(o) and len(o) <= 3000 and "[HIGH]" not in o and "PAGE-END" not in o)
check("...the lists arrive whole with the result line", fire(p, "DATA (Phase 2): none"),
      lambda o: bool(o) and all(t in o for t in TAGS) and "(cut here; read the rest in %s" % LIB not in o and len(o) <= 9500)
check("...only once", fire(p, "DATA (Phase 3): none"), lambda o: bool(o) and "[HIGH]" not in o and "PAGE-END" not in o)
p = plan_file("m2", ONE_LINE)
o = fire(p, "## Phase 2: next")
check("an ask that had to wait is not sent beside the page", o, lambda o: bool(o) and "PAGE-END" in o and "Kinds:" not in o)
check("...it comes with the next result", fire(p, "DATA (Phase 2): none"), lambda o: bool(o) and "'Kinds: a, b'" in o)
method(1300)   # 14,300 characters: cannot go out whole
p = plan_file("m3", ONE_LINE)
o = fire(p, "## Phase 2: next")
check("a page over the limit is cut", o, lambda o: bool(o) and len(o) <= 9500 and "THE METHOD'S FRONT PAGE" in o and "PAGE-END" not in o)
check("...never rides on an ordinary edit", change(p, "Text.", "Text one."),   # the frame-check ask it left no room for does
      lambda o: bool(o) and "THE METHOD'S FRONT PAGE" not in o and "methodword" not in o and "FRAME CHECK OWED" in o)
check("...and is not recorded as shown: the next phase sends it again", edit(p, "## Phase 3: more"),
      lambda o: bool(o) and "THE METHOD'S FRONT PAGE" in o)
method(386, "page page page method ")   # 1,550 words, about 5.5 characters a word, as the real page
REAL = '- **His newest words (verbatim, dated, append-only):** ' + "; ".join('01-0%d "%s"' % (i, "an ask " * 13) for i in range(1, 6))
check("a 1,550-word page goes out whole beside the newest of the words", edit(plan_file("m4", ONE_LINE.replace(LINE_WORDS, REAL)), "## Phase 2: next\n\n" + KINDS_LINE),
      lambda o: bool(o) and len(o) <= 9500 and "PAGE-END" in o and '01-05 "' in o)
os.remove(NOTES + "/config/method-sop.md")

# fix 3: the note fires for his newest words and the frame, not for status
for i, (name, old, new) in enumerate((
        ("a done line marked", "**NOT YET.**", "**YES** (01-04)."),
        ("a finished phase's status", "PARKED.", "CLOSED."),
        ("the current question rewritten", "does it hold?", "does it last?"),
        ("open lines rewritten", "**Open lines:** real use.", "**Open lines:** none."),
        ("a new quote added to the newest words", '"latest ask"', '"latest ask"; 01-04 "newer ask"'),
        ("text added to the frame", "The job reaches real use.", "The job reaches real use.\n\nAnd stays used."))):
    check("fix 3: %s -> no note" % name, change(plan_file("f3q%d" % i, ONE_LINE), old, new), silent)
check("fix 3: a newest-words item added to a list -> no note",
      change(plan_file("f3q", LISTED), '- 01-03: "latest ask"', '- 01-03: "latest ask"\n- 01-04: "newer ask"'), silent)
for i, (name, plan, old, new, gone) in enumerate((
        ("a newest word changed", ONE_LINE, '"latest ask"', '"softer ask"', "latest ask"),
        ("the newest words line removed", ONE_LINE, LINE_WORDS + "\n", "", "latest ask"),
        ("a listed newest word removed", LISTED, '- 01-02: "first ask"\n', "", "first ask"),
        ("unquoted frame text changed", ONE_LINE, "reaches real use", "reaches a demo", "reaches real use"),
        ("his quote in a done list changed", ONE_LINE, '"lead on"', '"carry on"', "lead on"))):
    check("fix 3: %s -> named" % name, change(plan_file("f3n%d" % i, plan), old, new), noted(gone))

# ── the seven conditions, each only at its moment, on text shaped like real plans ──
ONLY = {"first": ["No separate brief"], "handoff": ["copy his ask word for word", "say in one line whether"],
        "tests": ["names the frame line it answers", "only after running it", "quick win does not close"],
        "data": ["separate verifier has checked"]}
MOMENTS = (("### HAND-OFF 2026-12-28 (build window to build window)", "handoff"), ("## LAB 4: THE TEST LADDER (LIVE)", "tests"),
           ("### The tests", "tests"), ("- DONE LINES CLOSED (Phase 1): 1, 4", "tests"),
           ("DATA (Phase 1): results/round-1.md", "data"), ("## Phase 2: next", None))


def only(want, o):
    return all((mark in (o or "")) == (kind == want) for kind, marks in ONLY.items() for mark in marks)


for i, (body, want) in enumerate(MOMENTS):
    for j, shape in enumerate((ONE_LINE, LISTED)):
        check("moment %r, shape %d: its lines only, under the limit" % (body, j), edit(plan_file("m%d_%d" % (i, j), shape), body),
              lambda o, want=want: bool(o) and o.count(ECHO) == 1 and only(want, o) and len(o) <= 9500)
check("a DONE LINES CLOSED template is not a round close", edit(plan_file("mt", ONE_LINE), "DONE LINES CLOSED (Phase N): <ids> | none"), quiet)


def session_edit(path, sid, body="a note"):
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Edit", "cwd": T, "session_id": sid,
                                         "tool_input": {"file_path": path, "old_string": "END", "new_string": body + "\nEND"}}),
                       env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    return json.loads(r.stdout)["hookSpecificOutput"].get("additionalContext", "") if r.stdout.strip() else None


p = plan_file("fw", ONE_LINE)
check("first write of a session: the echo with its line", session_edit(p, "s1"),
      lambda o: bool(o) and o.count(ECHO) == 1 and "latest ask" in o and only("first", o))
check("...the second write is quiet", session_edit(p, "s1"), lambda o: o is None)
check("...another window's first write gets it", session_edit(p, "s2"), lambda o: bool(o) and only("first", o))
check("first write with no STATE block: the ask, with the line", session_edit(plan_file("fwn"), "s1"),
      lambda o: asks(o) and "No separate brief" in o)

fails = 0
for name, out, ok in cases:
    good = bool(ok(out))
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))
shutil.rmtree(T)
print("%d of %d held" % (len(cases) - fails, len(cases)))
sys.exit(1 if fails else 0)
