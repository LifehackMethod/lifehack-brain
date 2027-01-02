#!/usr/bin/env python3
"""rule_sheet.py -- the code-built rule sheet for a drafted skill folder, and the build's kind and review lane (scope G6, M9).

WHY: which canon lines govern a skill is found by code, not by a model's sense of relevance ("never write
'only where relevant' in a brief": relevance is decided once, by code, and written down). The sheet feeds the
council's roster (one reader per rulebook it touches), the grep reader's start, and the gap check's uncited list.

WHAT IT DOES (deterministic: same folder + same canon -> byte-identical output; no clock, no model):
  1. Terms. From `wiring.md` (the folder-wide cut) and, per step, from `prompts/<id>.md` plus the step's
     `card.json` fields: every `backticked` name (a path is cut to its last part), plus the shared parts a
     card's checks call (forbid -> forbidden_content.py, ...). A command-shape folder has one step, cut from
     SKILL.md. Terms shorter than 5 characters, placeholders (`<x>`, `{{X}}`) and flags (`--x`) are dropped.
  2. Lines. Every line of plugin canon (canon/*.md, canon/components/*.md; never *.history.md) that names a
     term as a whole word, case-insensitive: (file, line, text), cut per step.
  3. Kind and lane (M9, [machine guess] rule): a skill with its own PASSED review (stored file hashes) gets
     lane `difference` whatever its kind (G4: a reviewed folder that moved is re-read by difference). The kind is NEW when the folder names any term that no
     PASSED review's stored term list has (reviews/<skill>/<review_id>.rulesheet.json in the notes folder);
     otherwise KNOWN. Otherwise: new kind -> lane `full` (full
     council), known kind -> lane `difference`. The reason is
     recorded (the new terms). A person may overrule the label at the check-in; nobody sets it by hand.

USAGE:
  rule_sheet.py sheet FOLDER --out DIR [--canon DIR] [--also FILE ...] [--notes DIR | --no-history]
      writes DIR/rule-sheet.md and DIR/rule-sheet.json; prints one summary line.
  rule_sheet.py terms FOLDER            print the folder's terms, one per line.
  rule_sheet.py uncited DIR             DIR/uncited.md: sheet lines no DIR/*-report.md cites (within 3 lines).

EXIT: 0 done . 2 usage or unreadable folder.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

CHECK_PARTS = {'forbid': 'forbidden_content.py', 'require_sections': 'section_present.py',
               'order': 'order_lint.py', 'phase_gate': 'phase_gate.py'}
CARD_TERMS = ('card.json', 'stage_runner.py')
MIN_LEN = 5


def _tick_terms(text):
    out = set()
    for tick in re.findall(r'`([^`\n]+)`', text):
        t = tick.strip()
        if not t or t[0] in '<{-$' or t.startswith('{{'):
            continue
        t = t.split()[0].rstrip('/').rstrip('.,:;)(').split('/')[-1].rstrip('()')
        t = t.lower()
        if len(t) >= MIN_LEN and re.search(r'[a-z]', t) and not re.search(r'[<>{}*]', t):
            out.add(t)
    return out


def _stage_terms(stage):
    out = set()
    for k in (stage.get('checks') or {}):
        if k in CHECK_PARTS:
            out.add(CHECK_PARTS[k])
    for rel in list(stage.get('extra') or []) + list(stage.get('inputs') or []):
        base = str(rel).rstrip('/').split('/')[-1].lower()
        if len(base) >= MIN_LEN and not re.search(r'[<>{}*]', base):
            out.add(base)
    return out


def cuts(folder):
    """{cut name: sorted terms}. 'folder' = wiring.md (+ card terms); 'step <id>' per stage."""
    if not os.path.isdir(folder):
        raise SystemExit(f'not a folder: {folder}')
    res = {}
    wiring = os.path.join(folder, 'wiring.md')
    base = _tick_terms(common.read(wiring)) if os.path.isfile(wiring) else set()
    card_path = os.path.join(folder, 'card.json')
    if os.path.isfile(card_path):
        try:
            card = json.loads(common.read(card_path))
        except ValueError as e:
            raise SystemExit(f'card.json does not parse: {e}')
        base |= set(CARD_TERMS)
        res['folder'] = sorted(base)
        for st in card.get('stages') or []:
            sid = str(st.get('id', '?'))
            p = os.path.join(folder, 'prompts', sid + '.md')
            t = (_tick_terms(common.read(p)) if os.path.isfile(p) else set()) | _stage_terms(st)
            res['step ' + sid] = sorted(t)
    else:
        res['folder'] = sorted(base)
        sk = os.path.join(folder, 'SKILL.md')
        res['step command'] = sorted(_tick_terms(common.read(sk))) if os.path.isfile(sk) else []
    return res


def all_terms(cut_map):
    return sorted(set().union(*[set(v) for v in cut_map.values()]) if cut_map else set())


def canon_files(canon_dir, also=()):
    fs = glob.glob(os.path.join(canon_dir, '*.md')) + glob.glob(os.path.join(canon_dir, 'components', '*.md'))
    fs = [os.path.abspath(f) for f in fs if not f.endswith('.history.md')]
    fs += [os.path.abspath(a) for a in also if os.path.isfile(a)]
    return sorted(set(fs))


def _pattern(terms):
    if not terms:
        return None
    return re.compile('|'.join(r'(?<![\w.-])' + re.escape(t) + r'(?![\w-])' for t in sorted(terms, key=lambda x: (-len(x), x))),
                      re.I)


def canon_lines(files, terms):
    pat = _pattern(terms)
    hits = []
    if pat is None:
        return hits
    for f in files:
        with open(f, encoding='utf-8', errors='replace') as fh:
            for i, line in enumerate(fh, 1):
                if pat.search(line):
                    hits.append((f, i, line.rstrip('\n').strip()))
    return hits


def fingerprint(files):
    h = hashlib.sha256()
    for f in files:
        with open(f, 'rb') as fh:
            h.update(f.encode('utf-8') + b'\0' + hashlib.sha256(fh.read()).hexdigest().encode() + b'\n')
    return h.hexdigest()


def known_terms(notes):
    """Union of the term lists stored by PASSED reviews (record_review.py writes them)."""
    known = set()
    if not notes:
        return known, 0
    n = 0
    for p in sorted(glob.glob(os.path.join(notes, common.REVIEWS_REL, '*', '*.rulesheet.json'))):
        try:
            d = json.loads(common.read(p))
        except ValueError:
            continue
        if d.get('verdict') == 'pass':
            known |= set(d.get('terms') or [])
            n += 1
    return known, n


def passed_review(notes, folder):
    """(covered-file hashes, review_id) of the version of this skill last PASSED, else (None, None).
    The folder's own passing .review.json names it; else (no record, or a later fail) the newest passing
    sidecar in the notes folder, ordered by date and run number (r10 is after r2)."""
    if not notes:
        return None, None
    d = os.path.join(notes, common.REVIEWS_REL, os.path.basename(os.path.abspath(folder).rstrip('/')))
    passed = {}
    for p in glob.glob(os.path.join(d, '*.rulesheet.json')):
        try:
            j = json.loads(common.read(p))
        except ValueError:
            continue
        m = re.match(r'(\d{4}-\d{2}-\d{2})-.*-r(\d+)\.rulesheet\.json$', os.path.basename(p))
        if m and j.get('verdict') == 'pass' and j.get('files'):
            passed[os.path.basename(p)[:-len('.rulesheet.json')]] = ((m.group(1), int(m.group(2))), j)
    if not passed:
        return None, None
    try:
        rec = json.loads(common.read(os.path.join(folder, '.review.json')))
    except (OSError, ValueError):
        rec = {}
    rid = rec.get('review_id') if rec.get('verdict') == 'pass' else None
    if rid not in passed:
        rid = max(passed, key=lambda k: passed[k][0])
    j = passed[rid][1]
    return j['files'], j.get('review_id') or rid


def assign(terms, known, n_passed):
    new = sorted(set(terms) - known)
    if n_passed == 0:
        return 'new', 'full', f'no passed review exists yet, so every term is new ({len(terms)} terms)'
    if new:
        return 'new', 'full', (f'{len(new)} of {len(terms)} terms appear in no passed review: '
                               + ', '.join(new[:12]) + (' ...' if len(new) > 12 else ''))
    return 'known', 'difference', f'all {len(terms)} terms appear in passed reviews'


def build(folder, canon_dir=common.CANON, also=(), notes=None):
    cm = cuts(folder)
    files = canon_files(canon_dir, also)
    sections, touched = {}, set()
    for name, terms in cm.items():
        lines = canon_lines(files, terms)
        sections[name] = [{'file': f, 'line': i, 'text': t} for f, i, t in lines]
        touched |= {f for f, _, _ in lines}
    terms = all_terms(cm)
    known, n_passed = known_terms(notes)
    kind, lane, why = assign(terms, known, n_passed)
    base = passed_review(notes, folder)[1]
    if base and lane == 'full':
        lane, why = 'difference', f'this skill passed review {base}, so only what changed since is read again ({why})'
    return {
        'folder': os.path.abspath(folder), 'skill': os.path.basename(os.path.abspath(folder).rstrip('/')),
        'canon_files': files, 'canon_fingerprint': fingerprint(files),
        'cuts': cm, 'terms': terms, 'sections': sections,
        'rulebooks': sorted(touched),
        'kind': kind, 'lane': lane, 'why': why, 'passed_reviews_seen': n_passed,
    }


def render_md(sheet):
    out = [f'# Rule sheet: {sheet["skill"]}',
           f'- kind: {sheet["kind"]} . lane: {sheet["lane"]} . why: {sheet["why"]}',
           f'- canon fingerprint: {sheet["canon_fingerprint"]} ({len(sheet["canon_files"])} files)',
           f'- terms ({len(sheet["terms"])}): ' + ', '.join(sheet['terms']),
           f'- rulebooks touched ({len(sheet["rulebooks"])}): ' + ', '.join(os.path.basename(r) for r in sheet['rulebooks'])]
    for name, rows in sheet['sections'].items():
        out += ['', f'## {name}', 'terms: ' + (', '.join(sheet['cuts'][name]) or '(none)'), f'lines: {len(rows)}']
        out += [f'{r["file"]}:{r["line"]}: {r["text"]}' for r in rows]
    return '\n'.join(out) + '\n'


def uncited(run_dir):
    sheet = json.loads(common.read(os.path.join(run_dir, 'rule-sheet.json')))
    cited = {}
    for p in sorted(glob.glob(os.path.join(run_dir, '*-report.md'))):
        for f in common.parse_findings(p):
            if f['rule_file']:
                cited.setdefault(os.path.basename(f['rule_file']), set()).update(
                    range(f['rule_line'] - 3, f['rule_line'] + 4))
    seen, keep = set(), []
    for rows in sheet['sections'].values():
        for r in rows:
            k = (r['file'], r['line'])
            if k in seen:
                continue
            seen.add(k)
            if r['line'] not in cited.get(os.path.basename(r['file']), ()):
                keep.append(f'{r["file"]}:{r["line"]}: {r["text"]}')
    common.write(os.path.join(run_dir, 'uncited.md'), f'# Rule lines no report cited: {len(keep)}\n' + '\n'.join(keep) + '\n')
    return len(keep)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('sheet', 'terms', 'uncited'))
    ap.add_argument('path')
    ap.add_argument('--out')
    ap.add_argument('--canon', default=common.CANON)
    ap.add_argument('--also', nargs='*', default=[])
    ap.add_argument('--notes')
    ap.add_argument('--no-history', action='store_true', help='ignore past reviews (kind is then always new)')
    a = ap.parse_args(argv)
    if a.cmd == 'terms':
        print('\n'.join(all_terms(cuts(a.path))))
        return 0
    if a.cmd == 'uncited':
        n = uncited(a.path)
        print(f'{n} uncited lines -> {os.path.join(a.path, "uncited.md")}')
        return 0
    if not a.out:
        ap.error('sheet needs --out DIR')
    notes = None if a.no_history else common.notes_root(a.notes)
    sheet = build(a.path, a.canon, a.also, notes)
    common.write(os.path.join(a.out, 'rule-sheet.json'), json.dumps(sheet, indent=1, sort_keys=True) + '\n')
    common.write(os.path.join(a.out, 'rule-sheet.md'), render_md(sheet))
    n = sum(len(v) for v in sheet['sections'].values())
    print(f'{len(sheet["terms"])} terms, {n} lines, {len(sheet["rulebooks"])} rulebooks; kind {sheet["kind"]} -> lane {sheet["lane"]} -> {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
