# History log for context-injection-sop.md

Text cut or moved out of the SOP, copied verbatim first. Append-only.

- 2026-11-16: landed in round four, canon-files checked, on Enver's 'land it'.
- 2026-11-16 (landing commit, citation check): References line for `buried_command_hint.sh`, old wording "names a `/command` that appears mid-message" became "names a slash command (for example `/save`) that appears mid-message"; the placeholder read as a missing path. ⛔ old placeholder, not a file.

## 2026-11-16 - reason: step 4b (round five), CI3 (FIX: a stale citation or detail, no change of meaning), on Enver's 'land it' (old wording, word for word)

~~~~
- **Rulings behind this SOP:** `canon/hook-sop.md` (when and which kind; the inject channel, fail posture and per-turn ceiling at §3); `canon/hook-contract.md` (mechanics, Deploy & Verify, restart); `canon/knowledge-altitude.md` (floor shape, the altitude test); `canon/desk-building-sop.md` §4 (desk loading); `canon/data-layout.md` (where the floor's files live); `canon/skill-building-sop.md` (the preview limit); `canon/canonical-principles-sop.md` §7.0 (trust by location); this SOP's history file.
~~~~

## 2026-11-16 - reason: step 4b (round five), CI1 (FIX: a stale citation or detail, no change of meaning), on Enver's 'land it' (old wording, word for word)

~~~~
- **not built yet:** the loader reading the root canon from canon's folder map. Serves: not yet in canon.
~~~~

## 2026-11-16 - reason: step 4b (round five), CI2 (FIX: a stale citation or detail, no change of meaning), on Enver's 'land it' (text added; nothing left the document)

## 2026-11-24 - reason: canon update 2026-11-24, card 41g: the delegation standing hook is built and registered (hooks/hooks.json), so this not-built-yet line is stale

~~~~
- **not built yet:** the delegation standing hook committed and registered in the plugin's `hooks/hooks.json` (on origin its only copy sits in the archive). Serves: this SOP's principle that text counting as the person's own request rides in the person's turn.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-context/RC-ctx: bite one, run 20261130T105800-f6de

~~~~
- If desk canon is involved → check `/read` does not load it a second time: `/read`'s Step 0.6 skips desk canon the loader already printed (`canon/manual.md:594`), held by the instruction alone (`canon/manual.md:566`). → SOP Procedure, Change the session-start stack 3
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-context/RC-ctx: bite one, run 20261130T105800-f6de

~~~~
- **Every turn:** the delegation standing line, unconditionally (an operator file can replace its text); and, only when they have something to say, the buried-command hint, the numbers check, the build-SOP pointer, the work-altitude restatement (once per context-size bucket), the scratchpad depth nudge, which is also the hand-over nudge (it advises `/save` and a fresh session; at most once per 100k-token bucket past its switch threshold, and only while a scratchpad is active), the plan-written notice, the project-manager line (once per arming), the save-routing hint, and an armed skill's anchor.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-context/RC-ctx: bite one, run 20261130T105800-f6de

~~~~
   - **Expect:** `/read`'s Step 0.6 skips desk canon the loader already printed (`canon/manual.md:594`); this is held by the instruction alone, with no conformance friction behind it (`canon/manual.md:566`).
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-context/RC-ctx: bite one, run 20261130T105800-f6de

~~~~
- `system/hooks/inject_work_altitude.sh` — asks the session to restate its three altitudes, once per context bucket.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-context/RC-ctx: bite one, run 20261130T105800-f6de

~~~~
- `system/hooks/scratch_sweep_nudge.sh` — scratchpad depth nudge, at most once per 100k-token bucket past the switch threshold, only while a scratchpad is active.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
> - **harness brief** — the plugin root's `CLAUDE.md`, printed at session start by `system/hooks/emit_harness_brief.sh`.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, S8-7: wording update

~~~~
- If the model has to read something at end of turn → end-of-turn checks and the scratchpad capture gate can bounce the turn with a message the model reads; stderr on Stop (the session recorder's "/save was not called" note) reaches the person and not the model. → SOP Desired Outcome; Principles
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- If it is the harness brief → it is edited only in the plugin root's `CLAUDE.md`, which the emitter reads at run time; if the brief is wrong, fix that file once and do not patch a copy anywhere else. → SOP Procedure, Change the session-start stack 1; When Something Goes Wrong; Principles
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- If checking the whole stack → in a fresh window the session-start output shows the brief once, the loader's header and closing line once, and either the desk's canon or a line saying why none loaded; a turn with nothing to say carries only the delegation line; the loader and brief tests in `system/hooks/tests/` pass. → SOP Desired Outcome, How to check
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- One source, no copies: read the harness brief at run time from the plugin root. → SOP Principles
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- **Loaded by Claude Code itself, no hook:** `CLAUDE.md` from the opened folder, every folder above it, and the user's home Claude folder (`system/hooks/emit_harness_brief.sh:8-10`), along with the `.claude` instructions, skills and agents of every folder above the start folder (`canon/build-conformance-sop.md:95`); the person's untracked `CLAUDE.local.md` beside the repo's `CLAUDE.md` (`docs/LOCAL-INSTRUCTIONS.md:3-6`); and the description line of every installed skill and agent, which is what Claude matches a request against (`canon/skill-building-sop.md:113-115`).
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
  - The harness brief: the plugin's own `CLAUDE.md`, read at run time from the plugin root. A plugin's `CLAUDE.md` is in none of the places Claude Code auto-loads, so this hook is how a plugin user sees the brief (`system/hooks/emit_harness_brief.sh:7-15`). It stays quiet when a byte-identical copy already loads from the working folder or above, and says so when it cannot deliver.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, S8-8: wording update

~~~~
- **End of turn:** end-of-turn checks and the scratchpad capture gate can bounce the turn with a message the model reads; the session recorder's "/save was not called" note goes to stderr on Stop, which the person sees and the model does not (`system/hooks/session_flight_recorder.sh:170`).
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
**How to check:** in a fresh window, the session-start output shows the brief once, the loader's header and closing line once, and either the desk's canon or a line saying why none loaded; a turn with nothing to say carries only the delegation line; the loader and brief tests in `system/hooks/tests/` pass.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- **One source, no copies: the harness brief is read at run time from the plugin root.** Why: a hand-kept copy has nothing that updates it; the brief once carried several false lines and was rewritten once against source (commit `62b3b08`, 2026-10-30). Change if: a second reader needs a derived document and a check that keeps it matched to source exists. Evidence: OBSERVED — commit `62b3b08`; `system/hooks/emit_harness_brief.sh` SIGNPOST.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- **Words used here:** **injector** — anything that puts text into a session without the person typing it. **Floor** — the context loaded at every session start. **Harness brief** — the plugin root's `CLAUDE.md`, printed at session start. **Fail posture** — what a hook does on its own failure: `open` (carry on quietly), `degrade-safe` (carry on and say so), `closed` (block). **Wallpaper** — text repeated so often the model stops attending to it. **Plane** — where text sits relative to Claude Code's own instructions: the system prompt or the person's turn. **Brain folder** — the folder the person's notes live in. **Conformance friction** — code that makes a wrong action pause, prompt or stop: a sign (a refusal on a first attempt that gives one specific instruction), a speed bump (stops the action the first time and passes once acknowledged), a reason gate (stops until a reason is given), or a hard block (refused every time, kept for a few particular things; the full ladder, with a door and a pop-up between reason gate and hard block, is `canon/build-conformance-sop.md` §5.11).
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- `CLAUDE.md` (repo root) — the harness brief; the source the brief emitter prints.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, W-PL6-canon: wording update

~~~~
- `system/hooks/emit_harness_brief.sh` — prints the plugin root's `CLAUDE.md` once per session; skips when a byte-identical copy already loads; fail posture `open`.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, S8-5: wording update

~~~~
- `system/hooks/end_of_turn_checks.sh` — end-of-turn checks; can bounce the turn. A speed bump.
~~~~
