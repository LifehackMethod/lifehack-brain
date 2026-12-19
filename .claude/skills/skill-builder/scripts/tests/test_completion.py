"""Tests for completion.py: GOOD / EDGE / PADDED / BROKEN-COPY. Stdlib unittest only."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("COMPLETION_UNDER_TEST") or os.path.join(HERE, "..", "completion.py")
OLD_SCRIPT = os.path.join(HERE, "fixtures", "completion_pre_round2e.py")  # the last completion.py before round 2e, from git (d670775e^)

BROKEN_DONE_FROM = 'if verdict == "done":'
BROKEN_DONE_TO = 'if True or verdict == "done":'

SPEC = """# draft spec — receipt sorter

## COVER SHEET
- **Skill name:** receipt sorter (D1)
- **One-liner:** <one line what it does>

## 1. WHAT THIS SKILL IS FOR
- The person it serves: people who run a weekly review [inferred]
- This skill runs only after /x has finished (D2)
- The screen shows one line per receipt (D3) [stale]
- The prompt file lives at prompts/step-1.md [builder's choice]

## 8. OPEN — NOT YET DECIDED
1. **Where do unsorted receipts go?** Recommendation: a holding folder · Confidence: medium · Load-bearing: high
"""

# hand-computed over SPEC:
#   done: D1, D2, builder's choice            = 3
#   not done: blank, inferred, stale, §8 item = 4
#   total = 7 → figure = round(300/7) = 43 → bar round(43/10) = 4 filled
EXPECTED_LINE = "▰▰▰▰▱▱▱▱▱▱ 43% · *not ready to move on*"

PINNED_TOTAL = 35  # slot lines of the blank skill-spec (a real blank or the wrapped rest of one); after the Ground skip and the phantom-slot fixes. 34 -> 35 in round 2f: ONE new blank, the flow picture in section 4


def run_script(script_path, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, script_path] + list(args),
                       capture_output=True, text=True, timeout=60, env=env)
    return p.returncode, p.stdout, p.stderr


def make_broken_copy(tmpdir):
    dest = os.path.join(tmpdir, "completion_broken.py")
    with open(SCRIPT, "r", encoding="utf-8") as f:
        src = f.read()
    assert BROKEN_DONE_FROM in src, "break marker missing from completion.py"
    broken = src.replace(BROKEN_DONE_FROM, BROKEN_DONE_TO)
    assert broken != src
    with open(dest, "w", encoding="utf-8") as f:
        f.write(broken)
    return dest


class CompletionGood(unittest.TestCase):
    def test_figure_line(self):
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(SPEC)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out.splitlines()[0], EXPECTED_LINE)
            self.assertNotIn("RECEIPT", out)   # receipts retired in round 2d

    def test_high_figure_gets_probandly_okay_phrase(self):
        text = "\n".join("- line %d (D%d)" % (i, i) for i in range(1, 10)) + \
               "\n\n## 8. OPEN — NOT YET DECIDED\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(text)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out.splitlines()[0], "▰▰▰▰▰▰▰▰▰▰ 100% · *probably okay to move on*")


class CompletionEdge(unittest.TestCase):
    def test_path_with_a_space(self):
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "my draft spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(SPEC)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out.splitlines()[0], EXPECTED_LINE)

    def test_multiline_value_line_counts(self):
        text = "- The answer spans two lines:\n  second line carries the citation (D5)\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(text)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertIn("100%", out)

    def test_empty_spec_prints_nothing_exits_zero(self):
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "empty.md")
            open(spec, "w", encoding="utf-8").close()
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out, "")


class CompletionPadded(unittest.TestCase):
    def test_right_words_buried_in_filler(self):
        # [inferred] anywhere on the line keeps it unconfirmed, even mid-sentence
        line = "- The legend describes how the [inferred] marker is removed on confirmation (D9)\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(line)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertIn("0%", out)

    def test_planner_and_ready_sections_not_counted(self):
        text = SPEC + "\n## FOR THE PLANNER AND THE BUILD\n- [ ] something the build does (D1)\n" \
                       "\n## READY FOR THE PLANNER?\n- How complete this spec is: computed by code (D2) [builder's choice]\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(text)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out.splitlines()[0], EXPECTED_LINE)  # unchanged figure

    def test_example_lines_and_prose_not_counted(self):
        text = "*Example:* `D1 · 2026-11-24 · amounts exactly as written (their request)`\n" \
               "A plain prose paragraph with no line-kind mark and no citation at all.\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(text)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertEqual(out, "")

    def test_stale_is_never_done_even_when_confirmed(self):
        text = "- Filled and cited (D1) [stale]\n"
        with tempfile.TemporaryDirectory() as td:
            spec = os.path.join(td, "spec.md")
            with open(spec, "w", encoding="utf-8") as f:
                f.write(text)
            rc, out, _ = run_script(SCRIPT, "--spec", spec)
            self.assertEqual(rc, 0)
            self.assertIn("0%", out)


def figure_of(text):
    with tempfile.TemporaryDirectory() as td:
        spec = os.path.join(td, "spec.md")
        with open(spec, "w", encoding="utf-8") as f:
            f.write(text)
        rc, out, _ = run_script(SCRIPT, "--spec", spec)
        assert rc == 0, out
        counts = run_script(SCRIPT, "--spec", spec, "--counts")[1].split()
        return out.splitlines()[0] if out else "", tuple(int(x) for x in counts)


NEW_LABELS = """## 1. WHAT IT IS · ▲ 10,000
- A guess about the person [machine guess · low confidence]
- A rule from a rulebook, quoted with a bracket pair [from canon · high confidence · canon/x.md "a <b> c"]
- A line the person decided [HITL · high confidence · ruling D3]
- A line with both labels, the weaker one wins [machine guess · low confidence] [HITL · high confidence · ruling D4]
"""
# hand-computed: four slots; done = canon + HITL = 2 (the guess and the mixed line are filled, not confirmed); figure 50
NEW_LABELS_LINE = "▰▰▰▰▰▱▱▱▱▱ 50% · *wouldn't recommend moving on yet*"


class CompletionNewLabels(unittest.TestCase):
    def test_new_labels_hand_computed_figure(self):
        line, counts = figure_of(NEW_LABELS)
        self.assertEqual(line, NEW_LABELS_LINE)
        self.assertEqual(counts, (4, 4, 2))      # total, filled, confirmed: a canon quote holding <b> is still FILLED

    def test_a_machine_guess_is_never_confirmed_even_beside_a_cite(self):
        self.assertEqual(figure_of("- a line [machine guess · low confidence · coordinator decision 3] (D2)\n")[1], (1, 1, 0))

    def test_old_ruled_is_not_read_and_stale_still_wins(self):
        self.assertEqual(figure_of("- decided [ruled]\n")[1], (0, 0, 0))   # an old mark: not read, as before round 2e
        self.assertEqual(figure_of("- decided [HITL · high confidence · ruling D1] [stale]\n")[1], (1, 1, 0))

    def test_a_blank_beside_a_label_is_unfilled(self):
        self.assertEqual(figure_of("- <[ask] who it is for> [machine guess · low confidence]\n")[1], (1, 0, 0))

    def test_a_canon_quote_holding_brackets_makes_no_phantom_slot(self):
        for quote in ('an arr[0] <x>', 'see [ask] and <tag>'):
            line = '- a line [from canon · high confidence · x.md "%s"]\n' % quote
            self.assertEqual(figure_of(line)[1], (1, 1, 1), quote)
        # brackets in a machine guess or a HITL label too
        self.assertEqual(figure_of('- a [machine guess · low confidence · "b[0] <y>"]\n')[1], (1, 1, 0))
        self.assertEqual(figure_of('- a [HITL · high confidence · ruling D1 "b[0] <y>"]\n')[1], (1, 1, 1))

    def test_an_unfilled_ruling_placeholder_is_not_confirmed(self):
        self.assertEqual(figure_of("- a [HITL · high confidence · ruling <n>]\n")[1], (1, 0, 0))
        self.assertEqual(figure_of("- a [HITL · high confidence · ruling D<n>]\n")[1], (1, 0, 0))
        self.assertEqual(figure_of("- a [HITL · high confidence · ruling D3]\n")[1], (1, 1, 1))

    def test_a_label_inside_a_code_span_is_the_form_mentioning_it_not_a_slot(self):
        text = "- the labels are `[machine guess · low confidence]` and `[HITL · high confidence · ruling <n>]`\n"
        self.assertEqual(figure_of(text), ("", (0, 0, 0)))


class CompletionOldMarks(unittest.TestCase):
    def test_old_marks_keep_their_meaning(self):
        self.assertEqual(figure_of("- a [inferred]\n")[1], (1, 1, 0))
        self.assertEqual(figure_of("- a [hypothesis]\n")[1], (1, 1, 0))
        self.assertEqual(figure_of("- a (D1)\n")[1], (1, 1, 1))
        self.assertEqual(figure_of("- a [builder's choice]\n")[1], (1, 1, 1))   # old figures do not move

    def test_old_marks_with_a_tail_are_not_read_as_labels(self):
        # the pre-round-2e script did not read these as marks: an old spec's figure must not move
        self.assertEqual(figure_of('- a [said "yes, that is it"]\n')[1], (0, 0, 0))
        self.assertEqual(figure_of("- a [ruled 4]\n")[1], (0, 0, 0))
        self.assertEqual(figure_of("- a [inferred, from the notes]\n")[1], (0, 0, 0))
        self.assertEqual(figure_of("- a [inferred — <source>]\n")[1], (1, 0, 0))   # only its blank counts, as before

    def test_a_spec_mixing_old_and_new_marks_reads_new_labels_only_by_the_new_rules(self):
        text = "- old [ruled 4]\n- new [HITL · high confidence · ruling D4]\n- old (D1)\n"
        self.assertEqual(figure_of(text)[1], (2, 2, 2))


class CompletionOldFiguresDoNotMove(unittest.TestCase):
    """The OLD completion.py (from git) and the NEW one, on two synthetic old-style specs that use every old mark, give identical counts."""
    FIXTURES = ("old_style_spec_component.txt", "old_style_spec_skillbuilder.txt")

    def test_identical_counts_on_old_style_specs(self):
        for name in self.FIXTURES:
            spec = os.path.join(HERE, "fixtures", name)
            old = run_script(OLD_SCRIPT, "--spec", spec, "--counts")
            new = run_script(SCRIPT, "--spec", spec, "--counts")
            self.assertEqual(old[0], 0, old)
            self.assertEqual(new[0], 0, new)
            self.assertEqual(new[1], old[1], name)
            self.assertGreater(int(old[1].split()[0]), 0)


GROUND_SPEC = """## 1. WHAT IT IS · ▲ 10,000
- a line the person decided [HITL · high confidence · ruling D1]

## ▲ Ground — the exact technical spec: proof, wiring, files
- g0 <[builder] never counted>

## 7. PROOF — HOW WE KNOW IT WORKS · ▲ Ground
- g1 <[builder] never counted>

## 9. HOW IT PLUGS INTO LIFEHACK · ▲ Ground
- g2 <[builder] never counted>

## 10. HOW WE KEEP · ▲ Ground
- g3 <[builder] never counted>

## 11. STEP PROMPTS · ▲ Ground
- g4 <[builder] never counted>

## G. THE BUILT SKILL: FILES · ▲ Ground
- g5 <[builder] never counted>

## 8. OPEN — NOT YET DECIDED · the record
1. **Where do the files go?** Recommendation: a folder · Confidence: low · Load-bearing: high
"""


class CompletionGroundSkip(unittest.TestCase):
    def test_every_ground_section_counts_zero_and_the_open_section_after_them_still_counts(self):
        line, counts = figure_of(GROUND_SPEC)
        self.assertEqual(counts, (2, 1, 1))       # the HITL line + the open item; six Ground blanks skipped
        self.assertTrue(line.startswith("▰▰▰▰▰▱▱▱▱▱ 50%"))

    def test_an_untagged_old_section_7_still_counts(self):
        self.assertEqual(figure_of("## 7. PROOF\n- p <[builder] x>\n")[1], (1, 0, 0))

    def test_the_tag_must_be_on_the_heading(self):
        self.assertEqual(figure_of("## 7. PROOF · ▲ 5,000\n- p <[builder] x>\n")[1], (1, 0, 0))


class CompletionRealTemplate(unittest.TestCase):
    FORM = os.path.join(HERE, "..", "..", "..", "..", "..", "system", "templates", "skill-spec-form", "skill-spec.md")

    def test_the_blank_skill_spec_is_pinned_and_has_no_phantom_slot(self):
        with open(self.FORM, encoding="utf-8") as f:
            text = f.read()
        line, counts = figure_of(text)
        self.assertEqual(counts, (PINNED_TOTAL, 0, 0))
        import importlib.util
        spec = importlib.util.spec_from_file_location("completion_under_test", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for _off, ln, section in mod.scan(text):
            if section == "count" and mod._classify(ln):
                self.assertFalse(ln.startswith("- The last column cites"), ln)


class CompletionBrokenCopy(unittest.TestCase):
    def test_suite_would_catch_everything_counts_done(self):
        """Good/padded figure assertions must FAIL on a copy where every slot counts done."""
        with tempfile.TemporaryDirectory() as td:
            broken = make_broken_copy(td)
            with tempfile.TemporaryDirectory() as td2:
                spec = os.path.join(td2, "spec.md")
                with open(spec, "w", encoding="utf-8") as f:
                    f.write(SPEC)
                rc, out, _ = run_script(broken, "--spec", spec)
                self.assertEqual(rc, 0)
                self.assertNotEqual(out.splitlines()[0], EXPECTED_LINE,
                                    "broken copy must not reproduce the true figure")
                # deterministic broken behaviour: every classified slot counts done (6 of 7)
                self.assertIn("▰▰▰▰▰▰▰▰▰▱ 86%", out)


class CompletionCouldNotCheck(unittest.TestCase):
    def test_missing_spec_file(self):
        rc, out, _ = run_script(SCRIPT, "--spec", "/nonexistent/no-spec.md")
        self.assertEqual(rc, 2)
        self.assertIn("REFUSED:", out)
        self.assertNotIn("RECEIPT", out)   # the REFUSED line is the verdict

    def test_bad_args(self):
        rc, _, _ = run_script(SCRIPT)
        self.assertEqual(rc, 2)
        rc, _, _ = run_script(SCRIPT, "--spec", "/nonexistent/x.md", "--timeout", "0")
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
