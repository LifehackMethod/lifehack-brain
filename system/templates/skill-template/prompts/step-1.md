# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}})

<!-- The step contract for the card step whose id is this file's name. The five headings below are
     required, in this order. The runner fills {{CODE}} {{OUT}} {{PREV}} {{ID}} {{MODE}} {{N}}
     {{TOTAL}} {{SKILL}} at run time. Rules: system/templates/skill-template/CONTRACT.md §1.5. -->

## Read

- TO FILL: file and section this step reads, with the reason. Previous step's output: {{PREV}}

## Do not load

- TO FILL: what this step must not read, with the reason ("None." if nothing).

## Do

TO FILL: the step's work, one distinct step.

Slots (fill here, or point to a kept template):
- Audience and role: TO FILL
- Screen choice and screen title: TO FILL
- Valid responses, with a none-of-these answer: TO FILL
- Nevers: TO FILL
- Emoji: TO FILL

## Write

Write to `{{OUT}}`, opening with the heading `## Result`, and end with the line
`Code word: {{CODE}}`.

## Check

The card checks this step's output: the `## Result` heading is present and the prose under it
is long enough. TO FILL: anything the person checks by eye.
