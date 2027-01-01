"""Two guards the Antigravity adapter adds on top of the plugin's own: no file deletion, no git push.

Why: an Antigravity session may run without permission prompts, and several Claude protections are "ask"
prompts or live in Claude's own settings. These two refuse outright.
They read command TEXT, so they are speed bumps, not walls: a delete inside a script file that is run by name,
or a program path built from a variable, is not seen.
Outbound web calls are not handled here: the plugin's own egress guard (system/egress-allowlist.md) runs through
the adapter like every other plugin guard.
"""
import os
import re
import shlex

DELETE_WHY = ("BLOCKED (no-delete): %s removes files, and deleted files may not come back. "
              "Move them into an _archive folder instead and tell the person where they went.")
PUSH_WHY = ("BLOCKED (no-git-push): %s sends work off this computer. "
            "Do not push from this session; hand the person the exact command to run themselves.")

_DELETERS = {"rm", "rmdir", "unlink", "shred", "srm", "trash", "trash-put"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
_PREFIXES = {"command", "exec", "nohup", "time", "builtin", "nice", "env", "sudo", "timeout",
             "do", "then", "else", "elif", "if", "while", "until", "!", "{", "$"}
_HEREDOC = re.compile(r"<<-?[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\?([A-Za-z_]\w*))")
_SUBST = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
_CODE_DELETE = re.compile(
    r"\bos\.(remove|unlink|rmdir|removedirs)\s*\(|\bshutil\.rmtree\s*\(|\.unlink\s*\(|\bsend2trash\b"
    r"|\b(rmSync|unlinkSync|rmdirSync)\s*\(|\bfs\.(rm|unlink|rmdir)\s*\(|\bunlink\s*\("
    r"|\b(subprocess\.\w+|os\.system|os\.popen|execSync|spawnSync)\s*\([^)]*\b(rm|rmdir|unlink|shred)\b")
_CODE_PUSH = re.compile(
    r"\b(subprocess\.\w+|os\.system|os\.popen|execSync|spawnSync)\s*\([^)]*\bgit\b[^)]*\b(push|send-pack)\b")
_RAW_DELETE = re.compile(r"(^|[;&|(\s])(rm|rmdir|unlink|shred|srm|trash)\b|\bgit\s+(-\S+\s+)*(rm|clean)\b"
                         r"|\bfind\b[^\n;&|]*\s-delete\b|\bshutil\.rmtree\b")
_RAW_PUSH = re.compile(r"\bgit\s+(-\S+\s+)*(push|send-pack)\b")


class _Refused(Exception):
    pass


def _split_heredocs(text):
    """(text without heredoc bodies, [(program, body)]): a body is data unless a shell or interpreter reads it."""
    lines, kept, bodies, i = text.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        m = _HEREDOC.search(line)
        if not m:
            continue
        tag = next(g for g in m.groups() if g)
        end = i
        while end < len(lines) and lines[end].strip() != tag:
            end += 1
        if end >= len(lines):
            continue
        first = line.split()
        bodies.append((os.path.basename(first[0]) if first else "", "\n".join(lines[i:end])))
        i = end + 1
    return "\n".join(kept), bodies


def _tokens(text):
    """shlex tokens, with unquoted newlines and backticks turned into command separators."""
    out, quote, i = [], None, 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and quote != "'" and i + 1 < len(text):
            if text[i + 1] != "\n":
                out.append(text[i:i + 2])
            i += 2
            continue
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch in "\n`":
            ch = " ; "
        out.append(ch)
        i += 1
    lex = shlex.shlex("".join(out), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


def _segments(tokens):
    seg = []
    for t in tokens:
        if t and set(t) <= set(";&|()"):
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def _program_index(seg):
    i = 0
    while i < len(seg):
        t = seg[i]
        base = os.path.basename(t)
        if base in _PREFIXES:
            i += 1
            while i < len(seg) and (seg[i].startswith("-") or (base == "timeout" and seg[i][:1].isdigit())):
                i += 2 if seg[i] in ("-u", "-g", "-C") else 1
        elif "=" in t and not t.startswith("-"):
            i += 1
        else:
            break
    return i


def _check_code(code):
    if _CODE_DELETE.search(code):
        raise _Refused(DELETE_WHY % "this inline code")
    if _CODE_PUSH.search(code):
        raise _Refused(PUSH_WHY % "this inline git push")


def _check_text(text, depth=0):
    if depth > 4:
        raise _Refused("BLOCKED (no-delete): commands nested too deeply to check. Run them one at a time.")
    text, bodies = _split_heredocs(text)
    for program, body in bodies:
        if program in _SHELLS or program == "eval":
            _check_text(body, depth + 1)
        elif program.startswith(("python", "node", "perl", "ruby")):
            _check_code(body)
    try:
        tokens = _tokens(text)
    except ValueError:  # unbalanced quotes: fall back to plain patterns, refusing when in doubt
        if _RAW_DELETE.search(text):
            raise _Refused(DELETE_WHY % "this command (it could not be parsed)")
        if _RAW_PUSH.search(text):
            raise _Refused(PUSH_WHY % "this command (it could not be parsed)")
        return
    for seg in _segments(tokens):
        _check_segment(seg, depth)


def _check_segment(seg, depth):
    for t in seg:
        for a, b in _SUBST.findall(t):
            _check_text(a or b, depth + 1)
    i = _program_index(seg)
    if i >= len(seg):
        return
    prog, rest = os.path.basename(seg[i]), seg[i + 1:]
    if prog in _DELETERS or (prog == "gio" and rest[:1] == ["trash"]):
        raise _Refused(DELETE_WHY % ("`%s`" % prog))
    if prog == "git":
        j = 0
        while j < len(rest) and rest[j].startswith("-"):
            j += 2 if rest[j] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
        sub = rest[j] if j < len(rest) else ""
        if sub in ("rm", "clean"):
            raise _Refused(DELETE_WHY % ("`git %s`" % sub))
        if sub in ("push", "send-pack"):
            raise _Refused(PUSH_WHY % ("`git %s`" % sub))
    elif prog == "find":
        if "-delete" in rest:
            raise _Refused(DELETE_WHY % "`find -delete`")
        for k, t in enumerate(rest):
            if t in ("-exec", "-execdir", "-ok", "-okdir") and k + 1 < len(rest):
                _check_segment(rest[k + 1:], depth + 1)
    elif prog == "xargs":
        k = 0
        while k < len(rest) and rest[k].startswith("-"):
            k += 2 if rest[k] in ("-n", "-L", "-I", "-J", "-P", "-s", "-d", "-E", "-a") else 1
        if k < len(rest):
            _check_segment(rest[k:], depth + 1)
    elif prog in _SHELLS:
        for k, t in enumerate(rest[:-1]):
            if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", t):
                _check_text(rest[k + 1], depth + 1)
                break
    elif prog == "eval":
        _check_text(" ".join(rest), depth + 1)
    elif prog.startswith(("python", "node", "perl", "ruby")):
        for k, t in enumerate(rest[:-1]):
            if t in ("-c", "-e"):
                _check_code(rest[k + 1])


def refusal(command):
    """The refusal message for a shell command, or None when neither guard objects."""
    try:
        _check_text(command)
    except _Refused as exc:
        return str(exc)
    return None
