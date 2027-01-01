#!/usr/bin/env bash
# Test: inject_work_altitude.sh warns when hooks/hooks.json changed after the session started.
# Hermetic: the hook is COPIED into a throwaway tree with its own hooks.json and HOME.
# The last case is the deliberate break: the comparison is reversed in a copy and the warning must vanish.
# Run: bash system/hooks/tests/test_stale_hooks_warning.sh   (exit 0 = all pass)
HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/tree/system/hooks/lib" "$T/tree/hooks" "$T/fake"
cp "$HOOKS/inject_work_altitude.sh" "$T/tree/system/hooks/"
cp "$HOOKS/lib/journal.sh" "$T/tree/system/hooks/lib/"
HOOK="$T/tree/system/hooks/inject_work_altitude.sh"
PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); echo "  ok   $1"; }
bad(){ FAIL=$((FAIL+1)); echo "  FAIL $1"; }
WARN="HOOKS CHANGED SINCE THIS WINDOW OPENED ("

set_list(){ echo "{\"v\":\"$1\"}" > "$T/tree/hooks/hooks.json"; touch -t "$2" "$T/tree/hooks/hooks.json"; }  # <content> <YYYYMMDDhhmm>
tp(){ printf '{"type":"summary"}\n{"timestamp":"2026-06-15T12:00:00.000Z"}\n{"timestamp":"2026-12-15T12:00:00.000Z"}\n' > "$T/$1.jsonl"; }
fire(){  # fire <sid> [hook] [transcript]
  printf '{"session_id":"%s","transcript_path":"%s"}' "$1" "${3:-$T/$1.jsonl}" \
    | env HOME="$T/fake" CLAUDE_CODE_SESSION_ID="" bash "${2:-$HOOK}" 2>&1
}
silent(){  # silent <label> <output> <rc>
  [ -z "$2" ] && [ "$3" = 0 ] && ok "$1" || bad "$1: rc=$3 $2"
}

set_list a 202609010000; tp new
o="$(fire new)"; rc=$?
case "$o" in "$WARN"2026-09-01\ 00:00\):*"Tell the person to close and reopen it.") ok "newer hooks.json warns, with its date";; *) bad "no warning: $o";; esac
[ "$rc" = 0 ] && [ "$(printf '%s\n' "$o" | wc -l | tr -d ' ')" = 1 ] && ok "one line, exit 0" || bad "rc=$rc or more than one line"
o="$(fire new)"; silent "silent on the second call" "$o" "$?"
set_list b 202610010000
case "$(fire new)" in "$WARN"*) ok "a new hooks.json version warns again";; *) bad "new version silent";; esac

set_list a 202601010000; tp old
o="$(fire old)"; silent "older hooks.json is silent" "$o" "$?"

printf '{"type":"summary"}\n' > "$T/birth.jsonl"; set_list a 203501010000
case "$(fire birth)" in "$WARN"*) ok "no timestamps: birth time used (newer warns)";; *) bad "birth-time newer silent";; esac
printf '{"type":"summary"}\n' > "$T/birth2.jsonl"; set_list a 202001010000
o="$(fire birth2)"; silent "no timestamps: birth time used (older silent)" "$o" "$?"

set_list a 202609010000
o="$(fire gone "$HOOK" "$T/nope.jsonl")"; silent "missing transcript: silent" "$o" "$?"
tp nolist; rm "$T/tree/hooks/hooks.json"
o="$(fire nolist)"; silent "missing hooks.json: silent" "$o" "$?"
set_list a 202609010000; tp nomark; rm -rf "$T/fake/.cache"; : > "$T/fake/.cache"
o="$(fire nomark)"; silent "mark cannot be written: silent" "$o" "$?"
rm -f "$T/fake/.cache"
o="$(printf 'not json' | env HOME="$T/fake" CLAUDE_CODE_SESSION_ID="" bash "$HOOK" 2>&1)"; silent "bad payload: silent" "$o" "$?"

echo "-- deliberate break"
sed 's/if changed <= start:/if changed > start:/' "$HOOK" > "$T/tree/system/hooks/broken.sh"
cmp -s "$HOOK" "$T/tree/system/hooks/broken.sh" && bad "break not applied"
tp brk; o="$(fire brk "$T/tree/system/hooks/broken.sh")"
case "$o" in *"$WARN"*) bad "broken comparison still warns: the test proves nothing";; *) ok "reversed comparison loses the warning";; esac

echo "RESULT: $PASS passed, $FAIL failed."
[ "$FAIL" -eq 0 ]
