---
name: <<NAME>>
skill: <<NAME>>
shape: <<SHAPE>>
description: "<<DESCRIPTION>>"
created_at: <<TODAY>>
updated_at: <<TODAY>>
---

# <<TITLE>>

## Desired outcome

TO FILL: the job in one paragraph, and what "done" looks like for the person. The full frame
(done lines, decisions, never-do list, inputs) lives in `frame.md`; this is the one-paragraph
version a reader sees first.

## Map

- `frame.md`: intent. Desired outcome, done lines, decisions, never-do list, inputs, the
  code-does / model-does split, status. Wins on intent.
- `wiring.md`: every tool called, what holds each hard rule, untrusted inputs, write targets,
  outside connections.
<!-- IF skill -->
- `card.json`: the steps, in order. Wins on order. Run by the step runner
  (`system/parts/stage_runner.py`; how: `system/templates/skill-template/RUNNER.md`).
- `prompts/<id>.md`: one step contract per card step. Wins on wording.
<!-- END skill -->
- `prompts/subagents/`: one brief per helper this skill spawns (none yet).
- `scripts/`: deterministic operations only this skill uses (none yet).
- `references/`: material a step loads when it needs it (none yet).
- `tests/`: script tests and the routing eval (none yet).
- Shared code is pointed to, never copied: the runner, `system/register/toolbox.md`, the
  hooks, and the runner's next and back commands.
- `.stamp.json` / `.review.json`: the review mark and review record, written only by code
  (`system/parts/review_mark.py`, which also sets or clears this file's model-invocation
  front-matter key with the status; rules: `system/templates/skill-template/CONTRACT.md`).
<!-- IF command -->

## Step

TO FILL: the one step's instructions. What to read, what to do, what to write, and how the
result is checked.
<!-- END command -->
