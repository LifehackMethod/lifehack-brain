# Recipe: outside-content-reader

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Only one door is guarded: Bash, Glob, connector results or a heredoc reader reach the same content unscreened
   Plan check: Plan lists every tool that can reach the content (Read, Grep, Glob, Bash, connectors, scripts) and marks each screened or denied, with one planted read per door.

2. [MEDIUM] When the scanner, isolated reader or hook is missing or errors, content passes as clean or goes to a tooled reader
   Plan check: Plan states, per path, what happens when scanner, reader or hook is absent or crashes: withhold and report; any path that lets content through flagged instead is named with the canon line that allows it. One planted test per path.

3. [MEDIUM] A second or older reader (homemade, donor path, raw client) stays usable and skips the shared gate
   Plan check: Plan names the one shared reader used, lists other readers of this source and retires or blocks each, and search shows no raw client calls left.

4. [MEDIUM] Sanitizing or display silently destroys or alters legitimate content
   Plan check: A clean multi-line document with code, angle brackets and indentation goes through the reader and is compared; every intended change is listed.

5. [MEDIUM] Caps, bookmarks or truncation drop or retire items that were never read, with no count of what was left
   Plan check: Plan says which items a cap takes, moves the bookmark only past items read, reports the remaining count, and tests more items than the cap.

