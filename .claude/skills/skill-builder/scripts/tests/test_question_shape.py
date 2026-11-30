"""Every question shape shown in a live skill-builder prompt or template is `1. **q**`
(number first, bold after), never `**1. q**`. The step-start screens learn the shape
from the step prompts, so they must show it too."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SKILL = ROOT / ".claude" / "skills" / "skill-builder"
BOLD_WRAPPED = re.compile(r"\*\*\d+\.\s")
QUOTED_BOLD_Q = re.compile(r'"\*\*<')
HOUSE = re.compile(r"`\d+\. \*\*")


def live_files():
    files = [SKILL / "SKILL.md"]
    files += sorted((SKILL / "prompts").rglob("*.md"))
    files += sorted((SKILL / "references").rglob("*.md"))
    files += sorted((ROOT / "system" / "templates" / "skill-spec-form").rglob("*.md"))
    return files


class QuestionShape(unittest.TestCase):
    def test_no_bold_wrapped_number_example(self):
        bad = []
        for f in live_files():
            for n, line in enumerate(f.read_text().splitlines(), 1):
                if (BOLD_WRAPPED.search(line) or (QUOTED_BOLD_Q.search(line) and "Needs you" in line)) and "never `**" not in line and "Never put the bold" not in line:
                    bad.append(f"{f.relative_to(ROOT)}:{n}")
        self.assertEqual(bad, [])

    def test_step_prompts_show_house_shape(self):
        for i in range(1, 6):
            f = next((SKILL / "prompts").glob(f"step-{i}-*.md"))
            self.assertRegex(f.read_text(), HOUSE, f.name)


if __name__ == "__main__":
    unittest.main()
