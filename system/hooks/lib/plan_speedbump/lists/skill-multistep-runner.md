# Recipe: skill-multistep-runner

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A step or gate held only by prose is walked past; the back room silently never runs
   Plan check: Every must-happen step names the code that holds it, and each gate has a test showing it refuses a broken copy

2. [HIGH] Machinery built ahead of real use buries the design and is then cut
   Plan check: Plan lists each machine part with the observed failure it answers, and schedules a real run before any part without one

3. [HIGH] A run's own report is taken as evidence and states things that are false
   Plan check: Every number or done claim the skill reports is produced by code from files, and helper claims are re-checked by a named check

4. [MEDIUM] Built and checked with stubs, then shipped or marked done before any real run
   Plan check: Done line requires one real run with the person, after a rehearsal with real helpers and real hooks

5. [MEDIUM] House guards stop the run's own drafts or files mid-run
   Plan check: Plan lists every path the run writes and reads, and shows each tried once against the live guards before the run

