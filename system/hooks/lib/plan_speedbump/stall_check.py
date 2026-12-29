#!/usr/bin/env python3
"""Count the stall stop (method stop 3) from a plan's phase-end records.

THE LINE, written in the plan's ledger (in the plan file) at the end of every phase:

    DONE LINES CLOSED (Phase <N>): <ids or none>      (or "(Round <N>)"; a lab line is not a record, as a lab is no phase)

  - starts the line; only spaces or one "- " bullet may come before it. No bold, no table cell.
  - <N> is the phase's label (2, 3b). <ids> are the frame's done lines shown met in that phase
    (for example: 1, 4). If none closed, the value starts with the word none.
  - lessons and notes never count: nothing but these lines is read.
  - lines inside ``` fences, the unfilled template (a value with "<") and a pending "none yet" are ignored.
  - one record per phase or round: a later line for the same one corrects it, in place.

STALLED = the last two records (file order) both say none. UNKNOWN = fewer than two records.
The speed bump adds a note when STALLED; it never refuses a write for it.

Usage: stall_check.py <plan file>
"""
import re
import sys

FORMAT = "DONE LINES CLOSED (Phase <N>): <ids or none>"
RECORD = re.compile(r"^[ \t]*(?:- )?(DONE LINES CLOSED \(((?:Phase|Round) [^)\n]+)\):[ \t]*(\S[^\n]*?))[ \t]*$")


def records(text):
    """{phase: (line, closed_nothing)} in order of each phase's first record."""
    found, fence = {}, False
    for line in (text or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else RECORD.match(line)
        if m and "<" not in m.group(3) and not re.match(r"none yet\b", m.group(3), re.I):
            found[m.group(2).strip().lower()] = (m.group(1), bool(re.match(r"none\b", m.group(3), re.I)))
    return found


def verdict(found):
    """(status, last two as [(phase, line, closed_nothing)])."""
    last = [(p,) + v for p, v in list(found.items())[-2:]]
    if len(last) < 2:
        return "UNKNOWN", last
    return ("STALLED" if all(r[2] for r in last) else "OK"), last


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: stall_check.py <plan file>")
    with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
        found = records(fh.read())
    status, last = verdict(found)
    print("%s: %d phase-end record(s) read, %d saying none" % (status, len(found), sum(v[1] for v in found.values())))
    for _, line, _ in last:
        print("  " + line)


if __name__ == "__main__":
    main()
