#!/usr/bin/env python3
"""Antigravity PreToolUse -> the plugin's Claude guards.

Translates Antigravity's tool call into Claude Code's PreToolUse JSON, runs every matching guard registered in the
plugin's hooks/hooks.json plus extra_guards.py, and answers in Antigravity's {"decision": ...} shape (always exit 0).

A Claude "ask" becomes a deny: there is no channel to carry the question. A Claude "allow with a note" loses the
note: Antigravity does not show `reason` on an allow (measured 2026-12-30).
Fails closed: a bad payload, a missing guard, a timeout or an unexpected exit code denies and logs.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import sys

import common
import extra_guards

NAME = "pre_tool_use_adapter"
# Registered PreToolUse entries that only mean something inside Claude Code.
SKIP = {"plan_flag.sh", "plan_speedbump.sh", "guard_agent_return_channel.sh",
        "guard_statusline_lock.sh", "guard_disable_model_invocation.sh"}


def _emit(decision, reason=None):
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()
    sys.exit(0)


def _fail(hook, detail):
    common.log_error(NAME, hook, detail)
    _emit("deny", "BLOCKED (Antigravity safety adapter FAILED in %s): %s" % (hook, detail))


def _first(args, *keys):
    for k in keys:
        if args.get(k) is not None:
            return args[k]
    return ""


def _edit_pair(d):
    return (str(_first(d, "Target", "TargetContent", "old_string")),
            str(_first(d, "Replacement", "ReplacementContent", "new_string")))


def translate(tool, args):
    """(Claude tool name, Claude tool_input)."""
    path = str(_first(args, "Path", "TargetFile", "AbsolutePath", "file_path"))
    if tool == "run_command":
        cmd = _first(args, "CommandLine", "command", "commandLine")
        if not isinstance(cmd, str) or not cmd:
            _fail(tool, "no command line in the tool call")
        return "Bash", {"command": cmd}
    if tool in ("write_file", "write_to_file"):
        content = str(_first(args, "Content", "CodeContent", "content"))
        if args.get("Append") is True:  # an append is not a whole-file write
            return "Edit", {"file_path": path, "old_string": "", "new_string": content}
        return "Write", {"file_path": path, "content": content}
    if tool in ("edit_file", "replace_file_content", "multi_replace_file_content"):
        old, new = _edit_pair(args)
        chunks = args.get("Edits") or args.get("ReplacementChunks")
        out = {"file_path": path}
        if isinstance(chunks, list) and chunks:
            pairs = [_edit_pair(c) for c in chunks if isinstance(c, dict)]
            out["edits"] = [{"old_string": o, "new_string": n} for o, n in pairs]
            old = old or "\n".join(o for o, _ in pairs)
            new = new or "\n".join(n for _, n in pairs)
        out.update(old_string=old, new_string=new)
        return "Edit", out
    if tool in ("read_file", "view_file"):
        return "Read", {"file_path": path}
    if tool == "search_web":
        return "WebSearch", {"query": str(args.get("query") or "")}
    if tool == "read_url_content":
        return "WebFetch", {"url": str(_first(args, "Url", "url"))}
    if tool == "grep_search":
        return "Grep", {"pattern": str(args.get("Query") or ""), "path": str(args.get("SearchPath") or "")}
    if tool == "find_by_name":
        return "Glob", {"pattern": str(args.get("Pattern") or ""), "path": str(args.get("SearchDirectory") or "")}
    return tool, args


def _reason(text, fallback):
    text = (text or "").strip()
    try:
        obj = json.loads(text)
        hso = obj.get("hookSpecificOutput") or {}
        return str(hso.get("permissionDecisionReason") or obj.get("reason") or text)
    except Exception:
        return text or fallback


def verdict(name, returncode, stdout, stderr):
    """None to allow, or the reason to deny, from one Claude guard's result."""
    stdout, stderr = stdout.strip(), stderr.strip()
    if returncode == 2:
        return "[%s] %s" % (name, _reason(stderr or stdout, "blocked"))
    if returncode != 0:
        common.log_error(NAME, name, "unexpected exit %s: %s" % (returncode, (stderr or stdout)[:200]))
        return "BLOCKED (safety adapter FAILED): %s exited %s" % (name, returncode)
    lines = [stdout] + [ln.strip() for ln in reversed(stdout.splitlines()) if ln.strip().startswith("{")]
    for line in lines:
        try:
            obj = json.loads(line)
            hso = obj.get("hookSpecificOutput") or {}
            decision = str(obj.get("decision") or "").lower()
            permission = str(hso.get("permissionDecision") or "").lower()
        except Exception:
            continue
        if decision in ("block", "deny"):
            return "[%s] %s" % (name, obj.get("reason") or "blocked")
        if permission == "deny":
            return "[%s] %s" % (name, hso.get("permissionDecisionReason") or "blocked")
        if permission == "ask":
            return "[%s] This needs the person's yes, which cannot be asked here, so it is refused: %s" % (
                name, hso.get("permissionDecisionReason") or "confirmation required")
        return None
    return None


def _run():
    payload = json.loads(sys.stdin.read())
    call = payload.get("toolCall") if isinstance(payload, dict) else None
    if not isinstance(call, dict) or not call.get("name") or not isinstance(call.get("args"), dict):
        _fail("stdin", "missing or malformed toolCall")
    tool, tool_input = translate(str(call["name"]), call["args"])

    if tool == "Bash":
        refused = extra_guards.refusal(tool_input["command"])
        if refused:
            _emit("deny", refused)

    matched = [(cmd, name) for matcher, cmd, name in common.registered_hooks("PreToolUse")
               if name not in SKIP and (matcher in ("", "*") or
                                        any(re.fullmatch(alt, tool) for alt in matcher.split("|") if alt))]
    if not matched:
        _emit("allow")

    cwd = common.payload_cwd(payload)
    session_id = str(payload.get("conversationId") or "")
    stdin = json.dumps({"session_id": session_id, "transcript_path": str(payload.get("transcriptPath") or ""),
                        "cwd": cwd, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input})
    env = common.claude_env(session_id, cwd)

    def run_one(item):
        cmd, name = item
        try:
            p = subprocess.run(["bash", "-c", cmd], input=stdin, text=True, capture_output=True,
                               cwd=cwd, env=env, timeout=8)
        except BaseException as exc:
            common.log_error(NAME, name, "%s: %s" % (type(exc).__name__, exc))
            return "BLOCKED (safety adapter FAILED): %s did not run" % name
        return verdict(name, p.returncode, p.stdout or "", p.stderr or "")

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        denials = [r for r in pool.map(run_one, matched) if r]
    if denials:
        more = " (+%d other guard(s) also refused)" % (len(denials) - 1) if len(denials) > 1 else ""
        _emit("deny", denials[0] + more)
    _emit("allow")


if __name__ == "__main__":
    try:
        _run()
    except SystemExit:
        raise
    except BaseException as exc:
        _fail("main", "%s: %s" % (type(exc).__name__, exc))
