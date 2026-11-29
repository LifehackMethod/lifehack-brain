---
id: system-work-altitude-doctrine
title: Work Altitude — the two altitudes a session names before it works
record_type: doctrine
created_at: 2026-08-05
updated_at: 2026-11-29
status: active
authority: user
---

# Work Altitude

> **What a session should do:** state, periodically and unprompted, what it is doing at
> **two altitudes** (5,000 ft and 10,000 ft) — and say plainly when there is no larger frame. Read when the `inject_work_altitude`
> hook fires, or on `/altitude`. Lives LOW on purpose: the hook carries the operative question, so nothing
> here needs to load into every conversation.
>
> **This is [`intent-doctrine.md`](intent-doctrine.md) applied to WORK.** The parent principle says every *object*
> declares its intent. This is the same principle pointed at the *job in front of you*: the work declares which
> intent it is serving, at two levels of zoom.
>
> ⚠ **NOT the same thing as [`knowledge-altitude.md`](../canon/knowledge-altitude.md).** That doctrine governs **where
> a piece of knowledge gets FILED** (global canon → desk → sub-folder → deep). This one governs **the zoom
> level of the WORK you are doing right now.** Same word, two different objects. They share a parent and
> nothing else.

## 1. Why this exists

a recurring, illustrative operator complaint: *"a lot of times when I'm trying to work on something, it gets pulled
into the wrong altitude… constantly Claude is pulled into the lowest altitude and it loses its perspective."*

That's a three-altitude filter being invoked by hand, and finding it worked. Anything that has to be re-typed by hand is a
missed system patch, so it became a hook.

**The failure this prevents** is not ignorance — a session at ground level usually knows the code fine. It is
**losing the reason**: fixing the file correctly while forgetting that the fix exists to serve a seam, and
that the seam exists to serve something being built. A fix that is locally right and globally pointless costs
more than a bug.

## 2. The two rungs, and where each is read from

| rung | the question | read it from |
|---|---|---|
| **5,000 ft** | What does this sit inside? | the plan's `Phase ▸ Feature`, **or** the seam-neighbourhood this code interlocks with, **or** the generalizable learning this fix is producing |
| **10,000 ft** | What is this ultimately for? | **the brief's desired outcome** — or a standing goal that sits above every brief, which is what `<notes>/canon/canon.md` is for |

**The 10,000-foot view is not capped by the project.** A brief's desired outcome is the usual answer and the
first place to look, but it is not the only legal one. Sometimes the real reason for the work sits *above*
every brief — *"we are fixing this skill because we want a machine that builds better skills"* is a 10,000-foot
view that no brief contains. Reading the rung strictly off the brief will confidently return the project's
goal and silently drop the thing that actually motivated the work.

**Read them, don't compose them.** When a brief or plan exists, the higher rungs are a **lookup**, not a
reflection. Open the file and quote it. A rung you wrote from memory is not a rung.

## 3. The answer shape, and the retired closed set

> **2026-11-29: answer shape changed to three lines every fire, on the owner's word.** The check used to
> let a window answer with one word, and that hid drift. It now asks for the three lines every time, even
> when nothing changed, so the owner can see the frame move.

The shape (what the hook asks for):

    10,000 ft — <what this is for>
     5,000 ft — <what it sits inside>
    ground    — <what you are touching now>

**Retired, not deleted: the four-word closed answer set.** The hook used to accept exactly one of `FRAMED`
(both rungs named, each traceable), `PARTIAL` (one rung named, the missing one named as missing), `NO-FRAME`
(no larger frame, a correct answer) or `UNCHANGED` (same as the last check, one line). A single word
hid a stale or invented frame, so the set is retired. Its one lasting idea lives on inside the lines:
**a rung with no frame says so plainly, never invented** (for example `5,000 — none written`).

## 4. A missing rung is said plainly, and that is correct

The seam shape (canon: `canon/canonical-principles-sop.md` §5.6a, `canon/skill-building-sop.md`) says a
bounded answer needs a legal way to say *"nothing was decided"*, because a model handed none will
manufacture a decision that code cannot tell from a real one. That idea carried the old `NO-FRAME` member
and now carries the "none written" line:

- **Self-contained work is a real and common shape.** Renaming a variable, fixing a typo, correcting a path —
  these genuinely sit inside no seam and serve no larger goal beyond being correct.
- **Without a legal "none," every trivial fix grows a fabricated 5,000 and 10,000-foot view.** That is
  confabulation, it reads exactly like the real thing, and it trains the reader to skim the block — which
  kills the mechanism inside a week.
- **"None written" is not a failure and should not be scored lower than a named rung.** Answering it honestly is the
  behaviour this doctrine wants. Anything that makes it harder to say than a named rung is a
  defect in the hook, not in the session.

This is the same discipline as `CLAUDE.md` → *"Confidence needs a source"*: label the absence, never
assert into it.

## 5. Length of each line

Short: one line per rung, quoted from the brief or plan where one exists. Printing the same three lines
when nothing moved is intended; the repetition is the receipt. **Expand into prose only on a DRIFT** —
when the work has moved away from the 5,000 or 10,000-foot view. That drift is the one thing worth
interrupting a human for.

## 6. What fires this

- ✅ **`system/hooks/inject_work_altitude.sh`** — a `UserPromptSubmit` INJECT hook, registered. It fires
  once per 50,000-token bucket of context, offset 10,000 tokens, and again immediately after a compaction
  (detected as the token count dropping below its own watermark). Tune both with `ALTITUDE_CAPTURE_EVERY`
  and `ALTITUDE_OFFSET`.
  ⚠ **The offset carries a lesson that is worth more than the number.** In the system this came from it
  was a bet on firing about one turn before a sibling capture hook, so that captured decisions were filed
  by a session which had just restated its frame — and an adversarial audit on 2026-08-05 refuted the bet:
  it only wins when a single turn adds fewer than 10,000 tokens between the two checks, and a tool-heavy
  turn (85k → 150k in one step, demonstrated) inverts the order silently. That sibling hook is not part of
  this repo, so the bet is moot here and the offset survives only because it staggers the fire points off
  round numbers. **An ordering that nothing reports is not an ordering you have.**
- ✅ **`/altitude`** — sets both rungs by hand for work that has no brief and no plan but does have
  a real 10,000-foot view. Also prints the current read on demand.

The hook prints the brief's own 5,000 and 10,000-foot lines into the session, with the real values.

## 7. Self-application

This doctrine governs how a session orients itself; it does not need to load into every conversation, because
the hook carries the operative question. Full text lives here (low, on-demand); `CLAUDE.md` carries a pointer
only. If we ever want to paste this file into `CLAUDE.md`, that is the doctrine failing `knowledge-altitude.md`
§8's test — don't.
