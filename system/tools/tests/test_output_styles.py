#!/usr/bin/env python3
"""Shipped output styles are offered, never forced, and carry a clean header and body."""
import os, re, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DIR = os.path.join(ROOT, "output-styles")
NAMES = {"coordinator", "build-window"}


def load(name):
    t = open(os.path.join(DIR, name + ".md"), encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    assert m, name + ": no frontmatter"
    head = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)
    return {k: v.strip() for k, v in head.items()}, t


class OutputStyles(unittest.TestCase):
    def test_both_present_named_by_file(self):
        have = {f[:-3] for f in os.listdir(DIR) if f.endswith(".md")}
        self.assertEqual(NAMES, have)
        for n in NAMES:
            h, _ = load(n)
            self.assertEqual(h["name"], n)
            self.assertTrue(h["description"])

    def test_never_forced(self):
        for n in NAMES:
            _, t = load(n)
            self.assertNotIn("force-for-plugin", t)

    def test_keeps_coding_instructions(self):
        for n in NAMES:
            h, _ = load(n)
            self.assertEqual(h.get("keep-coding-instructions"), "true")

    def test_no_owner_names_or_paths(self):
        for n in NAMES:
            _, t = load(n)
            self.assertNotRegex(t, r"(?i)LOCKED by|GitHub|/Users/|~/")

    def test_person_is_not_he_or_his(self):
        for n in NAMES:
            _, t = load(n)
            self.assertNotRegex(t, r"(?i)\b(he|his|him|himself)\b")


if __name__ == "__main__":
    unittest.main()
