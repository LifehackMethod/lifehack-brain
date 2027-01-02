# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): check, free code checks on the draft

## Read

- Nothing before running. Reason: code reads the plan.

## Do not load

- The plan's text. Reason: the flags say where to look; step 06's reviewers read it whole.

## Do

Run, from this skill's base directory:

```
python3 "<base directory>/scripts/check_plan.py" --out "{{OUT}}" --code {{CODE}}
```

It runs the plan runner's own draft gate (`plan_lint.py`) and parser, checks the filing phase is intact, and
flags unanswered ids, missing paths, placeholders and items for the person with no stopping card. Flags are for
judgment, never a block; "landable: NO" (with its reasons) must be fixed before step 08, and step 07 fixes it.

Slots: audience and role: none (a code step); screen: none; valid responses: none; nevers: never edit the plan
here; emoji: none.

## Write

`{{OUT}}` is written by the script, with `## Lint` and `## Flags` and the line `Code word: {{CODE}}`.

## Check

The card checks both headings and the length.
