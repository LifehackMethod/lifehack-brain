#!/usr/bin/env python3
"""Tests of the method front-page delivery (kinds.front), through the real hook: speedbump.sh on temp plans and a temp SOP.
Usage: test_plan_speedbump_frontpage.py"""
import json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
T = tempfile.mkdtemp()
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
shutil.copy(HERE + "/speedbump.py", LIB + "/speedbump.py")
for f in ("stall_check.py", "kinds.py",):
    shutil.copy(HERE + "/" + f, LIB)
shutil.copytree(HERE + "/lists", LIB + "/lists")
SOP = NOTES + "/records/method.md"
os.makedirs(os.path.dirname(SOP))
POINTER = NOTES + "/config/method-sop.md"
os.makedirs(os.path.dirname(POINTER))
with open(POINTER, "w", encoding="utf-8") as fh:
    fh.write("# the method document\n" + os.path.relpath(SOP, NOTES) + "\n")
PAGE = "THE METHOD'S FRONT PAGE"
LINE = "Front page check:"


def sop(body):
    open(SOP, "w", encoding="utf-8").write("# sop\n\n" + body + "\n\n---\n\nAFTER THE PAGE\n")


def plan(name, ledger=""):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + ledger + "\nEND\n")
    return path


def hook(tool, **ti):
    """(permissionDecision or None, text, exit code)"""
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti}),
                       capture_output=True, text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    o = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
    return o.get("permissionDecision"), o.get("additionalContext", o.get("permissionDecisionReason", "")), r.returncode


def add(path, heading):
    """Fire the hook for an edit adding the heading, then apply the edit, as the tool would."""
    out = hook("Edit", file_path=path, old_string="END", new_string=heading + "\n\nEND")
    if not out[0]:
        text = open(path, encoding="utf-8").read().replace("END", heading + "\n\nEND", 1)
        open(path, "w", encoding="utf-8").write(text)
    return out


fails = total = 0
def check(name, good):
    global fails, total
    total += 1
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))


sop("## Front page (read in full every time)\n\nMARK-ONE name the real thing.")
a = plan("a")
d, t, rc = add(a, "## Phase 1: start")
check("first plan write attaches the page, no block, exit 0", PAGE in t and "MARK-ONE" in t and d is None and rc == 0)
check("the page stops at the --- line; reminder kept", "AFTER THE PAGE" not in t and "SPEED BUMP" in t and LINE not in t)
t = hook("Edit", file_path=a, old_string="END", new_string="a note\nEND")[1]
check("second write with no new phase -> nothing", t == "")
t = add(a, "## Phase 2: next")[1]
check("new phase -> the one line only", t.count(LINE) == 1 and PAGE not in t and "MARK-ONE" not in t)
t = hook("Edit", file_path=a, old_string="END", new_string="## Phase 2: retitled\nEND")[1]
check("same phase again -> nothing added", LINE not in t and PAGE not in t)
t = hook("Edit", file_path=a, old_string="END", new_string="## Phase 3: more\nEND")[1]
u = hook("Edit", file_path=a, old_string="END", new_string="## Phase 3: more\nEND")[1]
check("the line comes once per phase", LINE in t and LINE not in u)
b = plan("b")
t = hook("Bash", command="printf '\\n## Phase 1: go\\n' >> '%s'" % b)[1]
check("another plan gets its own page (Bash)", PAGE in t)
sop("## Front page (read in full every time)\n\nMARK-TWO edited.")
t = hook("Write", file_path=plan("c"), content="# t\n\n## Phase 1: go\n")[1]
check("SOP edits flow through (read live; Write tool)", "MARK-TWO" in t and "MARK-ONE" not in t)
sop("## Front page (read in full every time)\n\n" + "\n".join(["word " * 50] * 50))
t = add(plan("long"), "## Phase 1: go")[1]
t = t.split("Name this phase's build kinds")[0]   # the kinds ask follows the page and is not part of it
check("a long page is cut near 1400 words", "cut here" in t and 1350 < len(t.split()) < 1500)
sop("## Something else\n\nnothing")
m = plan("m")
d, t, rc = add(m, "## Phase 1: go")
check("missing section -> pointer line, no block, exit 0", SOP in t and PAGE not in t and "SPEED BUMP" in t and d is None and rc == 0)
os.remove(SOP)
d, t, rc = add(m, "## Phase 2: go")
check("missing SOP file -> pointer line, no block", SOP in t and d is None and rc == 0)
sop("## Front page (read in full every time)\n\nMARK-BACK")
check("the page arrives once the section is back", "MARK-BACK" in add(m, "## Phase 3: go")[1])
x = plan("x", "DATA (Phase 1): none")
d, t, rc = add(x, "## Phase 2: go")
check("a refused write gets no page", d == "deny" and PAGE not in t)
check("...and the page still comes on the allowed retry", PAGE in add(x, "## Phase 2: DATA RUN")[1])
os.remove(POINTER)
d, t, rc = add(plan("nopointer"), "## Phase 1: go")
check("no method document named: reminder only, nothing about it", "SPEED BUMP" in t and PAGE not in t and "front page" not in t.lower() and rc == 0)
r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": "Write", "cwd": T, "tool_input": {"file_path": PLANS + "/n.plan.md", "content": "## Phase 1: go\n"}}),
                   capture_output=True, text=True, env=dict(os.environ, HOME=T + "/empty", LIFEHACK_ROOT="", SPEEDBUMP_LOG=T + "/log"))
check("no notes folder set: silent, exit 0", r.stdout == "" and r.returncode == 0)
shutil.rmtree(T)
print("%d of %d held" % (total - fails, total))
sys.exit(1 if fails else 0)
