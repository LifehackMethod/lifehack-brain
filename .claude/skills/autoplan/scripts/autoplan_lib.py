"""autoplan_lib.py -- paths, the review-mark read, filing facts and the counters call, shared by /autoplan's scripts.

LLM CONTEXT
  WHY:      /autoplan's code steps (intake, gather, check, land, filing) need the same few facts: where the plugin
            and the notes folder are, whether an input folder is reviewed, whose skill it is and where it files,
            which copies of a skill could load, and how a plan card's Repo: line is derived. One copy here,
            imported; never re-typed in each script.
  SPEC:     the skill's frame.md and wiring.md; the folder contract system/templates/skill-template/CONTRACT.md
            (sections 3-5); scope G6 (the finished-design lane), K51 (one live copy, code checks which loads).
  READS:    system/parts/review_mark.py (imported from its file, never copied), system/tools/plan_lint.py
            (derive_kind, load_map: the same derivation the plan runner's draft gate uses), shared/brain_root.py.
  WRITES:   nothing itself, except the watch log (log_watch) and the counters fallback (record_counters).
  FAIL_POSTURE: loud. A missing notes folder, review-mark code or plan_lint stops with a message; nothing here
            guesses a path or falls back to the current folder.
"""
import datetime
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPTS)
# .claude/skills/autoplan -> plugin root. AUTOPLAN_PLUGIN_ROOT is for tests of a copy kept outside the plugin only.
PLUGIN = os.path.abspath(os.environ.get('AUTOPLAN_PLUGIN_ROOT') or os.path.join(SKILL_DIR, '..', '..', '..'))
REVIEW_MARK = os.path.join(PLUGIN, 'system', 'parts', 'review_mark.py')
PLAN_LINT_DIR = os.path.join(PLUGIN, 'system', 'tools')
RULE_SHEET = os.path.join(PLUGIN, 'system', 'tools', 'review_lane', 'rule_sheet.py')
RECORD = os.path.join(PLUGIN, 'system', 'tools', 'build_counters', 'record.py')
PLAN_QUEUE = os.path.join(PLUGIN, '.claude', 'skills', 'build', 'scripts', 'plan_queue.py')
PLAN_RUNNER = os.path.join(PLUGIN, '.claude', 'skills', 'build', 'scripts', 'build_run.sh')
LISTS = os.path.join(PLUGIN, 'system', 'hooks', 'lib', 'plan_speedbump', 'lists')
CANON = os.path.join(PLUGIN, 'canon')
REVIEW_LANE = os.path.join(PLUGIN, 'system', 'tools', 'review_lane')
COUNCIL = os.path.join(REVIEW_LANE, 'council.py')
RECORD_REVIEW = os.path.join(REVIEW_LANE, 'record_review.py')


def _review_lane_reviews_rel():
    """Where the review lane files its reports: read from the lane's own common.py (one copy), never re-typed."""
    try:
        spec = importlib.util.spec_from_file_location('review_lane_common', os.path.join(REVIEW_LANE, 'common.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.REVIEWS_REL
    except Exception as e:                       # noqa: BLE001 -- say it; every later read of a report stops
        raise SystemExit(f'STOP: could not read the review lane\'s report store from {REVIEW_LANE}/common.py ({e}).')


# Stores in the notes folder (scope G1). The reports' store is the review lane's; the run folders sit beside it
# [machine guess: the runs path; a canon-update item adds it to data-layout].
REVIEWS_REL = _review_lane_reviews_rel()
RUNS_REL = os.path.join(os.path.dirname(REVIEWS_REL), 'autoplan')
LEDGER_REL = 'debt-ledger.md'

BUILDER_VERSION = '0.2.0'     # this skill's own version, recorded on every plan it writes
STOP_WORD = 'PLANNING STOPPED'  # the step runner's forbid term: a run whose canon review did not pass never plans
WATCH_LOG = os.path.join(os.path.expanduser('~'), '.cache', 'lifehack', 'autoplan-gate.log')
GATE_CONF_ENV = 'LIFEHACK_AUTOPLAN_GATE'     # watch (default) | enforce; Round 2 is watch-only, nothing sets enforce


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def today():
    return datetime.date.today().isoformat()


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(path, obj):
    write(path, json.dumps(obj, indent=2, sort_keys=True) + '\n')


def notes_root(override=None):
    """The notes folder. Never guessed: brain_root answers, or --notes, or we stop (data-layout: no fallback)."""
    if override:
        return os.path.abspath(os.path.expanduser(override))
    sys.path.insert(0, os.path.join(PLUGIN, 'shared'))
    try:
        import brain_root
        root = brain_root.resolve_brain_root()[1]
    except Exception as e:                       # noqa: BLE001 -- say it, never fall back
        raise SystemExit(f'STOP: could not read the notes folder setting ({e}). Pass --notes.')
    if not root:
        raise SystemExit('STOP: the notes folder is not set (shared/brain_root.py --set "<folder>"), or pass --notes.')
    return root


def load_review_mark():
    """review_mark.py imported from its file (the ONE copy of the hash, the stamp read and the gate view)."""
    path = os.environ.get('AUTOPLAN_REVIEW_MARK') or REVIEW_MARK
    if not os.path.isfile(path):
        raise SystemExit(f'STOP: the review-mark code is not at {path}. Nothing was written.')
    spec = importlib.util.spec_from_file_location('review_mark', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_plan_lint():
    sys.path.insert(0, PLAN_LINT_DIR)
    import plan_lint
    return plan_lint


# ---------- the input: one drafted folder, or a family bundle ----------
def is_skill_folder(path):
    return os.path.isfile(os.path.join(path, 'SKILL.md'))


def resolve_input(path):
    """(kind, members, parent_frame). A skill folder is one member. A bundle is a folder with no SKILL.md whose
    direct sub-folders holding SKILL.md are the members, with an optional family frame.md at its top
    [machine guess: the bundle shape; /component-builder's hand-over names it]. Anything else: SystemExit."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isdir(path):
        raise SystemExit(f'STOP: not a folder: {path}')
    if is_skill_folder(path):
        return 'folder', [path], None
    members = sorted(os.path.join(path, d) for d in os.listdir(path)
                     if not d.startswith('.') and is_skill_folder(os.path.join(path, d)))
    if not members:
        raise SystemExit(f'STOP: {path} is neither a skill folder (no SKILL.md) nor a family bundle '
                         '(no sub-folder holds a SKILL.md).')
    frame = os.path.join(path, 'frame.md')
    return 'bundle', members, (frame if os.path.isfile(frame) else None)


def member_status(folder, rm=None, conform=True):
    """The gate's read-only view (CONTRACT.md 5.2) plus the stamp and the review record, for one member."""
    rm = rm or load_review_mark()
    g = rm.gate_status(folder, conform=conform)
    stamp = rm.read_stamp(folder) if hasattr(rm, 'read_stamp') else None
    review = rm.read_review(folder) if hasattr(rm, 'read_review') else None
    stamp = stamp[0] if isinstance(stamp, tuple) else stamp
    review = review[0] if isinstance(review, tuple) else review
    reviewed = not g['would_refuse']
    return {'folder': folder, 'name': os.path.basename(folder), 'reviewed': reviewed,
            'reason': None if reviewed else (g.get('reason') or 'unknown'),
            'current_hash': g.get('current_hash'), 'stamp': stamp, 'review': review,
            'warnings': g.get('warnings', [])}


def gate_mode():
    v = os.environ.get(GATE_CONF_ENV, 'watch').strip().lower()
    return 'enforce' if v == 'enforce' else 'watch'


def refusal_message(m):
    """Every refusal states why, what to do instead, and where the rule lives (CONTRACT.md 5.2)."""
    return (f"/autoplan would refuse {m['folder']}: it is not reviewed (reason: {m['reason']}).\n"
            "  Why: a plan is written only from a design that passed the canon review, so it is right the first "
            "time it meets reality (the frame: it \"runs the full canon review on the drafted skill folders before "
            "anything is built\").\n"
            "  Instead: nothing for you to do yet. Step 02 of this run sends it through the review lane "
            "(system/tools/review_lane/README.md, in a window that did not draft it); code writes `reviewed` only "
            "when the review passes and conform passes. A failed review stops planning with its findings; no plan "
            "is ever written for an unreviewed design.\n"
            "  Rule: system/templates/skill-template/CONTRACT.md sections 4-5, and this skill's frame.md.\n"
            "  WATCH-ONLY (Round 2): the input is not refused; the review runs first.")


def log_watch(event):
    """One JSON line per input examined (the log counts examined inputs beside would-be refusals)."""
    path = os.environ.get('AUTOPLAN_GATE_LOG') or WATCH_LOG
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(event, at=now()), sort_keys=True) + '\n')
    return path


# ---------- filing (R119: his own skills to the personal skills folder, everyone's to the plugin) ----------
def config_dir():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')


def is_within(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root + os.sep)


def filing_for(folder, override=None):
    """('everyone'|'me', destination, evidence). Code reads the folder's place: a drafted folder inside the plugin
    is everyone's; anywhere else is the person's own (the same rule conform's decisions.md check uses, SKF-4).
    `override` (from the hand-over's "who is it for?") wins and is recorded."""
    name = os.path.basename(folder.rstrip(os.sep))
    in_plugin = is_within(folder, PLUGIN)
    has_decisions = os.path.isfile(os.path.join(folder, 'decisions.md'))
    whose = override or ('everyone' if in_plugin else 'me')
    evidence = (f"override given: {override}" if override else
                f"folder is {'inside' if in_plugin else 'outside'} the plugin")
    if has_decisions == in_plugin:
        evidence += (' (FLAG: decisions.md is ' + ('present' if has_decisions else 'absent') +
                     ', which says the opposite; conform SKF-4)')
    dest = (os.path.join(PLUGIN, '.claude', 'skills', name) if whose == 'everyone'
            else os.path.join(config_dir(), 'skills', name))
    return whose, dest, evidence


def _installed_plugin_skill_roots():
    """[(plugin name, skills folder)] for each plugin Claude Code has INSTALLED: only the version recorded in
    installed_plugins.json loads, never every version left in the cache (K4). Unreadable record: []."""
    p = os.path.join(config_dir(), 'plugins', 'installed_plugins.json')
    try:
        data = json.loads(read(p))
    except (OSError, ValueError):
        return []
    out = []
    for key, rows in (data.get('plugins') or {}).items():
        for row in rows if isinstance(rows, list) else []:
            ip = (row or {}).get('installPath')
            if ip:
                for sub in ('.claude/skills', 'skills'):
                    out.append((key.split('@')[0], os.path.join(ip, sub)))
    return out


def plugin_name(root=None):
    try:
        return json.loads(read(os.path.join(root or PLUGIN, '.claude-plugin', 'plugin.json'))).get('name')
    except (OSError, ValueError):
        return None


def skill_roots():
    """Folders whose direct children load as skills: the personal skills folder, the plugin this skill runs from,
    the personal code folder's project skills, and the installed version of every OTHER plugin. The installed
    copy of THIS plugin is not a second copy: it is the released version of the same files, reached by the
    plugin's release, and it is tool-owned (never archived by a plan). AUTOPLAN_SKILL_ROOTS overrides (tests)."""
    env = os.environ.get('AUTOPLAN_SKILL_ROOTS')
    if env is not None:
        return [r for r in env.split(os.pathsep) if r]
    roots = [os.path.join(config_dir(), 'skills'), os.path.join(PLUGIN, '.claude', 'skills')]
    sys.path.insert(0, os.path.join(PLUGIN, 'shared'))
    try:
        import personal_code_root
        p = personal_code_root.resolve_personal_code_root()
        p = p[1] if isinstance(p, tuple) else p
        if p:
            roots.append(os.path.join(p, '.claude', 'skills'))
    except (ImportError, OSError, ValueError, TypeError, AttributeError, RuntimeError):   # no personal code folder is a normal install
        pass
    me = plugin_name()
    roots += [r for name, r in _installed_plugin_skill_roots() if name != me]
    seen, out = set(), []
    for r in roots:
        rr = os.path.realpath(r)
        if rr not in seen and os.path.isdir(rr):
            seen.add(rr)
            out.append(r)
    return out


def _front_name(skill_md):
    try:
        head = read(skill_md).split('\n---', 1)[0]
    except OSError:
        return None
    m = re.search(r'^(?:name|skill):\s*"?([A-Za-z0-9_.-]+)"?\s*$', head, re.M)
    return m.group(1) if m else None


def loadable_copies(name, roots=None):
    """Every folder under a skill root that would load as `name`: its folder is `name`, or its SKILL.md front
    matter names it. Only a real `SKILL.md` loads (a `SKILL.md.retired` does not)."""
    out = []
    for root in roots if roots is not None else skill_roots():
        if not os.path.isdir(root):
            continue
        for d in sorted(os.listdir(root)):
            sm = os.path.join(root, d, 'SKILL.md')
            if os.path.isfile(sm) and (d == name or _front_name(sm) == name):
                out.append(os.path.join(root, d))
    return out


HISTORY_DIRS = {'.git', 'archive', '__pycache__', 'node_modules', 'runs', 'records'}
HISTORY_FILES = ('.history.md', '.plan.md', '.pyc', '.bak', '.log', 'CHANGELOG.md', 'RETIRED.md')


def reader_roots():
    """Where a fixed-path reader of a skill can live: the plugin and the personal code folder [machine guess: the
    set; the notes folder's job lists and ~/.claude/settings.json are not searched yet, and the verdict says so].
    AUTOPLAN_READER_ROOTS overrides (tests)."""
    env = os.environ.get('AUTOPLAN_READER_ROOTS')
    if env is not None:
        return [r for r in env.split(os.pathsep) if r]
    roots = [PLUGIN]
    sys.path.insert(0, os.path.join(PLUGIN, 'shared'))
    try:
        import personal_code_root
        p = personal_code_root.resolve_personal_code_root()
        p = p[1] if isinstance(p, tuple) else p
        if p:
            roots.append(p)
    except (ImportError, OSError, ValueError, TypeError, AttributeError, RuntimeError):   # no personal code folder is a normal install
        pass
    return roots


def live_readers(old, roots=None):
    """Live files that name the path `old` (K13: on a path boundary, so `x/skill` does not match `x/skill-v2`);
    archives, history files, run records and the old folder itself are history, not readers."""
    old = os.path.abspath(old)
    forms = {old}
    home = os.path.expanduser('~')
    if old.startswith(home + os.sep):
        forms |= {'~' + old[len(home):], '$HOME' + old[len(home):], '${HOME}' + old[len(home):]}
    pat = re.compile('(?:' + '|'.join(re.escape(f) for f in sorted(forms, key=len, reverse=True)) + r')(?![\w.-])')
    hits = []
    for root in roots if roots is not None else reader_roots():
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in HISTORY_DIRS and not d.startswith('_retired')]
            rp = os.path.realpath(dp)
            if rp == os.path.realpath(old) or rp.startswith(os.path.realpath(old) + os.sep):
                dns[:] = []
                continue
            for fn in fns:
                if fn.endswith(HISTORY_FILES) or '.bak-' in fn:
                    continue
                p = os.path.join(dp, fn)
                try:
                    if os.path.getsize(p) > 5_000_000:
                        continue
                    with open(p, encoding='utf-8', errors='ignore') as fh:
                        if pat.search(fh.read()):
                            hits.append(p)
                except OSError:
                    continue
    return sorted(hits)


def tree_manifest(folder):
    """{relative path: sha256} for every regular file under folder (caches skipped): what an archive must hold."""
    import hashlib
    out = {}
    for dp, dns, fns in os.walk(folder):
        dns[:] = [d for d in dns if d != '__pycache__']
        for fn in fns:
            if fn.endswith('.pyc') or fn == '.archive-manifest.json':
                continue
            p = os.path.join(dp, fn)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            with open(p, 'rb') as f:
                out[os.path.relpath(p, folder).replace(os.sep, '/')] = hashlib.sha256(f.read()).hexdigest()
    return out


def git_info(path):
    """{'top', 'remote', 'branch'} for the repo holding path (or its nearest existing parent), or None."""
    p = os.path.abspath(path)
    while not os.path.exists(p) and os.path.dirname(p) != p:
        p = os.path.dirname(p)
    d = p if os.path.isdir(p) else os.path.dirname(p)

    def g(*args):
        r = subprocess.run(['git', '-C', d] + list(args), capture_output=True, text=True, timeout=15)
        return r.stdout.strip() if r.returncode == 0 else None
    top = g('rev-parse', '--show-toplevel')
    if not top:
        return None
    remote = re.sub(r'(?<=://)[^/@]+@', '', g('remote', 'get-url', 'origin') or '(no origin)')   # no credentials
    return {'top': top, 'remote': remote,
            'branch': g('branch', '--show-current') or '(detached)'}


def repo_line(where, plan_lint=None):
    """The card's `Repo:` value: the kind plan_lint derives from the operator's map (so the plan runner's draft
    gate agrees), plus what git itself says about the path, so the plan names repo, branch and who pushes."""
    pl = plan_lint or load_plan_lint()
    kind, _ = pl.derive_kind(where, pl.load_map())
    gi = git_info(os.path.expanduser(where.split(' · ')[0]))
    if gi:
        return f"{kind} (git: {gi['remote']}, branch {gi['branch']}; only the owner pushes)"
    return f"{kind} (not in a git repo)"


# ---------- the counters (scope G9): raw recording through build_counters/record.py ----------
def record_counters(record, run_dir, notes=None):
    """Append one event (`plan`) through record.py. If record.py refuses it for any reason, the record is kept in
    the run folder as pending and the refusal is returned, loud, never hidden."""
    args = [sys.executable, RECORD, 'add', '--json', json.dumps(record)]
    if os.environ.get('AUTOPLAN_COUNTERS_OUT'):
        args += ['--out', os.environ['AUTOPLAN_COUNTERS_OUT']]
    elif notes:
        args += ['--notes', notes]
    p = subprocess.run(args, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if p.returncode == 0:
        return True, out
    pending = os.path.join(run_dir, 'counters.pending.jsonl')
    with open(pending, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(record, refused=out, at=now()), sort_keys=True) + '\n')
    return False, f'{out} -> kept in {pending} until record.py accepts it'


def load_state(run_dir):
    p = os.path.join(run_dir, 'out', 'intake.json')
    if not os.path.isfile(p):
        raise SystemExit(f'STOP: no intake record at {p}; run scripts/intake.py first.')
    return json.loads(read(p))
