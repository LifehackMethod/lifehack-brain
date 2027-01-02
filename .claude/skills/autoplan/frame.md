# Frame: autoplan

## Desired outcome

A finished design (one drafted skill folder, or a family bundle) passes its canon review and becomes one build plan
the plan runner can carry out, right the first time: full value, no waste, ending filed, with the old copy
archived, the live copy checked by code, and the person's real run of the filed copy. [from canon] (the locked
frame of build-skill-v2, brief section 1: /autoplan "turns a finished design into a plan that is right the first
time it meets reality: full value, no waste. It runs the full canon review on the drafted skill folders before
anything is built.")

## Done lines

- No plan is ever written for an unreviewed design: step 02 sends every unreviewed member through the review lane
  (fresh context, sized by the lane's own rule); a failed review stops planning with its findings, held by the
  step runner's forbid check and by gather.py re-reading every review mark. [from canon]
- The landed plan passes the plan runner's draft gate (`system/tools/plan_lint.py` says PLAN-CLEAN), its parser
  reads every card with no MALFORMED line, and it holds build and prove cards, no writer placeholder, and an
  answer for every id. [machine guess]
- The plan's filing phase is intact, word for word as code wrote it, and every card in it is one the plan runner
  can carry out: re-review if the build moved the fingerprint, archive each old copy before filing, file, repoint
  fixed-path readers, read it all back by code, the person's real run of the filed copy, and the job switch-on
  when the design has jobs (both the person's stops), read back by code. [from canon] (PLAN: "His real use runs the
  migrated copy, not the draft"; scope K51)
- The plan's Review line says what happened, read from each `.review.json` and, at landing, from the checks that
  ran; never a fixed sentence. [machine guess]
- Every KEPT review finding, known mistake and build-list item is answered by name in the plan. [machine guess]
- One counters event per member went through `record.py` on a real run (none on a dry walk), or is kept as pending
  with the refusal said aloud. [machine guess]

## Decisions

1. [HITL] The writer seat is Opus or larger, for the draft and every rewrite, never Sonnet or GLM; every writer
   launch names model opus (the owner's ruling, 2026-11-24, restated for this build; his words are in the project
   brief, section 5, in his notes).
2. [HITL] [machine guess: the folder-place reading] Filing follows R119: the person's own skills to the personal
   skills folder, everyone's to the plugin. Code reads whose from the folder's place (inside the plugin:
   everyone's; else the person's own), the same signal conform's decisions.md check uses; the hand-over's answer
   overrides. (R119)
3. [from canon] Old copies are archived, never deleted, and before the new copy is filed; only one copy stays live;
   code checks which one loads, counting the folders that actually load (never every cached plugin version).
   (scope K51; G7)
4. [HITL] /autoplan runs the canon review on the drafted folders before anything is built (the locked frame,
   2027-01-01): step 02 sends every unreviewed member through the review lane, which sizes itself (full for a new
   kind, by difference for a known kind); the plan is then checked for value, failure modes and waste, never
   re-reviewed against canon (no double payment, scope G6).
5. [HITL] Round 2 is watch-only: an unreviewed input is not refused; it is reviewed first, and only a design the
   review passed is planned. A failed review ends planning with its findings (the fix goes into the design through
   its builder). Refusing at intake waits for the owner's yes on new refusals (OPEN 38). (the round's shared brief;
   scope G3/G4)
6. [machine guess] No stop for the person inside planning beyond the review's size check (and decision 13's one
   question): every step is alone; what is truly the person's becomes an `Owner: HUMAN` card in the plan, where the plan runner stops, plus the one
   page at the end (from the owner's "If everything's going well, it should just keep going").
7. [machine guess] The plan runner is the card runner behind the old /build (`build_run.sh`, `plan_queue.py`,
   `plan_lint.py`). Its builder cannot run commands, so a move, a copy or a review is a stop card whose Do names
   the one code command the session runs, read back by a later BUILD card (K-SCOPE G2 sends the old /build's callers
   away with it; if a new plan runner replaces it, the grammar check in `check_plan.py` follows it).
8. [from canon] The counters record planning as event `plan` (record.py's vocabulary has it); a refused record is
   kept as pending in the run folder and said aloud.
9. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K45: the smarter-way pass keeps a large model (opus),
   from "better over cheaper, large models allowed in the judging seats". Implemented as it already stood
   (prompts/06-review.md, the smarter-way seat names opus).
10. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K46: for Round 2 a family is reviewed once per member
    (N reviews), since the review lane has no family mode yet; a family mode goes on the builder-release-2 list
    ("once for a family", the build-skill-v2 frame's sizing rule). Implemented as it already stood
    (canon_review.py reviews each member on its own and says so).
11. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K47: the drafted folder carries the design packet, so
    the drafted folders are the whole input ("Newest material wins"). No code change.
12. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K48: one real yes per folder move (SC5, "few,
    well-chosen questions"). CARRIED, not built here: the filing phase already asks one yes per move (F2 per old
    copy archived, F3 per copy filed); the rote yes left is F1, the re-review check, which is a check and not a
    move. Clearing it by code means turning F1 into a BUILD card, and then a build that moved the fingerprint
    makes the plan runner fail the card instead of pausing for the re-review, which changes the plan runner proof
    (test_K2) and the fix-round route (review run 2 KEPT K9). That is not a small, local change.
13. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K49: "who is it for?" is asked once, and only when the
    folder's place and its decisions.md disagree (SC5, "few, well-chosen questions"). Built: intake.py says ASK
    ONCE and records the answer with `--for`; every other case code reads from the folder's place. This is the
    one exception to decision 6.
14. [machine guess] EXTRAPOLATED (coordinator, 2027-01-02), K50: a job is switched on per row as soon as its row
    is built, and the switch itself stays the person's yes (cron-jobs-sop section 12, "no job waits for a card").
    CARRIED, not built here: code cannot yet name a design's job rows (it finds jobs by a keyword over prose,
    review run 2 KEPT K10), and the rows are built in the writer's Phase B cards, so a per-row stop needs the
    job-row reader first. Until then the switch-on stays one `Owner: HUMAN` card (F7) after the real run.

## Never do

- Never write `.stamp.json`, `.review.json` or `reviewed` by hand or by a model. Approved by: the owner, in the
  locked scope (G4: no model's verdict opens a gate alone), 2027-01-01.
- Never write a plan for a design that has not passed its canon review. Approved by: the owner, in the locked
  frame (brief section 1), 2027-01-01.
- Never let a model other than Opus (or larger) write or rewrite the plan. Approved by: the owner, 2026-11-24.
- Never fold a finding that changes meaning into the plan before the person rules. Approved by: the owner,
  2026-11-17.
- Never delete an old copy; archive it. Approved by: the owner, in the locked scope (K51), 2027-01-01.
- Never switch a job on from a plan: it is the person's stop. Approved by: the owner, in the Round 2 plan
  ("Switching a job on stays his yes"), 2027-01-01.
- Never push. Approved by: the owner (only the owner pushes, GitHub SOP section 0c), restated 2027-01-01.

## Inputs

- A folder or bundle path, from the person: absent or not a folder, the starter stops and says so. [machine guess]
- The review mark, read by code: absent or not reviewed, step 02 runs the review lane on it first. [from canon]
- The review report in the notes folder: absent, the packet says so aloud and the writer names it in the plan.
  [machine guess]
- The notes folder setting: absent, every script stops; never a guessed folder. [from canon] (data-layout: no
  fallback)
- "Who is it for?" from the hand-over: absent, code reads the folder's place; when the place and decisions.md
  disagree, the person is asked once at intake (decision 13). [machine guess]

## Code does / model does

- Code does: whether each member is reviewed (before and after the review), the review lane's commands, the rule
  sheet, the gap list, the packet, the skeleton with its Review line and filing phase, the lint and flags, the
  landing checks, the one page, the counters, and every filing move and read-back. [machine guess]
- Model does: the review lane's readers and merge (its own seats), the plan's build and prove cards and its
  answers by name (Opus), the plan's value and failure-mode reviews (Sonnet), the smarter-way pass (Opus), the
  blind check (Sonnet), merging findings. [machine guess]

## Status

Drafted 2027-01-02; review run 1 failed (12 HIGH); redrafted the same day for those findings; not reviewed.
[machine guess]
