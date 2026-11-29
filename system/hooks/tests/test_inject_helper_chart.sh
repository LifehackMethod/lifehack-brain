#!/bin/bash
# test_inject_helper_chart.sh: the helper chart hook is RETIRED (2026-11-29, decision-trees step 7).
# The once-per-session chart was replaced by the helper check-in tree in inject_work_altitude.sh.
# This test proves the retirement: the script is a banner plus `exit 0` (prints nothing, any input, any
# switch value), it is not registered anywhere, and the chart text itself still lives in canon.
# Run: bash system/hooks/tests/test_inject_helper_chart.sh   (exit 0 = all pass)
HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
PLUGIN="$(cd "$HOOKS/../.." && pwd)"
HOOK="$HOOKS/inject_helper_chart.sh"
SB="$(mktemp -d "${TMPDIR:-/tmp}/chart7a.XXXXXX")"; trap 'rm -rf "$SB"' EXIT
pass=0; fail=0
ok()  { pass=$((pass+1)); }
bad() { fail=$((fail+1)); echo "  FAIL [$1]: $2"; }

echo "-- the retired hook prints nothing and exits 0 on every input"
PAYLOAD='{"session_id":"SESS-ABC-123","tool_input":{"description":"Reader plan check","prompt":"Check the plan"}}'
for inp in "$PAYLOAD" '{"tool_input":{"command":"rm -rf /"}}' 'not json at all' ''; do
  OUT=$(printf '%s' "$inp" | env -i PATH="$PATH" HOME="$SB/home" LIFEHACK_STATE_DIR="$SB/state" CLAUDE_PLUGIN_ROOT="$PLUGIN" ROUNDB_HELPER_CHART=on bash "$HOOK" 2>"$SB/err.txt"); RC=$?
  [ "$RC" = 0 ] && ok || bad "rc" "rc=$RC for input: $(printf '%s' "$inp" | head -c 40)"
  [ -z "$OUT" ] && ok || bad "silent" "printed: $(printf '%s' "$OUT" | head -c 80)"
  [ ! -s "$SB/err.txt" ] && ok || bad "stderr" "stderr not empty"
done
[ ! -e "$SB/state/helper-chart-shown" ] && ok || bad "marker" "a marker file was written"

echo "-- the banner is at the top"
head -12 "$HOOK" | grep -q "RETIRED 2026-11-29" && ok || bad "banner" "no RETIRED banner in the first 12 lines"
sed -n '1,14p' "$HOOK" | grep -q '^exit 0$' && ok || bad "exit 0" "no early exit 0 near the top"

echo "-- unregistered everywhere"
for f in hooks/hooks.json .claude/settings.json system/register/register.jsonl; do
  grep -q "inject_helper_chart" "$PLUGIN/$f" && bad "registered" "$f still names inject_helper_chart" || ok
done

echo "-- the chart itself stays in canon (the long form)"
grep -q "helper-chart:start" "$PLUGIN/canon/helpers-and-model-routing-sop.md" && ok || bad "canon chart" "markers missing from canon"

echo; echo "passed $pass, failed $fail"; [ "$fail" = 0 ]
