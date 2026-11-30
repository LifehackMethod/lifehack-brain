#!/bin/bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "guard_git_push_warn_report.sh" "Stop" "" 2>/dev/null || true' EXIT
. "$_lhb_dir/lib/watch_gate.sh" 2>/dev/null && watch_gate guard_git_push_warn_report.sh --shadow-only  # Round D B.5: watch-only mode (no-op unless mode=watch / LIFEHACK_WATCH=1)
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: standing ruling 2 (2026-11-02): the push leak scan is WARNING-ONLY until the launcher-lanes step, and each finding is
#      "reported to the person that turn". guard_git_push_signpost.sh logs a flagged push and tells Claude at the push step, but a
#      PreToolUse hook cannot hold a turn open, so the hold lives here: the one Stop step of the push family. It moved here from
#      end_of_turn_checks.sh on 2026-11-29 (decision-trees step 8), unchanged in behaviour.
# GUARDS: Stop. Silent (exit 0, no output, no python) when this session has no marker <turn-writes>/<session>.pushwarn (the marker
#      guard_git_push_signpost.sh leaves through lib/push_warn.py log). With a marker: lib/push_warn.py eot prints the block reason
#      while any finding id is absent from the final assistant message; this hook wraps it as {"decision":"block","reason":...}
#      on stdout, exit 0. Reported ids leave the marker; an empty marker is removed. It repeats also when stop_hook_active is true.
#      Anti-stuck: after 3 blocks in a turn with nothing reported it lets that turn end, logs "UNREPORTED after 3 asks" to
#      <notes>/state/push-warnings.log and keeps the marker, so each later turn nudges once more until reported. Never silently dropped.
#      No model call, no network.
# REDIRECT: in your FINAL message write one line per finding, each starting "PUSH WARNING <id>: ..." with the id exactly as listed.
# SIGNPOST: the rule lives in lib/push_warn.py (eot) and the mode switch fc_private_push_mode in system/hooks/roundB.conf; the
#      writer half is system/hooks/guard_git_push_signpost.sh. Change them there, not here.
# FAIL_POSTURE: degrade-safe -- any error exits 0 with a stderr line; never wedges a turn.
# UPDATED: 2026-11-29
# ─────────────────────────────────────────────────────────────────────────────
IFS= read -r -d '' P || true
re_sid='"session_id"[[:space:]]*:[[:space:]]*"([A-Za-z0-9_-]+)"'
[[ $P =~ $re_sid ]] || exit 0; SID="${BASH_REMATCH[1]}"
DIR="${LHB_TURN_WRITES_DIR:-$HOME/.claude/run/turn-writes}"
[ -s "$DIR/$SID.pushwarn" ] || exit 0     # no marker: nothing owed, one file test
MSG="$(printf '%s' "$P" | LHB_TURN_WRITES_DIR="$DIR" python3 "$_lhb_dir/lib/push_warn.py" eot)"
[ -n "$MSG" ] || exit 0
printf '%s\n' "$MSG" | python3 -c 'import json,sys; print(json.dumps({"decision":"block","reason":sys.stdin.read()}))'
exit 0
