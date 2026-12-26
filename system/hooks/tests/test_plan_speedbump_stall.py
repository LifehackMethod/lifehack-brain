#!/usr/bin/env python3
"""Both-ways tests of the stall brake: hook JSON piped into speedbump.sh, on a temp copy and a temp notes folder.
Usage: test_plan_speedbump_stall.py [speedbump.py to test; default the one beside this file]"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = tempfile.mkdtemp()
PLANS = T + "/notes/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
os.makedirs(LIB)
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")
shutil.copy(TARGET, LIB + "/speedbump.py")
for f in ("stall_check.py",):
    shutil.copy(HERE + "/" + f, LIB)

def rec(*values):
    return "".join("DONE LINES CLOSED (Phase %d): %s\n" % (i, v) for i, v in enumerate(values, 1))

def plan(name, ledger):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n## LEDGER\n" + ledger + "\nEND\n")
    return path

def hook(tool, **ti):
    out = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti}),
                         capture_output=True, text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=T + "/notes", KINDS_SEEN=T + "/seen.json")).stdout
    if not out.strip():
        return "silent", ""
    o = json.loads(out)["hookSpecificOutput"]
    if o.get("permissionDecision") == "deny":
        return "deny", o["permissionDecisionReason"]
    return ("nudge" if "STALL COUNT" in o["additionalContext"] else "pass"), o["additionalContext"]

def add(path):
    return hook("Edit", file_path=path, old_string="END", new_string="### Phase 9\nEND")

results = []
def check(label, got, want):
    results.append(got == want)
    print("%s  %-62s want %-6s got %s" % ("PASS" if got == want else "FAIL", label, want, got))

stalled = plan("zz-stalled", rec("1", "none", "none (lessons written: 4)"))
verdict, reason = add(stalled)
check("stalled: Edit adds a phase", verdict, "deny")
check("reason names both phases", "Phase 2 and Phase 3" in reason, True)
check("stalled: Bash append of a phase", hook("Bash", command="printf '\\n### Phase 9\\n' >> %s" % stalled)[0], "deny")
check("stalled: MultiEdit", hook("MultiEdit", file_path=stalled, edits=[{"old_string": "END", "new_string": "## PHASE 9"}])[0], "deny")
check("stalled: Write of the whole plan without the records", hook("Write", file_path=stalled, content="## Phase 9\n")[0], "deny")
check("second none added in the same write as the phase",
      hook("Edit", file_path=plan("zz-same", rec("none")), old_string="END", new_string=rec("x", "none").split("\n")[1] + "\n### Phase 3")[0], "deny")
check("OK: last phase closed a line", add(plan("zz-ok", rec("none", "none", "2")))[0], "pass")
check("OK: only one of the last two is none", add(plan("zz-ok2", rec("1, 3", "none")))[0], "pass")
check("UNKNOWN: no records", add(plan("zz-old", "lessons: many\n"))[0], "nudge")
check("UNKNOWN: one record", add(plan("zz-one", rec("none")))[0], "nudge")
check("UNKNOWN: fenced and template lines ignored",
      add(plan("zz-fence", "```\n" + rec("none", "none") + "```\nDONE LINES CLOSED (Phase 3): <ids or none>\n"))[0], "nudge")
check("UNKNOWN: same phase recorded twice", add(plan("zz-twice", rec("none") + rec("none")))[0], "nudge")

brief = "%s/zz-stalled.STALL-%s.md" % (PLANS, datetime.date.today())
body = "stuck on zz-stalled.plan.md\n## Phase 3 retro\n" + rec("1", "none", "none (lessons written: 4)").split("\n")[2] + "\n"
check("way out: Write of the brief is untouched", hook("Write", file_path=brief, content=body)[0], "silent")
check("way out: Bash heredoc brief is untouched",
      hook("Bash", command="cat > %s <<'EOF'\n%spython write\nEOF" % (brief, body))[0], "silent")
check("heredoc brief plus a real plan append is still refused",
      hook("Bash", command="cat > %s <<'EOF'\n%sEOF\nprintf '\\n## Phase 9\\n' >> %s" % (brief, body, stalled))[0], "deny")
open(brief, "w", encoding="utf-8").write(rec("1", "none").split("\n")[1] + "\n")
check("stale brief (quotes an earlier line) does not lift", add(stalled)[0], "deny")
open(brief, "w", encoding="utf-8").write(body)
check("current brief lifts the block", add(stalled)[0], "pass")
open(stalled, "a", encoding="utf-8").write("a later ledger note\n")
check("block stays lifted after other plan edits", add(stalled)[0], "pass")
open(stalled, "a", encoding="utf-8").write("DONE LINES CLOSED (Phase 4): none\n")
check("next stalled phase blocks again", add(stalled)[0], "deny")

other = plan("zz-bystander", rec("none", "none"))
check("bystander: non-phase edit of a stalled plan", hook("Edit", file_path=other, old_string="END", new_string="note")[0], "silent")
check("bystander: non-plan file", hook("Write", file_path=T + "/x.md", content="## Phase 9")[0], "silent")
check("bystander: Bash grep of a stalled plan", hook("Bash", command="grep -n '## Phase' " + other)[0], "silent")

print("%d/%d" % (sum(results), len(results)))
shutil.rmtree(T)
sys.exit(0 if all(results) else 1)
