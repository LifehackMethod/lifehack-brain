# History log for skill-builder.md

Text cut or moved out of the SOP, copied verbatim first. Append-only.

## 2026-11-24 - reason: canon update round 2, 2026-11-24: citation-lint fix; path and line numbers separated, no change of meaning

~~~~
1. **Optional steps in the shared runner** (formerly item 12): his word, "if number four is pretty easy to fix let's just do that". BUILT on the plugin's V2 branch: commit e9632fbb (2026-11-23), "a card step marked optional passes as skipped by the person, only on the person's /next turn; the AI can never skip" (`system/parts/stage_runner.py:339-343, 682-712`; read from the local copy of the plugin on 2026-11-24). CLOSED (coordinator, 2026-11-24): read back on GitHub, origin/V2 carries e9632fbb (2026-11-24); the build re-reads it at its start. So the card marks steps 3 and 4 `optional`; a skip is the person's own `/next`; the §4 fallback (a one-line skip screen for a runner without the field) is NOT built. ⛔ (note 2026-11-24: verbatim copy; the file is `system/parts/stage_runner.py`, and /next is a hook command, not a skill folder.)
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-skillbuilder: bite one, run 20261130T105800-f6de

~~~~
  5. **The hand-off.** LEADER MODE: the person is no longer doing the work, so there is no question section; the step tells them plainly what was made, what happens next and what they do, "gently directionally accurate", never an invented question; the only questions are real open ones (the parts round's, and "who is this for?" when unknown). First a quick parts round with the tool builder, only when a part is owed (5.0), then it compiles one clean draft spec and reads it back as a readout, at three altitudes: "we have not built this skill yet; make sure the readout is correct"; the "go ahead and build this skill?" moment is the person's `/next` after "if the readout is right, type /next and I'll hand it over" [inferred]. WHO IS IT FOR?: asked once, into the destination: for me → `~/.claude/skills/<name>/`; for everyone → inside the Lifehack plugin repo, on a branch, offered back as a PR (`canon/manual.md:963`); repo, branch and push routing follow the GitHub SOP (§0c), never this skill. TWO hand-offs: a technical one for the next AI and a plain on-screen one for the person. Everything gathered goes to /autoplan (most likely) or back to the main project window: the design on top, treated as settled, plus the whole packet, research included, so nothing is researched twice (supersedes the older "only the spec"); the packet is also filed as the record. THE ENDING, corrected: there is no extra stage after the build. /autoplan makes the plan, and the plan's FINAL step sharpens and finalizes this draft spec with everything the build discovered (code, JSON, checkers, telemetry), then files the skill and its spec in the right place: for most people `~/.claude/skills/<name>/` (`canon/build-conformance-sop.md:49`). A coordinator window and a build window after /autoplan are best practice, never required.
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-skillbuilder: bite one, run 20261130T105800-f6de

~~~~
│         ⑂ who is it for? `→ CODE (for-me|for-everyone|none-of-these)` (asked once, skipped when already known). It is Screen B's single question: the question on one line, then its one line with the three tags, "*Recommendation:* just for you · *Confidence:* <…> · *Load-bearing:* <…>"; no other question appears on the screen · for-me → filing "for me" (`~/.claude/skills/<name>/`) · for-everyone → filing "for everyone" (the plugin repo, on a branch, offered back as a PR; canon/manual.md:963); repo, branch and push follow the GitHub SOP §0c, never this skill (L27)
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, LN-skillbuilder: bite one, run 20261130T105800-f6de

~~~~
| Who is it for (where a person's build is filed) | plugin canon/manual.md:963 (where-things-live) |
~~~~

## 2026-12-19 - reason: canon update 2026-12-19, S8-4: completion-figure line extended with per-turn check fact

~~~~
- **The completion figure** (L17) [inferred method]: computed by code as the share of the form's slots that are filled AND confirmed (not `[inferred]` or `[hypothesis]`), every open §8 item counted unfilled, stale sections not counted; informs and never insists.
~~~~
