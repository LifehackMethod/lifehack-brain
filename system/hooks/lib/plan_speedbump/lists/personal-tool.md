# Recipe: personal-tool

## Traps past builds of this kind repeated, and what the plan must show

1. [MEDIUM] The tool gives a confident verdict or number from stale, missing or partial data
   Plan check: Plan gives every input a freshness limit and a couldn't-tell result, with planted missing, old, stuck and NaN inputs that never read OK.

2. [MEDIUM] The tool's row in the person's own register is malformed or points at a scratch or deleted path
   Plan check: Plan ends with the register row at its final path, then runs the generator; code checks the row parses and the path exists.

3. [MEDIUM] Finished tool is left uncommitted, unpushed or on a feature branch, so later windows cannot find or trust it
   Plan check: Plan's last step names the folder, commits in the personal code folder's own repo, asks the person for the push, and reads the file back from the remote after it.

