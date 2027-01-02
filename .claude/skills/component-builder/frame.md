# Frame: component-builder

## Desired outcome

The builder as the builders' frame names it (locked 2027-01-01): "`/component-builder` builds a whole family of skills, or a
whole desk, in one conversation. The person talks only about the top, what they want and why; every skill and tool
underneath is drafted from those same decisions, so the parts fit together. A small input buys weeks of work, and a
beginner always knows what is expected of them. It hands over every part as a drafted skill folder, ready for the
canon review." Its first real job is migrating an existing desk onto the foundation. [HITL]

## Done lines

- Every part of the family exists as a folder that passes `system/tools/conform.py --json`, stamped `drafted` by
  code, and points up to one parent frame drafted from the same decisions. [from canon]
- The person answered only questions that were theirs (the top at the listen stop; keep, drop, on-demand and taste
  at the pieces stop); every other line is a labelled best guess. [HITL]
- In a desk migration: the baseline was recorded before anything changed; every old skill was read through the
  converter with its loss log; every open review finding code saw at intake has a fate in the decision set, proven by
  code at the conform step, matched by review and id; the desk's shape (card, purpose, open loops) and each job's
  keep-or-on-demand answer with its routine drafted are in the decision set. [HITL]
- One review bundle for the family is handed over, and the person has the exact line to paste into a fresh window.
  [machine guess]
- The counters hold one `draft` line per part (wall time, steps drafted, decisions asked; tokens when known).
  [from canon]

## Decisions

1. The moments the person sees, carried from his design of the builder (five steps, FB 61): the frame (here: listen), the pieces, the bite and the meal (here: one drafting run with no stop inside it), and the hand-off; the review that used to sit inside the builder now runs in `/autoplan`'s lane, in a fresh window. [HITL]
2. The person talks only about the top; steps, files and tools are never asked about. [HITL]
3. At most three questions a round, most leveraged first, each in the house style's question block with a recommendation, a confidence and how load-bearing it is; the person is never asked what could be looked up. [HITL]
4. Only the person's typed /next or /back moves a talk step; the alone steps advance on a verified pass. [from canon]
5. Reuse before building: code shortlists the whole inventory, a helper judges by meaning, and every piece is marked reuse, fix or new before anything is drafted. [HITL]
6. The model writes one decision set; code (the shared drafting engine) refuses it by name on any fault and writes every slot, never a spec document. [machine guess]
7. In a desk migration the baseline comes first, and the step that records it cannot pass without it (a code check). [HITL]
8. A needed part that was not on the person's list is drafted marked new and unapproved, and held for them at the hand-off. [machine guess]
9. The builder cannot finish on a failure: the conform step's verdict is code's, and a FAIL holds the run. [from canon]
10. This window never reviews what it drafted: the review runs in a fresh context. [from canon]

## Never do

- Never build, review, push or switch a job on: it designs only (his ruling K12). Approved by: the owner, on 2026-12-22 (the date of the spec run that recorded it [machine guess]).
- Never move past one of the person's stops without their typed /next (his ruling K13). Approved by: the owner, on 2026-12-22 [machine guess: the date].
- Never put anything personal into a plugin folder it drafts (his ruling K16). Approved by: the owner, on 2026-12-22 [machine guess: the date].
- Never make the person the technical lead (his ruling K21). Approved by: the owner, on 2026-12-22 [machine guess: the date].
- Never edit an old skill, a job row or a finding in a migration: they are read as input only. Approved by: the
  project coordinator, on 2027-01-02.

## Inputs

- The person's words about the top. If absent: the listen stop asks, with a guess; nothing is drafted before their
  "yes, that's it".
- The mode (new family or desk migration), from how the person started it. If absent: the first screen's guess asks
  which, with a recommendation.
- In a migration, the baseline record. If absent: the open step does not pass (code's forbid check), and the person
  is offered the baseline run first.
- In a migration, the desk's old skills (the copies that load), job rows and review reports, found by code. If
  absent or failed: intake writes an `INTAKE FAULT:` line by name and exits non-zero, and the open step does not pass
  (code's forbid check); a desk with truly no review report passes only with the person's stated reason.
- The plugin's inventory (toolbox, register, shared parts). If absent: the system check says "failed" plainly and the
  pieces stop marks every piece as unchecked.

## Code does / model does

- Code does: moving the steps (the shared runner); recording the baseline, old material, every finding's text keyed by
  review and id, and every job row (intake); the
  inventory shortlist (candidates); refusing a bad decision set by name, writing every folder slot, stamping, counting
  (the drafting engine); the conform verdict and the fate check (finish_check); the review bundle's fingerprints.
- Model does: listening and playing back; the search by meaning over the shortlist (one helper); sorting the pieces
  into reuse, fix or new; writing the one decision set from the person's answers.

## Status

Drafted 2027-01-02 (Round 2 of the builders project) as a folder per the contract; stamped `drafted` by code; not
reviewed (reviews run elsewhere, in a fresh context). Its design inputs were the seven meal specs of 2026-12-25, put
through the converter first (the builders help build themselves). [machine guess]
