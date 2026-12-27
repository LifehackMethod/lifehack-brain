# Recipe: reference-doc

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A correction fixes one place and leaves the same stale fact in the body, a sibling section or another doc.
   Plan check: Plan greps the whole doc set for the OLD value before and after, lists every hit and its disposition, and requires zero live hits.

2. [HIGH] The doc describes a mechanism or state the code no longer has, because it was written from older docs rather than traced.
   Plan check: Each claim about behaviour cites a file or command checked today; named files, hooks and jobs are verified to exist and be registered by script.

3. [HIGH] Personal names, machine names or paths ship in public docs, surviving an earlier scrub.
   Plan check: Plan runs check_no_private_desks.py plus a grep for person, device, window names and home paths over every added line, generated pages included.

4. [MEDIUM] Counts, durations or completion claims are quoted or assumed, not re-derived.
   Plan check: Every number or 'done' claim in the doc has the producing command beside it in the plan, and splits are asserted to sum to totals.

