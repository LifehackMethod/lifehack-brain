#!/usr/bin/env python3
"""check_plan.py -- step 04 of /autoplan (and again inside 06 and 07): free code checks on the plan, as flags.

LLM CONTEXT
  WHY:      the scratchpad's step 1b: cheap code checks caught the two mechanical one-offs every AI run missed.
            Code gathers and flags; the AI judges. Two checks are load-bearing because the plan runner depends on
            them: the runner's own draft gate (system/tools/plan_lint.py) must say PLAN-CLEAN, and the code-made
            filing phase must be intact. Those two decide `landable`; everything else is a flag for the writer.
  CHECKS:   (1) plan_lint.py: PLAN-CLEAN or its defects.  (2) plan_queue.py --json (the plan runner's parser):
            exit 0, no MALFORMED line, card count, WEAK Verify warnings.  (3) every filing card in the skeleton is
            present word for word.  (4) every id in gather/answer-ids.json is answered under `## Answer by name`.
            (5) every Where: path exists or its card says (new) (a flag); and every BUILD card's first Where: path
            is read by the plan runner's OWN rule (build_run.sh, where_path, run verbatim: see runner_reads) the
            same way on the disk as it is now and as the builder leaves it: a path the runner would cut short (a
            space path whose shorter prefix exists on disk) is NOT landable, naming the whole path; a space path the
            runner reads whole lands.  (6) no writer placeholder left.  (7) each item under
            `## For the person` names an `Owner: HUMAN` card (where the plan runner stops).  (8) the Input status
            line is there.  LANDABLE needs (1), (2), (3), (4), (5, the runner's reading), (6), at least one B and one P card, and no
            could-not-tell (a missing skeleton or answer-ids file is never read as a pass): a failed writer's plan,
            holding only code-made cards and placeholders, never lands.
  USAGE:    check_plan.py --out <run>/out/05-check.md [--code WORD] [--plan PATH] [--json]
  EXIT:     0 report written (landable or not; read it) . 2 usage / no plan.
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402

PLACEHOLDER = '(The writer fills this'


def card_blocks(text):
    """{id: block text} for every `- [ ] **<id>` card (block = header line to the line before the next card or
    heading)."""
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r'^- \[ \] \*\*([A-Za-z]{0,2}\d{1,3}[a-z]?(?:\.\d{1,2}[a-z]?)?)\b', line)
        if m or line.startswith('## ') or line.startswith('- [x]'):
            if cur:
                out[cur] = '\n'.join(buf).rstrip()
            cur, buf = (m.group(1), [line]) if m else (None, [])
            continue
        if cur:
            buf.append(line)
    if cur:
        out[cur] = '\n'.join(buf).rstrip()
    return out


def section(text, heading):
    m = re.search(r'^' + re.escape(heading) + r'\s*$(.*?)(?=^## |\Z)', text, re.M | re.S)
    return m.group(1) if m else None


WHERE_RULE_RE = re.compile(r'^where_path\(\) \{\n\s*python3 - "\$1" <<\'PY\'\n(.*?)\nPY\n\}', re.M | re.S)


def runner_where_rule(runner=None):
    """The Python body of the plan runner's own where_path (build_run.sh), read out of the runner at check time.
    This is how the two stay in step: check_plan keeps no copy of the rule, so a change to the runner's reading is
    the check's reading the next time it runs. None when the function is not found (the check then says it could
    not tell, and the plan does not land)."""
    try:
        m = WHERE_RULE_RE.search(L.read(runner or L.PLAN_RUNNER))
    except OSError:
        return None
    return m.group(1) if m else None


def runner_reads(rule, where, exists):
    """What the runner's where_path prints for this Where value, with `exists` standing in for os.path.exists (the
    rule is exec'd verbatim, exactly as `python3 - "$1"` runs it in the runner)."""
    import contextlib
    import io
    real = os.path.exists
    buf = io.StringIO()
    argv = sys.argv
    try:
        os.path.exists = exists
        sys.argv = ['-', where]
        with contextlib.redirect_stdout(buf):
            exec(compile(rule, 'build_run.sh:where_path', 'exec'), {'__name__': '__where_path__'})
    finally:
        os.path.exists = real
        sys.argv = argv
    return buf.getvalue().strip()


def where_misreads(rule, where):
    """'' when the runner reads this Where value's first path whole, else the reason (naming the whole path).
    Three readings, all by the runner's own rule: `whole` = its reading with nothing on disk (the rule's own
    fallback: the first path as written, spaces kept, cut only at its separators); `now` = on the disk as it is;
    `built` = on the disk as the builder leaves it (the whole path and its parents exist). The runner reads the
    card at Door 2, after the builder, on whichever of the last two is true then: both must be `whole`."""
    real = os.path.exists
    whole = runner_reads(rule, where, lambda p: False)
    if not whole:
        return ''

    def built(p):
        p = p.rstrip(os.sep) or os.sep
        return real(p) or p == whole or whole.startswith(p + os.sep)
    now_r, built_r = runner_reads(rule, where, real), runner_reads(rule, where, built)
    bad = [f'{label} it reads `{r}`' for label, r in (('on the disk as it is now,', now_r),
                                                       ('once the builder has written it,', built_r)) if r != whole]
    if not bad:
        return ''
    return (f'the plan runner would not read the whole path `{whole}`: ' + '; '.join(bad)
            + ' (its Door 2 would check the wrong path; rename so no shorter piece of the path exists on disk)')


STOP_OWNER = re.compile(r'`Owner:\s*(HUMAN|ENVER|CHECKPOINT)')
HIS_OWNER = re.compile(r'`Owner:\s*(HUMAN|ENVER)')


def check(run_dir, plan_path=None):
    plan_path = plan_path or os.path.join(run_dir, 'plan.md')
    if not os.path.isfile(plan_path):
        raise SystemExit(f'STOP: no plan at {plan_path}')
    text = L.read(plan_path)
    res = {'plan': plan_path, 'lint_clean': False, 'lint': '', 'cards': None, 'weak': [], 'filing_missing': [],
           'filing_changed': [], 'unanswered': [], 'where_missing': [], 'where_misread': [], 'placeholders': 0,
           'his_unmatched': [], 'phases': {}, 'queue_ok': False, 'malformed': [], 'could_not_tell': [],
           'status_line': bool(re.search(r'^Lane: finished-design .*Input status: ', text, re.M))}
    p = subprocess.run([sys.executable, os.path.join(L.PLAN_LINT_DIR, 'plan_lint.py'), plan_path],
                       capture_output=True, text=True)
    res['lint'] = (p.stdout + p.stderr).strip()
    res['lint_clean'] = p.returncode == 0 and 'PLAN-CLEAN' in p.stdout
    queue_cards = []
    if os.path.isfile(L.PLAN_QUEUE):
        q = subprocess.run([sys.executable, L.PLAN_QUEUE, plan_path, '--json'], capture_output=True, text=True)
        res['malformed'] = [l for l in q.stderr.splitlines() if l.startswith('MALFORMED')][:20]
        try:                                     # WEAK warning lines come first on stdout, then the JSON
            start = q.stdout.find('\n{') + 1 if not q.stdout.startswith('{') else 0
            j = json.loads(q.stdout[start:])
            cards = j.get('cards', j) if isinstance(j, dict) else j
            res['cards'] = len(cards) if isinstance(cards, list) else None
            queue_cards = cards if isinstance(cards, list) else []
            res['weak'] = [f"{w.get('id')}: {w.get('reason')}" for w in
                           (j.get('weak', []) if isinstance(j, dict) else [])][:20]
        except ValueError:
            res['queue_error'] = (q.stdout + q.stderr).strip()[:400]
        res['queue_ok'] = q.returncode == 0 and not res['malformed'] and res['cards'] is not None
    else:
        res['queue_error'] = f'plan runner parser not found at {L.PLAN_QUEUE}'
    have = card_blocks(text)
    for cid in have:
        res['phases'][cid[0]] = res['phases'].get(cid[0], 0) + 1
    sk = os.path.join(run_dir, 'gather', 'skeleton.plan.md')
    if os.path.isfile(sk):
        for cid, block in card_blocks(L.read(sk)).items():
            if not cid.startswith('F'):
                continue
            if cid not in have:
                res['filing_missing'].append(cid)
            elif have[cid] != block:
                res['filing_changed'].append(cid)
    else:
        res['could_not_tell'].append(f'no skeleton at {sk}: the filing phase could not be compared')
    ids_p = os.path.join(run_dir, 'gather', 'answer-ids.json')
    ans = section(text, '## Answer by name') or ''
    if os.path.isfile(ids_p):
        ids = json.loads(L.read(ids_p))
        for group in ('kept', 'known_mistakes', 'build_list'):
            for i in ids.get(group, []):
                if not re.search(r'(^|[\s`*(])' + re.escape(i) + r'\b', ans, re.M):
                    res['unanswered'].append(i)
    else:
        res['could_not_tell'].append(f'no answer-ids file at {ids_p}: answers by name could not be checked')
    for cid, block in have.items():
        m = re.search(r'`Where:\s*(.*?)`', block)
        if not m:
            continue
        for w in [x.strip() for x in m.group(1).split(' · ') if x.strip()]:
            if not os.path.exists(os.path.expanduser(w)) and '(new)' not in block and not cid.startswith('F'):
                res['where_missing'].append(f'{cid}: {w}')
    rule = runner_where_rule()                 # the runner's reading, card by card, as the runner sees the card
    if rule is None:
        res['could_not_tell'].append(f'the plan runner\'s Where rule (where_path) was not found in {L.PLAN_RUNNER}: '
                                     'Where: paths could not be checked against it')
    else:
        for c in queue_cards:
            if not isinstance(c, dict) or c.get('checkpoint'):   # a stop card pauses; Door 2 never reads its Where
                continue
            w = str(c.get('where', '')).strip().lstrip('`').strip()   # as build_run.sh writes <i>.where
            why = where_misreads(rule, w) if w else ''
            if why:
                res['where_misread'].append(f"{c.get('id')}: {why}")
    res['placeholders'] = text.count(PLACEHOLDER)
    person = section(text, '## For the person') or ''
    items = [l for l in person.splitlines() if re.match(r'^\s*(\d+\.|-)\s+\S', l)
             and not re.match(r'^\s*(\d+\.|-)\s+(None|Nothing)\b', l)]
    his_ids = {cid for cid, b in have.items() if HIS_OWNER.search(b)}
    for it in items:
        named = set(re.findall(r'\b([A-Z]{1,2}\d{1,3}[a-z]?(?:\.\d{1,2}[a-z]?)?)\b', it))
        if not named & his_ids:
            res['his_unmatched'].append(it.strip()[:120])
    res['landable'] = (res['lint_clean'] and res['queue_ok'] and not res['filing_missing']
                       and not res['filing_changed'] and not res['placeholders'] and not res['unanswered']
                       and not res['where_misread']
                       and res['phases'].get('B', 0) >= 1 and res['phases'].get('P', 0) >= 1
                       and not res['could_not_tell'])
    return res


def render(res, code=None, title='Check'):
    L_ = [f'# {title}', '', '## Lint', '',
          f"- plan_lint: {'PLAN-CLEAN' if res['lint_clean'] else 'DEFECTS'}",
          f"- plan runner parser: {res['cards']} open cards" + (f"; {res['queue_error']}" if res.get('queue_error') else '')
          + (f"; MALFORMED: {res['malformed']}" if res['malformed'] else ''),
          f"- cards by phase: " + (', '.join(f'{k}: {v}' for k, v in sorted(res['phases'].items())) or 'none'),
          f"- filing phase: " + ('intact' if not (res['filing_missing'] or res['filing_changed']) else
                                 f"missing {res['filing_missing']} changed {res['filing_changed']}"),
          f"- landable: {'yes' if res['landable'] else 'NO'}", '']
    why = []
    if not res['lint_clean']:
        why.append('plan_lint says DEFECTS')
    if not res['queue_ok']:
        why.append('the plan runner\'s parser did not read it cleanly')
    if res['filing_missing'] or res['filing_changed']:
        why.append('the filing phase is not as code wrote it')
    if res['placeholders']:
        why.append(f"{res['placeholders']} writer placeholder(s) left (the writer did not fill the plan)")
    if res['unanswered']:
        why.append(f"{len(res['unanswered'])} ids not answered by name")
    if res['where_misread']:
        why.append('Where: paths the plan runner would misread: ' + '; '.join(res['where_misread'][:10]))
    if not res['phases'].get('B') or not res['phases'].get('P'):
        why.append('no build card or no prove card (a plan of filing cards alone builds nothing)')
    why += [f'could not tell: {x}' for x in res['could_not_tell']]
    if why:
        L_ += ['Not landable because: ' + '; '.join(why) + '.', '']
    if not res['lint_clean']:
        L_ += ['```', res['lint'][:3000], '```', '']
    L_ += ['## Flags', '']
    flags = []
    if res['unanswered']:
        flags.append(f"{len(res['unanswered'])} ids not answered by name: " + ', '.join(res['unanswered'][:40]))
    if res['where_missing']:
        flags.append('Where: paths that do not exist and are not marked (new): ' + '; '.join(res['where_missing'][:20]))
    if res['placeholders']:
        flags.append(f"{res['placeholders']} writer placeholder(s) left in the plan")
    if res['weak']:
        flags.append('WEAK Verify lines (the plan runner will warn): ' + '; '.join(map(str, res['weak'][:10])))
    if res['his_unmatched']:
        flags.append('items for the person that name no `Owner: HUMAN` card, so the plan runner would not stop for '
                     'them: ' + ' | '.join(res['his_unmatched'][:7]))
    if not res['status_line']:
        flags.append('the `Lane: finished-design ... Input status:` line is missing')
    L_ += [f'- {f}' for f in flags] or ['- none']
    L_ += ['', f"Flags are for the writer to judge (code only adds). Plan: `{res['plan']}`", '']
    if code:
        L_.append(f'Code word: {code}')
    return '\n'.join(L_) + '\n', flags


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--code')
    ap.add_argument('--plan')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    run_dir = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
    res = check(run_dir, a.plan)
    text, flags = render(res, a.code)
    L.write(os.path.abspath(a.out), text)   # step 07's re-check passes its own --out (K34), never step 05's
    if a.json:
        print(json.dumps(res, indent=1))
    print(f"check: lint {'clean' if res['lint_clean'] else 'DEFECTS'}, landable {res['landable']}, "
          f"{len(flags)} flag(s) -> {a.out}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
