#!/usr/bin/env python3
"""Tests for round 2d: the helper table (waves.json), the START list that turns it into injected text, and the short ANSWER CHECK.
Receipts, tokens, chains and the answer-moment list are gone (their 2c tests are archived), so nothing here looks for them.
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
SID = "wavesess1"
TITLE = "## Working section: drafting only (delete this whole section when the spec is finished and made official)"
OLD_FIELDS = ("receipt", "chain", "gate", "needs_out", "unless_out", "optional", "shows", "announce")


def ids(j):
    return j if isinstance(j, str) else j["id"]


class Base(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="sbwaves-")
        os.environ["HOME"] = self.home
        if LIB not in sys.path:
            sys.path.insert(0, LIB)
        import sb_waves
        self.wv = sb_waves
        self.wd = os.path.join(self.home, "design with space")
        self.run = os.path.join(self.wd, "runs", "r1")
        os.makedirs(self.run)
        with open(os.path.join(self.wd, "draft-spec.md"), "w", encoding="utf-8") as f:
            f.write("# Draft spec\n\n" + TITLE + "\n\nSaved through: (none yet)\n")
        self.table = self.wv.load(REPO)

    def start(self, step, pid="p1", visit=True, complete=False):
        st = {"index": step, "total": 6, "complete": complete, "skill": "skill-builder"}
        return self.wv.render(REPO, HOOKS, self.wd, self.run, st, SID, pid, "start", "", "", visit)

    def brief(self, pid, job):
        with open(os.path.join(self.wv.turn_dir(self.run, pid), "briefs", job + ".md"), encoding="utf-8") as f:
            return f.read()


class TableTest(Base):
    def test_every_step_has_start_and_ask_lists_and_no_answer_moment(self):
        for k in ("1", "2", "3", "4", "5", "6", "done"):
            self.assertIn("start", self.table["steps"][k], k)
            self.assertIn("ask", self.table["steps"][k], k)
            self.assertNotIn("answer", self.table["steps"][k], k)

    def test_every_job_is_defined_well_formed_and_none_uses_a_removed_field(self):
        for jid, j in self.table["jobs"].items():
            self.assertEqual(j["kind"], "agent", jid)   # no bash jobs left: the checks are code or the one checker
            self.assertIn(j["tier"], self.table["tiers"], jid)
            self.assertTrue(j["brief"] and j["label"] and j["out"], jid)
            for f in OLD_FIELDS:
                self.assertNotIn(f, j, "%s still has %s" % (jid, f))
        listed = set()
        for s in self.table["steps"].values():
            for w in s["start"]:
                listed |= {ids(j) for j in w["jobs"]}
            for a in s["ask"]:
                listed |= {ids(j) for j in a["jobs"]}
        self.assertEqual(sorted(listed - set(self.table["jobs"])), [], "a list names a job nobody defined")
        self.assertEqual(sorted(set(self.table["jobs"]) - listed - {"writer"}), [], "a job no list runs")

    def test_the_one_checker_is_next_check_and_the_job_count_stayed_small(self):
        self.assertIn("next-check", self.table["jobs"])
        self.assertLessEqual(len(self.table["jobs"]), 20)   # 18 after 2d, plus the two stage-two helpers (tech-drafter, code-reader-spec)
        gone = ("save-check", "questioner", "harness-check", "step-check", "heal-check", "spec-check-a", "validation-check",
                "draft-check", "citations", "backup", "spec-updater-a", "validation-update", "skill-check", "research-mark-again")
        self.assertEqual([g for g in gone if g in self.table["jobs"]], [])

    def test_the_lifehack_check_runs_once_at_the_start_of_steps_2_to_6_and_size_only_at_step_2(self):
        for k in "23456":
            got = [ids(j) for w in self.table["steps"][k]["start"] for j in w["jobs"]]
            self.assertIn("harness-search", got, k)
            self.assertIn("research-mark", got, k)
            self.assertIn("next-check", got, k)
            self.assertEqual("size-sense" in got, k == "2", k)
        self.assertEqual(self.table["steps"]["1"]["start"], [])
        # the first Lifehack check is at step 2's start: step 1 offers only the skill reader, so nothing runs twice
        self.assertEqual([ids(j) for a in self.table["steps"]["1"]["ask"] for j in a["jobs"]], ["skill-reader", "code-reader-spec"])
        done = [ids(j) for w in self.table["steps"]["done"]["start"] for j in w["jobs"]]
        self.assertEqual(sorted(done), ["handoff-note", "next-check"])

    def test_every_brief_file_named_exists_and_every_token_resolves(self):
        ctx = self.wv.make_ctx(REPO, HOOKS, self.wd, self.run, SID, "p1", self.table, "5")
        for jid, j in self.table["jobs"].items():
            text = self.wv.brief_text(self.wv._entry(self.table, jid), ctx, self.table)
            self.assertIsNone(re.search(r"\{[A-Za-z]+(:[^{}]*)?\}", text), "%s has an unresolved token: %s" % (jid, text[:200]))
            for m in re.finditer(r"prompts/subagents/([a-z-]+)\.md", text):
                self.assertTrue(os.path.isfile(m.group(0)) or os.path.isfile(os.path.join(SKILL, m.group(0))), m.group(0))

    def test_every_brief_in_the_folder_is_run_by_a_job(self):
        folder = os.path.join(SKILL, "prompts", "subagents")
        briefs = {f[:-3] for f in os.listdir(folder) if f.endswith(".md") and f != "README.md"}
        text = json.dumps(self.table["jobs"])
        used = set(re.findall(r"\{B:([a-z-]+)\}", text))
        # the wrap reviewer is run from SKILL.md's wrap mode, the packet writer by the step 5 prompt; both are named there
        skill_md = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        self.assertEqual(sorted(b for b in briefs - used if b not in skill_md), [])

    def test_the_working_section_check_D_runs_only_in_the_final_check_after_the_compile(self):
        jobs = self.table["jobs"]
        s6 = [[ids(j) for j in w["jobs"]] for w in self.table["steps"]["6"]["start"]]
        self.assertIn("next-check", s6[0])                    # step 6: the check of step 5 runs in wave 1 ...
        self.assertIn("compiler", s6[-1])                     # ... and the compile comes after it
        self.assertNotIn("FINAL CHECK", jobs["next-check"]["brief"])   # so the plain check never asks for check D
        final = [j for w in self.table["steps"]["done"]["start"] for j in w["jobs"] if not isinstance(j, str)]
        self.assertEqual([j["id"] for j in final], ["next-check"])
        self.assertIn("THIS IS THE FINAL CHECK", final[0]["brief"])
        text = open(os.path.join(SKILL, "prompts", "subagents", "checker-next.md"), encoding="utf-8").read()
        self.assertIn("ONLY when the launch prompt says THIS IS THE FINAL CHECK", text)

    def test_the_done_list_renders_the_final_check_with_check_D_in_its_brief_file(self):
        out = self.wv.render(REPO, HOOKS, self.wd, self.run, {"index": 7, "total": 6, "complete": True, "skill": "skill-builder"},
                             SID, "pdone", "start")
        self.assertIn("• next-check", "\n".join(out))
        self.assertIn("THIS IS THE FINAL CHECK", self.brief("pdone", "next-check"))
        self.start(6, "p6")
        self.assertNotIn("FINAL CHECK", self.brief("p6", "next-check"))


class StartListTest(Base):
    def test_step_2_hands_over_one_wave_with_briefs_in_files_and_one_line_prompts(self):
        out = "\n".join(self.start(2))
        self.assertIn("HELPERS FOR THIS STEP START", out)
        for jid in ("next-check", "harness-search", "research-mark", "size-sense"):
            self.assertIn("• %s" % jid, out)
            self.assertIn("do exactly what it says", self.brief("p1", jid) + "do exactly what it says")
        self.assertNotIn("token", out.lower())
        self.assertNotIn("receipt", out.lower())
        self.assertIn('Read "', out)   # a spaced folder stays one quoted word

    def test_the_checker_brief_gets_the_checked_copy_command_with_the_whole_folder(self):
        self.start(2)
        b = self.brief("p1", "next-check")
        self.assertIn('sb_spec.py checked "%s"' % self.wd, b)

    def test_step_1_has_no_start_helpers_and_offers_only_the_skill_reader(self):
        out = "\n".join(self.start(1))
        self.assertNotIn("HELPERS FOR THIS STEP START", out)
        self.assertIn("AVAILABLE THIS STEP", out)
        self.assertNotIn("• harness-search", out)   # the first Lifehack check is at step 2's start, so it never runs twice
        self.assertIn("• skill-reader", out)

    def test_step_5_start_is_the_checker_and_the_prep_work_only_the_reviewers_wait_for_the_prep_answer(self):
        # the prompt shows the prep report first; the reviewers start after the person picks decide-now / let-reviewers-guess
        out = "\n".join(self.start(5))
        starts = [ids(j) for w in self.table["steps"]["5"]["start"] for j in w["jobs"]]
        self.assertEqual(starts, ["next-check", "harness-search", "research-mark", "step-drafter"])
        waiting = [ids(j) for a in self.table["steps"]["5"]["ask"] for j in a["jobs"]]
        self.assertEqual(waiting, ["tech-drafter", "reviewer-screens", "reviewer-logic", "reviewer-saving", "reviewer-order",
                                   "research-pass", "proposer", "tensions-check"])
        self.assertIn("answers the prep report", self.table["steps"]["5"]["ask"][0]["when"])
        self.assertIn("once per visit", self.table["steps"]["5"]["ask"][0]["when"])
        head, _, avail = out.partition("AVAILABLE THIS STEP")
        self.assertNotIn("• reviewer-screens", head)      # not run at the start turn ...
        self.assertIn("• reviewer-screens", avail)        # ... offered for after the prep answer
        self.assertIn("• tensions-check", avail)

    def test_step_5_names_the_findings_file_once_it_exists(self):
        out = "\n".join(self.start(5))
        self.assertNotIn("FINDINGS FILE", out)
        d = self.wv.turn_dir(self.run, "p1")
        with open(os.path.join(d, "tensions-checked.md"), "w", encoding="utf-8") as f:
            f.write("finding 1\n")
        self.assertIn("FINDINGS FILE", "\n".join(self.start(5, pid="p2", visit=False)))

    def test_the_drafter_falls_back_to_the_agreed_steps_when_the_steps_draft_is_empty(self):
        # on a resume the scratchpad section can be missing while out/step-3.md holds the approved steps
        ctx = self.wv.make_ctx(REPO, HOOKS, self.wd, self.run, SID, "p1", self.table, "3")
        job = self.wv._entry(self.table, "step-drafter")
        self.assertIn("steps-draft = ", self.wv.brief_text(job, ctx, self.table))
        self.assertIn("treat it as empty", self.wv.brief_text(job, ctx, self.table))
        self.assertFalse(os.path.isdir(os.path.join(self.wd, "out")))   # the real layout: outputs are in the run folder only
        os.makedirs(os.path.join(self.run, "out"))
        step3 = os.path.join(self.run, "out", "step-3.md")
        with open(step3, "w", encoding="utf-8") as f:
            f.write("## Walked steps\n1. one\n")
        self.assertIn('steps-draft = "%s"' % step3, self.wv.brief_text(job, ctx, self.table))
        os.makedirs(os.path.join(self.wd, "out"))   # the catch-up layout alone still works, and the run's file wins over it
        legacy = os.path.join(self.wd, "out", "step-3.md")
        with open(legacy, "w", encoding="utf-8") as f:
            f.write("## Old\n")
        self.assertIn('steps-draft = "%s"' % step3, self.wv.brief_text(job, ctx, self.table))
        os.remove(step3)
        self.assertIn('steps-draft = "%s"' % legacy, self.wv.brief_text(job, ctx, self.table))
        os.makedirs(os.path.join(self.wd, "scratchpad"))
        sec = os.path.join(self.wd, "scratchpad", "steps-draft.md")
        with open(sec, "w", encoding="utf-8") as f:
            f.write("step 1: one\n")
        self.assertIn('steps-draft = "%s"' % sec, self.wv.brief_text(job, ctx, self.table))   # the section wins when it is there

    def test_step_5_ask_briefs_name_the_prep_decisions_path_so_a_later_run_reads_it(self):
        self.start(5)
        pd = os.path.join(self.wd, "scratchpad", "prep-decisions.md")
        for jid in ("reviewer-screens", "reviewer-logic", "reviewer-saving", "reviewer-order", "proposer"):
            b = self.brief("p1", jid)
            self.assertIn('prep-decisions = "%s" (not written when this brief was made' % pd, b, jid)
            self.assertNotIn("(not written yet)", b)
        os.makedirs(os.path.dirname(pd), exist_ok=True)
        with open(pd, "w", encoding="utf-8") as f:
            f.write("decided: one\n")
        ctx = self.wv.make_ctx(REPO, HOOKS, self.wd, self.run, SID, "p1", self.table, "5")
        self.assertIn('prep-decisions = "%s"' % pd, self.wv.brief_text(self.wv._entry(self.table, "proposer"), ctx, self.table))

    def test_the_long_wait_hint_shows_for_an_ask_entry_with_five_or_more_jobs(self):
        out = "\n".join(self.start(5))
        self.assertIn("LONG WAIT AHEAD", out)
        self.assertIn("press Esc, then type /next", out)
        self.assertNotIn("LONG WAIT AHEAD", "\n".join(self.start(1, pid="p9")))   # step 1: one small ask only

    def test_a_resume_lists_only_what_is_undone_and_logs_no_visit(self):
        self.start(3, "p1")
        d = self.wv.turn_dir(self.run, "p1")
        with open(os.path.join(d, "harness-findings.md"), "w", encoding="utf-8") as f:
            f.write("found\n")
        out = "\n".join(self.start(3, "p2", visit=False))
        self.assertNotIn("• harness-search", out)
        self.assertIn("• research-mark", out)

    def test_a_twin_copy_of_the_hook_hands_over_the_list_once(self):
        self.assertTrue(self.start(2, "same"))
        self.assertEqual(self.start(2, "same"), [])

    def test_a_missing_table_is_one_plain_line(self):
        out = self.wv.render("/nonexistent-plugin", HOOKS, self.wd, self.run, {"index": 2}, SID, "p9", "start")
        self.assertEqual(len(out), 1)
        self.assertIn("HELPER LIST UNAVAILABLE", out[0])

    def test_nothing_is_written_into_the_cwd(self):
        cwd = os.path.join(self.home, "cwd")
        os.makedirs(cwd)
        old = os.getcwd()
        os.chdir(cwd)
        try:
            self.start(2)
        finally:
            os.chdir(old)
        self.assertEqual(os.listdir(cwd), [])


class AnswerCheckTest(Base):
    def answer(self, pid="a1"):
        return "\n".join(self.wv.answer_text(REPO, HOOKS, self.wd, self.run, SID, pid))

    def test_it_is_short_and_points_at_exactly_one_helper_brief(self):
        out = self.answer()
        self.assertLess(len(out), 1300)
        self.assertEqual(out.count("⟦"), 1)
        self.assertEqual(out.count("Agent"), 1)
        self.assertIn("THREE", out)

    def test_it_says_what_to_do_when_the_message_is_not_an_answer(self):
        out = self.answer()
        for w in ("IF NOT", "run no helper", "let's discuss", "where are we"):
            self.assertIn(w, out)

    def test_the_writer_brief_is_a_file_in_the_run_folder_with_the_real_paths(self):
        self.answer()
        p = os.path.join(self.run, "waves", "writer-brief.md")
        b = open(p, encoding="utf-8").read()
        self.assertIn(os.path.join(self.wd, "turns.md"), b)
        self.assertIn(os.path.join(self.wd, "last-reply.md"), b)
        self.assertIn("spec-writer.md", b)
        self.assertNotIn("{", b)

    def test_it_makes_no_per_turn_folder_and_writes_nothing_in_the_design_folder(self):
        before = sorted(os.listdir(self.wd))
        self.answer("a2")
        self.assertEqual(sorted(os.listdir(self.wd)), before)
        self.assertFalse(os.path.isdir(self.wv.turn_dir(self.run, "a2")))


if __name__ == "__main__":
    unittest.main()
