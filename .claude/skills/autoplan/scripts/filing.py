#!/usr/bin/env python3
"""filing.py -- the code behind a plan's filing phase: the checks its cards verify, and the three moves its stops run.

LLM CONTEXT
  WHY:      "Every build ends finished: designed, wired into the shared code, proven, and filed where it belongs"
            (success criterion 3), and "old skills are backed up and archived; only one copy stays live and code
            checks which one loads" (scope K51). The plan runner's builder has no shell (build_run.sh: "You cannot
            run commands"), so a move or a copy cannot be a BUILD card: it is a stop the session carries out by
            running one of the commands below, and a later BUILD card reads it back with the checks below.
  CHECKS (read only; each prints its lines, then OK or NOT OK as the LAST line):
            reviewed <folder>                 the gate view (review_mark.gate_status) would not refuse it
            same <draft> <dest>               dest exists, is reviewed, and has the draft's review_hash
            archived <old> <archive>          the archive holds the old copy whole (its recorded manifest matches)
                                              with RETIRED.md, and <old> no longer loads that old copy (it is gone,
                                              or holds a different, newly filed copy)
            refs <old>                        no live file under the reader roots names <old> (path boundary)
            load <name> --expect <dest>       exactly one copy of <name> loads, and it is <dest>
            receipt-check <receipt> --what W --dest <dest>
                                              the receipt exists, says pass, and names <dest> as it is now
  MOVES (the stops run these; each refuses rather than overwrite, and never deletes):
            archive <old> <archive> [--live <dest>] [--why TEXT]
                                              records the manifest, moves <old> (git mv inside its own repo, else a
                                              plain move), writes RETIRED.md with the undo command
            file <draft> <dest>               copies a REVIEWED draft (its review mark with it) to <dest>
            receipt <receipt> --what W --dest <dest> --result pass|fail [--note TEXT]
                                              writes a dated receipt naming the filed copy's review_hash
  EXIT:     0 ok . 1 not ok / refused (reason printed) . 2 usage.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplan_lib as L  # noqa: E402

MANIFEST = '.archive-manifest.json'


def done(ok, lines):
    for l in lines:
        print(l)
    print('OK' if ok else 'NOT OK')
    return 0 if ok else 1


def cmd_reviewed(a):
    m = L.member_status(os.path.abspath(a.folder), conform=not a.no_conform)
    return done(m['reviewed'], [f"{m['folder']}: " + ('reviewed' if m['reviewed'] else f"not reviewed ({m['reason']})")])


def cmd_same(a):
    draft, dest = os.path.abspath(a.draft), os.path.abspath(a.dest)
    if not os.path.isdir(dest):
        return done(False, [f'{dest}: not filed (no folder)'])
    rm = L.load_review_mark()
    d = L.member_status(dest, rm, conform=not a.no_conform)
    try:
        same = rm.compute_hash(draft) == rm.compute_hash(dest)
    except (ValueError, OSError) as e:
        return done(False, [f'hash error: {e}'])
    lines = [f'{dest}: ' + ('reviewed' if d['reviewed'] else f"not reviewed ({d['reason']})"),
             'review_hash ' + ('matches the draft' if same else 'differs from the draft')]
    return done(d['reviewed'] and same, lines)


def cmd_archived(a):
    old, arch = os.path.abspath(a.old), os.path.abspath(a.archive)
    mp = os.path.join(arch, MANIFEST)
    lines, ok = [], True
    if not os.path.isfile(mp):
        return done(False, [f'{arch}: no {MANIFEST} (not archived by `filing.py archive`, or not archived yet)'])
    want = json.loads(L.read(mp)).get('files', {})
    have = L.tree_manifest(arch)
    have.pop('RETIRED.md', None) if 'RETIRED.md' not in want else None
    missing = sorted(set(want) - set(have))
    changed = sorted(p for p in want if p in have and have[p] != want[p])
    whole = bool(want) and not missing and not changed and 'SKILL.md' in want
    lines.append(f'{arch}: ' + ('holds the old copy whole' if whole else
                                f'does NOT hold the old copy whole (missing {missing[:5]}, changed {changed[:5]})'))
    ok &= whole
    note = os.path.isfile(os.path.join(arch, 'RETIRED.md'))
    lines.append(f'{arch}: RETIRED.md ' + ('present' if note else 'MISSING'))
    ok &= note
    if os.path.isfile(os.path.join(old, 'SKILL.md')):
        still = L.tree_manifest(old) == want
        lines.append(f'{old}: ' + ('STILL HOLDS THE OLD COPY' if still else 'holds a different (newly filed) copy'))
        ok &= not still
    else:
        lines.append(f'{old}: no longer loads')
    return done(ok, lines)


def cmd_refs(a):
    old = os.path.abspath(a.old)
    roots = a.root or L.reader_roots()
    hits = L.live_readers(old, roots)
    lines = [f'searched: {", ".join(roots)} (not searched: the notes folder\'s job lists, ~/.claude/settings.json)']
    lines += [f'live reader still names the old path: {h}' for h in hits[:50]] or [f'no live reader names {old}']
    return done(not hits, lines)


def cmd_load(a):
    copies = L.loadable_copies(a.name)
    exp = os.path.realpath(os.path.abspath(a.expect))
    lines = [f'skill roots: {", ".join(L.skill_roots())}', f'copies of {a.name} that load: {len(copies)}']
    lines += [f'  {c}' for c in copies]
    ok = len(copies) == 1 and os.path.realpath(copies[0]) == exp
    if not ok:
        lines.append(f'expected exactly one, at {exp}')
    return done(ok, lines)


def _git(top, *args):
    r = subprocess.run(['git', '-C', top] + list(args), capture_output=True, text=True, timeout=60)
    return r.returncode, (r.stdout + r.stderr).strip()


def cmd_archive(a):
    old, arch = os.path.abspath(a.old), os.path.abspath(a.archive)
    if not os.path.isfile(os.path.join(old, 'SKILL.md')):
        return done(False, [f'{old}: holds no SKILL.md; nothing to archive (already archived?)'])
    if os.path.exists(arch):
        return done(False, [f'{arch}: already exists; refusing to overwrite an archive'])
    manifest = {'archived_from': old, 'archived_at': L.now(), 'files': L.tree_manifest(old),
                'live_copy': os.path.abspath(a.live) if a.live else None}
    gi = L.git_info(old)
    os.makedirs(os.path.dirname(arch), exist_ok=True)
    how = 'plain move'
    if gi:
        rc, out = _git(gi['top'], 'ls-files', '--error-unmatch', old)
        if rc == 0:
            rc, out = _git(gi['top'], 'mv', old, arch)
            if rc != 0:
                return done(False, [f'git mv failed (exit {rc}): {out}'])
            how = f'git mv inside {gi["top"]} (branch {gi["branch"]})'
    if how == 'plain move':
        shutil.move(old, arch)
    L.write_json(os.path.join(arch, MANIFEST), manifest)
    undo = (f'git -C "{gi["top"]}" mv "{arch}" "{old}"' if how.startswith('git') else f'mv "{arch}" "{old}"')
    L.write(os.path.join(arch, 'RETIRED.md'), '\n'.join([
        f'# Retired: {os.path.basename(old)}', '',
        f'- When: {L.now()}',
        f'- Why: {a.why or "replaced by the reviewed build filed by its /autoplan plan (only one copy stays live, K51)"}',
        f'- Was at: `{old}`',
        f'- Live copy now: `{manifest["live_copy"] or "(not named)"}`',
        f'- How it moved: {how}; nothing was deleted. Its file list and hashes: `{MANIFEST}`.',
        f'- Undo: `{undo}` (and archive or remove the live copy first, so only one copy loads).', '']))
    return done(True, [f'archived {old} -> {arch} ({how}); {len(manifest["files"])} files recorded'])


def cmd_file(a):
    draft, dest = os.path.abspath(a.draft), os.path.abspath(a.dest)
    m = L.member_status(draft, conform=not a.no_conform)
    if not m['reviewed']:
        return done(False, [f'{draft}: not reviewed ({m["reason"]}); filing files only a reviewed build '
                            '(run the re-review stop first)'])
    if os.path.exists(dest):
        return done(False, [f'{dest}: already exists; archive the old copy first (the archive stop), never overwrite'])
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copytree(draft, dest, symlinks=False, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
    return done(True, [f'filed {draft} -> {dest}'])


def _hash(folder):
    try:
        return L.load_review_mark().compute_hash(folder)
    except (ValueError, OSError) as e:
        return f'error: {e}'


def cmd_receipt(a):
    dest = os.path.abspath(a.dest)
    if os.path.exists(a.receipt):
        return done(False, [f'{a.receipt}: already exists; a receipt is written once (name a new one)'])
    L.write(a.receipt, '\n'.join([
        f'# Receipt: {a.what}', '',
        f'- what: {a.what}', f'- result: {a.result}', f'- at: {L.now()}', f'- filed copy: {dest}',
        f'- filed copy review_hash: {_hash(dest)}', f'- note: {a.note or ""}',
        '- written by: filing.py receipt (code); the session ran it after the person\'s stop', '']))
    return done(a.result == 'pass', [f'receipt written: {a.receipt} (result {a.result})'])


def cmd_receipt_check(a):
    dest = os.path.abspath(a.dest)
    if not os.path.isfile(a.receipt):
        return done(False, [f'{a.receipt}: no receipt (the stop was not recorded by code)'])
    text = L.read(a.receipt)
    got = dict(re.findall(r'^- ([\w ]+): (.*)$', text, re.M))
    checks = [('what', got.get('what') == a.what), ('result pass', got.get('result') == 'pass'),
              ('names the filed copy', got.get('filed copy') == dest),
              ('the filed copy is unchanged since', got.get('filed copy review_hash') == _hash(dest))]
    return done(all(ok for _, ok in checks), [f'{a.receipt}: {n}: {"yes" if ok else "NO"}' for n, ok in checks])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('reviewed'); s.add_argument('folder'); s.add_argument('--no-conform', action='store_true')
    s = sub.add_parser('same'); s.add_argument('draft'); s.add_argument('dest'); s.add_argument('--no-conform', action='store_true')
    s = sub.add_parser('archived'); s.add_argument('old'); s.add_argument('archive')
    s = sub.add_parser('refs'); s.add_argument('old'); s.add_argument('--root', action='append')
    s = sub.add_parser('load'); s.add_argument('name'); s.add_argument('--expect', required=True)
    s = sub.add_parser('archive'); s.add_argument('old'); s.add_argument('archive'); s.add_argument('--live')
    s.add_argument('--why')
    s = sub.add_parser('file'); s.add_argument('draft'); s.add_argument('dest'); s.add_argument('--no-conform', action='store_true')
    s = sub.add_parser('receipt'); s.add_argument('receipt'); s.add_argument('--what', required=True)
    s.add_argument('--dest', required=True); s.add_argument('--result', choices=('pass', 'fail'), required=True)
    s.add_argument('--note')
    s = sub.add_parser('receipt-check'); s.add_argument('receipt'); s.add_argument('--what', required=True)
    s.add_argument('--dest', required=True)
    a = ap.parse_args(argv)
    return {'reviewed': cmd_reviewed, 'same': cmd_same, 'archived': cmd_archived, 'refs': cmd_refs,
            'load': cmd_load, 'archive': cmd_archive, 'file': cmd_file, 'receipt': cmd_receipt,
            'receipt-check': cmd_receipt_check}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
