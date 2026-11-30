#!/usr/bin/env python3
"""Round 2e stage two, review fixes (findings 1 to 6). Written first and run on the files as they were, where they failed.
Tests look for ideas' key words, never a fixed sentence. Invented content only. stdlib unittest."""

import json
import os
import re
import unittest

from test_round2e_stage2 import Base, SUB, REPO, SKILL, read, step, low, ids


class F1Reader(Base):
    def test_code_reader_brief_does_not_say_none_yet_and_points_at_something_that_exists_when_it_runs(self):
        self.start(1, "p1")
        b = self.brief("p1", "code-reader-spec")
        self.assertNotIn("(none yet)", b)
        pointed = os.path.join(self.wd, "scratchpad", "pointed-skill.md")
        self.assertIn(pointed, b.replace('"', ""))
        # written at step start: the pointed-skill section is not there yet, so the brief says to read it if it exists by then
        self.assertIn("read it if it exists now", b)
        os.makedirs(os.path.dirname(pointed), exist_ok=True)
        with open(pointed, "w", encoding="utf-8") as f:
            f.write("/some/skill/folder\n")
        self.assertTrue(os.path.isfile(pointed))   # the AI writes it before running the helper: the path in the brief now exists

    def test_the_code_reader_reads_the_skills_folder_itself(self):
        t = low(read(os.path.join(SUB, "code-reader-spec.md")))
        self.assertIn("reads the skill's own folder itself", t)
        self.assertNotIn("missing pointed skill or skill reading", t)

    def test_tech_drafter_brief_has_no_stale_latest_pointer(self):
        self.start(5, "p5")
        b = self.brief("p5", "tech-drafter")
        self.assertNotIn("(none yet)", b)
        self.assertNotIn("harness findings =", b)

    def test_no_ask_entry_brief_in_a_fresh_run_holds_none_yet(self):
        for n in ("1", "5"):
            self.start(int(n), "q" + n)
            for a in self.table["steps"][n]["ask"]:
                for j in a["jobs"]:
                    self.assertNotIn("(none yet)", self.brief("q" + n, ids(j)), ids(j))


class F2OneWriter(Base):
    def test_code_reader_writes_first_guess_and_tool_specs_never_draft_spec(self):
        t = low(read(os.path.join(SUB, "code-reader-spec.md"))).replace("`", "")
        self.assertIn("first-guess.md", t)
        self.assertIn("never write draft-spec.md", t)
        self.assertNotIn("holds anything the person said", t)
        self.assertNotIn("fill that file in place", t)

    def test_the_brief_names_the_first_guess_path_in_the_design_folder(self):
        self.start(1, "p1")
        b = self.brief("p1", "code-reader-spec").replace('"', "")
        self.assertIn(os.path.join(self.wd, "first-guess.md"), b)
        self.assertIn(os.path.join(self.wd, "tool-specs"), b)

    def test_the_result_note_and_the_first_guess_are_two_different_files(self):
        self.assertNotEqual(self.table["jobs"]["code-reader-spec"]["out"], "first-guess.md")

    def test_the_writer_folds_first_guess_and_step_1_says_the_writer_runs_after_the_code_reader(self):
        w = low(read(os.path.join(SUB, "spec-writer.md")))
        self.assertIn("first-guess.md", w)
        when = low(self.table["steps"]["1"]["ask"][0]["when"])
        self.assertIn("first-guess.md", when)
        self.assertIn("writer", when)
        self.assertIn("first-guess.md", low(step(1)))


class F3Step4(Base):
    def test_step_4_answer_line_keeps_the_writer_and_puts_the_three_questions_in_their_own_reply(self):
        s = low(step(4))
        i = s.index("**when the person answers:**")
        seg = s[i:i + 1800]
        self.assertIn("questions about the design", seg)
        self.assertIn("never appended to a role-play reply", seg)
        self.assertIn("writer still runs", seg)
        self.assertIn("next reply", seg)

    def test_the_first_screen_gives_its_one_question_a_number(self):
        s = " ".join(step(4).split())
        self.assertNotIn("with no numbered question listed", s)

    def test_shared_answer_text_stays_general_and_defers_to_the_steps_own_prompt(self):
        a = low(self.answer())
        self.assertIn("three", a)
        self.assertIn("unless this step's own prompt", a)


class F4Fold(unittest.TestCase):
    def test_nothing_to_add_applies_only_to_his_words(self):
        t = low(read(os.path.join(SUB, "spec-writer.md")))
        self.assertIn("unless the launch prompt hands you a file to fold in", t)
        self.assertIn("even with nothing new from him", t)

    def test_the_ask_entry_names_the_exact_addition(self):
        with open(os.path.join(SKILL, "waves.json"), encoding="utf-8") as f:
            table = json.load(f)
        when = table["steps"]["5"]["ask"][0]["when"]
        self.assertIn("also fold", when)
        self.assertIn("tech-draft.md", when)


class F5Smaller(Base):
    def test_no_label_carries_a_substep_number(self):
        for k, j in self.table["jobs"].items():
            self.assertIsNone(re.search(r"\(\d\.\d\)", j.get("label", "")), k)
        for k in self.table["steps"]:
            for w in self.table["steps"][k]["start"]:
                for j in w["jobs"]:
                    if isinstance(j, dict):
                        self.assertIsNone(re.search(r"\(\d\.\d\)", j.get("label", "")), k)

    def test_the_header_says_put_it_in_plain_words_and_never_read_the_label_out(self):
        out = self.start(2, "p2")
        self.assertIn("never read", out)
        self.assertIn("plain words", out)

    def test_the_ask_only_step_gets_the_same_reminder(self):
        out = self.start(1, "p1")
        self.assertIn("never blocked", out)

    def test_step_1_wait_screen_says_next_still_works(self):
        s = " ".join(step(1).split())
        i = s.index("please wait here")
        self.assertIn("/next", s[i:i + 200])

    def test_the_label_names_a_plugin_relative_file_and_the_checker_gets_the_plugin_root(self):
        h = low(read(os.path.join(SUB, "harness-search.md")))
        self.assertIn("relative to the plugin root", h)
        self.assertIn("canon/hook-sop.md", h)
        self.start(2, "p2")
        b = self.brief("p2", "next-check").replace('"', "")
        self.assertIn("plugin root = " + REPO, b)
        c = low(read(os.path.join(SUB, "checker-next.md")))
        self.assertIn("plugin root", c)


if __name__ == "__main__":
    unittest.main()
