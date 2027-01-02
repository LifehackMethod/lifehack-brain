#!/usr/bin/env python3
"""review_mark — the review mark of a drafted skill folder: fingerprint, stamp, gate read.  [Parts]

LLM CONTEXT
  WHY:      A skill folder carries two receipts written only by code: `.stamp.json` (the review
            mark: drafted | reviewed, and which contents were reviewed) and `.review.json` (the
            review lane's verdict). A model's word never makes a folder `reviewed`; this file is
            the one place that writes `reviewed`, and only when the stored review record says pass
            for the current fingerprint AND the conformance check passes.
  SPEC:     system/templates/skill-template/CONTRACT.md §3 (receipts, review_hash), §4 (status
            transitions, promote), §5.2 (gate reason codes). Schemas beside it in schema/.
            compute_hash() is the contract's reference implementation, held here as the ONE copy
            every other piece imports (gate, conform cache, review lane, scaffolder). Never re-type it.
  USAGE:    review_mark.py hash     <folder>
            review_mark.py status   <folder>
            review_mark.py drafted  <folder> --template-version X.Y.Z --builder-version X.Y.Z --rules-version R
            review_mark.py reset    <folder>
            review_mark.py reviewed <folder>
            review_mark.py --selftest
            Every command prints one JSON object.
  EXIT:     0 ok · 1 the asked-for state was not reached (reviewed refused, hash error) · 2 usage.
  WRITES:   only <folder>/.stamp.json and one line per stamped folder in the
            stamped-folder list (LIFEHACK_STAMP_LIST, default ~/.cache/skill-stamp/stamped-folders.txt)
            [machine guess: the list's path, per CONTRACT.md §5.1]. Never writes .review.json and never edits SKILL.md:
            the `disable-model-invocation` key is retired (never add it, for any reason), and
            gate_status only warns when a SKILL.md carries it.
  FAIL_POSTURE: closed. An unreadable or schema-invalid stamp is treated as drafted and never
            auto-rewritten; a missing or failing conform check refuses promotion ("conform
            unavailable" when the CLI is not there). Watch-only: nothing here refuses a run; it
            only reports would_refuse for the gate to log.
  SIGNPOST: CONTRACT.md beside the template; tests in system/parts/tests/test_review_mark.py.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", ".."))
SCHEMA_DIR = os.path.join(PLUGIN, "system", "templates", "skill-template", "schema")
CONFORM = os.path.join(PLUGIN, "system", "tools", "conform.py")
STAMP = ".stamp.json"
REVIEW = ".review.json"

# ── review_hash: CONTRACT.md §3.3 reference implementation, verbatim ─────────────────────────
def covered(root):
    out = [p for p in ("SKILL.md", "card.json", "frame.md", "wiring.md") if os.path.lexists(os.path.join(root, p))]
    for d in ("prompts", "prompts/subagents"):
        full = os.path.join(root, d)
        if os.path.isdir(full):
            out += [d + "/" + f for f in os.listdir(full) if f.endswith(".md") and not os.path.isdir(os.path.join(full, f))]
    for dp, dns, fns in os.walk(os.path.join(root, "scripts")):
        dns[:] = [d for d in dns if not d.startswith(".") and d != "__pycache__"]
        rel = os.path.relpath(dp, root).replace(os.sep, "/")
        out += [rel + "/" + f for f in fns if not f.startswith(".") and not f.endswith(".pyc")]
    return sorted(out)


def review_hash(root):
    h = hashlib.sha256(b"review_hash/v1\n")
    for p in covered(root):
        fp = os.path.join(root, p)
        if os.path.islink(fp): raise ValueError("symlink in covered set: " + p)
        b = open(fp, "rb").read()
        h.update(p.encode() + b"\0" + hashlib.sha256(b).hexdigest().encode() + b"\n")
    return h.hexdigest()
# ── end reference implementation ──────────────────────────────────────────────────────────


def compute_hash(folder):
    """The contract's review_hash for `folder` (64 lowercase hex). Raises ValueError on a symlink."""
    return review_hash(os.path.abspath(folder))


# ── a small validator for the two receipt schemas (the schema files stay the one source) ─────
def _load_schema(name):
    with open(os.path.join(SCHEMA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


_JTYPES = {"string": str, "null": type(None), "object": dict, "integer": int, "boolean": bool}


def _check(value, schema, where="$"):
    """Errors for the keywords the stamp/review schemas use: type, enum, const, pattern,
    required, properties, additionalProperties:false, if/then. Returns a list of strings."""
    errs = []
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(isinstance(value, _JTYPES[x]) and not (x == "integer" and isinstance(value, bool)) for x in types):
            return [f"{where}: type {type(value).__name__} not in {types}"]
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{where}: {value!r} not in {schema['enum']}")
    if "const" in schema and value != schema["const"]:
        errs.append(f"{where}: {value!r} != {schema['const']!r}")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        errs.append(f"{where}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{where}: missing {k}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in value:
                if k not in props:
                    errs.append(f"{where}: extra key {k}")
        for k, sub in props.items():
            if k in value:
                errs += _check(value[k], sub, f"{where}.{k}")
        if "if" in schema and not _check(value, schema["if"], where):
            errs += _check(value, schema.get("then", {}), where)
    return errs


def _read_json(path, schema_name):
    """(obj, None) when the file exists, parses and validates; (None, reason) otherwise."""
    if not os.path.lexists(path):
        return None, "absent"
    if os.path.islink(path):
        return None, "symlink"
    try:
        with open(path, encoding="utf-8") as f:
            obj = json.load(f)
    except Exception as e:  # unreadable or not JSON
        return None, f"unreadable: {e}"
    errs = _check(obj, _load_schema(schema_name))
    if errs:
        return None, "invalid: " + "; ".join(errs)
    return obj, None


def read_stamp(folder):
    """The stamp as a dict if present and schema-valid, else None."""
    return _read_json(os.path.join(folder, STAMP), "stamp.schema.json")[0]


def read_review(folder):
    """The review record as a dict if present and schema-valid, else None."""
    return _read_json(os.path.join(folder, REVIEW), "review.schema.json")[0]


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write(path, text):
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _write_stamp(folder, stamp):
    errs = _check(stamp, _load_schema("stamp.schema.json"))
    if errs:  # never write an invalid stamp
        raise ValueError("refusing to write an invalid stamp: " + "; ".join(errs))
    _atomic_write(os.path.join(folder, STAMP), json.dumps(stamp, indent=2) + "\n")


def _stamp_list_path():
    return os.environ.get("LIFEHACK_STAMP_LIST") or os.path.expanduser("~/.cache/skill-stamp/stamped-folders.txt")


def _add_to_stamp_list(folder):
    """Record the folder on the stamped-folder list (CONTRACT.md §5.1). Best effort: a failure
    here never blocks a stamp, and is reported in the result."""
    path = _stamp_list_path()
    folder = os.path.abspath(folder)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        have = set()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                have = {ln.rstrip("\n") for ln in f}
        if folder not in have:
            with open(path, "a", encoding="utf-8") as f:
                f.write(folder + "\n")
        return None
    except OSError as e:
        return f"stamp list not updated: {e}"


def _carries_retired_key(folder):
    """True when SKILL.md's front matter holds `disable-model-invocation`, which is retired
    (CONTRACT.md §1.2). Read-only: this only feeds a warning, it never edits or refuses."""
    try:
        with open(os.path.join(folder, "SKILL.md"), "rb") as f:
            b = f.read()
    except OSError:
        return False
    m = re.match(rb"---\r?\n(.*?)^---\r?$", b, re.M | re.S)
    return bool(m and re.search(rb"^disable-model-invocation[ \t]*:", m.group(1), re.M))


def write_drafted(folder, template_version, builder_version, rules_version):
    """Write .stamp.json with status drafted. A fresh folder gets null review fields; a folder
    whose valid stamp names a last review keeps those three (the base for the review by
    difference) [machine guess: CONTRACT.md §3.1 invariant]."""
    folder = os.path.abspath(folder)
    prev = read_stamp(folder) or {}
    stamp = {
        "template_version": template_version,
        "builder_version": builder_version,
        "rules_version": rules_version,
        "status": "drafted",
        "review_id": prev.get("review_id"),
        "review_hash": prev.get("review_hash"),
        "reviewed_at": prev.get("reviewed_at"),
    }
    _write_stamp(folder, stamp)
    notes = [n for n in (_add_to_stamp_list(folder),) if n]
    return {"ok": True, "folder": folder, "stamp": stamp, "current_hash": compute_hash(folder), "notes": notes}


def _conform(folder, conform_cmd=None):
    """(rc, reason). conform_cmd is for tests only (a list); the CLI never exposes it."""
    if conform_cmd is None:
        if not os.path.isfile(CONFORM):
            return None, "conform unavailable"
        try:
            src = open(CONFORM, encoding="utf-8").read()
        except OSError:
            return None, "conform unavailable"
        if "--json" not in src:  # [machine guess] the contract's CLI (piece b) is not landed yet
            return None, "conform unavailable"
        conform_cmd = [sys.executable, CONFORM, "--json"]
    try:
        r = subprocess.run(conform_cmd + [folder], capture_output=True, text=True, timeout=300)
    except Exception as e:  # a crash counts as a fail (CONTRACT.md §5.2 row 9)
        return None, f"conform crashed: {e}"
    if r.returncode != 0:
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        return r.returncode, "conform_fail: rc=%d %s" % (r.returncode, " | ".join(tail))
    return 0, None


def gate_status(folder, conform=True, conform_cmd=None):
    """Read-only gate view (CONTRACT.md §5.2). would_refuse names the FIRST failing reason code.
    The conform check (row 9) runs only when rows 1-8 pass; pass conform=False to skip it (then
    row 9 is reported as unchecked, never as a pass). `warnings` never changes would_refuse or
    reason."""
    folder = os.path.abspath(folder)
    res = {"folder": folder, "stamped": False, "status": "drafted", "hash_match": False,
           "review_ok": False, "would_refuse": True, "reason": None, "current_hash": None, "warnings": []}
    if _carries_retired_key(folder):
        res["warnings"].append("SKILL.md front matter carries disable-model-invocation: the key is "
                               "retired; delete that line (CONTRACT.md §1.2)")
    try:
        cur = compute_hash(folder)
        res["current_hash"] = cur
    except (ValueError, OSError) as e:
        res["reason"] = f"hash_error: {e}"
        return res
    stamp_path = os.path.join(folder, STAMP)
    stamp, sreason = _read_json(stamp_path, "stamp.schema.json")
    res["stamped"] = os.path.lexists(stamp_path)
    review, _ = _read_json(os.path.join(folder, REVIEW), "review.schema.json")
    res["review_ok"] = bool(review and review["verdict"] == "pass" and review["review_hash"] == cur)
    if stamp:
        res["hash_match"] = stamp["review_hash"] == cur
        # a mismatch means the folder counts as drafted, whatever the file says
        res["status"] = stamp["status"] if res["hash_match"] else "drafted"

    def refuse(code):
        res["reason"] = code
        return res

    if not res["stamped"]:
        return refuse("no_stamp")
    if stamp is None:
        return refuse("stamp_unreadable")
    if stamp["status"] != "reviewed":
        return refuse("not_reviewed")
    if not res["hash_match"]:
        return refuse("hash_mismatch")
    if review is None:
        return refuse("no_review_record")
    if review["verdict"] != "pass":
        return refuse("review_not_pass")
    if review["review_hash"] != stamp["review_hash"]:
        return refuse("review_other_hash")
    if review["review_id"] != stamp["review_id"]:
        return refuse("review_id_mismatch")
    if not conform:
        res["reason"] = "conform_unchecked"
        return res
    rc, why = _conform(folder, conform_cmd)
    if rc != 0:
        return refuse("conform_fail" + (f" ({why})" if why else ""))
    res["would_refuse"] = False
    return res


def reset_if_changed(folder):
    """A valid stamp that says reviewed but no longer matches the folder's hash is rewritten to
    drafted (review fields kept as the base for the difference review). An
    unreadable stamp is never rewritten. True only when a reset was written."""
    folder = os.path.abspath(folder)
    stamp = read_stamp(folder)
    if not stamp or stamp["status"] != "reviewed":
        return False
    try:
        cur = compute_hash(folder)
    except (ValueError, OSError):
        cur = None
    if cur is not None and stamp["review_hash"] == cur:
        return False
    stamp["status"] = "drafted"
    _write_stamp(folder, stamp)
    return True


def mark_reviewed(folder, conform_cmd=None):
    """Promote drafted -> reviewed, only when all five hold (CONTRACT.md §4): a valid
    .review.json, verdict pass, its hash == the current hash, conform exits 0, a valid stamp.
    Never from a model's say-so: every condition is read from disk by code right now."""
    folder = os.path.abspath(folder)
    out = {"ok": False, "folder": folder, "status": None, "reason": None, "current_hash": None}
    reset_if_changed(folder)
    stamp, sreason = _read_json(os.path.join(folder, STAMP), "stamp.schema.json")
    if stamp is None:
        out["reason"] = f"stamp {sreason}"
        return out
    out["status"] = stamp["status"]
    try:
        cur = compute_hash(folder)
    except (ValueError, OSError) as e:
        out["reason"] = f"hash_error: {e}"
        return out
    out["current_hash"] = cur
    if stamp["status"] == "reviewed":  # still matching after reset_if_changed
        out.update(ok=True, reason="already reviewed")
        return out
    review, rreason = _read_json(os.path.join(folder, REVIEW), "review.schema.json")
    if review is None:
        out["reason"] = f"review record {rreason}"
        return out
    if review["verdict"] != "pass":
        out["reason"] = "review_not_pass"
        return out
    if review["review_hash"] != cur:
        out["reason"] = "review_other_hash"
        return out
    rc, why = _conform(folder, conform_cmd)
    if rc != 0:
        out["reason"] = why or "conform_fail"
        return out
    stamp.update(status="reviewed", review_id=review["review_id"], review_hash=cur, reviewed_at=_now())
    _write_stamp(folder, stamp)
    _add_to_stamp_list(folder)
    out.update(ok=True, status="reviewed", reason=None, stamp=stamp)
    return out


# ── self-test (run_selftests.sh gate): both sides, in a throwaway folder ─────────────────────
def selftest():
    import shutil
    print("review_mark --selftest")
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("  [PASS] " if cond else "  [FAIL] ") + name)
        ok = ok and cond

    tmp = tempfile.mkdtemp(prefix="review-mark-selftest-")
    os.environ["LIFEHACK_STAMP_LIST"] = os.path.join(tmp, "list.txt")
    try:
        f = os.path.join(tmp, "demo")
        os.makedirs(os.path.join(f, "prompts"))
        open(os.path.join(f, "SKILL.md"), "w", encoding="utf-8").write("---\nname: demo\n---\n# Demo\n")
        open(os.path.join(f, "frame.md"), "w", encoding="utf-8").write("## Desired outcome\nx\n")
        h0 = compute_hash(f)
        write_drafted(f, "1.0.0", "1.0.0", "r1")
        check("drafted stamp written and valid", (read_stamp(f) or {}).get("status") == "drafted")
        check("stamping leaves the covered files untouched", compute_hash(f) == h0)
        check("a drafted folder would be refused (not_reviewed)", gate_status(f, conform=False)["reason"] == "not_reviewed")
        json.dump({"review_id": "2027-01-01-demo-r1", "review_hash": h0, "verdict": "pass",
                   "lane": "full", "reviewed_at": "2027-01-01T00:00:00Z"}, open(os.path.join(f, REVIEW), "w", encoding="utf-8"))
        r = mark_reviewed(f, conform_cmd=[sys.executable, "-c", "import sys; sys.exit(0)"])
        check("promote with pass record + passing conform -> reviewed", r["ok"] and r["status"] == "reviewed")
        check("reviewed folder passes the gate", not gate_status(f, conform_cmd=[sys.executable, "-c", "pass"])["would_refuse"])
        open(os.path.join(f, "prompts", "x.md"), "w", encoding="utf-8").write("edit\n")
        check("an edit after review -> hash mismatch, would refuse", gate_status(f, conform=False)["reason"] == "hash_mismatch")
        check("reset_if_changed rewrites to drafted", reset_if_changed(f) and read_stamp(f)["status"] == "drafted")
        r = mark_reviewed(f, conform_cmd=[sys.executable, "-c", "pass"])
        check("old review record cannot promote the edited folder", not r["ok"] and r["reason"] == "review_other_hash")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("review_mark selftest: " + ("ALL PASS" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv):
    if argv[1:2] == ["--selftest"]:
        return selftest()
    import argparse
    ap = argparse.ArgumentParser(prog="review_mark.py")
    ap.add_argument("cmd", choices=["hash", "status", "drafted", "reset", "reviewed"])
    ap.add_argument("folder")
    ap.add_argument("--template-version")
    ap.add_argument("--builder-version")
    ap.add_argument("--rules-version")
    a = ap.parse_args(argv[1:])
    folder = os.path.abspath(a.folder)
    if not os.path.isdir(folder):
        print(json.dumps({"ok": False, "reason": f"not a folder: {folder}"}))
        return 2
    try:
        if a.cmd == "hash":
            out = {"ok": True, "folder": folder, "review_hash": compute_hash(folder), "covered": covered(folder)}
        elif a.cmd == "status":
            out = gate_status(folder)
        elif a.cmd == "drafted":
            if not (a.template_version and a.builder_version and a.rules_version):
                print(json.dumps({"ok": False, "reason": "drafted needs --template-version, --builder-version, --rules-version"}))
                return 2
            out = write_drafted(folder, a.template_version, a.builder_version, a.rules_version)
        elif a.cmd == "reset":
            out = {"ok": True, "folder": folder, "reset": reset_if_changed(folder)}
        else:
            out = mark_reviewed(folder)
    except ValueError as e:
        print(json.dumps({"ok": False, "folder": folder, "reason": str(e)}))
        return 1
    print(json.dumps(out, indent=2))
    if a.cmd == "reviewed":
        return 0 if out.get("ok") else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
