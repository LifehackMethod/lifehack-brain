#!/bin/bash
# test_session_context_loader_desk_scope.sh — COMPASS P-71, decision 2g: a desk window loads only
# that desk's knowledge. Until 2026-11-02 the loader globbed EVERY desk's canon/current.md into
# EVERY session; this suite locks the desk-scoped behaviour in.
#
# Cases (from the P-71 fix brief):
#   1. cwd inside desk A -> A's canon loads, B's does NOT;
#   2. cwd outside every desk -> NO desk canon at all;
#   3. the shared root canon still loads in both;
#   4. a missing desk list (no desk-registry.yaml) -> no crash, still exit 0.
# Plus: the explicit $LIFEHACK_DESK signal selects the desk; a desk name with no folder is a LOUD
# miss, not a silent one; the nested-canon warning (Issue #96-§5) still fires for the chosen desk;
# LIFEHACK_DESK=root means no desk; a desk_id that is not a folder name is mapped through the desk
# list (shared/desk_list.py); an unreadable desk list is named, never a crash.
#
# Run: bash system/hooks/tests/test_session_context_loader_desk_scope.sh (exit 0 = all pass)
#
# BEFORE/AFTER SEAM: set LOADER_UNDER_TEST to run this suite against a different copy of
# session_context_loader.sh (the old, all-desks loader fails every desk-scope assertion). The copy
# under test must sit in a tree that has shared/brain_root.py two levels up from it.

HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
LOADER="${LOADER_UNDER_TEST:-$HOOKS/session_context_loader.sh}"
REPO="${HOOKS%/system/hooks}"
[ -f "$LOADER" ] || { echo "CANNOT RUN: no loader at $LOADER"; exit 1; }
LREPO="$(cd "$(dirname "$LOADER")/../.." && pwd)"
[ -f "$LREPO/shared/brain_root.py" ] || { echo "CANNOT RUN: $LREPO/shared/brain_root.py missing"; exit 1; }

SANDBOX="$(mktemp -d "${TMPDIR:-/tmp}/loader-desk-scope.XXXXXX")"
trap 'rm -rf "$SANDBOX"' EXIT
NOTES="$SANDBOX/notes"
mkdir -p "$NOTES/desks/alpha/canon" "$NOTES/desks/beta/canon" "$NOTES/desks/beta/nested-subject/canon"
printf 'Shared root canon: one L.\n' > "$NOTES/canon.md"
printf 'ALPHA canon: prefer warm bulbs 2700K.\n' > "$NOTES/desks/alpha/canon/current.md"
printf 'BETA canon: the tax year ends in April.\n' > "$NOTES/desks/beta/canon/current.md"
printf 'BETA NESTED canon: nested subject facts.\n' > "$NOTES/desks/beta/nested-subject/canon/current.md"
printf 'ALPHA persona: you are Alpha, the lighting desk.\n' > "$NOTES/desks/alpha/persona.md"
printf 'BETA persona: you are Beta, the tax desk.\n' > "$NOTES/desks/beta/persona.md"
# Deliberately NO desk-registry.yaml and no $LIFEHACK_DESK_LIST: the desk is inferred from the
# folder schema, and a missing desk list must mean "no desks to consult", never a crash.

pass=0; fail=0
ok() { pass=$((pass+1)); }
bad() { fail=$((fail+1)); echo " FAIL [$1]: $2"; }

# runin <cwd> [extra env as KEY=VAL...] — runs the loader under test, captures output + rc.
runin() {
  local d="$1"; shift
  OUT="$(cd "$d" && env -u CLAUDE_PLUGIN_ROOT -u LIFEHACK_DESK -u LIFEHACK_DESK_LIST \
        HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" "$@" bash "$LOADER" 2>&1)"
  RC=$?
}
says() { printf '%s' "$OUT" | grep -q "$1"; }
saysnot() { ! printf '%s' "$OUT" | grep -q "$1"; }

echo "── 1: cwd inside desk alpha -> alpha's canon, and ONLY alpha's ────────────"
runin "$NOTES/desks/alpha"
says "you are Alpha" && ok || bad "in desk A: A loads" "alpha canon missing from output"
saysnot "you are Beta" && ok || bad "in desk A: B must not load" "beta canon leaked into a desk-alpha session"
says "desk persona: alpha" && ok || bad "in desk A: header" "the desk is not named in the output"
[ "$RC" = 0 ] && ok || bad "in desk A: exit code" "expected 0, got $RC"

echo "── 2: cwd outside every desk -> NO desk canon ─────────────────────────────"
runin "$SANDBOX"
saysnot "you are Alpha" && ok || bad "outside desks: A must not load" "alpha canon leaked into a no-desk session"
saysnot "you are Beta" && ok || bad "outside desks: B must not load" "beta canon leaked into a no-desk session"
says "No desk this session" && ok || bad "outside desks: wording" "did not say no desk canon was loaded"
[ "$RC" = 0 ] && ok || bad "outside desks: exit code" "expected 0, got $RC"

echo "── 3: the shared root canon still loads, in a desk and out of one ────────"
runin "$NOTES/desks/beta"
saysnot "one L" && ok || bad "root canon not pasted in desk" "root canon dropped inside a desk"
says "you are Beta" && ok || bad "shared canon in desk: B loads" "beta canon missing in a beta session"
saysnot "you are Alpha" && ok || bad "shared canon in desk: A must not load" "alpha canon leaked into a desk-beta session"
runin "$SANDBOX"
saysnot "one L" && ok || bad "shared canon outside desks" "root canon dropped outside desks"
[ "$RC" = 0 ] && ok || bad "shared canon outside: exit code" "expected 0, got $RC"

echo "── 4: a missing desk list means no desks, never a crash ───────────────────"
# No desk-registry.yaml exists anywhere in $NOTES (asserted here so the fixture cannot rot in
# silence), no $LIFEHACK_DESK, no $LIFEHACK_DESK_LIST, cwd in a desk that exists only as folders.
[ ! -e "$NOTES/desks/desk-registry.yaml" ] && ok || bad "fixture" "a desk-registry.yaml appeared — the no-list case tests nothing"
runin "$NOTES/desks/alpha"
says "you are Alpha" && ok || bad "missing desk list: desk still loads" "a missing registry stopped desk inference"
[ "$RC" = 0 ] && ok || bad "missing desk list: exit code" "expected 0, got $RC"

echo "── the explicit signal: \$LIFEHACK_DESK selects the desk from anywhere ───"
OUT="$(cd "$SANDBOX" && env -u CLAUDE_PLUGIN_ROOT -u LIFEHACK_DESK_LIST \
      HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" LIFEHACK_DESK=beta bash "$LOADER" 2>&1)"; RC=$?
says "you are Beta" && ok || bad "env signal" "LIFEHACK_DESK=beta did not load beta's canon"
saysnot "you are Alpha" && ok || bad "env signal: A must not load" "alpha canon leaked despite LIFEHACK_DESK=beta"
[ "$RC" = 0 ] && ok || bad "env signal: exit code" "expected 0, got $RC"

echo "── a desk name that matches no folder is a LOUD miss ─────────────────────"
OUT="$(cd "$SANDBOX" && env -u CLAUDE_PLUGIN_ROOT -u LIFEHACK_DESK_LIST \
      HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" LIFEHACK_DESK=ghost bash "$LOADER" 2>&1)"; RC=$?
says "DESK NOT FOUND" && ok || bad "unknown desk" "no visible message for a desk with no folder"
saysnot "you are Alpha" && ok || bad "unknown desk: nothing loads" "canon loaded despite an unknown desk name"
saysnot "you are Beta" && ok || bad "unknown desk: nothing loads (2)" "canon loaded despite an unknown desk name"
[ "$RC" = 0 ] && ok || bad "unknown desk: exit code" "expected 0, got $RC"

echo "── the nested-canon warning (Issue #96-§5) still fires for the chosen desk"
runin "$NOTES/desks/beta"
says "NESTED CANON NOT LOADED" && ok || bad "nested canon" "no warning for the nested subject under beta"
says "nested-subject" && ok || bad "nested canon: names it" "the warning did not name the nested folder"
runin "$NOTES/desks/alpha"
saysnot "NESTED CANON NOT LOADED" && ok || bad "nested canon: scoped" "a nested warning fired for a desk with none"

echo "── LIFEHACK_DESK=root is safe_input.py's no-desk default, not a missing desk"
OUT="$(cd "$SANDBOX" && env -u CLAUDE_PLUGIN_ROOT -u LIFEHACK_DESK_LIST \
      HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" LIFEHACK_DESK=root bash "$LOADER" 2>&1)"; RC=$?
saysnot "DESK NOT FOUND" && ok || bad "root sentinel" "LIFEHACK_DESK=root reported as a missing desk"
says "No desk this session" && ok || bad "root sentinel: wording" "did not say no desk canon was loaded"
saysnot "one L" && ok || bad "root sentinel: shared canon" "root canon dropped"

echo "── a desk_id that is not a folder name is mapped through the desk list ───"
LIST="$SANDBOX/desk-registry.yaml"
printf 'schema_version: 2\ndesks:\n  - desk_id: taxes\n    open_loops_path: desks/beta/state/open-loops.md\n    purpose_path: desks/beta/canon/purpose.md\n' > "$LIST"
OUT="$(cd "$SANDBOX" && env -u CLAUDE_PLUGIN_ROOT HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" \
      LIFEHACK_DESK_LIST="$LIST" LIFEHACK_DESK=taxes bash "$LOADER" 2>&1)"; RC=$?
says "you are Beta" && ok || bad "desk list mapping" "desk_id 'taxes' -> desks/beta did not load beta's canon"
saysnot "you are Alpha" && ok || bad "desk list mapping: A must not load" "alpha canon leaked"
saysnot "DESK NOT FOUND" && ok || bad "desk list mapping: no false miss" "a listed desk_id reported as missing"
[ "$RC" = 0 ] && ok || bad "desk list mapping: exit code" "expected 0, got $RC"

echo "── an UNREADABLE desk list is said out loud, never a crash ───────────────"
printf 'schema_version: 2\ndesks: []\n  - desk_id: alpha\n' > "$LIST"
OUT="$(cd "$SANDBOX" && env -u CLAUDE_PLUGIN_ROOT HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" \
      LIFEHACK_DESK_LIST="$LIST" LIFEHACK_DESK=taxes bash "$LOADER" 2>&1)"; RC=$?
says "DESK NOT FOUND" && ok || bad "broken desk list" "an unmapped desk_id under a broken list was silent"
# With PyYAML the list is parsed properly and the REAL error is named; without it (CI) the list is
# read line by line, and 'taxes' simply is not in it.
if python3 -c 'import yaml' 2>/dev/null; then
  says "desk list could not be read" && ok || bad "broken desk list: named" "a broken list was not named"
fi
saysnot "one L" && ok || bad "broken desk list: shared canon" "root canon dropped"
saysnot "you are Beta" && ok || bad "broken desk list: nothing loads" "a desk loaded from a broken list"
[ "$RC" = 0 ] && ok || bad "broken desk list: exit code" "expected 0, got $RC"
says "=== end session context ===" && ok || bad "broken desk list: completes" "loader did not finish"

echo ""
echo "RESULT: $pass passed, $fail failed."
[ "$fail" = 0 ] && echo "SESSION CONTEXT DESK-SCOPE GREEN" || exit 1
