#!/usr/bin/env python3
"""Text the plan speed bump adds: the known-mistakes list for a build kind, and the method document's front page.

A new phase may DECLARE its kinds on a line "Kinds: a, b" (names = the files in lists/): those lists are delivered (at
most MAX_KINDS, under TOTAL_CAP words), and "Kinds: none" delivers nothing. With no such line the writer is asked once
per phase to add one, and the automatic guess below still runs.

The guess: when the speed bump fires on a new plan phase, recognise the build kind from THAT NEW PHASE'S OWN SECTION and hand over
ONLY that kind's known-mistakes list (lists/<kind>.md), with one check-after instruction. At most once per phase of a
plan (a retitle or a repeated edit does not attach it again).

Signals are kind-specific words only (no generic "daily", "archive", "delete"); a kind needs at least two distinct
signals and more than any other kind. Unknown or mixed: nothing is added. The lists are build evidence, not canon.

OFF BY DEFAULT since 2026-12-29: no list and no "name your Kinds" ask goes out unless SPEEDBUMP_KINDS=1 is set."""
import datetime
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS_ON = os.environ.get("SPEEDBUMP_KINDS") == "1"   # the known-mistakes lists and the Kinds ask: off by default
SEEN = os.environ.get("KINDS_SEEN") or os.path.expanduser("~/.cache/plan-speedbump/kinds-seen.json")
SIGNALS = {
    "scheduled-job": [r"\bscheduled[- ]jobs?\b", r"\bcron(tab)?\b", r"\blaunchd\b|\blaunchctl\b|\bLaunchAgents?\b|\.plist\b",
                      r"\bjobs\.md\b", r"\bjob[- ]door\b|\bjob-run\.sh\b|\bjobs_door\b", r"\bStartCalendarInterval\b|\bStartInterval\b",
                      r"\bnew (scheduled )?job\b|\badd (a|the) job\b|\bjob row\b"],
    "cleanup-migration": [r"\.bak\b|\.bak-", r"\bmigrat(e|es|ed|ing|ion)\b", r"\bgit rm\b|\buntrack(ed|ing)?\b|\.gitignore\b",
                          r"\brepoint(s|ed|ing)?\b", r"\b(move|moves|moving|moved) [\w./-]+( [\w./-]+)? out of\b",
                          r"\bclean[- ]?up of\b|\bcleanup (of|pass|plan)\b", r"\bstale (copies|files|paths)\b|\bleftover (copies|files)\b"],
}
INTRO = ("KNOWN MISTAKES for this build kind ({kind}), repeated by past builds. Before you finish this phase, check it once "
         "against each item below and patch the plan for every one that applies; say in one line per item how the plan "
         "handles it, or why it does not apply. This list is project evidence, not canon.\n\n")
HEAD = re.compile(r"(?m)^ {0,3}#{1,3}[ \t]+.*(?:PHASE|Phase).*$")
ANY_HEAD = re.compile(r"(?m)^ {0,3}#{1,3}[ \t]+\S")
NUM = re.compile(r"[*_\[]*phase[ \t]+((?:[a-z]\d+(?-i:[a-z])?|\d+[a-z]?)(?:\.\d+)*)\b", re.I)   # 2, 2a, 2.1, B2, C1a, not B2B
MENTION = re.compile(r"phase[ \t]+(\d+[a-z]?(?:\.\d+)*)\b", re.I)   # a number anywhere in a heading
# the heading's OWN leading label, where a letter counts (B, B2): a later "replaces PHASE B2" names another phase
LEAD = re.compile(r"[^A-Za-z\n]*(?:data run[ \t,:;-]*)?(?:the[ \t]+)?phase[ \t]+"
                  r"((?-i:[A-Z](?:\d+[a-z]?(?:\.\d+)*)?)|\d+[a-z]?(?:\.\d+)*)\b", re.I)


def label(heading):
    m = LEAD.match(heading) or MENTION.search(heading)
    return m.group(1).lower() if m else None


TITLE = {"scheduled-job": r"\bscheduled[- ]jobs?\b|\bcron\b|\blaunchd\b|\bnightly job\b|\bjob door\b",
         "cleanup-migration": r"\bclean[- ]?up\b|\bmigrat\w*|\bhygiene\b|\bprun(e|ing)\b"}
SIGNALS["cleanup-migration"] += [r"\bstray (branches|folders|files|copies)\b", r"\bback ?up (everything )?first\b|\bbackup first\b|\bgit bundle\b",
                                 r"\bnothing is lost\b|\bremove(d)? last\b"]
INTRO_WORDS = 400
INTRO_MIN = 3   # a title word (2) plus one body signal, or three body signals
WHOLE_MIN = 4


def detect(text):
    """The one build kind a phase section is about, or None. Reads the heading line and the first INTRO_WORDS words of
    the body (what the phase says it is for); a kind word in the heading counts two."""
    if not text:
        return None
    head, _, body = text.partition("\n")
    text = head + "\n" + " ".join(body.split()[:INTRO_WORDS])
    full = head + "\n" + body
    scores = {k: sum(1 for p in pats if re.search(p, text, re.I)) + (2 if re.search(TITLE[k], head, re.I) else 0)
              for k, pats in SIGNALS.items()}
    best = max(scores, key=scores.get)
    titled = bool(re.search(TITLE[best], head, re.I))   # a kind word in the heading is deliberate: it is enough alone
    if (titled or scores[best] >= INTRO_MIN) and scores[best] >= 2 and all(scores[best] > v for k, v in scores.items() if k != best):
        return best
    # a long phase whose intro is about something else: count it only if the whole section is dense with one kind
    whole = {k: sum(1 for p in pats if re.search(p, full, re.I)) for k, pats in SIGNALS.items()}
    best = max(whole, key=whole.get)
    if whole[best] >= WHOLE_MIN and all(whole[best] >= v + 2 for k, v in whole.items() if k != best):
        return best
    return None


# any indentation; an opener may sit on a list bullet, a closer may not
FENCE = re.compile(r"[ \t]*((?:[-*+]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")


def fenced_lines(lines):
    """The indexes of the fence lines and the lines inside them. A fence closes only on its own character, at least as
    long as it opened, with nothing after it. None when the text ends inside a fence: then fences cannot be trusted."""
    found, fence = set(), ""
    for i, line in enumerate(lines):
        m = FENCE.match(line.rstrip("\r"))
        if fence:
            found.add(i)
            if m and not m.group(1) and m.group(2).startswith(fence) and not m.group(3).strip():
                fence = ""
        elif m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            fence = m.group(2)
            found.add(i)
    return None if fence else found


def unfenced(text):
    """`text` with every fenced line blanked (same length, so positions still match); unchanged when a fence is left
    open, so that a misread fence cannot silence the rest of a plan."""
    lines = (text or "").split("\n")
    skip = fenced_lines(lines) or ()
    return "\n".join(" " * len(l) if i in skip else l for i, l in enumerate(lines))


def new_sections(written, before):
    """[(heading, section text)] for each phase heading in `written` that is not already in `before`, fences left out."""
    written = written or ""
    bare = unfenced(written)
    if fenced_lines(written.split("\n")) is not None:   # fences ignored for this write: in `before` too
        before = unfenced(before)
    old = set(h.strip() for h in HEAD.findall(before or ""))
    out = []
    for m in HEAD.finditer(bare):
        h = m.group(0).strip()
        if h in old or not label(h) and not re.search(r"(?i)\bphase [A-Z]\b", h):
            continue   # a container heading ("THE PHASES", "LATER PHASES") is not a phase
        level = len(h) - len(h.lstrip("#"))
        end = len(written)
        for n in ANY_HEAD.finditer(bare, m.end()):   # the section runs to the next heading of the same or a higher level
            s = n.group(0).strip()
            if len(s) - len(s.lstrip("#")) <= level:
                end = n.start()
                break
        out.append((h, written[m.start(): end]))
    return out


def phase_key(plan, heading):
    n = label(heading)
    return "%s::phase %s" % (plan, n) if n else "%s::%s" % (plan, heading.lower())


def _seen():
    try:
        with open(SEEN, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list) and all(isinstance(x, str) for x in data):
            return set(data)
        return set()   # not what was written here: start fresh, and the next save repairs the file
    except Exception:
        return set()


def _remember(seen):
    try:
        os.makedirs(os.path.dirname(SEEN), exist_ok=True)
        with open(SEEN, "w", encoding="utf-8") as fh:
            json.dump(sorted(seen), fh)
    except Exception:  # allow-silence: a lost seen-mark only means the text is attached once more; the hook must not fail a write
        pass


FRONT_HEAD = "## Front page (read in full every time)"
FRONT_INTRO = ("THE METHOD'S FRONT PAGE. Plan this job by it: name the real thing, the mode, "
               "the rounds and what earns the next round.")
FRONT_LINE = "Front page check: does this phase produce the real thing itself, in a round that earned its spend? %s"
FRONT_CAP = 1650   # words


def front_section(sop):
    """The SOP's front page, read at fire time, or '' if it cannot be found."""
    try:
        lines = open(sop, encoding="utf-8", errors="replace").read().splitlines()
        start = [l.rstrip() for l in lines].index(FRONT_HEAD)
    except (OSError, ValueError):
        return ""
    out, words = [], 0
    for line in lines[start:]:
        if line == "---":
            break
        words += len(line.split())
        if words > FRONT_CAP:
            out.append("(cut here; read the rest in %s)" % sop)
            break
        out.append(line)
    return "\n".join(out).strip()


def front(headings, plan_path, sop, stops, item="", round_end=False, marks=None, who=""):
    """The method text for this write. The SOP front page goes once per VERSION of its text to each reader (`who`: the
    session id, plus the agent id inside a sub-agent; with none, to each plan file); after that,
    one check once per new phase (`headings`: the phase headings this write newly adds) or per write that ends a round
    (`round_end`), with the stop list written out (stops() returns it; item is the live paragraph or '', added to a page
    that the length cap cut before reaching it). headings None: the write adds no phase heading. No method document
    named, missing or unreadable: nothing, and nothing recorded. A readable one with no front page gives a phase write a
    pointer line, not recorded.
    marks: a list that takes what would be recorded, for settle() once the text is known to have gone out whole; None
    records at once."""
    if not sop:
        return ""
    try:
        with open(sop, encoding="utf-8", errors="replace"):
            pass
    except OSError:
        return ""
    page = front_section(sop)
    if not page:
        if headings is None:
            return ""
        return "\n\nThe method's front page could not be read; plan by it from the SOP: %s" % sop
    if item and item not in page:
        page += "\n\n" + item
    seen = _seen()
    plan = "front::" + os.path.realpath(plan_path)
    version = "%s::page %s" % ("front-read::" + who if who else plan, hashlib.sha256(page.encode("utf-8")).hexdigest()[:12])
    keys = [phase_key(plan, h) for h in headings or [] if label(h) or re.search(r"(?i)\bphase [A-Z]\b", h)]
    new = [k for k in keys if k not in seen]
    if version not in seen:
        out, new = "\n\n" + FRONT_INTRO + "\n\n" + page, new + [version]
    elif new or round_end:
        out = "\n\n" + FRONT_LINE % stops()
    else:
        return ""
    if marks is not None:
        marks += new
    elif new:
        _remember(seen.union(new))
    return out


def settle(marks, whole):
    """Record front()'s marks only when its text went out whole; a cut page stays unshown, so the next phase or round
    write sends it again."""
    if whole and marks:
        _remember(_seen().union(marks))


FRAME_HEAD = re.compile(r"\b(?:FRAME|DESIRED OUTCOMES?|DONE)\b", re.I)
NOT_FRAME = re.compile(r"\b(?:LAB|LABORATORY|ROUND|HAND[- ]?OFF)\b", re.I)
STATE_HEAD = re.compile(r"\bSTATE\b", re.I)
STATE_LINE = re.compile(r"[ \t]*(?:\*\*(?:THE )?STATE\b|(?:THE )?STATE[ \t]*[:(])")
MD_HEAD = re.compile(r" {0,3}(#{1,6})[ \t]+(.*)$")
ANCHOR_ASK = ("This plan has no frame with a STATE block under it. In the plan's frame (FRAME / DESIRED OUTCOME / DONE: "
              "his words, verbatim and dated, append-only), add a short STATE block directly under it: the current question "
              "in one line, naming the line it serves; what changed since and why, plus open lines. A hand-off points here "
              "instead of summarising his ask.")
ANCHOR_ECHO = "THE ANCHOR (his words; does this still answer it?)"
FRAME_CAP = 1500    # characters of the frame echoed; the STATE block is cut only for the whole hook's limit (LIMIT)
LIMIT = 9500        # characters of all the text one call adds; Claude Code's own limit is about 10,000
# what is cut first when a call's text is over LIMIT (lowest first); NEVER is not cut
NEVER, CUT_FRAME, CUT_KINDS, CUT_STATE, CUT_WORDS, CUT_FRONT = 0, 1, 2, 3, 4, 5
ECHO_LIMIT = 3000   # characters of an echo at its moment (hand-off, tests, round close, result, a session's first write)
PHASE_WORDS = 600   # characters of the newest words beside a phase write or the method page (speedbump.frame_due()
                    # lowers it for one call, never under 200, when a frame-check ask needs the room beside the page)
# the label of the person's newest words inside a STATE block, and where the next item of that block starts
WORDS_LABEL = re.compile(r"^[ \t]*(?:(?:[-*+]|#{1,6})[ \t]+)?(?:\*\*|__)?(?:\(\d+\)[ \t]*)?(?:(?:his|her|their|the)[ \t]+)?newest words\b", re.I)
NEXT_ITEM = re.compile(r"^(?:(?:[-*+][ \t]+)?(?:\*\*|__)| {0,3}#{1,6}[ \t])")
QUOTED = re.compile(r'"[^"\n]+"|\u201c[^\u201d\n]+\u201d')
# the condition that applies at this moment, sent with the echo
ANCHOR_WHEN = {
    "data": "DATA line: report against every anchor target, including those that didn't move.",
}
# conditions the method's front page does not carry: one line each, sent only at its moment(s)
CONDITIONS = (
    (("first",), "No separate brief carries the question; this STATE block does. If there is none, write it from his words."),
    (("handoff",), "Hand-off: copy his ask word for word, never reword it, and say in one line whether the current work "
                   "still answers it."),
    (("tests", "close"), "Each test item names the frame line it answers."),
    (("tests", "close"), "Drop an idea only after running it, never on a prediction."),
    (("tests", "close"), "An early quick win does not close the test list."),
    (("data",), "A reader's finding reaches a window only after a separate verifier has checked it."),
)
ANCHOR_CHANGED = "An earlier line of his in the anchor was changed or removed: %s; his words are append-only."


def _frames(text):
    """[(frame lines, STATE block lines or [])] for each outermost frame section. A frame heading says FRAME, DESIRED
    OUTCOME or DONE (a phase, lab, round or hand-off heading is not one). Its STATE block is a STATE heading or line
    inside it, or the STATE heading right after it. Fenced examples are left out."""
    lines = (text or "").split("\n")
    bare = unfenced(text).split("\n")
    heads = [MD_HEAD.match(l.rstrip("\r")) for l in bare]

    def title(j):   # without bracketed notes: "STATE (directly under the frame)" is not a frame heading
        return re.sub(r"\([^)]*\)?", "", heads[j].group(2))

    def end_of(i):   # up to the next heading of the same or a higher level
        level = len(heads[i].group(1))
        return next((j for j in range(i + 1, len(bare)) if heads[j] and len(heads[j].group(1)) <= level), len(bare))

    out, i = [], 0
    while i < len(bare):
        m = heads[i]
        if not (m and FRAME_HEAD.search(title(i)) and not NOT_FRAME.search(title(i))
                and not NUM.match(title(i))):   # "FRAME v2: in force from Phase 2" is a frame; "Phase 2: done" is not
            i += 1
            continue
        end = end_of(i)
        frame, state = lines[i:end], []
        for j in range(i + 1, end):
            if heads[j] and STATE_HEAD.search(title(j)):
                stop = min(end_of(j), end)
            elif STATE_LINE.match(bare[j]):
                stop = next((k for k in range(j + 1, end) if heads[k]), end)
            else:
                continue
            frame, state = lines[i:j] + lines[stop:end], lines[j:stop]
            break
        if not state and end < len(bare) and STATE_HEAD.search(title(end)) and not FRAME_HEAD.search(title(end)):
            state = lines[end:end_of(end)]
        out.append((frame, state))
        i = end
    return out


def cut(text, room, path, newest=False):
    """`text` in at most `room` characters, with a pointer to `path` for the rest. The end is cut at a line or word
    break; with `newest`, the label and the END are kept, because new words are added at the end."""
    if len(text) <= room:
        return text
    note = "(cut here; read the rest in %s)" % path
    room -= len(note) + 1
    if not newest:
        kept = text[:max(room, 0)]
        at = max(kept.rfind("\n"), kept.rfind(" "))
        return (kept[:at].rstrip() + "\n" + note) if at > 0 else note
    label = text[:text.find(":", 0, 200) + 1] or text.split("\n", 1)[0][:200]
    room -= len(label) + 1
    if room <= 0:
        return label + "\n" + note
    tail = text[-room:]
    at = min((i for i in (tail.find("\n"), tail.find(" ")) if i >= 0), default=-1)
    return "%s\n%s\n%s" % (label, note, tail[at + 1:].strip())


def split_words(state):
    """(the newest-words item of a STATE block, the block without it); ('', the block) when it has none."""
    for i, line in enumerate(state):
        if WORDS_LABEL.match(line):
            end = next((j for j in range(i + 1, len(state)) if NEXT_ITEM.match(state[j])), len(state))
            return "\n".join(state[i:end]).strip(), "\n".join(state[:i] + state[end:]).strip()
    return "", "\n".join(state).strip()


def anchor_parts(text, path=""):
    """[(text, cut rank, pointer)] for the frame that has a STATE block (the last one), in the order shown: the newest
    words, the rest of the STATE block, then the frame. [] when the plan has no frame with a STATE block."""
    found = [(f, s) for f, s in _frames(text) if s]
    if not found:
        return []
    frame, state = found[-1]
    words, rest = split_words(state)
    parts = [(words, CUT_WORDS, path), (rest, CUT_STATE, path),
             (cut("\n".join(frame).strip(), FRAME_CAP, path), CUT_FRAME, path)]
    return [p for p in parts if p[0]]


def fit(parts, limit=LIMIT):
    """The parts joined by blank lines, at most `limit` characters: cut in rank order, the lowest first."""
    parts = [(t.strip(), r, p) for t, r, p in parts if t and t.strip()]
    for i in sorted((i for i, p in enumerate(parts) if p[1] != NEVER), key=lambda i: parts[i][1]):
        over = len("\n\n".join(p[0] for p in parts)) - limit
        if over <= 0:
            break
        text, rank, path = parts[i]
        room = len(text) - over
        parts[i] = (latest(text, room) if rank == CUT_WORDS else cut(text, room, path), rank, path)
    return "\n\n".join(p[0] for p in parts)[:limit]


def earlier_text(text):
    """(his newest words, the frame, his quotes elsewhere) as lines that may only be added to. The frame that has a
    STATE block is held whole; other frame headings (a done list, a finished phase) get only their quoted words held,
    so marking status there is free."""
    frames = _frames(text)
    words, whole, quotes = [], [], []
    for frame, state in frames:
        words += split_words(state)[0].split("\n")
        for line in frame[1:]:
            s = line.strip().lstrip("> ")
            if not re.search(r"\w", s):
                continue
            if state:
                whole.append(s)
            elif line.strip().startswith(">"):
                quotes.append(s)
            else:
                quotes += QUOTED.findall(s)
    return [w.strip() for w in words if re.search(r"\w", w)], whole, quotes


def anchor_changed(before, after):
    """The note naming the text of his newest words or frame that `after` no longer holds word for word, or ''."""
    frames = _frames(after)
    words_now = "\n".join(split_words(state)[0] for _, state in frames)
    now = "\n".join("\n".join(frame) for frame, _ in frames)
    words, whole, quotes = earlier_text(before)
    gone = [w for w in words if w not in words_now] + [q for q in whole + quotes if q not in now]
    if not gone:
        return ""
    named = "; ".join("\u00ab%s\u00bb" % q[:160] for q in gone[:3])
    return ANCHOR_CHANGED % (named + (" and %d more" % (len(gone) - 3) if len(gone) > 3 else ""))


def conditions(when):
    """The condition lines for these moments, each once, as one block; '' for none."""
    return "\n".join(line for moments, line in CONDITIONS if set(moments) & set(when))


def first_write(plan_path, session):
    """True once per session and plan: the first time this window writes it. False with no session id."""
    if not session:
        return False
    seen = _seen()
    key = "first::%s::%s" % (session, os.path.realpath(plan_path))
    if key in seen:
        return False
    _remember(seen | {key})
    return True


def latest(words, room):
    """The newest words in about `room` characters: the label, then as many whole items from the END as fit (lines of
    a list, or the "; " items of a one-line one)."""
    if len(words) <= room:
        return words
    note = "(earlier ones are in the plan)"
    lines = [l for l in words.split("\n") if l.strip() and l != note]   # `note`: trimmed once already
    head, sep, items = lines[0], "\n", lines[1:]
    if len(lines) == 1 or len(lines) == 2 and lines[0].rstrip("* ").endswith(":") and not lines[1].startswith("-"):
        at = head.find(":", 0, 200) + 1
        head, sep, items = lines[0][:at] if len(lines) == 1 else lines[0], "; ", (lines[0][at:] if len(lines) == 1 else lines[1]).strip().split("; ")
    kept = []
    for item in reversed(items):
        if len(sep.join([item] + kept)) > room - len(head) - len(note) - 2:
            break
        kept.insert(0, item)
    if not kept:
        return cut(words, room, "the plan", True)
    return "%s\n%s\n%s" % (head, note, sep.join(kept))


def newest(text, plan_path):
    """The newest words (or, with none, the STATE block) as a phase write or the method page shows them; "" with none."""
    by = {rank: part for part, rank, _ in anchor_parts(text, plan_path)}
    if CUT_WORDS in by:
        return latest(by[CUT_WORDS], PHASE_WORDS)
    return cut(by.get(CUT_STATE, ""), PHASE_WORDS, plan_path)


def _page_key(plan_path):
    return "page-owed::" + os.path.realpath(plan_path)


def page_owed(plan_path):
    """Whether the method page was held back from an earlier write of this plan because it did not fit whole."""
    return _page_key(plan_path) in _seen()


def owe_page(plan_path, owed):
    seen, key = _seen(), _page_key(plan_path)
    if owed != (key in seen):
        _remember(seen | {key} if owed else seen - {key})


def anchor(text, plan_path, when=(), shape="moment", taken=0):
    """The echo as parts for fit(), from `text`, the plan as the write leaves it. shape "phase" (a new phase) and
    "page" (the method page goes out in this call): the newest words only. "moment": the STATE block, newest words and
    the lines for the moments in `when`, in ECHO_LIMIT characters; the frame only if it fits whole, never on a
    hand-off. `taken` characters of ECHO_LIMIT are already used by the auto reader's line. With no STATE block in the frame: the ask, once per plan per day (not beside the method page)."""
    parts = anchor_parts(text, plan_path)
    if parts:
        head = [(ANCHOR_ECHO, NEVER, plan_path)]
        by = {rank: part for part, rank, _ in parts}
        if shape != "moment":
            return head + [(newest(text, plan_path), CUT_WORDS if CUT_WORDS in by else CUT_STATE, plan_path)]
        lines = [(t, NEVER, plan_path) for t in [ANCHOR_WHEN[w] for w in when if w in ANCHOR_WHEN] + [conditions(when)] if t]
        body = [p for p in parts if p[1] != CUT_FRAME]
        frame = [p for p in parts if p[1] == CUT_FRAME]
        limit = ECHO_LIMIT - (taken + 2 if taken else 0)
        if "handoff" not in when and len(fit(head + body + frame + lines, 10 ** 9)) <= limit:
            body += frame
        return [(fit(head + body + lines, limit), NEVER, plan_path)]
    if shape == "page":
        return []
    seen = _seen()
    key = "anchor::%s::%s" % (os.path.realpath(plan_path), datetime.date.today().isoformat())
    if key in seen:
        return []
    _remember(seen | {key})
    first = conditions({"first"} & set(when)) if shape == "moment" else ""
    return [(ANCHOR_ASK, NEVER, plan_path)] + ([(first, NEVER, plan_path)] if first else [])


MAX_KINDS = 3
LIST_CAP = 450    # words of traps from one list
TOTAL_CAP = 900   # words of the whole declared block: intro, traps and notes
NOTE_WORDS = 20   # held back per list for its "more traps in" note
DECLARED = re.compile(r"^ {0,3}(?:[-*+][ \t]+)?[*_`]*kinds[*_`]*[ \t]*:(.*)$", re.I)
ASK = ("Name this phase's build kinds on a line 'Kinds: a, b' and the speed bump hands you each kind's known mistakes "
       "(up to %d; 'Kinds: none' if none fits). Kinds: %s")
ASK_SHORT = ("Name this phase's build kinds on a line 'Kinds: a, b', or 'Kinds: none' if none fits. "
             "The menu is in %s")


def menu():
    """The kind names: one per list file, so a new list appears with no code change."""
    return sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "lists")) if f.endswith(".md") and not f.startswith("."))


def menu_text():
    """The menu as shown: "kind (gloss); ..." in the row order of lists/menu.tsv (kind<TAB>gloss, # lines are comments).
    A list with no row follows by name alone; a row with no list is not shown. No readable menu.tsv: names only."""
    names, shown = menu(), {}
    try:
        with open(os.path.join(HERE, "lists", "menu.tsv"), encoding="utf-8") as fh:
            for line in fh.read().splitlines():
                kind, _, gloss = line.partition("\t")
                kind, gloss = kind.strip(), " ".join(gloss.split()).replace("(", ", ").replace(")", "")
                if not line.startswith("#") and kind in names and kind not in shown:
                    shown[kind] = "%s (%s)" % (kind, gloss) if gloss else kind
    except (OSError, UnicodeError):
        shown = {}
    return "; ".join(list(shown.values()) + [n for n in names if n not in shown])


def declared(section):
    """The names on the section's "Kinds:" lines in the order written, or None when it has no filled one.
    Fenced, indented and quoted lines are examples, not declarations."""
    names = None
    for line in unfenced(section).split("\n"):
        m = DECLARED.match(line.rstrip("\r"))
        if not m:
            continue
        value = re.sub(r"""["'][ \t]*(?:\d?>|\||;|&&).*$""", "", m.group(1))   # the end of a shell command that wrote it
        value = re.sub(r"\([^)]*\)?", "", value)
        for part in re.split(r"[,;+]|\band\b", value):
            name = re.sub(r"[ \t]+", "-", part.strip(" \t`*_.:!\"'[]")).lower()
            if name:
                names = names or []
                if name not in names:
                    names.append(name)
    return names


def _items(path):
    """The numbered traps of a list file, without its title and section headings."""
    body = re.sub(r"(?s)^# [^\n]*\n+## [^\n]*\n+", "", open(path, encoding="utf-8").read()).strip()
    return [i.strip() for i in re.split(r"(?m)^(?=\d+\. )", body) if i.strip()]


def compose(kinds, phases=(), texts=None):
    """(text for these kinds, {kind: words of its part, with the shared intro under None}). Over a cap, whole traps are
    kept HIGH before MEDIUM before the rest, taking turns across the lists (in the order given), and each cut list says
    how many are left and where to read them. `phases`: (words already sent to a phase, its kinds here) each. `texts`: a dict that takes each kind's part."""
    paths = {k: os.path.join(HERE, "lists", k + ".md") for k in kinds}
    items = {k: _items(paths[k]) for k in kinds}
    intro = INTRO.format(kind="+".join(kinds))
    room = TOTAL_CAP - len(intro.split()) - NOTE_WORDS * len(kinds)
    own = [[TOTAL_CAP - sent - len(intro.split()) - NOTE_WORDS * len(ks), ks] for sent, ks in phases]
    used, kept, full = dict.fromkeys(kinds, 0), {k: set() for k in kinds}, set()
    for severity in ("[HIGH]", "[MEDIUM]", ""):
        for n in range(max(len(v) for v in items.values())):
            for k in kinds:
                if k in full or n >= len(items[k]) or n in kept[k] or severity not in items[k][n]:
                    continue
                words = len(items[k][n].split())
                if words > room or used[k] + words > LIST_CAP or any(k in ks and words > left for left, ks in own):
                    full.add(k)   # no later, shorter trap jumps the queue
                    continue
                room -= words
                for p in own:
                    if k in p[1]:
                        p[0] -= words
                used[k] += words
                kept[k].add(n)
    parts, sizes = [], {None: len(intro.split())}
    for k in kinds:
        lines = ["[%s]" % k] if len(kinds) > 1 else []
        lines += [t for n, t in enumerate(items[k]) if n in kept[k]]
        left = len(items[k]) - len(kept[k])
        if left:
            lines.append("(%d more trap(s), cut for length: read %s)" % (left, paths[k]))
        parts.append("\n".join(lines))
        sizes[k] = len(parts[-1].split())
        if texts is not None:
            texts[k] = parts[-1]
    return "\n\n" + intro + "\n\n".join(parts), sizes


def _sent(seen, key):
    """(kinds this phase already got, words of list text it already got)."""
    had = {s.rsplit("::", 1)[1] for s in seen if s.startswith("had::%s::" % key)}
    words = sum(int(s.rsplit("::", 1)[1]) for s in seen
                if s.startswith("words::%s::" % key) and s.rsplit("::", 1)[1].isdigit())
    return had, words


def answered(before, after, plan, seen):
    """[(phase key, names)] for phases this hook has already met whose "Kinds:" line this write adds or changes, or
    which still wait for a list an earlier write had no room for."""
    was, titled = {}, {}
    for heading, section in new_sections(before, ""):
        was[heading] = declared(section)
        titled[phase_key(plan, heading)] = heading
    now = new_sections(after, "")
    kept = {h for h, _ in now}
    out = []
    for heading, section in now:
        key = phase_key(plan, heading)
        names = declared(section)
        old = heading if heading in was else titled.get(key)
        if names is None or old is None or (old != heading and old in kept):   # a second heading with the same number
            continue
        if not {key, "ask::" + key, "declared::" + key, "pending::" + key} & seen:
            continue
        if names != was[old] or "pending::" + key in seen:
            out.append((key, names))
    return out


def block(written, before="", plan="", after=None, sent=None, owed_now=True):
    """The text to add for this write, or ''. `written`: the text that may hold new phases ('' for none); `after`: the
    plan as this write leaves it (None if unknown), for Kinds lines added to phases already there.
    At most MAX_KINDS lists and TOTAL_CAP words per write and per phase; a kind goes to a phase once. What a write has
    no room for waits for the next edit of the plan.
    sent: a list that takes what would be recorded, for settle_lists() once it is known which lists went out whole;
    None records at once. owed_now: whether this write is a moment for what an earlier call could not send."""
    if not KINDS_ON:
        return ""
    seen = _seen()
    said_by, ask, body, guessed = {}, [], "", None
    for heading, section in new_sections(written, before):
        key = phase_key(plan, heading)
        if key in seen:
            continue
        said = declared(section)
        if said is not None:
            said_by.setdefault(key, []).extend(said)
            continue
        if "ask::" + key not in seen and key not in ask:
            ask.append(key)
        if not body:
            kind = detect(section)
            path = os.path.join(HERE, "lists", "%s.md" % kind)
            if kind and os.path.exists(path):
                body = re.sub(r"(?s)^# [^\n]*\n+## [^\n]*\n+", "", open(path, encoding="utf-8").read()).strip()
                guessed = (key, kind)
    if after is not None:
        for key, names in answered(before, after, plan, seen):
            said_by.setdefault(key, []).extend(names)
        here = {phase_key(plan, h): declared(s) for h, s in new_sections(after, "")}
        for mark in sorted(seen) if owed_now else []:   # lists and asks an earlier call could not send
            if mark.startswith("owed::"):
                key, kind = mark[len("owed::"):].rsplit("::", 1)
                if key not in here:
                    continue
                if kind == OWED_ASK:
                    if here[key] is None and key not in ask:
                        ask.append(key)
                elif kind not in said_by.get(key, []):
                    said_by.setdefault(key, []).append(kind)

    marks, done = {"ask::" + k for k in ask}, set()
    chosen, gets, over, wait, bad = [], {}, [], [], []
    known = menu() if said_by else []
    for key, names in said_by.items():
        names = list(dict.fromkeys(names))
        done.add("pending::" + key)
        if names == ["none"]:
            marks.update((key, "declared::" + key))
            continue
        had = _sent(seen, key)[0]
        wanted = [n for n in names if n in known and n not in had]
        bad += [n for n in names if n not in known and n != "none" and n not in bad]
        free = max(MAX_KINDS - len(had), 0)
        over += [n for n in wanted[free:] if n not in over]
        for kind in wanted[:free]:
            if kind not in chosen and len(chosen) < MAX_KINDS:
                chosen.append(kind)
            if kind in chosen:
                gets.setdefault(key, []).append(kind)
            else:
                wait += [kind] if kind not in wait else []
                marks.update(("pending::" + key, "ask::" + key))
        if key in gets or had:
            marks.update((key, "declared::" + key))
        else:
            marks.add("ask::" + key)   # nothing delivered yet: a corrected line is still answered

    out = ""
    if ask:
        full = "menu::" + plan not in seen   # the whole menu once per plan, then one short line
        out = "\n\n" + (ASK % (MAX_KINDS, menu_text()) if full else ASK_SHORT % os.path.join(HERE, "lists", "menu.tsv"))
        marks.add("menu::" + plan)
    lists, texts = "", {}
    parts = {(key, OWED_ASK): out for key in ask}   # {(phase key, kind): the text that must go out whole}
    if chosen:
        lists, sizes = compose(chosen, [(_sent(seen, key)[1], ks) for key, ks in gets.items()], texts)
        parts.update(((key, k), texts[k]) for key, ks in gets.items() for k in ks)
        for key, ks in gets.items():
            marks.update("had::%s::%s" % (key, k) for k in ks)
            marks.update("words::%s::%s::%d" % (key, k, sizes[k] + (sizes[None] if k == ks[0] else 0)) for k in ks)
        out += lists
    if over:
        out += "\n\nLeft out (%d at most): %s." % (MAX_KINDS, ", ".join(over[:10]))
    if wait:
        out += ("\n\nNot sent this time (%d lists and %d words per write at most): %s. Sent with your next edit of this plan."
                % (MAX_KINDS, TOTAL_CAP, ", ".join(wait[:10])))
    if bad:
        out += "\n\nKind name(s) not recognised: %s. Kinds: %s" % (", ".join(b[:40] for b in bad[:5]), menu_text())
    if guessed and guessed[1] not in chosen:   # the guess comes after every declared list, inside the same caps
        key, kind = guessed
        text = INTRO.format(kind=kind) + body
        if len(chosen) < MAX_KINDS and len(lists.split()) + len(text.split()) <= TOTAL_CAP:
            out += "\n\n" + text
            parts[guessed] = text
            marks.update((key, "had::%s::%s" % guessed, "words::%s::%s::%d" % (key, kind, len(text.split()))))
        else:
            out += ("\n\nThis phase also looks like %s; not sent (%d lists and %d words per write at most). Read %s"
                    % (kind, MAX_KINDS, TOTAL_CAP, os.path.join(HERE, "lists", kind + ".md")))
    # recorded only after the whole text was built, so an error loses nothing
    if sent is not None:
        sent.append((done, marks, parts))
    elif marks - seen or done & seen:
        _remember((seen - done) | marks)
    return out


OWED_ASK = "?"   # stands for the ask in an owed mark


def settle_lists(sent, text):
    """Record block()'s marks, given all the text that went out. A list that is not in it whole is not recorded as
    sent: it is noted as owed to its phase, and the next edit of the plan with room sends it."""
    for done, marks, parts in sent:
        for (key, kind), part in parts.items():
            owed = "owed::%s::%s" % (key, kind)
            if part.strip() in text:
                done = done | {owed}
            elif kind == OWED_ASK:   # "ask::" stays, so a Kinds line added meanwhile is still answered
                marks = (marks - {m for m in marks if m.startswith("menu::")}) | {owed}
            else:
                head = ("had::%s::%s" % (key, kind), "words::%s::%s::" % (key, kind))
                marks = {m for m in marks if m != head[0] and not m.startswith(head[1])} | {owed}
        seen = _seen()
        if marks - seen or done & seen:
            _remember((seen - done) | marks)
