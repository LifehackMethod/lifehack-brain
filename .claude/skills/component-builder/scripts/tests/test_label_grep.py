#!/usr/bin/env python3
"""Tests for the label grep: the planted cases are refused (message read), good and edge cases pass.

Planted paths are kept as a template and put together here, so no file in the repo holds one.
Each run appends one line to receipts/guards.txt.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "label_grep.py")
FIXTURES = os.path.join(HERE, "fixtures", "guards")
RECEIPT = os.path.join(HERE, "receipts", "guards.txt")
FILL = {"{ROOT}": "/", "{WHO}": "someone", "{DESK}": "Desk" + "top", "{CLOUD}": "Cloud",
        "{CLOUD_APP}": "Google" + "Drive", "{DRIVE}": "Drive", "{PRIVATE}": "Claude" + "Ops",
        "{STATE}": "state"}


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=60)


def filled_paths():
    with open(os.path.join(FIXTURES, "planted", "paths.template"), encoding="utf-8") as fh:
        text = fh.read()
    for key, value in FILL.items():
        text = text.replace(key, value)
    return text


def put(folder, rel, text):
    path = os.path.join(folder, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class LabelGrep(unittest.TestCase):
    def assert_message(self, line):
        self.assertTrue(line.startswith("FAIL: "), line)
        self.assertIn(". Do instead: ", line)
        self.assertIn(". Spec: SK1 ", line)

    def test_planted_labels_are_refused(self):
        r = run(os.path.join(FIXTURES, "planted"))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for line in r.stdout.splitlines():
            self.assert_message(line)
        for label in ("K" + "30", "FB " + "67", "FB-" + "11", "Q" + "8", "K" + "22",
                      "R" + "2", "E" + "15", "Q" + "4"):
            self.assertIn(f"'{label}'", r.stdout)
        self.assertIn("labels.md:1", r.stdout)
        self.assertIn("say the rule in plain words", r.stdout)

    def test_planted_paths_are_each_refused(self):
        for number, line in enumerate(filled_paths().splitlines(), 1):
            with tempfile.TemporaryDirectory() as tmp:
                put(tmp, "page.md", line + "\n")
                r = run(tmp)
                self.assertEqual(r.returncode, 1, f"template line {number} passed: {line}")
                self.assertIn("page.md:1 holds ", r.stdout)
                self.assert_message(r.stdout.splitlines()[0])
                self.assertIn("found at run time", r.stdout)

    def test_known_good_passes(self):
        r = run(os.path.join(FIXTURES, "good"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(r.stdout.startswith("PASS: 1 files"), r.stdout)

    def test_lookalikes_pass(self):
        r = run(os.path.join(FIXTURES, "edge"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_planted_folder_is_skipped_only_at_its_own_place(self):
        label = "see K" + "7\n"
        with tempfile.TemporaryDirectory() as tmp:
            put(tmp, "scripts/tests/fixtures/guards/planted/a.md", label)
            put(tmp, "ok.md", "fine\n")
            self.assertEqual(run(tmp).returncode, 0)
            put(tmp, "scripts/tests/fixtures/guards/other/a.md", label)
            r = run(tmp)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("guards/other/a.md:1", r.stdout)

    def test_label_in_a_file_name_and_hidden_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            put(tmp, ".notes-K" + "9.md", "fine\n")
            r = run(tmp)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("(the file name)", r.stdout)

    def test_unusable_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            for target in (tmp, os.path.join(tmp, "missing")):
                r = run(target)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assert_message(r.stdout.strip())


def receipt(result):
    try:
        commit = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"], capture_output=True,
                                text=True, timeout=20).stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        commit = "unknown"
    bad = len(result.failures) + len(result.errors)
    stamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    os.makedirs(os.path.dirname(RECEIPT), exist_ok=True)
    with open(RECEIPT, "a", encoding="utf-8") as fh:
        fh.write(f"test_label_grep.py | {stamp} | {'FAIL' if bad else 'PASS'} ({result.testsRun} tests, "
                 f"{bad} failed) | V2 commit {commit} | real label grep on fixture folders\n")


if __name__ == "__main__":
    outcome = unittest.main(exit=False).result
    receipt(outcome)
    sys.exit(0 if outcome.wasSuccessful() else 1)
