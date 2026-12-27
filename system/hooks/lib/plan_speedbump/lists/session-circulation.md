# Recipe: session-circulation

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Code reads hand-written plans, briefs or journals by one exact shape and silently miscounts, drops or refuses the rest
   Plan check: Plan feeds the reader real existing records (legacy rows, plain checkboxes, spaced paths, prose mentions) and reports unparsed lines, never drops them.

2. [HIGH] A step that fails to resolve, find or run reads like a normal answer, so memory is silently not written or falsely passed
   Plan check: Plan runs the tool as the skill calls it (no test-only flags) and gives each failure its own non-zero 'not run' message.

3. [HIGH] The tool writes over state it does not own or cannot restore (another project's pad, the person's frame, a whole brief or plan)
   Plan check: Plan lists each file written, append or replace, the proof the window owns it, and the recovery copy; planted shrink and wrong-project cases refuse.

4. [MEDIUM] Only the main run is specced; mid-session, standalone, pre-armed or pickup runs behave wrongly
   Plan check: Plan has a table of entry states (fresh, mid-session, close, pickup, no project, already armed) with expected behaviour and a test for each.

