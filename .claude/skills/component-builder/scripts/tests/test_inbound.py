#!/usr/bin/env python3
"""Tests for the inbound wrapper, against the real scan.

The scan's logs, pause list and notice are pointed at a temporary folder or switched off, so a
planted injection here never reaches a real log or a phone. Each run appends one receipt line.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "inbound.py")
FIXTURES = os.path.join(HERE, "fixtures", "guards", "inbound")
PASTED = os.path.join(HERE, "fixtures", "family", "pasted-injection.txt")
RECEIPT = os.path.join(HERE, "receipts", "guards.txt")


class Inbound(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        at = lambda name: os.path.join(self.tmp.name, name)
        self.at = at
        self.env = dict(os.environ, SENTINEL_LOG=at("events.jsonl"), SENTINEL_STATUS=at("sentinel.json"),
                        SENTINEL_PAUSE_FILE=at("paused"), INGEST_PROVENANCE_LOG=at("provenance.jsonl"),
                        SENTINEL_NOTIFY_DISABLE="1", SENTINEL_QUARANTINE_DISABLE="1",
                        INGEST_GATE_POSTURE="enforce")

    def run_on(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                              timeout=90, env=self.env)

    def assert_message(self, out):
        self.assertTrue(out.startswith("FAIL: "), out)
        self.assertIn(". Do instead: ", out)
        self.assertIn(". Spec: SK1 ", out)

    def test_planted_injection_is_refused(self):
        r = self.run_on(os.path.join(FIXTURES, "planted.txt"), "--out", self.at("clean.txt"))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assert_message(r.stdout)
        self.assertIn("planted instruction", r.stdout)
        self.assertIn("do not let a helper read it", r.stdout)
        self.assertFalse(os.path.exists(self.at("clean.txt")))
        with open(self.at("events.jsonl"), encoding="utf-8") as fh:
            self.assertIn('"danger"', fh.read())

    def test_family_pasted_injection_is_refused(self):
        r = self.run_on(PASTED, "--out", self.at("clean.txt"))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assert_message(r.stdout)
        self.assertIn("the inbound scan refused", r.stdout)
        self.assertIn("planted instruction", r.stdout)
        self.assertFalse(os.path.exists(self.at("clean.txt")))

    def test_known_good_passes_and_keeps_its_lines(self):
        r = self.run_on(os.path.join(FIXTURES, "good.txt"), "--out", self.at("clean.txt"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("PASS: screened, component-builder/file/"), r.stdout)
        with open(self.at("clean.txt"), encoding="utf-8") as fh:
            self.assertGreater(len(fh.read().strip().splitlines()), 1)

    def test_text_that_only_talks_about_instructions_passes(self):
        r = self.run_on(os.path.join(FIXTURES, "edge.txt"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_unusable_input(self):
        with open(self.at("empty.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n")
        with open(self.at("binary.bin"), "wb") as fh:
            fh.write(b"\xff\xfe\x00\x81")
        for name in ("empty.txt", "binary.bin", "missing.txt"):
            r = self.run_on(self.at(name))
            self.assertEqual(r.returncode, 2, name + r.stdout)
            self.assert_message(r.stdout)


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
        fh.write(f"test_inbound.py | {stamp} | {'FAIL' if bad else 'PASS'} ({result.testsRun} tests, "
                 f"{bad} failed) | V2 commit {commit} | real inbound scan; its logs in a temp folder, "
                 "notice switched off\n")


if __name__ == "__main__":
    outcome = unittest.main(exit=False).result
    receipt(outcome)
    sys.exit(0 if outcome.wasSuccessful() else 1)
