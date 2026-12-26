#!/usr/bin/env python3
"""STUB round regeneration: rewrites the waiting questions after an answered round.

    python3 sk3_regen.py --design DIR --answers FILE

FILE holds lines "<question id>: <their words>" (the form the held-items check reads); other lines
are ignored. An answered question is marked SETTLED. The third question, while it waits, is marked
CHANGED (so both page readers must read it again); any other waiting one STILL OPEN. An answer
other than "yes" goes to redraft-list.md.
"""
import re
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402
import sk3_data  # noqa: E402


def main():
    args = common.start("STUB round regeneration", "4.3", answers=True)
    common.read(f"{args.design}/questions.md", "4.3")
    answers = dict(re.findall(r"^\s*(?:[-*]\s+)?(ASK-[0-9]+)\s*:\s*(.*\S)\s*$",
                              common.read(args.answers, "4.3"), re.M))
    if not answers:
        common.fail(f"{args.answers} holds no line '<question id>: <their words>'",
                    "write their answers in that form first", "4.3")
    blocks, redraft, waiting = [], [], 0
    for i, q in enumerate(sk3_data.QUESTIONS):
        if q["id"] in answers:
            blocks.append(sk3_data.block(q, i // 2 + 1, "SETTLED"))
            if answers[q["id"]].lower() != "yes":
                redraft.append(f"- {q['id']} | {q['guess']} | {answers[q['id']]} | {q['radius']} lines")
            continue
        changed = q["id"] == "ASK-3"
        blocks.append(sk3_data.block(q, waiting // 2 + 2, "CHANGED" if changed else "STILL OPEN",
                                     q["issue"] + " (rewritten after your answers)" if changed else None))
        waiting += 1
    common.stub(args.design, "questions.md", "\n".join(blocks))
    common.stub(args.design, "redraft-list.md", "\n".join(redraft))
    return 0


if __name__ == "__main__":
    sys.exit(main())
