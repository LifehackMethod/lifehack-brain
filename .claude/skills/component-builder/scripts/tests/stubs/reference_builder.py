#!/usr/bin/env python3
"""STUB reference builder: writes reference.md, stamped with the newest entry of feedback.md.

    python3 reference_builder.py --design DIR
"""
import os
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402


def main():
    args = common.start("STUB reference builder", "1.8")
    path = os.path.join(args.design, "feedback.md")
    lines = common.read(path, "1.8").splitlines() if os.path.exists(path) else []
    newest = next((line.strip() for line in reversed(lines) if line.strip()), "none")
    common.stub(args.design, "reference.md", f"newest entry: {newest}\nrulings gathered: none (stub)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
