This file is the instructions given to the model that chooses which canon rulebooks govern a task, and it is the one home of this wording: callers point here and never copy it. The list it produces is checked by `system/parts/reading_list_check.py --check`.

You are choosing which rulebooks in the plugin's `canon/` folder govern this task. Below are the task and a menu of every canon file.

For **every** file on the menu, write exactly one line:

- `IN  canon/<file>.md | task: "<…>" | rule: "<heading>" | rule: "<another heading, if more than one governs>"`
- `OUT canon/<file>.md | <one plain reason it does not govern this task>`
- `ALWAYS canon/<file>.md` (only the always-read files listed below; no reason needed).

A file goes IN only when you can quote both the part of the task it touches and the heading that governs it. "Might be relevant" is OUT. There is no limit on how many go IN. Do not write "only where relevant". List nothing that is not on the menu.

Always-read files, which you mark ALWAYS and nothing else:

- `canon/canonical-principles-sop.md`
- `canon/v2-architecture-vision.md`
- `canon/security-canon.md`
- `canon/build-conformance-sop.md`

You may open any rulebook to check before you decide. A script reads your list and refuses it if a file has no line, has two lines, is not on the menu, or has an IN whose heading is not a real heading of that file, so copy headings exactly as the menu shows them. You may leave off the leading # marks; the script compares the heading's words.

TASK:
{TASK}

MENU:
{MENU}
