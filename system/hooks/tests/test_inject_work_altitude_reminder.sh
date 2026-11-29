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
FRESH="good point to /save and jump to a FRESH session"

fire(){  # fire <home> <sid> <tokens>
  local home="$1" sid="$2" tok="$3" tp="$T/tp-$2.jsonl"
  printf '{"message":{"role":"assistant","usage":{"input_tokens":%s}}}\n' "$tok" > "$tp"
  printf '{"session_id":"%s","transcript_path":"%s"}' "$sid" "$tp" \
    | env HOME="$home" CLAUDE_CODE_SESSION_ID="" bash "$HOOK" 2>/dev/null
}
arm(){  # arm <home> <sid>: the flag plan_flag.sh reads, in the fake HOME only
  mkdir -p "$1/.claude/run/plan"
  { echo "name=Throwaway plan"; echo "plan_file=$T/plan.md"; echo "armed_at=$(date +%s)"; echo "session=$2"; } \
    > "$1/.claude/run/plan/plan-sess-$2.flag"
}
# check_full <label> <output>: everything every fire must carry
check_full(){
  local l="$1" o="$2"
  case "$o" in "[CHECK-IN ("*") — harness-injected, not user input.] A check-in, not a command."*) ok "$l: check-in header";; *) bad "$l: header wrong: $(printf '%s' "$o" | head -1)";; esac
  case "$o" in *"[WORK ALTITUDE"*) bad "$l: old header still present";; *) ok "$l: old header gone";; esac
  case "$o" in *"EVERY time"*"10,000 ft"*"5,000 ft"*"ground"*"none written"*) ok "$l: three altitude lines intact";; *) bad "$l: altitude lines changed";; esac
  case "$o" in *FRAMED*|*UNCHANGED*|*PARTIAL*|*NO-FRAME*) bad "$l: retired four-word set present";; *) ok "$l: four-word set absent";; esac
  case "$o" in *"Protect this window's context: run anything that might go to a helper through this."*) ok "$l: tree intro";; *) bad "$l: tree intro missing";; esac
  case "$o" in *"1. SOMETHING TO DO"*"6. Mechanical and bounded"*"YES → Haiku, in parallel, in the background."*"8. Design or a big decision? YES → Opus, only on the person's say."*"Unsure which model → Sonnet."*) ok "$l: tree word for word";; *) bad "$l: tree text wrong";; esac
  case "$o" in *"Unsure at any box"*) bad "$l: old tree wording present";; *) ok "$l: old tree wording absent";; esac
  case "$o" in *"$REM"*) ok "$l: owner's sentence";; *) bad "$l: owner's sentence missing";; esac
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
case "$o600" in *"$REM"*"$FRESH"*) ok "fresh line comes after the tree and sentence";; *) bad "fresh line order wrong";; esac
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
[ "$n" -lt 2100 ] && ok "normal fire under the tripwire (2100 bytes)" || bad "normal fire grew to $n bytes"
[ "$p" -lt 2400 ] && ok "past-600k fire under the tripwire (2400 bytes)" || bad "past-600k fire grew to $p bytes"

echo; echo "RESULT: $PASS passed, $FAIL failed."
[ "$FAIL" -eq 0 ] && echo "ALTITUDE CHECK-IN GREEN" || exit 1
