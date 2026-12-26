#!/usr/bin/env python3
"""T1, the frame check (SK1 1.8).

Every slot on the plugin's frame slot list must be in frame.md, either filled or
marked `DROPPED: <reason>`. The pass file is removed first and written only on PASS.

The slot list is read at run time from the sibling project-manager skill
(references/intake_questions.md, the numbered bold items). A slot whose name ends
"/ definition of done" is two headings: the name, and "Done criteria".

frame.md gives each slot its own markdown heading, with the slot's text under it.
Exit 0 PASS, 1 FAIL, 2 unusable input.
"""
import argparse
import hashlib
import os
import re
import signal
import sys
import time

SPEC = "SK1 1.8"
LIMIT = 20
DEFAULT_SLOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                             "project-manager", "references", "intake_questions.md")


def stop(code, why, do):
    print("FAIL: %s. Do instead: %s. Spec: %s." % (why, do, SPEC))
    sys.exit(code)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        stop(2, "bad arguments (%s)" % message, "run with --frame FILE --pass FILE [--slots FILE]")


def read(path, what):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
        return raw, raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as err:
        stop(2, "cannot read %s (%s)" % (what, type(err).__name__),
             "write %s as a UTF-8 text file, then run the check again" % what)


def norm(text):
    text = re.sub(r"^\d+[.)]\s*", "", text.strip().strip("*").strip())
    return re.sub(r"\s+", " ", text.rstrip(" .:#").strip("*")).lower()


def slot_names(text):
    """Return [(display name, accepted headings)] from the numbered bold items."""
    slots = []
    for name in re.findall(r"^\d+\.\s+\*\*(.+?)\*\*", text, re.M):
        name = name.strip().rstrip(".")
        if "definition of done" in name.lower():
            first = name.split("/")[0].strip()
            slots.append((first, {norm(first), norm(name)}))
            slots.append(("Done criteria", {norm("Done criteria"), norm("Definition of done")}))
            continue
        accepted = {norm(name)}
        accepted.update(norm(part) for part in re.split(r"\s[/&—]\s", name))
        slots.append((name, accepted))
    return slots


def sections(text):
    """Return [(heading, body)]; a body runs to the next heading of the same or a higher level."""
    lines = re.sub(r"<!--.*?-->", "", text, flags=re.S).split("\n")
    heads = []
    for number, line in enumerate(lines):
        found = re.match(r"^(#{1,6})\s+(.*)$", line)
        if found:
            heads.append((number, len(found.group(1)), found.group(2)))
    out = []
    for index, (number, level, title) in enumerate(heads):
        end = next((n for n, lv, _ in heads[index + 1:] if lv <= level), len(lines))
        body = [l for l in lines[number + 1:end]
                if not re.match(r"^\s*(#{1,6}\s|Code word:)", l)]
        out.append((norm(title), "\n".join(body).strip()))
    return out


def judge(body):
    """Return None when the slot is filled or properly dropped, else what is wrong."""
    dropped = re.search(r"^[\s>*-]*DROPPED\b\**\s*:?\**(.*)$", body, re.M)
    if dropped:
        return None if re.search(r"\w", dropped.group(1)) else "dropped with no reason"
    left = re.sub(r"<[^>\n]*>|\b(TBD|TODO)\b", "", body)
    return None if re.search(r"\w", left) else "empty"


def main(argv=None):
    parser = Parser(description="T1 frame check")
    parser.add_argument("--frame", required=True)
    parser.add_argument("--pass", dest="passfile", required=True)
    parser.add_argument("--slots", default=DEFAULT_SLOTS)
    args = parser.parse_args(argv)
    signal.signal(signal.SIGALRM, lambda *_: stop(2, "the frame check ran past its %d second limit" % LIMIT,
                                                  "check that the files are ordinary files and run it again"))
    signal.alarm(LIMIT)

    target = os.path.realpath(args.passfile)
    if target in (os.path.realpath(args.frame), os.path.realpath(args.slots)):
        stop(2, "the pass file path is one of the input files", "give --pass its own file in the step's out folder")
    if os.path.isfile(args.passfile):
        os.remove(args.passfile)

    _, slot_text = read(args.slots, "the frame slot list")
    slots = slot_names(slot_text)
    if not slots:
        stop(2, "no slots found in the frame slot list", "point --slots at a list of numbered bold slot names")
    raw, text = read(args.frame, "frame.md")

    found = sections(text)
    bad = []
    for name, accepted in slots:
        bodies = [body for title, body in found if title in accepted]
        if not bodies:
            bad.append("%s (no heading)" % name)
            continue
        problems = [judge(body) for body in bodies]
        if all(problems):
            bad.append("%s (%s)" % (name, problems[0]))
    if bad:
        stop(1, "frame slots not done: %s" % ", ".join(bad),
             "give each slot its own heading and either fill it or write 'DROPPED: <reason>' under it, "
             "dropping only on the person's yes")

    with open(args.passfile + ".tmp", "w", encoding="utf-8") as handle:
        handle.write("PASS %s %s\n" % (hashlib.sha256(raw).hexdigest(),
                                       time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    os.replace(args.passfile + ".tmp", args.passfile)
    print("PASS: all %d frame slots are filled or dropped with a reason" % len(slots))
    return 0


if __name__ == "__main__":
    sys.exit(main())
