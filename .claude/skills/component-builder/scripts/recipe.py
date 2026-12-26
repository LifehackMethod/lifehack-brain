#!/usr/bin/env python3
"""Load the recipe folder: the one place that says how a design run and each helper launch are held.

API:  load(recipe_dir=None) -> dict       get(role, recipe_dir=None) -> {"tier", "agent_type"}
CLI:  python3 recipe.py get <role> [--recipe-dir DIR]     (prints JSON)

The folder is, in order: the argument, the COMPONENT_BUILDER_RECIPE environment variable, ../recipe
beside this script. Its CURRENT file names the version folder in use (recipe.json and MANIFEST).

A tier is small, medium or large, never a model id. The caller turns the tier into a model and names
it on every spawn, because an agent type's own model line may differ from the recipe's tier.
Anything missing or unknown is refused (exit 2); nothing is defaulted.
"""
import json
import os
import re
import sys

ENV = "COMPONENT_BUILDER_RECIPE"
TIERS = ("small", "medium", "large")
ROLES = (
    "reuse-searcher", "claims-reader", "cold-reader", "recheck", "joints-meaning",
    "side-by-side", "decisions-check", "rulebook-check", "slice-check", "handover-note-reader",
)
# Roles that only find and report. Every other role judges what it reads.
RETRIEVAL_ROLES = ("reuse-searcher",)
# Agent types with no Edit or Write tool.
READ_ONLY_AGENT_TYPES = (
    "Explore", "lifehack-brain:worker", "lifehack-brain:archivist", "lifehack-brain:ingest-reader",
    "lifehack-brain:ingest-conclusions", "lifehack-brain:ingest-tagger",
)
SLICE_REREVIEW = ("none", "full")
TOP_KEYS = ("version", "roles", "retry_count", "slice_rereview", "haiku_pinned_types")
ROLE_KEYS = ("tier", "agent_type")


class RecipeError(Exception):
    """A refused recipe. The message says why, what to do instead and the spec line."""


def _refuse(why, instead, spec):
    raise RecipeError(f"REFUSED: {why}. What to do instead: {instead}. Spec line: {spec}.")


def _read(path, spec):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError) as err:
        _refuse(f"missing value: {path} cannot be read ({type(err).__name__})",
                "restore the file, or point CURRENT at a complete version folder", spec)


def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            _refuse(f"unknown key: '{key}' is written twice", "keep one of the two", "SK1 3.1")
        seen[key] = value
    return seen


def _check_keys(table, wanted, where, spec):
    if not isinstance(table, dict):
        _refuse(f"missing value: {where} is not a table of names and values", "write it as a JSON object", spec)
    for key in table:
        if key not in wanted:
            _refuse(f"unknown key '{key}' in {where}",
                    f"remove it; the keys read there are {', '.join(wanted)}", spec)
    for key in wanted:
        if table.get(key) is None or table.get(key) == "":
            _refuse(f"missing value: '{key}' in {where}", f"give '{key}' a value; nothing is defaulted", spec)


def _check_role(name, entry, haiku_pinned):
    spec = "SK1 3.1, 5.1 and 7.2 (each launch passes its tier and agent type)"
    _check_keys(entry, ROLE_KEYS, f"role '{name}'", spec)
    if entry["tier"] not in TIERS:
        _refuse(f"role '{name}' has tier '{entry['tier']}', which is not a tier",
                f"write one of {', '.join(TIERS)}, never a model id", spec)
    if entry["agent_type"] not in READ_ONLY_AGENT_TYPES:
        _refuse(f"role '{name}' reads, and agent type '{entry['agent_type']}' is not a read-only type",
                f"use one of {', '.join(READ_ONLY_AGENT_TYPES)}", spec)
    if name not in RETRIEVAL_ROLES and entry["agent_type"] in haiku_pinned:
        _refuse(f"role '{name}' judges what it reads, and agent type '{entry['agent_type']}' is Haiku-pinned",
                "use a read-only type that is not Haiku-pinned, such as Explore", spec)


def _manifest(path, version):
    spec = "SK1 3.1 (a version carries its tag and its must-run steps)"
    lines = [line.strip() for line in _read(path, spec).splitlines() if line.strip()]
    if not lines or lines[0] != f"version: {version}":
        _refuse(f"missing value: the first line of {path} is not 'version: {version}'",
                "make the MANIFEST tag match the version folder", spec)
    steps = []
    for line in lines[1:]:
        if not line.startswith("must-run:") or not line[len("must-run:"):].strip():
            _refuse(f"unknown key in {path}: '{line}'", "write each step as 'must-run: <step> | <what>'", spec)
        steps.append(line[len("must-run:"):].strip())
    if not steps:
        _refuse(f"missing value: {path} lists no must-run step", "list the steps that must run", spec)
    return steps


def load(recipe_dir=None):
    """Return the version named by CURRENT, fully checked, with its must-run steps under 'must_run'."""
    root = recipe_dir or os.environ.get(ENV) or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), os.pardir, "recipe")
    root = os.path.abspath(root)
    version = _read(os.path.join(root, "CURRENT"), "SK1 3.1 (one version is in use)").strip()
    if not re.fullmatch(r"v[0-9]+", version):
        _refuse(f"missing value: CURRENT says '{version}', which is not a version tag",
                "write one tag such as v0", "SK1 3.1 (one version is in use)")
    folder = os.path.join(root, version)
    text = _read(os.path.join(folder, "recipe.json"), "SK1 3.1 (values come from the recipe)")
    try:
        data = json.loads(text, object_pairs_hook=_no_duplicates)
    except ValueError as err:
        _refuse(f"missing value: recipe.json in {folder} is not valid JSON ({err})",
                "fix the file", "SK1 3.1 (values come from the recipe)")
    _check_keys(data, TOP_KEYS, "recipe.json", "SK2 2.3 and 'Missing inputs and dead helpers'")
    if data["version"] != version:
        _refuse(f"missing value: recipe.json is tagged '{data['version']}' but sits in {version}",
                "make the tag match the folder", "SK1 3.1 (one version is in use)")
    pinned = data["haiku_pinned_types"]
    if not isinstance(pinned, list) or not pinned or not all(isinstance(t, str) and t for t in pinned):
        _refuse("missing value: haiku_pinned_types is not a list of agent types",
                "list every agent type whose own model line is Haiku", "SK1 3.1, 5.1 and 7.2")
    roles = data["roles"]
    if not isinstance(roles, dict):
        _refuse("missing value: 'roles' is not a table", "write it as a JSON object", "SK1 3.1")
    for name in roles:
        if name not in ROLES:
            _refuse(f"unknown role '{name}' in recipe.json", f"use one of {', '.join(ROLES)}",
                    "SK1 and SK2 prompt tables")
    for name in ROLES:
        if name not in roles:
            _refuse(f"missing value: role '{name}' has no entry", "add its tier and agent type",
                    "SK1 and SK2 prompt tables")
        _check_role(name, roles[name], pinned)
    retries = data["retry_count"]
    if type(retries) is not int or retries < 0:
        _refuse(f"missing value: retry_count '{retries}' is not a whole number of 0 or more",
                "write a count such as 1", "SK2 'Missing inputs and dead helpers'")
    if data["slice_rereview"] not in SLICE_REREVIEW:
        _refuse(f"missing value: slice_rereview '{data['slice_rereview']}' is not a known choice",
                f"write one of {', '.join(SLICE_REREVIEW)}", "SK2 2.3")
    data["must_run"] = _manifest(os.path.join(folder, "MANIFEST"), version)
    return data


def get(role, recipe_dir=None):
    """Return {"tier", "agent_type"} for one launch role."""
    roles = load(recipe_dir)["roles"]
    if role not in roles:
        _refuse(f"unknown role '{role}'", f"ask for one of {', '.join(ROLES)}", "SK1 and SK2 prompt tables")
    return dict(roles[role])


def main(argv):
    recipe_dir = None
    if len(argv) == 4 and argv[2] == "--recipe-dir":
        recipe_dir, argv = argv[3], argv[:2]
    if len(argv) != 2 or argv[0] != "get":
        print("REFUSED: wrong command. What to do instead: python3 recipe.py get <role> [--recipe-dir DIR]. "
              "Spec line: SK1 3.1.", file=sys.stderr)
        return 2
    try:
        print(json.dumps(get(argv[1], recipe_dir)))
    except RecipeError as err:
        print(err, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
