#!/usr/bin/env python3
"""land.py -- step 07 of /autoplan: the final code check, the counters, and the one page (no model).

LLM CONTEXT
  WHY:      a plan is landed only when the plan runner can carry it out AND it is a whole plan (check_plan.py decides
            `landable`: PLAN-CLEAN, parser clean, filing phase intact, build and prove cards present, no placeholder,
            every id answered). Landing rewrites the plan's Review line from what actually ran, and also
            records the run through build_counters/record.py (scope G9, success criterion 6: counted by code) and
            writes the one page the person sees: what the plan builds, where it files, and only what is his.
  USAGE:    land.py --out <run>/out/08-land.md [--code WORD] [--notes DIR] [--tokens '{"input":N,"output":N,"cache":N}']
  WRITES:   the step's out file; the plan's Review line (the plan-checks part only); one counters event per
            member (or <run>/counters.pending.jsonl when record.py refuses it, said out loud); none on a dry walk.
  EXIT:     0 landed . 1 NOT LANDED (the out file says why; the card's forbid check keeps the run from finishing).
"""
import argparse
import datetime
import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402
import check_plan  # noqa: E402


def seconds_since(iso):
    try:
        t = datetime.datetime.strptime(iso, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None
    return round((datetime.datetime.now(datetime.timezone.utc) - t).total_seconds(), 1)


def skill_kind(notes, m):
    rid = (m.get('review') or {}).get('review_id')
    p = os.path.join(notes, L.REVIEWS_REL, m['name'], f'{rid}.rulesheet.json') if rid and notes else None
    if p and os.path.isfile(p):
        k = json.loads(L.read(p)).get('kind')
        if k in ('new', 'known'):
            return k
    return 'unassigned'


def steps_of(folder):
    p = os.path.join(folder, 'card.json')
    if os.path.isfile(p):
        try:
            return len(json.loads(L.read(p)).get('stages', []))
        except ValueError:
            return None
    return 1


def plan_checks_ran(run_dir):
    """What the plan checks actually were, read from the run's own out files (K6), never a fixed sentence."""
    def txt(n):
        p = os.path.join(run_dir, 'out', n)
        return L.read(p) if os.path.isfile(p) else None
    parts = []
    c = txt('05-check.md')
    parts.append('code checks ' + ('ran (step 05)' if c else 'DID NOT RUN'))
    r = txt('06-review.md')
    if r is None:
        parts.append('plan readers DID NOT RUN')
    elif 'DRY WALK' in r:
        parts.append('plan readers NOT RUN (dry walk)')
    else:
        n = len(re.findall(r'^\s*-\s*(?:\*\*)?[VRW]\d+\b', check_plan.section(r, '## Findings') or '', re.M))
        parts.append(f'two readers and the smarter-way pass ran (step 06; {n} findings listed)')
    w = txt('07-rewrite.md')
    if w is None:
        parts.append('blind check DID NOT RUN')
    elif 'DRY WALK' in w:
        parts.append('blind check NOT RUN (dry walk)')
    else:
        b = (check_plan.section(w, '## Blind check') or '').strip().splitlines()
        parts.append('blind check: ' + (b[0].strip('- ').strip()[:160] if b else 'no verdict written'))
    return '; '.join(parts)


def land(run_dir, notes, tokens=None, code=None):
    state = L.load_state(run_dir)
    res = check_plan.check(run_dir)
    text = L.read(res['plan'])
    ran = plan_checks_ran(run_dir)
    if res['landable']:                          # the Review line says what actually ran (K6)
        new = re.sub(r'(?m)^(> \*\*Review:\*\*.*?Plan checks: ).*$', lambda mm: mm.group(1) + ran + '.', text, count=1)
        if new != text:
            L.write(res['plan'], new)
            text = new
            res = check_plan.check(run_dir)
    blocks = check_plan.card_blocks(text)
    his = [cid for cid, b in blocks.items() if check_plan.HIS_OWNER.search(b)]
    stops = [cid for cid, b in blocks.items() if check_plan.STOP_OWNER.search(b)]
    person = (check_plan.section(text, '## For the person') or '').strip()
    _, flags = check_plan.render(res)
    out = ['# Land', '']
    if not res['landable']:
        rtext, _ = check_plan.render(res)
        why = re.search(r'^Not landable because: .*$', rtext, re.M)
        out += ['## NOT LANDED', '', 'The plan runner could not carry this plan out yet, or it is not a whole plan:',
                '', '- ' + (why.group(0) if why else 'see the checks'), '']
        if not res['lint_clean']:
            out += ['- plan_lint says DEFECTS:', '```', res['lint'][:3000], '```']
        if res['filing_missing'] or res['filing_changed']:
            out.append(f"- the filing phase is not intact: missing {res['filing_missing']}, "
                       f"changed {res['filing_changed']} (restore them from gather/skeleton.plan.md)")
        out += ['', 'Fix the plan (the writer, step 07, model opus) and run this step again.', '']
    else:
        out += ['## Landed', '', f"- Plan: `{res['plan']}` ({res['cards']} open cards: " +
                ', '.join(f'{k}: {v}' for k, v in sorted(res['phases'].items())) + ')',
                f"- Carry it out with the plan runner: `bash {shlex.quote(L.PLAN_RUNNER)} {shlex.quote(res['plan'])}` "
                '[machine guess: the plan runner is the /build card runner until the new /build names another]. '
                'It first pauses at its Door 1 (is this a card job?), then at every stop card.',
                f"- Input status: {'REVIEWED' if state['all_reviewed'] else 'UNREVIEWED INPUT'}; plan checks: {ran}.",
                '']
    out += ['## The one page', '', '**What the plan builds:** ' +
            ', '.join(f"{m['name']} (for {m['whose']}, filed to `{m['dest']}`)" for m in state['members']) + '.',
            '', f"**Review:** {'every member passed its canon review (read from .review.json)' if state['all_reviewed'] else 'NOT every member is reviewed'}; plan checks: {ran}.",
            '', '**Where the plan runner stops:** its Door 1, then ' + (', '.join(stops) if stops else 'nowhere else') +
            f" ({', '.join(his) if his else 'none'} are yours: your real run of the filed copy, and any item below; "
            'the rest are filing moves the session runs by code after your yes).', '',
            '**Yours to decide (each with its card; you answer at the card, not now):**', '', person or 'Nothing.', '',
            '**Flags code raised at landing (not yet judged by anyone):** ' + ('; '.join(flags) if flags else 'none') + '.',
            '']
    recorded = []
    if res['landable'] and state.get('dry'):
        out += ['## Counters', '', '- not recorded: a dry walk is not a planning run (no counters event).', '']
    elif res['landable']:
        for m in state['members']:
            rev = m.get('review') or {}
            rec = {'skill': m['name'], 'event': 'plan', 'builder_release': 'unreleased',
                   'skill_kind': skill_kind(notes, m),
                   'review_lane': rev.get('lane') if rev.get('lane') in ('full', 'difference') else 'unassigned',
                   'review_id': rev.get('review_id'), 'tokens': tokens,
                   'wall_time_s': seconds_since(state.get('started_at')), 'his_minutes': None,
                   'steps_drafted': steps_of(m['folder']), 'decisions_asked': len(his),
                   'review_findings': None, 'real_use_faults': None}
            ok, msg = L.record_counters(rec, run_dir, notes)
            recorded.append(('recorded' if ok else 'NOT RECORDED') + f" {m['name']}: {msg}")
        out += ['## Counters', ''] + [f'- {r}' for r in recorded] + ['']
    if code:
        out.append(f'Code word: {code}')
    L.write(os.path.join(run_dir, 'out', '08-land.md'), '\n'.join(out) + '\n')
    return res['landable'], recorded


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--code')
    ap.add_argument('--notes')
    ap.add_argument('--tokens', help='the run\'s token counts if known, as JSON {input, output, cache}')
    a = ap.parse_args(argv)
    run_dir = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
    notes = L.notes_root(a.notes or L.load_state(run_dir).get('notes'))
    ok, recorded = land(run_dir, notes, json.loads(a.tokens) if a.tokens else None, a.code)
    for r in recorded:
        print(r)
    print(('LANDED' if ok else 'NOT LANDED') + f' -> {os.path.join(run_dir, "out", "08-land.md")}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
