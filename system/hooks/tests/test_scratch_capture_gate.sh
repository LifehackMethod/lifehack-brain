#!/usr/bin/env bash
# Test: scratch_capture_gate.sh fired messages.
# Hermetic: throwaway HOME, session id, transcript and pad (armed through a scratch flag). Never touches real state.
# Cases: (a) first sight seeds and stays silent; (b) captured case prints a COUNT and none of the pad lines;
# (c) nothing-captured case is exactly two lines; (d) not-due point stays silent; both fired cases still block.
HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
HOOK="$HOOKS/scratch_capture_gate.sh"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); echo "  ok   $1"; }
bad(){ FAIL=$((FAIL+1)); echo "  FAIL $1"; }
HM="$T/home"; SID="sCG"; PAD="$T/brief.md"
mkdir -p "$HM/.claude/run/scratch"
printf '# Brief\n## SCRATCHPAD\n- old line\n## Other\nx\n' > "$PAD"
printf 'scratch_path=%s\nskill=test\narmed_at=%s\nsession=%s\n' "$PAD" "$(date +%s)" "$SID" > "$HM/.claude/run/scratch/scratch-sess-$SID.flag"
fire(){  # fire <tokens>: run the gate once at a context size, print stdout
  local tp="$T/tp.jsonl"
  printf '{"message":{"role":"assistant","usage":{"input_tokens":%s}}}\n' "$1" > "$tp"
  printf '{"session_id":"%s","transcript_path":"%s","stop_hook_active":false}' "$SID" "$tp" \
    | env HOME="$HM" CLAUDE_CODE_SESSION_ID="$SID" bash "$HOOK" 2>/dev/null
}
reason(){ printf '%s' "$1" | python3 -c 'import sys,json; print(json.loads(sys.stdin.read())["reason"],end="")'; }

echo "-- (a) first sight seeds, silent"
o="$(fire 30000)"; [ -z "$o" ] && ok "first sight prints nothing" || bad "first sight printed: $o"

echo "-- (b) captured case: count, no pasted lines"
printf '# Brief\n## SCRATCHPAD\n- old line\n- SECRETLINE alpha\n- SECRETLINE beta\n- SECRETLINE gamma\n## Other\nx\n' > "$PAD"
o="$(fire 130000)"
case "$o" in *'"decision":"block"'*) ok "checkpoint still fires (block)";; *) bad "no block: $o";; esac
r="$(reason "$o")"
case "$r" in *"3 lines captured"*) ok "message carries the count 3";; *) bad "count missing: $r";; esac
case "$r" in *SECRETLINE*|*"CAPTURED SINCE"*) bad "captured lines pasted into message";; *) ok "no pasted lines";; esac

echo "-- (c) nothing captured: two lines"
o="$(fire 230000)"
case "$o" in *'"decision":"block"'*) ok "checkpoint still fires (block)";; *) bad "no block: $o";; esac
r="$(reason "$o")"
n="$(printf '%s\n' "$r" | wc -l | tr -d ' ')"
[ "$n" -eq 2 ] && ok "exactly two lines" || bad "expected 2 lines, got $n: $r"
case "$r" in *"nothing captured"*"append-only"*"No sub-agent"*"ONE line"*) ok "essential instruction kept";; *) bad "instruction missing: $r";; esac
[ "${#r}" -lt 500 ] && ok "under 500 chars (${#r})" || bad "too long (${#r})"

echo "-- (d) not due"
o="$(fire 231000)"; [ -z "$o" ] && ok "same bucket silent" || bad "not-due printed: $o"

echo; echo "RESULT: $PASS passed, $FAIL failed."
[ "$FAIL" -eq 0 ] && echo "SCRATCH CAPTURE GATE GREEN" || exit 1
