---
name: autoplan
skill: autoplan
shape: interactive-workflow
description: "Use when a finished design needs its build plan: \"autoplan this\", \"plan the build\", \"make a plan for this\", \"/autoplan <folder>\". Takes a drafted skill folder or family bundle, runs the canon review on any member not yet reviewed, and only then writes a plan the plan runner can carry out, ending in filing, archiving the old copy, checking which copy loads and the person's real run of the filed copy. A failed review stops planning with its findings."
created_at: 2027-01-02
updated_at: 2027-01-02
---

# Autoplan: plan the build of a reviewed design

## Desired outcome

A finished design becomes a plan that is right the first time it meets reality: full value, no waste. The input is
a drafted skill folder (or a family bundle of them). Any member not yet reviewed goes through the canon review
first (step 02, the review lane, in a fresh context); a failed review stops planning with its findings, so no plan
is ever written for an unreviewed design. The output is one plan file the plan runner can carry out card by card,
built from the gap between the reviewed folder and a running, filed skill, and ending in the filing phase: archive
the old copy without deleting it, file the new one where it belongs (the person's own skills to the personal
skills folder, everyone's to the plugin), check by code which copy loads, then the person's real run of the filed
copy. The person spends time only where their judgment counts: the review's size and one page, the plan's one
page, and the plan's own stops.

## Map

- `frame.md`: intent, done lines, decisions, the never-do list, inputs, the code-does / model-does split. Wins on
  intent.
- `wiring.md`: every tool called, what holds each hard rule, untrusted inputs, write targets.
- `card.json`: the eight steps, in order, every one `alone`, run by the shared step runner
  (`system/parts/stage_runner.py`; how: `system/templates/skill-template/RUNNER.md`). Wins on order.
- `prompts/<id>.md`: one step contract per card step. Wins on wording.
- `prompts/subagents/`: the helper briefs (the plan writer, the two plan reviewers, the smarter-way pass, the
  blind check); each names its own model in its front matter.
- `scripts/`: the code steps (`intake.py`, `canon_review.py`, `gather.py`, `check_plan.py`, `land.py`), the
  filing checks and moves the plan's last cards run (`filing.py`), the run starter and the dry walk (`walk.py`),
  shared helpers (`autoplan_lib.py`).
- `tests/`: the script tests and the routing eval.
- Shared code is pointed to, never copied: the review mark (`system/parts/review_mark.py`), the review lane
  (`system/tools/review_lane/`), the plan runner's draft gate (`system/tools/plan_lint.py`), the counters
  (`system/tools/build_counters/record.py`), the runner's next and back commands.
- `.stamp.json` / `.review.json`: this folder's own review mark and record, written only by code (rules:
  `system/templates/skill-template/CONTRACT.md`).

## How a run starts

The person names the folder or bundle. Start the run with the starter, from this skill's base directory (Claude
Code prints it as "Base directory for this skill"):

```
python3 "<base directory>/scripts/walk.py" start <folder-or-bundle> [--for me|everyone]
```

It opens a run on the shared step runner (run folder under the notes folder's
`state/skill-builds/autoplan/<name>/runs/`), records the input, and prints step 1's contract with its
code word, and the WORKDIR. Every step is `alone`: do the step, then hand over with the shared runner (the
plugin root is three folders above the base directory):

```
python3 "<base directory>/../../../system/parts/stage_runner.py" --workdir "<WORKDIR>" advance
```

The runner checks the step's out file and prints the next step's contract. The window that started a run picks it
back up with the same runner and `resume --choice continue` in place of `advance`, on the person's word (the WORKDIR
is printed at start, and is the run folder's parent's parent); the runner refuses `resume` unless the person's own
prompt was logged to the run, so a brand-new window does not resume. A new window starts a fresh run instead, with
`walk.py start` on the same input and `--workdir "<WORKDIR>"` (it opens beside the old run, which is left as it is);
this is the route step 02 prints when the review needs a fresh context. A dry walk that proves the plan's shape without a model: `walk.py dry <folder> --workdir <scratch folder>`
(on an unreviewed folder it stops at step 02, by design).

## Writes

Only its run folder (the out files, `gather/`, `briefs/`, `reports/`, `plan.md`, a pending-counters file when the
counters refuse), one counters event per member through `record.py` (none on a dry walk), and one line per input
examined in the local watch log (autoplan-gate.log in the local cache folder, ~/.cache/lifehack/). The review at
step 02 writes only through the review lane's own code (its run folder, the filed report, `.review.json`, and the
stamp code's `reviewed`). It never edits the design folder itself, never writes a review mark by hand, never runs
the plan, never pushes.

## If it stops early

Everything is in the run folder; the same window's `resume --choice continue` picks it up at the step it was on,
and a new window starts a fresh run (see "How a run starts"). A run stopped at the canon
review (PLANNING STOPPED) writes no plan; a NOT LANDED plan stays in the run folder and is never handed to the
plan runner.
