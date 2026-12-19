#!/usr/bin/env python3
"""Round 2f, lane A: the skill-spec template names four kinds of step, carries a workflow step's entry, and draws the flow
for the person. Reads the real template; each test was run first on the old template (git show HEAD copy) and failed."""

import os
import re
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(TESTS_DIR))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
SPEC = os.environ.get("SKILL_SPEC_UNDER_TEST") or os.path.join(REPO, "system", "templates", "skill-spec-form", "skill-spec.md")


def spec():
    with open(SPEC, encoding="utf-8") as f:
        return f.read()


def section4():
    s = spec()
    a = s.index("\n## 4. THE STEPS") + 1
    b = s.index("\n## 5. HANDOFFS") + 1
    return s[a:b]


class FourKinds(unittest.TestCase):
    def test_the_four_kinds_are_named_with_their_runner_modes(self):
        t = section4()
        for w in ("CODE", "AI", "HIS STOP", "WORKFLOW", "`talk`", "`alone`"):
            self.assertIn(w, t, w)
        self.assertIn("call the Workflow tool", t)

    def test_the_ladder_shape_header_names_the_kind(self):
        t = section4()
        hdr = [ln for ln in t.splitlines() if ln.startswith("**Step <N>")]
        self.assertTrue(hdr)
        self.assertIn("<KIND>", hdr[0])
        self.assertTrue(hdr[0].endswith("<its label>"), "labels stay on one line")

    def test_the_step_after_a_workflow_is_his_stop(self):
        t = section4()
        self.assertRegex(t, r"(?s)step after a workflow.{0,200}HIS STOP")


class WorkflowEntry(unittest.TestCase):
    def test_the_entry_carries_every_part(self):
        t = section4()
        for w in ("its goal", "what goes in", "could not decide", "code floor", "value per token", "value review",
                  "models per phase", "never", "code check"):
            self.assertIn(w, t.lower(), w)
        self.assertIn("write the target", t)
        self.assertIn("ask him mid-run", t)

    def test_two_ways_to_redo_a_workflow(self):
        t = section4().lower()
        self.assertIn("rerun it inside", " ".join(t.split()))
        self.assertIn("go back", t)

    def test_no_fixed_helper_counts_asked_for(self):
        t = section4().lower()
        self.assertNotIn("number of helpers", t)


class FlowPicture(unittest.TestCase):
    def test_a_plain_text_picture_follows_the_steps_before_section_5(self):
        t = section4()
        self.assertIn("The flow picture", t)
        self.assertLess(t.index("The ladder shape"), t.index("The flow picture"))
        self.assertRegex(t, r"(?s)The flow picture.{0,1500}┌")
        self.assertIn("Mermaid", t)
        self.assertIn("straight flow has no back arrows", " ".join(t.lower().split()))

    def test_the_ladder_no_longer_assumes_one_straight_line(self):
        t = section4()
        self.assertRegex(t, r"(?s)How to fill the ladder.*?not.{0,40}one straight line")


class Kept(unittest.TestCase):
    def test_headings_and_names_code_parses_are_kept(self):
        s = spec()
        heads = [ln for ln in s.splitlines() if ln.startswith("## ")]
        for p in ("## 4. THE STEPS", "## LEGEND", "## FOR THE PLANNER AND THE BUILD", "## READY FOR THE PLANNER",
                  "## Working section: drafting only", "## 8. OPEN"):
            self.assertTrue(any(h.startswith(p) for h in heads), p)
        self.assertTrue(any(h.rstrip().endswith("· ▲ 5,000") and h.startswith("## 4.") for h in heads))


if __name__ == "__main__":
    unittest.main()
