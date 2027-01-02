# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): gather, code pushes the writer's packet

## Read

- `{{PREV}}` (the canon review's result): it must say PASS. Reason: the packet is built only for a reviewed design.

## Do not load

- The packet's contents. Reason: they are for the plan writer at step 03, who reads them fresh.

## Do

Run, from this skill's base directory:

```
python3 "<base directory>/scripts/gather.py" --out "{{OUT}}" --code {{CODE}}
```

Code builds, with no model: the rule sheet per member (the review lane's `rule_sheet.py`, called), the gap list
(each tool `wiring.md` names: exists, or to build), the review's KEPT findings, the known-mistakes lists of every
kind the design touches, the build list (the V2-era ten at the top of `canon/canonical-principles-sop.md`, its
count checked against the source), the touched rulebooks' whole checklists, debt-ledger hits, and the skeleton
plan with its Review line read from each `.review.json` and the filing phase already written (re-review if moved,
archive the old copy, file, repoint, read it back, his real run of the filed copy, his job switch-on when the
design has jobs). Anything it could not push is listed under "Said aloud". It re-reads every member's review mark
first and stops if one is not reviewed. If it stops, say why in one line and stop.

Slots: audience and role: none (a code step); screen: none; valid responses: none; nevers: never trim or
summarise the packet; emoji: none.

## Write

`{{OUT}}` is written by the script, with `## Packet`, `## Answer by name`, `## Skeleton` and the line
`Code word: {{CODE}}`.

## Check

The card checks the headings and the length.
