#!/usr/bin/env python3
"""install_brief_import.py -- the one-time setup that makes the Harness brief load in full at every session start.

WHY: Claude Code does not load a plugin's own CLAUDE.md, and a SessionStart hook can hand over at most 10,000
characters (anything longer arrives as a ~2 KB preview). The brief is longer than that. The one path that loads a
long document in full is an @import line inside the user's OWN ~/.claude/CLAUDE.md. That file is the user's, so this
tool only ever (a) creates it from a starter, or (b) adds ONE line at the top, with consent, after a backup.

What it does (nothing else):
  1. Makes ~/.claude/lifehack/CLAUDE.md a symlink to THIS plugin's CLAUDE.md (so a plugin update is picked up;
     the startup hook system/hooks/emit_harness_brief.sh re-points it if the plugin folder moves).
  2. ~/.claude/CLAUDE.md missing  -> copies system/templates/personal-claude-starter.md there.
     ~/.claude/CLAUDE.md present  -> adds `@~/.claude/lifehack/CLAUDE.md` + a blank line ABOVE the first line, after
     showing you that exact change and getting a yes (--yes, or answer y at the prompt). A backup copy is written first.
     Already the first line -> changes nothing. Nothing else in your file is ever touched.

Plugin root: CLAUDE_PLUGIN_ROOT if set, else this script's own location (shared/tools/ -> two folders up). No path is
hard-coded; "~" is the current user's home (the HOME variable), so tests can point it at a temp folder.

Usage:  python3 shared/tools/install_brief_import.py [--yes]
Exit: 0 done or nothing to do; 1 could not finish; 2 needs your yes and none was given (not a terminal and no --yes).
"""
import os
import shutil
import sys
import time

IMPORT_LINE = "@~/.claude/lifehack/CLAUDE.md"
HERE = os.path.dirname(os.path.abspath(__file__))


def plugin_root():
    env = os.environ.get("CLAUDE_PLUGIN_ROOT", "")
    root = env if env and os.path.isfile(os.path.join(env, "CLAUDE.md")) else os.path.normpath(os.path.join(HERE, "..", ".."))
    return os.path.realpath(root)


def home_claude():
    return os.path.join(os.path.expanduser("~"), ".claude")


def link_brief(root, claude_dir):
    """Point ~/.claude/lifehack/CLAUDE.md at the plugin's CLAUDE.md. Returns a one-line status."""
    src = os.path.join(root, "CLAUDE.md")
    if not os.path.isfile(src):
        raise RuntimeError("the plugin's CLAUDE.md was not found at " + src)
    d = os.path.join(claude_dir, "lifehack")
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, "CLAUDE.md")
    if os.path.islink(dst) and os.path.realpath(dst) == os.path.realpath(src):
        return "link already correct: " + dst
    if os.path.lexists(dst):
        if os.path.islink(dst):
            os.remove(dst)
        else:  # a real file is somebody's work: keep it, do not overwrite it
            shutil.move(dst, dst + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
    try:
        os.symlink(src, dst)
        return "linked " + dst + " -> " + src
    except (OSError, NotImplementedError):
        # Windows without symlink rights: a copy still loads, but will not follow plugin updates.
        shutil.copyfile(src, dst)
        return "could not make a link on this computer, copied instead (re-run this after each plugin update)"


def first_line(path):
    with open(path, "rb") as f:
        return f.readline().decode("utf-8", "replace").lstrip("﻿").strip()


def main(argv):
    yes = "--yes" in argv or "-y" in argv
    root = plugin_root()
    claude_dir = home_claude()
    os.makedirs(claude_dir, exist_ok=True)
    personal = os.path.join(claude_dir, "CLAUDE.md")
    print(link_brief(root, claude_dir))

    if not os.path.exists(personal):
        starter = os.path.join(root, "system", "templates", "personal-claude-starter.md")
        shutil.copyfile(starter, personal)
        print("created " + personal + " from the starter (first line loads the Harness brief; fill in the rest at your pace)")
        return 0

    if first_line(personal) == IMPORT_LINE:
        print("nothing to change: " + personal + " already starts with the import line")
        return 0

    print("Your " + personal + " exists. This ONE line (plus a blank line) will be added at the very top, nothing else changed:")
    print("    " + IMPORT_LINE)
    if not yes:
        if not sys.stdin.isatty():
            print("Not changed: needs your yes. Re-run in a terminal and answer y, or add --yes.")
            return 2
        if input("Add it? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Not changed.")
            return 0
    backup = personal + ".bak-" + time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(personal, backup)
    with open(personal, "rb") as f:
        old = f.read()
    with open(personal, "wb") as f:
        f.write((IMPORT_LINE + "\n\n").encode("utf-8") + old)
    print("added the import line; backup of your old file: " + backup)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # report plainly, never a traceback at a first-time user
        print("setup could not finish: " + str(e))
        sys.exit(1)
