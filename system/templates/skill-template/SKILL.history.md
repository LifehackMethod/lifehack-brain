---
title: "Skill template (SKILL.md): history log"
what: "Retired and moved text from SKILL.md, kept verbatim and dated so nothing is lost. Not read in normal use."
read_in_normal_use: false
base_file: "system/templates/skill-template/SKILL.md as frozen 2026-11-14 (freeze-2026-11-14, V2 HEAD 0037ccb)"
created: 2026-11-14
status: "draft — lands with the fine-china edit pass, round three"
---

# Skill template (SKILL.md): history log

Each entry is one passage moved out of the document on 2026-11-14 (round three 'lowerbooks'). Line numbers are the frozen base's. The original is copied word for word inside each fenced block. Append-only.

## 2026-11-14 · MOVE · lines 87-91 · G3-47

- Reason: factual fix (canon): K39 — the CF-n conformance checklist was archived whole (Enver, 2026-11-10) and has no code behind it; replaced by the skills SOP Build step 2 check.

~~~~
## Conformance checklist
- [ ] CF-14  `shape:` present (+ matches the runner shape A/B/C)
- [ ] CF-5   LLM-bearing → JUDGMENT_SPEC present; fetch + emit separated by the `claude -p` boundary
- [ ] CF-1/6 tile written via `emit_status.py` (atomic; never hand-rolled); `verify-connections.py` GREEN
- [ ] CF-8   registered in `jobs.md`, DISABLED until the supervised test passes
~~~~


## 2027-01-01 · RETIRE · whole file · build-skill-v2 Round 1 piece (a)

- Reason: CONTRACT.md (2027-01-01) is the newer word; SKILL.md rebuilt to it. The old template listed `cron-producer` as a fourth shape, carried JUDGMENT_SPEC / Storage / Tile / Notification / Dedup / Authorization sections for it, and had no frame.md / wiring.md (CONTRACT.md §7 C6). The whole prior file is kept below verbatim.

~~~~
---
# ── FRONTMATTER — fill for your shape; delete the lines that don't apply ──
skill: {kebab-slug}              # matches the directory name; for a cron-producer, also its jobs.md row name
title: {Human Readable Name}
shape: {interactive-workflow | command | utility | cron-producer}   # or a list of two, e.g. [command, interactive-workflow]; prefer one
version: 0.1.0                   # OPTIONAL — only for a skill with a real changelog (updated_at already marks change)
status: draft                    # draft | active | deprecated
description: {third person, starting "Use when…", leading with the situation}
# ── cron-producer ONLY ──
desk: {desk-slug}                # owning desk
# (a cron-producer emits a tile by definition — no `emit_tile` flag needed)
emit_diary: true                 # ONLY if it ALSO writes a dated diary entry (omit otherwise)
# ── interactive-workflow / utility ONLY ──
triggers: [{phrase one}, {phrase two}]      # how the user invokes it (producers have none)
# allowed-tools: [Read, Glob, Grep, Bash]   # optional tool allowlist (utility)
created_at: {YYYY-MM-DD}
updated_at: {YYYY-MM-DD}
---

# {Title}
### {one line — what this skill does}

## Desired outcome
{The JOB in one paragraph. What "done" looks like. — ALL SHAPES}

## Musts
- {safety / autonomy invariants — what this skill must not do (each must carries who approved it and when) — ALL SHAPES}

<!-- ═══════════════════════════════════════════════════════════════════════════
     JUDGMENT_SPEC — LLM-BEARING CRON-PRODUCERS ONLY (runner shapes A / C).
     OMIT THIS ENTIRE SECTION for: interactive-workflow · utility ·
     LLM-free shape-B health-emitters (no judgment step → no JUDGMENT_SPEC).
     ═══════════════════════════════════════════════════════════════════════════ -->
## JUDGMENT_SPEC
inputs:
  - name: {binding}
    source: {where it comes from — e.g. the Read-only reader agent (`ingest-reader`, smallest tier) → email_convert.py + scan_for_injection}
    format: {shape}
outputs:
  - name: {field}
    schema: {type / enum / prose}
    example: {one real value}
thin_ai_boundary:
  code_does: |
    {auth · fetch · sanitize · dedup · label-moves · atomic write · buzz · emit_status.py — the plumbing}
  llm_does: |
    {the ONE judgment — classify / score / grade / rank / synthesize}
  swap_seam:
    call_site: {the `run_model` call (system/tools/model.lib.sh) that hands the judgment to the model}
    input_contract: {exact schema a replacement agent must ACCEPT — mirrors `inputs`}
    output_contract: {exact schema it must EMIT — mirrors `outputs`}

## Procedure
{The numbered steps. — ALL SHAPES
  · cron-producer: ingest (deterministic code) → process (the LLM judgment, per JUDGMENT_SPEC) → emit (validated tile)
  · interactive-workflow: the human-gated steps (every write waits for explicit user confirmation)
  · utility: the helper / routing logic}

<!-- ═══ STORAGE + TILE — CRON-PRODUCERS ONLY. Omit for interactive-workflow / utility. ═══ -->
## Storage
{where durable output lands — file paths, the per-run record dir}

## Tile
{Emit the desk tile via `emit_status.py` (P1) — NEVER hand-roll `json.dump`.
 `system/schemas/desk-status-contract.md` ⛔ never landed (donor spillover, parked at
 system/parked/2026-08-23-donor-spillover/system/schemas/desk-status-contract.md) — the envelope
 (schema_version 2) is defined instead by `emit_status.py` itself, the only thing that writes a tile.
 Set: stale_after_s · work_count · work_noun · items[] · link. The desk-specific payload rides alongside.}

<!-- ═══ NOTIFICATION — only if this skill buzzes the user. ═══ -->
## Notification
{Route through `notify-send.sh` (P10) — never curl ntfy directly.
 Use `--priority critical` ONLY for a DANGER / P0 alert (it bypasses quiet-hours + the cap).}

<!-- ═══ DEDUP / IDEMPOTENCY — CRON-PRODUCERS. ═══ -->
## Dedup / idempotency
{the high-water marker / "never re-pull" rule; safe to re-run}

## What this does NOT do
- {scope edges — recommended for cron-producers}

<!-- ═══ AUTHORIZATION — MAIL-INGEST (runner shape A) ONLY. ═══ -->
## Authorization checklist
- {trusted-lane identity; body-read split (orchestrator never reads raw bodies); per-item Sentinel gate}

<!-- ═══ CONFORMANCE — required for cron-producers; optional otherwise. ═══ -->
## Check before use
- {run the check in the skills SOP, Build step 2 (`canon/skill-building-sop.md`): `skill:` matches the folder; `shape:` present; the outcome in the first few lines; everything it writes named with its path; an early-stop path written down.}

<!-- ─────────────────────────────────────────────────────────────────────────────
HOW TO USE THIS TEMPLATE
1. Copy this directory to `~/.claude/skills/{your-skill}/` (canon; skills SOP Build step 2). A desk's skills live there too.
2. Fill the frontmatter for your shape; DELETE the shape lines + body sections that don't apply
   (the `<!-- ... ONLY -->` markers tell you what to drop — a clean interactive skill has NO
   JUDGMENT_SPEC, Storage, Tile, Dedup, or Authorization section).
3. Run the checks in Check before use.
Spec + rationale: `canon/skill-building-sop.md (Build, step 2)`.
(Supersedes the pre-runner-standard `system/templates/ingest-skill-template.md` ⛔ — donor spillover,
parked at system/parked/2026-08-23-donor-spillover/system/templates/ingest-skill-template.md, never
ported here — this template is what actually superseded it.)
───────────────────────────────────────────────────────────────────────────── -->
~~~~

## 2027-01-01 · RETIRE · card.template.json (whole file) · build-skill-v2 Round 1 piece (a)

- Reason: rebuilt to CONTRACT.md §2 (adds `kind`, required `inputs`, stage ids equal to `prompts/<id>.md`). Prior file kept verbatim.

~~~~
{
  "_readme": "The stage card for a long (multi-stage) skill, run by system/parts/stage_runner.py (see RUNNER.md beside this file). Copy into your skill folder as card.json and fill in. One stage = one step of the skill. mode 'talk' means the person converses and moves on with /next; mode 'alone' means the step runs unattended and advances on a verified pass. Placeholder stages below show the shape -- replace them. Every path is relative: 'prompt' to this card's folder, 'out'/'extra'/'inputs' to the run folder the runner creates. checks vocabulary: headings (lines that must appear exactly), min_words (prose words under headings), code_word (a line 'Code word: <word>' matching the word the runner handed out), forbid (forbidden_content.py rules -- the runner calls that part, never re-implements it), require_sections (section_present.py rules), order (order_lint.py rules), phase_gate ({phase, contract} for phase_gate.py). Keep every check backed by one of the parts -- do not invent a check the runner does not know.",
  "skill": "<skill-name>",
  "stop_limit": 3,
  "stages": [
    {
      "id": "01-gather",
      "mode": "talk",
      "prompt": "prompts/01-gather.md",
      "out": "out/01-gather.md",
      "checks": {
        "headings": ["## Frame"],
        "min_words": 40,
        "code_word": true
      }
    },
    {
      "id": "02-analyze",
      "mode": "alone",
      "prompt": "prompts/02-analyze.md",
      "out": "out/02-analyze.md",
      "inputs": ["out/01-gather.md"],
      "checks": {
        "headings": ["## Analysis"],
        "min_words": 80,
        "code_word": true,
        "forbid": [
          { "id": "conclusion-early", "term": "<the withheld term>", "mode": "declaration", "why": "spec: named only in a later stage" }
        ],
        "order": [
          { "id": "arc-before-verdict", "before": { "id": "arc", "sequence": ["<a>", "<b>", "<c>"] }, "after": { "id": "verdict", "term": "<the verdict term>" }, "why": "spec: the arc first, then the verdict" }
        ]
      }
    }
  ]
}
~~~~
