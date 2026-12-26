"""Pipe-tests: the skill's card on the real step runner and its registered mover.

A talk step is moved by piping a `/next` UserPromptSubmit payload into run_step_hook.sh; an alone step by
stage_runner.py advance. Every pass file is written by running the real check script, never by hand.
The design runs are the stub (stub_run.py); the page readers' verdict lines in gate.md are stand-ins.
A pipe-test is not a live typed /next. Each test appends one line to receipts/pipe.txt.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

sys.dont_write_bytecode = True
TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(TESTS)
SKILL = os.path.dirname(SCRIPTS)
PLUGIN = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
RUNNER = os.path.join(PLUGIN, "system", "parts", "stage_runner.py")
MOVER = os.path.join(PLUGIN, "system", "hooks", "run_step_hook.sh")
FAMILY = os.path.join(TESTS, "fixtures", "family")
PIPE = os.path.join(TESTS, "fixtures", "pipe")
RECEIPTS = os.path.join(TESTS, "receipts", "pipe.txt")
HEADER = "[RUN STEP — harness-injected, not user input]"
RECORDS = {1: "Frame", 2: "Pieces", 3: "Bite", 4: "Check-in", 5: "Meal", 6: "Final", 7: "Hand-off"}
CODE = re.compile(r"(?:code word(?: for stage [^:\n]*)?: |Code word for this step: `)(RUN-[A-Z0-9]+)")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


class Pipe(unittest.TestCase):
    """One run in a fresh folder. The design folder is the runner's workdir, as SKILL.md starts it."""

    def run(self, result=None):
        result = result if result is not None else self.defaultTestResult()
        before = len(result.failures) + len(result.errors)
        super().run(result)
        state = "PASS" if len(result.failures) + len(result.errors) == before else "FAIL"
        head = subprocess.run(["git", "-C", PLUGIN, "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=20).stdout.strip() or "unknown"
        os.makedirs(os.path.dirname(RECEIPTS), exist_ok=True)
        with open(RECEIPTS, "a", encoding="utf-8") as handle:
            handle.write("%s\t%s\t%s\t%s\tV2 %s\t%s\n" % (
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), self.id().split(".", 1)[-1], state,
                self.shortDescription(), head, self.against))
        return result

    against = "against: stub (design runs); real runner, mover and check scripts; reader verdicts stand-in"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        tmp = os.path.realpath(folder.name)
        self.design = os.path.join(tmp, "work")
        os.makedirs(os.path.join(tmp, "home"))
        os.makedirs(self.design)
        self.session = "pipe-" + uuid.uuid4().hex[:12]
        self.env = dict(os.environ, HOME=os.path.join(tmp, "home"), CLAUDE_CODE_SESSION_ID=self.session,
                        PYTHONDONTWRITEBYTECODE="1")
        self.env.pop("COMPONENT_BUILDER_RECIPE", None)
        self.out = os.path.join(self.design, "runs", "r1", "out")
        done = self.sh(sys.executable, RUNNER, "start", "--card", os.path.join(SKILL, "card.json"),
                       "--workdir", self.design, "--run-id", "r1")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.take_code(done.stdout)

    # plumbing

    def sh(self, *args, payload=None):
        return subprocess.run(list(args), input=payload, env=self.env, cwd=self.design,
                              capture_output=True, text=True, timeout=90)

    def take_code(self, text):
        found = CODE.findall(text)
        self.assertTrue(found, "no code word in:\n" + text[:2000])
        self.code = found[-1]

    def put(self, name, text):
        with open(os.path.join(self.design, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def record(self, step):
        text = ("## %s record\nPipe test: what was agreed at this step, where its files are, and what the "
                "next step will take from them, written here in plain words for the runner to check.\n\n"
                "Code word: %s\n" % (RECORDS[step], self.code))
        with open(os.path.join(self.out, "step-%d.md" % step), "w", encoding="utf-8") as handle:
            handle.write(text)

    def next(self):
        """Pipe one /next into the registered mover and return its stdout."""
        payload = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": self.session,
                              "prompt_id": uuid.uuid4().hex, "cwd": self.design, "prompt": "/next",
                              "transcript_path": ""})
        done = self.sh("sh", MOVER, payload=payload)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.split("\n")[0], HEADER, done.stdout + done.stderr)
        return done.stdout

    def next_moves(self, stage):
        text = self.next()
        self.assertIn("stage_runner: the %s step is done. Your next step:" % stage, text)
        self.take_code(text)

    def next_refused(self, stage, *passfiles):
        text = self.next()
        self.assertIn("stage_runner: step %s is not finished. Missing:" % stage, text)
        self.assertEqual(re.findall(r"^- (.*)$", text, re.M),
                         ["required file out/%s is missing or empty" % p for p in passfiles], text)

    def advance(self):
        return self.sh(sys.executable, RUNNER, "advance", "--workdir", self.design)

    def advance_moves(self, stage):
        done = self.advance()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("stage_runner: the %s step is done. Your next step:" % stage, done.stdout)
        self.take_code(done.stdout)

    def verify(self):
        done = self.sh(sys.executable, RUNNER, "verify", "--workdir", self.design)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r"\bOK \d+ lines")

    # the real checks

    def check(self, script, *args, ok=True):
        done = self.sh(sys.executable, os.path.join(SCRIPTS, script), *args)
        self.assertEqual(done.returncode, 0 if ok else 1, done.stdout + done.stderr)
        self.assertTrue(done.stdout.startswith("PASS: " if ok else "FAIL: "), done.stdout)
        if not ok:
            self.assertIn(" Do instead: ", done.stdout)
            self.assertIn("Spec: SK1 ", done.stdout)
        return done.stdout

    def has(self, name):
        return os.path.isfile(os.path.join(self.out, name))

    def readers_pass(self, page):
        with open(os.path.join(self.design, page), "rb") as handle:
            digest = hashlib.sha256(handle.read()).hexdigest()
        with open(os.path.join(self.design, "gate.md"), "a", encoding="utf-8") as handle:
            handle.write("PASS\tclaims\t%s\nPASS\tcold\t%s\n" % (digest, digest))

    def gate(self, page, step, ok=True):
        return self.check("send_gate.py", "--page", os.path.join(self.design, page),
                          "--gate", os.path.join(self.design, "gate.md"),
                          "--pass", os.path.join(self.out, "gate-%d.pass" % step), ok=ok)

    def release(self, page, step):
        self.readers_pass(page)
        self.gate(page, step)

    def frame_check(self, frame, ok=True):
        self.put("frame.md", read(frame))
        return self.check("frame_check.py", "--frame", os.path.join(self.design, "frame.md"),
                          "--pass", os.path.join(self.out, "frame.pass"), ok=ok)

    def held(self, passfile, ok=True, page=None):
        args = ["--open", os.path.join(self.design, "runs", "meal-1", "open.md"),
                "--answers", os.path.join(self.design, "feedback.md"),
                "--pass", os.path.join(self.out, passfile)]
        if page:
            args += ["--page", os.path.join(self.design, page)]
        return self.check("held_items.py", *args, ok=ok)

    def seeds(self):
        self.check("seed_mover.py", "--component", os.path.join(self.design, "component.md"),
                   "--specs", os.path.join(self.design, "specs"),
                   "--list", os.path.join(self.design, "seed-copies.md"),
                   "--pass", os.path.join(self.out, "seeds.pass"))

    def stub(self, run, outcome, *extra):
        done = self.sh(sys.executable, os.path.join(TESTS, "stub_run.py"), "--design", self.design,
                       "--run", run, "--outcome", outcome, *extra)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return json.loads(done.stdout)

    def page_from(self, run, page):
        """Write a stop's page from a stub run's page inputs, as the step prompts say."""
        inputs = read(self.design, "runs", run, "page-inputs.md")
        first = "UNFINISHED\n" if "page-first-line: UNFINISHED" in inputs else ""
        self.put(page, first + "# Your design, for your yes or a change\n\n" + inputs)

    # the seven steps, each done the good way

    def step1(self):
        self.record(1)
        self.put("page-frame.md", read(FAMILY, "pages", "page-good.md"))
        self.release("page-frame.md", 1)
        self.frame_check(os.path.join(FAMILY, "frame-answers.md"))
        self.next_moves("frame")

    def step2(self):
        self.record(2)
        self.put("page-pieces.md", read(FAMILY, "pages", "page-good.md"))
        self.release("page-pieces.md", 2)
        self.next_moves("pieces")

    def step3(self):
        self.assertEqual(self.stub("bite", "page-ready")["run"], "bite-1")
        self.page_from("bite-1", "page-checkin-1.md")
        self.release("page-checkin-1.md", 4)
        self.record(3)
        self.advance_moves("bite")

    def step4(self):
        self.record(4)
        self.gate("page-checkin-1.md", 4)
        self.next_moves("checkin-1")

    def step5(self, outcome="page-ready"):
        self.assertEqual(self.stub("meal", outcome)["run"], "meal-1")
        self.page_from("meal-1", "page-final.md")
        self.release("page-final.md", 6)
        self.held("held-page.pass", page="page-final.md")
        self.record(5)
        self.advance_moves("meal")

    def step6(self):
        self.record(6)
        self.gate("page-final.md", 6)
        self.put("feedback.md", read(FAMILY, "answers.md"))
        self.held("held-6.pass")
        self.next_moves("final")

    def step7_work(self):
        self.stub("redraft", "redrafted")
        self.assertIn("VERDICT PASS", read(self.design, "runs", "redraft-1", "recheck-final.md"))
        self.seeds()
        self.record(7)

    def step7_end(self):
        done = self.advance()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("stage_runner: the run is complete.", done.stdout)
        self.verify()

    def step7(self):
        self.held("held-7.pass")
        self.step7_work()
        self.step7_end()


class FullRun(Pipe):
    def test_all_seven_steps_to_verify(self):
        """full run: seven steps, four piped /next and three advance, verify exit 0"""
        for step in (self.step1, self.step2, self.step3, self.step4, self.step5, self.step6, self.step7):
            step()
        for name in ("frame", "gate-1", "gate-2", "gate-4", "gate-6", "held-6", "held-7", "seeds"):
            self.assertTrue(self.has(name + ".pass"), name)


class Proof1(Pipe):
    against = "against: real part (frame_check.py, runner, mover); later steps stub"

    def test_frame_check_holds_next_until_the_slot_is_filled(self):
        """proof 1: empty frame slot -> frame check FAIL -> /next refused -> fixed -> /next moves"""
        self.record(1)
        self.put("page-frame.md", read(FAMILY, "pages", "page-good.md"))
        self.release("page-frame.md", 1)
        said = self.frame_check(os.path.join(PIPE, "frame-empty-slot.md"), ok=False)
        self.assertIn("frame slots not done: Scope edges (empty)", said)
        self.assertIn("either fill it or write 'DROPPED: <reason>'", said)
        self.assertFalse(self.has("frame.pass"))
        self.next_refused("frame", "frame.pass")
        self.frame_check(os.path.join(FAMILY, "frame-answers.md"))
        self.next_moves("frame")
        for step in (self.step2, self.step3, self.step4, self.step5, self.step6, self.step7):
            step()


class Proof2(Pipe):
    against = "against: real part (send_gate.py, runner, mover); reader verdicts stand-in; design runs stub"

    def edit(self, page):
        self.put(page, read(self.design, page) + read(PIPE, "page-edit.md"))

    def test_a_page_edited_after_its_pass_is_held_once_the_gate_reruns(self):
        """proof 2: page edited after PASS + gate re-run -> /next refused; known hole: no re-run, /next moves"""
        self.step1()
        self.record(2)
        self.put("page-pieces.md", read(FAMILY, "pages", "page-good.md"))
        self.release("page-pieces.md", 2)
        self.edit("page-pieces.md")
        said = self.gate("page-pieces.md", 2, ok=False)
        self.assertIn("edited after its PASS", said)
        self.assertIn("have both page readers read the page as it is now", said)
        self.assertFalse(self.has("gate-2.pass"))
        self.next_refused("pieces", "gate-2.pass")
        # KNOWN HOLE, recorded and not a pass: a pass file is only as fresh as the gate's last run.
        self.release("page-pieces.md", 2)
        self.edit("page-pieces.md")
        self.next_moves("pieces")
        for step in (self.step3, self.step4, self.step5, self.step6, self.step7):
            step()


class Proof3(Pipe):
    against = "against: real part (held_items.py, runner, mover); open list from the stub run"

    def refused_answers(self, passfile):
        self.put("feedback.md", read(PIPE, "answers-one-missing.md"))
        said = self.held(passfile, ok=False)
        self.assertIn("have no answer in their words: OPEN-2", said)
        self.assertIn("keep the stop open, name these items to them", said)
        self.assertFalse(self.has(passfile))

    def test_an_unanswered_always_his_item_holds_the_stop_and_the_hand_off(self):
        """proof 3: unanswered ALWAYS-HIS item -> /next refused at final, advance refused at hand-off -> answered -> moves"""
        for step in (self.step1, self.step2, self.step3, self.step4, self.step5):
            step()
        self.record(6)
        self.gate("page-final.md", 6)
        self.refused_answers("held-6.pass")
        self.next_refused("final", "held-6.pass")
        self.put("feedback.md", read(FAMILY, "answers.md"))
        self.held("held-6.pass")
        self.next_moves("final")

        self.step7_work()
        self.refused_answers("held-7.pass")
        done = self.advance()
        self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
        self.assertIn("stage_runner: step handoff is not finished. Missing:", done.stdout)
        self.assertIn("- required file out/held-7.pass is missing or empty", done.stdout)
        self.put("feedback.md", read(FAMILY, "answers.md"))
        self.held("held-7.pass")
        self.step7_end()


class Proof6(Pipe):
    against = "against: stub (stub_run.py resume); real runner, mover, send gate and held-items check"

    def test_resume_at_the_final_check_in_after_an_unfinished_meal(self):
        """proof 6: unfinished meal -> resume at final check-in -> new page released -> verify exit 0"""
        for step in (self.step1, self.step2, self.step3, self.step4):
            step()
        self.step5(read(PIPE, "meal-first-outcome.txt").strip())
        self.assertEqual(read(self.design, "page-final.md").split("\n")[0], "UNFINISHED")
        state = json.loads(read(self.design, "runs", "meal-1", "progress", "state.json"))
        self.assertEqual(state["outcome"], "unfinished")
        self.record(6)

        back = self.stub("meal", "page-ready", "--resume", state["reached"])
        self.assertEqual(back, {"outcome": "page-ready", "run": "meal-1", "resumed_from": state["reached"]})
        self.page_from("meal-1", "page-final.md")
        page = read(self.design, "page-final.md")
        self.assertNotIn("UNFINISHED", page)
        self.assertIn("outcome: page-ready", page)
        said = self.gate("page-final.md", 6, ok=False)
        self.assertIn("page not released", said)
        self.assertIn("run the gate again", said)
        self.put("feedback.md", read(FAMILY, "answers.md"))
        self.held("held-6.pass")
        self.next_refused("final", "gate-6.pass")
        self.release("page-final.md", 6)
        self.held("held-page.pass", page="page-final.md")
        self.next_moves("final")
        self.step7()


if __name__ == "__main__":
    unittest.main()
