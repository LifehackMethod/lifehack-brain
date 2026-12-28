#!/usr/bin/env python3
"""Both-ways tests of the frame + STATE ask, echo and append-only note, through the real hook: speedbump.sh on temp plans.
Usage: test_plan_speedbump_anchor.py [speedbump.py to test; default the one beside this file]"""
import json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = tempfile.mkdtemp()
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
shutil.copy(TARGET, LIB + "/speedbump.py")
for f in ("stall_check.py", "kinds.py",):
    shutil.copy(HERE + "/" + f, LIB)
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
ANCHOR = "## THE PLAN'S FRAME\n\n2026-12-28: \"make it lighter\"\n\n### STATE\n\nthe open line\n\n"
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
quiet = lambda o: not o or (ASK not in o and ECHO not in o)

TRIGGERS = (("a phase", "## Phase 2: next"), ("a LAB heading", "## LAB 2: try"), ("a ROUND heading", "### ROUND 3"),
            ("a DATA line", DATA), ("a HAND-OFF heading", HANDOFF))
for i, (name, body) in enumerate(TRIGGERS):
    check("no anchor: %s -> the ask" % name, edit(plan_file("no%d" % i), body), asks)
    check("anchor: %s -> the echo, once" % name, edit(plan_file("yes%d" % i, ANCHOR), body), echoes)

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
long = "## FRAME\n\n" + " ".join("w%d" % i for i in range(600)) + "\n\n### STATE\n\n" + " ".join("s%d" % i for i in range(600)) + "\n\n"
check("a long frame and STATE share the 250 words", edit(plan_file("long", long), DATA),
      lambda o: "w122" in o and "w123" not in o and "s122" in o and "s123" not in o and o.count("(cut here; read the rest in ") == 2)
check("the echo stops at the next heading", edit(plan_file("stop", ANCHOR + "## Elsewhere\n\nsecret-line\n\n"), DATA),
      lambda o: echoes(o) and "secret-line" not in o)
check("Write tool adding frame, STATE and a phase -> echo",
      hook("Write", file_path=PLANS + "/w.plan.md", content="# t\n\n" + ANCHOR + "## Phase 1: go\n"), echoes)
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

WHEN = {"handoff": "a gap with no change entry is a drift flag", "tests": "never on a prediction",
        "data": "including those that didn't move"}
for body, want in ((HANDOFF, "handoff"), ("## LAB 2: try", "tests"), ("### ROUND 3", "tests"), ("### The tests", "tests"),
                   (DATA, "data"), ("## Phase 2: next", None)):
    check("condition with %r: %s only" % (body, want), edit(plan_file("c%d" % len(cases), ANCHOR), body),
          lambda o, want=want: echoes(o) and all((v in o) == (k == want) for k, v in WHEN.items()))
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
check("Bash append -> no note", hook("Bash", command="echo 'a note' >> '%s'" % plan_file("a10", HIS)), silent)
check("the note never blocks", raw_edit(plan_file("a11", HIS), "make it lighter", "x"),
      lambda r: r[0] == 0 and CHANGED in r[1] and "permissionDecision" not in r[1])

fails = 0
for name, out, ok in cases:
    good = bool(ok(out))
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))
shutil.rmtree(T)
print("%d of %d held" % (len(cases) - fails, len(cases)))
sys.exit(1 if fails else 0)
