#!/bin/bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "observe_ups.sh" "UserPromptSubmit" "" 2>/dev/null || true' EXIT
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: OBSERVE MODE (round 2, brief 2.1; round 2d: no live reviewer): a person uses a skill and notes what annoys them. This is the
#      person-facing half, run by code on the person's raw prompt (never by the model): (1) /skill-builder observe <skill> remembers
#      which skill and notes folder and starts the skill, /skill-builder observe off clears it; (2) /skill-builder note <text> files the
#      words BYTE FOR BYTE in the notes folder (a hook reads the raw JSON, so nothing is re-interpreted by a shell); (3) /skill-builder
#      wrap tells the model the paths (the skill's file, the notes, the findings file, this session's transcript) so ONE reviewer helper
#      can read the session once. It is its OWN register row: its stdout is one JSON object.
# GUARDS: UserPromptSubmit, every prompt. Never blocks. Quiet path: no python, no model, no process beyond this shell unless the
#      prompt names /skill-builder. The command counts only at the START of the prompt.
# REDIRECT: arm/clear = system/tools/observe_flag.sh; notes + findings = <notes folder>/observe-notes.md, findings.md (the folder is
#      stored in the switch). The wrap reviewer's brief = .claude/skills/skill-builder/prompts/subagents/reviewer-wrap.md.
# SIGNPOST: design = brief 2.1 (build-skill-v2) and the plan's round 2d; a change to this rule goes to the person.
# FAIL_POSTURE: degrade-safe — any error exits 0 with no output (a prompt hook's failure must never stop a prompt).
# UPDATED: 2026-11-27 (round 2d: the live reviewer's inbox lines and the spec line removed; wrap hands over the transcript path; item 5: the command arms only from the START of the prompt)
# ─────────────────────────────────────────────────────────────────────────────
IFS= read -r -d '' P || true
re_sid='"session_id"[[:space:]]*:[[:space:]]*"([A-Za-z0-9_-]+)"'
[[ $P =~ $re_sid ]] || exit 0; SID="${BASH_REMATCH[1]}"
OD="$HOME/.claude/run/observe"
CMD=""; case "$P" in *skill-builder*) CMD=1;; esac
[ -n "$CMD" ] || exit 0   # the quiet path: no skill-builder command typed (2d: no live reviewer inbox, no spec line)
TOOLS="$(cd "${_lhb_dir}/../tools" 2>/dev/null && pwd -P)"
[ -n "$TOOLS" ] || exit 0
HOOKS="$(cd "${_lhb_dir}" 2>/dev/null && pwd -P)"
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 CLAUDE_CODE_SESSION_ID="$SID" OD="$OD" TOOLS="$TOOLS" HOOKS="$HOOKS" python3 - "$P" 2>/dev/null <<'PY'
import json, os, re, subprocess, sys, time
TAG = "[harness-injected, not user input]"
try:
    j = json.loads(sys.argv[1])
except Exception:
    sys.exit(0)
sid = os.environ["CLAUDE_CODE_SESSION_ID"]; od = os.environ["OD"]; tools = os.environ["TOOLS"]
flagtool = os.path.join(tools, "observe_flag.sh")
prompt = j.get("prompt") if isinstance(j.get("prompt"), str) else ""
ctx = []; show = []

def flag(*args):
    r = subprocess.run(["bash", flagtool] + list(args), capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout.strip()

# ITEM 5 (2026-11-27): a mode command counts ONLY when the person's own prompt STARTS with it (leading whitespace trimmed;
# the plugin form /lifehack-brain:skill-builder too). Pasted or quoted text that mentions the command mid-message never arms
# anything. One mode per message. A plain /skill-builder [skill] has no mode word: untouched.
before = ""
m = re.match(r"\s*/(?:[A-Za-z0-9_-]+:)?skill-builder[ \t]+(observe|note|wrap)(?:[ \t]*[:\-\u2014][ \t\r\n]*|[ \t\r\n]+|$)", prompt)
if m:
    verb = m.group(1); rest = prompt[m.end():]
    if verb == "observe":
        arg = (rest.split() or [""])[0]
        if arg in ("off", "clear", "stop"):
            rc, out = flag("clear")
            ctx.append("OBSERVE OFF: no skill is being watched in this window now.")
        else:
            rc, out = flag("arm", arg)
            if out.startswith("OBSERVE ARMED: "):
                skill, nd = out[len("OBSERVE ARMED: "):].split("|", 1)
                ctx.append("OBSERVE ARMED: Observing %s; notes go to %s; /skill-builder note to jot, /skill-builder wrap at the end" % (skill, nd))
                ctx.append("SKILL TO START: %s" % skill)
            else:
                ctx.append(out or "OBSERVE NOT ARMED: the arming tool printed nothing")
    elif verb == "note":
        rc, nd = flag("get", "notes_dir")
        if not nd:
            ctx.append("OBSERVE NOTE NOT FILED: no skill is being observed in this window, so nothing was written")
        elif not rest.strip():
            ctx.append("OBSERVE NOTE NOT FILED: the note was empty, so nothing was written")
        else:
            try:
                os.makedirs(nd, exist_ok=True)
                with open(os.path.join(nd, "observe-notes.md"), "a", encoding="utf-8", newline="", errors="surrogatepass") as f:
                    f.write("\n### %s\n%s%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), ("(before the command) %s\n" % before) if before.strip() else "", rest))
                ctx.append("OBSERVE NOTE FILED: the person's words went into %s word for word." % os.path.join(nd, "observe-notes.md"))
            except OSError as e:
                ctx.append("OBSERVE NOTE NOT FILED: could not write the notes file (%s)" % str(e)[:150])
    else:
        rc, nd = flag("get", "notes_dir")
        rc2, sk = flag("get", "skill")
        rc3, sf = flag("get", "skill_file")
        tpath = j.get("transcript_path") if isinstance(j.get("transcript_path"), str) else ""
        if nd:
            ctx.append("OBSERVE WRAP: skill %s; its file %s; notes file %s (may not exist); findings file %s (the wrap reviewer writes it); this session's transcript %s" % (sk, sf, os.path.join(nd, "observe-notes.md"), os.path.join(nd, "findings.md"), tpath or "(not given)"))
        else:
            ctx.append("OBSERVE WRAP: no skill is being observed in this window (the watch was never armed here, was turned off, or timed out); ask the person which skill and notes folder to wrap")

if not ctx:
    sys.exit(0)
parts = ["%s %s" % (TAG, c) for c in ctx]
out = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "\n".join(parts)}}
print(json.dumps(out, ensure_ascii=False))
PY
exit 0
