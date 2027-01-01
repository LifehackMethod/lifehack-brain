#!/usr/bin/env python3
"""Antigravity PreInvocation -> the plugin's per-prompt reminders (Claude's UserPromptSubmit hooks).

Runs only on invocationNum 0 (the start of a turn). Never blocks; a failure is said in the session and logged.
"""
import concurrent.futures
import json
import subprocess
import sys

import common

NAME = "pre_invocation_adapter"
# Registered UserPromptSubmit hooks that need Claude's transcript, Skill tool or system prompt.
SKIP = {"inject_delegation_standing.sh", "inject_work_altitude.sh", "observe_ups.sh", "run_step_hook.sh",
        "rating_capture.sh"}


def _emit(steps):
    print(json.dumps({"injectSteps": steps, "terminationBehavior": ""}))
    sys.exit(0)


def _run():
    payload = json.loads(sys.stdin.read() or "{}")
    try:
        turn_start = int(payload.get("invocationNum") or 0) == 0
    except (TypeError, ValueError):
        turn_start = True
    prompt = str(payload.get("lastUserInput") or payload.get("prompt") or "").strip()
    if not turn_start or not prompt:
        _emit([])
    cwd = common.payload_cwd(payload)
    session_id = str(payload.get("conversationId") or "")
    stdin = json.dumps({"session_id": session_id, "transcript_path": str(payload.get("transcriptPath") or ""),
                        "cwd": cwd, "hook_event_name": "UserPromptSubmit", "prompt": prompt})
    env = common.claude_env(session_id, cwd)

    def run_one(item):
        cmd, name = item
        try:
            p = subprocess.run(["bash", "-c", cmd], input=stdin, text=True, capture_output=True,
                               cwd=cwd, env=env, timeout=5)
            if p.returncode != 0:
                raise RuntimeError("exit %s: %s" % (p.returncode, p.stderr.strip()[:150]))
            return "--- %s ---\n%s" % (name, p.stdout.strip()) if p.stdout.strip() else None
        except Exception as exc:
            common.log_error(NAME, name, exc)
            return "!! %s did not run: %s" % (name, exc)

    hooks = [(cmd, name) for _, cmd, name in common.registered_hooks("UserPromptSubmit") if name not in SKIP]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        out = [r for r in pool.map(run_one, hooks) if r]
    _emit([common.step("[Lifehack reminders]\n\n" + "\n\n".join(out))] if out else [])


if __name__ == "__main__":
    try:
        _run()
    except SystemExit:
        raise
    except BaseException as exc:
        common.log_error(NAME, "main", exc)
        _emit([common.step("!! Reminder adapter FAILED: %s" % exc)])
