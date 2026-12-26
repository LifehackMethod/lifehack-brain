#!/usr/bin/env python3
"""Both-ways tests of the known-mistakes delivery (kinds.py), through the real hook: speedbump.sh on temp plans.
Usage: test_plan_speedbump_kinds.py [speedbump.py to test; default the one beside this file]"""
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


JOB = "## Phase {n}: build the nightly backup check\n\nA scheduled job: add a row to jobs.md, run it through launchd every night."
CLEAN = "## Phase {n}: clean up old copies\n\nMove the .bak files out of the repo into an archive folder, then delete the rest."
UNKNOWN = "## Phase {n}: write the dashboard\n\nDraw the spending chart and the legend."
MIXED = "## Phase {n}: nightly cleanup job\n\nA scheduled job, run by launchd, that deletes old .bak files and archives the rest."
MENTION = "## Phase {n}: write the report\n\nThe report mentions a cron line once, and a daily summary that is archived."
GENERIC = "## Phase {n}: canon pass\n\nArchive the old draft, delete the duplicate notes, keep the daily log, and schedule the review."
CONTAINER = "## THE PHASES\n\nA scheduled job row in jobs.md, run by launchd."
J = lambda n: JOB.format(n=n)

cases = [
    ("scheduled job phase -> its list only", edit(PLAN, J(2)), lambda o: o and "(scheduled-job)" in o and "(cleanup-migration)" not in o),
    ("cleanup phase -> its list only", edit(PLAN, CLEAN.format(n=3)), lambda o: o and "(cleanup-migration)" in o and "(scheduled-job)" not in o),
    ("unknown kind -> no list (reminder only)", edit(PLAN, UNKNOWN.format(n=4)), lambda o: o and "SPEED BUMP" in o and "KNOWN MISTAKES" not in o),
    ("passing mentions -> no list", edit(PLAN, MENTION.format(n=5)), lambda o: o and "KNOWN MISTAKES" not in o),
    ("generic words (archive, delete, daily, schedule) -> no list", edit(PLAN, GENERIC.format(n=6)), lambda o: o and "KNOWN MISTAKES" not in o),
    ("a container heading is not a phase -> no list", edit(PLAN, "## Phase 7: start\n\n" + CONTAINER), lambda o: o is None or "KNOWN MISTAKES" not in o),
    ("non-plan write of a job phase -> nothing fires", edit(NOTPLAN, J(8)), lambda o: o is None),
    ("plan write with no new phase -> nothing fires", hook("Edit", file_path=PLAN, old_string="END", new_string="a nightly cron job in jobs.md\nEND"), lambda o: o is None),
    ("Bash heredoc adding a job phase -> its list", hook("Bash", command="cat >> '%s' <<'E'\n%s\nE" % (PLAN, J(9))), lambda o: o and "(scheduled-job)" in o),
    ("Write tool, cleanup phase -> its list", hook("Write", file_path=PLAN, content="# t\n\n## Phase 1: start\n\n" + CLEAN.format(n=10) + "\n"), lambda o: o and "(cleanup-migration)" in o),
    ("full-plan Write adding a chart phase, with a cleanup phase above it already in the plan -> no list",
     (open(PLAN, "w", encoding="utf-8").write("# t\n\n## Phase 1: start\n\n" + CLEAN.format(n=11) + "\n\nEND\n"),
      hook("Write", file_path=PLAN, content="# t\n\n## Phase 1: start\n\n" + CLEAN.format(n=11) + "\n\n" + UNKNOWN.format(n=12) + "\n"))[1],
     lambda o: o and "KNOWN MISTAKES" not in o),
    ("the same job phase again -> no second list", edit(PLAN, J(2)), lambda o: o and "KNOWN MISTAKES" not in o),
    ("phase 2 retitled -> no second list", edit(PLAN, J(2).replace("nightly backup check", "backup check, renamed")), lambda o: o and "KNOWN MISTAKES" not in o),
    ("the list is short (under 450 words added)", edit(PLAN, J(13)), lambda o: o and "KNOWN MISTAKES" in o and len(o.split("KNOWN MISTAKES", 1)[1].split()) < 450),
]
fails = 0
for name, out, ok in cases:
    good = bool(ok(out))
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))
print("MIXED (job + cleanup words) ->", "list: " + re.search(r"build kind \((\S+)\)", out).group(1) if (out := edit(PLAN, MIXED.format(n=14))) and "KNOWN MISTAKES" in out else "no list")
shutil.rmtree(T)
print("%d of %d held" % (len(cases) - fails, len(cases)))
sys.exit(1 if fails else 0)
