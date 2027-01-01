#!/usr/bin/env python3
"""Both-ways tests of the data rule: hook JSON piped into speedbump.sh, on temp plans in a temp notes folder.
Usage: test_plan_speedbump_data.py [speedbump.py to test; default the one beside this file]"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = tempfile.mkdtemp()
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
os.makedirs(NOTES + "/records")
open(NOTES + "/records/result one.md", "w", encoding="utf-8").write("data\n")
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
shutil.copy(TARGET, LIB + "/speedbump.py")
for f in ("stall_check.py",):
    shutil.copy(HERE + "/" + f, LIB)


def plan(name, ledger):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n## Phase 1: start\n\n## LEDGER\n" + ledger + "\nEND\n")
    return path


def hook(tool, **ti):
    out = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti}),
                         capture_output=True, text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json")).stdout
    if not out.strip():
        return "silent", ""
    o = json.loads(out)["hookSpecificOutput"]
    if o.get("permissionDecision") == "deny":
        return "deny", o["permissionDecisionReason"]
    return ("warn" if "NO DATA LINE" in o["additionalContext"] else "pass"), o["additionalContext"]


def add(path, heading="### Phase 9: build"):
    return hook("Edit", file_path=path, old_string="END", new_string=heading + "\nEND")


def append(path, heading="### Phase 9: build"):
    return hook("Bash", command="printf '\\n%s\\n' >> '%s'" % (heading, path))


results = []
def check(label, got, want):
    results.append(got == want)
    print("%s  %-66s want %-6s got %s" % ("PASS" if got == want else "FAIL", label, want, got))


none = plan("zz-none", "DATA (Phase 1): none")
verdict, reason = add(none)
check("after none: non-DATA-RUN phase", verdict, "deny")
check("after none: Bash append", append(none)[0], "deny")
check("after none: MultiEdit", hook("MultiEdit", file_path=none, edits=[{"old_string": "END", "new_string": "## PHASE 9"}])[0], "deny")
check("after none: Write of the whole plan without the DATA line", hook("Write", file_path=none, content="## Phase 9\n")[0], "deny")
check("after none: DATA RUN only on a later new heading", add(none, "## Phase 9: build\n## Phase 10: DATA RUN")[0], "deny")
check("after none: DATA RUN phase (Edit)", add(none, "## Phase 9: DATA RUN, real job")[0], "pass")
check("after none: DATA RUN phase (Bash)", append(none, "## Phase 9: DATA RUN")[0], "pass")
check("after none: sub-heading of a phase the plan already has", add(none, "### Phase 1 audit")[0], "pass")
check("same write records none and adds a phase",
      add(plan("zz-same", ""), "DATA (Phase 1): none\n## Phase 2")[0], "deny")
check("last DATA line wins: file then none",
      add(plan("zz-last", "DATA (Phase 1): records/result one.md\nDATA (Phase 2): none"))[0], "deny")

missing = plan("zz-missing", "DATA (Phase 1): records/nope.md")
verdict_m, reason_m = add(missing)
check("missing file: phase blocked", verdict_m, "deny")
check("missing file: reason shows where it looked", NOTES + "/records/nope.md" in reason_m, True)
check("missing file: DATA RUN phase allowed", add(missing, "## Phase 9: DATA RUN")[0], "pass")
check("a folder is not a result file", add(plan("zz-dir", "DATA (Phase 1): records"))[0], "deny")

for i, value in enumerate(("records/result one.md", "`records/result one.md`", NOTES + "/records/result one.md",
                           "records/result one.md (12 rows)", "[r](records/result one.md)")):
    p = plan("zz-file%d" % i, "- DATA (Phase 1): " + value)
    check("existing file allows any phase: %s" % value.replace(NOTES, "<notes>"), add(p)[0], "pass")

for label, reply in (("none", reason), ("missing", reason_m)):
    check("%s reason names DATA RUN and the DATA line edit" % label,
          "DATA RUN" in reply and "DATA (Phase 1): <path" in reply, True)

way = plan("zz-way", "DATA (Phase 1): none")
check("way out: Edit of the DATA line is untouched",
      hook("Edit", file_path=way, old_string="DATA (Phase 1): none", new_string="DATA (Phase 1): records/result one.md")[0], "silent")
check("way out: Bash write of a DATA line is untouched",
      hook("Bash", command="printf '\\nDATA (Phase 1): records/result one.md\\n' >> '%s'" % way)[0], "silent")
check("way out: Write adding only a DATA line is untouched",
      hook("Write", file_path=way, content=open(way, encoding="utf-8").read() + "DATA (Phase 2): none\n")[0], "silent")
open(way, "a", encoding="utf-8").write("DATA (Phase 1): records/result one.md\n")
check("way out taken: the phase now goes in", add(way)[0], "pass")

old = plan("zz-old", "no records")
check("old plan, no DATA lines: warn, not block", add(old)[0], "warn")
check("old plan: Bash append warns", append(old)[0], "warn")
check("fenced and template DATA lines ignored",
      add(plan("zz-fence", "```\nDATA (Phase 1): none\n```\nDATA (Phase 1): <result file> | none"))[0], "warn")
check("reminder is two lines", len(add(plan("zz-two", "DATA (Phase 1): records/result one.md\n"
      "DONE LINES CLOSED (Phase 1): 1\nDONE LINES CLOSED (Phase 2): 2"))[1].splitlines()), 2)

st = plan("zz-stall", "DATA (Phase 1): records/result one.md\nDONE LINES CLOSED (Phase 1): none\nDONE LINES CLOSED (Phase 2): none")
v, r = add(st)
check("stall never blocks with good data", v != "deny" and "STALL STOP" not in r, True)
brief = "%s/zz-stall.STALL-%s.md" % (PLANS, datetime.date.today())
check("a stall brief write is still untouched", hook("Write", file_path=brief, content="DONE LINES CLOSED (Phase 2): none\n## Phase 3")[0], "silent")

# DATA FIRST: the third design since the last real result
shutil.copy(HERE + "/kinds.py", LIB)   # read for the phase labels; the cases above run without it
LONG = "word " * 320   # a designed phase; a short one is a roadmap line


def designs(name, body):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "\nEND\n")
    return path


def ph(label, title="x"):
    return "## Phase %s: %s\n%s\n" % (label, title, LONG)


def first(answer):
    return answer[0] == "deny" and answer[1].startswith("DATA FIRST:")


def third(path, heading="## Phase Z: next"):
    return first(add(path, heading))


two = designs("zz-d2", ph("A") + ph("B"))
check("two designs, then a third (Edit): refused", third(two), True)
check("...by Bash append", first(append(two, "## Phase C: three")), True)
check("...by Write of the whole plan",
      first(hook("Write", file_path=two, content=open(two, encoding="utf-8").read() + "## Phase C: three\n")), True)
check("...replacing one design with the next still counts",
      first(hook("Edit", file_path=two, old_string="## Phase B: x", new_string="## Phase C: instead")), True)
check("a second design is allowed", third(designs("zz-d1", ph("A"))), False)
check("one write laying out several phases is one design",
      third(designs("zz-w1", ph("A")), "## Phase B: x\n## Phase C: y\n## Phase D: z"), False)
roadmap = designs("zz-road", "## Phase 1: a\nrough\n## Phase 2: b\nrough\n## Phase 3: c\nrough")
check("a roadmap already there is one design", third(roadmap), False)
check("...and one more design after it makes the third",
      third(designs("zz-road2", "## Phase 1: a\n## Phase 2: b\n## LEDGER\nx\n" + ph("3"))), True)
check("rough phases split by another section are two",
      third(designs("zz-split", "## Phase 1: a\n## NOTES\nx\n## Phase 2: b")), True)
check("DATA RUN heading allowed as third", third(two, "## Phase C: DATA RUN, real job"), False)
onerun = designs("zz-run1", ph("A") + ph("B", "DATA RUN"))
check("one open DATA RUN is not a design", third(onerun), False)
check("a second DATA RUN while one is open counts", third(designs("zz-run2", ph("A") + ph("B", "DATA RUN") + ph("C")),
      "## Phase D: DATA RUN, again"), True)
check("...a second unrun one already there counts as a design",
      third(designs("zz-run3", ph("A") + ph("B", "DATA RUN") + ph("C", "DATA RUN"))), True)
check("...the reason names the open one", "Phase B is already an open DATA RUN" in
      add(designs("zz-run4", ph("A") + ph("C") + ph("B", "DATA RUN")), "## Phase D: DATA RUN")[1], True)
check("a DATA RUN with its DATA line leaves room for the next",
      third(designs("zz-run5", ph("A") + ph("B", "DATA RUN") + "DATA (Phase B): none\n" + ph("C")),
            "## Phase D: DATA RUN"), False)
real = ph("A") + ph("B") + "DATA (Phase B): records/result one.md\n"
check("a real DATA line resets the count", third(designs("zz-reset", real)), False)
check("...second design after it allowed", third(designs("zz-reset2", real + ph("C"))), False)
check("...third design after it refused", third(designs("zz-reset3", real + ph("C") + ph("D"))), True)
check("a write recording a new real result is not refused",
      third(two, "DATA (Phase B): records/result one.md\n## Phase C: x"), False)
ledger = designs("zz-ledger", ph("A") + ph("B") + ph("C") + "## LEDGER\nDATA (Phase A): records/result one.md")
check("DATA line in a ledger counts from its phase's heading",
      first(hook("Edit", file_path=ledger, old_string="## LEDGER", new_string="## Phase D: four\n## LEDGER")), True)
for label, value in (("none", "none"), ("a missing file", "records/nope.md")):
    p = designs("zz-nr" + label[0], ph("A") + ph("B") + "DATA (Phase B): " + value)
    check("DATA line with %s does not reset" % label, third(p), True)
letters = designs("zz-letter", ph("B") + ph("B2"))
check("letter-number headings count", third(letters, "## PHASE B3: three"), True)
check("a sub-heading of a held phase is not a new design", third(letters, "### Phase B2 audit"), False)
many = designs("zz-many", ph("A") + ph("B") + ph("C") + ph("D"))
check("already past three: an ordinary edit is untouched",
      hook("Edit", file_path=many, old_string="END", new_string="note")[0], "silent")
check("...the next new design is refused", third(many), True)
check("fenced headings do not count",
      third(designs("zz-fh", "```\n" + ph("A") + ph("B") + "```\n" + ph("C"))), False)

check("bystander: non-heading edit of a none plan", hook("Edit", file_path=none, old_string="END", new_string="note")[0], "silent")
check("bystander: non-plan file", hook("Write", file_path=T + "/x.md", content="## Phase 9")[0], "silent")
check("bystander: Bash grep of a none plan", hook("Bash", command="grep -n '## Phase' '%s'" % none)[0], "silent")
broken = open(LIB + "/speedbump.py", encoding="utf-8").read()
assert "def data_lines(text):\n" in broken or "data_lines" not in broken
open(LIB + "/speedbump.py", "w", encoding="utf-8").write(broken.replace("def data_lines(text):\n", "def data_lines(text):\n    raise ValueError('boom')\n"))
check("error in the data check fails open (Edit let through)", add(none)[0], "pass")
check("the error is logged", "data\terror" in open(T + "/log", encoding="utf-8").read(), True)

open(LIB + "/speedbump.py", "w", encoding="utf-8").write(broken.replace("def designs_since_data(text):\n", "def designs_since_data(text):\n    raise ValueError('boom')\n"))
check("error in the design count fails open", third(two, "## Phase C: three"), False)
check("that error is logged", "datafirst\terror" in open(T + "/log", encoding="utf-8").read(), True)

print("%d/%d" % (sum(results), len(results)))
shutil.rmtree(T)
sys.exit(0 if all(results) else 1)
