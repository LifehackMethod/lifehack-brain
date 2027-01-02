"""Run: python3 -m unittest tests/test_record.py   (BUILD_COUNTERS_RECORD=<copy> tests a planted bad copy)."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get('BUILD_COUNTERS_RECORD') or os.path.join(HERE, '..', 'record.py')
spec = importlib.util.spec_from_file_location('record_under_test', PATH)
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)


def good(event='draft', **over):
    r = {'skill': 'marc-checkin', 'event': event, 'builder_release': '0.1.0', 'skill_kind': 'new',
         'review_lane': 'full', 'review_id': None, 'tokens': {'input': 100, 'output': 20, 'cache': None},
         'wall_time_s': 12.5, 'his_minutes': {'value': 3, 'source': 'entered'}, 'steps_drafted': 4,
         'decisions_asked': 2, 'review_findings': None, 'real_use_faults': None}
    if event == 'review':
        r.update(review_id='2027-01-02-marc-checkin-r1', tokens=None, wall_time_s=None,
                 review_findings={'high': 1, 'other': 5, 'examined': 40})
    if event == 'real_use':
        r['real_use_faults'] = {'count': 0, 'observed': True}
    r.update(over)
    return r


def without(key):
    r = good()
    del r[key]
    return r


BAD = [
    ('missing_field', without('wall_time_s')),
    ('unknown_field', good(score=9)),
    ('unknown_field', good(recorded_at='2027-01-01T00:00:00Z')),
    ('bad_skill', good(skill='Marc Checkin')),
    ('bad_builder_release', good(builder_release='soon')),
    ('bad_event', good(event='ship')),
    ('bad_skill_kind', good(skill_kind='big')),
    ('bad_review_lane', good(review_lane='cheap')),
    ('bad_tokens', good(tokens={'input': -1, 'output': 0, 'cache': 0})),
    ('bad_tokens', good(tokens={'input': 1})),
    ('bad_wall_time_s', good(wall_time_s=float('nan'))),
    ('bad_his_minutes', good(his_minutes={'value': 3, 'source': 'guessed'})),
    ('bad_steps_drafted', good(steps_drafted=True)),
    ('bad_decisions_asked', good(decisions_asked='2')),
    ('review_findings_wrong_event', good(review_findings={'high': 0, 'other': 0, 'examined': 1})),
    ('bad_review_findings', good('review', review_findings={'high': 0, 'other': 0})),
    ('review_without_review_id', good('review', review_id=None)),
    ('review_cost_duplicated', good('review', wall_time_s=5)),
    ('real_use_faults_wrong_event', good('real_use', real_use_faults=None)),
    ('bad_real_use_faults', good('real_use', real_use_faults={'count': 0, 'observed': 'yes'})),
    ('unobserved_with_faults', good('real_use', real_use_faults={'count': 2, 'observed': False})),
]


class T(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = os.path.join(d.name, 'sub', 'build-events.jsonl')

    def cli(self, *args):
        return subprocess.run([sys.executable, PATH, *args, '--out', self.out], capture_output=True, text=True)

    def test_planted_bad_records_refused_by_name_and_not_written(self):
        for name, r in BAD:
            with self.subTest(name=name, record=r):
                p = self.cli('add', '--json', json.dumps(r))
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                self.assertIn(f'REJECTED {name}:', p.stderr)
                self.assertFalse(os.path.exists(self.out))

    def test_not_json_and_duplicate_field(self):
        for name, text in (('not_json', '{oops'), ('duplicate_field', '{"skill": "a", "skill": "b"}'),
                           ('not_an_object', '[1]')):
            self.assertIn(f'REJECTED {name}:', self.cli('add', '--json', text).stderr)

    def test_good_records_round_trip(self):
        sent = [good(e) for e in rec.EVENTS]
        for r in sent:
            p = self.cli('add', '--json', json.dumps(r))
            self.assertEqual(p.returncode, 0, p.stderr)
        rows, bad = rec.load(self.out)
        self.assertEqual(bad, [])
        self.assertEqual([{k: v for k, v in r.items() if k != 'recorded_at'} for r in rows], sent)

    def test_one_skill_is_not_enough_data_and_watched_is_kept_apart(self):
        rec.add(good(), self.out)
        rec.add(good('fix', tokens=None), self.out)
        rec.add(good('review'), self.out)
        rec.add(good('real_use', real_use_faults={'count': 2, 'observed': True}), self.out)
        rec.add(good('real_use', real_use_faults={'count': 0, 'observed': False}), self.out)
        p = self.cli('summary')
        self.assertEqual(p.returncode, 0, p.stderr)
        for s in ('Trend: not enough data', 'real use, watched: 2 faults in 1 uses', 'real use, not watched: 1 uses',
                  'tokens input: 300 (+1 unknown)', 'high 1, other 5, examined 40', '2027-01-02-marc-checkin-r1'):
            self.assertIn(s, p.stdout)

    def test_unlike_skills_stay_not_enough_data(self):
        rec.add(good(), self.out)
        rec.add(good(skill='other-skill', review_lane='difference'), self.out)
        self.assertIn('Trend: not enough data', self.cli('summary').stdout)

    def test_bad_stored_line_is_named_and_not_counted(self):
        rec.add(good(), self.out)
        with open(self.out, 'a', encoding="utf-8") as f:
            f.write(json.dumps(good(skill='planted-skill')) + '\n')      # no recorded_at
        p = self.cli('summary')
        self.assertEqual(p.returncode, 1)
        self.assertIn('REJECTED line 2: missing_field: recorded_at', p.stderr)
        self.assertNotIn('planted-skill', p.stdout)


class Shared(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = d.name
        self.out = os.path.join(d.name, 'ev.jsonl')

    def test_log_event_fills_the_unknowns_and_appends(self):
        row = rec.log_event('marc-checkin', 'draft', builder_release='0.1.0', wall_time_s=2, steps_drafted=5, out=self.out)
        self.assertEqual((row['steps_drafted'], row['tokens'], row['skill_kind']), (5, None, 'unassigned'))
        self.assertEqual(rec.load(self.out), ([row], []))

    def test_log_event_never_raises(self):
        self.assertIsNone(rec.log_event('Bad Name', 'draft', out=self.out))
        self.assertIsNone(rec.log_event('a', 'draft', nonsense=1, out=self.out))
        self.assertFalse(os.path.exists(self.out))

    def test_plan_event_is_counted(self):
        """/autoplan's record: a plan carries its cost and review_id, never review findings."""
        row = rec.log_event('marc-checkin', 'plan', review_id='2027-01-02-marc-checkin-r1', wall_time_s=90,
                            steps_drafted=4, decisions_asked=1, out=self.out)
        self.assertIsNotNone(row)
        self.assertEqual(rec.load(self.out), ([row], []))
        text = rec.summary([row])
        self.assertIn('plan 1', text)
        self.assertIn('wall time s: 90', text)
        self.assertIsNone(rec.log_event('marc-checkin', 'plan', out=self.out,
                                        review_findings={'high': 0, 'other': 0, 'examined': 1}))

    def test_release_of_reads_the_stamp_in_x_y_z(self):
        for value, want in (('1.2.3', '1.2.3'), ('1', 'unreleased'), (None, 'unreleased')):
            with open(os.path.join(self.d, '.stamp.json'), 'w', encoding="utf-8") as f:
                json.dump({'builder_version': value}, f)
            self.assertEqual(rec.release_of(self.d), want)

    def test_log_command_for_a_fix_step(self):
        p = subprocess.run([sys.executable, PATH, 'log', '--skill', 'marc-checkin', '--event', 'fix',
                            '--review-id', '2027-01-02-marc-checkin-r1', '--wall-time-s', '30',
                            '--his-minutes', '2', '--out', self.out], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows, bad = rec.load(self.out)
        self.assertEqual((rows[0]['event'], rows[0]['his_minutes']), ('fix', {'value': 2.0, 'source': 'entered'}))

    def test_env_setting_moves_or_switches_off_the_file(self):
        old = os.environ.get('LIFEHACK_BUILD_COUNTERS')
        self.addCleanup(lambda: os.environ.pop('LIFEHACK_BUILD_COUNTERS', None) if old is None
                        else os.environ.__setitem__('LIFEHACK_BUILD_COUNTERS', old))
        os.environ['LIFEHACK_BUILD_COUNTERS'] = self.out
        self.assertIsNotNone(rec.log_event('a', 'draft', notes=self.d))
        self.assertTrue(os.path.exists(self.out))
        os.environ['LIFEHACK_BUILD_COUNTERS'] = 'off'
        self.assertIsNone(rec.log_event('a', 'draft', notes=self.d))
        self.assertEqual(len(rec.load(self.out)[0]), 1)

    def test_default_events_file_names_no_project(self):
        old = os.environ.pop('LIFEHACK_BUILD_COUNTERS', None)
        if old is not None:
            self.addCleanup(os.environ.__setitem__, 'LIFEHACK_BUILD_COUNTERS', old)
        self.assertEqual(rec.events_path(None, '/n'), '/n/state/skill-builds/build-events.jsonl')


if __name__ == '__main__':
    unittest.main()
