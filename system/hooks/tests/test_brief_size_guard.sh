#!/bin/bash
# SIZE GUARD for the Harness brief's delivery. Fails, with a message saying what to do, if
#   (1) any SessionStart hook registered in hooks/hooks.json prints more than HOOK_CEILING characters, or
#   (2) the plugin's CLAUDE.md grows past BRIEF_CEILING characters.
#
# WHY: Claude Code caps each SessionStart hook's output at 10,000 characters and, over the cap, REPLACES the
# output with a ~2 KB preview and no warning (measured 2026-11-28: the 16.7 KB brief arrived as a fragment and
# nobody knew). 9,000 leaves margin for JSON escaping and a counting-method difference (bytes vs characters).
# The brief itself now loads through the user's @import, which has no such cap, but a brief that keeps growing
# is read less carefully, so it has its own, looser ceiling. Raising either ceiling is the maintainer's call.
#
# Each hook is run alone in a scratch folder with a temp HOME, never the real ~/.claude, and a hook that
# fails or times out is skipped (it printed nothing we could count); the guard measures, it does not judge.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
HOOK_CEILING=9000
BRIEF_CEILING=20000
TO=""; command -v timeout >/dev/null 2>&1 && TO="timeout 30"   # not on every machine; a hang is then the hook's own fault
PASS=0; FAIL=0
ok(){ printf '  PASS  %s\n' "$1"; PASS=$((PASS+1)); }
no(){ printf '  FAIL  %s\n' "$1"; printf '        %s\n' "$2"; FAIL=$((FAIL+1)); }

n=$(wc -m < "$REPO/CLAUDE.md" | tr -d ' ')
[ "$n" -le "$BRIEF_CEILING" ] && ok "plugin CLAUDE.md is $n characters (ceiling $BRIEF_CEILING)" \
  || no "plugin CLAUDE.md is $n characters, over the $BRIEF_CEILING ceiling" "Trim it, or have the maintainer raise BRIEF_CEILING in this file on purpose."

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/fakehome/.claude" "$TMP/work"
cmds="$(python3 - "$REPO/hooks/hooks.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
for grp in d["hooks"].get("SessionStart", []):
    for h in grp.get("hooks", []):
        print(h["command"])
PY
)"
count=0
while IFS= read -r cmd; do
  [ -n "$cmd" ] || continue
  count=$((count+1))
  out="$( cd "$TMP/work" && HOME="$TMP/fakehome" CLAUDE_PLUGIN_ROOT="$REPO" CLAUDE_PROJECT_DIR="$TMP/work" \
          $TO bash -c "$cmd" </dev/null 2>/dev/null )"
  len=$(printf '%s' "$out" | wc -m | tr -d ' ')
  name="$(printf '%s' "$cmd" | sed 's/.*\///; s/"//g')"
  [ "$len" -le "$HOOK_CEILING" ] && ok "SessionStart hook $name prints $len characters (ceiling $HOOK_CEILING)" \
    || no "SessionStart hook $name prints $len characters, over the $HOOK_CEILING ceiling" "Claude Code replaces output over 10,000 with a 2 KB preview, silently. Print a pointer instead (see emit_harness_brief.sh)."
done <<< "$cmds"
[ "$count" -gt 0 ] && ok "found $count SessionStart hook commands to measure" || no "no SessionStart hooks found in hooks/hooks.json" "the guard would pass vacuously"

echo; echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
