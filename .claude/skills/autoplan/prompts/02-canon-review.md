# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): the canon review, before anything is planned

## Read

- `{{PREV}}` (the intake), `## Review status` only: which members are not reviewed. Reason: only those are
  reviewed here; a reviewed member passes straight through.
- `system/tools/review_lane/README.md`, section "The run, step by step", in full, but only when a member needs
  its review. Reason: the review lane is run by its own steps, pointed to here and never copied.

## Do not load

- The design folders, canon, the rule sheet. Reason: the review lane's readers read them, each in its own fresh
  context; this window leads and merges, and reading them here fills it for nothing.

## Do

Run, from this skill's base directory (the folder holding `card.json`):

```
python3 "<base directory>/scripts/canon_review.py" status --out "{{OUT}}" --code {{CODE}}
```

Then read `{{OUT}}`, `## Result`:

1. **PASS**: every member is reviewed by code. Say one line ("The design passed its canon review; planning it
   now.") and hand over.
2. **NOT YET REVIEWED**: run the review lane on each member the out file lists, with the commands it prints,
   following the README's steps in order (prepare, show the size before launching, readers, proof, gap check,
   merge, cross-check, file, count). Reasons, one each:
   - Fresh context (M7): if THIS window drafted or edited a member's folder, do not review it here. Say so and give
     the person the fresh-run command the out file prints under `## How the review runs` (open a new window, paste
     it there): it starts a fresh run of /autoplan on the same input, `python3 "<base directory>/scripts/walk.py"
     start <folder-or-bundle> --workdir "<WORKDIR>"`, plus `--for` and `--notes` when this run had them. Steps 01
     and 02 are code, so nothing is lost, and this run is left as it is. Never hand over the runner's `resume`
     for this: a new window logs no person prompt to this run, so the runner refuses it. Reason: a reviewer who
     wrote the thing grades its own work.
   - The lane sizes itself (the rule sheet labels the kind; code picks full or by difference): never choose the
     size by hand.
   - Show the size before launching more than a handful of helpers, and ask if it is large: the person pays for
     the readers.
   - Launch every helper WITHOUT a `name`: the registered return-channel guard blocks a named spawn, and an
     unnamed helper returns its report.
   - Only `record_review.py` writes the review record, and only the stamp code writes `reviewed`: never by hand.
   Then run the `status` command above again.
3. **FAILED** (the out file says PLANNING STOPPED and lists the one page and the HIGH findings): say the result to
   the person in one line, then the one page as it stands. Stop here: no plan is written for a design that did not
   pass. The fix goes into the design folder through the builder that drafted it; then the folder is reviewed
   again by difference (at most twice on one folder) and this step runs again.
4. **DRY WALK**: a dry walk cannot run the lane (its readers are model seats); it stops here by design.

The runner refuses to move on while `{{OUT}}` says PLANNING STOPPED (the card's forbid check): this is what keeps
an unreviewed design from ever being planned, held by code, not by this text.

Slots: audience and role: the person who handed the design over, and you as the review's lead; screen: one plain
line, then (on a fail) the one page as code wrote it, no screen title; valid responses: at the size check, yes, no
or smaller (none-of-these: ask again in your own words); nevers: never mark a folder reviewed, never skip the lane
because the design "looks fine", never review a folder this window drafted; emoji: none.

## Write

`{{OUT}}` is written by the script, with `## Canon review`, `## Result` and the line `Code word: {{CODE}}`. Do
not edit it; re-run the script after the lane has run.

## Check

The card checks both headings, the length, and refuses an out file that says PLANNING STOPPED. The person checks
the size before a large review, and reads the one page on a fail.
