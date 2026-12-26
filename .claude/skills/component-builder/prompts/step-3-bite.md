# Step 3 of 5 — Bite (runner step {{N}} of {{TOTAL}}, runs alone)

> Step prompt for /component-builder, sub-steps 3.1 to 3.3 (SK1; where this file and the spec disagree, the spec
> wins and this file is fixed). Code word for this step: `{{CODE}}`. This step's output file: `{{OUT}}`.

You do this yourself, in your own turns. No question goes to the person here: anything found that is theirs waits
for check-in 1. `<OUT>` is the folder holding `{{OUT}}`; `<DESIGN>`, `<SKILL>`, `<PLUGIN>` are literal full paths.

First: `bash <PLUGIN>/system/tools/skill_hud.sh set 'Component Builder · Step 3 of 5, Bite · drafting the top two levels'`
and tell them they may leave; no time estimate.

If this step was re-opened by their `/back` (a redo): read the newest entries of `feedback.md`, apply their words
to what the run is given, and run `python3 <SKILL>/scripts/tests/stubs/settled_guard.py --design "<DESIGN>"` first.

## 3.1 The design run (a stand-in in this build)
`python3 <SKILL>/scripts/tests/stub_run.py --design "<DESIGN>" --run bite --outcome page-ready`
(the outcome is `page-ready` unless the person running this test named another). Keep the JSON line it prints: its
`outcome` and `run` name the run folder `<DESIGN>/runs/<run>/`. A stop for a clash with their frame is an
`unfinished` outcome.

## 3.2 The page
Read the outcome from that line, not from memory. `page-ready` → an ordinary page. `unfinished` or
`could-not-decide` → the page's FIRST line is `UNFINISHED`, followed by the open list from the run's `open.md` and
the choices "go on from where it stopped" or "redo this run". Never show either as a success. Then
`python3 <SKILL>/scripts/tests/stubs/sk3_questions.py --design "<DESIGN>"` writes all of check-in 1's questions in
advance, and you write `<DESIGN>/page-checkin-1.md` in the shared page shape (stand-ins: the page says so).

## 3.3 Release
Both page readers read the page and every waiting question (`briefs/claims-reader.md`, `briefs/cold-reader.md`),
then `gate.md`, then
`python3 <SKILL>/scripts/send_gate.py --page "<DESIGN>/page-checkin-1.md" --gate "<DESIGN>/gate.md" --pass "<OUT>/gate-bite.pass"` (a pass of its own: the check-in step must run the gate again itself to write the `gate-4.pass` its `/next` needs)
Re-run it after EVERY later edit of the page.

## Finish
Write `{{OUT}}`: a line `## Bite record`, the outcome and run folder in two or three sentences, and on its own line
`Code word: {{CODE}}`. Then, as its own Bash call with nothing chained after it:
`python3 <PLUGIN>/system/parts/stage_runner.py advance --workdir "<DESIGN>"`
If it refuses, fix what it names and run it again. If it says another window took over, stop working on this run.
The step is done when a checked page waits for them, or a page marked UNFINISHED does.

⛔ `/next` and `/back` are not skills: they are the commands the shared step runner writes when a run starts.
