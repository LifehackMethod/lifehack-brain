#!/usr/bin/env python3
"""Round 2e, stage two: the skill-builder's sharpening (items A, B, C, E, F, G, J).
Every test reads the real files of this repo and was run first on the files as they were before stage two, where it failed.
Prompts give ideas and reasons, so these tests look for the idea's key words, never for a fixed sentence. Invented content only.
stdlib unittest; every folder is a temporary one."""

import json
import os
import re
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(TESTS_DIR))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
HOOKS = os.path.join(REPO, "system", "hooks")
LIB = os.path.join(HOOKS, "lib")
HOUSE = os.path.join(REPO, "system", "templates", "skill-spec-form", "house-style.md")
SUB = os.path.join(SKILL, "prompts", "subagents")
SID = "s2sess1"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def step(n):
    for f in os.listdir(os.path.join(SKILL, "prompts")):
        if f.startswith("step-%d-" % n):
            return read(os.path.join(SKILL, "prompts", f))
    raise AssertionError("no prompt for step %d" % n)


def ids(j):
    return j if isinstance(j, str) else j["id"]


def low(s):
    return " ".join(s.lower().split())


class Base(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="sbs2-")
        os.environ["HOME"] = self.home
        if LIB not in sys.path:
            sys.path.insert(0, LIB)
        import sb_waves
        self.wv = sb_waves
        self.wd = os.path.join(self.home, "design with space")
        self.run = os.path.join(self.wd, "runs", "r1")
        os.makedirs(self.run)
        with open(os.path.join(self.wd, "draft-spec.md"), "w", encoding="utf-8") as f:
            f.write("# Draft spec\n")
        self.table = self.wv.load(REPO)

    def start(self, n, pid="p1"):
        st = {"index": n, "total": 6, "complete": False, "skill": "skill-builder"}
        return "\n".join(self.wv.render(REPO, HOOKS, self.wd, self.run, st, SID, pid, "start", "", "", True))

    def brief(self, pid, job):
        return read(os.path.join(self.wv.turn_dir(self.run, pid), "briefs", job + ".md"))

    def answer(self, pid="a1"):
        return "\n".join(self.wv.answer_text(REPO, HOOKS, self.wd, self.run, SID, pid))


class ItemA(Base):
    def test_the_shared_answer_text_frames_a_moment_and_a_choice_and_what_the_answer_settles(self):
        t = low(self.answer())
        for w in ("moment", "choice", "settles"):
            self.assertIn(w, t)
        self.assertIn("recommendation", t)   # the recommendation stays on every question

    def test_the_house_style_question_block_carries_the_idea_once_with_an_example(self):
        s = read(HOUSE)
        block = s[s.index("## The question block"):s.index("## Screen A")]
        self.assertEqual(low(block).count("moment and a choice"), 1)
        self.assertIn("settles", block)
        self.assertIn("When ", block)        # the example reads "When <something happens>, do you want ..."
        for w in ("Recommendation", "Confidence", "Load-bearing"):
            self.assertIn(w, block)

    def test_the_six_step_prompts_were_not_each_edited_for_it(self):
        for n in range(1, 7):
            self.assertNotIn("moment and a choice", low(step(n)), n)   # one change in the question block, not six copies


class ItemB(Base):
    def test_the_start_list_says_one_line_on_screen_then_wait_and_never_blocks_the_person(self):
        out = low(self.start(2))
        head = out[:out.index("wave 1")]
        for w in ("one plain line", "wait", "never blocked", "/next", "/back"):
            self.assertIn(w, head)

    def test_the_answer_text_says_one_line_on_what_is_being_saved(self):
        t = low(self.answer())
        self.assertIn("one line", t)
        self.assertIn("saving", t)

    def test_step_5_never_line_gains_the_ai_waits_you_are_never_blocked(self):
        s = " ".join(step(5).split())
        self.assertIn("hold the screen for a running check (the AI waits for its helpers; you are never blocked)", s)


class ItemC(Base):
    def test_harness_search_reads_the_findings_file_then_cheap_sources_then_targeted_lookups(self):
        t = low(read(os.path.join(SUB, "harness-search.md")))
        i1 = t.index("lifehack-findings.md")
        i2 = t.index("toolbox.md")
        i3 = t.index("targeted")
        self.assertTrue(i1 < i2 < i3, "findings file first, then the cheap sources, then targeted lookups")
        for w in ("checklist", "inventory", "scripts inside skills", "hint"):
            self.assertIn(w, t)

    def test_harness_search_appends_every_quote_with_file_phrase_and_date_in_the_canon_label_form(self):
        t = read(os.path.join(SUB, "harness-search.md"))
        self.assertIn('[from canon · high confidence · <file> "<phrase>"]', t)
        self.assertIn("date", t.lower())
        self.assertIn("append", t.lower())
        self.assertIn("never edit anything except to append to the findings file", t.lower())   # it now appends to one file; the rule says so

    def test_the_job_brief_names_the_findings_file_with_the_real_path(self):
        self.assertIn("lifehack-findings.md", self.table["jobs"]["harness-search"]["brief"])
        self.start(2)
        b = self.brief("p1", "harness-search")
        self.assertIn(os.path.join(self.wd, "lifehack-findings.md"), b.replace('"', ""))
        self.assertNotIn("{", b)

    def test_the_one_checker_also_verifies_the_canon_phrases_in_the_findings_file(self):
        t = read(os.path.join(SUB, "checker-next.md"))
        self.assertIn("lifehack-findings.md", t)
        self.assertIn("grep -F", t)


class ItemE(unittest.TestCase):
    def test_step_4_labels_every_reply_with_one_of_two_labels_and_never_mixes_them(self):
        s = " ".join(step(4).split())
        self.assertIn("ROLE-PLAY", s)
        self.assertIn("QUESTIONS ABOUT THE DESIGN", s)
        t = low(s)
        for w in ("one label", "no spec questions", "next reply"):
            self.assertIn(w, t)

    def test_the_old_acted_screen_header_that_mixed_the_two_is_gone(self):
        self.assertNotIn("The skill, acted out (not a question to you)", step(4))


class ItemF(Base):
    def test_the_tech_drafter_job_is_defined_and_runs_first_in_step_5s_ask_entry_before_any_reviewer(self):
        job = self.table["jobs"]["tech-drafter"]
        self.assertEqual((job["kind"], job["tier"], job.get("once")), ("agent", "medium", "visit"))
        self.assertIn("machine guess", job["label"])
        jobs = [ids(j) for a in self.table["steps"]["5"]["ask"] for j in a["jobs"]]
        self.assertEqual(jobs[0], "tech-drafter")
        self.assertLess(jobs.index("tech-drafter"), jobs.index("reviewer-screens"))
        self.assertEqual(sum(1 for k in self.table["steps"] for a in self.table["steps"][k]["ask"] for j in a["jobs"]
                             if ids(j) == "tech-drafter"), 1)

    def test_the_ask_entry_says_the_drafter_goes_alone_first_and_the_writer_folds_it_in_before_the_reviewers(self):
        when = low(self.table["steps"]["5"]["ask"][0]["when"])
        self.assertIn("tech-drafter", when)
        d = when.index("tech-drafter")
        self.assertIn("writer", when[d:])
        self.assertLess(when.index("writer", d), when.index("reviewer-screens"))

    def test_the_brief_exists_and_carries_the_ideas(self):
        t = low(read(os.path.join(SUB, "tech-drafter.md")))
        for w in ("machine guess", "from canon", "never touch", "hitl", "blank", "tech-draft.md", "ground", "never edit the spec"):
            self.assertIn(w, t)

    def test_the_rendered_brief_has_real_paths_and_the_step_5_list_offers_it_before_the_reviewers(self):
        out = self.start(5, "p5")
        self.assertLess(out.index("• tech-drafter"), out.index("• reviewer-screens"))
        b = self.brief("p5", "tech-drafter").replace('"', "")
        self.assertIn(os.path.join(self.wd, "draft-spec.md"), b)
        self.assertIn(os.path.join(self.wd, "lifehack-findings.md"), b)
        self.assertNotIn("{", b)

    def test_the_writer_fills_blank_and_guess_lines_only_never_a_hitl_line(self):
        t = low(read(os.path.join(SUB, "spec-writer.md")))
        self.assertIn("blank and guess lines only", t)
        self.assertIn("never a hitl line", t)
        self.assertIn("drafter", t)

    def test_step_5_tells_the_ai_to_run_the_writer_once_with_the_drafters_file(self):
        t = low(step(5))
        self.assertIn("tech-drafter", t)
        self.assertIn("complete spec", t)


class ItemG(unittest.TestCase):
    def test_the_hand_off_note_names_the_findings_file_the_three_labels_and_the_open_filing_rule(self):
        t = low(read(os.path.join(SUB, "handoff-note.md")))
        for w in ("lifehack-findings.md", "hint", "machine guess", "from canon", "hitl", "drop the guesses",
                  "keep the canon", "still open"):
            self.assertIn(w, t)

    def test_step_6_says_the_findings_file_travels_in_both_places(self):
        s = " ".join(step(6).split())
        self.assertIn("research and the findings file included", s)
        self.assertIn("all the research and the quotes we gathered", s)


class ItemJ(Base):
    def test_step_1_asks_one_simple_question_every_start_with_its_own_guess_and_leaves_room_for_intuition(self):
        t = low(step(1))
        for w in ("every start", "brand-new", "already built", "your own guess", "intuition"):
            self.assertIn(w, t)
        self.assertIn("loaded in this window", t)

    def test_step_1_waits_and_tells_the_person_to_wait_while_the_code_reader_runs(self):
        t = low(step(1))
        for w in ("code-reader-spec", "please wait", "no spec of its own", "machine guesses"):
            self.assertIn(w, t)

    def test_the_code_reader_runs_after_the_skill_reader_in_step_1_ask_and_only_there(self):
        ask = self.table["steps"]["1"]["ask"]
        jobs = [ids(j) for a in ask for j in a["jobs"]]
        self.assertEqual(jobs, ["skill-reader", "code-reader-spec"])
        when = low(ask[0]["when"])
        self.assertIn("no spec of its own", when)
        self.assertEqual(self.table["steps"]["1"]["start"], [])   # nothing new at the start: an unfinished spec opens through item I
        self.assertEqual(sum(1 for k in self.table["steps"] for a in self.table["steps"][k]["ask"] for j in a["jobs"]
                             if ids(j) == "code-reader-spec"), 1)

    def test_the_code_reader_job_has_no_once_so_a_back_can_run_it_again(self):
        job = self.table["jobs"]["code-reader-spec"]
        self.assertEqual((job["kind"], job["tier"]), ("agent", "medium"))
        self.assertNotIn("once", job)

    def test_the_code_reader_brief_carries_the_ideas_and_caps_the_tool_specs(self):
        t = low(read(os.path.join(SUB, "code-reader-spec.md")))
        for w in ("draft-spec.md", "tool-specs", "gets its own page", "when unsure", "machine guess", "from canon",
                  "brought in from an existing skill", "never invent", "tool-spec.md"):
            self.assertIn(w, t)

    def test_the_rendered_brief_has_real_paths_and_the_tool_spec_form(self):
        self.start(1, "p1")
        b = self.brief("p1", "code-reader-spec").replace('"', "")
        self.assertIn(os.path.join(self.wd, "scratchpad", "pointed-skill.md"), b)
        self.assertIn(os.path.join(REPO, "system", "templates", "tool-spec.md"), b)
        self.assertIn(os.path.join(REPO, "system", "templates", "skill-spec-form", "skill-spec.md"), b)
        self.assertNotIn("{", b)

    def test_step_5_lists_where_it_falls_short_of_the_rulebooks_and_the_proposer_makes_each_a_proposal(self):
        self.assertIn("falls short of the rulebooks", " ".join(step(5).split()))
        t = low(read(os.path.join(SUB, "rulebook-proposer.md")))
        self.assertIn("brought in from an existing skill", t)
        self.assertIn("its own proposal", t)

    def test_step_6_and_the_hand_off_note_say_the_plan_closes_every_listed_shortfall(self):
        self.assertIn("brought in from an existing skill", low(read(os.path.join(SUB, "handoff-note.md"))))
        self.assertIn("shortfall", low(step(6)))


class Housekeeping(Base):
    def test_every_new_brief_is_run_by_a_job_and_the_job_count_is_the_old_eighteen_plus_two(self):
        self.assertEqual(len(self.table["jobs"]), 20)
        text = json.dumps(self.table["jobs"])
        for b in ("tech-drafter", "code-reader-spec"):
            self.assertIn("{B:%s}" % b, text)
            self.assertTrue(os.path.isfile(os.path.join(SUB, b + ".md")))

    def test_the_new_briefs_follow_the_house_shape_a_job_what_you_are_given_how_you_finish_and_a_test_card(self):
        for b in ("tech-drafter", "code-reader-spec"):
            t = read(os.path.join(SUB, b + ".md"))
            for h in ("## Your job", "## What you are given", "## How you finish", "TEST CARD"):
                self.assertIn(h, t, b)
            self.assertIn("Reads untrusted content", t, b)

    def test_no_private_names_in_the_new_briefs(self):
        for b in ("tech-drafter", "code-reader-spec"):
            t = read(os.path.join(SUB, b + ".md"))
            for w in ("En" + "ver", "Ri" + "ya", "/Us" + "ers/"):
                self.assertNotIn(w, t, b)


if __name__ == "__main__":
    unittest.main()
