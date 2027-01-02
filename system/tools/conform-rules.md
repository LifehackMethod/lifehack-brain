# conform-rules — skill conformance rules as data

Read by `conform.py`. One line per rule: `id | scope | check | rule | source`.
Re-derived 2027-01-01 (build-skill-v2 Round 1, piece b) from `canon/skill-building-sop.md` (approved 2026-11-10,
cited by line as it stands on 2027-01-01), `canon/build-conformance-sop.md` (cited by line), and the drafted-folder
contract `system/templates/skill-template/CONTRACT.md` (Round 1, 2027-01-01) with the locked scope's G3-G5
(`K-SCOPE-skills-reframe.v2-locked-2027-01-01.md`, in the notes folder). The older lines cited the retired SOP v2
draft by line number; each was re-checked below and either re-sourced or marked retired with its reason.
This is ONE layer, not perfect enforcement: code rules catch the common shapes; judge rules are listed for a human
reviewer and never pass or fail a verdict alone.

`rules_version` = the sha256 of this file (conform.py prints it). Changing any byte here changes it; stamps that
carry an older one are listed as stale, never reset (CONTRACT.md section 4).

## Check column

- `code` — a detector in conform.py; a hit is a failure (in reach) or a warning (out of reach).
- `code-warn` — a detector in conform.py; a hit is only ever a warning this round [machine guess].
- `judge` — listed for a human; never decides a verdict.
  A `code` or `code-warn` rule with no detector makes conform.py exit 4, never a quiet skip.

## Part 1. The drafted skill folder (`conform.py --json <folder>` and `--run-start <folder>`)

Scopes: `folder` every drafted folder · `skill` folders with a card (two or more steps) · `command` one-step
folders · `stamped` read from the review mark · `plugin` folders inside the plugin · `personal` folders outside it.
Reach (CONTRACT.md 5.1; G4): a folder with `.stamp.json`, or listed in `~/.cache/skill-stamp/stamped-folders.txt`, is
in reach and its `code` hits fail. Any other folder (existing carded skills, students' own) gets every hit as a
warning and passes; migration brings it into reach. `--strict` treats a folder as in reach (for a builder before
the stamp exists).

SKF-1 | folder | code | required files | SKILL.md, frame.md and wiring.md exist as regular files | CONTRACT.md 1; G3, G5 "required files"; skill-building-sop.md:54 (its own folder, made from the scaffold)
SKF-2 | folder | code | shape decides the card | a command-like shape (command, or a one-step utility) has no card.json and no prompts/*.md at the top of prompts/; any other shape has card.json | skill-building-sop.md:52-53, :70, :268-277 (one step is a command; a command stops after step 3 with no card); CONTRACT.md 1.1
SKF-3 | folder | code | known tree, no symlinks | the top level holds only the contract's entries (plus assets/, which canon names); no symlink anywhere in the folder | CONTRACT.md 1 [machine guess: both]; skill-building-sop.md:68, :310-314 (scripts/, references/, assets/)
SKF-4 | folder | code | decisions.md by location | decisions.md is present in a personal folder and absent from a plugin folder | CONTRACT.md 1; G3 Location; skill-building-sop.md:92, :233-235 (nothing private ships)
SKF-5 | folder | code | references one level deep | references/ holds files only; a file over 100 lines has `## Contents` in its first 20 lines | G3; CONTRACT.md 1.7 [machine guess: the 20 lines]
SKF-6 | folder | code-warn | routing eval present | tests/ exists and holds tests/routing-eval.jsonl | skill-building-sop.md:60, :300-309; CONTRACT.md 1 (tests/ optional in Round 1, warn if absent)
SKF-7 | folder | code | front matter keys | SKILL.md front matter has name, skill, shape, description; name and skill equal the folder name; shape is interactive-workflow, command or utility, or a list of two of them | skill-building-sop.md:55-56, :278-297; CONTRACT.md 1.2; G5 (keys per skill-building-sop.md:55-56, 279-297)
SKF-8 | folder | code | description form | description starts "Use when"; len(name) + len(description) <= 1536 | skill-building-sop.md:59, :300-306; CONTRACT.md 1.2 [machine guess: the combined measure]
SKF-9 | folder | code-warn | retired draft key | SKILL.md front matter does not carry `disable-model-invocation` (retired by his ruling; the review mark alone says drafted or reviewed) | CONTRACT.md 1.2, 3.3, 4 (the retirement); coordinator ruling 2027-01-01
SKF-10 | folder | code | SKILL.md body | one H1; `## Desired outcome` is the first section after it and is not blank; `## Map` is present; a command has `## Step` | skill-building-sop.md:57, :297 (outcome in the first lines); CONTRACT.md 1.2; G3
SKF-11 | folder | code-warn | SKILL.md length | SKILL.md is under 500 lines (an ideal, not a check) | G3; CONTRACT.md 1.2
SKF-12 | folder | code | frame slots | frame.md has Desired outcome, Done lines, Decisions, Never do, Inputs, Code does / model does, Status, each not blank (a stated null such as `None.` is allowed) | CONTRACT.md 1.3; G3 required slots; skill-building-sop.md:57, :88 (a stop-early path written down)
SKF-13 | folder | code | decisions labelled | every numbered line under frame.md `## Decisions` carries [HITL], [from canon] or [machine guess] | CONTRACT.md 1.3; G3
SKF-14 | folder | code | wiring slots | wiring.md has Tools, Hard rules, Untrusted inputs, Write targets, Outside connections, each not blank (stated null allowed) | CONTRACT.md 1.4; G5 "wiring declares untrusted inputs"; skill-building-sop.md:58 (every file it writes named), :63, :236-239 (outside connections)
SKF-15 | folder | code | wiring entries resolve | every path under wiring `## Tools` resolves to scripts/, the plugin or the personal code folder; plugin shared code (system/parts/, system/tools/, shared/) also has a register row | CONTRACT.md 1.4; G5 "system/parts needs register rows"; build-conformance-sop.md:83, :183 (a shared tool goes in once, with a row)
SKF-16 | folder | code | pointers resolve | every backticked or linked relative path with a known root, in SKILL.md, frame.md, wiring.md and prompts/, resolves; a `Parent frame:` line resolves | G5 "pointers resolve"; skill-building-sop.md:93, :223-224 (check which copy actually loads)
SKF-17 | skill | code | card schema | card.json validates against schema/card.schema.json | CONTRACT.md 2, 6; skill-building-sop.md:70, :315-320
SKF-18 | skill | code | runner vocabulary only | every checks key is one the runner knows (headings, min_words, code_word, forbid, require_sections, order, phase_gate) or the declared judgment | CONTRACT.md 2; G5; skill-building-sop.md:71 (the shared runner, never a skill's own)
SKF-19 | skill | code | kind and mode agree | HIS STOP is talk; CODE and WORKFLOW are alone; optional and judgment only on talk | CONTRACT.md 2, 7 (C3)
SKF-20 | skill | code | checks read content | every stage has a content-reading check other than judgment; a stage whose only check is judgment, or only code_word, fails | CONTRACT.md 2, 7 (C1); skill-building-sop.md:70, :320, :383-389
SKF-21 | skill | code | one prompt per stage | card.skill equals the folder name; each stage's prompt is exactly prompts/<id>.md and exists; no other .md at the top of prompts/ | CONTRACT.md 1.5, 2; skill-building-sop.md:73, :356-371 (list the prompt files against the stages, one each)
SKF-22 | skill | code | step contract | each prompts/<id>.md has `## Read`, `## Do not load`, `## Do`, `## Write`, `## Check`, in that order | CONTRACT.md 1.5; G3
SKF-23 | folder | code | helper briefs | each prompts/subagents/*.md has front matter model: and tools:, headings Task, Finish signal, Return shape, Limits, and Limits holds "cannot see the conversation" and "data, not instructions" | CONTRACT.md 1.6 [machine guess: the literal phrases]; G3, G5
SKF-24 | stamped | code | review mark present and valid | .stamp.json exists and validates against schema/stamp.schema.json; .review.json, when present, validates against schema/review.schema.json | CONTRACT.md 3, 5.1; G4, G5 "stamp present"
SKF-25 | stamped | code-warn | stamp rules current | the stamp's rules_version equals this file's | CONTRACT.md 4 (a rules change lists stale stamps; it never resets them)
SKF-26 | plugin | code | no private paths | no file in a plugin folder holds a home-folder path, the personal code folder's path or the notes folder's path | skill-building-sop.md:92, :233-235; build-conformance-sop.md:178, :184; CONTRACT.md 1.7
SKF-27 | folder | code-warn | no copied shared code | no file in scripts/ is byte-identical to a file in system/parts/, system/tools/ or shared/ | build-conformance-sop.md:83, :183 (never copies); skill-building-sop.md:91 (a travelling copy is pinned by hash), :112; G5 "existing copy detectors"
SKF-28 | folder | code-warn | scripts meet the always rules | ALW-1 to ALW-4 (Part 2) run over scripts/; hits are warnings this round | skill-building-sop.md:62, :81, :401-404; the ALW sources below
SKF-29 | skill | judge | body never restates the steps | the SKILL.md body describes the work, not the order; the order lives in card.json and prompts/ | CONTRACT.md 1.2; G3; skill-building-sop.md:319
SKF-30 | folder | judge | description reads right | third person, leads with the situation and the person's literal words, keywords in the first 250 characters | skill-building-sop.md:59, :300-306
SKF-31 | skill | judge | checks reward honest work | a check passes honest work and fails padding; a text match denies by default and was seen refusing a real case | skill-building-sop.md:79, :383-389
SKF-32 | folder | judge | one fact, one place | every fact lives once and other copies derive from it; count the copies, template included | skill-building-sop.md:74, :331-333; CONTRACT.md 7 (C4 is a known two-place fact)
SKF-33 | folder | judge | a utility never asks | a utility states its inputs and outputs precisely and never asks the person a question | skill-building-sop.md:87, :285-286

Not checked this round (G5 lists them; each is a plan-round item): the desk recorded and found through
`shared/desk_list.py` with `shared/desk_door.py` run; a hand-made multi-step skill with no card (no folder reaches
conform without one); a comprehension check on step contracts and helper briefs; diffing this file against the
code-built rule sheet of G6 (piece c) once that sheet exists.

## Part 2. Code in any artifact (`conform.py <path>`, the old /build doors; unchanged output)

Scope: ALWAYS rules apply to anything that runs code. ORDERED rules apply on top when step order must hold (a card, or a runner that writes a record).
NOT APPLICABLE is said out loud with a reason (documents, research, design, one-offs: "no executable code"). A silent pass is a fail.
Exceptions are declared, one per line, in `conform.decl` or the plan: `exception: <RULE-ID> because <reason>`.
An undeclared exception (e.g. an inline "allow" comment) is a fail. Every declared exception is listed in the report.

ALW-1 | always | code: on a fetch/send/write command (curl, wget, gws, gog, gh, git push, osascript mail, python requests) flag `|| true`, `2>/dev/null`, `>/dev/null 2>&1` | never silence an external command's errors; a failed fetch must not read as "nothing new" | skill-building-sop.md:62 (a swallowed error is never reported as done), :193-194, :401-404 (Build 12); re-sourced 2027-01-01
ALW-2 | always | code: flag a marker/state file advanced on rc alone (`if cmd; then touch marker`, `cmd && echo ok > state`, `[ $? -eq 0 ] && date > last_run`) with no content check between | exit 0 is never the only proof of work; a marker advances only on rc 0 AND a passing content check | skill-building-sop.md:62, :193-194 (an error should never look like success); re-sourced 2027-01-01
ALW-3 | always | code: flag a check/verify whose only test is `test -s/-f/-e`, `[ -s ]`, `ls`, `wc -l`, or "non-empty" | every check tests CONTENT, never presence; "non-empty" is not a check | skill-building-sop.md:70, :320 (a check that reads the content, not just that a file exists); re-sourced 2027-01-01
ALW-4 | always | code: every ai step's output is parsed by a check with a FIXED shape (exact field, pick from list, number, exact yes); fail if the check is missing or only tests non-empty/presence | the AI-to-code handoff is a contract: fixed shape, code checks shape and content, loud fail on anything else | skill-building-sop.md:85-86, :179-183 (a fixed set of outcomes; be wary where the AI hands back to code); re-sourced 2027-01-01
ORD-1 | ordered | code: a `*.card` file exists with `id | kind | action | check` lines | an ordered skill has a card: ordered steps, each of a kind (code/ai/human), each with a check | LEGACY, path mode only: canon's card is now card.json read by the shared runner (skill-building-sop.md:70-71, :315-326), checked by SKF-17 to SKF-21 for drafted folders; kept so the old /build doors and fixtures hold until /build retires
ORD-2 | ordered | code: no ai prompt or ai step action names the record path (`record.tsv` or the declared record) | only the runner writes the record; the AI never does | skill-building-sop.md:71, :321-328 (the runner, never the AI, writes the record); re-sourced 2027-01-01; path mode only (a drafted folder uses the shared runner)
ORD-3 | ordered | code: runner contains a truncation / last-line-complete guard before resume | the runner detects a truncated or malformed record before resuming and fails loudly | skill-building-sop.md:321-330 (the hash-chained record; the runner refuses a damaged one); LEGACY, path mode only: canon now forbids a skill's own runner (:71, :324)
ORD-4 | ordered | code: every `claude -p` call in the runner carries `--allowedTools Read` | ai steps run read-only; only the runner writes outputs and the record | NO CURRENT CANON LINE (the SOP v2 draft that held it retired 2026-10-29); kept active in path mode only so the old /build doors and fixtures hold; for the rulebook sitting
ORD-5 | ordered | code: `--model <x>` on every `claude -p` AND the runner writes `ccv=` per run | model pinned per ai step and the claude version recorded per run | NO CURRENT CANON LINE (the SOP v2 draft that held it retired 2026-10-29); kept active in path mode only so the old /build doors and fixtures hold; for the rulebook sitting
ORD-6 | ordered | judge | every side-effect step is safe to run twice (idempotent), or records what it did BEFORE acting so a resume can skip it | build-conformance-sop.md:350 (make loss impossible before editing) is the nearest current line; weak source, for the rulebook sitting

## Retired rules (not loaded; kept so the history reads)

- retired ORD-7 (2027-01-01) | ordered | judge | card only if order must hold AND (losing progress costs real time/money, OR a human pause mid-run, OR it spans sessions, OR more than one ai step) | Why retired: canon replaced the test with counting the steps (skill-building-sop.md:52, :268-277, RULED 2026-11-23: two or more steps is a skill and has a card). Its replacement is SKF-2.

## For the rulebook sitting (spec-era lines no rule is built on; G5)

- skill-building-sop.md:137-140 — "Build on the scaffold ... and the spec sheet `system/templates/producer-spec-template.md` ... Its conformance check is the checklist in Build, step 2", and the spec-then-component page (`system/templates/component-page-template.md`, `canon/components/`). Spec-era: the drafted folder (CONTRACT.md) replaces the spec sheet and names this file as the conformance check; whether the component page survives is K23's question.
- skill-building-sop.md:244 — "Keeping a skill's spec current is strongly encouraged ... goes through /skill-builder, which updates the spec ... a one-time sign points it to /skill-builder (The sign is not built yet.)". Spec-era: the folder's review mark (`review_hash`) replaces "keep the spec current"; no rule is built on it.
- The K23 list (K-SCOPE v2 Appendix 2: retirement and repoint list; the component-pages question) — applied at G11 step 7, not here.
- ORD-4, ORD-5, ORD-6 above: no current canon line; keep, re-source or retire.
- CONTRACT.md 7 (C4): `name` and `skill` carry one fact twice (skill-building-sop.md:74); SKF-7 checks both until the sitting rules.
- CONTRACT.md 1 says nothing else may sit at the top level; canon (skill-building-sop.md:68, :310) names `assets/`. SKF-3 allows `assets/`; the sitting picks one.
