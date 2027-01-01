"""Shared pieces of the Antigravity adapters: where things are, and the error log.

The plugin root is this file's own location (hooks.json points straight at these files, so there is one copy of
each and nothing to keep in step). Everything per-person is found under HOME or through shared/brain_root.py.
"""
import json
import os
import shlex
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(os.path.dirname(HERE))


def gemini_dir():
    return os.path.expanduser("~/.gemini/config")


def state_dir():
    return os.path.join(gemini_dir(), "lifehack")


def error_log():
    return os.environ.get("LIFEHACK_AGY_ERROR_LOG") or os.path.join(state_dir(), "adapter-errors.log")


def log_error(adapter, hook, err):
    """One line per failure. Never raises."""
    try:
        path = error_log()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        msg = " ".join(str(err).split())[:300]
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s | %s | %s | %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S%z"), adapter, hook, msg))
    except BaseException:  # allow-silence: a logging failure must never change a guard decision
        pass


def step(text):
    return {"systemMessage": {"systemMessage": text}}


def payload_cwd(payload):
    ws = payload.get("workspacePaths")
    cwd = payload.get("cwd") or (ws[0] if isinstance(ws, list) and ws else None)
    return cwd if cwd and os.path.isdir(cwd) else os.getcwd()


def claude_env(session_id, cwd):
    env = os.environ.copy()
    env["CLAUDE_PLUGIN_ROOT"] = PLUGIN_ROOT
    env["CLAUDE_PROJECT_DIR"] = cwd
    if session_id:
        env["CLAUDE_CODE_SESSION_ID"] = session_id
    else:
        env.pop("CLAUDE_CODE_SESSION_ID", None)
    return env


def registered_hooks(event):
    """[(matcher, command with the plugin root filled in, script file name)] from the plugin's hooks/hooks.json.
    Raises when the file is missing or malformed, so the caller decides how to fail."""
    with open(os.path.join(PLUGIN_ROOT, "hooks", "hooks.json"), encoding="utf-8") as f:
        entries = json.load(f)["hooks"][event]
    out = []
    for entry in entries:
        for h in entry.get("hooks") or []:
            cmd = str(h.get("command") or "").replace("${CLAUDE_PLUGIN_ROOT}", PLUGIN_ROOT)
            if not cmd.strip():
                continue
            toks = shlex.split(cmd)
            script = toks[1] if len(toks) > 1 and os.path.basename(toks[0]) in ("bash", "sh", "python3") else toks[0]
            out.append((str(entry.get("matcher") or ""), cmd, os.path.basename(script)))
    return out
