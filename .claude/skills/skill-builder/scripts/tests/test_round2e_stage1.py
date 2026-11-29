#!/usr/bin/env python3
"""Round 2e, stage one: the house style (A), the three spec templates (B), the labels and the code that reads them (C).
Every test reads the real files of this repo; each was run first on the old files and failed. stdlib unittest only."""

import os
import re
import sys
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(TESTS_DIR))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
FORM_DIR = os.path.join("system", "templates", "skill-spec-form")
HOUSE = os.path.join(FORM_DIR, "house-style.md")
SKILL_SPEC = os.path.join(FORM_DIR, "skill-spec.md")
COMPONENT_SPEC = os.path.join("system", "templates", "component-page-template.md")
TOOL_SPEC = os.path.join("system", "templates", "tool-spec.md")
THREE = (SKILL_SPEC, COMPONENT_SPEC, TOOL_SPEC)
KEY_WORDS = "KEY: the three labels"
KEY_BODY = "Every line an AI writes into a spec ends with exactly one of three labels"


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


class HouseStyleTest(unittest.TestCase):
    def test_three_questions_a_round_and_three_to_four_a_page(self):
        s = read(HOUSE)
        self.assertNotIn("at most four", s.lower())
        self.assertIn("<at most three, most leveraged first", s)
        self.assertIn("At most three, most leveraged first", s)
        self.assertTrue(re.search(r"three\s+to four a page", s), "step 3's three to four a page")

    def test_the_naming_rule_is_there_with_the_dash_and_the_in_form(self):
        s = read(HOUSE)
        for w in ("component-spec", "skill-spec", "tool-spec", "skill-builder (in component-builder)",
                  "tool-builder (in component-builder)", "tool-builder (in skill-builder)"):
            self.assertIn(w, s)

    def test_the_key_lives_here_once_with_all_three_labels_and_the_label_rules(self):
        s = read(HOUSE)
        self.assertEqual(s.count(KEY_WORDS), 1)
        self.assertEqual(s.count(KEY_BODY), 1)
        for w in ("[machine guess · low confidence]", '[from canon · high confidence · <file> "<short quoted phrase>"]',
                  "[HITL · high confidence · ruling <n>]", "One label per line", "the weakest label wins",
                  "coordinator decision", "unlabelled", "each step header gets one label", "Old marks"):
            self.assertIn(w, s)
        # the draft's copy-wording must be gone: the house style is the one home, nothing repeats it
        self.assertNotIn("the same words in every", s)
        self.assertNotIn("the three templates repeat", s)

    def test_old_marks_paragraph_keeps_builders_choice_done_and_ruled_as_hitl(self):
        s = read(HOUSE)
        old = s[s.index("**Old marks**"):]
        old = old[:old.index("\n\n")]
        for w in ("[builder's choice]", "[ruled]", "[stale]", "still counts as done", "never does"):
            self.assertIn(w, old)

    def test_altitudes_not_levels_inside_a_spec(self):
        s = read(HOUSE)
        self.assertIsNone(re.search(r"(?i)three levels|each level", s))
        self.assertIn("The three altitudes in every spec", s)


if __name__ == "__main__":
    unittest.main()
