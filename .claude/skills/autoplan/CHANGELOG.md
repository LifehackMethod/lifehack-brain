# Changelog: autoplan

- 2027-01-02 · 0.1.0 · The new /autoplan's planning half, on the shared step runner and joined to the review lane
  (build-skill-v2 Round 2, piece B3). The old /autoplan was retired 2027-01-01 (`archive/autoplan-skill-retired-2027-01-01/`).
- 2027-01-02 · 0.2.0 · Redrafted for review run 1 (`2027-01-02-autoplan-r1`, fail, 12 HIGH; build-skill-v2 Round 2,
  piece B3b): step 02 runs the canon review before anything is planned (a fail stops planning); the filing phase is
  stops the plan runner can carry out (archive before file, code moves, read back by code), ends in the person's
  real run of the filed copy (and the job switch-on when the design has jobs); the load check counts only folders
  that load; a plan lands only whole; the Review line is read from what happened; the packet pushes whole
  checklists, the V2-era build list and every touched kind's known mistakes; every writer launch names opus.
- 2027-01-02 · 0.3.0 · Fixed for review run 2's two HIGHs (build-skill-v2 Round 2, piece B3c): step 02's fresh-window
  route prints a `walk.py start` command that starts a fresh run beside the old one (walk.py opens it in a free
  sibling workdir), never the runner's `resume`; check_plan runs the plan runner's own where_path rule (read out of
  build_run.sh) and refuses landing when the runner would misread a Where: path, naming the whole path; intake
  asks "who is it for?" once, only when the folder's place and decisions.md disagree (K49). K45-K50 recorded in
  frame.md's Decisions.
