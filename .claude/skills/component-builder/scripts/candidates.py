#!/usr/bin/env python3
"""candidates — the code half of the system check: a shortlist of what the harness already has.

LLM CONTEXT
  WHY:      "Nothing gets reinvented" (success criterion 2). Code cannot judge meaning, but it can read the
            whole inventory fast and the same way every time: every tool line in the generated toolbox, every
            skill row in the register (name + its own description), every shared part's header line. It scores
            each by word overlap with what the person said, and hands a shortlist to the system-check helper,
            which judges by meaning and reads the files. The shortlist is a starting point, never a verdict:
            the helper may find things code missed, and must say what it searched.
  USAGE:    candidates.py --text-file FILE [--top 25] [--out FILE]
            FILE holds what the person said the family is for (the listen step's output).
  WRITES:   --out (default stdout): a markdown shortlist, one line per candidate: score, kind, path, purpose.
  EXIT:     0 · 2 usage or an unreadable inventory (named).
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLBOX = os.path.join(PLUGIN, "system", "register", "toolbox.md")
REGISTER = os.path.join(PLUGIN, "system", "register", "register.jsonl")
PARTS = os.path.join(PLUGIN, "system", "parts")
STOP = set("""a an the and or but if of to in on for with by from at as is are was were be been it its this that these those
i you he she we they my your his her our their me him us them what which who whom when where why how all any each
every some no not only own same so than too very can will just do does did done want wants need needs one two get
make makes made like also into over about out up down off again then once here there more most other such skill
skills desk family today wrong""".split())


def words(text):
    return {w for w in re.findall(r"[a-z][a-z0-9-]{2,}", text.lower()) if w not in STOP}


def inventory():
    items = []
    with open(TOOLBOX, encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"^- `([^`]+)` · (.*)$", line.strip())
            if m:
                items.append(("tool", m.group(1).lstrip("/"), m.group(2)))
    with open(REGISTER, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("type") == "skill" and r.get("repo") == "public":
                desc = r.get("description") or ""
                items.append(("skill", (r.get("path") or "").lstrip("/"), "%s: %s" % (r.get("name") or "", desc)))
    for f in sorted(os.listdir(PARTS)):
        p = os.path.join(PARTS, f)
        if f.endswith(".py") and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as fh:
                head = fh.read(1500)
            m = re.search(r'"""(.*?)(?:\n|""")', head, re.S)
            items.append(("part", "system/parts/" + f, (m.group(1).strip() if m else f)))
    return items


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", required=True)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        with open(a.text_file, encoding="utf-8") as fh:
            said = words(fh.read())
        items = inventory()
    except OSError as e:
        print("candidates: cannot read %s" % e, file=sys.stderr)
        return 2
    scored = []
    for kind, path, purpose in items:
        w = words(path.replace("/", " ").replace("_", " ") + " " + purpose)
        s = len(said & w)
        if s:
            scored.append((s, kind, path, purpose))
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    lines = ["# System check shortlist (code, by word overlap; a starting point, never a verdict)", "",
             "Inventory read: %d entries (toolbox tools, register skills, shared parts). Words from the person: %d." % (
                 len(items), len(said)), ""]
    for s, kind, path, purpose in scored[: a.top]:
        lines.append("- %d · %s · `%s` · %s" % (s, kind, path, purpose[:200].replace("`", "'")))
    if not scored:
        lines.append("- none: no inventory entry shares a word with what the person said (the helper still searches).")
    text = "\n".join(lines) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
