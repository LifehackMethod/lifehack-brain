#!/bin/bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "guard_canon_write.sh" "PreToolUse" "Bash|Write|Edit|Read" 2>/dev/null || true' EXIT
. "$_lhb_dir/lib/watch_gate.sh" 2>/dev/null && watch_gate guard_canon_write.sh  # Round D B.5: watch-only mode (no-op unless mode=watch / LIFEHACK_WATCH=1)
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: canon is the one thing that is loaded into every conversation before anything else. That is
#      its whole value and its whole danger. A line that lands there is carried forward forever
#      without ever being re-examined, and every session pays for it in context whether or not that
#      conversation had anything to do with the subject. So canon has two properties, and both need
#      defending mechanically rather than by good intentions: it stays TRUE over time, and it stays
#      SMALL.
# GUARDS: a Write or Edit to a canon file — anything under a `canon/` directory, plus the top-level
#      `canon.md` — that is either
#        (a) FAST-STALE: it carries a shelf-life, an expiry, or a snapshot marker. Something with an
#            expiry date in the always-loaded layer is a fact that will quietly go wrong and keep
#            being believed. Those belong in records/, dated, retrieved on demand.
#        (b) OVERSIZED: over 3,200 characters. Derived, not picked — see the rail below.
# REPO CANON (2026-11-14, canon-folder move, Enver-approved, plans/canon-folder.plan.md D1): a `canon/` folder at the TOP
#      of a git work tree (V2's canon/, the private repo's canon/) holds the approved rulebooks. Nothing loads it at session
#      start, and its documents run to 265k characters, so the two rails above (size, expiry) are NOTES rails and do
#      not apply there. The approval rails do: the whole-file replace ask, archive-before-cut, and the closed Bash door.
#      Repo canon = a flat file directly in <git-root>/canon/, never under the notes root. Anything not provably repo
#      canon (notes root unresolved, relative path, nested folder, no .git) keeps the notes rules, the stricter side.
# REDIRECT: both denials say the same thing in different words — this belongs in records/, where
#      `/read` pulls it when it is relevant instead of every session paying for it forever.
# SIGNPOST: what canon is for lives in `canon/knowledge-altitude.md` and `canon/data-layout.md`.
#      Change the rule there first; do not weaken this guard to get one write through.
# FAIL_POSTURE: closed — unparseable input denies.
# REPLACE-WHOLE (Round C, switch fc_canon_replace in system/hooks/roundB.conf, OFF = unchanged; Enver's ruling
#      2026-10-30: "Canon files are among the most important to protect in our system. They will absolutely need
#      to stop and get approval before replacing them whole cloth."): when ON, a Write (or NotebookEdit) whose
#      target is an EXISTING, non-empty canon file -- or an existing SOP (a .md under system/sops/) -- ASKS the
#      person first, through the harness's own permission prompt (permissionDecision "ask"), which only the person
#      can answer. An Edit (targeted change), an append, and a NEW file stay free (the content rails above still
#      apply to canon). SOPs ride this same rule: guard_harness_write only walls the harness tree off from
#      students; the maintainer's V2 sandbox is allowed through it, so a whole-file Write over an SOP had no ask.
# WHO-COULD-THIS-BREAK: a session or generator that rewrites a whole canon/SOP file from scratch (a /save that
#      regenerates canon, a build that re-emits an SOP). WAY-THROUGH: make the change with the Edit tool (targeted)
#      or append; for a true rewrite, show the person what changes and press yes on the prompt.
# UPDATED: 2026-11-30 (case-law line: the READ door, first canon read per session, and the same line on both allowed-edit notices; one wording file, lib/case_law_line.txt)
# UPDATED: 2026-11-14 (repo-canon branch for the canon-folder move: notes rails skipped for <git-root>/canon/, approval rails kept)
# UPDATED: 2026-08-15 (T9.5d — added the ALLOW-path speed bump: an allowed canon write now emits
#      hookSpecificOutput.additionalContext, a loud non-blocking notice at the moment of write. See
#      the block comment at the ALLOW_CANON case below for why that field and not plain stdout.)
# UPDATED: 2026-08-11 (ported; the authority rail dropped, the size rail re-derived, the top-level
#      canon file brought into scope)
#
# ── (a) THE SIZE RAIL: 3,200 characters, and where that number comes from ────────────────────────
# NOT copied from the donor system, where it was measured against a different shape entirely — one
# insight per file, a whole directory of them. Here a canon file is an ACCUMULATING list of lines
# about one subject, so the donor's number would have had a completely different meaning.
# Re-derived against this repository's own already-shipped constant:
#   `system/hooks/session_context_loader.sh:28` loads every subject's canon at session start and
#   stops at 20,000 characters TOTAL, announcing what it had to leave out.
#   20,000 / 3,200 = 6.25 — so six subject folders can each sit at this rail and still all load.
#   A seventh starts pushing folders out of the session floor entirely.
# At roughly 200 characters a line that is about sixteen standing lines per subject, which is a
# generous ceiling for "the things that stay true" about one area of a life.
# ⛔ This is a deny WITH a redirect, not a ban: long material is welcome in records/, where it is
# pulled on demand. ⚠ Do NOT raise it to make one write fit. Raising it re-opens the drift it closes,
# and it does so silently — the cost lands on every future session, not on the one that raised it.
#
# ── (b) WHAT WAS DELIBERATELY LEFT OUT: the `authority: user` rail ───────────────────────────────
# The donor also refused any new canon file whose frontmatter did not carry `authority: user`, on
# the reasoning that only a human may promote something to canon. It is not ported, for two reasons,
# and the second is the one that decided it:
#
#   1. IT DOES NOT DO WHAT IT LOOKS LIKE IT DOES. `authority: user` is SELF-ATTESTATION — a machine
#      can type that line exactly as easily as a person can. It never protected against the hijacked
#      write it was written for; it only protected against a careless one that forgot the field.
#   2. IT BREAKS THIS PRODUCT ON DAY ONE. Measured 2026-08-11 against the canon this repository's own
#      `/save` writes after a person has approved it: exit 2, BLOCKED, "missing authority: user".
#      `/save` appends an approved line to `state/projects/<slug>/canon/current.md`, which carries no
#      frontmatter at all. So the first canon a person ever writes would be refused by a guard
#      shipped alongside the skill that wrote it. A guard that fires on correct work is one people
#      learn to route around, and then it is protecting nothing.
#
# What replaced it is stronger because it is interactive rather than textual: `/save` stops and shows
# the candidate line to the person before anything is written (`.claude/skills/save/phases/
# standard-steps.md`, the canon-gated pause). A pause a human answers cannot be typed past.
# ⚖ PENDING: this is a security-surface change and the owner's confirmation is outstanding. To
# restore the rail, re-add a check for `^authority:\s*user` on a Write and deny without it — one
# block in the python below. Do not restore it without also fixing what /save writes, or the
# product breaks again in exactly the way measured above.
# ─────────────────────────────────────────────────────────────────────────────
# guard_canon_write.sh — PreToolUse hook (matcher: Bash|Write|Edit|Read; Read = the case-law read door only)

INPUT=$(cat)

# CASE-LAW READ DOOR (2026-11-30, decision-trees plan phase 2, the person's approval): a Read of a canon file shows the
# one shared line in lib/case_law_line.txt, the FIRST time in a session only (lib/case_law_read.py; silent otherwise,
# never blocks, fail-open). Fast path: a Read whose payload never mentions canon exits before any python runs.
case "$INPUT" in
  *'"tool_name":"Read"'*|*'"tool_name": "Read"'*)
    case "$INPUT" in
      */canon/*|*canon.md*) printf '%s' "$INPUT" | python3 "$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/case_law_read.py" 2>/dev/null ;;
    esac
    exit 0 ;;
esac

# fc_archive_before_cut (Round C 4, switch in system/hooks/roundB.conf, OFF = unchanged): an Edit/Write that REMOVES 40+ characters from an
# SOP or canon file is refused unless the removed text is already in <name>.history.md beside it (dated, with a reason). The deny names
# the exact pad_archive.py cutlog command to log it first. Logic and threshold: lib/cut_receipt.py.
# WHO-COULD-THIS-BREAK: a session or the maintainer condensing, deduplicating or rewording an SOP/canon file without logging what left.
# WAY-THROUGH: run the cutlog command the deny prints (a local append, no GitHub needed), then retry the same edit.
_CUT_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
# The street sign comes BEFORE archive-before-cut (lib/fc_sign.py): a session told to log a cut logs it, even when the replace it was about to make never happens.
case "$INPUT" in
  *'"tool_name":"Write"'*|*'"tool_name": "Write"'*)
    printf '%s' "$INPUT" | python3 "$_CUT_DIR/lib/fc_sign.py" --canon-write
    [ $? -eq 2 ] && exit 2 ;;
esac
if { . "$_CUT_DIR/lib/roundb.sh" && roundb_on fc_archive_before_cut; } 2>/dev/null && [ -f "$_CUT_DIR/lib/cut_receipt.py" ]; then
  printf '%s' "$INPUT" | python3 "$_CUT_DIR/lib/cut_receipt.py"
  [ $? -eq 2 ] && exit 2
fi

# ── THE THIRD DOOR, and this one is handled DIFFERENTLY from the other two guards — read why.
# The rails below are about CONTENT: how big the write is, and whether it carries an expiry marker.
# Through Write/Edit the content arrives as a field and can be measured. Through a shell command it
# is embedded in a heredoc, an echo, a pipe or a generator, and any attempt to measure it there is a
# guess. ⛔ A guess is exactly what must not happen in a size rail — a wrong measurement either blocks
# correct work or waves through the thing the rail exists to stop.
# ⇒ SO THIS DOOR IS CLOSED RATHER THAN INSPECTED: a Bash write aimed at canon is denied, and the deny
# names the door that works. The cost is real and small — writing canon through the shell stops being
# possible. The gain is that the content rails become unbypassable instead of decorative, which was
# the entire argument for having them.
_CANON_TOOL=$(printf '%s' "$INPUT" | python3 -c "
import sys, json
try: d = json.load(sys.stdin)
except Exception: print('__PARSE_ERROR__'); raise SystemExit
print((d.get('tool_name') or '').strip())
print(((d.get('tool_input') or {}).get('command') or '').replace('\n',';'))
")
if [ "$(printf '%s' "$_CANON_TOOL" | sed -n '1p')" = "Bash" ]; then
  _CANON_CMD=$(printf '%s' "$_CANON_TOOL" | sed -n '2p')
  if [ -n "$_CANON_CMD" ]; then
    _CW_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
    # shellcheck source=lib/bash_write_door.sh
    if . "$_CW_DIR/lib/bash_write_door.sh" 2>/dev/null; then
      # WINDOWS FOLD: _cc is whatever bwd_write_targets resolved, which on Windows can be
      # backslash-native (D:\Notes\Brain\canon.md) -- the glob below is forward-slash only, so
      # it would silently never match there without this. Fold a COMPARISON copy only; ${_cc} in
      # the deny message stays the original spelling so the path shown to the person is not
      # lowercased. Fail closed (not silently unguarded) if the helper cannot be loaded.
      . "$_CW_DIR/lib/winpath_fold.sh" 2>/dev/null || {
        printf '%s\n' '{"decision":"block","reason":"BLOCKED: guard_canon_write could not load lib/winpath_fold.sh, the path-form normaliser this Bash-side canon check depends on -- failing closed rather than guessing whether this command targets canon. REDIRECT: confirm system/hooks/lib/winpath_fold.sh exists and is readable, then retry."}' >&2
        exit 2
      }
      . "$_CW_DIR/lib/bwd_sentinel_scope.sh" 2>/dev/null || {
        printf '%s\n' '{"decision":"block","reason":"BLOCKED: guard_canon_write could not load lib/bwd_sentinel_scope.sh, so an unresolved-variable write target cannot be safely narrowed against this guard'"'"'s scope. REDIRECT: confirm system/hooks/lib/bwd_sentinel_scope.sh exists and is readable, then retry."}' >&2
        exit 2
      }
      while IFS= read -r _cc; do
        [ -n "$_cc" ] || continue
        if [ "$_cc" = "__BWD_PARSE_ERROR__" ]; then
          printf '%s\n' '{"decision":"block","reason":"BLOCKED: guard_canon_write could not analyse this Bash command, so it is failing closed. An unreadable command and a harmless one must never look the same. REDIRECT: use the Write or Edit tool for canon — the content rails only work there."}' >&2; exit 2
        fi
        case "$_cc" in
          __BWD_UNRESOLVED_VAR__*)
            # SCOPE-NARROWED (2026-09-17, lead review). An unresolved variable alone is not
            # evidence this write lands in canon -- `echo x > "$TMPDIR/foo"` produces the same
            # sentinel and is not this guard's business.
            _ccvar="$(printf '%s' "$_cc" | cut -f2)"
            _ccraw="$(printf '%s' "$_cc" | cut -f3)"
            _ccrem="$(bwd_sentinel_remainder "$_ccraw" "${_ccvar#\$}")"
            if [ -z "$_ccrem" ]; then
              printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: guard_canon_write cannot verify this Bash command's write target -- it is JUST an unresolved shell variable (${_ccvar:-a shell variable}) with no surrounding path text this guard can rule out. REDIRECT: use the Write or Edit tool for canon, or expand ${_ccvar:-the variable} by hand before running this command.\"}" >&2; exit 2
            fi
            _ccrem_cmp="$(_winfold "$_ccrem")"
            case "$_ccrem_cmp" in
              */canon/*|*/canon.md|canon.md)
                printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: guard_canon_write cannot verify this Bash command's write target -- it builds a path from ${_ccvar:-a shell variable}, which this guard could not resolve from earlier in the same command, and what is known of the rest of the path looks like canon. REDIRECT: use the Write or Edit tool for canon, or expand ${_ccvar:-the variable} by hand before running this command -- the content rails only work through Write/Edit anyway.\"}" >&2; exit 2 ;;
            esac
            continue
            ;;
        esac
        _cc_cmp="$(_winfold "$_cc")"
        # The canon sign's own route, in Bash too: a sign must not name a path this door then refuses (plan fix 23(d), fc_sign_canon).
        case "$_cc_cmp" in
          *.proposed.md|*.PROPOSED.MD) { . "$_CW_DIR/lib/roundb.sh" && roundb_on fc_sign_canon; } 2>/dev/null && continue ;;
        esac
        # The door reads a cp's source as a write target too. Copying canon onto its own draft is the same route: the source is not written.
        case "$_CANON_CMD" in
          *cp*"$_cc"*.proposed.md*) { . "$_CW_DIR/lib/roundb.sh" && roundb_on fc_sign_canon; } 2>/dev/null && continue ;;
        esac
        # The plugin brief (the plugin root CLAUDE.md) is canon in all but location: its shell door is closed too (2026-11-30).
        _pb_root="$(cd "$_CW_DIR/../.." 2>/dev/null && pwd -P)"
        _pb_t="$(cd "$(dirname "$_cc")" 2>/dev/null && pwd -P)/$(basename "$_cc")"
        if [ "$(basename "$_cc")" = CLAUDE.md ] && { [ "$_pb_t" = "$_pb_root/CLAUDE.md" ] || [ "$(readlink -f "$_cc" 2>/dev/null)" = "$_pb_root/CLAUDE.md" ]; }; then
          printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: this Bash command writes to the plugin brief (${_cc}), which is canon in all but location. WHY: a shell write skips the approval rails: the ask before a whole-file replace and the cut-log of text that leaves. REDIRECT: make the change with the Edit tool (targeted) so those rails run. RULE: canon/README.md, and this hook's header.\"}" >&2
          exit 2
        fi
        _ccd="${_cc%/*}"
        if [ "${_ccd##*/}" = canon ] && [ -e "${_ccd%/*}/.git" ]; then
          printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: this Bash command writes to a repo canon file (${_cc}). WHY: canon/ holds the approved rulebooks, and a shell write skips the approval rails: the ask before a whole-file replace and the cut-log of text that leaves. REDIRECT: make the change with the Edit tool (targeted) so those rails run. To move a file in, use git mv on Enver's approval. RULE: canon/README.md, and this hook's header.\"}" >&2
          exit 2
        fi
        case "$_cc_cmp" in
          */canon/*|*/canon.md|canon.md)
            printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: this Bash command writes to a canon file (${_cc}). WHY: canon carries two content rails — a size limit and an expiry-marker check — and both need to READ the content being written. Through the Write tool the content is a field this guard can measure; inside a shell command it is a heredoc or a pipe, and measuring it there would be a guess. A size rail that guesses is worse than none: it either blocks correct work or waves through the thing it exists to stop. So this door is closed rather than guessed at. REDIRECT: make this edit with the Write or Edit tool and the rails will run properly. If the content is generated, write it to a scratch file first, read it, then Write it. RULE: canon/knowledge-altitude.md, and this hook's header.\"}" >&2
            exit 2 ;;
        esac
      done <<EOF
$(bwd_write_targets "$_CANON_CMD")
EOF
    fi
  fi
  exit 0
fi

PYCHECK=$(cat <<'PY'
import sys, json, os
try:
    d = json.load(sys.stdin)
except Exception:
    print("PARSE_ERROR"); sys.exit()
ti = d.get("tool_input", {}) or {}
path = ti.get("file_path") or ti.get("path") or ""
content = ti.get("content", ti.get("new_string", "")) or ""

# WINDOWS FOLD: path arrives backslash-native on Windows, so a bare "/canon/" (or a basename split
# on "/") never matches it there and this guard would silently enforce nothing. Load the shared
# fold helper (GUARD_LIB, set by the bash below) and fold a COMPARISON copy only -- `path` itself
# stays the original spelling because it is echoed back verbatim in the ALLOW_CANON message below.
# Fail closed if the helper cannot be loaded: canon classification must not silently degrade to
# "not canon" just because a library file went missing.
_lib = os.environ.get("GUARD_LIB", "")
if not _lib or not os.path.isfile(_lib):
    print("BLOCK_NOLIB|" + _lib); sys.exit()
import importlib.util
_spec = importlib.util.spec_from_file_location("winpath_fold", _lib)
_wf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_wf)
path_cmp = _wf.winfold(path)

# The canon sign's own route (plan fix 23(d), fc_sign_canon): <stem>.proposed.md beside canon. The session loader never reads it, so it is not canon,
# and a route the sign names must not be refused.
if os.environ.get("CANON_PROPOSED") == "1" and path_cmp.lower().endswith(".proposed.md"):
    print("ALLOW_NONE"); sys.exit()

# IN SCOPE: anything inside a canon/ directory, and the top-level canon.md.
# THE SECOND HALF IS NOT IN THE DONOR. It was added here because this repository has a canon file
# that the donor's path test could not see: `<notes>/canon.md`, the root canon — the one file whose
# own text says it is carried into every conversation forever, and the canon of every project that
# has no folder of its own (shared/registry.py, Project.canon). Leaving the single most
# always-loaded file out of a guard whose entire argument is "always-loaded costs are paid forever"
# would have shipped the guard with its main target missing.
in_canon_dir = "/canon/" in path_cmp
# The plugin brief (its root CLAUDE.md) is canon in all but location (the person's ruling, 2026-11-30): repo-canon rails.
def _is_plugin_brief(pp):
    try:
        _root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(_lib)))))
        return os.path.basename(pp) == "CLAUDE.md" and os.path.realpath(pp) == os.path.realpath(os.path.join(_root, "CLAUDE.md"))
    except Exception:
        return False
is_plugin_brief = _is_plugin_brief(path)
# fc_canon_replace: a whole-file Write over something that already exists (canon, or an SOP .md) asks the person.
_tool = (d.get("tool_name") or "")
_whole = _tool in ("Write", "NotebookEdit") and os.environ.get("CANON_REPLACE") == "1"
_is_sop = "/system/sops/" in path_cmp and path_cmp.endswith(".md")
def _exists_nonempty(pp):
    try:
        return os.path.isfile(pp) and os.path.getsize(pp) > 0
    except OSError:
        return False
# basename via the folded copy, not os.path.basename(path): on Windows this python3 may be the
# MSYS build, whose posixpath.basename does not recognise "\\" at all and would return the whole
# path unchanged, so is_root_canon would never fire on a backslash-native path either.
is_root_canon = path_cmp.rsplit("/", 1)[-1] == "canon.md"
if is_plugin_brief:
    if _whole and _exists_nonempty(path):
        print("ASK_REPLACE|canon|" + path); sys.exit()
    print("ALLOW_REPO_CANON|" + path + "|" + str(len(content))); sys.exit()
if not (in_canon_dir or is_root_canon):
    if _whole and _is_sop and _exists_nonempty(path):
        print("ASK_REPLACE|SOP|" + path)
    else:
        print("ALLOW_NONE")
    sys.exit()

# REPO CANON branch (see header). Approval rails stay; the notes-only size and expiry rails are skipped.
def _is_repo_canon(pp):
    pn = pp.replace("\\", "/")
    if not pn.startswith("/") and not (len(pn) > 2 and pn[1] == ":"):
        return False                                  # relative path: cannot prove where it lands
    ci = pn.rfind("/canon/")
    root, rest = (pn[:ci], pn[ci + 7:]) if ci > 0 else ("", "")
    # Flat file in canon/, OR exactly components/<name>.md (one folder, one level, .md only; no deeper, no other folder).
    _comp = rest.startswith("components/") and rest.count("/") == 1 and rest.endswith(".md") and len(rest) > len("components/.md")
    if not root or not rest or ("/" in rest and not _comp) or not os.path.exists(os.path.join(root, ".git")):
        return False
    try:                                              # never the notes: a notes folder kept in git stays notes canon
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(_lib))))), "shared"))
        import brain_root
        src, nr = brain_root.resolve_brain_root()
    except Exception:
        return False
    if not nr:
        return False
    nr = os.path.realpath(nr).replace("\\", "/").rstrip("/")
    rr = os.path.realpath(root).replace("\\", "/").rstrip("/")
    return not (rr == nr or rr.startswith(nr + "/") or nr.startswith(rr + "/"))
if in_canon_dir and not is_root_canon and _is_repo_canon(path):
    if _whole and _exists_nonempty(path):
        print("ASK_REPLACE|canon|" + path); sys.exit()
    print("ALLOW_REPO_CANON|" + path + "|" + str(len(content))); sys.exit()

MAX_CHARS = 3200
if len(content) > MAX_CHARS:
    print(f"BLOCK_SIZE|{len(content)}|{MAX_CHARS}"); sys.exit()

low = content.lower()
stale = ["shelf-life:", "shelf_life:", "expires:", "tier: snapshot",
         "record_type: snapshot", "type: snapshot"]
hit = next((s for s in stale if s in low), None)
if hit:
    print("BLOCK_STALE|" + hit); sys.exit()
if _whole and _exists_nonempty(path):
    print("ASK_REPLACE|canon|" + path); sys.exit()
print("ALLOW_CANON|" + path + "|" + str(len(content)))
PY
)

# GUARD_LIB: same convention as guard_gmail_send.sh's use of lib/gws_guard.py -- resolved once
# here, by $0's own directory, and handed into the python block above via the environment.
_CANON_LIB="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/winpath_fold.py"
_CANON_REPLACE=0
{ . "$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/roundb.sh" && roundb_on fc_canon_replace && _CANON_REPLACE=1; } 2>/dev/null
_CANON_PROPOSED=0
{ roundb_on fc_sign_canon && _CANON_PROPOSED=1; } 2>/dev/null
RESULT=$(printf '%s' "$INPUT" | GUARD_LIB="$_CANON_LIB" CANON_REPLACE="$_CANON_REPLACE" CANON_PROPOSED="$_CANON_PROPOSED" python3 -c "$PYCHECK")

R="WHAT CANON IS: the few things that stay true, small enough that every session can afford to carry them. Two tests, and a line has to pass both. (1) Will this still be true in six months, with no expiry date attached? If it has a date on it, it is a record, not canon. (2) Can a completely fresh session read this line ALONE, with no other context, and act on it correctly? If it needs the conversation around it, it is not finished. Everything else goes in records/, dated — nothing is lost, it is just pulled when it is relevant instead of carried always. SOURCE: canon/knowledge-altitude.md + canon/data-layout.md."

case "$RESULT" in
  ALLOW_NONE) exit 0 ;;
  ASK_REPLACE*)
    # The harness's own permission prompt: only the person can answer it (a model cannot type past it, unlike
    # a retry token). The Write proceeds only on their yes; there is no override flag to add.
    _T="${RESULT#ASK_REPLACE|}"; _KIND="${_T%%|*}"; _APATH="${_T#*|}"
    # plan fix 23(d): the first attempt is refused with the sign's route (lib/fc_sign.py); later attempts reach the ask below
    if [ "$_KIND" = canon ]; then _G=canon; _S=@canon_replace; else _G=sops; _S=@sop; fi
    printf '%s' "$INPUT" | python3 "$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/fc_sign.py" "$_G" "$_APATH" "$_S"
    [ $? -eq 2 ] && exit 2
    _KIND="$_KIND" _APATH="$_APATH" python3 -c "
import json, os
k, p = os.environ['_KIND'], os.environ['_APATH']
r = (f'ASK FIRST (canon guard): this Write would REPLACE THE WHOLE {k} file {p}, which already exists. '
     f'WHY: canon and SOPs are the most protected files in the system; replacing one whole-cloth throws away every line in it without anyone looking at what goes. '
     f'WAY THROUGH: answer yes here only if the person wants the entire file rewritten; otherwise use the Edit tool for a targeted change, or append. '
     f'RULE: system/hooks/guard_canon_write.sh (switch fc_canon_replace in system/hooks/roundB.conf; Enver ruling 2026-10-30).')
s = json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'ask', 'permissionDecisionReason': r}})
print(s)
try:  # fire journal records the ask (lib/journal.sh); after the print, never changes it
    open(os.environ['LHB_JOURNAL_NOTE'], 'w').write(s)
except Exception:
    pass
"
    exit 0 ;;
  BLOCK_NOLIB*)
    _LIBPATH="${RESULT#BLOCK_NOLIB|}"
    printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: guard_canon_write could not load lib/winpath_fold.py (looked for it at '${_LIBPATH}'), the path-form normaliser this guard's canon classification depends on -- failing closed rather than guessing whether this write targets canon. REDIRECT: confirm system/hooks/lib/winpath_fold.py exists and is readable, then retry.\"}" >&2
    exit 2 ;;
  ALLOW_CANON*)
    # ── T9.5d — THE ALLOW-PATH SPEED BUMP (2026-08-15). ────────────────────────────────────
    # A write that PASSED both content rails still deserves a loud, non-blocking notice, at
    # the moment it happens — canon is the layer nothing re-checks later, so the write itself
    # is the only moment anyone is looking. Plain stdout/stderr on exit 0 is a DEAD channel for
    # PreToolUse (confirmed against the current Claude Code hooks reference, 2026-08-15: it
    # reaches the debug log only, never the model) — the exact failure this repo's own
    # hook-sop.md already has on record for `guard_web_search.sh` ("a WARNING-ONLY PreToolUse
    # hook that printed a caution then exit 0'd... the warning was security theater the model
    # never saw"). The ONE channel confirmed to reach the model on an ALLOW decision is
    # `hookSpecificOutput.permissionDecision:"allow"` + `additionalContext`. This is a narrower
    # claim than the house style's blanket "do NOT use hookSpecificOutput" (hook-contract.md,
    # written for the competing BLOCK formats) — that line never covered ALLOW+additionalContext,
    # which did not exist when it was written. Verified live this port: fired through the real
    # harness, not a bash pipe (hook-sop.md §4 — "a hook you haven't watched fire in a live
    # attempt is not a control").
    _T="${RESULT#ALLOW_CANON|}"; CPATH="${_T%%|*}"; CLEN="${_T##*|}"
    CASE_LAW_LINE="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/case_law_line.txt" CANON_PATH="$CPATH" CANON_LEN="$CLEN" python3 -c "
import json, os
path = os.environ.get('CANON_PATH', '')
try: _cl = ' ' + open(os.environ.get('CASE_LAW_LINE', ''), encoding='utf-8').read().strip()
except Exception: _cl = ''
clen = os.environ.get('CANON_LEN', '')
msg = (f'CANON WRITE ALLOWED -- {path} ({clen} chars) is about to be loaded into EVERY future '
       f'session start, forever, whether or not that session has anything to do with this '
       f'subject. This is a speed bump, not a block (T9.5d, 2026-08-15) -- the authority:user '
       f'rail was dropped 2026-08-11 because it was self-attestation a machine types as easily '
       f'as a person, and it blocked /save writing its own approved canon. Before this settles '
       f'in: (1) will this still be true in six months with no expiry attached? (2) can a fresh '
       f'session with zero other context read this line ALONE and act on it correctly? If '
       f'either answer is no, this belongs in records/, dated, not here. '
       f'RULE: canon/knowledge-altitude.md.' + _cl)
print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                          'permissionDecision': 'allow',
                                          'additionalContext': msg}}))
"
    exit 0 ;;
  ALLOW_REPO_CANON*)
    # Repo canon: an approved rulebook. Same speed-bump channel as ALLOW_CANON (allow + additionalContext), true words.
    _T="${RESULT#ALLOW_REPO_CANON|}"; CPATH="${_T%%|*}"
    CASE_LAW_LINE="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/case_law_line.txt" CANON_PATH="$CPATH" python3 -c "
import json, os
path = os.environ.get('CANON_PATH', '')
try: _cl = ' ' + open(os.environ.get('CASE_LAW_LINE', ''), encoding='utf-8').read().strip()
except Exception: _cl = ''
msg = (f'REPO CANON EDIT ALLOWED -- {path} is an approved rulebook: being canon is the proof the maintainer approved it. '
       f'A change here needs the maintainer\'s approval, and text that leaves goes to the history beside it first (the cut-log). '
       f'If that approval is not in hand, stop and ask. RULE: canon/README.md.' + _cl)
print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                          'permissionDecision': 'allow',
                                          'additionalContext': msg}}))
"
    exit 0 ;;
  PARSE_ERROR)
    printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: guard_canon_write could not read the tool input, so it is failing closed. ${R}\"}" >&2
    exit 2 ;;
  BLOCK_SIZE*)
    _T="${RESULT#BLOCK_SIZE|}"; GOT="${_T%%|*}"; LIM="${_T##*|}"
    printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: this canon file is ${GOT} characters against a ${LIM}-character rail. WHY: canon is loaded at the start of EVERY session, so its size is a cost paid forever by every conversation, including the ones that have nothing to do with this subject. The session loader stops at 20,000 characters across all your subjects and tells you what it left out — at this rail six subjects fit, and a file this size is starting to crowd the others off the page. A canon file this long is almost always reference material that drifted into the always-on layer. REDIRECT: put it in records/ (dated) and let /read pull it when it is relevant. If it genuinely IS canon, it is too long — cut it to the lines that a fresh session could read alone and act on. RULE: canon/knowledge-altitude.md. Raise the rail there, with reason, never to make one write fit. ${R}\"}" >&2
    exit 2 ;;
  BLOCK_STALE*)
    MARK="${RESULT#BLOCK_STALE|}"
    printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: this canon write carries an expiry marker ('${MARK}'). WHY: canon is the layer nothing re-checks. A fact with a shelf-life put there does not expire — it just quietly becomes wrong and keeps being believed, in every conversation, because it is loaded before anything that could correct it. REDIRECT: write it to records/ with its date, where /read can see how old it is and say so. ${R}\"}" >&2
    exit 2 ;;
  *)
    printf '%s\n' "{\"decision\":\"block\",\"reason\":\"BLOCKED: guard_canon_write ended in a state it does not recognise, so it is failing closed. ${R}\"}" >&2
    exit 2 ;;
esac
