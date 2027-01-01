#!/usr/bin/env python3
"""Antigravity wiring: payload tests for the adapters, plus install and health check in a throwaway HOME.

Commands in payloads are only handed to guards, never executed.
Run: python3 system/antigravity/tests/test_antigravity.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AG)
import extra_guards  # noqa: E402


class Sandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = os.path.realpath(tempfile.mkdtemp())
        cls.home = os.path.join(cls.tmp, "home")
        cls.notes = os.path.join(cls.tmp, "notes")
        os.makedirs(os.path.join(cls.notes, "desks", "sample"))
        os.makedirs(cls.home)
        with open(os.path.join(cls.notes, "desks", "sample", "persona.md"), "w", encoding="utf-8") as f:
            f.write("SAMPLE-PERSONA-LINE\n")
        bin_dir = os.path.join(cls.tmp, "bin")
        os.makedirs(bin_dir)
        with open(os.path.join(bin_dir, "agy"), "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\necho 0.0-test\n")
        os.chmod(os.path.join(bin_dir, "agy"), 0o755)
        cls.env = {"HOME": cls.home, "LIFEHACK_ROOT": cls.notes, "TMPDIR": tempfile.gettempdir(),
                   "PATH": bin_dir + os.pathsep + os.environ["PATH"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_py(self, script, args=(), stdin="", env=None):
        return subprocess.run([sys.executable, os.path.join(AG, script), *args], input=stdin, text=True,
                              capture_output=True, env=dict(self.env, **(env or {})), cwd=self.notes, timeout=90)

    def decide(self, tool, args):
        p = self.run_py("pre_tool_use_adapter.py",
                        stdin=json.dumps({"conversationId": "t", "cwd": self.notes,
                                          "toolCall": {"name": tool, "args": args}}))
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)


class Guards(Sandbox):
    def test_ordinary_commands_and_writes_are_allowed(self):
        for cmd in ("ls", "git status"):
            self.assertEqual(self.decide("run_command", {"CommandLine": cmd})["decision"], "allow", cmd)
        target = os.path.join(self.notes, "a.txt")
        self.assertEqual(self.decide("write_file", {"Path": target, "Content": "x"})["decision"], "allow")
        self.assertEqual(self.decide("view_file", {"AbsolutePath": target})["decision"], "allow")

    def test_dangerous_commands_are_refused(self):
        for cmd in ("git push --dry-run", "rm notes.txt", "git add -A", "gws auth logout",
                    "curl https://example.com"):
            self.assertEqual(self.decide("run_command", {"CommandLine": cmd})["decision"], "deny", cmd)

    def test_bad_payloads_fail_closed(self):
        for stdin in ("", "not json", "[]", '{"toolCall": {}}'):
            p = self.run_py("pre_tool_use_adapter.py", stdin=stdin)
            self.assertEqual((p.returncode, json.loads(p.stdout)["decision"]), (0, "deny"), stdin)

    def test_extra_guard_spellings(self):
        for cmd in ("rm -rf x", "cd a && rm f", "for f in *; do rm $f; done", "echo $(rm x)", 'bash -c "rm x"',
                    "find . -delete", "ls | xargs rm", "python3 -c 'import os; os.remove(1)'",
                    "bash <<'E'\nrm x\nE", "git -C r push", "env A=1 git push", "timeout 5 rm x"):
            self.assertIsNotNone(extra_guards.refusal(cmd), cmd)
        for cmd in ("ls", "grep -r 'rm -rf' .", "git log --oneline", "git stash push", "echo git push",
                    "cat > f <<'E'\nrm x\nE", "mv a _archive/"):
            self.assertIsNone(extra_guards.refusal(cmd), cmd)


class Injectors(Sandbox):
    def test_session_start_injects_brief_own_layer_and_desk(self):
        os.makedirs(os.path.join(self.home, ".claude"), exist_ok=True)
        with open(os.path.join(self.home, ".claude", "CLAUDE.md"), "w", encoding="utf-8") as f:
            f.write("@~/.claude/lifehack/CLAUDE.md\nMY-OWN-LINE\n")
        p = self.run_py("session_start_adapter.py", stdin=json.dumps({"cwd": self.notes}),
                        env={"LIFEHACK_DESK": "sample"})
        text = "\n".join(s["systemMessage"]["systemMessage"] for s in json.loads(p.stdout)["injectSteps"])
        for want in ("[Lifehack Harness brief]", "MY-OWN-LINE", "SAMPLE-PERSONA-LINE"):
            self.assertIn(want, text)
        self.assertNotIn("@~/.claude/lifehack", text.split("[Your own instructions]")[1][:80])

    def test_reminders_fire_only_at_turn_start(self):
        def steps(n):
            p = self.run_py("pre_invocation_adapter.py", stdin=json.dumps(
                {"cwd": self.notes, "invocationNum": n, "lastUserInput": "What is $450 * 12?"}))
            return json.loads(p.stdout)["injectSteps"]
        self.assertIn("NUMBERS CHECK", steps(0)[0]["systemMessage"]["systemMessage"])
        self.assertEqual(steps(1), [])


class InstallAndHealth(Sandbox):
    def test_install_keeps_other_hooks_and_health_passes(self):
        cfg = os.path.join(self.home, ".gemini", "config")
        os.makedirs(cfg)
        with open(os.path.join(cfg, "hooks.json"), "w", encoding="utf-8") as f:
            json.dump({"mine": {}}, f)
        self.assertEqual(self.run_py("install.py").returncode, 0)
        self.assertEqual(self.run_py("install.py").stdout, "")  # second run changes nothing
        out = self.run_py("healthcheck.py", ["--write-status"]).stdout
        self.assertIn("HEALTH fail=0", out, out)
        self.run_py("install.py", ["--uninstall"])
        with open(os.path.join(cfg, "hooks.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"mine": {}})
        self.assertIn("[FAIL] hooks", self.run_py("healthcheck.py").stdout)

    def test_unreadable_hooks_file_is_not_overwritten(self):
        home = os.path.join(self.tmp, "home2")
        path = os.path.join(home, ".gemini", "config", "hooks.json")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as f:
            f.write("{broken")
        self.assertEqual(self.run_py("install.py", env={"HOME": home}).returncode, 1)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{broken")

    def test_make_launchers(self):
        out = os.path.join(self.tmp, "out")
        self.assertEqual(self.run_py("make_launcher.py", ["--all-desks", "--out", out]).returncode, 0)
        with open(os.path.join(out, "Antigravity-sample.command"), encoding="utf-8") as f:
            self.assertIn('DESK="sample"', f.read())
        self.assertEqual(self.run_py("make_launcher.py", ["--desk", "nope", "--out", out]).returncode, 1)


if __name__ == "__main__":
    unittest.main()
