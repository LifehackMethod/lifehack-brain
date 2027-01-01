#!/usr/bin/env python3
"""Both-ways tests of the known-mistakes delivery (kinds.py), through the real hook: speedbump.sh on temp plans.
Usage: test_plan_speedbump_kinds.py [speedbump.py to test; default the one beside this file]"""
import json, os, re, shutil, subprocess, sys, tempfile

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(HOOKS, "lib", "plan_speedbump")
TARGET = sys.argv[1] if len(sys.argv) > 1 else HERE + "/speedbump.py"
T = tempfile.mkdtemp()
os.environ["SPEEDBUMP_KINDS"] = "1"   # off by default; these tests cover the switched-on path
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
# declared kinds. Stand-in lists in the temp copy, so these do not depend on the real lists' wording
NAMES = ["alpha", "beta", "gamma", "delta"]
def stand_in(kind, filler=10):
    open("%s/lists/%s.md" % (LIB, kind), "w", encoding="utf-8").write("# Recipe: %s\n\n## Traps\n\n" % kind + "\n\n".join(
        "%d. [%s] %s-trap%d %s" % (n, "HIGH" if n <= 4 else "MEDIUM", kind, n, "word " * filler) for n in range(1, 8)) + "\n")


for k in NAMES:
    stand_in(k)
MENU = LIB + "/lists/menu.tsv"


def write_menu(text):
    open(MENU, "w", encoding="utf-8").write(text)


write_menu("")
ASKED, LIST = "Name this phase's build kinds", "KNOWN MISTAKES"


def got(o):
    m = re.search(r"build kind \((\S+)\)", o or "")
    return m.group(1).split("+") if m else []


def plan_file(name, body=""):
    path = "%s/%s.plan.md" % (PLANS, name)
    open(path, "w", encoding="utf-8").write("# t\n\n" + body + "END\n")
    return path


def apply(path, body):
    """Fire the hook for the edit, then make the edit, as the tool would."""
    out = edit(path, body)
    text = open(path, encoding="utf-8").read().replace("END", body + "\nEND", 1)
    open(path, "w", encoding="utf-8").write(text)
    return out


def phase(kinds, title="do the thing", n=1):
    return "## Phase %d: %s\n\n%s\nText." % (n, title, kinds)


def check(name, out, ok):
    cases.append((name, out, ok))


check("declared one -> that list, no ask", apply(plan_file("d1"), phase("Kinds: alpha")), lambda o: got(o) == ["alpha"] and ASKED not in o)
check("declared three, in the order written; case, backticks, spaces, punctuation", apply(plan_file("d3"), phase("- **KINDS** :  `gamma` , alpha ,  beta.")),
      lambda o: got(o) == ["gamma", "alpha", "beta"] and o.index("[gamma]") < o.index("[alpha]") < o.index("[beta]"))
check("declared four -> three, the fourth named", apply(plan_file("d4"), phase("Kinds: alpha, beta, gamma, delta")),
      lambda o: got(o) == ["alpha", "beta", "gamma"] and "Left out (3 at most): delta." in o and "delta-trap" not in o)
check("unknown name -> named, menu once, known ones delivered", apply(plan_file("du"), phase("Kinds: alpha, wibble")),
      lambda o: got(o) == ["alpha"] and "not recognised: wibble." in o and o.count("scheduled-job") == 1)
check("only unknown names -> note and menu, no list", apply(plan_file("du2"), phase("Kinds: wibble")), lambda o: LIST not in o and "not recognised: wibble." in o)
check("Kinds: none -> nothing, no ask, even on a job phase", apply(plan_file("dn"), phase("Kinds: none", "the scheduled job")),
      lambda o: LIST not in o and ASKED not in o and "not recognised" not in o)
check("declared beats the guess", apply(plan_file("db"), phase("Kinds: alpha", "the scheduled job")), lambda o: got(o) == ["alpha"])
check("no line, job phase -> the old list plus the ask", apply(plan_file("nj"), phase("", "the scheduled job")),
      lambda o: got(o) == ["scheduled-job"] and ASKED in o)
unknown = plan_file("nu")
check("no line, unknown phase -> only the ask, menu from the list files", apply(unknown, phase("")),
      lambda o: LIST not in o and ASKED in o and "alpha; behaviour-experiment; beta" in o)
check("the ask once per phase", apply(unknown, phase("", "renamed")), lambda o: ASKED not in o)
check("the ask is short", edit(plan_file("short"), phase("")), lambda o: len(o[o.index(ASKED):].split("Kinds: " + "alpha")[0].split()) < 60)
mp = plan_file("menuplan")
check("first undeclared phase of a plan -> the full menu", apply(mp, phase("", "one", 1)),
      lambda o: ASKED in o and "if none fits). Kinds: " in o and "alpha; " in o)
second = apply(mp, phase("", "two", 2))
check("the next undeclared phase -> one short line with the menu's path, no menu", second,
      lambda o: ASKED in o and "if none fits). Kinds: " not in o and "alpha; " not in o and "lists/menu.tsv" in o
      and len(o[o.index(ASKED):].split(" The menu is in ")[0].split()) <= 25)
check("another plan gets the full menu again", apply(plan_file("menuplan2"), phase("")), lambda o: "if none fits). Kinds: " in o)
check("answering the short line delivers", hook("Edit", file_path=mp, old_string="## Phase 2: two\n", new_string="## Phase 2: two\nKinds: alpha\n"),
      lambda o: got(o) == ["alpha"])
check("declared once per phase", apply(PLANS + "/d1.plan.md", phase("Kinds: beta", "again")), lambda o: LIST not in o and ASKED not in o)
check("answering the ask with an Edit delivers", hook("Edit", file_path=unknown, old_string="Text.", new_string="Kinds: beta\nText."),
      lambda o: got(o) == ["beta"])
open(unknown, "w", encoding="utf-8").write(open(unknown, encoding="utf-8").read().replace("Text.", "Kinds: beta\nText.", 1))
check("...and once per kind: the same kind written again adds nothing", hook("Edit", file_path=unknown, old_string="Kinds: beta", new_string="Kinds: beta."), lambda o: o is None)
jb = plan_file("jb")
apply(jb, phase("", "the scheduled job"))
check("answering after a guessed list leaves out what was sent", hook("Edit", file_path=jb, old_string="Text.", new_string="Kinds: scheduled-job, alpha\nText."),
      lambda o: got(o) == ["alpha"])
ap = plan_file("ap")
hook("Bash", command="printf '\\n## Phase 1: go\\n' >> '%s'" % ap)
open(ap, "a", encoding="utf-8").write("## Phase 1: go\n")
check("answering with a Bash append delivers", hook("Bash", command="echo 'Kinds: alpha' >> '%s'" % ap), lambda o: got(o) == ["alpha"])
check("Bash heredoc declaring -> its list", hook("Bash", command="cat >> '%s' <<'E'\n%s\nE" % (plan_file("bh"), phase("Kinds: alpha, beta"))),
      lambda o: got(o) == ["alpha", "beta"])
check("Bash printf ending on the Kinds line", hook("Bash", command="printf '\\n## Phase 1: go\\nKinds: alpha' >> '%s'" % plan_file("bp")),
      lambda o: got(o) == ["alpha"] and "not recognised" not in o)
check("a Kinds example inside a fence is not a declaration", edit(plan_file("fe"), phase("```\nKinds: alpha\n```")), lambda o: LIST not in o and ASKED in o)
two = "## Phase 1: a\n\nKinds: alpha\n\n## Phase 2: b\n\nKinds: beta, alpha\n"
check("one write, two declared phases -> both sets, no repeats", hook("Write", file_path=PLANS + "/w2.plan.md", content=two), lambda o: got(o) == ["alpha", "beta"])
old = plan_file("rw", phase("", "old one") + "\n\n")
check("a Kinds line in an OLD phase of a full rewrite adds nothing",
      hook("Write", file_path=old, content="# t\n\n" + phase("Kinds: alpha", "old one") + "\n\n" + phase("", "new one", 2) + "\nEND\n"),
      lambda o: LIST not in o and ASKED in o)
for k in NAMES:
    stand_in(k, 90)
big = apply(plan_file("cap"), phase("Kinds: alpha, beta, gamma"))
check("cap holds: under 900 words, a HIGH trap from each, MEDIUM cut first, notes", big,
      lambda o: len(o[o.index(LIST):].split()) <= 900 and all("%s-trap1 " % k in o for k in NAMES[:3])
      and not re.search(r"-trap[5-7] ", o) and o.count("cut for length") == 3)
os.mkdir(LIB + "/lists/broken.md")   # reading it raises
bad = plan_file("err")
check("a list that cannot be read: no list, no block, the reminder stays", edit(bad, phase("Kinds: broken")),
      lambda o: o and "SPEED BUMP" in o and LIST not in o)
check("...the error is logged", open(T + "/log", encoding="utf-8").read(), lambda o: "kinds\terror" in o)
check("...and nothing was recorded, so the fixed phase still gets its list", edit(bad, phase("Kinds: alpha")), lambda o: got(o) == ["alpha"])
shutil.move(LIB + "/lists", LIB + "/lists.gone")
check("no lists folder at all: no ask, no block, reminder stays", edit(plan_file("err2"), phase("Kinds: alpha")),
      lambda o: o and "SPEED BUMP" in o and ASKED not in o and LIST not in o)
shutil.move(LIB + "/lists.gone", LIB + "/lists")
check("a huge Kinds line of prose is echoed only in part", edit(plan_file("long"), phase("Kinds: " + ", ".join("zzz%d%s" % (i, "q" * 200) for i in range(40)))),
      lambda o: o and len(o.split("not recognised", 1)[1]) < 1200)


def raw(path, body):
    """(exit code, stdout) of the registered wrapper on one edit."""
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Edit", "cwd": T, "tool_input": {"file_path": path, "old_string": "END", "new_string": body + "\nEND"}}),
                       env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    return r.returncode, r.stdout


def asked_menu(o):
    return o.split("if none fits). Kinds: ", 1)[1].split("\n", 1)[0] if o and ASKED in o else ""


def with_menu(name, text):
    write_menu(text)
    return asked_menu(edit(plan_file(name), phase("")))


ROWS = "# a comment\ngamma\tthe third (a thing)\nalpha\tthe first; really\nghost\tno list file\n# beta\tcommented out\n"
m = with_menu("m1", ROWS)
check("menu: glossed, in row order", m, lambda o: o.startswith("gamma (the third , a thing); alpha (the first; really); "))
check("menu: a list with no row follows by name alone", m,
      lambda o: "; beta; " in o and "beta (" not in o and o.index("beta") > o.index("alpha (") and "delta" in o and "delta (" not in o)
check("menu: a row with no list file, and comment lines, are not shown", m, lambda o: "ghost" not in o and "comment" not in o)
check("menu: the unknown-name note shows the same menu", edit(plan_file("m2"), phase("Kinds: wibble")), lambda o: "gamma (the third" in o)
check("menu: a kind with no row is still delivered", edit(plan_file("m3"), phase("Kinds: beta")), lambda o: got(o) == ["beta"])
os.remove(MENU)
check("menu.tsv missing: names only", asked_menu(edit(plan_file("m4"), phase(""))), lambda o: o.startswith("alpha; behaviour-experiment; beta") and "(" not in o)
open(MENU, "wb").write(b"gamma\t\xff\xfe broken\n")
check("menu.tsv unreadable (bad bytes): names only", asked_menu(edit(plan_file("m5"), phase(""))), lambda o: o.startswith("alpha; ") and "(" not in o)
os.remove(MENU)
os.mkdir(MENU)
check("menu.tsv unreadable (a folder): names only", asked_menu(edit(plan_file("m6"), phase(""))), lambda o: o.startswith("alpha; ") and "(" not in o)
os.rmdir(MENU)

# ---- review of daf88b8e
def change(path, old, new):
    """Fire the hook for an edit of old -> new, then make it."""
    out = hook("Edit", file_path=path, old_string=old, new_string=new)
    text = open(path, encoding="utf-8").read()
    assert old in text, old
    open(path, "w", encoding="utf-8").write(text.replace(old, new, 1))
    return out


for k in NAMES:
    stand_in(k)
p = plan_file("fix1")
apply(p, phase("Kinds: alhpa"))
check("1: a mistyped kind at creation, corrected -> its list", change(p, "alhpa", "alpha"), lambda o: got(o) == ["alpha"])
check("1: a later added kind -> only the new one", change(p, "Kinds: alpha", "Kinds: alpha, beta"), lambda o: got(o) == ["beta"])
check("1: a third, then a fourth is over the phase's 3", (change(p, "alpha, beta", "alpha, beta, gamma"), change(p, "beta, gamma", "beta, gamma, delta"))[1],
      lambda o: o and LIST not in o and "Left out (3 at most): delta." in o)
p = plan_file("fix1b")
apply(p, phase(""))
check("1: mistyped answer to the ask is named", change(p, "Text.", "Kinds: alhpa\nText."), lambda o: o and "not recognised: alhpa." in o)
check("1: ...and its correction delivers", change(p, "alhpa", "alpha"), lambda o: got(o) == ["alpha"])
p = plan_file("fix1c")
apply(p, phase("Kinds: none"))
check("1: none, later a real kind -> its list", change(p, "Kinds: none", "Kinds: beta"), lambda o: got(o) == ["beta"])
p = plan_file("fix1d")
apply(p, phase("Kinds: alpha - why it fits"))
check("1: a reason after the name, then removed -> its list", change(p, "alpha - why it fits", "alpha"), lambda o: got(o) == ["alpha"])


def two_asked(name):
    path = plan_file(name)
    apply(path, "## Phase 1: a\n\nOne.\n")
    apply(path, "## Phase 2: b\n\nTwo.\n")
    return path


def answer_both(path, one, two_):
    text = open(path, encoding="utf-8").read()
    new = text.replace("One.", "Kinds: %s\nOne." % one).replace("Two.", "Kinds: %s\nTwo." % two_)
    out = hook("Write", file_path=path, content=new)
    open(path, "w", encoding="utf-8").write(new)
    return out


check("2: two asked phases answered in one write -> both", answer_both(two_asked("fix2"), "alpha", "beta"), lambda o: got(o) == ["alpha", "beta"])
check("2: the first says none -> the second still served", answer_both(two_asked("fix2b"), "none", "beta"), lambda o: got(o) == ["beta"])
p = two_asked("fix2c")
check("2: over the per-write cap: 3 sent, the rest named", answer_both(p, "alpha, beta", "gamma, delta"),
      lambda o: got(o) == ["alpha", "beta", "gamma"] and "per write at most): delta." in o)
check("2: ...and sent with the next edit of the plan", change(p, "END", "a note\nEND"), lambda o: got(o) == ["delta"])
check("2: ...once", change(p, "a note", "a second note"), lambda o: o is None)
p = plan_file("fix3")
apply(p, phase(""))
check("3: a new phase and an answer in one write -> both",
      hook("Write", file_path=p, content=open(p, encoding="utf-8").read().replace("Text.", "Kinds: alpha\nText.").replace("END", phase("Kinds: beta", "next", 2) + "\nEND")),
      lambda o: got(o) == ["beta", "alpha"] and "SPEED BUMP" in o)
p = plan_file("fix3b")
hook("Bash", command="printf '\\n## Phase 1: go\\n' >> '%s'" % p)
open(p, "w", encoding="utf-8").write("# t\n\n## Phase 1: go\n")
check("3: the same by Bash heredoc", hook("Bash", command="cat >> '%s' <<'E'\nKinds: alpha\n\n## Phase 2: next\n\nKinds: beta\nE" % p),
      lambda o: sorted(got(o)) == ["alpha", "beta"])
p = plan_file("fix3c")
apply(p, phase(""))
check("a second registration of the same call adds nothing",
      (lambda ti: [subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], capture_output=True, text=True,
                   input=json.dumps({"tool_name": "Edit", "cwd": T, "tool_use_id": "dup1", "tool_input": ti}),
                   env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json")).stdout
                   for _ in (1, 2)])({"file_path": p, "old_string": "Text.", "new_string": "Kinds: alpha, beta, gamma, delta\nText."}),
      lambda o: LIST in o[0] and not o[1])

for k in NAMES:
    stand_in(k, 90)
JOBTEXT = "## Phase 2: build the nightly backup check\n\nA scheduled job: add a row to jobs.md, run it through launchd every night."
words = lambda o: len(o[o.index(LIST):].split())
check("4: three declared + a guessed phase -> 3 lists, under 900, the guess only named",
      hook("Write", file_path=PLANS + "/fix4.plan.md", content=phase("Kinds: alpha, beta, gamma") + "\n\n" + JOBTEXT + "\n"),
      lambda o: o.count(LIST) == 1 and words(o.split("This phase also looks like")[0]) <= 900
      and "also looks like scheduled-job; not sent" in o)
for k in NAMES:
    stand_in(k)
check("4: one declared + a small guess -> both, declared first",
      hook("Write", file_path=PLANS + "/fix4b.plan.md", content=phase("Kinds: alpha") + "\n\n" + JOBTEXT + "\n"),
      lambda o: o.count(LIST) == 2 and o.index("(alpha)") < o.index("(scheduled-job)"))
for k in NAMES:
    stand_in(k, 90)
p = plan_file("fix4c")
first = apply(p, phase("Kinds: alpha"))
more = change(p, "Kinds: alpha", "Kinds: alpha, beta, gamma")
check("4: 900 words per phase over two writes", (first, more),
      lambda o: got(o[1]) == ["beta", "gamma"] and words(o[0]) + words(o[1]) <= 900)
for k in NAMES:
    stand_in(k)

FENCED = [("three backticks around a phase", "```\n## Phase 9: example\nKinds: alpha\n```"),
          ("four around three", "````md\n```\n## Phase 9: example\n```\nKinds: alpha\n## Phase 8: x\nKinds: beta\n````"),
          ("tildes around backticks", "~~~\n```\n~~~\n```\n## Phase 9: example\nKinds: alpha\n```")]
for i, (name, body) in enumerate(FENCED):
    check("5: %s -> nothing declared" % name, edit(plan_file("fix5%d" % i), "## Phase 1: real\n\n" + body + "\n"),
          lambda o: LIST not in o and ASKED in o)
p = plan_file("fix5w", "```\nsample\n\nEND\n```\n\n")
check("5: a phase written inside a fence the file already has -> no list", edit(p, "## Phase 9: example\nKinds: alpha"),
      lambda o: o is None or LIST not in o)
check("5: a real phase after a closed fence still served", edit(plan_file("fix5r"), "````\n```\n````\n\n" + phase("Kinds: alpha")),
      lambda o: got(o) == ["alpha"])
for i, line in enumerate(("> Kinds: alpha", ">Kinds: alpha", "    Kinds: alpha", "\tKinds: alpha", "> - Kinds: alpha")):
    check("5: %r is not a declaration" % line, edit(plan_file("fix5q%d" % i), phase("\n" + line)), lambda o: LIST not in o and ASKED in o)

for i, (name, junk) in enumerate((("numbers", "[1, 2]"), ("mixed", '["a", 3]'), ("nested", "[[1]]"), ("a dict", '{"a": 1}'), ("garbage", "\x00{{"))):
    open(T + "/seen.json", "w", encoding="utf-8").write(junk)
    p = plan_file("seen%d" % i)
    out = apply(p, phase(""))
    check("7: memory file holding %s is repaired; the late answer delivers" % name,
          (out, change(p, "Text.", "Kinds: alpha\nText.")), lambda o: ASKED in o[0] and got(o[1]) == ["alpha"])

for i, (name, body) in enumerate((
        ("a fence opened on a list bullet", "- ```\n  x\n  ```\n"),
        ("a fence opened on a numbered item", "1. ```sh\n   x\n   ```\n"),
        ("two bullet fences, the phase between them", "- ```\n  x\n  ```\n\nPHASE\n\n- ```\n  y\n  ```\n"),
        ("a lone indented fence", "    ```\n"),
        ("an unclosed fence before the end of the file", "```\nstray\n"))):
    body = body if "PHASE" in body else body + "\nPHASE\n"
    head, tail = body.split("PHASE")
    for said, ok in (("Kinds: alpha", lambda o: got(o) == ["alpha"]), ("", lambda o: o and ASKED in o)):
        p = plan_file("fence%d%d" % (i, bool(said)), "## Phase 1: start\n\n" + head)
        check("fence: %s -> a later phase %s" % (name, "gets its list" if said else "is asked"),
              hook("Edit", file_path=p, old_string="END", new_string=phase(said, "later", 2) + "\n" + tail + "END"), ok)
check("fence: an example on a list bullet delivers nothing", edit(plan_file("fencex"), phase("\n- ````\n  ## Phase 9: example\n  Kinds: alpha\n  ````")),
      lambda o: LIST not in o and ASKED in o)
p = plan_file("fenceold", "```\n## Phase 9: example\nKinds: alpha\n```\n\n")
check("fence: a write that leaves a fence open does not revive an old fenced example",
      hook("Edit", file_path=p, old_string="END", new_string=phase("", "later", 2) + "\n```\nEND"), lambda o: o and LIST not in o)

# ---- live fire 1: headings and Kinds lines inside a script's strings
def py_insert(path, section, anchor="## LAB 3:"):
    # adjacent strings in add=(...), put before an anchor
    pieces = "\n".join('"%s"' % l.replace('"', '\\"').replace("\n", "\\n") for l in section.splitlines(True))
    return ("P='%s'; python3 - \"$P\" <<'E'\nimport sys;p=sys.argv[1];s=open(p,encoding=\"utf-8\").read()\na=\"%s\"\n"
            "assert s.count(a)==1\nadd=(%s)\ns=s.replace(a,add+a); open(p,\"w\",encoding=\"utf-8\").write(s)\nE\necho written"
            % (path, anchor, pieces))


def py_replace(path, old, new):
    return ("python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\ns=open(p).read()\ns=s.replace(%r, %r)\nopen(p,'w').write(s)\nE"
            % (path, old, new))


LAB = "## LAB 3: vetting\n\nNotes.\n\n"
SEC = "## PHASE 4: real use (done lines (b) and (d))\n\n**Real thing:** plans one real build and says whether it \"helped\".\n%s\n"
p = plan_file("lf1", LAB)
check("live fire 1: python strings, no Kinds line -> the ask with the full menu", hook("Bash", command=py_insert(p, SEC % "")),
      lambda o: o and ASKED in o and "if none fits). Kinds: " in o)
p = plan_file("lf2", LAB)
check("python strings with a Kinds line inside -> that list", hook("Bash", command=py_insert(p, SEC % "Kinds: alpha\n")),
      lambda o: o and got(o) == ["alpha"] and ASKED not in o)
p = plan_file("lf2b", LAB)
check("the same in one triple-quoted string", hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\ns=open(p).read()\n"
      "add='''## Phase 4: use\n\nKinds: beta\n'''\nopen(p,'w').write(s.replace('## LAB 3:', add + '## LAB 3:'))\nE" % p), lambda o: o and got(o) == ["beta"])


def waiting(name, two=False):
    path = plan_file(name)
    apply(path, "## Phase 1: one\n\nAlpha text here.\n")
    if two:
        apply(path, "## Phase 2: two\n\nSecond text here.\n")
    return path


p = waiting("lf3", True)
check("python adds only a Kinds line under a heading in the string -> its list",
      hook("Bash", command=py_replace(p, "## Phase 2: two\n", "## Phase 2: two\nKinds: alpha\n")), lambda o: o and got(o) == ["alpha"])
p = waiting("lf3b", True)
check("...placed by a neighbouring line of the plan", hook("Bash", command=py_replace(p, "Second text here.", "Kinds: beta\nSecond text here.")),
      lambda o: o and got(o) == ["beta"])
p = waiting("lf3c")
check("...no anchor, one phase waiting", hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\nl=open(p).read().split('\\n')\n"
      "l.insert(4, 'Kinds: gamma')\nopen(p,'w').write('\\n'.join(l))\nE" % p), lambda o: o and got(o) == ["gamma"])
p = waiting("lf3d")
apply(p, "## LEDGER\n\nA ledger line.\n")
check("a Kinds line a script puts outside every phase delivers nothing",
      hook("Bash", command=py_replace(p, "A ledger line.", "A ledger line.\nKinds: alpha")), lambda o: o is None or LIST not in o)
p = plan_file("lf4", LAB)
check("a sed edit adding a phase heading -> the ask", hook("Bash", command="sed -i '' 's/^## LAB 3: vetting/## Phase 4: use\\n\\n&/' '%s'" % p),
      lambda o: o and ASKED in o)
p = plan_file("lf4b", LAB)
check("...with a Kinds line -> its list", hook("Bash", command="sed -i '' 's/^## LAB 3: vetting/## Phase 4: use\\nKinds: alpha\\n\\n&/' '%s'" % p),
      lambda o: o and got(o) == ["alpha"])
p = plan_file("lf5", LAB)
check("a mention in a comment, the plan only read -> nothing", hook("Bash", command="cat '%s'  # next: ## Phase 9: later" % p), lambda o: o is None)
check("an echo of a heading to another file -> nothing",
      hook("Bash", command="cat '%s'; echo '## Phase 9: later' >> '%s/other.md'" % (p, NOTES)), lambda o: o is None)
check("a comment inside a script that edits the plan -> no ask, no list",
      hook("Bash", command="python3 - '%s' <<'E'\nimport sys\np=sys.argv[1]\n# ## Phase 9: later\nopen(p,'a').write('a note')\nE" % p),
      lambda o: o is None or (ASKED not in o and LIST not in o))

lists = lambda f: open(os.path.join(HERE, "lists", f), encoding="utf-8").read()
check("6: the canon-change list names no tool students lack", lists("canon-change.md"), lambda o: "check_landing" not in o)
check("6: the plan list assumes no gender", lists("spec-or-plan-doc.md"), lambda o: not re.search(r"\bhis\b", o))
check("6: the menu has no comment lines", lists("menu.tsv"), lambda o: not any(l.startswith("#") for l in o.splitlines()))

del os.environ["SPEEDBUMP_KINDS"]
check("switch off (the default): a declared kind delivers no list and no ask", edit(plan_file("off1"), phase("Kinds: alpha")),
      lambda o: o and "SPEED BUMP" in o and LIST not in o and ASKED not in o)
check("switch off: a job phase with no line gets no list and no ask", edit(plan_file("off2"), phase("", "the scheduled job")),
      lambda o: o and LIST not in o and ASKED not in o)
os.environ["SPEEDBUMP_KINDS"] = "1"

shutil.copy(LIB + "/kinds.py", T + "/kinds.keep")
open(LIB + "/kinds.py", "w", encoding="utf-8").write("this is not python (\n")
shutil.rmtree(LIB + "/__pycache__", ignore_errors=True)
check("kinds.py itself broken: exit 0, no deny, no list", raw(plan_file("broke"), phase("Kinds: alpha")),
      lambda r: r[0] == 0 and "deny" not in r[1] and LIST not in r[1] and ASKED not in r[1])
shutil.copy(T + "/kinds.keep", LIB + "/kinds.py")
shutil.rmtree(LIB + "/__pycache__", ignore_errors=True)
fails = 0
for name, out, ok in cases:
    good = bool(ok(out))
    fails += not good
    print("%s  %s" % ("PASS" if good else "FAIL", name))
print("MIXED (job + cleanup words) ->", "list: " + re.search(r"build kind \((\S+)\)", out).group(1) if (out := edit(PLAN, MIXED.format(n=14))) and "KNOWN MISTAKES" in out else "no list")
shutil.rmtree(T)
print("%d of %d held" % (len(cases) - fails, len(cases)))
sys.exit(1 if fails else 0)
