# Recipe: scheduled-job

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Exit 0 or an empty result is read as success when nothing was done
   Plan check: Row check matches varying content in a receipt written after artifact verification; stand-down paths exit 75; empty model reply fails

2. [HIGH] The scheduler's environment differs from the shell: PATH, tools not found
   Plan check: Plan runs the door check and forced run under env -i with the launchd PATH

3. [HIGH] A background job cannot read Drive-synced files (Errno 11) that a terminal reads fine
   Plan check: Plan lists each file the job reads; any under the Drive folder goes through the local-first reader, and one unattended launch is verified

4. [HIGH] A code move, re-pin or partial deploy breaks a job that had passed
   Plan check: Any move, rename or re-pin plan force-runs every affected job once through the door and reads each last-run

5. [MEDIUM] Errors silenced or a second private alarm, so failures look like nothing new
   Plan check: Plan runs --check-row (silenced-error scan) on runner and sourced files, and the runner has no notify call of its own

6. [MEDIUM] A test or forced run behaves like a real one (moves bookmarks, pushes, marks the week done)
   Plan check: Plan states what a forced run writes, pushes and marks, with a test that it advances no bookmark and sends nothing

7. [MEDIUM] Rewriting what a job or its skill does while fixing its plumbing
   Plan check: Plan's changed-file list contains no skill file; reads, writes and sends are listed before and after and are identical

