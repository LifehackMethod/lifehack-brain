#!/usr/bin/env python3
"""finish_check — step 6 of /component-builder: the drafted family checked by code before it is handed on.

LLM CONTEXT
  WHY:      The builder cannot call a family finished on its own word ("the builder cannot finish on a failure";
            no build is called finished while any item is unfinished). Code runs the shared engine's family
            check (conform.py --json on every part, the parent frame, every finding's fate line, every job's line,
            the desk shape's files) and, in a migration, proves from intake's own records that every open finding
            came in with a fate (matched by review AND id, so two reports' K1 are two findings), every job intake
            copied has the person's keep-or-on-demand answer, and the desk shape was drafted. Each job's on/off
            state is read NOW from the job lists through the engine's `job-state`, with the --personal-code intake
            recorded in jobs-seen.json (never from intake's copy, a comment or a fixed sentence); an on-demand answer
            on a running job is written as a switch-off PROPOSED, pending the person's yes. FAIL CLOSED: a job whose
            state job-state could not read is "state not read", the verdict is FAIL, and nothing is proposed for it. It never writes a job list: switching a job is the person's act.
  USAGE:    finish_check.py --out OUT --code-word WORD
            OUT is the step's output file as the runner names it (`<run folder>/out/conform.md`); DIR, the run
            folder, is two levels above it. The family is DIR/family/, drafted by the engine from DIR/decisions.json.
            A migration is what DIR/out/open.md says ("Desk migration:"); then DIR/findings-seen.json and
            DIR/jobs-seen.json (intake's records) must exist.
  WRITES:   OUT, opening with `VERDICT: PASS` or `VERDICT: FAIL` (the card's forbid check holds the step on a FAIL),
            then `## Conform`, `## Family checks`, `## Findings fates`.
  EXIT:     0 written (either verdict) · 2 usage.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
ENGINE = os.path.join(PLUGIN, "system", "parts", "drafting", "draft.py")


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="the step's output file, as the runner names it ({{OUT}})")
    ap.add_argument("--code-word", required=True)
    a = ap.parse_args(argv)
    out_file = os.path.abspath(a.out)
    wd = os.path.dirname(os.path.dirname(out_file))
    fam = os.path.join(wd, "family")
    fails = []
    conform_lines, family_lines, fate_lines = [], [], []
    if not os.path.isdir(fam):
        fails.append("no drafted family at %s" % fam)
        res, rc = {"parts": {}, "family_faults": []}, None
    else:
        q = subprocess.run([sys.executable, ENGINE, "check", fam], capture_output=True, text=True, timeout=900)
        rc = q.returncode
        try:
            res = json.loads(q.stdout)
        except ValueError:
            res = {"parts": {}, "family_faults": ["the engine's check gave no verdict: %s" % (q.stderr or q.stdout)[-300:]]}
        if (rc != 0 or not res.get("pass")) and not res.get("family_faults") and all(v.get("pass") for v in res.get("parts", {}).values()):
            fails.append("the engine's family check did not pass (exit %s) without naming why" % rc)
    for n, v in sorted(res.get("parts", {}).items()):
        if v.get("pass"):
            conform_lines.append("- %s: PASS (%d warnings)" % (n, v.get("warnings", 0)))
        else:
            fails.append("%s fails conform" % n)
            conform_lines.append("- %s: FAIL: %s" % (n, "; ".join("%s %s" % (f.get("id"), f.get("detail", "")) for f in v.get("failures", []))[:600]))
    for f in res.get("family_faults", []):
        fails.append(f)
        family_lines.append("- FAULT: %s" % f)
    fj = os.path.join(fam, "family.json")
    dj = os.path.join(wd, "decisions.json")
    if os.path.isfile(fj) and os.path.isfile(dj) and open(fj, "rb").read() != open(dj, "rb").read():
        fails.append("family/family.json is not the current decisions.json: the family is stale; move it aside and redraft")
        family_lines.append("- FAULT: the drafted family was made from an older decision set than decisions.json")
    if not family_lines and rc == 0:
        family_lines.append("- the engine's family check passed (exit 0): parent frame present, every part points up to it, "
                            "every finding and job in the decision set has its line.")
    famset = load(fj, {}) or {}

    opened = ""
    try:
        opened = open(os.path.join(wd, "out", "open.md"), encoding="utf-8").read()
    except OSError:
        pass
    migration = "Desk migration:" in opened
    seen_p = os.path.join(wd, "findings-seen.json")
    if migration or os.path.isfile(seen_p):
        seen_doc = load(seen_p)
        if seen_doc is None:
            fails.append("a desk migration with no readable findings-seen.json (intake's record)")
            fate_lines.append("- FAULT: findings-seen.json is missing or unreadable at %s" % seen_p)
            seen = []
        else:
            seen = [(x.get("review_id") or x.get("source"), x.get("id")) for x in seen_doc.get("findings", [])]
        fated = {(x.get("source"), x.get("id")): x.get("fate") for x in famset.get("findings") or []}
        lost = [k for k in seen if k not in fated]
        for src, i in lost:
            fails.append("finding %s (%s) has no fate" % (i, src))
            fate_lines.append("- %s (%s): NO FATE (seen at intake, missing from the decision set)" % (i, src))
        fate_lines.insert(0, "- %d findings seen at intake; %d came in with a fate; %d without (matched by review and id)."
                          % (len(seen), len(seen) - len(lost), len(lost)))
    else:
        fate_lines.append("- None: a new family carries no review findings in (out/open.md names no desk migration).")
    if migration:
        if not isinstance(famset.get("desk"), dict):
            fails.append("a desk migration with no desk shape in the decision set")
            family_lines.append("- FAULT: no desk shape (purpose, the card, open loops) in the decision set of a desk migration")
        jobs_doc = load(os.path.join(wd, "jobs-seen.json"))
        if jobs_doc is None:
            fails.append("a desk migration with no readable jobs-seen.json (intake's record)")
            family_lines.append("- FAULT: jobs-seen.json is missing or unreadable")
        else:
            answered = {j.get("name"): j.get("answer") for j in famset.get("jobs") or []}
            names = [j.get("name") for j in jobs_doc.get("jobs", []) if j.get("name")]
            live = {}
            if names:
                pc = jobs_doc.get("personal_code")   # the --personal-code intake read with: the same lists, read again now
                q = subprocess.run([sys.executable, ENGINE, "job-state"] + names + (["--personal-code", pc] if pc else []),
                                   capture_output=True, text=True, timeout=120)
                try:
                    live = {x["name"]: x for x in json.loads(q.stdout)["jobs"]}
                except (ValueError, KeyError, TypeError):
                    fails.append("the job lists could not be read for each job's state now")
                    family_lines.append("- FAULT: the engine's job-state gave no answer: %s" % (q.stderr or q.stdout)[-300:])
            for j in jobs_doc.get("jobs", []):
                name = j.get("name")
                if name not in answered:
                    fails.append("job %s has no answer" % name)
                    family_lines.append("- job %s: NO ANSWER (copied at intake; keep or on-demand is the person's, and its routine is drafted)" % name)
                    continue
                st = live.get(name)
                if not st or st.get("on") is None:   # FAIL CLOSED: never a state from intake's copy, never a proposal from a guess
                    why = st["line"] if st else "the engine's job-state said nothing about it"
                    fails.append("job %s: state not read" % name)
                    family_lines.append("- job %s: %s; %s. No switch proposal is made from a state that was not read."
                                        % (name, answered[name], why))
                    continue
                line = "- job %s: %s; %s." % (name, answered[name], st["line"])
                if answered[name] == "on-demand" and st["on"] is True:
                    line += (" PROPOSED, pending his yes: switch %s off (its enabled column to `no`). Until he does it "
                             "himself it keeps running; this skill never switches a job on or off." % name)
                family_lines.append(line)
    text = "\n".join(["VERDICT: %s" % ("FAIL" if fails else "PASS"), "",
                      "## Conform", ""] + (conform_lines or ["- no parts checked"]) +
                     ["", "## Family checks", ""] + (family_lines or ["- none run"]) + ["", "## Findings fates", ""] + fate_lines +
                     ["", "Code word: %s" % a.code_word, ""])
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(json.dumps({"verdict": "FAIL" if fails else "PASS", "fails": fails}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
