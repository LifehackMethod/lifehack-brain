#!/usr/bin/env python3
"""Tests for the drafting engine (system/parts/drafting/draft.py).

Prove-it shape: each planted bad decision set is refused BY NAME and nothing is written; the good toy
family drafts folders that pass conform.py --json, are stamped drafted by review_mark.py, and leave one
counter line per part. A broken engine variant (its validator emptied) is shown letting a planted bad set
through, so the refusal test is seen failing first.

Run: python3 -m unittest system/parts/drafting/tests/test_drafting.py -v   (from the plugin root)
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "draft.py")
GOOD = os.path.join(HERE, "fixtures", "good-family.json")
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def load_good():
    with open(GOOD, encoding="utf-8") as fh:
        return json.load(fh)


# Each plant: (expected fault code, a function that breaks a copy of the good set)
def _p(f):
    return f


PLANTS = {
    "D-UNKNOWN-KEY": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("modee", "talk")),
    "D-FAMILY-NAME": _p(lambda d: d.__setitem__("family", "Toy Plants")),
    "D-LOCATION": _p(lambda d: d.__setitem__("location", "somewhere")),
    "D-PARENT": _p(lambda d: d.pop("frame")),
    "D-NO-PARTS": _p(lambda d: d.__setitem__("parts", [])),
    "D-PART-NAME": _p(lambda d: d["parts"][1].__setitem__("name", "plants-weekly")),
    "D-SHAPE": _p(lambda d: d["parts"][0].__setitem__("shape", "cron-producer")),
    "D-SHAPE-STEPS": _p(lambda d: d["parts"][1]["steps"].append(copy.deepcopy(d["parts"][1]["steps"][0]) | {"id": "add-2", "out": "out/add-2.md"})),
    "D-DESC": _p(lambda d: d["parts"][0].__setitem__("description", "Shows the due plants.")),
    "D-STEP-ID": _p(lambda d: d["parts"][0]["steps"][1].__setitem__("id", "due-list")),
    "D-KIND-MODE": _p(lambda d: d["parts"][0]["steps"][1].__setitem__("mode", "alone")),
    "D-CHECKS-EMPTY": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("checks", {})),
    "D-CHECKS-NO-CONTENT": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("checks", {"code_word": True})),
    "D-CHECK-KEY": _p(lambda d: d["parts"][0]["steps"][0]["checks"].__setitem__("heading", ["## X"])),
    "D-LABEL": _p(lambda d: d["frame"]["decisions"][0].__setitem__("label", "ruled")),
    "D-NEVER-APPROVAL": _p(lambda d: d["frame"]["never_do"][0].pop("approved_by")),
    "D-BLANK-SLOT": _p(lambda d: d["frame"].__setitem__("done_lines", "")),
    "D-INPUT-ABSENT": _p(lambda d: d["frame"]["inputs"][0].pop("if_absent")),
    "D-FINDING-FATE": _p(lambda d: d["findings"][1].__setitem__("fate", "later")),
    "D-FINDING-PART": _p(lambda d: d["findings"][0].__setitem__("part", "plants-monthly")),
    "D-INPUT-ORDER": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("inputs", ["out/what-was-done.md"])),
    "D-OUT-PATH": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("out", "../escape.md")),
    "D-SLOTS": _p(lambda d: d["parts"][0]["steps"][1].pop("slots")),
    "D-NONE-OF-THESE": _p(lambda d: d["parts"][0]["steps"][1]["slots"].__setitem__("valid_responses", ["yes", "no"])),
    "D-TOOL-UNRESOLVED": _p(lambda d: d["parts"][0]["wiring"]["tools"].append({"path": "system/tools/weekly_review.py", "why": "made up"})),
    "D-HARD-RULE": _p(lambda d: d["parts"][0]["wiring"]["hard_rules"][0].pop("held_by")),
    "D-READ-UNRESOLVED": _p(lambda d: d["parts"][0]["steps"][0].__setitem__("reads", [{"file": "scripts/due.py", "why": "x"}])),
    "D-PRIVATE-PATH": _p(lambda d: (d.__setitem__("location", "plugin"),
                                    d["frame"].__setitem__("status", "see /Users" + "/someone/notes"))),
    "D-HELPER": _p(lambda d: d["parts"][0].__setitem__("helpers", [{"name": "reader", "model": "sonnet", "task": "read"}])),
}


def run(args, env=None):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=e)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="drafting-test-")
        # B1d: every test reads planted job lists (an empty plugin list, no personal list), never the machine's real ones
        empty = os.path.join(self.tmp, "no-jobs.md")
        with open(empty, "w", encoding="utf-8") as fh:
            fh.write("```jobs\n```\n")
        self.env = {"LIFEHACK_STAMP_LIST": os.path.join(self.tmp, "stamped.txt"),
                    "LIFEHACK_JOBS_FILE": empty, "LIFEHACK_PERSONAL_JOBS_FILE": ""}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_set(self, ds, name="set.json"):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(ds, fh)
        return p


class TestPlantedBadSets(Base):
    def test_good_set_validates(self):
        q = run([ENGINE, "validate", GOOD])
        self.assertEqual(q.returncode, 0, q.stdout)
        self.assertEqual(json.loads(q.stdout)["faults"], [])

    def test_every_plant_is_refused_by_name_and_nothing_is_written(self):
        for code, breaker in PLANTS.items():
            with self.subTest(code=code):
                ds = load_good()
                breaker(ds)
                p = self.write_set(ds, code + ".json")
                out = os.path.join(self.tmp, "out-" + code)
                q = run([ENGINE, "draft", p, "--out", out, "--no-counters"], self.env)
                self.assertEqual(q.returncode, 1, q.stdout)
                codes = [f["code"] for f in json.loads(q.stdout)["faults"]]
                self.assertIn(code, codes, "planted %s not named; got %s" % (code, codes))
                self.assertFalse(os.path.exists(out), "a refused set wrote %s" % out)

    def test_refusal_is_seen_failing_on_a_broken_engine_first(self):
        """The plant test above would not catch a validator that lets everything through: prove it bites."""
        broken_dir = os.path.join(self.tmp, "broken")
        os.makedirs(broken_dir)
        src = read(ENGINE)
        anchor = '    faults = validate(ds)\n    if faults:'
        self.assertIn(anchor, src)
        broken = os.path.join(broken_dir, "draft.py")
        with open(broken, "w", encoding="utf-8") as fh:
            fh.write(src.replace(anchor, '    faults = []\n    if faults:').replace(
                'HERE = os.path.dirname(os.path.abspath(__file__))',
                'HERE = %r' % os.path.dirname(os.path.abspath(ENGINE))))
        ds = load_good()
        PLANTS["D-FINDING-FATE"](ds)
        p = self.write_set(ds)
        q = run([broken, "draft", p, "--out", os.path.join(self.tmp, "broken-out"), "--no-counters", "--no-birth"], self.env)
        self.assertEqual(q.returncode, 0, "the broken engine should let the planted set through: " + q.stdout)
        q = run([ENGINE, "draft", p, "--out", os.path.join(self.tmp, "real-out"), "--no-counters", "--no-birth"], self.env)
        self.assertEqual(q.returncode, 1)
        self.assertIn("D-FINDING-FATE", q.stdout)

    def test_out_must_be_new_or_empty(self):
        out = os.path.join(self.tmp, "full")
        os.makedirs(out)
        open(os.path.join(out, "keep.txt"), "w", encoding="utf-8").close()
        q = run([ENGINE, "draft", GOOD, "--out", out, "--no-counters"], self.env)
        self.assertEqual(q.returncode, 1)
        self.assertIn("D-OUT-EXISTS", q.stdout)


class TestGoodFamily(Base):
    def draft(self):
        out = os.path.join(self.tmp, "fam")
        counters = os.path.join(self.tmp, "counters.jsonl")
        q = run([ENGINE, "draft", GOOD, "--out", out, "--counters-out", counters], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        return out, counters, json.loads(q.stdout)

    def test_good_family_drafts_folders_that_pass_conform(self):
        out, counters, rep = self.draft()
        q = run([ENGINE, "check", out], self.env)
        self.assertEqual(q.returncode, 0, q.stdout)
        res = json.loads(q.stdout)
        self.assertTrue(res["pass"])
        self.assertEqual(sorted(res["parts"]), ["plants-add", "plants-weekly"])
        for n in res["parts"]:
            q = run([os.path.join(PLUGIN, "system", "tools", "conform.py"), "--json", os.path.join(out, n)], self.env)
            self.assertEqual(q.returncode, 0, q.stdout)

    def test_each_part_is_stamped_drafted_and_points_up(self):
        out, _, _ = self.draft()
        for n in ("plants-weekly", "plants-add"):
            st = json.loads(read(os.path.join(out, n, ".stamp.json")))
            self.assertEqual(st["status"], "drafted")
            self.assertIsNone(st["review_hash"])
            self.assertIn("Parent frame: ../frame.md", read(os.path.join(out, n, "frame.md")))
        self.assertTrue(os.path.isfile(os.path.join(out, "plants-weekly", "card.json")))
        self.assertFalse(os.path.exists(os.path.join(out, "plants-add", "card.json")), "a command has no card")
        with open(os.path.join(self.tmp, "stamped.txt"), encoding="utf-8") as fh:
            self.assertEqual(len([l for l in fh if l.strip()]), 2)

    def test_one_counter_line_per_part(self):
        _, counters, _ = self.draft()
        rows = [json.loads(l) for l in read(counters).splitlines()]
        self.assertEqual([r["skill"] for r in rows], ["plants-weekly", "plants-add"])
        self.assertEqual([r["steps_drafted"] for r in rows], [2, 1])
        self.assertTrue(all(r["event"] == "draft" and r["decisions_asked"] == 4 for r in rows))

    def test_never_a_spec_document(self):
        out, _, _ = self.draft()
        names = {f for _, _, fs in os.walk(out) for f in fs}
        self.assertFalse({n for n in names if "spec" in n.lower()}, names)

    def test_every_finding_lands_with_its_fate(self):
        out, _, _ = self.draft()
        self.assertIn("- T-2 (", read(os.path.join(out, "frame.md")))
        self.assertIn("- T-1 (", read(os.path.join(out, "plants-weekly", "frame.md")))

    def test_check_catches_a_finding_removed_after_drafting(self):
        out, _, _ = self.draft()
        fp = os.path.join(out, "frame.md")
        text = read(fp)
        with open(fp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(l for l in text.splitlines() if not l.startswith("- T-2 (")))
        q = run([ENGINE, "check", out], self.env)
        self.assertEqual(q.returncode, 1)
        self.assertIn("finding T-2 (toy review of the old plant note) has no fate line", q.stdout)

    def test_bundle_lists_every_part_with_its_hash(self):
        out, _, _ = self.draft()
        to = os.path.join(self.tmp, "bundle.json")
        q = run([ENGINE, "bundle", out, "--to", to], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        b = json.loads(read(to))
        self.assertEqual(len(b["parts"]), 2)
        self.assertTrue(all(len(r["review_hash"]) == 64 and r["status"] == "drafted" for r in b["parts"]))
        self.assertEqual(len(b["findings"]), 2)


def migration_set():
    """The good toy set, made a desk migration: two reports share an id, the desk shape, one job."""
    ds = load_good()
    ds["findings"] = [
        {"id": "K1", "source": "2027-01-01-toy-weekly-r1", "fate": "fixed", "reason": "the due list counts days in code.", "part": "plants-weekly"},
        {"id": "K1", "source": "2027-01-02-toy-weekly-r2", "fate": "carried", "reason": "rain is not counted yet.", "part": "family"},
    ]
    ds["desk"] = {"name": "toy", "source": "out/listen.md, ## Played back, settled 2027-01-02 [stand-in]",
                  "purpose": ["Every plant in the house gets water on time.", "Once a week the person sees what is due."],
                  "card": {"name": "toy", "canon": "canon/canon.md", "diary": "diary/"},
                  "open_loops": ["Rain days are not counted yet (held for the person)."]}
    ds["jobs"] = [{"name": "toy-weekly-nudge", "row": "toy-weekly-nudge | no | 604800 | a weekly nudge ran | ~/x ~ ok | none | 60 | desk | run.sh",
                   "answer": "on-demand", "said": "2027-01-02 [stand-in]: only when I ask, no schedule.",
                   "routine_part": "plants-weekly", "state": "enabled column no, as the row stands", "tile": "none"}]
    return ds


class TestRound2Migration(Base):
    """Round 2 B1b: findings keyed by (review, id) through the engine (K2), the desk shape (K8), the jobs (K9), and
    each finding's text carried into the review bundle (K5). Each was seen failing on the B1 engine first."""

    def draft(self, ds):
        out = os.path.join(self.tmp, "fam")
        q = run([ENGINE, "draft", self.write_set(ds), "--out", out, "--no-counters", "--no-birth"], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        return out

    def test_k2_same_id_in_two_reviews_keeps_both_fate_lines(self):
        out = self.draft(migration_set())
        fam = read(os.path.join(out, "frame.md"))
        part = read(os.path.join(out, "plants-weekly", "frame.md"))
        self.assertIn("- K1 (2027-01-02-toy-weekly-r2):", fam)
        self.assertIn("- K1 (2027-01-01-toy-weekly-r1):", part)
        # remove ONE of the two K1 fate lines: the check must name that one, by its review
        with open(os.path.join(out, "frame.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(l for l in fam.splitlines() if not l.startswith("- K1 (2027-01-02")))
        q = run([ENGINE, "check", out], self.env)
        self.assertIn("finding K1 (2027-01-02-toy-weekly-r2) has no fate line", q.stdout)

    def test_k2_the_same_review_and_id_twice_is_refused(self):
        ds = migration_set()
        ds["findings"].append(dict(ds["findings"][0]))
        q = run([ENGINE, "validate", self.write_set(ds)], self.env)
        self.assertEqual(q.returncode, 1)
        self.assertIn("D-FINDING-DUP", q.stdout)

    def test_k8_the_desk_shape_is_drafted(self):
        out = self.draft(migration_set())
        card = read(os.path.join(out, "desk", "desk.yaml"))
        self.assertEqual(sorted(l.split(":")[0] for l in card.splitlines() if l and not l.startswith("#")), ["canon", "diary", "name"])
        self.assertIn("Every plant in the house gets water on time.", read(os.path.join(out, "desk", "canon", "purpose.md")))
        self.assertIn("Rain days are not counted yet", read(os.path.join(out, "desk", "open-loops.md")))
        q = run([ENGINE, "check", out], self.env)
        os.remove(os.path.join(out, "desk", "open-loops.md"))
        q = run([ENGINE, "check", out], self.env)
        self.assertIn("desk/open-loops.md", q.stdout)

    def test_k8_a_bad_desk_card_is_refused_by_name(self):
        for breaker in (lambda d: d["desk"]["card"].__setitem__("jobs", "x"),
                        lambda d: d["desk"].__setitem__("purpose", []),
                        lambda d: d["desk"]["purpose"].append("a third purpose line")):
            ds = migration_set()
            breaker(ds)
            q = run([ENGINE, "validate", self.write_set(ds)], self.env)
            self.assertEqual(q.returncode, 1, q.stdout)
            self.assertIn("D-DESK", q.stdout)

    def test_k9_each_job_is_drafted_with_its_answer(self):
        out = self.draft(migration_set())
        fam = read(os.path.join(out, "frame.md"))
        self.assertIn("## Jobs", fam)
        self.assertIn("- job toy-weekly-nudge: ON-DEMAND", fam)
        self.assertIn("only when I ask, no schedule.", fam)
        self.assertIn("Routine drafted as `plants-weekly/`", fam)
        # B1d: no job list holds this row, so its state is NOT READ; the row copied at intake is never taken as the state
        self.assertIn("STATE NOT READ", fam)
        self.assertNotIn("OFF now", fam)
        self.assertNotIn("already off", fam)

    def test_k9_a_job_with_no_answer_or_no_routine_is_refused(self):
        for breaker in (lambda d: d["jobs"][0].__setitem__("answer", "maybe"),
                        lambda d: d["jobs"][0].__setitem__("said", ""),
                        lambda d: d["jobs"][0].__setitem__("routine_part", "plants-monthly")):
            ds = migration_set()
            breaker(ds)
            q = run([ENGINE, "validate", self.write_set(ds)], self.env)
            self.assertEqual(q.returncode, 1, q.stdout)
            self.assertIn("D-JOB", q.stdout)

    def test_k5_the_bundle_carries_each_findings_text(self):
        out = self.draft(migration_set())
        seen = os.path.join(self.tmp, "findings-seen.json")
        with open(seen, "w", encoding="utf-8") as fh:
            json.dump({"findings": [
                {"review_id": "2027-01-01-toy-weekly-r1", "id": "K1", "grade": "MEDIUM", "text": "- K1 · MEDIUM · first text", "report": "/r1.md", "line": 3},
                {"review_id": "2027-01-02-toy-weekly-r2", "id": "K1", "grade": "LOW", "text": "- K1 · LOW · second text", "report": "/r2.md", "line": 9}]}, fh)
        to = os.path.join(self.tmp, "bundle.json")
        q = run([ENGINE, "bundle", out, "--to", to, "--findings-seen", seen], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        b = json.loads(read(to))
        texts = {(f["source"], f["id"]): f.get("text") for f in b["findings"]}
        self.assertEqual(texts[("2027-01-01-toy-weekly-r1", "K1")], "- K1 · MEDIUM · first text")
        self.assertEqual(texts[("2027-01-02-toy-weekly-r2", "K1")], "- K1 · LOW · second text")
        self.assertEqual(b["desk"]["name"], "toy")
        self.assertEqual(b["jobs"][0]["answer"], "on-demand")


def sha_file(p):
    import hashlib
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


class TestB1cJobState(Base):
    """Round 2 B1c (review 2027-01-02-component-builder-r2 K1): a job's on/off state is read from the job list at run
    time, never a fixed sentence; an on-demand answer on a running job is a PROPOSED switch-off pending his yes, and
    nothing here writes the job list."""

    def plant(self, enabled, answer="keep"):
        self.jobs = os.path.join(self.tmp, "personal-jobs.md")
        row = "toy-weekly-nudge | %s | 604800 | a weekly nudge ran | ~/x ~ ok | none | 60 | desk | run.sh" % enabled
        with open(self.jobs, "w", encoding="utf-8") as fh:
            fh.write("# Personal jobs\n\n```jobs\n# toy-weekly-nudge: the weekly nudge, row OFF (old note)\n%s\n```\n" % row)
        shared = os.path.join(self.tmp, "shared-jobs.md")
        with open(shared, "w", encoding="utf-8") as fh:
            fh.write("```jobs\n```\n")
        self.env.update(LIFEHACK_PERSONAL_JOBS_FILE=self.jobs, LIFEHACK_JOBS_FILE=shared)
        ds = migration_set()
        ds["jobs"][0].update(row=row, answer=answer, state="comment above the row says row OFF (history)")
        return ds

    def draft(self, ds):
        out = os.path.join(self.tmp, "fam")
        q = run([ENGINE, "draft", self.write_set(ds), "--out", out, "--no-counters", "--no-birth"], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        return out

    def test_a_yes_row_is_reported_on(self):
        out = self.draft(self.plant("yes"))
        fam = read(os.path.join(out, "frame.md"))
        self.assertIn("ON now: running on its schedule", fam)
        self.assertNotIn("stays off until", fam)
        q = run([ENGINE, "job-state", "toy-weekly-nudge"], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        self.assertTrue(json.loads(q.stdout)["jobs"][0]["on"])

    def test_a_no_row_is_reported_off(self):
        out = self.draft(self.plant("no"))
        fam = read(os.path.join(out, "frame.md"))
        self.assertIn("OFF now: not running", fam)
        self.assertNotIn("ON now", fam)
        q = run([ENGINE, "job-state", "toy-weekly-nudge"], self.env)
        self.assertFalse(json.loads(q.stdout)["jobs"][0]["on"])

    def test_on_demand_on_a_running_job_is_a_pending_proposal_and_the_list_is_untouched(self):
        ds = self.plant("yes", answer="on-demand")
        before = sha_file(self.jobs)
        out = self.draft(ds)
        run([ENGINE, "check", out], self.env)
        to = os.path.join(self.tmp, "bundle.json")
        q = run([ENGINE, "bundle", out, "--to", to], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        self.assertEqual(sha_file(self.jobs), before, "the job list changed")
        fam = read(os.path.join(out, "frame.md"))
        routine = read(os.path.join(out, "plants-weekly", "frame.md"))
        for text in (fam, routine):
            self.assertIn("PROPOSED, pending his yes: switch toy-weekly-nudge off", text)
        j = json.loads(read(to))["jobs"][0]
        self.assertTrue(j["live_state"]["on"])
        self.assertEqual(j["switch_off"]["status"], "pending his yes")

    def test_on_demand_on_a_job_already_off_proposes_nothing(self):
        out = self.draft(self.plant("no", answer="on-demand"))
        self.assertNotIn("PROPOSED", read(os.path.join(out, "frame.md")))



class TestB1dFailClosed(Base):
    """Round 2 B1d (the failed re-read of B1c): a state that cannot be read is "state not read", never a guess from the
    row copied at intake; nothing is proposed from it; job-state honours --personal-code like intake does. Each was
    seen failing on the B1c engine first."""

    ROW = "toy-weekly-nudge | %s | 604800 | a weekly nudge ran | ~/x ~ ok | none | 60 | desk | run.sh"

    def personal(self, enabled):
        pc = os.path.join(self.tmp, "personal-code")
        os.makedirs(pc, exist_ok=True)
        with open(os.path.join(pc, "jobs.md"), "w", encoding="utf-8") as fh:
            fh.write("```jobs\n%s\n```\n" % (self.ROW % enabled))
        return pc

    def draft(self, ds, extra=()):
        out = os.path.join(self.tmp, "fam")
        q = run([ENGINE, "draft", self.write_set(ds), "--out", out, "--no-counters", "--no-birth"] + list(extra), self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        return out

    def assert_not_read(self, out, to=None):
        for f in (os.path.join(out, "frame.md"), os.path.join(out, "plants-weekly", "frame.md")):
            text = read(f)
            self.assertIn("STATE NOT READ", text, f)
            for bad in ("PROPOSED", "OFF now", "ON now", "already off"):
                self.assertNotIn(bad, text, f)
        if to:
            j = json.loads(read(to))["jobs"][0]
            self.assertIsNone(j["live_state"]["on"])
            self.assertIsNone(j["switch_off"])

    def test_an_unreadable_list_is_state_not_read_and_nothing_is_proposed(self):
        pc = self.personal("yes")
        lst = os.path.join(pc, "jobs.md")
        os.chmod(lst, 0)
        try:
            q = run([ENGINE, "job-state", "toy-weekly-nudge", "--personal-code", pc], self.env)
            self.assertEqual(q.returncode, 1, q.stdout + q.stderr)
            st = json.loads(q.stdout)["jobs"][0]
            self.assertIsNone(st["on"])
            self.assertIn("state not read", st["source"])
            self.assertIn("STATE NOT READ", st["line"])
            ds = migration_set()
            ds["jobs"][0].update(row=self.ROW % "yes", answer="on-demand")
            out = self.draft(ds, ["--personal-code", pc])
            to = os.path.join(self.tmp, "bundle.json")
            run([ENGINE, "bundle", out, "--to", to, "--personal-code", pc], self.env)
            self.assert_not_read(out, to)
        finally:
            os.chmod(lst, 0o600)

    def test_a_row_no_list_holds_is_not_read_never_the_copied_row(self):
        ds = migration_set()   # the copied row says `no`; no list holds it
        out = self.draft(ds)
        to = os.path.join(self.tmp, "bundle.json")
        run([ENGINE, "bundle", out, "--to", to], self.env)
        self.assert_not_read(out, to)
        q = run([ENGINE, "job-state", "toy-weekly-nudge"], self.env)
        self.assertEqual(q.returncode, 1)
        self.assertFalse(json.loads(q.stdout)["ok"])

    def test_a_pointer_to_a_missing_personal_folder_is_not_read(self):
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, ".config", "lifehack"))
        with open(os.path.join(home, ".config", "lifehack", "personal-code"), "w", encoding="utf-8") as fh:
            fh.write(os.path.join(self.tmp, "gone") + "\n")
        env = {k: v for k, v in os.environ.items() if k not in ("LIFEHACK_JOBS_FILE", "LIFEHACK_PERSONAL_JOBS_FILE", "PULSE_CONFIG")}
        env["HOME"] = home
        q = subprocess.run([sys.executable, ENGINE, "job-state", "toy-weekly-nudge"], capture_output=True, text=True, env=env)
        self.assertEqual(q.returncode, 1, q.stdout + q.stderr)
        self.assertIn("pointer names a folder that is not there", json.loads(q.stdout)["jobs"][0]["source"])

    def test_job_state_honours_personal_code_on(self):
        pc = self.personal("yes")
        q = run([ENGINE, "job-state", "toy-weekly-nudge", "--personal-code", pc], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        st = json.loads(q.stdout)["jobs"][0]
        self.assertIs(st["on"], True)
        self.assertIn(os.path.join(pc, "jobs.md"), st["where"])

    def test_job_state_honours_personal_code_off(self):
        pc = self.personal("off")
        q = run([ENGINE, "job-state", "toy-weekly-nudge", "--personal-code", pc], self.env)
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        self.assertIs(json.loads(q.stdout)["jobs"][0]["on"], False)
        self.assertIn("OFF now", json.loads(q.stdout)["jobs"][0]["line"])

    def test_personal_code_naming_a_missing_folder_is_not_read(self):
        q = run([ENGINE, "job-state", "toy-weekly-nudge", "--personal-code", os.path.join(self.tmp, "gone")], self.env)
        self.assertEqual(q.returncode, 1, q.stdout + q.stderr)
        self.assertIn("is not there", json.loads(q.stdout)["jobs"][0]["source"])


if __name__ == "__main__":
    unittest.main()
