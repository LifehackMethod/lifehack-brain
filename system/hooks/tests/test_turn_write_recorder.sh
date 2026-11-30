#!/bin/bash
# Matrix for system/hooks/turn_write_recorder.sh (PostToolUse), success path. The failed-call path is test_turn_write_recorder_failed.sh.
# Decision-trees step 8 (2026-11-29): the recorder is KEPT when end_of_turn_checks.sh retires, because system/tools/trial_daily_read.py reads
# <turn-writes>/<session>.list. This test pins what that list holds: one line `<prompt_id> TAB <new|edit> TAB <absolute path>`.
# Fired through the REAL entry script with realistic payloads under a temp HOME (fictional names only). ALLOW cases first.
HERE="$(cd "$(dirname "$0")/.." && pwd)"; REC="$HERE/turn_write_recorder.sh"
T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT
export HOME="$T/hm"; export LHB_TURN_WRITES_DIR="$T/tw"; WORK="$T/hm/work"; mkdir -p "$WORK"
pass=0; fail=0
ok()  { pass=$((pass+1)); printf '   ok   %s\n' "$1"; }
bad() { fail=$((fail+1)); printf '  FAIL  %s\n' "$1"; }
# rec <session> <prompt> <tool> <file_path> [create]
rec() { python3 -c 'import json,sys
d={"session_id":sys.argv[1],"prompt_id":sys.argv[2],"cwd":sys.argv[5],"hook_event_name":"PostToolUse","tool_name":sys.argv[3],"tool_input":{"file_path":sys.argv[4],"content":"x"}}
if len(sys.argv) > 6: d["tool_response"]={"type":"create"}
print(json.dumps(d))' "$1" "$2" "$3" "$4" "$WORK" $5 | bash "$REC" >"$T/o" 2>"$T/e"; RC=$?; }
LIST="$T/tw/s1.list"

echo "-- allow first: nothing to record"
rec s1 p1 Read "$WORK/a.txt"; [ $RC -eq 0 ] && [ ! -e "$LIST" ] && [ ! -s "$T/o" ] && ok "a Read records nothing and prints nothing" || bad "Read recorded ($RC)"
printf '%s' 'not json' | bash "$REC" >"$T/o" 2>"$T/e"; [ $? -eq 0 ] && [ ! -e "$LIST" ] && ok "an unreadable payload: exit 0, nothing recorded" || bad "bad payload"
rec s1 p1 Write "relative/path.txt" create; [ $RC -eq 0 ] && [ ! -e "$LIST" ] && ok "a relative path is not recorded" || bad "relative path recorded"

echo "-- the list"
rec s1 p1 Write "$WORK/new_tool.py" create
[ $RC -eq 0 ] && [ ! -s "$T/o" ] && [ "$(cat "$LIST")" = "$(printf 'p1\tnew\t%s' "$WORK/new_tool.py")" ] && ok "a created file: one 'new' line, prompt id first, no output" || bad "new line ($(cat "$LIST" 2>/dev/null))"
rec s1 p2 Edit "$WORK/old_tool.py"
[ "$(tail -1 "$LIST")" = "$(printf 'p2\tedit\t%s' "$WORK/old_tool.py")" ] && ok "an edit: an 'edit' line under its own prompt id" || bad "edit line"
rec s2 p1 Write "$WORK/other.py" create
[ -s "$T/tw/s2.list" ] && [ "$(grep -c . "$LIST")" = 2 ] && ok "another session writes its own list" || bad "session split"
printf '%s' '{"session_id":"../evil","prompt_id":"p1","hook_event_name":"PostToolUse","tool_name":"Write","tool_input":{"file_path":"/tmp/x.py"}}' | bash "$REC" >/dev/null 2>&1
[ $? -eq 0 ] && [ ! -e "$T/evil.list" ] && ok "a session id with path characters writes nothing outside the folder" || bad "session id escaped"

echo
echo "turn_write_recorder: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
