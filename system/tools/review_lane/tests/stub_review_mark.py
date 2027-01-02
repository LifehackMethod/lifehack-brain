#!/usr/bin/env python3
"""stub_review_mark.py -- a TEST STAND-IN for system/parts/review_mark.py (piece a), used only by the review lane's tests.

compute_hash / covered are the CONTRACT.md §3.3 reference implementation, copied for the test only (the real
module is the one copy the lane imports in live use). The CLI `reviewed <folder>` writes no stamp: it appends
one line to the file named by $STUB_REVIEW_MARK_LOG, so a test can see whether the lane called it.
"""
import hashlib
import os
import sys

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


def compute_hash(root):
    h = hashlib.sha256(b"review_hash/v1\n")
    for p in covered(root):
        fp = os.path.join(root, p)
        if os.path.islink(fp):
            raise ValueError("symlink in covered set: " + p)
        with open(fp, "rb") as f:
            b = f.read()
        h.update(p.encode() + b"\0" + hashlib.sha256(b).hexdigest().encode() + b"\n")
    return h.hexdigest()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "reviewed":
        with open(os.environ["STUB_REVIEW_MARK_LOG"], "a", encoding="utf-8") as f:
            f.write("reviewed " + sys.argv[2] + "\n")
        sys.exit(0)
    sys.exit(2)
