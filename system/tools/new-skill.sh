#!/bin/bash
# new-skill.sh — the birth path: scaffold a drafted skill folder from the skill template.
#
# LLM CONTEXT
#   WHY:      A skill is born as a folder in a known shape that code can check without judgment
#             (system/templates/skill-template/CONTRACT.md). This script is the one way a folder is
#             born: it copies the template, fills the names, picks the shape by step count, and
#             has code write the review mark (`.stamp.json`, status drafted) through
#             system/parts/review_mark.py. No folder leaves here `reviewed`.
#   SHAPES:   one step  = a command: SKILL.md (with a `## Step` section), frame.md, wiring.md,
#                         no card.json, no prompts/*.md.
#             two+ steps = a skill: card.json plus one prompts/<id>.md per step.
#             `--shape command` is one step; `--shape interactive-workflow` needs two or more;
#             `--shape utility` follows the command rules with one step and the skill rules with
#             two or more (CONTRACT.md §1.1). `cron-producer` is not a shape (retired).
#   WHERE:    a folder inside this plugin clone is a plugin folder (no decisions.md: the owner's
#             decisions live in his notes); anywhere else is personal (decisions.md included).
#             `--where` overrides the guess.
#   USAGE:    bash system/tools/new-skill.sh <skill-name> --into <parent-folder> \
#               --description "Use when ..." [--shape command|interactive-workflow|utility] \
#               [--steps id-1,id-2,...] [--title "Human Title"] [--desk <desk>] [--where plugin|personal]
#   EXIT:     0 born and stamped drafted · 1 refused (bad input, folder exists, stamp failed) · 2 usage.
#   GUARDS:   refuses an existing destination (never overwrites); refuses a description that does not
#             start "Use when", holds a line break, or pushes name+description past 1,536 characters.
#             The conformance check (system/tools/conform.py --json) runs at birth WATCH-ONLY: its
#             result is printed, never a refusal (Round 1).
#   SIGNPOST: CONTRACT.md and the template beside it; the stamp code system/parts/review_mark.py;
#             the prior scaffolder (SKILL.md + order_lint gate, --multiphase) is in git history
#             before 2027-01-01.
set -euo pipefail

CODE="$(cd "$(dirname "$0")/../.." && pwd)"
TEMPLATE="$CODE/system/templates/skill-template"
REVIEW_MARK="$CODE/system/parts/review_mark.py"
CONFORM="$CODE/system/tools/conform.py"
BUILDER_VERSION="2.0.0"

NAME=""; INTO=""; DESCRIPTION=""; SHAPE="interactive-workflow"; SHAPE_SET=0
STEPS=""; TITLE=""; DESK=""; WHERE=""

usage() { grep -E '^#( |$)' "$0" | sed 's/^# \{0,1\}//' | sed -n '1,30p'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --into)        INTO="${2:?--into needs a folder}"; shift 2 ;;
    --description) DESCRIPTION="${2:?--description needs a value}"; shift 2 ;;
    --shape)       SHAPE="${2:?--shape needs a value}"; SHAPE_SET=1; shift 2 ;;
    --steps)       STEPS="${2:?--steps needs a comma list}"; shift 2 ;;
    --title)       TITLE="${2:?--title needs a value}"; shift 2 ;;
    --desk)        DESK="${2:?--desk needs a value}"; shift 2 ;;
    --where)       WHERE="${2:?--where needs plugin or personal}"; shift 2 ;;
    -h|--help)     usage; exit 0 ;;
    -*)            echo "ERROR: unknown flag: $1" >&2; exit 2 ;;
    *)             [ -z "$NAME" ] || { echo "ERROR: one skill name only (got '$NAME' and '$1')" >&2; exit 2; }
                   NAME="$1"; shift ;;
  esac
done

[ -n "$NAME" ] || { echo "ERROR: skill name required." >&2; usage >&2; exit 2; }
[ -n "$INTO" ] || { echo "ERROR: --into <parent-folder> is required (no default: a new folder must never land in a live skills path by accident)." >&2; exit 2; }
[ -d "$INTO" ] || { echo "ERROR: --into folder does not exist: $INTO" >&2; exit 1; }
[ -f "$REVIEW_MARK" ] || { echo "ERROR: stamp code missing: $REVIEW_MARK" >&2; exit 1; }

DEST="$(cd "$INTO" && pwd)/$NAME"

# All checks and the copy live in one Python block so paths and text are handled without shell
# quoting traps. It prints the destination on success; any refusal exits 1 with the reason.
python3 - "$TEMPLATE" "$DEST" "$NAME" "$DESCRIPTION" "$SHAPE" "$SHAPE_SET" "$STEPS" "$TITLE" "$DESK" "$WHERE" "$CODE" <<'PY'
import datetime, json, os, re, shutil, sys

(template, dest, name, desc, shape, shape_set, steps, title, desk, where, code) = sys.argv[1:12]

def refuse(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
if not KEBAB.match(name):
    refuse(f"skill name must be kebab-case (a-z, 0-9, hyphens): got {name!r}")
if os.path.lexists(dest):
    refuse(f"{dest} already exists. The scaffolder never overwrites; pick another name or move it aside.")

desc = desc.strip()
if not desc:
    refuse('--description is required: third person, starting "Use when", naming the situation.')
if "\n" in desc or "\r" in desc:
    refuse("--description must be one line.")
if not desc.startswith("Use when"):
    refuse('--description must start "Use when" (CONTRACT.md §1.2).')
if len(name) + len(desc) > 1536:
    refuse(f"name + description is {len(name) + len(desc)} characters; the listing limit is 1,536.")

if shape not in ("command", "interactive-workflow", "utility"):
    refuse(f"--shape must be command, interactive-workflow or utility (cron-producer is retired): got {shape!r}")

ids = [s.strip() for s in steps.split(",") if s.strip()] if steps else []
for i in ids:
    if not KEBAB.match(i):
        refuse(f"step id must be kebab-case: {i!r}")
if len(set(ids)) != len(ids):
    refuse("step ids must be unique.")

if shape == "command":
    if len(ids) > 1:
        refuse("a command is one step; two or more steps is a skill (use --shape interactive-workflow).")
    layout = "command"
elif shape == "interactive-workflow":
    if len(ids) == 1:
        refuse("an interactive-workflow has two or more steps; one step is a command (use --shape command).")
    ids = ids or ["step-1", "step-2"]
    layout = "skill"
else:  # utility: one step follows the command rules, two or more the skill rules
    layout = "skill" if len(ids) >= 2 else "command"

real_code = os.path.realpath(code)
real_parent = os.path.realpath(os.path.dirname(dest))
guessed = "plugin" if (real_parent + os.sep).startswith(real_code + os.sep) else "personal"
where = where or guessed
if where not in ("plugin", "personal"):
    refuse(f"--where must be plugin or personal: got {where!r}")

title = title or " ".join(w.capitalize() for w in name.split("-"))
today = datetime.date.today().isoformat()
tver = open(os.path.join(template, "template-version.txt")).read().strip()
yaml_desc = desc.replace("\\", "\\\\").replace('"', '\\"')
subs = {"<<NAME>>": name, "<<TITLE>>": title, "<<SHAPE>>": shape, "<<DESCRIPTION>>": yaml_desc,
        "<<TODAY>>": today, "<<TEMPLATE_VERSION>>": tver}

def fill(text):
    for k, v in subs.items():
        text = text.replace(k, v)
    return text

def keep_blocks(text, keep):
    """Keep `<!-- IF <keep> -->` blocks (markers dropped), remove the other shape's blocks."""
    out, skipping = [], False
    for line in text.splitlines(keepends=True):
        m = re.match(r"\s*<!-- IF (\w+) -->\s*$", line)
        if m:
            skipping = m.group(1) != keep
            continue
        if re.match(r"\s*<!-- END (\w+) -->\s*$", line):
            skipping = False
            continue
        if not skipping:
            out.append(line)
    return "".join(out)

def write(rel, text):
    p = os.path.join(dest, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)

def read(rel):
    with open(os.path.join(template, rel), encoding="utf-8") as f:
        return f.read()

os.makedirs(dest)
try:
    skill_md = keep_blocks(fill(read("SKILL.md")), layout)
    if desk:
        skill_md = skill_md.replace("\ncreated_at:", f"\ndesk: {desk}\ncreated_at:", 1)
    write("SKILL.md", skill_md)
    for rel in ("frame.md", "wiring.md", "CHANGELOG.md"):
        write(rel, fill(read(rel)))
    if where == "personal":
        write("decisions.md", fill(read("decisions.md")))
    for d in ("prompts/subagents", "scripts", "tests", "references"):
        write(d + "/.gitkeep", "")
    if layout == "skill":
        card = json.loads(read("card.template.json"))
        shapes = card["stages"]
        stages, prev_out = [], None
        for n, sid in enumerate(ids):
            st = json.loads(json.dumps(shapes[0 if n == 0 else 1]))
            st.update(id=sid, prompt=f"prompts/{sid}.md", out=f"out/{sid}.md",
                      inputs=[prev_out] if prev_out else [])
            stages.append(st)
            prev_out = st["out"]
        card["skill"] = name
        card["stages"] = stages
        card.pop("_readme", None)
        write("card.json", json.dumps(card, indent=2) + "\n")
        step = read("prompts/step-1.md")
        for sid in ids:
            write(f"prompts/{sid}.md", step)
except Exception as e:
    shutil.rmtree(dest, ignore_errors=True)
    refuse(f"scaffold failed, nothing left behind: {e}")

leftover = []
for dp, _, fns in os.walk(dest):
    for fn in fns:
        t = open(os.path.join(dp, fn), encoding="utf-8").read()
        if "<<" in t and re.search(r"<<[A-Z_]+>>", t):
            leftover.append(os.path.relpath(os.path.join(dp, fn), dest))
if leftover:
    shutil.rmtree(dest, ignore_errors=True)
    refuse("template placeholders left unfilled in: " + ", ".join(leftover))

print(json.dumps({"dest": dest, "shape": shape, "layout": layout, "where": where,
                  "steps": ids, "template_version": tver}))
PY

# ── the review mark: code writes it, status drafted ──────────────────────────────────────────
TVER="$(tr -d '[:space:]' < "$TEMPLATE/template-version.txt")"
# rules_version is owned by conform.py (its rules_version(): sha256 of conform-rules.md). Asked of
# conform itself so the two never disagree; "none" only when conform is not there at all.
if [ -f "$CONFORM" ]; then
  RVER="$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import conform; print(conform.rules_version())' "$CODE/system/tools")" \
    || { echo "ERROR: could not read rules_version from $CONFORM" >&2; exit 1; }
else
  RVER="none"
fi
if ! STAMP_OUT="$(python3 "$REVIEW_MARK" drafted "$DEST" --template-version "$TVER" --builder-version "$BUILDER_VERSION" --rules-version "$RVER")"; then
  echo "ERROR: the folder was made but the review mark could not be written; it is left at $DEST for a look." >&2
  echo "$STAMP_OUT" >&2
  exit 1
fi

# ── conformance at birth: WATCH-ONLY in Round 1 (printed, never a refusal) ────────────────────
CONFORM_NOTE="conform unavailable (system/tools/conform.py has no --json yet)"
if [ -f "$CONFORM" ] && grep -q -- "--json" "$CONFORM"; then
  set +e
  CONFORM_OUT="$(python3 "$CONFORM" --json "$DEST" 2>&1)"
  CONFORM_RC=$?
  set -e
  CONFORM_NOTE="conform exit $CONFORM_RC (watch-only; a fresh folder still has TO FILL slots)"
fi

echo "Born: $DEST"
echo "  status: drafted (review mark written by system/parts/review_mark.py)"
echo "  $CONFORM_NOTE"
echo "  stamp: $(printf '%s' "$STAMP_OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(json.dumps(d["stamp"]))')"
echo "Next:"
echo "  1. Fill every TO FILL in SKILL.md, frame.md, wiring.md and each step file."
echo "  2. Check it: python3 system/tools/conform.py --json $DEST"
echo "  3. Review it (the review lane writes .review.json), then: python3 system/parts/review_mark.py reviewed $DEST"
