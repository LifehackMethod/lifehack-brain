#!/usr/bin/env python3
"""test_review_mark — prove-it tests for system/parts/review_mark.py (CONTRACT.md §3-§5).

Planted bad folders must be caught first (each test builds a throwaway folder in tmp_path):
  - a prompt file edited after stamping -> hash mismatch -> gate says hash_mismatch and
    reset_if_changed writes drafted;
  - a .review.json with verdict fail, or covering another hash -> not review_ok, no promotion;
  - a hand-written `status: reviewed` with no valid .review.json -> would_refuse;
  - a missing / failing conform -> no promotion ("conform unavailable" / conform_fail).
Invariants: stamp code never edits SKILL.md; a SKILL.md carrying the retired
disable-model-invocation key is warned about; compute_hash equals the reference implementation printed in CONTRACT.md (exec'd from the file).
Then the good cases pass: drafted at birth, promote on pass + conform 0, gate opens.

REVIEW_MARK_PATH (optional) points the tests at another copy of review_mark.py, so a planted
bad implementation can be shown to FAIL this suite (the receipt's "seen failing" half).

Usage: /usr/bin/python3 -m pytest system/parts/tests/test_review_mark.py -q
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MOD_PATH = os.environ.get("REVIEW_MARK_PATH") or os.path.join(HERE, "..", "review_mark.py")
CONTRACT = os.path.join(PLUGIN, "system", "templates", "skill-template", "CONTRACT.md")

spec = importlib.util.spec_from_file_location("review_mark_under_test", MOD_PATH)
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)
# a planted copy lives outside the plugin: point it at the real schemas and conform path
rm.SCHEMA_DIR = os.path.join(PLUGIN, "system", "templates", "skill-template", "schema")

PASS_CONFORM = [sys.executable, "-c", "import sys; sys.exit(0)"]
FAIL_CONFORM = [sys.executable, "-c", "import sys; sys.exit(1)"]


@pytest.fixture(autouse=True)
def _stamp_list(tmp_path, monkeypatch):
    monkeypatch.setenv("LIFEHACK_STAMP_LIST", str(tmp_path / "stamped-folders.txt"))


def make_folder(root, name="demo-skill"):
    f = root / name
    (f / "prompts" / "subagents").mkdir(parents=True)
    (f / "scripts" / "__pycache__").mkdir(parents=True)
    (f / "references").mkdir()
    (f / "SKILL.md").write_text(
        "---\nname: %s\nskill: %s\nshape: interactive-workflow\n"
        "description: Use when testing the review mark.\n---\n# Demo\n\n## Desired outcome\nx\n\n## Map\ny\n" % (name, name))
    (f / "frame.md").write_text("## Desired outcome\nx\n")
    (f / "wiring.md").write_text("## Tools\nNone.\n")
    (f / "card.json").write_text('{"skill": "%s", "stages": []}\n' % name)
    (f / "prompts" / "step-1.md").write_text("## Read\n## Do not load\n## Do\n## Write\n## Check\n")
    (f / "prompts" / "subagents" / "helper.md").write_text("---\nmodel: haiku\ntools: Read\n---\n## Task\n")
    (f / "scripts" / "run.py").write_text("print(1)\n")
    (f / "scripts" / "__pycache__" / "run.cpython-39.pyc").write_bytes(b"\0junk")
    (f / "references" / "notes.md").write_text("ref\n")
    return f


def add_retired_key(f, value="true"):
    p = f / "SKILL.md"
    p.write_text(p.read_text().replace("---\n", "---\ndisable-model-invocation: %s\n" % value, 1))


def stamp_of(f):
    return json.loads((f / ".stamp.json").read_text())


def write_review(f, review_hash, verdict="pass", rid=None):
    (f / ".review.json").write_text(json.dumps({
        "review_id": rid or "2027-01-01-%s-r1" % f.name, "review_hash": review_hash,
        "verdict": verdict, "lane": "full", "reviewed_at": "2027-01-01T12:00:00Z"}))


def drafted(f):
    return rm.write_drafted(str(f), "1.0.0", "2.0.0", "abc123def456")


def promoted(f):
    drafted(f)
    write_review(f, rm.compute_hash(str(f)))
    r = rm.mark_reviewed(str(f), conform_cmd=PASS_CONFORM)
    assert r["ok"] and r["status"] == "reviewed", r
    return r


# ── the hash ────────────────────────────────────────────────────────────────────────────────
def test_hash_matches_contract_reference(tmp_path):
    src = open(CONTRACT, encoding="utf-8").read()
    block = re.search(r"```python\n(.*?)```", src, re.S).group(1)
    ns = {}
    exec(block, ns)
    f = make_folder(tmp_path)
    assert rm.compute_hash(str(f)) == ns["review_hash"](str(f))
    assert re.fullmatch(r"[0-9a-f]{64}", rm.compute_hash(str(f)))


def test_skill_md_is_hashed_raw(tmp_path):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    add_retired_key(f)
    assert rm.compute_hash(str(f)) != h


@pytest.mark.parametrize("value", ["true", "  false"])
def test_retired_key_is_warned(tmp_path, value):
    f = make_folder(tmp_path)
    assert rm.gate_status(str(f), conform=False)["warnings"] == []
    add_retired_key(f, value)
    g = rm.gate_status(str(f), conform=False)
    assert len(g["warnings"]) == 1 and "disable-model-invocation" in g["warnings"][0], g
    assert g["reason"] == "no_stamp"  # a warning only: the reason codes do not move


def test_retired_key_in_body_is_not_warned(tmp_path):
    f = make_folder(tmp_path)
    (f / "SKILL.md").write_text((f / "SKILL.md").read_text() + "disable-model-invocation: true\n")
    assert rm.gate_status(str(f), conform=False)["warnings"] == []


def test_stamp_code_never_edits_skill_md(tmp_path):
    f = make_folder(tmp_path)
    before = (f / "SKILL.md").read_bytes()
    promoted(f)
    (f / "prompts" / "step-1.md").write_text("changed\n")
    assert rm.reset_if_changed(str(f)) is True
    assert (f / "SKILL.md").read_bytes() == before


@pytest.mark.parametrize("rel", ["SKILL.md", "card.json", "frame.md", "wiring.md", "prompts/step-1.md",
                                 "prompts/subagents/helper.md", "scripts/run.py"])
def test_every_covered_file_moves_the_hash(tmp_path, rel):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    with open(f / rel, "a", encoding="utf-8") as fh:
        fh.write("one more byte\n")
    assert rm.compute_hash(str(f)) != h


@pytest.mark.parametrize("rel", ["references/notes.md", "decisions.md", "CHANGELOG.md", "tests/t.py",
                                 "scripts/__pycache__/run.cpython-39.pyc", "scripts/.hidden", ".review.json"])
def test_uncovered_files_leave_hash_alone(tmp_path, rel):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    (f / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(f / rel, "a", encoding="utf-8") as fh:
        fh.write("noise\n")
    assert rm.compute_hash(str(f)) == h


def test_symlink_in_covered_set_is_an_error(tmp_path):
    f = make_folder(tmp_path)
    (tmp_path / "elsewhere.md").write_text("x\n")
    os.symlink(tmp_path / "elsewhere.md", f / "prompts" / "linked.md")
    with pytest.raises(ValueError):
        rm.compute_hash(str(f))
    assert rm.gate_status(str(f), conform=False)["reason"].startswith("hash_error")


# ── planted bad copies: must be caught ──────────────────────────────────────────────────────
def test_prompt_edited_after_stamping_resets_to_drafted(tmp_path):
    f = make_folder(tmp_path)
    promoted(f)
    (f / "prompts" / "step-1.md").write_text("## Read\nsomething new\n")
    g = rm.gate_status(str(f), conform=False)
    assert g["hash_match"] is False and g["status"] == "drafted"
    assert g["would_refuse"] and g["reason"] == "hash_mismatch"
    assert rm.reset_if_changed(str(f)) is True
    st = stamp_of(f)
    assert st["status"] == "drafted" and st["review_id"] == "2027-01-01-demo-skill-r1"  # base kept
    assert rm.reset_if_changed(str(f)) is False  # idempotent


def test_review_verdict_fail_is_not_review_ok_and_cannot_promote(tmp_path):
    f = make_folder(tmp_path)
    drafted(f)
    write_review(f, rm.compute_hash(str(f)), verdict="fail")
    assert rm.gate_status(str(f), conform=False)["review_ok"] is False
    r = rm.mark_reviewed(str(f), conform_cmd=PASS_CONFORM)
    assert not r["ok"] and r["reason"] == "review_not_pass"
    assert stamp_of(f)["status"] == "drafted"


def test_review_for_another_hash_is_not_review_ok_and_cannot_promote(tmp_path):
    f = make_folder(tmp_path)
    drafted(f)
    write_review(f, "0" * 64)
    assert rm.gate_status(str(f), conform=False)["review_ok"] is False
    r = rm.mark_reviewed(str(f), conform_cmd=PASS_CONFORM)
    assert not r["ok"] and r["reason"] == "review_other_hash"
    assert stamp_of(f)["status"] == "drafted"


def test_schema_invalid_review_is_not_review_ok(tmp_path):
    f = make_folder(tmp_path)
    drafted(f)
    h = rm.compute_hash(str(f))
    (f / ".review.json").write_text(json.dumps({"review_id": "x", "review_hash": h, "verdict": "pass"}))
    assert rm.read_review(str(f)) is None
    assert rm.gate_status(str(f), conform=False)["review_ok"] is False
    assert not rm.mark_reviewed(str(f), conform_cmd=PASS_CONFORM)["ok"]


def test_hand_written_reviewed_without_review_record_would_refuse(tmp_path):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    (f / ".stamp.json").write_text(json.dumps({
        "template_version": "1.0.0", "builder_version": "2.0.0", "rules_version": "r",
        "status": "reviewed", "review_id": "2027-01-01-demo-skill-r1", "review_hash": h,
        "reviewed_at": "2027-01-01T12:00:00Z"}))
    g = rm.gate_status(str(f), conform=False)
    assert g["stamped"] and g["hash_match"] and g["review_ok"] is False
    assert g["would_refuse"] is True and g["reason"] == "no_review_record"


def test_hand_written_reviewed_with_mismatched_review_id_would_refuse(tmp_path):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    (f / ".stamp.json").write_text(json.dumps({
        "template_version": "1.0.0", "builder_version": "2.0.0", "rules_version": "r",
        "status": "reviewed", "review_id": "2027-01-01-demo-skill-r9", "review_hash": h,
        "reviewed_at": "2027-01-01T12:00:00Z"}))
    write_review(f, h)
    g = rm.gate_status(str(f), conform=False)
    assert g["would_refuse"] and g["reason"] == "review_id_mismatch"


def test_reviewed_stamp_missing_review_fields_is_unreadable(tmp_path):
    f = make_folder(tmp_path)
    (f / ".stamp.json").write_text(json.dumps({
        "template_version": "1.0.0", "builder_version": "2.0.0", "rules_version": "r",
        "status": "reviewed", "review_id": None, "review_hash": None, "reviewed_at": None}))
    assert rm.read_stamp(str(f)) is None
    g = rm.gate_status(str(f), conform=False)
    assert g["status"] == "drafted" and g["reason"] == "stamp_unreadable"
    assert rm.reset_if_changed(str(f)) is False  # never auto-rewritten


def test_no_stamp_would_refuse(tmp_path):
    f = make_folder(tmp_path)
    g = rm.gate_status(str(f), conform=False)
    assert not g["stamped"] and g["would_refuse"] and g["reason"] == "no_stamp"


def test_conform_failing_blocks_promotion(tmp_path):
    f = make_folder(tmp_path)
    drafted(f)
    write_review(f, rm.compute_hash(str(f)))
    r = rm.mark_reviewed(str(f), conform_cmd=FAIL_CONFORM)
    assert not r["ok"] and r["reason"].startswith("conform_fail")
    assert stamp_of(f)["status"] == "drafted"


def test_conform_unavailable_fails_closed(tmp_path, monkeypatch):
    f = make_folder(tmp_path)
    drafted(f)
    write_review(f, rm.compute_hash(str(f)))
    monkeypatch.setattr(rm, "CONFORM", str(tmp_path / "no-such-conform.py"))
    r = rm.mark_reviewed(str(f))
    assert not r["ok"] and r["reason"] == "conform unavailable"
    assert stamp_of(f)["status"] == "drafted"


def test_gate_conform_fail_would_refuse(tmp_path):
    f = make_folder(tmp_path)
    promoted(f)
    g = rm.gate_status(str(f), conform_cmd=FAIL_CONFORM)
    assert g["would_refuse"] and g["reason"].startswith("conform_fail")


# ── good cases ──────────────────────────────────────────────────────────────────────────────
def test_write_drafted_at_birth(tmp_path):
    f = make_folder(tmp_path)
    h = rm.compute_hash(str(f))
    r = drafted(f)
    st = stamp_of(f)
    assert st == {"template_version": "1.0.0", "builder_version": "2.0.0", "rules_version": "abc123def456",
                  "status": "drafted", "review_id": None, "review_hash": None, "reviewed_at": None}
    assert r["current_hash"] == h == rm.compute_hash(str(f))
    assert "disable-model-invocation" not in (f / "SKILL.md").read_text()
    assert str(f) in (tmp_path / "stamped-folders.txt").read_text().splitlines()
    assert rm.read_stamp(str(f)) == st


def test_promote_then_gate_opens(tmp_path):
    f = make_folder(tmp_path)
    r = promoted(f)
    st = stamp_of(f)
    assert st["status"] == "reviewed" and st["review_hash"] == rm.compute_hash(str(f))
    assert st["review_id"] == "2027-01-01-demo-skill-r1" and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", st["reviewed_at"])
    g = rm.gate_status(str(f), conform_cmd=PASS_CONFORM)
    assert g == {**g, "stamped": True, "status": "reviewed", "hash_match": True, "review_ok": True,
                 "would_refuse": False, "reason": None}
    again = rm.mark_reviewed(str(f), conform_cmd=PASS_CONFORM)
    assert again["ok"] and again["reason"] == "already reviewed"


def test_uncovered_edit_after_review_keeps_reviewed(tmp_path):
    f = make_folder(tmp_path)
    promoted(f)
    (f / "references" / "notes.md").write_text("changed\n")
    assert rm.reset_if_changed(str(f)) is False
    assert not rm.gate_status(str(f), conform_cmd=PASS_CONFORM)["would_refuse"]


def test_cli_hash_status_drafted_reset(tmp_path):
    f = make_folder(tmp_path)
    env = dict(os.environ, LIFEHACK_STAMP_LIST=str(tmp_path / "l.txt"))

    def cli(*args):
        p = subprocess.run([sys.executable, MOD_PATH] + list(args), capture_output=True, text=True, env=env)
        return p.returncode, json.loads(p.stdout)

    rc, out = cli("hash", str(f))
    assert rc == 0 and out["review_hash"] == rm.compute_hash(str(f))
    rc, out = cli("drafted", str(f), "--template-version", "1.0.0", "--builder-version", "2.0.0", "--rules-version", "r1")
    assert rc == 0 and out["stamp"]["status"] == "drafted"
    rc, out = cli("status", str(f))
    assert rc == 0 and out["would_refuse"] and out["reason"] == "not_reviewed"
    rc, out = cli("reset", str(f))
    assert rc == 0 and out["reset"] is False
    rc, out = cli("reviewed", str(f))  # no review record -> refused, exit 1
    assert rc == 1 and not out["ok"]
    rc, out = cli("drafted", str(f))
    assert rc == 2


# ── the birth path: system/tools/new-skill.sh (NEW_SKILL_PATH may point at a planted copy) ───
NEW_SKILL = os.environ.get("NEW_SKILL_PATH") or os.path.join(PLUGIN, "system", "tools", "new-skill.sh")
CONFORM_PY = os.path.join(PLUGIN, "system", "tools", "conform.py")
HAS_CONFORM_JSON = os.path.isfile(CONFORM_PY) and "--json" in open(CONFORM_PY, encoding="utf-8").read()


def scaffold(tmp_path, name, *args):
    env = dict(os.environ, LIFEHACK_STAMP_LIST=str(tmp_path / "stamped-folders.txt"))
    return subprocess.run(["bash", NEW_SKILL, name, "--into", str(tmp_path)] + list(args),
                          capture_output=True, text=True, env=env)


def front_matter(f):
    return (f / "SKILL.md").read_text().split("---\n")[1]


def assert_born_drafted(f):
    st = stamp_of(f)
    assert st["status"] == "drafted" and st["review_id"] is None and st["review_hash"] is None
    assert re.fullmatch(r"\d+\.\d+\.\d+", st["template_version"]) and st["builder_version"] == "2.0.0"
    assert rm.read_stamp(str(f)) == st  # schema-valid
    fm = front_matter(f)
    for key in ("name: %s" % f.name, "skill: %s" % f.name, "shape: ", 'description: "Use when'):
        assert key in fm, key
    assert "disable-model-invocation" not in fm
    g = rm.gate_status(str(f), conform=False)
    assert g["would_refuse"] and g["reason"] == "not_reviewed"
    for dp, _, fns in os.walk(f):
        for fn in fns:
            assert not re.search(r"<<[A-Z_]+>>", open(os.path.join(dp, fn), encoding="utf-8").read()), fn


def test_scaffold_command_shape(tmp_path):
    p = scaffold(tmp_path, "one-step", "--shape", "command", "--description", "Use when a one-step test runs.")
    assert p.returncode == 0, p.stderr
    f = tmp_path / "one-step"
    assert_born_drafted(f)
    assert not (f / "card.json").exists()
    assert [x for x in os.listdir(f / "prompts") if x.endswith(".md")] == []
    body = (f / "SKILL.md").read_text()
    assert "## Step" in body and "card.json" not in body and "<!--" not in body
    assert body.index("## Desired outcome") < body.index("## Map") < body.index("## Step")
    for rel in ("frame.md", "wiring.md", "decisions.md", "CHANGELOG.md"):
        assert (f / rel).is_file(), rel


def test_scaffold_skill_shape_card_matches_prompts(tmp_path):
    p = scaffold(tmp_path, "three-step", "--steps", "gather,shape-it,finish",
                 "--description", 'Use when a "quoted": three-step test runs.')
    assert p.returncode == 0, p.stderr
    f = tmp_path / "three-step"
    assert_born_drafted(f)
    card = json.loads((f / "card.json").read_text())
    assert card["skill"] == "three-step" and [s["id"] for s in card["stages"]] == ["gather", "shape-it", "finish"]
    prev = None
    for s in card["stages"]:
        assert s["prompt"] == "prompts/%s.md" % s["id"] and (f / s["prompt"]).is_file()
        assert s["inputs"] == ([prev] if prev else [])
        assert s["kind"] in ("CODE", "AI", "HIS STOP", "WORKFLOW") and s["mode"] in ("talk", "alone")
        assert set(s["checks"]) - {"code_word"}, "a content-reading check is required"
        prev = s["out"]
    assert sorted(x for x in os.listdir(f / "prompts") if x.endswith(".md")) == ["finish.md", "gather.md", "shape-it.md"]
    assert "## Step" not in (f / "SKILL.md").read_text()
    assert 'description: "Use when a \\"quoted\\": three-step test runs."' in front_matter(f)


def test_scaffold_plugin_folder_has_no_decisions(tmp_path):
    p = scaffold(tmp_path, "for-everyone", "--where", "plugin", "--description", "Use when a plugin test runs.")
    assert p.returncode == 0, p.stderr
    assert not (tmp_path / "for-everyone" / "decisions.md").exists()
    assert (tmp_path / "for-everyone" / "card.json").is_file()  # interactive-workflow default: two steps


@pytest.mark.parametrize("args,why", [
    (["--description", "Runs a test."], "Use when"),
    (["--description", "Use when x" + "y" * 1600], "1,536"),
    (["--shape", "cron-producer", "--description", "Use when a cron test runs."], "cron-producer"),
    (["--shape", "interactive-workflow", "--steps", "only-one", "--description", "Use when a test runs."], "one step is a command"),
    (["--shape", "command", "--steps", "a,b", "--description", "Use when a test runs."], "two or more steps is a skill"),
    (["--steps", "a,a", "--description", "Use when a test runs."], "unique"),
    (["--steps", "Bad_Id,b", "--description", "Use when a test runs."], "kebab"),
])
def test_scaffold_refuses_bad_input(tmp_path, args, why):
    p = scaffold(tmp_path, "refused", *args)
    assert p.returncode == 1 and why in p.stderr, (p.returncode, p.stderr)
    assert not (tmp_path / "refused").exists()


def test_scaffold_never_overwrites(tmp_path):
    (tmp_path / "taken").mkdir()
    (tmp_path / "taken" / "SKILL.md").write_text("mine\n")
    p = scaffold(tmp_path, "taken", "--description", "Use when a test runs.")
    assert p.returncode == 1 and "already exists" in p.stderr
    assert (tmp_path / "taken" / "SKILL.md").read_text() == "mine\n"


@pytest.mark.skipif(not HAS_CONFORM_JSON, reason="conform.py --json not landed (piece b)")
@pytest.mark.parametrize("args", [["--shape", "command"], ["--steps", "ask,draft"]])
def test_scaffold_conforms_at_birth_and_promotes_end_to_end(tmp_path, args):
    p = scaffold(tmp_path, "full-loop", *args, "--description", "Use when the full loop test runs.")
    assert p.returncode == 0, p.stderr
    f = tmp_path / "full-loop"
    c = subprocess.run([sys.executable, CONFORM_PY, "--json", str(f)], capture_output=True, text=True)
    assert c.returncode == 0, c.stdout
    assert json.loads(c.stdout)["rules_version"] == stamp_of(f)["rules_version"]
    write_review(f, rm.compute_hash(str(f)))
    r = rm.mark_reviewed(str(f))  # the real conform CLI, no stub
    assert r["ok"] and r["status"] == "reviewed", r
    assert "disable-model-invocation" not in front_matter(f)
    assert not rm.gate_status(str(f))["would_refuse"]
