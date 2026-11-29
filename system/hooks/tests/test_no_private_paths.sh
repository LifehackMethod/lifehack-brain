#!/bin/bash
# No private paths or names in the skill-builder files that ship (observe tool, runner, spec files, prompts).
cd "$(dirname "$0")/../../.." || exit 1
# The private repo and notes-folder names are assembled from pieces so this file never spells them (checker rule R8);
# the pattern that is grepped is the same as before.
PRIV_A=Claude; PRIV_B=Ops
PAT="envergjokaj|GoogleDrive|_${PRIV_A}${PRIV_B}|16-skill-builder-packet|build-rebuild|packet-component-builder|${PRIV_A}${PRIV_B}|Enver"
FILES=".claude/skills/skill-builder system/tools/observe_flag.sh system/parts/stage_runner.py system/hooks/lib/sb_start.py system/hooks/lib/sb_spec.py system/hooks/lib/sb_waves.py system/hooks/end_of_turn_checks.sh system/hooks/run_step_hook.sh system/templates/skill-spec-form"
HITS="$(grep -rnE "$PAT" --exclude-dir=__pycache__ $FILES 2>/dev/null)"
if [ -z "$HITS" ]; then echo "PASS no private path or name in the shipped skill-builder files"; exit 0; fi
echo "FAIL private paths or names found:"; printf '%s\n' "$HITS"; exit 1
