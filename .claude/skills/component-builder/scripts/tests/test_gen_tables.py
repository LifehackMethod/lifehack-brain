"""Tests for gen_tables.py: a good fixture, an honest edge, and planted breaks.

The script reads only CS-*.md and SK<n>-*.md, so each fixture is copied to a temporary folder
with its spec ids A1 and B1 renamed to SK1 and SK2, in file names and in text.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, os.pardir, "gen_tables.py")
FIXTURES = os.path.join(HERE, "fixtures", "gen_tables")


def as_spec(text):
    return text.replace("A1", "SK1").replace("B1", "SK2")


def appendix(header, *rows):
    """A component spec holding one appendix table."""
    rule = "|" + "---|" * header.count("|")
    return {"CS-family.md": "\n".join(
        ["# family", "", "## APPENDIX: TABLE COLUMNS", "", "| %s |" % header, rule + "---|"]
        + ["| %s |" % r for r in rows]) + "\n"}


def ladder(*subs):
    """A spec holding one step with these sub-step lines."""
    return "\n".join(["**Step 1 — GO** · AI"]
                     + ["├ 🤖 **1.%d** ALONE — %s" % (i, s) for i, s in enumerate(subs, 1)]) + "\n"


OWNERS = "file | owner | holds"
HANDS = "who writes | who reads | file | what the receiver needs"
DROPS = "file | spec line | why"


class GenTables(unittest.TestCase):
    def temp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return folder.name

    def run_on(self, case, extra=None):
        specs, out = self.temp(), self.temp()
        files = {}
        if case:
            source = os.path.join(FIXTURES, case)
            for name in os.listdir(source):
                with open(os.path.join(source, name), encoding="utf-8") as fh:
                    files[as_spec(name)] = as_spec(fh.read())
        files.update(extra or {})
        for name, text in files.items():
            with open(os.path.join(specs, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        done = subprocess.run(
            [sys.executable, "-B", SCRIPT, "--specs", specs, "--out", out],
            capture_output=True, text=True, timeout=90)
        return done, out

    def read(self, out, name):
        with open(os.path.join(out, name), encoding="utf-8") as fh:
            return fh.read()

    def rows(self, out, name):
        return [line.split("\t") for line in self.read(out, name).splitlines()[1:]]

    def assert_refused(self, case, *words, extra=None, at="SK1-spec.md:"):
        done, _out = self.run_on(case, extra)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for word in words + (at,):
            self.assertIn(word, done.stderr)
        self.assertIn("What to do instead", done.stderr)

    def assert_passes(self, case, extra=None):
        done, out = self.run_on(case, extra)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("findings: 0", done.stdout)
        return done, out

    def test_good_passes(self):
        done, out = self.assert_passes("good")
        self.assertIn("specs read: 2", done.stdout)
        self.assertNotIn("hand-overs checked: 0", done.stdout)
        self.assertIn("SK1 1.1", self.read(out, "steps.tsv"))
        self.assertIn("list.md", self.read(out, "joints.tsv"))
        self.assertIn("said.md\tSK1", self.read(out, "owners.tsv"))
        self.assertIn("what it holds", self.read(out, "unfilled.txt"))

    def test_other_markdown_in_the_folder_is_ignored(self):
        done, out = self.assert_passes("good", {"FIX-LOG.md": "# log\n\nreads `never-made.md`\n"})
        self.assertIn("specs read: 2", done.stdout)
        self.assertNotIn("never-made.md", self.read(out, "owners.tsv"))

    def test_edge_passes_and_lists_what_it_cannot_check(self):
        _done, out = self.assert_passes("edge")
        unfilled = self.read(out, "unfilled.txt")
        self.assertIn("order not checked", unfilled)
        self.assertIn("notes.md: SK1 -> SK2 1.1", unfilled)
        self.assertIn("its one owner", unfilled)
        self.assertNotIn("never-made.md", self.read(out, "owners.tsv"))

    def test_file_with_no_maker_is_refused(self):
        self.assert_refused("no_maker", "FINDING no-maker", "'budget.json'")

    def test_receiver_before_sender_is_refused(self):
        self.assert_refused("order", "FINDING order", "'list.md'", "before its sender")

    def test_renamed_file_is_refused(self):
        self.assert_refused("renamed", "FINDING file-name", "'open-line.md'", "'open-lines.md'")

    def test_zero_handovers_is_refused(self):
        self.assert_refused("zero", "FINDING zero-hand-overs")

    def test_owner_other_than_writer_is_refused(self):
        self.assert_refused("owner", "FINDING owner-mismatch", "'list.md'",
                            "owner 'SK1 1.2'", "SK1 1.1")

    def test_owner_table_fills_columns_and_writes_nothing(self):
        _done, out = self.assert_passes("good", appendix(OWNERS, "`list.md` | the lead | items"))
        self.assertIn("list.md\tthe lead\titems\tSK1 1.2", self.read(out, "owners.tsv"))
        self.assertNotIn("CS", self.read(out, "joints.tsv"))

    def test_owner_table_does_not_stand_in_for_a_writer(self):
        self.assert_refused("no_maker", "FINDING no-maker", "'budget.json'",
                            extra=appendix(OWNERS, "`budget.json` | the lead | money"))

    def test_stated_handover_fills_an_empty_column(self):
        done, out = self.assert_passes(
            "good", appendix(HANDS, "SK1 1.1 | SK1 1.2 | `said.md` | the words as said"))
        self.assertIn("the words as said", self.read(out, "joints.tsv"))
        self.assertIn("stated hand-over rows merged in: 1", done.stdout)

    def test_stated_handover_absent_from_the_text_is_refused(self):
        self.assert_refused("good", "FINDING stated hand-over not found", "'said.md' to SK2 1.1",
                            extra=appendix(HANDS, "SK1 1.1 | SK2 1.1 | `said.md` | words"),
                            at="CS-family.md:7")

    def test_conflicting_need_is_refused(self):
        self.assert_refused("good", "FINDING conflict", "only the totals",
                            extra=appendix(HANDS, "SK1 1.2 | SK2 1.1 | `list.md` | only the totals"),
                            at="CS-family.md:7")

    def test_conflicting_writer_is_refused(self):
        self.assert_refused("good", "FINDING conflict", "SK1 1.1",
                            extra=appendix(HANDS, "SK1 1.1 | SK2 1.1 | `list.md` |"),
                            at="CS-family.md:7")

    def test_row_named_as_not_a_handover_is_removed_and_counted(self):
        done, _out = self.assert_passes(
            "no_maker", appendix(DROPS, "`budget.json` | SK1:8 | only mentioned"))
        self.assertIn("removed as not hand-overs: 1", done.stdout)

    def test_not_a_handover_row_matching_nothing_is_refused(self):
        self.assert_refused("good", "FINDING not-a-hand-over row unused", "SK1:99",
                            extra=appendix(DROPS, "`list.md` | SK1:99 | stale"), at="CS-family.md:7")

    def test_run_order_table_refuses_a_cross_spec_receiver_before_its_sender(self):
        extra = appendix("run order | step", "1 | SK2 1.1", "2 | SK1 1.1")
        self.assert_refused("edge", "FINDING order", "'notes.md'", extra={
            "CS-family.md": extra["CS-family.md"],
            "SK1-loop.md": "**Step 1 — W** · AI\n├ **1.1** ALONE — writes `notes.md`\n"},
            at="SK2-reader.md:")

    def test_step_range_names_every_step_between(self):
        for span in ("1.1-1.4", "1.1 to 1.4"):
            _done, out = self.assert_passes(None, {"SK1-range.md": ladder(
                "writes `walk.md`", "writes `walk.md`", "writes `walk.md`", "writes `walk.md`",
                "reads `walk.md`")
                + "\n## HANDOFFS\n\n| section | who writes | who reads |\n|---|---|---|\n"
                + "| `walk.md` | %s | 1.5 |\n" % span})
            joint = next(r for r in self.rows(out, "joints.tsv") if r[4] == "walk.md")
            self.assertEqual(joint[2], "SK1 1.1+SK1 1.2+SK1 1.3+SK1 1.4", span)

    def test_written_by_names_the_writer_of_that_one_file_only(self):
        _done, out = self.assert_passes(None, {
            "SK1-plan.md": ladder("writes `plan.md`", "writes `words.md`"),
            "SK2-judge.md": ladder(
                "takes in: `plan.md` (the criteria, written by SK1 1.1), `words.md`")})
        written = {r[0]: r[3] for r in self.rows(out, "owners.tsv")}
        self.assertEqual(written, {"plan.md": "SK1 1.1", "words.md": "SK1 1.2"})

    def test_a_write_named_as_another_parts_is_not_this_steps(self):
        _done, out = self.assert_passes(None, {
            "SK1-talk.md": ladder("writes `words.md`", "reads `words.md`"),
            "SK2-ask.md": ladder("once SK1 has written the answers to `words.md`, goes on")})
        written = {r[0]: r[3] for r in self.rows(out, "owners.tsv")}
        self.assertNotIn("SK2", written["words.md"])

    def test_tables_carry_no_ruling_label_or_design_record_id(self):
        spec = "\n".join([
            "**Step 1 — GO** · AI",
            "├ \U0001F916 **1.1** ALONE — writes `words.md` (council F24; late shake M10) per F" "B 94, "
            "K" "65 and E" "15 (late M5, M13) [ruled: K" "65] [rests on Q" "8] (must-land 4)",
            "├ \U0001F916 **1.2** ALONE — reads `words.md`",
            "│         ⟶ for 1.2: \"words\" (each with an id: shake M22, J53, C2-2)",
            "", "## APPENDIX: TABLE COLUMNS", "", "| file | owner | holds |", "|---|---|---|",
            "| `words.md` | SK1 1.1 | his words (F" "B 95; R" "2) |"]) + "\n"
        _done, out = self.assert_passes(None, {"SK1-talk.md": spec})
        sys.path.insert(0, os.path.join(HERE, os.pardir))
        import label_grep
        record = re.compile(r"\b(?:council|shake|late|must-land)\b|\bJ53\b|\bC2-2\b|\bM\d")
        for name in ("steps.tsv", "joints.tsv", "owners.tsv"):
            for line in self.read(out, name).splitlines():
                self.assertEqual(list(label_grep.findings_in(line)), [], name + ": " + line)
                self.assertIsNone(record.search(line), name + ": " + line)
        self.assertIn("writes `words.md`", self.read(out, "steps.tsv"))
        self.assertIn("each with an id", self.read(out, "joints.tsv"))
        self.assertIn("his words", self.read(out, "owners.tsv"))

    def test_a_part_name_beside_a_record_word_is_kept(self):
        _done, out = self.assert_passes(None, {"SK1-talk.md": ladder(
            "writes `words.md`; his council (SK4) reviews each chunk",
            "reads `words.md` (never stops the run: council F17): a gap (shake M1; late M2).")})
        what = [r[3] for r in self.rows(out, "steps.tsv")]
        self.assertIn("his council (SK4) reviews each chunk", what[0])
        self.assertEqual(what[1], "reads `words.md` (never stops the run): a gap.")

    def test_every_step_row_loses_only_labels_from_its_spec_line(self):
        """Each steps.tsv row against its spec line: same words in the same order once the
        [ruled ...] marks, ruling labels and record ids (written out again here, narrower than
        the script's own pattern) are taken out, and no bracket left unpaired. Punctuation is not
        compared. Runs on a spec of hard cases, and on the folder GEN_TABLES_SPECS names if set."""
        hard = ladder(
            "writes `words.md`; his council (SK4) reviews, the shake (SK5) too (council F1, F8)",
            "reads `words.md` per F" "B 94 (late shake M5; C-2), the late sweep, shake 3 times "
            "(F1-slice-12, must-land 4) [ruled: K" "65]",
            "reads `words.md`, council (F13) and council F2, SK4 reviews (J53)")
        folders = []
        specs, out = self.temp(), self.temp()
        with open(os.path.join(specs, "SK1-hard.md"), "w", encoding="utf-8") as fh:
            fh.write(hard)
        folders.append((specs, out))
        if os.environ.get("GEN_TABLES_SPECS"):
            folders.append((os.environ["GEN_TABLES_SPECS"], self.temp()))
        removed = re.compile(
            r"\[(?:ruled|canon|rests on|OPEN)\b[^\]]*\]"
            r"|(?:\b(?:tracked )?per |\bruling )?\b(?:F" r"B[ -]?|[KRQE])\d+\b"
            r"|\b(?:council|late shake|shake|late|must-land|smarter-way)\s+"
            r"(?:\([MF]\d+(?:, *[MF]\d+)*\)|(?:M|F)\d+(?:, *[MF]\d+)*\b)"
            r"|\bmust-land \d+\b|\b(?:F1-slice|FJ|FA|C2?)-\d+\b|\bJ\d+\b")
        word = re.compile(r"\w+(?:[-']\w+)*")
        for specs, out in folders:
            subprocess.run([sys.executable, "-B", SCRIPT, "--specs", specs, "--out", out],
                           capture_output=True, text=True, timeout=90)
            rows = self.rows(out, "steps.tsv")
            self.assertTrue(rows, specs)
            for row in rows:
                name, number = row[5].rsplit(":", 1)
                with open(os.path.join(specs, name), encoding="utf-8") as fh:
                    line = fh.read().split("\n")[int(number) - 1]
                text = line.split("**%s**" % row[1].split()[1], 1)[1].strip()
                text = re.sub(r"^(?:ALONE|TALK)\s*[\u2014-]*\s*", "", text)
                self.assertEqual(word.findall(row[3]), word.findall(removed.sub(" ", text)), row[5])
                if text.count("(") == text.count(")"):
                    self.assertEqual(row[3].count("("), row[3].count(")"), row[5] + ": " + row[3])

    def test_lines_listed_in_a_file_read_it_and_is_listed_in_writes_it(self):
        _done, out = self.assert_passes(None, {"SK1-list.md": ladder(
            "each item is listed in `done.md`",
            "the lines listed in `done.md` are redrafted")})
        self.assertIn("SK1 1.2", [r[5] for r in self.rows(out, "joints.tsv")])
        self.assertEqual({r[0]: r[3] for r in self.rows(out, "owners.tsv")}["done.md"], "SK1 1.1")

    def test_what_each_walker_takes_in_is_every_sub_step_s(self):
        _done, out = self.assert_passes(None, {"SK1-walk.md": ladder(
            "writes `frame.md`") + "\n" + "\n".join([
                "**Step 2 — WALK** · AI",
                "├ \U0001F916 **2.1** ALONE — each walker takes in `frame.md`",
                "├ \U0001F916 **2.2** ALONE — the logic",
                "├ \U0001F916 **2.3** ALONE — the order"]) + "\n"})
        self.assertEqual(sorted(r[6] for r in self.rows(out, "joints.tsv")),
                         ["SK1 2.1", "SK1 2.2", "SK1 2.3"])

    def test_every_item_of_a_file_and_its_owner_are_not_writes(self):
        _done, out = self.assert_passes(None, {
            "SK1-keep.md": ladder("writes `open.md`"),
            "SK2-use.md": ladder(
                "writes `list.md`, including every `open.md` item",
                "writes `ids.md`, which triage (the owner of `open.md`) marks",
                "reads `list.md` and `ids.md`")})
        written = {r[0]: r[3] for r in self.rows(out, "owners.tsv")}
        self.assertEqual(written["open.md"], "SK1 1.1")


if __name__ == "__main__":
    unittest.main()
