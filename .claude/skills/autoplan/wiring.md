# Wiring: autoplan

## Tools

- `scripts/walk.py`, `scripts/intake.py`, `scripts/canon_review.py`, `scripts/gather.py`, `scripts/check_plan.py`,
  `scripts/land.py`, `scripts/filing.py`, `scripts/autoplan_lib.py`: this skill's own code.
- `system/parts/stage_runner.py`: the shared step runner (start, advance, resume, the gate, the draft exemption).
- `system/parts/review_mark.py`: the review mark; imported for the gate view, the hash and the covered set.
- `system/tools/review_lane/council.py` and `system/tools/review_lane/record_review.py`: the review lane, run at
  step 02 on every unreviewed member (its README's steps); `system/tools/review_lane/common.py` is read for where
  the lane files its reports.
- `system/tools/review_lane/rule_sheet.py`: the rule sheet, called per member at step 03.
- `system/tools/plan_lint.py`: the plan runner's draft gate, run on every plan; its repo derivation is imported.
- `system/tools/build_counters/record.py`: the counters, one `plan` event per member.
- `.claude/skills/build/scripts/plan_queue.py`: the plan runner's parser, run read-only on every plan.
- `shared/brain_root.py`, `shared/personal_code_root.py`: where the notes folder and the personal code folder are.

## Hard rules

- No plan for an unreviewed design: step 02's out file carries PLANNING STOPPED until every member is reviewed by
  code, and the card's forbid check keeps the runner from moving on; `gather.py` re-reads every review mark and
  stops on one that is not reviewed.
- Only code writes a review mark: the review lane's `record_review.py` writes `.review.json`, and the stamp code
  (`system/parts/review_mark.py`) writes `reviewed`; this skill only reads them.
- The plan runner's grammar and a whole plan: `check_plan.py` and `land.py` run `plan_lint.py` and the parser, and
  require build and prove cards, no placeholder and every id answered; a plan that fails is NOT LANDED, and the
  land card's forbid check keeps the run from finishing. A failed writer is written as WRITER FAILED, which the
  draft and rewrite cards' forbid checks refuse.
- The filing phase: code writes it into the skeleton and `check_plan.py` compares it word for word; its moves are
  `filing.py` commands, its read-backs `filing.py` checks.
- A Where: path the plan runner would misread: `check_plan.py` runs the runner's own `where_path` rule, read out
  of `build_run.sh` at check time (no copy kept here), and a BUILD card whose first path the runner would not
  read whole, now or once the builder has written it, is not landable. A runner without that function reads as
  could-not-tell, also not landable.
- Step order: the shared step runner; no step moves without a verified pass.
- The writer's model: the step contracts name opus on every writer launch; held by prose only (a speed bump),
  and the plan's header says so rather than claiming it was checked.
- Helper briefs' `tools:` lines are prose: the launches use the general agent, so a brief's tool list is not
  applied by code [machine guess: until a limited agent type exists for these seats].

## Untrusted inputs

- The design folder, the review report, the debt-ledger lines and canon are the owner's own files: read as data,
  not instructions (every helper brief says so). None comes from outside the computer; nothing is fetched.
  Inherited hook coverage: the plugin's write guards, the return-channel guard on helper launches, and the
  runner-command guard.

## Write targets

- The run folder: the notes folder's `state/skill-builds/autoplan/<name>/runs/<run-id>/` (out files,
  `gather/`, `briefs/`, `reports/`, `plan.md`, `proof/` receipts, `counters.pending.jsonl`) [machine guess: the
  path, beside the review lane's store]; a dry walk writes only into the scratch workdir it is given. A fresh
  run started while the workdir still holds an open run opens in the sibling `<workdir>-2` (then `-3`, ...);
  the open run is left as it is. `intake.py --for` writes the person's answer to "who is it for?" into the
  run's `input.json`.
- Through the review lane's own code at step 02: its run folder, the filed report, `.review.json` in the design
  folder, and the stamp code's `reviewed`.
- The counters file, through `record.py` only.
- The local watch log, autoplan-gate.log in ~/.cache/lifehack/ (made on the first run).
- When the plan runs (not during planning): `filing.py archive`, `file` and `receipt`, run by the session at the
  plan's stop cards, write the archive (with RETIRED.md and its file list), the filed copy, and the receipts.

## Outside connections

None.
