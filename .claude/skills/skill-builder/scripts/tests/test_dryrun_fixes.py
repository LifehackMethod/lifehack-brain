#!/usr/bin/env python3
"""Four small fixes from a live dry run. Wording tests: they look for the idea's key words. Invented content only."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *([".."] * 5)))
SKILL = os.path.join(REPO, ".claude", "skills", "skill-builder")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class QuestionFormat(unittest.TestCase):
    def test_house_style_shows_the_one_form_and_the_wrong_one_with_the_reason(self):
        t = read(REPO, "system", "templates", "skill-spec-form", "house-style.md").lower()
        self.assertIn("never put the bold around the number", t)
        self.assertIn("code and the person both rely on the numbers", t)

    def test_injected_text_has_one_example_and_the_reason(self):
        t = re.sub(r'"\s*\n\s*"', "", read(REPO, "system", "hooks", "lib", "sb_waves.py"))  # join split string literals
        self.assertIn("1. **When", t)
        self.assertIn("code and the person both rely on the numbers", t)


class StepLineInRolePlay(unittest.TestCase):
    def test_step4_names_the_persons_skill_step_line(self):
        t = read(SKILL, "prompts", "step-4-role-play-it.md")
        self.assertIn("Step <n> of your skill: <name>", t)
        self.assertIn("never \"You're on step N of 6\"", t)


class CanonLabel(unittest.TestCase):
    def test_harness_search_labels_by_location(self):
        t = read(SKILL, "prompts", "subagents", "harness-search.md")
        self.assertIn("only a file under `canon/`", t)
        self.assertIn("[machine guess · low confidence]", t)
        self.assertIn("[HITL · high confidence · ruling <n>]", t)

    def test_findings_format_elsewhere_says_the_same(self):
        t = read(SKILL, "prompts", "subagents", "handoff-note.md").lower()
        self.assertIn("only files under `canon/`", t)


class OpeningGuess(unittest.TestCase):
    def test_guess_is_about_purpose_not_name(self):
        t = read(SKILL, "prompts", "step-1-what-you-want.md").lower()
        self.assertIn("what the skill is for", t)
        self.assertIn("not just its name", t)


if __name__ == "__main__":
    unittest.main()
