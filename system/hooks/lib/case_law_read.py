#!/usr/bin/env python3
"""case_law_read.py: the canon READ door (decision-trees plan, phase 2, CASE LAW; approved 2026-11-30).

WHY: a window that opens a canon file met no message at all; the stance on how to read canon reached it only
through the always-loaded brief. The baseline (records/case-law/p4-baseline) showed sessions settling two of the
person's decisions by date while READING canon, never editing it, so the edit-time notice could not reach them.
WHAT: on a Read of a canon file (any path with /canon/, or a file named canon.md), the FIRST time in a session,
print the allow + additionalContext JSON (the one PreToolUse channel seen to reach the model on an allow; see the
ALLOW_CANON block in guard_canon_write.sh) carrying the one shared line in case_law_line.txt. Every later canon read
in that session, and every non-canon read, is silent. It never blocks.
FAIL_POSTURE: open (degrade-safe): any error prints nothing and exits 0; a reminder must never stop a read.
"""
import json, os, re, sys


def main():
    try:
        d = json.load(sys.stdin)
    except Exception:
        return 0
    if (d.get("tool_name") or "") != "Read":
        return 0
    path = ((d.get("tool_input") or {}).get("file_path") or "").replace("\\", "/")
    if not ("/canon/" in path or path.rsplit("/", 1)[-1] == "canon.md"):
        return 0
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(d.get("session_id") or ""))[:80] or "nosession"
    flag_dir = os.path.join(os.path.expanduser("~"), ".claude", "run", "case-law-read")
    flag = os.path.join(flag_dir, sid)
    if os.path.exists(flag):
        return 0
    line_file = os.environ.get("CASE_LAW_LINE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "case_law_line.txt")
    try:
        line = open(line_file, encoding="utf-8").read().strip()
    except Exception:
        return 0
    if not line:
        return 0
    try:
        os.makedirs(flag_dir, exist_ok=True)
        open(flag, "w", encoding="utf-8").write(path + "\n")
    except Exception as e:  # a missing flag only means the line may show again; never block over it
        print("case_law_read: session flag not written (%s); the line may show again" % e, file=sys.stderr)
    msg = "CANON (first canon file opened this session): " + line
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "permissionDecision": "allow",
                                              "additionalContext": msg}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
