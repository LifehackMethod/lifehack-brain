#!/bin/bash
# test_session_context_loader.sh — proof that the thing which puts memory in front of a session
# actually does, and says so honestly when it cannot.
#
# WHY THIS SUITE EXISTS. This hook's own header describes the bug it was built against: the version
# it came from suppressed stderr, ended on an unconditional `exit 0`, and so on a machine where the
# data was not where it expected it reported success and delivered nothing — silently, every session,
# for as long as nobody noticed. That failure mode is invisible by construction: a system that cannot
# see its own memory looks exactly like a system that has none yet. Nothing here was checking that
# the fix held, and on 2026-08-11 a SECOND instance of the same class was found in this same file —
# the root canon was never loaded while four shipped documents said it was. Both are locked below.
#
# Run: bash system/hooks/tests/test_session_context_loader.sh   (exit 0 = all pass)

HOOKS="$(cd "$(dirname "$0")/.." && pwd)"
LOADER="$HOOKS/session_context_loader.sh"
REPO="${HOOKS%/system/hooks}"
[ -f "$LOADER" ] || { echo "CANNOT RUN: no loader at $LOADER"; exit 1; }

SANDBOX="$(mktemp -d "${TMPDIR:-/tmp}/loader.XXXXXX")"
trap 'rm -rf "$SANDBOX"' EXIT
NOTES="$SANDBOX/notes"
mkdir -p "$NOTES/desks/lamps/canon" "$NOTES/desks/money/canon"

# A MINIMAL COPY of the loader + brain_root.py, sitting in its own tree with nothing configured —
# not the real repo. A real subprocess reaches routes no env-var scrub can close: the real repo
# carries its OWN `.brain-root` pointer file (route 2, 2026-08-17) and, on a linked worktree, the
# main worktree's (route 2b, 2026-08-21) — plus a machine-global persisted config under
# $HOME/.config/lifehack/brain-root, which is this operator's REAL, currently-set config on this
# machine. Running $LOADER in place against the real repo would resolve through one of those and
# never reach NOT-SET at all. Mirrors shared/test_registry.py's
# test_resolve_refuses_rather_than_guessing_when_no_notes_folder_is_set and shared/test_paths.py's
# setUp — same approach, not a third one.
CLONE="$SANDBOX/clone"
mkdir -p "$CLONE/shared" "$CLONE/system/hooks"
cp "$REPO/shared/brain_root.py" "$CLONE/shared/brain_root.py"
cp "$LOADER" "$CLONE/system/hooks/session_context_loader.sh"
CLONE_LOADER="$CLONE/system/hooks/session_context_loader.sh"
if [ -e "$CLONE/.brain-root" ]; then
  bad "clone setup" "the copy must start with nothing configured, or it tests nothing"
fi

pass=0; fail=0
ok()   { pass=$((pass+1)); }
bad()  { fail=$((fail+1)); echo "  FAIL [$1]: $2"; }

# Runs the loader against the sandbox and captures BOTH streams plus the exit code.
runit() {
  OUT="$(env HOME="$SANDBOX" LIFEHACK_ROOT="${1:-$NOTES}" LIFEHACK_DESK="${LOADER_DESK:-}" bash "$LOADER" 2>&1)"
  RC=$?
}
says()    { printf '%s' "$OUT" | grep -q "$1"; }
saysnot() { ! printf '%s' "$OUT" | grep -q "$1"; }

echo "── 2026-11-28 (Enver's ruling): root canon and TELOS are NO LONGER injected ──"
# Three top layers only (plugin, personal, desk persona). The notes root canon file and state/telos.md
# stay on disk, opened on demand; this hook must not paste them.
printf '# Canon\n\nMy name is spelled with one L.\n' > "$NOTES/canon.md"
mkdir -p "$NOTES/state"; printf 'TELOS: ship the harness this year.\n' > "$NOTES/state/telos.md"
runit
saysnot "one L" && ok || bad "root canon not injected" "root canon is still being pasted"
saysnot "ship the harness" && ok || bad "TELOS not injected" "TELOS is still being pasted"
says "Your notes: " && ok || bad "brain root still announced" "the 'Your notes:' line is gone"
[ "$RC" = 0 ] && ok || bad "no-desk run: exit code" "expected 0, got $RC"
# day-one case: no desks folder at all must still come up cleanly
mv "$NOTES/desks" "$SANDBOX/desks-parked"
runit
says "Your notes: " && ok || bad "no desks yet" "the day-one case dropped the header"
[ "$RC" = 0 ] && ok || bad "no desks yet: exit code" "expected 0, got $RC"
mv "$SANDBOX/desks-parked" "$NOTES/desks"

echo "── the desk, DESK-SCOPED (P-71): ONLY persona.md is injected ─────────────"
# P-71 (2026-11-02): a desk window loads only that desk's knowledge. 2026-11-28: and of that desk, only
# persona.md. The no-desk case is covered by test_session_context_loader_desk_scope.sh.
printf 'Prefer warm bulbs, 2700K.\n' > "$NOTES/desks/lamps/canon/current.md"
printf 'The tax year ends in April.\n' > "$NOTES/desks/money/canon/current.md"
printf 'You are Lumen, the lamps desk. Warm and brief.\n' > "$NOTES/desks/lamps/persona.md"
LOADER_DESK=lamps runit
says "You are Lumen" && ok || bad "persona injected" "lamps persona missing from output"
says "^--- desk persona: lamps ---" && ok || bad "persona header" "header not printed"
saysnot "2700K" && ok || bad "full desk canon not injected" "the desk's canon leaked into the output"
saysnot "ends in April" && ok || bad "P-71: other desks must not load" "money canon leaked into a lamps session"
saysnot "one L" && ok || bad "root canon not injected (desk)" "root canon leaked into a desk session"
# no persona.md yet: ONE line pointing at the canon folder, no paste
LOADER_DESK=money runit
says "Desk money: no persona.md yet; its canon is in $NOTES/desks/money/canon/ (open it when needed)\." && ok || bad "missing persona line" "the one-line pointer was not printed"
saysnot "ends in April" && ok || bad "missing persona: no paste" "money canon pasted despite no persona"
[ "$(printf '%s\n' "$OUT" | grep -c '^Desk money: no persona')" = 1 ] && ok || bad "missing persona: exactly one line" "line count is not 1"
unset LOADER_DESK

echo "── the ceiling announces itself rather than dropping the tail quietly ─────"
python3 -c "print('x'*400)" > "$NOTES/desks/lamps/persona.md"
python3 -c "print('y'*400)" > "$NOTES/desks/money/persona.md"
OUT="$(env HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" LIFEHACK_DESK=lamps SESSION_CONTEXT_CHAR_CEIL=300 bash "$LOADER" 2>&1)"
says "STOPPED HERE" && ok || bad "ceiling" "truncated without saying so — the worst outcome"
says "NOT loaded" && ok || bad "ceiling" "did not name what was left out"
! says "yyyy" && ok || bad "ceiling: P-71" "another desk's persona loaded under the ceiling"
printf 'You are Lumen, the lamps desk. Warm and brief.\n' > "$NOTES/desks/lamps/persona.md"
rm -f "$NOTES/desks/money/persona.md"

echo "── it never reports success while delivering nothing ─────────────────────"
# A remembered folder that is not there. This is a cloud drive that did not mount, and it must NOT
# read as an empty system — telling this person to "set it once" invites them to point at an empty
# folder and lose the link to everything they have written.
OUT="$(env HOME="$SANDBOX" LIFEHACK_ROOT="$SANDBOX/vanished" bash "$CLONE_LOADER" 2>&1)"; RC=$?
says "NOT WHERE THIS SYSTEM REMEMBERS THEM\|No data root set yet" && ok || bad "missing root" "said neither of the two honest things"
saysnot "Your notes: " && ok || bad "missing root" "claimed to load notes from a folder that is not there"
# ⚠ exit 0, DELIBERATELY, even though this IS a real failure. Confirmed against the official
# SessionStart hook contract: this event cannot block regardless of exit code, and on a non-zero
# exit Claude Code discards this hook's stdout instead of injecting it into the model's context —
# only stderr renders, as a UI-only notice the model never sees. `exit 1` here would not fail any
# more safely; it would just make the "NOT WHERE THIS SYSTEM REMEMBERS THEM" line above invisible
# to the one reader it's for. See session_context_loader.sh's own FAIL_POSTURE header for the full
# reasoning and citation.
[ "$RC" = 0 ] && ok || bad "missing root: exit code" "expected 0 (SessionStart can't block, and non-zero hides stdout from the model) — got $RC"

# A genuinely fresh install: no root at all. A legitimate state, so exit 0 — but it must SAY it.
OUT="$(env HOME="$SANDBOX" bash -c "unset LIFEHACK_ROOT; HOME='$SANDBOX' bash '$CLONE_LOADER'" 2>&1)"; RC=$?
says "No data root set yet" && ok || bad "fresh install" "did not name the state"
[ "$RC" = 0 ] && ok || bad "fresh install: exit code" "a fresh install is not a failure (got $RC)"

# A real internal failure — the hook cannot find its own repository. Historically this suite
# required a NON-zero exit here, on the theory that a genuine failure must say so through the exit
# code. That theory doesn't hold for THIS hook: SessionStart is structurally non-blocking (no
# exit-2-blocks path the way PreToolUse has), and a non-zero exit makes Claude Code drop this
# hook's stdout entirely rather than inject it — so `exit 1` would have hidden the "CANNOT START"
# line below from the model, reproducing the ORIGINAL bug (report nothing, deliver nothing) one
# exit code later. `exit 0` + a loud stdout line is what actually reaches the model, so that is
# now the required shape: exit 0, AND the message.
cp "$LOADER" "$SANDBOX/orphan.sh"
OUT="$(env HOME="$SANDBOX" LIFEHACK_ROOT="$NOTES" bash "$SANDBOX/orphan.sh" 2>&1)"; RC=$?
[ "$RC" = 0 ] && ok || bad "orphaned hook: exit code" "expected 0 (SessionStart can't block, and non-zero would hide the message below from the model) — got $RC"
says "CANNOT START" && ok || bad "orphaned hook" "failed without saying why"

echo ""
echo "── a file that EXISTS and is non-empty but cannot be READ is not the same as nothing to say ──"
# The gap this locks in: `-s` (non-empty) passing but the subsequent `cat` failing (permissions)
# used to be indistinguishable from "nothing to load" — the file just silently disappeared from
# the output, no different from a folder that was never ingested. Root canon first, then a subject
# canon file, with a HEALTHY sibling subject alongside it to prove one unreadable file cannot also
# take down everything that DID read fine.
# issue #79: chmod does not restrict access on Windows/NTFS the way it does on POSIX, so a
# chmod-000 assertion is VACUOUS there — it would pass whether or not the hook actually handles an
# unreadable file. Skip with a STATED reason rather than let a vacuous pass and a real pass share
# the same "ok" spelling. Same OS rule INSTALL.md and install-schedulers.sh already use: Darwin is
# a Mac, Linux is Linux, anything else (including MSYS/MINGW/CYGWIN Git-Bash) is Windows.
_UNAME="$(uname -s 2>/dev/null || true)"
case "$_UNAME" in
  Darwin|Linux) _IS_POSIX_CHMOD=1 ;;
  *)            _IS_POSIX_CHMOD=0 ;;
esac
if [ "$(id -u)" = "0" ]; then
  echo "  (skipped: running as root — chmod 000 does not block root's own reads)"
elif [ "$_IS_POSIX_CHMOD" = 0 ]; then
  echo "  (skipped: uname reports '$_UNAME' — chmod does not restrict access on Windows/NTFS, so this assertion would be vacuous there; issue #79)"
else
  # the desk persona is now the only file this hook reads from the notes; unreadable = loud, never silent
  printf 'should not leak either\n' > "$NOTES/desks/lamps/persona.md"
  chmod 000 "$NOTES/desks/lamps/persona.md"
  LOADER_DESK=lamps runit
  says "COULD NOT READ" && says "persona.md" && says "lamps" && ok || bad "unreadable persona" "no visible failure message naming lamps"
  says "Your notes: " && ok || bad "unreadable persona" "the rest of the context stopped loading too"
  saysnot "should not leak either" && ok || bad "unreadable persona" "leaked content despite chmod 000"
  unset LOADER_DESK
  [ "$RC" = 0 ] && ok || bad "unreadable persona: exit code" "expected 0, got $RC"
  chmod 644 "$NOTES/desks/lamps/persona.md"
  printf 'You are Lumen, the lamps desk. Warm and brief.\n' > "$NOTES/desks/lamps/persona.md"
fi

echo ""
echo "── health_line.py itself unavailable is a different failure than 'nothing to report' ──────"
# Locks in the note-vs-silence distinction _findings_banner() draws: a working health_line.py that
# finds nothing prints nothing (never tested here — that's the default/healthy case exercised by
# every other block above), but a health_line.py that could not even START must say so, not just
# go quiet the same way. Moved aside, not deleted, and restored immediately after capture so a
# failure mid-assertion still leaves the real file in place.
HEALTH_LINE="$REPO/system/tools/health_line.py"
mv "$HEALTH_LINE" "$HEALTH_LINE.bak"
runit
mv "$HEALTH_LINE.bak" "$HEALTH_LINE"
says "health_line.py did not run this session" && ok || bad "health_line unavailable" "no visible note when the tool itself could not start"
[ "$RC" = 0 ] && ok || bad "health_line unavailable: exit code" "expected 0, got $RC"

echo ""
echo "── 2.1: the job-health line is THE FIRST LINE, and health_line.py is fail-soft ─────────────"
# Fixture: a temp HOME whose job state has one never-ran job; loader run with that HOME.
JH="$SANDBOX/jh"; mkdir -p "$JH/.config/lifehack/state/jobs"
OUT="$(env HOME="$JH" LIFEHACK_ROOT="$NOTES" bash "$LOADER" 2>&1)"; RC=$?
FIRST="$(printf '%s\n' "$OUT" | head -1)"
case "$FIRST" in "never ran: "*|"jobs: "*|"jobs cannot find"*|*" overdue: "*|"stood down: "*) ok ;; *) bad "first line is the job-health line" "got: $FIRST" ;; esac
[ "$RC" = 0 ] && ok || bad "job-health first line: exit code" "expected 0, got $RC"
HLPY="$REPO/system/tools/health_line.py"
# unreadable state dir + manifest: one fail-soft line, exit 0
R="$(python3 "$HLPY" /nonexistent "$SANDBOX/no-such-manifest.md" 2>&1)"; HRC=$?
[ "$HRC" = 0 ] && ok || bad "health_line fail-soft: exit code" "expected 0, got $HRC"
case "$R" in "job health: could not read ("*")") ok ;; *) bad "health_line fail-soft: message" "got: $R" ;; esac
[ "$(printf '%s\n' "$R" | wc -l | tr -d ' ')" = 1 ] && ok || bad "health_line: exactly one line" "got: $R"
# worst-state-wins: launch.err beats never-ran
printf '```jobs\nj1 | yes | 100 | x\nj2 | yes | 100 | x\n```\n' > "$SANDBOX/man.md"
mkdir -p "$SANDBOX/st/j1"; echo boom > "$SANDBOX/st/j1/launch.err"
R="$(python3 "$HLPY" "$SANDBOX/st" "$SANDBOX/man.md")"
[ "$R" = "jobs cannot find the code — open any desk once to repair" ] && ok || bad "launch.err wins" "got: $R"
rm -f "$SANDBOX/st/j1/launch.err"
R="$(python3 "$HLPY" "$SANDBOX/st" "$SANDBOX/man.md")"
[ "$R" = "never ran: j1, j2" ] && ok || bad "never ran is never OK" "got: $R"

echo ""
echo "── 3.3: the code-root pointer is only written by a root that carries job-run.sh ──"
# Each case gets its own throwaway HOME under the sandbox — never the real one. CLAUDE_PLUGIN_ROOT
# points at a temp dir that holds only system/tools/job-run.sh, while the REAL loader file runs.
CR_FAKE="$SANDBOX/cr-with"; mkdir -p "$CR_FAKE/system/tools"; : > "$CR_FAKE/system/tools/job-run.sh"
CR_BARE="$SANDBOX/cr-without"; mkdir -p "$CR_BARE/system/tools"
cr_run() { # $1=HOME $2=CLAUDE_PLUGIN_ROOT ("" = unset)
  if [ -n "$2" ]; then
    OUT="$(env HOME="$1" LIFEHACK_ROOT="$NOTES" CLAUDE_PLUGIN_ROOT="$2" bash "$LOADER" 2>&1)"; RC=$?
  else
    OUT="$(env -u CLAUDE_PLUGIN_ROOT HOME="$1" LIFEHACK_ROOT="$NOTES" bash "$LOADER" 2>&1)"; RC=$?
  fi
}
# 1. ALLOW: a root with job-run.sh is written
H1="$SANDBOX/cr-h1"; mkdir -p "$H1"
cr_run "$H1" "$CR_FAKE"
[ "$(cat "$H1/.config/lifehack/code-root" 2>/dev/null)" = "$CR_FAKE" ] && ok || bad "code-root: root with job-run.sh" "pointer not written with the root"
[ "$RC" = 0 ] && ok || bad "code-root: write: exit code" "expected 0, got $RC"
# 2. the release-path guard: a root WITHOUT job-run.sh leaves an existing pointer alone
H2="$SANDBOX/cr-h2"; mkdir -p "$H2/.config/lifehack"; printf '%s\n' "$CR_FAKE" > "$H2/.config/lifehack/code-root"
cr_run "$H2" "$CR_BARE"
[ "$(cat "$H2/.config/lifehack/code-root" 2>/dev/null)" = "$CR_FAKE" ] && ok || bad "code-root: root without job-run.sh" "pointer was overwritten by a root that cannot run jobs"
[ "$RC" = 0 ] && ok || bad "code-root: guard: exit code" "expected 0, got $RC"
# 3. no CLAUDE_PLUGIN_ROOT: nothing created
H3="$SANDBOX/cr-h3"; mkdir -p "$H3"
cr_run "$H3" ""
[ ! -e "$H3/.config/lifehack/code-root" ] && ok || bad "code-root: no plugin root" "a pointer was created anyway"
[ "$RC" = 0 ] && ok || bad "code-root: unset: exit code" "expected 0, got $RC"
# 4. unwritable config dir: exit 0, normal context, no .tmp left (POSIX chmod only; root bypasses it)
if [ "$(id -u)" = "0" ] || [ "$_IS_POSIX_CHMOD" = 0 ]; then
  echo "  (skipped: chmod does not block writes here — assertion would be vacuous)"
else
  H4="$SANDBOX/cr-h4"; mkdir -p "$H4/.config/lifehack"; chmod 555 "$H4/.config/lifehack"
  cr_run "$H4" "$CR_FAKE"
  chmod 755 "$H4/.config/lifehack"
  [ "$RC" = 0 ] && ok || bad "code-root: unwritable dir: exit code" "expected 0, got $RC"
  says "Your notes: " && ok || bad "code-root: unwritable dir" "the normal context was not printed"
  [ -z "$(ls "$H4/.config/lifehack" | grep 'tmp')" ] && ok || bad "code-root: unwritable dir" "a .tmp file was left behind"
  [ ! -e "$H4/.config/lifehack/code-root" ] && ok || bad "code-root: unwritable dir" "pointer exists despite unwritable dir"
fi
# 5. already equal: no rewrite (mtime unchanged)
H5="$SANDBOX/cr-h5"; mkdir -p "$H5/.config/lifehack"; printf '%s\n' "$CR_FAKE" > "$H5/.config/lifehack/code-root"
touch -t 200001010000 "$H5/.config/lifehack/code-root"
M0="$(stat -f %m "$H5/.config/lifehack/code-root" 2>/dev/null || stat -c %Y "$H5/.config/lifehack/code-root")"
cr_run "$H5" "$CR_FAKE"
M1="$(stat -f %m "$H5/.config/lifehack/code-root" 2>/dev/null || stat -c %Y "$H5/.config/lifehack/code-root")"
[ "$M0" = "$M1" ] && ok || bad "code-root: pointer already equal" "file was rewritten (mtime $M0 -> $M1)"

echo ""
echo "RESULT: $pass passed, $fail failed."
[ "$fail" = 0 ] && echo "SESSION CONTEXT GREEN" || exit 1
