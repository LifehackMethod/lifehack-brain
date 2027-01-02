#!/usr/bin/env python3
"""loss_check.py: prove a conversion lost nothing. Pure code; no model.

LLM CONTEXT
  WHY:          K-SCOPE G7 / K40: every condition in the source skill must come out of a conversion with
                a logged outcome: kept, moved to X, or dropped because Y. A drop is allowed only when the
                converter declared it with a reason (those drops are confirmed later in the desk's top
                conversation). Anything else is LOST and fails the check. It reads the SOURCE and the
                OUTPUT itself; the converter's ledger is trusted for one thing only, the reason for a
                declared drop. A claim "moved to X" is re-checked against X.
  CONDITIONS:   (1) every non-blank line of the source SKILL.md (front matter included) and of a given
                skill-spec, except `---` rules and code-fence markers; (2) every other source file, as a
                whole (by content hash); (3) every tool the source names (a .py/.sh/.js/.mjs file, a
                backticked /slash-command, a subagent_type): it must appear in the output's wiring.md
                `## Tools` section (K30, "covers tools lines").
  MATCHING:     a line is found when its normalised text (markdown markers, emphasis and backticks
                removed, whitespace collapsed, lower case) is a substring of a normalised output file.
  USAGE:        loss_check.py --out <drafted-folder> [--skill <source-folder>] [--spec <spec.md>]
                              [--ledger <ledger.jsonl>] [--log-dir <dir>]
  OUTPUT:       <log-dir>/loss-log.jsonl (one row per condition) and loss-log.md; last stdout line:
                `verdict=PASS|FAIL conditions=N kept=a moved=b dropped=c lost=d tools_missing=e`.
  EXIT:         0 PASS · 1 FAIL (a lost condition or an undeclared tool) · 4 could not read.
"""
import argparse
import hashlib
import json
import os
import re
import sys

TOOL_RE = re.compile(r"([\w.-]+\.(?:py|sh|mjs|js))\b")
SLASH_RE = re.compile(r"`(/[a-z][a-z0-9-]+)`")
SUBAGENT_RE = re.compile(r"subagent_type:\s*`?([\w:.-]+)`?")


def norm(line):
    t = line.strip()
    prev = None
    while prev != t:
        prev = t
        t = re.sub(r"^(#{1,6}\s+|>\s?|[-*+]\s+|\d+[.)]\s+)", "", t).strip()
    t = re.sub(r"<!--.*?-->", " ", t)
    t = t.replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", t).strip().lower()


def is_condition(line):
    s = line.strip()
    if not s or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", s) or s.startswith("```"):
        return False
    return bool(norm(line))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def walk(root):
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".") and d != "__pycache__"]
        for fn in fns:
            if fn.startswith(".") or fn.endswith(".pyc"):
                continue
            yield os.path.relpath(os.path.join(dp, fn), root)


def tools_section(wiring_text):
    m = re.search(r"^## Tools\s*$(.*?)(?=^## |\Z)", wiring_text, re.M | re.S)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--skill")
    ap.add_argument("--spec")
    ap.add_argument("--ledger")
    ap.add_argument("--log-dir")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if not os.path.isdir(out) or not (a.skill or a.spec):
        print("loss_check: need --out <folder> and --skill and/or --spec", file=sys.stderr)
        print("verdict=ERROR could not read")
        return 4
    log_dir = os.path.abspath(a.log_dir or out.rstrip("/") + ".convert-log")
    os.makedirs(log_dir, exist_ok=True)

    # the output, read independently
    out_norm, out_hash, out_raw = {}, {}, {}
    for rel in walk(out):
        p = os.path.join(out, rel)
        out_hash.setdefault(sha(p), []).append(rel)
        try:
            raw = open(p, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        out_raw[rel] = raw
        out_norm[rel] = " " + " ".join(norm(l) for l in raw.split("\n") if norm(l)) + " "

    # declared drops from the converter's ledger (the only thing taken from it) + its claims
    drops, claims = {}, {}
    if a.ledger:
        try:
            for ln in open(a.ledger, encoding="utf-8"):
                if not ln.strip():
                    continue
                r = json.loads(ln)
                key = (r.get("src"), r.get("line"))
                if r.get("outcome") == "dropped" and (r.get("why") or "").strip():
                    drops[key] = r["why"].strip()
                elif r.get("outcome") == "placed":
                    claims[key] = r.get("to")
        except (OSError, ValueError) as e:
            print(f"loss_check: ledger unreadable: {e}", file=sys.stderr)
            print("verdict=ERROR could not read")
            return 4

    # the source, read independently
    conds = []   # (src, line, text)
    tool_names = []
    text_sources = []
    if a.skill:
        src_root = os.path.abspath(a.skill)
        if not os.path.isfile(os.path.join(src_root, "SKILL.md")):
            print(f"loss_check: no SKILL.md in {src_root}", file=sys.stderr)
            print("verdict=ERROR could not read")
            return 4
        text_sources.append(("SKILL.md", os.path.join(src_root, "SKILL.md")))
        for rel in sorted(walk(src_root)):
            if rel != "SKILL.md":
                conds.append((rel, None, None))
    if a.spec:
        text_sources.append(("SPEC:" + os.path.basename(a.spec), a.spec))
    for src, path in text_sources:
        for i, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
            if is_condition(line):
                conds.append((src, i, line))
            for rx in (TOOL_RE, SLASH_RE, SUBAGENT_RE):
                for m in rx.finditer(line):
                    if m.group(1) not in [t for t, _ in tool_names]:
                        tool_names.append((m.group(1), f"{src}:{i}"))

    rows, counts = [], {"kept": 0, "moved": 0, "dropped": 0, "lost": 0}
    src_root = os.path.abspath(a.skill) if a.skill else None
    for src, line, text in conds:
        row = {"src": src, "line": line}
        if line is None:   # a whole file
            found = out_hash.get(sha(os.path.join(src_root, src)), [])
            row["text"] = "(whole file)"
        else:
            n = norm(text)
            found = [rel for rel, body in out_norm.items() if n in body]
            row["text"] = text.strip()[:200]
        claim = claims.get((src, line))
        if found:
            same = src if line is None else ("SKILL.md" if src == "SKILL.md" else None)
            if same and same in found:
                row["outcome"], row["where"] = "kept", same
                counts["kept"] += 1
            else:
                where = claim if claim in found else sorted(found)[0]
                row["outcome"], row["where"] = "moved", where
                counts["moved"] += 1
            if claim and claim not in found:
                row["claim_mismatch"] = f"ledger said {claim}; found in {sorted(found)}"
        elif (src, line) in drops:
            row["outcome"], row["why"] = "dropped", drops[(src, line)]
            row["confirm"] = "to be confirmed in the desk's top conversation"
            counts["dropped"] += 1
        else:
            row["outcome"] = "LOST"
            if claim:
                row["claim_mismatch"] = f"ledger said {claim}; not found anywhere in the output"
            counts["lost"] += 1
        rows.append(row)

    wiring_tools = tools_section(out_raw.get("wiring.md", ""))
    tools_missing = []
    for t, where in tool_names:
        ok = t in wiring_tools
        rows.append({"src": where, "line": None, "text": f"tool {t}", "outcome": "tool declared" if ok else "TOOL MISSING",
                     "where": "wiring.md ## Tools" if ok else None})
        if not ok:
            tools_missing.append(t)

    verdict = "PASS" if counts["lost"] == 0 and not tools_missing else "FAIL"
    summary = (f"verdict={verdict} conditions={len(conds)} kept={counts['kept']} moved={counts['moved']} "
               f"dropped={counts['dropped']} lost={counts['lost']} tools={len(tool_names)} tools_missing={len(tools_missing)}")
    with open(os.path.join(log_dir, "loss-log.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    md = [f"# Loss log", "", f"- source: {a.skill or ''} {a.spec or ''}".rstrip(), f"- output: {out}", f"- {summary}", ""]
    for title, pick in (("LOST (fail)", lambda r: r["outcome"] == "LOST"),
                        ("Tools missing from wiring.md ## Tools (fail)", lambda r: r["outcome"] == "TOOL MISSING"),
                        ("Dropped, with the converter's reason (confirm in the desk's top conversation)", lambda r: r["outcome"] == "dropped"),
                        ("Ledger claims that did not match (warning)", lambda r: "claim_mismatch" in r),
                        ("Moved", lambda r: r["outcome"] == "moved"),
                        ("Kept", lambda r: r["outcome"] == "kept")):
        sel = [r for r in rows if pick(r)]
        md.append(f"## {title}: {len(sel)}")
        for r in sel:
            loc = f"{r['src']}:{r['line']}" if r["line"] else r["src"]
            extra = r.get("why") or r.get("claim_mismatch") or r.get("where") or ""
            md.append(f"- {loc} · {r['text'][:120]} · {extra}")
        md.append("")
    with open(os.path.join(log_dir, "loss-log.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    for r in rows:
        if r["outcome"] in ("LOST", "TOOL MISSING"):
            loc = f"{r['src']}:{r['line']}" if r["line"] else r["src"]
            print(f"{r['outcome']} {loc} {r['text'][:120]}")
    print(f"log: {os.path.join(log_dir, 'loss-log.md')}")
    print(summary)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
