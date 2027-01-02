# converter: an old skill (or a skill-spec) in, a drafted skill folder out

Built for the skills reframe, Round 1 piece (d) (K-SCOPE G7, change-log K40/K41). The folder shape it
writes is `system/templates/skill-template/CONTRACT.md`.

## What it does

`convert.py` is Code+: code maps every part of the source it recognises, and a bounded model step is
asked only about what code cannot place.

| source | goes to |
|---|---|
| front matter `name`, `shape` | `SKILL.md` front matter (plus `skill`) |
| `description` | rewritten to start `Use when`; the original kept verbatim in `CHANGELOG.md` |
| outcome / purpose / intent paragraphs | `SKILL.md` `## Desired outcome` |
| role, human-in-the-loop split | `frame.md` `## Code does / model does` |
| per-turn anchor, how it talks | `references/voice.md` (every step's `## Read` points to it) |
| hard lines / nevers | `frame.md` `## Never do`; `wiring.md` `## Hard rules` says what holds them |
| `STAGE N — Title` sections, or spec `**Step N — NAME** · KIND` lines | `card.json` stages + `prompts/<id>.md` (verbatim under `## Do`) |
| a blockquote brief after a helper / `subagent_type` mention | `prompts/subagents/<name>.md` (verbatim under `## Task`) |
| tools named (`*.py`, `*.sh`, backticked `/skills`, `subagent_type`; ⛔ `/skills` stands for any slash command, not a folder) | `wiring.md` `## Tools`, each with whether it resolves |
| backticked `.md`/`.json` paths | `wiring.md` `## Write targets` |
| end cap | the last step's prompt |
| decisions / open questions / history | `decisions.md`, `CHANGELOG.md` |
| other files in the old folder | `tests/` (test scripts, fixtures), `scripts/`, `references/` (copied byte for byte) |
| quoted trigger phrases in the description | `tests/routing-eval.jsonl` (should-fire cases) |
| anything else | the model step; if it answers `could not map` (or is off), `references/unmapped-from-source.md` |

The model step (`model_step_brief.md`, tier `medium` by default, called through
`system/tools/model.lib.sh`) answers each item with ONE value from a fixed list that always includes
`could not map`. Code throws away any answer outside the list and enforces the kind/mode pairing of
CONTRACT §2 (`HIS STOP` ⇒ talk; `CODE`, `WORKFLOW` ⇒ alone). It also decides each step's kind and mode;
code's own guess stands when the model cannot.

Labels: verbatim source text sits under a `<!-- source: FILE:A-B -->` comment and keeps its own labels;
every line the converter writes itself ends `[machine guess]`; an empty section says so in words.
Headings inside moved text become bold lines so they do not break the target file's headings.

At birth it calls `system/parts/review_mark.py drafted <out>` with the template version
(`template-version.txt`) and `conform.rules_version()`, the same sources as `new-skill.sh`.

## Proof: `loss_check.py`

Pure code. It reads the source and the output itself and logs every source condition as **kept**,
**moved to X**, or **dropped because Y** (a drop counts only if the converter's ledger declared it with
a reason; those drops are confirmed in the desk's top conversation). Anything else is **LOST** and the
check fails. Every tool the source names must also appear in `wiring.md` `## Tools`.

## Use

```
python3 convert.py --skill <old-skill-folder> --out <new-folder> [--spec <skill-spec.md>] [--model off|small|medium|large] [--log-dir <dir>]
python3 loss_check.py --skill <old-skill-folder> --out <new-folder> --ledger <log-dir>/ledger.jsonl [--log-dir <dir>]
python3 -m unittest discover -s tests -v
```

`--out` must be new or empty and never inside the source folder (the live skill is only read). The log
directory (default `<out>.convert-log/`) holds `ledger.jsonl`, `model-step.jsonl`, `summary.md`, and the
loss check's `loss-log.jsonl` / `loss-log.md`. Tests that stamp set `LIFEHACK_STAMP_LIST` to a temp file
so a test folder never lands on the real stamped-folder list.

## Limits (known)

- Routing is by heading and bold-lead words; a source written in another shape will send more to the
  model step or to `unmapped-from-source.md`. That is the honest failure, not a silent one.
- Step checks are guessed (`min_words: 40`, headings the step text names as sections, `judgment: person`
  on `HIS STOP`); they are listed in `frame.md` `## Decisions` for review.
- The model step's answers vary between runs (it is a model); each run's answers are in `model-step.jsonl`.
- `loss_check` matches by normalised text: it proves each line is somewhere, not that it is in the best place.

## Counting

Each conversion adds one `draft` row to the build counters (`../build_counters/README.md`). A `--no-birth` run
is not counted unless `LIFEHACK_BUILD_COUNTERS` names a file.
