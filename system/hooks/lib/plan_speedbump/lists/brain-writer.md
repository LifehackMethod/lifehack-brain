# Recipe: brain-writer

## Traps past builds of this kind repeated, and what the plan must show

1. [HIGH] Notes are written into the code, plugin or clone folder (or an unchecked path) instead of the notes folder
   Plan check: Plan names the one resolver for the destination, refuses when unset or inside a code folder, and tests from a foreign cwd that nothing lands in any repo.

2. [HIGH] The writer reports saved (or exits clean) when nothing, or only part, was written
   Plan check: Success is printed only after a read-back finds the new content; a planted case (missing file, failed import, denied write) is shown to report failure.

3. [HIGH] A second writer, rerun or sync conflict overwrites or forks a file another writer or the person owns
   Plan check: Plan lists every writer of the file, including other machines that reach it through sync, says who yields, appends or writes atomically, puts the machine name in the filename where two machines write, and tests two writers plus a rerun leaving the person's lines intact.

4. [MEDIUM] A renamed id, path or changed format leaves existing records or bookmarks unread by the new code
   Plan check: Plan counts existing records before the change, names how old ones are read or moved, and has a done check that the new reader sees the same count.

