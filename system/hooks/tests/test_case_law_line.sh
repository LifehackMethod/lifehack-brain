#!/bin/bash
# test_case_law_line.sh: the case-law line on the canon guard (decision-trees plan phase 2, 2026-11-30).
# ALLOW cases first: an ordinary read must stay silent and never block.
G="$(cd "$(dirname "$0")/.." && pwd)/guard_canon_write.sh"
P=0; F=0; SID="caselaw-test-$$"; FLAGS="$HOME/.claude/run/case-law-read"; rm -f "$FLAGS/$SID"
ok(){ if [ "$1" = "1" ]; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $2"; fi; }
run(){ printf '%s' "$1" | bash "$G" 2>/dev/null; echo "rc=$?"; }
LINE="$(cat "$(dirname "$G")/lib/case_law_line.txt")"; SHORT="${LINE:0:40}"
o=$(run '{"session_id":"'$SID'","tool_name":"Read","tool_input":{"file_path":"/tmp/ordinary.md"}}')
[ "$o" = "rc=0" ]; ok $([ $? -eq 0 ] && echo 1) "a non-canon read is silent and allowed"
o=$(run '{"session_id":"'$SID'","tool_name":"Read","tool_input":{"file_path":"/tmp/canonical-notes.md"}}')
[ "$o" = "rc=0" ]; ok $([ $? -eq 0 ] && echo 1) "a path with 'canon' in a name but no canon folder is silent"
o=$(run 'not json at all {"tool_name":"Read" /canon/')
case "$o" in *rc=0) ok 1;; *) ok 0 "a broken payload on Read fails open";; esac
o=$(run '{"session_id":"'$SID'","tool_name":"Read","tool_input":{"file_path":"/x/repo/canon/a.md"}}')
case "$o" in *"$SHORT"*rc=0) ok 1;; *) ok 0 "the first canon read shows the line";; esac
case "$o" in *'"permissionDecision": "allow"'*) ok 1;; *) ok 0 "the first canon read is an allow";; esac
o=$(run '{"session_id":"'$SID'","tool_name":"Read","tool_input":{"file_path":"/x/repo/canon/b.md"}}')
[ "$o" = "rc=0" ]; ok $([ $? -eq 0 ] && echo 1) "a second canon read in the same session is silent"
o=$(run '{"session_id":"'$SID'-other","tool_name":"Read","tool_input":{"file_path":"/x/notes/canon.md"}}')
case "$o" in *"$SHORT"*) ok 1;; *) ok 0 "a new session's first read of canon.md shows the line";; esac
o=$(run '{"session_id":"'$SID'","tool_name":"Edit","tool_input":{"file_path":"'"$HOME"'/lifehack-v2/canon/sop-template.md","old_string":"a","new_string":"b"}}')
case "$o" in *"REPO CANON EDIT ALLOWED"*"$SHORT"*) ok 1;; *) ok 0 "an allowed repo-canon edit carries the line";; esac
# The plugin brief (root CLAUDE.md) is canon in all but location (2026-11-30).
B="$(cd "$(dirname "$G")/../.." && pwd)/CLAUDE.md"
o=$(run '{"session_id":"'$SID'","tool_name":"Edit","tool_input":{"file_path":"'"$B"'","old_string":"Reason like case law","new_string":"Reason like case law"}}')
case "$o" in *"REPO CANON EDIT ALLOWED"*"$SHORT"*) ok 1;; *) ok 0 "a small edit to the plugin brief is allowed with the notice";; esac
REDIR=">"
o=$(run '{"session_id":"'$SID'","tool_name":"Bash","tool_input":{"command":"echo x '"$REDIR"' '"$B"'"}}')
case "$o" in *rc=2) ok 1;; *) ok 0 "a shell write to the plugin brief is refused";; esac
o=$(run '{"session_id":"'$SID'","tool_name":"Edit","tool_input":{"file_path":"'"$HOME"'/.claude/CLAUDE.md","old_string":"a","new_string":"b"}}')
[ "$o" = "rc=0" ]; ok $([ $? -eq 0 ] && echo 1) "the personal CLAUDE.md is not the plugin brief"
rm -f "$FLAGS/$SID" "$FLAGS/$SID-other"
echo "case-law line: $P passed, $F failed"; [ "$F" -eq 0 ]
