#!/usr/bin/env python3
"""The dry walk: /component-builder's own card, end to end, on the shared runner's `start --dry`, on a toy desk.

What is real here: the start through the ONE shared starter (`system/hooks/lib/sb_start.py start --card ... --dry`), the
card, every step prompt as the runner renders it, the runner's checks (headings, words, code word, the forbid holds), the
skill's scripts, the shared drafting engine, conform, the review bundle. The walk runs under a made-up session id, so the
starter's run pointer is a test pointer, cleared at the end; it never points a real window at a temp run.
What is a stand-in (labelled): the person's words at the three talk stops, the system-check helper's answer, and the
decision set the model would write (the engine's toy fixture). The person's /next is simulated the way the mover hook
(system/hooks/run_step_hook.sh) does it: write the prompt id to mover.log, then `person-turn`, then `advance`, exactly
as the runner's own tests do. This runs only in a temp folder; it never touches a live run.

Plants (seen refusing first): a migration with no baseline cannot pass the open step; a conform FAIL cannot pass the
conform step. Both refusals come from the runner's own forbid check, exit 3.
The migration walk (Round 2 B1b) runs a toy desk migration end to end: intake finds the live copy, the prior draft and
both filed reviews by itself, the decision set carries a fate for every (review, id), the desk shape and each job's
answer, and the conform step passes only then; an intake fault holds the open step by name.

Run: python3 .claude/skills/component-builder/tests/test_dry_walk.py -v   (from the plugin root)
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
SKILL = os.path.abspath(os.path.join(HERE, ".."))
PLUGIN = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
RUNNER = os.path.join(PLUGIN, "system", "parts", "stage_runner.py")
STARTER = os.path.join(PLUGIN, "system", "hooks", "lib", "sb_start.py")
POINTER = os.path.join(PLUGIN, "system", "tools", "run_pointer.sh")
CARD = os.path.join(SKILL, "card.json")
ENGINE = os.path.join(PLUGIN, "system", "parts", "drafting", "draft.py")
GOOD = os.path.join(PLUGIN, "system", "parts", "drafting", "tests", "fixtures", "good-family.json")
OK, CHECKFAIL = 0, 3
CODE_RE = re.compile(r"(RUN-[0-9A-Z]{6})")

TALK = {
    "listen": ("## What it is for\n[stand-in] The plant desk makes sure every plant in the house gets water on time, "
               "without the person keeping a schedule in their head; once a week they see what is due.\n"
               "## What is wrong today\n[stand-in] Today it is a sticky note on the fridge; plants get forgotten when "
               "the week is busy, and nobody knows when the fern was last watered.\n"
               "## His words\n- 2027-01-02 SAID [stand-in]: I keep forgetting the fern, and the note is never right.\n"
               "## Played back\nThe desk tells you once a week which plants are due and logs what you did. "
               "Is that it? [stand-in] yes, that's it.\n"),
    "pieces": ("## The parts\n1. NEW plants-weekly: shows the due list and logs what was watered.\n"
               "2. NEW plants-add: adds one plant with how often it needs water.\n"
               "3. REUSE the shared step runner for the weekly skill's two steps (system/parts/stage_runner.py).\n"
               "## His answers\n- 2027-01-02 [stand-in]: both pieces now; no job, on demand only; nothing leaves "
               "the computer.\n## Held for him\nNone.\n"),
    "hand-off": ("## What was drafted\nTwo pieces, plants-weekly and plants-add, each a drafted folder under "
                 "family/, stamped drafted by code and passing the conform check.\n"
                 "## Held for you\nNone.\n"
                 "## Review hand-off\nThe bundle is review-bundle.json in the run folder; paste the line into a new "
                 "window, because the review never runs in the window that drafted the family. Nothing is reviewed, built "
                 "or switched on yet.\n"),
}


class Walk:
    def __init__(self, tmp):
        self.tmp = tmp
        self.wd = os.path.join(tmp, "run")
        os.makedirs(self.wd)
        self.env = dict(os.environ, LIFEHACK_STAMP_LIST=os.path.join(tmp, "stamped.txt"),
                        LIFEHACK_STAGE_GATE_LOG=os.path.join(tmp, "gate.jsonl"),
                        CLAUDE_CODE_SESSION_ID="cb-dry-walk-%d-%s" % (os.getpid(), os.path.basename(tmp)))
        self.code = None
        self.rd = None
        self.turn = 0
        self.log = []

    def py(self, args):
        q = subprocess.run([sys.executable] + args, capture_output=True, text=True, env=self.env)
        self.log.append({"cmd": [os.path.basename(a) if a.startswith("/") else a for a in args[:2]], "rc": q.returncode})
        return q

    def runner(self, *args):
        return self.py([RUNNER] + list(args) + ["--workdir", self.wd])

    def take_code(self, q):
        m = CODE_RE.search(q.stdout)
        if m:
            self.code = m.group(1)

    def status(self):
        return json.loads(self.runner("status", "--json").stdout)

    def run_dir(self):
        return os.path.join(self.wd, "runs", self.status()["run"])

    def write(self, rel, text):
        p = os.path.join(self.rd, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)

    def person_next(self):
        """What the mover hook does on a typed /next: log the prompt id, record the person's turn, advance."""
        self.turn += 1
        t = "dry-%d" % self.turn
        rd = self.run_dir()
        with open(os.path.join(rd, "mover.log"), "a", encoding="utf-8") as fh:
            fh.write(t + "\n")
        with open(os.path.join(rd, "person.log"), "a", encoding="utf-8") as fh:
            fh.write("%s\t0\n" % t)
        q = self.runner("person-turn", "--turn", t, "--cmd", "next")
        assert q.returncode == OK, q.stdout + q.stderr
        q = self.runner("advance", "--turn", t)
        self.take_code(q)
        return q

    def alone_next(self):
        q = self.runner("advance")
        self.take_code(q)
        return q


class TestDryWalk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cb-dry-")
        self.w = Walk(self.tmp)

    def tearDown(self):
        subprocess.run(["bash", POINTER, "clear"], capture_output=True, text=True, env=self.w.env)
        if os.environ.get("CB_KEEP_WALK"):
            print("\nwalk kept at", self.tmp)
        else:
            shutil.rmtree(self.tmp, ignore_errors=True)

    def start(self):
        q = self.w.py([STARTER, "start", "--card", CARD, "--workdir", self.w.wd, "--dry"])
        self.assertEqual(q.returncode, OK, q.stdout + q.stderr)
        self.assertNotIn("NO RUN", q.stdout)
        self.w.take_code(q)
        self.assertTrue(self.w.code, "no code word handed out at start")
        self.assertTrue(self.w.status()["dry"])
        self.w.rd = self.w.run_dir()
        return q

    def test_end_to_end_on_a_toy_desk(self):
        w = self.w
        self.start()
        sk = os.path.join(SKILL, "scripts")
        # 1 open (alone, CODE): a new family
        self.assertEqual(w.status()["stage"], "open")
        q = w.py([os.path.join(sk, "intake.py"), "--out", os.path.join(w.rd, "out", "open.md"), "--mode", "new", "--family", "toy-plants", "--code-word", w.code])
        self.assertEqual(q.returncode, OK, q.stderr)
        self.assertEqual(w.alone_next().returncode, OK)
        # 2 listen (talk, HIS STOP): the stand-in person's words, then their /next
        self.assertEqual(w.status()["stage"], "listen")
        w.write("out/listen.md", TALK["listen"] + "Code word: %s\n" % w.code)
        self.assertEqual(w.person_next().returncode, OK)
        # 3 system-check (alone, AI): code's shortlist for real; the helper's answer is a stand-in
        self.assertEqual(w.status()["stage"], "system-check")
        q = w.py([os.path.join(sk, "candidates.py"), "--text-file", os.path.join(w.rd, "out", "listen.md"),
                  "--out", os.path.join(w.rd, "system-candidates.md")])
        self.assertEqual(q.returncode, OK, q.stderr)
        w.write("out/system-check.md", "## Already in the harness\n[stand-in helper] Lifehack already does this: partly. "
                "The shared step runner runs any two-step skill; nothing in the plugin tracks plants.\n"
                "## Reuse, fix or new\n1. NEW plants-weekly. 2. NEW plants-add. 3. REUSE the step runner.\n"
                "## Searched\nCode's shortlist (system-candidates.md, the whole toolbox, register skills and shared "
                "parts) and the stand-in helper's read of the toolbox; words: plant, water, week, log.\n"
                "Code word: %s\n" % w.code)
        self.assertEqual(w.alone_next().returncode, OK)
        # 4 pieces (talk, HIS STOP)
        self.assertEqual(w.status()["stage"], "pieces")
        w.write("out/pieces.md", TALK["pieces"] + "Code word: %s\n" % w.code)
        self.assertEqual(w.person_next().returncode, OK)
        # 5 draft (alone, AI): the model's decision set is a stand-in (the engine's toy fixture); the engine is real
        self.assertEqual(w.status()["stage"], "draft")
        shutil.copy(GOOD, os.path.join(w.rd, "decisions.json"))
        q = w.py([ENGINE, "validate", os.path.join(w.rd, "decisions.json")])
        self.assertEqual(q.returncode, OK, q.stdout)
        q = w.py([ENGINE, "draft", os.path.join(w.rd, "decisions.json"), "--out", os.path.join(w.rd, "family"),
                  "--counters-out", os.path.join(self.tmp, "counters.jsonl")])
        self.assertEqual(q.returncode, OK, q.stdout)
        rep = json.loads(q.stdout)
        w.write("out/draft.md", "## Decision set\ndecisions.json in the run folder: %d parts, 2 findings each with a fate, 4 decisions asked at "
                "the two stops; validated by the engine with no faults.\n"
                "## Drafted\n%s\n## Engine faults\nNone.\nCode word: %s\n" % (
                    len(rep["parts"]), "\n".join("- %s: %d steps drafted, stamp rc %d, counter rc %d" % (
                        p["part"], p["steps_drafted"], p["birth"]["rc"], p["counter"]["rc"]) for p in rep["parts"]), w.code))
        self.assertEqual(w.alone_next().returncode, OK)
        # 6 conform (alone, CODE)
        self.assertEqual(w.status()["stage"], "conform")
        q = w.py([os.path.join(sk, "finish_check.py"), "--out", os.path.join(w.rd, "out", "conform.md"), "--code-word", w.code])
        self.assertEqual(q.returncode, OK, q.stderr)
        self.assertEqual(json.loads(q.stdout)["verdict"], "PASS", q.stdout)
        self.assertEqual(w.alone_next().returncode, OK)
        # 7 hand-off (talk, HIS STOP)
        self.assertEqual(w.status()["stage"], "hand-off")
        q = w.py([ENGINE, "bundle", os.path.join(w.rd, "family"), "--to", os.path.join(w.rd, "review-bundle.json")])
        self.assertEqual(q.returncode, OK, q.stdout + q.stderr)
        w.write("out/hand-off.md", TALK["hand-off"] + "Code word: %s\n" % w.code)
        q = w.person_next()
        self.assertEqual(q.returncode, OK, q.stdout)
        st = w.status()
        self.assertTrue(st.get("complete") or "complete" in json.dumps(st).lower(), st)
        v = w.runner("verify")
        self.assertEqual(v.returncode, OK, v.stdout)
        # the gate was skipped and logged dry
        gl = [json.loads(l) for l in open(os.path.join(self.tmp, "gate.jsonl"), encoding="utf-8")]
        self.assertTrue(gl and gl[0]["dry"] and not gl[0]["would_refuse"], gl)
        # every drafted part passes conform, each counted once
        with open(os.path.join(self.tmp, "counters.jsonl"), encoding="utf-8") as fh:
            self.assertEqual(len(fh.read().splitlines()), 2)
        with open(os.path.join(self.tmp, "walk-log.json"), "w", encoding="utf-8") as fh:
            json.dump(w.log, fh, indent=1)

    def test_plant_a_migration_with_no_baseline_is_refused_at_open(self):
        w = self.w
        self.start()
        q = w.py([os.path.join(SKILL, "scripts", "intake.py"), "--out", os.path.join(w.rd, "out", "open.md"), "--mode", "migrate", "--desk",
                  "toydesk-none", "--converter-model", "off", "--code-word", w.code])
        self.assertIn(q.returncode, (1, 3), "intake names a held or faulted open step by its exit code")
        q = w.alone_next()
        self.assertEqual(q.returncode, CHECKFAIL, q.stdout)
        self.assertIn("baseline-first", q.stdout)
        self.assertEqual(w.status()["stage"], "open")

    def test_plant_a_conform_fail_is_refused_at_conform(self):
        """Walk to the conform step, then plant a finding seen at intake that has no fate."""
        w = self.w
        self.start()
        sk = os.path.join(SKILL, "scripts")
        w.py([os.path.join(sk, "intake.py"), "--out", os.path.join(w.rd, "out", "open.md"), "--mode", "new", "--family", "toy-plants", "--code-word", w.code])
        w.alone_next()
        w.write("out/listen.md", TALK["listen"] + "Code word: %s\n" % w.code)
        w.person_next()
        w.py([os.path.join(sk, "candidates.py"), "--text-file", os.path.join(w.rd, "out", "listen.md"),
              "--out", os.path.join(w.rd, "system-candidates.md")])
        w.write("out/system-check.md", "## Already in the harness\n[stand-in helper] Lifehack already does this: partly. The shared step runner "
                "runs any two-step skill; nothing in the plugin tracks plants or a watering log.\n## Reuse, fix or new\n"
                "1. NEW plants-weekly. 2. NEW plants-add. 3. REUSE the runner.\n## Searched\nCode's shortlist and the "
                "toolbox, words plant water week log, all read by the stand-in helper in this walk only.\n"
                "Code word: %s\n" % w.code)
        w.alone_next()
        w.write("out/pieces.md", TALK["pieces"] + "Code word: %s\n" % w.code)
        w.person_next()
        shutil.copy(GOOD, os.path.join(w.rd, "decisions.json"))
        w.py([ENGINE, "draft", os.path.join(w.rd, "decisions.json"), "--out", os.path.join(w.rd, "family"), "--no-counters"])
        w.write("out/draft.md", "## Decision set\ndecisions.json in the run folder, two parts, two findings with fates, four decisions "
                "asked.\n## Drafted\nplants-weekly and plants-add, each written by the shared engine and stamped drafted "
                "by the engine in this walk, with one counter line each skipped on purpose (no counters in a plant).\n"
                "## Engine faults\nNone.\nCode word: %s\n" % w.code)
        self.assertEqual(w.alone_next().returncode, OK)
        with open(os.path.join(w.rd, "findings-seen.json"), "w", encoding="utf-8") as fh:
            json.dump({"findings": [{"id": "T-1", "source": "x"}, {"id": "M-9", "source": "planted"}]}, fh)
        w.py([os.path.join(sk, "finish_check.py"), "--out", os.path.join(w.rd, "out", "conform.md"), "--code-word", w.code])
        q = w.alone_next()
        self.assertEqual(q.returncode, CHECKFAIL, q.stdout)
        self.assertIn("finish-on-pass-only", q.stdout)
        self.assertEqual(w.status()["stage"], "conform")


    # ── Round 2 B1b: a toy desk migration, end to end ─────────────────────────────────────────────
    def world(self):
        sys.path.insert(0, HERE)
        import test_scripts
        wld = test_scripts.World(methodName="setUp")
        wld.setUp()
        self.addCleanup(wld.tearDown)
        self.w.env["LIFEHACK_DESK_LIST"] = wld.desk_list
        return wld, test_scripts

    def intake_args(self, wld, *extra):
        return [os.path.join(SKILL, "scripts", "intake.py"), "--out", os.path.join(self.w.rd, "out", "open.md"), "--mode",
                "migrate", "--desk", "toydesk", "--converter-model", "off", "--notes", wld.notes, "--personal-code", wld.pc,
                "--skill-root", wld.home_skills, "--baseline", wld.base, "--code-word", self.w.code] + list(extra)

    def test_migration_walk_on_a_toy_desk(self):
        w = self.w
        wld, ts = self.world()
        self.start()
        sk = os.path.join(SKILL, "scripts")
        q = w.py(self.intake_args(wld))
        self.assertEqual(q.returncode, OK, q.stdout + q.stderr)
        opened = open(os.path.join(w.rd, "out", "open.md"), encoding="utf-8").read()
        self.assertIn("5 open findings in all", opened)
        self.assertIn("as the old skill; prior draft, not the old skill", opened)
        self.assertEqual(w.alone_next().returncode, OK)
        w.write("out/listen.md", TALK["listen"] + "Code word: %s\n" % w.code)
        self.assertEqual(w.person_next().returncode, OK)
        w.py([os.path.join(sk, "candidates.py"), "--text-file", os.path.join(w.rd, "out", "listen.md"),
              "--out", os.path.join(w.rd, "system-candidates.md")])
        w.write("out/system-check.md", "## Already in the harness\n[stand-in helper] Lifehack already does this: partly. The shared "
                "step runner runs any two-step skill; nothing in the plugin tracks plants or a watering log.\n## Reuse, fix or new\n"
                "1. FIX toydesk-weekly as plants-weekly. 2. NEW plants-add. 3. REUSE the runner.\n## Searched\nCode's shortlist and "
                "the toolbox, words plant water week log, read by the stand-in helper in this walk only.\nCode word: %s\n" % w.code)
        self.assertEqual(w.alone_next().returncode, OK)
        w.write("out/pieces.md", TALK["pieces"].replace("no job, on demand only", "the nudge job: on demand only") + "Code word: %s\n" % w.code)
        self.assertEqual(w.person_next().returncode, OK)
        ds = ts.migration_decisions(os.path.join(w.rd, "findings-seen.json"), os.path.join(w.rd, "jobs-seen.json"))
        with open(os.path.join(w.rd, "decisions.json"), "w", encoding="utf-8") as fh:
            json.dump(ds, fh, indent=1)
        q = w.py([ENGINE, "draft", os.path.join(w.rd, "decisions.json"), "--out", os.path.join(w.rd, "family"), "--no-counters"])
        self.assertEqual(q.returncode, OK, q.stdout)
        self.assertTrue(os.path.isfile(os.path.join(w.rd, "family", "desk", "canon", "purpose.md")))
        w.write("out/draft.md", "## Decision set\ndecisions.json in the run folder: two parts, five findings each with a fate keyed "
                "by review and id, the desk shape and one job with its answer.\n## Drafted\nplants-weekly, plants-add and the "
                "desk shape under family/desk/, each written by the shared engine.\n## Engine faults\nNone.\nCode word: %s\n" % w.code)
        self.assertEqual(w.alone_next().returncode, OK)
        q = w.py([os.path.join(sk, "finish_check.py"), "--out", os.path.join(w.rd, "out", "conform.md"), "--code-word", w.code])
        self.assertEqual(json.loads(q.stdout)["verdict"], "PASS", q.stdout)
        self.assertEqual(w.alone_next().returncode, OK)
        q = w.py([ENGINE, "bundle", os.path.join(w.rd, "family"), "--to", os.path.join(w.rd, "review-bundle.json"),
                  "--findings-seen", os.path.join(w.rd, "findings-seen.json")])
        self.assertEqual(q.returncode, OK, q.stdout + q.stderr)
        b = json.load(open(os.path.join(w.rd, "review-bundle.json"), encoding="utf-8"))
        self.assertTrue(all(f.get("text") for f in b["findings"]), "every finding reaches the review with its text")
        w.write("out/hand-off.md", TALK["hand-off"] + "Code word: %s\n" % w.code)
        self.assertEqual(w.person_next().returncode, OK)
        self.assertEqual(w.runner("verify").returncode, OK)

    def test_plant_an_intake_fault_is_refused_at_open(self):
        w = self.w
        wld, _ = self.world()
        self.start()
        q = w.py(self.intake_args(wld, "--findings", os.path.join(self.tmp, "no-such-report.md")))
        self.assertEqual(q.returncode, 1)
        q = w.alone_next()
        self.assertEqual(q.returncode, CHECKFAIL, q.stdout)
        self.assertIn("intake-faults-named", q.stdout)
        self.assertEqual(w.status()["stage"], "open")


if __name__ == "__main__":
    unittest.main()
