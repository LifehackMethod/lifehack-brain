#!/bin/bash
# test_skill_stamp_watch.sh — the Skill-tool stamp watch: logs every call, warns on a stamped folder
# that would be refused, and never blocks. Everything runs in a throwaway HOME.
# HOOK_UNDER_TEST=<path> runs the same cases against another copy (used to prove a planted bad copy fails).
#
# Run: bash system/hooks/tests/test_skill_stamp_watch.sh   (exit 0 = all pass)

HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$HOOKS/../.." && pwd)"
G="${HOOK_UNDER_TEST:-$HOOKS/skill_stamp_watch.sh}"
[ -f "$G" ] || { echo "CANNOT RUN: no hook at $G"; exit 1; }

pass=0; fail=0
ok()  { pass=$((pass+1)); }
bad() { fail=$((fail+1)); echo "  FAIL [$1]: $2"; }

S="$(mktemp -d "${TMPDIR:-/tmp}/skill-stamp.XXXXXX")"
S="$(cd "$S" && pwd -P)"
trap 'rm -rf "$S"' EXIT
export HOME="$S/home" LIFEHACK_SKILL_STAMP_LOG="$S/log.jsonl" LIFEHACK_STAMP_LIST="$S/list.txt"
export LIFEHACK_JOURNAL_DISABLE=1 LHB_JOURNAL_DISABLE=1 PYTHONDONTWRITEBYTECODE=1
unset CLAUDE_PLUGIN_ROOT
mkdir -p "$HOME/.claude/skills" "$S/work"

mk() { mkdir -p "$1"; printf -- '---\nname: %s\n---\n# %s\n' "$(basename "$1")" "$(basename "$1")" > "$1/SKILL.md"; }
draft() { python3 "$REPO/system/parts/review_mark.py" drafted "$1" --template-version 1.0.0 --builder-version 1.0.0 --rules-version r1 >/dev/null; }
promote() { # promote <folder> : pass record + stub conform, so the stamp says reviewed
  PYTHONPATH="$REPO/system/parts" python3 - "$1" <<'PY'
import json, sys, review_mark as m
f = sys.argv[1]
json.dump({"review_id": "2027-01-01-demo-r1", "review_hash": m.compute_hash(f), "verdict": "pass",
           "lane": "full", "reviewed_at": "2027-01-01T00:00:00Z"}, open(f + "/.review.json", "w"))
assert m.mark_reviewed(f, conform_cmd=[sys.executable, "-c", "pass"])["ok"]
PY
}
run() { # run <skill> [hook] : sets RC, $S/out, $S/err; the log holds only this call's line
  rm -f "$LIFEHACK_SKILL_STAMP_LOG"
  python3 -c 'import json,sys; print(json.dumps({"hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":sys.argv[1]},"cwd":sys.argv[2],"session_id":"sess-1"}))' "$1" "$S/work" \
    | bash "${2:-$G}" >"$S/out" 2>"$S/err"
  RC=$?
}
never_blocks() { # never_blocks <label>
  if [ "$RC" = 0 ] && ! grep -Eq '"(decision|permissionDecision|continue)"' "$S/out"; then ok; else bad "$1 never blocks" "rc=$RC out=$(cat "$S/out")"; fi
}
logged() { # logged <label> <stamped> <would_refuse> <reason-prefix>
  if python3 - "$LIFEHACK_SKILL_STAMP_LOG" "$2" "$3" "$4" 2>/dev/null <<'PY'
import json, sys
path, stamped, refuse, reason = sys.argv[1:]
lines = [json.loads(l) for l in open(path)]
assert len(lines) == 1
r = lines[0]
assert set(r) == {"time", "skill", "folder", "stamped", "status", "would_refuse", "reason", "session"}
assert r["session"] == "sess-1"
assert (str(r["stamped"]), str(r["would_refuse"])) == (stamped, refuse), r
assert str(r["reason"]).startswith(reason), r
PY
  then ok; else bad "$1 log" "$(cat "$LIFEHACK_SKILL_STAMP_LOG" 2>&1)"; fi
}
quiet()  { if [ ! -s "$S/out" ] && [ ! -s "$S/err" ]; then ok; else bad "$1 no warning" "$(cat "$S/out" "$S/err")"; fi; }
warned() { # warned <label> <reason>
  if python3 -c 'import json,sys; c=json.load(open(sys.argv[1]))["hookSpecificOutput"]["additionalContext"]; assert "watch only" in c and sys.argv[2] in c' "$S/out" "$2" 2>/dev/null && grep -q "$2" "$S/err"
  then ok; else bad "$1 warning" "out=$(cat "$S/out") err=$(cat "$S/err")"; fi
}

# ── allow / quiet cases first ──
mk "$HOME/.claude/skills/plain"
run plain;               never_blocks unstamped; logged unstamped False False examined_unstamped; quiet unstamped
run no-such-skill;       never_blocks missing;   logged missing False False folder_not_found;     quiet missing
mk "$S/work/.claude/skills/proj"
run proj;                never_blocks project;   logged project False False examined_unstamped;   quiet project
run lifehack-brain:save; never_blocks plugin;    logged plugin False False examined_unstamped;    quiet plugin
for payload in '' 'not json' '{"tool_name":"Bash","tool_input":{"command":"ls"}}'; do
  printf '%s' "$payload" | bash "$G" >"$S/out" 2>"$S/err"; RC=$?; never_blocks "payload '$payload'"
done

# ── stamped: drafted ──
mk "$HOME/.claude/skills/fresh"; draft "$HOME/.claude/skills/fresh"
run fresh; never_blocks drafted; logged drafted True True not_reviewed; warned drafted not_reviewed

# ── stamped: reviewed, then edited ──
mk "$HOME/.claude/skills/edited"; draft "$HOME/.claude/skills/edited"; promote "$HOME/.claude/skills/edited"
echo "changed after review" >> "$HOME/.claude/skills/edited/SKILL.md"
before="$(cat "$HOME/.claude/skills/edited/.stamp.json")"
run edited; never_blocks mismatch; logged mismatch True True hash_mismatch; warned mismatch hash_mismatch
[ "$before" = "$(cat "$HOME/.claude/skills/edited/.stamp.json")" ] && ok || bad mismatch "the hook wrote the stamp"

# ── reviewed and unchanged: quiet. Mirror tree with a stub conform that passes ──
mkdir -p "$S/mirror/system/hooks" "$S/mirror/system/tools"
cp "$G" "$S/mirror/system/hooks/hook.sh"
ln -s "$HOOKS/lib" "$S/mirror/system/hooks/lib"
ln -s "$REPO/system/templates" "$S/mirror/system/templates"
mkdir -p "$S/mirror/system/parts"; cp "$REPO/system/parts/review_mark.py" "$S/mirror/system/parts/"
printf 'import sys  # accepts --json\nsys.exit(0)\n' > "$S/mirror/system/tools/conform.py"
mk "$HOME/.claude/skills/good"; draft "$HOME/.claude/skills/good"; promote "$HOME/.claude/skills/good"
run good "$S/mirror/system/hooks/hook.sh"; never_blocks reviewed; logged reviewed True False None; quiet reviewed

# ── on the stamped-folder list but the stamp was deleted: in reach (CONTRACT.md 5.1) ──
rm "$HOME/.claude/skills/fresh/.stamp.json"
run fresh; never_blocks listed; logged listed False True no_stamp; warned listed no_stamp

# ── a log that cannot be written still does not block ──
: > "$S/afile"
printf '%s' '{"tool_name":"Skill","tool_input":{"skill":"plain"}}' | LIFEHACK_SKILL_STAMP_LOG="$S/afile/x.jsonl" bash "$G" >"$S/out" 2>"$S/err"; RC=$?
never_blocks unwritable-log

echo "test_skill_stamp_watch: $pass passed, $fail failed"
[ "$fail" = 0 ]
