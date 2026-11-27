# Skill builder machinery, retired 2026-11-27 (round 2d: take machinery out)

Moved here with `git mv`, never deleted. Why: the live design session of 2026-11-27 gave about one productive turn in ten; every message
fired helper waves (about 66k tokens to save nothing), receipts checked too early, and the spec writer saved nothing on the component builder spec.
Round 2d keeps one writer helper per answered round, one checker per `/next`, and one wrap reviewer.

- `briefs/`: the per-answer checkers (save, heal, harness findings, draft spec, step prompts, spec update, skill reading), their shared base,
  the questioner (the talking AI now asks the three questions), the spec updater (the writer keeps the spec current) and `packet-writer.md`
  (no step ever called it; the writer helper appends the packet files).
- `tools/observe_review.sh`: the live background reviewer after every turn of a watched skill; replaced by `reviewer-wrap.md`, run once at wrap.
- `tests/`: suites for the records applier, the spec reporter and the receipt/gate paths that no longer exist.

Edited in place, so older versions are in git history only: `system/hooks/lib/sb_waves.py`, `sb_spec.py`, `sb_start.py`, `waves.json`,
`observe_ups.sh`, `end_of_turn_checks.sh`, the step prompts.
