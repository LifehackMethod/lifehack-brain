"""Tests for stub_run.py and the stub parts: each outcome, resume, the recipe swap, refusals.

Each run of this module appends one receipt line to receipts/stub.txt. Everything run here is a
stub, except the recipe loader and the two checks the fixtures are fed to.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, "stub_run.py")
STUBS = os.path.join(HERE, "stubs")
FAMILY = os.path.join(HERE, "fixtures", "family")
SECOND = os.path.join(HERE, "fixtures", "recipe")
RECEIPT = os.path.join(HERE, "receipts", "stub.txt")
ENV = "COMPONENT_BUILDER_RECIPE"
TALLY = {"run": 0, "bad": 0}


def tearDownModule():
    head = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"],
                          capture_output=True, text=True, timeout=30).stdout.strip() or "unknown"
    os.makedirs(os.path.dirname(RECEIPT), exist_ok=True)
    result = "PASS" if TALLY["run"] and not TALLY["bad"] else "FAIL"
    with open(RECEIPT, "a", encoding="utf-8") as fh:
        fh.write(f"test_stub_run.py | {datetime.datetime.now().isoformat(timespec='seconds')} | {result} "
                 f"({TALLY['run']} tests, {TALLY['bad']} failed) | V2 commit {head} | stub: stub run and "
                 f"stub parts over the fixture family; real recipe loader, held-items check and seed mover\n")


def call(script, *args, recipe_env=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop(ENV, None)
    if recipe_env:
        env[ENV] = recipe_env
    return subprocess.run([sys.executable, script, *args], capture_output=True, text=True,
                          timeout=60, env=env)


def text_of(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class Base(unittest.TestCase):
    def run(self, result=None):
        result = result if result is not None else self.defaultTestResult()
        before = len(result.failures) + len(result.errors)
        super().run(result)
        TALLY["run"] += 1
        TALLY["bad"] += len(result.failures) + len(result.errors) > before
        return result

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.design = os.path.join(folder.name, "design")

    def stub_run(self, run, outcome, *extra, recipe_env=None):
        done = call(SCRIPT, "--design", self.design, "--run", run, "--outcome", outcome, *extra,
                    recipe_env=recipe_env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(done.stdout.strip().splitlines()), 1)
        return json.loads(done.stdout)

    def folder(self, name):
        return os.path.join(self.design, "runs", name)

    def refused(self, done, words):
        self.assertEqual(done.returncode, 2, done.stdout)
        for part in ("FAIL: ", "Do instead: ", "Spec: SK1 ", words):
            self.assertIn(part, done.stderr)


class Outcomes(Base):
    def check_files(self, name):
        for file in ("open.md", "register.md", "page-inputs.md"):
            self.assertEqual(text_of(self.folder(name), file).splitlines()[0], "STUB", file)

    def test_page_ready(self):
        out = self.stub_run("bite", "page-ready")
        self.assertEqual(out, {"outcome": "page-ready", "run": "bite-1", "resumed_from": None})
        self.check_files("bite-1")
        self.assertIn("page-first-line: none", text_of(self.folder("bite-1"), "page-inputs.md"))
        self.assertEqual(text_of(self.folder("bite-1"), "open.md").count("| ALWAYS-HIS |"), 2)

    def test_stopped_outcomes_mark_the_page(self):
        for number, outcome in enumerate(("unfinished", "could-not-decide"), 1):
            self.assertEqual(self.stub_run("meal", outcome)["outcome"], outcome)
            name = f"meal-{number}"
            self.check_files(name)
            self.assertIn("page-first-line: UNFINISHED", text_of(self.folder(name), "page-inputs.md"))
            self.assertIn(outcome, text_of(self.folder(name), "open.md"))
            self.assertIn("stopped:", text_of(self.folder(name), "progress", "rest.md"))
            self.assertFalse(os.path.exists(os.path.join(self.folder(name), "progress", "close.md")))

    def test_redrafted(self):
        self.assertEqual(self.stub_run("redraft", "redrafted")["run"], "redraft-1")
        self.assertIn("VERDICT PASS", text_of(self.folder("redraft-1"), "recheck-final.md"))

    def test_a_second_run_gets_its_own_folder(self):
        self.stub_run("bite", "page-ready")
        self.assertEqual(self.stub_run("bite", "page-ready")["run"], "bite-2")


class RealChecks(Base):
    def test_open_list_passes_the_held_items_check(self):
        self.stub_run("meal", "unfinished")
        done = call(os.path.join(SCRIPTS, "held_items.py"),
                    "--open", os.path.join(self.folder("meal-1"), "open.md"),
                    "--answers", os.path.join(FAMILY, "answers.md"),
                    "--pass", os.path.join(self.design, "held.pass"))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_specs_take_their_seeds_and_a_later_run_keeps_them(self):
        self.stub_run("meal", "page-ready")
        done = call(os.path.join(SCRIPTS, "seed_mover.py"),
                    "--component", os.path.join(self.design, "component.md"),
                    "--specs", os.path.join(self.design, "specs"),
                    "--list", os.path.join(self.design, "seed-copies.md"))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.stub_run("redraft", "redrafted")
        self.assertIn("seed-copy:start", text_of(self.design, "specs", "receipt-filer.md"))


class Resume(Base):
    def test_resume_after_an_unfinished_meal(self):
        self.stub_run("meal", "unfinished")
        out = self.stub_run("meal", "page-ready", "--resume", "rest")
        self.assertEqual(out, {"outcome": "page-ready", "run": "meal-1", "resumed_from": "rest"})
        self.assertIn("status: done", text_of(self.folder("meal-1"), "progress", "close.md"))
        self.assertIn("page-first-line: none", text_of(self.folder("meal-1"), "page-inputs.md"))

    def test_resume_takes_a_phase_number_and_may_stop_again(self):
        self.stub_run("bite", "could-not-decide")
        out = self.stub_run("bite", "unfinished", "--resume", "5")
        self.assertEqual((out["run"], out["resumed_from"]), ("bite-1", "reads"))

    def refuse_resume(self, run, phase, words):
        self.refused(call(SCRIPT, "--design", self.design, "--run", run, "--outcome", "page-ready",
                          "--resume", phase), words)

    def test_resume_refusals(self):
        self.refuse_resume("meal", "rest", "no meal run to go on from")
        self.stub_run("meal", "unfinished")
        self.refuse_resume("meal", "lunch", "is not a phase")
        self.refuse_resume("meal", "close", "past the phase reached")
        self.stub_run("meal", "page-ready")
        self.refuse_resume("meal", "rest", "nothing to go on from")


class Recipe(Base):
    def roles(self, name):
        return json.loads(text_of(self.folder(name), "run-roles.json"))

    def test_swap_shows_with_no_code_change(self):
        self.stub_run("bite", "page-ready")
        self.stub_run("bite", "page-ready", "--recipe", SECOND)
        self.stub_run("bite", "page-ready", recipe_env=SECOND)
        shipped, swapped, by_env = (self.roles(f"bite-{n}") for n in (1, 2, 3))
        self.assertEqual((shipped["recipe_version"], swapped["recipe_version"]), ("v0", "v1"))
        self.assertEqual(shipped["roles"]["cold-reader"], {"tier": "medium", "agent_type": "Explore"})
        self.assertEqual(swapped["roles"]["cold-reader"], {"tier": "small", "agent_type": "Explore"})
        self.assertEqual(swapped["roles"]["claims-reader"]["agent_type"], "lifehack-brain:archivist")
        self.assertEqual(by_env["roles"], swapped["roles"])
        self.assertEqual(set(shipped["roles"]), set(swapped["roles"]))
        self.assertEqual(json.loads(text_of(self.design, "run-roles.json")), by_env)

    def test_missing_recipe_is_refused(self):
        self.refused(call(SCRIPT, "--design", self.design, "--run", "bite", "--outcome", "page-ready",
                          "--recipe", os.path.join(self.design, "none")), "recipe was refused")
        self.assertFalse(os.path.exists(self.design))

    def test_unknown_outcome_is_refused(self):
        self.refused(call(SCRIPT, "--design", self.design, "--run", "bite", "--outcome", "done"),
                     "wrong command")


class Parts(Base):
    def setUp(self):
        super().setUp()
        os.makedirs(self.design)

    def part(self, name, *extra):
        return call(os.path.join(STUBS, name), "--design", self.design, *extra)

    def written(self, part, file):
        done = self.part(part)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(text_of(self.design, file).splitlines()[0], "STUB")
        return text_of(self.design, file)

    def answers(self, body):
        path = os.path.join(self.design, "answers.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        return path

    def test_each_part_writes_its_file(self):
        for part, file in (("reference_builder.py", "reference.md"), ("settled_guard.py", "guard.md"),
                           ("result_checker.py", "checks.md"), ("sk3_questions.py", "decided.md")):
            self.written(part, file)
        self.assertIn("ASK-1 | round 1", text_of(self.design, "questions.md"))
        self.assertIn("ASK-3 | round 2", text_of(self.design, "questions.md"))

    def test_round_regeneration(self):
        self.written("sk3_questions.py", "questions.md")
        done = self.part("sk3_regen.py", "--answers",
                         self.answers("ASK-1: one folder per shop\nASK-2: yes\n"))
        self.assertEqual(done.returncode, 0, done.stderr)
        questions = text_of(self.design, "questions.md")
        self.assertIn("ASK-1 | round 1 | SETTLED", questions)
        self.assertIn("ASK-3 | round 2 | CHANGED", questions)
        redraft = text_of(self.design, "redraft-list.md")
        self.assertIn("ASK-1", redraft)
        self.assertNotIn("ASK-2", redraft)

    def test_an_answer_settles_its_open_items_only_with_the_settles_lines(self):
        questions = self.written("sk3_questions.py", "questions.md")
        settles = dict(re.findall(r"^## (ASK-\d+) \|.*?^settles: ([^\n]+)$", questions, re.M | re.S))
        asked = {q: ids.split(", ") for q, ids in settles.items() if ids != "none"}

        def check(lines):
            return call(os.path.join(SCRIPTS, "held_items.py"), "--open", os.path.join(FAMILY, "open.md"),
                        "--answers", self.answers("\n".join(lines) + "\n"),
                        "--pass", os.path.join(self.design, "held.pass"))

        own = [f"{q}: no, keep it on this computer" for q in asked]
        done = check(own)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("OPEN-1, OPEN-2", done.stdout)
        done = check(own + [f"{i}: no, keep it on this computer" for ids in asked.values() for i in ids])
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        done = check(own + [f"{i}: accepted with approve all" for ids in asked.values() for i in ids])
        self.assertEqual(done.returncode, 1, done.stdout)

    def test_round_regeneration_refuses_unreadable_answers(self):
        self.written("sk3_questions.py", "questions.md")
        self.refused(self.part("sk3_regen.py", "--answers", self.answers("sure, fine\n")),
                     "holds no line")


class Family(Base):
    def test_fixture_family_is_complete(self):
        for file in ("description.md", "frame-answers.md", "pieces.md", "open.md", "answers.md",
                     "register.md", "page-inputs.md", "reuse-finds.md", "pasted-injection.txt",
                     "component.md", "specs/receipt-filer.md", "specs/warranty-watch.md",
                     "specs/spend-summary.md", "pages/page-good.md", "pages/page-bad-claims.md",
                     "pages/page-bad-cold.md"):
            self.assertTrue(text_of(FAMILY, file).strip(), file)


if __name__ == "__main__":
    unittest.main()
