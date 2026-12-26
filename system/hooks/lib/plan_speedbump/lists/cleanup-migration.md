# Recipe: cleanup-migration

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Deleting or moving something a live thing still depends on (imports, gates, installed copies, hand-run readers)
   Plan check: Plan has a consumer inventory (imports, registrations, schedules, guards, installed copies, both repos) per item, and runs gates and entry points against a trial tree with the items removed; a reference grep alone fails.

2. [HIGH] Copies and pointers to the old name or path are left live (schedulers, installed copy, registrations, hashes, docs)
   Plan check: Done check is a grep for every old name and path across both repos, settings, job list and register returning zero or a listed exception with owner; schedules are disarmed before the move; register hashes regenerated.

3. [HIGH] A scrub or cleanup silently drops behaviour or true content that was still needed
   Plan check: Plan records tests before and after with equal or better results, lists every removed rule or branch with its new home or reason, and names a restore route (tag or tombstone) with one restore run.

4. [HIGH] Guards tied to the old location stop the move or stop protecting after it, and a helper routes around them
   Plan check: Plan lists every guard that matches the items by path or name, includes the guard repoint (and who applies it) as a step, fires each guard at the new path, and says a guard stop is reported, never routed around.

5. [HIGH] Personal names, paths or private content survive the first scrub into shared or public code
   Plan check: Done check greps every added line and new file for a private-names list and home paths in all destination repos, expecting zero, before any commit.

6. [MEDIUM] A bulk pass hits old lint or gate debt and the dirtiest files are stranded or the gate is skipped
   Plan check: Plan lints all target files first, lists pre-existing failures with fix or exemption, and confirms the commit gate still runs after the removals (no --no-verify).

