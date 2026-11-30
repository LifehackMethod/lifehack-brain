#!/bin/bash
# test_waves.sh -- round 2d: ONE writer per answered round, ONE checker per /next, no receipts. Through the registered entry points only:
# the mover (run_step_hook.sh, UserPromptSubmit) hands over the START list and the short ANSWER CHECK and, at the NEXT prompt, runs the
# bar check on the window's last reply (decision-trees step 8, 2026-11-29: it ran at Stop in end_of_turn_checks.sh before),
# `sb_spec.py checked` is the checker's last command. No model call at all.
# ALLOW cases first; then each check is shown FAILING on a deliberately broken copy (a copy of the plugin pieces with ONE edit).
# Run: bash system/hooks/tests/test_waves.sh   (SPEC_PLUG=<plugin root> points it at a copy; WAVES_NOBROKEN=1 skips the broken copies)
PLUG="${SPEC_PLUG:-$(cd "$(dirname "$0")/../../.." && pwd -P)}"
T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok()  { pass=$((pass+1)); printf '   ok   %s\n' "$1"; }
bad() { fail=$((fail+1)); printf '  FAIL  %s\n' "$1"; }
chk() { if eval "$2"; then ok "$1"; else bad "$1  <<$2>>"; fi; }

suite() {   # suite <plugin root under test> [spaced]: spaced = the notes folder has a space in its path, like the owner's "My Drive"
  local R="$1" HM BR; HM="$(mktemp -d "$T/hm.XXXXXX")"; BR="$HM/brain"; [ "$2" = spaced ] && BR="$HM/My Drive/brain"
  export HOME="$HM" LIFEHACK_ROOT="$BR"; mkdir -p "$BR" "$HM/elsewhere"; unset CLAUDE_CODE_SESSION_ID
  local H="$R/system/hooks" SID="sess-waves-0001" OD="$HM/.claude/run/observe" OUTSIDE="$HM/elsewhere"
  local MOVER="$H/run_step_hook.sh"
  mover() { python3 -c 'import json,sys; print(json.dumps({"session_id":sys.argv[1],"prompt_id":sys.argv[3],"cwd":sys.argv[4],"hook_event_name":"UserPromptSubmit","prompt":sys.argv[2],"transcript_path":(sys.argv[5] if len(sys.argv) > 5 else "/x")}))' "$1" "$2" "$3" "$4" "${5:-/x}" | sh "$MOVER" 2>&1; }
  local WD="$BR/drafts/builds/demo-skill"

  echo "== START: a fresh run =="
  OUT="$(mover "$SID" "/skill-builder demo-skill" pstart "$OUTSIDE")"
  local RUN; RUN="$WD/runs/$(ls "$WD/runs" | head -1)"
  chk "[S1] step 1 has no start helpers; only the skill reader is AVAILABLE" '! printf "%s" "$OUT" | grep -q "HELPERS FOR THIS STEP START" && printf "%s" "$OUT" | grep -q "AVAILABLE THIS STEP"'
  chk "[S2] no old machinery in the text: no wave list for answers, no receipts, no first-line demand" '! printf "%s" "$OUT" | grep -qi "WAVES FOR THIS TURN\|receipt\|saving your answers"'

  echo "== ANSWER CHECK: ordinary prompts =="
  OUT="$(mover "$SID" "I want a skill that checks my monthly grocery spend against the Marigold-42 envelope" pans1 "$OUTSIDE")"
  chk "[A1] an ordinary prompt carries the ANSWER CHECK with exactly one helper prompt" '[ "$(printf "%s" "$OUT" | grep -c "ANSWER CHECK")" = 1 ] && [ "$(printf "%s" "$OUT" | grep -o "⟦" | wc -l | tr -d " ")" = 1 ]'
  chk "[A2] it tells the AI what to do when the message is not an answer" 'printf "%s" "$OUT" | grep -q "IF NOT" && printf "%s" "$OUT" | grep -q "run no helper"'
  chk "[A3] no wave list, no questioner, no per-turn checker in it" '! printf "%s" "$OUT" | grep -qi "Wave 1 of\|questions.md\|save-check\|harness-check"'
  chk "[A4] his words were kept verbatim in turns.md (code), and the writer brief is a file" 'grep -q "Marigold-42 envelope" "$WD/turns.md" && [ -s "$RUN/waves/writer-brief.md" ]'
  chk "[A5] nothing was written into the folder of the window itself, and no per-turn folder was made" '[ -z "$(ls -A "$OUTSIDE")" ] && [ ! -d "$RUN/waves/pans1" ]'
  mover "$SID" "I want a skill that checks my monthly grocery spend against the Marigold-42 envelope" pans1 "$OUTSIDE" >/dev/null
  chk "[A6] a twin copy of the same prompt id logs the words once" '[ "$(grep -c "### turn pans1" "$WD/turns.md")" = 1 ]'
  OUT2="$(mover "$SID" "/explain" pcmd1 "$OUTSIDE")"
  chk "[A7] a slash command that is not /next or /back gets no ANSWER CHECK" '! printf "%s" "$OUT2" | grep -q "ANSWER CHECK"'
  OUT2="$(mover "$SID" "please run /skill-builder for me" pmid1 "$OUTSIDE")"
  chk "[A8] a command in the middle of a message starts nothing: it is an ordinary prompt" 'printf "%s" "$OUT2" | grep -q "ANSWER CHECK" && ! printf "%s" "$OUT2" | grep -q "RESUME OFFER"'

  echo "== the checker last command =="
    printf '# spec\n' > "$WD/draft-spec.md"
  python3 "$H/lib/sb_spec.py" checked "$WD" >/dev/null
  chk "[N3] the checker last command saves draft-spec.checked.md" '[ -s "$WD/draft-spec.checked.md" ]'

  echo "== NEXT PROMPT: the bar check on the last reply =="
  local TP="$T/tp-$RANDOM.jsonl"
  reply_tp() { python3 -c 'import json,sys
rows=[{"type":"user","message":{"content":"my last words"}},{"type":"assistant","message":{"content":[{"type":"text","text":sys.argv[2]}]}}]
open(sys.argv[1],"w").write("\n".join(json.dumps(r) for r in rows)+"\n")' "$TP" "$1"; }
  reply_tp "no bar in this reply"
  OUT="$(mover "$SID" "the next thing I say" pb1 "$OUTSIDE" "$TP")"
  chk "[B1] a last reply with no bar line raises no mismatch and no receipt file is made" '! printf "%s" "$OUT" | grep -q "BAR MISMATCH" && [ ! -s "$OD/spec-mismatch-$SID.txt" ] && [ ! -e "$RUN/waves/receipt-warn.txt" ] && [ ! -e "$RUN/waves/receipts.log" ]'
  GIVEN="▰▰▰▰▱▱▱▱▱▱ 40% · from code"; printf '["%s"]' "$GIVEN" > "$OD/spec-given-$SID.json"   # what the last turn's per-turn line handed out
  reply_tp "$GIVEN"
  OUT="$(mover "$SID" "and another thing" pb1b "$OUTSIDE" "$TP")"
  chk "[B1c] a last reply that prints the bar code gave last turn exactly raises no mismatch" '! printf "%s" "$OUT" | grep -q "BAR MISMATCH"'
  reply_tp "▰▰▰▰▰▱▱▱▱▱ 50% · typed by hand"
  OUT="$(mover "$SID" "a hand-typed bar came back" pb2 "$OUTSIDE" "$TP")"
  chk "[B2] a hand-typed completion figure in the last reply is a mismatch, said on THIS next turn" 'printf "%s" "$OUT" | grep -q "BAR MISMATCH"'
  chk "[B2b] the one-shot note is spent once said" '[ ! -s "$OD/spec-mismatch-$SID.txt" ]'
  OUT="$(mover "$SID" "a hand-typed bar came back" pb2 "$OUTSIDE" "$TP")"
  chk "[B3] the twin copy of the same prompt id checks nothing a second time (no spurious mismatch)" '! printf "%s" "$OUT" | grep -q "BAR MISMATCH"'
  printf '%s' '{"session_id":"'"$SID"'","last_assistant_message":"▰▰▰▰▰▱▱▱▱▱ 50% · typed by hand"}' | python3 "$H/lib/sb_spec.py" stop "$SID" >/dev/null 2>&1
  chk "[B4] the by-hand form (sb_spec.py stop) still compares a Stop payload's reply" '[ -s "$OD/spec-mismatch-$SID.txt" ]'
  rm -f "$OD/spec-mismatch-$SID.txt"
}

echo "##### plain notes folder"; suite "$PLUG"; REAL_FAIL=$fail
if [ -z "$WAVES_NOBROKEN" ]; then
  echo "##### notes folder with a space in its path"; suite "$PLUG" spaced
  broken() {   # broken <name> <file under plugin> <old> <new> <check id that must fail>
    local C="$T/br-$1"; mkdir -p "$C/.claude/skills"; rsync -a "$PLUG/system" "$PLUG/shared" "$C/"; rsync -a "$PLUG/.claude/skills/skill-builder" "$C/.claude/skills/"
    python3 - "$C/$2" "$3" "$4" <<'PY'
import sys
p, old, new = sys.argv[1:4]
s = open(p, encoding="utf-8").read()
assert old in s, "break marker missing: " + old
open(p, "w", encoding="utf-8").write(s.replace(old, new))
PY
    [ $? = 0 ] || { bad "[broken $1] could not break the copy"; return; }
    local o; o="$(WAVES_NOBROKEN=1 SPEC_PLUG="$C" bash "$0" 2>&1)"
    if printf '%s\n' "$o" | grep -q "FAIL  \[$5\]"; then ok "[broken $1] the copy fails $5"; else bad "[broken $1] $5 did NOT fail on the broken copy"; fi
  }
  broken no-answer-check system/hooks/lib/sb_start.py 'out += sb_waves.answer_text(' 'out += [] and sb_waves.answer_text(' A1
  broken no-turn-log system/hooks/lib/sb_start.py '                sb_spec.log_turn(a[0], pid, prompt, tp)' '                pass' A4
  broken answer-without-the-not-case system/hooks/lib/sb_waves.py 'IF NOT (a "' 'ELSE (a "' A2
  broken command-mid-message system/hooks/lib/sb_start.py 'm = _LEAD.match(_blank(prompt))' 'm = re.search(r"(?<!\S)/skill-builder(?![A-Za-z0-9_-])(?P<rest>[^\n]*)", _blank(prompt))' A8
  broken no-checked-copy system/hooks/lib/sb_spec.py '    _write_atomic(os.path.join(wd, "draft-spec.checked.md"), text)' '    pass' N3
  broken bar-not-checked system/hooks/lib/sb_spec.py '        if bad:
            is_page, s = bad[0]' '        if False:
            is_page, s = bad[0]' B2
  echo "passed=$pass failed=$fail"
  [ "$fail" = 0 ]
else
  echo "passed=$pass failed=$fail"
  [ "$REAL_FAIL" = 0 ]
fi
