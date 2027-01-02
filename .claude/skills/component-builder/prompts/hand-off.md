# Step {{ID}} ({{N}} of {{TOTAL}}, {{MODE}}): the hand-off

Code word for this step: `{{CODE}}`. If this text looks cut off, read the whole step prompt from this run's folder
before doing anything.

Marks: 🤖 this session (you) · 🙋 the person.

⛔ `/next` is not a skill folder, so there is nothing to find: a command the shared step runner writes when a run starts.

⛔ `/back` is not a skill folder either: the same runner writes it.

## Read

- <the plugin root> is the folder that holds `system/`; this skill's folder is `<the plugin root>/.claude/skills/component-builder`.
- The run folder is this run's own folder, the one that holds `out/` (so {{OUT}} is inside it): every file this step names lives there.
- {{PREV}} (the verdict) and `out/draft.md` (Drafted): what exists now. Why: the person is told exactly what was made
  and what was not.
- `out/pieces.md` (Held for him): what is still theirs to settle. Why: nothing that is theirs is settled without them.
- `system/tools/review_lane/README.md` (When it runs, and where): the review lane. Why: the family goes to the canon
  review in a fresh window, and the person needs the exact thing to paste.
- `system/templates/skill-spec-form/house-style.md` (Screen B, leader mode). Why: the person is no longer doing the
  work; the screen says what happens next and what they do now.

## Do not load

- The drafted folders' contents. Why: the review reads them in a fresh context (M7); this window drafted them, so
  it is the wrong reader to judge them.

## Do

1. **Make the review bundle.** Run
   `python3 <the plugin root>/system/parts/drafting/draft.py bundle <the run folder>/family --to <the run folder>/review-bundle.json`,
   adding `--findings-seen <the run folder>/findings-seen.json` in a migration, and `--personal-code <folder>` when
   `jobs-seen.json` records a `personal_code`. It lists every drafted folder with its
   fingerprint (review hash), the parent frame, the decision set, the desk shape and jobs, and every finding's fate
   with the finding's own text and report, so the review can check each fate against what was found.
2. **Reset the person, then the screen.** Screen B of the house style (leader mode): `# 🧩 Component Builder`,
   "**You're on step {{N}} of {{TOTAL}}: the hand-off.** You've done the hard part. Here's what happens from here.",
   the 👉 line. Then:
   - **What you've made:** the family's pieces, one plain line each, all drafted and checked by code; plainly, what
     does NOT exist yet: no drafted piece is reviewed, built or switched on.
   - **What happens next:** (1) **A fresh window** runs the canon review on the bundle (it never reads this
     conversation); (2) **`/autoplan`** turns the reviewed family into a plan; (3) **the plan runner** builds it;
     (4) in a migration, **you** use the new version for real with observation on, and it is measured against the
     baseline. The drafted desk (its card, purpose and open loops) still goes through the desk door's checks when it
     is filed. For each job, say its state as {{PREV}} `## Family checks` reads it now (its `ON now` or `OFF now`
     line, never a fixed sentence; a job whose line says `STATE NOT READ` has its state unknown, and nothing is
     proposed for it), and for each job whose line carries "PROPOSED, pending his yes", say plainly that
     switching it off is waiting for their yes and is their own act (this skill switches nothing), and that it keeps
     running until they do. Also list each such proposal under `## Held for you`. The drafted routines wait for the
     job door's check and their own switch-on.
   - **What you do now:** the exact line to paste into a NEW window: "Run the review lane on the family bundle
     <the run folder>/review-bundle.json: follow system/tools/review_lane/README.md for each folder it lists, lane
     as the rule sheet says; this window did not draft it."
   - Only when something is really still theirs (from `## Held for him`, or a part drafted as new and unapproved):
     one line each, "<the question>?", with *Recommendation:* · *Confidence:* · *Load-bearing:*.
3. Close with: "Type `/next` to hand it over, or `/back` if you want to change something."

Slots: audience and role: the person, no longer doing the work · screen: Screen B (leader mode), title
`# 🧩 Component Builder` · valid responses: hand-over | change | none-of-these; none-of-these never moves the run ·
nevers: never run the review in this window; never say anything is reviewed, built or live; never switch a job on
or off, and never say a job is off when its line says it is on ·
emoji: 🧩 on the title line only.

## Write

Keep `{{OUT}}` current. Headings, each at the very start of its own line, in this order: `## What was drafted`
(each part, its folder and its stamp status), `## Held for you` (every open item of theirs with its recommendation,
or `None.`), `## Review hand-off` (the bundle path, the line to paste, and that the review runs in a fresh window).
At least 60 words in all. End with the line `Code word: {{CODE}}`.

## Check

- The runner reads the three headings, counts at least 60 words, checks the code word, and checks that
  `review-bundle.json` exists.
- The person's own `/next` is the judgment: they hand it over only when the page is right.
