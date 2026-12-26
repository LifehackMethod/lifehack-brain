#!/usr/bin/env python3
"""T4, the seed mover (SK1 7.4).

Copies each part's six-line seed from the component spec into that part's own
spec, word for word, then re-reads every copy. The list of copies is written
first, so the settled-line guard can tell a seed copy from a break.

Component spec form, one block per part under "The parts and their seeds":
  **1. <part>** ... Spec: `<path to the part's spec>`.
  Its seed (...):
  - **What it is:** ...        (six top-level bullets; indented lines belong to them)
In the part's spec the copy replaces the line starting `**The seed**`, between two
markers, so a second run refreshes the same place.

--check only re-reads the copies. The pass file (default seeds.pass beside the
list) is removed first and written only on PASS.
Exit 0 PASS, 1 FAIL, 2 unusable input.
"""
import argparse
import hashlib
import os
import re
import signal
import sys
import time

SPEC = "SK1 7.4"
LIMIT = 30
SEED_LINES = 6
START = "<!-- seed-copy:start -->"
END = "<!-- seed-copy:end -->"


def stop(code, why, do):
    print("FAIL: %s. Do instead: %s. Spec: %s." % (why, do, SPEC))
    sys.exit(code)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        stop(2, "bad arguments (%s)" % message, "run with --component FILE --specs DIR --list FILE")


def read(path, what):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
        return raw, raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as err:
        stop(2, "cannot read %s (%s)" % (what, type(err).__name__),
             "write %s as a UTF-8 text file, then run the seed mover again" % what)


def write(path, text):
    try:
        with open(path + ".tmp", "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(path + ".tmp", path)
    except OSError as err:
        stop(2, "cannot write %s (%s)" % (os.path.basename(path), type(err).__name__),
             "make the design folder writable and run the seed mover again")


def seeds(text):
    """Return [(part name, spec path, seed block)] from the component spec."""
    lines = text.split("\n")
    first = next((n + 1 for n, l in enumerate(lines)
                  if re.match(r"^#{1,6}\s.*parts and their seeds", l, re.I)), 0)
    last = next((n for n in range(first, len(lines)) if first and re.match(r"^#{1,6}\s", lines[n])), len(lines))
    heads = [n for n in range(first, last) if re.match(r"^\*\*\d+\.\s", lines[n])]
    out = []
    for index, start in enumerate(heads):
        end = heads[index + 1] if index + 1 < len(heads) else last
        name = re.match(r"^\*\*\d+\.\s+([^*]+?)\*\*", lines[start])
        name = name.group(1) if name else lines[start]
        chunk = lines[start:end]
        spec = re.search(r"\bSpec:\s*`([^`]+)`", "\n".join(chunk))
        if not spec:
            stop(1, "part '%s' names no spec file" % name, "add Spec: `<file>` to its line in the component spec")
        intro = next((n for n, l in enumerate(chunk) if l.startswith("Its seed")), None)
        block = []
        for line in chunk[intro + 1:] if intro is not None else []:
            if line.startswith("- ") or (block and re.match(r"^\s+\S", line)):
                block.append(line.rstrip("\r"))
            elif block or line.strip():
                break
        count = sum(1 for l in block if l.startswith("- "))
        if count != SEED_LINES:
            stop(1, "part '%s' has %d seed lines where the form has %d" % (name, count, SEED_LINES),
                 "have the one writer complete the seed under 'Its seed' in the component spec")
        out.append((name, spec.group(1), "\n".join(block)))
    if not out:
        stop(2, "no part blocks found in the component spec",
             "write each part as '**1. <part>** ... Spec: `<file>`.' followed by 'Its seed:' and six bullets")
    return out


def target(folder, path):
    root = os.path.realpath(folder)
    for candidate in (os.path.join(root, path), os.path.join(root, os.path.basename(path))):
        real = os.path.realpath(candidate)
        if real.startswith(root + os.sep) and os.path.isfile(real):
            return real
    stop(1, "no spec file '%s' inside the specs folder" % path,
         "draft that part's spec, or correct its Spec: path in the component spec")


def place(text, block, name):
    """Return the spec text with the seed copy put in its place."""
    copy = "%s\n%s\n%s" % (START, block, END)
    if text.count(START) == 1 and text.count(END) == 1 and text.index(START) < text.index(END):
        return text[:text.index(START)] + copy + text[text.index(END) + len(END):]
    found = re.search(r"^\*\*The seed\*\*[^\n]*", text, re.M)
    if START in text or END in text or not found:
        stop(1, "the spec for part '%s' has no single place for its seed" % name,
             "give it one line starting **The seed** (or one intact pair of seed-copy markers)")
    intro = "**The seed** (copied word for word from the component spec, its one home):"
    return text[:found.start()] + intro + "\n\n" + copy + text[found.end():]


def main(argv=None):
    parser = Parser(description="T4 seed mover")
    parser.add_argument("--component", required=True)
    parser.add_argument("--specs", required=True)
    parser.add_argument("--list", dest="listfile", required=True)
    parser.add_argument("--pass", dest="passfile")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    signal.signal(signal.SIGALRM, lambda *_: stop(2, "the seed mover ran past its %d second limit" % LIMIT,
                                                  "check that the files are ordinary files and run it again"))
    signal.alarm(LIMIT)

    passfile = args.passfile or os.path.join(os.path.dirname(os.path.abspath(args.listfile)), "seeds.pass")
    if os.path.realpath(passfile) in (os.path.realpath(args.component), os.path.realpath(args.listfile)):
        stop(2, "the pass file path is also used for another file", "give --pass its own file")
    if os.path.isfile(passfile):
        os.remove(passfile)

    raw, component = read(args.component, "the component spec")
    plan = []
    for name, path, block in seeds(component):
        plan.append((name, path, target(args.specs, path), block))
    files = [p[2] for p in plan]
    if len(set(files)) != len(files) or os.path.realpath(args.component) in files:
        stop(1, "two seeds, or a seed and the component spec, share one file",
             "give every part its own spec file")

    if not args.check:
        # Every new text is built before anything is written, so a refusal changes no spec.
        new = [(spec, place(read(spec, "a part's spec")[1], block, name)) for name, _, spec, block in plan]
        rows = ["%s\t%s\t%s" % (name, path, hashlib.sha256(block.encode("utf-8")).hexdigest())
                for name, path, _, block in plan]
        write(args.listfile, "# seed copies: part, spec, sha256 of the seed\n" + "\n".join(rows) + "\n")
        for spec, text in new:
            write(spec, text)

    bad = []
    for name, _, spec, block in plan:
        text = read(spec, "a part's spec")[1]
        parts = text.split(START)
        if len(parts) != 2 or parts[1].split(END)[0] != "\n%s\n" % block or END not in parts[1]:
            bad.append(name)
    if bad:
        stop(1, "seed copies that are not word for word: %s" % ", ".join(bad),
             "run the seed mover without --check to copy them again from the component spec, never retype a seed")

    write(passfile, "PASS %s %s\n" % (hashlib.sha256(raw).hexdigest(),
                                     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print("PASS: %d seeds are in their specs word for word" % len(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
