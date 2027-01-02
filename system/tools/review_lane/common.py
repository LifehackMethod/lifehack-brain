"""common.py -- paths and small helpers shared by the review lane (CONTRACT.md §3.2, scope G6). No model calls.

WHY one file: the plugin root, the notes folder, the review-mark import and the findings parser are used by
rule_sheet.py, council.py, record_review.py and record_cost.py; one copy, imported, never re-typed.
"""
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))      # system/tools/review_lane -> plugin root
CANON = os.path.join(PLUGIN, 'canon')
BRIEFS = os.path.join(HERE, 'briefs')
REVIEW_MARK = os.path.join(PLUGIN, 'system', 'parts', 'review_mark.py')
READ_COVERAGE = os.path.join(PLUGIN, 'shared', 'tools', 'read_coverage.py')
BRAIN_ROOT = os.path.join(PLUGIN, 'shared', 'brain_root.py')

# Stores in the notes folder (scope G1). Each is a setting: a path relative to the notes folder, or absolute.
# Unset or empty means the default here [machine guess: the default paths].
#   LIFEHACK_SKILL_REVIEWS  where reviews are filed   (default state/skill-builds/reviews)
#   LIFEHACK_REVIEW_COSTS   the review cost records   (default state/skill-builds/review-costs.jsonl)
REVIEWS_REL = (os.environ.get('LIFEHACK_SKILL_REVIEWS') or 'state/skill-builds/reviews').rstrip('/')
COSTS_REL = os.environ.get('LIFEHACK_REVIEW_COSTS') or 'state/skill-builds/review-costs.jsonl'


def notes_root(override=None):
    """The notes folder. Never guessed: brain_root.py answers or we stop (data-layout: no fallback)."""
    if override:
        return override
    p = subprocess.run([sys.executable, BRAIN_ROOT, '--quiet'], capture_output=True, text=True)
    if p.returncode or not p.stdout.strip():
        raise SystemExit('STOP: the notes folder is not set (shared/brain_root.py --quiet said nothing). '
                         'Set it with brain_root.py --set, or pass --notes.')
    return p.stdout.strip()


def load_review_mark(path=None):
    """Import review_mark.py (piece a) from its file. Interface used: compute_hash(folder) -> 64 hex."""
    path = path or os.environ.get('REVIEW_LANE_REVIEW_MARK') or REVIEW_MARK
    if not os.path.isfile(path):
        raise SystemExit(f'STOP: the review-mark code is not at {path} (piece a). Nothing was written.')
    spec = importlib.util.spec_from_file_location('review_mark', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, 'compute_hash'):
        raise SystemExit(f'STOP: {path} has no compute_hash(folder). Nothing was written.')
    return mod, path


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)


def find_transcript(agent_id, root=None):
    """The sub-agent's JSONL record (same glob the canon-front-door counters use). None unless exactly one."""
    import glob
    root = root or os.path.expanduser('~/.claude/projects')
    hits = glob.glob(os.path.join(root, '*', '*', 'subagents', '**', f'agent-{agent_id}.jsonl'), recursive=True)
    return hits[0] if len(hits) == 1 else None


def covered_files(folder, rm=None):
    """The covered file list, from review_mark.covered() when piece (a) exposes it (one copy, never re-typed).
    Without it: every regular file in the folder outside dot-paths, references/ and tests/, said out loud."""
    if rm is not None:
        for name in ('covered', 'covered_files'):
            if hasattr(rm, name):
                return list(getattr(rm, name)(folder)), f'review_mark.{name}'
    out = []
    for dp, dns, fns in os.walk(folder):
        dns[:] = sorted(d for d in dns if not d.startswith('.') and d not in ('__pycache__', 'references', 'tests'))
        rel = os.path.relpath(dp, folder)
        for f in sorted(fns):
            if f.startswith('.') or f.endswith('.pyc') or f in ('decisions.md', 'CHANGELOG.md'):
                continue
            out.append(f if rel == '.' else rel.replace(os.sep, '/') + '/' + f)
    return sorted(out), 'fallback walk (review_mark exposes no covered())'


# ---------- helper IDs and the shared labels ----------
def lane_label(run):
    return run.get('lane') if run.get('lane') in ('full', 'difference') else 'unassigned'


def kind_label(run):
    return run.get('kind') if run.get('kind') in ('new', 'known') else 'unassigned'


def counters():
    """The build counters module (the one release-label form and the one event call)."""
    path = os.path.join(os.path.dirname(HERE), 'build_counters', 'record.py')
    spec = importlib.util.spec_from_file_location('build_counters_record', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_agent(run_dir, launch, agent_id):
    """Put one helper's ID on RUNSHEET.md (its empty slot, else a line under it). Repeat-safe."""
    aid = re.sub(r'^agent-', '', agent_id.strip('` '))
    path = os.path.join(run_dir, 'RUNSHEET.md')
    if not os.path.isfile(path) or not re.fullmatch(r'[0-9a-z]{6,}', aid):
        return
    text = read(path)
    if aid in text:
        return
    slot = re.compile(r'^(\|[^|\n]*\| ' + re.escape(launch) + r' \|.*\| )____( \|)$', re.M)
    text, n = slot.subn(lambda m: m.group(1) + aid + m.group(2), text, count=1)
    if not n:
        text += f'- agent id (written by code): {launch} {aid}\n'
    write(path, text)


def discover_agents(run_dir, launches, root=None, since=0.0):
    """[(launch, agent id)] for every helper whose FIRST message names a brief of this run: the helpers'
    own records, so an ID the lead forgot to write down is still counted. A retry brief `<id>b.md` counts."""
    import glob
    import json
    root = root or os.path.expanduser('~/.claude/projects')
    dirs = {os.path.abspath(run_dir), os.path.realpath(run_dir)}
    want = re.compile('(?:' + '|'.join(re.escape(d) for d in sorted(dirs)) + r')/briefs/([A-Za-z0-9]+)\.md')
    out = []
    for p in sorted(glob.glob(os.path.join(root, '*', '*', 'subagents', '**', 'agent-*.jsonl'), recursive=True)):
        try:
            if os.path.getmtime(p) < since:
                continue
            with open(p, encoding='utf-8', errors='replace') as f:
                first = json.loads(f.readline())
            content = first['message']['content']
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not isinstance(content, str):
            content = ' '.join(c.get('text', '') for c in content if isinstance(c, dict))
        m = want.search(content)
        if m and (m.group(1) in launches or m.group(1).rstrip('b') in launches):
            out.append((m.group(1), os.path.basename(p)[len('agent-'):-len('.jsonl')]))
    return out


# ---------- findings (the shape every brief asks for) ----------
def parse_findings(path):
    """One dict per '### F...' block of a reader report (the phaseG shape, reused)."""
    out = []
    text = read(path)
    for m in re.finditer(r'^### *(F\S*)[^\n]*\n(.*?)(?=^##|\Z)', text, re.M | re.S):
        body = m.group(2)

        def field(name):
            f = re.search(r'^- *\**' + name + r'\**[^:\n]*:\s*(.*)$', body, re.M)
            return f.group(1).strip() if f else ''

        where = re.search(r'^- *\**(?:Folder|Scope)\** *\(([^)]*)\):\s*(.*)$', body, re.M)
        rule = re.search(r'^- *\**Rule\** *\((.+?):(\d+)[^)]*\):\s*(.*)$', body, re.M)
        out.append({'id': m.group(1), 'severity': field('Severity').upper().split(' ')[0] if field('Severity') else '',
                    'meaning': field('Changes meaning'),
                    'where': where.group(1).strip() if where else '',
                    'quote': where.group(2).strip() if where else '',
                    'rule_file': rule.group(1).strip('` ') if rule else '',
                    'rule_line': int(rule.group(2)) if rule else 0,
                    'rule': rule.group(3).strip() if rule else '',
                    'why': field('Why'), 'raw': body.strip()})
    return out


KEPT = re.compile(r'^\s*-\s*K\d+\s*[·|]\s*(HIGH|MEDIUM|LOW)\b', re.M)


def kept_grades(report_text):
    """Counts of kept fixes by grade from a council report's `## KEPT` section."""
    m = re.search(r'^## KEPT\s*$(.*?)(?=^## |\Z)', report_text, re.M | re.S)
    counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
    if m:
        for g in KEPT.findall(m.group(1)):
            counts[g] += 1
    return counts, bool(m)
