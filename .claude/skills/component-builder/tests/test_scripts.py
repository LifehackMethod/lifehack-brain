#!/usr/bin/env python3
"""Tests for /component-builder's own scripts (intake, candidates, finish_check) and its card's two code holds.

Prove-it shape: the baseline hold and the finish hold are each seen refusing a planted bad output through the
runner's own forbid part, and passing a good one. No model is called (the converter runs with --model off).

Run: python3 .claude/skills/component-builder/tests/test_scripts.py -v   (from the plugin root)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
PLUGIN = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
INTAKE = os.path.join(SKILL, "scripts", "intake.py")
CANDIDATES = os.path.join(SKILL, "scripts", "candidates.py")
FINISH = os.path.join(SKILL, "scripts", "finish_check.py")
ENGINE = os.path.join(PLUGIN, "system", "parts", "drafting", "draft.py")
GOOD = os.path.join(PLUGIN, "system", "parts", "drafting", "tests", "fixtures", "good-family.json")
FORBID = os.path.join(PLUGIN, "system", "parts", "forbidden_content.py")


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def card_forbid(stage_id):
    card = json.loads(read(os.path.join(SKILL, "card.json")))
    return [s for s in card["stages"] if s["id"] == stage_id][0]["checks"]["forbid"]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cb-test-")
        self.env = dict(os.environ, LIFEHACK_STAMP_LIST=os.path.join(self.tmp, "stamped.txt"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_py(self, args):
        return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=self.env)

    def forbid(self, stage_id, text_file):
        rules = os.path.join(self.tmp, stage_id + "-rules.json")
        with open(rules, "w", encoding="utf-8") as fh:
            json.dump(card_forbid(stage_id), fh)
        return self.run_py([FORBID, "--rules", rules, "--text-file", text_file]).returncode


class TestIntake(Base):
    def test_new_family_passes_the_baseline_hold(self):
        q = self.run_py([INTAKE, "--out", os.path.join(self.tmp, "out", "open.md"), "--mode", "new", "--family", "toy-plants", "--code-word", "RUN-T1"])
        self.assertEqual(q.returncode, 0, q.stderr)
        out = os.path.join(self.tmp, "out", "open.md")
        text = read(out)
        for h in ("## Mode", "## Baseline", "## Old material read", "Code word: RUN-T1"):
            self.assertIn(h, text)
        self.assertEqual(self.forbid("open", out), 0)

    def test_migration_without_a_baseline_is_held_by_code(self):
        q = self.run_py([INTAKE, "--out", os.path.join(self.tmp, "out", "open.md"), "--mode", "migrate", "--desk", "toydesk-none", "--code-word", "RUN-T2",
                         "--converter-model", "off"])
        self.assertIn(q.returncode, (1, 3), q.stderr)
        out = os.path.join(self.tmp, "out", "open.md")
        self.assertIn("BASELINE MISSING", read(out))
        self.assertEqual(self.forbid("open", out), 1, "the open step must not pass without a baseline")

    # The B1 test that planted `| M-1 |` rows (a shape the review lane never writes) is replaced by TestIntakeRound2,
    # built on the lane's real shapes (Round 2 B1b, K1).


class TestCandidates(Base):
    def test_shortlist_reads_the_inventory(self):
        said = os.path.join(self.tmp, "said.md")
        with open(said, "w", encoding="utf-8") as fh:
            fh.write("## What it is for\nEvery week, plan my calendar and email so nothing slips.\n")
        q = self.run_py([CANDIDATES, "--text-file", said])
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertIn("Inventory read:", q.stdout)
        self.assertRegex(q.stdout, r"- \d+ · (tool|skill|part) · `")


class TestFinishCheck(Base):
    def draft_family(self, wd):
        q = self.run_py([ENGINE, "draft", GOOD, "--out", os.path.join(wd, "family"), "--no-counters"])
        self.assertEqual(q.returncode, 0, q.stdout)

    def test_pass_on_a_good_family_and_the_finish_hold_lets_it_through(self):
        self.draft_family(self.tmp)
        q = self.run_py([FINISH, "--out", os.path.join(self.tmp, "out", "conform.md"), "--code-word", "RUN-T4"])
        self.assertEqual(q.returncode, 0, q.stderr)
        out = os.path.join(self.tmp, "out", "conform.md")
        self.assertTrue(read(out).startswith("VERDICT: PASS"), read(out))
        self.assertEqual(self.forbid("conform", out), 0)

    def test_a_finding_seen_at_intake_without_a_fate_holds_the_finish(self):
        self.draft_family(self.tmp)
        with open(os.path.join(self.tmp, "findings-seen.json"), "w", encoding="utf-8") as fh:
            json.dump({"findings": [{"id": "T-1", "source": "x"}, {"id": "M-9", "source": "x"}]}, fh)
        self.run_py([FINISH, "--out", os.path.join(self.tmp, "out", "conform.md"), "--code-word", "RUN-T5"])
        out = os.path.join(self.tmp, "out", "conform.md")
        text = read(out)
        self.assertTrue(text.startswith("VERDICT: FAIL"), text)
        self.assertIn("M-9 (x): NO FATE", text)
        self.assertEqual(self.forbid("conform", out), 1, "the conform step must not pass on a FAIL")

    def test_a_part_failing_conform_holds_the_finish(self):
        self.draft_family(self.tmp)
        os.remove(os.path.join(self.tmp, "family", "plants-weekly", "wiring.md"))
        self.run_py([FINISH, "--out", os.path.join(self.tmp, "out", "conform.md"), "--code-word", "RUN-T6"])
        out = os.path.join(self.tmp, "out", "conform.md")
        self.assertIn("plants-weekly: FAIL", read(out))
        self.assertEqual(self.forbid("conform", out), 1)


# ── Round 2 B1b: a synthetic world in the review lane's REAL shapes (no private content) ─────────────
sys.path.insert(0, os.path.join(PLUGIN, "system", "tools", "review_lane"))
import common as lane_common  # noqa: E402  (the one copy of the review store's path)

R1 = """<!-- filed by record_review.py; code-written header, the council report follows verbatim -->
# Review 2027-01-01-toydesk-weekly-r1

- skill: toydesk-weekly
- folder: {draft}
- verdict: fail
- kept: HIGH 1, MEDIUM 0, LOW 1
- run dir: {run1}

---
VERDICT: fail

# Council page: toydesk-weekly

## ONE PAGE

Something.

## KEPT

- K1 · HIGH · changes meaning yes · card.json:L3 · canon/x.md:1 · the list forgets rain days; count them in code · s01 F1
- K2 · LOW · changes meaning no · SKILL.md:L2 · canon/y.md:4 · wording of the title · o1 F2

## HIGH CHECK (K1-K1)
K1: FIXED - not a finding line

## REJECTED

- s02 F3 at HIGH: overstated.
"""

R2 = """<!-- filed by record_review.py; code-written header, the council report follows verbatim -->
# Review 2027-01-02-toydesk-weekly-r2

- skill: toydesk-weekly
- folder: {draft}
- verdict: pass
- kept: HIGH 0, MEDIUM 1, LOW 2
- run dir: {run2}

---
VERDICT: pass

## KEPT

- K1 · MEDIUM · changes meaning yes · prompts/02.md:L9 · canon/x.md:7 · the wrap writes twice on a rerun; make it repeat-safe · s03 F2
- K2 · LOW · changes meaning no · wiring.md:L4 · canon/z.md:2 · name the tile · gap F1
- K3 · LOW · changes meaning no · frame.md:L1 · canon/z.md:9 · date the status line · s04 F4

## CARRIED FROM RUN 1
- run-1 K2 LOW, wording: live.
"""

MERGED = """# Merged findings: 2 from 2 reports
Grades: HIGH 0, MEDIUM 1, LOW 1

## Folder SKILL.md:L2

### s02 F5
- Severity: MEDIUM
- Changes meaning: yes
- Folder (SKILL.md:L2): "quote"
- Why: a reason.

## Folder card.json:L3

### o1 F8
- Severity: LOW
- Changes meaning: no
- Folder (card.json:L3): "quote"
- Why: another reason.
"""


class World(Base):
    """A toy desk in every place intake must look: a live copy that loads, a prior draft with a review record, the
    review store with two filed reports, a desk list, and a personal jobs.md with one long row."""

    def setUp(self):
        super().setUp()
        t = self.tmp
        self.home_skills = os.path.join(t, "home-skills")
        self.pc = os.path.join(t, "pc")
        self.notes = os.path.join(t, "notes")
        self.live = os.path.join(self.home_skills, "toydesk-weekly")
        self.draft = os.path.join(self.pc, "desks", "toydesk", "drafts", "toydesk-weekly")
        for d in (self.live, self.draft, os.path.join(self.pc, ".claude", "skills")):
            os.makedirs(d)
        self.put(os.path.join(self.live, "SKILL.md"), "---\nname: toydesk-weekly\ndescription: \"Weekly toy check.\"\n---\n\n# Toy weekly (LIVE)\n\nShows the week.\n")
        self.put(os.path.join(self.draft, "SKILL.md"), "---\nname: toydesk-weekly\ndescription: \"Use when a toy.\"\n---\n\n# Toy weekly (ROUND 1 DRAFT)\n")
        self.put(os.path.join(self.draft, ".review.json"), json.dumps({"review_id": "2027-01-02-toydesk-weekly-r2"}))
        self.store = os.path.join(self.notes, lane_common.REVIEWS_REL, "toydesk-weekly")
        self.run1, self.run2 = os.path.join(t, "lane-run1"), os.path.join(t, "lane-run2")
        self.put(os.path.join(self.store, "2027-01-01-toydesk-weekly-r1.md"), R1.format(draft=self.draft, run1=self.run1))
        self.put(os.path.join(self.store, "2027-01-02-toydesk-weekly-r2.md"), R2.format(draft=self.draft, run2=self.run2))
        self.put(os.path.join(self.run2, "COUNCIL.md"), R2.split("---\n", 1)[1])
        self.put(os.path.join(self.run2, "merged-findings.md"), MERGED)
        self.desk_list = os.path.join(self.notes, "desks", "desk-registry.yaml")
        self.put(self.desk_list, "schema_version: 1\ndesks:\n  - desk_id: toydesk\n    open_loops_path: desks/toydesk/state/open-loops.md\n"
                 "    backlog_mode: register\n    purpose_path: desks/toydesk/canon/purpose.md\n    reads_external: no\n")
        self.long_row = "toydesk-nudge | no | 604800 | " + "a weekly nudge ran and wrote its receipt " * 12 + "| ~/x ~ ok | none | 60 | desk | run.sh"
        self.put(os.path.join(self.pc, "jobs.md"), "# Personal jobs\n\n```jobs\n# name | enabled | interval | outcome | check | model | budget | source | command\n"
                 "# toydesk-nudge: the weekly nudge. Row OFF until the person switches it on.\n" + self.long_row + "\n"
                 "other-desk-job | yes | 60 | x | y | none | 1 | s | c\n```\n\nNot a row: toydesk-nudge | prose mention\n")
        self.env["LIFEHACK_DESK_LIST"] = self.desk_list
        # B1c: the engine reads a job's state from the job lists at run time; point it at this toy's list only
        self.env["LIFEHACK_PERSONAL_JOBS_FILE"] = os.path.join(self.pc, "jobs.md")
        self.base = os.path.join(t, "baseline.md")
        self.put(self.base, "One real run, recorded with the person. What is wrong today: it forgets rain.\n")
        self.wd = os.path.join(t, "run")

    def sha_of(self, folder):
        sys.path.insert(0, os.path.dirname(INTAKE))
        try:
            import intake
            return intake.sha(folder)
        finally:
            sys.path.pop(0)

    def put(self, p, text):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)

    def intake(self, *extra, baseline=True, code="RUN-W1"):
        args = [INTAKE, "--out", os.path.join(self.wd, "out", "open.md"), "--mode", "migrate", "--desk", "toydesk",
                "--converter-model", "off", "--notes", self.notes, "--personal-code", self.pc,
                "--skill-root", self.home_skills, "--skill-root", os.path.join(self.pc, ".claude", "skills"),
                "--code-word", code] + (["--baseline", self.base] if baseline else []) + list(extra)
        q = self.run_py(args)
        return q, read(os.path.join(self.wd, "out", "open.md"))

    def seen(self):
        return json.loads(read(os.path.join(self.wd, "findings-seen.json")))["findings"]


class TestIntakeRound2(World):
    def test_k1_the_lanes_real_shapes_are_read_with_their_text(self):
        q, text = self.intake("--findings", os.path.join(self.run2, "merged-findings.md"))
        self.assertEqual(q.returncode, 0, q.stderr + text)
        seen = self.seen()
        kept = [f for f in seen if f["kind"] == "kept"]
        self.assertEqual(len(kept), 5, seen)
        self.assertEqual(sorted(f["id"] for f in seen if f["kind"] == "reader"), ["o1 F8", "s02 F5"])
        k1 = [f for f in seen if f["review_id"] == "2027-01-01-toydesk-weekly-r1" and f["id"] == "K1"][0]
        self.assertEqual(k1["grade"], "HIGH")
        self.assertIn("the list forgets rain days; count them in code", k1["text"])
        self.assertTrue(k1["report"].endswith("2027-01-01-toydesk-weekly-r1.md") and k1["line"] > 0)
        self.assertIn("7 open findings in all", text)
        self.assertIn("matches its header (HIGH 0, MEDIUM 1, LOW 2)", text)

    def test_k1_a_report_read_as_zero_fails_loudly(self):
        odd = os.path.join(self.tmp, "odd.md")
        self.put(odd, "## KEPT\n\n- K1 - HIGH - a finding in a shape nobody reads\n")
        q, text = self.intake("--findings", odd)
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("INTAKE FAULT: %s: the file exists and is not empty, but no finding was read" % odd, text)
        self.assertEqual(self.forbid("open", os.path.join(self.wd, "out", "open.md")), 1)

    def test_k1_a_count_that_disagrees_with_the_header_fails(self):
        p = os.path.join(self.store, "2027-01-02-toydesk-weekly-r2.md")
        self.put(p, read(p).replace("- kept: HIGH 0, MEDIUM 1, LOW 2", "- kept: HIGH 0, MEDIUM 1, LOW 3"))
        q, text = self.intake()
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("but its header says kept", text)

    def test_k2_the_same_id_in_two_reports_keeps_both(self):
        q, text = self.intake()
        keys = {(f["review_id"], f["id"]) for f in self.seen()}
        self.assertIn(("2027-01-01-toydesk-weekly-r1", "K1"), keys)
        self.assertIn(("2027-01-02-toydesk-weekly-r2", "K1"), keys)
        self.assertEqual(len(keys), 5)

    def test_k2_the_same_review_read_twice_is_not_counted_twice(self):
        q, text = self.intake("--findings", os.path.join(self.run2, "COUNCIL.md"))
        self.assertEqual(q.returncode, 0, text)
        self.assertEqual(len(self.seen()), 5)
        self.assertIn("3 already read from the same review", text)

    def test_k3_intake_finds_the_reports_itself(self):
        q, text = self.intake()
        self.assertEqual(q.returncode, 0, text)
        self.assertEqual(text.count("found by code in the review store for toydesk-weekly"), 2)

    def test_k3_zero_reports_is_a_named_failure(self):
        shutil.rmtree(self.store)
        os.remove(os.path.join(self.draft, ".review.json"))
        q, text = self.intake()
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("no review report found for toydesk-weekly", text)
        self.assertIn("INTAKE FAULT: no review report was found for any old skill of desk toydesk", text)
        q, text = self.intake("--no-review-reports", "this desk was never reviewed (the person, 2027-01-02)")
        self.assertEqual(q.returncode, 0, text)
        self.assertIn("NO REVIEW REPORTS, and the person said why", text)

    def test_k3_a_review_record_naming_a_missing_report_fails(self):
        os.remove(os.path.join(self.store, "2027-01-02-toydesk-weekly-r2.md"))
        q, text = self.intake()
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("names review 2027-01-02-toydesk-weekly-r2, but that report was not found", text)

    def test_k4_a_rerun_after_a_missing_baseline_keeps_everything(self):
        q, text = self.intake(baseline=False)
        self.assertEqual(q.returncode, 3, text)
        self.assertIn("BASELINE MISSING", text)
        first = {(f["review_id"], f["id"]) for f in self.seen()}
        self.assertEqual(len(first), 5)
        os.rename(self.store, self.store + ".away")      # the rerun reads no report at all
        q, text = self.intake("--no-review-reports", "rerun without the store", code="RUN-W2")
        self.assertEqual({(f["review_id"], f["id"]) for f in self.seen()}, first, "a rerun must never drop a finding")
        self.assertIn("5 open findings in all", text)
        self.assertIn("5 kept from an earlier pass", text)
        self.assertIn("loss check: verdict=PASS", text)
        self.assertIn("converted earlier in this run", text)
        self.assertNotIn("left as it was", text)

    def test_k4_a_converted_copy_with_no_record_is_a_fault(self):
        self.intake()
        os.remove(os.path.join(self.wd, "old", "toydesk-weekly.intake.json"))
        q, text = self.intake(code="RUN-W3")
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("no record of its conversion", text)

    def test_k6_the_live_copy_is_the_old_skill_and_the_draft_is_labelled(self):
        q, text = self.intake()
        self.assertEqual(q.returncode, 0, text)
        found = [l for l in text.splitlines() if l.startswith("Found:")][0]
        self.assertIn("toydesk-weekly (%s) as the old skill" % os.path.realpath(self.live), found)
        self.assertIn("prior draft, not the old skill: toydesk-weekly (%s)" % os.path.realpath(self.draft), found)
        rec = json.loads(read(os.path.join(self.wd, "old", "toydesk-weekly.intake.json")))
        self.assertEqual(rec["source"], os.path.realpath(self.live))
        self.assertEqual(rec["source_sha256"], self.sha_of(self.live))

    def test_k6_a_name_clash_between_copies_that_load_is_a_fault(self):
        twin = os.path.join(self.pc, ".claude", "skills", "toydesk-weekly")
        os.makedirs(twin)
        self.put(os.path.join(twin, "SKILL.md"), "---\nname: toydesk-weekly\n---\n# twin\n")
        q, text = self.intake()
        self.assertEqual(q.returncode, 1, text)
        self.assertIn("INTAKE FAULT: name clash: old skill toydesk-weekly is found in 2 places", text)
        self.assertFalse(os.path.exists(os.path.join(self.wd, "old", "toydesk-weekly")), "a clash converts nothing")

    def test_k7_failed_or_missing_inputs_exit_non_zero_by_name(self):
        cases = [(["--findings", os.path.join(self.tmp, "nope.md")], "findings file %s: NOT FOUND" % os.path.join(self.tmp, "nope.md")),
                 (["--old-skill", os.path.join(self.tmp, "empty-dir")], "--old-skill %s has no SKILL.md" % os.path.join(self.tmp, "empty-dir")),
                 (["--job", "toydesk-missing"], "job toydesk-missing: no row found")]
        os.makedirs(os.path.join(self.tmp, "empty-dir"))
        for extra, words in cases:
            with self.subTest(words=words):
                shutil.rmtree(self.wd, ignore_errors=True)
                q, text = self.intake(*extra)
                self.assertEqual(q.returncode, 1, text)
                self.assertIn("INTAKE FAULT: " + words, text)
                self.assertIn(words, q.stderr)
                self.assertEqual(self.forbid("open", os.path.join(self.wd, "out", "open.md")), 1)
        shutil.rmtree(self.wd, ignore_errors=True)
        q = self.run_py([INTAKE, "--out", os.path.join(self.wd, "out", "open.md"), "--mode", "migrate", "--desk", "toydesk",
                         "--converter-model", "off", "--notes", os.path.join(self.tmp, "no-notes"), "--personal-code", self.pc,
                         "--skill-root", self.home_skills, "--baseline", self.base, "--code-word", "RUN-W4"])
        self.assertEqual(q.returncode, 1)
        self.assertIn("the notes folder is not set", read(os.path.join(self.wd, "out", "open.md")))

    def test_k9_job_rows_are_copied_whole(self):
        q, text = self.intake()
        jobs = json.loads(read(os.path.join(self.wd, "jobs-seen.json")))["jobs"]
        self.assertEqual([j["name"] for j in jobs], ["toydesk-nudge"])
        self.assertEqual(jobs[0]["row"], self.long_row)
        self.assertGreater(len(jobs[0]["row"]), 400)
        self.assertIn("Row OFF until the person switches it on", jobs[0]["comment"])
        self.assertEqual(jobs[0]["enabled"], "no")


def migration_decisions(seen_path, jobs_path):
    """The toy set made a migration from what intake recorded: a fate for every (review, id), the desk, each job."""
    ds = json.loads(read(GOOD))
    ds["findings"] = [{"id": f["id"], "source": f["review_id"], "fate": "carried", "part": "family",
                       "reason": "[stand-in] held for the person's real use."} for f in json.loads(read(seen_path))["findings"]]
    ds["desk"] = {"name": "toydesk", "source": "out/listen.md, ## Played back, settled 2027-01-02 [stand-in]",
                  "purpose": ["Every plant gets water on time.", "Once a week the person sees what is due."],
                  "card": {"name": "toydesk", "canon": "canon/canon.md", "diary": "diary/"},
                  "open_loops": "None."}
    ds["jobs"] = [{"name": j["name"], "row": j["row"], "answer": "on-demand", "said": "2027-01-02 [stand-in]: only when I ask.",
                   "routine_part": "plants-weekly", "state": "enabled column %s, as the row stands" % j["enabled"], "tile": "none"}
                  for j in json.loads(read(jobs_path))["jobs"]]
    return ds


class TestFinishCheckRound2(World):
    def migrate_and_draft(self, tamper=None):
        q, text = self.intake()
        self.assertEqual(q.returncode, 0, text)
        ds = migration_decisions(os.path.join(self.wd, "findings-seen.json"), os.path.join(self.wd, "jobs-seen.json"))
        if tamper:
            tamper(ds)
        dp = os.path.join(self.wd, "decisions.json")
        with open(dp, "w", encoding="utf-8") as fh:
            json.dump(ds, fh, indent=1)
        q = self.run_py([ENGINE, "draft", dp, "--out", os.path.join(self.wd, "family"), "--no-counters"])
        self.assertEqual(q.returncode, 0, q.stdout)
        q = self.run_py([FINISH, "--out", os.path.join(self.wd, "out", "conform.md"), "--code-word", "RUN-F1"])
        return q, read(os.path.join(self.wd, "out", "conform.md"))

    def test_a_whole_migration_passes(self):
        q, text = self.migrate_and_draft()
        self.assertTrue(text.startswith("VERDICT: PASS"), text)
        self.assertIn("5 findings seen at intake; 5 came in with a fate", text)

    def test_k2_a_fate_is_matched_by_review_and_id(self):
        q, text = self.migrate_and_draft(lambda ds: ds.__setitem__(
            "findings", [f for f in ds["findings"] if (f["source"], f["id"]) != ("2027-01-02-toydesk-weekly-r2", "K1")]))
        self.assertTrue(text.startswith("VERDICT: FAIL"), text)
        self.assertIn("- K1 (2027-01-02-toydesk-weekly-r2): NO FATE", text)
        self.assertEqual(self.forbid("conform", os.path.join(self.wd, "out", "conform.md")), 1)

    def test_k8_a_migration_without_the_desk_shape_fails(self):
        q, text = self.migrate_and_draft(lambda ds: ds.__setitem__("desk", "toydesk"))
        self.assertTrue(text.startswith("VERDICT: FAIL"), text)
        self.assertIn("no desk shape", text)

    def test_k9_a_job_seen_at_intake_with_no_answer_fails(self):
        q, text = self.migrate_and_draft(lambda ds: ds.pop("jobs"))
        self.assertTrue(text.startswith("VERDICT: FAIL"), text)
        self.assertIn("job toydesk-nudge: NO ANSWER", text)


def sha_file(p):
    import hashlib
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


class TestB1cJobState(World):
    """Round 2 B1c (review 2027-01-02-component-builder-r2 K1): the person is told each job's REAL state, read from
    the job list at run time; an on-demand answer on a running job is a switch-off PROPOSED pending his yes, and
    nothing writes the job list."""

    def set_enabled(self, enabled):
        p = os.path.join(self.pc, "jobs.md")
        self.put(p, read(p).replace(self.long_row, self.long_row.replace("toydesk-nudge | no |", "toydesk-nudge | %s |" % enabled)))
        return p

    def answer(self, ans):
        return lambda ds: [j.__setitem__("answer", ans) for j in ds["jobs"]]

    migrate_and_draft = TestFinishCheckRound2.migrate_and_draft

    def test_a_yes_row_is_reported_on(self):
        self.set_enabled("yes")
        q, text = self.intake()
        self.assertIn("ON now", text)
        q, text = self.migrate_and_draft(self.answer("keep"))
        self.assertTrue(text.startswith("VERDICT: PASS"), text)
        self.assertIn("- job toydesk-nudge: keep; ON now: running on its schedule", text)
        self.assertNotIn("off until", text)

    def test_a_no_row_is_reported_off(self):
        q, text = self.migrate_and_draft(self.answer("keep"))
        self.assertIn("- job toydesk-nudge: keep; OFF now: not running", text)
        self.assertNotIn("ON now", text)

    def test_on_demand_on_a_yes_row_is_a_pending_proposal_and_the_job_list_is_untouched(self):
        p = self.set_enabled("yes")
        before = sha_file(p)
        q, text = self.migrate_and_draft(self.answer("on-demand"))
        self.assertTrue(text.startswith("VERDICT: PASS"), text)
        self.assertIn("PROPOSED, pending his yes: switch toydesk-nudge off", text)
        to = os.path.join(self.wd, "review-bundle.json")
        q = self.run_py([ENGINE, "bundle", os.path.join(self.wd, "family"), "--to", to])
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        self.assertEqual(json.loads(read(to))["jobs"][0]["switch_off"]["status"], "pending his yes")
        self.assertEqual(sha_file(p), before, "the job list changed")



class TestB1dFailClosed(World):
    """Round 2 B1d (the failed re-read of B1c): a job state that cannot be read is "state not read", the finish check
    fails and nothing is proposed; intake and job-state read the same lists (--personal-code honoured by both). Each
    was seen failing on the B1c skill and engine first."""

    migrate_and_draft = TestFinishCheckRound2.migrate_and_draft
    set_enabled = TestB1cJobState.set_enabled
    answer = TestB1cJobState.answer

    def test_an_unreadable_list_fails_the_finish_check_and_proposes_nothing(self):
        p = self.set_enabled("yes")
        q, text = self.intake()
        self.assertEqual(q.returncode, 0, text)
        self.assertIn("ON now", text)
        os.chmod(p, 0)
        try:
            ds = migration_decisions(os.path.join(self.wd, "findings-seen.json"), os.path.join(self.wd, "jobs-seen.json"))
            dp = os.path.join(self.wd, "decisions.json")
            with open(dp, "w", encoding="utf-8") as fh:
                json.dump(ds, fh, indent=1)   # every job answered on-demand: a running job would be proposed off
            q = self.run_py([ENGINE, "draft", dp, "--out", os.path.join(self.wd, "family"), "--no-counters"])
            self.assertEqual(q.returncode, 0, q.stdout)
            q = self.run_py([FINISH, "--out", os.path.join(self.wd, "out", "conform.md"), "--code-word", "RUN-F1"])
            text = read(os.path.join(self.wd, "out", "conform.md"))
        finally:
            os.chmod(p, 0o600)
        self.assertTrue(text.startswith("VERDICT: FAIL"), text)
        self.assertIn("job toydesk-nudge: state not read", q.stdout)
        self.assertIn("STATE NOT READ", text)
        self.assertNotIn("PROPOSED", text)
        self.assertNotIn("OFF now", text)
        self.assertEqual(self.forbid("conform", os.path.join(self.wd, "out", "conform.md")), 1)

    def test_an_unreadable_list_at_intake_is_a_fault_never_off(self):
        p = self.set_enabled("yes")
        os.chmod(p, 0)
        try:
            q, text = self.intake()
        finally:
            os.chmod(p, 0o600)
        self.assertEqual(q.returncode, 1, text)
        self.assertNotIn("OFF now", text)
        self.assertIn("INTAKE FAULT", text)

    def test_intake_and_finish_read_the_same_lists_with_personal_code(self):
        # the environment points at ANOTHER personal list where the job is ON; intake was run with --personal-code (OFF)
        other = os.path.join(self.tmp, "other-jobs.md")
        self.put(other, "```jobs\n" + self.long_row.replace("toydesk-nudge | no |", "toydesk-nudge | yes |") + "\n```\n")
        self.env["LIFEHACK_PERSONAL_JOBS_FILE"] = other
        q, text = self.intake()
        self.assertIn("OFF now", text)
        q, text = self.migrate_and_draft(self.answer("on-demand"))
        self.assertIn("- job toydesk-nudge: on-demand; OFF now: not running", text)
        self.assertNotIn("ON now", text)
        self.assertNotIn("PROPOSED", text)
        self.assertEqual(json.loads(read(os.path.join(self.wd, "jobs-seen.json")))["personal_code"], os.path.abspath(self.pc))


if __name__ == "__main__":
    unittest.main()
