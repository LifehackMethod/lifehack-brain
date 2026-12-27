# Recipe: context-injector

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Injected text is cut by a size cap or never loaded, so the session silently lacks it
   Plan check: Plan states the largest output size against the 10,000-character cap, puts must-arrive text first, and ends with a fresh-window test quoting the last injected line.

2. [MEDIUM] Text is added to every session or turn with no budget or frequency, so it repeats or loads twice
   Plan check: Plan gives each injected block its size, frequency (once per session, on trigger, every turn) and a check that no other load path already delivers it.

3. [MEDIUM] Injected text names a file, behaviour or fact that is missing or no longer true
   Plan check: A test resolves every path and command named in the injected text inside the shipped tree and fails on a miss; behaviour claims are listed with their source.

