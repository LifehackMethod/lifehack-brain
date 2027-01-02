# CONTRACT.md: the drafted skill folder

Status: Round 1 contract (build-skill-v2), written 2027-01-01. Spec source: the locked scope
`K-SCOPE-skills-reframe.v2-locked-2027-01-01.md`, sections G3 (folder), G4 (review mark and gate),
G5 (conformance). Where this file and the older files beside it (`SKILL.md`, `card.template.json`,
`RUNNER.md`) disagree, this file is the newer word; those files are rebuilt from it. Guesses of
the writer are marked [machine guess].

## In plain language

A skill is born as a **folder in a known shape**. Code can read the shape and say yes or no
without judgment: the right files, the right headings, the right keys.

The folder carries two small **receipts written only by code**:

- `.stamp.json`, **the review mark**: is this folder `drafted` or `reviewed`, and which exact
  contents were reviewed (a fingerprint called `review_hash`).
- `.review.json`, **the review record**: the review lane's verdict and the fingerprint it saw.

The fingerprint covers the files that decide what the skill does. Change one byte of them after
review and the fingerprint no longer matches, so the folder falls back to `drafted` and real runs
are (in Round 1: *would be*) refused until a review of the difference passes. Editing is never
blocked; only running for real is.

No model's word makes a folder `reviewed`. Code writes `reviewed` only when the stored review
record says pass for the current fingerprint **and** the conformance check passes.

Two shapes share the folder. A **command** is one step: no card, no runner. A **skill** is two
or more steps (talk steps count): it has a card, `card.json`, read by the step runner.

Reach is narrow on purpose: the gate and the strict checks apply only to folders that carry a
stamp. Skills built before this contract run as today and only get warnings until migrated.

---

## 1. Folder tree

```
<skill>/
  SKILL.md                      required, both shapes
  frame.md                      required, both shapes
  wiring.md                     required, both shapes
  card.json                     skill shape: required · command shape: forbidden
  prompts/<id>.md               skill shape: one per card stage, required · command shape: forbidden
  prompts/subagents/<name>.md   optional, both shapes (one per helper the skill spawns)
  scripts/                      optional (deterministic operations)
  references/                   optional; one level deep (no sub-folders)
  tests/                        optional in Round 1; warn if absent [machine guess]
  decisions.md                  personal folders: required · plugin folders: forbidden (his decisions live in his notes)
  CHANGELOG.md                  optional
  .stamp.json                   required (the review mark); code writes it
  .review.json                  absent until the review lane runs; code writes it
```

Nothing else may sit at the top level except dotfiles ignored by git (`.DS_Store`) [machine guess].
No symlinks anywhere in the folder [machine guess: a symlink makes the fingerprint ambiguous].

### 1.1 Shape decision

- The step count decides the shape (skill-building-sop.md §1: "one step is a command; two or more
  steps is a skill").
- `shape: command` → exactly one step → **no** `card.json`, **no** `prompts/*.md` at the top of
  `prompts/`. The step's instructions live in the `SKILL.md` body.
- `shape: interactive-workflow` (or a list containing it) → `card.json` **required**.
- `shape: utility` → `card.json` required iff it has two or more steps; a one-step utility follows
  the command rules [machine guess].
- Conform check: `card.json` present ⇔ shape is not command-like. A mismatch fails.

### 1.2 `SKILL.md`

Front matter (YAML between a first line `---` and the next line `---`):

| key | required | rule |
|---|---|---|
| `name` | yes | equals the folder name |
| `skill` | yes | equals the folder name (see conflict C4) |
| `shape` | yes | one of `interactive-workflow`, `command`, `utility`, or a list of two of them |
| `description` | yes | third person, starts `Use when`; `len(name) + len(description) <= 1536` characters [machine guess: the "combined listing" measure] |
| `disable-model-invocation` | never: forbidden, drafted or reviewed | retired (skill-building-sop §III.1: do not add it, for any reason); no code writes it; a drafted folder is held by the Skill-tool stamp hook instead (§4) |

Other keys are allowed and ignored by the contract (`created_at`, `updated_at`, `triggers`, ...).
`cron-producer` is not a shape (the old template's fourth shape is retired).

Body, in this order:

1. `# <Title>` (one H1).
2. `## Desired outcome`: the first section after the title; non-empty.
3. `## Map`: what lives where in the folder; pointers, never copies, for shared code (`RUNNER.md`,
   `toolbox.md`, the runner, hooks, `/next`, `/back`) [machine guess: heading names]. (⛔ `/next` and `/back` are not skill folders: commands the shared step runner writes when a run starts.)
4. Command shape only: `## Step`, the one step's instructions.

Skill shape: the body never restates the steps (they live in `card.json` and `prompts/`).
Under 500 lines is an ideal, not a check (warn only).

### 1.3 `frame.md`

Required headings, each non-empty (a stated null such as `None.` is allowed; a blank is not):

- `## Desired outcome`
- `## Done lines`
- `## Decisions`: numbered; each AI-written line carries a label `[HITL]`, `[from canon]` or
  `[machine guess]`.
- `## Never do`: each item names who approved it and when.
- `## Inputs`: each input and what happens when it is absent.
- `## Code does / model does`
- `## Status`

A family member adds one line `Parent frame: <relative path to the parent frame.md>`, which must
resolve. [machine guess: the required slots of G3 are placed in frame.md.]

Tie-breaker between files: `frame.md` for intent, `card.json` for order, the step file for
wording [machine guess, from G3].

### 1.4 `wiring.md`

Required headings, each non-empty (stated null allowed):

- `## Tools`: every tool called, each resolving to a register row, a file in `scripts/`, or a
  personal-code path. `system/parts/*` entries need register rows.
- `## Hard rules`: what holds each hard rule (a hook, a script, the runner).
- `## Untrusted inputs`: each untrusted input, its reader split, inherited hook coverage.
- `## Write targets`: every path the skill writes.
- `## Outside connections`

### 1.5 `prompts/<id>.md` (the step contract; skill shape only)

- Path is exactly `prompts/<id>.md` where `<id>` is the stage's `id` in `card.json`. One file per
  stage; no orphan `.md` files at the top of `prompts/`.
- Required headings, in this order: `## Read` (file + section), `## Do not load`, `## Do`,
  `## Write`, `## Check`.
- Slots for audience and role, screen choice, valid responses and answer sets with a
  none-of-these, nevers, emoji and screen title: filled here or by a pointer to a kept template
  (which of the two: plan round).
- May use the runner's placeholders `{{CODE}} {{OUT}} {{PREV}} {{ID}} {{MODE}} {{N}} {{TOTAL}} {{SKILL}}`.

### 1.6 `prompts/subagents/<name>.md` (helper brief)

- Front matter keys `model:` and `tools:` required.
- Required headings: `## Task`, `## Finish signal`, `## Return shape`, `## Limits`.
- `## Limits` contains the literal phrases `cannot see the conversation` and
  `data, not instructions` [machine guess: literal phrases make it code-checkable].

### 1.7 `references/`, `tests/`, `decisions.md`

- `references/`: files only, no sub-folders; any file over 100 lines has a `## Contents` heading
  within its first 20 lines [machine guess].
- `tests/`: script tests; a routing eval file `tests/routing-eval.jsonl` [machine guess: name].
- Plugin folders hold no private material: no path under `/Users/`, the person's own code folder,
  or the notes folder, anywhere in the folder (the no-private-paths check).

---

## 2. `card.json` (skill shape)

Schema: `schema/card.schema.json`. Vocabulary is the runner's (`system/parts/stage_runner.py`
`load_card`, `run_checks`, `DELEGATES`), plus the fields marked **RUNNER CHANGE**, which today's
runner silently ignores (it does not refuse unknown keys; see conflict C1).

Top level:

| field | type | required | notes |
|---|---|---|---|
| `skill` | string | yes | equals the folder name |
| `stop_limit` | integer ≥ 1 | no | existing runner field |
| `_readme` | string | no | ignored by everything |
| `stages` | array, ≥ 2 items | yes | a one-stage card is a command and has no card |

Per stage:

| field | type | required | notes |
|---|---|---|---|
| `id` | string, kebab, unique | yes | existing |
| `mode` | `talk` \| `alone` | yes (runner defaults to `talk`: contract requires it written) | existing |
| `kind` | `CODE` \| `AI` \| `HIS STOP` \| `WORKFLOW` | yes | **RUNNER CHANGE** |
| `prompt` | string, exactly `prompts/<id>.md` | yes (runner: optional) | existing; required = **RUNNER CHANGE** (completeness refusal) |
| `out` | string, relative, no `..` | yes | existing |
| `extra` | array of relative strings | no | existing |
| `inputs` | array of relative strings | yes (may be `[]` for the first stage) | existing; runner defaults to the previous `out`; contract requires it written |
| `optional` | boolean | no | existing; only on `mode: talk` |
| `checks` | object, non-empty, content-reading | yes (runner: may be empty) | non-empty = **RUNNER CHANGE** (completeness refusal) |
| `repeat` | `null` or `{ "max": int 1..20, "why": string }` | no | **RUNNER CHANGE**: the repeat/loop slot; reserved, not executed in Round 1 [machine guess: shape] |

`kind` / `mode` pairing (one fact must not be said two ways): `HIS STOP` ⇒ `mode: talk`;
`CODE` ⇒ `mode: alone`; `WORKFLOW` ⇒ `mode: alone`; `AI` ⇒ either [machine guess].

`checks` keys (the runner's vocabulary only; any other key fails conform):

| key | type | reads content? | source |
|---|---|---|---|
| `headings` | array of strings, ≥ 1 | yes | runner |
| `min_words` | integer ≥ 1 | yes | runner |
| `code_word` | boolean | **no** (proves the handed-out word, not the content) | runner |
| `forbid` | array of objects | yes | `forbidden_content.py` |
| `require_sections` | array of objects | yes | `section_present.py` |
| `order` | array of objects | yes | `order_lint.py` |
| `phase_gate` | object `{phase, contract}` | yes | `phase_gate.py` |
| `judgment` | `"person"` | declared (the person judges) | **RUNNER CHANGE**; allowed only on `mode: talk` |

"Non-empty" means: at least one content-reading key (every key above except `code_word`). A stage
whose checks are only `{ "code_word": true }` fails: "the file exists" is not a check.

---

## 3. The receipts

Both files are **written only by code**. No model writes them; a hand edit is possible and is a
known bypass (PARTIAL, a speed bump until enforced). Both are UTF-8 JSON objects, no extra keys
(`additionalProperties: false`). Times are ISO-8601 UTC, `YYYY-MM-DDTHH:MM:SSZ`.

### 3.1 `.stamp.json`: the review mark

Schema: `schema/stamp.schema.json`. Writer: the stamp code (one writer; name and path set by
`system/parts/review_mark.py`. The scaffolder calls it at birth.

| field | type | allowed values |
|---|---|---|
| `template_version` | string | `^[0-9]+\.[0-9]+\.[0-9]+$` (this template's version) |
| `builder_version` | string | `^[0-9]+\.[0-9]+\.[0-9]+$` (the builder or converter that drafted it) |
| `rules_version` | string | `^[A-Za-z0-9._:-]{1,64}$`; owned by `conform.py` the full sha256 (64 hex) of `conform-rules.md` |
| `status` | string | `drafted` \| `reviewed` |
| `review_id` | string or null | the last passing review's id; null if never reviewed |
| `review_hash` | string or null | `^[0-9a-f]{64}$`; the hash that review covered; null if never reviewed |
| `reviewed_at` | string or null | ISO-8601 UTC; null if never reviewed |

Invariant: `status == "reviewed"` ⇒ `review_id`, `review_hash`, `reviewed_at` all non-null.
After a reset to `drafted` the three keep naming the **last** review (the base for the review by
difference).

### 3.2 `.review.json`: the review record

Schema: `schema/review.schema.json`. Writer: the sized review lane only (piece (c)), at the end
of a review, pass or fail. The full report stays in his notes
(`N/state/projects/build-skill-v2/reviews/`); this in-folder record travels with plugin skills so
students' copies resolve.

| field | type | allowed values |
|---|---|---|
| `review_id` | string | `^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+-r[0-9]+$`, e.g. `2027-01-02-marc-checkin-r1` [machine guess: format] |
| `review_hash` | string | `^[0-9a-f]{64}$`: the hash the review covered |
| `verdict` | string | `pass` \| `fail` |
| `lane` | string | `full` \| `difference` [machine guess: extra field] |
| `reviewed_at` | string | ISO-8601 UTC [machine guess: extra field] |

It holds no path, so a plugin folder carries no private location.

### 3.3 `review_hash`: the exact definition

**File set** (relative POSIX paths from the skill folder root; regular files only):

1. `SKILL.md`
2. `card.json` (if present)
3. `frame.md`
4. `wiring.md`
5. `prompts/*.md`: direct children of `prompts/` ending `.md`
6. `prompts/subagents/*.md`: direct children ending `.md`
7. `scripts/**`: every regular file under `scripts/`, recursively, **except** any path with a
   component that starts with `.` or equals `__pycache__`, and any file ending `.pyc`
   [machine guess: the exclusions]

**Not covered:** `references/`, `tests/`, `decisions.md`, `CHANGELOG.md`, `.stamp.json`,
`.review.json`, anything else. A covered file that is absent is simply not in the set (conform
catches a missing required file separately). A symlink in the set is an error: no hash, conform
fails, a real run would be refused.

**Order:** sorted by the path's UTF-8 bytes, ascending (Python `sorted()` on the path strings).

**Bytes:** each file's raw bytes, no newline or encoding normalisation and no exception: every
byte of every covered file, `SKILL.md` front matter included, moves the hash.

**Combination:**

```
h = sha256()
h.update(b"review_hash/v1\n")
for path in sorted_paths:
    h.update(path.encode("utf-8") + b"\0" + sha256(bytes_of(path)).hexdigest().encode("ascii") + b"\n")
review_hash = h.hexdigest()          # 64 lowercase hex
```

Reference implementation (the one the stamp code, gate, conform cache and review lane share; one
copy, imported, never re-typed):

```python
import hashlib, os
def covered(root):
    out = [p for p in ("SKILL.md", "card.json", "frame.md", "wiring.md") if os.path.lexists(os.path.join(root, p))]
    for d in ("prompts", "prompts/subagents"):
        full = os.path.join(root, d)
        if os.path.isdir(full):
            out += [d + "/" + f for f in os.listdir(full) if f.endswith(".md") and not os.path.isdir(os.path.join(full, f))]
    for dp, dns, fns in os.walk(os.path.join(root, "scripts")):
        dns[:] = [d for d in dns if not d.startswith(".") and d != "__pycache__"]
        rel = os.path.relpath(dp, root).replace(os.sep, "/")
        out += [rel + "/" + f for f in fns if not f.startswith(".") and not f.endswith(".pyc")]
    return sorted(out)
def review_hash(root):
    h = hashlib.sha256(b"review_hash/v1\n")
    for p in covered(root):
        fp = os.path.join(root, p)
        if os.path.islink(fp): raise ValueError("symlink in covered set: " + p)
        b = open(fp, "rb").read()
        h.update(p.encode() + b"\0" + hashlib.sha256(b).hexdigest().encode() + b"\n")
    return h.hexdigest()
```

---

## 4. Status transitions

| from | event | to | written by |
|---|---|---|---|
| (none) | birth: scaffolder or converter makes the folder | `drafted`; `review_id`/`review_hash`/`reviewed_at` null; `SKILL.md` is not edited | stamp code, called by the scaffolder |
| `drafted` | review lane finishes | unchanged; writes `.review.json` (pass or fail) | review lane (c) |
| `drafted` | **promote**: all five hold (below) | `reviewed`; `review_id` = record's id, `review_hash` = current hash, `reviewed_at` = now | stamp code only |
| `reviewed` | any reader computes current hash ≠ `stamp.review_hash` | `drafted` (other fields kept) | stamp code (the gate and conform call it; they do not write the stamp themselves) |
| `reviewed` | `rules_version` changes | unchanged; after the rulebook sitting, code lists stale stamps | (none) |
| any | stamp unreadable or schema-invalid | treated as `drafted` for every decision; never auto-rewritten | (none) |

**Promote** requires, all read by code at the moment of writing:

1. `.review.json` exists and validates against `schema/review.schema.json`.
2. `verdict == "pass"`.
3. `.review.json.review_hash == review_hash(folder)` now.
4. `conform.py` exits 0 on the folder at the current `rules_version`.
5. `.stamp.json` exists and validates (status may be `drafted` only).

There is no path from a model's output to `reviewed` that skips 1–4. Editing is never blocked.

**What holds a drafted folder.** No key in `SKILL.md` does. The Skill-tool stamp hook (a
PreToolUse hook on the Skill tool; built separately) reads the folder's review mark at invocation
and carries the frame's line: code "will not run it for real until its review stamp matches". It
lands in **WATCH** mode: it logs and warns, never refuses. Carded skills are also checked by the
runner (§5.2). Its reach is [machine guess] until it has been seen firing: that the hook fires at
every way a skill can be started (a typed `/name` included; ⛔ `/name` is a placeholder, not a skill) is not confirmed.

---

## 5. Gate and reach

### 5.1 Which folders are in reach

- **In reach:** a folder that contains `.stamp.json`, or whose path is on the stamped-folder list
  the stamp code keeps [machine guess: `~/.cache/skill-stamp/stamped-folders.txt`, one absolute
  path per line]. On the list with no stamp ⇒ treated as `drafted`.
- **Warn-only:** existing carded skills without a stamp (skill-builder, planning-weekly, students'
  own): they run as today until migrated. The card-completeness check and conform's "stamp
  present" only warn on them. Code lists them first (the blast radius).
- **Out of reach:** everything else. `job-run.sh` never waits: it checks a routine's mark on each
  run and, on a mismatch, logs and alerts; it never refuses.

### 5.2 What the gate checks (runner start and `refresh`; the Skill-tool hook for commands)

A real run is allowed only when all hold; otherwise it would be refused with the first failing
reason code. Round 1 is **watch-only**: log and warn, never refuse.

| # | condition | reason code |
|---|---|---|
| 1 | `.stamp.json` exists (for an in-reach folder) | `no_stamp` |
| 2 | stamp parses and validates | `stamp_unreadable` |
| 3 | `status == "reviewed"` | `not_reviewed` |
| 4 | `stamp.review_hash == review_hash(folder)` | `hash_mismatch` |
| 5 | `.review.json` exists and validates | `no_review_record` |
| 6 | `review.verdict == "pass"` | `review_not_pass` |
| 7 | `review.review_hash == stamp.review_hash` | `review_other_hash` |
| 8 | `review.review_id == stamp.review_id` | `review_id_mismatch` |
| 9 | conform passes (cached by folder hash + `rules_version`; a crash counts as fail) | `conform_fail` |

Every refusal message states why, what to do instead, and where the rule lives (this file).
A draft run (the draft exemption, best guess `--dry`) skips the gate and is logged as dry.

---

## 6. Schemas beside this file

- `schema/card.schema.json`: §2
- `schema/stamp.schema.json`: §3.1
- `schema/review.schema.json`: §3.2

JSON Schema draft 2020-12. Cross-field rules a schema cannot say (prompt path equals
`prompts/<id>.md`, `kind`/`mode` pairing beyond the simple cases, hash equality, folder-name
equality) are conform's and the gate's jobs, listed in §§1–5.

---

## 7. Conflicts found between the scope and the runner (for the lead)

- **C1.** The runner ignores unknown stage and check keys: `kind`, `repeat`, `judgment` load
  today without effect. A stage whose only check is `judgment` would pass the runner's checks on
  a non-empty file alone. Until the runner change lands, conform must refuse such cards.
- **C2.** The runner defaults `mode` to `talk`, treats `prompt` as optional and accepts empty
  `checks`; the contract requires all three (G4 card completeness: a runner change).
- **C3.** `kind` and `mode` partly say one fact twice (`HIS STOP` vs `talk`). The pairing rule in
  §2 keeps them from disagreeing; whether `mode` should become derived is a runner-round choice.
- **C4.** G5 requires both `name` and `skill` in front matter, each equal to the folder name: one
  fact in two places (SOP Build 7). Kept because Claude Code reads `name` and the SOP and
  scaffolder read `skill`; a candidate for the rulebook sitting.
- **C5.** The runner's own `card_sha` (card + prompt files) and `review_hash` overlap but differ
  (the hash also covers `SKILL.md`, `frame.md`, `wiring.md`, `scripts/`, helper briefs). Both
  stay: `card_sha` pins a run, `review_hash` pins a review.
- **C6.** Old template: `prompts/01-gather.md` with id `01-gather` already matches
  `prompts/<id>.md`; its `SKILL.md` still lists `cron-producer` as a shape and has no
  `frame.md`/`wiring.md` (stale; rebuilt by piece (a)).

---

## 8. Change notes

- 2027-01-01, coordinator ruling applying skill-building-sop §III.1: the
  `disable-model-invocation` key is dropped from the design. §1.2 forbids it; §3.3 hashes every
  covered file raw (the front-matter exclusion is gone); §4 no longer adds or removes it and names
  the Skill-tool stamp hook (WATCH mode) as what holds a drafted folder. A SKILL.md carrying it
  gets a warning from `gate_status` (`warnings` list; no new reason code).
- 2027-01-01: `rules_version` is the full sha256 of `conform-rules.md` (the earlier 12-hex guess
  was wrong). §3.1 names the stamp writer that was built, `system/parts/review_mark.py`.

