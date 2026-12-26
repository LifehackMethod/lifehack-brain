#!/usr/bin/env python3
"""T2, the held-items check (SK1 5.2, 7.1).

Refuses the hand-off while an item always the person's has no answer in their
words, and, with --page, refuses a final page that leaves out an open item.
The pass file is removed first and written only on PASS.

Line forms code reads:
  open file     ITEM <id> | <tag> | <tag> | <text>
                tags read: ALWAYS-HIS, OPEN, TO-HIM (other fields are free text)
                a file with nothing open says so with a line: NO ITEMS
  answers file  <id>: <the person's answer>      (the last line for an id wins)
An "approve all" acceptance never answers an ALWAYS-HIS item.
Exit 0 PASS, 1 FAIL, 2 unusable input.
"""
import argparse
import hashlib
import os
import re
import signal
import sys
import time

LIMIT = 20
BLANKET = re.compile(r"^\W*(accepted with )?approve[d]? all\W*$", re.I)


def stop(code, why, do, spec="SK1 7.1"):
    print("FAIL: %s. Do instead: %s. Spec: %s." % (why, do, spec))
    sys.exit(code)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        stop(2, "bad arguments (%s)" % message, "run with --open FILE --answers FILE --pass FILE [--page FILE]")


def read(path, what):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
        return raw, raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as err:
        stop(2, "cannot read %s (%s)" % (what, type(err).__name__),
             "write %s as a UTF-8 text file, then run the check again" % what)


def items(text):
    """Return {id: set of tags}. A line that names a tag but is not an ITEM line is refused."""
    out = {}
    nothing = False
    for number, line in enumerate(text.split("\n"), 1):
        line = line.strip()
        found = re.match(r"^(?:[-*]\s+)?ITEM\s+([A-Za-z0-9_.-]+)\s*\|(.*)$", line)
        if found:
            tags = {field.strip() for field in found.group(2).split("|")}
            out.setdefault(found.group(1), set()).update(tags & {"ALWAYS-HIS", "OPEN", "TO-HIM"})
        elif line == "NO ITEMS":
            nothing = True
        elif line and not line.startswith("#") and ("ALWAYS-HIS" in line or line.startswith("ITEM")):
            stop(2, "line %d of the open file looks like an item but is not readable" % number,
                 "write it as 'ITEM <id> | ALWAYS-HIS | <text>'")
    if not out and not nothing:
        stop(2, "the open file lists no items and does not say NO ITEMS",
             "list each as 'ITEM <id> | <tag> | <text>', or write the line NO ITEMS")
    return out


def answers(text):
    out = {}
    for line in text.split("\n"):
        found = re.match(r"^\s*(?:[-*]\s+)?([A-Za-z0-9_.-]+)\s*:(.*)$", line)
        if found:
            out[found.group(1)] = found.group(2).strip()
    return out


def main(argv=None):
    parser = Parser(description="T2 held-items check")
    parser.add_argument("--open", dest="openfile", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--pass", dest="passfile", required=True)
    parser.add_argument("--page")
    args = parser.parse_args(argv)
    signal.signal(signal.SIGALRM, lambda *_: stop(2, "the held-items check ran past its %d second limit" % LIMIT,
                                                  "check that the files are ordinary files and run it again"))
    signal.alarm(LIMIT)

    inputs = [os.path.realpath(p) for p in (args.openfile, args.answers, args.page) if p]
    if os.path.realpath(args.passfile) in inputs:
        stop(2, "the pass file path is one of the input files", "give --pass its own file in the step's out folder")
    if os.path.isfile(args.passfile):
        os.remove(args.passfile)

    raw, open_text = read(args.openfile, "the open file")
    listed = items(open_text)

    if args.page:
        # The final page: every open item is shown. Answers are not due yet.
        raw, page = read(args.page, "the page")
        missing = [i for i, tags in listed.items()
                   if tags and not re.search(r"(?<![\w.-])%s(?![\w-]|\.\w)" % re.escape(i), page)]
        if missing:
            stop(1, "the final page leaves out open items: %s" % ", ".join(missing),
                 "put each on the page under its id, then have both page readers read it again", "SK1 5.2")
        done = "every open item is on the page"
    else:
        _, answer_text = read(args.answers, "the answers file")
        given = answers(answer_text)
        waiting = [i for i, tags in listed.items() if "ALWAYS-HIS" in tags
                   and (not re.search(r"\w", given.get(i, "")) or BLANKET.match(given.get(i, "")))]
        if waiting:
            stop(1, "items that are always the person's have no answer in their words: %s" % ", ".join(waiting),
                 "keep the stop open, name these items to them and write each answer as '<id>: <answer>' "
                 "(an approve-all does not count)")
        done = "every item that is always the person's has an answer"

    with open(args.passfile + ".tmp", "w", encoding="utf-8") as handle:
        handle.write("PASS %s %s\n" % (hashlib.sha256(raw).hexdigest(),
                                       time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    os.replace(args.passfile + ".tmp", args.passfile)
    print("PASS: " + done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
