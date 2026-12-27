# Recipe: skill

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Private names, persona or personal paths left in a shipped skill
   Plan check: For a shipped skill the plan runs the No Private Desks check and a grep test over SKILL.md, prompts, scripts and comments

2. [HIGH] The copy that runs is not the one edited (installed plugin, second copy, uncommitted live edit)
   Plan check: Plan names the loaded path and repo (git remote -v), the launch flags used to test, and ends with a commit of explicit paths

3. [MEDIUM] Paths, command syntax and pointers around a skill go stale after a move or rule change
   Plan check: Plan lists a repo-wide search for every renamed or removed name before and after, with the expected after-count of zero

