"""Each kind of design run (bite, meal, redraft) records the recipe's role tiers, and a swapped
recipe changes them for all three. The design run here is the stub; the recipe loader is real.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "stub_run.py")
SHIPPED = os.path.join(HERE, os.pardir, os.pardir, "recipe")
SECOND = os.path.join(HERE, "fixtures", "recipe")
RUNS = (("bite", "page-ready"), ("meal", "page-ready"), ("redraft", "redrafted"))


def tiers_in(recipe_dir):
    """The tiers as the version CURRENT names writes them, read straight from the files."""
    with open(os.path.join(recipe_dir, "CURRENT"), encoding="utf-8") as fh:
        version = fh.read().strip()
    with open(os.path.join(recipe_dir, version, "recipe.json"), encoding="utf-8") as fh:
        return {role: entry["tier"] for role, entry in json.load(fh)["roles"].items()}


class RunTiers(unittest.TestCase):
    def recorded(self, run, outcome, *extra):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("COMPONENT_BUILDER_RECIPE", None)
        done = subprocess.run([sys.executable, SCRIPT, "--design", folder.name, "--run", run,
                               "--outcome", outcome, *extra], capture_output=True, text=True,
                              timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        path = os.path.join(folder.name, "runs", f"{run}-1", "run-roles.json")
        with open(path, encoding="utf-8") as fh:
            return {role: entry["tier"] for role, entry in json.load(fh)["roles"].items()}

    def test_every_run_kind_records_the_recipe_tiers(self):
        for run, outcome in RUNS:
            with self.subTest(run=run):
                self.assertEqual(self.recorded(run, outcome), tiers_in(SHIPPED))

    def test_a_swapped_recipe_changes_the_tiers_of_every_run_kind(self):
        self.assertNotEqual(tiers_in(SECOND), tiers_in(SHIPPED))
        for run, outcome in RUNS:
            with self.subTest(run=run):
                self.assertEqual(self.recorded(run, outcome, "--recipe", SECOND), tiers_in(SECOND))


if __name__ == "__main__":
    unittest.main()
