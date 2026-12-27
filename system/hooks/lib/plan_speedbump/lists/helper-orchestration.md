# Recipe: helper-orchestration

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A helper spawns with no model or the wrong tier, inheriting the expensive window model or overriding the owner's choice
   Plan check: A helper table with one row per role: name, job, model, and why that tier; no blank or 'default' model cell.

2. [HIGH] The coordinator accepts a helper's report as fact without checking the effect (wrong zeros, invented quotes, unopened files, inflated counts)
   Plan check: For each helper output, a named check before use: script count, quote match or coverage record, or the file to reopen; negatives rechecked mechanically.

3. [HIGH] Helpers go around a guard, write outside their lane or touch secrets
   Plan check: Every brief lists its writable paths and forbidden folders (credentials, canon) and says: if a guard stops you, stop and report its exact words.

4. [MEDIUM] No defined return path for reports: they flood the coordinator's context or are silently lost
   Plan check: Each brief names a report file path and a reply cap (e.g. at most 200 words plus path); a named spawn states how text comes back.

5. [MEDIUM] Readers or reviewers skim, read parts or choose what is relevant, yet appear to cover the set
   Plan check: Briefs list exact files to read in full (never 'where relevant') or say what was skipped; code checks read coverage.

6. [MEDIUM] A helper or job fails, stalls or returns empty and the run does not notice or has no next move
   Plan check: Code checks each expected report file exists and is non-empty; plan states retry count and the stop message after a second failure.

7. [MEDIUM] Fan-out launched with no size or cost estimate, so helper count and spend balloon
   Plan check: Plan states helper count per wave, the rule that selects what each reads, and an estimate (count times start cost plus reading) before launch.

