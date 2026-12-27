# Recipe: job-infrastructure

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A job that stops running, stands down or cannot report raises no alarm, or one text and then silence, for days
   Plan check: Plan forces each silent state (never ran, repeated stand-down, undelivered text, the wrapper or every job down at once) and shows what the person receives, and how often it repeats.

2. [HIGH] Installing or testing the job system changes live machine state it does not own
   Plan check: Plan lists every machine file, pointer and agent the installer or any test session may write or delete (including ~/.config/lifehack/code-root), and a test shows a dry run, an unowned agent and the pointer left unchanged after a run from a worktree or temp copy.

3. [MEDIUM] The job door or installer refuses a legitimate row shape
   Plan check: Any new door rule is run against every existing row in both jobs lists plus must-pass shapes (weekly, any interval, personal, notify).

4. [MEDIUM] Timing assumes the laptop is awake at the scheduled moment
   Plan check: Plan says when the job runs if the machine is asleep or shut at its due time, and tests that owed-run case.

5. [MEDIUM] Work is planned from the job list or docs, not from what the machine actually schedules and runs
   Plan check: Plan opens with the loaded launchd agents and the exact code path each runs, and states which job list and copy it changes.

