# Recipe: shared-tool

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A shared file is removed, moved or left unshipped while callers still use it
   Plan check: Any remove, move or rename of a shared file or function has a consumer list from a search of every repo and prompt file that can call it (plugin, personal code, skills), each caller repointed, and a done check that the old name has zero live hits and every listed path exists.

2. [HIGH] The tool finds its library, repo or data root from where the session or checkout happens to sit (cwd, $PWD, or a linked worktree that lacks the gitignored pointer), so it reads the wrong one or denies everything
   Plan check: Plan names how each path is resolved (libraries from the file's own folder; repo or data root from an explicit argument or pointer, never $PWD) and has tests run from a cwd outside the repo and from a linked worktree.

3. [HIGH] On a missing or unreadable input the tool falls back, swallows the error or drops content, and reports nothing
   Plan check: Plan lists the tool's outcomes, with not-found, unreadable and ambiguous each distinct from success (exit code or named value), and tests each plus an input-to-output fidelity case for any transform. No bare except that exits 0.

4. [HIGH] Built and tested on the maker's Mac only: Windows paths, console encoding, GNU tools or spaces in paths break it
   Plan check: Plan has test cases for a cp1252 console (PYTHONIOENCODING=cp1252), a backslash path, a path with a space, and GNU as well as BSD flags for any stat/date/sed call; every open() names encoding.

5. [HIGH] Shipped shared code depends on, or names, something private to the maker
   Plan check: Done check runs the private-names check (check_no_private_desks.py) on the changed files, and a test runs the tool in a clean HOME with no private repo, desks or githooks.

6. [HIGH] A shared parser of shell command text misreads real forms (heredoc bodies, quotes, cd chains, variables)
   Plan check: Plan reuses the existing command reader, and pairs must-match and must-not-match cases for heredoc body, quoted path with space, cd chain, same-command variable and $TMPDIR; it lists every caller and reruns each caller's tests.

7. [MEDIUM] Logic is hand-copied, or fixed in one copy and not its twin, so the copies drift
   Plan check: Plan shows the search (system/register/toolbox.md plus a grep for the behaviour), names every existing copy, and either converts each caller to the one home in this build or lists the copies left with a parity test.

