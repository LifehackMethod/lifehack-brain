#!/usr/bin/env python3
"""Count the stall stop (method stop 3) from a plan's phase-end records.

THE LINE, written in the plan's ledger (in the plan file) at the end of every phase:

    DONE LINES CLOSED (Phase <N>): <ids or none>

  - starts the line; only spaces or one "- " bullet may come before it. No bold, no table cell.
  - <N> is the phase's label (2, 3b). <ids> are the frame's done lines shown met in that phase
    (for example: 1, 4). If none closed, the value starts with the word none.
  - lessons and notes never count: nothing but these lines is read.
  - lines inside ``` fences, and the unfilled template (a value with "<"), are ignored.
  - one record per phase: a later line for the same phase corrects it, in place.

STALLED = the last two records (file order) both say none. UNKNOWN = fewer than two records.
The block lifts when a stall brief beside the plan (<plan-stem>.STALL-<YYYY-MM-DD>.md) quotes the
last record line exactly; quoting it is what shows the brief is newer than that line.

Usage: stall_check.py <plan file>
"""
import glob
import os
import re
import sys

FORMAT = "DONE LINES CLOSED (Phase <N>): <ids or none>"
RECORD = re.compile(r"^[ \t]*(?:- )?(DONE LINES CLOSED \(Phase ([^)\n]+)\):[ \t]*(\S[^\n]*?))[ \t]*$")


def records(text):
    """{phase: (line, closed_nothing)} in order of each phase's first record."""
    found, fence = {}, False
    for line in (text or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else RECORD.match(line)
        if m and "<" not in m.group(3):
            found[m.group(2).strip().lower()] = (m.group(1), bool(re.match(r"none\b", m.group(3), re.I)))
    return found


def verdict(found):
    """(status, last two as [(phase, line, closed_nothing)])."""
    last = [(p,) + v for p, v in list(found.items())[-2:]]
    if len(last) < 2:
        return "UNKNOWN", last
    return ("STALLED" if all(r[2] for r in last) else "OK"), last


def stem(plan_path):
    return os.path.basename(plan_path)[:-len(".plan.md")]


def brief_for(plan_path, line):
    """A stall brief beside the plan that quotes this record line, or None."""
    pattern = os.path.join(glob.escape(os.path.dirname(plan_path)), glob.escape(stem(plan_path)) + ".STALL-*.md")
    for path in sorted(glob.glob(pattern)):  # empty-ok: no brief found returns None, which keeps the block on
        with open(path, encoding="utf-8", errors="replace") as fh:
            if re.search(re.escape(line) + r"(?![\w,])", fh.read()):
                return path
    return None


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: stall_check.py <plan file>")
    with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
        found = records(fh.read())
    status, last = verdict(found)
    print("%s: %d phase-end record(s) read, %d saying none" % (status, len(found), sum(v[1] for v in found.values())))
    for _, line, _ in last:
        print("  " + line)
    if status == "STALLED":
        print("  stall brief: " + (brief_for(sys.argv[1], last[-1][1]) or "none found"))


if __name__ == "__main__":
    main()
