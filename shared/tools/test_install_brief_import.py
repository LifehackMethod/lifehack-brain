#!/usr/bin/env python3
"""test_install_brief_import.py -- Run: python3 shared/tools/test_install_brief_import.py (stdlib only; temp HOME and a
temp fake plugin, never the real ~/.claude). ALLOW cases first: a new user, then an existing user, then the repeat."""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "install_brief_import.py")
REAL_ROOT = os.path.realpath(os.path.join(HERE, "..", ".."))
LINE = "@~/.claude/lifehack/CLAUDE.md"


class Setup(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.plugin = os.path.join(self.tmp, "plugin")
        os.makedirs(os.path.join(self.plugin, "system", "templates"))
        open(os.path.join(self.plugin, "CLAUDE.md"), "w", encoding="utf-8").write("# brief\n")
        shutil.copy(os.path.join(REAL_ROOT, "system", "templates", "personal-claude-starter.md"),
                    os.path.join(self.plugin, "system", "templates"))
        self.personal = os.path.join(self.home, ".claude", "CLAUDE.md")
        self.link = os.path.join(self.home, ".claude", "lifehack", "CLAUDE.md")

    def run_t(self, *args, stdin=""):
        env = dict(os.environ, HOME=self.home, CLAUDE_PLUGIN_ROOT=self.plugin)
        return subprocess.run([sys.executable, TOOL, *args], input=stdin, capture_output=True, text=True, env=env)

    def backups(self):
        return glob.glob(self.personal + ".bak-*")

    def test_new_user_gets_template_and_link(self):
        r = self.run_t("--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(open(self.personal, encoding="utf-8").read(),
                         open(os.path.join(self.plugin, "system", "templates", "personal-claude-starter.md"), encoding="utf-8").read())
        self.assertEqual(open(self.personal, encoding="utf-8").readline().strip(), LINE)
        self.assertTrue(os.path.islink(self.link))
        self.assertEqual(os.path.realpath(self.link), os.path.join(self.plugin, "CLAUDE.md"))
        self.assertEqual(self.backups(), [])

    def test_existing_user_gets_only_the_import_line(self):
        os.makedirs(os.path.dirname(self.personal))
        mine = "# My notes\r\nline two  \n\n\ttabbed\n"
        open(self.personal, "wb").write(mine.encode())
        r = self.run_t("--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(LINE, r.stdout)  # the change was shown
        self.assertEqual(open(self.personal, "rb").read(), (LINE + "\n\n" + mine).encode())
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(open(self.backups()[0], "rb").read(), mine.encode())

    def test_second_run_changes_nothing(self):
        os.makedirs(os.path.dirname(self.personal))
        open(self.personal, "w", encoding="utf-8").write("# mine\n")
        self.run_t("--yes")
        after = open(self.personal, "rb").read()
        r = self.run_t("--yes")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(open(self.personal, "rb").read(), after)
        self.assertEqual(len(self.backups()), 1)  # no second backup, no second line
        self.assertEqual(after.count(LINE.encode()), 1)

    def test_no_consent_no_change(self):
        os.makedirs(os.path.dirname(self.personal))
        open(self.personal, "w", encoding="utf-8").write("# mine\n")
        r = self.run_t(stdin="")  # not a terminal, no --yes
        self.assertEqual(r.returncode, 2)
        self.assertEqual(open(self.personal, encoding="utf-8").read(), "# mine\n")
        self.assertEqual(self.backups(), [])

    def test_stale_link_is_repointed_by_setup(self):
        os.makedirs(os.path.dirname(self.link))
        os.symlink(os.path.join(self.tmp, "gone", "CLAUDE.md"), self.link)
        self.assertEqual(self.run_t("--yes").returncode, 0)
        self.assertEqual(os.path.realpath(self.link), os.path.join(self.plugin, "CLAUDE.md"))

    def test_plugin_root_found_from_script_location(self):
        # No CLAUDE_PLUGIN_ROOT: the tool falls back to its own location (this repo), never a written path.
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
        env["HOME"] = self.home
        r = subprocess.run([sys.executable, TOOL, "--yes"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(os.path.realpath(self.link), os.path.join(REAL_ROOT, "CLAUDE.md"))


if __name__ == "__main__":
    unittest.main()
