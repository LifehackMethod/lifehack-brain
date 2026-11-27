#!/bin/bash
# Matrix for OBSERVE MODE after round 2d: no live reviewer. `observe <skill>` only remembers which skill and notes folder (and starts the
# skill), `note <words>` appends one line, `wrap` hands the AI the paths for ONE reviewer helper that reads the session once. The prompt
# hook is system/hooks/observe_ups.sh, the switch system/tools/observe_flag.sh, the Stop step system/hooks/end_of_turn_checks.sh.
# Temp HOME and temp notes root for every run. UNARMED cases first; each check is then shown FAILING on a deliberately broken copy.
PLUG="${OBS_PLUG:-$(cd "$(dirname "$0")/../../.." && pwd -P)}"
T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok()  { pass=$((pass+1)); printf '   ok   %s\n' "$1"; }
bad() { fail=$((fail+1)); printf '  FAIL  %s\n' "$1"; }
chk() { if eval "$2"; then ok "$1"; else bad "$1  <<$2>>"; fi; }

suite() {
  local R="$1" HM; HM="$(mktemp -d "$T/hm.XXXXXX")"
  export HOME="$HM" LIFEHACK_ROOT="$HM/brain"; mkdir -p "$HM/brain"
  local EOT="$R/system/hooks/end_of_turn_checks.sh" UPS="$R/system/hooks/observe_ups.sh" FT="$R/system/tools/observe_flag.sh"
  local OD="$HM/.claude/run/observe" NB="$HM/brain/drafts/builds/audit"
  upsj() { python3 -c 'import json,sys; print(json.dumps({"session_id":sys.argv[1],"prompt_id":"p","cwd":"/x","hook_event_name":"UserPromptSubmit","prompt":sys.argv[2],"transcript_path":"/tmp/the-transcript.jsonl"}))' "$1" "$2"; }
  ups() { upsj "$1" "$2" | bash "$UPS"; }
  stopj() { python3 -c 'import json,sys; print(json.dumps({"session_id":sys.argv[1],"prompt_id":"p1","hook_event_name":"Stop","stop_hook_active":False,"last_assistant_message":"done","cwd":"/x"}))' "$1"; }

  echo "== UNARMED =="
  chk "[U1] a quiet prompt: no output, nothing written" '[ -z "$(ups s0 "hello there")" ] && [ ! -e "$OD" ]'
  chk "[U2] unarmed Stop: exit 0, no output" '[ -z "$(stopj s0 | bash "$EOT" 2>&1)" ]'
  chk "[U3] a note with nothing watched is not filed, and says so" 'ups s0 "/skill-builder note a thing" | grep -q "OBSERVE NOTE NOT FILED"'

  echo "== ARMED =="
  chk "[A0] observe <skill> arms and says which skill to start" 'ups s1 "/skill-builder observe audit" | grep -q "OBSERVE ARMED: Observing audit" '
  chk "[A1] the flag names the skill file, the notes folder and the session" 'grep -q "^skill_file=.*/audit/SKILL.md$" "$OD/observe-sess-s1.flag" && grep -q "^notes_dir=$NB$" "$OD/observe-sess-s1.flag"'
  chk "[A2] an armed Stop launches NO reviewer: no stop payload file, no pid file, nothing running" 'stopj s1 | bash "$EOT" >/dev/null 2>&1; [ ! -e "$OD/stop-s1.json" ] && [ ! -e "$OD/review-s1.pid" ]'
  chk "[A3] a prompt is never given a reviewer line or a spec line, even with an old inbox file" 'mkdir -p "$OD"; echo "HIGH: stale" > "$OD/inbox-s1.txt"; [ -z "$(ups s1 "just talking")" ]'

  echo "== NOTE and WRAP =="
  chk "[N1] note appends the words of the person word for word and files it via the tagged line" 'ups s1 "/skill-builder note the second screen was confusing" | grep -q "OBSERVE NOTE FILED" && grep -q "the second screen was confusing" "$NB/observe-notes.md"'
  chk "[N2] a second note is a second line, the first kept" 'ups s1 "/skill-builder note another thought" >/dev/null; [ "$(grep -c "^###" "$NB/observe-notes.md")" = 2 ]'
  OUT="$(ups s1 "/skill-builder wrap")"
  chk "[W1] wrap names the skill file, the notes file, the findings file and the session transcript" 'printf "%s" "$OUT" | grep -q "OBSERVE WRAP: skill audit" && printf "%s" "$OUT" | grep -q "audit/SKILL.md" && printf "%s" "$OUT" | grep -q "observe-notes.md" && printf "%s" "$OUT" | grep -q "findings.md" && printf "%s" "$OUT" | grep -q "/tmp/the-transcript.jsonl"'
  chk "[W2] the wrap reviewer brief exists in the skill builder" '[ -s "$R/.claude/skills/skill-builder/prompts/subagents/reviewer-wrap.md" ]'
  chk "[M1] a note word in the middle of a message arms and files nothing" 'ups s2 "please /skill-builder note this mid-message" | grep -q "OBSERVE NOTE" ; [ $? -ne 0 ]'
  chk "[O1] observe off clears the watch" 'ups s1 "/skill-builder observe off" | grep -q "OBSERVE OFF"; [ ! -e "$OD/observe-sess-s1.flag" ]'
  chk "[X1] the live reviewer script is gone from the live tree" '[ ! -e "$R/system/tools/observe_review.sh" ]'
}

echo "##### the real tree"; suite "$PLUG"; REAL_FAIL=$fail
if [ -z "$OBS_NOBROKEN" ]; then
  broken() {   # broken <name> <file under plugin> <old> <new> <check id that must fail>
    local C="$T/br-$1"; mkdir -p "$C/.claude/skills"; rsync -a "$PLUG/system" "$PLUG/shared" "$C/"; rsync -a "$PLUG/.claude/skills/skill-builder" "$PLUG/.claude/skills/audit" "$C/.claude/skills/"
    python3 - "$C/$2" "$3" "$4" <<'PY'
import sys
p, old, new = sys.argv[1:4]
s = open(p, encoding="utf-8").read()
assert old in s, "break marker missing: " + old
open(p, "w", encoding="utf-8").write(s.replace(old, new))
PY
    [ $? = 0 ] || { bad "[broken $1] could not break the copy"; return; }
    local o; o="$(OBS_NOBROKEN=1 OBS_PLUG="$C" bash "$0" 2>&1)"
    if printf '%s\n' "$o" | grep -q "FAIL  \[$5\]"; then ok "[broken $1] the copy fails $5"; else bad "[broken $1] $5 did NOT fail on the broken copy"; fi
  }
  broken wrap-no-transcript system/hooks/observe_ups.sh 'os.path.join(nd, "findings.md"), tpath or "(not given)"))' 'os.path.join(nd, "findings.md"), "(none)"))' W1
  broken note-not-filed system/hooks/observe_ups.sh 'f.write("\n### %s\n%s%s\n" %' 'f.write("" and "\n### %s\n%s%s\n" %' N1
  broken mid-message-arms system/hooks/observe_ups.sh 'm = re.match(r"\s*/(?:' 'm = re.search(r"/(?:' M1
  echo "passed=$pass failed=$fail"
  [ "$fail" = 0 ]
else
  echo "passed=$pass failed=$fail"; [ "$REAL_FAIL" = 0 ]
fi
