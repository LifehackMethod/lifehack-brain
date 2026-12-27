# Recipe: status-tile

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A held, skipped or crashed run writes no tile or an OK one, so the board stays green
   Plan check: Plan lists every exit path (success, failure, held, skipped, crash), the tile word each writes, and a planted-failure test that reads the tile and the reader's verdict.

2. [MEDIUM] The tile's name, folder, shape or writer differs from what the reader expects
   Plan check: Plan names the one writer call, the file <brain>/status/<producer>.json, and each reader that resolves that exact name; grep shows no other writer or path.

3. [MEDIUM] A health report is permanently red or amber, or counts test noise, so it stops meaning anything
   Plan check: Plan shows the state that turns the tile green on a fresh install, one that turns it red, and how test runs are excluded from counts.

4. [MEDIUM] A status or failure is written to a place nothing reads or shows, so the fault sits unseen
   Plan check: Plan names the reader and the moment a person sees the status, and a test that runs that reader on the new tile.

