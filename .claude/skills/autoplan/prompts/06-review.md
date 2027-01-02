# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): review, two readers and the smarter-way pass

## Read

- `{{PREV}}` (the code flags), for the paths and the flag list you pass on. Reason: the reviewers start from them.

## Do not load

- The plan, the packet, canon. Reason: each reviewer reads them whole in its own context.

## Do

The design's canon review already ran and passed (step 02, the review lane); this step checks the PLAN, not the
design again (no double payment, scope G6). Write each brief to the run folder first
(`briefs/<helper>.md`, each with its inputs filled: PLAN, PACKET, CHECK = `{{PREV}}`, REPORT =
`reports/<helper>.md`), then launch all three at once with the Agent tool, each with NO `name` (the registered
return-channel guard blocks a named spawn), its model, and prompt `Read <brief path> in full and do exactly what
it says.`:

1. `reviewer-value` (model **sonnet**, `prompts/subagents/reviewer-value.md`): full value. Does the plan deliver
   every done line, decision, never-do line and KEPT finding of the design, and every answer-by-name claim?
2. `reviewer-failure` (model **sonnet**, `prompts/subagents/reviewer-failure.md`): right the first time. The build
   list, the known mistakes and the checklists against each card; every "does not apply" challenged.
3. `smarter-way` (model **opus**, `prompts/subagents/smarter-way.md`): no waste. Staging, fit, need, model.

Show the cost before launching: 3 helpers x (about 37k start-up plus what each reads) [an estimate, not a
measured figure]. Wait for all three. Check each report file exists and ends in its finish signal; a `failed` or a
missing report is re-run once, then said plainly (a helper's own account is not proof it did the work). Then merge
their reports yourself: keep each finding with its finder; mark each `changes meaning: yes|no`. A finding that
changes what the design decided, or is truly the person's (a push, a delete, their hands, a gate a rulebook
reserves for them, a ruling named as theirs), goes under `## For the person`; never fold it into the plan before
they rule.

Slots: audience and role: cold helpers; screen: one line to the person ("Three readers are checking the plan.");
valid responses: none; nevers: never drop a finding silently, never let a reviewer edit the plan; emoji: none.

## Write

`{{OUT}}`: `## Findings` (each finding: id, finder, grade, changes meaning, the plan card, the fix) and
`## For the person` (numbered, about seven at most, least confident first, or "None."), then the line
`Code word: {{CODE}}`.

## Check

The card checks both headings and the length.
