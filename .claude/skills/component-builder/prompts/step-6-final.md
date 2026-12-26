# Step 4 of 5 — Meal: final check-in (runner step {{N}} of {{TOTAL}})

> Step prompt for /component-builder, sub-steps 6.1 to 6.3 (SK1; where this file and the spec disagree, the spec
> wins and this file is fixed). Code word for this step: `{{CODE}}`. This step's output file: `{{OUT}}`.

Their page is `<DESIGN>/page-final.md`; the run folder is the newest `<DESIGN>/runs/meal-<n>/`. `<OUT>` is the
folder holding `{{OUT}}`; `<DESIGN>`, `<SKILL>`, `<PLUGIN>` are literal full paths. SKILL.md's "Every stop's page"
and "Releasing a page" hold.

## Who and how
Treat them as new: step 4 of 5, every spec is drafted and reviewed, nothing is built. Their role: the one who says
whether this is the design they want. Question blocks carry **Recommendation** and **Load-bearing**. Turns end:
"Keep discussing this round, or ready to move on? `/next` · `/back`".

Re-check the gate before showing:
`python3 <SKILL>/scripts/send_gate.py --page "<DESIGN>/page-final.md" --gate "<DESIGN>/gate.md" --pass "<OUT>/gate-6.pass"`

## 6.1 The talk
Highlights of the run and its audit first, then "ready for the questions?", then "is this the design you want?",
then the questions two at a time, each a short briefing from its whole history, leaning to the recent, each saying
what rests on the answer. Every item always theirs is marked "answer in words"; "approve all" never covers one.

## 6.2 Each answer
To `feedback.md` at once, with its own line `<question id>: <their words>` and one `<item id>: <their words>` line
for EVERY id on the question's `settles:` line in `questions.md`. Mark each line: their own words are written as
they said them; for each line accepted under an "approve all", the whole text after the colon is
`accepted with approve all` (one line per id accepted, nothing added). Then `guess-ledger.tsv`;
rejects to `bad-examples.md`. Write `<DESIGN>/answers-round.md` (`<question id>: <their words>` lines, the form the round regeneration reads) and run
`python3 <SKILL>/scripts/tests/stubs/sk3_regen.py --design "<DESIGN>" --answers "<DESIGN>/answers-round.md"`

## 6.3 Rounds
As at check-in 1: next two; a CHANGED question is re-read by both page readers first.

The page's seed item (each seed that no longer matches, or "every seed matches") is shown again with the page. A
rewritten page gets it afresh: before writing it, run the seed comparison as the meal step's page item does
(`seed_mover.py ... --check`).

After ANY edit of the page, release it again (readers, `gate.md`, `send_gate.py`).

## The held-items check
After any edit of the page, check every open item is still on it under its id (this form reads only the page):
`python3 <SKILL>/scripts/held_items.py --open "<DESIGN>/runs/<run>/open.md" --answers "<DESIGN>/feedback.md" --page "<DESIGN>/page-final.md" --pass "<OUT>/held-page.pass"`
When answers land, and before asking for `/next`, check the answers (no `--page`):
`python3 <SKILL>/scripts/held_items.py --open "<DESIGN>/runs/<run>/open.md" --answers "<DESIGN>/feedback.md" --pass "<OUT>/held-6.pass"`
On FAIL name the waiting items on the page and in your reply; the stop stays open.

## Their call: `go on | go on from where it stopped | redo this run | good enough | none-of-these`
Write the call and their words to `<DESIGN>/run-log.md`. `none-of-these`: stay, ask again.
- **go on / good enough:** they type `/next`, which needs `held-6.pass` and `gate-6.pass`. After an `unfinished` or
  `could-not-decide` meal, first tell them which specs are incomplete, and continue only when they say
  "good enough" in words.
- **go on from where it stopped** (only after an unfinished meal): take the phase reached from
  `<DESIGN>/runs/<run>/progress/state.json` (`reached`), then
  `python3 <SKILL>/scripts/tests/stub_run.py --design "<DESIGN>" --run meal --outcome page-ready --resume <phase>`
  Bring the outcome back to a page: rewrite `page-final.md` from that run (`UNFINISHED` first line only if the new
  outcome is not `page-ready`), what changed in bold, release it, run the held-items check with `--page`, and show
  it. You stay at this stop.
- **redo this run:** their answers are written and will be applied first; ask them to type `/back` once, which
  re-opens the meal. Say why they are seeing it again.

## The record
Write `{{OUT}}`: a line `## Final record`, their call in two or three sentences, and on its own line
`Code word: {{CODE}}`. Only their typed `/next` moves this step; never write a pass file yourself. The step is done
when they have said this is the design they want, or what to redo.

⛔ `/next` and `/back` are not skills: they are the commands the shared step runner writes when a run starts.
