#!/usr/bin/env python3
"""Tests of the stop list in the new-phase check and of the self-made check-in flag, through the real hook:
speedbump.sh on temp plans and a temp SOP. Usage: test_plan_speedbump_stops.py"""
import json, os, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
T = tempfile.mkdtemp()
os.makedirs(T + "/data-first.json")   # these cases stack phase writes: DATA FIRST's count cannot be kept, so stays 0
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
for f in ("speedbump.py", "stall_check.py", "kinds.py", "frame_check.py"):
    shutil.copy(HERE + "/" + f, LIB)
shutil.copytree(HERE + "/reader", LIB + "/reader")
shutil.copytree(HERE + "/lists", LIB + "/lists")
SOP = NOTES + "/records/method.md"
os.makedirs(os.path.dirname(SOP))
os.makedirs(NOTES + "/config")
open(NOTES + "/config/method-sop.md", "w", encoding="utf-8").write("records/method.md\n")
FLAG = "this plan line adds a stop for Enver"
LINE = "Front page check:"
ITEM = "**7. Who decides.** STOP-MARK only these stop."
FALLBACK = "Stops for the person exist only for: (1) a clash with the frame"


def sop(*paras):
    open(SOP, "w", encoding="utf-8").write("# sop\n\n## Front page (read in full every time)\n\n" + "\n\n".join(paras) + "\n\n---\n\nAFTER\n")


def plan(name, body=""):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "\nEND\n")
    return path


def hook(tool, call_id=None, /, **ti):
    """(permissionDecision or None, text)"""
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti, "tool_use_id": call_id}),
                       capture_output=True, text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
    return o.get("permissionDecision"), o.get("additionalContext", o.get("permissionDecisionReason", ""))


def edit(path, text):
    return hook("Edit", file_path=path, old_string="END", new_string=text + "\nEND")


def log():
    return open(T + "/log", encoding="utf-8").read() if os.path.exists(T + "/log") else ""


fails = total = 0
def check(name, good):
    global fails, total
    total += 1
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))


sop("**1. Real thing.** name it.", ITEM, "**Aim at the knee:** NOT-PART")

# firing: one per pattern family
p = plan("fire")
for text in ("Round 2 starts after his look at the small round.",
             "Then Enver\u2019s look.",
             "Stop here for the person's look.",
             "Send the page for his approval.",
             "Round 3 waits on Enver.",
             "Holding until his reply.",
             "Check-in with Enver after round 1.",
             "Enver reviews before the large round.",
             "The choice of layout is his call.",
             "Do not stop early; wait for him."):
    d, t = edit(p, text)
    check("fires: %s" % text, FLAG in t and "\u00ab%s\u00bb" % text in t and d is None)
d, t = edit(p, "- wait for his go")
check("the message carries the live item 7 only, with no new phase", "STOP-MARK" in t and "NOT-PART" not in t and "SPEED BUMP (" not in t
      and "pause and ask the coordinator, never Enver" in t)

# not firing
for name, text in (("approved at the lock", "His look after round 1 (approved at the lock)."),
                   ("Enver approved", "Wait for his go: Enver approved this check-in."),
                   ("his word", "Push waits for his go, per his word."),
                   ("RULING", "RULING (Enver): his look comes after the small round."),
                   ("Enver quote", 'Enver: "I want his look after round 1"'),
                   ("quoted ruling", '"wait for him before the push" (Enver, 2026-12-26)'),
                   ("quoting the speed bump", "PLAN SPEED BUMP: this plan line adds a stop for Enver: his look"),
                   ("code fence", "```\nwait for his go\n```"),
                   ("look at the logs", "Look at the logs, then continue."),
                   ("the reader looks", "After each round the reader looks and this look is logged."),
                   ("negated", "Do not wait for him; start round 2 without waiting on Enver.")):
    check("quiet: %s" % name, edit(plan("quiet", ""), text)[1] == "")

old = plan("old", "his look after the small round\n")
check("quiet: the phrase only in old content (Edit)", edit(old, "a plain note")[1] == "")
check("quiet: the phrase only in old content (Write)", hook("Write", file_path=old, content="# t\n\nhis look after the small round\n\nmore\nEND\n")[1] == "")
check("quiet: a line removed", hook("Edit", file_path=old, old_string="his look after the small round", new_string="next round starts")[1] == "")
check("quiet: an edit inside an existing fence", hook("Edit", file_path=plan("f", "```\nX\n```\n"), old_string="X", new_string="wait for him")[1] == "")
check("quiet: a non-plan file", edit(NOTES + "/notes.md", "wait for him")[1] == "")
t = hook("Write", file_path=PLANS + "/new.plan.md", content="# t\nwait for him\nhis call\nfor his yes\n")[1]
check("at most once per write (first line named)", t.count(FLAG) == 1 and "\u00abwait for him\u00bb" in t)
t = hook("MultiEdit", file_path=plan("multi"), edits=[{"old_string": "END", "new_string": "his call\nEND"}])[1]
check("MultiEdit fires", FLAG in t)
t = edit(plan("trim"), "wait for him " + "x" * 400)[1]
check("the quoted line is trimmed to 200 characters", "x" * 187 + "\u00bb" in t and "x" * 188 not in t)

b = plan("bash")
check("Bash heredoc fires", FLAG in hook("Bash", command="cat >> '%s' <<'E'\nwait for his go\nE" % b)[1])
check("Bash printf fires", FLAG in hook("Bash", command="printf '\\nhis look next\\n' >> '%s'" % b)[1])
check("Bash variable target fires", FLAG in hook("Bash", command="P='%s'; echo 'wait for him' >> \"$P\"" % b)[1])
check("Bash sed removing the line is quiet", hook("Bash", command="sed -i '' 's/wait for him/go/' '%s'" % b)[1] == "")
check("Bash grep of a plan is quiet", hook("Bash", command="grep 'wait for him' '%s'" % b)[1] == "")
check("Bash heredoc into another file is quiet", hook("Bash", command="cat '%s'; cat > /tmp/o.md <<'E'\nwait for him\nE" % b)[1] == "")

x = plan("deny", "DATA (Phase 1): none")
d, t = edit(x, "## Phase 2: go\nwait for him")
check("a refused write gets no flag", d == "deny" and FLAG not in t)

# records are not plan steps
LIVE = ("- 2026-12-26 17:2x: on Enver's word in this window (...), pushed and read back from GitHub: ... "
        "Not done: the settings cleanup (waits on his V2 window restart).")
r = plan("rec")
check("quiet: the live ledger line, appended with tee -a to two files",
      hook("Bash", command='echo "%s" | tee -a \'%s\' >> %s/other.md' % (LIVE, r, T))[1] == "")
check("quiet: the live ledger line (Edit)", edit(r, LIVE)[1] == "")
for text in ("2026-12-26 wait for him", "* 2026-12-26: waits on his restart"):
    check("quiet: dated line: %s" % text, edit(plan("rec"), text)[1] == "")
for word in ("on Enver's word", "Enver\u2019s word", "on his word"):
    check("quiet: approval: %s" % word, edit(plan("rec"), "Push waits for his go, %s." % word)[1] == "")
for head in ("LEDGER", "The story", "Log", "RULINGS"):
    check("quiet: under a %s heading (Edit)" % head, edit(plan("rec", "## %s\n\n### today\n" % head), "wait for him")[1] == "")
    q = plan("rec", "## %s\n" % head)
    check("quiet: appended under a %s heading (Bash)" % head, hook("Bash", command="echo 'wait for him' >> '%s'" % q)[1] == "")
check("fires: after a record section ends", FLAG in edit(plan("rec", "## LEDGER\nx\n## Steps\n"), "wait for him")[1])
check("fires: a phase whose title holds the word log", FLAG in edit(plan("rec", "## Phase 1: the log reader\n"), "wait for him")[1])
STEP = "Phase 2 waits for his look after the small round."
check("fires: a plain plan step", FLAG in edit(plan("rec"), STEP)[1])
one, two = plan("one"), plan("two")
t = hook("Bash", command="echo '%s' | tee -a '%s' >> '%s'" % (STEP, one, two))[1]
check("one flag when the command writes two plans", t.count(FLAG) == 1)
call = dict(command="echo '%s' >> '%s'" % (STEP, one))
first, second = hook("Bash", "toolu_1", **call)[1], hook("Bash", "toolu_1", **call)[1]
check("one flag per tool call when the hook runs twice on it", first.count(FLAG) == 1 and second == "")
check("the next tool call is flagged again", FLAG in hook("Bash", "toolu_2", **call)[1])

# (A) the new-phase check
a = plan("a")
edit(a, "## Phase 1: go")
d, t = edit(a, "## Phase 2: next")
check("new-phase check carries the live item 7 inline, no pointer", LINE in t and "STOP-MARK" in t and "NOT-PART" not in t and SOP not in t and d is None)
d, t = edit(a, "## Phase 3: more\nthen his look")
check("check and flag together, flag once", LINE in t and t.count(FLAG) == 1)
sop("**1. Real thing.** " + "word " * 800, ITEM)
check("a first page cut before item 7 still carries it", "STOP-MARK" in edit(plan("cut"), "## Phase 1: go")[1])
check("...and the log holds no fallback so far", "fallback" not in log())
sop("**1. Real thing.** name it.")
edit(a, "## Phase 4: go")   # the changed page is sent again first
t = edit(a, "## Phase 5: go")[1]
check("item 7 missing: the fallback list is sent", LINE in t and FALLBACK in t)
check("...and the fallback is logged", "stoplist\tfallback" in log())
check("the flag uses the fallback too", FALLBACK in edit(plan("fb"), "wait for him")[1])

shutil.rmtree(T)
print("%d of %d held" % (total - fails, total))
sys.exit(1 if fails else 0)
