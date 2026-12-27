#!/usr/bin/env python3
"""Text the plan speed bump adds: the known-mistakes list for a build kind, and the method document's front page.

A new phase may DECLARE its kinds on a line "Kinds: a, b" (names = the files in lists/): those lists are delivered (at
most MAX_KINDS, under TOTAL_CAP words), and "Kinds: none" delivers nothing. With no such line the writer is asked once
per phase to add one, and the automatic guess below still runs.

The guess: when the speed bump fires on a new plan phase, recognise the build kind from THAT NEW PHASE'S OWN SECTION and hand over
ONLY that kind's known-mistakes list (lists/<kind>.md), with one check-after instruction. At most once per phase of a
plan (a retitle or a repeated edit does not attach it again).

Signals are kind-specific words only (no generic "daily", "archive", "delete"); a kind needs at least two distinct
signals and more than any other kind. Unknown or mixed: nothing is added. The lists are build evidence, not canon."""
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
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
NUM = re.compile(r"[*_\[]*phase[ \t]+(\d+[a-z]?(?:\.\d+)*)\b", re.I)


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


def new_sections(written, before):
    """[(heading, section text)] for each phase heading in `written` that is not already in `before`."""
    written = (written or "").replace("\\n", "\n")
    old = set(h.strip() for h in HEAD.findall(before or ""))
    out = []
    for m in HEAD.finditer(written):
        h = m.group(0).strip()
        if h in old or not NUM.search(h) and not re.search(r"(?i)\bphase [A-Z]\b", h):
            continue   # a container heading ("THE PHASES", "LATER PHASES") is not a phase
        level = len(h) - len(h.lstrip("#"))
        end = len(written)
        for n in ANY_HEAD.finditer(written, m.end()):   # the section runs to the next heading of the same or a higher level
            s = n.group(0).strip()
            if len(s) - len(s.lstrip("#")) <= level:
                end = n.start()
                break
        out.append((h, written[m.start(): end]))
    return out


def phase_key(plan, heading):
    m = NUM.search(heading)
    return "%s::phase %s" % (plan, m.group(1).lower()) if m else "%s::%s" % (plan, heading.lower())


def _seen():
    try:
        with open(SEEN, encoding="utf-8") as fh:
            return set(json.load(fh))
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
FRONT_CAP = 1400   # words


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


def front(headings, plan_path, sop, stops, item="", round_end=False):
    """The method text for this write. The SOP front page goes to a plan file once per VERSION of its text; after that,
    one check once per new phase (`headings`: the phase headings this write newly adds) or per write that ends a round
    (`round_end`), with the stop list written out (stops() returns it; item is the live paragraph or '', added to a page
    that the length cap cut before reaching it). headings None: the write adds no phase heading. No method document
    named, missing or unreadable: nothing, and nothing recorded. A readable one with no front page gives a phase write a
    pointer line, not recorded."""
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
    version = "%s::page %s" % (plan, hashlib.sha256(page.encode("utf-8")).hexdigest()[:12])
    keys = [phase_key(plan, h) for h in headings or [] if NUM.search(h) or re.search(r"(?i)\bphase [A-Z]\b", h)]
    new = [k for k in keys if k not in seen]
    if version not in seen:
        out, new = "\n\n" + FRONT_INTRO + "\n\n" + page, new + [version]
    elif new or round_end:
        out = "\n\n" + FRONT_LINE % stops()
    else:
        return ""
    if new:
        _remember(seen.union(new))
    return out


MAX_KINDS = 3
LIST_CAP = 450    # words of traps from one list
TOTAL_CAP = 900   # words of the whole declared block: intro, traps and notes
NOTE_WORDS = 20   # held back per list for its "more traps in" note
DECLARED = re.compile(r"^[ \t]*(?:[-*>][ \t]+)?[*_`]*kinds[*_`]*[ \t]*:(.*)$", re.I)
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
    Lines inside ``` fences are examples, not declarations."""
    names, fence = None, False
    for line in (section or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else DECLARED.match(line)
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


def compose(kinds):
    """The text for these kinds. Over a cap, whole traps are kept HIGH before MEDIUM before the rest, taking turns
    across the lists (in the order given), and each cut list says how many are left and where to read them."""
    paths = {k: os.path.join(HERE, "lists", k + ".md") for k in kinds}
    items = {k: _items(paths[k]) for k in kinds}
    intro = INTRO.format(kind="+".join(kinds))
    room = TOTAL_CAP - len(intro.split()) - NOTE_WORDS * len(kinds)
    used, kept, full = dict.fromkeys(kinds, 0), {k: set() for k in kinds}, set()
    for severity in ("[HIGH]", "[MEDIUM]", ""):
        for n in range(max(len(v) for v in items.values())):
            for k in kinds:
                if k in full or n >= len(items[k]) or n in kept[k] or severity not in items[k][n]:
                    continue
                words = len(items[k][n].split())
                if words > room or used[k] + words > LIST_CAP:
                    full.add(k)   # no later, shorter trap jumps the queue
                    continue
                room -= words
                used[k] += words
                kept[k].add(n)
    parts = []
    for k in kinds:
        lines = ["[%s]" % k] if len(kinds) > 1 else []
        lines += [t for n, t in enumerate(items[k]) if n in kept[k]]
        left = len(items[k]) - len(kept[k])
        if left:
            lines.append("(%d more trap(s), cut for length: read %s)" % (left, paths[k]))
        parts.append("\n".join(lines))
    return "\n\n" + intro + "\n\n".join(parts)


def _declared_text(names, had):
    """(text, kinds delivered) for declared names, leaving out `had` (kinds this phase already got)."""
    if not names or names == ["none"]:
        return "", []
    known = menu()
    good = [n for n in names if n in known and n not in had]
    bad = [n for n in names if n not in known and n != "none"]
    text = compose(good[:MAX_KINDS]) if good else ""
    if good[MAX_KINDS:]:
        text += "\n\nLeft out (%d at most): %s." % (MAX_KINDS, ", ".join(good[MAX_KINDS:MAX_KINDS + 10]))
    if bad:
        text += "\n\nKind name(s) not recognised: %s. Kinds: %s" % (", ".join(b[:40] for b in bad[:5]), menu_text())
    return text, good[:MAX_KINDS]


def late(before, after, plan=""):
    """The answer to the ask: a write that adds a "Kinds:" line to a phase that was asked for one, with no new phase."""
    seen = _seen()
    old = {phase_key(plan, h): declared(s) for h, s in new_sections(before, "")}
    for heading, section in new_sections(after, ""):
        key = phase_key(plan, heading)
        names = declared(section)
        if names is None or names == old.get(key) or "ask::" + key not in seen or "declared::" + key in seen:
            continue
        had = {s.rsplit("::", 1)[1] for s in seen if s.startswith("had::%s::" % key)}
        text, _ = _declared_text(names, had)
        _remember(seen | {key, "declared::" + key})
        return text
    return ""


def block(written, before="", plan=""):
    """The text to add to the speed bump's reminder, or ''. Records the phase so it is never attached twice."""
    seen = _seen()
    names, keys, ask, body, guessed = [], [], [], "", None
    for heading, section in new_sections(written, before):
        key = phase_key(plan, heading)
        if key in seen:
            continue
        said = declared(section)
        if said is not None:
            names += [n for n in said if n not in names]
            keys.append(key)
            continue
        if "ask::" + key not in seen:
            ask.append(key)
        if not body:
            kind = detect(section)
            path = os.path.join(HERE, "lists", "%s.md" % kind)
            if kind and os.path.exists(path):
                body = re.sub(r"(?s)^# [^\n]*\n+## [^\n]*\n+", "", open(path, encoding="utf-8").read()).strip()
                guessed = (key, kind)
    out = ""
    if ask:
        full = "menu::" + plan not in seen   # the whole menu once per plan, then one short line
        out = "\n\n" + (ASK % (MAX_KINDS, menu_text()) if full else ASK_SHORT % os.path.join(HERE, "lists", "menu.tsv"))
    marks = {"ask::" + k for k in ask}
    if ask:
        marks.add("menu::" + plan)
    if keys:
        text, given = _declared_text(names, set())
        out += text
        marks.update(keys, ("declared::" + k for k in keys))
    else:
        given = []
    if guessed and guessed[1] not in given:
        out += "\n\n" + INTRO.format(kind=guessed[1]) + body
        marks.update((guessed[0], "had::%s::%s" % guessed))
    if marks:   # recorded only after the whole text was built, so an error loses nothing
        _remember(seen | marks)
    return out
