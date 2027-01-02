#!/usr/bin/env python3
"""conform — check a skill/runner folder (or one file) against the skill conformance rules (conform-rules.md).

LLM CONTEXT
  WHY:          The SOP v2 laws (never silence an external command, exit 0 is never proof of work,
                checks test content, the AI-to-code handoff is a fixed-shape contract, and for ordered
                skills: card / runner-only-writes-record / truncation guard / read-only ai / pinned
                model + ccv) were prose. This tool turns the code-checkable ones into a verdict a
                build window can run, so "conforms" stops being a claim and becomes a read-back.
  RULES:        Loaded from conform-rules.md (id | scope | check). A rule marked `judge` is only ever
                listed for a human (JUDGE line); a rule marked `code` must have a detector in DETECTORS
                below, else the tool exits 4 rather than quietly skipping it.
  USAGE:        conform.py <path> [--plan <planfile>]       path = folder or single file (the old /build doors)
                conform.py --json [--strict] <skill folder>       the drafted-folder check (CONTRACT.md, SKF rules)
                conform.py --run-start [--strict] <skill folder>  the same, cached in ~/.cache/lifehack/conform-cache/
  FOLDER MODE:  stdout is one JSON object {pass, failures:[{id,rule,detail}], warnings:[...], rules_version}
                (rules_version = sha256 of conform-rules.md). --json exits 0 pass / 1 fail; --run-start exits 0
                whenever it formed a verdict (watch-only: the caller decides); both exit 4 with pass:false JSON
                when no verdict could be formed. Reach (CONTRACT.md 5.1): a folder with .stamp.json, or on the
                stamped-folder list, or checked with --strict, fails on `code` hits; any other folder (existing
                unstamped skills) gets every hit as a warning and passes. The cache key is a hash of every file in
                the folder (not review_hash: conform also reads files review_hash leaves out), plus rules_version,
                this file, the register and the reach inputs; a broken cache entry is rebuilt.
  OUTPUT:       one line per finding `FAIL|PASS|N/A|EXCEPTION|JUDGE <rule> <file:line> <why>`, then
                `verdict=<PASS|FAIL|N/A> scope=<s> examined=<n> fail=<n> exceptions=<n> judge=<n>`.
  EXIT:         0 PASS · 1 FAIL · 3 N/A · 4 could-not-read (message on stderr AND stdout).
  GUARDS:       - Never exit 0 on an error: unreadable path, missing rules file, a code rule with no
                  detector, a bad --plan -> exit 4.
                - A declared scope LOWER than the evidence loses: evidence wins, `FAIL SCOPE` printed.
                - Inline waivers (`# conform: allow ...`) are never declarations; only `conform.decl`
                  or the --plan file can declare `exception: <ID> because <reason>` (reason required).
                - Comment lines are skipped when scanning code patterns (they quote the offender).
                - JUDGE rules (ORD-6; SKF judge rules) never pass or fail a verdict on their own.
  FAIL_POSTURE: closed. Anything the tool cannot read or cannot evaluate is exit 4, not a pass.
                Detectors are heuristics (one layer, not perfect enforcement): they err toward
                flagging the common shapes and say which line and why, so a human can rule.
  SIGNPOST:     rules data = system/tools/conform-rules.md · fixtures + check.log =
                system/tools/fixtures/conform/ (run_check.sh regenerates check.log) ·
                design contract = the build-skill plan's contract.md (path mode) and
                system/templates/skill-template/CONTRACT.md + schema/ (folder mode) · tests =
                system/tools/tests/test_conform_folder.py.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(HERE, "conform-rules.md")

CODE_EXT = {".sh", ".bash", ".zsh", ".py", ".js", ".ts"}
SHELL_EXT = {".sh", ".bash", ".zsh", ""}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}

# Commands whose failure must never be silenced (fetch / send / write to the outside world).
FETCH_CMDS = {"curl", "wget", "gh", "gws", "gog", "gcalcli", "osascript", "sendmail", "mail",
              "mailx", "ssh", "scp", "rsync", "sftp"}
FETCH_LIST_TEXT = ("curl, wget, gh, gws, gog, gcalcli, git push, osascript, sendmail/mail(x), "
                   "ssh/scp/rsync/sftp, python -c with requests/urllib/httpx")

SILENCE_RE = re.compile(r'2>\s*/dev/null|>\s*/dev/null\s+2>&1|&>\s*/dev/null|>&\s*/dev/null\s+2>&1|2>&1\s*>\s*/dev/null')
PY_SILENCE_RE = re.compile(r'DEVNULL|2>\s*/dev/null|\|\|\s*true')
PY_FETCH_RE = re.compile(r'\b(curl|wget|gh|gws|gog|gcalcli|osascript|sendmail|rsync|scp|ssh)\b|git["\', ]+push|requests\.|urllib|httpx')

# A line that tests CONTENT (not rc, not presence).
CONTENT_RE = re.compile(
    r'\b(grep|egrep|jq|cmp|diff|case|awk|verify\w*|validate\w*|check_\w+|assert\w*|sha\d*sum|md5\w*)\b|=~'
    r'|\[\[?\s*!?\s*"?\$\{?(?!\?)\w+\}?"?\s*(==?|!=|-eq|-ne|-gt|-ge|-lt|-le)\s')
PRESENCE_RE = re.compile(
    r'\[\[?\s+!?\s*-[sfe]\s|\btest\s+!?\s*-[sfe]\s|\bwc\s+-l\b|\bif\s+!?\s*ls\b|non-?empty|\[\[?\s+-n\s')
CARD_PRESENCE_RE = re.compile(r'test\s+!?\s*-[sfe]\b|\[\[?\s+!?\s*-[sfe]\s|\bls\b|wc\s+-l|non-?empty|exist|^\s*$', re.I)
SHAPE_RE = re.compile(r'\bgrep\b[^|]*(-\w*[xE]\w*|\^|\$)|\bjq\b|\bcase\b|=~|\bpython3?\b|\bawk\b'
                      r'|\[\[?\s*"?\$\{?\w+\}?"?\s*(==?|-eq|-gt|-ge|-lt|-le)\s|\btest\b[^|]*\s(=|-eq)\s|\bcmp\b|\bdiff\b')
MARK_NAME_RE = re.compile(r'(last|marker|state|tick|stamp|done|cursor|checkpoint|seen|watermark|synced|progress|success|\.ok\b|heartbeat|ran\b)', re.I)

CLAUDE_P_RE = re.compile(r'\bclaude\b[^|;]*?\s(?:-p|--print)\b')
# a -p call whose command word is a variable expansion: $X  "$X"  ${X}  ${X:-claude}
VAR_P_RE = re.compile(r'(?:^|[\s;&|(])"?\$\{?(\w+)(?::?-([^}"\s]*))?\}?"?\s[^|;]*?\s?(?:-p|--print)\b')
AI_NAME_RE = re.compile(r'CLAUDE|LLM|(?:^|_)AI(?:_|$)', re.I)
AI_ASSIGN_RE = re.compile(r'^\s*(?:export\s+|readonly\s+|local\s+)?(\w+)=(.*)$')


def ai_vars(lines):
    """Names assigned (in these lines) a value that points at claude."""
    names = set()
    for _, t in lines:
        m = AI_ASSIGN_RE.match(t)
        if m and re.search(r'claude', m.group(2), re.I):
            names.add(m.group(1))
    return names


def ai_call_pos(seg, names):
    """Index in seg where an ai `-p` call starts, or None. Literal claude, or a variable command word."""
    m = CLAUDE_P_RE.search(seg)
    if m:
        i = seg.find("claude", m.start())
        return i if i >= 0 else m.start()
    for m in VAR_P_RE.finditer(seg):
        var, dflt = m.group(1), m.group(2) or ""
        if AI_NAME_RE.search(var) or var in names or re.search(r'claude', dflt, re.I):
            return m.start()
    return None


# ---------------------------------------------------------------- loading

class CannotRead(Exception):
    pass


def read_text(path):
    try:
        with open(path, "rb") as fh:
            return fh.read().decode("utf-8", errors="replace")
    except OSError as exc:
        raise CannotRead("cannot read %s: %s" % (path, exc.strerror or exc))


def load_rules():
    """conform-rules.md -> [(id, scope, kind, text)] in file order."""
    text = read_text(RULES_FILE)
    rules = []
    for line in text.splitlines():
        m = re.match(r'^((?:ALW|ORD)-\d+)\s*\|\s*(\w+)\s*\|\s*(\w+)\b([^|]*)\|\s*([^|]*)', line)
        if m:
            rules.append((m.group(1), m.group(2).lower(), m.group(3).lower(), m.group(5).strip()))
    if not rules:
        raise CannotRead("no rules parsed from %s" % RULES_FILE)
    return rules


def strip_comment(s):
    """Cut a trailing shell/python comment, quote-aware. ` #` or line-start `#` only."""
    q = None
    for i, ch in enumerate(s):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            return s[:i]
    return s


def logical_lines(text, first_lineno=1, strip=True):
    """Join backslash continuations; drop comment-only lines; return [(lineno, text)]."""
    out, buf, start = [], "", None
    for n, raw in enumerate(text.splitlines(), first_lineno):
        line = raw.rstrip()
        if buf == "" and line.lstrip().startswith("#"):
            continue
        if strip:
            line = strip_comment(line).rstrip()
        if start is None:
            start = n
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        buf += line
        if buf.strip():
            out.append((start, buf.strip()))
        buf, start = "", None
    if buf.strip():
        out.append((start, buf.strip()))
    return out


class Unit:
    """One scannable body of code: a file, or one fenced bash block of a .md."""
    def __init__(self, label, path, lines, lang):
        self.label, self.path, self.lines, self.lang = label, path, lines, lang


def is_code_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in CODE_EXT or ext == ".card":
        return True
    if ext == "" and os.path.basename(path) != "conform.decl":
        try:
            with open(path, "rb") as fh:
                return fh.read(2) == b"#!"
        except OSError:
            return False
    return False


def walk(root):
    if os.path.isfile(root):
        return [root]
    files = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith(".pre-"))
        for fn in sorted(fns):
            files.append(os.path.join(dp, fn))
    return files


def md_blocks(path, label):
    """Fenced bash/sh/shell/zsh blocks of a markdown file -> [Unit]."""
    text = read_text(path)
    units, cur, start = [], None, 0
    for n, raw in enumerate(text.splitlines(), 1):
        m = re.match(r'^\s*(```+|~~~+)\s*(\w*)', raw)
        if m and cur is None:
            cur = (m.group(2).lower(), m.group(1), [])
            start = n + 1
            continue
        if cur is not None and raw.strip().startswith(cur[1]):
            if cur[0] in ("bash", "sh", "shell", "zsh", "console"):
                body = "\n".join(cur[2])
                units.append(Unit("%s[block@%d]" % (label, start), path,
                                  logical_lines(body, start), "sh"))
            cur = None
            continue
        if cur is not None:
            cur[2].append(raw)
    return units


# ---------------------------------------------------------------- declarations

DECL_RE = re.compile(r'^[\s\-\*`>]*(scope|exception)\s*:\s*(.*?)[\s`]*$', re.I)


def parse_decls(text, label, decls):
    for n, raw in enumerate(text.splitlines(), 1):
        m = DECL_RE.match(raw)
        if not m:
            continue
        kind, rest = m.group(1).lower(), m.group(2)
        loc = "%s:%d" % (label, n)
        if kind == "scope":
            mm = re.match(r'^(always|ordered|not-applicable)\s+because\s+(\S.*)$', rest, re.I)
            if mm:
                decls["scope"].append((mm.group(1).lower(), mm.group(2), loc))
            else:
                decls["invalid"].append((loc, "scope declaration needs `scope: <always|ordered|not-applicable> because <reason>`"))
        else:
            mm = re.match(r'^((?:ALW|ORD)-\d+)\s+because\s+(\S.*)$', rest, re.I)
            if mm:
                decls["exception"][mm.group(1).upper()] = (mm.group(2), loc)
            else:
                decls["invalid"].append((loc, "exception needs `exception: <RULE-ID> because <non-empty reason>`"))


# ---------------------------------------------------------------- shell helpers

SEG_SPLIT_RE = re.compile(r'(;;|;|&&|\|\||\bthen\b|\bdo\b|\belse\b|\belif\b)')
PREFIX_RE = re.compile(r'^(?:(?:if|elif|while|until|!|\{|\(|time|sudo|command|exec|nohup|env|then|do|else)\s+|\(+\s*|\{\s+'
                       r'|[A-Za-z_]\w*=(?:"[^"]*"|\'[^\']*\'|[^\s"\']*)\s+|[A-Za-z_]\w*=\s*"?\s*'
                       r'|timeout\s+\S+\s+|"\s*)')


def prep(line):
    """Turn command substitutions into separators so inner commands are their own segments."""
    return line.replace("$(", ";").replace("`", ";").replace("<(", ";")


def segments(line):
    parts = SEG_SPLIT_RE.split(prep(line))
    segs, delim = [], None
    for p in parts:
        if SEG_SPLIT_RE.fullmatch(p):
            delim = p
        else:
            segs.append((delim, p))
    return segs


def first_cmd(member):
    s = member.strip()
    for _ in range(8):
        n = PREFIX_RE.sub("", s, count=1)
        if n == s:
            break
        s = n
    return s


def is_fetch_member(member):
    s = first_cmd(member)
    words = s.split()
    if not words:
        return None
    w = os.path.basename(words[0].strip("\"'"))
    vm = re.match(r'^\$\{?(\w+)\}?$', w)
    if vm:  # command held in a variable, e.g. "$GWS_BIN" / $CURL
        for tok in re.split(r'_+', vm.group(1).lower()):
            if tok in FETCH_CMDS:
                return tok
    if w in FETCH_CMDS:
        return w
    if re.match(r'(ba|z)?sh$|python3?$', w) and len(words) > 1:
        sw = os.path.basename(words[1].strip("\"'"))
        if re.search(r'fetch|notify[-_]send|download', sw, re.I):
            return sw
    if w == "git" and re.search(r'\bpush\b', s):
        return "git push"
    if re.match(r'python3?$', w) and re.search(r'requests|urllib|httpx|urlopen', s):
        return "python http"
    return None


def fetch_in(seg_text):
    for member in re.split(r'(?<!\|)\|(?!\|)', seg_text):
        f = is_fetch_member(member)
        if f:
            return f
    return None


def alw1_shell(unit):
    out = []
    for n, line in unit.lines:
        segs = segments(line)
        for i, (delim, text) in enumerate(segs):
            if delim == "||" and re.match(r'^\s*(true|:|echo\b[^\n]*|printf\b[^\n]*)\s*\)?\s*$', text) and i > 0:
                f = fetch_in(segs[i - 1][1])
                if f:
                    out.append((unit.label, n, "`|| %s` swallows a failed %s" % (text.strip(), f)))
            if SILENCE_RE.search(text):
                f = fetch_in(text)
                if f:
                    out.append((unit.label, n, "stderr silenced on %s (%s)" % (f, SILENCE_RE.search(text).group(0))))
    return out


def alw1_other(unit):
    out = []
    for n, line in unit.lines:
        if PY_FETCH_RE.search(line) and PY_SILENCE_RE.search(line):
            out.append((unit.label, n, "error output silenced on a fetch/send command"))
    return out


def alw1(ctx):
    out = []
    for u in ctx["units"]:
        out += alw1_shell(u) if u.lang == "sh" else alw1_other(u)
    for cid, kind, action, check, label, n in ctx["card_lines"]:
        if kind == "code":
            u = Unit(label, None, [(n, action), (n, check)], "sh")
            out += [(l, n, w) for (l, _, w) in alw1_shell(u)]
    return dedupe(out)


def dedupe(items):
    seen, res = set(), []
    for it in items:
        k = (it[0], it[1], it[2])
        if k not in seen:
            seen.add(k)
            res.append(it)
    return res


# ALW-2 --------------------------------------------------------------

WRITE_TOUCH_RE = re.compile(r'\btouch\s+("[^"]+"|\'[^\']+\'|\S+)')
WRITE_REDIR_RE = re.compile(r'\b(?:echo|date|printf)\b[^;&|]*?>{1,2}\s*("[^"]+"|\'[^\']+\'|[^\s;&|"\']+)')


def find_marker_write(text):
    for m in WRITE_TOUCH_RE.finditer(text):
        return m.start(), m.group(1)           # touch is always a marker
    for m in WRITE_REDIR_RE.finditer(text):
        if MARK_NAME_RE.search(os.path.basename(m.group(1).strip("\"'"))):
            return m.start(), m.group(1)
    return None


def rc_only_condition(cond):
    c = cond.strip()
    if re.search(r'\$\{?(\?|rc|ret|status|exit\w*|retval|code|result)\}?"?\s*(-eq|==?)\s*"?0|\$\{?(rc|ret|status|retval)\}?"?\s*(-ne|!=)', c, re.I) \
            and not re.search(r'\b(grep|jq|cmp|diff|case|awk)\b', c):
        return True
    if CONTENT_RE.search(c):
        return False
    if "$?" in c:
        return True
    c = re.sub(r'^(if|elif|while)\s+', "", c).lstrip("! ").strip()
    return bool(c) and not re.match(r'^(\[|test\b)', c)


def alw2(ctx):
    out = []
    for u in ctx["units"]:
        if u.lang != "sh":
            continue
        L = u.lines
        for idx, (n, line) in enumerate(L):
            w = find_marker_write(line)
            if not w:
                continue
            pos, target = w
            before = line[:pos]
            why = None
            m = re.search(r'\bif\b(.*?);\s*then\b', line)
            if m and m.end() <= pos + 1 and rc_only_condition(m.group(1)):
                why = "marker %s advanced inside `if %s; then` with no content check" % (target, m.group(1).strip()[:40])
            elif "&&" in before:
                cond = before.rsplit("&&", 1)[0]
                if rc_only_condition(cond):
                    why = "marker %s advanced by `&&` on exit code alone" % target
            elif not m:
                # multi-line: look back for an `if <cmd>` ... then block (within 4 lines)
                for j in range(idx - 1, max(idx - 5, -1), -1):
                    pl = L[j][1]
                    if re.match(r'^(if|elif)\b', pl):
                        cond = " ".join(x[1] for x in L[j:idx])
                        cond = re.sub(r'\bthen\b.*$', "", cond)
                        if rc_only_condition(cond):
                            why = "marker %s advanced inside `%s` with no content check" % (target, pl[:40])
                        break
            if why:
                out.append((u.label, n, why))
    return dedupe(out)


# ALW-3 --------------------------------------------------------------

def alw3(ctx):
    out = []
    for u in ctx["units"]:
        if u.lang != "sh":
            continue
        has_content = any(CONTENT_RE.search(t) for _, t in u.lines)
        if has_content:
            continue
        for n, t in u.lines:
            m = PRESENCE_RE.search(t)
            if m:
                out.append((u.label, n, "check tests presence only (`%s`) and the file has no content test" % m.group(0).strip()))
    for cid, kind, action, check, label, n in ctx["card_lines"]:
        if kind == "code" and CARD_PRESENCE_RE.search(check) and not SHAPE_RE.search(check):
            out.append((label, n, "card %s check tests presence only" % cid))
    return dedupe(out)


# ALW-4 --------------------------------------------------------------

def alw4(ctx):
    out = []
    for u in ctx["units"]:
        if u.lang != "sh":
            continue
        L = u.lines
        for idx, (n, line) in enumerate(L):
            if not CLAUDE_P_RE.search(line):
                continue
            m = re.match(r'^(?:local\s+|export\s+)?(\w+)=\s*"?\$\(', line)
            ok = False
            if m:
                var = m.group(1)
                ref = re.compile(r'\$\{?%s\b' % re.escape(var))
                for _, t in L[idx + 1:]:
                    if ref.search(t) and (re.search(r'\bcase\b|\bgrep\b|\bjq\b|=~|\bawk\b|\bpython3?\b', t)
                                          or re.search(r'\[\[?\s*"?\$\{?%s\}?"?\s*(==?|-eq|-gt|-ge|-lt|-le)\s' % re.escape(var), t)):
                        ok = True
                        break
            else:
                if re.search(r'\|\s*(grep|jq|python3?|awk)\b', line):
                    ok = True
                else:
                    mt = re.search(r'>{1,2}\s*("[^"]+"|[^\s;&|]+)', line)
                    if mt:
                        tgt = mt.group(1).strip('"')
                        for _, t in L[idx + 1:]:
                            if tgt in t and SHAPE_RE.search(t):
                                ok = True
                                break
            if not ok:
                out.append((u.label, n, "ai output is not parsed by a fixed-shape check (case/grep -x/jq/number)"))
    for cid, kind, action, check, label, n in ctx["card_lines"]:
        if kind == "ai":
            if not check.strip():
                out.append((label, n, "ai step %s has no check" % cid))
            elif not SHAPE_RE.search(check):
                out.append((label, n, "ai step %s check has no fixed shape (presence/non-empty only)" % cid))
    return dedupe(out)


# ORD ----------------------------------------------------------------

def record_names(ctx):
    names = {"record.tsv"}
    for u in ctx["code_units"]:
        for _, t in u.lines:
            for m in re.finditer(r'--record[ =]+("?)([^\s"]+)\1', t):
                names.add(os.path.basename(m.group(2)))
    return names


def ord1(ctx):
    cards = ctx["card_files"]
    if not cards:
        return [(ctx["rootlabel"], 0, "no *.card file (id | kind | action | check) in an ordered artifact")]
    out = []
    for label in cards:
        valid = [x for x in ctx["card_lines"] if x[4] == label]
        if not valid:
            out.append((label, 0, "card has no valid `id | kind | action | check` line"))
    out += ctx["card_bad"]
    return out


def ord2(ctx):
    out = []
    names = record_names(ctx)
    name_re = re.compile("|".join(re.escape(x) for x in names) + r'|\$\{?RECORD\}?')
    for cid, kind, action, check, label, n in ctx["card_lines"]:
        if kind == "ai" and name_re.search(action):
            out.append((label, n, "ai step %s action names the record" % cid))
    for u in ctx["code_units"]:
        names = ai_vars(u.lines)
        for n, t in u.lines:
            pos = ai_call_pos(t, names)
            if pos is not None:
                body = re.sub(r'>{1,2}\s*("[^"]*"|\S+)', "", t[pos:])
                if name_re.search(body):
                    out.append((u.label, n, "claude -p call names the record in its prompt"))
    return out


GUARD_RE = re.compile(r'tail\s+-c\s*1\b|truncat|last[-_ ]?line|tail\s+-n?\s*1\b|wc\s+-c|\bnewline\b', re.I)


def runner_units(ctx):
    rec = re.compile("|".join(re.escape(x) for x in record_names(ctx)) + r'|--record|\bRECORD\b')
    shell = [u for u in ctx["code_units"] if u.lang == "sh" or u.path.endswith(".py")]
    writers = [u for u in shell if any(rec.search(t) for _, t in u.lines)]
    return writers or shell


def ord3(ctx):
    rs = runner_units(ctx)
    if not rs:
        return [(ctx["rootlabel"], 0, "no runner found to carry a truncation guard")]
    out = []
    for u in rs:
        if not any(GUARD_RE.search(t) for _, t in u.lines):
            out.append((u.label, 0, "runner has no truncation / last-line-complete guard"))
    return out


def claude_calls(ctx):
    for u in ctx["code_units"]:
        names = ai_vars(u.lines)
        for n, t in u.lines:
            for seg in re.split(r'\|\||&&|;', prep(t)):
                if ai_call_pos(seg, names) is not None:
                    yield u, n, seg


def ord4(ctx):
    out = []
    for u, n, seg in claude_calls(ctx):
        if not re.search(r'--allowed-?[tT]ools[ =]+["\']?Read["\']?(\s|$|\))', seg):
            out.append((u.label, n, "claude -p without `--allowedTools Read`"))
    return dedupe(out)


def ord5(ctx):
    out, calls = [], list(claude_calls(ctx))
    for u, n, seg in calls:
        if not re.search(r'--model[ =]+\S+', seg):
            out.append((u.label, n, "claude -p without `--model <x>`"))
    if calls and not any(re.search(r'\bccv=', t) for u in ctx["code_units"] for _, t in u.lines):
        out.append((ctx["rootlabel"], 0, "runner never records `ccv=` (claude version) per run"))
    return dedupe(out)


DETECTORS = {"ALW-1": alw1, "ALW-2": alw2, "ALW-3": alw3, "ALW-4": alw4,
             "ORD-1": ord1, "ORD-2": ord2, "ORD-3": ord3, "ORD-4": ord4, "ORD-5": ord5}


# ---------------------------------------------------------------- main

def build_context(root, files, decls):
    base = root if os.path.isdir(root) else os.path.dirname(root)

    def lab(p):
        return os.path.relpath(p, base) if os.path.isdir(root) else os.path.basename(p)

    ctx = {"rootlabel": os.path.basename(os.path.abspath(root)), "units": [], "code_units": [],
           "card_lines": [], "card_files": [], "card_bad": [], "md": [], "codefiles": [],
           "skill_units": []}
    for p in files:
        label = lab(p)
        ext = os.path.splitext(p)[1].lower()
        if os.path.basename(p) == "conform.decl":
            parse_decls(read_text(p), label, decls)
            continue
        if ext == ".md":
            if os.path.basename(p) == "SKILL.md":   # fenced bash/sh/shell blocks of a SKILL.md are executable steps
                ctx["skill_units"] += md_blocks(p, label)
            else:
                ctx["md"].append((p, label))
            continue
        if not is_code_file(p):
            continue
        text = read_text(p)
        ctx["codefiles"].append(label)
        if ext == ".card":
            ctx["card_files"].append(label)
            for n, raw in enumerate(text.splitlines(), 1):
                if not raw.strip() or raw.strip().startswith("#"):
                    continue
                f = re.split(r'\s+\|\s+', raw.strip(), maxsplit=3)
                if len(f) == 4 and f[1].strip().lower() in ("code", "ai", "human"):
                    ctx["card_lines"].append((f[0].strip(), f[1].strip().lower(), f[2].strip(), f[3].strip(), label, n))
                elif " | " in raw:
                    ctx["card_bad"].append((label, n, "malformed card line (need `id | kind | action | check`, kind code|ai|human)"))
            continue
        lang = "sh" if ext in SHELL_EXT else "other"
        u = Unit(label, p, logical_lines(text), lang)
        ctx["units"].append(u)
        ctx["code_units"].append(u)
    return ctx


def classify(ctx, decls):
    has_code = bool(ctx["codefiles"] or ctx["skill_units"])
    rec = any(re.search(r'record\.tsv|--record\b', t) for u in ctx["code_units"] for _, t in u.lines)
    if not has_code:
        ev = "not-applicable"
    elif ctx["card_files"] or rec:
        ev = "ordered"
    else:
        ev = "always"
    return ev


RANK = {"not-applicable": 0, "always": 1, "ordered": 2}


def emit(line):
    print(line)


def main(argv):
    args, plan = [], None
    i = 0
    while i < len(argv):
        if argv[i] == "--plan" and i + 1 < len(argv):
            plan = argv[i + 1]
            i += 2
        else:
            args.append(argv[i])
            i += 1
    if len(args) != 1:
        raise CannotRead("usage: conform.py <path> [--plan <planfile>]")
    root = args[0]
    if not os.path.exists(root):
        raise CannotRead("path does not exist: %s" % root)
    rules = load_rules()
    for rid, scope, kind, _ in rules:
        if kind == "code" and rid not in DETECTORS:
            raise CannotRead("rule %s is marked code in conform-rules.md but conform.py has no detector" % rid)

    decls = {"scope": [], "exception": {}, "invalid": []}
    files = walk(root)
    if os.path.isfile(root):
        d = os.path.join(os.path.dirname(os.path.abspath(root)), "conform.decl")
        if os.path.isfile(d):
            parse_decls(read_text(d), "conform.decl", decls)
    if plan:
        parse_decls(read_text(plan), os.path.basename(plan), decls)
    ctx = build_context(root, files, decls)

    evidence = classify(ctx, decls)
    scope = evidence
    findings = []   # (status, rule, loc, why)
    if decls["scope"]:
        dscope, dwhy, dloc = decls["scope"][-1]
        if RANK[dscope] < RANK[evidence]:
            findings.append(("FAIL", "SCOPE", dloc, "declared scope %s is lower than the evidence (%s); evidence wins" % (dscope, evidence)))
        else:
            scope = dscope
    for loc, why in decls["invalid"]:
        findings.append(("FAIL", "DECL", loc, why))

    if scope == "not-applicable":
        reason = "no executable code" if not decls["scope"] else decls["scope"][-1][1]
        if evidence == "not-applicable" and not any(f[0] == "FAIL" for f in findings):
            for f in findings:
                emit("%s %s %s %s" % f)
            emit("N/A - %s: %s" % (root, reason))
            emit("verdict=N/A scope=not-applicable examined=0 fail=0 exceptions=0 judge=0")
            return 3

    ctx["units"] += ctx["skill_units"]
    # markdown fenced bash blocks count when the folder has code
    if ctx["codefiles"]:
        for p, label in ctx["md"]:
            ctx["units"] += md_blocks(p, label)

    judge = 0
    for rid, rscope, kind, text in rules:
        if rscope == "ordered" and scope != "ordered":
            continue
        if kind == "judge":
            emit("JUDGE %s - %s" % (rid, text))
            judge += 1
            continue
        hits = DETECTORS[rid](ctx)
        if not hits:
            findings.append(("PASS", rid, "-", "no violations found"))
            continue
        for label, n, why in hits:
            loc = "%s:%d" % (label, n) if n else label
            if rid in decls["exception"]:
                findings.append(("EXCEPTION", rid, loc, "%s [declared at %s: %s]" % (why, decls["exception"][rid][1], decls["exception"][rid][0])))
            else:
                findings.append(("FAIL", rid, loc, why))
    used = {f[1] for f in findings if f[0] == "EXCEPTION"}
    for rid in decls["exception"]:
        if rid not in used:
            findings.append(("EXCEPTION", rid, "-", "unused"))

    nfail = sum(1 for f in findings if f[0] == "FAIL")
    nexc = sum(1 for f in findings if f[0] == "EXCEPTION" and f[2] != "-")
    for f in findings:
        emit("%s %s %s %s" % f)
    examined = len(ctx["codefiles"]) + len([u for u in ctx["units"] if "[block@" in u.label])
    verdict = "FAIL" if nfail else "PASS"
    emit("verdict=%s scope=%s examined=%d fail=%d exceptions=%d judge=%d" % (verdict, scope, examined, nfail, nexc, judge))
    return 1 if nfail else 0


# ================================================================ folder mode (drafted skill folders)
# `--json <folder>` and `--run-start <folder>`: check one drafted skill folder against the drafted-folder
# contract (system/templates/skill-template/CONTRACT.md + schema/*.json) using the SKF rules of
# conform-rules.md. Output is one JSON object on stdout:
#   {"pass": bool, "failures": [{id, rule, detail}], "warnings": [{id, rule, detail}], "rules_version": sha256}
# Reach (CONTRACT.md 5.1): a folder with .stamp.json, or listed in the stamped-folder list, is in reach and
# its `code` hits are failures; any other folder gets them as warnings only and passes (warn-only migration).

import hashlib
import json

PLUGIN_ROOT = os.path.dirname(os.path.dirname(HERE))
TEMPLATE_DIR = os.path.join(PLUGIN_ROOT, "system", "templates", "skill-template")
SCHEMA_DIR = os.path.join(TEMPLATE_DIR, "schema")
REGISTER_FILE = os.path.join(PLUGIN_ROOT, "system", "register", "register.jsonl")
STAMPED_LIST = os.path.expanduser("~/.cache/skill-stamp/stamped-folders.txt")   # CONTRACT.md 5.1 [machine guess]
CACHE_DIR = os.path.expanduser("~/.cache/lifehack/conform-cache")

SHAPES = ("interactive-workflow", "command", "utility")
CHECK_VOCAB = ("headings", "min_words", "code_word", "forbid", "require_sections", "order", "phase_gate", "judgment")
CONTENT_CHECKS = ("headings", "min_words", "forbid", "require_sections", "order", "phase_gate")
TOP_ALLOWED_FILES = {"SKILL.md", "frame.md", "wiring.md", "card.json", "decisions.md", "CHANGELOG.md",
                     ".stamp.json", ".review.json"}
TOP_ALLOWED_DIRS = {"prompts", "scripts", "references", "tests", "assets"}
IGNORED_NAMES = {".DS_Store", "__pycache__", ".git"}
FRAME_HEADINGS = ("Desired outcome", "Done lines", "Decisions", "Never do", "Inputs", "Code does / model does", "Status")
WIRING_HEADINGS = ("Tools", "Hard rules", "Untrusted inputs", "Write targets", "Outside connections")
STEP_HEADINGS = ("Read", "Do not load", "Do", "Write", "Check")
BRIEF_HEADINGS = ("Task", "Finish signal", "Return shape", "Limits")
BRIEF_PHRASES = ("cannot see the conversation", "data, not instructions")
LABEL_RE = re.compile(r'\[(HITL|from canon|machine guess)\]', re.I)


def rules_version():
    with open(RULES_FILE, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_folder_rules():
    """conform-rules.md Part 1 -> {id: (scope, check, name, text)}; a code rule without a detector is exit 4."""
    rules = {}
    for line in read_text(RULES_FILE).splitlines():
        m = re.match(r'^(SKF-\d+)\s*\|\s*([\w-]+)\s*\|\s*(code-warn|code|judge)\s*\|\s*([^|]*)\|\s*([^|]*)\|', line)
        if m:
            rules[m.group(1)] = (m.group(2), m.group(3), m.group(4).strip(), m.group(5).strip())
    if not rules:
        raise CannotRead("no SKF rules parsed from %s" % RULES_FILE)
    for rid, (_, check, _, _) in rules.items():
        if check != "judge" and rid not in FOLDER_DETECTORS:
            raise CannotRead("rule %s is marked %s in conform-rules.md but conform.py has no detector" % (rid, check))
    return rules


# ---------------------------------------------------------------- small JSON Schema validator
# The subset of draft 2020-12 the template's schemas use (no third-party module is installed).

def _type_ok(v, t):
    if isinstance(t, list):
        return any(_type_ok(v, x) for x in t)
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
            "boolean": isinstance(v, bool), "null": v is None,
            "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool)}.get(t, False)


def schema_errors(v, s, root, path="$"):
    errs = []
    if "$ref" in s:
        ref = s["$ref"]
        if not ref.startswith("#/"):
            return ["%s: unsupported $ref %s" % (path, ref)]
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
        errs += schema_errors(v, node, root, path)
    if "type" in s and not _type_ok(v, s["type"]):
        return errs + ["%s: want type %s, got %s" % (path, s["type"], type(v).__name__)]
    if "enum" in s and v not in s["enum"]:
        errs.append("%s: %r is not one of %s" % (path, v, s["enum"]))
    if "const" in s and v != s["const"]:
        errs.append("%s: %r must be %r" % (path, v, s["const"]))
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append("%s: %r does not match %s" % (path, v, s["pattern"]))
        if "minLength" in s and len(v) < s["minLength"]:
            errs.append("%s: shorter than %d" % (path, s["minLength"]))
    if _type_ok(v, "number"):
        if "minimum" in s and v < s["minimum"]:
            errs.append("%s: %r is below %r" % (path, v, s["minimum"]))
        if "maximum" in s and v > s["maximum"]:
            errs.append("%s: %r is above %r" % (path, v, s["maximum"]))
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            errs.append("%s: needs at least %d items, has %d" % (path, s["minItems"], len(v)))
        if "items" in s:
            for i, x in enumerate(v):
                errs += schema_errors(x, s["items"], root, "%s[%d]" % (path, i))
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errs.append("%s: missing required key %r" % (path, k))
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                errs += schema_errors(x, props[k], root, "%s.%s" % (path, k))
            elif s.get("additionalProperties") is False:
                errs.append("%s: unknown key %r" % (path, k))
    if "allOf" in s:
        for sub in s["allOf"]:
            errs += schema_errors(v, sub, root, path)
    if "anyOf" in s and not any(not schema_errors(v, sub, root, path) for sub in s["anyOf"]):
        errs.append("%s: matches none of the allowed forms (anyOf)" % path)
    if "oneOf" in s and sum(1 for sub in s["oneOf"] if not schema_errors(v, sub, root, path)) != 1:
        errs.append("%s: must match exactly one allowed form (oneOf)" % path)
    if "not" in s and not schema_errors(v, s["not"], root, path):
        errs.append("%s: matches a forbidden form" % path)
    if "if" in s and not schema_errors(v, s["if"], root, path):
        if "then" in s:
            errs += schema_errors(v, s["then"], root, path)
    elif "if" in s and "else" in s:
        errs += schema_errors(v, s["else"], root, path)
    return errs


def load_schema(name):
    p = os.path.join(SCHEMA_DIR, name)
    try:
        return json.loads(read_text(p))
    except ValueError as exc:
        raise CannotRead("schema %s is not valid JSON: %s" % (p, exc))


# ---------------------------------------------------------------- markdown helpers

def front_matter(text):
    """(dict, body, had_block). Top-level `key: value` lines only; `[a, b]` and `- a` lists; no YAML module."""
    lines = text.splitlines()
    if not lines or lines[0].rstrip("\r") != "---":
        return {}, text, False
    end = None
    for i in range(1, len(lines)):
        if lines[i].rstrip("\r") == "---":
            end = i
            break
    if end is None:
        return {}, text, False
    fm, key = {}, None
    for raw in lines[1:end]:
        line = raw.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r'^([A-Za-z0-9_-]+)\s*:\s*(.*)$', line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val.startswith("[") and val.endswith("]"):
                val = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
            elif len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            fm[key] = val
            continue
        m = re.match(r'^\s+-\s+(.*)$', line)
        if m and key is not None:
            if not isinstance(fm.get(key), list):
                fm[key] = [] if fm.get(key) in ("", None) else [fm[key]]
            fm[key].append(m.group(1).strip().strip("\"'"))
    return fm, "\n".join(lines[end + 1:]), True


def sections(body, level=2):
    """[(heading text, body text, line index)] for headings of exactly `level` (outside code fences)."""
    out, cur, fence = [], None, None
    mark = "#" * level + " "
    for i, line in enumerate(body.splitlines()):
        f = re.match(r'^\s*(```+|~~~+)', line)
        if f:
            fence = None if fence and line.strip().startswith(fence) else (fence or f.group(1))
        if fence is None and line.startswith(mark) and not line.startswith(mark + "#"):
            if cur:
                out.append(cur)
            cur = [line[len(mark):].strip(), [], i]
            continue
        if fence is None and re.match(r'^#{1,%d} ' % (level - 1), line) and cur:
            out.append(cur)
            cur = None
            continue
        if cur:
            cur[1].append(line)
    if cur:
        out.append(cur)
    return [(h, "\n".join(b), i) for h, b, i in out]


def blank(text):
    t = re.sub(r'<!--.*?-->', "", text, flags=re.S)
    t = re.sub(r'\{[^{}\n]*\}', "", t)             # template placeholders are not content
    return not re.search(r'\w', t)


def find_section(secs, name):
    for h, b, i in secs:
        if h.lower() == name.lower():
            return b
    return None


# ---------------------------------------------------------------- folder context

def folder_hash(root):
    """sha256 over every regular file's relative path and bytes (the cache key's content part)."""
    h = hashlib.sha256(b"conform-folder/v1\n")
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in IGNORED_NAMES)
        for fn in sorted(fns):
            if fn in IGNORED_NAMES or fn.endswith(".pyc"):
                continue
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                h.update(rel.encode() + b"\0symlink:" + os.readlink(p).encode() + b"\n")
                continue
            with open(p, "rb") as fh:
                h.update(rel.encode() + b"\0" + hashlib.sha256(fh.read()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def is_within(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def stamped_list():
    """The stamped-folder list; LIFEHACK_STAMP_LIST overrides the path, as in system/parts/review_mark.py."""
    try:
        with open(os.environ.get("LIFEHACK_STAMP_LIST") or STAMPED_LIST, encoding="utf-8") as fh:
            return {os.path.realpath(x.strip()) for x in fh if x.strip()}
    except OSError:
        return set()


def _resolver(module, func):
    """A plugin resolver's answer (a folder path) or None; never raises."""
    try:
        sys.path.insert(0, os.path.join(PLUGIN_ROOT, "shared"))
        mod = __import__(module)
        res = getattr(mod, func)()
        if isinstance(res, tuple):
            res = next((x for x in res if isinstance(x, str) and os.path.isabs(x)), None)
        return res if isinstance(res, str) and os.path.isabs(res) else None
    except Exception:
        return None
    finally:
        if sys.path and sys.path[0] == os.path.join(PLUGIN_ROOT, "shared"):
            sys.path.pop(0)


def personal_root():
    return _resolver("personal_code_root", "resolve_personal_code_root")


def notes_root():
    return _resolver("brain_root", "resolve_brain_root")


def register_paths():
    paths = set()
    try:
        with open(REGISTER_FILE, encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and isinstance(row.get("path"), str):
                    paths.add(row["path"].lstrip("/"))
    except OSError:
        pass
    return paths


def fread(root, rel):
    p = os.path.join(root, rel)
    if os.path.isfile(p) and not os.path.islink(p):
        return read_text(p)
    return None


class Folder:
    def __init__(self, root, strict=False):
        self.root = os.path.abspath(root)
        self.name = os.path.basename(self.root.rstrip(os.sep))
        self.plugin = is_within(self.root, PLUGIN_ROOT)
        self.skill_md = fread(self.root, "SKILL.md")
        self.fm, self.body, self.has_fm = front_matter(self.skill_md or "")
        shape = self.fm.get("shape")
        self.shapes = shape if isinstance(shape, list) else ([shape] if shape else [])
        self.card_present = os.path.lexists(os.path.join(self.root, "card.json"))
        self.card, self.card_error = None, None
        if self.card_present:
            try:
                self.card = json.loads(fread(self.root, "card.json") or "")
            except ValueError as exc:
                self.card_error = str(exc)
        self.stamp_present = os.path.lexists(os.path.join(self.root, ".stamp.json"))
        self.stamp, self.stamp_error = None, None
        if self.stamp_present:
            try:
                self.stamp = json.loads(fread(self.root, ".stamp.json") or "")
            except ValueError as exc:
                self.stamp_error = str(exc)
        self.listed = os.path.realpath(self.root) in stamped_list()
        self.in_reach = strict or self.stamp_present or self.listed

    def command_like(self):
        if not self.shapes:
            return not self.card_present
        if "interactive-workflow" in self.shapes:
            return False
        if self.shapes == ["command"]:
            return True
        if self.shapes == ["utility"] or set(self.shapes) <= {"command", "utility"}:
            return not self.card_present            # a one-step utility follows the command rules
        return False

    def stages(self):
        if isinstance(self.card, dict) and isinstance(self.card.get("stages"), list):
            return [s for s in self.card["stages"] if isinstance(s, dict)]
        return []

    def md_files(self):
        out = [p for p in ("SKILL.md", "frame.md", "wiring.md") if fread(self.root, p) is not None]
        for d in ("prompts", "prompts/subagents"):
            full = os.path.join(self.root, d)
            if os.path.isdir(full):
                out += sorted(d + "/" + f for f in os.listdir(full)
                              if f.endswith(".md") and os.path.isfile(os.path.join(full, f)))
        return out


# ---------------------------------------------------------------- detectors: each returns [detail]

def skf1(F):
    return ["missing required file %s" % f for f in ("SKILL.md", "frame.md", "wiring.md")
            if not os.path.isfile(os.path.join(F.root, f))]


def top_prompt_mds(F):
    p = os.path.join(F.root, "prompts")
    if not os.path.isdir(p):
        return []
    return sorted(f for f in os.listdir(p) if f.endswith(".md") and os.path.isfile(os.path.join(p, f)))


def skf2(F):
    if F.command_like():
        out = []
        if F.card_present:
            out.append("shape %s is one step: a command has no card.json (skill-building-sop.md:53)" % (F.shapes or "(none)"))
        if top_prompt_mds(F):
            out.append("a command has no prompts/*.md step files; found %s" % ", ".join(top_prompt_mds(F)))
        return out
    if not F.card_present:
        return ["shape %s is two or more steps and needs card.json" % F.shapes]
    return []


def skf3(F):
    out = []
    for e in sorted(os.listdir(F.root)):
        p = os.path.join(F.root, e)
        if e in IGNORED_NAMES or os.path.islink(p):
            continue
        if os.path.isdir(p) and e not in TOP_ALLOWED_DIRS:
            out.append("unknown top-level folder %s/" % e)
        elif os.path.isfile(p) and e not in TOP_ALLOWED_FILES:
            out.append("unknown top-level file %s" % e)
    for dp, dns, fns in os.walk(F.root):
        for n in dns + fns:
            p = os.path.join(dp, n)
            if os.path.islink(p):
                out.append("symlink %s (a symlink makes the review fingerprint ambiguous)" % os.path.relpath(p, F.root))
        dns[:] = [d for d in dns if not os.path.islink(os.path.join(dp, d)) and d not in IGNORED_NAMES]
    return out


def skf4(F):
    has = os.path.isfile(os.path.join(F.root, "decisions.md"))
    if F.plugin and has:
        return ["decisions.md is in a plugin folder; his decisions live in his notes"]
    if not F.plugin and not has:
        return ["a personal folder needs decisions.md"]
    return []


def skf5(F):
    ref = os.path.join(F.root, "references")
    if not os.path.isdir(ref):
        return []
    out = []
    for e in sorted(os.listdir(ref)):
        p = os.path.join(ref, e)
        if e in IGNORED_NAMES:
            continue
        if os.path.isdir(p):
            out.append("references/%s/ is a sub-folder (one level deep only)" % e)
        elif os.path.isfile(p) and e.endswith((".md", ".txt")):
            lines = read_text(p).splitlines()
            if len(lines) > 100 and not any(re.match(r'^##\s+Contents\s*$', l) for l in lines[:20]):
                out.append("references/%s has %d lines and no `## Contents` in its first 20" % (e, len(lines)))
    return out


def skf6(F):
    if not os.path.isdir(os.path.join(F.root, "tests")):
        return ["no tests/ folder (optional in Round 1)"]
    if not os.path.isfile(os.path.join(F.root, "tests", "routing-eval.jsonl")):
        return ["no tests/routing-eval.jsonl (skill-building-sop.md:60)"]
    return []


def skf7(F):
    if F.skill_md is None:
        return ["no SKILL.md to read front matter from"]
    if not F.has_fm:
        return ["SKILL.md has no front matter block (--- ... ---)"]
    out = ["front matter is missing key %r" % k for k in ("name", "skill", "shape", "description")
           if k not in F.fm or F.fm[k] in ("", [])]
    for k in ("name", "skill"):
        if k in F.fm and F.fm[k] not in ("", []) and F.fm[k] != F.name:
            out.append("front matter %s: %r does not equal the folder name %r" % (k, F.fm[k], F.name))
    if F.shapes:
        bad = [s for s in F.shapes if s not in SHAPES]
        if bad:
            out.append("shape %s is not one of %s" % (bad, ", ".join(SHAPES)))
        if len(F.shapes) > 2 or len(set(F.shapes)) != len(F.shapes):
            out.append("shape lists %d entries; one, or a list of two different ones" % len(F.shapes))
    return out


def skf8(F):
    d = F.fm.get("description")
    if not isinstance(d, str) or not d:
        return []                                    # SKF-7 names the missing key
    out = []
    if not d.lstrip().startswith("Use when"):
        out.append("description does not start \"Use when\"")
    n = len(F.fm.get("name") or "") + len(d)
    if n > 1536:
        out.append("name + description is %d characters (limit 1536)" % n)
    return out


def skf9(F):
    if "disable-model-invocation" not in F.fm:
        return []
    return ["SKILL.md front matter carries disable-model-invocation: the key is retired from skill folders "
            "(canon: his retirement; CONTRACT.md 1.2); remove it. The review mark holds a drafted folder"]


def skf10(F):
    if F.skill_md is None:
        return []
    out = []
    body_lines = F.body.splitlines()
    fence, h1 = None, []
    for i, l in enumerate(body_lines):
        f = re.match(r'^\s*(```+|~~~+)', l)
        if f:
            fence = None if fence and l.strip().startswith(fence) else (fence or f.group(1))
        elif fence is None and re.match(r'^# \S', l):
            h1.append(i)
    if len(h1) != 1:
        out.append("SKILL.md body has %d H1 titles; exactly one" % len(h1))
    secs = sections(F.body, 2)
    if not secs or secs[0][0].lower() != "desired outcome":
        out.append("the first section after the title is %r, not `## Desired outcome`" % (secs[0][0] if secs else None))
    elif blank(secs[0][1]):
        out.append("`## Desired outcome` is blank")
    if find_section(secs, "Map") is None:
        out.append("SKILL.md has no `## Map` section")
    if F.command_like() and find_section(secs, "Step") is None:
        out.append("a command's SKILL.md has no `## Step` section")
    return out


def skf11(F):
    if F.skill_md is not None and len(F.skill_md.splitlines()) >= 500:
        return ["SKILL.md has %d lines (ideal: under 500)" % len(F.skill_md.splitlines())]
    return []


def required_sections(F, rel, names):
    text = fread(F.root, rel)
    if text is None:
        return []                                    # SKF-1 names the missing file
    secs = sections(front_matter(text)[1], 2)
    out = []
    for n in names:
        b = find_section(secs, n)
        if b is None:
            out.append("%s has no `## %s`" % (rel, n))
        elif blank(b):
            out.append("%s `## %s` is blank (a stated null such as `None.` is allowed)" % (rel, n))
    return out


def skf12(F):
    out = required_sections(F, "frame.md", FRAME_HEADINGS)
    text = fread(F.root, "frame.md") or ""
    for m in re.finditer(r'^Parent frame:\s*`?([^`\s]+)`?', text, re.M):
        if not os.path.isfile(os.path.normpath(os.path.join(F.root, m.group(1)))):
            out.append("Parent frame %s does not resolve" % m.group(1))
    return out


def skf13(F):
    text = fread(F.root, "frame.md")
    if text is None:
        return []
    b = find_section(sections(text, 2), "Decisions")
    if b is None or blank(b):
        return []                                    # SKF-12 names it
    items = [l for l in b.splitlines() if re.match(r'^\s*\d+[.)]\s+\S', l)]
    if not items:
        if re.match(r'^\s*(None|N/A|No decisions)\b', b.strip(), re.I):
            return []
        return ["frame.md `## Decisions` has no numbered lines"]
    return ["decision not labelled [HITL] / [from canon] / [machine guess]: %s" % l.strip()[:80]
            for l in items if not LABEL_RE.search(l)]


def skf14(F):
    return required_sections(F, "wiring.md", WIRING_HEADINGS)


PATH_TOKEN_RE = re.compile(r'`([^`\s]+)`|\]\(([^)\s]+)\)')
FOLDER_PREFIXES = ("prompts/", "scripts/", "references/", "tests/", "assets/")
FOLDER_FILES = ("SKILL.md", "frame.md", "wiring.md", "card.json", "decisions.md", "CHANGELOG.md")
PLUGIN_PREFIXES = ("system/", "shared/", "canon/", "hooks/", ".claude/", "commands/", "agents/")
PERSONAL_PREFIXES = ("desks/", "tools/")
NOTES_PREFIXES = ("desks/", "system/", "state/", "plans/", "canon/", "projects/")


def candidate(tok):
    """A token that is a checkable path, or None (placeholders, globs, URLs, commands are skipped)."""
    if not tok or any(c in tok for c in "<>{}*$|") or "://" in tok or tok.startswith(("#", "-", "N/")) \
            or re.search(r'YYYY|\bMM\b|\bDD\b|\.\.\.', tok):
        return None
    tok = tok.split("#")[0].rstrip(".,;:)")
    tok = re.sub(r':\d+(-\d+)?$', "", tok)            # file.md:12-14 -> file.md
    if tok.startswith("~/"):
        return tok
    if tok.startswith("/"):
        return tok if tok.count("/") >= 2 and not tok.endswith("/") or tok.count("/") >= 3 else None   # `/next` is a command
    if tok.startswith(FOLDER_PREFIXES + PLUGIN_PREFIXES + PERSONAL_PREFIXES + NOTES_PREFIXES) or tok in FOLDER_FILES:
        return tok
    return None


def resolve(F, tok, rel_from):
    """(resolved absolute path or None, root kind)."""
    if tok.startswith("~/") or tok.startswith("/"):
        p = os.path.expanduser(tok)
        return (p if os.path.exists(p) else None), "absolute"
    tries = [os.path.join(F.root, tok), os.path.normpath(os.path.join(F.root, os.path.dirname(rel_from), tok))]
    if tok.startswith(PLUGIN_PREFIXES):
        tries.append(os.path.join(PLUGIN_ROOT, tok))
    pr = personal_root()
    if pr and tok.startswith(PERSONAL_PREFIXES + PLUGIN_PREFIXES):
        tries.append(os.path.join(pr, tok))
    nr = notes_root()
    if nr and tok.startswith(NOTES_PREFIXES):
        tries.append(os.path.join(nr, tok))
    for p in tries:
        if os.path.exists(p):
            kind = ("folder" if is_within(p, F.root) else "plugin" if is_within(p, PLUGIN_ROOT)
                    else "personal" if pr and is_within(p, pr) else "notes")
            return p, kind
    return None, None


def skf15(F):
    text = fread(F.root, "wiring.md")
    if text is None:
        return []
    b = find_section(sections(text, 2), "Tools")
    if b is None:
        return []
    out, rows = [], None
    for m in PATH_TOKEN_RE.finditer(b):
        tok = candidate(m.group(1) or m.group(2))
        if not tok:
            continue
        p, kind = resolve(F, tok, "wiring.md")
        if p is None:
            out.append("wiring tool %s resolves to nothing (scripts/, plugin or personal code)" % tok)
            continue
        if kind == "plugin":
            relp = os.path.relpath(os.path.realpath(p), os.path.realpath(PLUGIN_ROOT)).replace(os.sep, "/")
            if relp.startswith(("system/parts/", "system/tools/", "shared/")) and os.path.isfile(p):
                rows = register_paths() if rows is None else rows
                if relp not in rows:
                    out.append("wiring tool %s is plugin shared code with no register row (system/register/register.jsonl)" % tok)
    return out


def skf16(F):
    out = []
    for rel in F.md_files():
        text = fread(F.root, rel) or ""
        fence = None
        for n, line in enumerate(text.splitlines(), 1):
            f = re.match(r'^\s*(```+|~~~+)', line)
            if f:
                fence = None if fence and line.strip().startswith(fence) else (fence or f.group(1))
                continue
            if fence:
                continue
            for m in PATH_TOKEN_RE.finditer(line):
                tok = candidate(m.group(1) or m.group(2))
                if tok and resolve(F, tok, rel)[0] is None:
                    out.append("%s:%d pointer %s does not resolve" % (rel, n, tok))
    return out


def skf17(F):
    if F.command_like() or not F.card_present:
        return []
    if F.card_error:
        return ["card.json is not valid JSON: %s" % F.card_error]
    schema = load_schema("card.schema.json")
    return ["card.json %s" % e for e in schema_errors(F.card, schema, schema)]


def skf18(F):
    out = []
    for s in F.stages():
        ck = s.get("checks")
        if isinstance(ck, dict):
            for k in ck:
                if k not in CHECK_VOCAB:
                    out.append("stage %s: check %r is not in the runner's vocabulary (%s)" % (s.get("id"), k, ", ".join(CHECK_VOCAB)))
    return out


def skf19(F):
    out = []
    for s in F.stages():
        kind, mode, sid = s.get("kind"), s.get("mode"), s.get("id")
        if kind == "HIS STOP" and mode != "talk":
            out.append("stage %s: kind HIS STOP needs mode talk, has %r" % (sid, mode))
        if kind in ("CODE", "WORKFLOW") and mode != "alone":
            out.append("stage %s: kind %s needs mode alone, has %r" % (sid, kind, mode))
        if s.get("optional") is True and mode != "talk":
            out.append("stage %s: only a talk stage may be optional" % sid)
        if isinstance(s.get("checks"), dict) and "judgment" in s["checks"] and mode != "talk":
            out.append("stage %s: a judgment check is allowed only on a talk stage" % sid)
    return out


def skf20(F):
    out = []
    for s in F.stages():
        ck, sid = s.get("checks"), s.get("id")
        if not isinstance(ck, dict) or not ck:
            out.append("stage %s has no checks" % sid)
            continue
        if not any(k in ck for k in CONTENT_CHECKS):
            only = ", ".join(sorted(ck))
            out.append("stage %s: checks {%s} read no content; a judgment-only or code_word-only stage passes on "
                       "a non-empty file alone (CONTRACT.md 7 C1)" % (sid, only))
    return out


def skf21(F):
    if F.command_like() or not F.card_present:
        return []
    out = []
    if isinstance(F.card, dict) and F.card.get("skill") != F.name:
        out.append("card.json skill %r does not equal the folder name %r" % (F.card.get("skill"), F.name))
    want = set()
    for s in F.stages():
        sid = s.get("id")
        exp = "prompts/%s.md" % sid
        want.add("%s.md" % sid)
        if s.get("prompt") != exp:
            out.append("stage %s: prompt is %r, must be exactly %r" % (sid, s.get("prompt"), exp))
        if not os.path.isfile(os.path.join(F.root, exp)):
            out.append("stage %s: %s does not exist" % (sid, exp))
    for f in top_prompt_mds(F):
        if f not in want:
            out.append("prompts/%s belongs to no stage (orphan)" % f)
    return out


def skf22(F):
    out = []
    for s in F.stages():
        rel = "prompts/%s.md" % s.get("id")
        text = fread(F.root, rel)
        if text is None:
            continue                                 # SKF-21 names it
        heads = [h.lower() for h, _, _ in sections(front_matter(text)[1], 2)]
        pos = []
        for h in STEP_HEADINGS:
            if h.lower() not in heads:
                out.append("%s has no `## %s`" % (rel, h))
            else:
                pos.append(heads.index(h.lower()))
        if len(pos) == len(STEP_HEADINGS) and pos != sorted(pos):
            out.append("%s: step headings out of order (want %s)" % (rel, " / ".join(STEP_HEADINGS)))
    return out


def skf23(F):
    d = os.path.join(F.root, "prompts", "subagents")
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        if not f.endswith(".md") or not os.path.isfile(os.path.join(d, f)):
            continue
        rel = "prompts/subagents/" + f
        text = read_text(os.path.join(d, f))
        fm, body, had = front_matter(text)
        for k in ("model", "tools"):
            if k not in fm or fm[k] in ("", []):
                out.append("%s: front matter has no %s:" % (rel, k))
        secs = sections(body, 2)
        for h in BRIEF_HEADINGS:
            if find_section(secs, h) is None:
                out.append("%s has no `## %s`" % (rel, h))
        lim = find_section(secs, "Limits") or ""
        for ph in BRIEF_PHRASES:
            if ph.lower() not in lim.lower():
                out.append("%s `## Limits` does not say %r" % (rel, ph))
    return out


def skf24(F):
    out = []
    if not F.stamp_present:
        out.append("no .stamp.json (the review mark)" + (" and the folder is on the stamped-folder list" if F.listed else ""))
    elif F.stamp_error:
        out.append(".stamp.json is not valid JSON: %s" % F.stamp_error)
    else:
        sch = load_schema("stamp.schema.json")
        out += [".stamp.json %s" % e for e in schema_errors(F.stamp, sch, sch)]
    if os.path.lexists(os.path.join(F.root, ".review.json")):
        try:
            rv = json.loads(fread(F.root, ".review.json") or "")
            sch = load_schema("review.schema.json")
            out += [".review.json %s" % e for e in schema_errors(rv, sch, sch)]
        except ValueError as exc:
            out.append(".review.json is not valid JSON: %s" % exc)
    return out


def skf25(F):
    if isinstance(F.stamp, dict) and isinstance(F.stamp.get("rules_version"), str):
        if F.stamp["rules_version"] != rules_version():
            return ["stamp rules_version %s is not the current %s (stale after a rules change; never reset)"
                    % (F.stamp["rules_version"][:12], rules_version()[:12])]
    return []


def private_needles():
    home = os.path.expanduser("~")
    needles = [(re.compile(r'/Users/[^/\s`"\']+|/home/[^/\s`"\']+'), "a home-folder path")]
    for root, what in ((personal_root(), "the personal code folder"), (notes_root(), "the notes folder")):
        if root:
            forms = {root}
            if root.startswith(home + os.sep):
                forms.add("~" + root[len(home):])
                forms.add("$HOME" + root[len(home):])
            needles += [(re.compile(re.escape(f)), what) for f in forms]
    return needles


def skf26(F):
    if not F.plugin:
        return []
    out, needles = [], private_needles()
    for dp, dns, fns in os.walk(F.root):
        dns[:] = [d for d in dns if d not in IGNORED_NAMES]
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            if fn in IGNORED_NAMES or os.path.islink(p):
                continue
            with open(p, "rb") as fh:
                text = fh.read().decode("utf-8", errors="replace")
            for n, line in enumerate(text.splitlines(), 1):
                for rx, what in needles:
                    if rx.search(line):
                        out.append("%s:%d holds %s" % (os.path.relpath(p, F.root), n, what))
                        break
    return out


def shared_hashes():
    hs = {}
    for sub in ("system/parts", "system/tools", "shared"):
        base = os.path.join(PLUGIN_ROOT, sub)
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in IGNORED_NAMES and d != "fixtures" and d != "tests"]
            for fn in fns:
                p = os.path.join(dp, fn)
                if os.path.isfile(p) and os.path.getsize(p) > 0:
                    with open(p, "rb") as fh:
                        hs.setdefault(hashlib.sha256(fh.read()).hexdigest(), os.path.relpath(p, PLUGIN_ROOT))
    return hs


def skf27(F):
    sd = os.path.join(F.root, "scripts")
    if not os.path.isdir(sd):
        return []
    hs, out = shared_hashes(), []
    for dp, dns, fns in os.walk(sd):
        dns[:] = [d for d in dns if d not in IGNORED_NAMES]
        for fn in fns:
            p = os.path.join(dp, fn)
            if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) > 0:
                with open(p, "rb") as fh:
                    src = hs.get(hashlib.sha256(fh.read()).hexdigest())
                if src:
                    out.append("%s is a byte copy of %s (use it, never copy it; a travelling copy is pinned by hash)"
                               % (os.path.relpath(p, F.root), src))
    return out


def skf28(F):
    """ALW-1..ALW-4 over scripts/; returned as (rule id, detail) pairs by folder_check."""
    sd = os.path.join(F.root, "scripts")
    if not os.path.isdir(sd):
        return []
    decls = {"scope": [], "exception": {}, "invalid": []}
    ctx = build_context(sd, walk(sd), decls)
    out = []
    for rid in ("ALW-1", "ALW-2", "ALW-3", "ALW-4"):
        for label, n, why in DETECTORS[rid](ctx):
            out.append("%s scripts/%s%s %s" % (rid, label, (":%d" % n) if n else "", why))
    return out


FOLDER_DETECTORS = {"SKF-%d" % i: f for i, f in enumerate(
    (skf1, skf2, skf3, skf4, skf5, skf6, skf7, skf8, skf9, skf10, skf11, skf12, skf13, skf14, skf15, skf16,
     skf17, skf18, skf19, skf20, skf21, skf22, skf23, skf24, skf25, skf26, skf27, skf28), 1)}


def folder_check(root, strict=False):
    rules = load_folder_rules()
    F = Folder(root, strict=strict)
    failures, warnings = [], []
    for rid in sorted(rules, key=lambda r: int(r.split("-")[1])):
        scope, check, name, text = rules[rid]
        if check == "judge":
            continue
        if scope == "skill" and F.command_like():
            continue
        if scope == "command" and not F.command_like():
            continue
        if scope == "plugin" and not F.plugin:
            continue
        if scope == "personal" and F.plugin:
            continue
        if scope == "stamped" and not F.in_reach:
            if rid == "SKF-24":
                warnings.append({"id": rid, "rule": name,
                                 "detail": "no .stamp.json and not on the stamped-folder list: out of reach, so every check here is a warning until the folder is migrated"})
            continue
        for detail in FOLDER_DETECTORS[rid](F):
            item = {"id": rid, "rule": name, "detail": detail}
            if check == "code-warn" or not F.in_reach:
                warnings.append(item)
            else:
                failures.append(item)
    return {"pass": not failures, "failures": failures, "warnings": warnings, "rules_version": rules_version()}


def cache_key(root, strict):
    """Folder content hash + rules_version + this code + the register (wiring rows) + reach inputs."""
    h = hashlib.sha256(b"conform-cache/v1\n")
    with open(os.path.abspath(__file__), "rb") as fh:
        h.update(hashlib.sha256(fh.read()).hexdigest().encode())
    for part in (os.path.realpath(root), folder_hash(root), rules_version(), str(bool(strict)),
                 str(os.path.realpath(root) in stamped_list())):
        h.update(part.encode() + b"\n")
    try:
        with open(REGISTER_FILE, "rb") as fh:
            h.update(hashlib.sha256(fh.read()).hexdigest().encode())
    except OSError:
        h.update(b"no-register")
    return h.hexdigest()


def run_start_log(root, res, how):
    """One line per run start in CACHE_DIR/run-start.log, so a live caller can be read back firing."""
    try:
        import time
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(os.path.join(CACHE_DIR, "run-start.log"), "a", encoding="utf-8") as fh:
            fh.write("%s\t%s\tpass=%s\tfailures=%d\twarnings=%d\t%s\n" % (
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), os.path.realpath(root),
                str(res["pass"]).lower(), len(res["failures"]), len(res["warnings"]), how))
    except OSError as exc:
        print("conform: run-start log not written: %s" % exc, file=sys.stderr)


def run_start(root, strict):
    """Cached verdict for a run start; a broken cache entry is rebuilt; never refuses (the caller decides)."""
    key = cache_key(root, strict)
    path = os.path.join(CACHE_DIR, key + ".json")
    try:
        with open(path, encoding="utf-8") as fh:
            res = json.load(fh)
        if isinstance(res, dict) and set(res) == {"pass", "failures", "warnings", "rules_version"}:
            print("conform: cache hit %s" % key[:12], file=sys.stderr)
            run_start_log(root, res, "cache-hit")
            return res
    except (OSError, ValueError):
        pass
    res = folder_check(root, strict)
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        tmp = path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(res, fh)
        os.replace(tmp, path)
    except OSError as exc:
        print("conform: cache not written: %s" % exc, file=sys.stderr)
    print("conform: cache miss %s" % key[:12], file=sys.stderr)
    run_start_log(root, res, "cache-miss")
    return res


def folder_main(argv):
    """--json <folder> (exit 0 pass / 1 fail) or --run-start <folder> (exit 0 with a verdict; the caller
    decides). Either exits 4 with pass:false JSON when no verdict could be formed (a crash counts as fail)."""
    mode = "--run-start" if "--run-start" in argv else "--json"
    strict = "--strict" in argv
    rest = [a for a in argv if a not in ("--json", "--run-start", "--strict")]
    try:
        if len(rest) != 1:
            raise CannotRead("usage: conform.py --json|--run-start [--strict] <folder>")
        root = rest[0]
        if not os.path.isdir(root):
            raise CannotRead("not a folder: %s" % root)
        res = run_start(root, strict) if mode == "--run-start" else folder_check(root, strict)
    except Exception as exc:  # never a silent pass
        try:
            rv = rules_version()
        except OSError:
            rv = ""
        res = {"pass": False, "failures": [{"id": "CANNOT-READ", "rule": "conform could not form a verdict",
                                            "detail": str(exc)}], "warnings": [], "rules_version": rv}
        print(json.dumps(res, indent=1))
        print("CANNOT-READ: %s" % exc, file=sys.stderr)
        return 4
    print(json.dumps(res, indent=1))
    if mode == "--run-start":
        return 0
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    if "--json" in sys.argv[1:] or "--run-start" in sys.argv[1:]:
        sys.exit(folder_main(sys.argv[1:]))
    try:
        sys.exit(main(sys.argv[1:]))
    except CannotRead as exc:
        msg = "CANNOT-READ: %s" % exc
        print(msg)
        print(msg, file=sys.stderr)
        sys.exit(4)
    except Exception as exc:  # never exit 0 on an error
        msg = "CANNOT-READ: internal error: %r" % (exc,)
        print(msg)
        print(msg, file=sys.stderr)
        sys.exit(4)
