#!/bin/bash
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: plan phases were being added on top of earlier phases that had produced no real result and closed no
#      done line, and past build kinds kept repeating the same mistakes, because nothing spoke at the moment a
#      new phase was written.
# GUARDS: a Write/Edit/MultiEdit/Bash call that adds a phase heading to <notes>/plans/*.plan.md. It adds a short
#      reminder (and, when set up, the method document's front page). OFF BY DEFAULT (SPEEDBUMP_KINDS=1 turns it on):
#      the new phase may name its build kinds on a
#      "Kinds: a, b" line ("Kinds: none" for none): it gets those known-mistakes lists (lists/, at most 3, capped),
#      also when the line is added or corrected after the ask; 3 lists and 900
#      words per write and per phase, the rest at the next edit. With no line it is asked once per phase (the whole menu once per plan), and a scheduled-job or
#      cleanup-migration phase is still recognised by its words.
#      It also speaks (never blocks) when a plan write adds a stop for the person that shows no approval.
#      A new phase, LAB / ROUND / TESTS heading, DATA or DONE LINES CLOSED line, HAND-OFF heading, or a session's first
#      write of a plan also echoes the plan's frame (FRAME / DESIRED OUTCOME / DONE)
#      and the STATE block under it (newest words first,
#      then the rest of STATE, then the frame) with the lines that fit the moment or, with none, asks once per plan per day for them. A write
#      that changes or removes existing text in the newest words or the frame gets a note. Text only.
#      Echo shapes: beside the whole method page, or on a new phase, the newest words only (the lists wait beside the
#      page); at a moment, at most 3,000 characters (no frame on a hand-off); an ordinary edit adds nothing. All one
#      call adds stays under 9,500; a page or list that did not go out whole is not recorded as shown, and a list
#      waits for a later phase, result or round-close write.
#      A DONE LINES CLOSED line (once per plan and phase in a session, again if it later names a done line), a line or
#      heading stating a version is adopted, or a HAND-OFF heading (not a plain DATA line), on a plan with a
#      frame and STATE block, also leads with one line asking the window to spawn a reader and then a separate verifier
#      (briefs: lib/plan_speedbump/reader/), act only on verified findings and log them in the ledger. It never blocks;
#      a reading asked for stays owed (one line on every later write of that plan) until a "READER DONE:" line is added.
#      the line counts inside the echo's 3,000 and the call's 9,500.
#      The front page goes, on ANY write or edit of a plan, to each session and each sub-agent (session_id + agent_id)
#      that has not had its current text, whatever headings the plan uses, and again when the text changes. A new LAB / LABORATORY / ROUND heading, or a new
#      "DATA (" / "DONE LINES CLOSED (" line, also brings the page or its one-line check, and nothing else (also when the text sits inside a Python
#      or sed -i edit). Two phase ends
#      in a row that closed no done line ("(Phase N)" or "(Round N)" records) add one short note once, at the write
#      recording the second, never a refusal. The method page is never sent cut: one that does not fit whole beside
#      what this moment needs is held and sent on a later write of the plan.
#      Refuses the write in one counted case: a last DATA line that names no real result unless the new heading says
#      DATA RUN.
# REDIRECT: the refusal states its own way forward: put DATA RUN in the new phase heading, or name an existing
#      result file on the DATA line.
# SIGNPOST: the logic is system/hooks/lib/plan_speedbump/ (speedbump.py, kinds.py, stall_check.py, lists/); the
#      suites are system/hooks/tests/test_plan_speedbump_*.py. A change to a refusal goes to the person.
#      The method document is the person's own: <notes>/config/method-sop.md names it (optional).
# FAIL_POSTURE: open, because the matcher is broad: no notes folder set, or any error, lets the write through;
#      errors are logged to ~/.cache/plan-speedbump/fires.log (override: SPEEDBUMP_LOG). Always exit 0; a
#      refusal is the JSON deny.
# UPDATED: 2026-12-29
# ─────────────────────────────────────────────────────────────────────────────
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "plan_speedbump.sh" "PreToolUse" "Write|Edit|MultiEdit|Bash" 2>/dev/null || true' EXIT
# Cheap prefilter: python starts only if the payload names a .plan.md file, or is not a JSON object (so it gets logged).
DIR="${BASH_SOURCE[0]%/*}"
LOG="${SPEEDBUMP_LOG:-$HOME/.cache/plan-speedbump/fires.log}"
IFS= read -r -d '' input
shopt -s nocasematch
if [[ "$input" != *.plan.md* ]]; then
  [[ "$input" =~ ^[[:space:]]*\{.*\}[[:space:]]*$ ]] && exit 0
fi
[ -d "${LOG%/*}" ] || mkdir -p "${LOG%/*}" 2>/dev/null
printf '%s' "$input" | SPEEDBUMP_LOG="$LOG" python3 "$DIR/lib/plan_speedbump/speedbump.py" 2>/dev/null ||
  printf '%s\t?\terror\tpython did not run\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG" 2>/dev/null  # allow-silence: fail-open by design; nowhere left to report if the log itself cannot be written
exit 0
