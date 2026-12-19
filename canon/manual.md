---
topic: [system-architecture]
title: "Lifehack Manual — how the whole system works together (middle altitude)"
record_type: reference
desk: root
created_at: 2026-07-21
updated_at: 2026-11-14
status: active
authority: user
---

# Lifehack Manual — the middle-altitude how-to guide

> LADDER: MANUAL (how it works together). up → the map ; full mechanics → the component pages in `canon/components/`

> **What this is (the MIDDLE altitude of the self-schematic — renamed from `flow-registry.md` 2026-07-22).**
> A **manual**: a medium-density, ~5,000-ft description of how the whole Lifehack system works and
> operates **together** — how the parts combine into outcomes. It is DESCRIPTIVE, not a dumb index and
> not the weeds. It does **NOT** get into how each individual part works step-by-step — that lives one
> level down.
>
> **The three altitudes (the operator, locked 2026-07-22):**
> - **TIP = a MAP** — a bare schematic (boxes · arrows · pointers) that sits whole inside the harness brief, the plugin's root `CLAUDE.md`, delivered at session start by the plugin's SessionStart hook. There are no per-desk copies. Loads every session.
> - **MIDDLE = this MANUAL** — how the system works together at 5,000 ft. One medium file. On-disk, on-demand.
> - **BASE = an ENCYCLOPEDIA** — the old per-element files, one deep entry per load-bearing element, archived 2026-11-22 to `archive/organism-elements-v1-2026-11-22/` and no longer maintained. New pages are component pages in `canon/components/`, one per part: a spec is written first, as the same document, and flips to its component page once the part is built and hooked in, only when every "to prove" item has a real check (`canon/v2-architecture-vision.md`, "Component page"; Enver, 2026-11-21).
>
> **Scope = the WHOLE architecture** (the operator 2026-07-19): skills · hooks · tools · system files · memory ·
> desks · Cron and Alarms (scheduled jobs) · the security plane — and how they combine. Not a skill-map; skills are one slice.
>
> **★ AUTHORED 2026-07-24 (N5):** the middle "how it all works together" layer is now filled — a ranked
> index of the parts + a typed INTEROP SEAM entry per non-trivial element, derived from each element's own
> INTEROP SEAMS; The 49 element files (plus one history file) were archived 2026-11-22 to `archive/organism-elements-v1-2026-11-22/`. The map (tip) is a
> regenerated slice of this manual + the element STORES tables (N6).

## How this manual + the encyclopedia are maintained (the human/machine split — LOCKED)

The organism principle: **meaning is human-authored; facts are machine-computed.** Held *in the
format itself*, so it can be checked:

- **`## AUTHORED` (human-only).** The meaning of an element — its trigger, hand-off narrative, ports,
  intent, current-vs-target, interop seams. **Only a human edits this.** No script, and no auto-downgrade,
  ever writes inside an AUTHORED block. When a cited source file changes, the system **NUDGES** a human to
  re-author; it never rewrites the meaning itself.
- **`## AUTO-COMPUTED` (machine-only).** The facts: each part's label and its receipt (what was checked, when,
  and the result). The checking code writes the receipt; a model must not write it (approved by Enver, 2026-11-14).

Kept live by **detect-and-nudge**, redundant channels (split by blast radius): the in-session PostToolUse
nudge (Feature 1.4) · the Archivist weekly drift-check (Feature 2.1) · the skill `flow:` frontmatter field (Feature 2.3).

**Format:** the base encyclopedia-entry format (the `## AUTHORED` / `## AUTO-COMPUTED` skeleton) is locked
in `canon/map-format-specs.md`; each entry lives in this manual's ELEMENT ENTRIES section; the old per-element files were archived 2026-11-22.
✅ `canon/map-format-specs.md` is here — verified on disk 2026-08-15. It landed alongside the manual
and the element entries it governs, so the format lock above is checkable, not just asserted.

## THE LABELS (system-wide — a label is earned by a dated check, not assumed)

> The whole point is to stop the system lying about what its friction does (the `validate_on_write`-was-inert
> lesson). A label is a claim about what a part does. A LIVE label must rest on a dated check that watched the
> part work, checked by kind: guards by the fire test, tools by a watched live caller, skills by one real run with
> the person present, desks by tile and diary seen in V2 (approved by Enver, 2026-11-14). Registered is not live.
> Labels written before the 2026-11-14 proof rule are unverified until the stamp machinery dates them.

### THE LABEL GRAMMAR — LOCKED 2026-07-28 (the operator's ruling, S1.1 T1.3 / D-1)

```
maturity_label: <BASE>[·gap][ [provisional]][ (honor)]
                  ^^^^  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                machine   HUMAN-OWNED annotations
```

- **`<BASE>` — one of `LIVE` · `PARTIAL` · `DORMANT`.** Earned by a dated check (see above). The checking code
  writes the receipt (what, when, result). The label points to its receipt, and once the receipt is past its
  window the label reads "unproven".
- **The suffixes — human-owned; the machine must not touch them (approved by Enver, 2026-07-28: THE LABEL GRAMMAR
  above).** `·gap` = a documented fail-open exists alongside a working guard · `[provisional]` = authored but not
  yet independently reviewed · `(honor)` = written in prose only, no hook behind it. A part labelled `LIVE (honor)`
  is `PARTIAL` (approved by Enver, 2026-11-14).

**Why the split:** it makes both lies structurally impossible. The machine cannot overwrite a
human's judgement about a known hole, and a human cannot type a green the fire test did not earn.

**Why NOT one flat controlled vocabulary:** collapsing suffixes into the base would either destroy
the human annotations or force the machine to reason about them. Two fields with two owners is the
smaller, honest move.

**When several guards back ONE element (D-2, LOCKED): the WEAKEST result wins.** One dark guard
drags the element down rather than being outvoted by healthy siblings — the conservative direction,
because this map exists to prevent false greens. Implemented in `write-labels`.

**All 49 element pages were normalised to this grammar on 2026-07-28 (those pages are now archived in `archive/organism-elements-v1-2026-11-22/`)** (4 were malformed: a trailing `#`
comment, a `[TO BE COMPUTED]` placeholder, a `PENDING`, and a leading double-space). Anything the
writer cannot govern is REPORTED, never silently skipped.

- **LIVE** — a dated check watched the part work (by kind, above), its receipt is inside its window, and every
  guard it relies on is git-tracked and ships with the plugin. A guard that is not git-tracked cannot be LIVE.
- **PARTIAL** — the part runs and produces its outcome, but at least one claimed friction point is prose only
  (no hook behind it), OR is not git-tracked, OR its check does not pass, OR it depends on a human step that may
  not happen. `LIVE (honor)` is PARTIAL. Honest "works, but not everywhere/always guaranteed."
- **DORMANT** — built, not in use.
  *(TARGET was dropped; intent goes to the debt ledger. Its old definition moved to manual.history.md, 2026-11-14.)*

**Downgrade:** when a cited `generated_from` file goes missing, a check that passed now fails, or a receipt passes
its window, the label goes down or reads "unproven". It does not go up silently; a part returns to LIVE only with a
new passing check and receipt. The checking code writes only inside `## AUTO-COMPUTED`.

---

## THE THREE COMPROMISES — what this system deliberately is NOT (a feature, not a bug)

> Written into the map 2026-07-28 (organism-audit S1.3 T3.2). A reader — especially a second
> person being handed this system — will notice these and assume they are oversights. They are
> not. Each is a deliberate trade, and each has a **compensating rule** that makes the trade safe.
> Naming them here is the point: an unstated compromise reads as a defect, and a second person
> would "fix" it.

### 1. The three tiers, named for what they actually are here

Most systems this shape have a presentation layer, a business-logic layer and a database. This
one owns two layers — shared code and business logic — and serves one interface; rendering is
delegated to whatever displays it (canon).

- **Presentation** is not a layer the system owns. The system owns two layers and serves a contract to a third
  it does not own (canon). Status reaches a person through tiles written by one writer, the status line, and
  phone texts; any dashboard is the person's own.
- **Business logic** = **skills · hooks · `system/tools/`** *plus the LLM session itself*. This is
  the answer to "where is the code layer": a skill is executable procedure written in prose, a
  hook is executable policy written in bash, and the running session is the interpreter. The
  logic is not all in files, and that is intentional — it is what makes the system adaptable
  without a deploy.
- **Data** = deliberately thin files a person can open, diff and correct: content in the brain folder (local
  first, with Drive as backup), code in git. Live databases and files that programs rewrite constantly sit in a
  fourth, unsynced local folder (canon/data-layout.md).

**The lifecycle that follows from the git/Drive split:** `git pull` replaces the git side wholesale —
every tracked file, this manual and the map in `CLAUDE.md` included — and never comes near the Drive
side, because the brain folder was never inside the folder a pull writes into. A person's own machinery stays
out of the plugin repo: personal skills go in `~/.claude/skills/<name>/` by default, and standalone scripts go in
one personal code folder (canon). A symlink from `~/.claude/skills/` to a skill folder kept in Drive is a
recommended option, not a requirement; check its effects on Drive or GitHub syncing before adding one (canon). Full account, including the discovery test and the
`~/.claude/` gap: `system/organism/elements/where-things-live.md`. ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)

### 2. What compensates: ASSERT the output, don't just report success

The cost of the choices above is that nothing is type-checked and nothing fails loudly on its
own. So the system's central discipline is: **every automated thing must ASSERT its own output,
never merely report that it ran.** "Pushed 2 files", "sweep complete", "exit 0" are the tool
describing its intent, not the world. Read the result back and check it.

**The standard door is `emit_status.py` → `<brain>/status/<producer>.json`** (canon/data-layout.md).
Self-tests, fire-tests and receipts report through it. For a scheduled job, health is its own runner state, the
break-and-recovery texts and the session-start line; a tile is optional (CRON AND ALARMS below). Tiles are
written at run time under the brain folder, not committed.

This is not theory. Every green-illusion this project has found came from a component that
reported success while producing nothing observable: a dashboard tile "going amber" rendered in
black ink · a token table reading 0.0% · a watchdog dead 11 days behind a green board · a fire-test
script that had been RED for 16 days with nobody reading it · a status gate whose "NOT READY"
string contained the word "READY" and so never fired, for a month, costing a real overbill.

### 3. Single-rider by design — and the git rule that follows from it

Each installer runs **one single-tenant instance**, with one owner (canon). No multi-user auth, no roles, no locking beyond a lock dir,
no on-call. That is correct for what this is, and it is why a circuit breaker that "disables
until a human resets it" silently means *off forever* here — there is no rota to catch it.
The breaker in `pulse.sh` (Linux and Windows only) trips into a doubling backoff with a half-open retry, not a
tombstone.

The system is built and intended for one computer. Running more is not prevented; a person may build that as
their own layer on top.

The one place single-rider is NOT true is the **git clone**, where the operator runs ~7 concurrent
Claude windows against one working tree. So: **stage by explicit path, always.** `git add -A`,
`git add .`, `git commit -a` and the rest of the everything-add class are hook-blocked
(`guard_git_add_class.sh`) because in this clone "add everything" is never your own work — it is
everyone's. A scoped directory add stays allowed; it is deliberate. And in a shared tree,
`git status` is not a record of what YOU changed: diff against the commit you expect, not HEAD.

---

The CODE/LLM SEAM chapter (2026-08-09, provisional) was retired on 2026-11-07; its text is in manual.history.md.

## THE RANKED ELEMENT LIST — the index (each links DOWN to its encyclopedia entry)

> The load-bearing components in rank order. Each: **slug** *(scope)* — its label (earned by a dated check; see THE LABELS) → its base file. A `↓ #slug` means a full middle-altitude entry exists below; trivial parts get this index line only (per `map-format-specs.md §8.5`). Slug = map box = manual header = filename stem (2 gloss exceptions: `save`→save.md, `memory-read`→read.md).

> **⛔ ONE DONOR PART LISTED HERE DID NOT MIGRATE — read this before following a pointer** (migration note, 2026-08-15; updated 2026-11-14).
> This index began as the donor's list of 51. On 2026-11-14, parts that never shipped here, or that the system no
> longer has, were taken out of this manual; the numbers below keep the donor's numbering, so a gap marks a part
> taken out. **One listed part does not ship here, and its `elements/<slug>.md` file is absent by decision, not by
> accident:**
>
> - `elements/overmyshoulder.md` — ⛔ excluded from the migration: **browser-bound.** It reads a live Chrome
> tab, and the whole Chrome path was ruled out of this system (the two corrections that recorded it are in manual.history.md).
>
> Every other numbered line below resolved when `elements/` existed; none resolves now that it is archived (2026-11-22).

> ⭐ **ADDENDUM — TWO ELEMENTS WERE AUTHORED HERE AND TAKE NO NUMBER.** The numbered list above keeps the
> **donor's** numbering, and no new number is added to it; a 52nd line would make it impossible to tell which
> entries were inherited and which were written here. So these two sit outside the numbering rather than
> extending it. **Both files exist on disk and both ship.**
>
> `elements/` held 49 element files plus one history file (`where-things-live.history.md`) until it was archived 2026-11-22. Besides the
> numbered and authored-here entries, it held code-root, health-line, job-run, shared-layer and the-door, which
> take no index line (re-counted at landing).
>
> - **planning** *[GLOBAL]* — PARTIAL·gap [provisional] (honor) → `system/organism/elements/planning.md` · ↓ `#planning` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
>   The daily + weekly cadence layer. It is **not** a rename of the donor's calendar-desk file (which
>   stayed private) — that file described one person's own calendar desk; this one describes the generic
>   capability that shipped. Do not reconcile the two.
> - **brain** *[GLOBAL]* — PARTIAL [provisional] (honor) → `system/organism/elements/brain.md` · ⏳ no `## brain` entry
>   below yet. The system's self-description layer — this manual, the map above it, and the element
>   corpus below it. The base file is complete.

1. **ingest-gate** *[GLOBAL]* — LIVE·gap → `system/organism/elements/ingest-gate.md`  · ↓ `#ingest-gate` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
2. **security-ingest-gate** *[GLOBAL]* — LIVE → `system/organism/elements/security-ingest-gate.md`  · ↓ `#security-ingest-gate` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
3. **egress-allowlist-wall** *[GLOBAL]* — LIVE·gap → `system/organism/elements/egress-allowlist-wall.md`  · ↓ `#egress-allowlist-wall` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
4. **hook-plane** *[GLOBAL]* — PARTIAL → `system/organism/elements/hook-plane.md`  · ↓ `#hook-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
5. **canon** *[GLOBAL]* — PARTIAL·gap → `system/organism/elements/canon.md`  · ↓ `#canon` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
6. **save** *[GLOBAL]* — PARTIAL → `system/organism/elements/save.md`  · ↓ `#save` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
7. **memory-read** *[GLOBAL]* — PARTIAL (honor) → `system/organism/elements/read.md`  · ↓ `#memory-read` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
8. **journal** *[GLOBAL]* — PARTIAL (honor) → `system/organism/elements/journal.md`  · ↓ `#journal` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
9. **claude-md-pyramid** *[GLOBAL]* — PARTIAL·gap → `system/organism/elements/claude-md-pyramid.md`  · ↓ `#claude-md-pyramid` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
10. **pm-flag** *[GLOBAL]* — PARTIAL·gap → `system/organism/elements/pm-flag.md`  · ↓ `#pm-flag` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
11. **gws-plane** *[GLOBAL]* — LIVE·gap → `system/organism/elements/gws-plane.md`  · ↓ `#gws-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
12. **cron** *[GLOBAL]* — LIVE → `system/organism/elements/cron.md`  · ↓ `#cron` (Linux and Windows: `pulse.sh` + cron; see CRON AND ALARMS) ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
13. **grand-central** *[GLOBAL]* — PARTIAL·gap → `system/organism/elements/grand-central.md`  · ↓ `#grand-central` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
14. **safe-reader-plane** *[GLOBAL]* — LIVE·gap → `system/organism/elements/safe-reader-plane.md`  · ↓ `#safe-reader-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
15. **sentinel** *[GLOBAL]* — LIVE·gap → `system/organism/elements/sentinel.md`  · ↓ `#sentinel` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
16. **email-service** *[GLOBAL]* — PARTIAL [provisional] → `system/organism/elements/email-service.md`  · ↓ `#email-service` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
17. **item-store** *[GLOBAL]* — LIVE·gap → `system/organism/elements/item-store.md`  · ↓ `#item-store` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
18. **skill-system** *[GLOBAL]* — PARTIAL → `system/organism/elements/skill-system.md`  · ↓ `#skill-system` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
19. **project-manager** *[GLOBAL]* — PARTIAL (honor) → `system/organism/elements/project-manager.md`  · ↓ `#project-manager` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
20. **scratch-capture-gate** *[GLOBAL]* — LIVE·gap → `system/organism/elements/scratch-capture-gate.md`  · ↓ `#scratch-capture-gate` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
22. **health-invariants** *[GLOBAL]* — DORMANT → `system/organism/elements/health-invariants.md`  · ↓ `#health-invariants` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
23. **archivist** *[GLOBAL]* — PARTIAL·gap → `system/organism/elements/archivist.md`  · ↓ `#archivist` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
25. **notify-plane** *[GLOBAL]* — LIVE [provisional] → `system/organism/elements/notify-plane.md`  · ↓ `#notify-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
26. **backlog-authority** *[GLOBAL]* — PARTIAL → `system/organism/elements/backlog-authority.md`  · ↓ `#backlog-authority` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
27. **label-checker** *[GLOBAL]* — LIVE·gap → `system/organism/elements/label-checker.md`  · ↓ `#label-checker` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
28. **build-plan-plane** *[GLOBAL]* — PARTIAL (honor) → `system/organism/elements/build-plan-plane.md`  · ↓ `#build-plan-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
29. **plan-integrity-cluster** *[GLOBAL]* — PARTIAL [provisional] → `system/organism/elements/plan-integrity-cluster.md`  · ↓ `#plan-integrity-cluster` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
30. **research-web-plane** *[GLOBAL]* — PARTIAL [provisional] → `system/organism/elements/research-web-plane.md`  · ↓ `#research-web-plane` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
31. **ingest-run-lib** *[SHARED: ingest desks/cron]* — PARTIAL (unproven until stamped) → `system/organism/elements/ingest-run-lib.md`  *(index line only)* ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
33. **strategic-navigation-cluster** *[GLOBAL]* — PARTIAL [provisional] → `system/organism/elements/strategic-navigation-cluster.md`  · ↓ `#strategic-navigation-cluster` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
34. **statusline-hud** *[GLOBAL]* — LIVE·gap [provisional] → `system/organism/elements/statusline-hud.md`  · ↓ `#statusline-hud` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
35. **council-engine** *[GLOBAL]* — LIVE·gap → `system/organism/elements/council-engine.md`  · ↓ `#council-engine` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
36. **translator-cluster** *[GLOBAL]* — PARTIAL [provisional] → `system/organism/elements/translator-cluster.md`  · ↓ `#translator-cluster` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
37. **red-team** *[GLOBAL]* — LIVE [provisional] → `system/organism/elements/red-team.md`  · ↓ `#red-team` ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
38. **topic-vocab-lint** *[GLOBAL]* — DORMANT → `system/organism/elements/topic-vocab-lint.md`  *(index only — dormant)* ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
39. **compute-mechanically-gate** *[SHARED: finance desks]* — not labelled yet (to be set by a check) → `system/organism/elements/compute-mechanically-gate.md` (its hook `inject_compute_mechanically.sh` is a row in `system/register/register.jsonl`, generated into `hooks/hooks.json`) ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
46. **world-model-ingestion** *[GLOBAL]* — LIVE → `system/organism/elements/world-model-ingestion.md`  *(index line only)* ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
47. **overmyshoulder** *[GLOBAL·optional]* — DORMANT → `elements/overmyshoulder.md`  *(index only — dormant)*
48. **calculate** *[SHARED: finance desks/manual]* — DORMANT → `system/organism/elements/calculate.md`  *(index only — dormant)* ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
49. **google-sheet** *[GLOBAL·optional]* — DORMANT → `system/organism/elements/google-sheet.md`  *(index only — dormant)* ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)
50. **alarms** *[GLOBAL]* — LIVE → `system/organism/elements/alarms.md`  · ↓ `#alarms` (the name "hospital" retired 2026-10-29) ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)

---

## THREE FOLDERS — one file, one folder (ruled 2026-10-29; named folders 2026-11-12)

Every file in this system lives in exactly ONE of three places. Address it by that place's real root, never by a
path relative to whatever folder a window happens to be working in.

| home | where | what lives there | who sees it |
|---|---|---|---|
| **the Lifehack Harness** | the plugin's own root (the maintainer's build copy: `~/lifehack-v2`, branch V2) | the shared machinery: Cron, Alarms, the door, the shared readers, this manual, the map, the component pages | everyone who installs the plugin |
| **personal code** | the owner's personal repo (for the maintainer: `<personal-code>`) | the owner's own desks, their runners and prompts, their own job list and tool list (`jobs.md`, `register.jsonl`, read alongside the plugin's), and a separate DESKS manual | the owner only |
| **the brain folder** | the notes folder (`python3 shared/brain_root.py --quiet`) | plans, briefs, records, journals, the owner's desk list (`desks/desk-registry.yaml`): content, not code | the owner; shared by the old and the new system |

Beside them, a fourth local folder that is not synced holds live databases and sensitive raw content (canon/data-layout.md).

**Why it matters.** A window's working folder can be the PRIVATE repo while it runs the HARNESS plugin. A
window in a private repo is in that repo's own DESKS manual, not this one. So harness prose points at this
manual and `canon/components/` through the plugin's own root, the same way the session hook finds `CLAUDE.md`.

**Three musts (approved by Enver, 2026-10-29).** (1) One file, one folder: no file exists in two folders; a duplicate is resolved to one, and the
loser is archived, not deleted. (2) Harness paths are resolved from the plugin root. (3) The harness must not
change a note's format in a way an older copy of the system cannot read: the brain folder is shared.

**How a build conforms to all this, and how we know:** `canon/build-conformance-sop.md`.

---

## CRON AND ALARMS — how a scheduled job runs, and how you hear it broke

> **RENAMED 2026-10-29 (operator's ruling).** The scheduled-jobs area is TWO subsystems, matching the two components
> the rebuild was ordered to have: **Cron** (scheduled execution: launchd, `job-run.sh`, the job list, the door, the
> rig) and **Alarms** (error handling: the texts, quiet hours, the session-start line, each job's error folder). The
> old names are retired as subsystem names: "Pulse" survives only as the Linux/Windows scheduler (`pulse.sh`) and in
> the old file name of the job list (now `system/jobs.md`); "Hospital" is retired as a subsystem name.

### CRON — how a job runs

**Three layers, three owners.** The **trigger** (launchd: "is it time?") · the **job envelope** (`job-run.sh`, the row,
the door: "did one run start, finish in time, and pass a content check?") · the **routine** (the skill or script the
row's command starts: "what are the steps?"). Cron owns the first two and never edits the third. A row's command stays
short — check whether there is work, then start the routine, or stand down (75).

> **AUTHORED 2026-10-27 (self-monitoring plan, Sprint 4).** Source of truth is the code: `system/tools/job-run.sh`,
> `system/tools/install-schedulers.sh` (macOS branch), `system/tools/health_line.py`,
> `system/hooks/session_context_loader.sh`, `shared/notify/notify-send.sh` + `notify-governor.py`, and the
> ```jobs block of `system/jobs.md`. The mechanics (rows, door, exit codes, alarms, the recipe) are written once in
> `canon/cron-jobs-sop.md`; this section tells the story and points there. If this section disagrees with the SOP or the code, they win.

**The chain on a Mac.** One launchd LaunchAgent per ENABLED row of the ```jobs block, written by the installer to
`~/Library/LaunchAgents/ai.lifehack.<job>.plist`. Its launch line carries no code path:
`/bin/bash -c 'exec /bin/bash "$(cat "$HOME/.config/lifehack/code-root")/system/tools/job-run.sh" <job> --if-overdue'`.
launchd → the code-root pointer → `job-run.sh` → the job's own command → the job's output check. No tick, no
dispatcher. A run missed in sleep fires once on wake.

**Non-Mac is unchanged.** Linux and Windows are still driven by `pulse.sh` (a cron line on Linux, Task Scheduler on
Windows), which dispatches the same ```jobs rows and does NOT go through `job-run.sh`: no output check, no local job
state, no ntfy-on-break text, no session line for those jobs. The ```crontab block in `jobs.md` still exists
for them. On a Mac the installer no longer writes a crontab entry.

**The exit-code contract (what `job-run.sh` returns, and what the job's own command may return).**

| rc | meaning |
|---|---|
| `0` | the job's OUTPUT CHECK passed. Nothing else ever exits 0 — a command that exits 0 but produced nothing is a failure (dead end F2: 166 silent failures) |
| `75` | stood down: row not `yes`, not configured, not overdue, or another run holds the lock. Never a fault, never a text |
| `2` | transient (network, Google pre-flight). Retried next period |
| `78` | the door refused the row at run time; a failed run: an `errors/` file is written and it counts toward the alert |
| anything else | failed. A file is written to `errors/` and the alarm rule below applies |

**The code-root pointer.** `~/.config/lifehack/code-root` is one line: the absolute path of the harness code the jobs
run. The session-start hook writes it every session from `$CLAUDE_PLUGIN_ROOT`, and ONLY when that root contains
`system/tools/job-run.sh` (an older release would point the jobs at nothing). Written atomically, silent, fail-soft.
No plist ever holds a code path, so moving or releasing the code needs no reinstall. Two sessions from different copies
flip it; the last one wins. Repair is "open any desk once".

**Local job state** — `~/.config/lifehack/state/jobs/<job>/`, never Drive (Drive keeps content, not state):

| file | what it is |
|---|---|
| `last-run` | `<ISO time> rc=<n> <reason>` — every run that got past the overdue check |
| `last-success` | `<ISO time>`, written ONLY after the output check passed; its file mtime is the clock everything compares against |
| `log` | the last 20 runs, one `=== run …` section each |
| `errors/` | one file per FAILED run (not 75, not 2), named by time |
| `launch.err` | launchd's stderr. Non-empty means the launch line could not find `job-run.sh` (bad pointer). The wrapper moves it into `log` and clears it once it runs |
| `alerted` | exists while ONE "job down" text is out and no success has followed |

**The alarm rules** (ntfy through `shared/notify/notify-send.sh`; the governor owns quiet hours and dedup).
- A "Job down: <job>" text goes out when a run FAILS (not 75) and `last-success` is missing or its age is >= 2 periods
  (the second consecutive miss, ~6 h for a 3 h job). A transient 2 that is still inside 2 periods stays quiet.
- ONE text per incident: the `alerted` marker suppresses later failures until a success. The marker is written ONLY
  on a confirmed send (notify rc 0); a failed send is logged loudly and retried on the next run (5.10, 2026-10-29).
- A job that keeps standing down (a streak of 75s longer than 2 periods) sends ONE "stood down since <time>: <reason>"
  text, and one recovery when it next passes. Off rows never text.
- Jobs watch each other: after its own work, every wrapper run checks each enabled row's `last-run` age (never-ran
  rows too). A row older than 2 periods (never fired, agent unloaded) gets ONE "not running" text, same marker and
  retry rules, and one "running again" when it next runs. It never changes the checking job's exit code. Remaining
  gap, accepted: every job dead at once, or the Mac off.
- The next success sends ONE "Job recovered" text (priority `recovery`) and removes the marker.
- Quiet hours 22:00-07:00: the text is deferred, not lost. EVERY wrapper run (any job) first flushes the governor's
  deferred queue, so the first run after 07:00 delivers last night's text. Items older than 18 h are dropped.
- Cap of 3 texts per day PER JOB (source `job-run:<job>`). Recovery texts are exempt from the cap and not counted in it.
  They still respect quiet hours and the 24 h identity dedup.
- A push that fails never changes the job's exit code.
- The ntfy text is the alarm. The first line of every session (`health_line.py`: "jobs: <n> OK" / "<n> overdue: job (9h)" /
  "never ran: …" / "stood down: …" / "jobs cannot find the code — open any desk once to repair") is the backup; nothing
  further is built on it. There is no separate watcher of watchers: the jobs watch each other (above).

### ALARMS — how you hear a job broke

**Alarms is three small pieces** (formerly called "Hospital, as rebuilt"): each job's own state and error folder under
`~/.config/lifehack/state/jobs/<job>/` (a job with no `last-run` is "never ran", never OK) · the ntfy texts that
`job-run.sh` sends through `shared/notify/notify-send.sh` (the rules above) · and `health_line.py`, the backup line at
the start of every session. There is no central error log: the old Drive findings store (`<notes>/state/findings/`) is retired
(ruled 2026-10-29) because nothing reads it; a real problem reaches the owner through a job's own check failing. The old
detector jobs (system-health, sentinel-health, planning-health, backlog-health, fault-proposer, the freshness and deadman
jobs) are RETIRED with their runners; the incident ledger and fault grader were retired on 2026-10-27. Built 2026-10-29
(self-monitoring 5.10): a failed text retries until it is confirmed sent; a job that keeps standing down texts once;
every run checks the other jobs and texts once for one that is not running. Every text is written for a person
(`canon/cron-jobs-sop.md` section 14).

**The row contract.** Every row carries, besides its name, switch, interval and command: an `outcome` (one sentence:
what a good run leaves behind), a `check` (`<path> ~ <ERE>`: the file must be newer than this run's start AND some line
must match the pattern), a `model` tier (`none | small | medium | large`, never a model id), a `budget` (model calls per
run, a tripwire), and a `source` (which shared reader it uses, or `none`). The wrapper reads the check from the row.

**The door** (`system/tools/install-schedulers.sh --install`, or `--check-row <job>` to test one row). A row that
breaks a rule gets NO plist, and the refusal names the reason. It refuses: a missing or `TBD` contract field · a
presence-grade check (only an exit code in a file, "non-empty", or "exists") · a pinned absolute code path · a raw
outside READ (Gmail, Calendar, Sheets values, curl, urllib, requests) anywhere in the runner, what it sources, or the
helper files beside it, except in the files listed in `system/tools/shared-fetch-allowlist.txt` · a silenced error
(`|| true`, `|| :`, `2>/dev/null`) on a fetch, write, push or model call · a literal model id anywhere but the one model
table. **Writes** to the owner's own Google account (labels, archive, Sheets, Tasks, Calendar, Docs) are allowed from a job
within the safety restrictions (an accepted risk, ruled 2026-10-28). A job must not send email without the person's
approval; reply drafts are allowed only as markdown files, none in Gmail (Enver, 2026-11-13; narrowed 2026-11-20). A Sheet the person has named as fine china meets
protection A; with nobody at the screen, A and B are parked for the morning (canon/cron-jobs-sop.md).
**One exception for reads:** a row with `model=none` may make its own logged-in read of the owner's own vendor
account from ONE file listed as `<job> <file>` in the person's own `<personal-code>/vendor-read-allowlist.txt` (the plugin's
`system/tools/vendor-read-allowlist.txt` ships empty and is read first); the exemption ends if the row gains an AI step.
A row that is off may be door-refused; a row that is on must pass.

**The shared AI call** (`run_model` in `system/tools/model.lib.sh`). A job reaches a model only through it. It turns
the tier into an id from ONE table, enforces the row's budget, a per-call time limit and a non-empty reply, writes
`calls=` `secs=` `ccv=` (the Claude version) to `last-run`, and starts the model with only the tools the job needs: read-only, or a
per-job grant scoped to the job's own output folder (ruled 2026-10-28); the runner, never the model, writes the job's
files and record. The tightest limits are for outside content, which reaches a model only through the Sentinel;
work on the system's own material may get a wide set of tools (Enver, 2026-11-13).

**The shared scanned reader** (`shared/tools/email_fetch.py`). The one file that reads Gmail for a job. It holds the
key, runs every message through the sanitiser, the injection scan and the reader judge, on a real attack pauses the source, sends one
critical text and quarantines the message; it withholds a message it could not judge. It sets NO read policy of its own: the
calling job must pass its query, its cap and its start point. Each job's read policy is decided with the owner when
that job's skill is built. Other outside reads have their own shared readers on the same allowlist: Sheets values
through `system/tools/safe_sheets.py`, web pages through `safe_fetch.py`, web search through `safe_search_api.sh`.
Web pages, like all outside content, go through the full Sentinel pipeline. For scheduled jobs the `safe_fetch.py`
domain seal (a scoped part of Level 2) is armed from `system/tools/job-fetch-hosts.txt` plus the person's own
`<personal-code>/job-fetch-hosts.txt`; a personal list that exists but cannot be read refuses the run (exit 78). Web
reads in a session are unsealed by design.

**One row per job.** Every job is exactly one row of a ```jobs block: `system/jobs.md` for the shared jobs, `<personal-code>/jobs.md` for a person's own, joined by `shared/jobs_manifest.py`
(`name | enabled | interval_seconds | outcome | check | model | budget | source | command`). One row = one launchd agent = one state folder = one output check. Unrelated
jobs are not chained in one row's command, and a job is not scheduled anywhere else (no private crontab line, no
hand-written plist): the row is the only place a job exists, and the installer generates everything else from it
(the musts are in canon/cron-jobs-sop.md).

**The rig.** `bash system/tools/tests/job-sim.sh` replays days of schedule in seconds against the REAL `job-run.sh`,
`health_line.py`, `notify-send.sh` and `notify-governor.py` (fake clock, throwaway state, no network, no LLM). It runs
15 scenarios plus fuzz against an oracle and checks the session line and the exact text count after every tick. Run it
BEFORE EVERY COMMIT that touches any of those four scripts or the alarm rules. Run `--gate` (200 fuzz reps) at gates. A
red rig is a stop. **The bite** (`--bite`; `--gate` runs it first) tests the tester: it plants one known fault per rule
and must name every one exactly, or the gate refuses to trust the rig. It does not cover real launchd sleep/wake, real ntfy delivery, or real Google/Claude auth.

### How to add a job — the recipe lives in one place: `canon/cron-jobs-sop.md`, section 11.

The old step-by-step (struck through on 2026-10-27) moved to manual.history.md, 2026-11-14.

---

## ELEMENT ENTRIES — the "how it works together" narratives (per `map-format-specs.md §8.5`)

> Each non-trivial element: a `## <slug>` entry — one-line purpose + a TYPED INTEROP SEAM LIST (compress words, never seams). Seam-verbs = the closed set in §8.3. Derived from each element's own INTEROP SEAMS (2026-07-24 fan-out).

## ingest-gate · every safe_* tool call   [LIVE·gap]   → system/organism/elements/ingest-gate.md
Python gate inside the door — sanitize → injection-scan → Sentinel-verdict pipeline called by every safe_* tool after the hook allows entry. Distinct from security-ingest-gate (the hook wall); these two compose.

INTEROP:
  CHAINS     security-ingest-gate   · hook plane fires first; redirects to safe_* tools which call gate()
  READS      sanitize               · L0 scrub (system/tools/sanitize.py); gate imports it directly
  READS      safe_input             · injection scanner (system/tools/safe_input.py); gate imports it directly
  TRIGGERS   sentinel               · sentinel_response.py called on any findings (non-empty scan result)
  WRITES→    ingest-provenance      · breadcrumb ledger (<brain>/status/ingest-provenance.jsonl) on every gate call
  FEEDS      ingest-reader          · on FLAG/CLEAN, safe_* tools write cleared content to /tmp/rdr for the tool-less reader subagent
  SHARES     email_convert          · email_convert.py calls gate(source_type="email") → holds the email FLAG floor, which lifts on a REAL-ATTACK verdict
  SHARES     safe_calendar/tasks    · safe_calendar.py and safe_tasks.py call gate(source_type="calendar"/"api") — same pipeline
  COMPLEMENTS sentinel              · sentinel_response.py is the verdict arbiter; gate is the pipeline; hook is the wall — three layers
  SYNCS      ingest-gate-signature  · contract v1.1 in system/schemas/ingest-gate-signature.md (records the REAL-ATTACK lift); any change takes a schema_version bump
  GUARDED-BY security-ingest-gate   · ingest_gate_enforce.sh forces callers through safe_* tools, which causes gate() to be called

## security-ingest-gate · ingest_gate_enforce.sh   [LIVE]   → system/organism/elements/security-ingest-gate.md
Sanitize/gate every external-read channel so no unsanitized, attacker-authorable content ever reaches the model's context. One hook subsumed six scattered per-channel deny hooks — a REDIRECT gate, not a wall.

INTEROP:
  COMPLEMENTS  safe-reader-plane     · gate = the wall (blocks + redirects); safe tools = the clean door (L0-sanitize + injection-scan); the pair is the full control
  CHAINS       ingest-reader         · denies tool-holding main session any scratch read; lets tool-less subagent (agent_id set) through — reader has nothing to act with
  FEEDS        sentinel              · downstream of safe tools; the danger gate that refuses flagged content; provenance_route breadcrumbs flow from every read
  WRITES→      state/email-summary/threads-v2/   · enforces single-writer invariant on the email-summary store (non-janitor writes blocked)
  WRITES→      state/item-store/     · enforces single-writer invariant on the item-store (non-writer writes blocked)
  GUARDED-BY   ingest_gate_enforce.sh   · PreToolUse on Bash/WebFetch/WebSearch/Read — the hook itself IS this element; fail-closed on unparseable input

## egress-allowlist-wall · always-on   [LIVE·gap]   → system/organism/elements/egress-allowlist-wall.md
Block every outbound network call to a host not on the allowlist — so a hijacked session cannot exfiltrate data. ·gap because dynamic-URL and env-var-credential paths are fail-open.
The in-process domain seal inside `system/tools/safe_fetch.py` (Level 2) has a persistent switch file, `system/safe-fetch-allowlist.md` (same ALLOWLIST-START/END markers as `system/egress-allowlist.md`), and resolves every read to three named outcomes: **OFF** (allowed, and it says so on stderr once per process) · **ON** (off-list host refused *before the socket opens*) · **AMBIGUOUS** (refused). The `SAFE_FETCH_ALLOWLIST` env var is the per-run seal and outranks the file. `--l2-status` reports the switch position without fetching; `system/tools/test_egress_level2.py` holds its tests.
The shipped switch file stays `off`; `job-run.sh` arms the seal for every scheduled job from `job-fetch-hosts.txt` plus the person's own list. Session reads stay unsealed by design.
The Bash-command domain hook (Level 1) **fails OPEN, deliberately** — it sits in front of *every* Bash command, where a false positive stops ordinary work and somebody unregisters the guard. The OS firewall (LuLu) is the only HARD wall, and is not carried here.
⚠⚠ **A NUMBERING COLLISION — carry it or you will state something false.** This map and `system/organism/elements/egress-allowlist-wall.md` number the layers **L1 = `guard_egress.sh`** (credential-exfil) · **L2 = `enforce_egress_allowlist.sh`** (the Bash-command domain hook) · **L3 = `ingest_gate_enforce.sh`** (raw WebFetch/WebSearch deny). The shipped code and `docs/OUTSIDE-SERVICES.md` number a *different* ladder: **Level 1 = the Bash-command domain hook** (this map's L2) · **Level 2 = the in-process `safe_fetch.py` seal** · **Level 3 = the OS firewall**. So *"Level 2 is now armed"* means **the in-process seal, NOT the Bash hook.** Neither numbering is wrong; they count different things. Full statement: `system/organism/elements/egress-allowlist-wall.md`. ⛔ archived 2026-11-22 (V1 element page, now in archive/organism-elements-v1-2026-11-22/; look for its V2 replacement)

INTEROP:
  COMPLEMENTS  security-ingest-gate   · ingest-gate redirects inbound raw WebFetch/WebSearch to safe tools; this wall gates those tools' outbound Bash calls — together they close the adversarial loop
  FEEDS        sentinel               · enforce_egress_allowlist.py appends a structured block record to sentinel-events.jsonl on every off-allowlist denial
  READS        health-invariants      · health_invariants.py lists guard_egress.sh as a critical hook (DORMANT: nothing calls it)
  COMPLEMENTS  research-web-plane     · safe_search_api.sh + safe_fetch.py are the ONLY permitted outbound tools; this wall is what structurally forces them to be the sole path (L3 blocks raw WebFetch/WebSearch)
  FEEDS        research-web-plane     · /tmp/serper_calls_YYYYMMDD.log (written by safe_search_api.sh) is the shared daily call-cap counter across all callers
  SYNCS        notify-plane           · ntfy.sh is deliberately not on egress-allowlist.md: a session's own raw call to ntfy.sh is refused; pushes go only through notify-send.sh and its governor
  SYNCS        gws-plane              · googleapis.com / google.com / gstatic.com / googleusercontent.com are all in egress-allowlist.md; the allowlist entries are what structurally permit gws-plane traffic
  COMPLEMENTS  OS firewall (LuLu)     · egress-allowlist.md and egress-allowlist.hosts are git-tracked and ship with the plugin; LuLu is set by hand
  READS        label-checker          · `rebuild/conformance-lab/` fire-tests guard_egress.sh + enforce_egress_allowlist.sh with synthetic probes to produce the LIVE/PARTIAL verdict; the checker makes LIVE a meaningful claim
  GUARDED-BY   guard_egress.sh · enforce_egress_allowlist.sh · ingest_gate_enforce.sh   · the walls that fire here

## hook-plane · system/hooks/ + system/register/register.jsonl   [PARTIAL]   → system/organism/elements/hook-plane.md
The system's immune layer — the registered guard fleet across the hook event categories that intercept every Claude tool call at runtime to enforce behavioral invariants autonomously, without asking the human. PARTIAL because not all doctrine rules are hook-backed.

INTEROP:
  GUARDED-BY  save               · guard_write_paths · guard_canon_write · guard_ledger_discipline wall every write /save performs
  GUARDED-BY  canon              · guard_canon_write enforces authority:user + no stale content on every write to any **/canon/** file
  GUARDED-BY  project-manager    · guard_ledger_discipline protects the root `<notes>/debt-ledger.md`; guard_throughline_write_scope gates /throughline scratchpad writes
  GUARDED-BY  skill-system       · enforce_skill_frontmatter blocks a malformed SKILL.md at birth; guard_write_paths blocks Write/Edit to ~/.claude/skills/
  GUARDED-BY  organism-map       · guard_organism_map blocks full-content Write to canon/manual.md and map-format-specs.md
  GUARDED-BY  gws-plane          · guard_calendar_writes · guard_tasks_writes · guard_sheet_writes · guard_sheet_formula_writes · guard_gws_logout wall every gws write
  GUARDED-BY  security-ingest-gate · ingest_gate_enforce.sh IS the security-ingest-gate element's physical body; hook-plane is the enforcement carrier
  READS       egress-allowlist-wall · enforce_egress_allowlist.sh/py reads system/egress-allowlist.md on every Bash call
  WRITES→     sentinel           · enforce_egress_allowlist.py appends blocked-host events to system/logs/sentinel-events.jsonl on every deny
  FEEDS       observability      · observability_logger (all tools) appends to /tmp buffer; session_flight_recorder flushes to system/observability/YYYY-MM-DD.jsonl at Stop
  FEEDS       validate           · validate_on_write reads each written file via validate_frontmatter.py; it warns and does not block. Making it block is security-canon Layer 4, which stays Deferred
  FEEDS       claude-md-pyramid  · session_context_loader reads desks/{desk}/canon/*.md + state/telos.md and injects into session context at SessionStart
  SHARES      pm-flag            · pm_persist.sh reads ~/.claude/run/pm/pm-sess-<id>.flag (written by pm_flag.sh) every turn
  SHARES      project-manager    · pm_persist.sh injects the active brief's SCRATCHPAD section every turn; brief is the shared file
  SHARES      skill-system       · skill_anchor_inject.sh reads ~/.claude/run/anchor/anchor-<key>.flag (written by skill_anchor.sh) every turn
  SHARES      build-plan-plane   · announce_plan_write monitors ~/.claude/plans/ and injects pointer to new plans; plan file store is shared
  FEEDS       save               · save_routing_hint injects routing context on save-phrase; reads pm_flag status to route correctly
  GUARDED-BY  build-plan-plane   · guard_plan_structure blocks malformed ExitPlanMode; plan_flag.sh record arms the plan flag; both fire on ExitPlanMode
  FEEDS       statusline-hud     · plan_flag.sh (armed by ExitPlanMode hook) writes ~/.claude/run/plan/plan-<key>.flag; statusline.sh reads it for the HUD
  WRITES→     observability      · session_flight_recorder flushes observability buffer → system/observability/YYYY-MM-DD.jsonl + system/flight-log.jsonl
  FEEDS       save               · session_flight_recorder nudges /save at Stop when it was not called
  READS       project-manager    · scratch_capture_gate.sh reads pm_flag status at Stop to resolve the active brief's SCRATCHPAD; bounces turn on token bucket overflow
  KEYS-OFF    register           · a hook is registered by a row in `system/register/register.jsonl`; `generate.py` writes `hooks/hooks.json` and `.claude/settings.json` from it, so registration travels by `git pull` (canon/hook-sop.md)
  FEEDS       label-checker      · register.jsonl / hooks/hooks.json + guard scripts are the input label_checker.py reads and fire-tests
  GUARDED-BY  egress-allowlist-wall · guard_egress + enforce_egress_allowlist gate all raw outbound Bash calls; the egress-allowlist-wall element is the downstream policy store these hooks enforce
  FEEDS       rating-capture     · rating_capture.sh (UserPromptSubmit) writes system/learnings-signals.jsonl + system/learnings/ failure files; quality-signal store downstream of hook-plane

## canon · canon/   [PARTIAL·gap]   → system/organism/elements/canon.md
Human-vetted top trust tier — always-loaded floor of durable memory; `guard_canon_write.sh` mechanically enforces `authority: user` as the human-promotion signal. The manual /save gate IS the feature (Divergence-1), not a gap.

INTEROP:
  GUARDED-BY  guard_canon_write.sh      · primary canon write wall — blocks non-authority:user Writes and wrong-authority Edits to any /canon/ path (PreToolUse, exit 2)
  GUARDED-BY  guard_write_paths.sh      · residency wall fires first — confirms canon path is inside $DRIVE before guard_canon_write runs
  READS       session-context-loader    · SessionStart hook injects desk canon branch (or root canon) into every session — the always-on floor
  READS       read                      · /read Step 0.6 lazy-canon walk loads canon most-specific-first on demand; scope must stay in lockstep with canon_conflict_scan.py
  READS       canon-audit               · deep-reads entire desk canon tree on seven dimensions; read-only, never writes
  READS       save                      · Step 4.6 runs canon_conflict_scan.py against target tree before any canon-bound write; fail-closed
  PROPOSES    save                      · /save Step 6b routes confirmed canon candidates → records/proposals/ (vetted:false); guard does not fire on proposals/ path
  PROPOSES    ingest-filer              · routes canon-candidates to records/proposals/ with separate confirmation key; same store, independently enforced
  READS       archivist                 · archivist reads records/proposals/ as inbound promotion queue; proposes placement via archivist-route; never writes canon/ directly
  WRITES→     archivist-audit           · weekly headless run regenerates system/canon-purpose-map.md — the territory-map cache; sole managed archivist write in the clone
  READS       archivist-route           · reads system/canon-purpose-map.md (not live canon tree) to rank correct canon home; cache staleness between archivist runs is a known correctness risk
  READS       council                   · spawns per-desk subagents each loading only their own desk canon tree — enforces structural desk isolation
  SYNCS       canon_conflict_scan.py    · conflict scan and /read lazy-canon must walk the same ladder scope; a drift silently admits duplicates at save-time
  COMPLEMENTS validate_on_write.sh      · PostToolUse advisory; fires after any Write/Edit; non-blocking frontmatter nudge (topic: gap not caught here)

## save · /save   [PARTIAL]   → system/organism/elements/save.md
Turn what happened in a session into durable, correctly-filed memory — with a human gate on anything permanent. Canon WRITE is hook-walled; the residual honor surface is the model's routing choice and journal-first discipline.

INTEROP:
  SHARES       checkin              · both write the same brief.md ## SCRATCHPAD (checkin harvests notes in; /save alone runs the 8-step pad_archive.py compaction against {brief}.pad-archive.md); canonical definition in project-doc-schema.md
  SHARES       project-manager      · all three read/write ## SCRATCHPAD / ## STORY LOG / ## CURRENT STATE; FRAME is human-only across all
  WRITES->     archivist            · canon candidates land in records/proposals/ (vetted:false) as the Archivist's inbound promotion queue
  WRITES->     journal              · system/journal.md is the append-only backstop and mandatory transit point for the planning pipeline; journal-first is a precondition
  COMPLEMENTS  scratch-capture-gate · scratch_capture_gate.sh pushes interim captures autonomously; SC-4 F5.6 sweeps the final delta at session-close; complementary not redundant
  FEEDS        backlog              · Steps 7c.5/7c.6 stamp type: + state: on every debt entry in the root `<notes>/debt-ledger.md`; the backlog groomer consumes those stamps ~0-LLM
  CHAINS       plan-flag            · plan_flag.sh arms the plan; pm_persist.sh injects it every turn; Step 8 Wake Routine emits the /checkin copy-paste line using the absolute path
  READS        project-registry     · Step 0.5 resolves slug→folder via system/project-registry.md; all project-aware skills share this identity source
  SYNCS        read                 · canon_conflict_scan.py (Step 4.6) scope must match /read's lazy-canon ladder; a conflict visible to /read must be visible at save time
  GUARDED-BY   guard_canon_write.sh · blocks Write/Edit to **/canon/** lacking authority:user — canon can't be silently written
  GUARDED-BY   guard_write_paths.sh · residency wall on ALL /save stores; fails CLOSED on unparseable input
  GUARDED-BY   guard_ledger_discipline.sh · blocks adding RESOLVED/✅/DONE lines to ## Open; forces deletion-not-annotation
  GUARDED-BY   scratch_capture_gate.sh · Stop hook; fires once per ~100k-token bucket when an active pad exists; emits decision:block
  GUARDED-BY   pm_persist.sh        · UserPromptSubmit; injects active brief + flag reminders every turn
  GUARDED-BY   save_routing_hint.sh · UserPromptSubmit; intercepts "save this" natural-language triggers; routes to scratchpad or forces ASK

## memory-read · /read | /checkin | /project-manager invocation   [PARTIAL (honor)]   → system/organism/elements/read.md
Rehydrate the right slice of durable memory into a session so context is never rebuilt from scratch. Manual/directed by design — the session floor is auto-loaded; /read is the directed top-up.

INTEROP:
  READS      save                   · /save WRITES-> the records/journal/canon/briefs /read consumes; /save alone runs the compaction engine (pad_archive.py on the pad-archive file)
  KEYS-OFF   pm-flag                · pm_flag.sh is the project-routing identity hub; every project-aware skill (save, read, checkin, pm) keys off it; break → silent degraded room-scan
  READS      canon                  · $DRIVE/{desk}/canon/**/*.md loaded by session_context_loader (floor) + /read Step 0.6 (lazy walk); read is ungated
  GUARDED-BY guard-canon-write      · guard_canon_write.sh walls the WRITE side; /read reads canon freely — correct by design
  READS      journal                · /read Step 2b reads last-20 journal slice for desk/slug; /checkin + project-manager WRITE-> same journal (journal-first rule)
  WRITES→    journal                · /checkin Step 3.6 + project-manager append to journal BEFORE overwriting the brief (journal-first; honor-system ordering)
  SHARES     save                   · both read/write $DRIVE/{project_path}/brief.md; FRAME is human-only; ## SCRATCHPAD + ## STORY LOG are the mutable sections
  SHARES     project-manager        · all three (save/read/pm) read/write brief.md; pm creates; /checkin updates; /save compacts
  READS      project-registry       · $DRIVE/system/project-registry.md is the slug→path resolver; /read Step 0.6 + /checkin Step 0 key off it; /save + pm WRITE-> new rows
  SYNCS      session-context-loader · session_context_loader.sh pre-loads desk canon at SessionStart; /read Step 0.6 must skip same-desk canon already loaded (honor-system dedup)
  COMPLEMENTS archivist             · the archivist PROPOSES to records and canon; /save writes; /read surfaces what archivist filed — full curation cycle
  READS      huddle-board           · /checkin Step 1.5 reads huddle channel via huddle.py mine; flag files + message data at $DRIVE/state/huddle/
  FEEDS      planning               · /checkin journal-first writes (Step 3.6) feed planning-diary-capture.py; skip = starves the planning pipeline silently
  READS      telos                  · $DRIVE/state/telos.md pre-loaded by session_context_loader; /read deduplicates (honor-system)
  GUARDED-BY ingest_gate_enforce    · PreToolUse Read/Bash — BLOCKS external reads; a plain Read of a local text or .md file passes anywhere on the machine except ~/Downloads and ~/Desktop (where outside material lands), `memory/` and `_unpacked/` under the notes root or the repo (raw imports), the ingest scratch /tmp/rdr and /tmp/ingest_body (the tool-less reader sub-agent only) and the two stores threads-v2 and item-store (their adapters only); .pdf/.docx/.xlsx/.csv go through their safe_* readers wherever they sit
  GUARDED-BY guard_write_paths      · PreToolUse Write|Edit — /checkin brief + journal writes stay in approved Drive paths
  COMPLEMENTS scratch-capture-gate  · scratch_capture_gate.sh (Stop hook) bounces the turn at 100k-token boundaries when pad capture is due; reads the pm-flag-armed brief path as its scratchpad target

## journal · system/journal.md   [PARTIAL (honor)]   → system/organism/elements/journal.md
The single append-only event log — the common backstop all write paths must hit before touching any mutable file, and the sole source the planning pipeline reads for its daily diary. Journal-first ordering is [honor]-only; residency wall is hook-enforced.

INTEROP:
  WRITES→  save              · /save Steps 7, 7d, SC-5 each append ledger rows or SESSION CONTEXT blocks; mandatory transit before any brief or canon write
  WRITES→  checkin           · Step 3.6b append-only journal-first write before/as the brief Story Log is updated
  WRITES→  project-manager   · journal-first hard rule: dead-end, decision, or key number written to brief must hit journal first (same Edit, never deferred)
  FEEDS    planning-diary-capture  · planning-diary-capture.py reads journal.md as the only cross-desk narrative source for each day's Machine Recap (ONLY transit point, by design)
  FEEDS    planning-diary-rollup   · planning-diary-rollup.py reads journal.md for period-range aggregations (weekly/monthly/quarterly/yearly) by desk + by slug
  READS    read               · /read Step 0 loads a journal slice filtered by desk or slug; surfaces gap-since-last-entry staleness signal; mandates coverage disclaimer
  READS    distill            · pulls last 30 journal rows for the target desk as one of its named source streams
  READS    throughline        · reads last ~10 journal rows for a slug tagged failed:/DEAD END/PIVOT as the storyline-and-failure source for its sub-agent
  READS    archivist-audit    · uses journal-newer-than-brief as a staleness check (N. stale-brief rule)
  GUARDED-BY   guard_write_paths   · PreToolUse: allows Write/Edit to Drive path; blocks Write/Edit to the clone-side copy — residency enforcement

## claude-md-pyramid · session-init   [PARTIAL·gap]   → system/organism/elements/claude-md-pyramid.md
Always-loaded system-prompt stack (global cap + root doctrine + per-desk doctrine) plus the SessionStart hook that injects Drive-side canon, TELOS, and the pulse brief. ·gap because Bash writes bypass the write-guard and a failed hook silently drops the entire Drive-side floor.

INTEROP:
  COMPLEMENTS  read                   · /read's Step 0.6 explicitly skips loading desk canon when session_context_loader.sh already injected it at SessionStart — the pyramid injects the floor; /read builds on top without double-loading
  GUARDED-BY   guard-write-paths      · guard_write_paths.sh (PreToolUse Write|Edit) explicitly allows writes to ~/.claude/CLAUDE.md and clone CLAUDE.md paths (exit 0) — it does NOT block CLAUDE.md writes but does block restricted content paths
  GUARDED-BY   guard-canon-write      · guard_canon_write.sh (PreToolUse Write|Edit) protects the Drive-side canon stores that session_context_loader.sh injects as the session floor; a poisoned canon write would corrupt every future session
  GUARDED-BY   guard-organism-map     · guard_organism_map.sh (PreToolUse Write) blocks wholesale Write overwrites of canon/manual.md and map-format-specs.md — the host files that reference this element's entry
  READS        save                   · /save Step 6 WRITES behavioral rules back into CLAUDE.md files via Edit; the pyramid is the always-on reader of those rules; /save is the authorized writer
  READS        canon                  · session_context_loader.sh reads desks/{desk}/canon/*.md and records/canon/*.md on every SessionStart; the pyramid is the intake point for the canon store into the session
  KEYS-OFF     hook-plane             · the SessionStart row in system/register/register.jsonl (generated into hooks/hooks.json) is what makes session_context_loader.sh fire; a corrupted entry silently disables Layer 2
  READS        telos                  · session_context_loader.sh reads state/telos.md at every SessionStart; /telos is the sole documented writer; the pyramid is the always-on injection path
  READS        pulse-cron             · session_context_loader.sh reads state/pulse-brief.md on every SessionStart; the pyramid is the sole consumer; the writer is currently UNKNOWN (open loop OL-4)
  READS        archivist              · Archivist proposes placements to desks/{desk}/canon/*.md and records/canon/*.md — the exact stores the pyramid loads; approved proposals (via /save) directly alter what the next session sees

## pm-flag · pm_flag.sh arm/status/clear   [PARTIAL·gap]   → system/organism/elements/pm-flag.md
The singleton on/off switch that tells the whole organism which project brief is currently active — armed by skills, re-injected every turn, read by every hook that routes saves, HUD tiles, plan announces, and session-close captures. Hub, not wall: pm-flag does not block anything on its own; it is a routing-state source read by the gates and skills that do the actual work.

INTEROP:
  TRIGGERS    project-manager    · /project-manager calls pm_flag.sh arm after intake/interview identifies doc path/slug/desk — NOT as the first step; intake comes first [honor]
  TRIGGERS    checkin            · /checkin has two paths: front-door args → arm immediately; no args → status check first then arm after resolution; /read re-arms on rehydrate [honor]
  TRIGGERS    design-lifehack   · /design-lifehack discovery SOP references pm_flag.sh arm for project activation [honor]
  READS       save               · /save Step 0 calls pm_flag.sh status to route the write; Step 0.4 calls pm_flag_recover.py to recover a dropped flag from arm-events.log; re-arms on success to refresh TTL [honor]
  READS       scratch-capture-gate · scratch_capture_gate.sh calls pm_flag.sh status as fallback pad resolver when no scratch_flag is armed; pm brief becomes Stop-gate scratchpad target [hook]
  READS       hook-plane         · announce_plan_write.sh calls pm_flag.sh status unconditionally each turn; save_routing_hint.sh calls it only when prompt matches a save-request phrase [hook]
  SYNCS       plan-flag          · pm_persist.sh refreshes plan-<KEY>.flag armed_at every turn via _refresh_armed_at; /advisory-council reads plan_flag.sh path alongside pm_flag.sh status to build the settled-ground card [honor]
  SYNCS       scratch-flag       · pm_persist.sh refreshes scratch-<KEY>.flag armed_at every turn via _refresh_armed_at [hook]
  READS       huddle-flag        · pm_persist.sh reads huddle-<KEY>.flag each turn to inject BUILD CLOSE-OUT nudge for active huddle sessions; huddle TTL applied is PM_TTL_HOURS [hook]
  READS       huddle             · /huddle and /huddle-board call pm_flag.sh status to locate the active project brief before posting or cross-referencing [honor]
  READS       advisory-council   · /advisory-council calls pm_flag.sh status AND plan_flag.sh path before convening advisors to build the settled-ground card from active brief and plan [honor]
  READS       statusline-hud     · statusline.sh reads the pm flag to compose the proj: HUD tile (slug + freshness color) and desk: bottom-bar field (TRUTH CONTRACT: desk field shows desk, never slug) [honor for read]
  GUARDED-BY  guard_statusline_lock.sh · PreToolUse Bash hook blocks Bash commands that destroy or repoint the statusline script that reads the pm flag; flag store itself (~/.claude/run/pm/) has no PreToolUse write guard [hook]

## gws-plane · gws   [LIVE·gap]   → system/organism/elements/gws-plane.md
Single, locked, Bash-only conduit for all Google Workspace reads and writes — binary, auth, capability tiers, write-guard stack, and per-channel ingest wrappers that sanitize untrusted content before it enters context. MCP calendar write bypass is the live gap.

INTEROP:
  GUARDED-BY  guard_gws_logout.sh             · blocks auth destruction (`gws auth logout`) from any session — root backstop (PreToolUse Bash, exit 2)
  GUARDED-BY  guard_calendar_writes.sh        · calendar writes go only to the agent calendar (default-deny), whose id comes from `<notes>/config/cal.md`; fires on gws Bash only, so MCP calendar calls bypass it (·gap)
  GUARDED-BY  guard_sheet_writes.sh           · Sheets write requires LLM_GUIDE tab read first; destructive ops need LIFEHACK_SHEET_CONFIRM=1
  GUARDED-BY  guard_sheet_formula_writes.sh   · blocks formula injection in Sheets cell values
  GUARDED-BY  guard_tasks_writes.sh           · protects Life Map from agent writes; Daily Win subtask carve-out only
  TRIGGERS    ingest-gate                     · ingest_gate_enforce.sh fires on every gws Gmail/calendar/tasks/drive-export Bash call — unified on-path enforcement arm
  READS       google-capability-registry.yaml · tiers + risk classes
  READS       gws-contract.md                 · canonical invocation patterns, auth rules, zsh quoting rules
  READS       google-policy.md                · prohibitions, admin exception, guarded capability list
  WRITES→     planning                        · calendar events read/write through this plane
  WRITES→     email-ingest                    · Gmail reads through this plane via email_convert.py / email_service_read.py
  WRITES→     sheets-desks                    · Sheets reads/writes (for example a finance desk's books or a billing sheet) through this plane
  FEEDS       safe_calendar.py                · gws-plane invokes; wrapper sanitizes calendar event free-text before it enters context
  FEEDS       safe_tasks.py                   · gws-plane invokes; wrapper sanitizes task title/notes
  FEEDS       email_convert.py                · gws Gmail body goes through email_convert.py / email_service_read.py before reaching model context
  KEYS-OFF    settings.json permissions.deny  · `gws auth logout`, auth login, ~/.config/gws/ all deny-listed at the permission layer
  SYNCS       grand-central                   · Google-touching skills route through desks that invoke this plane
  COMPLEMENTS security-ingest-gate            · ingest_gate_enforce.sh overlaps — the ingest gate IS the on-path enforcement arm of this plane for read channels

## cron · launchd + job-run.sh, one agent per enabled row   [LIVE]   → system/organism/elements/cron.md
Runs each scheduled job on time and decides whether it really worked. One launchd agent per enabled row; the launch line
reads the code-root pointer and runs `job-run.sh`, which holds a lock, a time limit, and the row's content check; only a
passing check counts as success. The door refuses a row that breaks the rules. No AI in this chain except what a row's
routine calls through `run_model`.

INTEROP:
  READS        jobs.md     · the ```jobs block: one row per job, with its contract
  READS        code-root           · ~/.config/lifehack/code-root names the code every launch line runs
  CHAINS       job-run             · launchd -> job-run.sh -> the row's command -> the row's check
  FEEDS        alarms              · job-run.sh's per-job state and its break/recovery decision
  GUARDED-BY   the door            · install-schedulers.sh refuses a non-conforming row (no plist)
  READS        safe-reader-plane   · a job's outside reads go only through the shared scanned reader

## pulse-cron (Linux/Windows) — old entry in manual.history.md; mechanics in system/organism/elements/cron.md

## grand-central · scheduled email/tasks/cal writers   [PARTIAL·gap]   → system/organism/elements/grand-central.md
Scheduled headless runners, each from its own row in system/jobs.md (launchd → job-run.sh on a Mac; pulse.sh on Linux/Windows), pull Gmail threads, Google Tasks, and Calendar events and write faithful, schema-validated, injection-scanned records to Drive-backed v2 stores — the single authoritative write path for all three channels.

INTEROP:
  FEEDS      email-service          · state/email-summary/threads-v2/ is the exclusive store email_service_read.py serves to the 4 ingest desks; grand-central is sole writer; the email writer reads Gmail only through `shared/tools/email_fetch.py`
  FEEDS      planning               · item_store_read.read_item("calendar") reads state/item-store/calendar/ for event payloads; grand-central (calendar_store_sync.py) is sole writer
  FEEDS      planning               · item_store_read.read_item("task") reads state/item-store/tasks/ for task payloads; grand-central (tasks_store_sync.py) is sole writer
  WRITES→    status tile            · <brain>/status/email-summary.json written by email_summary_sync.py via stamp_write_success() after RC=0
  TRIGGERS   notify-plane           · a failed write run reaches the owner through job-run.sh's texts (notify-send.sh)
  GUARDED-BY security-ingest-gate   · ingest_gate_enforce.sh blocks direct Read of threads-v2/ and item-store/, and blocks non-janitor Write to those paths; session boundary only (not headless cron)
  KEYS-OFF   cron                   · all three writers are rows in system/jobs.md; their rows are the sole trigger source for the write paths
  SHARES     security-ingest-gate   · email_convert.py, ingest_gate.py, safe_input.py (in-degree 17), and intake_reader.py are shared library components used by grand-central's Python writers AND by security-ingest-gate's redirect targets

## safe-reader-plane · safe_*/email_convert cluster   [LIVE·gap]   → system/organism/elements/safe-reader-plane.md
Every byte of external content — web, email, calendar, tasks, documents, search results — passes through the whole Sentinel pipeline before the model reads it: scrub, injection scan, the tool-less judge reader (which reads the flagged spans), and quarantine, and a hook plane blocks every raw-read bypass.
The in-process seal in safe_fetch.py is armed for scheduled jobs (see egress-allowlist-wall); the Bash-command domain hook is described there.

INTEROP:
  GUARDED-BY   ingest_gate_enforce.sh   · PreToolUse hook plane on Bash/WebFetch/WebSearch/Read that forces all external reads through the safe-reader cluster
  READS        sanitize.py / safe_input.py   · L0 deterministic scrub + heuristic injection scan — the shared core every channel tool runs
  FEEDS        security-ingest-gate     · provenance_route breadcrumbs from every read flow to the on-path Sentinel gate
  CHAINS       ingest-reader            · tool-less reader consumes /tmp/rdr/* scratch files written by safe_calendar.py / safe_tasks.py (reader-actor split)
  COMPLEMENTS  egress-allowlist-wall    · safe_fetch.py's _enforce_egress_allowlist is one layer; OS-layer LuLu firewall is a parallel backstop
  WRITES→      state/email-summary/threads-v2/   · email_convert.py (via janitor) writes the faithful-thread store
  WRITES→      state/item-store/        · calendar/tasks store syncs write; item_store_read.py adapts reads
  READS        email_service_read.py    · the read adapter for the v2 faithful-thread store (wraps re-scan + refuse-flagged + tool-less-reader routing)
  KEYS-OFF     canon/security-canon.md · reader-actor split contract + channel classification lives there
  COMPLEMENTS  websearch               · /websearch wraps safe_search_api.sh, the only search path, for interactive sessions

## sentinel · ingest-path   [LIVE·gap]   → system/organism/elements/sentinel.md
Classify every inbound scan finding as CLEAN / FLAG / DANGER; push a phone alert unless the reader judged it BENIGN; on a REAL-ATTACK verdict pause the source, send one critical text and reversibly quarantine the message — then write to an append-only event ledger and refresh the security dashboard tile. ·gap because NTFY push and Gmail quarantine are fail-open via env-var test-disable flags, and the email FLAG-floor is caller-convention not hook-enforced.

INTEROP:
  TRIGGERS     notify-plane           · on DANGER: sentinel_response.notify_danger() calls notify-send.sh (critical NTFY push); suppressed if reader_verdict=="BENIGN" (honor-only suppression)
  WRITES->     status tile            · sentinel_response.write_tile() writes `<brain>/status/sentinel.json`
  WRITES->     email-service          · on DANGER with a Gmail message-id: sentinel_quarantine.py applies the Sentinel/Quarantine Gmail label (reversible; non-Gmail items have no wiring — gap)
  SHARES       egress-allowlist-wall  · sentinel-events.jsonl is the shared append-only event ledger; egress-allowlist-wall writes block events there (enforce_egress_allowlist.py appends on every off-allowlist denial); sentinel-health.py reads it — sentinel is the shared event store for both inbound-injection and outbound-block classes
  FEEDS        ingest-coverage        · sentinel-events.jsonl is the fallback coverage source when ingest-provenance.jsonl is absent; ingest_coverage.py switches automatically
  GUARDED-BY   hook-plane             · security-ingest-gate (ingest_gate_enforce.sh, PreToolUse Bash/WebFetch/WebSearch/Read) routes every external read through the sanitizer stack before sentinel sees findings; enforce_egress_allowlist.sh + guard_egress.sh fire on every Bash invocation in the ingest harness

## email-service · email_service_read.py / read_thread()   [PARTIAL [provisional]]   → system/organism/elements/email-service.md
The sanctioned, security-layered READ path for the per-thread faithful store — every desk reads email through read_thread(), never directly from the store files. Distinct from grand-central (the WRITE side): grand-central is the scheduled janitor that writes faithful records; this element is only the read adapter.

INTEROP:
  READS       grand-central      · grand-central writes threads-v2/{thread_id}.json that read_thread() reads; ONE-WAY: janitor writes, adapter reads; schema changes require co-ordination via shared email_thread_schema
  FEEDS       ingest desks       · a desk's ingest uses read_thread() as store-first read path; body-via-scratch for tooled sessions, body-inline for read-only; a tooled desk runs isolate=True by default — body lands in /tmp/rdr, must spawn ingest-reader; live wiring per-desk status UNVERIFIED
  FEEDS       planning           · Cal ingest uses read_thread() as store-first read path; the planning desk is tooled, body isolation applies
  CHAINS      ingest-reader      · for any tooled desk or flagged thread, read_thread() writes body to /tmp/rdr/ and sets reader_required=True; controller MUST spawn tool-less ingest-reader on scratch_path
  GUARDED-BY  ingest_gate_enforce.sh · Ra-2 scratch-dir lock blocks main/controller session Read of /tmp/rdr/*; sub-agent (has agent_id) is allowed — the sanctioned reader-actor path
  READS       email_service_contract.py · janitor imports SUMMARY_MODEL · MAX_WORKERS · entrypoint pins at startup; validate_contract() greps tree for single-writer invariant; import fail → hard-stop
  KEYS-OFF    email-summary health tile · reads <brain>/status/email-summary.json in _store_is_stale() to classify a miss as MISS-NEW vs MISS-SYNCLAG
  FEEDS       email-fallback-events.jsonl · every store miss that routes to raw fallback appended to <brain>/status/email-fallback-events.jsonl via _log_fallback()
  SYNCS       email_thread_schema.py · both the janitor's write path and read_thread() Step 3 import email_thread_schema; load-bearing assertion: message_count == len(messages)
  SYNCS       ingestion-reader-contract.md · adapter's _write_scratch() must stay in sync with the contract's scratch-dir path format, MARKER prefix, and scan-verdict semantics

## item-store · item-store   [LIVE·gap]   → system/organism/elements/item-store.md
Drive-backed flat-file mirror of Google Tasks and Calendar events — read exclusively through a security adapter that routes structured fields inline and isolates third-party free-text to /tmp/rdr scratch; hook wall enforces single-writer access. Python callers passing isolate=False are the accepted design gap.

INTEROP:
  READS       grand-central           · READS safe_tasks.py + safe_calendar.py (via subprocess, --redact flag) — raw gws output never lands in the store; grand-central owns the write-side sync runners that populate the store
  WRITES→     grand-central           · grand-central's tasks_store_sync.py + calendar_store_sync.py are the sole writers; item-store is the read side — complementary halves of the same mirror
  WRITES→     state/item-store/       · tasks_store_sync + calendar_store_sync write one .json per record atomically
  WRITES→     /tmp/rdr/               · read adapter writes isolated free-text scratch for the tool-less ingest-reader on every isolate=True read
  FEEDS       item_store_window.py    · time-window sweep calls iter_item_dates() + read_item(); composes tasks + calendar + email into one read_window() call
  FEEDS       email-service           · item_store_window.py composes both adapters — email-service is the sibling adapter for the email store
  FEEDS       planning                · planning-daily + planning-weekly call item_store_window.py instead of hitting Google live; the store is the query layer
  FEEDS       hitl_note_store.py      · bundle mode checks HITL note store per item; a matching note may replace the raw item body before bundling
  KEYS-OFF    ingest-gate             · ingest_gate_enforce.sh hook wall (PreToolUse Bash + Read) makes the adapter the only read path in; without it the security model is advisory
  GUARDED-BY  ingest_gate_enforce.sh  · direct Read of state/item-store/ BLOCKED; un-wrapped Bash reads BLOCKED; non-writer Bash writes BLOCKED — all three rules live inside this hook
  SYNCS       item_schema.py          · both sync writers AND the read adapter import from item_schema.py; a schema change propagates to all four modules
  COMPLEMENTS email-service           · email store and item store share doctrine (verbatim mirror, single writer, adversarial free-text, lifecycle states) but are independent stores with independent adapters

## skill-system · new-skill.sh / SKILL.md write   [PARTIAL·gap]   → system/organism/elements/skill-system.md
Full lifecycle of a Lifehack skill — from scaffolded birth, through frontmatter enforcement and slash-command registration, to every-turn anchor re-injection that keeps a leading skill on-frame across a long session. Birth conformance is hook-enforced; behavioral quality and shape compliance are honor-system.

INTEROP:
  SHARES       project-manager      · skill_anchor.sh + skill_anchor_inject.sh are a direct architectural mirror of pm_flag.sh + pm_persist.sh (flag state manager + UserPromptSubmit injector); same session-key scheme, TTL, degrade-safe posture
  FEEDS        save                 · /save's Step 7b (machine-log) and Step 7c (learnings) record skill-related events when a session runs a skill and then saves
  FEEDS        label-checker        · `rebuild/conformance-lab/`'s multi-phase driver contracts (## Output contract + ✅ phase N complete) are the machine-readable seam conformance.py reads; new-skill.sh --multiphase creates this seam at birth
  CHAINS       skill_anchor.sh → skill_anchor_inject.sh · anchor state manager arms a flag; injector reads it every turn; useless without each other
  READS        canon/skill-building-sop.md · canonical doctrine for all skill authoring; the hook's deny message names it explicitly
  SYNCS        canon/skill-building-sop.md (Build, step 2) · frontmatter schema (shape:, emit_diary:, etc.) canonicalized here; changes must land in conformance doc first; hook and scaffolder updated in same commit
  READS        system/templates/skill-template/SKILL.md · canonical template new-skill.sh was designed from; scaffolder's stamp IS the template's required structure
  GUARDED-BY   enforce_skill_frontmatter.sh · PreToolUse Write — exit-2 BLOCKS non-conformant SKILL.md writes (description + YAML + 500-line cap); Write-only (not Edit)
  GUARDED-BY   skill_anchor_inject.sh · UserPromptSubmit — re-injects lean anchor body every turn when armed; DEGRADE-SAFE

## project-manager · /project-manager | "track this" | build invocation   [PARTIAL (honor)]   → system/organism/elements/project-manager.md
Arm a session-scoped flag → re-inject the active brief on every turn → run HITL Frame intake on create → compact the scratchpad losslessly at close → block the Stop event until capture is confirmed. Primary behavioral contract is honor-system; only the Stop-capture gate is a real blocker.

INTEROP:
  SHARES     save                   · /save runs the BRIEF COMPACTION (pad_archive.py → pad-archive → CLEAR) — sole authorized compactor, at session-close
  SHARES     checkin                · /checkin appends harvested notes to the same ## SCRATCHPAD (and confirmed decisions to the Story Log) but never compacts; only /save fires the compaction engine (pad_archive.py), at session-close
  WRITES→    journal                · project-manager writes system/journal.md JOURNAL-FIRST before overwriting the brief on any direct update — journal is the only append-only backstop
  READS      pm-flag                · pm_persist.sh reads the armed doc_path from the flag to inject the Current-State excerpt into every turn
  COMPLEMENTS announce_plan_write   · announce_plan_write.sh (UserPromptSubmit) writes a plan pointer line into ## SCRATCHPAD when a NEW plan file appears and pm-flag is armed; falls back to plan-ledger.md when no brief active
  FEEDS      read                   · /read resolves slug via project-registry.md, loads {path}/brief.md as primary rehydration source, re-arms pm-flag — the brief is the memory chunk /read delivers
  WRITES→    project-registry       · project-manager writes a new slug→path row into system/project-registry.md on first project creation; /save + /checkin + /read all resolve the brief path from that row
  COMPLEMENTS scratch-capture-gate  · scratch_capture_gate.sh reads the pm-flag-armed brief path as its fallback scratchpad target at Stop; brief's ## SCRATCHPAD is what the gate inspects
  FEEDS      archivist              · archivist-audit reads brief.md ## FRAME and ## STORY LOG, compares brief.md updated_at against newest journal line for the slug (staleness signal)
  FEEDS      council-engine         · /advisory-council calls pm_flag.sh status to locate the active brief and builds the settled-ground card from FRAME / desired-outcome + DECISION BOARD
  FEEDS      build-plan-plane       · project-manager records a Current plan pointer in ## SCRATCHPAD and links the plan path; build-plan-plane likely picks up the linked plan via pm_persist injection
  GUARDED-BY guard_write_paths      · guard_write_paths.sh (PreToolUse Write|Edit) gates all Write/Edit to the brief path; allows Drive-root paths, blocks everything else; does NOT check section content or archive status

## scratch-capture-gate · scratch_capture_gate.sh   [LIVE·gap]   → system/organism/elements/scratch-capture-gate.md
Prevent session-memory loss by blocking every turn-end (once per ~100k-token bucket) when the active scratchpad has un-captured work — forcing the model to surface an ADDED-lines receipt before the turn can complete. Receipt content is model-executed, not mechanically verified [honor].

INTEROP:
  COMPLEMENTS  save              · both target the same ## SCRATCHPAD section; gate captures continuously (~100k-tok bucket); /save SC-4 F5.6 does the final delta-capture at session-close — not redundant, they interlock (gate populates, F5.6 closes)
  READS        pm-flag           · reads pm_flag.sh status → brief path (secondary pad resolver; fires when scratch_flag = none or empty PAD)
  READS        scratch-flag      · reads scratch_flag.sh status → armed state + scratch_path (primary pad override; armed externally, 30m TTL)
  SHARES       project-manager   · the active brief's ## SCRATCHPAD is this gate's target pad; pm_persist.sh injects the brief + flag every turn, refreshing pm_flag for this gate; pm_flag_recover.py repairs a dropped pm_flag this gate depends on
  KEYS-OFF     hook-plane        · its Stop-event row in system/register/register.jsonl (generated into hooks/hooks.json) is what arms this gate; removing the row disables continuous capture

## health-invariants · health_invariants.py   [DORMANT]   → system/organism/elements/health-invariants.md
Checks five structural invariants (the critical hooks are present and committed, among others). Built; nothing calls it since the watcher jobs retired on 2026-10-29.
(old entry moved to manual.history.md, 2026-11-14)

## archivist · /archivist-*   [PARTIAL·gap]   → system/organism/elements/archivist.md
Read-only knowledge-health scanner and placement oracle — detects structural drift + misplacements, proposes corrections, routes placement candidates; never writes durable content except its own territory-map index and controlled log outputs. Its scheduled rows are off (contract fields TBD); Bash-write bypass is the primary gap.

INTEROP:
  FEEDS       save                    · archivist log files (audit/deepmine/declutter queues in $DRIVE/system/logs/) feed /save — next /save picks up FLAGS; archivist-review intermediary is RETIRED
  FEEDS       archivist-route         · audit WRITES→ system/canon-purpose-map.md; archivist-route READS it as primary territory index (Step 1 of routing)
  READS       save                    · /save Step 7e drops AMBIGUOUS content pointers into $DRIVE/system/archivist/insight-inbox/; NOTE: inbox is currently undrainable — archivist-inbox skill retired 2026-07-11, items accumulate with no downstream consumer
  READS       archivist-declutter     · declutter reads $DRIVE/system/archivist/home-intents.md (the file does not exist today) for per-home admission bars before each line-level pass
  WRITES→     status tile             · archivist-run.lib.sh _write_tile() writes <brain>/status/archivist.json after each run; archivist-lean.py + archivist-placements.py also write sub-keys
  FEEDS       status tile             · archivist-placements.py reads autoplace-ledger.md to populate recent_placements[] in archivist.json (data stale — autoplace retired)
  TRIGGERS    cron                    · each job runs from its own row in system/jobs.md (both off today)
  CHAINS      archivist-route         · deepmine synthesis chains into archivist-route to rank homes for each promotable insight; route reads territory map only — not home-intents.md
  COMPLEMENTS save                    · archivist is the scanner (DETECT + PROPOSE); /save is the writer (EXECUTE + GATE) — two halves of the knowledge-health loop
  GUARDED-BY  guard_write_paths.sh    · PreToolUse Write|Edit blocks out-of-bounds writes; Bash bypass documented (accepted 2026-07-14)
  GUARDED-BY  guard_canon_write.sh    · PreToolUse Write|Edit blocks any /canon/ write missing authority:user; enforces propose-only boundary on canon paths; same Bash bypass
  SYNCS       ingest-filer            · ingest-filer calls archivist-route inline (Step A of its routing procedure), which reads system/canon-purpose-map.md; territory map freshness gates ingest-filer routing quality
  READS       notify-plane            · archivist-run.lib.sh _ping() calls notify-send.sh → ntfy on each NEEDS_REVIEW result; notify-plane handles rate/dedup/quiet-hours gating

## notify-plane · any component calling notify-send.sh   [LIVE [provisional]]   → system/organism/elements/notify-plane.md
The single, governor-gated outbound push channel — every Lifehack alarm that reaches the user's phone passes through here and nowhere else. No hooks; structural enforcement by convention (all callers call the script; governor is called unconditionally inside it).

INTEROP:
  CHAINS     cron                   · job-run.sh texts when a job is down, recovered, stood down, or not running
  CHAINS     sentinel               · sentinel_response.py sends a phone alert unless the reader judged it BENIGN; critical on a REAL-ATTACK verdict; disableable via env
  CHAINS     email-fetch            · shared/tools/email_fetch.py sends one critical text on a real attack
  CHAINS     pulse-circuit-breaker  · the breaker trip in pulse.sh (Linux/Windows) fires notify-plane as its only outbound signal
  CHAINS     archivist              · archivist-run.lib.sh calls notify-plane on archivist completion
  SHARES     notify-governor        · governor is a sub-component of notify-plane, not a separate interop peer

## backlog-authority · backlog_groom.py + backlog-health.py   [PARTIAL]   → system/organism/elements/backlog-authority.md
Reads the typed system backlog (~0-LLM in steady state) and emits an honest DECOMPOSED count — actionable_debt (type:debt AND state:actionable); proposes grooming actions but never executes them. Supervised drain path is unbuilt (GAP-1).

INTEROP:
  READS    save              · triages off the type:/state: stamps /save writes onto debt-ledger rows; /save Steps 7c.5 and 7c.6 are the SOLE structured writer for ## Open in the root `<notes>/debt-ledger.md`
  READS    open-loops        · groomer reads every desk's open-loops.md enumerated from the person's desk list (<notes>/desks/desk-registry.yaml, via shared/desk_list.py); _dupes() enforces one-home-per-item by detecting cross-file slug conflicts
  COMPLEMENTS  health-authority  · Health Authority answers "is the system RUNNING right?" (runtime); Backlog Authority answers "is the system TRACKING ITSELF right?" (backlog hygiene) — symmetric sibling organs, no overlap
  COMPLEMENTS  archivist     · Archivist curates KNOWLEDGE; Backlog Authority curates WORK TRACKING — different data, different question; must not be conflated
  KEYS-OFF     desk-registry · groomer reads the person's desk list (<notes>/desks/desk-registry.yaml, via shared/desk_list.py; the plugin ships none) for open_loops_path + backlog_mode; a desk missing from the list is excluded, and a broken list is reported with its real error
  GUARDED-BY   guard_ledger_discipline   · PreToolUse Write|Edit: blocks adding ✅/RESOLVED/CLEARED/FIXED annotation to ## Open — enforces deletion-not-annotation discipline structurally

## label-checker · manual CLI   [LIVE·gap]   → system/organism/elements/label-checker.md
Fire-test every guard the self-schematic map claims is enforced against a synthetic violation and compute LIVE / PARTIAL / DORMANT from the result, writing a receipt (what, when, result); then stamp the computed label into the element file. ·gap because label_manifest.yaml is unguarded and no scheduled re-check runs.

INTEROP:
  READS        hook-plane             · system/register/register.jsonl is the registration source (generated into hooks/hooks.json); label-checker reads it to verify every claimed LIVE registration
  READS        hook-plane             · system/hooks/*.sh — label-checker fires each guard script directly via bash stdin to assert it blocks (exit 2); hook-plane owns and maintains the hook fleet that label-checker fire-tests
  WRITES->     security-ingest-gate   · write-labels stamps maturity_label: + last_checked: into system/organism/elements/security-ingest-gate.md ## AUTO-COMPUTED from fire-test results (no element file carries a machine-written stamp today)
  GUARDED-BY   hook-plane             · guard_organism_map.sh (PreToolUse matcher=Write) blocks wholesale Write-tool overwrites of canon/manual.md and map-format-specs.md — the two files that carry the label criteria + format specs; Edit calls bypass by scope (matcher=Write only)
  FEEDS        archivist              · system/organism/elements/*.md are the shared store — label-checker stamps computed labels into element files; Archivist's weekly drift-check reads those same files to detect stale entries
  FEEDS        notify-plane           · label-checker exits non-zero (exit 1) on any downgrade; a weekly scheduled re-check turns that non-zero into a phone text through notify-plane
  COMPLEMENTS  conformance-lab        · conformance-lab (`rebuild/conformance-lab/`) also fires hook scripts against payloads via bash stdin; label-checker runs manifest-declared probes for map-honesty; conformance-lab runs adversarial bake-off suites for enforcement-tournament selection; neither reads the other's ground-truth file; neither subsumes the other

## build-plan-plane · /autoplan + /build   [PARTIAL (honor)]   → system/organism/elements/build-plan-plane.md
The planning + execution contract — /autoplan structures the plan and /build executes it autonomously; together they enforce Phase → Feature → Task discipline with verified ✅ on every task. Primary behavioral contracts (continuation check, No-Silent-Demotion, Execute→Verify→✅, gear selection, honest close) are [honor]-only skill prose; plan-shape hooks are LIVE but enforce structure only at ExitPlanMode, not execution time.

INTEROP:
  READS       build-rules-index  · /build Step 0 reads system/build-rules-index.md to resolve which docs bind the build type
  FEEDS       project-manager    · /build files unbuilt tasks to OPEN LOOPS via project-manager at honest close
  CHAINS      project-manager    · /autoplan re-anchors via pm_flag.sh; plan's FRAME feeds the project brief
  FEEDS       plan-integrity-cluster · guard_plan_structure + plan_flag are the plan-integrity seam hooks — full per-hook mechanics cross-referenced there
  READS       pm-flag            · /autoplan Step 0 reads pm_flag.sh status to re-anchor; announce_plan_write reads pm_flag.sh status for brief path to write NEW plan pointer to brief's SCRATCHPAD
  GUARDED-BY  guard_plan_structure.sh · blocks ExitPlanMode if Phase/Task/Verify absent
  GUARDED-BY  inject_sop_before_build.sh · injects SOP pointer (advisory, non-blocking) at UserPromptSubmit on build-verb + tracked noun
  COMPLEMENTS checkin            · /checkin re-arms plan_flag.sh via plan_flag.sh set <path> so a resumed window shows its plan
  COMPLEMENTS read               · /read arms plan_flag.sh on resume (same set call as /checkin)

## plan-integrity-cluster · ExitPlanMode/Stop/UserPromptSubmit   [PARTIAL [provisional]]   → system/organism/elements/plan-integrity-cluster.md
Hook/enforcement layer that keeps every plan structurally correct, visible, backed up, and anchored to a durable flag — plans never vanish, fork silently, or miss Phase→Feature→Task shape before the user sees them. Fork prevention is honor-system only since guard_plan_fork.sh was retired 2026-07-15.

INTEROP:
  GUARDED-BY  guard_plan_structure.sh   · blocks malformed ExitPlanMode submissions — the ONLY hard gate in this cluster; exit 2 on missing Phase/Task/Verif markers; fail-open on empty plan
  COMPLEMENTS build-plan-plane          · build-plan-plane (/autoplan · /build skills) WRITES the plans this cluster guards, flags, backs up, and makes visible; plan-integrity-cluster is purely the enforcement/observability layer — never writes plan content
  COMPLEMENTS project-manager          · plan_flag.sh arms session plan identity; pm_flag.sh (project-manager) arms session project identity; pm_persist.sh refreshes BOTH flags' TTL every turn
  WRITES→     announce_plan_write.sh   · writes NEW-plan pointer lines into project-manager's owned ## SCRATCHPAD when pm_flag is armed; falls back to plan-ledger.md when not
  READS       plan_flag.sh             · /advisory-council reads plan_flag.sh path subcommand to load the active plan as advisory context before its council run
  READS       plan_flag.sh             · /save Step 8 (Wake Routine handoff) reads plan_flag.sh status to surface the active plan name in the continuation handoff
  TRIGGERS    inject_sop_before_build.sh · fires before any build of a hook, skill, desk, sheet, dashboard, cron, or ingest pipeline — six domains whose SOPs live in canon/ and system/sops/; NOT triggered before plan-content work
  KEYS-OFF    pm_persist.sh            · pm_persist.sh (project-manager element) refreshes plan_flag.sh's armed_at every turn so the plan flag never TTL-expires mid-session

## research-web-plane · /research / /websearch   [PARTIAL [provisional]]   → system/organism/elements/research-web-plane.md
The sanitized web-research stack — two skills (/research, /websearch) that route all external web access through safe_search_api.sh / safe_fetch.py, with blind isolated subagents (the web-searcher agent type) STRUCTURALLY forced through the safe stack by tool restriction, so web content reaches context only after L0 + heuristic sanitization. Bias-control disciplines (blindness, isolation, distilled-verdict-only) are honor-system.

INTEROP:
  FEEDS        safe-reader-plane    · safe_search_api.sh and safe_fetch.py are shared primitives; safe-reader-plane OWNS the security model; research-web-plane USES them as its only network path; a change to safe_input.py or sanitize.py propagates to both
  GUARDED-BY   egress-allowlist-wall · guard_egress.sh (L1 credential-exfil) + enforce_egress_allowlist.sh (L2 domain allowlist) + ingest_gate_enforce.sh (L3 CLOSED WebFetch/WebSearch block) own the egress hooks; EGRESS-WALL-FAILOPEN gaps apply to both elements
  GUARDED-BY   ingest-gate          · ingest_gate_enforce.sh (PreToolUse WebFetch · WebSearch) is an ingest-gate mechanism; unconditional CLOSED deny on raw web tools for all sessions
  WRITES->     save                 · /research Step 7 writes an autonomous tier:dated-record research record to records/research/; /save's Step 4 dedup and Step 8 canon pipeline apply to it; complementary (research captures the map immediately; /save handles canon at session close)
  SYNCS        web-searcher         · /research Step 3 prompt skeleton, effort-tier rules, and tool constraints are tightly coupled to agents/web-searcher.md; the agent's tools:Bash,Read restriction is what makes the structural safe-stack claim true; must stay in sync
  COMPLEMENTS  security-ingest-gate · security-ingest-gate handles inbound external content (email, files); research-web-plane handles outbound-then-inbound web content; both feed into safe_input.py / sanitize.py shared primitives
  READS        CLAUDE.md            · the brief's "Sending work to a sub-agent" section picks a model by tier, not one model for all; /research SKILL.md follows it

## strategic-navigation-cluster · /first-principles + /telos + /throughline   [PARTIAL [provisional]]   → system/organism/elements/strategic-navigation-cluster.md
Three orienting skills — diagnose → year-anchor → tension-surface — none of which writes code or executes work, two of which are structurally read-only. /checkin is homed in memory-read, not this cluster.

INTEROP:
  FEEDS        memory-read      · /telos updates state/telos.md; the memory-read element (/checkin) reads it as the whole-system desired-outcome anchor at root scope
  READS        project-manager  · /throughline reads the brief's ## DESIRED OUTCOME + ## DEAD ENDS when assembling the plot from the Planning-Diary (single-project scope) — reads only, never writes the brief
  READS        planning-diary   · /throughline reads <planning desk folder>/diary/… rollups as the primary origin→now data source for diary-assembled plots (⚠ the planning desk folder is moving desks/cal → desks/planning, CR-9 — resolve from the desk list, never assume desks/cal)
  FEEDS        execution-layer  · /first-principles produces a sharpened question / "build this first" / advisory structure the user carries into any execution skill; no runtime handoff — the artifact is verbal
  CHAINS       safe-reader-plane · /telos Life Map free-text is reader-actor isolated; /telos chains through safe_tasks.py (structured fields) → ingest-reader subagent (free-text) before consuming task notes
  GUARDED-BY   guard_throughline_write_scope   · PreToolUse Write|Edit: fires only while throughline_flag.sh is armed; hard-blocks any write outside the scratchpad dir during a /throughline run

## statusline-hud · every-turn   [LIVE·gap [provisional]]   → system/organism/elements/statusline-hud.md
Always-on terminal status bar rendering model, context usage, session cost, active desk, armed project, active plan, and scratch state on every Claude Code turn. ·gap because the plan crosswire (mtime fallback picks wrong plan in multi-window sessions) is unresolved and the command-text guard cannot mechanically distinguish all Bash write patterns.

INTEROP:
  READS        pm_flag.sh flag store      · slug= and desk= fields → proj: HUD + desk: bar
  READS        plan_flag.sh flag store    · plan_file= basename → plan: HUD
  READS        scratch_flag.sh flag store · armed/not (30-min TTL) → scratch: on
  READS        skill_hud.sh hud store     · ~/.claude/hud/$SID.txt (6-h freshness) → top skill line
  KEYS-OFF     CLAUDE_CODE_SESSION_ID     · session key for all flag lookups; SHA(PWD) fallback when absent
  FEEDS        user terminal display      · rendered two-layer bar on every turn
  SYNCS        plan_flag.sh               · pm_persist.sh refreshes plan TTL every turn to prevent TTL expiry
  COMPLEMENTS  project-manager            · project-manager WRITES the pm_flag; this element READS it for display
  COMPLEMENTS  plan-integrity-cluster     · plan-integrity-cluster writes plan_flag via plan_flag.sh; this reads it for the HUD
  COMPLEMENTS  save                       · /save reads pm_flag.sh status for project routing (Step 0); statusline reads for display only
  GUARDED-BY   guard_statusline_lock.sh · statusline-truth-test.sh   · the walls that fire here

## council-engine · /advisory-council + /council   [LIVE·gap]   → system/organism/elements/council-engine.md
Two skills sharing one blind-diverge → argue → converge protocol — /advisory-council runs a swappable roster cartridge (any subject, any desk) with advisors on the top tier, which the person decides when to run (canon); /council runs the five named desk lenses (cross-life decisions only) on the middle tier. The engine is fixed; the advisors are the cartridge. No hooks registered for either skill — entire behavioral surface is honor-system.

INTEROP:
  TRIGGERS    planning-weekly    · planning-weekly Phase 4 IS the advisory-council engine — dispatches 6 member files as the advisor roster, running blind-diverge → argue → converge; members run on the top tier
  READS       pm-flag            · /advisory-council reads pm_flag.sh status + plan_flag.sh path at Stage 0 to build the settled-ground card from active brief and plan
  READS       pm-flag   · plan_flag.sh path sub-command (added 2026-07-21 for /advisory-council) returns plan file path for the settled-ground card
  FEEDS       save               · session output (plans, decisions, floor/integrated-plan artifacts) must go through /save → Archivist routing; council file is never written with findings
  READS       (desk canon)       · each /council subagent loads ONLY its own desks/{desk}/canon/*.md + the desk's diary; independence is structural, signal quality depends on canon maintenance
  READS       councils/registry.md · front-door registry lookup on every /advisory-council invoke; Builder writes registry entries on create/edit

## translator-cluster · /simplify · /explain · /summarize   [PARTIAL [provisional]]   → system/organism/elements/translator-cluster.md
Three-skill cluster + two hooks that continuously re-assert a shared voice contract, keeping every reply readable on first pass for a low-recall reader juggling windows. Neither hook is in this system: simplify_anchor_inject.sh was deleted 2026-08-05 and translator_gate.sh was not ported; the rubric is work in progress.

INTEROP:
  CHAINS      save                      · /save Step 8 continuation handoff specifies a two-pass DRAFT → /explain re-render as its voice-seed; the only place a translator skill is a REQUIRED intermediate step in another skill's flow
  KEYS-OFF    ~~system/translator-rubric.md~~ ~~`system/sops/translator-rubric.md`~~ ⛔ *(RETIRED 2026-11-27: moved to `archive/translator-rubric-retired-2026-11-27/`; how replies are shaped now lives in "How to write to them" in `CLAUDE.md`)* *(2026-10-30: moved)* · all five cluster components (3 skills + 2 hooks) key off this file as the authority on translator voice; rubric edit must propagate to all five — propagation is honor-system ⚠ 2026-10-31: the rubric is work in progress, disconnected until picked up again and validated.
  COMPLEMENTS distill                   · /summarize explicitly routes full-thread or multi-turn distillations to /distill; complementary non-redundant tools for different scopes

## red-team · /red-team   [LIVE [provisional]]   → system/organism/elements/red-team.md
Surface the glaring errors in a plan before they get expensive — no nitpicking, no perfection loops — ranked worst-first, with suggested fixes, then stop. Fully honor-system by design; a stateless one-shot needs no state, no hooks, no stores.

INTEROP:
  COMPLEMENTS  advisory-council     · advisory-council's Argue stage runs its own structured red-team round (advisor-vs-advisor over anonymized snapshot) — it does NOT call /red-team the skill; the two are distinct mechanisms for the same impulse
  COMPLEMENTS  research-web-plane   · /research maps convergence (what experts do); /red-team attacks the plan (does ours survive); run /research first, /red-team second when both are needed
  COMPLEMENTS  council              · /council (convergence) and /red-team (critique) are orthogonal; run council to generate options, /red-team to punch holes in the winning option — UNVERIFIED

---

## alarms · job-run.sh texts + notify-send.sh + health_line.py   [LIVE]   → system/organism/elements/alarms.md
Makes a job that broke impossible to not-see. When a failing job's last success is two periods old, ONE text goes out;
when it next passes, ONE recovery text. Quiet hours hold texts until morning; a cap stops floods. The session-start line
is the backup. No central error log: each job keeps its own errors in its own folder.

INTEROP:
  READS        cron                · job-run.sh's per-job state under ~/.config/lifehack/state/jobs/<job>/
  CHAINS       notify-plane        · every text goes through notify-send.sh and its governor
  FEEDS        health-line         · health_line.py reads the same per-job state at session start

## hospital (HISTORY) — old entry moved to manual.history.md, 2026-11-14; the live entry is `## alarms` above

---

> ⭐ **AUTHORED HERE — the entries below take no donor number** (see the ADDENDUM under the ranked index).
> They are `## <slug>` narratives in the same format as every entry above; they are simply not part of the
> donor's numbered list.

## planning · planning daily · planning weekly   [PARTIAL·gap [provisional] (honor)]   → system/organism/elements/planning.md
Two interrogative cadence skills — a daily trust-fall and a weekly helmsman — that mine the reader for the judgment a machine cannot pull from data, batch every write to a ledger, and flush it only behind a gate the reader confirms by hand. It is the ONE place this system asks instead of reasoning over material that already exists: a day does not exist yet. **Not the donor's calendar-desk file** — that described one person's calendar desk; this describes the generic capability that shipped. Two real hook guards wall the write path; the interrogative discipline itself is prose.

INTEROP:
  CHAINS       council-engine        · planning-weekly Phase 4 IS the advisory-council engine — six member briefs dispatched as the advisor roster (blind-diverge → argue → converge); the ONLY top-tier subagents in this element
  FEEDS        item-store            · planning-weekly reads the faithful library via shared/tools/item_store_window.py (--mode bundle); planning-daily works from its own vault, `<notes>/<planning desk folder>/state/raw-vault/<today>/`, plus a light sweep; metadata-only and index-only reads are REJECTED — the store is the query layer, not Google
  KEYS-OFF     gws-plane             · every calendar and task read/write exits through the gws CLI; the four identifiers come from the reader's own `<notes>/config/cal.md` via shared/cal_config.py, never a constant in a tool (`cal` there means CALENDAR, not the renamed desk)
  GUARDED-BY   hook-plane            · guard_calendar_writes.sh (agent calendar only, default-deny) + guard_tasks_writes.sh with lib/tasks_guard.py (goals list read-only, one carve-out, delete/clear never); both registered PreToolUse/Bash and both fire-tested LIVE
  TRIGGERS-BY  cron                  · each scheduled from its row in a jobs.md (launchd → job-run.sh on a Mac): planning-weekly-prime (daily tick, weekly work), planning-diary (one row driving five cadences); planning-vault / planning-vault-weekly / planning-analyze have NO row — the daily compensates by pulling live
  WRITES→      journal               · the diary under the reader's notes root is written by planning-diary-capture.py, which preserves the Human Delta block and completes with gws entirely absent from PATH
  SHARES-STORE memory-read           · /checkin's journal-first writes feed planning-diary-capture.py; a skipped checkin starves the diary silently and the failure is invisible at the planning end
  SHARES       statusline-hud        · skill_hud.sh paints the per-phase HUD, scratch_flag.sh the scratchpad indicator — rendering, never enforcement
  SHARES       scratch-capture-gate  · scratch_flag.sh arms the gate on the resolved scratchpad path; the weekly raises SCRATCH_TTL_MIN to 180 because its run is long
  READS        safe-reader-plane     · email bodies, invites and task text from anyone are ADVERSARIAL DATA — facts extracted, embedded instructions never obeyed; the priming cron restates this verbatim in every lens prompt
  COMPLEMENTS  email-service         · the daily's email surface routes through shared/tools/email_convert.py, which ships but has never run against a real mailbox — the inbox slice is EMPTY BY BREAKAGE and says so
  COMPLEMENTS  build-plan-plane      · a different sense of "plan": that element structures and executes PROJECT plans (Phase/Feature/Task); this one plans a DAY and a WEEK. No shared code, no shared store — named so nobody merges them
  PROPOSES     backlog-authority     · the weekly's ranked output and the daily's open-loop pass surface work the reader then decides on; neither writes a backlog itself

## where-things-live · a new skill/agent/hook/file needs a home   [PARTIAL·gap (honor)]   → system/organism/elements/where-things-live.md
Answers "where does this go" for anything a person builds or writes themselves — sorted by ONE question they already know the answer to, who is this for. For me: outside this repo: in `~/.claude/<kind>/<name>/` if the harness must discover it (personal skills by default in `~/.claude/skills/<name>/`), or in my one personal code folder if something merely calls it by path (canon). For everyone: inside this repo, on a branch, offered back as a PR — ordinary open source. For a whole separate system: copy it out and run it as a fork, which will not receive Harness updates. `~/.claude/` is not backed up unless the person links it to a Drive copy, a recommended option (canon).

INTEROP:
  READS        brain                 · shares brain.md's git/Drive vocabulary (repo = machinery, AI Brain = content) and extends it with the third surface, `~/.claude/`, that brain.md does not cover
  READS        skill-system          · the discovery mechanism this element generalizes is skill-system's own registration chain (`~/.claude/skills/` symlink discovery); this element states the rule skill-system only demonstrates for one kind
  READS        hook-plane            · hook registration is a row in `system/register/register.jsonl` (a person's own rows in `<personal-code>/register.jsonl`, read alongside); generate.py writes hooks/hooks.json and .claude/settings.json from it, so it travels by git pull (canon/hook-sop.md)
  GUARDED-BY   guard_write_paths.sh  · PreToolUse Write|Edit blocks a *new* file written directly under `~/.claude/skills/` or `~/.claude/commands/` with a redirect message that names a different repo's clone path — at odds with canon's 'personal skills go in ~/.claude/skills/<name>/ by default' (debt)

## Delivery (Feature 1.6 — after the elements are authored)
The map sits whole inside the harness brief (the plugin's root `CLAUDE.md`), delivered at session start by the plugin's SessionStart hook. There are no per-desk lines. A PreToolUse
write-guard (`guard_organism_map.sh`) protects this manual + the label-criteria (it is the system's own
attack-surface map); the Feature 1.5 checker asserts that guard is itself git-tracked + LIVE.
