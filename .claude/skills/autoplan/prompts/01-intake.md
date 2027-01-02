# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): intake, is the design reviewed?

## Read

- Nothing yet: code reads the input. The run folder's `input.json` names the folder or family bundle the person
  gave; `walk.py start` wrote it. Reason: whether a design is reviewed is code's to say, never an impression.

## Do not load

- The folder's files, the review report, canon. Reason: step 02 pushes exactly what the writer needs; reading
  now pays twice.

## Do

Run, from this skill's base directory (the folder holding `card.json`; Claude Code prints it when the skill loads):

```
python3 "<base directory>/scripts/intake.py" --out "{{OUT}}" --code {{CODE}}
```

Then read `{{OUT}}`.

- Every member REVIEWED: say one line to the person ("The design is reviewed; planning it now.") and carry on.
- A member NOT REVIEWED: the out file carries the would-refuse message. Say it to the person word for word, once,
  then carry on to step 02, which runs the canon review on it before anything is planned (Round 2 is watch-only:
  the input is not refused; it is reviewed first, and no plan is ever written for an unreviewed design). Never
  mark it reviewed yourself and never write `.stamp.json` or `.review.json`: only code writes them. Reason: a
  plan built on an unreviewed design inherits every fault the review would have caught.
- The out file says `ASK ONCE: who is it for?`: the folder's place and its decisions.md disagree, so code cannot
  tell whose skill it is. Ask the person that one question, once ("Is this skill for you, or for everyone?"), then
  run the command above again with `--for me` or `--for everyone`. Ask nothing when the out file does not say so.
  Reason: a wrong answer files the skill in the wrong place, and only the person knows; every other case code
  reads from the folder's place, so the person is not asked what code can tell.
- The script stops (exit 2): say its message plainly and stop; do not guess a folder.

Slots: audience and role: the person who handed a design over, and you as their technical lead; screen: one plain
line, no screen title; valid responses: none asked, except `me` or `everyone` when the out file says ASK ONCE
(none-of-these: ask again in your own words); nevers: never ask the person to judge whether a folder is reviewed;
emoji: none.

## Write

`{{OUT}}` is written by the script, with `## Input`, `## Review status`, `## Filing` and the line
`Code word: {{CODE}}`. Do not edit it.

## Check

The card checks the three headings and the length. The person checks nothing here.
