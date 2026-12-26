"""Tests for the four check scripts (T1 to T4).

Each check: a known-good twin passes, an honest edge case, and a planted broken
copy is refused with its message read. Every test appends one receipt line.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(TESTS)
FIXTURES = os.path.join(TESTS, "fixtures", "checks")
RECEIPTS = os.path.join(TESTS, "receipts", "checks.txt")


def head():
    done = subprocess.run(["git", "-C", SCRIPTS, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20)
    return done.stdout.strip() or "unknown"


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        shutil.copytree(FIXTURES, self.tmp, dirs_exist_ok=True)
        self.passfile = self.path("check.pass")

    def run(self, result=None):
        result = result or self.defaultTestResult()
        before = len(result.failures) + len(result.errors)
        super().run(result)
        state = "ok" if len(result.failures) + len(result.errors) == before else "NOT-OK"
        os.makedirs(os.path.dirname(RECEIPTS), exist_ok=True)
        with open(RECEIPTS, "a", encoding="utf-8") as handle:
            handle.write("%s\t%s\t%s\treal script, fixture inputs\tHEAD %s\n" % (
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), self.id().split(".", 1)[-1], state, head()))
        return result

    def path(self, name):
        return os.path.join(self.tmp, name)

    def text(self, name):
        with open(self.path(name), encoding="utf-8") as handle:
            return handle.read()

    def put(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def change(self, name, old, new):
        text = self.text(name)
        self.assertIn(old, text)
        self.put(name, text.replace(old, new, 1))

    def script(self, name, *args):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, name)] + list(args),
                              capture_output=True, text=True, timeout=60)

    def passes(self, done, passfile=None):
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue(done.stdout.startswith("PASS: "), done.stdout)
        self.assertTrue(self.text(passfile or "check.pass").startswith("PASS "))

    def refused(self, done, step, *words, code=1, passfile=None):
        sys.stderr.write("\n    " + done.stdout.strip() + "\n")
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertTrue(done.stdout.startswith("FAIL: "), done.stdout)
        self.assertEqual(len(done.stdout.strip().split("\n")), 1)
        self.assertIn(" Do instead: ", done.stdout)
        self.assertIn("Spec: SK1 " + step + ".", done.stdout)
        for word in words:
            self.assertIn(word, done.stdout)
        self.assertFalse(os.path.exists(passfile or self.passfile), "a refused check left its pass file")


class FrameCheck(Check):
    def go(self, *extra):
        return self.script("frame_check.py", "--frame", self.path("frame-good.md"), "--pass", self.passfile, *extra)

    def test_1_empty_slot_is_refused_and_revokes_an_old_pass(self):
        self.passes(self.go())
        self.change("frame-good.md", "Ticket sales are out.", "<fill this>")
        self.refused(self.go(), "1.8", "Scope edges (empty)")

    def test_2_missing_heading_and_bare_drop_are_refused(self):
        self.change("frame-good.md", "## Done criteria\n", "")
        self.change("frame-good.md", "DROPPED: no deadline applies to this family", "DROPPED:")
        self.refused(self.go(), "1.8", "Done criteria (no heading)", "Time horizon / deadlines (dropped with no reason)")

    def test_3_good_frame_passes_against_the_shipped_slot_list(self):
        done = self.go()
        self.passes(done)
        digest = hashlib.sha256(self.text("frame-good.md").encode("utf-8")).hexdigest()
        self.assertEqual(self.text("check.pass").split()[1], digest)

    def test_4_edge_numbered_headings_and_a_trailing_code_word(self):
        self.put("edge.md", "## 1. Desired outcome\nA plan.\n## Done criteria:\nDROPPED: same as the outcome\n"
                            "## Scope edges\n### Out\nTickets.\nCode word: RUN-ABCDEF\n")
        self.passes(self.script("frame_check.py", "--frame", self.path("edge.md"), "--pass", self.passfile,
                                "--slots", self.path("slots.md")))
        self.put("edge.md", "## Desired outcome\nA plan.\n## Done criteria\nDone.\n## Scope edges\nCode word: RUN-ABCDEF\n")
        self.refused(self.script("frame_check.py", "--frame", self.path("edge.md"), "--pass", self.passfile,
                                 "--slots", self.path("slots.md")), "1.8", "Scope edges (empty)")

    def test_5_unusable_input(self):
        os.remove(self.path("frame-good.md"))
        self.refused(self.go(), "1.8", "cannot read frame.md", code=2)


class HeldItems(Check):
    def go(self, *extra):
        return self.script("held_items.py", "--open", self.path("open.md"), "--answers", self.path("answers.md"),
                           "--pass", self.passfile, *extra)

    def test_1_hand_off_with_an_unanswered_always_his_item_is_refused(self):
        self.passes(self.go())
        self.put("answers.md", "item-three: one year\n")
        self.refused(self.go(), "7.1", "item-one")

    def test_2_an_approve_all_does_not_answer_an_always_his_item(self):
        self.put("answers.md", "item-one: accepted with approve all\n")
        self.refused(self.go(), "7.1", "item-one", "approve-all does not count")

    def test_3_final_page_missing_an_open_item_fails(self):
        self.change("page.md", "(item-three)", "")
        self.refused(self.go("--page", self.path("page.md")), "5.2", "item-three")

    def test_4_good_page_and_good_answers_pass(self):
        self.passes(self.go())
        self.passes(self.go("--page", self.path("page.md")))

    def test_5_edge_no_items_and_a_longer_id_is_not_the_item(self):
        self.put("open.md", "# Open items\nNO ITEMS\n")
        self.passes(self.go())
        self.put("open.md", "ITEM item-1 | OPEN | a thing\n")
        self.put("page.md", "Only item-10 is here.\n")
        self.refused(self.go("--page", self.path("page.md")), "5.2", "item-1")

    def test_6_an_unreadable_item_is_refused_not_skipped(self):
        self.put("open.md", "item-nine ALWAYS-HIS who installs it\n")
        self.refused(self.go(), "7.1", "line 1", code=2)


class SendGate(Check):
    def digest(self):
        with open(self.path("page.md"), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()

    def gate(self, *rows):
        self.put("gate.md", "".join("%s\t%s\t%s\n" % (v, r, self.digest()) for v, r in rows))

    def go(self):
        return self.script("send_gate.py", "--page", self.path("page.md"), "--gate", self.path("gate.md"),
                           "--pass", self.passfile)

    def test_1_page_edited_after_its_pass_is_refused(self):
        self.gate(("PASS", "claims"), ("PASS", "cold"))
        self.passes(self.go())
        self.change("page.md", "How long", "For how long")
        self.refused(self.go(), "1.6", "edited after its PASS")

    def test_2_one_reader_is_not_enough_and_a_later_fail_counts(self):
        self.gate(("PASS", "claims"))
        self.refused(self.go(), "1.6", "the cold reader has not passed it")
        self.gate(("PASS", "claims"), ("PASS", "cold"), ("FAIL", "claims"))
        self.refused(self.go(), "1.6", "the claims reader failed this page")

    def test_3_both_readers_pass_the_current_page(self):
        self.gate(("FAIL", "cold"), ("PASS", "claims"), ("PASS", "cold"))
        self.passes(self.go())
        self.assertEqual(self.text("check.pass").split()[1], self.digest())

    def test_4_edge_unfinished_page_goes_out_without_a_gate(self):
        self.put("page.md", "UNFINISHED\nOne spec is not drafted.\n")
        self.passes(self.go())
        self.assertTrue(self.text("check.pass").strip().endswith("UNFINISHED"))

    def test_5_broken_gate_line_is_unusable(self):
        self.put("gate.md", "PASS claims abc\n")
        self.refused(self.go(), "1.6", "line 1", code=2)


class SeedMover(Check):
    def go(self, *extra):
        return self.script("seed_mover.py", "--component", self.path("component.md"), "--specs", self.tmp,
                           "--list", self.path("seed-copies.md"), *extra)

    def test_1_a_copy_with_one_word_changed_fails(self):
        self.passes(self.go(), "seeds.pass")
        self.change("specs/planner.md", "plans the season", "plans a season")
        self.refused(self.go("--check"), "7.4", "Planner", passfile=self.path("seeds.pass"))

    def test_2_a_short_seed_is_refused_and_no_spec_changes(self):
        before = self.text("specs/planner.md")
        self.change("component.md", "- **Who it's for:** the families.\n", "")
        self.refused(self.go(), "7.4", "Reminder", "5 seed lines", passfile=self.path("seeds.pass"))
        self.assertEqual(self.text("specs/planner.md"), before)

    def test_3_a_spec_with_no_seed_place_is_refused(self):
        before = self.text("specs/planner.md")
        self.change("specs/reminder.md", "**The seed**", "The seed")
        self.refused(self.go(), "7.4", "Reminder", "no single place", passfile=self.path("seeds.pass"))
        self.assertEqual(self.text("specs/planner.md"), before)

    def test_4_seeds_are_copied_word_for_word_and_listed(self):
        self.passes(self.go(), "seeds.pass")
        nested = "- **What it must never do:**\n  - Send anything without a yes.\n  - Move a confirmed date.\n"
        self.assertIn(nested, self.text("specs/planner.md"))
        self.assertIn("## What it is for", self.text("specs/planner.md"))
        listed = self.text("seed-copies.md")
        self.assertIn("Planner\tspecs/planner.md\t", listed)
        self.assertIn("Reminder\tspecs/reminder.md\t", listed)

    def test_5_edge_a_second_run_refreshes_the_same_place(self):
        self.passes(self.go(), "seeds.pass")
        self.change("component.md", "people forget the day.", "people forget the hour.")
        self.passes(self.go(), "seeds.pass")
        text = self.text("specs/reminder.md")
        self.assertEqual(text.count("seed-copy:start"), 1)
        self.assertIn("people forget the hour.", text)
        self.assertNotIn("people forget the day.", text)


if __name__ == "__main__":
    unittest.main()
