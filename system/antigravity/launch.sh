#!/bin/bash
# launch.sh [desk] : install, health-check, then open Antigravity in your notes folder (or one desk in it).
#
# Permission prompts: Antigravity asks before acting, as it ships. To run without prompts (the plugin's guards
# still apply), start with LIFEHACK_AGY_SKIP_PERMISSIONS=1.
HERE="$(cd "$(dirname "$0")" && pwd)"
PLUGIN="$(cd "$HERE/../.." && pwd)"
DESK="${1:-}"
export PATH="$HOME/.local/bin:$PATH"

stop() { printf '\n%s\n\n' "$1"; exit 1; }

case "$DESK" in *[!A-Za-z0-9_-]*) stop "Not a desk name: $DESK" ;; esac
command -v agy >/dev/null 2>&1 || stop "Antigravity CLI (agy) is not installed. See docs/ANTIGRAVITY.md in the plugin, then open this again."
NOTES="$(python3 "$PLUGIN/shared/brain_root.py" --quiet 2>/dev/null)" || NOTES=""
[ -n "$NOTES" ] || stop "Your notes folder is not set. Set it once: python3 \"$PLUGIN/shared/brain_root.py\" --set \"<your folder>\""
WORK="$NOTES"
unset LIFEHACK_DESK
if [ -n "$DESK" ]; then
  WORK="$NOTES/desks/$DESK"
  [ -d "$WORK" ] || stop "No desk folder at $WORK"
  export LIFEHACK_DESK="$DESK"
fi
cd "$WORK" || stop "Cannot open $WORK"
printf '\033]0;Antigravity%s\007' "${DESK:+ · $DESK}"

python3 "$HERE/install.py"
report="$(python3 "$HERE/healthcheck.py" --write-status 2>&1)"
if printf '%s\n' "$report" | grep -q '^HEALTH fail=0$'; then
  printf '\033[32m✓ Lifehack health check passed\033[0m\n'
else
  printf '\n\033[41;97m  LIFEHACK HEALTH CHECK FAILED  \033[0m\n'
  printf '%s\n' "$report" | grep -v '^\[PASS\]'
fi

# --no-server: each window loads hooks and skills fresh and keeps its own desk.
if [ "${LIFEHACK_AGY_SKIP_PERMISSIONS:-0}" = 1 ]; then
  agy --no-server --dangerously-skip-permissions
else
  agy --no-server
fi
printf '\033]0;DEAD WINDOW — CLOSE ME\007'
printf '\n\033[41;97m  DEAD WINDOW — ANTIGRAVITY HAS EXITED. CLOSE THIS WINDOW.  \033[0m\n\n'
