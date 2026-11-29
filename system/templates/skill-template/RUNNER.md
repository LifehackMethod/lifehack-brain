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
   and `checks`.
2. **The checks.** Every content check must be one the runner already knows: its own
   (`headings`, `min_words`, `code_word`, `extra`) or a delegated part (`forbid` →
   forbidden_content.py, `require_sections` → section_present.py, `order` → order_lint.py,
   `phase_gate` → phase_gate.py). A card naming a check whose part is missing is refused
   at `start` (fail-closed). "The file exists" is not a check.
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
   variant built in a temp dir.

## Commands (the ONE list; the docstring of `stage_runner.py` points here)

All take `--workdir DIR` (default: the current folder).

| Command | What it does |
|---|---|
| `start --card CARD [--run-id ID] [--opening-prompt ID]` | Begins a run (stores `card_sha`; `--opening-prompt` stores the person prompt id the run was started on, as `opening`, which `start-at` is tied to). Marker's run complete: the marker is renamed `.stage-runner.json.done-<run>` and a NEW run starts from step 1 (old code words fail). After `abandon`: starts a new run. An abandoned run revived by copying its `.abandoned-` marker back is set aside again the same way, and a NEW run begins. Run unfinished: exit 4. |
| `status [--json]` | Where the run is. `--json` adds `snoozed`, `abandoned` and `skipped` (the optional talk steps the person skipped). |
| `check` | Runs the current step's checks; writes nothing. |
| `advance [--turn T] [--via V]` | Checks the step, then hands over. |
| `back [--turn T]` | Re-opens the previous step, exactly one, with a fresh code word. |
| `person-turn --turn T --cmd next\|back` | Appends the person's typed command as a `person` line. The ONLY writer of `person` lines. A used turn id: exit 4. A finished run: exit 4. |
| `resume --choice continue` | Reissues the CURRENT step's instructions with a fresh code word ("update the Code word line in <out file>"). Half-done handover: exit 7 (run `recover` first); finished or abandoned: exit 4. Writes no pass/done. The old code word is then refused: "another window took over this run at <time>" (exit 3). Records the newest person prompt from `<run folder>/person.log` in its record line. The AI's own menu command is gated (see below): no fresh, unused person prompt → exit 3, "ask the person first". |
| `abandon --choice start-over` | Appends `abandoned` (with the newest person prompt) if the record verifies; always renames the marker to `.stage-runner.json.abandoned-<run>` (a COMPLETE run gets `.done-<run>`), even on a damaged record, unreadable card or bad marker. Deletes nothing; never writes pass/done/complete. Same menu gate as `resume`. The run folder must sit inside the marker's folder (resolved as `find_run` resolves it): a copied folder whose marker still names the original run renames its marker only and never appends to that record. |
| `refresh --choice continue` | A card or prompt file was edited mid-run (every other command says `CARD UPDATED`, exit 8, and moves nothing). On the person's yes ONLY: appends one `refresh {prev_card_sha, card_sha, card, code_hash, person}` line that pins the NEW card sha, issues a fresh code word and carries on AT THE SAME STEP; every earlier line stays as it was. Refuses (exit 3, nothing written) when the open step is no longer in the updated card or the card does not fit the steps already done; unchanged card: exit 4. Same menu gate as `resume`, plus: the question must have been shown (a `CARD UPDATED` report leaves `card-updated-seen.json` in the run folder holding that prompt id) and the newest person prompt must be a different, later one; the refresh line records it as `seen_on`. |
| `start-at --step N --choice carry-on [--carry-from DIR] [--via V]` | Opens a run at step N (2 or later) instead of step 1: "the person opened this design and the runner started it at step N; steps 1 to N-1 are carried in, not passed." Appends ONE `start_at {to, carried:[{id, sha256}], code_hash, choice, via, person}` line, issues a fresh code word for step N and prints its prompt. Only directly after `start` and only once (a run that has moved or already has a `start_at`: exit 4, nothing written). Each earlier step's out file (and `extra` files) must exist and pass that step's card checks, the code-word check skipped (no word was issued for a step the run never opened); the files come from `DIR` (copied into the run) or, with no `--carry-from`, are already in the run; a file that fails: exit 3, nothing copied or written. The sha is evidence, not a lock: a later `back` may legitimately edit a carried step. Same menu gate as `resume` (a logged person prompt newer than `start`, not used by another menu command; none: exit 3), and tighter: the prompt must be the OPENING prompt, the very one the `start` line recorded (`start --opening-prompt ID`, which only the skill builder's starter passes) and the newest one logged, so a later message (or a `start` with no opening prompt) cannot be used to jump (exit 3). The runner-command guard (`guard_run_commands.sh`) also refuses `start-at` from the AI's own Bash call; the starter calls it as a subprocess, which the guard never sees. A reused prompt gives exit 3 before the placement check (a run that has already moved gives exit 4 only when the prompt is the opening one). Writes no `person`, `pass` or `handover` line and never counts as a pass. `--step` outside 2 to the number of steps, or a wrong menu word: exit 2. |
| `carry-check --card CARD --step N --carry-from DIR` | Read-only, needs no run: would `start-at --step N` accept the files in `DIR`? Exit 0 yes; 3 no, naming the first step whose file is missing or fails. A starter asks this BEFORE it starts a run, so a refusal leaves no run behind. |
| `snooze --choice leave-it` | Appends `snoozed` (with the newest person prompt); the reader stays quiet for this run until a later `person` or `reissue` line (a later `resume` lifts it). Same menu gate as `resume`. |
| `recover` | Completes a handover that died between `intent` and `done`. |
| `verify` | Chain + replay rule + the mover's logs; writes nothing. Reports a `person` line whose turn is not in `<run folder>/mover.log` ("person line not written by the mover", exit 3); a `reissue`/`abandoned`/`snoozed`/`start_at` line whose recorded person prompt is missing from `<run folder>/person.log`, older than the record line before it, or already used by another menu line (exit 3); a changed or unreadable card (exit 6: this is `verify`'s code; every live command reports a changed card as CARD UPDATED, exit 8); a `refresh` line whose person prompt is the one its update question was shown on (exit 3); any record line after `abandoned` (exit 6). `verify --run <run folder>` reads a set-aside (abandoned) run directly, without a marker. The mover hook writes `mover.log` (one `prompt_id` per line) and `person.log` (`prompt_id` and unix time for EVERY person prompt while a run is open); the runner never does. |
| `statusline [--inner CMD]` | Reads Claude Code's status JSON; prints `RUN n/N stage (mode)`. |
| `--selftest` | The no-AI finish check. |

`--choice` is validated against the closed menu (`continue` / `start-over` / `leave-it`, each command
takes its own word); anything else is exit 2, "ask the person again".

## What the mover injects

On the person's /next or /back, the mover hook's injected text always starts with ONE line,
`full prompt: <run folder>/stage/NN.prompt.md; code word: RUN-XXXXXX`, taken from the runner's whole output
before any cap. The body below it is capped (about 4,000 characters); a cut-off body ends with
"full instructions in <that file>". The stage file masks the code word by design, so the first line is where
the current word lives after a cut-off (fixed 2026-11-24: a long prompt plus a /back used to lose it).

## Record events

`start` (with `card_sha`, and `opening` when given) · `person {turn, cmd}` · `pass` · `fail` · `handover` · `back` · `intent` ·
`done` · `complete` · `reissue {code_hash, choice}` · `abandoned {choice}` · `snoozed {choice}` ·
`refresh {prev_card_sha, card_sha, card, code_hash}` · `start_at {to, carried, code_hash, choice, via, person}` · `recover` (rolls back a half-done handover to a step the card no longer has; changes no state). Replay rule: a `start_at` is valid only as line 2, directly after `start`, once, on the person prompt the `start` line recorded as `opening` (any other prompt, or a `start` with none: DAMAGED), and must name a step 2 or later with `carried` exactly the card's earlier step ids (anywhere else, or not fitting the card: DAMAGED); a record line of an UNKNOWN kind is DAMAGED, never skipped; a forward `intent` needs a `pass` of the step it leaves since that step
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
bad marker; `verify` also reports an unrefreshed card change) · 7 DANGLING (run `recover`) · 8 CARD UPDATED (card or prompt edited mid-run; `refresh`).

**A job wrapper maps 4 to the cron stand-down code itself** — the runner's 4 means "nothing to do",
and the wrapper decides what that means to the scheduler.
