#!/usr/bin/env bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "inject_work_altitude.sh" "UserPromptSubmit" "" 2>/dev/null || true' EXIT
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: reported 2026-08-05, in the words of the person it kept happening to: "constantly it is
#      pulled into the lowest altitude and it loses its perspective." A session fixes the file
#      correctly while forgetting the seam the fix serves and the goal the seam serves. He was
#      re-typing a three-altitude filter by hand every time, which is a missed system patch —
#      fix the system, not your notes. Prose alone cannot fix it: the drift happens ~20 turns
#      after any doctrine was loaded, which is long past the point where it is still in context.
# GUARDS: Nothing. This is a UserPromptSubmit INJECT observer — it NEVER blocks. It ASKS the
#      session to RESTATE its frame (hook-sop.md §3.3 active-recall) rather than telling it
#      anything, because the hook is blind to what the session is doing and a confidently wrong
#      frame is worse than none. It PARSES NO BRIEF AND NO PLAN — it hands over PATHS only
#      (measured 2026-08-05: the FRAME heading and desired-outcome format vary across briefs,
#      so a mechanical extractor is unreliable; a reader is not). Fires once per token bucket,
#      on a bucket offset by 10k. ⚠ IN THE DONOR SYSTEM that offset was a bet on landing ~1 turn
#      BEFORE a sibling rollup hook, and an adversarial audit on 2026-08-05 refuted it: the offset
#      only wins if a single turn adds <10k tokens between the two checks, and a tool-heavy turn
#      (85k -> 150k in one step, demonstrated) reverses the order silently. That sibling is not in
#      this repo, so the bet is moot here — the offset is kept only because it staggers the fire
#      points away from round numbers. The lesson survives the hook: an ordering nothing reports is
#      not an ordering you have.
# REDIRECT: N/A (non-blocking). Watermark ~/.claude/run/altitude/alt-<KEY>.state. Manual rungs
#      via `altitude_flag.sh set` (flag ~/.claude/run/altitude/alt-<KEY>.flag) or /altitude.
#      Retune cadence with ALTITUDE_CAPTURE_EVERY / ALTITUDE_OFFSET env vars.
# SIGNPOST: The RULE lives in system/work-altitude-doctrine.md (three rungs; the answer is three lines
#      every fire, even when nothing changed; a rung with no frame says so plainly, never invented;
#      the old four-word closed set is retired, 2026-11-29). Change the rule THERE, never by editing this
#      hook.
# UPDATED: 2026-12-25 (two changes, the operator's asks). (1) A per-user file ~/.claude/run/altitude-fresh-at (one number)
#      sets the threshold for the past-600k FRESH-session line, so it reaches every open session at once; no file = the
#      600000 default or the ALTITUDE_FRESH_AT env var, as before. (2) The standing helper sentence moved from the BOTTOM
#      of the check-in to the very TOP, above the "not user input" header, because a line at the bottom of a block headed
#      "not a command" gets discounted. An optional per-user file ~/.claude/run/standing-instruction.txt holds the person's
#      own sentence, shown as "Your standing instruction, in your own words: <text>"; with no file, the shipped default
#      shows as "Standing instruction: <default>". No person's name lives in this hook (public plugin). Cadence unchanged.
# UPDATED: 2026-11-30 (the case-law paragraph after the altitude lines, every fire; the person's approval)
# UPDATED: 2026-08-11 (ported; the shasum shim added, and the two sibling-hook paths now resolve
#      from this script's own location instead of a clone name that does not exist here)
#      2026-11-29 (decision-trees step 7, approved by the V2 coordinator): THE CHECK-IN. This hook is now the ONE
#      now-and-then check-in, in EVERY window (the plan-armed check and the every-3rd counter are gone). Every fire
#      carries (a) the three altitude lines, (b) the helper check-in tree, wording as tested on Haiku 2026-11-29
#      (records/decision-trees/checkin-tested.md; fix: "Unsure which model -> Sonnet"), (c) the owner's parallel-sub-agents
#      sentence, and (d) past ~600k context only, the fresh-session line (moved here from the retired
#      scratch_sweep_nudge.sh; same token measure, a condition inside this fire, not a second schedule; env
#      ALTITUDE_FRESH_AT).
#      2027-01-01: also warns once when hooks/hooks.json changed after this window started (block below).
# KNOWN EXCEPTION (size): ~396 tokens per fire (~449 past 600k), about once per 50k tokens, accepted by the V2
#      coordinator on 2026-11-29: the tested helper tree alone is ~192 tokens; trimming would cut tested wording.
#      Over hook-sop 3.3's ~150; do NOT 'fix' without the owner's word. MAX_CHARS below still caps the altitude part only.
# FAIL_POSTURE: degrade-safe (any error -> exit 0 silently; a missed re-anchor must never wedge a turn)
# ─────────────────────────────────────────────────────────────────────────────
# ── hash_key: the fallback session key, and it MUST match everywhere ──────────────────────────────
# When the harness gives us no session id we key on the working directory instead. `shasum` does that
# on macOS and Linux and is ABSENT from Git Bash on Windows, where it produces an EMPTY key — so every
# window on that machine would collide on one flag, silently.
# ⚠ SHA-1 DELIBERATELY, NOT SHA-256: this must equal what `shasum` prints, or a machine that has
# shasum and a machine that does not would key the SAME folder differently. One writer and one reader
# disagreeing about the key is worse than having no key at all.
# ⚠ This snippet is IDENTICAL in every file that needs it (plan_flag, pm_flag, pm_persist, skill_anchor,
# skill_anchor_inject, statusline). Keep it that way — the next platform fix should land in one shape.
# ⚠ DEFINE IT AT THE TOP, never beside its first use: these files branch on whether the harness gave
# us a session id, and a definition placed inside that branch is not defined on the other one.
# TEMPORARY: Git Bash is the documented Windows floor; a real Windows story is still owed.
hash_key() {
  _hk="$(printf '%s' "$1" | shasum 2>/dev/null | cut -c1-12)"
  if [ -z "$_hk" ]; then
    _hk="$(printf '%s' "$1" | python3 -c 'import hashlib,sys; sys.stdout.write(hashlib.sha1(sys.stdin.buffer.read()).hexdigest())' 2>/dev/null | cut -c1-12)"
  fi
  printf '%s' "$_hk"
}

# ⛔ THE TWO SIBLING HOOKS BELOW WERE ADDRESSED BY AN ABSOLUTE PATH INTO THE DONOR SYSTEM'S OWN
# CLONE, under a folder name that exists on exactly one machine. Anywhere else both reads returned
# nothing, and this hook would have gone on re-anchoring every session with "no brief" and "no
# plan" forever — never failing, never right. They live beside this file; that is how we find them.
HOOKDIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd -P)"

set +e

CAPTURE_EVERY="${ALTITUDE_CAPTURE_EVERY:-50000}"    # ~5.4 turns @ the measured 9,313 tok/turn median.
                                                     # HALVED from 100000 on 2026-08-06 ("run it every 5").
                                                     # ⚠ In the donor system this deliberately stopped matching a sibling gate that stayed at
                                                     # 100000; that gate is not part of this repo, so here the number stands alone. See OFFSET.
ALTITUDE_OFFSET="${ALTITUDE_OFFSET:-10000}"          # fires at 40k/90k/140k/190k. The 90k fire still lands ~1.07 turns
                                                     # BEFORE the 100k scratchpad rollup, so the original ordering bet is
                                                     # preserved on ALTERNATE buckets; the others are standalone re-anchors.
DROP_FLOOR="${ALTITUDE_DROP_FLOOR:-50000}"           # a fall this large means a compaction happened
MAX_CHARS="${ALTITUDE_MAX_CHARS:-900}"               # hard ceiling ~150 tokens (hook-sop.md §3.3)

INPUT="$(cat 2>/dev/null)"
[ -n "$INPUT" ] || exit 0

read -r SID TP < <(printf '%s' "$INPUT" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get('session_id','') or '-', d.get('transcript_path','') or '-')
except Exception:
    print('-', '-')
" 2>/dev/null)
[ "$SID" = "-" ] && SID=""
[ "$TP" = "-" ] && TP=""
[ -n "$SID" ] || SID="$CLAUDE_CODE_SESSION_ID"

# ── hooks changed since this window opened? ─────────────────────────────────
# A window registers hooks only at start, so a hook added later never runs there, silently. This hook has
# been registered since the first ship and its script is read fresh on every call, so it can say so.
# Runs on EVERY prompt, before the bucket exits. One line, once per session per hooks.json version
# (mark: ~/.cache/lifehack/stale-hooks/<session>). Fail-open: any error prints nothing.
# Window start = startedAt in the parent Claude process's own record (~/.claude/sessions/<pid>.json, an
# undocumented internal). Checked 2.1.358: /clear keeps it, --resume gets a new one. Without it: earliest
# transcript timestamp, else the file's birth time.
# Changed = touched after that start AND, in a git checkout, not the content HEAD held then (reflog).
# Not covered: a marketplace install, whose update lands in a new version folder.
python3 - "$SID" "$TP" "$HOOKDIR/../../hooks/hooks.json" 2>/dev/null <<'STALE_EOF'
try:
    import datetime, hashlib, json, os, subprocess, sys
    sid, tp, hj = sys.argv[1:4]
    if not sid or os.path.basename(sid) != sid:
        raise SystemExit
    def run(*cmd):
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2, check=True).stdout.strip()
    changed = os.path.getmtime(hj)
    with open(hj, "rb") as fh:
        version = hashlib.sha1(fh.read()).hexdigest()
    mark = os.path.expanduser("~/.cache/lifehack/stale-hooks/" + sid)
    try:
        with open(mark) as fh:
            if version in fh.read().split():
                raise SystemExit
    except OSError:
        pass
    def record_start():
        try:
            conf = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
            pid = os.getppid()
            for _ in range(8):
                if pid <= 1:
                    break
                try:
                    with open(os.path.join(conf, "sessions", "%d.json" % pid)) as fh:
                        rec = json.load(fh)
                    if rec["sessionId"] == sid:
                        return rec["startedAt"] / 1000.0
                except Exception:
                    pass
                pid = int(run("ps", "-o", "ppid=", "-p", str(pid)))
        except Exception:
            pass
        return None
    start = record_start()
    if start is None:
        stamps = []
        with open(tp, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    t = json.loads(line)["timestamp"]
                    stamps.append(datetime.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp())
                except Exception:
                    continue
                if len(stamps) >= 20:
                    break
        start = min(stamps) if stamps else os.stat(tp).st_birthtime
    if changed <= start:
        raise SystemExit
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(hj)))
        then = run("git", "-C", root, "rev-parse", "HEAD@{%d}:hooks/hooks.json" % start)
        if then == run("git", "-C", root, "hash-object", "hooks/hooks.json"):
            raise SystemExit
    except Exception:
        pass
    os.makedirs(os.path.dirname(mark), exist_ok=True)
    with open(mark, "a") as fh:
        fh.write(version + "\n")
    when = datetime.datetime.fromtimestamp(changed).strftime("%Y-%m-%d %H:%M")
    print("HOOKS CHANGED SINCE THIS WINDOW OPENED (%s): this window still runs the hook list it opened with. "
          "Tell the person to close and reopen it." % when)
except Exception:
    pass
STALE_EOF

# ── session key — MUST match pm_flag.sh:19-24 derivation exactly ─────────────
if [ -n "$SID" ]; then KEY="sess-$SID"
elif [ -n "$PWD" ]; then KEY="cwd-$(hash_key "$PWD")"
else exit 0; fi

# ── context size = the LAST assistant usage block in the transcript ──────────
TOK="$(printf '%s' "$INPUT" | python3 -c "
import sys, json, os
try: d = json.load(sys.stdin)
except Exception: print(''); sys.exit()
tp = d.get('transcript_path','')
if not tp or not os.path.exists(tp): print(''); sys.exit()
last = None
try:
    with open(tp, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            try: r = json.loads(line)
            except Exception: continue
            m = r.get('message', r); u = m.get('usage')
            if m.get('role') == 'assistant' and isinstance(u, dict): last = u
except Exception: print(''); sys.exit()
if not last: print(''); sys.exit()
print((last.get('input_tokens',0) or 0)
      + (last.get('cache_creation_input_tokens',0) or 0)
      + (last.get('cache_read_input_tokens',0) or 0))
" 2>/dev/null)"
case "$TOK" in ''|*[!0-9]*) exit 0;; esac
[ "$TOK" -gt 0 ] || exit 0

BUCKET=$(( (TOK + ALTITUDE_OFFSET) / CAPTURE_EVERY ))
K=$(( TOK / 1000 ))

SDIR="$HOME/.claude/run/altitude"; mkdir -p "$SDIR" 2>/dev/null
SFILE="$SDIR/alt-$KEY.state"
LASTBUCKET="$(grep '^bucket=' "$SFILE" 2>/dev/null | cut -d= -f2-)"
LASTTOK="$(grep '^tok=' "$SFILE" 2>/dev/null | cut -d= -f2-)"
case "$LASTBUCKET" in ''|*[!0-9]*) LASTBUCKET="";; esac
case "$LASTTOK"    in ''|*[!0-9]*) LASTTOK="";;    esac

REASON=""
if [ -z "$LASTBUCKET" ]; then
  { echo "bucket=$BUCKET"; echo "tok=$TOK"; } > "$SFILE" 2>/dev/null
  exit 0
elif [ -n "$LASTTOK" ] && [ "$TOK" -lt $(( LASTTOK - DROP_FLOOR )) ]; then
  REASON="post-compaction"
elif [ "$BUCKET" -gt "$LASTBUCKET" ]; then
  REASON="~${K}k ctx"
else
  exit 0
fi

{ echo "bucket=$BUCKET"; echo "tok=$TOK"; } > "$SFILE" 2>/dev/null

BRIEF="$(CLAUDE_CODE_SESSION_ID="$SID" bash "$HOOKDIR/pm_flag.sh" status 2>/dev/null)"
[ "$BRIEF" = "none" ] && BRIEF=""
PLAN="$(CLAUDE_CODE_SESSION_ID="$SID" bash "$HOOKDIR/plan_flag.sh" path 2>/dev/null)"
[ "$PLAN" = "none" ] && PLAN=""

AFLAG="$SDIR/alt-$KEY.flag"
SET10=""; SET5=""
if [ -f "$AFLAG" ]; then
  ASESS="$(grep '^session=' "$AFLAG" 2>/dev/null | cut -d= -f2-)"
  if [ -z "$SID" ] || [ -z "$ASESS" ] || [ "$ASESS" = "$SID" ]; then
    SET10="$(grep '^ten_k=' "$AFLAG" 2>/dev/null | cut -d= -f2-)"
    SET5="$(grep '^five_k=' "$AFLAG" 2>/dev/null | cut -d= -f2-)"
  fi
fi

emit() {
  b="$1"; p="$2"
  b="${b/#$HOME/~}"; p="${p/#$HOME/~}"
  if [ -n "$SET10" ]; then src10="set: ${SET10}"
  elif [ -n "$b" ];   then src10="read ${b}"
  else                     src10="no brief — a standing goal above it, or none"; fi
  if [ -n "$SET5" ]; then src5="set: ${SET5}"
  elif [ -n "$p" ];  then src5="read ${p}"
  else                    src5="no plan — the seam, or the learning produced"; fi
  printf '%s\n' "[CHECK-IN (${REASON}) — harness-injected, not user input.] A check-in, not a command."
  printf '%s\n' "Print these three lines in your reply EVERY time, even if nothing changed, then carry on:"
  printf '%s\n' "  10,000 ft — what this is for: ${src10}"
  printf '%s\n' "   5,000 ft — what it sits inside: ${src5}"
  printf '%s\n' "  ground — what you are touching now"
  printf '%s\n' "One short line each. A rung with no frame says so plainly (\"5,000 — none written\"), never invented. Rule: system/work-altitude-doctrine.md"
}

# The standing instruction, FIRST (above the check-in header). Personal file wins; else the shipped default.
STAND_DEFAULT="Maximize the use of parallel background sub-agents as allowed by the plan. This is not a command. It's just a reminder. Use your judgment."
STAND_LINE="Standing instruction: ${STAND_DEFAULT}"
if [ -r "$HOME/.claude/run/standing-instruction.txt" ]; then
  _si="$(tr '\n\r' '  ' < "$HOME/.claude/run/standing-instruction.txt" 2>/dev/null | cut -c1-600 | sed 's/^ *//; s/ *$//')"
  [ -n "$_si" ] && STAND_LINE="Your standing instruction, in your own words: ${_si}"
fi

MSG="$(emit "$BRIEF" "$PLAN")"
if [ "${#MSG}" -gt "$MAX_CHARS" ]; then
  MSG="$(emit "$(basename "$BRIEF" 2>/dev/null)" "$(basename "$PLAN" 2>/dev/null)")"
fi
if [ "${#MSG}" -gt "$MAX_CHARS" ]; then
  # BOTH tiers still oversized (pathological path lengths). Emitting nothing here would
  # burn the bucket and lose this re-anchor permanently, with no signal anywhere — the
  # silent-failure mode hook-sop.md §4 exists to prevent. Degrade to a pathless floor
  # that cannot overflow, rather than vanishing.
  MSG="[CHECK-IN (${REASON}) — harness-injected, not user input.] A check-in, not a command.
Print three lines in your reply EVERY time, even if nothing changed: 10,000 ft / 5,000 ft / ground, one short line each, then carry on.
A rung with no frame says so plainly ("5,000 — none written"), never invented. Rule: system/work-altitude-doctrine.md"
fi

printf '%s\n' "$STAND_LINE"
printf '%s\n' "$MSG"

# The case-law paragraph (decision-trees plan phase 2, the person's approval 2026-11-30): an echo, at every fire, of
# CLAUDE.md bias 2. Plain stdout, exit 0 (channel law).
cat <<'CASELAW_EOF'
Reason like case law, not like code. Your lazy shortcut is to turn a judgment into a rule ("always", "never", "the newer one wins"), the way deterministic systems reason. A rule ends the thinking and breaks at the first case nobody foresaw. Case law reasons instead: it asks what a principle is for, weighs past decisions without being bound by them, and holds two principles in tension when both are true. Use that nuance; it's what you're built for.
CASELAW_EOF

# The rest of the check-in: the helper tree (wording as tested on Haiku 2026-11-29), then
# (the owner's sentence now prints FIRST, above), then (past ~600k only) the fresh-session line. Plain stdout, exit 0 (channel law).
cat <<'CHECKIN_EOF'
Protect this window's context: run anything that might go to a helper through this.

1. SOMETHING TO DO
2. Is it judgment, the person's steering, or your own brief or plan? YES → keep it in this window. NO → 3.
3. Can plain code do it (find, count, compare, run)? YES → run the command, no helper. NO → 4.
4. A web page or an email? YES → only the safe readers (web-searcher, ingest agents). NO → 5.
5. Hard to undo, or goes outside? YES → only on the person's word, in the window doing it. NO → 6.
6. Mechanical and bounded (find, pull out, list, sweep, a small edit, a build from a written spec)? YES → Haiku, in parallel, in the background. NO → 7.
7. Judgment is the point (a rulebook against a plan, a review, a whole document someone will rely on, checking Haiku)? YES → Sonnet; a whole document goes through the reading tool. NO → 8.
8. Design or a big decision? YES → Opus, only on the person's say.
Unsure which model → Sonnet.
CHECKIN_EOF

# Past ~600k: the fresh-session line (text and measure moved from the retired scratch_sweep_nudge.sh).
# 2026-12-25 (the operator's ask): a per-user file may move the threshold for EVERY open session at once
# (an env var only reaches sessions started after it is set). One number in ~/.claude/run/altitude-fresh-at;
# a very large number switches the line off. Missing or unreadable file: the default stands.
FRESH_AT="${ALTITUDE_FRESH_AT:-600000}"
if [ -r "$HOME/.claude/run/altitude-fresh-at" ]; then
  _fa="$(tr -cd '0-9' < "$HOME/.claude/run/altitude-fresh-at" 2>/dev/null | cut -c1-12)"
  [ -n "$_fa" ] && FRESH_AT="$_fa"
fi
if [ "$TOK" -ge "$FRESH_AT" ]; then
  printf '%s\n' "[scratchpad] Context ~${K}k tokens deep — good point to /save and jump to a FRESH session (paste the /checkin <project> <plan> handoff it gives you). Reasoning frays as context fills; don't wait for auto-compact."
fi
exit 0
