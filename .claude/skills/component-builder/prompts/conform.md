# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): the conform check

Code word for this step: `{{CODE}}`. If this text looks cut off, read the whole step prompt from this run's folder
before doing anything.

Marks: 🤖 this session (you).

⛔ `/back` is not a skill folder, so there is nothing to find: a command the shared step runner writes when a run starts.

## Read

- <the plugin root> is the folder that holds `system/`; this skill's folder is `<the plugin root>/.claude/skills/component-builder`.
- The run folder is this run's own folder, the one that holds `out/` (so {{OUT}} is inside it): every file this step names lives there.
- `scripts/finish_check.py` (its header): the one tool this step runs. Why: code decides whether the family is
  finished, never your word.
- {{PREV}} (Drafted): where the family was drafted.

## Do not load

- The drafted parts' files, unless the check fails and names one. Why: the verdict is code's; read only what it
  names, to fix it.

## Do

🤖 This step runs alone. One status line: "I'm checking every drafted piece against the shared rules."

1. Run `python3 <this skill's folder>/scripts/finish_check.py --out {{OUT}} --code-word {{CODE}}`. It runs
   the engine's family check (the shared conform check on every part, the parent frame, every finding's fate line)
   and, in a migration, proves every open finding seen at intake came in with a fate.
2. **PASS:** run the runner's `advance`.
3. **FAIL:** read the failures it names. Fix the cause in `decisions.json` (never by editing a drafted folder by
   hand: the folder is redrafted from the decisions, so a hand edit would be lost and would be one fact in two
   places). Move the failed family aside to `family.failed-<n>` (never delete it), redraft with
   `python3 <the plugin root>/system/parts/drafting/draft.py draft <the run folder>/decisions.json --out <the run folder>/family`
   (with `--personal-code <folder>` when `jobs-seen.json` records a `personal_code`), and
   run the check again. A `state not read` failure is not fixed in `decisions.json` and never by editing a job list:
   tell the person which job's state could not be read and why, in plain words, and stop. At most two fix rounds. If it still fails, stop and tell the person in plain words what is
   wrong and that the family is not finished; they may type `/back`.

Slots: audience and role: nobody is asked; one status line · screen: none · valid responses: none-of-these (nothing
is asked) · nevers: never call the family finished on a FAIL; never edit a `.stamp.json`; never weaken a check to make
it pass · emoji: none.

## Write

Only the script writes `{{OUT}}`: its first line `VERDICT: PASS` or `VERDICT: FAIL`, then `## Conform`, `## Family
checks`, `## Findings fates`, at least 20 words, and the line `Code word: {{CODE}}`.

## Check

- The runner reads the three headings, counts at least 20 words and checks the code word.
- The runner's `forbid` check (the shared part `system/parts/forbidden_content.py`) refuses the step while the first
  line says `VERDICT: FAIL`: the builder cannot finish on a failure.
