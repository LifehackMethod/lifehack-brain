#!/usr/bin/env python3
"""intake — step 1 of /component-builder: the mode, the baseline, and the old material, read by code.

LLM CONTEXT
  WHY:      Before the person says a word about the top, code records what exists, so nothing the builder
            later changes can be judged against a memory. New family: nothing exists, nothing to record.
            Desk migration: the baseline comes FIRST (one real run of today's skill with the person, and
            their own "what's wrong with it today", written before anything changes); the old skills are
            read through the shared converter into this run's folder (never edited in place); each job's
            row is copied whole, as it stands; every open review finding is recorded WITH ITS TEXT, keyed by
            (review_id, id), so code can later prove each one came in with a fate and the drafter writes
            each fate with the finding in view.
  FINDS:    The old skills: the copies that LOAD, i.e. `<desk>-*` folders holding a SKILL.md in each skill
            root (the user skills folder `~/.claude/skills` and the personal code folder's `.claude/skills`;
            `--skill-root` replaces that list). A copy under `<personal code>/desks/<desk>/drafts/` is a PRIOR
            DRAFT: listed and labelled, never converted as the old skill. Any other SKILL.md under
            `<personal code>/desks/<desk>/` is listed as "does not load". `--old-skill` adds a folder.
            The review reports: for every old skill and prior draft, `<notes>/<review lane store>/<name>/`
            (the store the review lane files into, `system/tools/review_lane/common.py` REVIEWS_REL), plus
            each `--findings` file. A prior draft's `.review.json` must name a report that is found.
            The jobs: rows in the ```jobs blocks of the lists the engine's `job_lists()` names (the plugin's
            `system/jobs.md`, and the personal jobs.md: `--personal-code DIR`/jobs.md when given, else found through
            `shared/jobs_manifest.py`; the same resolver job-state uses, and jobs-seen.json records the
            --personal-code so finish_check reads the same lists), whole rows with the comment lines above them, named
            by `--job` or starting `<desk>-`. Each row's on/off is the engine's `live_job_state()`; a list that cannot
            be read, or a state not read, is an INTAKE FAULT, never a guess.
  FINDING SHAPES (the review lane's real ones):
            a council page or a filed review: `- K<n> · HIGH|MEDIUM|LOW · …` lines under `## KEPT`;
            a reader report or merged-findings.md: `### F<n>` or `### <reader> F<n>` blocks with `- Severity:`.
            Cross-checks: a filed review's `- kept: HIGH a, MEDIUM b, LOW c` header and the lane's own
            `kept_grades()` must equal what was parsed; merged-findings' "N from" header must equal the blocks
            parsed; a file that exists and yields zero ids is a fault, never "0 open findings".
  USAGE:    intake.py --out OUT --mode new --family NAME --code-word WORD
            intake.py --out OUT --mode migrate --desk NAME [--old-skill DIR ...] [--job NAME ...]
                      [--findings FILE ...] [--baseline FILE] [--no-review-reports WHY]
                      [--converter-model off|small|medium|large] [--notes DIR] [--personal-code DIR]
                      [--skill-root DIR ...] [--timeout SECONDS] --code-word WORD
  WRITES:   OUT (the step's output file the runner named, `<run folder>/out/open.md`); DIR below is the run
            folder, two levels above OUT. In migrate mode also DIR/old/<skill>/ (the converter's copy),
            DIR/old/<skill>.convert-log/ (its loss log), DIR/old/<skill>.intake.json (what intake recorded
            about that conversion, re-reported on a rerun), DIR/findings-seen.json and DIR/jobs-seen.json.
            Both .json files are MERGED on a rerun: an entry seen before is never dropped. Reads everything
            else; edits nothing.
  EXIT:     0 written, clean · 1 written with INTAKE FAULT lines (each named in OUT and on stderr; the card's
            forbid check holds the step) · 2 usage · 3 written, held only by BASELINE MISSING.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SHARED = os.path.join(PLUGIN, "shared")
LANE = os.path.join(PLUGIN, "system", "tools", "review_lane")
CONVERT = os.path.join(PLUGIN, "system", "tools", "converter", "convert.py")
LOSS = os.path.join(PLUGIN, "system", "tools", "converter", "loss_check.py")
ENGINE_DIR = os.path.join(PLUGIN, "system", "parts", "drafting")   # draft.py: job_lists(), the ONE job-list resolver

FAULT = "INTAKE FAULT"
KEPT_LINE = re.compile(r"^\s*-\s*(K\d+)\s*[·|]\s*(HIGH|MEDIUM|LOW)\s*[·|]\s*(.*)$")
READER_HEAD = re.compile(r"^###\s+(?:([A-Za-z][A-Za-z0-9]*)\s+)?(F\d+[a-z]?)\b")
REVIEW_HEAD = re.compile(r"^# Review (\S+)\s*$", re.M)
RUN_DIR_HEAD = re.compile(r"^- run dir: (.+?)\s*$", re.M)
KEPT_COUNTS = re.compile(r"^- kept: HIGH (\d+), MEDIUM (\d+), LOW (\d+)", re.M)
MERGED_COUNT = re.compile(r"^# Merged findings: (\d+) from", re.M)


for _p in (SHARED, LANE, ENGINE_DIR):   # the shared readers import their siblings by bare name, so all stay on the path
    if _p not in sys.path:
        sys.path.append(_p)


def _import(folder, name):
    return __import__(name)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def sha(path):
    h = hashlib.sha256()
    if os.path.isdir(path):
        for dp, dns, fns in sorted(os.walk(path)):
            dns[:] = sorted(d for d in dns if not d.startswith(".") and d != "__pycache__")
            for f in sorted(fns):
                if f.startswith(".") or f.endswith(".pyc"):
                    continue
                p = os.path.join(dp, f)
                h.update(os.path.relpath(p, path).encode() + b"\0")
                with open(p, "rb") as fh:
                    h.update(hashlib.sha256(fh.read()).digest())
    else:
        with open(path, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


# ── where things are (never guessed: a helper answers, or it is a named fault) ───────────────────
def notes_root(override):
    if override:
        return os.path.abspath(override) if os.path.isdir(override) else None
    q = subprocess.run([sys.executable, os.path.join(SHARED, "brain_root.py"), "--quiet"], capture_output=True, text=True,
                       timeout=30)
    p = (q.stdout.strip().splitlines() or [""])[0]
    return p if q.returncode == 0 and p and os.path.isdir(p) else None


def personal_root(override):
    if override:
        return os.path.abspath(override) if os.path.isdir(override) else None
    try:
        src, path = _import(SHARED, "personal_code_root").resolve_personal_code_root()
        return path if src in ("pointer", "default") and path and os.path.isdir(path) else None
    except Exception:
        return None


def reviews_rel():
    """The review lane's store, from its own common.py (one copy of the path, never re-typed here)."""
    return _import(LANE, "common").REVIEWS_REL


def find_skills(desk, extra, skill_roots, pcr):
    """-> (entries, faults). entry: {name, path, role: old | prior-draft | not-loaded, where}."""
    entries, faults = [], []
    for root, label in skill_roots:
        for p in sorted(glob.glob(os.path.join(root, desk + "-*", "SKILL.md")) + glob.glob(os.path.join(root, desk, "SKILL.md"))):
            entries.append({"name": os.path.basename(os.path.dirname(p)), "path": os.path.realpath(os.path.dirname(p)),
                            "role": "old", "where": "loads: %s" % label})
    if pcr:
        drafts = os.path.realpath(os.path.join(pcr, "desks", desk, "drafts"))
        for p in sorted(glob.glob(os.path.join(pcr, "desks", desk, "**", "SKILL.md"), recursive=True)):
            d = os.path.realpath(os.path.dirname(p))
            if d.startswith(drafts + os.sep):
                entries.append({"name": os.path.basename(d), "path": d, "role": "prior-draft",
                                "where": "a prior draft (desks/%s/drafts/), read as a prior draft only, never as the old skill" % desk})
            else:
                entries.append({"name": os.path.basename(d), "path": d, "role": "not-loaded",
                                "where": "inside desks/%s/ but in no skills folder that loads; listed, not converted" % desk})
    for e in extra:
        d = os.path.realpath(os.path.expanduser(e))
        if not os.path.isfile(os.path.join(d, "SKILL.md")):
            faults.append("--old-skill %s has no SKILL.md" % e)
            continue
        if any(x["path"] == d for x in entries):
            continue
        if "%sdrafts%s" % (os.sep, os.sep) in d + os.sep:
            entries.append({"name": os.path.basename(d), "path": d, "role": "prior-draft",
                            "where": "named with --old-skill, but it sits in a drafts/ folder: read as a prior draft only"})
        else:
            entries.append({"name": os.path.basename(d), "path": d, "role": "old", "where": "named with --old-skill"})
    out, seen = [], set()
    for e in entries:
        if e["path"] not in seen:
            seen.add(e["path"])
            out.append(e)
    olds = [e for e in out if e["role"] == "old"]
    for n in sorted({e["name"] for e in olds}):
        same = [e["path"] for e in olds if e["name"] == n]
        if len(same) > 1:
            faults.append("name clash: old skill %s is found in %d places (%s); say which one loads before converting"
                          % (n, len(same), "; ".join(same)))
    return out, faults


# ── findings: the review lane's real shapes ───────────────────────────────────────────────────────
def _section(text, heading):
    m = re.search(r"^## %s\s*$(.*?)(?=^## |\Z)" % re.escape(heading), text, re.M | re.S)
    return m


def parse_report(path, review_id):
    """-> (findings, checks, faults). Each finding keeps its full text, grade and source line."""
    text = read(path)
    findings, faults, checks = [], [], []
    lines = text.splitlines()
    kept = _section(text, "KEPT")
    if kept:
        start = text[:kept.start(1)].count("\n")
        for i, ln in enumerate(kept.group(1).splitlines()):
            m = KEPT_LINE.match(ln)
            if m:
                parts = [x.strip() for x in m.group(3).split("·")]
                findings.append({"review_id": review_id, "id": m.group(1), "grade": m.group(2), "kind": "kept",
                                 "changes_meaning": parts[0].replace("changes meaning", "").strip() if parts else "",
                                 "where": parts[1] if len(parts) > 1 else "", "rule": parts[2] if len(parts) > 2 else "",
                                 "text": ln.strip(), "report": os.path.abspath(path), "line": start + i + 1})
        grades = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for f in findings:
            grades[f["grade"]] += 1
        lane_counts, _has = _import(LANE, "common").kept_grades(text)
        if lane_counts != grades:
            faults.append("%s: parsed %s but the review lane's own count is %s" % (path, grades, lane_counts))
        hc = KEPT_COUNTS.search(text)
        if hc:
            want = dict(zip(("HIGH", "MEDIUM", "LOW"), (int(x) for x in hc.groups())))
            if want != grades:
                faults.append("%s: parsed %s but its header says kept %s" % (path, grades, want))
            else:
                checks.append("matches its header (HIGH %d, MEDIUM %d, LOW %d)" % (want["HIGH"], want["MEDIUM"], want["LOW"]))
    else:
        reader_default = os.path.basename(path).split("-")[0]
        i = 0
        while i < len(lines):
            m = READER_HEAD.match(lines[i])
            if not m:
                i += 1
                continue
            j = i + 1
            while j < len(lines) and not lines[j].startswith("#"):
                j += 1
            body = "\n".join(lines[i:j]).strip()
            sev = re.search(r"^- *\**Severity\**:\s*(HIGH|MEDIUM|LOW)", body, re.M | re.I)
            where = re.search(r"^- *\**(?:Folder|Scope)\** *\(([^)]*)\)", body, re.M)
            fid = "%s %s" % (m.group(1) or reader_default, m.group(2))
            findings.append({"review_id": review_id, "id": fid, "grade": sev.group(1).upper() if sev else "",
                             "kind": "reader", "changes_meaning": "", "where": where.group(1) if where else "",
                             "rule": "", "text": body, "report": os.path.abspath(path), "line": i + 1})
            i = j
        mc = MERGED_COUNT.search(text)
        if mc:
            if int(mc.group(1)) != len(findings):
                faults.append("%s: parsed %d reader findings but its header says %s" % (path, len(findings), mc.group(1)))
            else:
                checks.append("matches its header (%s findings)" % mc.group(1))
    keys = [f["id"] for f in findings]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        faults.append("%s: the same id appears twice inside one report (%s); ids must be unique per report" % (path, ", ".join(dup)))
    if not findings and text.strip():
        faults.append("%s: the file exists and is not empty, but no finding was read from it (neither `- K<n> · <grade> ·` "
                      "lines under `## KEPT` nor `### F<n>` blocks): a shape this intake does not read, never '0 open findings'" % path)
    return findings, checks, faults


def review_id_of(path, run_dirs):
    """A filed review names itself (`# Review <id>`); a council page in a filed review's run dir is that review."""
    head = REVIEW_HEAD.search(read(path)[:2000])
    if head:
        return head.group(1)
    rid = run_dirs.get(os.path.realpath(os.path.dirname(path)))
    if rid:
        return rid
    return "%s/%s" % (os.path.basename(os.path.dirname(os.path.abspath(path))), os.path.basename(path))


def merge_json(path, field, key, new, now):
    """Append-safe merge: every entry seen before stays; a re-read entry is refreshed; nothing is dropped."""
    old = []
    if os.path.isfile(path):
        try:
            old = json.load(open(path, encoding="utf-8")).get(field, [])
        except (OSError, ValueError):
            old = None
    if old is None:
        return None
    by = {key(e): e for e in old}
    order = [key(e) for e in old]
    for e in new:
        k = key(e)
        first = by.get(k, {}).get("first_seen", now)
        by[k] = dict(e, first_seen=first, last_read=now)
        if k not in order:
            order.append(k)
    return [by[k] for k in order]


# ── jobs: whole rows, through the shared reader ───────────────────────────────────────────────────
def find_jobs(desk, names, personal_code=None):
    """Whole rows, with the comment lines above them, from the lists the engine's job_lists() names (the ONE resolver
    job-state uses too, so intake and finish read the same lists). Each row's on/off is the engine's live_job_state()
    for it, never a parse of our own. Returns (rows, missing, errors): errors = lists that could not be read."""
    eng = _import(ENGINE_DIR, "draft")
    lists, errors, jm = eng.job_lists(personal_code)
    rows = []
    want = set(names)
    for m in lists:
        if not os.path.isfile(m):
            continue
        text = read(m)
        block = set(jm.jobs_block_lines(text))
        comment = []
        for n, ln in enumerate(text.splitlines(), 1):
            if ln not in block:
                comment = []
                continue
            if ln.lstrip().startswith("#"):
                comment.append(ln)
                continue
            name = jm._row_name(ln)
            if not name:
                comment = []
                continue
            if name in want or name == desk or name.startswith(desk + "-"):
                rows.append({"name": name, "manifest": m, "line": n, "row": ln,
                             "comment": "\n".join(c for c in comment if c.strip("# "))})
            comment = []
    for r in rows:
        st = eng.live_job_state(r["name"], personal_code)
        r.update(enabled=st["enabled"], on=st["on"], state_line=eng.job_state_line(st))
    missing = sorted(j for j in want if not any(r["name"] == j for r in rows))
    return rows, missing, errors


# ── the run ───────────────────────────────────────────────────────────────────────────────────────
def migrate(a, wd, now, L, faults):
    notes = notes_root(a.notes)
    pcr = personal_root(a.personal_code)
    if not notes:
        faults.append("the notes folder is not set (shared/brain_root.py said nothing): review reports cannot be found")
    if not pcr:
        faults.append("the personal code folder is not resolved (shared/personal_code_root.py): old skills, prior drafts "
                      "and personal job rows cannot be found")
    roots = [(os.path.abspath(r), "named with --skill-root") for r in a.skill_root] if a.skill_root else (
        [(os.path.expanduser("~/.claude/skills"), "the user skills folder, every window")] +
        ([(os.path.join(pcr, ".claude", "skills"), "the personal code folder's skills, windows opened there")] if pcr else []))

    # the desk, through the desk list
    try:
        dl = _import(SHARED, "desk_list")
        desks, derr = dl.load_desks()
        row = [d for d in desks if str(d.get("desk_id") or "").strip() == a.desk]
        if derr:
            faults.append("the desk list cannot be read: %s" % derr)
        elif not row:
            faults.append("desk %s is not on the desk list (%s): a migration moves a desk that exists"
                          % (a.desk, dl.resolve_desk_list() or "no desk list found"))
        else:
            for k in ("purpose_path", "open_loops_path"):
                if row[0].get(k):
                    L.append("- desk %s, %s: %s (%s)" % (a.desk, k.replace("_path", ""), os.path.join(notes or "<notes>", row[0][k]),
                             "the listen stop reads it as its starting guess" if k == "purpose_path" else "read as input, never edited"))
    except Exception as e:   # the reader never raises by contract; this is belt and braces, named
        faults.append("the desk list reader failed: %s" % e)

    skills, sf = find_skills(a.desk, a.old_skill, roots, pcr)
    faults += sf
    olds = [s for s in skills if s["role"] == "old"]
    if not olds:
        faults.append("no old skill found for desk %s (looked for %s-* in %s); name one with --old-skill"
                      % (a.desk, a.desk, ", ".join(r for r, _ in roots)))
    for s in skills:
        L.append("- %s %s: %s (%s)" % ({"old": "OLD SKILL", "prior-draft": "PRIOR DRAFT", "not-loaded": "NOT LOADED"}[s["role"]],
                                       s["name"], s["path"], s["where"]))

    # conversions (a rerun re-reports from the record; it never says "left as it was")
    clashed = {n for n in (s["name"] for s in olds) if sum(1 for x in olds if x["name"] == n) > 1}
    for s in olds:
        name, src = s["name"], s["path"]
        if name in clashed:
            L.append("- %s: NOT converted from %s: the name clash above must be settled first" % (name, src))
            continue
        out = os.path.join(wd, "old", name)
        log = os.path.join(wd, "old", name + ".convert-log")
        rec_p = os.path.join(wd, "old", name + ".intake.json")
        src_sha = sha(src)
        if os.path.exists(out):
            try:
                rec = json.load(open(rec_p, encoding="utf-8"))
            except (OSError, ValueError):
                faults.append("%s: a converted copy is in the run folder (%s) but no record of its conversion (%s)" % (name, out, rec_p))
                continue
            if rec.get("source_sha256") != src_sha:
                faults.append("%s: the old skill changed since it was converted in this run (sha256 %s then, %s now)"
                              % (name, rec.get("source_sha256"), src_sha))
            L.append("- %s: source %s sha256 %s; converted earlier in this run at %s to %s (convert rc %s); loss check: %s"
                     % (name, src, rec.get("source_sha256"), rec.get("converted_at"), out, rec.get("convert_rc"), rec.get("loss_verdict")))
        else:
            try:
                q = subprocess.run([sys.executable, CONVERT, "--skill", src, "--out", out, "--log-dir", log,
                                    "--model", a.converter_model, "--no-birth"], capture_output=True, text=True, timeout=a.timeout)
                lq = subprocess.run([sys.executable, LOSS, "--skill", src, "--out", out, "--ledger", os.path.join(log, "ledger.jsonl"),
                                     "--log-dir", log], capture_output=True, text=True, timeout=a.timeout)
                rec = {"source": src, "source_sha256": src_sha, "converted_at": now, "convert_rc": q.returncode,
                       "convert_err": (q.stderr or "")[-400:], "loss_rc": lq.returncode,
                       "loss_verdict": (lq.stdout.strip().splitlines() or ["(no output)"])[-1]}
            except subprocess.TimeoutExpired as e:
                rec = {"source": src, "source_sha256": src_sha, "converted_at": now, "convert_rc": "timeout",
                       "loss_rc": "timeout", "loss_verdict": "STALLED after %ss: %s" % (a.timeout, " ".join(e.cmd[:2]))}
            os.makedirs(os.path.dirname(rec_p), exist_ok=True)
            with open(rec_p, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1)
            L.append("- %s: source %s sha256 %s; converted to %s (convert rc %s); loss check: %s"
                     % (name, src, src_sha, out, rec["convert_rc"], rec["loss_verdict"]))
        if rec.get("convert_rc") != 0:
            faults.append("%s: the converter failed (rc %s): %s" % (name, rec.get("convert_rc"), rec.get("convert_err", "")[-200:]))
        if not str(rec.get("loss_verdict", "")).startswith("verdict=PASS"):
            faults.append("%s: the loss check did not pass: %s" % (name, rec.get("loss_verdict")))

    # review reports: found by code from each skill's review record, plus any named
    reports, notes_l = [], []
    run_dirs = {}
    store = os.path.join(notes, reviews_rel()) if notes else None
    names = sorted({s["name"] for s in skills if s["role"] in ("old", "prior-draft")})
    for n in names:
        d = os.path.join(store, n) if store else None
        found = sorted(p for p in glob.glob(os.path.join(d, "*.md")) if re.match(r"^\d{4}-\d{2}-\d{2}-%s-r\d+\.md$" % re.escape(n), os.path.basename(p))) if d else []
        for p in found:
            m = RUN_DIR_HEAD.search(read(p)[:3000])
            if m:
                run_dirs[os.path.realpath(m.group(1))] = os.path.basename(p)[:-3]
        reports += [(p, "found by code in the review store for %s" % n) for p in found]
        if not found:
            notes_l.append("- no review report found for %s (looked in %s)" % (n, d or "the review store: notes folder not set"))
    for s in skills:
        rj = os.path.join(s["path"], ".review.json")
        if s["role"] in ("old", "prior-draft") and os.path.isfile(rj):
            try:
                rid = json.load(open(rj, encoding="utf-8")).get("review_id")
            except (OSError, ValueError):
                rid = None
            if not rid or not any(os.path.basename(p)[:-3] == rid for p, _ in reports):
                faults.append("%s's review record (%s) names review %s, but that report was not found in the review store"
                              % (s["name"], rj, rid))
    for f in a.findings:
        if not os.path.isfile(f):
            faults.append("findings file %s: NOT FOUND" % f)
            continue
        if not any(os.path.realpath(f) == os.path.realpath(p) for p, _ in reports):
            reports.append((f, "named with --findings"))
    L += notes_l
    if not reports:
        if a.no_review_reports:
            L.append("- NO REVIEW REPORTS, and the person said why: %s" % a.no_review_reports)
        else:
            faults.append("no review report was found for any old skill of desk %s and none was named: a migration carries "
                          "every open finding in, so zero reports is never a silent pass (name one with --findings, or say why "
                          "there is none with --no-review-reports)" % a.desk)

    seen, keys = [], set()
    for p, how in reports:
        rid = review_id_of(p, run_dirs)
        fs, checks, ff = parse_report(p, rid)
        faults += ff
        fresh = [f for f in fs if (f["review_id"], f["id"]) not in keys]
        keys |= {(f["review_id"], f["id"]) for f in fs}
        seen += fresh
        g = {k: sum(1 for f in fs if f["grade"] == k) for k in ("HIGH", "MEDIUM", "LOW")}
        L.append("- review report %s (review %s, %s; sha256 %s): %d findings read (HIGH %d, MEDIUM %d, LOW %d)%s%s" % (
            os.path.abspath(p), rid, how, sha(p), len(fs), g["HIGH"], g["MEDIUM"], g["LOW"],
            ("; " + "; ".join(checks)) if checks else "",
            ("; %d already read from the same review" % (len(fs) - len(fresh))) if len(fresh) != len(fs) else ""))
    fpath = os.path.join(wd, "findings-seen.json")
    merged = merge_json(fpath, "findings", lambda e: (e["review_id"], e["id"]), seen, now)
    if merged is None:
        faults.append("findings-seen.json from an earlier pass is unreadable (%s); it was left as it is, not overwritten" % fpath)
        merged = seen
    else:
        with open(fpath, "w", encoding="utf-8") as fh:
            json.dump({"recorded_at": now, "key": "review_id + id", "findings": merged}, fh, indent=1, ensure_ascii=False)
    kept_earlier = len(merged) - len(keys)
    kinds = {k: sum(1 for f in merged if f.get("kind") == k) for k in ("kept", "reader")}
    L.append("- %d open findings in all, keyed by review and id (%d kept by a council, %d raw reader findings; %d read in this "
             "pass%s); each must come into the family with a fate (fixed, or carried with a reason). Their full text is in "
             "findings-seen.json." % (len(merged), kinds["kept"], kinds["reader"], len(seen),
                                      ("; %d kept from an earlier pass" % kept_earlier) if kept_earlier else ""))

    # jobs
    pc_used = os.path.abspath(a.personal_code) if a.personal_code else None
    try:
        rows, missing, jerrs = find_jobs(a.desk, a.job, pc_used)
    except Exception as e:
        jerrs, rows, missing = ["%s: %s" % (type(e).__name__, e)], [], []
    for e in jerrs:
        faults.append("the job lists could not be read (every job's state is NOT READ): %s" % e)
    for r in rows:
        if r["on"] is None:
            faults.append("job %s: %s" % (r["name"], r["state_line"]))
        L.append("- job %s: %s (a comment above the row is history, not the state), whole row as it stands (%s line %d): "
                 "`%s`" % (r["name"], r["state_line"], r["manifest"], r["line"], r["row"].replace("`", "'")))
    for j in missing:
        faults.append("job %s: no row found in the jobs blocks of the plugin's or the personal jobs.md" % j)
    if not rows and not missing:
        L.append("- no job rows name desk %s (looked for %s-* in the plugin's and the personal jobs.md)" % (a.desk, a.desk))
    jpath = os.path.join(wd, "jobs-seen.json")
    jm = merge_json(jpath, "jobs", lambda e: e["name"], rows, now)
    if jm is None:
        faults.append("jobs-seen.json from an earlier pass is unreadable (%s); left as it is" % jpath)
    else:
        with open(jpath, "w", encoding="utf-8") as fh:
            json.dump({"recorded_at": now, "personal_code": pc_used, "jobs": jm}, fh, indent=1, ensure_ascii=False)
        L.append("- %d jobs in all; each needs the person's keep-or-on-demand answer and its routine drafted (the rows "
                 "themselves stay as they are)." % len(jm))
    return olds, [s for s in skills if s["role"] == "prior-draft"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="the step's output file, as the runner names it ({{OUT}})")
    ap.add_argument("--mode", required=True, choices=["new", "migrate"])
    ap.add_argument("--family")
    ap.add_argument("--desk")
    ap.add_argument("--old-skill", action="append", default=[])
    ap.add_argument("--job", action="append", default=[])
    ap.add_argument("--findings", action="append", default=[])
    ap.add_argument("--baseline")
    ap.add_argument("--no-review-reports", help="why this desk has no review report (a stated reason, never a blank)")
    ap.add_argument("--converter-model", default="medium", choices=["off", "small", "medium", "large"])
    ap.add_argument("--notes", help="the notes folder (default: shared/brain_root.py)")
    ap.add_argument("--personal-code", help="the personal code folder (default: shared/personal_code_root.py)")
    ap.add_argument("--skill-root", action="append", default=[], help="a skills folder that loads (replaces the default list)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds before a converter or loss-check call is named stalled")
    ap.add_argument("--code-word", required=True)
    a = ap.parse_args(argv)
    out_file = os.path.abspath(a.out)
    wd = os.path.dirname(os.path.dirname(out_file))   # the run folder: <run folder>/out/open.md
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    faults, held = [], False
    L = ["## Mode", ""]
    if a.mode == "new":
        if not a.family:
            print("intake: --mode new needs --family", file=sys.stderr)
            return 2
        L += ["New family: %s. Recorded by code at %s." % (a.family, now), "",
              "## Baseline", "", "Not needed: a new family changes nothing that already exists.", "",
              "## Old material read", "", "None: nothing exists yet for this family."]
    else:
        if not a.desk:
            print("intake: --mode migrate needs --desk", file=sys.stderr)
            return 2
        body = []
        olds, priors = migrate(a, wd, now, body, faults)
        L += ["Desk migration: %s. Recorded by code at %s, before anything changes." % (a.desk, now),
              "Found: %s as the old skill%s%s." % (
                  ", ".join("%s (%s)" % (s["name"], s["path"]) for s in olds) or "NO old skill",
                  "" if len(olds) == 1 else "s",
                  ("; prior draft%s, not the old skill: %s" % ("" if len(priors) == 1 else "s",
                                                             ", ".join("%s (%s)" % (s["name"], s["path"]) for s in priors))) if priors else ""),
              "", "## Baseline", ""]
        if a.baseline and os.path.isfile(a.baseline):
            L += ["Baseline record: %s (sha256 %s, %d bytes). Code checked only that this file exists; what it holds is "
                  "the person's to confirm." % (os.path.abspath(a.baseline), sha(a.baseline), os.path.getsize(a.baseline))]
        else:
            held = True
            L += ["BASELINE MISSING: no baseline record was given%s. Before anything else: one real run of today's skill with "
                  "the person, recorded, plus their own words on what is wrong with it today. This step does not pass until "
                  "it exists (rerun intake with --baseline FILE)." % ((" (" + a.baseline + " does not exist)") if a.baseline else "")]
        L += ["", "## Old material read", ""] + body
        if faults:
            L += [""] + ["%s: %s" % (FAULT, f) for f in faults]
    L += ["", "Code word: %s" % a.code_word, ""]
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    for f in faults:
        print("%s: %s" % (FAULT, f), file=sys.stderr)
    rc = 1 if faults else (3 if held else 0)
    print(json.dumps({"ok": rc == 0, "mode": a.mode, "out": out_file, "faults": len(faults), "baseline_missing": held}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
