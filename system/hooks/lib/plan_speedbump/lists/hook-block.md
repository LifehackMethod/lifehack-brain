# Recipe: hook-block

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] A guard that reads command text fires on a mere mention (heredoc, grep, sed, commit message)
   Plan check: Allow-case list names a heredoc body, grep, sed, a commit message and a plan file containing the trigger words, each expected exit 0

2. [HIGH] A guard fails silently open: deny, crash or unknown path ends in an allowing exit code
   Plan check: Plan states FAIL_POSTURE and has tests for crash, bad stdin, missing library and missing session id with the expected exit code (2 for narrow blocks)

3. [HIGH] Guard resolves its helper or its repo from the session cwd, so it denies everything elsewhere
   Plan check: Plan resolves every library from the hook file's own folder and includes a test run from a cwd outside the repo

4. [HIGH] Backticks or $() inside a hook's own quoted text execute when the hook runs
   Plan check: Plan runs the live-substitution lint over the new hook and keeps message text free of unescaped backticks and $( )

5. [HIGH] Private names, repo names or personal paths shipped inside a public hook
   Plan check: Plan runs the No Private Desks / leakage check on every new or changed shipped hook file, comments included

6. [HIGH] The exam or rig writes to the real machine although given a throwaway home
   Plan check: Live test plan denies writes to the real home and notes by OS or fence, with an env allowlist and a canary write that must fail

7. [MEDIUM] Real shell forms (cd chains, pipes, ~, $HOME, redirects, variables) slip past or confuse the matcher
   Plan check: Block cases include cd chain, pipe, ~ path, $HOME, redirect, same-command variable and bash -c; plan reuses the shared command reader

8. [MEDIUM] A block that names no way through, or says retry, leaves the model looping or misled
   Plan check: Plan writes the deny text; a test asserts it contains WHY, an exact redirect and RULE, has no 'retry', and names the right target per matched case

