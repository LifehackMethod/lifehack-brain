#!/bin/bash
# Lifehack in Google's Antigravity CLI. Made by system/antigravity/make_launcher.py (or run from the plugin).
DESK=""
# Find the plugin: next to this file, else where your last Claude or Antigravity session recorded it.
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$HERE/launch.sh" ]; then
  ROOT="${LIFEHACK_PLUGIN_ROOT:-$(cat "$HOME/.config/lifehack/code-root" 2>/dev/null)}"
  HERE="$ROOT/system/antigravity"
fi
if [ ! -f "$HERE/launch.sh" ]; then
  printf '\nCannot find the Lifehack plugin. Open Claude once (that records where it is), then try again.\n\n'
  exit 1
fi
exec bash "$HERE/launch.sh" "$DESK"
