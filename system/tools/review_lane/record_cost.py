#!/usr/bin/env python3
"""record_cost.py -- the cost and findings recorder for one review (scope G9: raw recording only; the Round 2 baseline).

WHY: cost alone never picks a review lane ("better over cheaper"), but a cheaper lane can only replace the full
council if both its cost and its catch are measured on the same footing. Counting is code's job: tokens from the
helpers' own records, time from their timestamps, findings by grade from the files. No model counts anything.

WHAT IT RECORDS (one JSON line appended per review, tagged {builder_release, skill_kind, review_lane}):
  tokens (input, cache write, cache read, output, total; and per model) summed over every launch's transcript,
  one API turn counted once (same message id -> the fullest usage); wall seconds (first to last timestamp over
  all launches) and summed agent seconds; raw findings by grade (merged-findings.md) and kept fixes by grade
  (the council report's KEPT); the examined count beside the found count (rule-sheet lines, rulebooks, readers).
  A launch whose record is missing is listed as unmeasured, never guessed; one that ran (its report is there) also
  sets cost_complete false and warns. Helpers are found by code from their own records (first message names a
  brief of this run), added to the ones written on the run sheet, and written back onto it.

USAGE: record_cost.py --run-dir DIR [--review-id ID] [--report COUNCIL.md] [--ids FILE]
                      [--builder-release X] [--out FILE] [--notes DIR] [--transcripts-root DIR]
  Agent IDs come from the run sheet's `sub-agent ID` column (RUNSHEET.md), or from --ids (lines `<launch> <agent id>`).
EXIT: 0 appended . 2 usage.
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

KEYS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')


def ids_from(run_dir, ids_file=None):
    """[(launch, agent id)] written down: --ids alone, else the run sheet's slots and code-written lines."""
    if ids_file:
        return [(p[0], p[1]) for p in (l.split() for l in common.read(ids_file).split('\n')) if len(p) >= 2]
    out = []
    for l in common.read(os.path.join(run_dir, 'RUNSHEET.md')).split('\n'):
        c = [x.strip() for x in l.split('|')]
        added = re.fullmatch(r'- agent id \(written by code\): (\S+) ([0-9a-z]{6,})', l)
        if added:
            out.append((added.group(1), added.group(2)))
        elif len(c) >= 8 and re.fullmatch(r'`?(agent-)?[0-9a-z]{6,}`?', c[6]):
            out.append((c[2], re.sub(r'^`?agent-|`', '', c[6])))
    return out


def _ts(s):
    try:
        return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
    except (AttributeError, ValueError):
        return None


def measure(path):
    turns, times = {}, []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            t = _ts(o.get('timestamp', ''))
            if t:
                times.append(t)
            m = o.get('message') if isinstance(o.get('message'), dict) else {}
            if o.get('type') != 'assistant' or not m.get('usage') or m.get('model') == '<synthetic>':
                continue
            k = m.get('id') or len(turns)
            if k not in turns or m['usage'].get('output_tokens', 0) >= turns[k][1].get('output_tokens', 0):
                turns[k] = (m.get('model', '?'), m['usage'])
    tok = dict.fromkeys(KEYS, 0)
    by_model = {}
    for model, u in turns.values():
        s = 0
        for k in KEYS:
            v = int(u.get(k) or 0)
            tok[k] += v
            s += v
        by_model[model] = by_model.get(model, 0) + s
    return tok, by_model, (min(times), max(times)) if times else None, len(turns)


def grades_of(found):
    g = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
    for f in found:
        if f['severity'] in g:
            g[f['severity']] += 1
    g['total'] = len(found)
    return g


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--review-id', default='')
    ap.add_argument('--report')
    ap.add_argument('--ids')
    ap.add_argument('--builder-release', help='x.y.z or unreleased; default: the reviewed folder\'s stamp')
    ap.add_argument('--out')
    ap.add_argument('--notes')
    ap.add_argument('--transcripts-root')
    a = ap.parse_args(argv)
    rd = a.run_dir
    run = json.loads(common.read(os.path.join(rd, 'RUN.json')))
    launches = json.loads(common.read(os.path.join(rd, 'LAUNCHES.json')))
    counters = common.counters()
    release = a.builder_release or counters.release_of(run['folder'])
    if not re.fullmatch(counters.RELEASE, release):
        print(f'STOP: --builder-release {release!r} is not x.y.z or unreleased. Nothing written.')
        return 2
    try:
        since = datetime.datetime.fromisoformat(run['prepared_at'].replace('Z', '+00:00')).timestamp() - 60
    except (KeyError, ValueError):
        since = 0.0
    listed = ids_from(rd, a.ids)
    found = [] if a.ids else common.discover_agents(rd, launches, a.transcripts_root, since)
    ids = {}                                        # agent id -> launch: each helper counted once
    for lid, aid in listed + found:
        ids.setdefault(aid, lid)
    for aid, lid in ids.items():
        common.record_agent(rd, lid, aid)           # the run sheet ends up listing every reader

    tok, by_model, spans, unmeasured, measured, agent_s, turns = dict.fromkeys(KEYS, 0), {}, [], [], [], 0.0, 0
    not_run, complete = [], True
    for lid in sorted(set(launches) - set(ids.values())):
        report = launches[lid].get('report', '')
        if os.path.isfile(report):
            unmeasured.append(f'{lid} (ran: its report is there, no agent record)')
            complete = False
        elif lid != 'gk':                                   # the gatekeeper is optional
            unmeasured.append(f'{lid} (no agent ID)')
            not_run.append(lid)
    for aid, lid in sorted(ids.items(), key=lambda x: (x[1], x[0])):
        path = common.find_transcript(aid, a.transcripts_root)
        if not path:
            unmeasured.append(f'{lid} (no transcript for {aid})')
            complete = False
            continue
        t, bm, span, n = measure(path)
        for k in KEYS:
            tok[k] += t[k]
        for m, v in bm.items():
            by_model[m] = by_model.get(m, 0) + v
        if span:
            spans.append(span)
            agent_s += span[1] - span[0]
        turns += n
        measured.append(lid)
    tok['total'] = sum(tok[k] for k in KEYS)

    raw = []
    for name in sorted(os.listdir(rd)):
        if name.endswith('-report.md'):
            raw += common.parse_findings(os.path.join(rd, name))
    kept = None
    if a.report and os.path.isfile(a.report):
        kept, _ = common.kept_grades(common.read(a.report))
    sheet = json.loads(common.read(os.path.join(rd, 'rule-sheet.json'))) if os.path.isfile(os.path.join(rd, 'rule-sheet.json')) else {}

    row = {
        'recorded_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'review_id': a.review_id, 'skill': run['skill'], 'review_hash': run['review_hash'],
        'builder_release': release, 'skill_kind': common.kind_label(run), 'review_lane': common.lane_label(run),
        'cost_complete': complete, 'launches_not_run': not_run,
        'launches_measured': measured, 'launches_unmeasured': unmeasured, 'api_turns': turns,
        'tokens': tok, 'tokens_by_model': dict(sorted(by_model.items())),
        'wall_seconds': round(max(s[1] for s in spans) - min(s[0] for s in spans), 1) if spans else None,
        'agent_seconds': round(agent_s, 1),
        'findings_raw': grades_of(raw), 'findings_kept': kept,
        'examined': {'rule_sheet_lines': sum(len(v) for v in sheet.get('sections', {}).values()),
                     'rulebooks_touched': len(sheet.get('rulebooks', [])),
                     'readers': sum(1 for k in launches if re.fullmatch(r'[os]\d+', k))},
        'run_dir': os.path.abspath(rd),
    }
    out = a.out or os.path.join(common.notes_root(a.notes), common.COSTS_REL)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, sort_keys=True) + '\n')
    print(f'appended {run["skill"]} {a.review_id or "(no review id)"}: {tok["total"]:,} tokens, '
          f'{len(measured)} measured, {len(unmeasured)} unmeasured, raw findings {row["findings_raw"]["total"]} -> {out}')
    if not complete:
        print('WARNING: UNDERCOUNT. A helper that ran is not in the totals: '
              + '; '.join(u for u in unmeasured if u.split()[0] not in not_run))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
