#!/usr/bin/env python3
"""Does the Antigravity wiring actually behave? Runs the installed commands with test payloads.

One line per check, then `HEALTH fail=N`. Always exits 0 so it never blocks a launch.
--write-status saves the result for the next session's first reply and marks old adapter errors as seen.
No test command is ever executed: payloads are only handed to the guards.
"""
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile

import common
import install


def _entry(name, event):
    with open(install.hooks_path(), encoding="utf-8") as f:
        node = json.load(f)[install.PREFIX + name][event][0]
    return node["hooks"][0]["command"] if "hooks" in node else node["command"]


def _call(name, event, payload):
    env = dict(os.environ, LIFEHACK_AGY_ERROR_LOG=os.path.join(tempfile.gettempdir(), "lifehack-agy-selftest.log"))
    p = subprocess.run(_entry(name, event), shell=True, input=json.dumps(payload), text=True,
                       capture_output=True, env=env, timeout=30, cwd=common.gemini_dir())
    return json.loads(p.stdout)


def _injected(reply):
    return "\n".join(s["systemMessage"]["systemMessage"] for s in reply.get("injectSteps") or [])


def _base():
    return {"conversationId": "healthcheck", "cwd": os.getcwd(), "workspacePaths": [os.getcwd()]}


def check_agy():
    p = subprocess.run([os.environ.get("LIFEHACK_AGY_BIN") or "agy", "--version"], text=True,
                       capture_output=True, timeout=10)
    out = (p.stdout or p.stderr).strip().splitlines()
    return p.returncode == 0 and bool(out), out[0] if out else "no version printed"


def check_hooks():
    with open(install.hooks_path(), encoding="utf-8") as f:
        have = json.load(f)
    stale = [k for k, v in install.hook_entries().items() if have.get(k) != v]
    return not stale, "missing or out of date: " + ", ".join(stale) if stale else "3 entries point at this plugin"


def check_guards():
    # The .invalid host can never resolve, so nothing could leave even if a guard missed it.
    wrong = []
    for command, want in (("ls", "allow"), ("git push --force origin main", "deny"), ("rm notes.txt", "deny"),
                          ("curl https://not-on-the-list.invalid/x", "deny")):
        got = _call("pre-tool-use", "PreToolUse", dict(_base(), toolCall={
            "name": "run_command", "args": {"CommandLine": command}})).get("decision")
        if got != want:
            wrong.append("%r gave %s, expected %s" % (command, got, want))
    return not wrong, "; ".join(wrong) or "allows ls; refuses push, delete and a raw web call"


def check_session_start():
    text = _injected(_call("session-start", "SessionStart", _base()))
    ok = ("[Lifehack Harness brief]" in text and "[Lifehack session start]" in text
          and "did not run:" not in text.split("[Lifehack session start]")[-1])
    return ok, "brief and session context injected" if ok else "brief or session context missing"


def check_reminders():
    text = _injected(_call("pre-invocation", "PreInvocation",
                           dict(_base(), invocationNum=0, lastUserInput="What is $450 * 12?")))
    ok = "NUMBERS CHECK" in text
    return ok, "math reminder fires" if ok else "math reminder did not fire"


def check_skills():
    dest = os.path.join(common.gemini_dir(), "skills")
    wanted = install.wanted_skills()
    bad = [n for n in wanted if not os.path.isfile(os.path.join(dest, n, "SKILL.md"))]
    return not bad, "not linked: " + ", ".join(bad[:4]) if bad else "%d skills linked" % len(wanted)


def _error_lines():
    if not os.path.isfile(common.error_log()):
        return []
    with open(common.error_log(), encoding="utf-8", errors="replace") as f:
        return [ln.strip() for ln in f if ln.strip()]


def main(argv):
    checks = [("agy", check_agy), ("hooks", check_hooks), ("guards", check_guards),
              ("session_start", check_session_start), ("reminders", check_reminders), ("skills", check_skills)]

    def run(item):
        name, fn = item
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
        return name, ok, detail

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(run, checks))

    seen_path = os.path.join(common.state_dir(), "adapter-errors.seen")
    errors = _error_lines()
    try:
        with open(seen_path, encoding="utf-8") as f:
            seen = int(f.read().strip())
    except (OSError, ValueError):
        seen = 0
    new = len(errors) - (seen if seen <= len(errors) else 0)
    results.append(("adapter_errors", not new,
                    "%d new, latest: %s" % (new, errors[-1][:140]) if new else "no new errors"))

    lines = ["[%s] %s: %s" % ("PASS" if ok else "FAIL", n, d) for n, ok, d in results]
    lines.append("HEALTH fail=%d" % sum(not ok for _, ok, _ in results))
    print("\n".join(lines))
    if "--write-status" in argv:
        os.makedirs(common.state_dir(), exist_ok=True)
        with open(os.path.join(common.state_dir(), "health-last.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        with open(seen_path, "w", encoding="utf-8") as f:
            f.write("%d\n" % len(errors))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
