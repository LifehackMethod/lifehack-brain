#!/usr/bin/env python3
"""STUB settled-line and seed guard: writes guard.md with a PASS. It compares nothing.

    python3 settled_guard.py --design DIR
"""
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402


def main():
    args = common.start("STUB settled-line guard", "1.8")
    common.stub(args.design, "guard.md", "settled lines compared: none (stub)\nVERDICT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
