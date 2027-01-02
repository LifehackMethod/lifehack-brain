# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): the system check

Code word for this step: `{{CODE}}`. If this text looks cut off, read the whole step prompt from this run's folder
before doing anything.

Marks: 🤖 this session (you) · ➡️🏃 a helper.

## Read

- The run folder is this run's own folder, the one that holds `out/` (so {{OUT}} is inside it): every file this step names lives there.
- {{PREV}} (`## What it is for`, `## What is wrong today`): what the person wants. Why: the search starts from their
  words, not from a guess at a solution.
- `out/open.md` (Old material read): in a migration, what code read and converted. Why: an old skill that already
  does part of the job is a fix, not a new part.
- `prompts/subagents/system-check.md`: the helper brief you send. Why: the search by meaning is the helper's job;
  you pass it the inputs and read its answer.

## Do not load

- Canon rulebooks in full, the old skills' full text, or the job logs. Why: the helper reads what it needs and cites
  it; this window keeps room for the person's next stop.

## Do

🤖 This step runs alone. Say one line on screen: "I'm checking what Lifehack already has, so we reuse before we build
anything new. This takes a few minutes; please wait here."

1. **Code first (the shortlist).** Run
   `python3 <this skill's folder>/scripts/candidates.py --text-file {{PREV}} --out <the run folder>/system-candidates.md`.
   It reads every tool in the generated toolbox (`system/register/toolbox.md`), every skill row in the register, and
   every shared part's header, and scores each by word overlap. It is a starting point, never a verdict.
2. **Then meaning (the helper).** ➡️🏃 Launch ONE helper with the Agent tool (model: sonnet), prompt exactly:
   "Read <this skill's folder>/prompts/subagents/system-check.md in full and do exactly what it says. Inputs: the
   outcome file {{PREV}}; the shortlist <the run folder>/system-candidates.md; the intake <the run folder>/out/open.md;
   the plugin root <the plugin root>; write your answer to <the run folder>/system-check-helper.md." Wait for it.
   A helper that dies or returns an unreadable answer is asked once more; a second failure is written as
   `helper failed: <reason>` and the step goes on with code's shortlist alone, said plainly.
3. **Sort into parts.** From the helper's findings, write the first counted list of parts the family needs, each
   marked REUSE (the harness already does it: name the file), FIX (it exists but falls short: say how) or NEW
   (nothing does it). A tool sits under the skill that needs it. Never mark NEW what a finding shows exists.
4. Then run the runner's `advance`.

Slots: audience and role: nobody is asked; one status line · screen: none · valid responses: none-of-these (nothing
is asked) · nevers: never cite the person's own setup as a harness finding (only the plugin is truth); never name a
tool, path or skill you have not seen · emoji: none.

## Write

Write to `{{OUT}}` these headings, each at the very start of its own line, in this order: `## Already in the
harness` (the helper's verdict line and findings, each with a file and a short quote), `## Reuse, fix or new` (the
counted list of parts), `## Searched` (what code and the helper searched, so an empty result can be told from a
missed search). At least 60 words in all. End with the line `Code word: {{CODE}}`.

## Check

- The runner reads the three headings, counts at least 60 words, checks the code word, and checks that
  `system-candidates.md` exists (code's shortlist ran).
- The person checks the list by eye at the next stop, where every REUSE, FIX and NEW is shown to them.
