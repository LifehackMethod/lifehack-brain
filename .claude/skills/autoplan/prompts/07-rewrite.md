# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): rewrite, then a blind check by a different model

## Read

- `{{PREV}}` (the merged findings). Reason: it decides what the writer applies.

## Do not load

- The plan's full text and the packet. Reason: the writer and the blind checker read them in their own contexts.

## Do

Every writer launch below names model **opus** (his ruling: the plan writer is Opus or larger, never Sonnet or
GLM, for the first draft and every rewrite). Every launch has NO `name` (the return-channel guard blocks a named
spawn). Reason for both: a launch that names no model inherits the window's, which on the cheap launchers is not
Opus.

1. Write the writer's brief from `prompts/subagents/plan-writer.md` to `briefs/plan-writer.rewrite.md`, mode:
   rewrite, with `{{PREV}}` as FINDINGS. It applies every finding that does not change meaning; each finding for
   the person becomes a card with `Owner: HUMAN` (the plan runner stops there and asks) and a line under the
   plan's `## For the person` naming that card. Launch it: model **opus**. Wait.
2. Write the blind checker's brief from `prompts/subagents/blind-check.md` to `briefs/blind-check.md` (inputs:
   PLAN, FINDINGS, PACKET, REPORT = `reports/blind-check.md`) and launch it: model **sonnet** (a different model
   from the writer, so the writer's blind spots are not the checker's). It reads the rewritten plan against the
   findings and the design; it catches leftovers and claims with no source. Wait.
3. If it finds a leftover, the writer fixes it once: same brief with CHECK_REPORT added, model **opus**. Then run
   the code checks again, into their own file (step 05's file stays as it was), from this skill's base directory:

```
python3 "<base directory>/scripts/check_plan.py" --out "<run folder>/out/07-recheck.md"
```

4. If it says "landable: NO", send its reasons to the writer once more: same brief, model **opus**. A second "NO",
   or a writer reply ending `failed (...)`, is written as `WRITER FAILED: <reason>` under `## Applied` and said
   plainly to the person with the lines; never hand-edit the plan to pass.

Slots: audience and role: cold helpers; screen: one line to the person; valid responses: none; nevers: never
credit the person with a ruling they did not make; never let the writer check its own rewrite; never launch a
writer on any model but opus; emoji: none.

## Write

`{{OUT}}`: `## Applied` (finding ids applied, and where), `## Blind check` (the checker's verdict on its first
line, and what was fixed), `## For the person` (the items now carried as `Owner: HUMAN` cards, each with its card
id, or "None."), then the line `Code word: {{CODE}}`.

## Check

The card checks the three headings and the length, and refuses an out file that says WRITER FAILED.
