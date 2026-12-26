"""Tests for recipe.py: the shipped recipe, an honest edge, planted broken copies and the swap.

Each run of this module appends one receipt line to receipts/recipe.txt.
"""
import datetime
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
SHIPPED = os.path.join(SCRIPTS, os.pardir, "recipe")
SECOND = os.path.join(HERE, "fixtures", "recipe")
SCRIPT = os.path.join(SCRIPTS, "recipe.py")
RECEIPT = os.path.join(HERE, "receipts", "recipe.txt")
sys.path.insert(0, SCRIPTS)
recipe = importlib.import_module("recipe")

TALLY = {"run": 0, "bad": 0}


def tearDownModule():
    head = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"],
                          capture_output=True, text=True, timeout=30).stdout.strip() or "unknown"
    os.makedirs(os.path.dirname(RECEIPT), exist_ok=True)
    result = "PASS" if TALLY["run"] and not TALLY["bad"] else "FAIL"
    with open(RECEIPT, "a", encoding="utf-8") as fh:
        fh.write(f"test_recipe.py | {datetime.datetime.now().isoformat(timespec='seconds')} | {result} "
                 f"({TALLY['run']} tests, {TALLY['bad']} failed) | V2 commit {head} | real loader and real "
                 f"recipe; swap uses a fixture recipe; the stub run is not exercised here\n")


class Recipe(unittest.TestCase):
    def run(self, result=None):
        result = result if result is not None else self.defaultTestResult()
        before = len(result.failures) + len(result.errors)
        super().run(result)
        TALLY["run"] += 1
        TALLY["bad"] += len(result.failures) + len(result.errors) > before
        return result

    def setUp(self):
        saved = os.environ.pop(recipe.ENV, None)
        if saved is not None:
            self.addCleanup(os.environ.__setitem__, recipe.ENV, saved)

    def copy(self, source=SHIPPED):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        target = os.path.join(folder.name, "recipe")
        shutil.copytree(source, target)
        return target

    def edited(self, change):
        root = self.copy()
        path = os.path.join(root, "v0", "recipe.json")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        change(data)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return root

    def cli(self, *args, env=None):
        return subprocess.run([sys.executable, "-B", SCRIPT, *args], capture_output=True, text=True,
                              timeout=60, env={**os.environ, **(env or {})})

    def assert_refused(self, root, *words, role="claims-reader"):
        done = self.cli("get", role, "--recipe-dir", root)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertEqual(done.stdout, "")
        for word in (*words, "REFUSED", "What to do instead", "Spec line: "):
            self.assertIn(word, done.stderr)
        return done.stderr

    def test_known_good(self):
        data = recipe.load()
        self.assertEqual(data["version"], "v0")
        self.assertEqual(set(data["roles"]), set(recipe.ROLES))
        self.assertEqual(data["retry_count"], 1)
        self.assertEqual(data["slice_rereview"], "none")
        self.assertNotIn("large", [r["tier"] for r in data["roles"].values()])
        done = self.cli("get", "claims-reader")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), {"tier": "medium", "agent_type": "Explore"})
        self.assertEqual(recipe.get("reuse-searcher")["agent_type"], "lifehack-brain:worker")

    def test_edge_large_tier_and_zero_retries_are_legal(self):
        def change(data):
            data["roles"]["recheck"]["tier"] = "large"
            data["retry_count"] = 0
        root = self.edited(change)
        self.assertEqual(recipe.get("recheck", root)["tier"], "large")
        self.assertEqual(recipe.load(root)["retry_count"], 0)

    def test_planted_missing_value_refused(self):
        root = self.edited(lambda d: d["roles"]["cold-reader"].pop("tier"))
        message = self.assert_refused(root, "missing value", "'tier'", "cold-reader")
        sys.stderr.write("\n  planted break refused: " + message)
        self.assert_refused(self.edited(lambda d: d.pop("retry_count")), "missing value", "retry_count")
        self.assert_refused(self.edited(lambda d: d["roles"].pop("recheck")), "missing value", "recheck")

    def test_planted_bad_or_missing_slice_rereview_refused(self):
        self.assert_refused(self.edited(lambda d: d.pop("slice_rereview")),
                            "missing value", "'slice_rereview'", "give 'slice_rereview' a value")
        for value in ("sometimes", "None", False):
            root = self.edited(lambda d: d.update(slice_rereview=value))
            self.assert_refused(root, "slice_rereview", f"'{value}' is not a known choice",
                                "write one of none, full")

    def test_planted_bad_or_missing_retry_count_refused(self):
        self.assert_refused(self.edited(lambda d: d.pop("retry_count")),
                            "missing value", "'retry_count'", "give 'retry_count' a value")
        for value in (-1, 1.5, "1", True):
            root = self.edited(lambda d: d.update(retry_count=value))
            self.assert_refused(root, f"retry_count '{value}' is not a whole number",
                                "write a count such as 1")

    def test_planted_model_id_as_tier_refused(self):
        for word in ("opus", "claude-sonnet-x", "Medium"):
            root = self.edited(lambda d: d["roles"]["claims-reader"].update(tier=word))
            message = self.assert_refused(root, word, "not a tier", "never a model id")
            sys.stderr.write("\n  planted break refused: " + message)

    def test_planted_haiku_pinned_judge_refused(self):
        for name in recipe.ROLES:
            if name in recipe.RETRIEVAL_ROLES:
                continue
            root = self.edited(lambda d: d["roles"][name].update(agent_type="lifehack-brain:worker"))
            message = self.assert_refused(root, name, "Haiku-pinned")
        sys.stderr.write("\n  planted break refused: " + message)

    def test_haiku_list_is_read_from_the_recipe(self):
        root = self.edited(lambda d: d["haiku_pinned_types"].append("Explore"))
        self.assert_refused(root, "Explore", "Haiku-pinned")
        self.assert_refused(self.edited(lambda d: d.update(haiku_pinned_types=[])),
                            "missing value", "haiku_pinned_types")

    def test_planted_unknown_role_refused(self):
        message = self.assert_refused(SHIPPED, "unknown role 'poet'", role="poet")
        sys.stderr.write("\n  planted break refused: " + message)
        root = self.edited(lambda d: d["roles"].update(poet={"tier": "small", "agent_type": "x"}))
        self.assert_refused(root, "unknown role 'poet'")

    def test_planted_unknown_key_refused(self):
        self.assert_refused(self.edited(lambda d: d.update(rounds=3)), "unknown key 'rounds'")
        root = self.edited(lambda d: d["roles"]["recheck"].update(model="x"))
        self.assert_refused(root, "unknown key 'model'")

    def test_planted_writing_agent_type_refused(self):
        root = self.edited(lambda d: d["roles"]["side-by-side"].update(agent_type="general-purpose"))
        self.assert_refused(root, "general-purpose", "not a read-only type")

    def test_planted_wrong_manifest_tag_refused(self):
        root = self.copy()
        with open(os.path.join(root, "v0", "MANIFEST"), "w", encoding="utf-8") as fh:
            fh.write("version: v9\nmust-run: SK1 3.1 | x\n")
        self.assert_refused(root, "version: v0")

    def test_swap_by_argument_and_environment(self):
        expected = {"tier": "small", "agent_type": "lifehack-brain:worker"}
        self.assertEqual(recipe.get("reuse-searcher", SECOND), expected)
        for done in (self.cli("get", "reuse-searcher", "--recipe-dir", SECOND),
                     self.cli("get", "reuse-searcher", env={recipe.ENV: SECOND})):
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout), expected)
        self.assertEqual(recipe.load(SECOND)["retry_count"], 2)

    def test_swap_by_current_file_alone(self):
        root = self.copy()
        shutil.copytree(os.path.join(SECOND, "v1"), os.path.join(root, "v1"))
        self.assertEqual(recipe.get("reuse-searcher", root)["tier"], "medium")
        with open(os.path.join(root, "CURRENT"), "w", encoding="utf-8") as fh:
            fh.write("v1\n")
        self.assertEqual(recipe.get("reuse-searcher", root)["tier"], "small")


if __name__ == "__main__":
    unittest.main()
