#!/usr/bin/env python3
"""walk.py -- start an /autoplan run on the shared step runner, or walk one whole run dry.

LLM CONTEXT
  WHY:      /autoplan runs on the shared step runner (system/parts/stage_runner.py), never its own move-on logic.
            `start` opens a real run: the runner's gate examines this skill's own folder, the run folder is made,
            and the input is recorded for step 01. `dry` is the draft exemption walked end to end (`start --dry`):
            the code steps run for real, and each model step is replaced by a code stand-in that says DRY WALK, so
            the plan's SHAPE (skeleton, filing phase, lint) is proven without spending a model call.
  USAGE:    walk.py start <folder-or-bundle> [--for me|everyone] [--workdir DIR] [--notes DIR] [--dry]
            walk.py dry   <folder-or-bundle> --workdir DIR [--for me|everyone] [--notes DIR] [--no-conform] [--no-history]
  WRITES:   the runner's run folder under <workdir>/runs/<run-id>/ (default workdir:
            <notes>/state/skill-builds/autoplan/<name>/ [machine guess]) and <run>/input.json. A workdir that
            still holds an open run is left alone: the fresh run opens in the first free sibling <workdir>-2, -3...
            (the fresh-window route of step 02 starts a new run this way; nothing in the old run is lost).
  EXIT:     0 ok (dry: the plan landed) . 1 a step failed (printed) . 2 usage . 3 dry: planning stopped at the
            canon review (the design is not reviewed; no plan was written).
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402

RUNNER = os.path.join(L.PLUGIN, 'system', 'parts', 'stage_runner.py')
CARD = os.path.join(L.SKILL_DIR, 'card.json')
CODE_RE = re.compile(r'Code word: (RUN-[A-Z0-9]+)')


def runner(args, workdir):
    p = subprocess.run([sys.executable, RUNNER, '--workdir', workdir] + args, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def next_run_id(workdir):
    runs = os.path.join(workdir, 'runs')
    n = 1
    while os.path.exists(os.path.join(runs, f'{L.today()}-r{n}')):
        n += 1
    return f'{L.today()}-r{n}'


def active_run(workdir):
    """True when the step runner has an unfinished run in this workdir (its marker, .stage-runner.json, is there:
    a finished or abandoned run's marker is renamed aside by the runner)."""
    return os.path.isfile(os.path.join(workdir, '.stage-runner.json'))


def free_workdir(workdir):
    """The workdir itself, or, when it still holds an open run, the first sibling `<workdir>-2`, `-3`, ... that
    holds none. The runner refuses a second start in a workdir with an open run ("Use a different --workdir to
    start fresh"), and a fresh window's new run (step 02's fresh-context route) must never touch the old run: the
    old one is left as it is, for the person to abandon or leave. A sibling, never a child: the runner finds a run
    by walking UP from the workdir, so a child would find the old run's marker."""
    workdir = os.path.abspath(os.path.expanduser(workdir))
    if not active_run(workdir):
        return workdir
    n = 2
    while active_run(f'{workdir}-{n}'):
        n += 1
    print(f'NOTE: {workdir} still holds an open run (left as it is); this fresh run opens in {workdir}-{n}.')
    return f'{workdir}-{n}'


def start(inp, whose, workdir, notes, dry):
    kind, members, _ = L.resolve_input(inp)
    name = os.path.basename(os.path.abspath(inp).rstrip(os.sep))
    workdir = free_workdir(workdir or os.path.join(L.notes_root(notes), L.RUNS_REL, name))
    os.makedirs(workdir, exist_ok=True)
    rid = next_run_id(workdir)
    rc, out = runner(['start', '--card', CARD, '--run-id', rid] + (['--dry'] if dry else []), workdir)
    run_dir = os.path.join(workdir, 'runs', rid)
    if rc != 0 or not os.path.isdir(run_dir):
        raise SystemExit(f'STOP: the step runner did not start a run (exit {rc}):\n{out}')
    L.write_json(os.path.join(run_dir, 'input.json'), {'input': os.path.abspath(os.path.expanduser(inp)),
                                                       'for': whose, 'dry': dry, 'at': L.now(), 'kind': kind,
                                                       'notes': os.path.abspath(os.path.expanduser(notes)) if notes else None,
                                                       'members': [os.path.basename(m) for m in members]})
    return workdir, run_dir, out


def _code(text):
    m = CODE_RE.findall(text)
    if not m:
        raise SystemExit('STOP: the runner printed no code word:\n' + text[-2000:])
    return m[-1]


# ---------- the dry stand-ins for the three model steps (say DRY WALK; never pretend a model ran) ----------
def dry_draft(run_dir, code):
    state = L.load_state(run_dir)
    sk = L.read(os.path.join(run_dir, 'gather', 'skeleton.plan.md'))
    ids = json.loads(L.read(os.path.join(run_dir, 'gather', 'answer-ids.json')))
    conform = os.path.join(L.PLUGIN, 'system', 'tools', 'conform.py')
    pl = L.load_plan_lint()
    b, p = [], []
    for k, m in enumerate(state['members']):
        f = m['folder']
        b.append('\n'.join([
            f'- [ ] **B{k + 1} Build what the gap list names for {m["name"]}** `Owner: BUILD`',
            f'  `Where: {f}`', f'  `Repo: {L.repo_line(f, pl)}`',
            '  `Do:` DRY WALK stand-in: the Opus writer replaces this card with one card per gap-list item and KEPT '
            'finding, in dependency order.',
            f'  `Verify: RUN` `python3 "{conform}" --json "{f}"; echo $?` → `0`',
            '  `Done: the folder conforms after the build`']))
        proof = os.path.join(run_dir, 'proof', f'{m["name"]}.md')
        p.append('\n'.join([
            f'- [ ] **P{k + 1} Prove {m["name"]} on a planted bad input** `Owner: BUILD`',
            f'  `Where: {proof}`', f'  `Repo: {L.repo_line(proof, pl)}` (new)',
            '  `Do:` DRY WALK stand-in: the writer names each gate to see failing first, then passing (new).',
            f'  `Verify: JUDGE` — artifact: {proof}',
            '  `Done: the proof record exists with both results`']))
    answers = ['- ' + i + ' · DRY WALK: not judged (no model ran)'
               for g in ('kept', 'known_mistakes', 'build_list') for i in ids.get(g, [])] or ['- None to answer.']
    plan = sk.replace('(The writer fills this: one card per piece the gap list and the KEPT findings need, in '
                      'dependency order.)', '\n\n'.join(b))
    plan = plan.replace('(The writer fills this: each gate seen failing on a planted bad copy, then passing; the '
                        'skill\'s tests; each skill\'s pause on a planted bad input checked by code.)', '\n\n'.join(p))
    plan = plan.replace('(The writer answers every id in the packet: "handled at card X" or "does not apply, '
                        'because ...".)', '\n'.join(answers))
    plan = plan.replace('(The detour pile: related, off the path, left on the ledger.)', '- None (dry walk).')
    plan = plan.replace('(Only what changes meaning or is truly theirs; each item names its card, a card with '
                        '`Owner: HUMAN`, where the plan runner stops.)', 'Nothing (dry walk).')
    plan = plan.replace('\nLane: finished-design', '\nDRY WALK: no model ran; Phases B and P are code stand-ins.\n'
                        'Lane: finished-design', 1)
    L.write(state['plan'], plan)
    L.write(os.path.join(run_dir, 'out', '04-draft.md'), '\n'.join([
        '# Draft', '', '## Plan written', '', f"- `{state['plan']}` (DRY WALK: the skeleton plus code stand-in "
        'cards; no model ran, so nothing here is judged).', '', '## Answered by name', '',
        f"- {sum(len(ids.get(g, [])) for g in ('kept', 'known_mistakes', 'build_list'))} ids listed as DRY WALK, "
        'not judged.', '', f'Code word: {code}', '']))


def dry_review(run_dir, code):
    L.write(os.path.join(run_dir, 'out', '06-review.md'), '\n'.join([
        '# Review', '', '## Findings', '', '- DRY WALK: no helper was launched (value reviewer, failure-mode '
        'reviewer and smarter-way pass are model seats). Nothing was reviewed; nothing is claimed.', '',
        '## For the person', '', '- None (dry walk).', '', f'Code word: {code}', '']))


def dry_rewrite(run_dir, code):
    L.write(os.path.join(run_dir, 'out', '07-rewrite.md'), '\n'.join([
        '# Rewrite', '', '## Applied', '', '- DRY WALK: no findings, so no rewrite; the plan is the stand-in draft.',
        '', '## Blind check', '', '- DRY WALK: no blind checker launched.', '', '## For the person', '',
        '- None (dry walk).', '', f'Code word: {code}', '']))


def dry(inp, whose, workdir, notes, conform, history):
    """-> (exit, run_dir): 0 the plan landed . 3 planning stopped at the canon review (an unreviewed or failed
    design: no plan is written) . 1 a step failed."""
    import intake, canon_review, gather, check_plan, land  # noqa: E401
    workdir, run_dir, out = start(inp, whose, workdir, notes, dry=True)
    notes_dir = L.notes_root(notes)
    print(f'DRY WALK: run folder {run_dir}')
    steps = [s['id'] for s in json.loads(L.read(CARD))['stages']]
    for sid in steps:
        code = _code(out)
        o = os.path.join(run_dir, 'out', f'{sid}.md')
        if sid == '01-intake':
            _, msgs = intake.intake(run_dir, conform=conform, code=code)
            for msg in msgs:
                print('WATCH-ONLY: ' + msg)
        elif sid == '02-canon-review':
            _, result = canon_review.status(run_dir, notes_dir, conform=conform, code=code)
            print(result)
            if L.STOP_WORD in result:
                print(f'STOPPED at {sid}: no plan is written for a design that has not passed its canon review. '
                      f'See {o}')
                return 3, run_dir
        elif sid == '03-gather':
            gather.gather(run_dir, notes_dir, history=history, code=code)
        elif sid == '04-draft':
            dry_draft(run_dir, code)
        elif sid == '05-check':
            text, _ = check_plan.render(check_plan.check(run_dir), code)
            L.write(o, text)
        elif sid == '06-review':
            dry_review(run_dir, code)
        elif sid == '07-rewrite':
            dry_rewrite(run_dir, code)
        elif sid == '08-land':
            ok, rec = land.land(run_dir, notes_dir, None, code)
            for r in rec:
                print(r)
            if not ok:
                print(L.read(o))
                return 1, run_dir
        rc, out = runner(['advance', '--via', 'autoplan-dry-walk'], workdir)
        print(f'  {sid}: advance exit {rc}')
        if rc != 0:
            print(out)
            return 1, run_dir
    rc, st = runner(['status', '--json'], workdir)
    print('runner status: ' + st.strip().replace('\n', ' ')[:400])
    print(f"PLAN: {os.path.join(run_dir, 'plan.md')}")
    return 0, run_dir


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('start', 'dry'))
    ap.add_argument('input')
    ap.add_argument('--for', dest='whose', choices=('me', 'everyone'))
    ap.add_argument('--workdir')
    ap.add_argument('--notes')
    ap.add_argument('--dry', action='store_true', help='start only: the runner\'s draft exemption')
    ap.add_argument('--no-conform', action='store_true', help='tests only')
    ap.add_argument('--no-history', action='store_true', help='tests only')
    a = ap.parse_args(argv)
    if a.cmd == 'start':
        _, run_dir, out = start(a.input, a.whose, a.workdir, a.notes, a.dry)
        print(out)
        print(f'WORKDIR: {os.path.dirname(os.path.dirname(run_dir))}')
        print(f'RUN FOLDER: {run_dir}')
        return 0
    if not a.workdir:
        ap.error('dry needs --workdir (a scratch folder; a dry walk never writes into the notes runs folder)')
    rc, _ = dry(a.input, a.whose, a.workdir, a.notes, not a.no_conform, not a.no_history)
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
