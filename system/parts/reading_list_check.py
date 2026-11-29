#!/usr/bin/env python3
# wired: called from .claude/skills/build/SKILL.md (before the first card), 2026-11-29
"""reading_list_check -- refuse a rulebook reading list that skipped, doubled or invented a file.  [Parts]

WHEN: before anyone builds, plans or audits. A strong model has been shown a menu of the
      plugin's canon and has written one line per rulebook saying IN, OUT or ALWAYS. This
      part prints that menu (--menu) and then checks the written list (--check).

WHAT: --menu   prints every live canon file with its length, its purpose / read_when
               lines (if it has them) and its headings, so the chooser can pick.
      --check  reads the chooser's list and refuses it, with every problem named, when:
               a live file has no line (MISSING), a file has two lines (DOUBLE), a line
               names a path that is not a live canon file (OUTSIDE), an IN has no task
               quote (NO-TASK) or no rule at all (NO-RULE), or an IN names one or more
               rules (each a quoted rule: "..." segment) and each rule that is not a real
               heading of that file gets its own FAKE-RULE line naming the heading, an OUT has no reason (NO-REASON), the wording
               is "might be relevant" / "only where relevant" in the task or in any rule
               (VAGUE), an always-read file
               is marked IN or OUT (NOT-ALWAYS), or another file is marked ALWAYS
               (BAD-ALWAYS). On a pass it prints the counts and the batches the reading
               tool should be fed (at most 2664 lines and 8 files each).
      Live files are canon/*.md and canon/components/*.md, history files left out.

WHY:  the cheap version of the builders' first stop (manual-rebuild step 3 design). Code
      compares and counts; the model only judges. It proves no rulebook was skipped
      silently and every IN names a real heading. It CANNOT prove the chooser was right:
      whether an OUT was a good call is still for a person or a later check to look at.

USAGE
  reading_list_check.py --menu [--canon DIR]
  reading_list_check.py --check LISTFILE [--canon DIR] [--json]
  reading_list_check.py --selftest

EXIT CODES (the part contract)
  0  PASS / menu printed
  1  REFUSED         -- the list has at least one problem (all printed)
  2  CANNOT JUDGE    -- list unreadable or empty, canon has no live files, or the
                        always-read list names a file that is not live (stale list)
"""

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

OK, REFUSED, CANNOT_JUDGE = 0, 1, 2

# The files every reading list must mark ALWAYS: canonical principles, the vision, the
# security canon and build conformance (autoplan scope, step 0 "always read").
ALWAYS = (
    "canon/canonical-principles-sop.md",
    "canon/v2-architecture-vision.md",
    "canon/security-canon.md",
    "canon/build-conformance-sop.md",
)

# The reading tool's tested size: one batch holds at most this many lines and files.
BATCH_LINES = 2664
BATCH_FILES = 8

_LINE_RX = re.compile(r"^\s*(?:-\s+)?(IN|OUT|ALWAYS)\s+(\S+)(.*)$")
_HEAD_RX = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


def default_canon():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(os.path.dirname(here)), "canon")


def _read_lines(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().splitlines()


def live_files(canon):
    """Return sorted {'canon/x.md', 'canon/components/y.md'} that exist under canon."""
    found = []
    for sub, prefix in (("", "canon/"), ("components", "canon/components/")):
        d = os.path.join(canon, sub) if sub else canon
        if not os.path.isdir(d):
            continue
        for name in os.listdir(d):
            if name.endswith(".md") and not name.endswith(".history.md") \
                    and os.path.isfile(os.path.join(d, name)):
                found.append(prefix + name)
    return sorted(found)


def abs_path(canon, rel):
    return os.path.join(canon, rel[len("canon/"):])


def headings(lines):
    """Every # to ###### heading line outside ``` fences, as (level, raw_text, line)."""
    out, fenced = [], False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = _HEAD_RX.match(line)
        if m:
            out.append((len(m.group(1)), m.group(2), line))
    return out


def norm(text):
    """Normalise a heading for comparison only: no #, no bold/italic/backticks, no
    trailing . or :, collapsed spaces, lowercase."""
    t = text.strip().lstrip("#").replace("**", "").replace("*", "").replace("`", "")
    t = re.sub(r"\s+", " ", t).strip().rstrip(".:").strip()
    return t.lower()


# ------------------------------------------------------------------ menu

def menu(canon, files):
    out = []
    for rel in files:
        lines = _read_lines(abs_path(canon, rel))
        out.append(f"== {rel} ({len(lines)} lines)")
        for line in lines[:20]:
            if line.startswith(("purpose:", "read_when:")):
                out.append(line)
        for lvl, _txt, line in headings(lines):
            if lvl <= 3:
                out.append(line)
    return out


# ------------------------------------------------------------------ check

def parse_list(text):
    """Return [(kind, path, rest)] for every IN/OUT/ALWAYS line; other lines ignored."""
    entries = []
    for line in text.splitlines():
        m = _LINE_RX.match(line)
        if not m:
            continue
        path = m.group(2).strip("`").rstrip("|").strip("`")
        if "/" not in path and not path.endswith(".md"):
            continue  # ordinary prose that happens to start with a capital IN / OUT
        entries.append((m.group(1), path, m.group(3)))
    return entries


def _in_fields(rest):
    """Return (task, [rule, ...]). An IN may carry one or more rule: "..." segments."""
    task = re.search(r'task:\s*"(.*?)"\s*(?:\||$)', rest)
    rules = [r.strip() for r in re.findall(r'rule:\s*"(.*?)"', rest)]
    return (task.group(1).strip() if task else ""), [r for r in rules if r]


def _vague(*texts):
    low = " ".join(texts).lower()
    return "might be relevant" in low or "only where relevant" in low


def judge(canon, files, entries, always):
    """Return (problems, result). problems = [(code, path, reason)]."""
    problems = []
    live = set(files)
    by_path = {}
    for kind, path, rest in entries:
        if path not in live:
            problems.append(("OUTSIDE", path,
                             "not a live canon file (made up, archived, history, or elsewhere)"))
            continue
        by_path.setdefault(path, []).append((kind, rest))
    head_cache = {}
    for path in files:
        lines_for = by_path.get(path, [])
        if not lines_for:
            problems.append(("MISSING", path, "a live canon file with no line in the list"))
            continue
        if len(lines_for) > 1:
            problems.append(("DOUBLE", path, f"{len(lines_for)} lines for one file"))
        is_always = path in always
        for kind, rest in lines_for:
            if is_always and kind != "ALWAYS":
                problems.append(("NOT-ALWAYS", path, f"always-read file marked {kind}"))
            if kind == "ALWAYS" and not is_always:
                problems.append(("BAD-ALWAYS", path, "not an always-read file but marked ALWAYS"))
            if kind == "OUT":
                reason = rest.strip().lstrip("|").strip()
                if not reason:
                    problems.append(("NO-REASON", path, "OUT with no reason"))
                elif _vague(reason):
                    problems.append(("VAGUE", path, "reason says might be relevant"))
            if kind == "IN" and not is_always:
                task, rules = _in_fields(rest)
                if not task:
                    problems.append(("NO-TASK", path, "IN without a quoted task"))
                if not rules:
                    problems.append(("NO-RULE", path, "IN without a quoted rule"))
                if _vague(task, *rules):
                    problems.append(("VAGUE", path,
                                     "wording is 'might be relevant' / 'only where relevant'"))
                for rule in rules:
                    if path not in head_cache:
                        head_cache[path] = {norm(t) for _l, t, _x in
                                            headings(_read_lines(abs_path(canon, path)))}
                    if norm(rule) not in head_cache[path]:
                        problems.append(("FAKE-RULE", path,
                                         f"rule {rule!r} is not a heading of that file"))
    return problems, by_path


def batches(read_items):
    """Greedy, in order. read_items = [(path, lines)]. Returns [{'files','lines','oversize'}]."""
    out, cur = [], None
    for path, n in read_items:
        if n > BATCH_LINES:
            if cur:
                out.append(cur)
                cur = None
            out.append({"files": [path], "lines": n, "oversize": True})
            continue
        if cur and (cur["lines"] + n > BATCH_LINES or len(cur["files"]) >= BATCH_FILES):
            out.append(cur)
            cur = None
        if cur is None:
            cur = {"files": [], "lines": 0, "oversize": False}
        cur["files"].append(path)
        cur["lines"] += n
    if cur:
        out.append(cur)
    return out


def run_check(canon, listfile, always, as_json):
    files = live_files(canon)
    if not files:
        print(f"CANNOT JUDGE: canon has no live files under {canon!r}", file=sys.stderr)
        return CANNOT_JUDGE
    stale = [a for a in always if a not in files]
    if stale:
        print(f"CANNOT JUDGE: the always-read list is stale, not live files: {stale}",
              file=sys.stderr)
        return CANNOT_JUDGE
    try:
        with open(listfile, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"CANNOT JUDGE: list file unreadable: {e}", file=sys.stderr)
        return CANNOT_JUDGE
    entries = parse_list(text)
    if not entries:
        print("CANNOT JUDGE: the list has no IN / OUT / ALWAYS lines", file=sys.stderr)
        return CANNOT_JUDGE
    problems, _by = judge(canon, files, entries, always)
    if problems:
        for code, path, why in problems:
            print(f"REFUSED {code} {path}: {why}")
        return REFUSED
    kinds = {}
    for kind, path, _rest in entries:
        kinds[path] = kind
    n_in = sum(1 for k in kinds.values() if k == "IN")
    n_out = sum(1 for k in kinds.values() if k == "OUT")
    n_always = sum(1 for k in kinds.values() if k == "ALWAYS")
    seen, reads = set(), []
    # ALWAYS first, then IN in the order the chooser listed them
    always_first = [p for k, p, _r in entries if k == "ALWAYS"] + \
                   [p for k, p, _r in entries if k == "IN"]
    for p in always_first:
        if p not in seen:
            seen.add(p)
            reads.append((p, len(_read_lines(abs_path(canon, p)))))
    bl = batches(reads)
    if as_json:
        print(json.dumps({"verdict": "PASS", "enumerated": len(files), "in": n_in,
                          "out": n_out, "always": n_always,
                          "read": [{"path": p, "lines": n} for p, n in reads],
                          "batches": bl}, indent=2))
        return OK
    print(f"PASS in={n_in} out={n_out} always={n_always} (checked {len(files)} live canon files)")
    for p, n in reads:
        print(f"READ {p} {n}")
    for i, b in enumerate(bl, 1):
        tag = " OVERSIZE" if b["oversize"] else ""
        print(f"BATCH {i} files={len(b['files'])} lines={b['lines']}{tag}: " + " ".join(b["files"]))
    return OK


def main(argv=None, always=ALWAYS):
    ap = argparse.ArgumentParser(description="reading_list_check -- menu and check for a canon reading list")
    ap.add_argument("--menu", action="store_true")
    ap.add_argument("--check", metavar="LISTFILE")
    ap.add_argument("--canon", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    canon = os.path.abspath(args.canon) if args.canon else default_canon()
    if args.menu:
        files = live_files(canon)
        if not files:
            print(f"CANNOT JUDGE: canon has no live files under {canon!r}", file=sys.stderr)
            return CANNOT_JUDGE
        print("\n".join(menu(canon, files)))
        return OK
    if args.check:
        return run_check(canon, args.check, always, args.json)
    print("CANNOT JUDGE: give --menu, --check LISTFILE or --selftest", file=sys.stderr)
    return CANNOT_JUDGE


# ---------------------------------------------------------------- self-test

_FILES = {
    "alpha.md": "---\npurpose: the first rulebook\nread_when: starting anything\n---\n"
                "# Alpha rules\n\n## Keep it simple.\n\ntext\n\n```\n# not a heading\n```\n"
                "text\n",
    "beta.md": "# Beta\n\n## Saving files\n\nline\n",
    "gamma.md": "# Gamma\n\n## Reading things\n\n### **Bold `Deep` Rule**:\n",
    "gamma.history.md": "# Gamma history\n\n## Old stuff\n",
    "components/comp.md": "# Component\n\n## How it works\n",
}
_TEST_ALWAYS = ("canon/alpha.md", "canon/beta.md")
_TASK = '"save a file"'
_GOOD = (
    "ALWAYS canon/alpha.md\n"
    "ALWAYS canon/beta.md\n"
    f'IN canon/gamma.md | task: {_TASK} | rule: "Reading things"\n'
    "OUT canon/components/comp.md | it is about something else entirely\n"
)


def selftest():
    ok = True

    def report(label, passed, detail=""):
        nonlocal ok
        ok = ok and passed
        print(f"[{'PASS' if passed else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")

    print("reading_list_check --selftest")
    with tempfile.TemporaryDirectory() as td:
        canon = os.path.join(td, "canon")
        os.makedirs(os.path.join(canon, "components"))
        for name, body in _FILES.items():
            with open(os.path.join(canon, name), "w", encoding="utf-8") as fh:
                fh.write(body)
        listp = os.path.join(td, "list.txt")

        def run(text, extra=(), always=_TEST_ALWAYS):
            with open(listp, "w", encoding="utf-8") as fh:
                fh.write(text)
            buf, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = main(["--check", listp, "--canon", canon, *extra], always=always)
            return rc, buf.getvalue(), err.getvalue()

        def refused(label, text, code):
            rc, out, _e = run(text)
            report(label, rc == REFUSED and f"REFUSED {code} " in out, f"exit {rc}: {out.strip()[:90]}")

        files = live_files(canon)
        report("live files exclude history, include components",
               files == ["canon/alpha.md", "canon/beta.md", "canon/components/comp.md",
                         "canon/gamma.md"], str(files))

        rc, out, _e = run(_GOOD)
        report("GOOD list passes with right counts",
               rc == OK and "PASS in=1 out=1 always=2" in out, out.splitlines()[0] if out else "")
        want = "BATCH 1 files=3 lines=%d" % sum(
            len(_read_lines(os.path.join(canon, n))) for n in ("alpha.md", "beta.md", "gamma.md"))
        report("GOOD list batches: ALWAYS first, one batch, code-counted", want in out, want)

        rc, out, _e = run(_GOOD, ("--json",))
        try:
            j = json.loads(out)
            report("--json prints the same result as one object",
                   rc == OK and j["in"] == 1 and j["always"] == 2 and len(j["batches"]) == 1)
        except json.JSONDecodeError:
            report("--json prints the same result as one object", False, out[:80])

        refused("missing file refused", _GOOD.replace(
            "OUT canon/components/comp.md | it is about something else entirely\n", ""), "MISSING")
        refused("double file refused", _GOOD + "OUT canon/gamma.md | no\n", "DOUBLE")
        refused("archive path refused", _GOOD + "OUT archive/old.md | gone\n", "OUTSIDE")
        refused("history file refused", _GOOD + "OUT canon/gamma.history.md | old\n", "OUTSIDE")
        refused("fake heading refused", _GOOD.replace("Reading things", "Made up heading"),
                "FAKE-RULE")
        refused("IN with no task refused",
                _GOOD.replace(f"task: {_TASK}", 'task: ""'), "NO-TASK")
        refused("IN with no rule refused",
                _GOOD.replace(' | rule: "Reading things"', ""), "NO-RULE")
        refused("OUT with no reason refused",
                _GOOD.replace(" | it is about something else entirely", ""), "NO-REASON")
        refused("'might be relevant' refused",
                _GOOD.replace("save a file", "might be relevant to files"), "VAGUE")
        refused("'only where relevant' refused",
                _GOOD.replace("it is about something else entirely", "only where relevant"),
                "VAGUE")
        refused("ALWAYS file marked OUT refused",
                _GOOD.replace("ALWAYS canon/beta.md", "OUT canon/beta.md | nope"), "NOT-ALWAYS")
        refused("non-always file marked ALWAYS refused",
                _GOOD.replace('IN canon/gamma.md | task: "save a file" | rule: "Reading things"',
                              "ALWAYS canon/gamma.md"), "BAD-ALWAYS")

        rc, out, _e = run("IN canon/gamma.md | task: x | rule:\nOUT canon/nope.md\n")
        report("every problem is printed, not just the first",
               rc == REFUSED and out.count("REFUSED") >= 4, f"{out.count('REFUSED')} lines")

        rc, out, err = run("")
        report("empty list -> exit 2", rc == CANNOT_JUDGE and "CANNOT JUDGE" in err, f"exit {rc}")
        rc, out, err = run("just words, no list at all\n")
        report("list with no IN/OUT/ALWAYS lines -> exit 2", rc == CANNOT_JUDGE, f"exit {rc}")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = main(["--check", os.path.join(td, "nope.txt"), "--canon", canon],
                      always=_TEST_ALWAYS)
        report("unreadable list -> exit 2", rc == CANNOT_JUDGE, f"exit {rc}")
        rc, _o, _e = run(_GOOD, always=("canon/alpha.md", "canon/ghost.md"))
        report("always-list naming a non-live file -> exit 2 (stale list)", rc == CANNOT_JUDGE,
               f"exit {rc}")

        edge = ("Here is my list, thanks.\n\n"
                "  - ALWAYS canon/alpha.md\n"
                "-   ALWAYS   canon/beta.md\n"
                '   IN   canon/gamma.md  |  task: "save a file"  |  rule: "reading things:"\n'
                "- OUT canon/components/comp.md | different topic\n\n"
                "IN the end that is all.\nOUT of time, sorry.\n")
        rc, out, _e = run(edge)
        report("honest edge: prose, bullets, mixed spacing, heading case/colon passes",
               rc == OK and "in=1 out=1 always=2" in out, f"exit {rc}")
        tail = "ALWAYS canon/alpha.md\nALWAYS canon/beta.md\nOUT canon/components/comp.md | no\n"
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "Bold Deep Rule"\n' + tail)
        report("heading written with bold, backticks and colon matches after normalising",
               rc == OK, out.splitlines()[0] if out else "")
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "Deep Rule"\n' + tail)
        report("no fuzzy matching: a partial heading ('Deep Rule') is refused",
               rc == REFUSED and "FAKE-RULE" in out)
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "not a heading"\n' + tail)
        report("a line inside a ``` fence is not a heading", rc == REFUSED and "FAKE-RULE" in out)
        rc, out, _e = run(_GOOD + _GOOD)
        report("padded case: list repeated twice -> DOUBLE",
               rc == REFUSED and "REFUSED DOUBLE canon/alpha.md" in out, f"exit {rc}")

        # several rules per IN
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "Reading things" | rule: "Bold Deep Rule"\n' + tail)
        report("(a) IN with two real headings passes", rc == OK, out.splitlines()[0] if out else "")
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "Reading things" | rule: "Made up heading"\n' + tail)
        report("(b) IN with one real and one made-up heading -> REFUSED FAKE-RULE",
               rc == REFUSED and "REFUSED FAKE-RULE canon/gamma.md" in out
               and "Made up heading" in out and "Reading things" not in out, out.strip()[:120])
        rc, out, _e = run('IN canon/gamma.md | task: "x" | rule: "Reading things" | rule: "Bold Deep Rule"\n' + tail)
        report("(c) headings written without leading # marks pass", rc == OK, out.splitlines()[0] if out else "")

        # batching arithmetic
        b = batches([("a", 2000), ("b", 700), ("c", 3000), ("d", 10)])
        report("batches split at 2664 lines and mark a single oversize file",
               [x["files"] for x in b] == [["a"], ["b"], ["c"], ["d"]] and b[2]["oversize"]
               and not b[0]["oversize"], str([(x["files"], x["lines"]) for x in b]))
        b = batches([(str(i), 1) for i in range(9)])
        report("batches split at 8 files", [len(x["files"]) for x in b] == [8, 1])

        rc, out, _e = run(_GOOD)  # keep listp valid for menu run below
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--menu", "--canon", canon])
        m = buf.getvalue()
        report("--menu: names, line counts, purpose/read_when, headings, skips fences/history",
               rc == OK and "== canon/alpha.md (14 lines)" in m and "purpose: the first rulebook" in m
               and "read_when: starting anything" in m and "## Keep it simple." in m
               and "# not a heading" not in m and "history" not in m
               and "== canon/components/comp.md (3 lines)" in m, f"exit {rc}")

        # real CLI process: exit codes forced for real
        me = os.path.abspath(__file__)
        p = subprocess.run([sys.executable, me, "--check", listp, "--canon", canon],
                           capture_output=True, text=True)
        report("CLI process: real always-list absent from fixture -> exit 2",
               p.returncode == CANNOT_JUDGE, f"exit {p.returncode}")
        empty = os.path.join(td, "emptycanon")
        os.makedirs(empty)
        p = subprocess.run([sys.executable, me, "--menu", "--canon", empty],
                           capture_output=True, text=True)
        report("CLI process: --menu on empty canon -> exit 2", p.returncode == CANNOT_JUDGE,
               f"exit {p.returncode}")
        p = subprocess.run([sys.executable, me, "--menu", "--canon", canon],
                           capture_output=True, text=True)
        report("CLI process: --menu -> exit 0", p.returncode == OK, f"exit {p.returncode}")

    print("SELFTEST:", "PASS" if ok else "FAIL")
    return OK if ok else REFUSED


if __name__ == "__main__":
    sys.exit(main())
