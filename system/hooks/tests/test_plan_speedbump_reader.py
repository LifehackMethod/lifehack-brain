#!/usr/bin/env python3
"""Both-ways tests of the auto reader line, through the real hook: plan_speedbump.sh on temp plans.
Usage: test_plan_speedbump_reader.py [speedbump.py to test; default the one beside this file]"""
import json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = os.path.realpath(tempfile.mkdtemp())
NOTES = T + "/My Notes"
PLANS = NOTES + "/plans"
os.makedirs(PLANS)
LIB = T + "/plugin/system/hooks/lib/plan_speedbump"
shutil.copytree(HERE, LIB, ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy(TARGET, LIB + "/speedbump.py")
shutil.copytree(os.path.join(HOOKS, "..", "..", "shared"), T + "/plugin/shared",
                ignore=shutil.ignore_patterns("__pycache__", "tests", ".*"))
shutil.copy(os.path.join(HOOKS, "plan_speedbump.sh"), T + "/plugin/system/hooks/")

ANCHOR = ('## THE FRAME\n\n"make it lighter"\n\n### STATE\n\nthe open line\n\n- **His newest words:** "make it lighter"\n\n')
DATA = "DATA (Phase 1): results/r.md"
CLOSE = "DONE LINES CLOSED (Phase 1): 1"
HANDOFF = "### HAND-OFF 2026-12-28 (to a fresh window)"
LINE = "AUTO READER"


def plan_file(name, body=ANCHOR):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "## Phase 1: start\n\nText.\n\nEND\n")
    return path


def run(tool, ti, sid=None, call=None):
    payload = {"tool_name": tool, "cwd": T, "tool_input": ti}
    if sid:
        payload["session_id"] = sid
    if call:
        payload["tool_use_id"] = call
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps(payload), capture_output=True,
                       text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES,
                                           KINDS_SEEN=T + "/seen.json"))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}


def edit(path, body, **kw):
    return run("Edit", {"file_path": path, "old_string": "END", "new_string": body + "\nEND"}, **kw)


text = lambda out: out.get("additionalContext", "")
cases = []


def check(name, ok):
    cases.append((name, ok))


def asked(out, path):
    t = text(out)
    return (t.startswith(LINE) and t.count(LINE) == 1 and "READER.md on %s" % path in t and "VERIFIER.md" in t
            and "model sonnet" in t and "VERIFIED" in t and "ledger" in t and "permissionDecision" not in out)


for i, (name, body) in enumerate((("DATA line", DATA), ("DATA none", "DATA (Phase 1): none"),
                                   ("round close", CLOSE), ("hand-off", HANDOFF))):
    p = plan_file("m%d" % i)
    out = edit(p, body, sid="s")
    check("%s -> asked, first, never a decision" % name, asked(out, p))
    check("%s -> within the limits" % name, len(text(out)) <= 9500)
p = plan_file("ho")
check("a hand-off with its echo stays under 3,000", len(text(edit(p, HANDOFF, sid="s"))) <= 3000)
check("a heredoc DATA line -> asked", asked(run("Bash", {"command": "cat >> '%s' <<'E'\n%s\nE" % (plan_file("bh"), DATA)}), PLANS + "/bh.plan.md"))
check("a phase write carrying a DATA line -> asked", asked(edit(plan_file("ph"), "DATA (Phase 1): none\n\n## DATA RUN Phase 2: next"), PLANS + "/ph.plan.md"))

for name, body in (("ordinary text", "a note"), ("a new phase", "## Phase 2: next"), ("a ROUND heading", "### ROUND 3"),
                   ("a DATA template", "DATA (Phase N): <result file> | none"), ("DATA mid-line", "write the DATA (Phase 1) line")):
    check("%s -> not asked" % name, LINE not in text(edit(plan_file("q%d" % len(cases)), body, sid="s")))
check("no frame and STATE -> not asked", LINE not in text(edit(plan_file("na", ""), DATA, sid="s")))

p = plan_file("once")
check("first result of a phase -> asked", asked(edit(p, DATA, sid="a"), p))
check("...its round close -> not again", LINE not in text(edit(p, CLOSE, sid="a")))
check("...the next phase's result -> asked", asked(edit(p, "DATA (Phase 2): none", sid="a"), p))
check("...a hand-off is always read", asked(edit(p, HANDOFF, sid="a"), p) and asked(edit(p, HANDOFF + " 2", sid="a"), p))
check("...another session is asked", asked(edit(p, CLOSE, sid="b"), p))
p = plan_file("twice")
check("a hook registered twice asks once", asked(edit(p, DATA, call="c1"), p) and LINE not in text(edit(p, DATA, call="c1")))

p = plan_file("deny", ANCHOR + "DATA (Phase 1): none\n\n")
out = edit(p, "## Phase 2: next\n\nDATA (Phase 2): none")
check("a refused write carries no reader line", out.get("permissionDecision") == "deny" and LINE not in json.dumps(out))

# ── a reading asked for is owed until it is logged: never dropped ──
OWE = "READER OWED since"
p = plan_file("owed")
ask = text(edit(p, DATA, sid="a"))
check("the ask says defer, never skip, and how to log it", all(m in ask for m in ("never skip", "READER DEFERRED:", "READER DONE:")))
apply = lambda body: open(p, "r+", encoding="utf-8").write(open(p, encoding="utf-8").read().replace("END\n", body + "\nEND\n", 1))
apply(DATA)
out = edit(p, "READER DEFERRED: pause order", sid="a")
check("a deferred reading is carried as one line", OWE in text(out) and "DATA (Phase 1)" in text(out) and LINE not in text(out))
apply("READER DEFERRED: pause order")
check("...on every later write", OWE in text(edit(p, "a note", sid="a")))
check("...in another window too", OWE in text(edit(p, "a note", sid="b")))
out = edit(p, "DATA (Phase 2): none", sid="a")
check("...a new moment asks again and keeps the old date", asked(out, p) and "already owed since" in text(out))
check("...through a Bash write as well", OWE in text(run("Bash", {"command": "echo 'x' >> '%s'" % p})))
check("...reading the plan says nothing", not text(run("Bash", {"command": "grep x '%s'" % p})))
check("...another plan owes nothing", OWE not in text(edit(plan_file("free"), "a note", sid="a")))
check("...the line never blocks", "permissionDecision" not in edit(p, "a note", sid="a"))
check("the DONE line pays it", OWE not in text(edit(p, "- 12-28 READER DONE: nothing to flag", sid="a")))
apply("- 12-28 READER DONE: nothing to flag")
check("...and it stays paid", OWE not in text(edit(p, "a note", sid="a")))
p = plan_file("both")
edit(p, DATA, sid="a")
out = edit(p, "READER DONE: fine\nDATA (Phase 2): none", sid="a")
check("a write that pays and marks a new moment asks again, owing nothing older", asked(out, p) and "already owed" not in text(out))
check("a plan with no frame is never owed", not any(OWE in text(edit(q, b, sid="a")) for q in [plan_file("nf", "")] for b in (DATA, "a note")))

for f in ("READER.md", "VERIFIER.md"):
    body = open(LIB + "/reader/" + f, encoding="utf-8").read()
    check("%s ships and names no person or path" % f, body and not re.search(r"Enver|/Users/|~/", body))

fails = 0
for name, ok in cases:
    fails += not ok
    print("%s  %s" % ("PASS" if ok else "FAIL", name))
shutil.rmtree(T)
print("%d of %d held" % (len(cases) - fails, len(cases)))
sys.exit(1 if fails else 0)
