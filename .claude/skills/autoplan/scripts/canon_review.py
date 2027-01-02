#!/usr/bin/env python3
"""canon_review.py -- step 02 of /autoplan: the canon review runs on every unreviewed member BEFORE any plan is written.

LLM CONTEXT
  WHY:      the locked frame: /autoplan "runs the full canon review on the drafted skill folders before anything is
            built" (build-skill-v2 brief, section 1), sized by its own rule ("in full for a new kind of thing, by its
            difference for one more of a known kind, once for a family"). Review run 1 of this skill failed on exactly
            this: an unreviewed design was messaged, then planned, then built. Watch-only means "do not refuse the
            input", never "plan first": so the input is not refused, the review lane runs on it, and a plan is
            written only for a design the review passed. Whether it passed is code's to say (the review mark, read
            through review_mark.gate_status), never a model's impression.
  WHAT:     `status` re-reads each member's review mark, refreshes out/intake.json, and writes the step's out file:
              - every member reviewed            -> `## Result` PASS, planning goes on;
              - a member whose review of its CURRENT contents failed -> FAILED + the report's one page and its HIGH
                findings, and the stop word, so the step runner cannot move on (card forbid check);
              - a member not yet reviewed        -> the review lane commands for it (council.py prepare with a fresh
                run folder; record_review.py at the end; the lane sizes itself from the rule sheet's kind, M9), and
                the stop word until the lane has passed. A dry walk says DRY WALK and stops: no plan is written for
                an unreviewed design, ever.
            It runs nothing that costs a model call; the lead runs the lane (README "The run, step by step") and then
            runs `status` again.
  USAGE:    canon_review.py status --out <run>/out/02-canon-review.md [--code WORD] [--notes DIR] [--no-conform]
  WRITES:   the step's out file, <run>/out/review.json, and refreshed <run>/out/intake.json.
  EXIT:     0 written (read the Result line) . 2 usage / no intake.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402


def refresh(run_dir, conform=True):
    """Re-read every member's review mark (the review may have just run) and store it in intake.json."""
    state = L.load_state(run_dir)
    conform = conform and state.get('conform', True)
    rm = L.load_review_mark()
    for m in state['members']:
        fresh = L.member_status(m['folder'], rm, conform=conform)
        m.update({k: fresh[k] for k in ('reviewed', 'reason', 'current_hash', 'stamp', 'review', 'warnings')})
    state['all_reviewed'] = all(m['reviewed'] for m in state['members'])
    L.write_json(os.path.join(run_dir, 'out', 'intake.json'), state)
    return state


def report_path(notes, m, state):
    """The filed report of the member's last review, by its own name, else (a family reviewed once) the bundle's."""
    rid = (m.get('review') or {}).get('review_id')
    if not rid:
        return None
    names = [m['name'], os.path.basename(state['input'].rstrip(os.sep))]
    for n in names:
        p = os.path.join(notes, L.REVIEWS_REL, n, rid + '.md')
        if os.path.isfile(p):
            return p
    return os.path.join(notes, L.REVIEWS_REL, m['name'], rid + '.md')


def section(text, heading):
    mm = re.search(r'^' + re.escape(heading) + r'\s*$(.*?)(?=^## |\Z)', text, re.M | re.S)
    return mm.group(1).strip() if mm else ''


def failed_current(m):
    """True when the member's review record covers its CURRENT contents and says fail: that review is the answer."""
    rev = m.get('review') or {}
    return rev.get('verdict') == 'fail' and rev.get('review_hash') and rev.get('review_hash') == m.get('current_hash')


def next_run_dir(notes, name):
    runs = os.path.join(notes, L.REVIEWS_REL, name, 'runs')
    open_runs = []
    if os.path.isdir(runs):
        for d in sorted(os.listdir(runs)):
            rd = os.path.join(runs, d)
            if os.path.isfile(os.path.join(rd, 'RUN.json')) and not os.path.isfile(os.path.join(rd, 'COUNCIL.md')):
                open_runs.append(rd)
    n = 1
    while os.path.exists(os.path.join(runs, f'{L.today()}-r{n}')):
        n += 1
    return os.path.join(runs, f'{L.today()}-r{n}'), open_runs


def q(p):
    return '"' + p.replace('"', '\\"') + '"'


WALK = os.path.join(L.SKILL_DIR, 'scripts', 'walk.py')


def fresh_run_command(run_dir):
    """The one command a NEW window runs to lead the review in a fresh context (M7): a fresh run of this skill on
    the same input, in the same workdir (walk.py opens it in a free sibling when the old run is still open). Steps
    01 and 02 are code, so nothing is lost. Never the runner's `resume`: it needs `--choice continue`, and even then
    its menu gate refuses unless the new window logged a person prompt to THIS run (run_step_hook.sh logs one only
    when the window's folder or session pointer reaches the run), which a fresh window does not."""
    inp = json.loads(L.read(os.path.join(run_dir, 'input.json')))
    cmd = ['python3', q(WALK), 'start', q(inp['input']),
           '--workdir', q(os.path.dirname(os.path.dirname(os.path.abspath(run_dir))))]
    if inp.get('for'):
        cmd += ['--for', inp['for']]
    if inp.get('notes'):
        cmd += ['--notes', q(inp['notes'])]
    return ' '.join(cmd)


def status(run_dir, notes, conform=True, code=None):
    state = refresh(run_dir, conform=conform)
    dry = bool(state.get('dry'))
    rows, pending, failed, rec = [], [], [], {'members': []}
    for m in state['members']:
        r = {'name': m['name'], 'folder': m['folder'], 'reviewed': m['reviewed'], 'reason': m['reason'],
             'review': m.get('review')}
        if m['reviewed']:
            rev = m.get('review') or {}
            rows.append(f"- `{m['name']}`: REVIEWED by code (review `{rev.get('review_id')}`, verdict "
                        f"{rev.get('verdict')}, lane {rev.get('lane')}; read from its .review.json).")
        elif failed_current(m):
            rp = report_path(notes, m, state)
            r['report'] = rp
            failed.append((m, rp))
            rows.append(f"- `{m['name']}`: FAILED its canon review (`{(m.get('review') or {}).get('review_id')}`, "
                        f"report `{rp}`).")
        else:
            rd, open_runs = next_run_dir(notes, m['name'])
            r['run_dir'] = open_runs[-1] if open_runs else rd
            pending.append((m, r['run_dir'], bool(open_runs)))
            rows.append(f"- `{m['name']}`: NOT REVIEWED ({m['reason']}): the review lane runs on it now.")
        rec['members'].append(r)
    lines = ['# Canon review', '', '## Canon review', ''] + rows + ['']
    if failed:
        result = f'FAILED: {L.STOP_WORD}. The design did not pass its canon review; no plan is written for it.'
        lines += ['## Result', '', result, '', 'Say this to the person, then the findings below. The fix goes into '
                  'the design folder (the builder that drafted it), then the folder is reviewed again by difference '
                  '(at most twice on one folder) and this step runs again; never mark it reviewed by hand.', '']
        for m, rp in failed:
            lines += [f'### Findings for {m["name"]}', '']
            if rp and os.path.isfile(rp):
                text = L.read(rp)
                one = section(text, '## ONE PAGE')
                highs = [l.strip() for l in section(text, '## KEPT').splitlines()
                         if re.match(r'^\s*-\s*K\d+\s*[·|]\s*HIGH\b', l)]
                lines += [one or '(the report has no ONE PAGE section)', '', f'HIGH findings ({len(highs)}):', '']
                lines += highs or ['- none listed under KEPT']
            else:
                lines.append(f'The filed report was not found at `{rp}`: read the review record and the review '
                             'run folder; say so to the person.')
            lines.append('')
    elif pending:
        if dry:
            result = (f'DRY WALK: {L.STOP_WORD}. The review lane would run here (its readers are model seats, so a '
                      'dry walk cannot run it); no plan is written for an unreviewed design.')
        else:
            result = (f'NOT YET REVIEWED: {L.STOP_WORD} until the review lane has passed on every member. Run it '
                      '(below), then run this step\'s command again.')
        lines += ['## Result', '', result, '', '## How the review runs', '',
                  '- In a fresh context (M7): a window that did NOT draft or edit these folders leads it. If this '
                  'window drafted or edited one, stop here: the person opens a new window and runs the command '
                  'below there. It starts a fresh run of /autoplan on the same input (steps 01 and 02 are code, so '
                  'nothing is lost; this run is left as it is). Never `resume` from the new window: the runner '
                  'refuses it there, because a new window logs no person prompt to this run.', '',
                  '```', fresh_run_command(run_dir), '```', '',
                  '- Follow the review lane\'s own steps (system/tools/review_lane/README.md, "The run, step by '
                  'step"): prepare, show the size before launching, readers, proof, gap check, merge, cross-check, '
                  'file, count. The lane sizes itself: code labels the kind and picks full or by-difference (M9).',
                  '- Launch helpers WITHOUT a `name` (the registered return-channel guard blocks a named spawn whose '
                  'prompt does not ask for SendMessage; an unnamed helper returns its report).', '']
        if len(state['members']) > 1:
            lines += ['- A family: the review lane has no one-report-set family mode yet (its README, "Limits"), '
                      'so each member is reviewed on its own here [machine guess: until the lane adds it].', '']
        for m, rd, is_open in pending:
            lines += [f'### {m["name"]}', '',
                      ('An unfinished review run already exists; continue it:' if is_open else 'Commands:'), '',
                      '```',
                      f'python3 {q(L.COUNCIL)} prepare {q(m["folder"])} --run-dir {q(rd)}',
                      f'python3 {q(L.RECORD_REVIEW)} {q(m["folder"])} --report {q(os.path.join(rd, "COUNCIL.md"))} '
                      f'--run-dir {q(rd)}',
                      '```', '']
    else:
        result = 'PASS: every member is reviewed by code; planning goes on.'
        lines += ['## Result', '', result, '']
    lines += [f'Checked by code at {L.now()}.', '']
    if code:
        lines.append(f'Code word: {code}')
    rec.update(result=result, checked_at=L.now(), dry=dry)
    L.write_json(os.path.join(run_dir, 'out', 'review.json'), rec)
    L.write(os.path.join(run_dir, 'out', '02-canon-review.md'), '\n'.join(lines) + '\n')
    return state, result


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('status',))
    ap.add_argument('--out', required=True)
    ap.add_argument('--code')
    ap.add_argument('--notes')
    ap.add_argument('--no-conform', action='store_true', help='tests only: skip gate row 9')
    a = ap.parse_args(argv)
    run_dir = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
    state = L.load_state(run_dir)
    notes = L.notes_root(a.notes or state.get('notes'))
    _, result = status(run_dir, notes, conform=not a.no_conform, code=a.code)
    print(result)
    print(f'-> {os.path.join(run_dir, "out", "02-canon-review.md")}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
