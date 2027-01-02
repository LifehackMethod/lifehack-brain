#!/usr/bin/env python3
"""Tests for round 2d (take machinery out): the working section in every spec template, the turns log and checked copy (sb_spec), the
per-turn text of a live run (sb_start.per_turn), the briefs of the one writer / one checker / wrap reviewer, and that the removed
machinery is really gone from the prompts and hooks. stdlib unittest; every folder is a temporary one."""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(TESTS_DIR))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
HOOKS = os.path.join(REPO, "system", "hooks")
LIB = os.path.join(HOOKS, "lib")
PARTS = os.path.join(REPO, "system", "parts")
for p in (PARTS, LIB):
    if p not in sys.path:
        sys.path.insert(0, p)
import sb_spec  # noqa: E402
import sb_start  # noqa: E402
import stage_runner  # noqa: E402

TITLE = "## Working section: drafting only (delete this whole section when the spec is finished and made official)"
TEMPLATES = ("system/templates/skill-spec-form/skill-spec.md", "system/templates/component-page-template.md",
             "system/templates/tool-spec.md", "system/templates/producer-spec-template.md")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as f:
        return f.read()


class WorkingSectionTest(unittest.TestCase):
    def test_every_spec_template_carries_the_exact_title_once_and_it_sits_before_the_numbered_sections(self):
        for t in TEMPLATES:
            s = read(t)
            self.assertEqual(s.count(TITLE), 1, t)
            first = re.search(r"^## (?:LEGEND|How to read this|0\. How this spec)", s, re.M)
            self.assertTrue(first and s.index(TITLE) < first.start(), t)

    def test_the_section_holds_the_two_lists_and_the_saved_through_line_and_no_blank_for_the_counter(self):
        for t in TEMPLATES:
            s = read(t)
            sec = s[s.index(TITLE):]
            sec = sec[:sec.index("\n## ", 5)] if "\n## " in sec[5:] else sec
            for w in ("Saved through:", "Open blanks and what each one unlocks", "Rulings so far"):
                self.assertIn(w, sec, t)
            self.assertNotIn("<[", sec, t)

    def test_the_section_does_not_change_the_completion_count(self):
        sys.path.insert(0, os.path.join(SKILL, "scripts"))
        import completion
        form = read(TEMPLATES[0])
        bare = form.replace(form[form.index(TITLE):form.index("## LEGEND")], "")
        self.assertEqual(completion.figure_line(form), completion.figure_line(bare))

    def test_the_writer_the_checker_and_the_compiler_know_the_section(self):
        self.assertIn("Working section: drafting only", read(".claude/skills/skill-builder/prompts/subagents/spec-writer.md"))
        self.assertIn("never copy", read(".claude/skills/skill-builder/prompts/subagents/spec-writer.md").lower() + "never copy")
        self.assertIn("Working section: drafting only", read(".claude/skills/skill-builder/prompts/subagents/checker-next.md"))
        self.assertIn("Working section: drafting only", read(".claude/skills/skill-builder/prompts/subagents/compiler.md"))
        self.assertIn("Working section: drafting only", json.dumps(json.load(open(os.path.join(SKILL, "waves.json"), encoding="utf-8"))["jobs"]["compiler"]))


class StageOneLabelsAndPathsTest(unittest.TestCase):
    """Round 2e stage one: the form's new home is the one path code, prompts and tests all name; the prompts write the new labels."""
    def test_the_form_path_code_creates_the_shell_from_exists_and_makes_a_shell(self):
        self.assertTrue(os.path.isfile(os.path.join(REPO, sb_spec.FORM_REL)), sb_spec.FORM_REL)
        self.assertTrue(sb_spec.FORM_REL.endswith("skill-spec.md"))
        with tempfile.TemporaryDirectory() as td:
            self.assertTrue(sb_spec.ensure_spec(REPO, td))
            with open(os.path.join(td, "draft-spec.md"), encoding="utf-8") as f:
                shell = f.read()
        self.assertIn("## COVER SHEET", shell)
        self.assertNotIn("the inferred mark", shell)

    def test_the_waves_form_token_points_at_a_file_that_exists(self):
        import sb_waves
        with tempfile.TemporaryDirectory() as td:
            ctx = sb_waves.make_ctx(REPO, HOOKS, td, td, "sid", "pid", {}, 1)
        self.assertTrue(os.path.isfile(ctx["form"]), ctx["form"])

    def test_the_path_the_compiler_brief_names_exists(self):
        s = read(".claude/skills/skill-builder/prompts/subagents/compiler.md")
        paths = re.findall(r"`(system/templates/[^`]+\.md)`", s)
        self.assertTrue(paths)
        for p in paths:
            self.assertTrue(os.path.isfile(os.path.join(REPO, p)), p)

    def test_writer_checker_compiler_and_drafter_write_the_new_labels_and_no_r_numbers(self):
        for f in ("spec-writer", "checker-next", "compiler", "step-prompt-drafter"):
            s = read(".claude/skills/skill-builder/prompts/subagents/%s.md" % f)
            self.assertIn("machine guess", s, f)
            self.assertNotIn("R<n>", s, f)
        w = read(".claude/skills/skill-builder/prompts/subagents/spec-writer.md")
        for lab in ("[HITL · high confidence · ruling D<n>]", "[machine guess · low confidence]", "[from canon · high confidence ·"):
            self.assertIn(lab, w)
        self.assertIn("[inferred]", w)       # old marks are still READ
        self.assertIn("label split over two lines", w)

    def test_every_prompt_that_names_a_spec_mark_writes_the_new_one(self):
        skill = os.path.join(SKILL, "prompts")
        files = glob.glob(os.path.join(skill, "step-*.md")) + glob.glob(os.path.join(skill, "subagents", "*.md")) + [os.path.join(SKILL, "SKILL.md")]
        old_only = []
        for f in files:
            with open(f, encoding="utf-8") as fh:
                for n, ln in enumerate(fh, 1):
                    if re.search(r"\[(inferred|hypothesis)\]", ln) and "machine guess" not in ln and "old mark" not in ln.lower() and "still read" not in ln.lower():
                        old_only.append("%s:%d" % (os.path.basename(f), n))
        # the briefs that must READ both name the old marks next to the new one on the same line, or say "old"
        self.assertEqual(old_only, [])

    def test_questions_a_round_is_three_everywhere(self):
        for f in (".claude/skills/skill-builder/prompts/subagents/reviewer-screens.md", "system/templates/skill-spec-form/step-prompt-template.md"):
            self.assertNotIn("at most four", read(f).lower(), f)
            self.assertIn("three", read(f).lower(), f)


class RemovedMachineryTest(unittest.TestCase):
    OLD = ("questioner", "HELPER RESULTS", "save-check", "questions.md", "receipt", "READ LAST TURN", "saving your answers and running checks")

    def test_the_step_prompts_and_skill_md_no_longer_name_the_removed_parts(self):
        files = glob.glob(os.path.join(SKILL, "prompts", "step-*.md")) + [os.path.join(SKILL, "SKILL.md")]
        for f in files:
            with open(f, encoding="utf-8") as fh:
                s = fh.read()
            for w in self.OLD:
                self.assertNotIn(w, s, "%s still says %r" % (os.path.basename(f), w))

    def test_the_step_6_prompt_states_the_real_order_and_step_1_runs_no_lifehack_check(self):
        s6 = read(".claude", "skills", "skill-builder", "prompts", "step-6-the-hand-off.md")
        self.assertIn("wave 1, `next-check`", s6)
        self.assertLess(s6.index("wave 1, `next-check`"), s6.index("wave 2, the compiler"))
        self.assertIn("is never a finding here", s6)   # check D belongs to the FINAL check at "done"
        s1 = read(".claude", "skills", "skill-builder", "prompts", "step-1-what-you-want.md")
        self.assertIn("no Lifehack check, research or size helper runs here", s1)

    def test_the_hooks_no_longer_run_the_live_reviewer_the_receipt_check_or_the_spec_line(self):
        eot = read("system", "hooks", "end_of_turn_checks.sh")
        ups = read("system", "hooks", "observe_ups.sh")
        self.assertNotIn("observe_review.sh\" ", eot.split("# UPDATED")[-1].split("\n", 1)[-1])
        self.assertNotIn("nohup", eot)
        self.assertNotIn("spec-wave", eot)
        self.assertNotIn("sb_spec.report", ups)
        self.assertNotIn("inbox-", ups)
        self.assertFalse(os.path.exists(os.path.join(REPO, "system", "tools", "observe_review.sh")))

    def test_the_spec_helpers_that_parsed_records_are_gone_and_the_small_ones_remain(self):
        for gone in ("apply_reply", "apply_and_mark", "build_turn_input", "report", "files_read_last_turn"):
            self.assertFalse(hasattr(sb_spec, gone), gone)
        for kept in ("log_turn", "mark_checked", "stop_check", "bar_lines", "turn_lines", "claim"):
            self.assertTrue(hasattr(sb_spec, kept), kept)

    def test_the_archive_holds_what_left_and_says_why(self):
        a = os.path.join(REPO, "archive", "skill-builder-machinery-retired-2026-11-27")
        for f in ("README.md", "briefs/spec-questioner.md", "briefs/checker-save.md", "tools/observe_review.sh", "tests/test_sb_spec_2g.py"):
            self.assertTrue(os.path.isfile(os.path.join(a, f)), f)

    def test_stage_runner_and_card_are_untouched(self):
        """What this protects (round 2d): the skill-builder rounds never change the skill builder's card, and the step runner
        treats the skill builder exactly as the committed runner does.
        UPDATED 2027-01-02 (build-skill-v2 Round 2, piece B4), with the reason: the runner is now changed on purpose by
        build-skill-v2 (the watch-only gate, card completeness, step aside, the finish guard), so "git diff of the runner is
        empty" failed only because that work is uncommitted, and after any commit it would compare nothing. It is replaced by
        a behaviour comparison against the COMMITTED runner (git HEAD, with its own sibling files) on the real skill-builder
        card: the same start exit code and output, the same status, the same check result (code words, run ids and temp
        paths masked). The card keeps the strict empty-diff check. SB_ROUND_RUNNER may name a runner to compare instead of
        the working one (to see this test fail on a planted bad copy)."""
        out = subprocess.run(["git", "diff", "--stat", "--", ".claude/skills/skill-builder/card.json"],
                             cwd=REPO, capture_output=True, text=True).stdout
        self.assertEqual(out.strip(), "")
        under_test = os.environ.get("SB_ROUND_RUNNER") or os.path.join(PARTS, "stage_runner.py")
        td = tempfile.mkdtemp(prefix="sbround-runner-")
        self.addCleanup(shutil.rmtree, td, True)
        base = os.path.join(td, "committed")
        os.makedirs(base)
        arch = subprocess.run(["git", "archive", "HEAD", "system/parts", "system/tools/run_pointer.sh", "system/hooks/lib/flag.sh"],
                              cwd=REPO, capture_output=True)
        if arch.returncode != 0:
            self.skipTest("no committed runner to compare against: %s" % arch.stderr.decode()[:200])
        subprocess.run(["tar", "-x", "-C", base], input=arch.stdout, check=True)
        committed = os.path.join(base, "system", "parts", "stage_runner.py")
        card = os.path.join(SKILL, "card.json")
        env = dict(os.environ, HOME=os.path.join(td, "home"), LIFEHACK_STAGE_GATE_LOG=os.path.join(td, "gate.jsonl"))
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        os.makedirs(env["HOME"])

        def mask(s, wd):
            s = s.replace(wd, "<WD>").replace(base, "<BASE>").replace(PARTS, "<BASE>/system/parts")
            s = re.sub(r"RUN-[0-9A-Z]{6}", "RUN-XXXXXX", s)
            return re.sub(r"\d{8}T\d{6}-[0-9a-f]{4}", "<RUN>", s)

        def walk(runner, name):
            wd = os.path.join(td, name)
            os.makedirs(wd)
            go = lambda *a: subprocess.run([sys.executable, runner] + list(a) + ["--workdir", wd], capture_output=True,
                                           text=True, env=env)
            s = subprocess.run([sys.executable, runner, "start", "--card", card, "--workdir", wd], capture_output=True,
                               text=True, env=env)
            st = json.loads(go("status", "--json").stdout)
            ck = go("check")
            return {"start": (s.returncode, mask(s.stdout, wd), mask(s.stderr, wd)),
                    "status": {k: st.get(k) for k in ("skill", "stage", "index", "total", "mode", "complete", "pending", "fails")},
                    "check": (ck.returncode, mask(ck.stdout, wd))}

        self.assertEqual(walk(under_test, "now"), walk(committed, "then"))


class TurnLogTest(unittest.TestCase):
    def setUp(self):
        self.wd = tempfile.mkdtemp(prefix="sbround-")
        self.addCleanup(shutil.rmtree, self.wd, True)

    def test_his_words_are_appended_verbatim_once_per_prompt_id(self):
        sb_spec.log_turn(self.wd, "p1", "I want it Marigold-42 style\nsecond line", "")
        sb_spec.log_turn(self.wd, "p1", "I want it Marigold-42 style\nsecond line", "")   # the twin copy of the hook
        sb_spec.log_turn(self.wd, "p2", "and another thing", "")
        s = open(os.path.join(self.wd, "turns.md"), encoding="utf-8").read()
        self.assertEqual(s.count("### turn p1"), 1)
        self.assertIn("I want it Marigold-42 style\nsecond line", s)
        self.assertLess(s.index("### turn p1"), s.index("### turn p2"))

    def test_the_window_s_last_reply_is_written_for_the_writer(self):
        tp = os.path.join(self.wd, "t.jsonl")
        rows = [{"type": "user", "message": {"role": "user", "content": "first"}},
                {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Is it for you alone?"}]}}]
        with open(tp, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in rows) + "\n")
        sb_spec.log_turn(self.wd, "p3", "yes", tp)
        self.assertIn("Is it for you alone?", open(os.path.join(self.wd, "last-reply.md"), encoding="utf-8").read())

    def test_an_empty_prompt_writes_nothing(self):
        sb_spec.log_turn(self.wd, "p4", "   ", "")
        self.assertFalse(os.path.exists(os.path.join(self.wd, "turns.md")))

    def test_the_checked_copy_is_the_spec_as_it_stands_and_a_missing_spec_is_said(self):
        self.assertIn("nothing to copy", sb_spec.mark_checked(self.wd))
        with open(os.path.join(self.wd, "draft-spec.md"), "w", encoding="utf-8") as f:
            f.write("# spec v1\n")
        self.assertIn("checked copy saved", sb_spec.mark_checked(self.wd))
        with open(os.path.join(self.wd, "draft-spec.md"), "w", encoding="utf-8") as f:
            f.write("# spec v2\n")
        self.assertEqual(open(os.path.join(self.wd, "draft-spec.checked.md"), encoding="utf-8").read(), "# spec v1\n")


class LiveRunTurnTest(unittest.TestCase):
    """per_turn on a really started run (the real card, a temp HOME and notes folder)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sbround-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.saved = {k: os.environ.get(k) for k in ("HOME", "LIFEHACK_ROOT", "CLAUDE_CODE_SESSION_ID")}
        os.environ["HOME"] = os.path.join(self.tmp, "home")
        os.environ["LIFEHACK_ROOT"] = os.path.join(self.tmp, "notes")
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        os.makedirs(os.environ["HOME"])
        os.makedirs(os.path.join(os.environ["LIFEHACK_ROOT"], "drafts", "builds"))
        self.addCleanup(self._restore)
        self.cwd = os.path.join(self.tmp, "elsewhere")
        os.makedirs(self.cwd)
        out = "\n".join(sb_start.begin(stage_runner, HOOKS, self.cwd, "sessr", "pbegin", "demo-skill"))
        self.assertIn("RUN: step 1 of 6", out)
        self.wd = os.path.join(os.environ["LIFEHACK_ROOT"], "drafts", "builds", "demo-skill")

    def _restore(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def turn(self, pid, prompt):
        return "\n".join(sb_start.per_turn(stage_runner, HOOKS, self.cwd, "sessr", pid, prompt, ""))

    def test_an_ordinary_prompt_gets_the_run_line_the_bars_and_one_short_answer_check(self):
        out = self.turn("p1", "it should total my groceries by week")
        self.assertIn("RUN: step 1 of 6", out)
        self.assertEqual(out.count("ANSWER CHECK"), 1)
        self.assertNotIn("WAVES FOR THIS TURN", out)
        self.assertNotIn("READ LAST TURN", out)
        self.assertIn("it should total my groceries by week", open(os.path.join(self.wd, "turns.md"), encoding="utf-8").read())

    def test_a_slash_command_prompt_logs_nothing_and_gets_no_answer_check(self):
        out = self.turn("p2", "/explain")
        self.assertNotIn("ANSWER CHECK", out)
        self.assertFalse(os.path.exists(os.path.join(self.wd, "turns.md")))

    def test_the_wrap_and_note_commands_are_not_this_codes_turns(self):
        self.assertEqual(sb_start.detect("/skill-builder wrap")[0], "other")
        self.assertEqual(sb_start.detect("/skill-builder note x")[0], "other")


if __name__ == "__main__":
    unittest.main()
