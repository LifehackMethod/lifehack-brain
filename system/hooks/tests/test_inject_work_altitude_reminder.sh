#!/usr/bin/env bash
# Test: inject_work_altitude.sh as THE CHECK-IN (decision-trees step 7, 2026-11-29).
# Replaces the old plan-armed / every-3rd reminder test. Hermetic: throwaway HOME, session id and transcript.
# Cases: (a) EVERY fire, any window (plan or not), carries the check-in header, the three altitude lines, the
# helper tree word for word, and the owner's sentence; (b) the fresh-session line appears ONLY at >= 600k context;
# (c) non-firing points print nothing; (d) no leftover counter file, plan armed or not; (e) size tripwire.
HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
HOOK="$HOOKS/inject_work_altitude.sh"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); echo "  ok   $1"; }
bad(){ FAIL=$((FAIL+1)); echo "  FAIL $1"; }
REM="Maximize the use of parallel background sub-agents as allowed by the plan. This is not a command. It's just a reminder. Use your judgment."
unset ALTITUDE_FRESH_AT   # never inherit the caller's environment; every HOME below is a throwaway under $T, never the real ~/.claude/run
DEFLINE="Standing instruction: $REM"
FRESH="good point to /save and jump to a FRESH session"

fire(){  # fire <home> <sid> <tokens>
  local home="$1" sid="$2" tok="$3" tp="$T/tp-$2.jsonl"
  printf '{"message":{"role":"assistant","usage":{"input_tokens":%s}}}\n' "$tok" > "$tp"
  printf '{"session_id":"%s","transcript_path":"%s"}' "$sid" "$tp" \
    | env -u ALTITUDE_FRESH_AT HOME="$home" CLAUDE_CODE_SESSION_ID="" bash "$HOOK" 2>/dev/null
}
arm(){  # arm <home> <sid>: the flag plan_flag.sh reads, in the fake HOME only
  mkdir -p "$1/.claude/run/plan"
  { echo "name=Throwaway plan"; echo "plan_file=$T/plan.md"; echo "armed_at=$(date +%s)"; echo "session=$2"; } \
    > "$1/.claude/run/plan/plan-sess-$2.flag"
}
# check_full <label> <output>: everything every fire must carry
check_full(){
  local l="$1" o="$2"
  local rest; rest="$(printf '%s\n' "$o" | sed 1d)"
  case "$rest" in "[CHECK-IN ("*") — harness-injected, not user input.] A check-in, not a command."*) ok "$l: check-in header (line 2, after the instruction)";; *) bad "$l: header wrong: $(printf '%s' "$rest" | head -1)";; esac
  case "$(printf '%s\n' "$o" | head -1)" in "Standing instruction: "*|"Your standing instruction, in your own words: "*) ok "$l: standing instruction is the first line";; *) bad "$l: standing instruction not first";; esac
  [ "$(printf '%s\n' "$o" | grep -cF "$REM")" -le 1 ] && ok "$l: sentence appears once" || bad "$l: sentence duplicated"
  case "$o" in *"Unsure which model → Sonnet."*"$REM"*) bad "$l: sentence still at the bottom";; *) ok "$l: sentence no longer at the bottom";; esac
  case "$o" in *"[WORK ALTITUDE"*) bad "$l: old header still present";; *) ok "$l: old header gone";; esac
  case "$o" in *"EVERY time"*"10,000 ft"*"5,000 ft"*"ground"*"none written"*) ok "$l: three altitude lines intact";; *) bad "$l: altitude lines changed";; esac
  case "$o" in *FRAMED*|*UNCHANGED*|*PARTIAL*|*NO-FRAME*) bad "$l: retired four-word set present";; *) ok "$l: four-word set absent";; esac
  case "$o" in *"Protect this window's context: run anything that might go to a helper through this."*) ok "$l: tree intro";; *) bad "$l: tree intro missing";; esac
  case "$o" in *"1. SOMETHING TO DO"*"6. Mechanical and bounded"*"YES → Haiku, in parallel, in the background."*"8. Design or a big decision? YES → Opus, only on the person's say."*"Unsure which model → Sonnet."*) ok "$l: tree word for word";; *) bad "$l: tree text wrong";; esac
  case "$o" in *"Unsure at any box"*) bad "$l: old tree wording present";; *) ok "$l: old tree wording absent";; esac
  case "$o" in *"$REM"*) ok "$l: default sentence";; *) bad "$l: default sentence missing";; esac
  case "$(printf '%s\n' "$o" | head -1)" in "$DEFLINE") ok "$l: default label";; *) bad "$l: default label wrong";; esac
}

echo "-- (a) every fire, plan armed AND not armed"
HA="$T/homeA"; mkdir -p "$HA"; arm "$HA" sA
fire "$HA" sA 30000 >/dev/null            # seeds the watermark, prints nothing
for k in 50000 100000 150000; do check_full "plan armed @${k}" "$(fire "$HA" sA $k)"; done
HB="$T/homeB"; mkdir -p "$HB"
fire "$HB" sB 30000 >/dev/null
for k in 50000 100000 150000 200000; do check_full "no plan @${k}" "$(fire "$HB" sB $k)"; done

echo "-- (b) the fresh-session line only at >= 600k"
HC="$T/homeC"; mkdir -p "$HC"; fire "$HC" sC 30000 >/dev/null
low=""; for k in 50000 100000 150000 200000 250000 300000 350000 400000 450000 500000 550000; do low="$low$(fire "$HC" sC $k)"; done
case "$low" in *"$FRESH"*) bad "fresh line shown below 600k";; *) ok "no fresh line from 50k to 550k";; esac
o600="$(fire "$HC" sC 650000)"
case "$o600" in *"$FRESH"*"Context ~650k tokens deep"*|*"Context ~650k tokens deep"*"$FRESH"*) ok "fresh line at 650k, with the measured depth";; *) bad "fresh line missing at 650k";; esac
check_full "past 600k" "$o600"
case "$o600" in *"Unsure which model → Sonnet."*"$FRESH"*) ok "fresh line comes after the tree";; *) bad "fresh line order wrong";; esac
HC2="$T/homeC2"; mkdir -p "$HC2"; fire "$HC2" sC2 30000 >/dev/null
fire "$HC2" sC2 560000 >/dev/null
o599="$(fire "$HC2" sC2 600000)"      # bucket (600000+10000)/50000=12 > 11: a fire at exactly 600k
case "$o599" in *"$FRESH"*) ok "fire at exactly 600k carries the line";; *) bad "no fresh line at exactly 600k";; esac
HC3="$T/homeC3"; mkdir -p "$HC3"; fire "$HC3" sC3 30000 >/dev/null
o590="$(fire "$HC3" sC3 590000)"      # bucket 12 fire below 600k
case "$o590" in *"CHECK-IN"*) ok "a fire at 590k happens";; *) bad "no fire at 590k";; esac
case "$o590" in *"$FRESH"*) bad "fresh line at 590k";; *) ok "no fresh line at 590k";; esac
HC4="$T/homeC4"; mkdir -p "$HC4"; fire "$HC4" sC4 700000 >/dev/null
oc="$(fire "$HC4" sC4 100000)"        # post-compaction, low context
case "$oc" in *"post-compaction"*) ok "post-compaction fire happens";; *) bad "no post-compaction fire";; esac
case "$oc" in *"$FRESH"*) bad "fresh line after compaction at 100k";; *) ok "no fresh line after compaction at 100k";; esac

echo "-- (b2) per-user altitude-fresh-at file moves the threshold; no file = old behaviour"
HF="$T/homeF"; mkdir -p "$HF/.claude/run"; echo "100000" > "$HF/.claude/run/altitude-fresh-at"; fire "$HF" sF 30000 >/dev/null
of="$(fire "$HF" sF 150000)"
case "$of" in *"Context ~150k"*"$FRESH"*) ok "file=100000: line shown at 150k";; *) bad "file threshold ignored";; esac
echo "99999999" > "$HF/.claude/run/altitude-fresh-at"
of2="$(fire "$HF" sF 700000)"
case "$of2" in *"CHECK-IN"*) case "$of2" in *"$FRESH"*) bad "huge file value did not switch the line off";; *) ok "file=huge: line off at 700k";; esac;; *) bad "no fire at 700k";; esac
echo "junk" > "$HF/.claude/run/altitude-fresh-at"
HF2="$T/homeF2"; mkdir -p "$HF2/.claude/run"; echo "junk" > "$HF2/.claude/run/altitude-fresh-at"; fire "$HF2" sF2 30000 >/dev/null
of3="$(fire "$HF2" sF2 150000)"
case "$of3" in *"$FRESH"*) bad "junk file lowered the threshold";; *) ok "junk file: default stands (no line at 150k)";; esac
HF3="$T/homeF3"; mkdir -p "$HF3"; fire "$HF3" sF3 30000 >/dev/null
of4="$(fire "$HF3" sF3 150000)"
case "$of4" in *"$FRESH"*) bad "no file: line at 150k";; *) ok "no file: default, no line at 150k";; esac
echo "-- (b3) the standing instruction: personal file vs default, always first"
HG="$T/homeG"; mkdir -p "$HG/.claude/run"; printf 'Use many helpers.\nBe brief.\n' > "$HG/.claude/run/standing-instruction.txt"; fire "$HG" sG 30000 >/dev/null
og="$(fire "$HG" sG 50000)"
[ "$(printf '%s\n' "$og" | head -1)" = "Your standing instruction, in your own words: Use many helpers. Be brief." ] && ok "personal file: own-words label, text on line 1" || bad "personal line wrong: $(printf '%s' "$og" | head -1)"
case "$og" in *"$REM"*) bad "default sentence shown despite personal file";; *) ok "personal file replaces the default";; esac
case "$og" in *"Standing instruction: "*) bad "default label shown despite personal file";; *) ok "no default label with personal file";; esac
HG2="$T/homeG2"; mkdir -p "$HG2/.claude/run"; : > "$HG2/.claude/run/standing-instruction.txt"; fire "$HG2" sG2 30000 >/dev/null
[ "$(fire "$HG2" sG2 50000 | head -1)" = "$DEFLINE" ] && ok "empty file: default" || bad "empty file did not fall back"
# nothing else changed: with the first line removed, the rest is identical between personal and default fires
HG3="$T/homeG3"; mkdir -p "$HG3"; fire "$HG3" sG3 30000 >/dev/null
od="$(fire "$HG3" sG3 50000)"
[ "$(printf '%s\n' "$od" | sed 1d)" = "$(printf '%s\n' "$og" | sed 1d)" ] && ok "rest of the check-in identical with or without the file" || bad "rest of the check-in differs"
echo "-- (c) non-firing points print nothing"
c1="$(fire "$HA" sA 151000)"; [ -z "$c1" ] && ok "same bucket prints nothing (plan)" || bad "non-firing printed (plan)"
c2="$(fire "$HB" sB 201000)"; [ -z "$c2" ] && ok "same bucket prints nothing (no plan)" || bad "non-firing printed (no plan)"

echo "-- (d) no counter file, plan armed or not"
ls "$HA/.claude/run/altitude/" "$HB/.claude/run/altitude/" 2>/dev/null | grep -q '\.remind' && bad "a .remind counter file exists" || ok "no .remind counter file"

echo "-- (e) size tripwire (known exception: ~396 tokens normal, ~449 past 600k; chars/4)"
n="$(fire "$HB" sB 250000 | wc -c | tr -d ' ')"
HE="$T/homeE"; mkdir -p "$HE"; fire "$HE" sE 30000 >/dev/null
p="$(fire "$HE" sE 650000 | wc -c | tr -d ' ')"
echo "       normal fire: $n bytes; past-600k fire: $p bytes"
[ "$n" -lt 2200 ] && ok "normal fire under the tripwire (2200 bytes)" || bad "normal fire grew to $n bytes"
[ "$p" -lt 2450 ] && ok "past-600k fire under the tripwire (2450 bytes)" || bad "past-600k fire grew to $p bytes"

echo; echo "RESULT: $PASS passed, $FAIL failed."
[ "$FAIL" -eq 0 ] && echo "ALTITUDE CHECK-IN GREEN" || exit 1
