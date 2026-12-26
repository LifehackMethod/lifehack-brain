#!/usr/bin/env python3
"""STUB result checker: writes checks.md with a PASS. It checks nothing.

    python3 result_checker.py --design DIR
"""
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402


def main():
    args = common.start("STUB result checker", "7.4")
    common.stub(args.design, "checks.md", "checks run: none (stub)\nVERDICT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
