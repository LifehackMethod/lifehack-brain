---
name: component-builder
skill: component-builder
shape: interactive-workflow
description: "Use when a person wants a whole family of skills or a whole desk designed in one conversation: building several skills that work together (/component-builder), or moving an existing desk onto the new foundation (/component-builder migrate <desk>). The person talks only about the top, what they want and why; every skill underneath is drafted from those same decisions as a drafted skill folder, checked by code and handed to the canon review. Builds nothing. One skill on its own goes to /skill-builder."
created_at: 2027-01-02
updated_at: 2027-01-02
---

# Component Builder

## Desired outcome

A person describes, in one conversation and only at the top, what a family of skills (or a whole desk) is for and
what is wrong with it today; they leave with every skill underneath drafted as a skill folder from those same
decisions, so the parts fit, each checked by code and handed over as one bundle to the canon review in a fresh
window. A small input buys weeks of work. A beginner always knows what is expected of them, and is asked only what
only they can answer. In a desk migration the old skills and jobs are read as input, every open review finding comes
in with a fate, and the baseline is recorded before anything changes. It designs; it never builds, reviews, or
switches anything on.

## Map

- `frame.md`: intent (desired outcome, done lines, decisions, never-do list, inputs, the code-does / model-does
  split, status). Wins on intent.
- `wiring.md`: every tool called, what holds each hard rule, untrusted inputs, write targets, outside connections.
- `card.json`: the seven steps, in order (three are the person's stops; four run alone). Wins on order. Run by the
  shared step runner (`system/parts/stage_runner.py`; how: `system/templates/skill-template/RUNNER.md`); the person
  moves it with /next and /back, which the runner writes at run start. The run is started through the one shared
  starter: `python3 <plugin>/system/hooks/lib/sb_start.py start --card <this folder>/card.json --workdir <the workdir>`
  (`--dry` walks it without a real run). The workdir is `<notes folder>/drafts/builds/<family>/`; in a desk migration
  the family is the desk's name. If `shared/brain_root.py` prints no notes folder, stop and say "not set".
- `prompts/<id>.md`: one step contract per card step. Wins on wording. Every screen follows the house style
  (`system/templates/skill-spec-form/house-style.md`).
- `prompts/subagents/system-check.md`: the one helper, the search by meaning over what the harness already has.
- `scripts/`: `intake.py` (mode, baseline, old material, every open finding with its text and every job row, read by
  code), `candidates.py` (the code shortlist for the system check), `finish_check.py` (the conform verdict the builder
  cannot finish without).
- `tests/`: script tests and the routing eval.
- Shared code, pointed to and never copied: the drafting engine (`system/parts/drafting/draft.py`: writes every
  part's folder slots, stamps each drafted, records the counters), the converter
  (`system/tools/converter/convert.py`), the conformance check (`system/tools/conform.py`), the review lane
  (`system/tools/review_lane/README.md`), the toolbox (`system/register/toolbox.md`).
- Where it writes: the runner's workdir is `<notes folder>/drafts/builds/<family>/`, the notes folder being what
  `shared/brain_root.py` prints; each run keeps its files in its own run folder inside it (the folder that holds
  `out/`): the step outputs, `decisions.json`, the drafted `family/` and the review bundle. Nothing is written
  outside the workdir.
- `.stamp.json`: the review mark, written only by code (`system/parts/review_mark.py`; rules:
  `system/templates/skill-template/CONTRACT.md`).
