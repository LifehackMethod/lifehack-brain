# Recipe: behaviour-experiment

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] What ran is not what was meant to be tested (wrong plugin, dead hooks, arm silently running baseline)
   Plan check: Before spend, a code preflight per arm proves from raw logs: the intended plugin path and version loaded, a planted control token fired, zero hooks failed to start, and the arm's files differ from baseline by hash.

2. [HIGH] The scorer is wrong and its output looks like a result
   Plan check: Each scorer has a proof on planted good and bad outputs (both directions) before data; meaning questions go to a blind judge with code-checked quotes, not regex; raw outputs are kept for re-scoring.

3. [HIGH] The simulated person or AI actor decides the outcome instead of the thing tested
   Plan check: If an arm uses a simulated person, the plan has a persona gate with a numeric leak and stall limit counted per arm, run before the paid size, plus a stated claim the simulation cannot support.

4. [HIGH] Rig faults burn the money and leave arms that cannot be separated
   Plan check: Plan has sizes small, medium, large with prices; an outside look between sizes; code stops on loops (turn cap, stall count); and a fault count per arm with an uneven-faults stop.

5. [HIGH] No room to fail or separate: ceiling, floor or scorer drift makes a pass meaningless
   Plan check: Frozen before data: a control arm, a pilot with a ceiling and floor rule, the minimum gain that counts (larger than measured re-score drift), and runs per arm.

6. [MEDIUM] A resume after a usage limit or crash does not redo owed sessions, so counts are silently short
   Plan check: Plan lists a kill-and-resume proof, and the tally code refuses to report unless completed sessions equal planned sessions per arm.

