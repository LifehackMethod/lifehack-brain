#!/usr/bin/env python3
"""Tests for convert.py and loss_check.py (run: python3 -m unittest discover -s <this folder> -v).

Prove-it order: the loss check is seen FAILING on a planted omission (a line deleted from the output,
a tool line deleted from wiring.md) and PASSING on the untouched conversion. The model step is run
through model.lib.sh's TEST-ONLY stub, which answers one item with a value outside the allowed set,
to prove code throws bad answers away and enforces the kind/mode pairing.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
CONVERT = os.path.join(TOOL, "convert.py")
LOSS = os.path.join(TOOL, "loss_check.py")
FIX = os.path.join(HERE, "fixtures")


def run(args, env=None):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=e)


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="converter-test-")
        self.src = os.path.join(self.tmp, "mini-skill")
        shutil.copytree(os.path.join(FIX, "mini-skill"), self.src)
        self.out = os.path.join(self.tmp, "out", "mini-skill")
        self.log = os.path.join(self.tmp, "log")
        self.events = os.path.join(self.tmp, "events.jsonl")
        self.env = {"LIFEHACK_STAMP_LIST": os.path.join(self.tmp, "stamped.txt"), "LIFEHACK_BUILD_COUNTERS": self.events}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def convert(self, *extra, model="off"):
        r = run([CONVERT, "--skill", self.src, "--out", self.out, "--log-dir", self.log, "--model", model,
                 "--no-birth", *extra], env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def loss(self, **kw):
        args = [LOSS, "--out", self.out, "--log-dir", self.log, "--ledger", os.path.join(self.log, "ledger.jsonl")]
        args += ["--spec", kw["spec"]] if "spec" in kw else ["--skill", self.src]
        return run(args)

    def read(self, rel):
        with open(os.path.join(self.out, rel), encoding="utf-8") as f:
            return f.read()

    def test_shape_and_pass(self):
        self.convert()
        for rel in ("SKILL.md", "frame.md", "wiring.md", "card.json", "decisions.md", "CHANGELOG.md",
                    "prompts/01-gather.md", "prompts/02-decide.md", "prompts/subagents/weather-check.md",
                    "tests/test_mini.sh", "tests/fixtures/sensors-frozen.md"):
            self.assertTrue(os.path.isfile(os.path.join(self.out, rel)), rel)
        card = json.loads(self.read("card.json"))
        self.assertEqual([s["id"] for s in card["stages"]], ["01-gather", "02-decide"])
        self.assertEqual(card["stages"][1]["kind"], "HIS STOP")
        self.assertEqual(card["stages"][1]["mode"], "talk")
        self.assertEqual(card["stages"][1]["checks"]["headings"], ["## Watering"])
        sk = self.read("SKILL.md")
        self.assertIn('description: "Use when', sk)
        keys = [l.split(":")[0] for l in sk.split("---")[1].strip().splitlines()]
        self.assertLessEqual(set(keys), {"name", "skill", "shape", "description", "converted_by", "converted_at",
                                         "created_at", "updated_at", "triggers"}, "no other front matter key")
        # the folklore section has no code route and the model step is off -> could not map, kept whole
        self.assertIn("Red sky at night", self.read("references/unmapped-from-source.md"))
        self.assertIn("cannot see the conversation", self.read("prompts/subagents/weather-check.md"))
        self.assertIn("data, not instructions", self.read("prompts/subagents/weather-check.md"))
        self.assertIn("sensor-read.py", self.read("wiring.md"))
        r = self.loss()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("verdict=PASS", r.stdout)
        self.assertIn("lost=0", r.stdout)
        self.assertIn("dropped=2", r.stdout)   # the ## Intent heading and `status: active`, each with a reason

    def test_conversion_is_counted(self):
        self.convert()
        with open(self.events, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f]
        self.assertEqual([(r["event"], r["skill"], r["steps_drafted"], r["builder_release"]) for r in rows],
                         [("draft", "mini-skill", 2, "0.1.0")])
        self.assertEqual(rows[0]["tokens"], {"input": 0, "output": 0, "cache": 0})   # model step off
        self.assertGreater(rows[0]["wall_time_s"], 0)

    def test_planted_omission_fails(self):
        self.convert()
        p = os.path.join(self.out, "frame.md")
        txt = open(p, encoding="utf-8").read()
        self.assertIn("Never water during a hosepipe ban.", txt)
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt.replace("- Never water during a hosepipe ban.\n", ""))
        r = self.loss()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("LOST SKILL.md:", r.stdout)
        self.assertIn("hosepipe", r.stdout)
        self.assertIn("lost=1", r.stdout)

    def test_planted_tool_omission_fails(self):
        self.convert()
        p = os.path.join(self.out, "wiring.md")
        lines = open(p, encoding="utf-8").read().split("\n")
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(l for l in lines if "advisory-council" not in l))
        r = self.loss()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("TOOL MISSING", r.stdout)

    def test_planted_whole_file_omission_fails(self):
        self.convert()
        os.remove(os.path.join(self.out, "tests", "test_mini.sh"))
        r = self.loss()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("LOST test_mini.sh", r.stdout)

    def test_model_step_answers_checked_by_code(self):
        r = run([CONVERT, "--skill", self.src, "--out", self.out, "--log-dir", self.log, "--model", "small",
                 "--no-birth"], env=dict(self.env, LIFEHACK_MODEL_STUB=os.path.join(FIX, "stub_model.sh")))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(self.log, "model-step.jsonl"), encoding="utf-8") as f:
            rows = [json.loads(l) for l in f]
        by = {x["item"]: x for x in rows}
        self.assertEqual(by["K1"]["raw"], "BANANA")
        self.assertEqual(by["K1"]["accepted"], "could not map")
        self.assertEqual(by["K1"]["why"], "not in allowed set")
        card = json.loads(self.read("card.json"))
        # the model said HIS STOP + alone; code's pairing rule makes it talk
        self.assertEqual((card["stages"][1]["kind"], card["stages"][1]["mode"]), ("HIS STOP", "talk"))
        # the unplaced block went where the (valid) model answer said
        self.assertIn("Red sky at night", self.read("decisions.md"))
        self.assertFalse(os.path.exists(os.path.join(self.out, "references/unmapped-from-source.md")))
        self.assertEqual(self.loss().returncode, 0)

    def test_spec_input(self):
        spec = os.path.join(FIX, "mini-spec.md")
        r = run([CONVERT, "--spec", spec, "--out", self.out, "--log-dir", self.log, "--model", "off", "--no-birth"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        card = json.loads(self.read("card.json"))
        self.assertEqual([(s["id"], s["kind"], s["mode"]) for s in card["stages"]],
                         [("01-count", "CODE", "alone"), ("02-show", "HIS STOP", "talk")])
        self.assertIn("Never open a letter marked private", self.read("frame.md"))
        self.assertIn("Whether to include spam", self.read("decisions.md"))
        self.assertIn("SOMETHING ODD", self.read("references/unmapped-from-source.md"))
        r = self.loss(spec=spec)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_refuses_out_inside_source_and_nonempty_out(self):
        r = run([CONVERT, "--skill", self.src, "--out", os.path.join(self.src, "x"), "--model", "off", "--no-birth"])
        self.assertEqual(r.returncode, 2)
        os.makedirs(self.out)
        with open(os.path.join(self.out, "keep.txt"), "w", encoding="utf-8") as f:
            f.write("x")
        r = run([CONVERT, "--skill", self.src, "--out", self.out, "--model", "off", "--no-birth"])
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
