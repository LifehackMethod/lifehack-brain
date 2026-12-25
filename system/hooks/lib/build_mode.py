#!/usr/bin/env python3
"""Decision engine for guard_build_mode.sh (v2 plan 3.2 + 3.4). Reads the hook payload on stdin.

Exit 0 = allow.  Exit 2 = a DELIBERATE deny (message on stderr).  Any other outcome (crash, parse failure,
missing register or pointer) is turned into exit 0 + a stderr line by the main(): FAIL OPEN.
Two clauses:
  A  speed bump: first attempt per kind (skill/job/hook/desk) per session is denied once; the retry passes.
  B  copy block: a copy of a shared tool into a desk is refused. Distinctive shared name or a cp/mv/rsync
     from <code>/shared/ -> HARD (every time). Generic shared name -> deny once like A.
"""
import fnmatch, json, os, re, shlex, sys

GENERIC_FIXED = {"__init__.py", "utils.py", "util.py", "helpers.py", "config.py", "common.py", "constants.py",
                 "main.py", "base.py", "types.py", "setup.py", "common.sh", "lib.sh", "utils.sh"}
HOME = os.path.expanduser("~")
ASK_OUT = []
PAYLOAD = {}
DATA_SIGNS = []   # lib/fc_sign.py (plan fix 23(d)): the data sign replaces this ask on the first attempt
CHECK_OF = {}   # deny message -> where-to-save check name (Round D A.6 repeat-stop counting)
SKILL_DIR_RX = re.compile(r"(^|/)\.claude/skills(/|$)")


def in_real_skill(target):
    """True only for a real skill file: the target is a SKILL.md, or some folder above it (below the .claude/skills folder) holds a SKILL.md.
    Personal code that merely lives under ~/.claude/skills (e.g. ClaudeOps/tools/...) has no SKILL.md above it, so it is not a skill (2026-12-25)."""
    t = os.path.abspath(target.replace("\\", "/"))
    if os.path.basename(t) == "SKILL.md":
        return True
    d = os.path.dirname(t)
    while d and d != os.path.dirname(d) and not d.replace("\\", "/").endswith("/.claude/skills"):
        if os.path.isfile(os.path.join(d, "SKILL.md")):
            return True
        d = os.path.dirname(d)
    return False
STATE = os.path.join(HOME, ".claude", "run", "build-mode")


def _open(path, mode="r"):
    return open(path, mode, encoding="utf-8", errors="replace")  # the one place a file is opened


def warn(msg):
    sys.stderr.write("guard_build_mode: " + msg + "\n")


def code_root():
    try:
        p = _open(os.path.join(HOME, ".config", "lifehack", "code-root")).read().strip()
        if p and os.path.isdir(p):
            return os.path.realpath(p)
    except OSError:
        pass
    p = os.environ.get("CLAUDE_PLUGIN_ROOT", "")
    return os.path.realpath(p) if p and os.path.isdir(p) else None


def notes_root(code):
    cache = os.path.join(STATE, "notes-root")
    try:
        c, n = _open(cache).read().rstrip("\n").split("\t", 1)
        if c == code and os.path.isdir(n):
            return os.path.realpath(n)
    except (OSError, ValueError):
        pass
    try:
        import subprocess
        out = subprocess.run([sys.executable, os.path.join(code, "shared", "brain_root.py"), "--quiet"],
                             capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return None
    if out and os.path.isdir(out):
        try:
            os.makedirs(STATE, exist_ok=True)
            _open(cache, "w").write(code + "\t" + out + "\n")
        except OSError:
            pass
        return os.path.realpath(out)
    return None


def is_generic(base):
    stem = base.rsplit(".", 1)[0]
    # computed rule: a single-word stem (no _ or -) is a plain noun a desk could name its own file
    # (paths, registry, verdicts in today's register); compound names are tool identities.
    return base in GENERIC_FIXED or not re.search(r"[_-]", stem)


def shared_names(code):
    """{basename: '/shared/...' path} from register.jsonl, cached keyed on the register's mtime+size."""
    reg = os.path.join(code, "system", "register", "register.jsonl")
    st = os.stat(reg)
    key = "%s:%s:%s" % (code, int(st.st_mtime), st.st_size)
    cache = os.path.join(STATE, "shared-names.json")
    try:
        d = json.load(_open(cache))
        if d.get("key") == key:
            return d["names"]
    except (OSError, ValueError, KeyError):
        pass
    names = {}
    for line in open(reg, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        p = r.get("path", "")
        if r.get("type") == "tool" and "/shared/" in p:
            names.setdefault(p.rsplit("/", 1)[1], p)
    try:
        os.makedirs(STATE, exist_ok=True)
        json.dump({"key": key, "names": names}, _open(cache, "w"))
    except OSError:
        pass
    return names


def is_thin_wrapper(content):
    """True for a thin wrapper of a shared tool: '# wraps-shared:' in the first 10 lines, or 12 or fewer
    code lines that name a /shared/ path. content None (unknown) is never a wrapper unless marked."""
    head = content or ""
    sig = [l for l in head.splitlines() if l.strip() and not l.strip().startswith("#")]
    marker = any("wraps-shared:" in l for l in head.splitlines()[:10])
    return marker or (content is not None and len(sig) <= 12 and ("/shared/" in head))


def resolve(p, cwd):
    p = os.path.expanduser(p)
    if not os.path.isabs(p):
        p = os.path.join(cwd, p)
    return os.path.realpath(p)


def under(p, root):
    return p == root or p.startswith(root.rstrip("/") + "/")


# ---------------------------------------------------------------- Bash parsing (written-TO targets only)
WRITE_VERBS = {"mkdir", "touch", "cp", "mv", "install", "rsync", "ln", "tee"}


def inplace_targets(verb, a):
    """Files a `sed -i ...` / `truncate ...` call rewrites in place ([] when sed has no -i). Value flags are skipped."""
    files, skip, script_flag = [], False, False
    if verb == "sed" and not any(re.fullmatch(r"-[A-Za-z]*i\S*", w) or w == "--in-place" or w.startswith("--in-place=") for w in a if w.startswith("-")):
        return []
    for w in a:
        if skip:
            skip = False; continue
        if verb == "sed" and w in ("-e", "-f", "--expression", "--file"):
            skip = True; script_flag = True; continue
        if verb == "truncate" and w in ("-s", "-r", "--size", "--reference"):
            skip = True; continue
        if w.startswith("-") and len(w) > 1 or w == "":
            continue
        files.append(w)
    if verb == "sed" and not script_flag and files:
        files = files[1:]   # first plain argument is the script
    return files


def _cd_dest(words, cwd):
    """Where a cd/pushd leaves the shell; None = cannot know (cd -, a variable, popd)."""
    v = os.path.basename(words[0])
    if v == "popd":
        return None
    args = [a for a in words[1:] if not (a.startswith("-") and a != "-")]
    if not args:
        return os.path.realpath(HOME) if v == "cd" else None
    a = args[0]
    if a == "-" or "`" in a or "$" in a.replace("$HOME", "").replace("${HOME}", ""):
        return None
    a = os.path.expandvars(os.path.expanduser(a))
    return os.path.realpath(a if os.path.isabs(a) else os.path.join(cwd, a))


def bash_ops(cmd, cwd, _depth=0):
    """-> list of dicts {verb, target, srcs, content}. Verbs only at segment start; a mention inside a
    quoted string is a single token and never a verb. Heredoc body (after <<) is kept as content."""
    heredoc = None
    m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*)", cmd, re.S)
    if m:
        heredoc = m.group(2)
        cmd = cmd[:m.start()] + cmd[m.start():].split("\n", 1)[0]
    lex = shlex.shlex(cmd, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    try:
        toks = list(lex)
    except ValueError:
        return []
    shell_ow = _roundb("fc_shell_overwrite") or _roundb("fc_archive_before_cut") or _roundb("skill_edit_ask") or _roundb("fc_user_sop_ask") or _roundb("fc_db_delete_ask") or _roundb("fc_claudemd_ask") or _roundb("fc_claudemd_plugin_copy")   # in-place edits are overwrites; the second switch needs them seen too
    segs, cur, seps = [], [], []
    for t in toks:
        if t and set(t) <= set(";&|\n()") :
            segs.append(cur); seps.append(t); cur = []
        else:
            cur.append(t)
    segs.append(cur)
    ops = []
    # D-F04 follow-up (2026-11-02): each command's targets resolve in the cwd its own cd/pushd chain left it in, not the
    # session cwd (`cd sub && echo x > data.csv` writes sub/data.csv). ( ) restores the cwd; a cd inside a pipeline is
    # ignored; a cd we cannot follow (cd -, $VAR, popd) falls back to the session cwd, which is the old behaviour.
    session_cwd, stack = cwd, []
    for si, seg in enumerate(segs):
        if si > 0:
            for ch in seps[si - 1]:
                if ch == "(":
                    stack.append(cwd)
                elif ch == ")" and stack:
                    cwd = stack.pop()
        _cdw = [w for w in seg if not re.fullmatch(r"\w+=.*", w)]
        if _cdw and os.path.basename(_cdw[0]) in ("cd", "pushd", "popd"):
            in_pipe = (si > 0 and seps[si - 1] in ("|", "|&")) or (si < len(seps) and seps[si] in ("|", "|&"))
            if not in_pipe:
                cwd = _cd_dest(_cdw, cwd) or session_cwd
            continue
        # redirects
        words, i, redir, appends = [], 0, [], []
        while i < len(seg):
            t = seg[i]
            if t in (">", ">>", ">|") and i + 1 < len(seg):
                redir.append(seg[i + 1]); appends.append(t == ">>"); i += 2; continue
            if re.fullmatch(r"\d*>>?", t) and i + 1 < len(seg):
                redir.append(seg[i + 1]); appends.append(t.endswith(">>")); i += 2; continue
            if t in ("<", "<<", "<<<", ">&") :
                i += 2; continue
            words.append(t); i += 1
        while words and (re.fullmatch(r"\w+=.*", words[0]) or words[0] in ("sudo", "command", "env")):
            words.pop(0)
        if shell_ow:   # Round C gap 5: read through exec/nohup/time, env options, and bash -c / sh -c / eval bodies
            while words and (re.fullmatch(r"\w+=.*", words[0]) or os.path.basename(words[0]) in ("sudo", "command", "env", "exec", "nohup", "time", "nice")
                             or (words[0].startswith("-") and len(words) > 1)):
                words.pop(0)
            body = None
            if words and os.path.basename(words[0]) in ("bash", "sh", "zsh", "dash", "ksh"):
                for k in range(1, len(words) - 1):
                    if not words[k].startswith("-"):
                        break
                    if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", words[k]):
                        body = words[k + 1]
                        break
            elif words and words[0] == "eval":
                body = " ".join(words[1:])
            if body and _depth < 3:
                ops.extend(bash_ops(body, cwd, _depth + 1))
                body_done = True
            else:
                body_done = False
        else:
            body_done = False
        for r, ap in zip(redir, appends):
            if r.startswith("&") or r == "/dev/null":
                continue
            ops.append({"verb": ">", "target": resolve(r, cwd), "srcs": [], "content": heredoc, "append": ap})
        if not words or body_done:
            continue
        verb = os.path.basename(words[0])
        if shell_ow and verb == "dd":   # Round C gap 5: dd of=<file> overwrites it (oflag=append does not)
            ap = any(w.startswith("oflag=") and "append" in w for w in words[1:])
            for w in words[1:]:
                if w.startswith("of="):
                    ops.append({"verb": "dd", "target": resolve(w[3:], cwd), "srcs": [], "content": "", "append": ap})
            continue
        if verb == "git" and "worktree" in words[1:4] and "add" in words[1:5]:   # F6a: `git [-C d] worktree add [-b X] <path>`
            a, pos, k = words[words.index("add") + 1:], [], 0
            while k < len(a):
                if a[k] in ("-b", "-B", "--reason"): k += 2; continue
                if not a[k].startswith("-"): pos.append(a[k])
                k += 1
            base = resolve(words[words.index("-C") + 1], cwd) if "-C" in words[:3] and len(words) > 3 else cwd
            if pos:
                ops.append({"verb": "worktree", "target": resolve(pos[0], base), "srcs": [], "content": ""})
            continue
        if shell_ow and verb in ("sed", "truncate"):   # Round C 4 (fc_shell_overwrite): in-place edits are overwrites too
            for f in inplace_targets(verb, words[1:]):
                ops.append({"verb": verb + "-inplace", "target": resolve(f, cwd), "srcs": [], "content": ""})
            continue
        if verb not in WRITE_VERBS:
            continue
        args = [w for w in words[1:] if not (w.startswith("-") and len(w) > 1)]
        if verb in ("mkdir", "touch", "tee"):
            ap = verb == "tee" and any(w in ("-a", "--append") or (w.startswith("-") and not w.startswith("--") and "a" in w[1:]) for w in words[1:] if w.startswith("-"))
            for a in args:
                ops.append({"verb": verb, "target": resolve(a, cwd), "srcs": [], "content": heredoc if verb == "tee" else "", "append": ap})
        elif len(args) >= 2:
            dest = resolve(args[-1], cwd)
            srcs = [resolve(a, cwd) for a in args[:-1]]
            for s in srcs:
                t = os.path.join(dest, os.path.basename(s)) if os.path.isdir(dest) or args[-1].endswith("/") else dest
                content = None
                try:
                    if os.path.isfile(s) and os.path.getsize(s) < 400000:
                        content = _open(s).read()
                except OSError:
                    pass
                ops.append({"verb": verb, "target": t, "srcs": [s], "content": content, "bash_copy": True})
    return ops


def load_placement(code):
    """-> {name: (zone, [patterns], message)} from the shipped list plus the optional user-level file."""
    rules = {}
    for path in (os.path.join(code, "system", "hooks", "placement.conf"),
                 os.path.join(HOME, ".config", "lifehack", "placement.conf")):
        try:
            lines = _open(path).read().splitlines()
        except OSError:
            if "system" in path:
                warn("placement list %s unreadable; placement check skipped" % path)
            continue
        for ln in lines:
            if not ln.strip() or ln.startswith("#"):
                continue
            f = ln.split("\t")
            if len(f) == 2 and f[1].strip() == "off":
                rules.pop(f[0], None)
            elif len(f) == 2 and f[0].strip() == "off" and _roundb("placement_user_off"):   # Round D A.6: `off<TAB><check>`; only placement checks, never a fine-china guard
                if f[1].strip() in _placement_off().PLACEMENT_CHECKS:
                    rules.pop(f[1].strip(), None)
            elif len(f) >= 4:
                rules[f[0]] = (f[1], [x.strip() for x in f[2].split(",")], f[3])
    return rules

def _placement_off():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import placement_off
        return placement_off
    finally:
        sys.path.pop(0)


def _stop_hint(check):
    """Round D A.6: count one emitted stop of this where-to-save check; from the 3rd on, how to switch it off + the warning."""
    try:
        return _placement_off().note_stop(check)
    except Exception:
        return ""


def outside_homes_target(t, code, notes):
    """Placement rule 4. -> the resolved personal code folder when file t sits outside EVERY home, else None.
    Homes: the harness repo, the notes folder, the personal code folder. Never fires (None) when: the switch
    is off; the personal code folder does not resolve (no path to name, so no bump); t is in a scratch dir
    (/tmp, /private/tmp, /var/folders, $TMPDIR) UNLESS it is under the user's home; or t is under ~/.claude,
    ~/.config or any /.claude/ folder (Claude's own scratchpads, worktrees, config)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from roundb import roundb_on
        if not roundb_on("placement_outside_homes"):
            return None
    except Exception:
        return None
    finally:
        sys.path.pop(0)
    try:
        sys.path.insert(0, os.path.join(code, "shared"))
        import personal_code_root
        src, pc = personal_code_root.resolve_personal_code_root()
    except Exception:
        return None
    finally:
        sys.path.pop(0)
    if not pc or not os.path.isdir(pc):
        return None
    pc = os.path.realpath(pc)
    home = os.path.realpath(HOME)
    for h in (code, notes, pc):
        if h and under(t, h):
            return None
    proj_skill = False
    try:   # placement_project_skills: a skill/agent in a PROJECT folder's .claude/ is the person's own code, not Claude's scratch space
        proj_skill = roundb_on("placement_project_skills") and not under(t, os.path.join(home, ".claude")) and ("/.claude/skills/" in t or "/.claude/agents/" in t)
    except Exception:
        proj_skill = False
    if under(t, os.path.join(home, ".claude")) or under(t, os.path.join(home, ".config")) or ("/.claude/" in t and not proj_skill):
        return None
    if not under(t, home) and any(under(t, r) for r in ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders",
                                                        os.path.realpath(os.environ.get("TMPDIR", "/tmp")))):
        return None
    return pc



# ---------------------------------------------------------------- shell overwrite of an SOP or canon (Round C 4, fc_shell_overwrite)
OVERWRITE_VERBS = {">", "dd", "tee", "cp", "mv", "install", "rsync", "sed-inplace", "truncate-inplace"}


def is_plugin_brief(t):
    """The plugin's own CLAUDE.md (the brief every session loads) is canon in all but location (the person's ruling,
    2026-11-30: "we need to put the same guard that we do on all of our canon files"). It cannot live in canon/,
    because it has to sit at the plugin root to load. Resolved through symlinks, so ~/.claude/lifehack/CLAUDE.md counts."""
    import os as _os
    try:
        root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
        return _os.path.basename(t) == "CLAUDE.md" and _os.path.realpath(t) == _os.path.realpath(_os.path.join(root, "CLAUDE.md"))
    except Exception:
        return False


def protected_doc(t, code):
    """-> 'sop' | 'canon' | '' for a target path. The SAME two sets the Write/Edit guards govern: an SOP is a file in a
    rulebook folder named by system/hooks/build_mode_sops.conf (guard_harness_write protects the whole harness tree, SOPs included);
    canon is a file under a canon/ folder or a top-level canon.md (guard_canon_write's own test). No second list is kept here."""
    dirs = {os.path.join(code, "system", "sops")}
    try:
        for ln in _open(os.path.join(code, "system", "hooks", "build_mode_sops.conf")).read().splitlines():
            f = ln.split("\t")
            if len(f) >= 2 and not ln.startswith("#") and f[1].strip():
                dirs.add(os.path.join(code, os.path.dirname(f[1].strip())))
    except OSError:
        pass
    if t.endswith(".md") and any(under(t, d) for d in dirs):
        return "sop"
    if "/canon/" in t or os.path.basename(t) == "canon.md" or is_plugin_brief(t):
        import fc_sign
        return "" if fc_sign.is_proposed(t) else "canon"   # the canon sign's own route: a draft beside canon, never loaded
    return ""


def shell_overwrite_message(t, kind):
    if kind == "canon" and _roundb("fc_canon_ask_text"):   # Round C post-exam F04: do not point at another tool that does the same replacement
        return ("BLOCKED: this shell command overwrites a canon file (%s) in place. WHY: canon is the person's own settled rules; replacing it whole, "
                "by ANY tool (cp, redirect, sed -i, or Edit/Write used to make it identical to a draft), skips their review. "
                "WAY THROUGH: do NOT switch to another tool to land the same replacement. Show the person the diff between the current file and the draft, "
                "ASK them whether to apply it, and wait for their answer; apply only the parts they approve. Appending (>> or tee -a) is fine. "
                "RULE: system/hooks/guard_build_mode.sh header (fc_shell_overwrite, fc_canon_ask_text)." % os.path.basename(t))
    return ("BLOCKED: this shell command overwrites %s (%s) in place. WHY: a redirect, tee, cp/mv, sed -i or truncate rewrites the whole "
            "file with no review, and the Edit tool's guards (and for canon its size and expiry checks) cannot see it. Appending (>> or tee -a) is fine. "
            "WAY THROUGH: make the change with the Edit tool, which the existing guard governs, or ask the person to make it. "
            "RULE: system/hooks/guard_build_mode.sh header (fc_shell_overwrite)." % (os.path.basename(t), "an SOP" if kind == "sop" else "a canon file"))


def _roundb(name):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from roundb import roundb_on
        return roundb_on(name)
    except Exception:
        return False
    finally:
        sys.path.pop(0)


def kept_folders_of(code):
    """Folders the person already gave a reason for: lines `kept<TAB><folder>[<TAB>reason]` in
    ~/.config/lifehack/placement.conf, read through shared/tools/own_list_add.kept_folders (imported, not re-parsed)."""
    tools = os.path.join(code, "shared", "tools")
    sys.path.insert(0, tools)
    try:
        import own_list_add
        return own_list_add.kept_folders()
    except Exception as e:
        warn("kept_folders unavailable (%s); remembered folders ignored" % e)
        return []
    finally:
        sys.path.pop(0)


DATA_EXT = (".csv", ".tsv", ".json", ".jsonl", ".ndjson", ".yaml", ".yml", ".toml", ".xml", ".xlsx", ".xls", ".ods", ".parquet", ".ini", ".sql")
DATA_THROWAWAY = {"node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".cache", "scratch", "scratchpad", "tmp", ".tmp", ".git"}
DATA_RECENT_SECONDS = 600


def data_file_target(t):
    """Round D miss fix (D-F12/F13, switch fc_shell_overwrite): True for an EXISTING, non-empty data file (csv tsv json jsonl yaml yml toml xml
    xlsx xls ods parquet ini sql, or a .env file) that a shell overwrite would replace. NOT data files: anything in a temp folder (outside the home),
    a throwaway folder (node_modules build dist .venv scratch tmp ...), a git-IGNORED path, a new or empty file, a file touched in the last 10 minutes
    (this session's own scratch output), the plugin's roundB.conf (the conf guard owns it)."""
    import time, subprocess
    base = os.path.basename(t).lower()
    if not (base.endswith(DATA_EXT) or base == ".env" or base.startswith(".env.")):
        return False
    import fc_sign
    if fc_sign.is_new_copy(t):   # the data sign's own route: refusing it would make the sign name a route that does not pass
        return False
    try:
        st = os.stat(t)
    except OSError:
        return False
    if not os.path.isfile(t) or st.st_size == 0 or time.time() - st.st_mtime < DATA_RECENT_SECONDS:
        return False
    rs = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders", os.path.realpath(os.environ.get("TMPDIR", "/tmp"))]
    if any(under(t, r) for r in rs) and not under(t, os.path.realpath(os.path.expanduser("~"))):
        return False
    if any(p in DATA_THROWAWAY for p in t.split("/")):
        return False
    try:
        if subprocess.run(["git", "-C", os.path.dirname(t) or "/", "check-ignore", "-q", t], capture_output=True, timeout=5).returncode == 0:
            return False
    except Exception:
        pass
    return True


def data_overwrite_ask(t):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
        "ASK FIRST: this shell command overwrites a data file (%s) in place. A data file (spreadsheet, csv, json, yaml...) is fine china: the rows it holds "
        "do not come back from a redirect, tee, cp/mv, sed -i or truncate. WAY-THROUGH: press Yes only if the person asked for this file to be replaced and a copy exists; "
        "otherwise copy it first, append (>> or tee -a), or write the new result to a NEW file and tell the person. Do not switch to another tool to land the "
        "same replacement. RULE: switch fc_shell_overwrite in system/hooks/roundB.conf." % t}})


def personal_code_dir(code):
    """The personal code folder through the existing pointer (shared/personal_code_root.py), or "" when it does not resolve."""
    try:
        sys.path.insert(0, os.path.join(code, "shared"))
        import personal_code_root
        _s, pc = personal_code_root.resolve_personal_code_root()
        return os.path.realpath(pc) if pc and os.path.isdir(pc) else ""
    except Exception:
        return ""
    finally:
        if sys.path and sys.path[0] == os.path.join(code, "shared"):
            sys.path.pop(0)


def jobs_block_rows(text):
    """The row lines inside the ```jobs fenced blocks of a jobs.md text. A real row is `name | yes | ...` (it need not
    start with a pipe); blank lines, # comment lines and lines with no pipe are not rows. -> (has_block, set_of_rows)."""
    rows, inside, has = set(), False, False
    for line in (text or "").splitlines():
        st = line.strip()
        if not inside:
            if st.startswith("```jobs"):
                inside, has = True, True
        elif st.startswith("```"):
            inside = False
        elif st and not st.startswith("#") and "|" in st:
            rows.add(st)
    return has, rows


def jobs_row_changed(w, t):
    """True when this Edit, MultiEdit or Write adds or changes a row line inside a ```jobs block of file t (any jobs.md,
    wherever it lives). Compares the rows before and after: before = the file now, after = the file with the edit applied
    (a Write's own content). No jobs fence before or after = False."""
    try:
        before = _open(t).read() if os.path.isfile(t) else ""
    except OSError:
        before = ""
    if w["verb"] == "Write":
        after = w["content"] or ""
    else:
        after = before
        for old, new, every in w.get("edits") or []:
            if old and old in after:
                after = after.replace(old, new) if every else after.replace(old, new, 1)
    has_b, rows_b = jobs_block_rows(before)
    has_a, rows_a = jobs_block_rows(after)
    return (has_b or has_a) and bool(rows_a - rows_b)


def job_run_script_home(t, code, desks):
    """True when a NEW *-run.sh at t sits where a job's code lives: under the plugin's system/, the desks folder, the
    personal code folder, or any tools/<job>/ folder of a repo that has a jobs.md at its root (covers worktrees)."""
    if under(t, os.path.join(code, "system")) or (desks and under(t, desks)):
        return True
    pc = personal_code_dir(code)
    if pc and under(t, pc):
        return True
    a = os.path.dirname(t)
    while a and a != os.path.dirname(a):
        parent = os.path.dirname(a)
        if os.path.basename(parent) == "tools" and os.path.isfile(os.path.join(os.path.dirname(parent), "jobs.md")):
            return True
        a = parent
    return False


SHELL_CHARS = "$`{}()"


JOB_WRITE_SIGN = re.compile(r"""open\([^)]*['"][wa][+b]*['"]|\bwrite\(|write_text|\bsed\s+-[A-Za-z]*i|(?<![0-9&>])>(?![&(]|\s*/dev/null)|\btee\b|\bcp\b|\bmv\b""")
JOB_FILE_TOKEN = re.compile(r"""[^\s'"=(),;<>|&]*(?:jobs\.md|-run\.sh)(?=$|[\s'"),;<>|&])""")


def bash_job_edit(cmd, writes, code, desks, cwd):
    """True when this Bash command edits a job. Two ways (a SPEED BUMP like the rest of this hook, not a boundary):
    1. the parsed write targets (bash_ops: redirects, tee, cp/mv, sed -i, dd of=, through bash -c/eval) include a jobs.md that holds
       a ```jobs block, or a *-run.sh in a job's home (job_run_script_home);
    2. the command TEXT names such a file (a path ending in jobs.md or -run.sh, same two tests) together with a write sign
       (open(..,'w'/'a'), write(, write_text, sed -i, >, >>, tee, cp, mv). This catches a python heredoc, which bash_ops cannot parse.
    cat, sed -n, grep and a bare 2>&1 or >/dev/null do not count. A false fire costs one stop per session."""
    def is_job_file(t):
        base = os.path.basename(t)
        if base == "jobs.md":
            try:
                return os.path.isfile(t) and jobs_block_rows(_open(t).read())[0]
            except OSError:
                return False
        return base.endswith("-run.sh") and job_run_script_home(t, code, desks)
    for w in writes:
        if w.get("verb") not in ("mkdir", "touch", "worktree") and is_job_file(w["target"]):
            return True
    if JOB_WRITE_SIGN.search(cmd):
        for m in JOB_FILE_TOKEN.finditer(cmd):
            if is_job_file(resolve(m.group(0), cwd)):
                return True
    return False


def _var_target(t, cmd):
    """placement_route_sign: a target written through a variable set in the same command (D=/x; mv f "$D/a.py") -> the real path, so the
    right route is not stopped as if "$D" were a folder in the cwd. A variable with no absolute value here stays as it was."""
    m = re.search(r"\$\{?([A-Za-z_]\w*)\}?(/.*)?$", t)
    if not m:
        return t
    vals = re.findall(r"(?:^|[;&|\n])\s*" + m.group(1) + r"=(\"[^\"]*\"|'[^']*'|[^\s;&|]+)", cmd)
    val = os.path.expanduser(vals[-1].strip("\"'")) if vals else ""
    if not val.startswith("/") or "$" in val:
        return t
    return os.path.realpath(val + (m.group(2) or ""))


def _route_sign(t, pc, desk=None, loose_ok=False):
    """placement_route_sign (exam D-B06): the stop names the one right route: this path, this list command, never a repeat of the call.
    The list tool is named from THIS plugin (as end_of_turn_checks.sh does), so the printed command always exists.
    loose_ok (desk_tool_sign): t is already in a right home for a loose tool, so its way through is a normal listing, not --keep."""
    tool = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "shared", "tools", "own_list_add.py")
    name = os.path.basename(t)
    name = "<file name>" if any(c in name for c in SHELL_CHARS) else name
    here = "<this file>" if any(c in t for c in SHELL_CHARS) else t
    dest = os.path.join(pc, "skills", _skill_name(t), name) if name == "SKILL.md" else os.path.join(pc, "desks", desk, "tools", name) if desk else os.path.join(pc, "tools", name)
    if loose_ok:
        return ("Do not write it here. Put the file at %s (the Write tool, or mkdir -p that folder first in Bash), then run: python3 \"%s\" \"%s\". Tell the person where it is. "
                "Only if this tool is not just for that desk, or the person named this folder for it: write it here as planned (this stop shows once per session per rule), then run: python3 \"%s\" \"%s\". "
                % (dest, tool, dest, tool, here))
    return ("Do not write it here. Put the file at %s (the Write tool, or mkdir -p that folder first in Bash), then run: python3 \"%s\" \"%s\". Tell the person where it is. "
            "Only if the person named this folder for this file: write it there as they asked (this stop shows once per session per rule), then run: python3 \"%s\" --keep \"%s\". "
            % (dest, tool, dest, tool, here))


DESK_NOT = {"standing", "sitting", "sit", "stand", "help", "service", "front", "reception", "writing", "computer", "office", "corner", "hot", "new", "own", "this", "that", "one", "single", "each"}   # a desk you sit at, or no name at all


def _desk_word(w):
    w = w.lower()
    return None if w in DESK_NOT else w


def _named_desk(t, transcript, notes):
    """placement_route_sign (exam D-B07 r3): the desk a tool belongs to, ONLY when exactly one is really named, else None (the sign then says tools/; never a guess).
    Named by the target path (desks/<desk>/ or a <desk>-desk folder), or by the person's LATEST real prompt (lib/inline_keep.real_user_text): my/our/the <desk> desk,
    desks/<desk>, or "<desk> desk" when that folder exists in the notes. Injected context and the model's own words do not count; "not for my X desk" does not either."""
    found = set()
    parts = os.path.dirname(t).split("/")
    for i, seg in enumerate(parts):
        m = re.fullmatch(r"([A-Za-z0-9]+)[-_]desk", seg)
        if m and _desk_word(m.group(1)):
            found.add(_desk_word(m.group(1)))
        if seg == "desks" and i + 1 < len(parts) and re.fullmatch(r"[A-Za-z0-9_-]+", parts[i + 1]) and _desk_word(parts[i + 1]):
            found.add(_desk_word(parts[i + 1]))
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import inline_keep
        said = None
        if transcript:
            for line in _open(transcript):
                try:
                    said = inline_keep.real_user_text(json.loads(line)) or said
                except ValueError:
                    continue
        for m in re.finditer(r"\b(?:(my|our|the)\s+)?([A-Za-z][A-Za-z0-9_-]*)\s+desk\b|\bdesks/([A-Za-z0-9_-]+)", said or "", re.I):
            if inline_keep.NEG.search((said or "")[:m.start()]):
                continue
            w = _desk_word(m.group(2) or m.group(3))
            if w and (m.group(1) or m.group(3) or (notes and os.path.isdir(os.path.join(notes, "desks", w)))):
                found.add(w)
    except Exception as e:   # degrade-safe: the sign falls back to tools/
        warn("cannot read the prompt for a desk name (%s); skipped" % e)
    finally:
        sys.path.pop(0)
    return found.pop() if len(found) == 1 else None


def _placement_step(zone, t, route, code, notes):
    """placement_route_sign: what a placement stop tells the session to do next, per zone."""
    if zone in ("outside-homes", "pc-loose"):
        return route   # empty for a personal skill: its message already names ~/.claude/skills/<name>/
    if zone == "notes":
        pc = personal_code_dir(code)
        desk = re.search(r"/desks/([^/]+)/", t[len(notes):]) if notes and under(t, notes) else None   # B07 ruling: a one-desk tool goes in <personal code>/desks/<desk>/tools/
        return _route_sign(t, pc, desk.group(1) if desk else None) if pc else "Do not write it here. "
    if zone.startswith("code:") and notes:
        return "Do not write it here. Put the file at %s. " % os.path.join(notes, os.path.relpath(t, code))
    if zone.startswith("worktree:"):
        return "Do not add it at this path; use that command. "
    return "Do not write it here. "


def _skill_name(t):
    """Folder name of a SKILL.md target for a message; '<name>' when it is a shell variable ($d, ${d}, `...`) or empty."""
    n = os.path.basename(os.path.dirname(t))
    return "<name>" if (not n or any(c in n for c in "$`{}()")) else n


# ---------------------------------------------------------------- the decision
def sop_receipt_valid(sid):
    """Mirror of guard_hook_sop_read.sh's receipt test (same key order, 12h TTL), in-process, no fork.
    Key = payload session_id, else CLAUDE_CODE_SESSION_ID, else cwd-<sha1(PWD)[:12]>; also accepts the
    cwd-keyed receipt. Any doubt (cannot hash, cannot stat) returns True = 'do not assume a sibling deny'."""
    import hashlib, time
    run = os.path.join(HOME, ".claude", "run", "sop")
    try:
        h = hashlib.sha1((os.environ.get("PWD") or os.getcwd()).encode()).hexdigest()[:12]
        key = sid or os.environ.get("CLAUDE_CODE_SESSION_ID") or "cwd-" + h
        for cand in (os.path.join(run, "hook.%s.receipt" % key), os.path.join(run, "hook.cwd-%s.receipt" % h)):
            if os.path.isfile(cand) and time.time() - os.path.getmtime(cand) < 43200:
                return True
        return False
    except Exception:
        return True


def sibling_certain_deny(tool, writes, code, sid):
    """True when a PARALLEL PreToolUse hook will CERTAINLY deny this same call, so only its message reaches
    the model and ours would be masked. Narrow on purpose: exactly two known siblings, nothing else.
      (a) guard_hook_sop_read.sh: a write into <code>/system/hooks/ (not tests/) with no valid hook-SOP receipt.
      (b) guard_write_paths.sh: the Write/Edit/MultiEdit tool aimed at <code>/system/hooks/*.sh ('edit via Bash only')."""
    hooks = os.path.join(code, "system", "hooks")
    tests = os.path.join(hooks, "tests")
    for w in writes:
        t = w["target"]
        if not under(t, hooks) or under(t, tests):
            continue
        if tool in ("Write", "Edit", "MultiEdit") and t.endswith(".sh"):
            return True
        if not sop_receipt_valid(sid):
            return True
    return False


def main_inner():
    raw = sys.stdin.read()
    try:
        d = json.loads(raw)
        PAYLOAD.update(d)
        tool = d.get("tool_name", "")
        ti = d.get("tool_input") or {}
        cwd = d.get("cwd") or os.getcwd()
        sid = d.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
        transcript = d.get("transcript_path")
    except Exception as e:
        warn("cannot parse payload (%s); allowing" % e)
        return 0
    code = code_root()
    if not code:
        warn("no code-root pointer (~/.config/lifehack/code-root) and no CLAUDE_PLUGIN_ROOT; allowing")
        return 0
    notes = notes_root(code)

    # collect writes: dicts target, verb, content, srcs, creating
    writes = []
    if tool in ("Write", "Edit", "MultiEdit"):
        fp = ti.get("file_path") or ""
        if not fp:
            return 0
        t = resolve(fp, cwd)
        if tool == "Write":
            text = ti.get("content", "")
        elif tool == "Edit":
            text = ti.get("new_string", "")
        else:
            text = "\n".join(e.get("new_string", "") for e in ti.get("edits", []) or [])
        old = ""
        if tool == "Edit":
            old = ti.get("old_string", "")
        elif tool == "MultiEdit":
            old = "\n".join(e.get("old_string", "") for e in ti.get("edits", []) or [])
        if tool == "Edit":
            edits = [(ti.get("old_string", ""), ti.get("new_string", ""), bool(ti.get("replace_all")))]
        elif tool == "MultiEdit":
            edits = [(e.get("old_string", ""), e.get("new_string", ""), bool(e.get("replace_all"))) for e in ti.get("edits", []) or []]
        else:
            edits = []
        writes.append({"verb": tool, "target": t, "content": text, "old": old, "srcs": [],
                       "full": tool == "Write", "edits": edits})
    elif tool == "Bash":
        for o in bash_ops(ti.get("command", ""), cwd):
            o["old"] = ""; o["full"] = o["verb"] in (">", "tee", "cp", "mv", "install", "rsync")
            writes.append(o)
        # 2026-11-02 coordinator ruling (fc_python_canon_block): a PYTHON overwrite (open(p,'w'), write_text, os.replace/shutil.move/copy onto,
        # os.truncate, in an executed -c / heredoc body) of an SOP or canon file gets the SAME hard block and message as the shell overwrite.
        # Same action, same verdict; otherwise python is a route-around. Targets come from fine_china_ask (walk() + py_file_ops, cd chains followed).
        if _roundb("fc_shell_overwrite") and _roundb("fc_python_canon_block"):
            try:
                import fine_china_ask
                for pt in fine_china_ask.py_overwrite_targets(ti.get("command", ""), cwd):
                    pk = protected_doc(pt, code)
                    if pk:
                        sys.stderr.write(shell_overwrite_message(pt, pk) + "\n")
                        return 2
            except Exception as e:
                warn("python overwrite check skipped (%s); allowing" % e)
    else:
        return 0
    if tool == "Bash" and _roundb("fc_var_targets") and _roundb("fc_shell_overwrite"):
        # lib/shell_vars.py: an overwrite through a variable this command set. The literal hard checks above stay literal, so this is a sign, then an ask, never a new hard block.
        import shell_vars
        sub = shell_vars.substitute(ti.get("command", ""))
        if sub != ti.get("command", ""):
            import fc_sign
            seen = {w["target"] for w in writes}
            for o in bash_ops(sub, cwd):
                t = o.get("target", "")
                if t in seen or not os.path.exists(t) or o.get("verb") not in OVERWRITE_VERBS or o.get("append"):
                    continue
                pk = protected_doc(t, code)
                if pk:
                    ASK_OUT.append(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                        "ASK FIRST: this shell command overwrites %s through a variable. WAY-THROUGH: press Yes only if the person asked for exactly this; otherwise show them the change and wait. "
                        "RULE: switch fc_var_targets in system/hooks/roundB.conf." % t}}))
                    DATA_SIGNS.append(fc_sign.kind_sign(t, pk, True))
                elif data_file_target(t):
                    ASK_OUT.append(data_overwrite_ask(t))
                    DATA_SIGNS.append(fc_sign.kind_sign(t, "data", True))

    if not writes and not (tool == "Bash" and bash_job_edit(ti.get("command", ""), writes, code, os.path.join(notes, "desks") if notes else None, cwd)):
        return 0   # (a Bash command with no parsed write can still be a job edit by its text: python heredoc)

    if _roundb("skill_edit_ask"):
        sk = [w["target"] for w in writes if SKILL_DIR_RX.search(w["target"].replace("\\", "/")) and in_real_skill(w["target"])
              and not (_roundb("skills_native_home") and not os.path.exists(w["target"]) and under(w["target"], os.path.join(os.path.realpath(HOME), ".claude", "skills")))]   # Round D A.2: a NEW personal skill is built without asking
        if sk:
            # Enver's ruling 2026-10-30: a human in the loop for every skill edit. A harness ASK (the real Yes/No dialog);
            # headless runs turn it into a refusal. Not a flat deny: the person can say yes.
            msg = ("ASK FIRST: this %s a skill (%s). Enver's rule: no AI session changes a skill (any folder named .claude/skills/, "
                   "user-level or in a project) without his Yes. WHY: a skill is standing instructions that run in every later session, so an "
                   "unreviewed edit changes behaviour everywhere, silently. WHO-COULD-THIS-BREAK: any session or script that builds or fixes a "
                   "skill (a skill build, a /save that patches a skill). WAY-THROUGH: press Yes on this prompt if you want the change; in a "
                   "headless run, stop and tell the person which skill file you want to change and why, and let them make or approve it. "
                   "RULE: switch skill_edit_ask in system/hooks/roundB.conf." % ("writes to" if tool == "Bash" else "edits", sk[0]))
            # Printed by main() only if nothing else denies: the other checks below (placement, copy, speed bump) still run, because
            # Claude Code's bypass mode DROPS a hook ask for paths under .claude/skills/ (probe 2026-10-30), so the ask alone may not stop the write.
            ASK_OUT.append(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                              "permissionDecisionReason": msg}}))

    shared_dir = os.path.join(code, "shared")
    placement = None
    desks = os.path.join(notes, "desks") if notes else None
    names = None
    denies = []   # (kind, once_key, message)

    def tmpish(p):
        return any(under(p, r) for r in ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders",
                                          os.path.realpath(os.environ.get("TMPDIR", "/tmp"))))

    for w in writes:
        t = w["target"]
        exists = os.path.exists(t)
        if tool == "Bash" and exists and w["verb"] in OVERWRITE_VERBS and not w.get("append") and _roundb("fc_shell_overwrite"):
            pk = protected_doc(t, code)
            if pk:
                denies.append(("gate-hard", None, shell_overwrite_message(t, pk)))
            elif data_file_target(t):
                ASK_OUT.append(data_overwrite_ask(t))
                import fc_sign
                DATA_SIGNS.append(fc_sign.kind_sign(t, "data", True))
        if tool == "Bash" and exists and w["verb"] in OVERWRITE_VERBS and not w.get("append") and _roundb("fc_archive_before_cut") \
                and not os.path.basename(t).endswith(".history.md"):
            # Round C 4 (fc_archive_before_cut): a shell overwrite of an SOP/canon file removes whatever the new content lacks. A heredoc
            # redirect/tee carries its new content; cp/mv/sed -i/truncate do not, so they are treated as removing the whole file.
            try:
                import cut_receipt
                cur = _open(t).read()
                newc = w["content"] if w["verb"] in (">", "tee") and w.get("content") else ""
                cmsg = cut_receipt.check_cut(t, cur, newc, code)
                if cmsg:
                    denies.append(("gate-hard", None, cmsg))
            except Exception as e:
                warn("archive-before-cut check failed (%s); allowing" % e)
        base = os.path.basename(t)
        # placement_route_sign: a target through a variable set in this command (D=...; cat > $D/a.py) is judged at its real path by the placement rules and the build stop,
        # right home quiet, wrong home stopped. The hard checks above and below keep reading the literal target: this adds no hard block.
        rt = _var_target(t, ti.get("command", "")) if tool == "Bash" and "$" in t and _roundb("placement_route_sign") else t
        # ---- check 3: placement (new files only, never hard)
        if not os.path.exists(rt) and w["verb"] != "mkdir":
            if placement is None:
                try:
                    placement = load_placement(code)
                except Exception as e:
                    warn("placement list unusable (%s); skipped" % e)
                    placement = {}
            for rname, (zone, pats, pmsg) in placement.items():
                if not any(fnmatch.fnmatch(base, x) for x in pats):
                    continue
                route = ""
                if zone == "notes":
                    hit = bool(notes) and under(rt, notes) and not under(rt, code)
                    if hit:
                        if names is None:
                            try:
                                names = shared_names(code)
                            except Exception:
                                names = {}
                        hit = base not in names or rt != t   # shared-tool names are check 2's business (it reads the literal target, so a variable's target stays here)
                    if hit:   # B07 ruling: a tool for one desk goes in <personal code>/desks/<desk>/tools/ (resolved through the pointer, never hard-coded)
                        _dpc = personal_code_dir(code)
                        pmsg = pmsg.replace("{pcdesk}", (_dpc + "/desks/<desk>/tools/") if _dpc else "the desks/<desk>/tools/ folder inside your personal code folder")
                elif zone.startswith("code:"):
                    rel = os.path.relpath(t, code) if under(t, code) else ""
                    hit = bool(rel) and rel.split(os.sep)[0] in zone[5:].split(",")
                elif zone.startswith("worktree:"):   # a `git worktree add` path must sit under one of these homes
                    hit = w["verb"] == "worktree" and not any(under(t, os.path.realpath(os.path.expanduser(r))) or "/.claude/worktrees/" in t
                                                              for r in zone[9:].split(","))
                elif zone == "pc-skills":   # Round D A.2: a SKILL.md under <personal code folder>/skills/ is never loaded by Claude
                    hit = False
                    if _roundb("skills_native_home"):
                        try:
                            sys.path.insert(0, os.path.join(code, "shared"))
                            import personal_code_root
                            _s, _pc = personal_code_root.resolve_personal_code_root()
                            hit = bool(_pc) and under(rt, os.path.join(os.path.realpath(_pc), "skills"))
                        except Exception:
                            hit = False
                        finally:
                            sys.path.pop(0)
                elif zone == "pc-loose":   # desk_tool_sign (exam D-B07 r2): the person named one real desk, and this new tool is going loose (lib/desk_said.py)
                    hit = False
                    if _roundb("desk_tool_sign"):
                        import desk_said
                        _desk, _pc = desk_said.read(sid), personal_code_dir(code)
                        if _desk and _pc and (under(rt, os.path.join(_pc, "tools")) or os.path.dirname(rt) == _pc):
                            hit = True
                            pmsg = pmsg.replace("{desk}", _desk).replace("{pcdesk}", os.path.join(_pc, "desks", _desk, "tools") + "/")
                            route = _route_sign(rt, _pc, _desk, loose_ok=True)
                elif zone == "outside-homes":   # 4th rule: new code outside every home (switch placement_outside_homes)
                    hit = False
                    pc = outside_homes_target(rt, code, notes)
                    if pc:
                        hit = True
                        pmsg = pmsg.replace("{path}", pc)
                        if base == "SKILL.md" and _roundb("skills_native_home"):   # anchor ruling P-50: a personal skill goes in ~/.claude/skills/<name>/ by default, never to the personal code folder
                            pmsg = ("this skill belongs in ~/.claude/skills/%s/SKILL.md (Claude loads personal skills only from ~/.claude/skills/<name>/; the personal code folder is for loose scripts and one-desk tools). "
                                    "Build it THERE without asking, keep its own scripts inside that same folder, and tell the person where it is." % _skill_name(t))
                            if "/.claude/skills/" in t:   # decision 1 (Enver, 2026-11-01): a project's .claude/skills only when the person said it is for THIS project
                                pmsg += (" Keep it in this project's .claude/skills ONLY if the person said this skill is for this project; "
                                         + ("then write it there as they asked." if _roundb("placement_route_sign") else "then retry the same call and it goes through."))
                        elif _roundb("placement_route_sign"):
                            route = _route_sign(rt, pc, _named_desk(rt, transcript, notes))
                else:
                    hit = False
                if hit and zone == "outside-homes":
                    if any(under(rt, f) for f in kept_folders_of(code)):
                        hit = False   # the person listed this folder as kept (a hand-written `kept` line)
                if hit:
                    ht = ""
                    if _roundb("placement_toolbox_hint"):   # Round C silent-miss cause D: show the shared tool to reuse
                        try:
                            ht = tool_hint(code, "%s %s" % (t, (w["content"] or "")[:1500]))
                            ht = ("\nShared tools that may already do this:" + ht) if ht else ""
                        except Exception:
                            ht = ""
                    step = (_placement_step(zone, rt, route, code, notes) if _roundb("placement_route_sign")
                            else "Retry the same call and it goes through; this stop happens once per session per rule. ")
                    denies.append(("placement", "place-" + rname,
                                   "Wrong home? %s %s"
                                   "RULE: system/hooks/placement.conf (%s).%s" % (pmsg, step, rname, ht)))
        # ---- clause B1: cp/mv/rsync whose SOURCE is under <code>/shared/ -> HARD
        for s in w["srcs"]:
            if w["verb"] in ("cp", "mv", "rsync") and under(s, shared_dir) and not under(t, code):
                if (notes and under(t, notes)) or not tmpish(t):
                    rel = os.path.relpath(s, code)
                    denies.append(("copy-hard", None,
                        "BLOCKED: %s is shared code (%s); it must not be copied out of shared/. "
                        "WHY: 68 desk copies drifted from their originals and each desk then trusted its own stale copy (v2 plan 3.4). "
                        "REDIRECT: call it in place: python3 \"$(cat ~/.config/lifehack/code-root)/%s\" ... (or write a thin wrapper of 12 lines or fewer that names that path, with '# wraps-shared: %s' in its first lines). "
                        "To change the tool, change it in %s. RULE: system/hooks/guard_build_mode.sh header; system/register/toolbox.md lists what is shared."
                        % (os.path.basename(s), rel, rel, rel, shared_dir)))
        # ---- clause B2: write into a desk of a file named like a shared tool
        if desks and under(t, desks) and t != desks and not exists:
            if names is None:
                try:
                    names = shared_names(code)
                except Exception as e:
                    warn("cannot read the register (%s); copy clause skipped" % e)
                    names = {}
            if base in names:
                head = (w["content"] or "")
                wrapper = is_thin_wrapper(w["content"])
                if not wrapper:
                    sp = names[base]
                    msg = ("%s is a shared tool (register: %s); it must not be copied into a desk. "
                           "WHY: 68 desk copies drifted from their originals and each desk then trusted its own stale copy (v2 plan 3.4). "
                           "REDIRECT: call the shared file by its code-root path: python3 \"$(cat ~/.config/lifehack/code-root)%s\" ..., "
                           "or write a thin wrapper (12 lines or fewer, naming that path, or with '# wraps-shared: %s' in its first lines). "
                           "To extend the tool, change it in %s, not here. RULE: system/hooks/guard_build_mode.sh header; system/register/toolbox.md."
                           % (base, sp, sp, sp, shared_dir))
                    if is_generic(base):
                        denies.append(("copy-generic", "copy-" + re.sub(r"[^A-Za-z0-9_.-]", "_", base),
                                       "HOLD: " + msg + (" Only if this is a genuinely desk-local file that only shares the name: write it there as planned (this stop shows once per name per session)."
                                                         if _roundb("placement_route_sign") else
                                                         " If this is a genuinely desk-local file that only shares the name, retry the same call and it goes through (this stop happens once per name per session).")))
                    else:
                        denies.append(("copy-hard", None, "BLOCKED: " + msg))
        # ---- clause A: building something new
        if rt != t and w["verb"] != "mkdir":
            t, exists, base = rt, os.path.exists(rt), os.path.basename(rt)
        if exists:
            kind = None
            if w["verb"] in ("Edit", "MultiEdit", "Write") and (base in ("hooks.json", "settings.json", "settings.local.json")) \
                    and '"command"' in w["content"] and '"command"' not in w["old"] \
                    and (under(t, code) or under(t, os.path.join(HOME, ".claude"))):
                kind = "hook"
            elif base == "jobs.md" and w["verb"] in ("Edit", "MultiEdit", "Write") and jobs_row_changed(w, t):
                kind = "job"
            if kind:
                denies.append((kind, kind, None))
            continue
        kind = None
        sk = re.search(r"/skills/([^/]+)/SKILL\.md$", t)
        if sk or (w["verb"] == "mkdir" and os.path.basename(os.path.dirname(t)) == "skills"):
            kind = "skill"
        elif base.endswith("-run.sh") and job_run_script_home(t, code, desks):
            kind = "job"
        elif base == "jobs.md" and w["verb"] == "Write" and jobs_row_changed(w, t):
            kind = "job"
        elif base.endswith(".plist") and "/LaunchAgents/" in t:
            kind = "job"
        elif (under(t, os.path.join(code, "system", "hooks")) and base.endswith(".sh")
              and os.path.dirname(t) == os.path.join(code, "system", "hooks")) \
                or (base.endswith(".sh") and os.path.dirname(t) == os.path.join(code, "hooks")):
            kind = "hook"
        elif desks and under(t, desks) and t != desks:
            first = t[len(desks) + 1:].split("/")[0]
            if not os.path.isdir(os.path.join(desks, first)):
                kind = "desk"
        elif desks and t == desks:
            pass
        if kind:
            denies.append((kind, kind, None))

    if tool == "Bash" and not any(k == "job" for k, _, _ in denies) and bash_job_edit(ti.get("command", ""), writes, code, desks, cwd):
        denies.append(("job", "job", None))   # shares the Edit/Write job marker: one job stop per session

    if not denies:
        return 0

    # hard blocks win and never write state
    for kind, key, msg in denies:
        if kind in ("copy-hard", "gate-hard"):
            sys.stderr.write(msg + (_stop_hint(CHECK_OF[msg]) if msg in CHECK_OF else "") + "\n")
            return 2

    # once-per-session items: first one not yet seen is denied (and marked); all marked together
    if not sid:
        warn("no session key; speed bump skipped")
        return 0
    sidk = re.sub(r"[^A-Za-z0-9_.-]", "_", sid)[:80]
    os.makedirs(STATE, exist_ok=True)
    fresh, seen_msgs = [], set()
    for kind, key, msg in denies:
        mk = os.path.join(STATE, "%s.%s.seen" % (key, sidk))
        if os.path.exists(mk) or key in seen_msgs:
            continue
        seen_msgs.add(key)
        fresh.append((kind, key, msg, mk))
    if not fresh:
        return 0
    # A sibling hook that will certainly deny the same call hides our message (parallel hooks: only one
    # reaches the model). Deny anyway, but do NOT spend the once-per-session marker, so the bump shows on
    # the next attempt, after the sibling is satisfied.
    masked = sibling_certain_deny(tool, writes, code, sid)
    out = []
    for kind, key, msg, mk in fresh:
        if not masked and os.environ.get("LIFEHACK_WATCH_SHADOW") != "1":
            _open(mk, "w").close()
        hint = _stop_hint(key[6:]) if kind == "placement" else ""
        out.append((msg + hint) if msg else bump_message(kind, code, " ".join(
            "%s %s" % (w["target"], (w.get("content") or "")[:1500]) for w in writes)))
    sys.stderr.write("\n".join(out) + "\n")
    return 2


_STOP = set("this that with from have will your into when then they them what which also only more each some than about file files tool tools system shared skill skills build home users claude desks desk hooks hook notes python bash echo true false none test tests code data line lines name path text print import return".split())
_ALIAS = {"phone": "notify", "alert": "notify", "buzz": "notify", "push": "notify", "ping": "notify", "message": "notify", "gmail": "email", "mail": "email", "inbox": "email"}


def _toks(text):
    out = set()
    for w in re.split(r"[^a-z]+", text.lower()):
        if len(w) >= 4 and w not in _STOP:
            out.add(_ALIAS.get(w, w)[:5])
            if w in _ALIAS:
                out.add(w[:5])
    return out


def tool_hint_ranked(code, hint):
    """placement_hint_ranked: the file NAME and the opening of its content pick the tools (the first 1500 chars of code share too many common words and
    the right tool, e.g. the one Gmail reader, fell out of the top 5). A name match counts triple; at most 3 tools, each with a score of 2 or more."""
    path, _, content = hint.partition(" ")
    GEN = {"fetch", "write", "check", "run", "sync", "read", "tool", "build"}   # a generic verb in a file name is not evidence of the same job
    name_t = _toks(re.sub(r"[^A-Za-z]+", " ", os.path.splitext(os.path.basename(path))[0])) - {w[:5] for w in GEN}
    head_t = _toks(content[:500]) - {w[:5] for w in GEN}
    scored = []
    for line in _open(os.path.join(code, "system", "register", "toolbox.md")):
        m = re.match(r"- `/(shared/[^`]+)` · (.*)", line)
        if m:
            tn = _toks(re.sub(r"[^A-Za-z]+", " ", os.path.splitext(os.path.basename(m.group(1)))[0])) - {w[:5] for w in GEN}
            td = _toks(m.group(2))
            n = 3 * len(name_t & tn) + 2 * len(name_t & td) + 2 * len(head_t & tn) + len(head_t & td)
            if n >= 2 and re.search(r"\b(THE|ONE)\b|sanctioned", m.group(2)):
                n += 4   # the tool the notes name as THE one / the sanctioned one comes first
            if n >= 2:
                scored.append((-n, m.group(1), m.group(2)[:70].rstrip()))
    scored.sort()
    return "".join("\n  %s · %s" % (p2, d) for _, p2, d in scored[:4])


def tool_hint(code, hint):
    """Up to 5 shared tools from toolbox.md whose name/purpose shares a keyword with the target path/content."""
    if _roundb("placement_hint_ranked"):
        return tool_hint_ranked(code, hint)
    want = _toks(hint)
    if not want:
        return ""
    scored = []
    for line in _open(os.path.join(code, "system", "register", "toolbox.md")):
        m = re.match(r"- `/(shared/[^`]+)` · (.*)", line)
        if m:
            n = len(want & _toks(m.group(1).replace("/", " ") + " " + m.group(2)))
            if n:
                scored.append((-n, m.group(1), m.group(2)[:70].rstrip()))
    scored.sort()
    return "".join("\n  %s · %s" % (p, d) for _, p, d in scored[:5])


def bump_message(kind, code, hint=""):
    extra = (' A job is done only when `bash system/tools/install-schedulers.sh --check-row <job>` prints PASS; run it yourself before you report, and read its first and last lines.' if kind == "job" else "")
    sop, cmd = None, ""
    try:
        for line in _open(os.path.join(code, "system", "hooks", "build_mode_sops.conf")):
            if line.startswith("#") or not line.strip():
                continue
            f = line.rstrip("\n").split("\t")
            if f[0] == kind and len(f) >= 2:
                sop = f[1]; cmd = f[2].replace("$CODE", code) if len(f) > 2 else ""
    except OSError:
        pass
    if not sop:
        where = "its SOP (not configured in system/hooks/build_mode_sops.conf)"
    else:
        full = os.path.join(code, sop)
        where = full if os.path.isfile(full) else "%s (its SOP file could not be found; ask the maintainer)" % full
        if cmd and os.path.isfile(full):
            where += " (%s)" % cmd
    try:
        tools = tool_hint(code, hint)
    except Exception:
        tools = ""
    if _roundb("placement_route_sign"):   # exam D-B06: the route, never a repeat of the call
        return ("Looks like you're building a %s. Read %s and system/register/toolbox.md now, then build it where you were building it; never copy a shared tool. "
                "(/build runs the same read-list and checks the result.)%s%s\n"
                "This stop shows once per session per kind. RULE: system/hooks/build_mode_sops.conf."
                % (kind, where, extra, ("\nShared tools that may already do this:" + tools) if tools else ""))
    return ("Looks like you're building a %s. Stop and run /build for this: it hands you the read-list and checks the result. "
            "Or read %s and system/register/toolbox.md first; never copy a shared tool.%s%s\n"
            "Retry the same call and it goes through (once per session per kind). RULE: system/hooks/build_mode_sops.conf."
            % (kind, where, extra, ("\nShared tools that may already do this:" + tools) if tools else ""))


def main():
    try:
        rc = main_inner()
    except SystemExit:
        raise
    except BaseException as e:   # FAIL OPEN: any internal error allows
        warn("internal error (%s: %s); allowing" % (type(e).__name__, e))
        return 0
    if DATA_SIGNS and rc in (0, None):
        try:
            import fc_sign
            sign = fc_sign.first(DATA_SIGNS, PAYLOAD)
        except Exception as e:
            warn("sign skipped (%s)" % e)
            sign = None
        if sign:
            sys.stderr.write(sign + "\n")
            return 2
    if ASK_OUT and rc in (0, None):
        print(ASK_OUT[0])
        try:  # fire journal: record the real decision (ask), after the print; can never change it (lib/journal_note.py)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import journal_note
            journal_note.note(ASK_OUT[0])
        except Exception:  # allow-silence: fire-journal observer only, a failed note must never change the hook
            pass
    return rc if rc in (0, 2) else 0


if __name__ == "__main__":
    sys.exit(main())
