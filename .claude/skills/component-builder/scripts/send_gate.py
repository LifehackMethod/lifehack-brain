#!/usr/bin/env python3
"""T3, the send gate (SK1 1.6).

A page is released only when gate.md holds a PASS from BOTH page readers for the
page exactly as it is now (same sha256), or the page's first line starts with
UNFINISHED. The pass file is removed first and written only on PASS.

gate.md lines:  PASS<TAB>claims|cold<TAB><sha256>
                FAIL<TAB>claims|cold<TAB><sha256><TAB><why>
The last verdict a reader gave for that sha256 is the one that counts.
Exit 0 PASS, 1 FAIL, 2 unusable input.
"""
import argparse
import hashlib
import os
import re
import signal
import sys
import time

SPEC = "SK1 1.6"
LIMIT = 20
READERS = ("claims", "cold")


def stop(code, why, do):
    print("FAIL: %s. Do instead: %s. Spec: %s." % (why, do, SPEC))
    sys.exit(code)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        stop(2, "bad arguments (%s)" % message, "run with --page FILE --gate FILE --pass FILE")


def read(path, what):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
        return raw, raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as err:
        stop(2, "cannot read %s (%s)" % (what, type(err).__name__),
             "write %s as a UTF-8 text file, then run the gate again" % what)


def verdicts(text):
    """Return [(verdict, reader, sha)] for every well-formed line; refuse a broken one."""
    out = []
    for number, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        if not line.startswith(("PASS", "FAIL")):
            continue
        fields = line.split("\t")
        if len(fields) < 3 or fields[1] not in READERS or not re.fullmatch(r"[0-9a-f]{64}", fields[2].strip()):
            stop(2, "gate.md line %d is not in the gate's form" % number,
                 "write 'PASS or FAIL, tab, claims or cold, tab, the page's sha256'")
        out.append((fields[0], fields[1], fields[2].strip()))
    return out


def main(argv=None):
    parser = Parser(description="T3 send gate")
    parser.add_argument("--page", required=True)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--pass", dest="passfile", required=True)
    args = parser.parse_args(argv)
    signal.signal(signal.SIGALRM, lambda *_: stop(2, "the send gate ran past its %d second limit" % LIMIT,
                                                  "check that the files are ordinary files and run it again"))
    signal.alarm(LIMIT)

    if os.path.realpath(args.passfile) in (os.path.realpath(args.page), os.path.realpath(args.gate)):
        stop(2, "the pass file path is one of the input files", "give --pass its own file in the step's out folder")
    if os.path.isfile(args.passfile):
        os.remove(args.passfile)

    raw, page = read(args.page, "the page")
    if not page.strip():
        stop(1, "the page is empty", "write the page, then have both page readers read it")
    digest = hashlib.sha256(raw).hexdigest()
    unfinished = page.lstrip().split("\n")[0].startswith("UNFINISHED")

    if not unfinished:
        if not os.path.isfile(args.gate):
            stop(1, "gate.md is missing, so no page reader has passed the page",
                 "run both page readers on the page and record their verdicts in gate.md")
        _, gate = read(args.gate, "gate.md")
        rows = verdicts(gate)
        missing = []
        for reader in READERS:
            mine = [v for v, r, s in rows if r == reader and s == digest]
            if mine and mine[-1] == "PASS":
                continue
            if mine:
                why = "failed this page"
            elif any(r == reader and v == "PASS" for v, r, _ in rows):
                why = "passed an earlier version, the page was edited after its PASS"
            else:
                why = "has not passed it"
            missing.append("the %s reader %s" % (reader, why))
        if missing:
            stop(1, "page not released: %s" % "; ".join(missing),
                 "have both page readers read the page as it is now and run the gate again, "
                 "or if it cannot pass put UNFINISHED on its first line with the open list")

    with open(args.passfile + ".tmp", "w", encoding="utf-8") as handle:
        handle.write("PASS %s %s%s\n" % (digest, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                         " UNFINISHED" if unfinished else ""))
    os.replace(args.passfile + ".tmp", args.passfile)
    print("PASS: " + ("the page is marked UNFINISHED and goes out as that"
                      if unfinished else "both page readers passed the page as it is now"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
