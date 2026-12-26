"""STUB question stage: the fixed questions both question stubs write."""

QUESTIONS = (
    {"id": "ASK-1", "words": "no", "issue": "Where should a filed receipt live?",
     "why": "Two of the three skills read from that place.", "guess": "One folder per year.",
     "others": "One folder per shop; one flat folder.",
     "wrong": "The filing and summary skills change their read step.", "radius": 2},
    {"id": "ASK-2", "words": "yes", "issue": "May a reminder about a warranty leave the computer?",
     "why": "Anything leaving the computer is always the person's call.",
     "guess": "No: a note on the computer only.", "others": "An email draft; a calendar entry.",
     "wrong": "The warranty skill gains a sending step that needs a confirm.", "radius": 1},
    {"id": "ASK-3", "words": "no", "issue": "How often should the spending summary run?",
     "why": "It decides what the summary reads.", "guess": "Once a month.",
     "others": "Every week; only when asked.",
     "wrong": "The summary skill changes its trigger.", "radius": 1},
)


def block(q, round_number, state, issue=None):
    return "\n".join((
        f"## {q['id']} | round {round_number} | {state}",
        f"answer in words: {q['words']}",
        f"The issue: {issue or q['issue']}",
        f"Why it reached you: {q['why']}",
        f"Best guess: {q['guess']}",
        f"Other options: {q['others']}",
        f"If the guess is wrong: {q['wrong']}",
        f"Blast radius: {q['radius']}",
        f"Recommendation: {q['guess']}",
        "Load-bearing: medium",
        "",
    ))
