#!/bin/bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "emit_harness_brief.sh" "SessionStart" "" 2>/dev/null || true' EXIT
#
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: measured 2026-11-28 — this hook used to print the whole plugin CLAUDE.md (~16.7 KB, the Harness
#      brief). A SessionStart hook's output is capped at 10,000 characters per hook, and over the cap the
#      output is REPLACED by a ~2 KB preview with no warning, so every session saw a fragment of the brief
#      and believed it had all of it. Claude Code does not load a plugin-root CLAUDE.md either. The one
#      path that loads a long document in full is an @import at the top of the user's OWN
#      ~/.claude/CLAUDE.md, pointing at ~/.claude/lifehack/CLAUDE.md, a symlink to this plugin's
#      CLAUDE.md (tested and passed 2026-11-28). The user runs the setup step once
#      (shared/tools/install_brief_import.py) to get that import line. THIS hook now only (1) keeps the
#      symlink aimed at the CURRENTLY installed plugin, because an update can move the install folder and
#      a link to the old folder would silently serve a stale brief or nothing, and (2) prints ONE line.
# GUARDS: nothing. This BLOCKS no tool call and CANNOT — a SessionStart informational emitter
#      (stdout + exit 0). Recorded so no reader mistakes it for enforcement.
#      It NEVER writes ~/.claude/CLAUDE.md (that file is the user's; only the setup step touches it,
#      and only with consent). Its one write is the symlink ~/.claude/lifehack/CLAUDE.md, and only for a
#      user who already ran setup (the link exists, or the import line is already in their file).
# REDIRECT: if the brief does not load in a session: run `python3 "${CLAUDE_PLUGIN_ROOT}/shared/tools/install_brief_import.py"`
#      then restart Claude. If the line printed here says the import is present but the brief is still
#      missing, check that ~/.claude/lifehack/CLAUDE.md resolves to ${CLAUDE_PLUGIN_ROOT}/CLAUDE.md.
# SIGNPOST: the brief itself is CLAUDE.md at this plugin's root — ⛔ never paste its content here,
#      one source and never a copy; ⛔ never print it from a hook again (the 10,000-character cap).
#      The size guard is system/hooks/tests/test_brief_size_guard.sh. Rules for hooks: canon/hook-sop.md +
#      canon/hook-contract.md. To change WHETHER or HOW the brief is delivered, get the maintainer's sign-off.
# FAIL_POSTURE: open, deliberately. Every failure path exits 0 silently — no plugin root, no HOME, unwritable
#      link folder. A session that cannot be briefed must still run. ⛔ Do NOT "harden" this to fail closed.
# UPDATED: 2026-11-28
# ─────────────────────────────────────────────────────────────────────────────

set +e
cat >/dev/null 2>&1   # drain stdin per the hook contract

# ${CLAUDE_PLUGIN_ROOT} always resolves to the CURRENTLY installed version; a written-down path is what
# killed this hook's predecessor, so nothing is hard-coded and HOME is read, never assumed.
ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -n "$ROOT" ] || exit 0
[ -r "$ROOT/CLAUDE.md" ] || exit 0
PHYS="$(cd "$ROOT" 2>/dev/null && pwd -P)" || exit 0
H="${HOME:-}"
[ -n "$H" ] || exit 0

IMPORT='@~/.claude/lifehack/CLAUDE.md'
PERSONAL="$H/.claude/CLAUDE.md"
LINK="$H/.claude/lifehack/CLAUDE.md"

# Is the import line the first line of the user's file? (BOM and CRLF tolerated; same test as the setup step.)
has_import=0
if [ -r "$PERSONAL" ]; then
  IFS= read -r first < "$PERSONAL" 2>/dev/null
  first="${first#$'\xef\xbb\xbf'}"; first="${first%$'\r'}"
  [ "$first" = "$IMPORT" ] && has_import=1
fi

# Keep the link right — but only for someone who has done setup, so a user who never ran it gets no
# stray folder. A REAL file at the link path is the user's own work: leave it alone.
if [ "$has_import" = 1 ] || [ -L "$LINK" ]; then
  if [ -L "$LINK" ] || [ ! -e "$LINK" ]; then
    if [ "$(readlink "$LINK" 2>/dev/null)" != "$PHYS/CLAUDE.md" ] || [ ! -e "$LINK" ]; then
      mkdir -p "$H/.claude/lifehack" 2>/dev/null && ln -sfn "$PHYS/CLAUDE.md" "$LINK" 2>/dev/null
    fi
  fi
fi

# ONE line, never the brief itself.
if [ "$has_import" = 1 ]; then
  printf 'Lifehack Harness brief: loaded through the first line of ~/.claude/CLAUDE.md (%s). If it seems missing, run: python3 "%s/shared/tools/install_brief_import.py"\n' "$IMPORT" "$PHYS"
else
  printf 'Lifehack Harness brief is NOT loaded yet. Run this once, then restart Claude: python3 "%s/shared/tools/install_brief_import.py"\n' "$PHYS"
fi
exit 0
