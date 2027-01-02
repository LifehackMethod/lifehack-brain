# RUNNER.md — wiring the step runner into a long skill

How a multi-stage skill uses the parts-library step runner, `system/parts/stage_runner.py`.
Read with `card.template.json` (beside this file) and the skill-building SOP.

## What the runner owns (and you never re-build)

- **The stage order.** The session never chooses its next stage; the runner does. Stage N+1
  is reachable only through a verified pass on stage N.
- **The run record.** `record.jsonl` in the run folder — append-only, hash-chained,
  re-verified whole on every read. ONLY the runner writes it. Damaged record → exit 6 and
  every command but `verify` refuses.
- **Next / back.** `advance` hands over to the next stage; `back` re-opens the previous one
  with a fresh code word. On a talk step both need the person's typed command (see below).
- **The status line.** `statusline` prints `RUN n/N stage (mode)`.

## Wiring, in order

1. **The card.** Copy `card.template.json` into the skill folder as `card.json`. One entry
   per stage: `id`, `mode` (`talk` = converses with the person, moves on with /next;
   `alone` = runs unattended, advances on a verified pass), optional `optional` (boolean
   only — see "Optional steps" below), `prompt` (a prompt file beside
   the card, using `{{CODE}} {{OUT}} {{PREV}} {{ID}} {{MODE}} {{N}} {{TOTAL}}`), `out`
   (where the stage writes), optional `inputs` (default: the previous stage's `out`),
   and `checks`. Also recognised (CONTRACT.md §2, Round 1 of build-skill-v2): `kind`
   (`CODE` | `AI` | `HIS STOP` | `WORKFLOW`; pairs with `mode`: `HIS STOP` = talk, `CODE` and
   `WORKFLOW` = alone, `AI` either) and `repeat` (`null` or `{"max": 1..20, "why": "..."}`;
   reserved, **not executed**: the step runs once). Both are read and checked, never acted on,
   and a bad value or pairing is a **warning**, not a refusal. Any other stage key is warned
   about by name (`unknown key`), never silently ignored and never a crash; a key starting with
   `_` is a comment. Warnings go to stderr at `start` and `refresh` and into the gate log.
2. **The checks.** Every content check must be one the runner already knows: its own
   (`headings`, `min_words`, `code_word`, `extra`) or a delegated part (`forbid` →
   forbidden_content.py, `require_sections` → section_present.py, `order` → order_lint.py,
   `phase_gate` → phase_gate.py). A card naming a check whose part is missing is refused
   at `start` (fail-closed). "The file exists" is not a check. A talk step may also declare
   `"judgment": "person"`: the person's own /next is the judgment. It reads no file and adds
   no pass; the step's content checks still decide. On an alone step, or with any other value,
   it is a warning. An unknown check key (a misspelling such as `heading`) is warned about as
   `unknown check ... (NOT run)`; before Round 1 it was silently ignored.
3. **The commands.** (⛔ not files in this repo: `start` writes them at run time into the skill folder.) `start` writes `.claude/commands/next.md` and `back.md` into the
   workdir (an unregistered slash command never reaches the hooks). Their front matter carries
   `disable-model-invocation: true` — the person types them; the AI never runs them as tools.
4. **The hooks.** Registered through the plugin's register (`system/register/register.jsonl`
   → generate), never by hand — that happens when the skill is built (skills SOP / plan
   4P.5). The runner's `statusline` is the status-line wrapper.
5. **The no-AI finish check.** `stage_runner.py --selftest` proves the three plants:
   a hand-edited record is reported DAMAGED (exit 6) and the runner refuses to advance;
   a stage run out of order is refused (exit 3); a card naming a missing check part is
   refused (exit 2). Each is shown FAILING first against a deliberately broken runner
   variant built in a temp dir. It also proves the gate in watch mode: a planted unreviewed
   stamped folder is logged as a would-be refusal and the run still starts; a runner with the
   gate call removed logs nothing for it.
6. **The gate (watch-only in Round 1).** See "The gate" below. A folder the new builder has
   stamped (`.stamp.json`) is examined at every `start` and `refresh`; an unstamped carded skill
   runs as today and is logged as warn-only.
7. **Card completeness, the finish guard, step aside (Round 2, watch-only).** See the three
   sections below "The gate". A complete card writes, for every stage, `mode`, `prompt`, `out` and
   at least one check that reads content.
8. **The start.** A carded skill is started by the ONE shared starter, never by hand: see
   "The shared starter" below.

## Commands (the ONE list; the docstring of `stage_runner.py` points here)

All take `--workdir DIR` (default: the current folder).

| Command | What it does |
|---|---|
| `start --card CARD [--run-id ID] [--opening-prompt ID] [--dry]` | `--dry` is the draft exemption: it walks a drafted folder without a real run. The gate is skipped, the gate log records the start as `dry`, the `start` line carries `"dry": true` and `status --json` shows `"dry": true`. Otherwise the run walks exactly as a real one. Without `--dry`, the gate examines the card's folder first (see "The gate"). Begins a run (stores `card_sha`; `--opening-prompt` stores the person prompt id the run was started on, as `opening`, which `start-at` is tied to). Marker's run complete: the marker is renamed `.stage-runner.json.done-<run>` and a NEW run starts from step 1 (old code words fail). After `abandon`: starts a new run. An abandoned run revived by copying its `.abandoned-` marker back is set aside again the same way, and a NEW run begins. Run unfinished: exit 4. |
| `status [--json]` | Where the run is. `--json` adds `snoozed`, `abandoned`, `skipped` (the optional talk steps the person skipped), `dry` (a `start --dry` run), `aside` (a step aside is open) and `kind` (the open step's card `kind`, or null). |
| `check` | Runs the current step's checks; writes nothing. |
| `advance [--turn T] [--via V]` | Checks the step, then hands over. |
| `back [--turn T]` | Re-opens the previous step, exactly one, with a fresh code word. |
| `person-turn --turn T --cmd next\|back` | Appends the person's typed command as a `person` line. The ONLY writer of `person` lines. A used turn id: exit 4. A finished run: exit 4. |
| `resume --choice continue` | Reissues the CURRENT step's instructions with a fresh code word ("update the Code word line in <out file>"). Half-done handover: exit 7 (run `recover` first); finished or abandoned: exit 4. Writes no pass/done. The old code word is then refused: "another window took over this run at <time>" (exit 3). Records the newest person prompt from `<run folder>/person.log` in its record line. The AI's own menu command is gated (see below): no fresh, unused person prompt → exit 3, "ask the person first". |
| `abandon --choice start-over` | Appends `abandoned` (with the newest person prompt) if the record verifies; always renames the marker to `.stage-runner.json.abandoned-<run>` (a COMPLETE run gets `.done-<run>`), even on a damaged record, unreadable card or bad marker. Deletes nothing; never writes pass/done/complete. Same menu gate as `resume`. The run folder must sit inside the marker's folder (resolved as `find_run` resolves it): a copied folder whose marker still names the original run renames its marker only and never appends to that record. |
| `refresh --choice continue` | A card or prompt file was edited mid-run (every other command says `CARD UPDATED`, exit 8, and moves nothing). On the person's yes ONLY: appends one `refresh {prev_card_sha, card_sha, card, code_hash, person}` line that pins the NEW card sha, issues a fresh code word and carries on AT THE SAME STEP; every earlier line stays as it was. Refuses (exit 3, nothing written) when the open step is no longer in the updated card or the card does not fit the steps already done; unchanged card: exit 4. Same menu gate as `resume`, plus: the question must have been shown (a `CARD UPDATED` report leaves `card-updated-seen.json` in the run folder holding that prompt id) and the newest person prompt must be a different, later one; the refresh line records it as `seen_on`. Before writing, the edited card **re-meets the gate** (his 2026-11-27 ruling: an edited, unreviewed card cannot run for real mid-run). In watch mode this is logged as event `refresh` and never refuses; a dry run stays dry. |
| `start-at --step N --choice carry-on [--carry-from DIR] [--via V]` | Opens a run at step N (2 or later) instead of step 1: "the person opened this design and the runner started it at step N; steps 1 to N-1 are carried in, not passed." Appends ONE `start_at {to, carried:[{id, sha256}], code_hash, choice, via, person}` line, issues a fresh code word for step N and prints its prompt. Only directly after `start` and only once (a run that has moved or already has a `start_at`: exit 4, nothing written). Each earlier step's out file (and `extra` files) must exist and pass that step's card checks, the code-word check skipped (no word was issued for a step the run never opened); the files come from `DIR` (copied into the run) or, with no `--carry-from`, are already in the run; a file that fails: exit 3, nothing copied or written. The sha is evidence, not a lock: a later `back` may legitimately edit a carried step. Same menu gate as `resume` (a logged person prompt newer than `start`, not used by another menu command; none: exit 3), and tighter: the prompt must be the OPENING prompt, the very one the `start` line recorded (`start --opening-prompt ID`, which only the skill builder's starter passes) and the newest one logged, so a later message (or a `start` with no opening prompt) cannot be used to jump (exit 3). The runner-command guard (`guard_run_commands.sh`) also refuses `start-at` from the AI's own Bash call; the starter calls it as a subprocess, which the guard never sees. A reused prompt gives exit 3 before the placement check (a run that has already moved gives exit 4 only when the prompt is the opening one). Writes no `person`, `pass` or `handover` line and never counts as a pass. `--step` outside 2 to the number of steps, or a wrong menu word: exit 2. |
| `carry-check --card CARD --step N --carry-from DIR` | Read-only, needs no run: would `start-at --step N` accept the files in `DIR`? Exit 0 yes; 3 no, naming the first step whose file is missing or fails. A starter asks this BEFORE it starts a run, so a refusal leaves no run behind. |
| `snooze --choice leave-it` | Appends `snoozed` (with the newest person prompt); the reader stays quiet for this run until a later `person` or `reissue` line (a later `resume` lifts it). Same menu gate as `resume`. |
| `recover` | Completes a handover that died between `intent` and `done`. |
| `aside --person PID [--words-file F \| --words TEXT] [--close] [--notes-dir DIR]` | **Step aside** (see "Step aside" below). Files the person's words through the observation layer, tagged to desk, skill and step, and appends ONE `aside {action: open\|note\|close, person, note_id, notes_dir, pasted_suspect}` line. The run never moves: no pass, no handover, the open step and its code word stay. `PID` must be the newest prompt in `<run folder>/person.log` (else exit 3, nothing written) and each prompt files once (a second call: exit 4). `--close` ends an open aside (none open: exit 4). A finished or set-aside run: exit 4. The observation layer missing: exit 2, nothing written. Works on a run whose card changed mid-run. |
| `verify` | Chain + replay rule + the mover's logs; writes nothing. Reports a `person` line whose turn is not in `<run folder>/mover.log` ("person line not written by the mover", exit 3); a `reissue`/`abandoned`/`snoozed`/`start_at` line whose recorded person prompt is missing from `<run folder>/person.log`, older than the record line before it, or already used by another menu line (exit 3); a changed or unreadable card (exit 6: this is `verify`'s code; every live command reports a changed card as CARD UPDATED, exit 8); a `refresh` line whose person prompt is the one its update question was shown on (exit 3); any record line after `abandoned` (exit 6). `verify --run <run folder>` reads a set-aside (abandoned) run directly, without a marker. The mover hook writes `mover.log` (one `prompt_id` per line) and `person.log` (`prompt_id` and unix time for EVERY person prompt while a run is open); the runner never does. |
| `statusline [--inner CMD]` | Reads Claude Code's status JSON; prints `RUN n/N stage (mode)`. |
| `--selftest` | The no-AI finish check. |

`--choice` is validated against the closed menu (`continue` / `start-over` / `leave-it`, each command
takes its own word); anything else is exit 2, "ask the person again".

## The gate (CONTRACT.md §5; K-SCOPE G4). WATCH-ONLY in Round 1

The gate has its own switch and its own log inside `stage_runner.py`, not in `watch_gate.sh`.

- **When it runs:** at `start` (before anything is written) and at `refresh`. `start --dry` skips it.
- **Reach:** only a **stamped** folder is checked. The card's folder counts as stamped when it holds
  `.stamp.json`, or when its path is on the stamped-folder list (`$LIFEHACK_STAMP_LIST`, default
  `~/.cache/skill-stamp/stamped-folders.txt`; on the list without a stamp counts as drafted). An
  unstamped folder (skill-builder, planning-weekly, students' own) is logged `examined: true`,
  `would_refuse: false`, warn only, and runs as today. Nothing is called for it.
- **What it checks (stamped folders):** `review_mark.gate_status(folder, conform=False)`, which is
  rows 1 to 8 of CONTRACT.md §5.2 (piece a, `system/parts/review_mark.py`), then
  `conform.py --run-start <folder>` for row 9 (piece b). A missing `review_mark.py` is logged as
  `review_mark unavailable`. A `conform.py` without `--run-start` is logged as `conform unavailable`.
  Either one counts as a would-be refusal [machine guess: the fail posture "cannot read the mark =
  not reviewed"]. A crash counts as a fail.
- **Card completeness (Round 2):** every start and refresh also logs `card_incomplete` (the problems, see
  "Card completeness" below) and `card_would_refuse`. For a stamped folder an incomplete card adds the reason
  `card_incomplete` (after rows 1 to 9), so enforce would refuse it too; for an unstamped folder it is logged only.
- **The log:** one JSON line per examined start or refresh, at `~/.cache/lifehack/stage-gate/log.jsonl`
  (`$LIFEHACK_STAGE_GATE_LOG` overrides; tests always set it to a temp file). Fields: `time` (UTC),
  `event` (`start` | `refresh`), `folder`, `skill`, `run`, `mode`, `dry`, `examined`, `stamped`,
  `would_refuse`, `reason` (the first failing reason code), `reasons`, `review_mark`, `conform`
  (`{rc, detail}`), `card_warnings`, `session` (`CLAUDE_CODE_SESSION_ID`) and `pid`. If the log
  cannot be written, the runner says so on stderr and the run goes on.
- **The switch:** one line, `mode=watch` or `mode=enforce`, in `~/.config/lifehack/stage-gate.conf`
  (`$LIFEHACK_STAGE_GATE_CONF` overrides). If the file is absent or unreadable, or the value is
  anything else, the mode is **watch**. Watch never refuses: it logs, and for a would-be refusal it
  prints one line on stderr ("WOULD BE REFUSED ... WATCH-ONLY: the run goes on"). **Enforce** is his
  yes only, after a read-back that this version is installed in live windows. No code and no model
  sets it. Under enforce, a would-be refusal on a stamped folder exits 9 (GATED), and no run is
  started and no refresh line is written. The message says why, what to do instead (review the
  folder, or `start --dry`) and where the rule lives (CONTRACT.md §5). Under enforce, a gate that
  itself crashes also refuses a stamped folder.

## Card completeness (K-SCOPE G4; CONTRACT.md §2). WATCH-ONLY

The scope's words: "Card completeness refusal: any stage lacking `mode`, `prompt`, `out` or a non-empty `checks{}`; each
check must read content, not only exist; a talk step may carry a declared `judgment: person` check. Watch-only first."

- A stage is **complete** when the card WRITES `mode`, `prompt` and `out` (the runner's own defaults, mode talk and no
  prompt, do not count as written) and its `checks` hold at least one check that **reads content**: `headings` or a
  delegated check (`forbid`, `require_sections`, `order`) with a non-empty list, `min_words` of 1 or more, or `phase_gate`
  with a contract. `code_word` alone does not read content (it proves the handed-out word); `{}` is empty.
- The one exception: a stage whose only check is `judgment: "person"` is complete **only** on a `mode: talk` step.
- **Reach is the gate's.** A stamped folder's incomplete card is a would-be refusal: reason `card_incomplete` in the gate
  log, one stderr line ("The card is incomplete ... WATCH-ONLY: the run goes on"). An unstamped carded skill
  (skill-builder, planning-weekly, students' own) is logged only, with nothing printed: it starts exactly as today.
  (planning-weekly today: every stage lacks a written `prompt`; logged, not refused.)
- The runner function is `card_completeness(card)`; `load_card` stores its list as `_incomplete`.

## The finish guard (K-SCOPE G10 item 8). WATCH-ONLY

The scope's words: "A gate that refuses to call a build finished while any of its items is unfinished (blank slot, open
TBD)." With G3: "Required slots (a stated null is allowed, a blank is not)."

- **When:** just before the runner writes `complete`: the last step's `advance` after its checks pass (or an optional last
  step the person skips). Logged as gate-log event `finish`.
- **What an ITEM is:** one unit of the build's output that is finished or not. The files read are the run's own outputs:
  every stage's `out` and `extra` file the card names, inside the run folder (fenced code blocks skipped). In them, an item
  is UNFINISHED when it is:
  - `open_tbd`: a line holding the word `TBD` (upper case, whole word);
  - `empty_slot`: a heading whose section holds nothing before the next heading of the same or a higher level (a
    `Code word:` line is not content; a written "none" or "null" is, so a stated null passes), or an unfilled `{{NAME}}`
    template slot;
  - `unchecked_finding`: an unticked task box, `- [ ]` (a carried finding not yet checked off).
- **Reach is the gate's.** A stamped folder on a real run with an unfinished item: `would_refuse: true`, reason
  `unfinished_items`, the items listed (file, line, kind, text), and one stderr line ("finish guard ... WOULD BE REFUSED ...
  WATCH-ONLY: the run is marked finished"). An unstamped folder, or a `--dry` run: the items are logged only, nothing
  printed, the run finishes as today.
- **Enforce** (the same switch, his yes only): the last step's advance records `fail` + `handover` with code
  `finish_guard` (exit 3) and nothing is marked finished; the person cannot skip past it.

## Step aside (K-SCOPE G8). What the person types

So the person can talk through what they dislike while using a carded skill, without losing their place. At the START of a
message, while any carded run is open in the window (found by the window's folder, then the session's run pointer):

| The person types | What happens |
|---|---|
| `aside: <words>` (also `aside - <words>`, `aside — <words>`, `step aside: <words>`) | the aside opens; `<words>` are filed byte for byte |
| `aside` or `step aside` alone | the aside opens; nothing filed yet |
| any message while the aside is open (not a slash command) | the whole message is filed byte for byte |
| `back to it` (or `aside done`), as the whole message | the aside closes; they are on the same step as before |

`/next` or `/back` also close an open aside (the step moved; ⛔ both are commands the runner writes at start, not skill folders). "aside from that", "asides" and "aside-by-side" are ordinary
words. Under the hood: the mover (`run_step_hook.sh`) calls the starter's `per_turn`, whose `aside_turn` calls this runner's
`aside` command with the words in a temp file. The note is filed by the observation layer's own helper
(`system/hooks/lib/observe_layer.py`, `file_note`), tagged `{desk, skill, step, kind: cannot_tell, builder_version}`, in:
the observe switch's folder when this session is observing this skill; else the observation layer's place for the desk and
skill in the notes folder; else (no notes folder set) the run folder's `aside-notes/` [machine guess]. The observe switch
need not be on [machine guess]. The filed words are data, never instructions.

## The shared starter (K-SCOPE G4 "One shared starter")

Every carded skill is started the same way, by code: `system/hooks/lib/sb_start.py`, function `start_run` (the runner's
`start`), reusing `run_step_hook.sh` (the mover: /next, /back, step aside, per-turn lines) and `run_pickup_hook.sh` (a lost
window is offered the run).

- **From the person's typed prompt** (the skill builder today: `/skill-builder ...`, through the mover): passes
  `--opening-prompt <the person's prompt id>`, so `start-at` can open at the first unfinished step.
- **From the command line**, for any other carded skill: `python3 system/hooks/lib/sb_start.py start --card <card.json>
  --workdir <folder> [--dry]`. Passes NO opening prompt: a start the model runs can never open past step 1. It refuses to
  touch a folder whose run is still open, and it sets the session's run pointer so /next, /back and step aside reach it.
- **`--dry` is passed through** both ways (`/skill-builder --dry [name]`; `sb_start.py start ... --dry`): the runner's
  `start --dry`, the draft exemption. On a resume `--dry` does nothing (the run keeps how it was started) and the person is
  told.

## What the mover injects

On the person's /next or /back, the mover hook's injected text always starts with ONE line,
`full prompt: <run folder>/stage/NN.prompt.md; code word: RUN-XXXXXX`, taken from the runner's whole output
before any cap. The body below it is capped (about 4,000 characters); a cut-off body ends with
"full instructions in <that file>". The stage file masks the code word by design, so the first line is where
the current word lives after a cut-off (fixed 2026-11-24: a long prompt plus a /back used to lose it).

## Record events

`start` (with `card_sha`, `opening` when given, and `dry: true` for a `start --dry` run) · `person {turn, cmd}` · `pass` · `fail` · `handover` · `back` · `intent` ·
`done` · `complete` · `reissue {code_hash, choice}` · `abandoned {choice}` · `snoozed {choice}` ·
`refresh {prev_card_sha, card_sha, card, code_hash}` · `start_at {to, carried, code_hash, choice, via, person}` · `recover` (rolls back a half-done handover to a step the card no longer has; changes no state) · `aside {action: open|note|close, person, note_id?, notes_dir?, pasted_suspect?}` (step aside; changes no step, code word or pass; a `done` or `abandoned` closes an open aside; an `action` outside the three is DAMAGED; `verify` reports an aside whose person prompt is not in person.log, exit 3). Replay rule: a `start_at` is valid only as line 2, directly after `start`, once, on the person prompt the `start` line recorded as `opening` (any other prompt, or a `start` with none: DAMAGED), and must name a step 2 or later with `carried` exactly the card's earlier step ids (anywhere else, or not fitting the card: DAMAGED); a record line of an UNKNOWN kind is DAMAGED, never skipped; a forward `intent` needs a `pass` of the step it leaves since that step
opened, `done` needs its `intent`, `complete` needs the last step's pass; a card or prompt file
edited mid-run reads as CARD UPDATED (exit 8, "card changed mid-run") until a `refresh` line (the person's yes) pins the new card; `verify` accepts a card change only across such a line, whose `prev_card_sha` must equal the sha it replaces.

## The person-turn rule, and talk vs alone

- A **talk** step moves only on the person's typed command: `advance` needs an unconsumed
  `person{cmd:next}` with the same `--turn` (none: exit 3 "no person turn"; turn already used:
  exit 4). `back` always needs an unconsumed `person{cmd:back}` with its `--turn`.
- A **person line is consumed by its first use, whatever the result**: a failed check means the
  person types /next again. One person turn moves the run at most one step; typing /back
  twice with one turn id goes back one step.
- An **alone** step advances on a verified pass alone, as before; no person is needed.
- **The AI's own menu commands are gated (the person decides, even mid-run).** `resume`, `abandon`, `snooze` and `start-at` write only when the newest person prompt in `<run folder>/person.log` is NEWER than the run's last record line and has not already been used by another menu command — each person prompt id may serve exactly ONE menu command. Otherwise the command is refused (exit 3, "ask the person first") and nothing is written.
- Only `person-turn` writes `person` lines. Renaming a `.abandoned-` marker back revives
  nothing: `advance`, `back` and `person-turn` refuse once the record says `abandoned` (exit 4),
  and `verify` reports any line after `abandoned` as damaged.
- **Optional steps (the owner's yes, 2026-11-23): "if number four is pretty easy to fix let's just
  do that".** A talk step marked `"optional": true` may be skipped BY THE PERSON: when `advance`
  runs on a `person{cmd:next}` turn (same `--turn`, the normal turn gate) and the step's checks
  fail or its output is missing, the runner records a `pass` with `{"skipped": "by the person",
  "turn": <the turn's prompt id>}` and hands over as normal — no new command. Without a person
  turn it is refused exactly as today: the AI can never skip. A non-optional step is unchanged.
  The skip handover says `step <id> was SKIPPED by your /next (not finished: <codes>)`; `status --json` lists the
  skipped step ids under `"skipped"`. The replay rule accepts the skipped pass because it names the person turn;
  `verify` stays OK. Card validation accepts the boolean only — anything else is refused at `start` (exit 2), and an
  ALONE step marked optional is refused at `start` too (exit 2).
- Friction, not perfect enforcement: forging the record is a named bypass, and it shows as damage,
  a `person` line missing from `mover.log`, or a `reissue`/`abandoned`/`snoozed` line whose person
  prompt is missing from `person.log`.

## Exit codes

0 OK · 2 USAGE / cannot-evaluate / bad `--choice` · 3 CHECKFAIL (stage refused; also "no person
turn", "another window took over this run", unlogged person line in `verify`) · 4 NOTHING (no-op,
repeat turn, unfinished run on `start`) · 5 NORUN · 6 DAMAGED (record failed verification,
bad marker; `verify` also reports an unrefreshed card change) · 7 DANGLING (run `recover`) · 8 CARD UPDATED (card or prompt edited mid-run; `refresh`) · 9 GATED (the
gate's refusal; **enforce mode only**, so never in Round 1's watch mode).

**A job wrapper maps 4 to the cron stand-down code itself** — the runner's 4 means "nothing to do",
and the wrapper decides what that means to the scheduler.
