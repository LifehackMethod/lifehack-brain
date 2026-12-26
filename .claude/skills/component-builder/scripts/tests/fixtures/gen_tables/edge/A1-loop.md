# skill-spec: loop (A1)

An honest edge: one step reads and rewrites its own file, placeholder names are spelled
two ways, and no run order is stated, so the hand-over to the other spec is not checkable.

## 4. THE STEPS

**Step 1 — ROUND** · AI
├ 🤖 **1.1** ALONE — writes `round-<n>.md`
├ 🔁 **1.2** reads `round-*.md` and writes `round-<n>.md` again
└ ✅ **Done when** nothing changes

## 9. HOW IT PLUGS IN

- **Files it writes:** `notes.md`, in the run folder.

## OPEN

- A record line that reads `never-made.md` is not a hand-over.
