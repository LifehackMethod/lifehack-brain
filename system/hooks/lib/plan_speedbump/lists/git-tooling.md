# Recipe: git-tooling

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A git guard or signpost reads the current checkout instead of what the command will act on
   Plan check: Cases include a push naming another branch and a chained checkout -b then commit; output must name the refspec and branch the command targets.

2. [HIGH] A once-only speed-bump marker is keyed wrong, so it denies forever, re-fires, or silences other windows
   Plan check: Plan states the marker key (session + repo + target) and tests: retry passes, double registration, second window and different push each still stop once.

3. [MEDIUM] Linked worktrees or second clones are misidentified, so the wrong repo's rules apply
   Plan check: Repo identity comes from git common dir or remote, and tests run from a main clone, a linked worktree and a second clone.

4. [MEDIUM] A git guard or its own text carries a copy of a branch name, folder path or who-may-merge rule, which goes stale or stops working at a merge
   Plan check: Plan lists each branch, path and role the tool assumes, reads it from config or git or points at the ruling, and tests each repo separately.

