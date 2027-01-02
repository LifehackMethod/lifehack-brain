#!/usr/bin/env python3
"""test_review_lane.py -- tests for the review lane (rule sheet, council code, record_review, record_cost).

Runs against a fixture folder and fixture rulebooks, a temporary notes folder and a stand-in review_mark.py
(tests/stub_review_mark.py). No model calls, nothing outside a temp folder is written.
$REVIEW_LANE_RECORD may name another copy of record_review.py to test (used to prove a planted bad copy fails).

  python3 -m unittest tests/test_review_lane.py     (from system/tools/review_lane)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

TESTS = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.dirname(TESTS)
FIX = os.path.join(TESTS, 'fixtures')
RULEBOOKS = os.path.join(FIX, 'rulebooks')
STUB = os.path.join(TESTS, 'stub_review_mark.py')
RECORD = os.environ.get('REVIEW_LANE_RECORD') or os.path.join(LANE, 'record_review.py')
sys.path.insert(0, LANE)
import council  # noqa: E402
import rule_sheet  # noqa: E402

PASS_REPORT = 'VERDICT: pass\n\n## ONE PAGE\nNothing serious.\n\n## KEPT\n- K1 · LOW · no · wiring.md:4 · alpha-sop.md:8 · say safe_read · s01\n\n## REJECTED\n'
FAIL_REPORT = 'VERDICT: fail\n\n## ONE PAGE\nBroken.\n\n## KEPT\n- K1 · HIGH · yes · card.json:3 · alpha-sop.md:5 · fix it · s01\n\n## REJECTED\n'
LYING_REPORT = 'VERDICT: pass\n\n## ONE PAGE\nSays pass.\n\n## KEPT\n- K1 · HIGH · yes · card.json:3 · alpha-sop.md:5 · fix it · s01\n'


def run(args, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=e)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='review-lane-test-')
        self.folder = os.path.join(self.tmp, 'demo-skill')
        shutil.copytree(os.path.join(FIX, 'demo-skill'), self.folder)
        self.notes = os.path.join(self.tmp, 'notes')
        os.makedirs(self.notes)
        self.run_dir = os.path.join(self.tmp, 'run')
        self.log = os.path.join(self.tmp, 'stub.log')
        self.env = {'STUB_REVIEW_MARK_LOG': self.log, 'LIFEHACK_BUILD_COUNTERS': '',
                    'LIFEHACK_SKILL_REVIEWS': '', 'LIFEHACK_REVIEW_COSTS': ''}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def prepare(self):
        p = run([os.path.join(LANE, 'council.py'), 'prepare', self.folder, '--run-dir', self.run_dir,
                 '--canon', RULEBOOKS, '--notes', self.notes, '--review-mark', STUB], self.env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def record(self, report_text):
        rp = os.path.join(self.tmp, 'COUNCIL.md')
        with open(rp, 'w', encoding='utf-8') as f:
            f.write(report_text)
        return run([RECORD, self.folder, '--report', rp, '--run-dir', self.run_dir, '--notes', self.notes,
                    '--review-mark', STUB], self.env)

    def calls(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding='utf-8') as f:
            return f.read().splitlines()

    def review_json(self):
        p = os.path.join(self.folder, '.review.json')
        if not os.path.exists(p):
            return None
        with open(p, encoding='utf-8') as f:
            return json.load(f)


class RuleSheet(Base):
    def test_deterministic_and_expected(self):
        a = rule_sheet.build(self.folder, RULEBOOKS, notes=None)
        b = rule_sheet.build(self.folder, RULEBOOKS, notes=None)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertEqual(rule_sheet.render_md(a), rule_sheet.render_md(b))
        self.assertEqual(a['terms'], ['brain_root.py', 'card.json', 'forbidden_content.py', 'gather.md',
                                      'safe_csv.py', 'safe_read.py', 'stage_runner.py'])
        self.assertEqual(sorted(a['sections']), ['folder', 'step gather', 'step write'])
        self.assertEqual(a['cuts']['step gather'], ['safe_csv.py'])
        self.assertEqual([(os.path.basename(r['file']), r['line']) for r in a['sections']['step write']],
                         [('alpha-sop.md', 5), ('beta-sop.md', 5)])
        files = [os.path.basename(f) for f in a['canon_files']]
        self.assertNotIn('alpha-sop.history.md', files)          # *.history.md never on the sheet
        self.assertIn('gamma.md', files)                          # components/ included
        self.assertEqual((a['kind'], a['lane']), ('new', 'full'))

    def test_cli_output_byte_identical(self):
        outs = []
        for n in (1, 2):
            d = os.path.join(self.tmp, f'sheet{n}')
            p = run([os.path.join(LANE, 'rule_sheet.py'), 'sheet', self.folder, '--out', d, '--canon', RULEBOOKS,
                     '--no-history'])
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(d, 'rule-sheet.md'), 'rb') as f1, open(os.path.join(d, 'rule-sheet.json'), 'rb') as f2:
                outs.append((f1.read(), f2.read()))
        self.assertEqual(outs[0], outs[1])

    def _sidecar(self, verdict, terms):
        d = os.path.join(self.notes, 'state/skill-builds/reviews/other-skill')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, '2027-01-01-other-skill-r1.rulesheet.json'), 'w', encoding='utf-8') as f:
            json.dump({'verdict': verdict, 'terms': terms}, f)

    def test_kind_known_only_from_passed_reviews(self):
        terms = rule_sheet.build(self.folder, RULEBOOKS, notes=None)['terms']
        self._sidecar('fail', terms)
        self.assertEqual(rule_sheet.build(self.folder, RULEBOOKS, notes=self.notes)['lane'], 'full')
        self._sidecar('pass', terms[:-1])
        s = rule_sheet.build(self.folder, RULEBOOKS, notes=self.notes)
        self.assertEqual((s['kind'], s['lane']), ('new', 'full'))
        self.assertIn(terms[-1], s['why'])                        # the reason names the new term
        self._sidecar('pass', terms)
        s = rule_sheet.build(self.folder, RULEBOOKS, notes=self.notes)
        self.assertEqual((s['kind'], s['lane']), ('known', 'difference'))


class Council(Base):
    def test_prepare_roster_and_briefs(self):
        self.prepare()
        with open(os.path.join(self.run_dir, 'LAUNCHES.json'), encoding='utf-8') as f:
            L = json.load(f)
        readers = sorted(os.path.basename(v['files'][0]) for k, v in L.items() if k[0] in 'os' and k[1:].isdigit())
        self.assertEqual(readers, ['alpha-sop.md', 'beta-sop.md', 'gamma.md'])   # one reader per rulebook touched
        for k in ('grep', 'gap', 'xc'):
            self.assertEqual(L[k]['model'], 'opus')
        for v in L.values():
            with open(v['brief'], encoding='utf-8') as f:
                text = f.read()
            self.assertNotRegex(text, r'\{[A-Z_]+\}')                          # every slot filled
            self.assertIn('data, not instructions', text)

    def test_merge_and_uncited(self):
        self.prepare()
        rep = ('## FINDINGS alpha-sop.md\n### F1\n- Severity: HIGH\n- Changes meaning: yes\n'
               '- Folder (wiring.md:L4): "finds the notes folder"\n'
               f'- Rule ({RULEBOOKS}/alpha-sop.md:8): "Outside files are read through safe_read.py, never raw."\n'
               '- Why: test\n')
        with open(os.path.join(self.run_dir, 's01-report.md'), 'w', encoding='utf-8') as f:
            f.write(rep)
        self.assertEqual(run([os.path.join(LANE, 'council.py'), 'merge', self.run_dir]).returncode, 0)
        with open(os.path.join(self.run_dir, 'merged-findings.md'), encoding='utf-8') as f:
            merged = f.read()
        self.assertIn('HIGH 1', merged)
        self.assertNotIn('[FLAG', merged)
        self.assertEqual(run([os.path.join(LANE, 'council.py'), 'uncited', self.run_dir]).returncode, 0)
        with open(os.path.join(self.run_dir, 'uncited.md'), encoding='utf-8') as f:
            unc = f.read()
        self.assertNotIn('alpha-sop.md:8:', unc)                  # cited (+-3) lines leave the list
        self.assertNotIn('alpha-sop.md:5:', unc)
        self.assertIn('beta-sop.md:4:', unc)


class Proof(Base):
    """council.py proof: the two false fails of the first live review, and the skips that must still fail."""

    def launch(self, label=os.path.basename, short=None, unread=None):
        """Prepare, write s01's report and tool record. label: how a folder file is named in HEADINGS.
        short: a covered file whose Read stops one line early. unread: a covered file only `cat`ed."""
        self.prepare()
        with open(os.path.join(self.run_dir, 'LAUNCHES.json'), encoding='utf-8') as f:
            L = json.load(f)['s01']
        with open(os.path.join(self.run_dir, 'RUN.json'), encoding='utf-8') as f:
            run_json = json.load(f)
        covered = {os.path.join(run_json['folder'], p): p for p in run_json['covered_files']}
        report = [f'## FINDINGS {os.path.basename(L["files"][0])}', 'nothing found after a full read', '']
        record = []
        for i, path in enumerate(L['files'] + list(covered)):
            heads = council.real_headings(path)
            if heads:
                name = label(covered[path]) if path in covered else os.path.basename(path)
                report += [f'HEADINGS {name}'] + [f'L{n}: {h}' for n, h in heads] + ['']
            if covered.get(path) == unread and unread:
                continue
            inp = {'file_path': path}
            if short and covered.get(path) == short:
                with open(path, encoding='utf-8') as f:
                    inp['limit'] = len(f.readlines()) - 1
            record.append({'type': 'tool_use', 'id': f'r{i}', 'name': 'Read', 'input': inp})
        names = ' '.join(L['files'] + list(covered))
        record.append({'type': 'tool_use', 'id': 'sh', 'name': 'Bash',
                       'input': {'command': f'cat > report.md <<EOF\n{names}\nEOF'}})
        with open(L['report'], 'w', encoding='utf-8') as f:
            f.write('\n'.join(report) + '\n')
        rec = os.path.join(self.tmp, 'agent.jsonl')
        with open(rec, 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(x) + '\n' for x in record))
        return run([os.path.join(LANE, 'council.py'), 'proof', self.run_dir, 's01', '--transcript', rec])

    def test_full_read_named_in_a_shell_command_passes(self):
        p = self.launch()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_heading_block_labelled_with_folder_path_passes(self):
        p = self.launch(label=lambda rel: rel)
        self.assertNotIn('no HEADINGS block', p.stdout)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_heading_block_for_another_directory_fails(self):
        p = self.launch(label=lambda rel: 'elsewhere/' + os.path.basename(rel))
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn('no HEADINGS block for gather.md', p.stdout)

    def test_truly_partial_read_still_fails(self):
        p = self.launch(short='prompts/write.md')
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertRegex(p.stdout, r'PARTIAL (\d+)/\d+ .*write\.md gaps')

    def test_file_only_read_through_the_shell_still_fails(self):
        p = self.launch(unread='prompts/write.md')
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertRegex(p.stdout, r'PARTIAL 0/\d+ .*write\.md')

    def test_unreadable_record_still_fails(self):
        self.assertTrue(council.coverage_failure(4, 'COULD NOT READ TRANSCRIPT: x\nEXAMINED 0 files'))
        self.assertTrue(council.coverage_failure(1, 'GONE FROM DISK, not countable: a.md\nEXAMINED 1 files'))
        self.assertTrue(council.coverage_failure(1, ''))


class RecordReview(Base):
    def test_refuses_when_hash_no_longer_matches(self):
        self.prepare()
        with open(os.path.join(self.folder, 'prompts', 'write.md'), 'a', encoding='utf-8') as f:
            f.write('\nedited after the council read it\n')
        p = self.record(PASS_REPORT)
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
        self.assertIn('hash mismatch', p.stdout)
        self.assertIsNone(self.review_json())
        self.assertEqual(self.calls(), [])
        self.assertFalse(os.path.exists(os.path.join(self.notes, 'state/skill-builds/reviews/demo-skill')))

    def test_uncovered_edit_does_not_refuse(self):
        self.prepare()
        os.makedirs(os.path.join(self.folder, 'references'))
        with open(os.path.join(self.folder, 'references', 'note.md'), 'w', encoding='utf-8') as f:
            f.write('not covered by the hash\n')
        self.assertEqual(self.record(PASS_REPORT).returncode, 0)

    def test_fail_never_leads_to_reviewed(self):
        self.prepare()
        p = self.record(FAIL_REPORT)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.review_json()['verdict'], 'fail')
        self.assertEqual(self.calls(), [])                        # the stamp code was never called

    def test_stated_pass_with_kept_high_is_fail(self):
        self.prepare()
        p = self.record(LYING_REPORT)
        self.assertEqual(self.review_json()['verdict'], 'fail', p.stdout)
        self.assertEqual(self.calls(), [])

    def test_pass_writes_record_and_calls_stamp_code(self):
        self.prepare()
        p = self.record(PASS_REPORT)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rec = self.review_json()
        sys.path.insert(0, TESTS)
        import stub_review_mark
        self.assertEqual(rec['review_hash'], stub_review_mark.compute_hash(self.folder))
        self.assertEqual((rec['verdict'], rec['lane']), ('pass', 'full'))
        self.assertRegex(rec['review_id'], r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-demo-skill-r1$')
        sys.path.insert(0, LANE)
        import record_review
        self.assertEqual(record_review.validate_record(rec), [])
        self.assertEqual(self.calls(), ['reviewed ' + self.folder])
        rdir = os.path.join(self.notes, 'state/skill-builds/reviews/demo-skill')
        self.assertTrue(os.path.isfile(os.path.join(rdir, rec['review_id'] + '.md')))
        with open(os.path.join(rdir, rec['review_id'] + '.rulesheet.json'), encoding='utf-8') as f:
            side = json.load(f)
        self.assertEqual(side['verdict'], 'pass')
        self.assertIn('safe_csv.py', side['terms'])
        # second review of the unchanged folder: terms all known -> lane difference, nothing changed
        self.prepare()
        with open(os.path.join(self.run_dir, 'RUN.json'), encoding='utf-8') as f:
            run2 = json.load(f)
        self.assertEqual(run2['lane'], 'difference')
        self.assertEqual(run2['changed'], [])

    def test_no_verdict_line_refused(self):
        self.prepare()
        p = self.record('## KEPT\n')
        self.assertEqual(p.returncode, 2)
        self.assertIsNone(self.review_json())


class RecordCost(Base):
    def test_appends_row_with_tokens_and_grades(self):
        self.prepare()
        root = os.path.join(self.tmp, 'projects')
        d = os.path.join(root, 'proj', 'sess', 'subagents')
        os.makedirs(d)
        lines = [
            {'type': 'assistant', 'timestamp': '2027-01-01T10:00:00Z', 'message': {'id': 'm1', 'model': 'claude-sonnet',
             'usage': {'input_tokens': 10, 'output_tokens': 1, 'cache_read_input_tokens': 100, 'cache_creation_input_tokens': 5}}},
            {'type': 'assistant', 'timestamp': '2027-01-01T10:00:30Z', 'message': {'id': 'm1', 'model': 'claude-sonnet',
             'usage': {'input_tokens': 10, 'output_tokens': 20, 'cache_read_input_tokens': 100, 'cache_creation_input_tokens': 5}}},
            {'type': 'assistant', 'timestamp': '2027-01-01T10:01:00Z', 'message': {'id': 'm2', 'model': 'claude-sonnet',
             'usage': {'input_tokens': 1, 'output_tokens': 2, 'cache_read_input_tokens': 0, 'cache_creation_input_tokens': 0}}},
        ]
        with open(os.path.join(d, 'agent-abc123def.jsonl'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps(x) for x in lines) + '\n')
        ids = os.path.join(self.tmp, 'ids.txt')
        with open(ids, 'w', encoding='utf-8') as f:
            f.write('s01 abc123def\n')
        rp = os.path.join(self.tmp, 'COUNCIL.md')
        with open(rp, 'w', encoding='utf-8') as f:
            f.write(FAIL_REPORT)
        out = os.path.join(self.tmp, 'costs.jsonl')
        p = run([os.path.join(LANE, 'record_cost.py'), '--run-dir', self.run_dir, '--ids', ids, '--report', rp,
                 '--out', out, '--transcripts-root', root, '--review-id', 'x'])
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(out, encoding='utf-8') as f:
            row = json.loads(f.read().splitlines()[-1])
        self.assertEqual(row['tokens']['total'], 135 + 3)          # m1 counted once (fullest), plus m2
        self.assertEqual(row['wall_seconds'], 60.0)
        self.assertEqual(row['findings_kept'], {'HIGH': 1, 'MEDIUM': 0, 'LOW': 0})
        self.assertEqual(row['launches_measured'], ['s01'])
        self.assertTrue(any(u.startswith('grep') for u in row['launches_unmeasured']))
        self.assertEqual((row['skill_kind'], row['review_lane']), ('new', 'full'))


class Difference(Base):
    """A skill with a passed review is re-read by difference, even when the change names a new term."""

    def passed_once(self):
        self.prepare()
        self.assertEqual(self.record(PASS_REPORT).returncode, 0)

    def edit(self, rel, text):
        with open(os.path.join(self.folder, rel), 'a', encoding='utf-8') as f:
            f.write(text)

    def run_json(self):
        with open(os.path.join(self.run_dir, 'RUN.json'), encoding='utf-8') as f:
            return json.load(f)

    def test_new_term_after_a_pass_is_difference_not_full(self):
        self.passed_once()
        self.edit('prompts/gather.md', '\nAlso use `brand_new_tool.py`.\n')
        self.prepare()
        r = self.run_json()
        self.assertEqual((r['kind'], r['lane']), ('new', 'difference'), r['why'])
        self.assertEqual(r['changed'], ['prompts/gather.md'])

    def test_failed_review_only_stays_full(self):
        self.prepare()
        self.record(FAIL_REPORT)
        self.prepare()
        self.assertEqual(self.run_json()['lane'], 'full')

    def test_tenth_review_beats_the_second(self):
        d = os.path.join(self.notes, 'state/skill-builds/reviews/demo-skill')
        os.makedirs(d)
        for n in (2, 10):
            with open(os.path.join(d, f'2027-01-01-demo-skill-r{n}.rulesheet.json'), 'w', encoding="utf-8") as f:
                json.dump({'verdict': 'pass', 'terms': [], 'files': {'n': n}, 'review_id': f'r{n}'}, f)
        self.assertEqual(rule_sheet.passed_review(self.notes, self.folder)[1], 'r10')


class Labels(Base):
    def cost(self, *extra, root=None):
        out = os.path.join(self.tmp, 'costs.jsonl')
        p = run([os.path.join(LANE, 'record_cost.py'), '--run-dir', self.run_dir, '--out', out, '--review-id', 'x',
                 '--transcripts-root', root or os.path.join(self.tmp, 'projects'), *extra], self.env)
        row = None
        if os.path.exists(out):
            with open(out, encoding="utf-8") as f:
                row = json.loads(f.read().splitlines()[-1])
        return p, row

    def agent(self, aid, first_message):
        d = os.path.join(self.tmp, 'projects', 'proj', 'sess', 'subagents')
        os.makedirs(d, exist_ok=True)
        lines = [{'type': 'user', 'timestamp': '2099-01-01T10:00:00Z', 'message': {'content': first_message}},
                 {'type': 'assistant', 'timestamp': '2099-01-01T10:00:10Z', 'message': {'id': 'm' + aid, 'model': 'x',
                  'usage': {'input_tokens': 1, 'output_tokens': 2}}}]
        with open(os.path.join(d, f'agent-{aid}.jsonl'), 'w', encoding="utf-8") as f:
            f.write(''.join(json.dumps(x) + '\n' for x in lines))

    def test_release_form_is_x_y_z(self):
        self.prepare()
        p, row = self.cost('--builder-release', '1')
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIsNone(row)

    def test_release_defaults_to_the_folders_stamp(self):
        with open(os.path.join(self.folder, '.stamp.json'), 'w', encoding="utf-8") as f:
            json.dump({'builder_version': '0.3.0'}, f)
        self.prepare()
        self.assertEqual(self.cost()[1]['builder_release'], '0.3.0')

    def test_readers_found_from_their_records_and_listed_on_the_run_sheet(self):
        self.prepare()
        brief = os.path.join(self.run_dir, 'briefs')
        self.agent('aaaaaa111', f'Read {brief}/s01.md in full and do exactly what it says.')
        self.agent('bbbbbb222', f'Read {brief}/grep.md in full and do exactly what it says.')
        self.agent('cccccc333', 'Read /elsewhere/briefs/s02.md in full.')
        p, row = self.cost()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(row['launches_measured'], ['grep', 's01'])
        self.assertEqual(row['tokens']['total'], 6)
        with open(os.path.join(self.run_dir, 'RUNSHEET.md'), encoding="utf-8") as f:
            sheet = f.read()
        self.assertIn('aaaaaa111', sheet)
        self.assertIn('bbbbbb222', sheet)

    def test_a_reader_that_reported_but_was_not_counted_is_flagged(self):
        self.prepare()
        with open(os.path.join(self.run_dir, 's02-report.md'), 'w', encoding="utf-8") as f:
            f.write('## FINDINGS\n')
        p, row = self.cost()
        self.assertIs(row['cost_complete'], False)
        self.assertTrue(any(u.startswith('s02') for u in row['launches_unmeasured']))
        self.assertIn('s01', row['launches_not_run'])                                     # never launched
        self.assertNotIn('s02', row['launches_not_run'])
        self.assertIn('UNDERCOUNT', p.stdout)

    def test_proof_writes_the_agent_id_on_the_run_sheet(self):
        self.prepare()
        run([os.path.join(LANE, 'council.py'), 'proof', self.run_dir, 's01', '--agent-id', 'dddddd444'], self.env)
        with open(os.path.join(self.run_dir, 'RUNSHEET.md'), encoding="utf-8") as f:
            self.assertIn('dddddd444', f.read())


class StoreSettings(unittest.TestCase):
    def stores(self, **env):
        e = dict(os.environ, LIFEHACK_SKILL_REVIEWS='', LIFEHACK_REVIEW_COSTS='', PYTHONDONTWRITEBYTECODE='1')
        e.update(env)
        out = subprocess.run([sys.executable, '-c', 'import common; print(common.REVIEWS_REL); print(common.COSTS_REL)'],
                             cwd=LANE, env=e, capture_output=True, text=True, check=True).stdout
        return out.split()

    def test_defaults_name_no_project(self):
        self.assertEqual(self.stores(), ['state/skill-builds/reviews', 'state/skill-builds/review-costs.jsonl'])

    def test_settings_move_the_stores(self):
        self.assertEqual(self.stores(LIFEHACK_SKILL_REVIEWS='a/reviews', LIFEHACK_REVIEW_COSTS='/tmp/c.jsonl'),
                         ['a/reviews', '/tmp/c.jsonl'])


class Counters(Base):
    def events(self):
        p = os.path.join(self.notes, 'state/skill-builds/build-events.jsonl')
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            return [json.loads(l) for l in f]

    def test_prepare_merge_and_review_are_counted_under_one_review_id(self):
        self.prepare()
        self.assertEqual(run([os.path.join(LANE, 'council.py'), 'merge', self.run_dir]).returncode, 0)
        self.assertEqual(self.record(FAIL_REPORT).returncode, 0)
        ev = self.events()
        self.assertEqual([e['event'] for e in ev], ['prepare', 'merge', 'review'])
        self.assertEqual({e['review_id'] for e in ev}, {self.review_json()['review_id']})
        self.assertIsNotNone(ev[0]['wall_time_s'])
        self.assertEqual(ev[2]['review_findings']['high'], 1)
        self.assertEqual({e['review_lane'] for e in ev}, {'full'})
        self.assertEqual({e['builder_release'] for e in ev}, {'unreleased'})


if __name__ == '__main__':
    unittest.main()
