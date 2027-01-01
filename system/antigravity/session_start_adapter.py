#!/usr/bin/env python3
"""Antigravity SessionStart -> what a Claude session is handed at start.

Injects, in order: any failing health-check lines, the plugin's Harness brief (CLAUDE.md), the person's own
~/.claude/CLAUDE.md, then the output of the plugin's registered SessionStart hooks (which load the desk persona).
Never blocks; a failure is said in the session and logged.
"""
import json
import os
import subprocess
import sys

import common

NAME = "session_start_adapter"
# The brief is injected directly below, so the hook that only links and announces it is not run.
SKIP = {"emit_harness_brief.sh"}
TOOL_NOTE = ("[Antigravity tool names] Where the notes above or a skill say Bash use run_command, Write use "
             "write_file, Edit use edit_file, Read use read_file, AskUserQuestion use ask_question. Claude's Agent, "
             "SendMessage and Workflow tools do not exist here: do that work yourself. "
             "Deleting files and git push are refused.")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def _run():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        assert isinstance(payload, dict)
    except Exception as exc:
        common.log_error(NAME, "stdin", "unreadable payload: %s" % exc)
        payload = {}
    cwd = common.payload_cwd(payload)
    session_id = str(payload.get("conversationId") or "")
    steps = []

    health = os.path.join(common.state_dir(), "health-last.txt")
    if os.path.isfile(health):
        failing = [ln for ln in _read(health).splitlines() if ln.startswith("[FAIL]")]
        if failing:
            steps.append(common.step(
                "[Launch health check: %d failing]\nOpen your very first reply by telling the person that the "
                "Antigravity health check failed and what failed:\n%s" % (len(failing), "\n".join(failing))))

    personal = os.path.expanduser("~/.claude/CLAUDE.md")
    for title, path, required in (("Lifehack Harness brief", os.path.join(common.PLUGIN_ROOT, "CLAUDE.md"), True),
                                  ("Your own instructions", personal, False)):
        if not required and not os.path.isfile(path):
            continue
        try:
            text = _read(path)
        except Exception as exc:
            common.log_error(NAME, title, exc)
            steps.append(common.step("!! Could not load the %s (%s): %s" % (title, path, exc)))
            continue
        if text.startswith("@~/.claude/lifehack/CLAUDE.md"):  # already injected as the brief
            text = text.partition("\n")[2].strip()
        if text:
            steps.append(common.step("[%s]\n\n%s" % (title, text)))

    stdin = json.dumps({"session_id": session_id, "cwd": cwd, "hook_event_name": "SessionStart",
                        "source": "startup"})
    env = common.claude_env(session_id, cwd)
    sections = []
    try:
        hooks = common.registered_hooks("SessionStart")
    except Exception as exc:
        common.log_error(NAME, "hooks.json", exc)
        hooks = []
        sections.append("!! Could not read the plugin's hook list: %s" % exc)
    for matcher, cmd, name in hooks:
        if matcher or name in SKIP:  # matcher entries are compact/clear re-arms
            continue
        try:
            p = subprocess.run(["bash", "-c", cmd], input=stdin, text=True, capture_output=True,
                               cwd=cwd, env=env, timeout=8)
            if p.returncode != 0:
                raise RuntimeError("exit %s: %s" % (p.returncode, p.stderr.strip()[:150]))
            if p.stdout.strip():
                sections.append("--- %s ---\n%s" % (name, p.stdout.strip()))
        except Exception as exc:
            common.log_error(NAME, name, exc)
            sections.append("!! %s did not run: %s" % (name, exc))
    sections.append(TOOL_NOTE)
    steps.append(common.step("[Lifehack session start]\n\n" + "\n\n".join(sections)))
    print(json.dumps({"injectSteps": steps}))


if __name__ == "__main__":
    try:
        _run()
    except BaseException as exc:
        common.log_error(NAME, "main", exc)
        print(json.dumps({"injectSteps": [common.step("!! Session start adapter FAILED: %s" % exc)]}))
    sys.exit(0)
