# Step 3 of 5 — Bite: check-in 1 (runner step {{N}} of {{TOTAL}})

> Step prompt for /component-builder, sub-steps 4.1 to 4.4 (SK1; where this file and the spec disagree, the spec
> wins and this file is fixed). Code word for this step: `{{CODE}}`. This step's output file: `{{OUT}}`.

Their page is `<DESIGN>/page-checkin-1.md`. `<OUT>` is the folder holding `{{OUT}}`; `<DESIGN>`, `<SKILL>`,
`<PLUGIN>` are literal full paths. SKILL.md's "Every stop's page" and "Releasing a page" hold.

## Who and how
Treat them as new: step 3 of 5, the top two levels are drafted and checked, nothing is built. Their role: the
judge of the shape. You lead with verdicts and guesses; they confirm or correct. Question blocks carry
**Recommendation** and **Load-bearing**. Turns end: "Keep discussing this round, or ready to move on?
`/next` · `/back`".

## Before showing
1. **4.1.** `bash <PLUGIN>/system/tools/skill_hud.sh set 'Component Builder · Step 3 of 5, Bite · read your page'`
   and the computer notice (SKILL.md).
2. Check the gate again:
   `python3 <SKILL>/scripts/send_gate.py --page "<DESIGN>/page-checkin-1.md" --gate "<DESIGN>/gate.md" --pass "<OUT>/gate-4.pass"`
   On FAIL, release the page again before they see it.

## The talk
3. **4.2.** They may talk as long as they want and ask their own questions. Show first the highlights of the run and
   its audit, then ask whether they are ready for the questions; then the main question ("is this the shape you
   want?") and two questions, each a short briefing rebuilt from its whole history, leaning to the recent.
4. **4.3.** Write each answer to `feedback.md` at once, with its own line `<question id>: <words>` and one
   `<item id>: <words>` line for EVERY id on the question's `settles:` line in `questions.md`. Mark each line: their
   own words are written as they said them; for each line accepted under an "approve all", the whole text after the
   colon is `accepted with approve all` (one line per id accepted, nothing added). "approve all" never answers an
   item always theirs. Then `guess-ledger.tsv`; rejected things to `bad-examples.md`. Then write `<DESIGN>/answers-round.md`
   (`<question id>: <their words>` lines, the form the round regeneration reads) and run
   `python3 <SKILL>/scripts/tests/stubs/sk3_regen.py --design "<DESIGN>" --answers "<DESIGN>/answers-round.md"`
5. **4.4.** Show the next two questions; answered ones drop out. A question marked CHANGED is re-read by both page
   readers first; tell them on the status line that you are re-checking it. Go on until they stop or nothing
   waiting would still change the shape.

After ANY edit of the page, release it again (readers, `gate.md`, `send_gate.py`).

## Their call: `go on | go on from where it stopped | redo this run | none-of-these`
Write the call, with their words beside it, to `<DESIGN>/run-log.md`. `none-of-these`: stay, ask again in your own
words.
- **go on:** write `{{OUT}}` (below), show the closing screen (they may leave; the meal runs on its own to the end;
  a notice will come; what the final page unlocks), and ask them to type `/next`.
- **go on from where it stopped** (only after an unfinished run): take the phase the stopped run reached, from
  `<DESIGN>/runs/<run>/progress/state.json` (`reached`), then
  `python3 <SKILL>/scripts/tests/stub_run.py --design "<DESIGN>" --run bite --outcome page-ready --resume <phase>`
  Bring its outcome back to the page: rewrite `page-checkin-1.md` from that run (first line `UNFINISHED` only if
  the new outcome is not `page-ready`), what changed in bold, release it again, and show it. You stay at this stop.
- **redo this run:** their words are in `feedback.md`; ask them to type `/back` once, which re-opens the bite. Say
  why they are seeing it again when it returns.

## The record
Write `{{OUT}}`: a line `## Check-in record`, their call and what changed in two or three sentences, and on its own
line `Code word: {{CODE}}`. `/next` checks it and `gate-4.pass`. Only their typed `/next` moves this step; never
write a pass file yourself. The step is done when they know the shape and have answered what only they could.

⛔ `/next` and `/back` are not skills: they are the commands the shared step runner writes when a run starts.
