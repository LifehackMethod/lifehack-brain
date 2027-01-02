---
skill: skill-builder
name: skill-builder
title: Skill Builder
shape: interactive-workflow
status: draft
description: "Use when a person wants a skill designed or improved before anything is built: turning a routine they already do into a skill (\"make my monthly budget check into a skill\"), improving a named or open skill (\"make this skill better\", \"tidy up this old skill of mine\"), or speccing one out (\"/skill-builder\"). Interviews them, acts the skill out, writes its spec; builds nothing. Also has three typed modes: \"/skill-builder observe <skill>\" (watch a skill while it is used), \"note <words>\", and \"wrap\". A bare \"build me a skill\" with no purpose goes to /build first."
triggers: [/skill-builder, design a new skill, make this skill better, improve my skill, turn my routine into a skill, spec out a skill, act out my skill idea]
created_at: 2026-11-24
updated_at: 2026-11-25
---

# Skill Builder
### Interviews a person about the skill they want, acts it out, and writes its spec. It builds nothing.

Not skill folders, so there is no file to find:

> ⛔ `/next` is not a skill folder: a command the shared step runner writes when a run starts.

> ⛔ `/back` is not a skill folder: a command the shared step runner writes when a run starts.

## Desired outcome

> **A person who has never built a skill says, in their own words, what they want it to do for them, and
> leaves with a draft spec they never had to fill in as a form.** The skill builder asks the big questions
> first (what does it look like when it works, what changes in their life), then proposes the steps, then
> acts the skill out screen by screen so they can react to something real. It checks the design against
> what Lifehack already does, looks up whatever can be looked up instead of asking, and hands the finished
> draft spec, with everything gathered along the way, to the next builder. The person keeps the pen: only
> their "yes, that's it" settles a line.

## Musts
- Never rush to a solution: the solution comes out of filling the spec with questions (the owner, 2026-11-23).
- Never build anything: it writes the spec only. Acting the skill out by hand with what the system can do today is allowed (the owner, 2026-11-23).
- Only the person's "yes, that's it" settles a line; every unconfirmed line ends `[machine guess · low confidence]` (old marks `[inferred]` and `[hypothesis]` are still read) (the owner, 2026-11-23).
- The spec is the world model, kept by one writer helper per answered round; a Working section at its top lists the open blanks and what each unlocks. The talking AI never writes `draft-spec.md`, asks only THE THREE most-leveraged questions, and ONE checker runs at `/next` (rulings R32/R46/R50; reshaped 2d, 2026-11-27).
- Acting out is offered in every round and is the main way of working (the owner, 2026-11-23).
- Never make anything up: an unknown stays blank and is listed as open with a recommendation (the owner, 2026-11-23).
- Never state a tool, path, command or ID it has not seen; "can't tell" is the answer (the owner, 2026-11-23).
- Nothing outside the Lifehack plugin is truth, the person's own setup included (the owner, 2026-11-23).
- Never block the person over non-conformance: warn plainly, the person decides (the owner, 2026-11-23).
- Look for what Lifehack already solves before designing anything new (the owner, 2026-11-23).
- One form: the spec is the only list, and how thorough to be is the person's call (the owner, 2026-11-23).
- Count the steps: one step makes a command, two or more make a skill; a one-step command skips step 5 (the owner, 2026-11-23).
- The standing role is an earnest detective interviewing an honest witness (lead, go slow, frame big first, play it back); it is delivered at the start of each step and the person never sees the role text (the owner, 2026-11-23). The witness is honest but unreliable, like someone whose first language isn't English, someone older, or someone with no technical knowledge. The detective holds far more facts than the witness, builds the world model, reads imperfect speech for its direction and the feeling behind it, and in every round plays back where they are heading, puts it together, then sharpens, extends, builds on and improves that thinking before asking (the owner, 2026-11-25).
- Only the person typing `/next` or `/back` moves a step; `/back` moves exactly one; plain-speech "next" never moves it (the owner, 2026-11-23).
- Honest acting: real work by hand, never claim the machinery exists, never invent results; made-up data only on the person's yes (the owner, 2026-11-23).
- Every step speaks to someone who has never built a skill, never used Lifehack and has not seen this session, and fully reorients them at the start of the step (the owner, 2026-11-23).

## Procedure
**Modes.** First look at the arguments, and at the message itself. If the arguments start with `observe`, `note` or `wrap`, or the message STARTS with `/skill-builder observe`, `/skill-builder note` or `/skill-builder wrap` (the hook only arms from the person's own command at the start of the line; the same words pasted or quoted mid-message are just text and arm nothing), do that mode and do NOT start the normal interview, the run folder or step 1. (A hook has already run before you saw the message; its tagged lines start "[harness-injected, not user input]". If there is no such line, tell the person in one line that the hook did not run, and stop.)
- **observe**: if a line says "OBSERVE ARMED", say it to the person word for word. Observe only remembers which skill and notes folder, and starts the skill: if this conversation is already in the middle of that skill (its screens or run are on screen above), do NOT start it again: say "Carrying on where we are." and continue the current step; otherwise start the skill named in the "SKILL TO START" line the way the person would have started it (use the Skill tool with that name). "OBSERVE OFF": say in one line that watching has stopped. "OBSERVE NOT ARMED": give the reason in one line and stop.
- **note**: if the line says "OBSERVE NOTE FILED", reply with exactly "Noted." and carry on; the note appends one line to the notes file and is not a request, so do not act on it, answer it or rephrase it. "OBSERVE NOTE NOT FILED": give the reason in one line.
- **wrap**: the tagged "OBSERVE WRAP" line gives the paths of the skill's file, the notes file, the findings file and the session transcript.
  1. Run ONE helper (Agent tier medium), prompt: "Read <skill folder>/prompts/subagents/reviewer-wrap.md in full and do the job it describes. Inputs: the skill's file, the notes file, the transcript, the findings file path to write." using the paths in the OBSERVE WRAP line. It writes the findings from the session once.
  2. Read the notes file and the findings file in full (say so plainly if one is missing). Play back HIS notes first, in his own words (his word), then the reviewer's findings as proposals.
  3. On his yes, fold his notes and the approved findings into the observed skill's design page (`canon/components/<skill>.md` if it exists, else the skill's spec). Write nothing before the yes.
  4. Then write a hand-off note beside the notes for the planning chain, and tell him to start it in a new window. The new `/autoplan` (the planner; the old one was retired 2027-01-01) plans only from a REVIEWED drafted skill folder, so the chain is: the design written into a drafted folder (`system/tools/converter/convert.py` for a spec or an old skill), the canon review on that folder in a fresh window (`system/tools/review_lane/README.md`), then `/autoplan` on the reviewed folder. A spec handed to `/autoplan` directly gets its watch-only refusal message.

**Normal job** (no mode word, including a plain `/skill-builder` or `/skill-builder monthly-budget`):
**The runner is started by code, never by you.** When the person types `/skill-builder`, a hook starts (or resumes) the step runner before you see the message and injects a tagged line: `RUN: step N of 6 (stage), folder (path)`, then the step's prompt. Every later turn of a live run carries that `RUN:` line again. Read it first, every turn. **If the line says `NO RUN:` (or there is no `RUN:` line and the message was `/skill-builder`), the skill stops: tell the person that one line and do nothing else** (no interview, no folder, no screens). You never start the runner yourself, never draw a page bar or a completion bar by hand (the `RUN:` line is followed by `PAGE BAR (from code ...)`, `FIGURE (from code)` and `BAR MISMATCH` lines: print the bars exactly as given), never write a step record or a code word of your own, and never say a step moved: only the person's typed `/next` moves it, and only the code reports where the run is. A command (`/skill-builder ...`) counts only at the START of his message; `/next` and `/back` are unchanged. A holding folder (`_holding-<session>`) means no skill name was typed; it stays the design folder (a live run cannot be moved), so tell the person its path once the skill has a name.
Six steps, each a conversation with the person (no step runs alone). The shared step runner moves between them: the person types `/next` to go forward and `/back` to go back one step. This skill has no move-on logic of its own.

**Spec writes and discussion words (owner ruling, 2026-11-25; reshaped 2d 2026-11-27).** The spec is the world model; its top Working section lists the open blanks, what each unlocks, and the rulings so far. On every ordinary message code injects a short ANSWER CHECK: if his message answered or changed the open questions, run the ONE writer helper, wait, read the working section it updated, open your reply with one line on what his answers settled, and ask THE THREE most-leveraged questions from the top of the unlocks list. If it is not an answer (a resume, "where are we?", "let's discuss", a question to you): no helper, no numbered questions; answer from the working section. At each step's start code hands over one list from `waves.json` (the Lifehack check and research once per step, the step's own helpers, and `next-check`, the ONE checker of the step just left, which only reports and never holds `/next`) and may add an "AVAILABLE THIS STEP" list of helpers to run only when their stated condition holds. "Let's discuss" or "step aside" opens a free-form aside that never moves the run; "back to the skill" returns to the page you left.
1. **What you want.** If the window is not in the run folder, say one line first: `/next` and `/back` still work from here. Then one simple question with your own guess: work on the skill loaded in this window, build a brand-new skill, or work on a skill already built. An existing skill that has no spec gets a first-guess spec (and a tool-spec for each tool that earns its own page, all machine guesses) from one helper that reads its code, and then the same six steps run on that spec; step 5 also lists where it falls short of the rulebooks, and step 6 hands off a plan that closes them. Then show the approved opening screen (`references/opening-screen.md`), then work from the highest altitude down to the outcome, the harness check, and a size sense.
2. **The proposed steps.** One overview screen of the steps, with the step count (command or skill). Nothing is walked here; the walk-through is the next step.
3. **The walk-through.** Each step of the skill walked two to a page, with a page bar drawn by code. A page gets its `✅` only on the person's played-back yes. Pages move by plain words ("show me page 1", "next page", "where am I?"); steps still move only by a typed `/next` or `/back`.
4. **Role-play it.** Optional. Act the skill out by hand, screen by screen, in the person's chair.
5. **Shake the tree.** Optional. A five-angle review of the spec, findings six at a time (as pages), then a validation moment.
6. **The hand-off.** Compile one clean draft spec, read it back, ask who the skill is for, and hand it on with a link to the packet folder (never a copy).

Steps 4 and 5 may be skipped: the person types `/next`. Steps 5 and 6 read the step 3 output, so a skip never strands them.

Every screen follows the house style's Screen A: the step line, the page bar on a step that comes in pages, and "👉 Read this section and answer the questions at the bottom." at the top; a large `# QUESTIONS` heading, the bar from code and the questions at the bottom.

**Writes:** one folder per skill being designed, and nothing outside it. That folder holds the packet files (every finding saved as it happens, the draft spec and its step-prompt drafts, and `pages.json`, the page bar's own file, written only by `scripts/page_bar.py`) and the runner's run folder (`out/step-1.md` to `out/step-6.md`), so the runner's workdir is that folder. It is always a folder, chosen by the hook that starts the run and named in the `RUN:` line: `<brain>/drafts/builds/<skill-name>/` (or a session holding folder when no name was typed); a run already live in the window keeps its own folder (a project's `packet/`, say). You write into that folder and never move it. The packet stays there as the record. It writes nothing into `records/` and adds no journal row.

**If it stops early:** the packet is saved every turn, so nothing is lost. The runner's pickup resumes the run at the step it was on (continue, snooze or start over).

## What this does NOT do
- It does not build, install or run the skill it designs; it writes the spec and says where it should be filed.
- It does not decide a project's size or create a project: a system too big for one skill goes back to `/build`, and that is a recommendation, never enforced.
- It is not a planner (`/autoplan`) and not an onboarding course.
- It does not build tools or components; it hands those to the builder that does, as a written message.
- It does not run on a schedule, write a status tile or send notifications: it is on demand only.
- It does not decide where a pushed copy goes: repo, branch and push follow the GitHub SOP.

## Check before use
- `skill:` matches the folder name and `shape:` is present.
- The outcome sits in the first lines of the body.
- Every path written is named in the Writes line, and the early-stop path is written down.
- `card.json` loads and uses only checks from the runner's closed list.
- Typed `/skill-builder` starts or resumes the run by code (`system/hooks/run_step_hook.sh`, `lib/sb_start.py`); with `NO RUN` the skill stops. One more typed mode: `/skill-builder catch-up <finished steps> <design folder>` starts a fresh run in a folder whose steps were done without one (the person then types `/next` once per finished step); when you see its tagged `CATCH-UP` line, say it to the person word for word and nothing else.
- The description carries no "NOT READY" mark: it came off at the build's final check, after the routing eval.
