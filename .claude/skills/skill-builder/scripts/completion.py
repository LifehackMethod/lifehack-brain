#!/usr/bin/env python3
"""completion.py — Caller: step prompt 5 (step-5-shake-the-tree.md, the prep report 4.0 and the
validation moment 4.6) and step 6 (step-6-the-hand-off.md, 5.3's Screen B): wherever the house
style's figure line `<the bar from code> <the figure from code>% · *<the footer phrase from code>*`
is rendered for the draft spec.
Sub-step: computes the draft spec's completion figure BY CODE, never by the AI (form's "READY FOR
THE PLANNER?", and spec §10: informs and never insists).
Usage:
    completion.py --spec <path to draft-spec.md> [--timeout 20] [--counts]
    (also imported by system/hooks/lib/sb_spec.py, the spec reporter: counts() gives total / filled / confirmed, so there is
    ONE counter; --counts prints those three numbers. A form blank whose `>` is on a later line, and the paragraph that
    follows an *Example:* line, are handled the same way for both.)

What counts (from the skill-spec's READY FOR THE PLANNER section; READ BOTH the three new labels and the old marks):
  A SLOT is a line in the counted sections (COVER SHEET through §6, the record: RESEARCH FOLDED IN, DECISIONS, ROUTED NOTES,
  and the open §8 items; the LEGEND, the form header, every `▲ Ground` section (§7, §9, §10, §11, G) and *Example:* lines are
  excluded) that carries one of the form's line-kind marks or a label. DONE means FILLED and CONFIRMED. Per line, first rule
  that fires wins (a mark inside a `code span` is the form mentioning it, never a mark on the line):
    1. `[stale]` (or a trailing `· stale`)                      -> slot, NOT done (stale is never done)
    2. `[machine guess …]`, or the old `[inferred]`, `[hypothesis]` (the exact old strings)
                                                                  -> slot, NOT done (a machine guess is never confirmed; the
                                                                     weakest label on a line wins)
    3. `[from canon …]` or `[HITL …]`                           -> confirmed; the label text is blanked before the next rule,
                                                                  because a canon quote may hold `<…>` or `[…]`; a HITL label whose
                                                                  ruling is still the placeholder `ruling <n>` is NOT confirmed
    4. an unfilled blank `<…>` still present                      -> slot, NOT done (not filled)
    5. confirmed, or the old `[builder's choice]`, or `(D<n>)`   -> slot, DONE
  OLD MARKS COUNT EXACTLY AS BEFORE ROUND 2E: the old `[said …]`, `[ruled N]` and `[inferred — …]` (with a tail) are not read as
  labels, so an old spec's figure does not move. A spec that mixes old and new marks follows the new rules for its new labels only.
  Each OPEN §8 item (## 8. OPEN — NOT YET DECIDED, numbered lines) is one extra unfilled slot.
  FOR THE PLANNER AND THE BUILD and READY FOR THE PLANNER sections are NEVER counted. The figure is information; it is not the
  test for when design can stop.

Output: ONE finished string on stdout: `<bar> <figure>% · *<phrase>*`, the house style's figure
line. The bar is ten segments, `▰` filled / `▱` empty, filled = round(figure/10).
Band edges (recorded here per the task; the house style fixes only the phrases and the ~90% edge —
the 50% edge for "mostly filled" is this script's judgment call, chose because "mostly filled, with
some gaps" reads as at least half):
    figure <  50 → *not ready to move on*            (important parts still undecided)
    figure <  90 → *wouldn't recommend moving on yet* (mostly filled, some gaps)
    figure >= 90 → *probably okay to move on*         (the house style's own edge)

Exit codes (distinct, documented):
    0 PASS — figure printed; or NOTHING printed when there is no figure to give (zero countable
             slots — judgment call: the task's "prints NOTHING (and exit 0)" rule is taken literally).
    1 FAIL — never used: this script reports a figure, it does not gate.
    2 COULD-NOT-CHECK — spec path missing/unreadable, bad args, or the timeout fired (loud refusal,
             nothing else).

Writes NOTHING anywhere (stdout only) — it never gates and never writes.
"""

import argparse
import os
import re
import signal
import sys

DEFAULT_TIMEOUT = 20  # seconds

BLANK_RE = re.compile(r"<[^<>]{1,300}>")
# a form blank whose closing `>` is on a later line (a long instruction wraps): its opening marker alone says "unfilled"
OPEN_BLANK_RE = re.compile(r"<\[(?:ask|builder|after build)\]")
OPEN_ITEM_RE = re.compile(r"^\s*\d+\.\s")
D_CITE_RE = re.compile(r"\(D\d+\)")
# the three NEW labels, matched only OUTSIDE code spans. A label never wraps over two lines (the form's rule). A label's text may
# hold one level of inner brackets (a canon quote like "arr[0]"): the body walks over them instead of stopping at the first `]`.
_LABEL_BODY = r"(?:[^\[\]]|\[[^\]]*\])*"
MACHINE_RE = re.compile(r"\[machine guess\b" + _LABEL_BODY + r"\]")
CANON_RE = re.compile(r"\[from canon\b" + _LABEL_BODY + r"\]")
HITL_RE = re.compile(r"\[HITL\b" + _LABEL_BODY + r"\]")
# a HITL label whose ruling is still the form's placeholder (`ruling <n>`, `ruling D<n>`): nothing was ruled yet
HITL_PLACEHOLDER_RE = re.compile(r"\bruling\s+D?<[^<>]*>")
# a `▲ Ground` heading: the divider (`## ▲ Ground …`) or a numbered section tagged at its end (`## 7. … · ▲ Ground`)
GROUND_RE = re.compile(r"^##\s+(?:▲ Ground\b|.*·\s*▲ Ground\s*$)")
SECTION_RE = re.compile(r"^##\s+")
# Sections never counted, matched as prefixes of the `## ` heading.
SKIP_SECTIONS = ("## LEGEND", "## FOR THE PLANNER AND THE BUILD", "## READY FOR THE PLANNER")
# The open §8 section: its numbered items each count as an unfilled slot.
OPEN_SECTION = "## 8. OPEN"


def refuse(why, what_to_do, rule):
    print("REFUSED: %s" % why)
    print("DO: %s" % what_to_do)
    print("RULE: %s" % rule)


CODE_SPAN_RE = re.compile(r"`[^`\n]*`")


def _blanks_left(line):
    """True when an unfilled blank is still on the line. The labels' own text is blanked first: a canon quote or a coordinator's
    citation may hold `<…>`, which is a quotation, not a blank."""
    if any(HITL_PLACEHOLDER_RE.search(m.group(0)) for m in HITL_RE.finditer(line)):
        return True
    line = CANON_RE.sub(" ", HITL_RE.sub(" ", MACHINE_RE.sub(" ", line)))
    return bool(BLANK_RE.search(line) or OPEN_BLANK_RE.search(line))


def _classify(line):
    """Return 'done', 'not-done' or None (not a slot). First rule that fires wins (the list is in the module docstring). A mark
    inside a `code span` is the form MENTIONING the mark (its own instructions), never a mark on the line: code spans are blanked first."""
    line = CODE_SPAN_RE.sub(" ", line)
    stripped = line.strip()
    if "[stale]" in line or stripped.endswith("· stale") or stripped.endswith("- stale"):
        return "not-done"
    if MACHINE_RE.search(line) or "[inferred]" in line or "[hypothesis]" in line:
        return "not-done"
    confirmed = bool(CANON_RE.search(line) or HITL_RE.search(line))
    if _blanks_left(line):
        return "not-done"
    if confirmed or "[builder's choice]" in line:
        return "done"
    if D_CITE_RE.search(line):
        return "done"
    return None


def _filled(line):
    """A slot line is FILLED when no blank is left on it (a machine-guess line is filled, not confirmed)."""
    return not _blanks_left(CODE_SPAN_RE.sub(" ", line))


def scan(spec_text):
    """Yield (offset, line, section) for every line that can be a slot: not in a fence, not an *Example:* paragraph (the
    example line and its continuation up to the next blank line), not in a skipped section (the LEGEND, the planner and ready
    sections, every ▲ Ground section). section is "count" or "open"
    (the numbered items of the open section). One reader of the form's layout, used by counts() and by the spec writer."""
    section = "count"  # lines before the first heading count too
    in_fence = False
    in_example = False
    off = 0
    for raw in spec_text.splitlines(True):
        start, off = off, off + len(raw)
        line = raw.rstrip("\r\n")
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not line.strip():
            in_example = False
            continue
        if SECTION_RE.match(line):
            heading = line.strip()
            in_example = False
            if any(heading.startswith(p) for p in SKIP_SECTIONS) or GROUND_RE.match(heading):
                section = "skip"
            elif heading.startswith(OPEN_SECTION):
                section = "open"
            else:
                section = "count"
            continue
        if "*Example:*" in line:
            in_example = True
            continue
        if in_example or section == "skip":
            continue
        yield start, line, section


def counts(spec_text):
    """(total slots, filled slots, confirmed slots). Confirmed = what count() calls done. An open §8 item is one
    unfilled, unconfirmed slot."""
    total = filled = confirmed = 0
    for _off, line, section in scan(spec_text):
        if section == "open":
            if OPEN_ITEM_RE.match(line):
                total += 1
            continue
        verdict = _classify(line)
        if verdict is None:
            continue
        total += 1
        if _filled(line):
            filled += 1
        if verdict == "done":
            confirmed += 1
    return total, filled, confirmed


def count(spec_text):
    """(total slots, done slots): done = filled AND confirmed."""
    total, _filled_n, done = counts(spec_text)
    return total, done


def figure_line(spec_text):
    """The house style's figure line `<bar> <figure>% · *<phrase>*`, or "" when the spec has no countable slot."""
    total, done = count(spec_text)
    if total == 0:
        return ""
    figure = int(round(100.0 * done / total))
    bar, phrase = bar_and_phrase(figure)
    return "%s %d%% · *%s*" % (bar, figure, phrase)


def bar_and_phrase(figure):
    filled = int(round(figure / 10.0))
    filled = max(0, min(10, filled))
    bar = "▰" * filled + "▱" * (10 - filled)
    if figure >= 90:
        phrase = "probably okay to move on"
    elif figure >= 50:
        phrase = "wouldn't recommend moving on yet"
    else:
        phrase = "not ready to move on"
    return bar, phrase


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="path to the draft spec (markdown, on the skill spec form)")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    ap.add_argument("--counts", action="store_true",
                    help="print `<total> <filled> <confirmed>` (the numbers behind the spec reporter's line) instead of the figure line")
    args = ap.parse_args(argv)

    if args.timeout <= 0:
        refuse("timeout must be a positive number of seconds",
               "pass --timeout <seconds> greater than 0",
               "every script wraps its work in a hard time limit and exits 2 when it fires")
        return 2

    def _on_timeout(signum, frame):
        refuse("the run exceeded its %d s time limit" % args.timeout,
               "retry once; if it still hangs, report the hang to the step's owner",
               "every script fails loudly on a timeout and exits 2, never 0")
        sys.exit(2)

    signal.signal(signal.SIGALRM, _on_timeout)
    signal.alarm(args.timeout)
    try:
        if not os.path.isfile(args.spec):
            refuse("no spec file at %r" % args.spec,
                   "pass --spec with the draft spec's real path (the packet's draft-spec section names it)",
                   "a completion figure is computed from the form's own text; no file, no figure")
            return 2
        try:
            with open(args.spec, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            refuse("the spec file could not be read: %s" % e,
                   "check the path and its permissions, then retry",
                   "a figure computed from a file that cannot be read is a guess, not a figure")
            return 2

        if args.counts:
            print("%d %d %d" % counts(text))
            return 0
        total, done = count(text)
        if total == 0:
            # No figure to give: prints NOTHING, exit 0 (judgment call recorded in the docstring).
            return 0
        figure = int(round(100.0 * done / total))
        bar, phrase = bar_and_phrase(figure)
        print("%s %d%% · *%s*" % (bar, figure, phrase))
        return 0
    finally:
        signal.alarm(0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
