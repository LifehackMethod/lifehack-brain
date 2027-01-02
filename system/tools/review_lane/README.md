# review_lane: the sized canon review for a drafted skill folder (full council, new kind)

The finished-design lane of `/autoplan` (scope G6), triggered by a drafted skill folder, not by a cover sheet.
Code does everything mechanical (rule sheet, kind and lane, roster, briefs, proof of reading, merge, filing,
counting); models do the reading and the judging; code alone writes `.review.json`, and only the stamp code
(`system/parts/review_mark.py`) ever writes `reviewed`. The contract is
`system/templates/skill-template/CONTRACT.md` (§3.2 the record, §4 the transitions).

## Contents
- When it runs, and where
- The seats and their models
- The run, step by step (the lead follows this)
- What each file does
- Limits and machine guesses

## When it runs, and where

- **Trigger:** a folder whose `.stamp.json` says `status: drafted` (a new folder, or a reviewed one reset by a
  hash mismatch).
- **Fresh context (M7).** The lead runs the review in a window that did NOT draft the folder: a new session,
  its own readers. The same model is fine; the drafting conversation is not. Code cannot see which session
  drafted a folder, so this rests on the lead (RUN.json records the lead's session id when the environment
  gives one; PARTIAL, a speed bump).
- **Kind and lane (M9) are code's:** `rule_sheet.py` labels the build NEW when the folder names any canon term
  no passed review has, else KNOWN. A skill with its own PASSED review -> lane `difference` (readers only for
  the rulebooks the changed files touch), whatever the kind. Otherwise NEW -> `full` (this council), KNOWN ->
  `difference`. A skill whose only reviews failed stays `full`. Canon that changed since the passed review does
  not widen the difference. The reason is written into the run sheet. The person may overrule at the
  check-in; nobody sets the label by hand.

## The seats and their models

| seat | model | why |
|---|---|---|
| one reader per rulebook the sheet touches, plus the always-read books | Sonnet, full helper | judgment on one book; measured: stripped or cheap readers miss the one-off catches |
| the core books (`canonical-principles-sop.md`, `v2-architecture-vision.md`, any `--also-opus` such as the owner's own principles) | Opus | measured 2026-11-24: Opus caught 14 fixes to Sonnet's 3 on these |
| grep reader (between rulebooks) | Opus | design seat |
| gatekeeper (optional; adds readers only) | Opus | design seat |
| gap check (the lines nobody cited) | Opus | separate from the merge: nothing grades its own work |
| cross-check + one page | Opus | merge seat |
| rule sheet, roster, proof, merge, uncited, filing, counting | code | mechanical |

No seat is Haiku: every mechanical step is code, and a cheap model as a whole-rulebook reader caught 0 of 8
one-off finds. [machine guess: Haiku earns a seat only if a mechanical model step appears.]

## The run, step by step (the lead follows this)

Let `L=<plugin>/system/tools/review_lane`, `RD=<notes>/<reviews>/<skill>/runs/<date>-r<n>`.

Where the lane keeps its records (settings; a path relative to the notes folder, or absolute):

⛔ `state/skill-builds/review-costs.jsonl` is in the notes folder, not this repo.

| setting | default | holds |
|---|---|---|
| `LIFEHACK_SKILL_REVIEWS` | `state/skill-builds/reviews` | filed reviews, rule sheets, runs (`<reviews>` here) |
| `LIFEHACK_REVIEW_COSTS` | `state/skill-builds/review-costs.jsonl` | cost and findings rows |

1. **Prepare (code).** `python3 $L/council.py prepare <folder> --run-dir $RD [--also-opus <owner principles>] [--past-answers <files the readers check before calling anything the person's>]`
   It hashes the folder into `RUN.json`, writes `rule-sheet.md/.json`, `LAUNCHES.json`, `briefs/*.md` and
   `RUNSHEET.md` with the size before fan-out. **Show that size before launching more than a handful of helpers**;
   if it is large, ask first.
2. **Optional gatekeeper.** Launch `gk` (Opus). Any rulebook it puts IN with both parts of the IN rule is added as
   a reader: rerun prepare with `--also <file>`. It never removes one.
3. **Diverge, blind (models).** Launch every `o*`, `s*` and `grep`, at most four at once, each with the Agent tool,
   `name` = the launch id, `model` as listed, prompt exactly `Read <brief path> in full and do exactly what it says.`
   `proof --agent-id` writes the ID into its `RUNSHEET.md` slot (`council.py id $RD <launch> <id>` for grep, gap
   and xc); the cost recorder also finds each helper from its first message, so keep the brief's path in the
   prompt. Never hand a reader another's report.
4. **Proof of reading (code), after each wave.** `python3 $L/council.py proof $RD <launch> --agent-id <id>`.
   It checks the FINDINGS section, every HEADINGS block against the real file (+-3 lines), and the tool record
   through the plugin's reading tool `shared/tools/read_coverage.py` (what was opened, from the helper's own
   transcript; `--report FILE` checks a kept copy). A FAIL re-runs that reader once on Opus (new row, suffix `b`); a second failure comes to the
   lead, never silently accepted.
5. **Gap check.** `python3 $L/council.py uncited $RD`, then launch `gap` (Opus).
6. **Merge (code).** `python3 $L/council.py merge $RD` -> `merged-findings.md`, grouped by folder line, reader ids
   kept, bad quotes flagged, nothing dropped.
7. **Cross-check and one page.** Launch `xc` (Opus). It writes `$RD/COUNCIL.md`, first line `VERDICT: pass|fail`,
   with `## ONE PAGE` and `## KEPT`.
8. **File it (code).** `python3 $L/record_review.py <folder> --report $RD/COUNCIL.md --run-dir $RD`.
   It refuses (exit 3, nothing written) if the folder's hash moved since step 1. It takes the stricter of the
   stated verdict and the KEPT grades (any HIGH is fail), files the report under `<reviews>/<skill>/<review_id>.md`,
   writes `<folder>/.review.json`, and on pass only calls `review_mark.py reviewed <folder>`; the stamp code then
   re-checks the record, the hash and conform before it writes anything.
9. **Count it (code).** `python3 $L/record_cost.py --run-dir $RD --review-id <review_id> --report $RD/COUNCIL.md`
   (builder release defaults to the folder's stamp, x.y.z; a `WARNING: UNDERCOUNT` means a helper that ran is
   missing) appends tokens, time and findings by grade to the review cost file above (override with `--out`).
10. **The person** sees the one page (about seven items, least confident first). A fail is fixed in the folder
    and reviewed again by difference (Round 1: at most twice on one folder).

## What each file does

- `rule_sheet.py`: terms from `wiring.md`, `card.json` and each `prompts/<id>.md`; canon lines naming them, cut
  per step; kind and lane. Deterministic (tested byte for byte).
- `council.py`: prepare, proof, uncited, merge.
- `record_review.py`: the one writer of `.review.json`.
- `record_cost.py`: the cost and findings recorder.
- `briefs/`: READER, GREP, GAP, GATEKEEPER, CROSSCHECK templates, reused from the measured canon-front-door full
  council (2027-01-01, phase G run 1) with the document under review changed from a scope to a folder.
- `tests/`: fixtures, a stand-in `review_mark.py`, and the tests (`python3 -m unittest tests/test_review_lane.py`).

## Limits and machine guesses

- [machine guess] Terms are `backticked` names; a `wiring.md` that names its tools without backticks yields a thin
  sheet. The always-read core books keep a floor under the roster.
- [machine guess] Lane `difference` maps changed files to cuts: `card.json` touches every step; `prompts/<id>.md`
  its step; anything else the folder-wide cut. With no stored file hashes it stays full (fails safe).
- The `system/` reader contracts "included by kind" (G6) are not yet on the sheet; pass them with `--also`.
- Family bundles (one report set for several folders) are not built (Round 1 has one folder).
- `read_harness.py --whole` can drive a reader seat in one sealed call, but the council readers need tools to
  dig (measured), so the Agent-tool reader plus `read_coverage.py` proof is the default.
