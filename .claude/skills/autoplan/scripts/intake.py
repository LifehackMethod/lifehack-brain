#!/usr/bin/env python3
"""intake.py -- step 01 of /autoplan: is the input a REVIEWED drafted folder or family bundle? (code, no model)

LLM CONTEXT
  WHY:      /autoplan plans only from a design that passed the canon review (frame: "the canon review always runs
            on the drafted skill before anything is built"). Whether a folder is reviewed is code's to say, read
            from its review mark through system/parts/review_mark.py (gate rows 1-9), never a model's impression.
  WHAT:     reads <run>/input.json (written by walk.py start), resolves one folder or a bundle's members, reads
            each member's gate view, works out whose skill it is and where it files (R119), finds every copy of
            the skill that could load today (the old copy to archive, K51), and writes <run>/out/intake.json
            (the state every later step reads) and the step's out file.
  WATCH:    Round 2 is watch-only. An unreviewed member gets the would-refuse message (why, what instead, where
            the rule lives) and one line in the watch log; the run carries on to step 02, which runs the canon
            review on it BEFORE any plan is written (a failed review stops planning there). Only
            LIFEHACK_AUTOPLAN_GATE=enforce (set by nobody this round) turns it into exit 3.
  ASK:      "who is it for?" is asked once, and only when the folder's place and its decisions.md disagree (a
            plugin folder holding decisions.md, or a personal folder without one: conform SKF-4) and the hand-over
            gave no answer (K49, EXTRAPOLATED by the coordinator 2027-01-02 from SC5's "few, well-chosen
            questions"). The out file then says ASK ONCE; the person's answer is recorded with --for, which writes
            it into input.json and re-runs the intake. Place and decisions.md agreeing: nothing is asked.
  USAGE:    intake.py --out <run>/out/01-intake.md [--code WORD] [--no-conform] [--for me|everyone]
  EXIT:     0 intake written (watch mode, reviewed or not) . 2 usage or unreadable input . 3 refused (enforce only).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402


ASK_WORD = 'ASK ONCE: who is it for?'


def disagrees(evidence):
    """True when filing_for found the folder's place and its decisions.md saying opposite things (its FLAG)."""
    return 'FLAG: decisions.md' in evidence


def record_answer(run_dir, whose):
    """The person's answer to "who is it for?", recorded in input.json (the run's one record of the hand-over)."""
    p = os.path.join(run_dir, 'input.json')
    inp = json.loads(L.read(p))
    inp.update({'for': whose, 'for_from': 'the person, asked once at intake (K49)', 'for_at': L.now()})
    L.write_json(p, inp)


def intake(run_dir, conform=True, code=None):
    inp = json.loads(L.read(os.path.join(run_dir, 'input.json')))
    kind, members, parent = L.resolve_input(inp['input'])
    rm = L.load_review_mark()
    mode = L.gate_mode()
    rows, messages = [], []
    for folder in members:
        m = L.member_status(folder, rm, conform=conform)
        whose, dest, evidence = L.filing_for(folder, inp.get('for'))
        old = [c for c in L.loadable_copies(m['name'])
               if os.path.realpath(c) not in (os.path.realpath(folder), os.path.realpath(dest))]
        live_at_dest = os.path.isdir(dest) and os.path.realpath(dest) != os.path.realpath(folder)
        m.update(whose=whose, dest=dest, filing_evidence=evidence, old_copies=old, dest_occupied=live_at_dest,
                 dest_git=L.git_info(dest), folder_git=L.git_info(folder))
        L.log_watch({'event': 'intake', 'folder': folder, 'reviewed': m['reviewed'], 'reason': m['reason'],
                     'mode': mode, 'would_refuse': not m['reviewed'], 'run_dir': run_dir,
                     'dry': bool(inp.get('dry'))})           # a dry walk's line is marked, never counted as real
        if not m['reviewed']:
            messages.append(L.refusal_message(m))
        rows.append(m)
    state = {'input': inp['input'], 'kind': kind, 'parent_frame': parent, 'members': rows,
             'all_reviewed': all(r['reviewed'] for r in rows), 'gate_mode': mode, 'run_dir': run_dir,
             'plan': os.path.join(run_dir, 'plan.md'), 'dry': bool(inp.get('dry')), 'started_at': inp.get('at'),
             'builder_version': L.BUILDER_VERSION, 'intake_at': L.now(), 'conform': conform,
             'notes': inp.get('notes'),
             'ask_whose': [r['name'] for r in rows if not inp.get('for') and disagrees(r['filing_evidence'])]}
    L.write_json(os.path.join(run_dir, 'out', 'intake.json'), state)

    lines = ['# Intake', '', '## Input', '',
             f"- Input: `{inp['input']}` ({kind}; {len(rows)} member{'s' if len(rows) != 1 else ''})"]
    if parent:
        lines.append(f'- Family frame: `{parent}`')
    lines += ['', '## Review status', '']
    for r in rows:
        rev = r['review'] or {}
        lines.append(f"- `{r['name']}`: " + ('REVIEWED' if r['reviewed'] else f"NOT REVIEWED ({r['reason']})")
                     + (f"; review `{rev.get('review_id')}`, lane {rev.get('lane')}, verdict {rev.get('verdict')}"
                        if rev else '; no review record'))
    if messages:
        lines += ['', 'Not reviewed yet: step 02 runs the canon review before any plan is written. Message (say it '
                  'to the person word for word):', '']
        lines += ['```'] + messages + ['```']
    lines += ['', '## Filing', '']
    ask = state['ask_whose']
    if ask:
        lines += [f"{ASK_WORD} The folder's place and its decisions.md disagree for "
                  + ', '.join(f'`{n}`' for n in ask) + ' (conform SKF-4), so code cannot tell whose skill it is. '
                  'Ask the person once, "Is this skill for you, or for everyone?", then record the answer with '
                  '`intake.py --out <this file> --for me` (or `--for everyone`). Until then it is read by the '
                  "folder's place, below.", '']
    for r in rows:
        lines.append(f"- `{r['name']}`: for {r['whose']} -> `{r['dest']}` ({r['filing_evidence']})")
        lines.append(f"  - copies that could load today: " +
                     (', '.join(f'`{c}`' for c in r['old_copies']) if r['old_copies'] else 'none found'))
    lines += ['', f"Plan will be written to `{state['plan']}`. Gate mode: {mode}.", '']
    if code:
        lines.append(f'Code word: {code}')
    L.write(os.path.join(run_dir, 'out', '01-intake.md'), '\n'.join(lines) + '\n')
    return state, messages


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True, help='the step out file ({{OUT}}); the run folder is two levels up')
    ap.add_argument('--code')
    ap.add_argument('--no-conform', action='store_true', help='tests only: skip gate row 9 (reported unchecked)')
    ap.add_argument('--for', dest='whose', choices=('me', 'everyone'),
                    help="the person's answer to the one \"who is it for?\" question (K49)")
    a = ap.parse_args(argv)
    run_dir = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
    if not os.path.isfile(os.path.join(run_dir, 'input.json')):
        print(f'STOP: no {run_dir}/input.json; start the run with scripts/walk.py start <folder>.', file=sys.stderr)
        return 2
    if a.whose:
        record_answer(run_dir, a.whose)
    state, messages = intake(run_dir, conform=not a.no_conform, code=a.code)
    for msg in messages:
        print('WATCH-ONLY: ' + msg)
    print(f"intake: {len(state['members'])} member(s), all reviewed: {state['all_reviewed']}, "
          f"gate mode {state['gate_mode']} -> {os.path.join(run_dir, 'out', '01-intake.md')}")
    if messages and state['gate_mode'] == 'enforce':
        print('REFUSED (enforce mode): the input is not reviewed.', file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
