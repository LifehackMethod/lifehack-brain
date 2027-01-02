# drafting: the drafting engine (family decisions in, drafted folders out)

Built for the skills reframe, Round 2 piece B1 (K-SCOPE Middle §2a: "the drafting engine writes into folder
slots instead of a spec"). The folder shape it writes is `system/templates/skill-template/CONTRACT.md`.
Shared by `/component-builder` (a whole family or desk) and, later, `/skill-builder` (one skill).

## Contents
- What it does
- The decision set (the one model-to-code hand-off)
- Named faults
- Use
- Limits and machine guesses

## What it does

Code+. The person talks only about the top; the builder's model writes ONE structured decision set, the
family frame. Code checks it strictly and names every fault before anything is written; then it writes each
part's folder slots, never a spec document:

| slot | from |
|---|---|
| `<out>/frame.md` | the family frame: the parent every part points up to |
| `<out>/family.json` | the decision set itself, byte for byte (provenance; the redraft source) |
| `<part>/SKILL.md` | name, shape, description, desired outcome; a map listing only what exists |
| `<part>/frame.md` | `Parent frame: ../frame.md`; the part's own slots, or a stated pointer to the parent's |
| `<part>/card.json` | the steps in runner vocabulary (skill shape only; a command has no card) |
| `<part>/prompts/<id>.md` | `## Read`, `## Do not load`, `## Do` (with the screen slots), `## Write`, `## Check` |
| `<part>/prompts/subagents/<name>.md` | model, tools, task, finish signal, return shape; the two Limits phrases added by code |
| `<part>/wiring.md` | tools (each resolves, or is marked to be built), hard rules with what holds them, untrusted inputs, write targets, outside connections |
| `<part>/tests/routing-eval.jsonl` | the trigger phrases, as should-fire cases |
| `<part>/decisions.md` | personal families only (a plugin folder never carries it) |
| `<out>/desk/desk.yaml`, `desk/canon/purpose.md`, `desk/open-loops.md` | a desk migration's `desk` shape (the desk door checks it at filing) |

Then, per part: the review mark through `system/parts/review_mark.py drafted` (the one stamp writer; template
version from `template-version.txt`, rules version from `conform.rules_version()`, builder version
`ENGINE_VERSION`), and one `draft` event through `system/tools/build_counters/record.py` (wall time, steps
drafted, decisions asked; tokens when the caller passes `--tokens-json`).

A part may start from the converter's folder (`from_converted`): its `scripts/`, `references/`, `tests/` and
helper briefs are carried in; the slots above are rewritten from the family's decisions.

## The decision set

One JSON object. Unknown keys are refused by name (a key starting `_` is a comment).

- top: `family` (kebab), `title`, `location` (`personal` | `plugin`), `desk`, `frame`, `findings`, `jobs`, `parts`,
  `decisions_asked` (a count, for the counters).
- `desk`: a plain label, or in a desk migration the desk's shape from the top conversation: `name`, `source`,
  `purpose` (one or two lines), `card` (exactly `name`, `canon`, `diary`), `open_loops`.
- `jobs` (a desk migration): one per scheduled job: `name`, `row` (as intake copied it; the row itself stays as it
  is), `answer` (`keep` | `on-demand`), `said` (the person's dated words), `routine_part` (the part that drafts its
  routine), `state`, `tile`. Each lands as one `- job <name>:` line under the family frame's `## Jobs`. The line's
  on/off is read from the job lists when it is drafted (`job_lists()`, the one resolver intake uses too;
  `--personal-code` honoured), never from `row` or `state`: a list that cannot be read, or a row no list holds,
  reads `STATE NOT READ` and nothing is proposed from it.
- `frame`: `desired_outcome`, `done_lines`, `decisions` (`[{text, label}]`, label `HITL` | `from canon` |
  `machine guess`), `never_do` (`[{text, approved_by, on}]`), `inputs` (`[{name, if_absent}]`), `code_does`,
  `model_does`, `status`. A slot may be a stated null such as `"None."`; a blank is refused.
- `findings`: every open review finding carried into a migration: `{id, source, fate: fixed|carried, reason,
  part}` (`source` is the review_id, `part` is a part name or `family`). A finding is keyed by (source, id), so two
  reports' K1 are two findings; each lands as one line `- <id> (<source>): <FATE>.` under `## Findings carried in`,
  and `check` looks for exactly that line.
- `parts[]`: `name`, `title`, `shape` (`interactive-workflow` | `command` | `utility`), `description`
  (starts `Use when`), `desired_outcome`, optional `frame` (the part's own slots; absent slots point up),
  `wiring`, `steps`, `helpers`, `triggers`, `from_converted`, `stop_limit`.
- `steps[]`: `id`, `title`, `mode`, `kind`, `reads` (`[{file, section, why}]` or a stated null),
  `do_not_load`, `do`, `out`, `inputs`, `extra`, `checks` (the runner's vocabulary), `optional`, `repeat`,
  `slots` (`audience`, `screen`, `valid_responses` ending `none-of-these`, `nevers`, `emoji`; required on a
  talk step), `check_by_eye`.
- `wiring.tools[]`: `{path, why}`; `build: true` marks a part's own `scripts/` tool still to be built (written
  as plain text, so the pointer check does not read it as existing).

The good example is `tests/fixtures/good-family.json` (a toy plant desk).

## Named faults

`D-UNKNOWN-KEY` `D-TYPE` `D-FAMILY-NAME` `D-LOCATION` `D-PARENT` `D-NO-PARTS` `D-PART-NAME` `D-SHAPE`
`D-SHAPE-STEPS` `D-DESC` `D-STEP-ID` `D-KIND-MODE` `D-CHECKS-EMPTY` `D-CHECKS-NO-CONTENT` `D-CHECK-KEY`
`D-CHECK-VALUE` `D-LABEL` `D-NEVER-APPROVAL` `D-BLANK-SLOT` `D-INPUT-ABSENT` `D-FINDING-FATE` `D-FINDING-PART`
`D-INPUT-ORDER` `D-OUT-PATH` `D-SLOTS` `D-NONE-OF-THESE` `D-TOOL` `D-TOOL-UNRESOLVED` `D-HARD-RULE` `D-READ`
`D-READ-UNRESOLVED` `D-HELPER` `D-CONVERTED` `D-PRIVATE-PATH` `D-OUT-EXISTS` `D-UNREADABLE` `D-FINDING-DUP`
`D-DESK` `D-JOB`.
Each comes with where (a JSON path) and what to do instead.

## Use

```
python3 draft.py validate <decisions.json>
python3 draft.py draft <decisions.json> --out <family dir> [--counters-out FILE | --no-counters] [--tokens-json '{...}']
python3 draft.py check <family dir>            # conform.py --json on every part, plus family checks
python3 draft.py bundle <family dir> --to FILE [--findings-seen FILE]   # the review hand-off manifest, one per
                                               # family; with intake's record, each finding carries its text and report
python3 -m unittest system/parts/drafting/tests/test_drafting.py -v   # from the plugin root
```

Tests set `LIFEHACK_STAMP_LIST` to a temp file and pass `--counters-out`, so no test folder lands on the real
stamped-folder list or the real counters file.

## Limits and machine guesses

- [machine guess] `ENGINE_VERSION` 0.1.0 is the builder version stamped until a numbered builder release.
- The engine writes what the decision set says; it does not judge whether the design is good. That is the
  review lane's job, in a fresh context (M7).
- Register: rows for `system/parts/` were added in Round 2 (F1), but `system/register/harvest.py` still does not
  harvest `system/parts/`, so `--update-register` would drop them (reported by F1; not this folder's to fix).
- `bundle` writes a manifest; the review lane reviews one folder per run today (family bundles are not built in
  the lane yet), so the lead runs it per part from the manifest.
