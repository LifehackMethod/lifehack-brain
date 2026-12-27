# Recipe: hook-inject-observe

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] The trigger fires on the wrong words or wrong act (quoted text, idiom, heredoc write)
   Plan check: Plan lists near-miss fixtures (quoted words, idioms, heredoc bodies, a write by redirect, a machine-sent message), each expected silent

2. [HIGH] Tests feed a payload or path the harness never sends, so a dead or wrong hook passes
   Plan check: Plan captures one real payload first, builds fixtures from it, runs the registered entry point, and names a live watched firing

3. [HIGH] Output or record goes to a channel nobody receives, or says success while empty or mislabelled
   Plan check: Plan names event, channel (stdout+exit 0 for UserPromptSubmit, no systemMessage), stdin read, and a test that reads the delivered text or record

4. [HIGH] A correct hook never fires where expected: registration, event path or window is wrong
   Plan check: Plan names the register row, the settings file the target window loads, a restart step, and a raw-log proof of one firing in that window

5. [MEDIUM] A Stop-hook block replaces or exposes the reply, so content is lost or prompt text shows
   Plan check: If the event is Stop: the reason is one short line, and it tells the model to repeat its last message in full before adding

6. [LOW] Hook or guard edited without refreshing its register row, so drift checks fail later
   Plan check: Plan lists the register.jsonl refresh and check_drift run in the same commit as the edit (applies to hooks, skills and job rows)

