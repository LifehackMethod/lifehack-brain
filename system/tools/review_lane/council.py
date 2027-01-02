#!/usr/bin/env python3
"""council.py -- the code half of the review council for a drafted skill folder (scope G6; README.md is the lead's run sheet).

WHY: the council's judgment is the models'; everything mechanical around it is code, so nothing depends on a model
counting, copying a hash or grouping 400 findings: the rule sheet, the roster, the briefs, proof of reading, the
uncited lines and the merge. Code only ADDS (readers, flags); it never drops a reader or passes a folder.

USAGE:
  council.py prepare FOLDER --run-dir DIR [--also-opus FILE ...] [--also FILE ...] [--past-answers FILE ...]
                     [--extra-canon-dir DIR ...] [--notes DIR]
      hashes the folder (review_mark.compute_hash) into DIR/RUN.json, builds the rule sheet, assigns kind and
      lane (M9), picks the roster (one reader per rulebook the sheet touches; lane `difference` keeps only the
      rulebooks touched by the cuts whose files changed since the last passed review), renders every brief into
      DIR/briefs/, writes DIR/LAUNCHES.json and DIR/RUNSHEET.md with the cost estimate.
  council.py proof DIR LAUNCH_ID (--transcript FILE | --agent-id ID) [--report FILE]
      proof of reading for one launch: report present, a FINDINGS section per rulebook, each HEADINGS block
      matches the real file (+-3 lines; front matter and code fences skipped), and read_coverage.py on the
      helper's tool record says the Read tool covered every line of every file (a shell command that also names
      a fully Read file does not undo that). --report checks a kept copy instead of the launch's report path.
      Exit 1 on any failure (a flag for the lead).
  council.py uncited DIR     DIR/uncited.md for the gap check (rule_sheet.py uncited).
  council.py id DIR LAUNCH_ID AGENT_ID
      writes one helper's ID on the run sheet (proof --agent-id does it too; record_cost.py also finds them).
  council.py merge DIR       DIR/merged-findings.md: every finding of every DIR/*-report.md, grouped by the folder
                             line it points at, reader ids kept, nothing dropped; bad quotes flagged.

EXIT: 0 ok . 1 a proof failure . 2 usage.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import rule_sheet  # noqa: E402

CORE_OPUS = ('canonical-principles-sop.md', 'v2-architecture-vision.md')   # autoplan step 3: the core books on Opus
START_TOKENS = 37000                                                       # measured start-up per helper (autoplan)


def _sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def _words(path):
    try:
        return len(common.read(path).split())
    except OSError:
        return 0


def changed_cuts(now, before, cut_names):
    changed = sorted(p for p in set(now) | set(before) if now.get(p) != before.get(p))
    cuts = set()
    for p in changed:
        if p == 'card.json':
            cuts |= set(cut_names)
        elif p.startswith('prompts/') and p.count('/') == 1:
            sid = p[len('prompts/'):-3]
            cuts.add('step ' + sid if 'step ' + sid in cut_names else 'folder')
        else:
            cuts.add('folder')
            if p == 'SKILL.md' and 'step command' in cut_names:
                cuts.add('step command')
    return changed, sorted(cuts)


def prepare(a):
    t0 = time.monotonic()
    folder = os.path.abspath(a.folder)
    rm, rm_path = common.load_review_mark(a.review_mark)
    review_hash = rm.compute_hash(folder)
    notes = common.notes_root(a.notes)
    os.makedirs(os.path.join(a.run_dir, 'briefs'), exist_ok=True)
    sheet = rule_sheet.build(folder, a.canon, a.also_opus + a.also, notes)
    common.write(os.path.join(a.run_dir, 'rule-sheet.json'), json.dumps(sheet, indent=1, sort_keys=True) + '\n')
    common.write(os.path.join(a.run_dir, 'rule-sheet.md'), rule_sheet.render_md(sheet))
    files, covered_src = common.covered_files(folder, rm)
    now = {p: _sha(os.path.join(folder, p)) for p in files}

    changed, note = [], ''
    rulebooks = list(sheet['rulebooks'])
    if sheet['lane'] == 'difference':
        before, base_id = rule_sheet.passed_review(notes, folder)
        if before is None:
            note = 'lane difference, but no stored file hashes from a passed review: the roster stays full (fail safe)'
        else:
            changed, cuts = changed_cuts(now, before, list(sheet['sections']))
            rulebooks = sorted({r['file'] for c in cuts for r in sheet['sections'].get(c, [])})
            note = f'difference from {base_id}: changed {changed or "nothing"}; cuts {cuts}'
    core = [os.path.abspath(os.path.join(a.canon, c)) for c in CORE_OPUS if os.path.isfile(os.path.join(a.canon, c))]
    for extra in core + a.also_opus + a.also:        # always-read: the core books, then the lead's own documents
        if os.path.abspath(extra) not in rulebooks:
            rulebooks.append(os.path.abspath(extra))

    run = {'skill': sheet['skill'], 'folder': folder, 'review_hash': review_hash, 'review_mark': rm_path,
           'kind': sheet['kind'], 'lane': sheet['lane'], 'why': sheet['why'], 'lane_note': note,
           'covered_files': files, 'covered_source': covered_src, 'file_hashes': now, 'changed': changed,
           'canon_fingerprint': sheet['canon_fingerprint'],
           'prepared_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'session': os.environ.get('CLAUDE_SESSION_ID', '')}
    run['code_seconds'] = {'prepare': round(time.monotonic() - t0, 2)}
    common.write(os.path.join(a.run_dir, 'RUN.json'), json.dumps(run, indent=1, sort_keys=True) + '\n')

    opus_names = set(CORE_OPUS) | {os.path.basename(x) for x in a.also_opus}
    opus = [r for r in rulebooks if os.path.basename(r) in opus_names]
    sonnet = [r for r in rulebooks if r not in opus]
    rd = os.path.abspath(a.run_dir)
    fl = '\n'.join(f'- {os.path.join(folder, p)}' for p in files)
    past = ', '.join(a.past_answers) if a.past_answers else 'none were given to this council (say so if you needed them)'
    canon_dirs = ', '.join([os.path.abspath(a.canon)] + [os.path.abspath(d) for d in a.extra_canon_dir])
    chg = (f'\nThis is a review by DIFFERENCE. Changed since the last passed review: {", ".join(changed)}. '
           'Read every file in full anyway; weight your findings toward the changed files.\n') if changed else ''
    subs = {'{SKILL}': sheet['skill'], '{FOLDER}': folder, '{FOLDER_FILES}': fl, '{LANE}': sheet['lane'],
            '{PAST_ANSWERS}': past, '{CANON_DIRS}': canon_dirs, '{RUN_DIR}': rd, '{CHANGED}': chg,
            '{SHEET_PATH}': os.path.join(rd, 'rule-sheet.md'), '{UNCITED_PATH}': os.path.join(rd, 'uncited.md'),
            '{MERGED_PATH}': os.path.join(rd, 'merged-findings.md'), '{ROSTER_PATH}': os.path.join(rd, 'LAUNCHES.json')}
    folder_words = sum(_words(os.path.join(folder, p)) for p in files)

    launches, rows = {}, []

    def add(lid, model, template, report, docs, wave, extra=None):
        s = dict(subs, **(extra or {}), **{'{REPORT_PATH}': os.path.join(rd, report)})
        text = common.read(os.path.join(common.BRIEFS, template))
        for k, v in s.items():
            text = text.replace(k, v)
        left = sorted(set(re.findall(r'\{[A-Z_]+\}', text)))
        if left:
            raise SystemExit(f'brief {template} has unfilled slots: {left}')
        bp = os.path.join(rd, 'briefs', lid + '.md')
        common.write(bp, text)
        est = START_TOKENS + int(1.35 * (folder_words + sum(_words(d) for d in docs)))
        launches[lid] = {'model': model, 'brief': bp, 'report': os.path.join(rd, report), 'files': docs, 'wave': wave,
                         'estimate_tokens': est}
        rows.append((wave, lid, model, report, est))

    for i, r in enumerate(opus, 1):
        add(f'o{i}', 'opus', 'READER-BRIEF.md', f'o{i}-report.md', [r], 'diverge', {'{RULEBOOK_PATH}': r})
    for i, r in enumerate(sonnet, 1):
        add(f's{i:02d}', 'sonnet', 'READER-BRIEF.md', f's{i:02d}-report.md', [r], 'diverge', {'{RULEBOOK_PATH}': r})
    add('grep', 'opus', 'GREP-BRIEF.md', 'grep-report.md', [], 'diverge')
    add('gk', 'opus', 'GATEKEEPER-BRIEF.md', 'gk-gatekeeper.md', [], 'optional (adds readers only)')
    add('gap', 'opus', 'GAP-BRIEF.md', 'gap-report.md', [], 'after diverge + uncited')
    add('xc', 'opus', 'CROSSCHECK-BRIEF.md', 'COUNCIL.md', [], 'after merge')
    common.write(os.path.join(rd, 'LAUNCHES.json'), json.dumps(launches, indent=1, sort_keys=True) + '\n')

    total = sum(r[4] for r in rows if r[1] != 'gk')
    sheet_lines = sum(len(v) for v in sheet['sections'].values())
    out = [f'# Run sheet: review of {sheet["skill"]}',
           f'- folder: `{folder}`', f'- review_hash at prepare: `{review_hash}` (RUN.json; record_review.py refuses if the folder moves)',
           f'- kind: {sheet["kind"]} -> lane: {sheet["lane"]} (M9, code): {sheet["why"]}']
    if note:
        out.append(f'- lane note: {note}')
    out += [f'- rule sheet: {len(sheet["terms"])} terms, {sheet_lines} lines, {len(sheet["rulebooks"])} rulebooks touched',
            f'- council: {len(opus)} Opus + {len(sonnet)} Sonnet readers, grep (Opus), gap (Opus), cross-check (Opus)',
            f'- size before fan-out: about {total:,} tokens of context (37k start-up + words x 1.35 each; context, not the bill)',
            '', '| wave | launch | model | report | est. tokens | sub-agent ID |', '|---|---|---|---|---|---|']
    out += [f'| {w} | {lid} | {m} | {rep} | {e:,} | ____ |' for w, lid, m, rep, e in rows]
    common.write(os.path.join(rd, 'RUNSHEET.md'), '\n'.join(out) + '\n')
    print(f'{sheet["skill"]}: kind {sheet["kind"]}, lane {sheet["lane"]}; {len(opus)} Opus + {len(sonnet)} Sonnet readers; '
          f'~{total:,} tokens; hash {review_hash[:12]}; run sheet {os.path.join(rd, "RUNSHEET.md")}')
    return 0


# ---------- proof of reading ----------
def real_headings(path):
    out, fence, lines = [], False, common.read(path).split('\n')
    start = 0
    if lines and lines[0].strip() == '---':
        for j in range(1, len(lines)):
            if lines[j].strip() == '---':
                start = j + 1
                break
    for i in range(start, len(lines)):
        l = lines[i]
        if l.lstrip().startswith('```'):
            fence = not fence
            continue
        m = re.match(r'#{1,6} +(.+?)\s*#*\s*$', l)
        if m and not fence:
            out.append((i + 1, m.group(1).strip()))
    return out


def heading_block(report_text, name):
    m = re.search(r'^HEADINGS +' + re.escape(name) + r'\s*$\n((?:L\d+:.*\n?)+)', report_text, re.M)
    if not m:
        return None
    return [(int(x.group(1)), x.group(2).strip()) for x in re.finditer(r'^L(\d+):\s*(.*)$', m.group(1), re.M)]


def norm(s):
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s.lower()).split())


def path_labels(path):
    """Every way a report may name this file: its path and each shorter tail of it, longest first."""
    parts = path.replace(os.sep, '/').split('/')
    return ['/'.join(parts[i:]) for i in range(len(parts)) if parts[i]]


def check_headings(path, report_text, drift=3):
    got = next((b for b in (heading_block(report_text, n) for n in path_labels(path)) if b is not None), None)
    if got is None:
        return [f'no HEADINGS block for {os.path.basename(path)}']
    miss = []
    for n, h in real_headings(path):
        if not any(abs(n - gn) <= drift and (norm(h) == norm(gh) or norm(h) in norm(gh) or norm(gh) in norm(h)) for gn, gh in got):
            miss.append(f'L{n}: {h}')
    return [f'{os.path.basename(path)}: {len(miss)} headings missing: ' + '; '.join(miss[:8])] if miss else []


def coverage_failure(returncode, output):
    """What in read_coverage.py's output is a real failure; '' when every file was Read in full.
    WHY: it also prints PARTIAL for a file with every line Read whose name a shell command mentions (a report
    written by heredoc, a grep). Lines opened == total means nothing was skipped, so only that case is let go.
    Anything else it could not count, and any exit this code does not understand, stays a failure."""
    if returncode == 0:
        return ''
    lines = output.strip().split('\n')
    short = [m for m in (re.match(r'PARTIAL (\d+)/(\d+) ', l) for l in lines) if m and m[1] != m[2]]
    uncounted = [l for l in lines if l.startswith(('GONE FROM DISK', 'NOT COUNTABLE'))]
    finished = returncode == 1 and lines[-1].startswith('EXAMINED ')
    if finished and not short and not uncounted:
        return ''
    return output.strip() or f'stopped without a result (exit {returncode})'


def proof(a):
    if a.agent_id:
        common.record_agent(a.run_dir, a.launch, a.agent_id)
    launches = json.loads(common.read(os.path.join(a.run_dir, 'LAUNCHES.json')))
    run = json.loads(common.read(os.path.join(a.run_dir, 'RUN.json')))
    L = launches[a.launch]
    bad = []
    report = a.report or L['report']
    if not os.path.isfile(report):
        bad.append('no report file')
    else:
        text = common.read(report)
        for d in L['files']:
            if not re.search(r'^#+ *FINDINGS.*' + re.escape(os.path.basename(d)), text, re.M):
                bad.append(f'no FINDINGS section for {os.path.basename(d)}')
        if L['files']:                                    # rulebook readers list headings of everything they read
            for f in L['files'] + [os.path.join(run['folder'], p) for p in run['covered_files'] if p.endswith('.md')]:
                if real_headings(f):
                    bad += check_headings(f, text)
    rec = a.transcript or (common.find_transcript(a.agent_id) if a.agent_id else None)
    if not rec:
        bad.append('no tool record (transcript not found): coverage unproven')
    else:
        docs = L['files'] + [os.path.join(run['folder'], p) for p in run['covered_files']]
        p = subprocess.run([sys.executable, common.READ_COVERAGE, rec] + docs, capture_output=True, text=True)
        failure = coverage_failure(p.returncode, p.stdout)
        if failure:
            bad.append('read_coverage: ' + failure + ('\n' + p.stderr.strip() if p.stderr.strip() else ''))
    print(('FAIL ' if bad else 'PASS ') + a.launch)
    for b in bad:
        print('   ' + b.replace('\n', '\n   '))
    return 1 if bad else 0


# ---------- merge ----------
def merge(run_dir):
    t0 = time.monotonic()
    run = json.loads(common.read(os.path.join(run_dir, 'RUN.json')))
    reports = sorted(p for p in os.listdir(run_dir) if p.endswith('-report.md'))
    found, empty = [], []
    for name in reports:
        rid = name[:-len('-report.md')]
        fs = common.parse_findings(os.path.join(run_dir, name))
        if not fs:
            empty.append(rid)
        for f in fs:
            f['reader'] = rid
            f['flags'] = _flags(f, run['folder'])
            found.append(f)
    found.sort(key=lambda f: (f['where'], f['rule_file'], f['rule_line'], f['reader'], f['id']))
    out = [f'# Merged findings: {len(found)} from {len(reports)} reports',
           'Grades: ' + ', '.join(f'{g} {sum(f["severity"] == g for f in found)}' for g in ('HIGH', 'MEDIUM', 'LOW')),
           'Reports with no parsed finding (open them; the shape may be off): ' + (', '.join(empty) or 'none')]
    last = None
    for f in found:
        if f['where'] != last:
            last = f['where']
            out += ['', f'## Folder {last}' if last else '## No folder line given']
        out += ['', f'### {f["reader"]} {f["id"]}' + (f'  [FLAG: {"; ".join(f["flags"])}]' if f['flags'] else ''), f['raw']]
    common.write(os.path.join(run_dir, 'merged-findings.md'), '\n'.join(out) + '\n')
    run.setdefault('code_seconds', {})['merge'] = round(time.monotonic() - t0, 2)
    common.write(os.path.join(run_dir, 'RUN.json'), json.dumps(run, indent=1, sort_keys=True) + '\n')
    print(f'{len(found)} findings, {sum(bool(f["flags"]) for f in found)} flagged, {len(empty)} reports with none')
    return 0


def _flags(f, folder):
    out = [f'missing {k}' for k in ('severity', 'quote', 'rule', 'why') if not f[k]]
    m = re.match(r'(.+?):L?(\d+)', f['where'])
    if f['quote'] and m:
        p = os.path.join(folder, m.group(1).strip('` '))
        q = norm(f['quote'].strip('"'))
        if not os.path.isfile(p):
            out.append('folder file not found')
        elif q and q not in norm(common.read(p)):
            out.append('folder quote not found in that file')
    if f['rule'] and f['rule_file']:
        path = os.path.expanduser(f['rule_file'])
        if not os.path.isfile(path):
            out.append('rule file not found')
        else:
            lines = common.read(path).split('\n')
            near = ' '.join(lines[max(f['rule_line'] - 4, 0):f['rule_line'] + 3])
            if norm(f['rule'].strip('"')) not in norm(near):
                out.append('rule quote not at cited line (+-3)')
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('prepare')
    p.add_argument('folder')
    p.add_argument('--run-dir', required=True)
    p.add_argument('--also-opus', nargs='*', default=[])
    p.add_argument('--also', nargs='*', default=[])
    p.add_argument('--past-answers', nargs='*', default=[])
    p.add_argument('--extra-canon-dir', nargs='*', default=[])
    p.add_argument('--canon', default=common.CANON)
    p.add_argument('--notes')
    p.add_argument('--review-mark')
    q = sp.add_parser('proof')
    q.add_argument('run_dir')
    q.add_argument('launch')
    q.add_argument('--transcript')
    q.add_argument('--agent-id')
    q.add_argument('--report')
    q = sp.add_parser('id')
    q.add_argument('run_dir')
    q.add_argument('launch')
    q.add_argument('agent_id')
    for name in ('uncited', 'merge'):
        sp.add_parser(name).add_argument('run_dir')
    a = ap.parse_args(argv)
    if a.cmd == 'prepare':
        return prepare(a)
    if a.cmd == 'proof':
        return proof(a)
    if a.cmd == 'id':
        common.record_agent(a.run_dir, a.launch, a.agent_id)
        return 0
    if a.cmd == 'uncited':
        n = rule_sheet.uncited(a.run_dir)
        print(f'{n} uncited lines -> {os.path.join(a.run_dir, "uncited.md")}')
        return 0
    return merge(a.run_dir)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
