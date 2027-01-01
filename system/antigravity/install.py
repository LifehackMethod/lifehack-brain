#!/usr/bin/env python3
"""Wire this plugin into Google's Antigravity CLI. Safe to run on every launch.

1. Adds three entries to ~/.gemini/config/hooks.json that point straight at this plugin's adapters. Your other
   entries are left alone; the file is backed up before it changes. An unreadable file is never overwritten.
2. Links the plugin's skills, and your own from ~/.claude/skills, into ~/.gemini/config/skills. A real folder
   already there is left alone. Nothing is deleted; a replaced link is moved into skills-bak.

--uninstall takes the three entries out again. Exit 0 done, 1 could not finish.
"""
import json
import os
import shlex
import shutil
import sys
import time

import common

PREFIX = "lifehack-plugin-"
MATCHER = ("run_command|write_file|edit_file|read_file|write_to_file|replace_file_content|"
           "multi_replace_file_content|view_file|grep_search|find_by_name|search_web|read_url_content")
# Plugin skills that cannot work outside Claude Code, and why.
SKIP_SKILLS = {"skill-builder": "needs Claude's /next, /back and observe hooks"}
_DENY = ('{"decision":"deny","reason":"BLOCKED (Antigravity safety adapter FAILED to run). Quit, then open '
         'Antigravity from your Lifehack launcher so it reinstalls."}')


def hook_entries():
    def run(script):
        return "python3 " + shlex.quote(os.path.join(common.HERE, script))
    # The shell fallback keeps the guard closed when Python or the file itself cannot run.
    guard = ('out=$(%s) && [ -n "$out" ] && printf \'%%s\\n\' "$out" || printf \'%%s\\n\' %s'
             % (run("pre_tool_use_adapter.py"), shlex.quote(_DENY)))
    return {
        PREFIX + "session-start": {"SessionStart": [
            {"type": "command", "command": run("session_start_adapter.py"), "timeout": 30}]},
        PREFIX + "pre-invocation": {"PreInvocation": [
            {"type": "command", "command": run("pre_invocation_adapter.py"), "timeout": 15}]},
        PREFIX + "pre-tool-use": {"PreToolUse": [
            {"matcher": MATCHER, "hooks": [{"type": "command", "command": guard, "timeout": 20}]}]},
    }


def hooks_path():
    return os.path.join(common.gemini_dir(), "hooks.json")


def write_hooks(uninstall=False):
    path = hooks_path()
    current = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        current = json.loads(text) if text.strip() else {}
        if not isinstance(current, dict):
            raise ValueError("%s is not a JSON object; left untouched" % path)
    wanted = dict(current)
    ours = hook_entries()
    if uninstall:
        for key in ours:
            wanted.pop(key, None)
    else:
        wanted.update(ours)
    if wanted == current:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        shutil.copy2(path, "%s.bak-%s" % (path, time.strftime("%Y%m%d-%H%M%S")))
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(wanted, f, indent=2)
        f.write("\n")
    os.replace(path + ".tmp", path)
    return True


def wanted_skills():
    """{name: folder}. The plugin's skills win over a personal skill of the same name."""
    found = {}
    for base in (os.path.expanduser("~/.claude/skills"), os.path.join(common.PLUGIN_ROOT, ".claude", "skills")):
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            folder = os.path.join(base, name)
            if name.startswith((".", "_")) or name in SKIP_SKILLS or "retired" in name:
                continue
            if os.path.isfile(os.path.join(folder, "SKILL.md")):
                found[name] = folder
    return found


def link_skills():
    """(number of links made, [warnings])."""
    dest = os.path.join(common.gemini_dir(), "skills")
    os.makedirs(dest, exist_ok=True)
    made, warnings = 0, []
    for name, source in wanted_skills().items():
        link = os.path.join(dest, name)
        if os.path.islink(link):
            if os.path.realpath(link) == os.path.realpath(source):
                continue
            bak = os.path.join(common.gemini_dir(), "skills-bak")
            os.makedirs(bak, exist_ok=True)
            os.rename(link, os.path.join(bak, "%s.%s" % (name, time.strftime("%Y%m%d-%H%M%S"))))
        elif os.path.exists(link):
            warnings.append("skill %s: your own folder at %s was left as it is" % (name, link))
            continue
        os.symlink(source, link)
        made += 1
    return made, warnings


def main(argv):
    try:
        if "--uninstall" in argv:
            print("removed the Lifehack hooks" if write_hooks(uninstall=True) else "nothing to remove")
            return 0
        changed = write_hooks()
        made, warnings = link_skills()
    except Exception as exc:
        print("install FAILED: %s: %s" % (type(exc).__name__, exc))
        return 1
    for w in warnings:
        print("[WARN] " + w)
    if changed or made:
        print("installed: hooks %s, %d skill link(s) made" % ("updated" if changed else "unchanged", made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
