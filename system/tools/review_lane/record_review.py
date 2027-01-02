#!/usr/bin/env python3
"""record_review.py -- the one writer of `.review.json` (CONTRACT.md §3.2, §4): files a finished council report.

WHY: no model's word makes a folder reviewed. The council writes a report; this code checks that the folder is
still the folder the council read (its review_hash), derives the verdict from the kept findings, stores the
full report in the notes folder, writes the in-folder record, and only on a pass asks the stamp code
(`system/parts/review_mark.py reviewed <folder>`) to promote. It never writes `.stamp.json` or a status itself;
the stamp code re-checks the record, the hash and conform before it writes `reviewed`.

WHAT IT DOES, in order; a refusal writes nothing:
  1. current = review_mark.compute_hash(folder). RUN.json (written by council.py prepare at review start) holds
     the hash the council read. current != that hash -> REFUSE (exit 3): the folder moved during the review.
     A `REVIEW_HASH:` line in the report, if present, must also equal current.
  2. Verdict: the report's first line `VERDICT: pass|fail`. Code re-derives it from `## KEPT`: any HIGH, or no
     KEPT section at all, is fail. The stricter of the two wins.
  3. review_id = <UTC date>-<skill>-r<n>, n one past the highest already filed for that skill.
  4. Writes <notes>/<reviews store>/<skill>/<review_id>.md (code header + the report,
     verbatim) and <review_id>.rulesheet.json (verdict, terms, per-file hashes: the base for the kind/lane rule
     and the next review by difference).
  5. Writes <folder>/.review.json (review_id, review_hash, verdict, lane, reviewed_at), validated against
     schema/review.schema.json's rules first.
  6. Pass only: runs `python3 <review_mark.py> reviewed <folder>` and reports its exit code. Fail: never calls it.

USAGE: record_review.py FOLDER --report COUNCIL.md --run-dir DIR [--notes DIR] [--review-mark FILE]
EXIT: 0 recorded (and, on pass, promoted) . 2 bad input . 3 refused: hash no longer matches .
      4 recorded, but the stamp code refused or failed to promote (its words are printed).
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

SCHEMA = os.path.join(common.PLUGIN, 'system', 'templates', 'skill-template', 'schema', 'review.schema.json')
HEX64 = re.compile(r'^[0-9a-f]{64}$')


def validate_record(rec, schema_path=SCHEMA):
    """The schema's own rules, checked without a jsonschema library (stdlib only)."""
    s = json.loads(common.read(schema_path))
    errs = []
    if set(rec) - set(s['properties']):
        errs.append(f'extra keys {sorted(set(rec) - set(s["properties"]))}')
    for k in s['required']:
        if k not in rec:
            errs.append(f'missing {k}')
    for k, rule in s['properties'].items():
        if k not in rec:
            continue
        v = rec[k]
        if 'enum' in rule and v not in rule['enum']:
            errs.append(f'{k}={v!r} not in {rule["enum"]}')
        if 'pattern' in rule and not (isinstance(v, str) and re.search(rule['pattern'], v)):
            errs.append(f'{k}={v!r} does not match {rule["pattern"]}')
    return errs


def parse_verdict(text):
    first = text.lstrip('\ufeff').split('\n', 1)[0].strip()
    m = re.fullmatch(r'VERDICT:\s*(pass|fail)', first, re.I)
    stated = m.group(1).lower() if m else None
    grades, has_kept = common.kept_grades(text)
    derived = 'fail' if (grades['HIGH'] or not has_kept) else 'pass'
    final = 'fail' if 'fail' in (stated, derived) else 'pass'
    hm = re.search(r'^REVIEW_HASH:\s*([0-9a-f]{64})\s*$', text, re.M)
    return stated, derived, final, grades, has_kept, (hm.group(1) if hm else None)


def next_review_id(rdir, skill, today):
    n = 0
    if os.path.isdir(rdir):
        for f in os.listdir(rdir):   # empty-ok: no past review for this skill means this one is run 1
            m = re.match(r'^\d{4}-\d{2}-\d{2}-' + re.escape(skill) + r'-r(\d+)\.md$', f)
            if m:
                n = max(n, int(m.group(1)))
    return f'{today}-{skill}-r{n + 1}'


def count(folder, run, review_id, grades, run_dir, notes):
    """The build counters' rows for this review (measurement only; log_event never raises). Token and model
    time stay in record_cost.py's row, joined by review_id; the code steps' own seconds are counted here."""
    c = common.counters()
    tags = {'builder_release': c.release_of(folder), 'skill_kind': common.kind_label(run),
            'review_lane': common.lane_label(run), 'review_id': review_id, 'notes': notes}
    for step, seconds in sorted((run.get('code_seconds') or {}).items(), reverse=True):     # prepare, merge
        c.log_event(run['skill'], step, wall_time_s=seconds, tokens={'input': 0, 'output': 0, 'cache': 0}, **tags)
    try:
        sheet = json.loads(common.read(os.path.join(run_dir, 'rule-sheet.json')))
        examined = sum(len(v) for v in sheet['sections'].values())
    except (OSError, ValueError, KeyError):
        examined = 0
    c.log_event(run['skill'], 'review', review_findings={'high': grades['HIGH'], 'other': grades['MEDIUM'] + grades['LOW'],
                                                         'examined': examined}, **tags)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--report', required=True)
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--notes')
    ap.add_argument('--review-mark')
    a = ap.parse_args(argv)

    folder = os.path.abspath(a.folder)
    if not os.path.isdir(folder) or not os.path.isfile(a.report):
        print(f'REFUSED: folder or report missing ({folder}, {a.report}). Nothing written.')
        return 2
    rm, rm_path = common.load_review_mark(a.review_mark)
    run = json.loads(common.read(os.path.join(a.run_dir, 'RUN.json')))
    skill = os.path.basename(folder)
    if not re.fullmatch(r'[a-z0-9-]+', skill):
        print(f'REFUSED: folder name {skill!r} cannot make a review_id ([a-z0-9-]+). Nothing written.')
        return 2
    if os.path.abspath(run['folder']) != folder:
        print(f'REFUSED: this council reviewed {run["folder"]}, not {folder}. Nothing written.')
        return 2

    current = rm.compute_hash(folder)
    if current != run['review_hash']:
        print(f'REFUSED: hash mismatch. The council read {run["review_hash"]}; the folder is now {current}. '
              'It changed during the review: run the review again (by difference). Nothing written.')
        return 3
    text = common.read(a.report)
    stated, derived, verdict, grades, has_kept, rep_hash = parse_verdict(text)
    if stated is None:
        print('REFUSED: the report\'s first line is not "VERDICT: pass" or "VERDICT: fail" '
              '(CROSSCHECK-BRIEF.md, Report shape). Nothing written.')
        return 2
    if rep_hash and rep_hash != current:
        print(f'REFUSED: hash mismatch. The report names {rep_hash}; the folder is {current}. Nothing written.')
        return 3

    now = datetime.datetime.now(datetime.timezone.utc)
    notes = common.notes_root(a.notes)
    rdir = os.path.join(notes, common.REVIEWS_REL, skill)
    review_id = next_review_id(rdir, skill, now.strftime('%Y-%m-%d'))
    reviewed_at = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    lane = run['lane'] if common.lane_label(run) != 'unassigned' else 'full'
    rec = {'review_id': review_id, 'review_hash': current, 'verdict': verdict, 'lane': lane, 'reviewed_at': reviewed_at}
    errs = validate_record(rec)
    if errs:
        print('REFUSED: the record would not meet review.schema.json: ' + '; '.join(errs) + '. Nothing written.')
        return 2

    note = '' if stated == derived else f' (the report said {stated}; code derived {derived} from KEPT; the stricter wins)'
    header = '\n'.join([
        f'<!-- filed by record_review.py; code-written header, the council report follows verbatim -->',
        f'# Review {review_id}', '',
        f'- skill: {skill}', f'- folder: {folder}', f'- review_hash: {current}',
        f'- verdict: {verdict}{note}', f'- kept: HIGH {grades["HIGH"]}, MEDIUM {grades["MEDIUM"]}, LOW {grades["LOW"]}'
        + ('' if has_kept else ' (no KEPT section: counted as fail)'),
        f'- kind: {run.get("kind")} . lane: {lane} . why: {run.get("why")}',
        f'- run dir: {os.path.abspath(a.run_dir)}', f'- reviewed_at: {reviewed_at}', '', '---', ''])
    sheet_path = os.path.join(a.run_dir, 'rule-sheet.json')
    terms = json.loads(common.read(sheet_path)).get('terms', []) if os.path.isfile(sheet_path) else []
    side = {'review_id': review_id, 'skill': skill, 'verdict': verdict, 'review_hash': current, 'lane': lane,
            'kind': run.get('kind'), 'terms': terms, 'files': run.get('file_hashes', {}), 'reviewed_at': reviewed_at}
    common.write(os.path.join(rdir, review_id + '.md'), header + text)
    common.write(os.path.join(rdir, review_id + '.rulesheet.json'), json.dumps(side, indent=1, sort_keys=True) + '\n')
    if rm.compute_hash(folder) != current:                       # moved while we were writing: leave no record
        print(f'REFUSED: the folder changed while filing. Report kept at {rdir}; no .review.json written.')
        return 3
    common.write(os.path.join(folder, '.review.json'), json.dumps(rec, indent=2) + '\n')
    print(f'RECORDED {review_id}: verdict {verdict}{note}; report {os.path.join(rdir, review_id + ".md")}')
    count(folder, run, review_id, grades, a.run_dir, notes)

    if verdict != 'pass':
        print('NOT PROMOTED: the verdict is fail, so the stamp code is not called; the folder stays drafted.')
        return 0
    p = subprocess.run([sys.executable, rm_path, 'reviewed', folder], capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    print(f'review_mark.py reviewed -> exit {p.returncode}' + (f': {out}' if out else ''))
    return 0 if p.returncode == 0 else 4


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
