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


class TemplatesTest(unittest.TestCase):
    def test_the_three_templates_are_installed_and_the_old_form_is_archived_with_a_readme(self):
        for t in THREE:
            self.assertTrue(os.path.isfile(os.path.join(REPO, t)), t)
        self.assertFalse(os.path.exists(os.path.join(REPO, FORM_DIR, "skill-spec-form-v2.md")))
        arch = os.path.join(REPO, "archive", "skill-spec-form-v2-retired-2026-11-29")
        for f in ("skill-spec-form-v2.md", "README.md"):
            self.assertTrue(os.path.isfile(os.path.join(arch, f)), f)
        self.assertEqual(len(read("archive/skill-spec-form-v2-retired-2026-11-29/README.md").strip().split("\n\n")), 2, "a title and ONE paragraph")

    def test_the_key_has_one_home_and_each_template_carries_exactly_one_pointer_line(self):
        total = 0
        for root, _dirs, files in os.walk(os.path.join(REPO, "system", "templates")):
            for f in files:
                if f.endswith(".md"):
                    with open(os.path.join(root, f), encoding="utf-8") as fh:
                        total += fh.read().count(KEY_WORDS)
        self.assertEqual(total, 4, "house style once + one pointer in each of the three templates")
        for t in THREE:
            s = read(t)
            self.assertEqual(s.count(KEY_WORDS), 1, t)
            self.assertNotIn(KEY_BODY, s, t)
            line = [ln for ln in s.splitlines() if KEY_WORDS in ln][0]
            self.assertIn("house-style.md", line, t)
            self.assertIn("the one home of the KEY", line, t)

    def test_no_label_is_split_over_two_lines_in_any_template(self):
        for t in THREE + (HOUSE,):
            for n, ln in enumerate(read(t).splitlines(), 1):
                for opener in ("[machine guess", "[from canon", "[HITL"):
                    for m in re.finditer(re.escape(opener), ln):
                        self.assertIn("]", ln[m.start():], "%s:%d label opener without its ]" % (t, n))

    def test_the_skill_spec_headings_carry_the_altitude_tags_code_reads(self):
        s = read(SKILL_SPEC)
        heads = [ln for ln in s.splitlines() if ln.startswith("## ")]
        for h in heads:
            if re.match(r"## (7|9|10|11)\. ", h) or h.startswith("## G."):
                self.assertTrue(h.rstrip().endswith("· ▲ Ground"), h)
            if re.match(r"## ([1-6])\. ", h):
                self.assertRegex(h, r"· ▲ (10,000|5,000)$")
        for prefix in ("## Working section: drafting only", "## LEGEND", "## COVER SHEET", "## ▲ 10,000", "## ▲ 5,000", "## ▲ Ground",
                       "## ▼ The record", "## 8. OPEN", "## DECISIONS", "## FOR THE PLANNER AND THE BUILD", "## READY FOR THE PLANNER"):
            self.assertTrue(any(h.startswith(prefix) for h in heads), prefix)

    def test_every_ladder_step_header_ends_with_one_label(self):
        s = read(SKILL_SPEC)
        headers = [ln for ln in s.splitlines() if re.match(r"\*\*Step (\d|<N>)", ln)]
        self.assertGreaterEqual(len(headers), 3)
        for h in headers:
            self.assertRegex(h, r"(\[machine guess · low confidence\]|<its label>)$", h)

    def test_the_flip_rule_and_part_b_are_kept_in_the_component_spec(self):
        s = read(COMPONENT_SPEC)
        self.assertRegex(s, r"10\. \*\*The flip\*\*")
        self.assertIn("## Part B — the document", s)
        self.assertIn("system/templates/component-page-template.md", s.splitlines()[-1])

    def test_the_seed_is_written_once_and_the_pyramid_note_and_altitude_wording_are_in(self):
        s = read(COMPONENT_SPEC)
        self.assertEqual(s.count("The six-line short form"), 1)
        self.assertIn("(follows the level definitions the V2 manual work lands)", s)
        for t in THREE + (HOUSE,):
            self.assertIsNone(re.search(r"(?i)three levels|each level", read(t)), t)

    def test_what_follows_the_hand_off_says_so(self):
        for t in THREE:
            self.assertIn("after the hand-off", read(t), t)

    def test_the_tool_spec_has_the_after_build_row_and_the_reuse_check_reads_skill_scripts(self):
        s = read(TOOL_SPEC)
        self.assertRegex(s, r"\| `\[after build\]` \|")
        self.assertIn(".claude/skills/*/scripts/", s)
        self.assertIn("| template;", s)

    def test_every_pre_filled_family_and_names_block_is_a_pointer(self):
        for t in THREE:
            s = read(t)
            self.assertIn('"The family of spec templates"' if t != COMPONENT_SPEC else "house style", s, t)


if __name__ == "__main__":
    unittest.main()
