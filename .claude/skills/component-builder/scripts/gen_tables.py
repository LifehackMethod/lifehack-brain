#!/usr/bin/env python3
"""Generate the step, hand-over and owner tables from what the specs state, then check them.

    gen_tables.py --specs DIR --out DIR

Reads only the files directly in DIR whose name matches ^(CS|SK\\d+)-.*\\.md$; any other file
is ignored. A spec's id is its file name up to the first "-".
Nothing is guessed: a column no spec states is left empty and listed in unfilled.txt.
To fill one, state it in a spec and run again; never type into the tables.

What is read from the specs' text
  step list     ladder lines holding a bold sub-step number (**1.2**), under **Step N** headings
  hand-overs    tables headed "who writes | who reads" (optional columns: file, what the
                receiver needs); arrow lines inside the ladder; lines that say a file is
                written or read
  owners        "ownership" lines, and tables with "file" and "owner" columns
  step ranges   "1.1-1.4" or "1.1 to 1.4" means every step from the first to the last
  other writer  "`a.md` ... written by SK2 1.3" (or "from SK2 1.3") names the writer of that
                one file; "SK1 has written ... to `a.md`" in another spec gives the write to SK1.
                Other wordings are not decidable and count for the line's own step.
  listed in     "is/are listed in `a.md`" writes it; "lines listed in `a.md`" reads it
  not a write   "every `a.md` item" reads the file; "the owner of `a.md`" does neither
  shared input  "each seat takes in ..." or "each walker takes in ..." gives the files named
                after it to every sub-step of that step

Labels (ruling ids and design-record ids) are stripped from the text copied into the tables.

Tables with a fixed meaning (under "## APPENDIX: TABLE COLUMNS" only tables are read)
  run order | step                 positions steps, so order between two specs can be checked
  file | owner | holds             declarations only: fills the owner table and feeds the owner
                                   check; never counts as writing or reading a file
  who writes | who reads | file | what the receiver needs
                                   (in the appendix) merged into the hand-overs read from the
                                   text on (file, receiver step); fills empty columns only; a row
                                   the text does not show, or one that disagrees, is a finding.
                                   Optional column "used at": the step where the file is first
                                   used, when that is later than the receiver's own place in the
                                   run order; order is then checked with it
  file | spec line | why           (spec line as SK1:114) lines misread as hand-overs: removed

One hand-over is one (file, receiver step) pair.
Owner check: when an owner cell is a spec id or names a step, every line that says another spec
or step writes that file is a finding. A role name cannot be compared with a step; it is listed
in unfilled.txt.

Exit 0 when the check passes, 1 on any finding, 2 on unusable input.
"""
import argparse
import difflib
import os
import re
import signal
import sys

from label_grep import LABEL

TIME_LIMIT = 60
SPEC_NAME = re.compile(r"^(CS|SK\d+)-.*\.md$")
EXT = r"(?:md|json|jsonl|tsv|txt|csv|html|yaml)"
FILE_RE = re.compile(r"`((?:[\w<>*.\-]+/)*[\w<>*.\-]+\.%s|(?:[\w<>.\-]+/)+)`" % EXT)
# source files of the skill itself, not files a run hands over
SOURCE_PREFIX = ("prompts/", "scripts/", "workflows/")
SOURCE_NAMES = {"SKILL.md"}
STEP_HEAD = re.compile(r"^\*\*Step (\d+)\b[^*]*\*\*(.*)$")
SUB = re.compile(r"^[\s│]*[├└].*?\*\*(\d+\.\d+)\*\*\s*(.*)$")
NUM = re.compile(r"(?<![\w.])(\d+)\.(\d+)(?:(?:\s*[-–]\s*|\s+to\s+)(\d+)\.(\d+))?(?!\w|\.\d)")
WRITE_VERB = re.compile(
    r"\b(?:writes?|written|writing|saved?|appends?|appended|adds? (?:\w+ )?to|logged)\b"
    r"|\bto\s*(?=`)|\bgo(?:es)? (?:in|into|to)\b|\bfor\s*(?=`lessons)"
    r"|\binto\s*(?=`)|\bgenerated\b(?=[^`]{0,40}`)|\b(?:is|are) listed in\b", re.I)
# "a code check in X" is a thing, not an act of reading, so it is not a take verb
TAKE_VERB = re.compile(
    r"\b(?:reads?|read by|takes? in|takes|reading|against|from|counts?|"
    r"(?<!code )(?<!a )checks?|compares?|rebuilt from|built from|in front of|"
    r"(?<!is )(?<!are )listed in)\b|⟵", re.I)
SHARED_INPUT = re.compile(r"\beach (?:seat|walker) takes in\b", re.I)
# ids of the design record: council and shake findings, meeting and carry items. A part's name
# (SK4, CS) is never one, and a bracket is taken only together with its partner.
ONE_ID = r"(?!(?:SK|CS)\d)[A-Z]{1,2}\d+\b"
ID_LIST = r"%s(?:\s*,\s*%s)*" % (ONE_ID, ONE_ID)
RECORD_ID = (r"(?:(?:council|(?:late )?shake|late)\s+(?:\(%s\)|%s)"
             r"|(?:must-land|smarter-way)\s+\d+\b"
             r"|\b(?:F1-slice|FJ|FA|C2?)-\d+\b|\bJ\d+\b)" % (ID_LIST, ID_LIST))
# a phrase that names the writer of the file just before it
WRITTEN_BY = re.compile(r"\b(?:written by|from)\s+((?:(?:CS|SK\d+)\s+)?\d+\.\d+)")
# another part named as the one doing the writing
OTHER_WRITES = re.compile(
    r"\b(CS|SK\d+)(?:\s+(\d+)\.(\d+))?\s+(?:has\s+|have\s+)?(?:writes|wrote|written)\b")
WRITE_BLOCK = re.compile(r"\*\*(?:[^*]*Files it writes|[^*]*Write targets|Files):?\*\*", re.I)
SKIP_HEADING = re.compile(r"^##+\s.*(DEPARTED|ROUTED|DECISIONS|OPEN\b|CARRIED)", re.I)
APPENDIX = re.compile(r"^##\s+APPENDIX: TABLE COLUMNS\b", re.I)
MARKS = re.compile(r"\[(?:ruled|canon|rests on|OPEN)\b[^\]]*\]")


def norm(name):
    """One spelling per file: every placeholder or star becomes *."""
    return re.sub(r"<[^>]*>|\*", "*", name.strip())


def cells(line):
    parts = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [p.replace("\\|", "|").strip() for p in parts]


def unlabel(text):
    """Text copied from a spec into a table, without ruling labels or design-record ids."""
    text = MARKS.sub("", text)
    text = re.sub(RECORD_ID, "", text)
    text = re.sub(r"(?:\b(?:tracked )?per |\bruling )?" + LABEL.pattern, "", text)
    # tidy what the removed id leaves behind
    text = re.sub(r"\(\s*[:;,]\s*", "(", text)
    text = re.sub(r"\s*[:;,]?\s*\)", ")", text)
    text = re.sub(r"\s*\[\s*\]|\s*\(\s*\)", "", text)
    text = re.sub(r"\s+([,;.:])", r"\1", text)
    text = re.sub(r"([,;])(?:\s*[,;])+", r"\1", text)
    return re.sub(r" {2,}", " ", text).strip(" ,;:")


def files_in(label):
    """The file or section names a table cell states."""
    found = [norm(f) for f in FILE_RE.findall(label)]
    return found or [norm(f) for f in re.findall(r"`([^`]+)`", label)] or [norm(label)]


class Data:
    def __init__(self):
        self.specs = []
        self.steps = []          # dicts: spec, num, what, stop, line
        self.hands = []          # dicts: line, writers, readers, file, need
        self.uses = []           # (kind make|take, file, spec, sub or None, line)
        self.owners = {}         # file -> list of (owner, where), from ownership lines
        self.table_owners = []   # (file, owner, holds, steps or specs it names, where)
        self.order = {}          # "SPEC n.m" -> number
        self.stated = []         # appendix hand-over rows: file, writers, readers, need, line
        self.drops = []          # (file, spec id, line number, where)


def refs(text, own, ids):
    """Sub-step references in a phrase: list of (spec, (major, minor) or None).

    ids maps each spec id to the sub-step numbers its ladder holds.
    """
    out = []
    tokens = []
    if ids:
        for m in re.finditer(r"\b(%s)\b" % "|".join(map(re.escape, ids)), text):
            tokens.append((m.start(), m.end(), m.group(1)))
    used_specs = set()
    for m in NUM.finditer(text):
        spec = own
        for start, end, sid in tokens:
            if end <= m.start():
                spec = sid
                used_specs.add(start)
        first = (int(m.group(1)), int(m.group(2)))
        out.append((spec, first))
        if m.group(3):
            last = (int(m.group(3)), int(m.group(4)))
            between = {n for n in ids.get(spec, ()) if first < n < last}
            if first[0] == last[0]:
                between |= {(first[0], k) for k in range(first[1] + 1, last[1])}
            out += [(spec, n) for n in sorted(between)]
            out.append((spec, last))
    for start, _end, sid in tokens:
        if start not in used_specs:
            out.append((sid, None))
    return out


def ref_text(ref):
    spec, num = ref
    return spec if num is None else "%s %d.%d" % (spec, num[0], num[1])


def file_uses(text, in_write_block, sid, ids):
    """Yield (kind, file, writer) for each file named in one line.

    kind is make, take or None. writer is None when the line's own step is meant, else the
    (spec, sub-step) the line names as the one writing.
    """
    text = MARKS.sub("", text)
    found = list(FILE_RE.finditer(text))
    verbs = text
    for by in WRITTEN_BY.finditer(text):
        earlier = [m for m in found if m.end() <= by.start()]
        if not earlier:
            continue
        gap = text[earlier[-1].end():by.start()]
        if any(mark in gap for mark in ("`", ";", "⟵")) or len(gap) > 80:
            continue
        name = earlier[-1].group(1)
        if not (name.startswith(SOURCE_PREFIX) or name in SOURCE_NAMES):
            yield "make", norm(name), refs(by.group(1), sid, ids)[0]
        # blank the phrase so its verb does not reach the files that follow
        verbs = verbs[:by.start()] + " " * (by.end() - by.start()) + verbs[by.end():]
    for m in found:
        name = m.group(1)
        if name.startswith(SOURCE_PREFIX) or name in SOURCE_NAMES:
            continue
        clause_start = max(verbs.rfind(";", 0, m.start()), verbs.rfind(". ", 0, m.start())) + 1
        before_name = verbs[clause_start:m.start()]
        last_w = max((v.end() for v in WRITE_VERB.finditer(verbs, clause_start)
                      if v.start() < m.start()), default=-1) - clause_start
        last_t = max((v.end() for v in TAKE_VERB.finditer(before_name)), default=-1)
        writer = None
        after = text[m.end():]
        if before_name.rstrip(" `").endswith("owner of"):
            kind = None
        elif before_name.rstrip(" `").endswith("every") and re.match(r"\s*items?\b", after):
            kind = "take"
        elif in_write_block:
            kind = "make"
        elif last_w >= 0 and last_w >= last_t:
            kind = "make"
            other = [o for o in OTHER_WRITES.finditer(before_name)
                     if o.group(1) != sid and o.group(1) in ids]
            if other:
                o = other[-1]
                writer = (o.group(1), (int(o.group(2)), int(o.group(3))) if o.group(2) else None)
        elif last_t >= 0:
            kind = "take"
        else:
            kind = None
        yield kind, norm(name), writer


def read_specs(folder):
    names = sorted(n for n in os.listdir(folder)
                   if SPEC_NAME.match(n) and os.path.isfile(os.path.join(folder, n)))
    data = Data()
    texts, ids = {}, {}
    for name in names:
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            texts[name] = fh.read().split("\n")
        numbers = {m.group(1) for m in map(SUB.match, texts[name]) if m}
        ids[name.split("-")[0]] = sorted(tuple(map(int, n.split("."))) for n in numbers)
    for name in names:
        sid = name.split("-")[0]
        data.specs.append((sid, name))
        read_one(data, sid, name, texts[name], ids)
    return data


def read_one(data, sid, name, lines, ids):
    header = None          # current markdown table header
    major = None
    stop_step = False
    cur = None             # current sub-step dict
    skipping = False
    appendix = False
    write_block = False
    shared = []            # (step number, file, where) every sub-step of that step takes in
    for no, line in enumerate(lines, 1):
        where = "%s:%d" % (name, no)
        stripped = line.strip()
        if stripped.startswith("#"):
            if re.match(r"^##?\s", stripped):
                appendix = bool(APPENDIX.match(stripped))
            skipping = not appendix and bool(SKIP_HEADING.match(stripped))
            write_block = False
            major = cur = None
            header = None
            continue
        if skipping or "**ENDED" in stripped:
            continue
        if stripped.startswith("|"):
            row = cells(stripped)
            if all(re.fullmatch(r":?-+:?", c or "-") for c in row):
                continue
            if header is None:
                header = [c.lower() for c in row]
                continue
            read_row(data, sid, where, header, dict(zip(header, row)), ids, appendix)
            continue
        header = None
        if appendix:
            continue
        if not stripped:
            write_block = False
            continue
        head = STEP_HEAD.match(stripped)
        if head:
            major = int(head.group(1))
            stop_step = "HIS STOP" in head.group(2)
            cur = None
            write_block = False
            continue
        sub = SUB.match(line) if major is not None else None
        if sub:
            a, b = sub.group(1).split(".")
            what = MARKS.sub("", sub.group(2))
            talk = bool(re.search(r"\bTALK\b", line))
            what = re.sub(r"^(?:ALONE|TALK)\s*[—-]*\s*", "", what).strip()
            cur = {"spec": sid, "num": (int(a), int(b)), "what": what,
                   "stop": "STOP" if (stop_step and talk) else "no", "line": where}
            data.steps.append(cur)
        elif stripped.startswith(("└", "```")):
            cur = None
        in_ladder = cur is not None and (sub or stripped.startswith(("│", "⑂", "⟵", "⟶")))
        if not in_ladder and not sub:
            cur = None
        num = cur["num"] if cur else None
        if cur:
            read_arrows(data, sid, where, num, stripped, ids)
        if WRITE_BLOCK.search(stripped):
            write_block = True
        elif write_block and not line.startswith((" ", "\t")):
            write_block = False
        if re.search(r"\bownership\b", stripped, re.I):
            read_ownership(data, where, MARKS.sub("", stripped))
        every = SHARED_INPUT.search(line) if cur else None
        if every:
            shared += [(num[0], norm(f), where) for f in FILE_RE.findall(MARKS.sub("", line[every.end():]))]
        for kind, fname, writer in file_uses(line, write_block, sid, ids):
            if kind is None:
                continue
            if writer:
                data.uses.append((kind, fname, writer[0], writer[1], where))
                continue
            at = num
            if at is None:
                # a line outside the ladder may still name the sub-step, as in "`a.md` 1.1"
                after = line.split("`%s`" % fname, 1)
                tail = after[1].split(";")[0] if len(after) == 2 else ""
                m = re.match(r"(?:,[^0-9;]*)?\s+(\d+)\.(\d+)(?![\w.])", tail)
                at = (int(m.group(1)), int(m.group(2))) if m else None
            data.uses.append((kind, fname, sid, at, where))
    for major, fname, where in shared:
        for s in data.steps:
            if s["spec"] == sid and s["num"][0] == major:
                data.uses.append(("take", fname, sid, s["num"], where))


def read_arrows(data, sid, where, num, text, ids):
    text = MARKS.sub("", text)
    for part in re.split(r"(?=[⟵⟶])", text):
        out = re.match(r"⟶\s*for\s+([^:]+):\s*[\"“]([^\"”]+)[\"”]\s*(?:\((.*)\))?", part)
        inc = re.match(r"⟵\s*(?:incoming )?from\s+([^:]+):\s*(.*)", part)
        if out:
            readers = refs(out.group(1), sid, ids) or [(out.group(1).strip(), None)]
            data.hands.append(hand(where, [(sid, num)], readers, out.group(2),
                                   out.group(3) or ""))
        elif inc:
            writers = refs(inc.group(1), sid, ids) or [(inc.group(1).strip(), None)]
            for item in re.findall(r"[\"“]([^\"”]+)[\"”]|`([^`]+)`", inc.group(2)):
                data.hands.append(hand(where, writers, [(sid, num)], item[0] or item[1], ""))


def hand(where, writers, readers, fname, need, used=None):
    return {"line": where, "writers": writers, "readers": readers,
            "file": norm(fname), "need": need, "used": used}


def read_row(data, sid, where, header, row, ids, appendix):
    def col(*starts):
        for key in header:
            if key.startswith(starts):
                return MARKS.sub("", row.get(key, "")).strip()
        return ""

    if "who writes" in header and "who reads" in header:
        files = files_in(col("file", "section"))
        w_text, r_text = col("who writes"), col("who reads")
        writers = refs(w_text, sid, ids) or [(w_text, None)]
        readers = refs(r_text, sid, ids) or [(r_text, None)]
        need = col("what the receiver needs", "needs")
        used = next((r for r in refs(col("used at"), sid, ids) if r[1] is not None), None)
        for fname in files:
            if appendix:
                data.stated.append(hand(where, writers, readers, fname, need, used))
                continue
            data.hands.append(hand(where, writers, readers, fname, need))
            if FILE_RE.fullmatch("`%s`" % fname.replace("*", "<x>")):
                for spec, num in writers:
                    data.uses.append(("make", fname, spec, num, where))
                for spec, num in readers:
                    data.uses.append(("take", fname, spec, num, where))
    elif "file" in header and "spec line" in header:
        line = re.search(r"\b([A-Z]+\d*)\b[^:|]*:\s*(\d+)", col("spec line"))
        for fname in files_in(col("file")):
            data.drops.append((fname, line.group(1) if line else "",
                               int(line.group(2)) if line else 0, where))
    elif "file" in header and any("owner" in h for h in header):
        owner = MARKS.sub("", next(row.get(h, "") for h in header if "owner" in h)).strip()
        holds = col("holds", "what it holds")
        bare = owner.strip(" `")
        if NUM.search(owner):
            named = refs(owner, sid, ids)
        else:
            named = [(bare, None)] if bare in ids else []
        for fname in files_in(col("file")):
            if fname and owner:
                data.table_owners.append((fname, owner, holds, named, where))
    elif "run order" in header and "step" in header:
        found = refs(row.get("step", ""), sid, ids)
        if found and found[0][1] is not None:
            try:
                data.order[ref_text(found[0])] = float(row.get("run order", ""))
            except ValueError:
                pass


def read_ownership(data, where, text):
    body = text.split(":**", 1)[-1]
    for clause in body.split(";"):
        files = FILE_RE.findall(clause)
        if files and ":" in clause:
            owner = clause.rsplit(":", 1)[1].strip(" .")
            for fname in files:
                data.owners.setdefault(norm(fname), []).append((owner, where))


def is_file(name):
    return bool(re.search(r"\.%s$|/$" % EXT, name))


def before(data, a, b):
    """True or False when the specs state which comes first; None when they do not."""
    x, y = data.order.get(ref_text(a)), data.order.get(ref_text(b))
    if x is not None and y is not None:
        return x <= y
    if a[0] == b[0] and a[1] is not None and b[1] is not None:
        return a[1] <= b[1]
    return None


def drop_lines(data):
    """Remove what the 'not a hand-over' rows name. Returns (number removed, findings)."""
    removed, findings = 0, []
    for fname, sid, no, where in data.drops:
        def hit(name, line):
            spec_file, number = line.rsplit(":", 1)
            return name == fname and spec_file.split("-")[0] == sid and int(number) == no

        hands = [h for h in data.hands if not hit(h["file"], h["line"])]
        uses = [u for u in data.uses if not (u[0] == "take" and hit(u[1], u[4]))]
        if len(hands) == len(data.hands) and len(uses) == len(data.uses):
            findings.append(
                "FINDING not-a-hand-over row unused: '%s' at %s:%d (stated at %s) matches no "
                "hand-over read from the specs. What to do instead: correct the spec line or "
                "delete the row." % (fname, sid, no, where))
        else:
            removed += 1
        data.hands, data.uses = hands, uses
    return removed, findings


def handovers(data):
    """One row for each (file, receiver step) the specs' text states."""
    raw = list(data.hands)
    covered = {(h["file"], ref_text(r)) for h in raw for r in h["readers"]}
    makers = {}
    for kind, fname, spec, num, where in data.uses:
        if kind == "make":
            makers.setdefault(fname, []).append((spec, num))
    extra = {}
    for kind, fname, spec, num, where in data.uses:
        key = (fname, ref_text((spec, num)))
        if kind != "take" or key in covered or fname not in makers or key in extra:
            continue
        extra[key] = hand(where, sorted(set(makers[fname]), key=ref_text), [(spec, num)],
                          fname, "")
    rows = {}
    for h in raw + list(extra.values()):
        for reader in h["readers"]:
            row = rows.setdefault((h["file"], ref_text(reader)), {
                "file": h["file"], "reader": reader, "writers": [], "needs": [], "lines": [],
                "used": None})
            row["writers"] += [w for w in h["writers"] if w not in row["writers"]]
            if h["need"] and h["need"] not in row["needs"]:
                row["needs"].append(h["need"])
            if h["line"] not in row["lines"]:
                row["lines"].append(h["line"])
    for row in rows.values():
        row["senders"] = sorted({w[0] for w in row["writers"]})
    return rows


def plain(text):
    return " ".join(text.replace("`", "").lower().split()).strip(" .")


def merge_stated(data, rows):
    """Merge the appendix hand-over rows into the rows read from the text."""
    findings = []
    filled = {}
    for s in data.stated:
        stepped = [w for w in s["writers"] if w[1] is not None]
        for reader in s["readers"]:
            key = (s["file"], ref_text(reader))
            row = rows.get(key)
            if row is None:
                findings.append(
                    "FINDING stated hand-over not found: '%s' to %s (stated at %s) is not shown "
                    "by the specs' text. What to do instead: say in the receiving step's own "
                    "line that it reads the file, or delete the row." % (key + (s["line"],)))
                continue
            row["used"] = s["used"] or row["used"]
            text_writers = [w for w in row["writers"] if w[1] is not None]
            if key not in filled:
                filled[key] = {"had_steps": bool(text_writers), "had_need": bool(row["needs"])}
            was = filled[key]
            if not was["had_steps"]:
                row["writers"] += [w for w in stepped if w not in row["writers"]]
            else:
                missing = [w for w in s["writers"]
                           if NUM.search(ref_text(w)) and not any(
                               w[0] == g[0] and g[1] in (None, w[1]) for g in row["writers"])]
                if missing:
                    findings.append(
                        "FINDING conflict: '%s' to %s: the row at %s names writer(s) %s, but the "
                        "text (%s) names only %s. What to do instead: make the two agree."
                        % (key + (s["line"], ", ".join(map(ref_text, missing)),
                                  ", ".join(row["lines"]),
                                  ", ".join(map(ref_text, row["writers"])))))
            if not s["need"]:
                continue
            if not was["had_need"]:
                if s["need"] not in row["needs"]:
                    row["needs"].append(s["need"])
            elif not any(plain(s["need"]) in plain(n) or plain(n) in plain(s["need"])
                         for n in row["needs"]):
                findings.append(
                    "FINDING conflict: '%s' to %s: what the receiver needs is '%s' at %s but '%s' "
                    "at %s. What to do instead: use one wording."
                    % (key + (s["need"], s["line"], " / ".join(row["needs"]),
                              ", ".join(row["lines"]))))
    return findings


def check_owners(data):
    findings, not_comparable = [], []
    for fname, owner, _holds, named, where in data.table_owners:
        if not named:
            not_comparable.append("%s: owner '%s' (%s)" % (fname, owner, where))
            continue
        others = {}
        for kind, f, spec, num, at in data.uses:
            if kind != "make" or f != fname:
                continue
            if not any(spec == o and (on is None or num is None or num == on) for o, on in named):
                others.setdefault(ref_text((spec, num)), at)
        if others:
            findings.append(
                "FINDING owner-mismatch: '%s' has owner '%s' at %s, but another writer is named: "
                "%s. What to do instead: change the owner table, or have only the owner write it."
                % (fname, owner, where,
                   ", ".join("%s (%s)" % item for item in sorted(others.items()))))
    return findings, sorted(set(not_comparable))


def check(data, rows):
    findings, unchecked = [], []
    made = {}
    for kind, fname, spec, num, where in data.uses:
        if kind == "make":
            made.setdefault(fname, where)
    reported = set()
    for kind, fname, spec, num, where in data.uses:
        if kind != "take" or fname in made or fname in reported:
            continue
        reported.add(fname)
        close = difflib.get_close_matches(fname, list(made), n=1, cutoff=0.8)
        if close:
            findings.append(
                "FINDING file-name: '%s' is taken in at %s but no spec writes it; the closest "
                "written name is '%s' (%s). What to do instead: use one name in both specs."
                % (fname, where, close[0], made[close[0]]))
        else:
            findings.append(
                "FINDING no-maker: '%s' is taken in at %s but no spec says who writes it. "
                "What to do instead: state in the owning spec which step writes it."
                % (fname, where))
    for row in rows.values():
        reader = row["used"] or row["reader"]
        verdicts = [before(data, w, reader) for w in row["writers"]]
        if True in verdicts:
            continue
        senders = ", ".join(ref_text(w) for w in row["writers"])
        if verdicts and all(v is False for v in verdicts):
            findings.append(
                "FINDING order: '%s' is received at %s before its sender (%s), stated at %s. What "
                "to do instead: move the writing step earlier or the reading step later in the "
                "spec." % (row["file"], ref_text(reader), senders, ", ".join(row["lines"])))
        else:
            unchecked.append("%s: %s -> %s (%s)" % (
                row["file"], senders.replace(", ", "+"), ref_text(reader),
                ", ".join(row["lines"])))
    if not rows:
        findings.append(
            "FINDING zero-hand-overs: no hand-over was read from %d spec(s) (first: %s:1). What to "
            "do instead: give each spec a 'who writes | who reads' table or ladder arrow lines."
            % (len(data.specs), data.specs[0][1] if data.specs else "none"))
    return findings, sorted(set(unchecked))


def build_tables(data, rows):
    steps = []
    for s in data.steps:
        sid = ref_text((s["spec"], s["num"]))
        order = data.order.get(sid)
        steps.append({"order": "" if order is None else "%g" % order, "id": sid,
                      "spec": s["spec"], "what happens": unlabel(s["what"]), "stop?": s["stop"],
                      "stated at": s["line"]})
    joints = []
    for i, h in enumerate(rows.values(), 1):
        used = h["used"] or h["reader"]
        joints.append({"id": "H%d" % i, "origin": ", ".join(h["lines"]),
                       "made_at": "+".join(ref_text(w) for w in h["writers"] if w[1]),
                       "sender": "+".join(h["senders"]),
                       "file": h["file"],
                       "used_at": ref_text(used) if used[1] else "",
                       "receiver": ref_text(h["reader"]),
                       "what the receiver needs": unlabel(" / ".join(h["needs"]))})
    declared = {t[0] for t in data.table_owners}
    files = sorted({u[1] for u in data.uses if is_file(u[1])} | set(data.owners) | declared)
    owners = []
    for fname in files:
        table = [t for t in data.table_owners if t[0] == fname]
        names = [t[1] for t in table] or [o for o, _w in data.owners.get(fname, [])]
        written = sorted({ref_text((s, n)) for k, f, s, n, _w in data.uses
                          if k == "make" and f == fname})
        owners.append({"file": fname,
                       "its one owner": unlabel(" / ".join(sorted(set(names)))),
                       "what it holds": unlabel(next((t[2] for t in table if t[2]), "")),
                       "written by": "+".join(written)})
    return {"steps": steps, "joints": joints, "owners": owners}


COLUMNS = {
    "steps": ["order", "id", "spec", "what happens", "stop?", "stated at"],
    "joints": ["id", "origin", "made_at", "sender", "file", "used_at", "receiver",
               "what the receiver needs"],
    "owners": ["file", "its one owner", "what it holds", "written by"],
}
KEY = {"steps": "id", "joints": "id", "owners": "file"}


def write(path, text):
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)


def write_tables(out, tables, unchecked, not_comparable):
    os.makedirs(out, exist_ok=True)
    unfilled, columns, cells_empty = [], 0, 0
    for name, table in tables.items():
        cols = COLUMNS[name]
        body = ["# " + "\t".join(cols)]
        for row in table:
            body.append("\t".join(re.sub(r"[\t\r\n]+", " ", row[c]) for c in cols))
        write(os.path.join(out, name + ".tsv"), "\n".join(body) + "\n")
        for col in cols:
            empty = [r[KEY[name]] for r in table if not r[col]]
            if empty:
                columns += 1
                cells_empty += len(empty)
                unfilled.append("%s.tsv\t%s\t%d of %d rows\t%s"
                                % (name, col, len(empty), len(table), ", ".join(empty)))
    text = "# table\tcolumn\tempty\trows (no spec states the value)\n" + "\n".join(unfilled) + "\n"
    if unchecked:
        text += ("\n# order not checked: no spec states which end comes first "
                 "(state a 'run order | step' table)\n" + "\n".join(unchecked) + "\n")
    if not_comparable:
        text += ("\n# owner not compared with writers: the owner is a role name, not a spec id "
                 "or step\n" + "\n".join(not_comparable) + "\n")
    write(os.path.join(out, "unfilled.txt"), text)
    return columns, cells_empty


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--specs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if hasattr(signal, "SIGALRM"):
        signal.alarm(TIME_LIMIT)
    if not os.path.isdir(args.specs):
        print("FAILED: --specs is not a folder: %s. What to do instead: pass the folder that "
              "holds the spec .md files." % args.specs, file=sys.stderr)
        return 2
    data = read_specs(args.specs)
    removed, findings = drop_lines(data)
    rows = handovers(data)
    findings += merge_stated(data, rows)
    more, unchecked = check(data, rows)
    mismatches, not_comparable = check_owners(data)
    findings += more + mismatches
    tables = build_tables(data, rows)
    columns, empty = write_tables(args.out, tables, unchecked, not_comparable)
    print("specs read: %d" % len(data.specs))
    print("steps listed: %d" % len(tables["steps"]))
    print("hand-overs checked: %d" % len(rows))
    print("stated hand-over rows merged in: %d" % len(data.stated))
    print("removed as not hand-overs: %d" % removed)
    print("hand-overs with order not checkable: %d" % len(unchecked))
    print("files in the owner table: %d" % len(tables["owners"]))
    print("owner declarations compared with writers: %d (role-name owners not compared: %d)"
          % (len(data.table_owners) - len(not_comparable), len(not_comparable)))
    print("columns left unfilled: %d (%d empty cells, listed in unfilled.txt)" % (columns, empty))
    print("findings: %d" % len(findings))
    for f in findings:
        print(f, file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
