#!/usr/bin/env python3
"""Tests for build-skill-v2 Round 2 piece B4 in the shared starter (system/hooks/lib/sb_start.py): `--dry` passed through
to the runner, one start path for every carded skill (start_run / start_carded / the command-line door), and step aside
through per_turn() for ANY open run the mover finds. Each behaviour is shown FAILING FIRST on a planted bad copy of the
starter (a temp copy with ONE line sabotaged, loaded by path). Temp HOME, temp notes folder (LIFEHACK_ROOT); the gate log
goes to a temp file; the real notes folder is never read."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(TESTS_DIR))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
HOOKS = os.path.join(REPO, "system", "hooks")
LIB = os.path.join(HOOKS, "lib")
PARTS = os.path.join(REPO, "system", "parts")
STARTER = os.path.join(LIB, "sb_start.py")
SB_CARD = os.path.join(SKILL, "card.json")
PW_CARD = os.path.join(REPO, ".claude", "skills", "planning-weekly", "card.json")
for p in (PARTS, LIB):
    if p not in sys.path:
        sys.path.insert(0, p)
import stage_runner  # noqa: E402

_GATE = tempfile.mkdtemp(prefix="sbshared-gate.")
os.environ["LIFEHACK_STAGE_GATE_LOG"] = os.path.join(_GATE, "log.jsonl")
os.environ["LIFEHACK_STAGE_GATE_CONF"] = os.path.join(_GATE, "absent.conf")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def planted(td, old, new):
    src = open(STARTER, encoding="utf-8").read()
    assert src.count(old) == 1, "sabotage anchor not found: the starter changed shape"
    dst = os.path.join(td, "sb_start_planted.py")
    open(dst, "w", encoding="utf-8").write(src.replace(old, new))
    return load(dst, "sb_start_planted_%d" % int(time.time() * 1e6))


REAL = load(STARTER, "sb_start_real")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sbshared-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.brain = os.path.join(self.tmp, "notes")
        os.makedirs(self.home)
        os.makedirs(self.brain)
        self.saved = {k: os.environ.get(k) for k in ("HOME", "LIFEHACK_ROOT", "CLAUDE_CODE_SESSION_ID")}
        os.environ["HOME"] = self.home
        os.environ["LIFEHACK_ROOT"] = self.brain
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        self.addCleanup(self._restore)

    def _restore(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def record(self, wd):
        found = stage_runner.find_run(wd)
        rd = found[1] if os.path.isabs(found[1]) else os.path.join(found[0], found[1])
        return stage_runner.load_record(rd), rd

    def log_person(self, rd, pid):
        with open(os.path.join(rd, "person.log"), "a", encoding="utf-8") as f:
            f.write("%s\t%d\n" % (pid, int(time.time())))


class DryPassThroughTest(Base):
    def test_detect_carries_dry_and_leaves_every_other_form_as_today(self):
        self.assertEqual(REAL.detect("/skill-builder --dry monthly-budget"), ("normal", "--dry monthly-budget"))
        self.assertEqual(REAL.detect("/skill-builder --dry"), ("normal", "--dry"))
        self.assertEqual(REAL.detect("/skill-builder monthly-budget"), ("normal", "monthly-budget"))
        self.assertEqual(REAL.detect("/skill-builder"), ("normal", ""))
        self.assertEqual(REAL.detect("/skill-builder to make a thing"), ("normal", ""))
        self.assertEqual(REAL.detect("/skill-builder note a thing"), ("other", ""))
        self.assertEqual(REAL._split_dry("--dry monthly-budget"), (True, "monthly-budget"))
        self.assertEqual(REAL._split_dry("monthly-budget"), (False, "monthly-budget"))

    def test_failing_first_then_start_run_passes_dry_to_the_runner(self):
        bad = planted(self.tmp, '                + (["--dry"] if dry else []), sid)', "                , sid)")
        wb = os.path.join(self.tmp, "b")
        os.makedirs(wb)
        self.assertEqual(bad.start_run(HOOKS, PW_CARD, wb, "", "", dry=True).returncode, 0)
        self.assertNotIn("dry", self.record(wb)[0][0]["data"], "the planted copy must NOT pass --dry (else this proves nothing)")
        wg = os.path.join(self.tmp, "g")
        os.makedirs(wg)
        p = REAL.start_run(HOOKS, PW_CARD, wg, "", "", dry=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIs(self.record(wg)[0][0]["data"].get("dry"), True)
        self.assertIn("DRY RUN", p.stdout)

    def test_a_real_start_through_start_run_is_the_runner_start_as_before(self):
        wd = os.path.join(self.tmp, "r")
        os.makedirs(wd)
        p = REAL.start_run(HOOKS, SB_CARD, wd, "", "p-open")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        first = self.record(wd)[0][0]["data"]
        self.assertEqual(first.get("opening"), "p-open")       # the hook path passes the person's prompt id
        self.assertNotIn("dry", first)


class OneStarterTest(Base):
    def test_every_carded_skill_starts_the_same_way_through_start_carded(self):
        for name, card in (("skill-builder", SB_CARD), ("planning-weekly", PW_CARD)):
            wd = os.path.join(self.tmp, name)
            out = REAL.start_carded(stage_runner, HOOKS, card, wd, "", "", dry=True)
            self.assertIn(" RUN: step 1 of ", out[0], (name, out))
            self.assertTrue(out[1].startswith("full prompt: "), (name, out))
            lines, _ = self.record(wd)
            self.assertEqual(lines[0]["data"]["skill"], name)
            self.assertIs(lines[0]["data"].get("dry"), True)
            again = REAL.start_carded(stage_runner, HOOKS, card, wd, "", "")     # an open run is never touched
            self.assertIn("NO RUN", again[0])
            self.assertEqual(len(self.record(wd)[0]), 1)

    def test_the_command_line_door_starts_a_carded_skill_with_no_opening_prompt(self):
        wd = os.path.join(self.tmp, "cli")
        p = subprocess.run([sys.executable, STARTER, "start", "--card", PW_CARD, "--workdir", wd, "--dry"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("RUN: step 1 of 9", p.stdout)
        first = self.record(wd)[0][0]["data"]
        self.assertIs(first.get("dry"), True)
        self.assertNotIn("opening", first)


class StepAsideTest(Base):
    def run_of(self, card=PW_CARD, name="pw"):
        wd = os.path.join(self.tmp, name)
        out = REAL.start_carded(stage_runner, HOOKS, card, wd, "", "")
        self.assertIn(" RUN: ", out[0], out)
        return wd, self.record(wd)[1]

    def turn(self, mod, wd, rd, pid, prompt):
        self.log_person(rd, pid)                           # the mover logs every person prompt before per_turn
        return mod.per_turn(stage_runner, HOOKS, wd, "", pid, prompt, "")

    def notes(self):
        rows = []
        for root, _d, files in os.walk(self.brain):
            if "observe-index.jsonl" in files:
                rows += [json.loads(l) for l in open(os.path.join(root, "observe-index.jsonl"), encoding="utf-8")]
        return rows

    def test_failing_first_then_aside_files_his_words_for_any_carded_run_and_keeps_the_place(self):
        words = "the second question  is confusing\n\tand $(touch X) é"
        bad = planted(self.tmp, "            al = aside_turn(stage_runner, hooks, cwd, sid, pid, prompt)\n",
                      "            al = None\n")
        wb, rb = self.run_of(name="b")
        self.turn(bad, wb, rb, "p1", "aside: " + words)
        self.assertEqual(self.notes(), [], "the planted copy must file nothing (else this proves nothing)")
        wd, rd = self.run_of(name="g")
        before = stage_runner.derive(stage_runner.load_record(rd))
        out = self.turn(REAL, wd, rd, "p1", "aside: " + words)
        self.assertTrue(out and "ASIDE:" in out[0] and "Your place is kept" in out[0], out)
        rows = self.notes()
        self.assertEqual(len(rows), 1, rows)
        self.assertEqual(rows[0]["tag"]["skill"], "planning-weekly")
        self.assertEqual(rows[0]["tag"]["step"], "step-1")
        note = [os.path.join(r, f) for r, _d, fs in os.walk(self.brain) for f in fs if f.endswith(".note")][0]
        self.assertEqual(open(note, "rb").read(), words.encode("utf-8"))           # byte for byte, the command word removed
        # while open, an ordinary message is filed whole; a slash command is not; "back to it" closes
        self.turn(REAL, wd, rd, "p2", "and the ranking felt rushed")
        self.assertEqual(len(self.notes()), 2)
        self.assertIsNone(REAL.aside_turn(stage_runner, HOOKS, wd, "", "p3", "/s"))
        out = self.turn(REAL, wd, rd, "p4", "Back to it.")
        self.assertIn("back to it", out[0])
        after = stage_runner.derive(stage_runner.load_record(rd))
        self.assertEqual((after["cur"], after["code"]), (before["cur"], before["code"]))   # nothing moved, same code word
        self.assertFalse(after["aside"])
        self.assertEqual(self.turn(REAL, wd, rd, "p5", "an ordinary message"), [])      # not skill-builder, no aside: as today
        self.assertEqual(len(self.notes()), 2)

    def test_ordinary_words_never_open_an_aside(self):
        wd, rd = self.run_of()
        for i, t in enumerate(("aside from that, fine", "asides", "aside-by-side view", "back to it")):
            self.assertEqual(self.turn(REAL, wd, rd, "q%d" % i, t), [], t)
        self.assertEqual(self.notes(), [])
        self.assertFalse(any(l["event"] == "aside" for l in stage_runner.load_record(rd)))

    def test_no_run_means_no_aside(self):
        cwd = os.path.join(self.tmp, "empty")
        os.makedirs(cwd)
        self.assertIsNone(REAL.aside_turn(stage_runner, HOOKS, cwd, "", "p1", "aside: words"))


if __name__ == "__main__":
    unittest.main()
