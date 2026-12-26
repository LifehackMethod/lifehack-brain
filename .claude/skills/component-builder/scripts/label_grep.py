#!/usr/bin/env python3
"""Refuse private shorthand in files that ship: ruling id labels, and paths into a home or notes folder.

USAGE   python3 label_grep.py DIR [--exclude REL_PATH ...]
EXIT    0 PASS, 1 FAIL (one FAIL line per finding), 2 unusable input.

REFUSED
  - ruling id labels: the letters FB, or K, R, Q or E, followed by a number (FB may be spaced or
    hyphenated from its number), bare or inside brackets.
  - a named home folder (macOS, Linux or Windows form).
  - the Desktop, Documents, Downloads or Library folder written from the home shortcut.
  - cloud drive sync paths, the private notes and code folder names, and the notes project folders.

IGNORED (on purpose, to keep false alarms low)
  - "Q&A" and any letter not followed by a digit.
  - a letter and number that is part of a longer word, hex value, escape, colour code, percent
    encoding, version string or number (0xE8, #E15, %E2, U+E000, 1.5E10, v2.R1, K8s, R2D2, E2E).
  - a calendar quarter written next to a four digit year.
  - a code after a "noqa:" lint comment.
  - home paths written as a placeholder (angle brackets, a variable or braces instead of a name).
  - the home shortcut into the plugin or config folders.
  - labels with other letters (for example F or SW numbers) are not looked for.
  - __pycache__ folders, and the folder of planted test cases, tests/fixtures/guards/planted under
    DIR or DIR/scripts (it holds refused text on purpose). Scan that folder directly to see it fail.
KNOWN FALSE ALARM: a spreadsheet cell such as column E row 2 reads as a label. Reword it.
"""
import argparse
import os
import re
import signal
import sys

SPEC = "SK1 section 1 (ships in a public plugin with nothing personal in it)"
TIME_LIMIT = 60
PLANTED = ("tests/fixtures/guards/planted", "scripts/tests/fixtures/guards/planted")

# Not inside a longer token: no letter, digit or one of these just before; no letter, digit,
# percent sign or decimal part just after.
_BEFORE = r"(?<![A-Za-z0-9_#.%\\+&$=/])"
_AFTER = r"(?![A-Za-z0-9_%]|\.\d)"
LABEL = re.compile(_BEFORE + r"(?:FB[ \-]?\d{1,4}|[KRQE]\d{1,4})" + _AFTER)
YEAR_BEFORE = re.compile(r"(?:19|20)\d\d[ \-]$")
YEAR_AFTER = re.compile(r"^[ \-](?:19|20)\d\d(?!\d)")
LINT_CODE = re.compile(r"noqa:\s*(?:[A-Z]+\d+[ ,]+)*$")

# Folder names are split in two so that this file does not trip its own scan.
PATHS = (
    ("a named home folder", re.compile(r"/(?:Users|home)/(?!Shared\b)[A-Za-z0-9._\-]+")),
    ("a named home folder", re.compile(r"[A-Za-z]:\\+Users\\+[A-Za-z0-9._\-]+")),
    ("a personal folder under the home shortcut",
     re.compile(r"(?:~|\$HOME|\$\{HOME\})/(?:Desktop|Documents|Downloads|Library)\b")),
    ("a cloud drive path", re.compile(r"Cloud" r"Storage|Google" r"Drive-|My" r" Drive/|Mobile" r" Documents/")),
    ("a private notes or code folder", re.compile(r"_Claude" r"Ops|skills/Claude" r"Ops")),
    ("a notes project folder", re.compile(r"\bstate/projects/[A-Za-z0-9]")),
)

LABEL_FIX = "say the rule in plain words or cite a spec step"
PATH_FIX = "use the home shortcut into the plugin, an argument, or the brain folder found at run time"


class Unusable(Exception):
    pass


def labels_in(line):
    for m in LABEL.finditer(line):
        found = m.group(0)
        before = line[:m.start()]
        if LINT_CODE.search(before):
            continue
        if re.fullmatch(r"Q[1-4]", found) and (
                YEAR_BEFORE.search(before) or YEAR_AFTER.search(line[m.end():])):
            continue
        yield found


def findings_in(line):
    for found in labels_in(line):
        yield "ruling id label", found, LABEL_FIX
    for what, pattern in PATHS:
        for m in pattern.finditer(line):
            yield what, m.group(0), PATH_FIX


def walk(root, excludes):
    def excluded(rel):
        return any(rel == e or rel.startswith(e + "/") for e in excludes)

    def onerror(err):
        raise Unusable(f"a folder cannot be listed ({err.filename})")

    for folder, dirs, files in os.walk(root, onerror=onerror):
        rel_folder = os.path.relpath(folder, root).replace(os.sep, "/")
        prefix = "" if rel_folder == "." else rel_folder + "/"
        dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not excluded(prefix + d))
        for name in sorted(files):
            if not name.endswith(".pyc") and not excluded(prefix + name):
                yield prefix + name, os.path.join(folder, name)


def scan(root, excludes):
    hits, count = [], 0
    for rel, path in walk(root, excludes):
        count += 1
        # The file's own path ships too, so it is read as line 0.
        lines = [rel]
        try:
            with open(path, "rb") as fh:
                lines += fh.read().decode("utf-8", "replace").splitlines()
        except OSError as err:
            raise Unusable(f"{rel} cannot be read ({type(err).__name__})")
        for number, line in enumerate(lines):
            for what, found, fix in findings_in(line):
                hits.append((rel, number, what, found, fix))
    return hits, count


def _fail(why, instead):
    print(f"FAIL: {why}. Do instead: {instead}. Spec: {SPEC}.")


def _timeout(signum, frame):
    _fail(f"the scan ran past {TIME_LIMIT} seconds", "scan a smaller folder")
    sys.exit(2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Refuse ruling labels and private paths under DIR.")
    parser.add_argument("dir")
    parser.add_argument("--exclude", action="append", default=[], help="path under DIR to skip")
    args = parser.parse_args(argv)
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(TIME_LIMIT)
    try:
        if not os.path.isdir(args.dir):
            raise Unusable(f"{args.dir} is not a folder")
        excludes = list(PLANTED) + [e.strip("/") for e in args.exclude]
        hits, count = scan(args.dir, excludes)
        if not count:
            raise Unusable(f"no files to scan under {args.dir}")
    except Unusable as err:
        _fail(str(err), "give the folder of the skill to be shipped")
        return 2
    for rel, number, what, found, fix in hits:
        where = f"{rel}:{number}" if number else f"{rel} (the file name)"
        _fail(f"{where} holds {what}: '{found}'", fix)
    if hits:
        return 1
    print(f"PASS: {count} files, no ruling id label and no private path (planted test cases skipped).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
