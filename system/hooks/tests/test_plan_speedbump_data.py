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

# DATA FIRST: the third phase-adding write since the last real result, counted as the writes happen
shutil.copy(HERE + "/kinds.py", LIB)   # read for the phase labels; the cases above run without it
STATE = T + "/data-first.json"


def fresh(name, body=""):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "\nEND\n")
    return path


def write(path, text, tool="Edit"):
    """The hook's answer to adding `text` before END; the plan is changed only when it is not refused."""
    held = open(path, encoding="utf-8").read()
    if tool == "Bash":
        after = held + text + "\n"
        answer = hook("Bash", command="printf '\\n%%s\\n' '%s' >> '%s'" % (text.replace("\n", "' '"), path))
    else:
        after = held.replace("END", text + "\nEND")
        answer = (hook("Write", file_path=path, content=after) if tool == "Write"
                  else hook("Edit", file_path=path, old_string="END", new_string=text + "\nEND"))
    if answer[0] != "deny":
        open(path, "w", encoding="utf-8").write(after)
    return answer


def refused(path, text, tool="Edit"):
    answer = write(path, text, tool)
    return answer[0] == "deny" and answer[1].startswith("DATA FIRST:")


def count(path):
    return json.load(open(STATE, encoding="utf-8")).get(os.path.realpath(path), {}).get("designs", 0)


for tool in ("Edit", "Write", "Bash"):
    p = fresh("zz-three" + tool)
    got = [refused(p, "## Phase %s: x" % x, tool) for x in "ABC"]
    check("three phase-adding writes, third refused (%s)" % tool, got, [False, False, True])
check("...refused again on retry, count stays 2", (refused(p, "## Phase C: x"), count(p)), (True, 2))
p = fresh("zz-road")
check("one write of five roadmap phases counts 1",
      (refused(p, "\n".join("## Phase %d: r" % i for i in range(1, 6))), count(p)), (False, 1))
p = fresh("zz-old", "## Phase A: a\n## Phase B: b\n## Phase C: c\n## Phase D: d")
check("history never counts: state missing is 0", (refused(p, "## Phase E: e"), count(p)), (False, 1))
check("an ordinary edit or a retitle counts nothing", (refused(p, "a note\n## Phase E: e again"), count(p)), (False, 1))
write(p, "## Phase F: f")
check("a real DATA line resets", (refused(p, "DATA (Phase F): records/result one.md"), count(p)), (False, 0))
check("...two more designs, then the third refused",
      [refused(p, "## Phase %s: x" % x) for x in "GHI"], [False, False, True])
p = fresh("zz-reset-bash")
write(p, "## Phase A: a"); write(p, "## Phase B: b")
write(p, "DATA (Phase B): records/result one.md", "Bash")
check("a real DATA line by Bash resets", count(p), 0)
for label, value in (("none", "none"), ("a missing file", "records/nope.md")):
    p = fresh("zz-nr" + label[0])
    write(p, "## Phase A: a"); write(p, "## Phase B: b"); write(p, "DATA (Phase B): " + value)
    check("DATA line with %s does not reset" % label, refused(p, "## Phase C: c"), True)
p = fresh("zz-run")
write(p, "## Phase A: a")
check("one DATA RUN is free", (refused(p, "## Phase B: DATA RUN"), count(p)), (False, 1))
check("a second unrun DATA RUN counts", (refused(p, "## Phase C: DATA RUN"), count(p)), (False, 2))
answer = write(p, "## Phase D: DATA RUN")
check("...a third design that way is refused, naming the open one",
      answer[0] == "deny" and "Phase B is already an open DATA RUN" in answer[1], True)
p = fresh("zz-run2")
write(p, "## Phase A: a"); write(p, "## Phase B: DATA RUN"); write(p, "DATA (Phase B): none"); write(p, "## Phase C: c")
check("a DATA RUN with its DATA line leaves room for the next", refused(p, "## Phase D: DATA RUN"), False)
p = fresh("zz-letter")
check("letter-number headings count",
      [refused(p, "## PHASE %s: x" % x) for x in ("B", "B2", "B3")], [False, False, True])
open(STATE, "w", encoding="utf-8").write("not json")
p = fresh("zz-unread", "## Phase A: a")
check("unreadable state is 0", (refused(p, "## Phase B: b"), count(p)), (False, 1))

check("bystander: non-heading edit of a none plan", hook("Edit", file_path=none, old_string="END", new_string="note")[0], "silent")
check("bystander: non-plan file", hook("Write", file_path=T + "/x.md", content="## Phase 9")[0], "silent")
check("bystander: Bash grep of a none plan", hook("Bash", command="grep -n '## Phase' '%s'" % none)[0], "silent")
broken = open(LIB + "/speedbump.py", encoding="utf-8").read()
assert "def data_lines(text):\n" in broken or "data_lines" not in broken
open(LIB + "/speedbump.py", "w", encoding="utf-8").write(broken.replace("def data_lines(text):\n", "def data_lines(text):\n    raise ValueError('boom')\n"))
check("error in the data check fails open (Edit let through)", add(none)[0], "pass")
check("the error is logged", "data\terror" in open(T + "/log", encoding="utf-8").read(), True)

p = fresh("zz-boom")
write(p, "## Phase A: a"); write(p, "## Phase B: b")
open(LIB + "/speedbump.py", "w", encoding="utf-8").write(broken.replace("def phase_heads(text):\n", "def phase_heads(text):\n    raise ValueError('boom')\n"))
check("error in the design count fails open", refused(p, "## Phase C: c"), False)
check("that error is logged", "datafirst\terror" in open(T + "/log", encoding="utf-8").read(), True)

print("%d/%d" % (sum(results), len(results)))
shutil.rmtree(T)
sys.exit(0 if all(results) else 1)
