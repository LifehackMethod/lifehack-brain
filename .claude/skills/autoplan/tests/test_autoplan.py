"""test_autoplan.py -- /autoplan's planning half, proven on toy folders in a temp dir (no model, no notes folder).

Run: python3 -m unittest discover -s <skill>/tests -p 'test_*.py'
(A copy kept outside the plugin runs with AUTOPLAN_PLUGIN_ROOT=<plugin root>.)

Each gate is seen FAILING on a planted bad copy before it is trusted on a good one. The H-numbers are the HIGH
findings of review run 1 (`2027-01-02-autoplan-r1`, KEPT K1-K12) each test proves fixed:
  K1  an unreviewed or failed design is never planned: the run stops at step 02 with the lane's commands or the
      findings, and no plan.md exists;
  K2/K10  the plan runner itself (build_run.sh, with a stub model) carries the whole filing phase out to "build
      done", Door 3 included, on an in-place upgrade;
  K3  archive comes before file when the old copy sits at the destination, and no repoint card names the live path;
  K4  the load check ignores cached plugin versions and this plugin's installed copy, and says yes on a good skill;
  K5  a plan holding only code-made cards and placeholders is not landable;  K6  the Review line is read from the
  review record and from what ran;  K7  whole checklists;  K8  the V2-era build list, count checked;  K9  his real
  run of the filed copy is a HUMAN card after filing, with a code receipt;  K11  every writer launch names opus;
  K12  rulebook-reserved stops and the job switch-on.
Every log, list, root and counters path is pointed into the temp dir, so nothing real is touched.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, 'scripts')
PLUGIN = os.path.abspath(os.environ.get('AUTOPLAN_PLUGIN_ROOT') or os.path.join(SKILL, '..', '..', '..'))
NEW_SKILL = os.path.join(PLUGIN, 'system', 'tools', 'new-skill.sh')
REVIEW_MARK = os.path.join(PLUGIN, 'system', 'parts', 'review_mark.py')
PLAN_RUNNER = os.path.join(PLUGIN, '.claude', 'skills', 'build', 'scripts', 'build_run.sh')
sys.path.insert(0, SCRIPTS)

STUB_CLAUDE = r'''#!/bin/bash
# stand-in for the model CLI: the plan runner's Door 1 and builder, answered by code (never a real model)
if [ "$1" = "--version" ]; then echo "0.0.0 (stub)"; exit 0; fi
p=""; while [ $# -gt 0 ]; do case "$1" in -p) p="$2"; shift 2;; *) shift;; esac; done
case "$p" in *SCOPE=*) echo "SCOPE=card REASON=stub";; *) id=$(printf '%s' "$p" | sed -n 's/.*plan card \([^:]*\):.*/\1/p'); echo "BUILT $id";; esac
'''


GREET = ('#!/usr/bin/env python3\n"""greet.py -- print a greeting."""\nimport sys\n'
         'print("hello " + (sys.argv[1] if len(sys.argv) > 1 else "friend"))\n')


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix='autoplan-test-')
        self.env = dict(os.environ,
                        AUTOPLAN_PLUGIN_ROOT=PLUGIN,
                        LIFEHACK_STAMP_LIST=os.path.join(self.td, 'stamped.txt'),
                        LIFEHACK_STAGE_GATE_LOG=os.path.join(self.td, 'stage-gate.jsonl'),
                        AUTOPLAN_GATE_LOG=os.path.join(self.td, 'autoplan-gate.jsonl'),
                        AUTOPLAN_COUNTERS_OUT=os.path.join(self.td, 'build-events.jsonl'),
                        AUTOPLAN_SKILL_ROOTS=os.path.join(self.td, 'cfg', 'skills'),
                        AUTOPLAN_READER_ROOTS=os.path.join(self.td, 'readers'),
                        CLAUDE_CONFIG_DIR=os.path.join(self.td, 'cfg'))
        self.env.pop('LIFEHACK_AUTOPLAN_GATE', None)   # a real enforce switch must not leak into a watch test
        os.makedirs(os.path.join(self.td, 'cfg', 'skills'))
        os.makedirs(os.path.join(self.td, 'readers'))
        self.notes = os.path.join(self.td, 'notes')
        os.makedirs(self.notes)
        self._saved = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)                  # in-process imports read the same roots

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.td, ignore_errors=True)

    @staticmethod
    def text(path):
        with open(path, encoding='utf-8') as f:
            return f.read()

    @staticmethod
    def put(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)

    def run_(self, args, env=None, **kw):
        return subprocess.run(args, capture_output=True, text=True, env=env or self.env, **kw)

    def hash_of(self, folder):
        h = json.loads(self.run_([sys.executable, REVIEW_MARK, 'hash', folder]).stdout)
        return h.get('hash') or h.get('review_hash') or h.get('current_hash')

    def toy(self, name='toy-greeter', reviewed=True, verdict='pass', wiring_extra=None, script=False):
        parent = os.path.join(self.td, 'drafts')
        os.makedirs(parent, exist_ok=True)
        p = self.run_(['bash', NEW_SKILL, name, '--into', parent, '--description',
                       'Use when the person asks for a greeting card for a friend.',
                       '--steps', 'gather-name,write-card', '--title', 'Toy Greeter'])
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        folder = os.path.join(parent, name)
        if script:                                   # executable code, so the plan runner's Door 3 can PASS it
            self.put(os.path.join(folder, 'scripts', 'greet.py'), GREET)
        if wiring_extra:
            w = os.path.join(folder, 'wiring.md')
            self.put(w, self.text(w).replace('## Tools\n', '## Tools\n\n' + wiring_extra + '\n', 1))
        if reviewed:
            rid = f'2027-01-02-{name}-r1'
            with open(os.path.join(folder, '.review.json'), 'w', encoding='utf-8') as f:   # the test stands in for the review lane
                json.dump({'review_id': rid, 'review_hash': self.hash_of(folder), 'verdict': verdict, 'lane': 'full',
                           'reviewed_at': '2027-01-02T00:00:00Z'}, f)
            if verdict == 'pass':
                r = self.run_([sys.executable, REVIEW_MARK, 'reviewed', folder])
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return folder

    def dry(self, folder, env=None):
        return self.run_([sys.executable, os.path.join(SCRIPTS, 'walk.py'), 'dry', folder,
                          '--workdir', os.path.join(self.td, 'work'), '--notes', self.notes, '--no-history'], env=env)

    def run_dir(self):
        runs = os.path.join(self.td, 'work', 'runs')
        return os.path.join(runs, sorted(os.listdir(runs))[-1])

    def skeleton(self):
        return self.text(os.path.join(self.run_dir(), 'gather', 'skeleton.plan.md'))


class Planning(Base):
    # ---- the proof: a dry walk on a toy REVIEWED folder produces a whole plan the plan runner accepts ----
    def test_dry_walk_on_reviewed_folder_lands_a_clean_plan(self):
        p = self.dry(self.toy())
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rd = self.run_dir()
        plan = self.text(os.path.join(rd, 'plan.md'))
        self.assertIn('Input status: REVIEWED', plan)
        for cid in ('F1', 'F3', 'F5', 'F6', 'F8'):
            self.assertIn(f'**{cid} ', plan)
        lint = self.run_([sys.executable, os.path.join(PLUGIN, 'system', 'tools', 'plan_lint.py'),
                          os.path.join(rd, 'plan.md')])
        self.assertEqual(lint.returncode, 0, lint.stdout)
        self.assertIn('PLAN-CLEAN', lint.stdout)
        self.assertIn('## Landed', self.text(os.path.join(rd, 'out', '08-land.md')))
        self.assertIn('PASS: every member is reviewed', self.text(os.path.join(rd, 'out', '02-canon-review.md')))

    # ---- K1: an unreviewed design is sent to the review lane, never planned ----
    def test_K1_unreviewed_input_is_reviewed_first_and_never_planned(self):
        folder = self.toy(reviewed=False)
        p = self.dry(folder)
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)             # stopped at the review, not a crash
        self.assertIn('WATCH-ONLY: /autoplan would refuse', p.stdout)      # the input itself is not refused
        self.assertIn('PLANNING STOPPED', p.stdout)
        rd = self.run_dir()
        self.assertFalse(os.path.exists(os.path.join(rd, 'plan.md')), 'a plan was written for an unreviewed design')
        self.assertFalse(os.path.exists(os.path.join(rd, 'gather', 'skeleton.plan.md')))
        out = self.text(os.path.join(rd, 'out', '02-canon-review.md'))
        self.assertIn('council.py', out)
        self.assertIn('prepare', out)
        self.assertIn('record_review.py', out)
        self.assertIn('fresh context (m7)', out.lower())
        log = [json.loads(l) for l in self.text(self.env['AUTOPLAN_GATE_LOG']).splitlines()]
        self.assertTrue(any(e['would_refuse'] and e['mode'] == 'watch' and e.get('dry') for e in log))
        # the runner itself refuses to move past step 02 while it says PLANNING STOPPED (code-held, not prose)
        adv = self.run_([sys.executable, os.path.join(PLUGIN, 'system', 'parts', 'stage_runner.py'),
                         '--workdir', os.path.join(self.td, 'work'), 'advance'])
        self.assertNotEqual(adv.returncode, 0, adv.stdout + adv.stderr)
        # and gather refuses on its own too
        import gather
        with self.assertRaises(SystemExit):
            gather.gather(rd, self.notes, history=False)

    def test_K1_failed_review_stops_planning_with_the_findings(self):
        folder = self.toy(verdict='fail')
        rid = '2027-01-02-toy-greeter-r1'
        self.put(os.path.join(self.notes, 'state/skill-builds/reviews/toy-greeter', rid + '.md'),
                 'VERDICT: fail\n\n## ONE PAGE\n\n1. **The toy greets nobody.** Fix: name the friend.\n\n## KEPT\n\n'
                 '- K1 · HIGH · changes meaning no · frame.md:3 · x · greet the friend by name · s01 F1\n')
        p = self.dry(folder)
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
        rd = self.run_dir()
        out = self.text(os.path.join(rd, 'out', '02-canon-review.md'))
        self.assertIn('FAILED: PLANNING STOPPED', out)
        self.assertIn('The toy greets nobody', out)
        self.assertIn('K1 · HIGH', out)
        self.assertFalse(os.path.exists(os.path.join(rd, 'plan.md')))

    def test_enforce_switch_refuses_only_when_set(self):
        import autoplan_lib as L
        folder = self.toy(reviewed=False)
        rd = os.path.join(self.td, 'rd')
        os.makedirs(os.path.join(rd, 'out'))
        L.write_json(os.path.join(rd, 'input.json'), {'input': folder, 'for': None, 'at': L.now()})
        out = os.path.join(rd, 'out', '01-intake.md')
        watch = self.run_([sys.executable, os.path.join(SCRIPTS, 'intake.py'), '--out', out])
        self.assertEqual(watch.returncode, 0, watch.stderr)
        enf = self.run_([sys.executable, os.path.join(SCRIPTS, 'intake.py'), '--out', out],
                        env=dict(self.env, LIFEHACK_AUTOPLAN_GATE='enforce'))
        self.assertEqual(enf.returncode, 3, enf.stdout + enf.stderr)

    # ---- K5: only a whole plan lands; planted bad plans are not landed ----
    def test_K5_tampered_filing_lint_defect_or_empty_plan_is_not_landed(self):
        self.assertEqual(self.dry(self.toy()).returncode, 0)
        rd = self.run_dir()
        import check_plan
        good = self.text(os.path.join(rd, 'plan.md'))
        self.assertTrue(check_plan.check(rd)['landable'])
        self.put(os.path.join(rd, 'plan.md'), good.replace('filing.py load', 'filing.py reviewed'))
        r = check_plan.check(rd)
        self.assertFalse(r['landable'])
        self.assertIn('F5', r['filing_changed'])
        conform = os.path.join(PLUGIN, 'system', 'tools', 'conform.py')
        self.put(os.path.join(rd, 'plan.md'), good.replace('`Verify: RUN` `python3 "' + conform,
                                                           '`Check:` `python3 "' + conform))
        self.assertFalse(check_plan.check(rd)['lint_clean'])
        # planted: the writer failed, so the plan is the skeleton alone (filing cards and placeholders)
        shutil.copy(os.path.join(rd, 'gather', 'skeleton.plan.md'), os.path.join(rd, 'plan.md'))
        r = check_plan.check(rd)
        self.assertTrue(r['lint_clean'], r['lint'])                  # the plan runner's gate alone would pass it
        self.assertFalse(r['landable'])
        self.assertGreater(r['placeholders'], 0)
        land = self.run_([sys.executable, os.path.join(SCRIPTS, 'land.py'), '--out',
                          os.path.join(rd, 'out', '08-land.md'), '--notes', self.notes])
        self.assertEqual(land.returncode, 1)
        self.assertIn('NOT LANDED', self.text(os.path.join(rd, 'out', '08-land.md')))
        # a missing answer-ids file reads as could-not-tell, never a pass
        self.put(os.path.join(rd, 'plan.md'), good)
        os.remove(os.path.join(rd, 'gather', 'answer-ids.json'))
        self.assertFalse(check_plan.check(rd)['landable'])

    # ---- K6: the Review line is read from what happened ----
    def test_K6_review_line_is_read_from_the_record_and_what_ran(self):
        self.assertEqual(self.dry(self.toy()).returncode, 0)
        plan = self.text(os.path.join(self.run_dir(), 'plan.md'))
        line = next(l for l in plan.splitlines() if l.startswith('> **Review:**'))
        self.assertIn('`2027-01-02-toy-greeter-r1` (verdict pass, lane full)', line)
        self.assertIn('plan readers NOT RUN (dry walk)', line)
        self.assertIn('blind check NOT RUN (dry walk)', line)
        self.assertNotIn('two reviewers', line)
        self.assertIn('the model is not checked by code', plan)

    # ---- K7, K8: the packet pushes whole checklists and the V2-era build list ----
    def test_K7_checklists_are_pushed_whole(self):
        import gather
        cl = gather.checklists([os.path.join(PLUGIN, 'canon', 'cron-jobs-sop.md')])
        self.assertEqual(len(cl), 1)
        text = cl[0][2]
        for h in ('## 1. Every time', '## 2. In these situations', '## 3. Good practice', '— end of checklist —'):
            self.assertIn(h, text)

    def test_K8_build_list_is_the_v2_ten_and_the_count_is_checked(self):
        import gather
        bl = gather.build_list()
        self.assertEqual(len(bl), 10)
        self.assertEqual(bl[1]['count'], 44)                        # the check that says no to correct work
        self.assertIn('says no to correct work', bl[1]['title'])
        src = self.text(os.path.join(PLUGIN, 'canon', 'canonical-principles-sop.md'))
        planted = re.sub(r'(?m)^10\. \*\*', '10 **', src, count=1)   # one item the parse cannot read
        bad = os.path.join(self.td, 'cps.md')
        self.put(bad, planted)
        with self.assertRaises(SystemExit):
            gather.build_list(bad)

    # ---- K11: every writer launch names opus ----
    def test_K11_every_writer_launch_names_opus(self):
        frame = self.text(os.path.join(SKILL, 'frame.md'))
        self.assertIn('never Sonnet or GLM', frame)
        for f in ('04-draft.md', '07-rewrite.md', '08-land.md'):
            t = self.text(os.path.join(SKILL, 'prompts', f))
            do = re.search(r'^## Do\n(.*?)^## Write', t, re.M | re.S).group(1)
            paras = re.split(r'\n(?=\d+\. |- )', do)
            for para in paras:
                if 'blind-check.md' in para:                        # the checker's own launch (sonnet, by design)
                    continue
                if re.search(r'writer', para, re.I) and re.search(r'\b(launch (it|one)|same brief|once more|go back)\b',
                                                                  para, re.I):
                    self.assertIn('opus', para, f'{f}: a writer launch without opus: {para[:160]!r}')
            self.assertNotRegex(t, r'name `plan-writer`')          # a named spawn is blocked by the guard

    # ---- K12: rulebook-reserved stops; the job switch-on is his card ----
    def test_K12_job_switch_on_is_his_stop(self):
        brief = self.text(os.path.join(SKILL, 'prompts', 'subagents', 'plan-writer.md'))
        self.assertIn('switch-on', brief)
        self.assertIn('rulebook reserves for the person', brief)
        self.assertIn('`off`', brief)
        p = self.dry(self.toy(wiring_extra='- `jobs.md` row `toy-greeter-daily`: runs the card every morning.'))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        sk = self.skeleton()
        self.assertRegex(sk, r'\*\*F7 Switch on the jobs of toy-greeter\*\* `Owner: HUMAN`')
        self.assertLess(sk.index('**F6 '), sk.index('**F7 '))


class FreshWindowAndWhere(Base):
    """Piece B3c: the two HIGHs of review run 2 (K1 the fresh-window route, K2 a Where: path the runner misreads)."""

    def stage(self, folder):
        """A real (not dry) run stopped at step 02 on an unreviewed folder, the way a drafting window reaches it."""
        work = os.path.join(self.td, 'work')
        st = self.run_([sys.executable, os.path.join(SCRIPTS, 'walk.py'), 'start', folder, '--workdir', work,
                        '--notes', self.notes])
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)
        rd = self.run_dir()
        for cmd in (['intake.py', '--out', os.path.join(rd, 'out', '01-intake.md'), '--no-conform'],
                    ['canon_review.py', 'status', '--out', os.path.join(rd, 'out', '02-canon-review.md'),
                     '--no-conform']):
            r = self.run_([sys.executable, os.path.join(SCRIPTS, cmd[0])] + cmd[1:])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return work, rd

    # ---- K1 (run 2): the printed fresh-window command works; the old `resume` route does not ----
    def test_fresh_window_command_printed_at_step_02_starts_a_fresh_run(self):
        folder = self.toy(reviewed=False)
        work, rd = self.stage(folder)
        out = self.text(os.path.join(rd, 'out', '02-canon-review.md'))
        how = out[out.index('## How the review runs'):]
        cmds = [c.strip() for c in re.findall(r'```\n(.*?)\n```', how, re.S) if 'walk.py' in c]
        self.assertEqual(len(cmds), 1, how[:1500])
        self.assertIn(' start ', cmds[0])
        self.assertNotRegex(how, r'stage_runner\.py[^\n`]*resume')       # never the runner's resume
        r = self.run_(['bash', '-c', cmds[0]])                            # the person pastes it in a new window
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r'Code word: RUN-[A-Z0-9]+')
        new_rd = re.search(r'^RUN FOLDER: (.+)$', r.stdout, re.M).group(1).strip()
        self.assertNotEqual(os.path.realpath(new_rd), os.path.realpath(rd))
        inp = json.loads(self.text(os.path.join(new_rd, 'input.json')))
        self.assertEqual(os.path.realpath(inp['input']), os.path.realpath(folder))
        self.assertEqual(os.path.realpath(inp['notes']), os.path.realpath(self.notes))
        self.assertTrue(os.path.isfile(os.path.join(work, '.stage-runner.json')), 'the old run was touched')
        # the fresh run walks its code steps to the same stop, with the lane's commands: nothing was lost
        for cmd in (['intake.py', '--out', os.path.join(new_rd, 'out', '01-intake.md'), '--no-conform'],
                    ['canon_review.py', 'status', '--out', os.path.join(new_rd, 'out', '02-canon-review.md'),
                     '--no-conform']):
            c = self.run_([sys.executable, os.path.join(SCRIPTS, cmd[0])] + cmd[1:])
            self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        self.assertIn('council.py', self.text(os.path.join(new_rd, 'out', '02-canon-review.md')))
        # the old route, as run 2 found it: no --choice exits 2; with it, a new window is refused (no person prompt)
        runner = [sys.executable, os.path.join(PLUGIN, 'system', 'parts', 'stage_runner.py'), '--workdir', work]
        self.assertEqual(self.run_(runner + ['resume']).returncode, 2)
        self.assertNotEqual(self.run_(runner + ['resume', '--choice', 'continue']).returncode, 0)

    def test_every_printed_runner_resume_carries_its_menu_word(self):
        for f in ['SKILL.md'] + [os.path.join('prompts', x) for x in sorted(os.listdir(os.path.join(SKILL, 'prompts')))
                                 if x.endswith('.md')]:
            t = self.text(os.path.join(SKILL, f))
            for span in re.findall(r'`[^`\n]*\bresume\b[^`\n]*`', t):
                if 'stage_runner' in span or span.startswith('`resume '):
                    self.assertIn('--choice continue', span, f'{f}: {span}')

    # ---- K2 (run 2): check_plan reads a Where: path exactly as the plan runner does ----
    def where_plan(self, where):
        if not getattr(self, '_landed', None):
            self.assertEqual(self.dry(self.toy()).returncode, 0)
            self._landed = self.text(os.path.join(self.run_dir(), 'plan.md'))
        rd = self.run_dir()
        plan = self._landed
        b1 = re.search(r'(\*\*B1 [^\n]*\n  `Where: )([^\n]*)`', plan)
        self.put(os.path.join(rd, 'plan.md'), plan[:b1.start(2)] + where + plan[b1.end(2):])
        import check_plan
        return check_plan.check(rd)

    def shell_where_path(self, where):
        """The runner's where_path itself, lifted out of build_run.sh and run in bash."""
        r = self.run_(['bash', '-c', 'eval "$(sed -n \'/^where_path() {/,/^}/p\' "$1")"; where_path "$2"', '-',
                       PLAN_RUNNER, where])
        return r.stdout.strip()

    def test_space_path_the_runner_reads_whole_lands(self):
        target = os.path.join(self.td, 'My Drive', 'skill', 's1.sh')
        self.put(target, 'echo hi\n')
        r = self.where_plan(target)
        self.assertEqual(r['where_misread'], [])
        self.assertTrue(r['landable'], r)
        new = os.path.join(self.td, 'My Drive', 'proof', 'toy.md')        # not on disk yet: read whole too
        self.assertEqual(self.where_plan(new + ' (new)')['where_misread'], [])
        self.assertEqual(self.shell_where_path(target), target)

    def test_space_path_the_runner_would_misread_is_refused_naming_the_whole_path(self):
        os.makedirs(os.path.join(self.td, 'My'))                          # a shorter piece of the path exists
        whole = os.path.join(self.td, 'My notes.md')
        self.assertEqual(self.shell_where_path(whole), os.path.join(self.td, 'My'))   # the runner's real misread
        r = self.where_plan(whole + ' (new)')
        self.assertFalse(r['landable'])
        self.assertEqual(len(r['where_misread']), 1, r['where_misread'])
        self.assertIn(f'`{whole}`', r['where_misread'][0])
        self.assertIn('B1', r['where_misread'][0])
        import check_plan
        text, _ = check_plan.render(r)
        self.assertIn('Not landable because', text)
        self.assertIn(whole, text)

    def test_check_plan_reads_the_runners_rule_never_a_copy(self):
        import check_plan
        rule = check_plan.runner_where_rule()
        self.assertIsNotNone(rule)
        self.assertIn(rule, self.text(PLAN_RUNNER))                       # lifted from the runner at check time
        for w in ('~/a b/c.md (new)', '/x/My Drive/f.md · /y/z.md', '/a/b.py — the parser', '`/p/q r.sh` (new)'):
            got = check_plan.runner_reads(rule, w.strip().lstrip('`').strip(), os.path.exists)
            self.assertEqual(got, self.shell_where_path(w.strip().lstrip('`').strip()), w)
        fake = os.path.join(self.td, 'build_run.sh')
        self.put(fake, '#!/bin/bash\necho no rule here\n')
        self.assertIsNone(check_plan.runner_where_rule(fake))


class AskWhoseOnce(Base):
    """K49 (EXTRAPOLATED, coordinator 2027-01-02): "who is it for?" is asked once, only when place and decisions.md
    disagree."""

    def intake(self, folder, extra=()):
        import autoplan_lib as L
        rd = os.path.join(self.td, 'rd-' + os.path.basename(folder))
        os.makedirs(os.path.join(rd, 'out'), exist_ok=True)
        if not os.path.isfile(os.path.join(rd, 'input.json')):
            L.write_json(os.path.join(rd, 'input.json'), {'input': folder, 'for': None, 'at': L.now()})
        r = self.run_([sys.executable, os.path.join(SCRIPTS, 'intake.py'), '--out', os.path.join(rd, 'out',
                       '01-intake.md'), '--no-conform'] + list(extra))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return rd, self.text(os.path.join(rd, 'out', '01-intake.md'))

    def test_place_and_decisions_agree_nothing_is_asked(self):
        folder = self.toy(reviewed=False)                                 # personal place, decisions.md present
        self.assertTrue(os.path.isfile(os.path.join(folder, 'decisions.md')))
        _, out = self.intake(folder)
        self.assertNotIn('ASK ONCE', out)

    def test_disagreement_asks_once_and_the_answer_is_recorded(self):
        folder = self.toy(reviewed=False)
        os.remove(os.path.join(folder, 'decisions.md'))                   # personal place, no decisions.md
        rd, out = self.intake(folder)
        self.assertIn('ASK ONCE: who is it for?', out)
        self.assertEqual(out.count('ASK ONCE'), 1)
        rd, out = self.intake(folder, ['--for', 'everyone'])
        self.assertNotIn('ASK ONCE', out)
        self.assertEqual(json.loads(self.text(os.path.join(rd, 'input.json')))['for'], 'everyone')
        state = json.loads(self.text(os.path.join(rd, 'out', 'intake.json')))
        self.assertEqual(state['members'][0]['whose'], 'everyone')
        self.assertEqual(state['ask_whose'], [])


class Filing(Base):
    def old_copy(self, root, name='toy-greeter', body='# old\n'):
        old = os.path.join(root, name)
        self.put(os.path.join(old, 'SKILL.md'), f'---\nname: {name}\n---\n{body}')
        return old

    # ---- K3: archive before file when the old copy sits at the destination ----
    def test_K3_archive_before_file_and_no_repoint_of_the_live_path(self):
        dest = self.old_copy(self.env['AUTOPLAN_SKILL_ROOTS'])        # the person's own skill, upgraded in place
        self.assertEqual(self.dry(self.toy()).returncode, 0)
        sk = self.skeleton()
        self.assertIn('**F2 Archive the old copy of toy-greeter before filing** `Owner: CHECKPOINT`', sk)
        self.assertIn('**F3 File toy-greeter for me** `Owner: CHECKPOINT`', sk)
        self.assertLess(sk.index('**F2 '), sk.index('**F3 '))
        self.assertNotIn('**F4 ', sk)
        self.assertNotIn(f'refs {dest}', sk)

    def test_K13_repoint_card_lists_live_readers_on_a_path_boundary(self):
        other = os.path.join(self.td, 'elsewhere', 'skills')
        old = self.old_copy(other)
        self.put(os.path.join(self.env['AUTOPLAN_READER_ROOTS'], 'job.sh'), f'bash "{old}/run.sh"\n')
        self.put(os.path.join(self.env['AUTOPLAN_READER_ROOTS'], 'near.sh'), f'bash "{old}-v2/run.sh"\n')
        env = dict(self.env, AUTOPLAN_SKILL_ROOTS=os.pathsep.join([self.env['AUTOPLAN_SKILL_ROOTS'], other]))
        os.environ.update(env)
        self.assertEqual(self.dry(self.toy(), env=env).returncode, 0)
        sk = self.skeleton()
        self.assertIn('**F4 Repoint the fixed-path readers of the old toy-greeter** `Owner: BUILD`', sk)
        self.assertIn('job.sh', sk)
        self.assertNotIn('near.sh', sk)

    # ---- K4: the load check counts only folders that load ----
    def test_K4_load_check_ignores_plugin_cache_versions(self):
        import autoplan_lib as L
        cfg = self.env['CLAUDE_CONFIG_DIR']
        cache = os.path.join(cfg, 'plugins', 'cache', 'lifehack-brain', 'lifehack-brain')
        for v in ('0.3.1', '0.3.39'):
            self.old_copy(os.path.join(cache, v, '.claude', 'skills'), 'toy-x')
        other = os.path.join(cfg, 'plugins', 'cache', 'other', 'other', '1.0.0')
        self.put(os.path.join(cfg, 'plugins', 'installed_plugins.json'), json.dumps({'version': 2, 'plugins': {
            'lifehack-brain@lifehack-brain': [{'installPath': os.path.join(cache, '0.3.39')}],
            'other@other': [{'installPath': other}]}}))
        filed = self.old_copy(os.path.join(cfg, 'skills'), 'toy-x', '# filed\n')
        os.environ.pop('AUTOPLAN_SKILL_ROOTS')
        self.assertEqual(L.loadable_copies('toy-x'), [filed])
        r = self.run_([sys.executable, os.path.join(SCRIPTS, 'filing.py'), 'load', 'toy-x', '--expect', filed],
                      env={k: v for k, v in self.env.items() if k != 'AUTOPLAN_SKILL_ROOTS'})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.old_copy(os.path.join(other, '.claude', 'skills'), 'toy-x')    # another plugin's copy DOES load
        self.assertEqual(len(L.loadable_copies('toy-x')), 2)

    # ---- K9: his real run of the FILED copy is a HUMAN card after filing, recorded by code ----
    def test_K9_real_run_of_the_filed_copy_is_his_card_with_a_code_receipt(self):
        self.assertEqual(self.dry(self.toy()).returncode, 0)
        sk = self.skeleton()
        self.assertRegex(sk, r'\*\*F6 His real run of the filed toy-greeter\*\* `Owner: HUMAN`')
        self.assertLess(sk.index('**F5 '), sk.index('**F6 '))
        self.assertLess(sk.index('**F6 '), sk.index('**F8 '))
        filing = [sys.executable, os.path.join(SCRIPTS, 'filing.py')]
        dest = self.toy('toy-filed')
        rc = os.path.join(self.td, 'proof', 'real.md')
        self.assertEqual(self.run_(filing + ['receipt-check', rc, '--what', 'real-run', '--dest', dest]).returncode, 1)
        self.assertEqual(self.run_(filing + ['receipt', rc, '--what', 'real-run', '--dest', dest, '--result', 'pass',
                                             '--note', 'it greeted Sam']).returncode, 0)
        self.assertEqual(self.run_(filing + ['receipt-check', rc, '--what', 'real-run', '--dest', dest]).returncode, 0)
        self.put(os.path.join(dest, 'frame.md'), self.text(os.path.join(dest, 'frame.md')) + '\nchanged\n')
        self.assertEqual(self.run_(filing + ['receipt-check', rc, '--what', 'real-run', '--dest', dest]).returncode, 1)

    # ---- K2, K10 (and K3 again): the plan runner itself carries the filing phase out ----
    def test_K2_plan_runner_carries_out_the_filing_phase(self):
        dest = self.old_copy(self.env['AUTOPLAN_SKILL_ROOTS'])        # in place: the hardest order case
        folder = self.toy(script=True)
        self.assertEqual(self.dry(folder).returncode, 0)
        rd = self.run_dir()
        plan = os.path.join(self.td, 'filing.plan.md')
        shutil.copy(os.path.join(rd, 'gather', 'skeleton.plan.md'), plan)   # Phase F alone, as code wrote it
        self.assertIn(f'Artifact: `{dest}`', self.text(plan))
        bindir = os.path.join(self.td, 'bin')
        self.put(os.path.join(bindir, 'claude'), STUB_CLAUDE)
        os.chmod(os.path.join(bindir, 'claude'), 0o755)
        env = dict(self.env, PATH=bindir + os.pathsep + self.env['PATH'],
                   BUILD_RUN_HOME=os.path.join(self.td, 'runhome'))
        import check_plan
        blocks = check_plan.card_blocks(self.text(plan))
        for cid, b in blocks.items():                                  # no BUILD card asks the builder to move
            if '`Owner: BUILD`' in b:
                self.assertNotRegex(b, r'filing\.py" (archive|file|receipt) |filing\.py\' (archive|file|receipt) ')
        args = ['bash', PLAN_RUNNER, plan, '--run-id', 't1']
        record = os.path.join(self.td, 'runhome', 't1', 'record.tsv')
        answer, seen = [], []
        for _ in range(20):
            r = self.run_(args + answer, env=env)
            if r.returncode != 70:
                break
            waiting = [l.split('\t') for l in self.text(record).splitlines() if '\twaiting\t' in l][-1][2]
            seen.append(waiting)
            if waiting != 'door1':                                     # the session runs the stop's command by code
                do = re.search(r'`Do:`(.*)', blocks[waiting]).group(1)
                for cmd in re.findall(r'`(python3 [^`]*filing\.py[^`]*)`', do):
                    c = self.run_(['bash', '-c', cmd], env=env)
                    self.assertEqual(c.returncode, 0, f'{waiting}: {cmd}\n{c.stdout}{c.stderr}')
            answer = ['--answer', 'yes']
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr + self.text(record))
        self.assertEqual(seen, ['door1', 'F1', 'F2', 'F3', 'F6'])
        self.assertIn('\tbuild\tdone\t', self.text(record))
        self.assertIn('door3 verdict=PASS', self.text(record))
        arch = [d for d in os.listdir(os.path.join(self.env['CLAUDE_CONFIG_DIR'], 'skills-archive'))]
        self.assertEqual(len(arch), 1)
        self.assertIn('# old', self.text(os.path.join(self.env['CLAUDE_CONFIG_DIR'], 'skills-archive', arch[0],
                                                      'SKILL.md')))
        self.assertTrue(os.path.isfile(os.path.join(self.env['CLAUDE_CONFIG_DIR'], 'skills-archive', arch[0],
                                                    'RETIRED.md')))
        self.assertEqual(self.hash_of(dest), self.hash_of(folder))

    def test_archive_and_file_refuse_rather_than_overwrite(self):
        filing = [sys.executable, os.path.join(SCRIPTS, 'filing.py')]
        root = self.env['AUTOPLAN_SKILL_ROOTS']
        old = self.old_copy(root)
        folder = self.toy()
        self.assertEqual(self.run_(filing + ['file', folder, old]).returncode, 1)          # occupied: refused
        arch = os.path.join(self.td, 'archive', 'toy-greeter-retired')
        self.assertEqual(self.run_(filing + ['archived', old, arch]).returncode, 1)      # not yet archived
        self.assertEqual(self.run_(filing + ['archive', old, arch, '--live', old]).returncode, 0)
        self.assertEqual(self.run_(filing + ['archived', old, arch]).returncode, 0)
        self.put(os.path.join(arch, 'SKILL.md'), 'tampered\n')                           # not whole any more
        self.assertEqual(self.run_(filing + ['archived', old, arch]).returncode, 1)
        unrev = self.toy('toy-unrev', reviewed=False)
        self.assertEqual(self.run_(filing + ['file', unrev, os.path.join(root, 'toy-unrev')]).returncode, 1)

    def test_bundle_members_each_get_filing_cards(self):
        a, b = self.toy('toy-one'), self.toy('toy-two')
        bundle = os.path.dirname(a)
        self.assertEqual(os.path.dirname(b), bundle)
        p = self.dry(bundle)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        plan = self.text(os.path.join(self.run_dir(), 'plan.md'))
        for cid in ('F1a', 'F3a', 'F5a', 'F6a', 'F1b', 'F3b', 'F5b', 'F6b'):
            self.assertIn(f'**{cid} ', plan)


if __name__ == '__main__':
    unittest.main()
