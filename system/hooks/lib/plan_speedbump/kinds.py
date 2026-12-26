#!/usr/bin/env python3
"""Text the plan speed bump adds: the known-mistakes list for a build kind, and the method document's front page.

When the speed bump fires on a new plan phase, recognise the build kind from THAT NEW PHASE'S OWN SECTION and hand over
ONLY that kind's known-mistakes list (lists/<kind>.md), with one check-after instruction. At most once per phase of a
plan (a retitle or a repeated edit does not attach it again).

Signals are kind-specific words only (no generic "daily", "archive", "delete"); a kind needs at least two distinct
signals and more than any other kind. Unknown or mixed: nothing is added. The lists are build evidence, not canon."""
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


def front(headings, plan_path, sop, stops, item=""):
    """The method text for this write, given the phase headings it newly adds: the SOP front page the first time for a
    plan file, then one check once per new phase with the stop list written out (stops() returns it; item is the live
    paragraph or '', added to a first page that the length cap cut before reaching it). No method document named: nothing.
    A named page that cannot be read gives a pointer line and is not recorded."""
    if not sop:
        return ""
    seen = _seen()
    plan = "front::" + os.path.realpath(plan_path)
    keys = [phase_key(plan, h) for h in headings if NUM.search(h) or re.search(r"(?i)\bphase [A-Z]\b", h)]
    if plan not in seen:
        page = front_section(sop)
        if not page:
            return "\n\nThe method's front page could not be read; plan by it from the SOP: %s" % sop
        out, new = "\n\n" + FRONT_INTRO + "\n\n" + page, [plan] + keys
        if item and item not in page:
            out += "\n\n" + item
    else:
        new = [k for k in keys if k not in seen]
        if not new:
            return ""
        out = "\n\n" + FRONT_LINE % stops()
    _remember(seen.union(new))
    return out


def block(written, before="", plan=""):
    """The text to add to the speed bump's reminder, or ''. Records the phase so it is never attached twice."""
    seen = _seen()
    for heading, section in new_sections(written, before):
        key = phase_key(plan, heading)
        if key in seen:
            continue
        kind = detect(section)
        if not kind:
            continue
        path = os.path.join(HERE, "lists", kind + ".md")
        if not os.path.exists(path):
            continue
        seen.add(key)
        _remember(seen)
        body = re.sub(r"(?s)^# [^\n]*\n+## [^\n]*\n+", "", open(path, encoding="utf-8").read()).strip()
        return "\n\n" + INTRO.format(kind=kind) + body
    return ""
