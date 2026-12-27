# Recipe: check-gate

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] The rule runs on only one path or site (diff scan vs whole-tree, staged vs all, one call site), so bad input passes
   Plan check: Plan tables every entry point (commit, CI, push, save, whole-tree) and every call site, each with a planted bad case that must be refused.

2. [HIGH] The check passes silently when it cannot really check (checker missing, compares input with itself, broken gate bypassed)
   Plan check: Plan tests missing checker, missing target and internal error (each exits non-zero), and names the reference the input is compared against, not derived from it.

3. [HIGH] The matcher knows one spelling of the bad thing (line endings, path form, variable, phrasing), so variants slip through
   Plan check: Plan lists the variant spellings (CRLF, Windows and spaced paths, variables, prose form) as planted cases the check must catch.

4. [MEDIUM] The check refuses honest content (fixtures, prose, others' wording) because it was not run over real files first
   Plan check: Plan runs the check over the whole current tree before wiring, records every hit as true or false, and keeps must-pass cases in the selftest.

5. [MEDIUM] The verdict depends on this machine's state (private repo on disk, checked-out branch, cwd), so CI or another window goes red
   Plan check: Plan runs the check in a clean clone with empty HOME, no private repo and another cwd and branch, expecting the same verdict.

