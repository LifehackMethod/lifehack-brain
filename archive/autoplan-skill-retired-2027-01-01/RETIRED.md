# /autoplan retired 2027-01-01 on Enver's word

His words: "You can actually retire [autoplan] on the plugin too", after "The only auto plan we're currently working from as a scratch pad is that markdown file" (~/Desktop/autoplan-v2-scope.v2-2026-12-28.md, his design for autoplan v2: best thinking, not canon).

Moved word for word from `.claude/skills/autoplan/`; nothing inside was edited. Undo: `git mv archive/autoplan-skill-retired-2027-01-01 .claude/skills/autoplan` (and remove this file).

Still pointing at /autoplan, to be repointed when the v2 planner exists (left as they are on purpose):
- `.claude/skills/skill-builder/SKILL.md` (lines 58, 83), `BUILD-NOTES.md`, `routing-eval.md`: skill-builder hands off to /autoplan.
- `system/tools/checkin/board_check.py` (25, 330): suggests "run /autoplan".
- `system/tools/plan_lint.py` (250-259, 338): checks a local autoplan install and defaults --skill-dir to the old path.
- `system/templates/tool-spec.md`, `system/templates/skill-spec-form/skill-spec.md`, `system/sops/plan-sharpening-sop.md`, `system/register/register.jsonl` (row for autoplan).
- Canon (this project never edits canon; for the canon-files lane): v2-architecture-vision.md, circulatory-system-sop.md, canonical-principles-sop.md, data-layout.md, helpers-and-model-routing-sop.md, manual.md, components/skill-builder.md, and their .history files.
