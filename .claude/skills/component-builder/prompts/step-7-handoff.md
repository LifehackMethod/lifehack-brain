# Step 5 of 5 — Hand-off (runner step {{N}} of {{TOTAL}}, runs alone)

> Step prompt for /component-builder, sub-steps 7.1 to 7.6 (SK1; where this file and the spec disagree, the spec
> wins and this file is fixed). Code word for this step: `{{CODE}}`. This step's output file: `{{OUT}}`.

You run this yourself. First tell them on a closing screen that they may leave: their answers are being applied and
checked, and a notice will come if anything needs them. `<OUT>` is the folder holding `{{OUT}}`; `<DESIGN>`,
`<SKILL>`, `<PLUGIN>` are literal full paths.

`bash <PLUGIN>/system/tools/skill_hud.sh set 'Component Builder · Step 5 of 5, Hand-off · applying your answers'`

## 7.1 Held items
`python3 <SKILL>/scripts/held_items.py --open "<DESIGN>/runs/<meal run>/open.md" --answers "<DESIGN>/feedback.md" --pass "<OUT>/held-7.pass"`
On FAIL do not go on: tell them which items wait and ask them to type `/back` once.

## 7.2 Redraft (a stand-in in this build)
`python3 <SKILL>/scripts/tests/stub_run.py --design "<DESIGN>" --run redraft --outcome redrafted`
(another outcome only if the person running this test named one). The redraft applies their final answers and ruled
lines and redrafts exactly the lines in `redraft-list.md`. `unfinished` or `could-not-decide` → a page marked
UNFINISHED (7.3's failure path).

## 7.3 The one re-check, by a non-author
Launch `briefs/recheck.md` (tier and agent type from `recipe.py get recheck`) on the applied answers, ruled lines and
redrafted lines; write its lines into `<DESIGN>/runs/<redraft run>/recheck-final.md`. On a FAIL: fix and re-check once
more. If it fails twice, or the guard finds a break: nothing is carried or copied. Write a page marked UNFINISHED that
names what failed and asks only what is theirs, release it (readers, `gate.md`, `send_gate.py` with
`--pass "<OUT>/gate-6.pass"`), show it, give the notice, and ask them to type `/back` once to re-open the final
check-in. Do not advance.

## 7.4 Seeds (only on a PASS in `recheck-final.md`)
Carry the answers into the seeds on `<DESIGN>/component.md`, then
`python3 <SKILL>/scripts/seed_mover.py --component "<DESIGN>/component.md" --specs "<DESIGN>/specs" --list "<DESIGN>/seed-copies.md" --pass "<OUT>/seeds.pass"`
The component spec holds, under a heading "The parts and their seeds", one block per part: `**1. <part>**` with its
spec file named as ``Spec: `<file>` `` and, under a line `Its seed`, six bullets. Each part's spec needs a line
starting `**The seed**`. The mover writes the copy list first and fails on any copy that is not word for word; never
retype a seed. If it cannot run (no component spec or specs), say so plainly; the run does not advance and you never
write the pass file. `--check` added to the same command only re-reads the copies.
Then `python3 <SKILL>/scripts/tests/stubs/settled_guard.py --design "<DESIGN>"` and
`python3 <SKILL>/scripts/tests/stubs/result_checker.py --design "<DESIGN>"`; their failures are listed at 7.6.

## 7.5 The package
Write `<DESIGN>/handoff.md` listing: the component spec, every spec, the shared page, `frame.md`, `feedback.md`,
`decisions.md`, the register, `open.md`, the open guesses, the measurable success criteria from the component spec,
and telemetry: a simple usage record on the person's own local drive (which skill ran, when, which steps finished or
failed, whether its success check passed; never their content). Nothing is sent anywhere.

## 7.6 Done screen (not a stop)
Where the drafts are, anything that failed, what their last answers changed. Then the status note:
`python3 <PLUGIN>/system/tools/emit_status.py --desk component-builder --pulse-job component-builder --stale-after-s 2592000 --status OK --summary "drafts handed to planning" --out "<brain>/status/component-builder.json"`
(`--status NEEDS_REVIEW` if anything failed), `bash <PLUGIN>/system/tools/skill_hud.sh clear`, and the computer notice.

## Finish
Write `{{OUT}}`: a line `## Hand-off record`, what was handed off and where, and on its own line `Code word: {{CODE}}`.
Then, as its own Bash call with nothing chained after it:
`python3 <PLUGIN>/system/parts/stage_runner.py advance --workdir "<DESIGN>"`
The step is done when the drafts are with planning and they know where they are.

⛔ `/next` and `/back` are not skills: they are the commands the shared step runner writes when a run starts.
