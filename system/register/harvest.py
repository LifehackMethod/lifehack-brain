#!/usr/bin/env python3
"""harvest.py — the register's HARVESTER (Feature B1.2, enforcement-layer Phase 2 plan).

Promotes the harvest half of `records/2026-09-13-phase-1/t2_generation.py` (T2, Phase 1) into a
real tool: walks disk + wiring sources across BOTH repos (the public plugin checkout + the person's own
personal code folder, found through `shared/personal_code_root.py`) and emits a schema-v1 JSONL register
(`schema_v1.py` / `validate_register.py`, both in this folder — Feature B1.1).

⛔ 3b.7 B (2026-11-01): the MASTER register holds PUBLIC rows only. Every `repo: "private"` row (a personal
tool, skill, hook registration, git hook, or a personal scheduled job from `<personal-code>/jobs.md`) goes to
the person's OWN register, `<personal-code>/register.jsonl` (`personal_register.py`), and only when asked:
`--personal-out [PATH]`. Without it the private rows are counted and NOT written anywhere, so a scratch run
(a test, CI) can never touch a real personal folder.

Five unit classes (schema v1's `UNIT_TYPES`):

  hook      — a registration entry on any of the 6 live wiring surfaces (T2's original shape,
              unchanged: public settings.json + public hooks/hooks.json + private
              registrations.json + the user's global settings.json, plus the platform plugin
              cache's mirrors of the first two). One row per (repo, path, event, matcher, args).
              Also carries the entry's optional "if" narrowing condition (e.g.
              "Skill(checkin)"), a real Claude Code hook field T2/B1.1/B1.2/B1.3 never
              harvested — found and closed by B2.2 (2026-09-15) the first time this
              register was used to write the real wiring files, not a new capability
              added on purpose (schema-v1.md's "if" section has the incident).
  tool      — every `.py`/`.sh` file under `system/tools/`, `system/parts/` or `shared/` in either repo, T1's exact governed-dir
              + exempt-test-class rules (`t1_caller_detection.py`), disk-walked.
  skill     — every `.claude/skills/**/SKILL.md` in either repo, `name`/`description` read
              straight off its own frontmatter — no re-summarizing (B1.1 (b)'s "0 hand-annotation"
              rule).
  scheduled — one row per line of the public repo's `system/jobs.md` ```jobs``` block.
              All scheduled rows share one `path` (the manifest itself) — Enver's Ruling 5,
              schema-v1.md. PLUS (3b.7 B) one `repo: "private"` row per line of the personal
              `<personal-code>/jobs.md`, id `scheduled:private:<name>`, path `/jobs.md`.
  githook   — NEW, K2 (2026-09-16): one row per git-hook SCRIPT under `system/githooks/` in
              either repo (activated via `git config core.hooksPath system/githooks`, a wiring
              surface none of the six `hook` surfaces above cover). Closes the register's
              git-hooks blind spot — a tool invoked ONLY by `system/githooks/pre-commit` used
              to read UNCALLED (see `caller_lint.py`'s module docstring and `schema_v1.py`'s
              `githook` TYPE_FIELDS comment for the incident).

Constraint 0.5 (binding on every task in this plan): **the platform plugin cache is accounted
for, never generated.** This tool only ever READS the cache (to fold its two hook surfaces into a
hook row's `surfaces` list, and to detect content divergence in a caller); it never writes there,
and `repo` is NEVER `"cache"` for any row — a cache-mirrored hook is attributed to `repo: "public"`,
exactly as T2 did.

No re-run of T1/T2 here — this is new code, independently reproducing the shape they proved, not
re-executing their measurement.

Usage:
    python3 harvest.py [--public-root PATH] [--private-root PATH] [--cache-root PATH]
                        [--no-cache] [--out FILE] [--personal-out [FILE]]

Defaults: --public-root = the repo containing this script (three directories up from
`system/register/harvest.py`) · --private-root = your personal code folder
(`shared/personal_code_root.py`) · --personal-out with no FILE = `<private-root>/register.jsonl` · --cache-root =
derived from `<public-root>/.claude-plugin/plugin.json`'s own `version` field (never hardcoded —
T2's own hardcoded `0.3.20` was a portability wart this tool does not repeat). `--no-cache` skips
the two cache surfaces entirely (useful for a scratch/planted-fixture run that has no matching
cache checkout).

With no `--out`, the JSONL register is written to stdout (so it composes in a pipeline) and a
one-line summary goes to stderr; with `--out FILE`, the register is written to FILE and the summary
goes to stdout.
"""
import argparse
import hashlib
import json
import os
import re
import sys

import switch_state  # S1/K1 — sibling module, one shared semantics for the
                     # register-backed switch (see switch_state.py's docstring)
import personal_register  # 3b.7 B — where the personal rows live

THIS_FILE = os.path.abspath(__file__)
# system/register/harvest.py -> repo root is three levels up.
REPO_ROOT_FROM_SCRIPT = os.path.dirname(os.path.dirname(os.path.dirname(THIS_FILE)))
DEFAULT_PRIVATE_ROOT = personal_register.default_private_root()   # 3b.7 B: resolved, never a hard-coded repo path

TEST_DIR = re.compile(r"/tests?/", re.I)
SCRIPT_EXTS = (".sh", ".py")


# ---------------------------------------------------------------------------
# small shared helpers
# ---------------------------------------------------------------------------
def short_sha(path):
    """T2's mode-12 drift check: short sha256 of a file's bytes, or None if unreadable."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:8]
    except OSError:
        return None


def is_test_class(relpath):
    """T1's exempt-class rule, verbatim (`t1_caller_detection.py`): a file in a tests/ dir, or
    whose basename starts test_/test-/firetest, is EXEMPT from the governed tool set — a test
    invoking its subject does not make the subject called, and a test itself is not a governed
    unit. Merely containing '-test-' elsewhere in the name does NOT exempt it."""
    b = os.path.basename(relpath)
    return bool(
        TEST_DIR.search(relpath)
        or re.search(r"(^|/)fixtures?/", relpath, re.I)  # test data (system/tools/fixtures/conform/*.sh), 2026-10-29
        or re.match(r"test[_-]", b, re.I)
        or re.match(r"firetest", b, re.I)
    )


def cache_root_for(public_root):
    """Derive the platform plugin cache root from the public repo's OWN declared version —
    never a hardcoded version string (constraint 0.5's cache-accounting rule extends to not
    silently going stale the moment the plugin version bumps)."""
    plugin_json = os.path.join(public_root, ".claude-plugin", "plugin.json")
    try:
        with open(plugin_json, encoding="utf-8") as f:
            version = json.load(f).get("version")
    except (OSError, json.JSONDecodeError):
        return None
    if not version:
        return None
    return os.path.expanduser(f"~/.claude/plugins/cache/lifehack-brain/lifehack-brain/{version}")


def to_repo_path(root, full_path):
    """repo-relative path, forward slashes, one leading slash — schema-v1.md's `path` shape."""
    rel = os.path.relpath(full_path, root)
    return "/" + rel.replace(os.sep, "/")


def base_row(unit_id, unit_type, repo, path, exists, sha):
    """The common envelope every unit type carries (schema_v1.py COMMON_FIELDS), with the
    chaining-seed and cost fields at their honest mechanical defaults: `needs`/`returns` empty
    (nothing has been hand-declared), `cost_bytes`/`cost_ms` null (Phase B4's job, not this one)."""
    return {
        "id": unit_id,
        "type": unit_type,
        "repo": repo,
        "path": path,
        "exists": exists,
        "sha": sha,
        "needs": [],
        "returns": [],
        "cost_bytes": None,
        "cost_ms": None,
    }


# ---------------------------------------------------------------------------
# type: hook — the six wiring surfaces (T2's harvest, promoted verbatim in shape)
# ---------------------------------------------------------------------------
def _home_relative(path):
    """`$HOME/<rest>` for a path under the home folder (how a private registrations.json spells its own commands),
    else the absolute path."""
    home = os.path.expanduser("~")
    path = os.path.abspath(path)
    if path == home or path.startswith(home.rstrip("/") + "/"):
        return "$HOME" + path[len(home):]
    return path


def hook_surfaces(public_root, private_root, cache_root):
    """(surface, path, declared_repo, command-prefix-this-surface-declares) — same six as T2's
    `SURFACES`, generalized to take repo roots as arguments instead of T2's hardcoded `~/lifehack-
    brain` (a portability wart this tool does not repeat: a harvester run from a worktree, not the
    main checkout, must still find the right files)."""
    home = os.path.expanduser("~")
    surfaces = [
        ("settings", f"{public_root}/.claude/settings.json", "public", "${CLAUDE_PROJECT_DIR}"),
        ("plugin", f"{public_root}/hooks/hooks.json", "public", "${CLAUDE_PLUGIN_ROOT}"),
        ("registrations", f"{private_root}/system/hooks/registrations.json", "private",
         _home_relative(private_root)),
        ("user", f"{home}/.claude/settings.json", "private", None),
    ]
    if cache_root:
        surfaces.append(("cache-settings", f"{cache_root}/.claude/settings.json", "cache",
                          "${CLAUDE_PROJECT_DIR}"))
        surfaces.append(("cache-plugin", f"{cache_root}/hooks/hooks.json", "cache",
                          "${CLAUDE_PLUGIN_ROOT}"))
    return surfaces


def derive_launch_mode(surfaces):
    """Mechanical mapping from a hook row's raw `surfaces` set to schema
    v1's coarser `launch_mode` axis (RESTORED 2026-09-15, Option G — see
    `schema_v1.LAUNCH_MODES` for the full history/derivation). 0 hand-typed
    values: this only ever reads the same `surfaces` set `harvest_hooks()`
    already built from `hook_surfaces()`'s own names, never a separately
    typed judgment. Cache mirrors (`cache-settings`/`cache-plugin`) are
    deliberately NOT part of this decision — they mirror an already-real
    `settings`/`plugin` row, never decide the axis alone (every combination
    in the live register bears this out: no row has ever been cache-only)."""
    has_settings = "settings" in surfaces
    has_plugin = "plugin" in surfaces
    if has_settings and has_plugin:
        return "both"
    if has_settings:
        return "project"
    if has_plugin:
        return "plugin"
    if surfaces & {"registrations", "user"}:
        return "private"
    raise ValueError(
        f"hook row has no recognized launch-mode surface: {sorted(surfaces)} "
        "— a cache-only or otherwise unmodeled surface set; this is a real "
        "finding (a content divergence the cache-divergence check should "
        "also be seeing), not a case to silently default."
    )


def parse_hook_file(path):
    """Yield (event, matcher, command, statusMessage, if_cond) tuples from one
    registration file. T2's `parse_file`, extended by ONE field, B2.2 (2026-09-15):
    live-writing the real `.claude/settings.json`/`hooks/hooks.json` for the first
    time (B1.3 only ever wrote to a scratch --out dir) surfaced that Claude Code's
    own hook-entry shape carries an OPTIONAL "if" narrowing condition (e.g.
    "Skill(checkin)") that T2/B1.1/B1.2/B1.3 never harvested — dropping a live
    `guard_checkin_needs_project.sh` entry's `if=Skill(checkin)` on regeneration,
    silently widening it to fire on every Skill, not just /checkin. `if_cond` is
    `None` when the key is absent (every other hook entry today)."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return
    hooks = data.get("hooks", {}) if isinstance(data, dict) else {}
    for event, entries in hooks.items():
        for entry in entries:
            matcher = entry.get("matcher", "")
            for h in entry.get("hooks", []):
                yield (event, matcher, h.get("command", ""), h.get("statusMessage", ""),
                       h.get("if"))


def norm_command(cmd, surface_prefix):
    """Strip the surface's OWN declared prefix -> (repo-rel path, args). T2's `norm_command`,
    unchanged: anything not carrying the declared prefix is UNPARSED, itself a finding (e.g. a
    hardcoded absolute path in a file meant to be portable)."""
    s = cmd.strip()
    if surface_prefix and s.startswith(f'bash "{surface_prefix}'):
        rest = s[len(f'bash "{surface_prefix}'):]
        m = re.match(r'([^"]+)"(.*)$', rest)
        if m:
            return m.group(1), m.group(2).strip()
    return None, None


def harvest_hooks(public_root, private_root, cache_root):
    """T2's harvest loop, unchanged in substance, re-shaped into schema-v1 rows. Returns a list
    of dicts; callers are responsible for sorting before serialization (determinism, not this
    function's job)."""
    register = {}
    for surface, path, declared_repo, prefix in hook_surfaces(public_root, private_root, cache_root):
        for event, matcher, cmd, status, if_cond in parse_hook_file(path):
            rel, args = norm_command(cmd, prefix)
            if rel is None:
                rel, args = f"UNPARSED:{cmd[:60]}", ""
            if rel.startswith("UNPARSED"):
                home_repo = declared_repo
            elif surface == "registrations":   # the personal folder's own wiring file (3b.7 B: no hard-coded repo path)
                home_repo = "private"
            else:
                home_repo = "public"
            key = (home_repo, rel, event, matcher, args)
            e = register.setdefault(key, {
                "repo": home_repo, "path": rel, "event": event, "matcher": matcher,
                "args": args, "status": status, "surfaces": set(), "status_conflicts": set(),
                "if_cond": if_cond, "if_conflicts": set(),
            })
            e["surfaces"].add(surface)
            if status and status != e["status"]:
                e["status_conflicts"].add(status)
            # Same T2-proven pattern as `status` above: the FIRST surface visited
            # (hook_surfaces()'s own fixed order) sets `if_cond`; any surface that
            # disagrees is recorded, never silently overwritten or averaged away.
            if if_cond and if_cond != e["if_cond"]:
                e["if_conflicts"].add(if_cond)
            elif e["if_cond"] is None and if_cond:
                e["if_cond"] = if_cond

    rows = []
    for (home_repo, rel, event, matcher, args), e in register.items():
        root = public_root if home_repo == "public" else private_root
        full = os.path.join(root, rel.lstrip("/"))
        exists = os.path.exists(full)
        sha = short_sha(full) if exists else None
        row = base_row(
            unit_id=f"hook:{home_repo}:{rel}@{event}:{matcher}",
            unit_type="hook", repo=home_repo, path=rel, exists=exists, sha=sha,
        )
        row.update({
            "event": event,
            "matcher": matcher,
            "args": args,
            "status": e["status"],
            "if": e["if_cond"],
            "surfaces": sorted(e["surfaces"]),
            "status_conflicts": sorted(e["status_conflicts"]),
            "launch_mode": derive_launch_mode(e["surfaces"]),
            # B5.2, 2026-09-15 — `group` is a HAND-CURATED chaining field (like
            # `needs`/`returns` above `base_row()`'s own honest-default
            # comment already describes for those two): a fresh harvest has
            # no way to know a maintainer wants N rows to share a dispatcher,
            # so it always mechanically defaults to null here. A maintainer
            # re-applies any `group`/`needs`/`returns` values by hand after
            # running this tool — see system/register/register.jsonl's own
            # git history for exactly that two-step workflow (B5.2).
            "group": None,
            # S1/K1, 2026-09-16 — `state`/`expiry` are HAND-CURATED
            # ENFORCEMENT fields (the register-backed switch), NOT disk facts
            # a fresh harvest can derive: every row defaults to active/null
            # here, and main() then carries any declared, unexpired suspension
            # FORWARD from the committed register via
            # carry_forward_switch_state(). Unlike `group`, a suspension LOST
            # to re-harvest silently re-arms a guard the lane declared off —
            # so preservation is mechanical, never a re-apply-by-hand step.
            "state": "active",
            "expiry": None,
            # R2 Part B, 2026-09-16 — `protects_permissions` is a HAND-CURATED
            # ENFORCEMENT declaration (which `permissions.deny` string this
            # row's own switch owns), NOT a disk fact: a script's own bytes
            # say nothing about which Claude-Code permission line protects
            # it. Every fresh row defaults to `[]` here; main() then carries
            # any prior non-empty declaration FORWARD from the committed
            # register via carry_forward_protects_permissions() — same
            # preservation discipline as `state`/`expiry` above (losing it
            # silently would defeat the deny-line mechanism, not just an
            # organizational grouping like `group`), never a re-apply-by-hand
            # step.
            "protects_permissions": [],
        })
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# S1/K1 — carry switch declarations forward from the committed register
# ---------------------------------------------------------------------------
def carry_forward_switch_state(rows, prior_register_path, today=None):
    """`state`/`expiry` are hand-curated ENFORCEMENT declarations (S1/K1,
    2026-09-16), not disk facts: a fresh harvest can never derive them, and a
    suspension LOST to re-harvest would silently re-arm a guard the lane
    declared off (and the on-commit drift gate would then read the lane's
    wiring as drift — the exact failure Enver's binding constraint names).
    So each prior hook row's suspension is carried onto the fresh rows, keyed
    by the row's synthetic `id`, from the COMMITTED register — NOT the --out
    path (CI harvests to $RUNNER_TEMP; reading the committed file is also what
    keeps the freshness byte-diff stable across a declared suspension).

    One direction is deliberately NOT carried: an EXPIRED suspension drops
    back to the active/null default (self-heal, protection re-armed) and is
    NAMED in the return value's `dropped` list for the caller to ALARM — a
    silent drop would be the "forgotten switch" failure the expiry exists to
    detect. A missing/unreadable prior register is NOT an error (first-ever
    harvest is a legal state): every row keeps its defaults.

    Returns (carried, dropped): lists of (row_id, expiry) tuples."""
    today = switch_state.resolve_today() if today is None else today
    prior = {}
    try:
        with open(prior_register_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    prow = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a malformed prior line carries nothing
                if prow.get("type") == "hook" and prow.get("state") == "suspended":
                    prior[prow.get("id")] = prow.get("expiry")
    except OSError:
        return [], []

    carried, dropped = [], []
    for row in rows:
        if row.get("type") != "hook":
            continue
        expiry = prior.get(row.get("id"))
        if expiry is None:
            continue
        verdict = switch_state.classify(
            {"type": "hook", "state": "suspended", "expiry": expiry}, today)
        if verdict == "honored":
            row["state"] = "suspended"
            row["expiry"] = expiry
            carried.append((row["id"], expiry))
        elif verdict == "expired":
            dropped.append((row["id"], expiry))
        # an unparseable prior expiry classifies "active": leave the defaults
        # and do NOT carry — a malformed suspension must never silently extend
    return carried, dropped


def carry_forward_protects_permissions(rows, prior_register_path):
    """`protects_permissions` (R2 Part B, 2026-09-16) is a HAND-CURATED
    ENFORCEMENT declaration — which `permissions.deny` string(s) this hook
    row OWNS — not a disk fact a fresh harvest can derive: a script's own
    bytes say nothing about which Claude-Code permission line protects it.
    A fresh harvest defaults every row to `[]` (see the hook row-builder
    above); this carries any prior NON-EMPTY declaration forward from the
    COMMITTED register (same file `carry_forward_switch_state()` reads, for
    the same "never the --out path" reason given there), keyed by the row's
    own synthetic `id`, so re-harvesting never silently drops a permission
    line's declared owner. Unlike `group`/`needs`/`returns` (re-applied by
    hand after a harvest, per `group`'s own comment above), losing this
    silently defeats a security mechanism rather than an organizational
    grouping — install_into_repo()'s deny-array patch would have no owner
    left to re-append the string after a future suspension lifts it — so
    preservation here is mechanical, same discipline as `state`/`expiry`.

    There is no "dropped/expired" half here (unlike the switch): this field
    carries no expiry of its own, it only needs to survive intact.

    Returns `carried`: list of (row_id, protects_permissions) tuples, for
    the caller's own NOTICE line."""
    prior = {}
    try:
        with open(prior_register_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    prow = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a malformed prior line carries nothing
                if prow.get("type") == "hook" and prow.get("protects_permissions"):
                    prior[prow.get("id")] = prow.get("protects_permissions")
    except OSError:
        return []

    carried = []
    for row in rows:
        if row.get("type") != "hook":
            continue
        pp = prior.get(row.get("id"))
        if pp:
            row["protects_permissions"] = pp
            carried.append((row["id"], pp))
    return carried


# ---------------------------------------------------------------------------
# type: tool — system/tools/, both repos, T1's exact governed/exempt rules
# ---------------------------------------------------------------------------
# Governed tool folders. `shared/` added 2026-10-29 (v2 step 1.3): the shared layer's .py/.sh were
# never scanned, so every shared tool escaped the register. Same `type: tool`, same exempt-test rules.
# `system/parts/` added 2027-01-01: without it --update-register dropped every parts row.
TOOL_DIRS = ("system/tools", "system/parts", "shared")


def harvest_tools(public_root, private_root):
    rows = []
    for repo, root in (("public", public_root), ("private", private_root)):
        for sub in TOOL_DIRS:
            base = os.path.join(root, *sub.split("/"))
            if not os.path.isdir(base):
                continue
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if d != "__pycache__"]
                for f in sorted(filenames):
                    if f.endswith(".bak") or f.endswith(".pyc"):
                        continue
                    if not f.endswith(SCRIPT_EXTS):
                        continue
                    full = os.path.join(dirpath, f)
                    rel = os.path.relpath(full, root)
                    if is_test_class(rel):
                        continue  # exempt class (T1) — a test fixture is not a governed unit
                    path = to_repo_path(root, full)
                    language = "py" if f.endswith(".py") else "sh" if f.endswith(".sh") else "other"
                    row = base_row(
                        unit_id=f"tool:{repo}:{path}", unit_type="tool", repo=repo, path=path,
                        exists=True, sha=short_sha(full),
                    )
                    row["language"] = language
                    rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# type: skill — .claude/skills/**/SKILL.md, both repos
# ---------------------------------------------------------------------------
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)


def frontmatter_body(text):
    m = FRONTMATTER_RE.match(text)
    return m.group(1) if m else ""


def frontmatter_field(body, key):
    """Read one `key: value` line straight off a frontmatter body — no re-summarizing (B1.1's
    0-hand-annotation rule). Handles a double- or single-quoted scalar (with \\" escapes, the
    convention this repo's SKILL.md files use) or a bare unquoted scalar. Does NOT attempt a
    block scalar (`|`/`>`) — no field this harvester reads (`skill`, `name`, `description`) uses
    one in this repo today; a block-scalar description would need YAML, a dependency this repo
    does not carry (constraint 0.5)."""
    m = re.search(rf"(?m)^{re.escape(key)}:[ \t]*(.*)$", body)
    if not m:
        return None
    val = m.group(1).strip()
    if len(val) >= 2 and val[0] == val[-1] == '"':
        return val[1:-1].replace('\\"', '"')
    if len(val) >= 2 and val[0] == val[-1] == "'":
        return val[1:-1]
    return val


def harvest_skills(public_root, private_root):
    rows = []
    for repo, root in (("public", public_root), ("private", private_root)):
        base = os.path.join(root, ".claude", "skills")
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            if "SKILL.md" not in filenames:
                continue
            full = os.path.join(dirpath, "SKILL.md")
            rel = os.path.relpath(full, root)
            try:
                with open(full, encoding="utf-8") as f:
                    text = f.read()
            except OSError:
                continue
            body = frontmatter_body(text)
            name = frontmatter_field(body, "skill") or frontmatter_field(body, "name") or ""
            description = frontmatter_field(body, "description") or ""
            path = to_repo_path(root, full)
            row = base_row(
                unit_id=f"skill:{repo}:{path}", unit_type="skill", repo=repo, path=path,
                exists=True, sha=short_sha(full),
            )
            row["name"] = name
            row["description"] = description
            rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# type: scheduled — one manifest, one ```jobs``` fenced block, public repo only
# ---------------------------------------------------------------------------
JOBS_BLOCK_RE = re.compile(r"```jobs\r?\n(.*?)\r?\n```", re.S)


def harvest_scheduled(public_root):
    return _harvest_manifest(public_root, os.path.join(public_root, "system", "jobs.md"), "public")


def harvest_personal_scheduled(private_root):
    """3b.7 B: the person's own jobs (`<personal-code>/jobs.md`, same format) as repo=private rows."""
    return _harvest_manifest(private_root, personal_register.personal_jobs_path(private_root), "private")


def _harvest_manifest(root, manifest, repo):
    rows = []
    if not os.path.isfile(manifest):
        return rows
    with open(manifest, encoding="utf-8") as f:
        text = f.read()
    path = to_repo_path(root, manifest)
    exists = True
    sha = short_sha(manifest)
    for block in JOBS_BLOCK_RE.findall(text):
        for line in block.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # jobs.md grew from 4 columns to 9 on 2026-10-27 (self-monitoring 5.1: name | enabled |
            # interval | outcome | check | model | budget | source | command). `command` is LAST
            # because it may contain `|`, so split at most 8 times and take the final field. The old
            # `split("|", 3)` put columns 4-9 into `command` (the first AI job's "stale register" diff
            # that kept the register-drift check red from 10-23: a harvest bug, not stale data).
            parts = [p.strip() for p in line.split("|", 8)]
            if len(parts) == 9:
                name, enabled, interval, _outcome, _check, _model, _budget, _source, command = parts
            elif len(parts) >= 4:
                name, enabled, interval = parts[:3]  # legacy 4-column row
                command = line.split("|", 3)[3].strip()
            else:
                continue  # malformed row — not this tool's job to repair (B1.4's lint, later)
            try:
                interval_seconds = int(interval)
            except ValueError:
                interval_seconds = None
            row = base_row(
                unit_id=f"scheduled:{name}" if repo == "public" else f"scheduled:private:{name}",
                unit_type="scheduled", repo=repo, path=path, exists=exists, sha=sha,
            )
            row.update({
                "schedule_name": name,
                "enabled": enabled,
                "interval_seconds": interval_seconds,
                "command": command,
            })
            rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# type: githook — system/githooks/, both repos (K2, the register's git-hooks blind spot)
# ---------------------------------------------------------------------------
# The SAME invocation-token set caller_lint.py's own INVOKE_TOK checks at lint time (kept in
# sync by inspection, not by import — a harvest.py -> caller_lint.py dependency isn't worth
# the coupling for one small, stable regex; see caller_lint.py's module docstring for why the
# two modules deliberately don't import each other). Used here only to keep the harvested
# `commands` list small and code-shaped, never to make the final invocation-vs-mention call —
# that judgment still happens once, downstream, in caller_lint.py's `githook_evidence()`
# (via `ref_kind()`), exactly as it already does for every other evidence surface in this repo.
GITHOOK_INVOKE_TOK = re.compile(
    r"\b(bash|source|python3?|exec|subprocess|Popen|os\.system|check_output|check_call)\b"
    r"|`|\$\(|(^|[\s;|&])\.[\s]+['\"]"
)


def extract_invocation_lines(text):
    """Mechanical extraction, no judgment (this module's own convention — 'never a hand-typed
    value'): every non-comment, non-blank line of a git-hook script that is SHAPED like an
    invocation. A whole-line '#...' comment or a trailing ' #...' suffix is stripped first, so
    a line that only MENTIONS a tool in prose (this very file's own docstrings, for instance)
    is never captured as a command. This function may still over-collect a little (an `if`/
    variable-assignment line that merely LOOKS invocation-shaped) — the real mention-vs-
    invocation judgment happens once more, downstream, in caller_lint.py's `githook_evidence()`
    (`ref_kind()`), the same two-stage division of labor `script_body_evidence()` already uses
    for every other governed-unit cross-reference in this repo."""
    lines = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"\s+#.*$", "", s)
        if not s:
            continue
        if GITHOOK_INVOKE_TOK.search(s):
            lines.append(s)
    # Dedupe + a stable sort — determinism (byte-identical regeneration) matters far more here
    # than preserving the script's own line order, which this row's `commands` field never
    # promises to reflect.
    return sorted(set(lines))


def harvest_githooks(public_root, private_root):
    """type: githook — one row per git-hook SCRIPT under `system/githooks/` in either repo
    (public: `pre-commit`; private: `pre-push`, today) — NOT one row per invoked command,
    because a single git hook fires many commands in one process, unlike jobs.md's
    one-job-per-line `scheduled` shape. Carries the invocation-shaped lines its own body
    contains as `commands` (list_of_str), never the whole file body (constraint 0.5: the
    register stores identity + existence + a content hash, not full text). A `tests/`
    subdirectory alongside the hook scripts (the private repo has one) is skipped by the same
    `is_test_class` exempt rule every other governed surface already uses."""
    rows = []
    for repo, root in (("public", public_root), ("private", private_root)):
        base = os.path.join(root, "system", "githooks")
        if not os.path.isdir(base):
            continue
        for f in sorted(os.listdir(base)):
            full = os.path.join(base, f)
            if not os.path.isfile(full):
                continue  # skip tests/ and any other subdirectory
            if is_test_class(f):
                continue  # same exempt-class rule as every other governed surface
            try:
                with open(full, encoding="utf-8") as fh:
                    text_body = fh.read()
            except OSError:
                continue
            path = to_repo_path(root, full)
            row = base_row(
                unit_id=f"githook:{repo}:{path}", unit_type="githook", repo=repo, path=path,
                exists=True, sha=short_sha(full),
            )
            row["hook_name"] = f
            row["commands"] = extract_invocation_lines(text_body)
            rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# orchestration
# ---------------------------------------------------------------------------
def _sort_key(row):
    return (
        row.get("type", ""), row.get("repo", ""), row.get("path", ""),
        row.get("event", ""), row.get("matcher", ""), row.get("args", ""),
        row.get("schedule_name", ""),
    )


def harvest_all(public_root, private_root, cache_root):
    rows = []
    rows.extend(harvest_hooks(public_root, private_root, cache_root))
    rows.extend(harvest_tools(public_root, private_root))
    rows.extend(harvest_skills(public_root, private_root))
    rows.extend(harvest_scheduled(public_root))
    rows.extend(harvest_personal_scheduled(private_root))
    rows.extend(harvest_githooks(public_root, private_root))
    rows.sort(key=_sort_key)
    return rows


def split_rows(rows):
    """3b.7 B: -> (public rows for the master register, private rows for the personal register)."""
    return ([r for r in rows if r.get("repo") == "public"],
            [r for r in rows if r.get("repo") != "public"])


HAND_CURATED = ("needs", "returns", "group")


def merge_into_register(fresh_rows, register_path, repo="public"):
    """The SAFE way to refresh the committed register (v2 1.3): add rows for new files, refresh
    sha/description/command of existing non-hook rows, keep every hook row exactly as committed
    (a hook row's only source is the wiring files themselves, so a fresh harvest cannot reproduce
    grouped hooks or cache surfaces; see register-drift.yml), and carry the hand-curated
    needs/returns/group of each surviving row forward. Returns (rows, added, dropped)."""
    with open(register_path, encoding="utf-8") as f:
        committed = [json.loads(line) for line in f if line.strip()]
    fresh = {r["id"]: r for r in fresh_rows}
    out, dropped = [], []
    for old in committed:
        if old.get("repo") != repo:
            dropped.append(old["id"])   # 3b.7 B: a private row never stays in the master (and vice versa)
        elif old["type"] == "hook":
            out.append(old)
        elif old["id"] in fresh:
            new = dict(fresh[old["id"]])
            for k in HAND_CURATED:
                if k in old and old[k] not in ([], None, "") and new.get(k) in ([], None, ""):
                    new[k] = old[k]
            out.append(new)
        else:
            dropped.append(old["id"])
    have = {r["id"] for r in out}
    added = [r for i, r in fresh.items() if i not in have and r["type"] != "hook"]
    out.extend(added)
    out.sort(key=_sort_key)
    return out, [r["id"] for r in added], dropped


def write_jsonl(rows, fileobj):
    for row in rows:
        fileobj.write(json.dumps(row, sort_keys=True, ensure_ascii=False))
        fileobj.write("\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--public-root", default=REPO_ROOT_FROM_SCRIPT,
                   help="public repo root (default: this script's own repo)")
    p.add_argument("--private-root", default=DEFAULT_PRIVATE_ROOT,
                   help="personal code folder (default: the one shared/personal_code_root.py resolves)")
    p.add_argument("--personal-out", nargs="?", const="", default=None, metavar="FILE",
                   help="ALSO write the private rows to FILE (no FILE: <private-root>/register.jsonl). With "
                        "--update-register the personal file is refreshed the same safe way. Without this flag "
                        "the private rows are only counted, never written.")
    p.add_argument("--cache-root", default=None,
                   help="platform plugin cache root (default: derived from "
                        "<public-root>/.claude-plugin/plugin.json's version)")
    p.add_argument("--no-cache", action="store_true",
                   help="skip the two cache surfaces entirely (e.g. a scratch fixture run)")
    p.add_argument("--out", default=None, help="write JSONL here instead of stdout")
    p.add_argument("--update-register", default=None, metavar="REGISTER.jsonl",
                   help="refresh this committed register in place: add new tool/skill/etc. rows, refresh "
                        "existing non-hook rows, KEEP hook rows and hand-curated needs/returns/group "
                        "(use this, not --out, to register a new tool)")
    args = p.parse_args(argv)

    public_root = os.path.abspath(args.public_root)
    private_root = os.path.abspath(os.path.expanduser(args.private_root))
    if args.no_cache:
        cache_root = None
    elif args.cache_root:
        cache_root = os.path.abspath(os.path.expanduser(args.cache_root))
    else:
        cache_root = cache_root_for(public_root)

    rows = harvest_all(public_root, private_root, cache_root)
    rows, private_rows = split_rows(rows)   # 3b.7 B: the master is public-only

    # S1/K1 (2026-09-16) — carry the register-backed switch's declarations
    # forward from the COMMITTED register (never the --out path: CI harvests
    # to $RUNNER_TEMP, and reading the committed file keeps the freshness
    # byte-diff stable across a declared suspension). Expired suspensions
    # drop to active/null and are ALARMED, not silently carried — the
    # self-heal is the design.
    carried, dropped = carry_forward_switch_state(
        rows, os.path.join(public_root, "system", "register", "register.jsonl"))
    for rid, expiry in carried:
        print(f"  NOTICE — suspension carried forward (still honored until "
              f"{expiry}): {rid}", file=sys.stderr)
    for rid, expiry in dropped:
        print(f"  ⛔ ALARM — suspension EXPIRED ({expiry}) and was NOT carried "
              f"forward; row is ACTIVE again (protection re-armed): {rid}. "
              f"Re-declare with a fresh expiry in system/register/register.jsonl "
              f"if the lift is still intended.", file=sys.stderr)

    # R2 Part B (2026-09-16) — carry `protects_permissions` forward the same
    # way, from the same committed register file, so re-harvesting never
    # silently drops a permissions.deny string's declared owner.
    carried_pp = carry_forward_protects_permissions(
        rows, os.path.join(public_root, "system", "register", "register.jsonl"))
    for rid, pp in carried_pp:
        print(f"  NOTICE — protects_permissions carried forward: {rid} -> {pp}",
              file=sys.stderr)

    by_type = {}
    for row in rows:
        by_type[row["type"]] = by_type.get(row["type"], 0) + 1
    broken = sum(1 for r in rows if not r["exists"])
    summary = (
        f"harvest.py — {len(rows)} rows "
        f"(hook={by_type.get('hook', 0)} tool={by_type.get('tool', 0)} "
        f"skill={by_type.get('skill', 0)} scheduled={by_type.get('scheduled', 0)} "
        f"githook={by_type.get('githook', 0)}) "
        f"· broken (exists=false): {broken} "
        f"· public={public_root} private={private_root} cache={cache_root or '(none)'} "
        f"· personal rows: {len(private_rows)}"
    )
    personal_out = None
    if args.personal_out is not None:
        personal_out = os.path.abspath(os.path.expanduser(args.personal_out or
                                                          personal_register.personal_register_path(private_root)))

    if args.update_register:
        merged, added, dropped = merge_into_register(rows, args.update_register)
        with open(args.update_register, "w", encoding="utf-8") as f:
            write_jsonl(merged, f)
        print(f"harvest.py --update-register — {len(merged)} rows · added {len(added)} · "
              f"dropped (file gone from disk) {len(dropped)}")
        for i in added:
            print(f"  + {i}")
        for i in dropped:
            print(f"  - {i}")
        if personal_out:
            _write_personal(private_rows, personal_out, update=True)
    elif args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            write_jsonl(rows, f)
        print(summary)
        if personal_out:
            _write_personal(private_rows, personal_out, update=False)
    else:
        write_jsonl(rows, sys.stdout)
        print(summary, file=sys.stderr)
        if personal_out:
            _write_personal(private_rows, personal_out, update=False, stream=sys.stderr)
    if private_rows and not personal_out:
        print(f"  NOTE — {len(private_rows)} personal row(s) were NOT written (the master register is public-only); "
              f"add --personal-out to refresh {personal_register.personal_register_path(private_root)}",
              file=sys.stderr)


def _write_personal(private_rows, path, update, stream=None):
    """Write (or, with update=True and an existing file, safely refresh) the personal register."""
    stream = stream or sys.stdout
    if update and os.path.isfile(path):
        merged, added, dropped = merge_into_register(private_rows, path, repo="private")
    else:
        merged, added, dropped = sorted(private_rows, key=_sort_key), [r["id"] for r in private_rows], []
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        write_jsonl(merged, f)
    os.replace(tmp, path)
    print(f"harvest.py personal register — {path}: {len(merged)} rows · added {len(added)} · dropped {len(dropped)}",
          file=stream)


if __name__ == "__main__":
    main()
