#!/usr/bin/env bash
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: the method says a plan with a "10,000 ft" frame needs a Delegation field and a Fan-out field
#      ("A plan missing either is not ready", plan's form; tree node P3b). plan_flag.sh now WARNS
#      when either is missing. This suite proves the warning fires, is silent when it should be,
#      and never changes the exit code.
# GUARDS: sandbox only. HOME is redirected under /tmp; nothing here touches the live store.
# REDIRECT: subject is system/hooks/plan_flag.sh, function _method_fields.
# SIGNPOST: spec is section B of the build-skill-v2 handoff-sop proposal; hook rules canon/hook-sop.md.
# FAIL_POSTURE: N/A (a test). Non-zero exit = at least one case failed.
# UPDATED: 2026-12-25 (new)
# ─────────────────────────────────────────────────────────────────────────────
#   bash system/hooks/tests/test_plan_method_fields.sh
HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
PLF="$HOOKS/plan_flag.sh"
SB=/tmp/plan-method-test.$$
mkdir -p "$SB"
trap 'rm -rf "$SB"' EXIT
PASS=0; FAIL=0
ok(){  PASS=$((PASS+1)); printf '  ok   %s\n' "$1"; }
bad(){ FAIL=$((FAIL+1)); printf '  FAIL %s\n       got: %s\n' "$1" "$2"; }

mk(){ # $1=file $2=body
  printf '%s\n' "$2" > "$1"; }
BOTH="$SB/both.plan.md";  mk "$BOTH"  "$(printf '# Both Plan\n10,000 ft: the aim\n- done: used on a real job (real-world)\n## Delegation\nx\n## Fan-out\ny')"
NODEL="$SB/nodel.plan.md"; mk "$NODEL" "$(printf '# NoDel Plan\n10,000 ft: the aim\n- done: used on a real job (real-world)\n## Fan-out\ny')"
NOFAN="$SB/nofan.plan.md"; mk "$NOFAN" "$(printf '# NoFan Plan\n10,000 ft: the aim\n- done: used on a real job (real-world)\n## Delegation\nx')"
NEITH="$SB/neither.plan.md"; mk "$NEITH" "$(printf '# Neither Plan\n10,000 ft: the aim\n- done: used on a real job (real-world)')"
NORW="$SB/norw.plan.md"; mk "$NORW" "$(printf '# NoRW Plan\n10,000 ft: the aim\n## Delegation\nx\n## Fan-out\ny')"
PLAIN="$SB/plain.plan.md"; mk "$PLAIN" "$(printf '# Plain Plan\njust a plan, no fields')"

# each case gets its own session so the lock never interferes (RANDOM: the helpers run in subshells)
n=0
rec(){ printf '{"tool_input":{"planFilePath":"%s"}}' "$1" | env HOME="$SB" CLAUDE_CODE_SESSION_ID="m$RANDOM$RANDOM" bash "$PLF" record 2>/dev/null; }
set_(){ env HOME="$SB" CLAUDE_CODE_SESSION_ID="m$RANDOM$RANDOM" bash "$PLF" set "$1" 2>/dev/null; }

echo "-- record (PreToolUse: JSON additionalContext) --"
OUT="$(rec "$BOTH")"; RC=$?
[ "$RC" = 0 ] && [ -z "$OUT" ] && ok "both fields: silent, exit 0" || bad "record both" "rc=$RC out=$OUT"
OUT="$(rec "$PLAIN")"; RC=$?
[ "$RC" = 0 ] && [ -z "$OUT" ] && ok "no '10,000 ft': silent, exit 0" || bad "record plain" "rc=$RC out=$OUT"
OUT="$(rec "$NODEL")"; RC=$?
[ "$RC" = 0 ] && ok "missing Delegation: exit 0" || bad "rc" "$RC"
printf '%s' "$OUT" | python3 -c 'import sys,json; d=json.load(sys.stdin)["hookSpecificOutput"]; t=d["additionalContext"]; assert d["hookEventName"]=="PreToolUse"; assert "NoDel Plan has no Delegation" in t and "Fan-out" not in t and "tree node P3b" in t' 2>/dev/null \
  && ok "missing Delegation: valid JSON warning naming Delegation only" || bad "record nodel json" "$OUT"
OUT="$(rec "$NOFAN")"; RC=$?
printf '%s' "$OUT" | python3 -c 'import sys,json; t=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"]; assert "NoFan Plan has no Fan-out" in t and "Delegation" not in t' 2>/dev/null \
  && [ "$RC" = 0 ] && ok "missing Fan-out: warns naming Fan-out only, exit 0" || bad "record nofan" "rc=$RC $OUT"
OUT="$(rec "$NEITH")"; RC=$?
printf '%s' "$OUT" | python3 -c 'import sys,json; t=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"]; assert t.count("PLAN WARNING:")==2' 2>/dev/null \
  && [ "$RC" = 0 ] && ok "missing both: two warnings, exit 0" || bad "record neither" "rc=$RC $OUT"
OUT="$(rec "$NORW")"; RC=$?
printf '%s' "$OUT" | python3 -c 'import sys,json; t=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"]; assert t.count("PLAN WARNING:")==1 and "NoRW Plan has no real-world done line" in t' 2>/dev/null \
  && [ "$RC" = 0 ] && ok "missing (real-world) tag: one warning, exit 0" || bad "record norw" "rc=$RC $OUT"

echo "-- set (plain stdout) --"
OUT="$(set_ "$BOTH")"; RC=$?
case "$OUT" in *"PLAN WARNING"*) bad "set both warned" "$OUT";; *) [ "$RC" = 0 ] && ok "both fields: silent, exit 0" || bad "set both rc" "$RC";; esac
OUT="$(set_ "$PLAIN")"; RC=$?
case "$OUT" in *"PLAN WARNING"*) bad "set plain warned" "$OUT";; *) [ "$RC" = 0 ] && ok "no '10,000 ft': silent, exit 0" || bad "set plain rc" "$RC";; esac
OUT="$(set_ "$NODEL")"; RC=$?
case "$OUT" in *"PLAN WARNING: NoDel Plan has no Delegation."*) ok "missing Delegation: plain warning";; *) bad "set nodel" "$OUT";; esac
case "$OUT" in *"has no Fan-out"*) bad "set nodel also named Fan-out" "$OUT";; esac
[ "$RC" = 0 ] && ok "missing Delegation: exit 0" || bad "set nodel rc" "$RC"
OUT="$(set_ "$NOFAN")"
case "$OUT" in *"NoFan Plan has no Fan-out."*) ok "missing Fan-out: plain warning";; *) bad "set nofan" "$OUT";; esac
OUT="$(set_ "$NEITH")"
[ "$(printf '%s\n' "$OUT" | grep -c 'PLAN WARNING')" = 2 ] && ok "missing both: two warnings" || bad "set neither" "$OUT"

echo "-- lock refusal exit codes unchanged --"
n=$((n+1)); S="m$n"
printf '{"tool_input":{"planFilePath":"%s"}}' "$BOTH" | env HOME="$SB" CLAUDE_CODE_SESSION_ID="$S" bash "$PLF" record >/dev/null 2>&1
printf '{"tool_input":{"planFilePath":"%s"}}' "$NEITH" | env HOME="$SB" CLAUDE_CODE_SESSION_ID="$S" bash "$PLF" record >/dev/null 2>&1; RC=$?
[ "$RC" = 2 ] && ok "record of a different plan still refused (exit 2)" || bad "record refusal rc" "$RC"
env HOME="$SB" CLAUDE_CODE_SESSION_ID="$S" bash "$PLF" set "$NEITH" >/dev/null 2>&1; RC=$?
[ "$RC" = 3 ] && ok "set of a different plan still refused (exit 3)" || bad "set refusal rc" "$RC"
OUT="$(set_ "$NORW")"; RC=$?
case "$OUT" in *"PLAN WARNING: NoRW Plan has no real-world done line."*) [ "$RC" = 0 ] && ok "missing (real-world) tag: plain warning, exit 0" || bad "set norw rc" "$RC";; *) bad "set norw" "$OUT";; esac
OUT="$(set_ "$BOTH")"; case "$OUT" in *"real-world"*) bad "tagged plan warned" "$OUT";; *) ok "(real-world) tag present: no new warning";; esac

echo; echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
