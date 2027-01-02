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
#      THE FRAME CHECK (2027-01-01; an overnight reader passed a narrowed job because one success criterion was met
#      to the letter): a new phase or round heading in a plan that has a frame also asks, once, for ONE fresh
#      frame-check reader. CODE writes its brief (lib/plan_speedbump/frame_check.py), never the window: the fixed text
#      reader/FRAME-CHECK.md, used only while its recorded hash matches, then the plan's frame, STATE block, say-back
#      and the two phases, every line quoted. The reader looks forward and back, by the meaning of the desired outcome
#      (which outranks a criterion that can be met without serving it), and answers ON TRACK, DRIFTED (how far) or
#      CANNOT TELL. The ask never blocks. A phase heading STARTS with "Phase <number or capital letter>"; one that
#      only mentions a phase is not one. A phase or round written again is asked again: a second heading with a number
#      the plan holds, one whose number had left the plan, or one whose text under the heading was replaced. If no
#      brief can be written (the fixed text fails its hash, CRLF line ends aside, or the file cannot be written) the
#      window is told once and the ask stays owed. The verdict is logged on a plan line "FRAME CHECK DONE (...)"; a reading not
#      logged by the next phase write is named once there, and fires.log records asked / held / done / not-done.
#      A logged verdict gets the one line that follows it: wording-only drift, go on; a first and a second confirmed
#      drift on a line, stop spending on it and rewrite the phase; the third goes to the person; cannot tell, supply
#      what is missing, read once more, then an open line and go on.
#      A new phase also gets ONE line naming what the plan lacks of the phase card, by presence only and only when a
#      method document is named: the frame with its precedence line; the real thing and the mode (in
#      the phase's own section or outside every phase); what checks each thing; the frame red-team, the stopping
#      rule (batch), in a laboratory the win rule and the metric-validity answer, the say-back and what the score
#      measures; a findings page and a done line. Silent when all are there; it names the person's plan template
#      (a file ending PLAN-TEMPLATE.md beside the method document) when there is one. The gated goal-inference rule goes out
#      with the method page. Beside the whole page the ask goes in a short form (fewer of the newest words are shown
#      when that makes it fit), then the rule, each only if it fits whole; the phase-card line only in the room left.
#      What did not go is sent on the next write of the plan. An ordinary edit gets none of this.
#      Refuses the write in two counted cases: (1) it adds phases and is the third such write since the last write
#      that added a DATA line naming a real result (a non-empty file in the notes folder, not the plan) (DATA FIRST; 2027-01-01 a window wrote six test designs
#      in a row and ran none, each replaced before its phase ever ended). Counted at write time in data-first.json
#      beside the seen file: one write is one, however many phases; a write of one DATA RUN phase is free while no
#      earlier one lacks its DATA line; no state is 0. (2) the last DATA line names no real result, unless the new
#      heading says DATA RUN.
#      A heading relabelled in place is not new; what a Bash command only reads or searches does not count.
#      READ ON DISK (2027-01-01; `printf '\n' >> plan; cat ROUND1-DRAFT.md >> plan` added a round the command text
#      never showed, so it was never frame-checked): a Bash call that names a plan AND could write a file (a
#      redirect, tee, cp, mv, rsync, dd, install, sed -i, perl -i, python) keeps the plan as it is now
#      (<log folder>/ondisk/, owner-only files, per session and sub-agent, dropped after an hour; a sibling
#      sub-agent's after 5 minutes); the same session and sub-agent's next call claims it (one call only) and
#      compares the plan on disk with it, and a phase or round heading, rewritten current question or logged
#      verdict the command text did not show brings the frame check then. The command text only picks which plans
#      to keep. ACCEPTED LIMIT: a window's LAST such write is compared only at its next call; a window that stops
#      after it is never told about what it added (no Stop hook, by choice). A Python
#      command counts as writing a plan only when the plan (or a name bound to it) is what it opens to write, writes
#      text to, copies or moves onto; merely citing the plan's path is not a write. DATA FIRST still counts only
#      what the command text shows.
# REDIRECT: each refusal states its own way forward: run the smallest real thing in a phase headed DATA RUN and
#      record its file on a DATA line, or name an existing result file on the DATA line.
# SIGNPOST: the logic is system/hooks/lib/plan_speedbump/ (speedbump.py, kinds.py, stall_check.py, frame_check.py,
#      lists/, reader/); the
#      suites are system/hooks/tests/test_plan_speedbump_*.py. A change to a refusal goes to the person.
#      The method document is the person's own: <notes>/config/method-sop.md names it (optional).
# FAIL_POSTURE: open, because the matcher is broad: no notes folder set, or any error, lets the write through;
#      errors are logged to ~/.cache/plan-speedbump/fires.log (override: SPEEDBUMP_LOG). Always exit 0; a
#      refusal is the JSON deny.
# UPDATED: 2027-01-01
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
  # ...or this session's last Bash call named a plan: it is read on disk now (ondisk_keep / ondisk_due in speedbump.py)
  # Only THIS session and sub-agent's own kept plans count (the name is ondisk_key's: <session>.<agent or ->.), so a
  # helper's leftover never sends every call of its parent through python.
  kept=""
  if [[ "$input" =~ \"session_id\"[[:space:]]*:[[:space:]]*\"([^\"]+)\" ]]; then
    sid="${BASH_REMATCH[1]//[^A-Za-z0-9_-]/_}"; agent="-"
    [[ "$input" =~ \"agent_id\"[[:space:]]*:[[:space:]]*\"([^\"]+)\" ]] && agent="${BASH_REMATCH[1]//[^A-Za-z0-9_-]/_}"
    for f in "${LOG%/*}/ondisk/${sid:0:80}.${agent:0:80}."*.json; do [ -e "$f" ] && kept=1; break; done
  fi
  [ -z "$kept" ] && [[ "$input" =~ ^[[:space:]]*\{.*\}[[:space:]]*$ ]] && exit 0
fi
[ -d "${LOG%/*}" ] || mkdir -p "${LOG%/*}" 2>/dev/null
printf '%s' "$input" | SPEEDBUMP_LOG="$LOG" python3 "$DIR/lib/plan_speedbump/speedbump.py" 2>/dev/null ||
  printf '%s\t?\terror\tpython did not run\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG" 2>/dev/null  # allow-silence: fail-open by design; nowhere left to report if the log itself cannot be written
exit 0
