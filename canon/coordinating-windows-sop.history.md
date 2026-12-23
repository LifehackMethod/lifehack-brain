# History log for coordinating-windows-sop.md

Text cut or moved out of the SOP, copied verbatim first. Append-only.

- 2026-11-16: landed in round four, canon-files checked, on Enver's 'land it'.

## 2026-11-16 - reason: step 4b (round five), CW1 (FIX: a stale citation or detail, no change of meaning), on Enver's 'land it' (old wording, word for word)

~~~~
- **Rulings behind this SOP:** `canon/build-conformance-sop.md` §7 and §8 (canon); `canon/canonical-principles-sop.md` (the handoff routing at :1094-1095, verification by independence at :1113-1120, failure modes at :1334 and :1366, the hand-off do-not-retry at :1043-1046, one unit first at :686, the seam and one writer per path at :926 and :930) (canon); this SOP's history file. Accepting a helper's work: `canon/helpers-and-model-routing-sop.md`.
~~~~

## 2026-11-24 - reason: canon update 2026-11-24, card 33a: his 2026-11-17 ruling that windows can talk freely to each other

~~~~
- **Windows reach each other through the coordinator, routed by live address; a lead and its own build window may talk directly.** Why: a coordinator that is bypassed loses its picture, and a window reopened from an old conversation keeps its old name but gets a new address, so a name alone can route to the wrong window. Change if: windows messaging each other directly are seen leaving the coordinator's picture complete. Evidence: OBSERVED — one dated source, 2026-11-06.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, RC-seam: parallel helpers join windows; line refs

~~~~
- If windows will work in parallel → first agree which window writes which file (one named writer per path), and record it in each window's starting brief. Append-only writing does not stop two writers forking a file. → SOP Principles; Work 1
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, RC-seam: parallel helpers join windows; line refs

~~~~
- **Before windows work in parallel, settle the seam: which window writes which file.** Why: coordination at the seam, not capability, is where multi-agent work fails, and append-only writing does not stop two writers forking a file — one named writer per path does (`canon/canonical-principles-sop.md:926`, `canon/canonical-principles-sop.md:930`). Change if: parallel windows with no agreed writer per file are seen producing no overwrites or conflict copies. Evidence: RESEARCHED — `canon/canonical-principles-sop.md:926`, `:930` (§8 practices, outside evidence).
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, RC-seam: parallel helpers join windows; line refs

~~~~
1. **Do:** before parallel work starts, agree which window writes which file, and record it in each window's starting brief.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, RC-seam: parallel helpers join windows; line refs

~~~~
- **Rulings behind this SOP:** `canon/build-conformance-sop.md` §7 and §8 (canon); `canon/canonical-principles-sop.md` (the handoff routing at :1094-1095, verification by independence at :1113-1120, failure modes at :1334 and :1366, the hand-off do-not-retry at :1043-1046, one unit first at :686, the seam and one writer per path at :926 and :930) (canon). Accepting a helper's work: `canon/helpers-and-model-routing-sop.md`.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, RC-seam: parallel helpers join windows; line refs

~~~~
- **not built yet:** detect two windows writing the same scratch or plan file, and say so. Serves: one named writer per path (`canon/canonical-principles-sop.md:926`).
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS-P-152: work not in plan is suggested, not started

~~~~
- Act only on an approval that is the person's explicit yes and traces back to their own words. "Let's discuss", a question or an off-hand remark means change nothing — no files, no messages, no actions — until the person says go. → SOP Principles; Carry 3
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS-P-100: project lock does not expire on a timer

~~~~
- **A window's project and plan are fixed for its life — a hard block.** The first well-formed arm writes a lock; arming a different project or plan, or clearing it, is refused. Only a new window, or the person's own words in their own prompt, changes it (`system/hooks/pm_flag.sh`, `system/hooks/plan_flag.sh`). `/project-manager` arms both; `/checkin` (refused until something is armed) explains the refusal when a different project is asked for. The grant from the person's words is minted only from the raw prompt (`pm_persist.sh`), and a speed bump (`guard_pm_flag_store.sh`; matches command text, so it can be worded around) slows anything else that writes the flag store.
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS-P-105 + COMPASS-P-170: few questions at a time

~~~~
- **When something does go to the person, the window says first whether they are needed, then, where the answer is known, brings a finished solution to approve: the exact steps, and what they should see after each; where the person is still unsure, it brings an honest open question with its best guess.** Why: the person's attention is the scarce thing, and a question that could have been worked out spends it; a build window whose plan answers the question keeps going, and only what the person alone can do (a push, a delete, a click only they can make) goes up. Change if: open questions brought to the person are measured costing them no more time than prepared solutions. Evidence: OBSERVED — the person's own instruction of 2026-11-11 to surface solutions for his approval, and of 2026-11-03 not to solution where still unsure (canon), in use since.
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS-P-152: work not in plan is suggested, not started

~~~~
- **An approval is the person's explicit yes; "let's discuss" and a question mean change nothing yet.** Why: windows have sent work on "let's discuss" and had to stop it, and the person has had to repeat that nothing changes until they approve. Change if: windows that treat discussion as approval are seen causing no reversals across several builds. Evidence: OBSERVED — incidents on 2026-11-04 and 2026-11-05 in separate windows.
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS run: line citations into canonical-principles-sop moved +2 when 7.0c landed (988→990, 992→994)

~~~~
- **Before windows, or the helpers a window spawns, work in parallel, settle the seam: which window or helper writes which file; a helper's brief names its output path.** Why: coordination at the seam, not capability, is where multi-agent work fails, and append-only writing does not stop two writers forking a file — one named writer per path does (`canon/canonical-principles-sop.md:988`, `canon/canonical-principles-sop.md:992`); the same logic holds for parallel helpers, whose hazard was seen in `canon/build-conformance-sop.md` §7.1 and §7.2. Change if: parallel windows or helpers with no agreed writer per file are seen producing no overwrites or conflict copies. Evidence: RESEARCHED — `canon/canonical-principles-sop.md:980`, `:984` (§8 practices, outside evidence).
~~~~

## 2026-12-23 - reason: canon update 2026-12-23, COMPASS run: line citation into canonical-principles-sop moved +2 (988→990)

~~~~
- **not built yet:** detect two windows writing the same scratch or plan file, and say so. Serves: one named writer per path (`canon/canonical-principles-sop.md:988`).
~~~~
