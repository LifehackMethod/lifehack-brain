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
