# tool-spec: the template

> The form for one distinct piece of plumbing: a script, a hook (one that stops an action, one that reminds, or one that
> keeps a record), a timed job, a data store or a shared helper. "Kind" is a line inside it, not a separate form. Filled,
> it runs one to two pages: it records what the code cannot tell a future reader, above all why the tool exists.

**The family** (pre-filled): see "The family of spec templates" in `system/templates/skill-spec-form/house-style.md`. This form is the tool-spec.
**Who fills it in:** tool-builder on its own, or tool-builder (in component-builder) or (in skill-builder) for one part
of a larger design. A plain builder name means it runs on its own. The person never sees the form: ask for the outcome
in their own words first. Questions reach the person only about ▲ 10,000 and ▲ 5,000; ▲ Ground is drafted by the AI.
**When a piece gets its own tool-spec** (an idea to weigh, not a rule): when a future session would otherwise have to
guess why it exists, because other things depend on it, it holds data, it acts by itself (a timed job, a hook) or it
touches the outside world. A small helper used by one skill stays inside that skill's spec (its G6).
**How to fill it:** top to bottom. Text outside `< >` is fixed: copy it. Each `<…>` is a blank with its instruction
inside: replace it, brackets included. `[ask]` = settled by the person; `[builder]` = drafted by the AI. A block marked
**(pre-filled)** is the same for every tool and lives once, in its home (the house style); a filled spec carries a one-line pointer to it, never a copy. Every filled line ends with one of the three labels (the KEY). A tool is
small enough to be finished and launched in one go: there is no "80% and come back".
**The example:** lines marked *Example:* follow one made-up tool, `receipt_ledger.py`, the one writer of a receipts
ledger that `/receipt-sorter` and `/receipt-total` both use. Illustrations only: never copy an example's answers.

Not skill folders, so there is no file to find:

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

**KEY: the three labels** (pre-filled): see "Labels on every line an AI writes into a spec" in `system/templates/skill-spec-form/house-style.md`, the one home of the KEY.

**Blanks and line kinds**

| mark | meaning |
|---|---|
| `<…>` | a blank; the words inside say what goes there |
| `[ask]` | settled only by the person: their own words, or their "yes, that's it" to a play-back. Until then the line holds your recommendation and ends `[machine guess · low confidence]`. Asked only at ▲ 10,000 and ▲ 5,000 |
| `[builder]` | the designer decides. The line ends `[machine guess · low confidence]`, or `[from canon · high confidence · <file> "<phrase>"]` when a rulebook settles it |
| `[after build]` | only the build can know it. Written as one line in FOR THE PLANNER AND THE BUILD, never here |
| `[HITL · high confidence · ruling <n>]` | confirmed by the person; `<n>` is the line in DECISIONS that records it |

## COVER SHEET

**Tool:** <[ask] its name, as the file or row will carry it> · **Kind:** <[builder] script | hook that stops an action |
hook that reminds | hook that keeps a record | timed job | data store | shared helper | template; a piece that is really two kinds
is probably two tools> · **Reuse, fix or new:** <[builder] the result of checking the cheap sources first (the inventory,
the toolbox, scripts inside skills in `.claude/skills/*/scripts/`, the kind's page): "new: nothing like it exists" | "fix: <the existing tool and its spec>" | "reuse: <what,
from where>"> · **Part of:** <[builder] the component-spec or skill-spec that uses it, linked, or "on its own"> ·
**Status:** <[builder] "First fill: drafted from the person's request; nothing confirmed yet." Always end: "Nothing is
built."> · **Goes next to:** <[builder] usually "/autoplan, with the findings file">.

*An idea for "Reuse, fix or new", not a rule:* if the cheap sources show the tool collapses into a line in something else (one sentence in a hook that already fires, say), it no longer earns its own spec. Stop there rather than fill the twelve G lines: flag it "goes inside its parent", and send it back to its parent on the component-spec.

*Example:* Tool: `receipt_ledger.py` · Kind: data store with its one writer [machine guess · low confidence] · Reuse,
fix or new: new: no ledger tool in the toolbox [machine guess · low confidence] · Part of: the receipts component-spec.

## ▲ 10,000 ft — plain language: what the person decides

*Six lines, the same six that open every spec. They are this tool's seed: until the hand-off, the component-spec's piece for
this tool carries them; after the hand-off, this section opens with its seed.*

- **What it is:** <[ask] what it does, in one sentence; if it cannot be said in one sentence, it isn't ready>
- **Why it exists:** <[ask] the real problem or incident behind it; for a hook, the incident, or the silent and
  unrecoverable failure it prevents>
- **Who it's for:** <[ask] who or what relies on it: the person, a named skill, other tools>
- **Where it fits:** <[ask] what starts it and what it changes, in plain words ("when the person types …", "at a skill's
  step N", "every morning"); every place it writes, or "nothing">
- **What it must never do:** <[ask] the one or two lines that would make the person stop trusting it>
- **How you'll know it worked:** <[ask] what is true after a good run, in one sentence; and what "nothing to do" looks
  like to the person>

*Example:* Why it exists: two skills were each adding to the receipts file and one month was counted twice
[HITL · high confidence · ruling 1].

## ▲ 5,000 ft — how it works: what feeds it, what reads it, its three results

*Drafted by the AI first; a line goes to the person as a question only when it changes how they live with the tool.*

- **What starts it:** <[ask] the live caller: a person's command; a named skill at its sub-step; a schedule, and when;
  a harness moment (for a hook: before a tool runs, on the person's message, after a tool runs)>
- **What feeds it:** <[ask] each input and where it comes from; say plainly if any can carry text someone else wrote
  (an email, a web page, a pasted file)>
- **What reads what it makes:** <[ask] every reader of its output or its data, by name; a tool nobody reads is not
  finished>
- **Its three results:** <[ask] what the caller or the person sees for each: **done** (the real result, checked) ·
  **nothing to do** (not a fault, said plainly) · **failed** (what went wrong and what happens next). Never "done" on
  a skip or an error>
- **Where the person comes in:** <[ask] when, if ever, it asks or tells the person something, and roughly in what
  words; "never: it is silent unless it fails" is an answer>
- **What it leans on:** <[builder] shared tools and other specs it calls, each linked; "none">

*Example:* What reads what it makes: `/receipt-sorter` step 3 and `/receipt-total` read the ledger; nothing else
writes it [machine guess · low confidence].

## ▲ Ground — the exact technical spec

*Drafted by the AI as labelled best guesses; never asked. Before drafting, read the kind's rulebook checklist whole
(the lines below are reminders, not the checklist): scripts and helpers `canon/skill-building-sop.md`; hooks
`canon/hook-sop.md` and `canon/hook-contract.md`; timed jobs `canon/cron-jobs-sop.md`; where data lives
`canon/data-layout.md`; shared tools `system/register/toolbox.md`. Each rulebook lookup is saved as an exact quote,
with file and date, to the findings file. Paths come from reading the person's own setup, never from a fixed list. A
line that does not apply says "doesn't apply, because …".*

- **G1. Where it lives:** <[builder] each file by real path, marked BUILT (exists, reused as is) · CHANGES (exists; this
  changes it) · NEW (proposed path); the folder (personal, desk or shared) and why; the execute bit for anything run>
- **G2. Roots it resolves:** <[builder] how it finds the notes folder, the code root and its scratch folder: from the
  pointer files or variables the rulebook names, never a typed personal path>
- **G3. Write scope:** <[builder] every path it may write, and nothing else; safe to run twice, or records what it did
  before acting; state kept local, content where the data layout says>
- **G4. Inputs and outputs, exactly:** <[builder] arguments, stdin or payload shape, file formats (fields, columns,
  line shapes); for a data store, its schema, its one writer, its readers, how it is backed up and how its shape changes>
- **G5. Outcomes and exit codes:** <[builder] one row per outcome, done · nothing to do · each kind of failure, with its
  exit code and its message. Rulebook reminders: a script exits non-zero, saying why, on a skip, a missing input or a
  caught error; a timed job exits 75 when there is nothing to do; a hook that stops an action denies with exit 2 and
  never exits 0 on a deny path; a reminding hook prints and exits 0; a record-keeping hook always exits 0>
- **G6. When it refuses, what it says:** <[builder] the exact words: what was refused, why, what to do next, and the
  rule it follows (its file); the person-facing words in plain language, confirmed with the person if they will read them>
- **G7. Deny by default:** <[builder] what it matches (a write-to-target pattern, a fixed set of ids) and that anything
  it cannot read or match is refused or reported, never passed; anything off its list is rejected with a reason; for a
  hook, its fail posture (closed, degrade-safe or open, with why)>
- **G8. Named caller and wiring:** <[builder] the live path that calls it (no caller = not finished); how it is
  registered: a register row run through the generator (a hook), a row in the jobs list (a timed job; new rows start
  off), a toolbox row (a shared helper), or "called directly by <skill> at <N.M>">
- **G9. Checks and edge cases:** <[builder] the tests, allow cases first; each check seen failing on a deliberately
  broken copy; edge cases (a space in a path, a multi-line value, an empty input, a duplicate); where it must cover a
  known list, compare ids (missing, duplicate, extra) with the count taken from the source; a hook is also fired live
  through the real harness after a restart; a timed job passes the door and the rig>
- **G10. Not tested:** <[builder] one line: what these checks do not cover, and why>
- **G11. What it could affect:** <[builder] the blast radius: what breaks, and for whom, if it misbehaves or goes
  silent; and how anyone would notice>
- **G12. What the kind's rulebook adds:** <[builder] e.g. a hook's opening context block (why · guards · redirect ·
  signpost · updated, and its fail posture); a timed job's outcome sentence, content check (never a presence check),
  receipt file, model tier and call budget, plain job name; any model named by tier, never by id; any outside read
  through the shared fetch only>

*Example:* G5: a month already in the ledger → exit 3, "May is already in the ledger; nothing added."
[from canon · high confidence · canon/skill-building-sop.md "exits non-zero, saying why, on a skip"]

## ▼ The record — what it does today, decisions, open, notes for the planner and the build

*The same four parts close every spec. While this is a draft, the first is empty.*

## WHAT IT ACTUALLY DOES TODAY (filled after the build)

*Intended versus actual: one line per difference, "intended: … · built: … · why", then the line it concerns is
corrected so the spec reads as the tool now runs.*

(filled after the build)

## DECISIONS

`<n> · <date> · <the decision, one line> · <source: "the person's words" | "the person's yes" | the design record's
ruling number>` — every decision the person made about this tool, from 1, in the order made, no gaps; "superseded by
<n>" where a later one replaced it, never deleted. A line above they decided carries
`[HITL · high confidence · ruling <n>]`.

## OPEN — NOT YET DECIDED

`<n>. **<the question>?** Recommendation: <what to do, and when> · Confidence: <high | medium | low> · Load-bearing:
<high | medium | low>.` Never a bare question. An item settled leaves this section the same turn and goes to DECISIONS.

## FOR THE PLANNER AND THE BUILD

Build and test items, not design. Each line: `- [ ] <the item> · <where in this spec> · Drafted: <where, or "none">`.
- [ ] G9's checks, each first seen failing; G10's "not tested" line carried to the closing step. · G9, G10
- [ ] Wired as G8 says, and a live path seen calling it. · G8
- [ ] Hooks, reminders and timed jobs this adds, or "none". · G8
- [ ] <[builder] each deferral, with the condition that reopens it; each deliberate departure from the kind's rulebook
  layout, and why>
- [ ] **The finish-after-build pass:** fill WHAT IT ACTUALLY DOES TODAY, correct every line to what was built, confirm
  or remove each machine guess (canon labels kept), and file this spec as the tool's official page. · all
