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


def hook(tool, call_id=None, /, **ti):
    """(permissionDecision or None, text, exit code)"""
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": tool, "cwd": T, "tool_input": ti, "tool_use_id": call_id}),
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
sop("## Front page (read in full every time)\n\n" + "\n".join(["a " * 50] * 50))   # short words: under the character limit, over the word cap
t = add(plan("long"), "## Phase 1: go")[1]
t = t.split("Name this phase's build kinds")[0]   # the kinds ask follows the page and is not part of it
t = t[t.index("SPEED BUMP"):]   # the frame/STATE ask comes first and is not part of it either
check("a long page is cut near 1650 words", "cut here" in t and 1690 < len(t.split()) < 1800)
# a page of exactly 1,640 words (heading included), short words, beside a newest-words line on a phase write
body = ["w%03d" % (i % 1000) for i in range(1640 - 7)]
sop("## Front page (read in full every time)\n\n" + "\n".join(" ".join(body[i:i + 20]) for i in range(0, len(body), 20)))
WORDS = '- **His newest words:** 12-29 "make it lighter, and count the runs before the next round"'
f = plan("fit1640", '## THE FRAME\n\n"make it lighter"\n\n### STATE\n\nthe open line\n\n' + WORDS + "\n")
t = add(f, "## Phase 1: go")[1]
check("a 1,640-word page and the newest words go out whole on a phase write, under the limit",
      len(t) <= 9500 and "cut here" not in t and body[-1] in t and WORDS in t)
sop("## Something else\n\nnothing")
m = plan("m")
d, t, rc = add(m, "## Phase 1: go")
check("missing section -> pointer line, no block, exit 0", SOP in t and PAGE not in t and "SPEED BUMP" in t and d is None and rc == 0)
os.remove(SOP)
d, t, rc = add(m, "## Phase 2: go")
check("missing SOP file -> nothing about it, no block", SOP not in t and PAGE not in t and LINE not in t and "SPEED BUMP" in t and d is None and rc == 0)
sop("## Front page (read in full every time)\n\nMARK-BACK")
check("the page arrives once the section is back", "MARK-BACK" in add(m, "## Phase 3: go")[1])
x = plan("x", "DATA (Phase 1): none")
d, t, rc = add(x, "## Phase 2: go")
check("a refused write gets no page", d == "deny" and PAGE not in t)
check("...and the page still comes on the allowed retry", PAGE in add(x, "## Phase 2: DATA RUN")[1])


def seen():
    return json.load(open(T + "/seen.json", encoding="utf-8")) if os.path.exists(T + "/seen.json") else []


def put(path, text):
    return add(path, text)[1]


# a changed page is sent again, once
sop("## Front page (read in full every time)\n\nVERSION-ONE")
v = plan("ver")
add(v, "## Phase 1: go")
sop("## Front page (read in full every time)\n\nVERSION-TWO")
t, u = put(v, "## Phase 2: go"), put(v, "## Phase 3: go")
check("a changed page is re-sent once", PAGE in t and "VERSION-TWO" in t and LINE not in t and PAGE not in u and LINE in u)
check("an unchanged page is not re-sent", PAGE not in put(v, "## Phase 4: go"))
sop("## Front page (read in full every time)\n\nVERSION-ONE")
check("text a plan already got is never sent to it again", PAGE not in put(v, "## Phase 5: go"))
o = plan("oldmark")
json.dump(["front::" + os.path.realpath(o)], open(T + "/seen.json", "w", encoding="utf-8"))
t, u = put(o, "## Phase 1: go"), put(o, "## Phase 2: go")
check("an old path-only mark gets the current page once", PAGE in t and PAGE not in u and LINE in u)

# lab / round headings and end-of-round lines
for i, head in enumerate(("## THE LABORATORY: three tries", "## LAB 2: again", "### Round 3", "# the lab")):
    t, u = put(plan("lab%d" % i), head), put("%s/lab%d.plan.md" % (PLANS, i), head + " more")
    check("heading brings the page, then the check: %s" % head, PAGE in t and "Name this phase" not in t and "SPEED BUMP" not in t
          and PAGE not in u and u.count(LINE) == 1)
for i, line in enumerate(("DATA (Phase 1): none", "- DONE LINES CLOSED (Phase 1): none", "**DATA (Round 2):** out.md",
                          "1. **DONE LINES CLOSED (Phase 2): 1**")):
    q = plan("end%d" % i, "## LEDGER\n")
    t, u = put(q, line), put(q, line + " again")
    check("end-of-round line brings the page, then the check: %s" % line, PAGE in t and PAGE not in u and u.count(LINE) == 1)
q = plan("bashlab")
t = hook("Bash", command="printf '\\n## LAB 1\\n' >> '%s'" % q)[1]
u = hook("Bash", command="cat >> '%s' <<'E'\nDATA (Phase 1): none\nE" % q)[1]
check("both triggers fire on Bash appends", PAGE in t and LINE in u and PAGE not in u)
t = hook("Write", file_path=plan("wlab"), content="# t\n\n## LAB 1\nDATA (Phase 1): none\n## Round 2\n")[1]
check("one delivery per tool call (Write)", t.count(PAGE) == 1 and LINE not in t)
t = put("%s/wlab.plan.md" % PLANS, "## LAB 5\nDATA (Phase 2): none\n## Phase 2: DATA RUN, round 2")
check("one check per tool call, with a phase heading too", t.count(LINE) == 1)

# what must stay quiet: each plan is fresh, so any trigger would bring the page
for i, text in enumerate(("## the label maker", "## background work", "## look around", "## collaborate", "#### Round 9",
                          "a lab round in prose", "```\n## LAB 3\nDATA (Phase 1): none\n```",
                          "- 2026-12-26 DATA (Phase 1): none, LAB ROUND", "DATA (Phase N): <result file> | none",
                          "see DATA (Phase 1) above")):
    check("quiet: %r" % text, put(plan("near%d" % i), text) == "")
pre = plan("pre", "## LAB 1\nDATA (Phase 1): none\n")
body = open(pre, encoding="utf-8").read()
check("quiet: pre-existing text (Edit)", put(pre, "a note") == "")
check("quiet: pre-existing text (Write)", hook("Write", file_path=pre, content=body + "more\n")[1] == "")
check("quiet: pre-existing text (Bash overwrite)", hook("Bash", command="cat > '%s' <<'E'\n%smore\nE" % (pre, body))[1] == "")
q = plan("twice")
call = dict(command="echo 'DATA (Phase 1): none' >> '%s'" % q)
first, second = hook("Bash", "toolu_9", **call)[1], hook("Bash", "toolu_9", **call)[1]
check("the hook run twice on one call delivers once", PAGE in first and second == "")

# nothing new can refuse a write
NONE = "## LEDGER\nDATA (Phase 1): none\nDONE LINES CLOSED (Phase 1): none\nDONE LINES CLOSED (Phase 2): none\n"
s = plan("stuck", NONE)
d, t, rc = add(s, "## LAB 2: again")
check("lab heading in a plan with two 'none' records: not refused, gets the page", d is None and PAGE in t and "STOP" not in t.split(PAGE)[0])
d, t, rc = add(s, "DATA (Phase 2): none")
check("DATA line there: not refused, gets the check", d is None and LINE in t)
d, t, rc = add(s, "## Phase 3: DATA RUN, more")
check("a new Phase heading there is not refused: the check, no second stall note", d is None and "Two rounds have" not in t and LINE in t)

# edits made by Python or sed -i: the new text is inside the command (invented plans and text)
OLD = "## LAB 1: kites\n\n- step one\nDONE LINES CLOSED (Lab 1): none\n"


def code(cmd, body=OLD):
    """Fire on a Bash command against a fresh plan; {P} is the plan's path."""
    global n
    n += 1
    path = plan("code%d" % n, body)
    return hook("Bash", command=cmd.replace("{P}", path))[1]


def py(body):
    return 'P="{P}"; python3 - "$P" <<\'E\'\nimport sys;p=sys.argv[1];s=open(p).read()\n' + body + "\nE"


n = 0
for name, cmd in (
        ("appended heading after an anchor", py('a="- step one"\nb=a+("\\n\\n## LAB 2: balloons\\n\\ntext")\ns=s.replace(a,b); open(p,"w").write(s)')),
        ("DATA line inside a literal", py('s=s.replace("- step one", "- step one\\nDATA (Lab 1): out/k.md"); open(p,"w").write(s)')),
        ("literal that starts the line", py('add=("**x**\\n\\n"\n"DONE LINES CLOSED (Lab 2): 1")\nopen(p,"a").write(add)')),
        ("triple-quoted block", py('s+="""\n## Round 4\n"""\nopen(p,"w").write(s)')),
        ("write_text", 'python3 -c "import pathlib;pathlib.Path(\'{P}\').write_text(\'## Round 5\')"'),
        ("sed replacement", "sed -i '' 's/- step one/DATA (Lab 1): out.md/' '{P}'"),
        ("sed append", "sed -i '' '$a\\\n## LAB 7' '{P}'")):
    t = code(cmd)
    check("code edit fires: %s" % name, PAGE in t or LINE in t)
for name, cmd in (
        ("grep", "grep -n 'DATA (\\|## LAB' '{P}'"),
        ("sed -n", "sed -n '/## LAB 9/,/DATA (/p' '{P}'"),
        ("cat and echo", "cat '{P}'; echo '## LAB 9'"),
        ("python that only reads", py('print(s.split("## LAB 9")[1]); sys.stdout.write("DATA (x): y")')),
        ("search side of a replace", py('s=s.replace("DONE LINES CLOSED (Lab 9): none", "gone"); open(p,"w").write(s)')),
        ("old line held by the plan", py('a="DONE LINES CLOSED (Lab 1): none"\ns=s.replace(a,a+" (kept)"); open(p,"w").write(s)')),
        ("sed search side", "sed -i '' 's/DATA (Lab 9): none/gone/' '{P}'"),
        ("fenced text in a literal", py('s+="```\\n## LAB 9\\n```"; open(p,"w").write(s)')),
        ("heredoc to another file", py('open(p,"w").write(s)') + "\ncat > /tmp/o.md <<'E'\n\"## LAB 9\"\nE")):
    check("code edit quiet: %s" % name, code(cmd) == "")
d, t, rc = hook("Bash", command=py('s+="\\n## LAB 3"; open(p,"w").write(s)').replace("{P}", plan("codestuck", NONE)))
check("code edit in a plan with two 'none' records: not refused", d is None and PAGE in t)

for i, (name, body) in enumerate((("two bullet fences", "- ```\n  x\n  ```\n\nLAB\n\n- ```\n  y\n  ```\n"),
                                  ("a lone indented fence", "    ```\n\nLAB\n"),
                                  ("an unclosed fence", "```\nstray\n\nLAB\n"))):
    check("lab heading seen with %s" % name, PAGE in put(plan("fence%d" % i), body.replace("LAB", "## LAB 1")))

# the page goes whole or not at all: 1,645 words and 9,146 characters of real-length sentences
HEAD_LINE = "## Front page (read in full every time)"
PARA = ("Name the real thing before anything else, in the words the person used for it, and say which mode this job is in. "
        "A round earns its spend only when it produces that thing from real material and someone can look at it. "
        "Count what the starting version already passes before trying to improve it.")
words = (PARA.split() * 40)[:1645 - len(HEAD_LINE.split()) - 1] + ["LAST-MARK"]
spare = 9146 - len(HEAD_LINE) - 2
lengths = lambda: len(" ".join(words))
i = 0
while lengths() != spare:   # nudge word lengths until the page is exactly the size wanted
    long = lengths() > spare
    if long and len(words[i % 1600]) > 2:
        words[i % 1600] = words[i % 1600][:-1]
    elif not long:
        words[i % 1600] += "s"
    i += 1
page = HEAD_LINE + "\n\n" + " ".join(words)
sop(page)
check("fixture: the page is 1,645 words and 9,146 characters", (len(page.split()), len(page)) == (1645, 9146))
ANCH = '## THE FRAME\n\n"make it lighter"\n\n### STATE\n\nthe open line\n\n%s\n'
WORDS = '- **His newest words:** 12-29 "count the runs first"'
f = plan("real", ANCH % WORDS)
d, t, rc = add(f, "## Phase 1: go")
print("      plain phase start, 9,146-character page: %d characters" % len(t))
check("plain phase start: the whole page and the newest words, under the limit",
      page in t and WORDS in t and len(t) <= 9500 and "cut here" not in t)
check("...and it is not owed: the next write adds nothing", put(f, "a note") == "")
f = plan("stall-real", ANCH % WORDS + "DONE LINES CLOSED (Phase 1): none\n")
d, t, rc = add(f, "DONE LINES CLOSED (Phase 2): none\n\n## Phase 3: DATA RUN, go")
check("stalled phase start: the note, the reader request and the newest words go now",
      d is None and "Two rounds have closed nothing." in t and "AUTO READER" in t and WORDS in t)
check("...and no part of the page, under the limit", PARA[:40] not in t and HEAD_LINE not in t and "cut here" not in t and len(t) <= 9500)
t = put(f, "a note")
check("...the whole page arrives on the next write", page in t and "cut here" not in t and len(t) <= 9500)
t = put(f, "another note")
check("...once; the still-owed reading line returns after it", HEAD_LINE not in t and t.startswith("READER OWED"))
f = plan("long-words", ANCH % ('- **His newest words:** 12-29 "' + "and count the runs " * 40 + '"'))
t = add(f, "## Phase 1: go")[1]
check("long newest words: the page waits whole, the words go", HEAD_LINE not in t and "count the runs" in t)
t = put(f, "a note")
check("...then comes whole on a plain edit", page in t and len(t) <= 9500)

# every reader gets the page on its first plan write, whatever headings the plan uses
def fire(tool, session, agent=None, /, **ti):
    payload = {"tool_name": tool, "cwd": T, "tool_input": ti, "session_id": session}
    if agent:
        payload.update(agent_id=agent, agent_type="general-purpose")
    r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps(payload), capture_output=True,
                       text=True, env=dict(os.environ, SPEEDBUMP_LOG=T + "/log", HOME=T + "/home", LIFEHACK_ROOT=NOTES, KINDS_SEEN=T + "/seen.json"))
    return json.loads(r.stdout)["hookSpecificOutput"].get("additionalContext", "") if r.stdout.strip() else ""


sop("## Front page (read in full every time)\n\nREAD-ONE")
NEW = "# t\n\n## FRAME\n\n## STATE\n\n## Method\n\n1. Round 1\n2. Final\n\n## Ledger\n"
new = PLANS + "/fresh.plan.md"
t = fire("Write", "S1", file_path=new, content=NEW)
open(new, "w", encoding="utf-8").write(NEW)
check("no Phase/Round/Lab heading: the first write delivers the page", PAGE in t and "READ-ONE" in t)
t = fire("Edit", "S1", file_path=new, old_string="## Ledger", new_string="## Ledger\n\n- a line")
check("a second write repeats nothing", PAGE not in t and LINE not in t)
other = plan("other")
check("same session, another plan: not repeated", PAGE not in fire("Edit", "S1", file_path=other, old_string="END", new_string="x\nEND"))
t = fire("Edit", "S1", "agent-a", file_path=new, old_string="## Ledger", new_string="## Ledger\n\n- sub")
u = fire("Edit", "S1", "agent-a", file_path=new, old_string="## Ledger", new_string="## Ledger\n\n- sub 2")
check("a sub-agent of a session that saw it gets the page, once", PAGE in t and PAGE not in u)
check("a second sub-agent gets its own", PAGE in fire("Edit", "S1", "agent-b", file_path=new, old_string="## Ledger", new_string="## Ledger\n- b"))
check("another session editing the same plan gets it", PAGE in fire("Edit", "S2", file_path=new, old_string="## Ledger", new_string="## Ledger\n- s2"))
check("Bash write by a new reader delivers", PAGE in fire("Bash", "S3", command="echo 'a note' >> '%s'" % new))
check("Bash read by a new reader is quiet", fire("Bash", "S4", command="grep -n FRAME '%s'" % new) == "")
sop("## Front page (read in full every time)\n\nREAD-TWO")
t = fire("Edit", "S1", file_path=new, old_string="## Ledger", new_string="## Ledger\n- changed")
u = fire("Edit", "S1", file_path=new, old_string="## Ledger", new_string="## Ledger\n- after")
check("a changed page is re-delivered, once", PAGE in t and "READ-TWO" in t and PAGE not in u)

os.remove(SOP)
q = plan("gone")
put(q, "DATA (Phase 0): none")   # spends this plan's once-a-day frame/STATE ask, which is not the front page's text
before = seen()
check("missing method document: lab heading and DATA line are silent",
      put(q, "## LAB 1") == "" and put(q, "DATA (Phase 1): none") == "" and seen() == before)
os.mkdir(SOP)
check("unreadable method document: silent, nothing marked", put(q, "## Round 2") == "" and seen() == before)
os.rmdir(SOP)
sop("## Something else\n\nnothing")
check("no front page section: a lab heading adds nothing", put(q, "## LAB 3") == "" and seen() == before)

os.remove(POINTER)
d, t, rc = add(plan("nopointer"), "## Phase 1: go")
check("no method document named: reminder only, nothing about it", "SPEED BUMP" in t and PAGE not in t and "front page" not in t.lower() and rc == 0)
r = subprocess.run(["bash", T + "/plugin/system/hooks/plan_speedbump.sh"], input=json.dumps({"tool_name": "Write", "cwd": T, "tool_input": {"file_path": PLANS + "/n.plan.md", "content": "## Phase 1: go\n"}}),
                   capture_output=True, text=True, env=dict(os.environ, HOME=T + "/empty", LIFEHACK_ROOT="", SPEEDBUMP_LOG=T + "/log"))
check("no notes folder set: silent, exit 0", r.stdout == "" and r.returncode == 0)
shutil.rmtree(T)
print("%d of %d held" % (total - fails, total))
sys.exit(1 if fails else 0)
