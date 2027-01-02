#!/usr/bin/env python3
"""record.py -- raw recording of build events (scope G9, success criterion 6). Round 1: no trend, no scoring.

USAGE: record.py add [--json '{...}'] [--out FILE] [--notes DIR]     (no --json: one object on stdin)
       record.py log --skill S --event E [--review-id R] [--wall-time-s N] [--his-minutes N] ...
       record.py summary [--out FILE] [--notes DIR]
Code calls log_event() (one function, never raises). LIFEHACK_BUILD_COUNTERS=<file|off> moves or stops it.
EXIT: 0 ok . 1 rejected record / bad line in the file (named) . 2 usage or notes folder not set.

Review cost is recorded by review_lane/record_cost.py, not here: a review event carries its review_id,
and its tokens and wall_time_s must be null.
"""
import argparse
import datetime
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'shared'))

EVENTS_REL = 'state/skill-builds/build-events.jsonl'   # default, under the notes folder; SETTING below moves it
TAGS = ('builder_release', 'skill_kind', 'review_lane')
FIELDS = TAGS + ('skill', 'event', 'review_id', 'tokens', 'wall_time_s', 'his_minutes', 'steps_drafted',
                 'decisions_asked', 'review_findings', 'real_use_faults')
EVENTS = ('draft', 'prepare', 'merge', 'review', 'plan', 'fix', 'real_use')
KINDS = ('new', 'known', 'unassigned')          # rule_sheet.py's labels; unassigned = no sheet yet
LANES = ('full', 'difference', 'unassigned')
MINUTE_SOURCES = ('entered', 'measured')
RELEASE = r'unreleased|[0-9]+\.[0-9]+\.[0-9]+'
SETTING = 'LIFEHACK_BUILD_COUNTERS'      # a file path moves the events file; 'off' switches log_event off


class Rejected(ValueError):
    def __init__(self, name, detail):
        super().__init__(f'{name}: {detail}')
        self.name = name


def _count(v):
    return type(v) is int and v >= 0


def _amount(v):
    return type(v) in (int, float) and math.isfinite(v) and v >= 0


def _object(name, v, keys):
    if not isinstance(v, dict) or set(v) != set(keys):
        raise Rejected(name, f'must be an object with exactly {sorted(keys)}')


def validate(r, stored=False):
    """Raise Rejected(name, detail) on the first thing wrong. Every field is present; null means not known."""
    if not isinstance(r, dict):
        raise Rejected('not_an_object', 'a record is one JSON object')
    want = set(FIELDS) | ({'recorded_at'} if stored else set())
    if want - set(r):
        raise Rejected('missing_field', ', '.join(sorted(want - set(r))))
    if set(r) - want:
        raise Rejected('unknown_field', ', '.join(sorted(set(r) - want)))
    for key, pattern in (('skill', r'[a-z0-9]+(-[a-z0-9]+)*'), ('builder_release', RELEASE)):
        if not isinstance(r[key], str) or not re.fullmatch(pattern, r[key]):
            raise Rejected(f'bad_{key}', repr(r[key]))
    for key, allowed in (('event', EVENTS), ('skill_kind', KINDS), ('review_lane', LANES)):
        if r[key] not in allowed:
            raise Rejected(f'bad_{key}', f'{r[key]!r} is not one of {allowed}')
    event = r['event']
    if r['review_id'] is not None and not (isinstance(r['review_id'], str) and re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+-r[0-9]+', r['review_id'])):
        raise Rejected('bad_review_id', repr(r['review_id']))
    if r['tokens'] is not None:
        _object('bad_tokens', r['tokens'], ('input', 'output', 'cache'))
        if not all(v is None or _count(v) for v in r['tokens'].values()):
            raise Rejected('bad_tokens', 'each of input, output, cache is a whole number >= 0 or null')
    if r['wall_time_s'] is not None and not _amount(r['wall_time_s']):
        raise Rejected('bad_wall_time_s', repr(r['wall_time_s']))
    m = r['his_minutes']
    if m is not None:
        _object('bad_his_minutes', m, ('value', 'source'))
        if not _amount(m['value']) or m['source'] not in MINUTE_SOURCES:
            raise Rejected('bad_his_minutes', f'value >= 0 and source one of {MINUTE_SOURCES}')
    for key in ('steps_drafted', 'decisions_asked'):
        if r[key] is not None and not _count(r[key]):
            raise Rejected(f'bad_{key}', repr(r[key]))
    f = r['review_findings']
    if (f is not None) != (event == 'review'):
        raise Rejected('review_findings_wrong_event', 'required on a review event, null on every other')
    if f is not None:
        _object('bad_review_findings', f, ('high', 'other', 'examined'))
        if not all(_count(v) for v in f.values()):
            raise Rejected('bad_review_findings', 'high, other, examined are whole numbers >= 0')
        if r['review_id'] is None:
            raise Rejected('review_without_review_id', 'a review event points to its review_id')
        if r['tokens'] is not None or r['wall_time_s'] is not None:
            raise Rejected('review_cost_duplicated', 'review tokens and time live in record_cost.py; leave null')
    u = r['real_use_faults']
    if (u is not None) != (event == 'real_use'):
        raise Rejected('real_use_faults_wrong_event', 'required on a real_use event, null on every other')
    if u is not None:
        _object('bad_real_use_faults', u, ('count', 'observed'))
        if not _count(u['count']) or type(u['observed']) is not bool:
            raise Rejected('bad_real_use_faults', 'count is a whole number >= 0, observed is true or false')
        if u['count'] and not u['observed']:
            raise Rejected('unobserved_with_faults', 'a fault that was counted was observed')


def _pairs(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise Rejected('duplicate_field', ', '.join(sorted({k for k in keys if keys.count(k) > 1})))
    return dict(pairs)


def parse(text):
    try:
        return json.loads(text, object_pairs_hook=_pairs)
    except json.JSONDecodeError as e:
        raise Rejected('not_json', str(e))


def add(record, path):
    validate(record)
    row = dict(record, recorded_at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, sort_keys=True) + '\n')
    return row


def load(path):
    """(good rows, ['line N: name: detail', ...]). A bad line is reported, never counted."""
    rows, bad = [], []
    if os.path.isfile(path):
        with open(path, encoding='utf-8', errors='replace') as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    r = parse(line)
                    validate(r, stored=True)
                    rows.append(r)
                except Rejected as e:
                    bad.append(f'line {n}: {e}')
    return rows, bad


def _total(values):
    """A sum that never reads an unknown as zero."""
    known = [v for v in values if v is not None]
    unknown = len(values) - len(known)
    text = f'{round(sum(known), 1):,}' if known else 'unknown'
    return text + (f' (+{unknown} unknown)' if known and unknown else '')


def summary(rows):
    if not rows:
        return 'no build events recorded\nTrend: not enough data'
    out = []
    for skill in sorted({r['skill'] for r in rows}):
        out.append(f'== {skill}')
        mine = [r for r in rows if r['skill'] == skill]
        for tags in sorted({tuple(r[t] for t in TAGS) for r in mine}):
            g = [r for r in mine if tuple(r[t] for t in TAGS) == tags]
            out.append('  ' + ', '.join(f'{k}={v}' for k, v in zip(TAGS, tags)))
            out.append('    events: ' + ', '.join(f'{e} {sum(r["event"] == e for r in g)}' for e in EVENTS))
            work = [r for r in g if r['event'] != 'review']      # review cost lives in record_cost.py
            if work:
                for k in ('input', 'output', 'cache'):
                    out.append(f'    tokens {k}: ' + _total([(r['tokens'] or {}).get(k) for r in work]))
                out.append('    wall time s: ' + _total([r['wall_time_s'] for r in work]))
            out.append('    his minutes: ' + _total([(r['his_minutes'] or {}).get('value') for r in g])
                       + ''.join(f' [{s} {n}]' for s in MINUTE_SOURCES
                                 if (n := sum((r['his_minutes'] or {}).get('source') == s for r in g))))
            for k in ('steps_drafted', 'decisions_asked'):
                out.append(f'    {k.replace("_", " ")}: ' + _total([r[k] for r in g]))
            rev = [r for r in g if r['event'] == 'review']
            if rev:
                f = {k: sum(r['review_findings'][k] for r in rev) for k in ('high', 'other', 'examined')}
                out.append(f'    review findings: high {f["high"]}, other {f["other"]}, examined {f["examined"]}')
                out.append('    review cost: in review-costs.jsonl under ' + ', '.join(r['review_id'] for r in rev))
            use = [r['real_use_faults'] for r in g if r['event'] == 'real_use']
            seen = [u for u in use if u['observed']]
            out.append('    real use, watched: ' + (f'{sum(u["count"] for u in seen)} faults in {len(seen)} uses'
                                                    if seen else 'none'))
            out.append(f'    real use, not watched: {len(use) - len(seen)} uses (says nothing about faults)')
    like = {}
    for r in rows:
        tags = tuple(r[t] for t in TAGS)
        if 'unassigned' not in tags:
            like.setdefault(tags, set()).add(r['skill'])
    pairs = {t: s for t, s in like.items() if len(s) >= 2}
    if not pairs:
        out.append('Trend: not enough data (fewer than two like skills in a release)')
    for tags, skills in sorted(pairs.items()):
        out.append(f'Trend {"/".join(tags)}: {len(skills)} like skills; raw totals only, no trend is computed')
    return '\n'.join(out)


def release_of(folder):
    """The folder's builder release in the one label form (x.y.z), from its stamp; else 'unreleased'."""
    try:
        with open(os.path.join(folder, '.stamp.json'), encoding='utf-8') as f:
            v = json.load(f)['builder_version']
    except (OSError, ValueError, KeyError, TypeError):
        return 'unreleased'
    return v if isinstance(v, str) and re.fullmatch(RELEASE, v) else 'unreleased'


def log_event(skill, event, *, out=None, notes=None, **fields):
    """THE one call other code makes (README.md). Any record field may be given; the rest are null
    (the three tags: 'unreleased' / 'unassigned'). Measurement only: it never raises and never stops the
    caller. Returns the stored row, or None with one warning on stderr."""
    try:
        if os.environ.get(SETTING) == 'off':
            return None
        record = dict.fromkeys(FIELDS)
        record.update(builder_release='unreleased', skill_kind='unassigned', review_lane='unassigned')
        record.update(fields, skill=skill, event=event)
        return add(record, events_path(out, notes))
    except (Exception, SystemExit) as e:
        print(f'WARNING: build event not counted ({skill} {event}): {e}', file=sys.stderr)
        return None


def events_path(out, notes):
    out = out or os.environ.get(SETTING)
    if out and out != 'off':
        return out
    if not notes:
        import brain_root
        notes = brain_root.resolve_brain_root()[1]
    if not notes:
        print('STOP: the notes folder is not set (shared/brain_root.py --set "<folder>"), or pass --notes.',
              file=sys.stderr)
        raise SystemExit(2)
    return os.path.join(notes, EVENTS_REL)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=('add', 'log', 'summary'))
    ap.add_argument('--json')
    for flag in ('--skill', '--event', '--builder-release', '--skill-kind', '--review-lane', '--review-id'):
        ap.add_argument(flag)
    for flag in ('--wall-time-s', '--his-minutes'):
        ap.add_argument(flag, type=float)
    for flag in ('--steps-drafted', '--decisions-asked', '--tokens-input', '--tokens-output', '--tokens-cache'):
        ap.add_argument(flag, type=int)
    ap.add_argument('--out')
    ap.add_argument('--notes')
    a = ap.parse_args(argv)
    if a.command == 'log':                       # flags only: for a step a model or a shell runs (a fix)
        fields = {k: getattr(a, k) for k in ('builder_release', 'skill_kind', 'review_lane', 'review_id',
                  'wall_time_s', 'steps_drafted', 'decisions_asked') if getattr(a, k) is not None}
        tok = {k: getattr(a, 'tokens_' + k) for k in ('input', 'output', 'cache')}
        if any(v is not None for v in tok.values()):
            fields['tokens'] = tok
        if a.his_minutes is not None:
            fields['his_minutes'] = {'value': a.his_minutes, 'source': 'entered'}
        return 0 if log_event(a.skill, a.event, out=a.out, notes=a.notes, **fields) else 1
    path = events_path(a.out, a.notes)
    if a.command == 'add':
        try:
            r = add(parse(a.json if a.json is not None else sys.stdin.read()), path)
        except Rejected as e:
            print(f'REJECTED {e}', file=sys.stderr)
            return 1
        print(f'appended {r["skill"]} {r["event"]} -> {path}')
        return 0
    rows, bad = load(path)
    print(summary(rows))
    for b in bad:
        print(f'REJECTED {b}', file=sys.stderr)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
