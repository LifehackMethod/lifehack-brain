#!/usr/bin/env python3
"""Put double-click Antigravity launchers on your Desktop (Mac).

    make_launcher.py                   the general one
    make_launcher.py --desk NAME       one for the desk folder <notes>/desks/NAME
    make_launcher.py --all-desks       the general one and one per desk folder
    --out DIR                          somewhere other than ~/Desktop/Antigravity
An existing file this did not make is never overwritten.
"""
import argparse
import os
import re
import sys

import common

sys.path.insert(0, os.path.join(common.PLUGIN_ROOT, "shared"))
import brain_root  # noqa: E402

TEMPLATE = os.path.join(common.HERE, "Antigravity.command")
MARK = "Made by system/antigravity/make_launcher.py"
NAME_RE = re.compile(r"[A-Za-z0-9_-]+")


def desks():
    _, notes = brain_root.resolve_brain_root()
    base = os.path.join(notes, "desks") if notes else ""
    if not os.path.isdir(base):
        return []
    return sorted(d for d in os.listdir(base)
                  if NAME_RE.fullmatch(d) and not d.startswith("_") and os.path.isdir(os.path.join(base, d)))


def write(out_dir, desk):
    path = os.path.join(out_dir, "Antigravity-%s.command" % desk if desk else "Antigravity.command")
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            if MARK not in f.read():
                print("left alone (not made by this): " + path)
                return False
    with open(TEMPLATE, encoding="utf-8") as f:
        text = f.read().replace('DESK=""', 'DESK="%s"' % desk, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(path, 0o755)
    print("made " + path)
    return True


def main(argv):
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--desk")
    group.add_argument("--all-desks", action="store_true")
    ap.add_argument("--out", default=os.path.expanduser("~/Desktop/Antigravity"))
    args = ap.parse_args(argv)
    if args.desk and args.desk not in desks():
        print("no desk folder named %r. Your desks: %s" % (args.desk, ", ".join(desks()) or "none"))
        return 1
    os.makedirs(args.out, exist_ok=True)
    wanted = [args.desk] if args.desk else [""] + (desks() if args.all_desks else [])
    return 0 if all([write(args.out, d) for d in wanted]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
