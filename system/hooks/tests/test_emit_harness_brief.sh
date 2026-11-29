#!/bin/bash
# Suite for system/hooks/emit_harness_brief.sh — the SessionStart hook that keeps the Harness brief's
# import link right and prints ONE line. (It no longer prints the brief: the 10,000-character hook cap
# turned the 16.7 KB brief into a 2 KB preview. The brief loads through the user's ~/.claude/CLAUDE.md.)
# ALLOW cases first (hook-sop.md): the ordinary, correct path before the refusals.
#
# ⛔ Every case asserts on OUTPUT or on the FILES, never on exit code alone: this hook exits 0 on every
# path by design, so an exit-code test would pass on a hook that does nothing (the failure that killed
# its predecessor). Temp HOME and temp plugin root only — never the real ~/.claude.

set -uo pipefail
HOOK="$(cd "$(dirname "$0")/.." && pwd)/emit_harness_brief.sh"
PASS=0; FAIL=0
ok(){ printf '  PASS  %s\n' "$1"; PASS=$((PASS+1)); }
no(){ printf '  FAIL  %s\n' "$1"; printf '        %s\n' "$2"; FAIL=$((FAIL+1)); }

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
ROOT="$TMP/plugin"; mkdir -p "$ROOT"
ROOT="$(cd "$ROOT" && pwd -P)"
printf '# The Harness Brief\nSECRET-BRIEF-BODY\n' > "$ROOT/CLAUDE.md"
IMPORT='@~/.claude/lifehack/CLAUDE.md'

newhome(){ H="$TMP/home.$RANDOM$RANDOM"; mkdir -p "$H/.claude"; echo "$H"; }
run(){ ( cd "$TMP" && HOME="$1" CLAUDE_PLUGIN_ROOT="${2-}" bash "$HOOK" </dev/null 2>/dev/null ); }

echo "ONE-LINE cases —"
H="$(newhome)"; printf '%s\n\n# mine\n' "$IMPORT" > "$H/.claude/CLAUDE.md"
mkdir -p "$H/.claude/lifehack"; ln -s "$ROOT/CLAUDE.md" "$H/.claude/lifehack/CLAUDE.md"
out="$(run "$H" "$ROOT")"
{ [ "$(printf '%s\n' "$out" | wc -l | tr -d ' ')" = 1 ] && case "$out" in *"loaded through"*) true;; *) false;; esac; } \
  && ok "set-up user: exactly one line saying the brief loads through the import" \
  || no "set-up user: exactly one line" "got: ${out:-<empty>}"
case "$out" in *SECRET-BRIEF-BODY*|*"The Harness Brief"*) no "never prints the brief itself" "brief text leaked: $out" ;;
  *) ok "never prints the brief itself" ;; esac

echo "RE-LINK cases —"
H="$(newhome)"; printf '%s\n' "$IMPORT" > "$H/.claude/CLAUDE.md"
mkdir -p "$H/.claude/lifehack" "$TMP/oldplugin"; printf 'old\n' > "$TMP/oldplugin/CLAUDE.md"
ln -s "$TMP/oldplugin/CLAUDE.md" "$H/.claude/lifehack/CLAUDE.md"
run "$H" "$ROOT" >/dev/null
[ "$(readlink "$H/.claude/lifehack/CLAUDE.md")" = "$ROOT/CLAUDE.md" ] \
  && ok "a stale link (old plugin folder) is re-pointed at the current plugin" \
  || no "a stale link is re-pointed" "link -> $(readlink "$H/.claude/lifehack/CLAUDE.md")"

rm -rf "$TMP/oldplugin"   # the old install folder is gone: a dangling link
H="$(newhome)"; printf '%s\n' "$IMPORT" > "$H/.claude/CLAUDE.md"
mkdir -p "$H/.claude/lifehack"; ln -s "$TMP/oldplugin/CLAUDE.md" "$H/.claude/lifehack/CLAUDE.md"
run "$H" "$ROOT" >/dev/null
[ "$(readlink "$H/.claude/lifehack/CLAUDE.md")" = "$ROOT/CLAUDE.md" ] \
  && ok "a dangling link is re-pointed" || no "a dangling link is re-pointed" "link -> $(readlink "$H/.claude/lifehack/CLAUDE.md")"

H="$(newhome)"; printf '%s\n' "$IMPORT" > "$H/.claude/CLAUDE.md"
run "$H" "$ROOT" >/dev/null
[ "$(readlink "$H/.claude/lifehack/CLAUDE.md" 2>/dev/null)" = "$ROOT/CLAUDE.md" ] \
  && ok "import present but link missing: the link is created" || no "link created when missing" "no link"

H="$(newhome)"; printf '%s\n' "$IMPORT" > "$H/.claude/CLAUDE.md"
mkdir -p "$H/.claude/lifehack"; printf 'my own file\n' > "$H/.claude/lifehack/CLAUDE.md"
run "$H" "$ROOT" >/dev/null
{ [ ! -L "$H/.claude/lifehack/CLAUDE.md" ] && [ "$(cat "$H/.claude/lifehack/CLAUDE.md")" = "my own file" ]; } \
  && ok "a REAL file at the link path is left alone" || no "a real file is left alone" "was overwritten"

echo "MISSING-IMPORT cases —"
H="$(newhome)"; printf '# my notes only\n' > "$H/.claude/CLAUDE.md"; before="$(cksum < "$H/.claude/CLAUDE.md")"
out="$(run "$H" "$ROOT")"
{ case "$out" in *"NOT loaded"*"install_brief_import.py"*) true;; *) false;; esac; [ "$(printf '%s\n' "$out" | wc -l | tr -d ' ')" = 1 ]; } \
  && ok "never ran setup: one line naming the setup step" || no "hint when import missing" "got: ${out:-<empty>}"
{ [ ! -e "$H/.claude/lifehack" ] && [ "$(cksum < "$H/.claude/CLAUDE.md")" = "$before" ]; } \
  && ok "never ran setup: no folder created, the user's CLAUDE.md untouched" || no "nothing written without setup" "changed something"

H="$(newhome)"; rm -rf "$H/.claude"
out="$(run "$H" "$ROOT")"
{ case "$out" in *"NOT loaded"*) true;; *) false;; esac; [ ! -e "$H/.claude/CLAUDE.md" ]; } \
  && ok "no ~/.claude at all: hint printed, hook never creates the user's CLAUDE.md" || no "no personal file" "got: $out"

echo "FAIL-OPEN cases — every one must be silent AND exit 0"
H="$(newhome)"
out="$(run "$H" "")"; rc=$?
{ [ -z "$out" ] && [ "$rc" = 0 ]; } && ok "CLAUDE_PLUGIN_ROOT unset: silent, exit 0" || no "root unset" "out='$out' rc=$rc"
out="$(run "$H" "$TMP/does-not-exist")"; rc=$?
{ [ -z "$out" ] && [ "$rc" = 0 ]; } && ok "plugin root missing: silent, exit 0" || no "root missing" "out='$out' rc=$rc"
mkdir -p "$TMP/nobrief"
out="$(run "$H" "$TMP/nobrief")"; rc=$?
{ [ -z "$out" ] && [ "$rc" = 0 ]; } && ok "brief file absent: silent, exit 0" || no "brief absent" "out='$out' rc=$rc"
out="$( cd "$TMP" && env -u HOME CLAUDE_PLUGIN_ROOT="$ROOT" bash "$HOOK" </dev/null 2>/dev/null )"; rc=$?
{ [ -z "$out" ] && [ "$rc" = 0 ]; } && ok "HOME unset: silent, exit 0" || no "HOME unset" "out='$out' rc=$rc"

echo
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
