# Recipe: canon-change

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Wording is cut, moved or reworded without being quoted and logged first, so canon text is lost.
   Plan check: Plan lists a cut-log step BEFORE each landing edit, requires every removal to quote the exact words from its ruling, and compares old and new text to account for every removed line.

2. [HIGH] A draft, checklist or summary hardens a warning or judgment call into a must/never rule.
   Plan check: Drafter brief in the plan bans new never/always/must/only/exactly unless quoted from source; a code grep of added lines, plus a grader that flags hardened lines.

3. [HIGH] A protected rulebook or draft is edited by script or shell write, going around the guard.
   Plan check: Plan says: land by Edit only; a draft fix is a NEW file (the -sop guard blocks edits); a guard refusal is reported verbatim and stops the step.

4. [HIGH] Private names, paths or repo names leak into public canon, history files or shipped comments.
   Plan check: Plan runs check_no_private_desks.py on every changed file INCLUDING .history.md before commit.

5. [MEDIUM] Checklists and rewrites shorten or drop exact commands, paths and exceptions.
   Plan check: Plan extracts every backticked command and path from the source and asserts each appears verbatim in the new text or is listed as deliberately dropped; blind task quiz.

6. [MEDIUM] Line-number cites and moved paths go stale when canon is edited, leaving dead pointers.
   Plan check: Plan runs citation_lint.py --files, greps canon for 'file.md:<digits>' pointing at touched files, and updates route: lines in the same change.

7. [MEDIUM] A canon or job-list edit leaves register.jsonl hashes stale, so CI goes red after push.
   Plan check: Plan includes running harvest.py --update-register and the register-freshness check before the commit that touches jobs.md, hooks or cited files.

8. [MEDIUM] A push carries commits other windows made on the shared checkout.
   Plan check: Plan re-lists origin..HEAD immediately before each push, commits only its own named files, and names any foreign commit to the person.

