# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): draft, the Opus writer writes the plan

## Read

- `{{PREV}}` for the paths only: the packet, the skeleton and the answer-ids file. Reason: you launch the writer;
  the writer reads them, you do not.

## Do not load

- The packet, the folder, the review report, canon. Reason: the writer reads the decided truth in full in its own
  context; reading it here doubles the cost and fills this window.

## Do

1. Write the writer's brief first (a brief launched before it exists was a wasted launch): copy
   `prompts/subagents/plan-writer.md` as written to the run folder's `briefs/plan-writer.draft.md`, with its inputs
   filled: the packet path, the skeleton path, the answer-ids path, and the plan path (the run folder's `plan.md`,
   beside `out/`). Mode: draft.
2. Launch ONE helper with the Agent tool, with NO `name` (the registered return-channel guard blocks a named
   spawn; an unnamed helper returns its reply), model **opus** (his ruling: the plan writer is Opus or larger,
   never Sonnet or GLM, for the draft and every rewrite), prompt `Read <brief path> in full and do exactly what it
   says.`
3. Wait for it. It writes the plan file and returns at most 200 words plus the path, ending in its finish signal.
4. If the reply ends `failed (...)`, or no plan file exists: launch it once more, same brief, model **opus**. A
   second failure: write `WRITER FAILED: <its reason>` under `## Plan written` and say it plainly to the person;
   the runner will not move on (the card's forbid check), so no half plan is ever checked or landed.

Slots: audience and role: the helper is a cold reader with no memory of this session; screen: one line to the
person ("The planner is drafting; nothing for you to do."); valid responses: none; nevers: never write the plan
yourself, never launch the writer on any model but opus; emoji: none.

## Write

`{{OUT}}`: `## Plan written` (the plan's path, its card count by phase, the writer's own one-line summary and its
finish signal, or `WRITER FAILED: <reason>`) and `## Answered by name` (how many ids it answered, and any it says
it could not), then the line `Code word: {{CODE}}`.

## Check

The card checks both headings and the length, and refuses an out file that says WRITER FAILED. Step 05 checks
the plan itself by code.
