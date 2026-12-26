# Step 4 of 5 — Meal (runner step {{N}} of {{TOTAL}}, runs alone)

> Step prompt for /component-builder, sub-steps 5.1 and 5.2 (SK1; where this file and the spec disagree, the spec
> wins and this file is fixed). Code word for this step: `{{CODE}}`. This step's output file: `{{OUT}}`.

You run this yourself to the end. Never ask the person anything here: an item always theirs that you find is held
open for the final check-in. `<OUT>` is the folder holding `{{OUT}}`; `<DESIGN>`, `<SKILL>`, `<PLUGIN>` are literal
full paths.

First: `bash <PLUGIN>/system/tools/skill_hud.sh set 'Component Builder · Step 4 of 5, Meal · drafting the ground level'`
No time estimate.

## 5.1 The design run (a stand-in in this build)
The run applies check-in 1's answers itself (or the final check-in's on a redo) and runs the guard; you apply
nothing.
`python3 <SKILL>/scripts/tests/stub_run.py --design "<DESIGN>" --run meal --outcome page-ready`
(`page-ready` unless the person running this test named another outcome). Keep the printed `outcome` and `run`.

## 5.2 The final page
1. `unfinished` and `could-not-decide` both make a page whose first line is `UNFINISHED`, saying which specs are
   incomplete.
2. `python3 <SKILL>/scripts/tests/stubs/sk3_questions.py --design "<DESIGN>"` writes all the final questions,
   every item always theirs included. Open faults reach the page only if they are theirs; a machine fault goes on
   the open list and to planning, never to them as a question.
3. Write `<DESIGN>/page-final.md` in the shared page shape: highlights of the run and its audit; "is this the design
   you want?" with the eyes-only test (did they put eyes only on what needed a person?); one line on the guesses
   ("you took N of M as they were"); the most serious open faults each as a question with a proposed answer; every
   open item under its id; how to answer. Items always theirs are marked "answer in words". Stand-ins: say so.
4. Both page readers read all of it, then `gate.md`, then
   `python3 <SKILL>/scripts/send_gate.py --page "<DESIGN>/page-final.md" --gate "<DESIGN>/gate.md" --pass "<OUT>/gate-meal.pass"` (a pass of its own: the final step must run the gate again itself to write the `gate-6.pass` its `/next` needs)
5. Check every open item is on the page:
   `python3 <SKILL>/scripts/held_items.py --open "<DESIGN>/runs/<run>/open.md" --answers "<DESIGN>/feedback.md" --page "<DESIGN>/page-final.md" --pass "<OUT>/held-page.pass"`
   On FAIL, fix what it names, release the page again (step 4) and re-run this.
6. Status line `Component Builder · Step 4 of 5, Meal · your final page is ready` and the computer notice.

## Finish
Write `{{OUT}}`: a line `## Meal record`, the outcome and run folder, and on its own line `Code word: {{CODE}}`.
Then, as its own Bash call with nothing chained after it:
`python3 <PLUGIN>/system/parts/stage_runner.py advance --workdir "<DESIGN>"`
The step is done when the final page waits for them, checked, or marked UNFINISHED.

⛔ `/next` and `/back` are not skills: they are the commands the shared step runner writes when a run starts.
