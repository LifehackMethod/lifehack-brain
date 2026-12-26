#!/usr/bin/env python3
"""STUB question stage: writes questions.md (two a round), decided.md and to-him-ids.md.

    python3 sk3_questions.py --design DIR
"""
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402
import sk3_data  # noqa: E402


def main():
    args = common.start("STUB question stage", "1.4")
    blocks = [sk3_data.block(q, i // 2 + 1, "STILL OPEN") for i, q in enumerate(sk3_data.QUESTIONS)]
    common.stub(args.design, "questions.md", "\n".join(blocks))
    common.stub(args.design, "decided.md",
                "- top level | Each skill keeps its own short log. | settled by: stub precedent\n"
                "- middle level | Filing runs before the summary. | settled by: stub step order")
    common.stub(args.design, "to-him-ids.md", "\n".join(q["id"] for q in sk3_data.QUESTIONS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
