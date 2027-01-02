# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): land, the final code check, the counters, the one page

## Read

- `{{OUT}}` after the script runs. Reason: it holds the one page you show the person.

## Do not load

- The plan's full text. Reason: the one page is built from it by code.

## Do

Run, from this skill's base directory (add `--tokens '{"input":N,"output":N,"cache":N}'` if the session's token
counts are known; never guess them):

```
python3 "<base directory>/scripts/land.py" --out "{{OUT}}" --code {{CODE}}
```

- LANDED: show the person the one page from `{{OUT}}` as it stands (what it builds, where it files, its review,
  where the plan runner will stop and which stops are theirs, what is theirs to decide and at which card), then the
  plan's path and the plan runner command. Say plainly if the counters line says NOT RECORDED (the event is kept
  in the run folder as pending). The flags on the one page were raised by code at landing and nobody has judged
  them yet: say so. Nothing is asked here: the person answers at the plan's own stop cards.
- NOT LANDED (exit 1): the runner will not finish this step. Go back to the writer with the reasons (step 07's
  brief, rewrite mode, model **opus**, no `name`), run this step again; a second NOT LANDED is said plainly to the
  person.

Slots: audience and role: the person, a non-technical CEO; screen: the one page; valid responses: none asked (a
question from them is answered, then the one page stands; none-of-these: carry on); nevers: never say the plan is
built; it is planned; emoji: none.

## Write

`{{OUT}}` is written by the script, with `## Landed` or `## NOT LANDED`, `## The one page`, `## Counters` and the
line `Code word: {{CODE}}`.

## Check

The card checks `## The one page`, the length, and refuses an out file that says NOT LANDED.
