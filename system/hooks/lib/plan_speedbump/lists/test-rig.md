# Recipe: test-rig

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] The rig reaches the real machine despite a throwaway home (absolute paths, inherited credentials, shared temp dir)
   Plan check: Plan names an env allowlist (no inherited credential variables), an OS-level deny of writes to real home and notes, no real remotes or connectors, and a canary step before any run that must show an outside write and an outside API call refused.

2. [HIGH] A guard or the sandbox blocks honest work and the failure is read as the tested thing failing
   Plan check: The case list pairs every must-refuse case with a must-allow case, the suite fails on any ALLOW miss, and the report counts rig or guard denials separately from failures of the thing tested.

3. [HIGH] A green result from a check that could not have failed (nothing ran, presence only, or never seen failing)
   Plan check: Plan contains a selftest where a stubbed or broken copy turns the suite red, zero cases run or a runner error exits non-zero, and cases fire the registered entry point.

4. [HIGH] Testing the tester: rig work grows while the thing it serves is never tested
   Plan check: Plan states a numeric cap on rig spend or time before the first real measurement, and the rule that a rig fix is made only if it would change the real answer.

5. [MEDIUM] The rig leaves temp worlds behind and fills the disk or state
   Plan check: Every temp dir has a parent dir removed by trap/addCleanup, the runner has a free-disk preflight, and a done check counts leftover temp dirs after a run (expect 0).

6. [MEDIUM] A check tied to live state or to moving words and paths gives a false red or false green
   Plan check: Every check reads fixtures or an injected clock and state, never live jobs or files; any assert on a live path is listed with the run that re-checks it after moves.

