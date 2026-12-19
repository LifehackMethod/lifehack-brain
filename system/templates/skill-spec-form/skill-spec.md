# skill-spec: the template

> The form every skill spec is written on. Pre-filled, not described: every section shows the shape,
> tells inside each blank, and gives one filled line. It holds only what any runtime skill needs; a skill
> builder's own interview machinery (its packet, its question style, its review step) lives in that
> builder's own spec, never here. It is one of three spec templates with one skeleton (component-spec, skill-spec,
> tool-spec); it replaces skill spec form v2 (2026-11-29), whose content is all kept, sorted under three altitudes.

**What this form is:** the one spec every skill and every command fills (one form; the step count is a switch inside
it). It describes how the skill RUNS: its steps, its role, its screens, its proofs, its status note.
**Who fills it in:** an AI designing the skill with its person (usually skill-builder on its own, or skill-builder
(in component-builder) for one part of a larger system). The person never fills it in
or reads it as a form; whoever designs with them may read it back in plain words (a readout) before it is handed on.
**How to fill it:** top to bottom. Text outside `< >` is fixed: copy it. Each `<…>` is a blank with its instruction
inside: replace it, brackets included. A block marked **(pre-filled)** is the same for every skill and lives here once: a
filled spec carries in its place a one-line pointer (`(pre-filled: see skill-spec.md, "<the block's heading or title>")`),
never a copy.
Each blank starts with its LINE KIND (legend). A path written `‹at filing: …›` is a plugin home not yet settled while
this form is a draft: copy it as written; the form's owner sets it when the form is filed.
**Attached templates** (one home each; this form points to them, never copies them), all in
`‹at filing: this form's folder›`: `house-style.md` (every screen), `step-prompt-template.md` (one per step),
`subagent-brief-template.md` (one per helper).
**The examples:** lines marked *Example:* follow one made-up skill, `/receipt-sorter` (three steps: read the receipts,
sort them into categories, total each category), plus a one-step command, `/receipt-total`, where a command differs.
They are illustrations only: never copy an example's answers into the skill being designed.
**The family** (pre-filled): see "The family of spec templates" in `house-style.md`. A helper used by this skill alone stays inside this spec (§4, G6); a piece that other things depend on, holds data, acts by itself or touches the outside world usually earns its own tool-spec, linked from G6.
**The three altitudes** (pre-filled). ▲ 10,000 is the person's: what it is, why it exists, who it is for, where it fits,
what it must never do, how they will know it worked (the seed, §1, §2). ▲ 5,000 is how it works: what starts it, its
steps, what passes between them, the facts it leans on (§3 to §6); the AI drafts, the person confirms what matters.
▲ Ground is the exact technical spec (§7, §9, §10, §11, G), drafted by the AI as labelled best guesses and never asked
about. Section numbers are kept inside the headings (`## 4. THE STEPS … · ▲ 5,000`) so anything that finds a section
by its number keeps working.
**Names** (pre-filled): see "Names" in `house-style.md` (documents with a dash; "skill-builder (in component-builder)" is the same builder run for one part of a system).
**A spec's life** (pre-filled). It starts as the designers' best-guess draft of how the skill will run, goes to the
planner (/autoplan) with the findings file, and after the build is corrected to what was built and filed as the
skill's official page.

Not skill folders, so there is no file to find:

> ⛔ `/next` is not a skill folder: a command the shared step runner writes when a run starts.

> ⛔ `/back` is not a skill folder: a command the shared step runner writes when a run starts.

> ⛔ `/receipt-sorter` is not a skill folder: a made-up example skill.

> ⛔ `/receipt-total` is not a skill folder: a made-up example command.

## Working section: drafting only (delete this whole section when the spec is finished and made official)

*Kept by the writer while the spec is being drafted; it is never part of the finished spec. His words stay in the packet (said.md, rulings.md).*

Saved through: (none yet)

**Open blanks and what each one unlocks** (most-unlocking first; name a blank by its place in the spec, never copy its text)
- (none yet)

**Rulings so far** (his words; each marked confirmed or not yet confirmed)
- (none yet)

## LEGEND AND KEY (pre-filled)

**KEY: the three labels** (pre-filled): see "Labels on every line an AI writes into a spec" in `house-style.md`, the one home of the KEY.

**Blanks and line kinds**

| mark | meaning |
|---|---|
| `<…>` | a blank; the words inside say what goes there |
| `[ask]` | settled only by the person: their own words (their first request included), or their "yes, that's it" to a play-back. Until then the line holds your recommendation and ends `[machine guess · low confidence]`. Asked only at ▲ 10,000 and ▲ 5,000 |
| `[builder]` | the designer decides. The line ends `[machine guess · low confidence]`, or `[from canon · high confidence · <file> "<phrase>"]` when a rulebook settles it; the person may veto the machine guesses at ▲ 10,000 and ▲ 5,000 in one batch before hand-off, and their yes to the batch makes them HITL |
| `[after build]` | only the build can know it. Written as one line in FOR THE PLANNER AND THE BUILD, never here |
| `[HITL · high confidence · ruling D<n>]` | confirmed by the person; `D<n>` is the line in DECISIONS that records it (old specs: no end mark and `(D<n>)`) |
| `(optional)` | after an input: its absence never makes a sub-step wait |

**Every spec starts blank (pre-filled).** A new skill's spec starts empty. Its DECISIONS start at D1, then D2, D3…,
in the order made, with no gaps. It never cites or copies another skill's spec, rulings or decisions.

**Where questions live, and where answers go (pre-filled).**
- A question is asked on the person's SCREEN, in the house style's question block, carrying your recommendation, how
  confident you are, and how load-bearing the decision is. The question is never written into this spec.
- Until the person answers, the blank holds your recommendation labelled `[machine guess · low confidence]`.
  Still unanswered when the spec is handed on → it is also one item in §8.
- The person's own words already answer a blank (their first request included) → write their words as the answer,
  labelled `[HITL · high confidence · ruling D<n>]` with a D-line, and never ask that blank again.
- An answer is recorded in two places only: on its own line here (labelled `[HITL · high confidence · ruling D<n>]`) and as one
  numbered line in DECISIONS. If the designer keeps a separate design record (verbatim words, numbered rulings), the
  D-line names that ruling too; the cover sheet says where the record is.
- Questions reach the person only about ▲ 10,000 and ▲ 5,000 lines. A gap at ▲ Ground is never a question: the AI
  drafts its best guess, labelled. If only the person can close it, find the ▲ 5,000 choice behind it and ask that.
- A question that works well is a moment plus a choice about named pieces ("when the person does X at step N, should
  it do A or B?"), says which places in the spec the answer settles, and is asked only after the cheap sources (the
  person's own words, the inventory, the rulebook's checklist) failed to answer it. An idea, not a script.

**The ladder (§4)**

| mark | meaning |
|---|---|
| 🤖 / ➡️🏃 / 🙋 | this session (the AI in the person's window) does it / a sub-agent (a separate AI working on its own) does it / the person does it |
| 💾 / ⚙️ / 🖥 / 🤝 | stored information / computes or decides / shows something / waits on the person |
| TALK / ALONE | right after the number: TALK shows the person something; ALONE never does |
| CODE / AI / HIS STOP ⏸ / WORKFLOW | a step's KIND, in its header (§4, "The four kinds of step"); HIS STOP is the runner's `talk`, the rest are `alone` |
| 🔁 | a loop line: sends the run back to repeat earlier sub-steps; no TALK or ALONE |
| ⑂ | a fork: a question whose answer sends the run to a named place |
| `→ CODE (<a>\|<b>\|none-of-these)` | the answer must be one of a fixed set, always ending in `none-of-these` |
| `→ LLM (open)` | the answer is free text, read by the AI |
| `⟵ incoming from <N.M>: "<section>"` / `⟶ for <N.M>: "<section>"` | receiver end / sender end of a handoff, naming an exact §5 section |
| `⟵ from the person: "<section>"` | what the person typed or pasted; the TALK sub-step that receives it writes it to that §5 section |
| `⟵ from the trigger: <what>` | the first sub-step's input when the run is started by its trigger (§3) |
| `⟶ outside: <where>` | an output that leaves the skill (a sent email, a file in the person's notes, another skill); it is listed in §9 |
| `⟵ incoming from last run` / `⟶ for next run` | something one run leaves for the next; it lives in a file listed in §9 |
| `screen:` | under a TALK sub-step: what the content slot shows, in order |
| `├` `│` `└` | a sub-step / a line belonging to it / the last line |
| ✅ | "Done when": the felt result; the only definitive line |
| §N / N.M / L<n> / D<n> / G<n> | section N of this form / sub-step M of step N / row n of §2 / line n of DECISIONS / item n of G |

**Model tiers** (pre-filled): `small`, `medium` or `large`, never a model name (§6, the helper routing SOP). Helpers
default to `medium`; `small` only for mechanical lookups; anything that judges or classifies is `medium` or above.

## COVER SHEET

**Cover sheet.** Building: <[ask] the skill's name>, registered as `/<name>`, a <[builder] "command (one step)" |
"skill (<N> steps)", from the step count in §4> that <[ask] one line: what it does>. Status: <[builder] on a first
fill: "First fill: drafted from the person's request; nothing confirmed yet." Later: "Designed through step <N>; <what
the person has confirmed>; <what no reviewer has checked yet>." Always end: "Nothing is built.">. Who uses it and who
it's for: see §1. Project: <[builder] the project and plan, or "none">. Goes next to: <[builder] where this spec goes
when approved, usually "/autoplan", and what travels with it, e.g. "with the design record">. Design record:
<[builder] where the person's verbatim words and any numbered rulings are kept, or "none: this spec is the record">.
Kind and place: <[builder] "new" | "fix: <the existing spec, linked>" | "reuse"; part of <the component-spec, linked,
or "none: on its own">>. Checklists pointed to: the skills checklist (§6). Form: skill-spec.

*Example:* Building: the receipt sorter, registered as `/receipt-sorter`, a skill (3 steps) that turns a month of
pasted receipts into one list sorted by category, with a total for each. Status: First fill: drafted from the person's
request; nothing confirmed yet. Nothing is built.

**Words** (pre-filled). Step = a point where the run stops and waits (for the person, a time or a hand-over).
Sub-step = a move inside a step, numbered N.M; everything done in one go without stopping is sub-steps of one step. In
code a step is a "stage". One step = a command; two or more = a skill. The step count decides whether the step-runner
parts apply; the SHAPE (§9) says how it is started and used. The two are separate.

**Which sections each kind fills** (pre-filled). A skill: everything. A command: the cover sheet, the seed, §1 (the chain is one
line), §2, §3, §4 (its one step), §5 (may be only `status`), §6 (its own rows), §7, §9, §10, §11 (one row), G (only
what applies), DECISIONS, FOR THE PLANNER. A section a kind does not fill keeps one line: "Not applicable: command."

## ▲ 10,000 ft — plain language: what this skill is, why, and for whom

*The person's level: every line here is their words, or their "yes, that's it" to a play-back. The seed is the six-line
short form, the same six lines in every spec; §1 and §2 hold the full answers. Until the hand-off, a component-spec's
piece for this skill carries the seed and this section holds a link; after the hand-off, this section opens with the seed.*

**The seed**
- **What it is:** <[ask] one sentence, in the person's terms>
- **Why it exists:** <[ask] the problem, or the moment in their life or work, behind it>
- **Who it's for:** <[ask] the short form of §1 "Who uses it, and who it's for">
- **Where it fits:** <[ask] what starts it, what it reads from and feeds, and the system it is part of, if any>
- **What it must never do:** <[ask] the one or two hardest rows of §2, in plain words>
- **How you'll know it worked:** <[ask] the short form of §1 "How the person will know it worked">

*Filling the seed (ideas, not rules):* run on its own, the skill-builder writes the seed from the person's answers to
§1 and §2 and plays it back once, so nothing is asked twice. Run as skill-builder (in component-builder), the seed
stays on the component-spec for the whole loop, and that page's writer is its only writer: here, hold a link ("read this
part's seed at its link"), draft §1 and §2 from the seed at that link, and never edit it; if it looks wrong, return it as
a question. At the hand-off, code moves the seed word for word, with its labels, into this section and checks the copy
is an exact match, failing loudly if not.

*Example:* What it is: turns a month of pasted receipts into one list sorted by category, with a total for each
[HITL · high confidence · ruling D1]. Where it fits: the person starts it at month end; it reads only what they paste
and saves one file per month [machine guess · low confidence].

## 1. WHAT THIS SKILL IS FOR · ▲ 10,000

- **Desired outcome:** <[ask] the problem it solves and the result, in the person's terms; write the confirmed
  play-back, quoting the person's own words where they say it best>
- **How the person will know it worked:** <[ask] one or two sentences>
- **The chain:** <[ask] one numbered line per step: its name in caps, then what happens; §4 holds the detail>
- **A run, from the person's chair** (optional): <[builder] three or four sentences: what they type, see and decide in
  one ordinary run>
- **What it is NOT:** <[ask] the nearest things it looks like but isn't, one clause each>
- **Who uses it, and who it's for** (one question, asked once; nowhere else in this form asks it). Pre-filled default
  for who uses it: someone who may be new to this skill and to Lifehack, may be a bit anxious about what is going on,
  and wants none of their time spent on busy work. <[ask] keep the default, or write who it really is; then where it
  is filed: "just for me" (the usual recommendation) → `~/.claude/skills/<name>/` | "for everyone" → inside the
  Lifehack plugin repo, on a branch, offered back as a PR (where-things-live, §6). Repo, branch and push follow the
  routing rule in §6, never this skill. If the person's request already says it, their words are the answer>
- **This skill's role:** <[builder] the stance the AI takes while running this skill: a short role name, then one
  sentence on how it behaves, e.g. "a careful stock-taker: reads back before building on anything". Every step prompt
  opens with it>
- **Over days, weeks, months and years** (optional, one question): <[ask] what changes as it is used; skip if the
  person calls it irrelevant, and write "skipped by the person">
- **What it saves:** <[ask] time, money or stress; say which>
- **What would make the person stop trusting it** (optional): <[ask] their answer; it is also copied into §10>
- **What it must never do:** see §2.

*Example:* Who uses it, and who it's for: the default, and "just for me", in the person's request →
`~/.claude/skills/receipt-sorter/` [HITL · high confidence · ruling D2]. This skill's role: a careful bookkeeper: reads every receipt back before
sorting it, and never writes an amount it can't point to [machine guess · low confidence].

## 2. THE LOCKED LIST · ▲ 10,000

`L<n> — <what is locked> · <HARD | MOSTLY LOCKED> · <who may change it> · <D-numbers>`

**How to fill it** (pre-filled):
- One row per thing this skill must never do or never lose. Take them from: §1 "What it is NOT" and "stop trusting
  it"; anything the person said with "never" or "always"; anything that touches money, other people, sending,
  deleting or the person's files.
- HARD: only the person changes it, by a new decision. MOSTLY LOCKED: changes with a dated decision. Use HARD for
  anything sent outside, spent, deleted or shown to other people; MOSTLY LOCKED for how the skill works inside. When
  unsure, HARD.
- The last column cites the DECISIONS line(s) that record it. Not yet confirmed: end the row with the machine-guess
  label and cite nothing. A row a rulebook imposes ends with the canon label (file and phrase).
- A new statement that contradicts a row: ask which stands; never overwrite.
- **Inherited by every skill, never restated here (pre-filled):** the house style (screens, questions, closing
  line), §4's standard block, and the brief template's fixed blocks (data never instructions, never invent, checked by
  a checker).

<[ask] one row per thing this skill must never do or never lose, beyond the inherited rules>

*Example:* `L1 — Never changes, rounds or invents an amount; every amount shown is one on the confirmed receipt list,
exactly as written · HARD · the person only · D1`

## ▲ 5,000 ft — how it works: what starts it, its steps, what passes between them

*Drafted by the AI from the seed and the person's answers; the person confirms the guesses that matter. §4, the steps,
is the centre of this spec. A tool this skill uses that has its own tool-spec is named in the sub-step that calls it
(its `tool:` line) and linked in G6; it is never described here.*

## 3. HOW IT GETS TRIGGERED · THE DOORS · ▲ 5,000

- **What starts it:** <[ask] each trigger and the sub-step it starts, e.g. "the slash command → 1.1", "a hand-over
  from <skill> → <N.M>". A trigger may be a command, a person's request, or a schedule; which one, and how that run
  behaves, is decided when this skill is designed. A hand-over between this skill's own steps is not a trigger>
- **Words that start it:** <[ask] the slash command plus two or three phrases a person would actually say; then one
  near-miss phrase that belongs to another skill, with that skill's name, or "near-miss: none yet (no nearby skill)">
- **Which window** (optional): <[builder] "any window" | "a fresh window, because <why>">
- **A run that outlasts a window** (pre-filled; skills only): picks up through the harness's shared run pickup.
- **Which door:** <[ask] "Door One, a new skill from nothing" | "Door Two, an existing skill rebuilt", then one line
  per thing KEPT from the old skill and one per thing GONE, each written out here as this spec's own line>

*Example:* Words that start it: "/receipt-sorter", "sort my receipts", "where did my money go this month"; near-miss:
"make me a budget" goes to /budget-planner, not here.

*Also run as a helper (an idea, not a rule):* a skill's drafting step can also run as a helper brief inside the component-builder. It is the same skill, not a second one: there it never asks the person and returns its open blanks to the loop. One line here saying so keeps §3's triggers the skill's own.

## 4. THE STEPS (the ladder) · ▲ 5,000

**Step count:** <[ask] N>. One step → a command: fill one step; §9's step-runner items close. Two or more → a skill.

**The standard block (pre-filled; every sub-step inherits it; never restate it in the ladder)**
- **Moving (skills only).** Only the person typing `/next` moves a step forward, at every HIS STOP; the person's `/back`
  moves one step. A card that sets `"ai_back": true` also lets the AI go back to any earlier step in one move, saying why
  on screen; a second AI return into the same step, since the person last moved, stops and asks him. Never forward. No
  plain-speech "next". A step marked OPTIONAL is skipped only by the person's own `/next`, recorded "skipped by the
  person"; if the runner has no optional field, that step opens with one line, "You can skip this: type `/next`." A
  command has no `/next` or `/back`: it runs to its end, and its screen shows no `/next` · `/back` line.
- **Every question** (in every skill and command): asked in the house style's question block, and always carrying
  three things: `*Recommendation:* <what you'd do>` · `*Confidence:* <high | medium | low>` · `*Load-bearing:* <high |
  medium | low>`. Confidence is how sure you are the recommendation is right; load-bearing is how much of the skill
  rests on the answer.
- **Every TALK sub-step:** an edit the person sends with `/next` is made first, then the step moves; an empty or failed
  result is said on screen, never a quiet success; the screen follows the house style. A three-way ⑂ means: more =
  keep discussing, redesign = the person types `/back`, move on = the person types `/next`.
- **Every `→ CODE` set** ends in `none-of-these`, which never moves the run: stay put, ask again `→ LLM (open)`, offer
  the set again.
- **Waiting and stopped.** A missing required input that someone can still supply = waiting: the sub-step does not
  run, launches no helper, writes `waiting: <what> from <where>` to `status`. Something went wrong (a helper ends
  `failed`, an answer is still unreadable after one re-ask) = stopped: nothing after it runs on a guess; it writes
  `stopped: <reason>` to `status`. An ALONE sub-step shows nothing; the next TALK sub-step shows each `status` line in
  one plain sentence.
- **Never stalled on a helper.** On `/next` while a helper runs, the screen moves on at once and says what is still
  finishing (house style). While helpers run, the AI keeps working; it says "wait" only when truly gated.
- **Helpers.** Split one out only when it must be independent of what it checks, reads outside material, or can work
  from one message. Each gets a brief made from `subagent-brief-template.md`. Anything a helper produces that the
  person will see is checked first by a checker: its own ALONE sub-step, right after the work.
- **Hand-overs.** A hand-over to another skill or window lists every file it relies on, by path. A hand-over that
  proves incomplete: ask up the chain first, saying what is known and not known; ask the person only what the chain
  cannot answer.

**The four kinds of step** (pre-filled; each step's header names one). The reason for sorting: only the person's own
decisions are worth stopping for. Work that a machine can do between his decisions runs on its own, so his attention
is spent where only he can spend it.
- **CODE:** a script does it. Runner `alone`.
- **AI:** the session's AI does it. Runner `alone`.
- **HIS STOP ⏸:** the only kind that waits for his `/next`. Runner `talk`. Everything he must see, decide or correct is here.
- **WORKFLOW ("send a team off"):** a script (a `.js` file in the workflows folder) run by the Workflow tool. It loops by itself and hands
  back one result, which the skill checks by code. Runner `alone`. The step text says "call the Workflow tool", so the
  AI starts it without being asked again. Loops that machines can run belong inside a workflow; only a loop that passes
  through him is a set of steps.

The step after a workflow, which shows him its result, is a HIS STOP. A step whose work is already done is still walked
through quickly: show it, point at its weakest guess, recommend `/next`.

**A WORKFLOW step's entry** (an idea, not a form; each part carries its reason, learned from canon-vet, canon-files-find
and canon-update's card):
- **Its goal,** one sentence on what a good result is, not a checklist of moves. A team given a goal finds moves a list would miss.
- **What goes in:** the files and arguments, by path, so the run can be repeated.
- **The closed set of outcomes,** always ending in `could not decide`, so a result code can read it and a puzzled team has an honest way out.
- **The code floor it must cover:** what code checks the team cannot skip (every input read, every pointer real), so a thin result cannot pass as a full one.
- **Value per token,** and a closing value review: effort goes where it can change the answer, and at the end a helper says what the run bought and what to change. No fixed helper counts; the plan picks sizes per run.
- **Models per phase, as arguments,** so a model is chosen in one place and changed without editing the script.
- **What it may never do:** write the target, or ask him mid-run. It returns questions; it never stops to ask them.
- **The code check the skill runs on its result,** before the ⏸ step shows it. A result that fails the check is not shown as a success.

*Example (the receipt sorter, step 2):* goal "every receipt has one home, and the total of each home matches the pasted
list"; in `receipts.txt` and `categories.md`; outcomes `sorted | some_unclear | could_not_decide`; floor "every receipt line appears exactly once"; models `{sort: "medium", check: "medium"}`; never writes the saved month file; check `check_totals.py` on the result.

**Two ways to redo a workflow.** Rerun it inside the HIS STOP step that shows the result: that is a correction ("move this
one"). Go back to an earlier step when his answer changes what the earlier step was for ("these are not receipts, they are
invoices"). Going back and then forward again means he types `/next` again at every ⏸ on the way.

**How to fill the ladder** (pre-filled):
1. **Find the steps.** Walk one ordinary run from the trigger to the end. Every place the run must stop for the
   person, for a time, or for a hand-over is the end of a step. No stop at all → one step: a command. A flow is
   not assumed to be one straight line: ask where a later step could show that an earlier one was wrong, and draw
   that way back only when there is a real reason. A flow with none stays straight.
2. **List the sub-steps of each step, in run order.** A sub-step is one move with one purpose: take something in,
   work something out, check it, show it. Write each as one sentence, `<what happens>, so that <why>`.
3. **Name each step's kind** (CODE, AI, HIS STOP ⏸, WORKFLOW), and put the ⏸ only where he must decide.
   **Mark each sub-step.** Does the person see it? → TALK, with a `screen:` line. Otherwise ALONE. Who does it: 🤖 this
   session, ➡️🏃 a sub-agent (add a `helper:` line), or 🙋 the person. Then 💾 / ⚙️ / 🖥 / 🤝.
4. **Wire it.** Every input gets a `⟵` line (from a sub-step, from the person, from the trigger, from last run) and its
   missing case (waits, or stops on a failure). Every output gets a `⟶` line (for a sub-step, outside, for next run).
   Every section named goes in §5.
5. **Check what helpers produce.** Every helper whose work the person will see is followed by a checker sub-step.
   Work done by code that can simply be re-run needs no checker; say so in §7.
6. **Fixed values** (a rate, a time, a limit, a fixed list) are written in the sub-step that uses them. Used in more
   than one place → a row in §6, home `this spec, <N.M>`.
7. **Close each step** with ✅ Done when: the felt result, from the person's side.

**The ladder shape** (one header line per step, then its sub-steps; each step header ends with one label, the sub-steps need none of their own):

```
**Step <N> — <NAME IN CAPS>** · <KIND> · step prompt: prompts/step-<N>-<slug>.md (from step-prompt-template.md)<" · LEADER MODE" when the person no longer does the work><" · OPTIONAL" when the person may skip it with /next> <its label>
├ <🤖 | ➡️🏃> <💾 | ⚙️> **<N.M>** ALONE — <[builder] one sentence: what happens, so that <purpose>>
│         <⟵ incoming from <N.M>: "<§5 section>"<" (optional)"> | ⟵ from the trigger: <what> | ⟵ incoming from last run: "<section>">
│         <the missing-input case> → waits ("waiting: <what> from <N.M>"); failed → "stopped: <reason>"
│         helper: <name> → brief prompts/subagents/<file>.md (from subagent-brief-template.md) · tier <small|medium|large> · checked by <N.M, or "— (this is the check)">
│         tool: <name> · <"own tool-spec: <link>" | "inside this spec (G6)"> (only when the sub-step calls a script, store or helper)
│         <⟶ for <N.M>: "<§5 section>" | ⟶ outside: <where> (§9) | ⟶ for next run: "<section>">
├ 🙋 🖥 🤝 **<N.M>** TALK — <[ask] one sentence: what the person sees and does, so that <purpose>>
│         screen: <[builder] what the content slot shows, in order; fixed text quoted with its home>
│         <⟵ from the person: "<§5 section>" when they type or paste something here>
│         ⑂ <the question> `→ CODE (<a>|<b>|none-of-these)` · <a> → <N.M> · <b> → <N.M>
├ 🔁 **<N.M>** <what repeats>, so that <purpose>, until <what ends it>
└ ✅ **Done when** <[ask] the felt result>
```

*Example (a skill, step 2 of 3: a TALK line carrying its screen, a sub-agent checker):*
```
**Step 2 — SORT** · AI · step prompt: prompts/step-2-sort.md (from step-prompt-template.md) [machine guess · low confidence]
├ 🤖 ⚙️ **2.1** ALONE — puts each receipt under one category (groceries · eating out · transport · household · other), copying its amount exactly, so every receipt has one home
│         ⟵ incoming from 1.3: "receipt-list"; no receipt-list → waits ("waiting: receipt list from 1.3"); failed → "stopped: sort failed: <reason>"
│         ⟶ for 2.2: "sort-draft"
├ ➡️🏃 ⚙️ **2.2** ALONE — a separate checker traces every amount in the draft to the receipt list and checks each receipt appears exactly once, so no amount is changed, lost or invented (L1)
│         ⟵ incoming from 2.1: "sort-draft"; ⟵ incoming from 1.3: "receipt-list"; no sort-draft → waits; failed → "stopped: amount check failed: <reason>", the sort withheld
│         helper: amount-checker → brief prompts/subagents/amount-checker.md (from subagent-brief-template.md) · tier medium [machine guess · low confidence] · checked by — (this is the check)
│         ⟶ for 2.3: "sort-checked"
├ 🙋 🖥 🤝 **2.3** TALK — the person sees the checked receipts by category and keeps or moves each, so the sort is theirs
│         screen: one block per category, "**<Category>**", then one line per receipt, "<date> · <shop> · <amount>"; then one line, "<N> receipts sorted; none left over."; then the bar's questions
│         ⟵ incoming from 2.2: "sort-checked"; none → shows the status lines, or "waiting: checked sort from 2.2"
│         ⑂ any receipt to move? `→ CODE (move|keep-all|none-of-these)` · move → 2.1 (that receipt only) · keep-all → the person types `/next`
│         ⟶ for 3.1: "sort-final"
└ ✅ **Done when** the person looks at the sorted month and every receipt is where they'd put it
```

*Example (a command's minimal shape, `/receipt-total`):*
```
**Step 1 — ADD UP** · HIS STOP ⏸ · step prompt: the body of SKILL.md (from step-prompt-template.md) [machine guess · low confidence]
├ 🙋 🖥 🤝 **1.1** TALK — the person pastes the amounts, so there is something to add
│         screen: one line, "Paste the amounts you want added, one per line."
│         ⟵ from the person: "pasted-amounts"; an empty paste → said on screen, asked again
├ 🤖 ⚙️ **1.2** ALONE — code adds the amounts and counts them, so no total is estimated
│         ⟵ incoming from 1.1: "pasted-amounts"; failed → "stopped: sum failed: <reason>"
│         ⟶ for 1.3: "the-total"
├ 🙋 🖥 **1.3** TALK — the person sees the total, so they have their answer
│         screen: "**<total>** from <N> amounts"; then each pasted line that was not an amount, quoted, or nothing
└ ✅ **Done when** the person has one total for the amounts they pasted
```

<[ask]/[builder] the ladder: every step header and every sub-step, in run order, following "How to fill the ladder">

**The flow picture** (pre-filled shape; after the list of steps). Draw the flow for him as a plain-text picture, boxes and
arrows, in the spec and on his screen: his terminal does not draw Mermaid. Each box is a step: its number, name and kind
(⏸ marks his stops). Each arrow is a move forward; a way back is an arrow with a label saying when. A straight flow has no
back arrows. Mermaid may be stored beside the picture for AI readers; the plain picture is the one he is shown.

*Example (a skill whose second step is a workflow, with one way back):*
```
┌─────────────────┐   ┌───────────────────┐   ┌──────────────────┐   ┌─────────────────┐
│ 1 GATHER · CODE │──▶│ 2 SORT · WORKFLOW │──▶│ 3 REVIEW · ⏸ HIS │──▶│ 4 SAVE · CODE   │
└─────────────────┘   └───────────────────┘   │      STOP        │   └─────────────────┘
        ▲                                     └────────┬─────────┘
        │                                              │
        └── back: "these are invoices, not receipts" ──┘
```

<[builder] the flow picture for this skill, then the same flow as Mermaid beside it for AI readers (optional)>

## 5. HANDOFFS AND THE SCRATCHPAD · ▲ 5,000

ONE table for the whole skill. A section not in the table does not exist.

**How to fill it** (pre-filled):
- A section is one named piece of information one sub-step hands to another during a run: what the person typed, a
  draft, a checked result. Name it in two or three lower-case words joined by hyphens.
- What the person types or pastes is a section too, written by the TALK sub-step that receives it.
- Where sections live: for a skill, where the shared step runner keeps a run's working files (§6); for a command, the
  run itself, or the scratch folder (§6, data layout) when something is large. They last one run.
- Anything that must outlast the run (a saved list, something for next run) is not scratchpad: it is a file in §9
  "Files it writes", read back with `⟵ incoming from last run`. Anything sent away is `⟶ outside` and listed in §9.
- A command whose sub-steps hand nothing over keeps only the `status` row.

| section | who writes | who reads |
|---|---|---|
| status | <every ALONE sub-step that can wait or stop> | <every TALK sub-step that shows it> |
| <[builder] one row per section named in §4> | <sub-steps; "the person, at <N.M>" for typed input> | <sub-steps> |

*Example:* `| receipt-paste | the person, at 1.1 | 1.2 |`

**Check both ways before finishing (pre-filled):** every section a sub-step names is in the table with that sub-step;
every row is used by exactly the sub-steps it names.

## 6. ONE HOME PER FACT · ▲ 5,000

Each definition lives in one file; this spec points to it and never repeats it. **When the spec is filed in the
plugin** (pre-filled): no private names, window names or personal paths; every pointer into private notes is replaced
by a plugin-side home.

| definition | one home |
|---|---|
| The house style (every screen, every question) (pre-filled) | `‹at filing: this form's folder›/house-style.md` |
| The step prompt and sub-agent brief templates (pre-filled) | `‹at filing: this form's folder›/step-prompt-template.md`, `…/subagent-brief-template.md` |
| The skills checklist (pre-filled) | plugin `canon/skill-building-sop.md`, its checklist (Build, step 2) |
| The shared step runner, `/next` and `/back` (pre-filled) | plugin `system/parts/stage_runner.py` |
| The skill scaffold (pre-filled) | plugin `system/templates/skill-template/` |
| Model tiers and helper routing (pre-filled) | plugin `canon/helpers-and-model-routing-sop.md` |
| Where durable files go in the brain folder; the scratch folder (pre-filled) | plugin `canon/data-layout.md` |
| Status notes: envelope, location (pre-filled) | plugin `canon/status-emission-sop.md` |
| Checker proof, "wired and seen refusing once" (pre-filled) | plugin `canon/status-health-proof-sop.md` |
| Where a skill is filed, "for me" or "for everyone" (pre-filled) | plugin `canon/manual.md`, "where-things-live" |
| Repo, branch and push routing (pre-filled) | `‹at filing: the plugin's repo and branch routing rule›` (never the skill) |
| This skill's role, who uses it and who it's for (pre-filled) | this spec, §1 |
| Labels, line kinds and the names of the three builders and specs (pre-filled) | `‹at filing: this form's folder›/house-style.md` |
| <[builder] any other definition used in more than one place, including fixed values> | <its file, or "this spec, <N.M>"> |

## ▲ Ground — the exact technical spec: proof, wiring, files

*Drafted by the AI as labelled best guesses, usually in one pass by a helper, so a reviewer sees a complete spec; never
asked about. Paths come from reading the person's own setup, never from a fixed list. A gap the AI cannot close becomes
a ▲ 5,000 question about the step behind it, or an item in §8. /autoplan builds from this level; after the build it is
corrected to what was built.*

## 7. PROOF — HOW WE KNOW IT WORKS · ▲ Ground

Designed here, RUN in the build. FOR THE PLANNER AND THE BUILD already carries one pre-filled line, "§7's proofs run";
add no more lines for them.

- **A fresh-window run** (pre-filled): one real run in a fresh window not told it is watched; a watcher reads that
  session's records afterwards and checks: <[builder] three to five things the run must visibly do, taken from §1 "how
  the person will know it worked", the HARD rows in §2, and each step's ✅ Done when>.
- **Nothing grades its own work:** <[builder] each checker sub-step and what it checks, "N.M checks N.M"; or "no
  checker: <why>", e.g. "every output is computed by code and re-runnable" or "no helper's work reaches the person">.
- **Planted bad inputs,** each failing first, then passing: <[builder] one per checker (the plant, and the sub-step
  that must catch it); one per §2 row the skill could actually break (the plant, and what must refuse it). A row the
  skill has no way to break gets "L<n>: no plant, no path to break it (<why>)">.
- **The real test** (pre-filled): the skill is built, used by the person in the chair, and they say it is right.

*Example:* Planted: a sort draft that shows the Corner Shop receipt as 12.40 when the receipt list says 12.04 (2.2 must
catch it).

## 9. HOW IT PLUGS INTO LIFEHACK · ▲ Ground

Every checklist item has exactly one of three homes: always true (below), asked now (below), or FOR THE PLANNER AND
THE BUILD.

**Always true** (pre-filled, by pointer to the skills checklist; never copied):
- One step = a command: the light bar (a sharp description, clean prose); no card, runner or hooks; its step prompt
  is the body of its SKILL.md. Two or more = a skill: a card, the shared runner, `/next` and `/back`, one step prompt
  per step handed over at the START of that step only (never every turn), the inputs line and pause, the start-up
  pickup, the position on the status line.
- Every step prompt opens with who uses it and the role (§1), and describes its own step only. Where a prompt file and
  this spec disagree, the spec wins and the file is fixed.
- Every screen follows the house style.
- Arithmetic by code, never in the model's head (pointer: the skills checklist; not copied here).
- No error that looks like success (pointer: §4, "Every TALK sub-step", the empty-or-failed-result rule).
- No private names when shipped in the plugin.

**Asked now** (design-time items; at ▲ Ground the AI drafts them from §4 and earlier answers, never as a new question):
- **Words that start it:** see §3.
- **Where it is filed:** see §1, "Who uses it, and who it's for".
- **Files it writes:** <[builder] every file that outlasts a run (from §4's `⟶ for next run` and `⟶ outside` lines), with
  its path, and who reads it; durable files go where the data layout says (§6); or "none: it shows its result and saves nothing">
- **What it sends outside:** <[builder] every `⟶ outside` from §4: where it goes and to whom; or "nothing">
- **Outside connections:** <[builder] "none" | each one (a database, a mail service) and whether it only reads; the skill
  never switches one on itself; one the person has not set up is a ▲ 5,000 question about the step that needs it>
- **Shape:** <[builder] the steps, each one talk or alone (§4), plus the trigger: `command` (the person types it) |
  `schedule` (a schedule starts it). Independent of the step count>
- **Early stop:** <[builder] what happens if the person stops partway: what is saved, what is not sent>

*Example:* Files it writes: one sorted month per file, `<brain>/<the folder the data layout gives>/<year>-<month>.md`,
read by the person [machine guess · low confidence].

## 10. HOW WE KNOW IT KEEPS WORKING · ▲ Ground

- **The status note** (pre-filled): written by shared code at the end of each run, never by the skill; envelope and
  location by pointer (§6). The payload, below, is the skill's own.
- **What "it worked" means:** <[builder] what a good run leaves behind that code can see (a file written, a send logged,
  a checker receipt), drawn from §1; plus the person's §1 answer to "what would make you stop trusting it">
- **The bar's figure while it runs** (skills with a status bar): <[builder] what the figure measures in this skill's
  run, computed by code, e.g. "the share of this step's required answers in place"; or "no figure: the bar line is
  left out">
- **Rhythm:** <[builder] "on demand, no stale timer" | "after <how long> without a run it counts as stale". This line is
  only about when silence means trouble; if it matters to the person, ask it at ▲ 5,000 as a choice about the trigger (§3)>
- **Checkers inside it** (pre-filled): each writes its own receipt and counts only once seen refusing a planted fault
  (§6, checker proof).

## 11. STEP PROMPTS AND SUB-AGENT BRIEFS · ▲ Ground

**One home** (pre-filled). The wording lives in the files; this section lists them. A step prompt goes to the AI in
the person's window at the start of a step: one per step, from `step-prompt-template.md` (a command has one, the body
of its SKILL.md). A sub-agent brief goes to a helper that cannot see the conversation: one per helper, from
`subagent-brief-template.md`. The two are never mixed.

**The list** (build it, never write it freehand: copy every step header's `step prompt:` and every `helper:` line from
§4, one row each; a helper used by several sub-steps is one row). The last two columns are what its brief and test
card are filled from:

| file | made from | sub-steps | tier | returns (shape, one example line) | test: one realistic situation · known traps |
|---|---|---|---|---|---|
| `prompts/step-<N>-<slug>.md` | step-prompt-template.md | <N.1–N.x> | (this window) | — | <[builder] a realistic run of this step · two or three ways it goes wrong> |
| `prompts/subagents/<name>.md` | subagent-brief-template.md | <N.M, …> | <[builder] small \| medium \| large> | <[builder] the exact shape, then one example line> | <[builder] a concrete input set · two to four traps, each with the right behaviour> |

*Example:* `prompts/subagents/amount-checker.md` · subagent-brief-template.md · 2.2 · medium [machine guess · low confidence] ·
"one line per receipt: `<date> · <shop> · <amount> — traced | NOT TRACED: <why>`" · a receipt list of nine and a draft
that shows one amount as 12.40 where the list says 12.04 and leaves one receipt out · passing an amount that is only
rounded; fixing the amount instead of reporting it.

**How they are made** (pre-filled): each file is drafted from this spec once its step header or helper line is
settled; where a file and this spec disagree, the spec wins and the file is fixed; the build turns them into the
skill's `prompts/` files.

**How they are tested** (pre-filled): each is tested by a fresh, siloed AI given only that file (a brief above its
TEST CARD line) and the realistic situation from the list above; it also lists every place it had to guess; a
different AI grades it against the desired result and the known traps; three tries each; failures are fixed and
retested; step prompts first, then briefs; in small batches, never all at once.

## G. THE BUILT SKILL: FILES, WIRING, DATA, OWNERSHIP · ▲ Ground

*The home for the technical detail a finished spec otherwise has bolted on at the end: its file table, its write
targets, its wiring and who owns what. Drafted by the AI from §3 to §11 and from reading the person's own setup; every
line labelled. These are prompts for thinking, not a form to pad: fill what applies, and give a heading that does not
apply one line, "doesn't apply, because …". A command may need only G1, G4 and G6.*

- **G1. Where each section lands:** <[builder] a short map, "spec section → the file(s) it becomes", e.g. "§4 step 2 →
  `prompts/step-2-sort.md`; §3 words → the `description:` line and `routing-eval.md`; §10 → the status payload">
- **G2. Files, marks and counts:** <[builder] every file the skill is, by real path, each marked BUILT (exists today,
  reused as is) · CHANGES (exists; this spec changes it) · NEW (proposed path). After the build, counts by the command
  that produced them, e.g. "helper briefs: 4 · `ls prompts/subagents | wc -l`">
- **G3. Inputs:** <[builder] each input: where it comes from · read once and held, or live · what happens if it is
  absent · whether it can carry untrusted text (then it reaches a helper as data, never as instruction)>
- **G4. Write targets, exact:** <[builder] each thing written → its exact path · the sub-step that writes it · the guard
  that holds it; then "not written, on purpose: …". Drawn from §5 and §9, never a second list that can drift>
- **G5. What is written when:** <[builder] what is saved mid-run, what only on the person's yes, and how a write the
  person has not confirmed is labelled>
- **G6. Wiring and the tools it uses:** <[builder] the frontmatter lines (`skill:`, `shape:`, `description:`,
  `triggers:`); the card, if it is a skill; hooks and register rows it needs, or "none"; shared parts consumed in place;
  then one line per tool it calls: its name · what it does · "own tool-spec: <link>" or "inside this spec, at <N.M>">
- **G7. What holds each HARD row:** <[builder] one line per HARD row of §2: the code, hook, checker or step that holds
  it, or "held by the prompt only", said plainly>
- **G8. Scratchpad and resume:** <[builder] where a run's working files live and who saves them, when; how a run that
  dies is picked up; what is deleted, and when, or "nothing is deleted">
- **G9. When an input is missing or poor:** <[builder] how the skill carries on with less instead of stopping, and how
  it says so; or "doesn't apply: no tiered inputs">
- **G10. Where each rule can be seen:** <[builder] for each rule that matters, where a later reviewer would see whether
  it held (a file, a log, the transcript), and whether code can check it, only a person can, or nothing the run leaves
  behind can>
- **G11. Shared ownership:** <[builder] every file this skill uses that another part owns, with that part's page; or
  "none">
- **G12. What it could affect:** <[builder] the blast radius: what else changes or breaks, and for whom, if this skill
  misbehaves or goes silent>
- **G13. Done means:** <[builder] the falsifiable finish: the files that exist, the checks that pass, the dry run on
  synthetic input, and one line naming what is NOT tested>

*Example:* G6, one tool line: `receipt_ledger.py` · adds a sorted month to the receipts ledger · own tool-spec:
`tool-spec-receipt-ledger.md` (it holds data and a second skill reads it) [machine guess · low confidence].

## ▼ The record — what it does today, decisions, open, notes for the planner and the build

*The same four parts close every spec. While this is a draft, the first is empty.*

## WHAT IT ACTUALLY DOES TODAY (filled after the build)

*Intended versus actual. The plan's final step fills it: one line per difference, "intended: … · built: … · why", and
then corrects the line it concerns so the spec reads as the skill now runs. Counts and files go in G2, by command.*

(filled after the build)

## DECISIONS

The shape of one line (record lines carry no label): `D<n> · <date> · <the decision, one line> · <source: "the person's words (their request)" | "the person's words" | "the person's yes" | "machine guess, not vetoed" | the design record's ruling number>`
— every confirmed decision of THIS skill, one line each, from D1, in the order made, no gaps; a replaced one is marked
`superseded by D<n>`, never deleted. Lines above cite these numbers in their label, `[HITL · high confidence · ruling D<n>]`.

*Example:* `D1 · 2026-11-24 · Every amount shown is one on the confirmed receipt list, exactly as written · the
person's words (their request)`

## 8. OPEN — NOT YET DECIDED · the record

`<n>. **<the question>?** Recommendation: <what to do, and when> · Confidence: <high | medium | low> · Load-bearing:
<high | medium | low>.` Never a bare question. A blank from anywhere above that cannot be settled now, or was asked and
not yet answered at hand-off, lands here. **Hygiene (pre-filled):** an item settled leaves this section the same turn
and goes to DECISIONS; a need for a platform or plumbing change goes to ROUTED NOTES as "needs platform change", not
here.

## RESEARCH FOLDED IN

`- **<topic>** (<source file, date, how it was read>): <the finding in two or three sentences>. Consequence for this spec: <one sentence>.`
Depth stays in the design record (cover sheet). Nothing researched → "None."

## ROUTED NOTES

`<n>. <the note> · <where it should go> · <who sends it>` — anything this skill's design surfaced that belongs
elsewhere (another skill, canon, the debt ledger). A need for a platform or plumbing change is marked **needs
platform change** and goes to the coordinator; it never counts against this skill.

## FOR THE PLANNER AND THE BUILD

Build and test items, not design. They do NOT count against the completion figure.

**THE GATE** (pre-filled). Every item below must be closed, or deferred by the person with a reason, as part of the
build's DONE MEANS and as phases of the plan. The skill's component page gets no stamped status until this section is
empty. The technical hand-off note says so, and so does any on-screen readout.

Each line: `- [ ] <the item> · <§ it belongs to> · Drafted: <where a draft answer already exists, or "none">`

**From the skills checklist** (pre-filled; a command keeps the first three, then the last two):
- [ ] Scaffold the skill's folders from the skill scaffold (`prompts/` and `prompts/subagents/` only when it has
  step prompts or helpers beyond its SKILL.md). · §9
- [ ] The frontmatter lines (`skill:`, `shape:`, `description:` quoted, `triggers:`). · §9
- [ ] The routing-eval file beside the skill, each case run three or more times. · §3
- [ ] The card; one prompt file per step, made from §11's list; the inputs-line code and pause for each step. · §11
- [ ] Output checks, each tested on a good, an edge and a padded case, each first seen failing. · §7
- [ ] Scripts fail loudly; every script and helper has a time limit. · §4
- [ ] Stop-hook handover for any ALONE step on the card, or "not applicable: no alone stage" with the reason. · §4
- [ ] Shared parts consumed in place, or pinned by hash with a drift check if the skill travels. · §6
- [ ] Every brief and step prompt tested per §11. · §11
- [ ] Every tool in G6 that has its own tool-spec is built, or confirmed to exist, per that tool-spec. · G6
- [ ] All testing rules from the skills checklist. · §7

**From this spec** (pre-filled first three; then the skill's own):
- [ ] §7's proofs run. · §7
- [ ] The bar's figure code, if §10 names one, and the footer phrases' band edges. · §10
- [ ] **The finish-after-build pass:** the plan's FINAL step sharpens and finalizes this spec with everything the build
  discovered (code, JSON, checkers, telemetry), fills WHAT IT ACTUALLY DOES TODAY and G2's counts, confirms or removes
  every machine guess (canon labels kept), makes it official, and files the skill and its spec per "who it's for"
  (§1). There is no extra stage after the build. · §1
- [ ] <[after build] each item only the build can settle, one line each, in the line shape above>

*Example:* `- [ ] The receipt-reading code's result on a smudged, a two-currency and a duplicate receipt, each first
seen failing · §4 · Drafted: none`

## READY FOR THE PLANNER?

Pre-filled; it informs and never blocks. The final check reports each line as passes / does not, with why.
- **How complete this spec is:** computed by code, never the AI: the share of the ▲ 10,000 and ▲ 5,000 blanks (cover
  sheet, §1 to §6, and the record) that are filled AND confirmed (a line labelled HITL or from canon; in old specs, no
  `[inferred]`/`[hypothesis]`, or `(D<n>)`). Machine-guess lines are filled, not confirmed. Every ▲ Ground section (§7, §9,
  §10, §11, G) is never counted; each open §8 item counts unfilled; FOR THE PLANNER items are not counted. A first fill full
  of machine-guess lines is a whole draft with a low figure: report it as "drafted, not yet confirmed", not as empty. The
  figure is information; it is not the test for when design can stop.
- Every blank filled, or listed in §8 with a recommendation; every `[builder]` machine guess at ▲ 10,000 and ▲ 5,000
  shown to the person in one batch.
- Every "never" is in §2, and every confirmed line carries its HITL label with its D-number.
- Every line an AI wrote carries one of the three labels; every canon label names a file and a phrase found in it.
- The seed matches §1 and §2. In component-builder, that check runs at the hand-off: code has moved the seed here word for
  word and the component-spec keeps a one-line link.
- Every handoff arrow has both ends, and §5 matches the arrows both ways; every `⟶ outside` is in §9.
- Every step header names its step prompt and every helper line its brief; §11's list matches §4.
- Every section pointer resolves; every `‹at filing›` home is still marked as such.
- Nothing in this form belongs in the design record (no verbatim transcripts, no rework logs, no draft history).
