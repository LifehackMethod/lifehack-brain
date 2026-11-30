#!/bin/bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "guard_git_push_signpost.sh" "PreToolUse" "Bash" 2>/dev/null || true' EXIT
. "$_lhb_dir/lib/watch_gate.sh" 2>/dev/null && watch_gate guard_git_push_signpost.sh  # Round D B.5: watch-only mode (no-op unless mode=watch / LIFEHACK_WATCH=1)
#
# ══════════════════════════════════════════════════════════════════════════════
# ⚠  SPEED BUMP, NOT A BOUNDARY.  Read this before you trust this file.
#
#  This guard inspects a command as TEXT. A shell has infinite equivalent ways to
#  spell the same command, so a text matcher is always one phrasing behind. Treat
#  what follows as a speed bump that raises the cost of a mistake — never as a wall
#  that makes one impossible. Same posture as guard_gh_pr_merge.sh, whose shape this
#  hook copies: first attempt denies and TEACHES, a second attempt passes once.
# ══════════════════════════════════════════════════════════════════════════════
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: Enver's stated failure mode (design brief, 2026-09-02): "by push time I just
#      approve, because I can't tell what's in it." A `git push` is the moment work
#      leaves the private working tree — for the Lifehack repo it SHIPS to every
#      student the instant it lands on main — and nothing paused to show what is
#      actually going out before that moment.
# GUARDS: DENIES a real `git push` subcommand (never a mere MENTION — tokenized, see
#      MATCHING) on the first attempt of a given push command in a session, printing which repo (private/
#      public) and, for EACH ref the command's own argv actually names — never the
#      checkout's current branch — its remote target and the commit/file manifest
#      that would leave the machine. ALLOWS every other git verb untouched: status,
#      diff, log, fetch, pull, add, commit, branch, checkout, stash, show, blame.
# REFSPEC: FIXED 2026-09-15 — the summary used to be computed from the checkout's
#      current branch (`git rev-parse --abbrev-ref HEAD`) regardless of what the push
#      command named, so `git push origin some-other-branch` while checked out on
#      `main` signposted main's commits/files, not the named branch's. Fixed by
#      parsing the push command's own argv (never a keyword grep) into remote +
#      refspec(s) — `<src>`, `<src>:<dst>`, multiple refspecs, `HEAD`, `--all`,
#      `--tags`, `--mirror`, `-u`, `--force`/`--force-with-lease`, and no refspec at
#      all — and summarising each NAMED ref against its OWN remote-tracking
#      counterpart, or the remote default branch when it is a brand-new ref. A
#      refspec this cannot resolve prints UNRESOLVED rather than guessing.
# REDIRECT: read the printed manifest, confirm it is what you meant to ship, and if
#      genuinely unsure which repo this belongs in — STOP and ask; never guess harness
#      vs personal. Then re-run the exact same push.
# SIGNPOST: the branch/push decision lives in this guard. To change what is gated here,
#      get sign-off, then update this guard (mechanics: canon/hook-contract.md).
# MATCHING: argv STRUCTURE via the SHARED resolver (system/hooks/lib/
#      git_target_resolver.py, ported 2026-09-10/re-applied for 0.3.23), never a
#      keyword grep on the command string — a literal "git push" inside a quoted
#      commit message must not trip it. Segments split on ; && || |; only a token
#      that IS literally `git` (or ends in /git), followed by the literal
#      subcommand `push`, counts. The shared resolver replaces a hand-rolled
#      plain `shlex.split`, which glued an unpadded `;` (e.g. `exit;`) onto the
#      next token and missed the outbound act entirely — the resolver tokenizes
#      with `punctuation_chars=True` so `;`/`&&`/`||`/`|` split correctly whether
#      or not they are whitespace-padded. When the resolver cannot prove a cd/-C
#      target from an unprovable `cd X || <non-exit-shaped>` construct, it
#      REFUSES rather than guessing (REFUSE_AMBIGUOUS); when shlex cannot
#      tokenize the command at all (heredoc, unbalanced quote) but a raw-text
#      scan still sees a `git ... push` shape, it likewise REFUSES rather than
#      naming a repo of $PWD it cannot actually vouch for (REFUSE_TOKENIZE,
#      0N.1). Extracting the matched push subcommand's OWN argv (for the REFSPEC
#      manifest below) is this guard's own job, re-walking the resolver's OWN
#      tokenizer/segmenter so it never disagrees with the target already
#      resolved — and strips shell redirection tokens ([n]<word, [n]>word,
#      [n]>&word, ...) from that argv first: a redirection is consumed by the
#      SHELL, never part of git's own argv, and `git push -u origin <branch>
#      2>&1 | tail -3` used to surface a phantom refspec literally named "2>&1".
# IDENTITY: resolved from the COMMAND, never bare `$PWD` — fixed 2026-09-08 after a
#      real incident: a push from the private repo cwd targeting `git -C
#      ~/lifehack-brain push origin main` was signposted as "PRIVATE" — the wrong repo, confidently. This hook is a PreToolUse hook, so it
#      runs BEFORE the command — it can never observe a `cd` that hasn't happened
#      yet, so it tracks one explicitly instead: an explicit `-C <path>` on the
#      matched git invocation, or a `cd <path>` earlier in the same chain. A `cd`
#      ITSELF preceded by `|` (pipeline subshell, never affects the parent shell) or
#      `||` (only ran if the left side failed) is not trusted enough to ADOPT as the
#      new cwd — but a cwd already established by an earlier, trusted `cd` is left
#      untouched by what precedes a LATER segment (FIXED 2026-09-16, A1.3: `cd X ||
#      exit 1 ; git push` is the standard cd-or-bail idiom — the `cd` IS the left
#      side of the `||`, so once it is reached it ran and succeeded; the old code
#      instead reset cwd to "" on ANY segment merely preceded by `|`/`||`, discarding
#      a cwd that a genuinely-run `cd` had already set — see the 2026-09-08 INCIDENT
#      this exact idiom caused). An explicit `-C` on the push's own invocation wins
#      over an inherited `cd` — confirmed against real git behaviour (`git -C B`, run
#      from a cwd `cd`'d to A, resolves to B), not assumed. Falls back to `$PWD` only
#      when NEITHER is present (no regression on a plain `git push`). If a `-C`/`cd`
#      path WAS given but does not resolve to a real directory, this hook REFUSES
#      rather than silently falling back to `$PWD` — printing a guess is worse than
#      admitting it cannot tell. TILDE (2026-09-18, T3.2a): shlex-based extraction
#      performs NO shell expansion, so a cd/-C target written as `~`, `~/repo`,
#      `$HOME/repo` or `${HOME}/repo` is expanded HERE, using THIS HOOK OWN $HOME,
#      before the existence check — the same fix the twin guard
#      guard_commit_identity.sh got in 3f03efcd — instead of refusing "cannot
#      determine the target repo" on a real, resolvable push.
# MEANING: FIXED 2026-09-18 (T3.5) — the signpost named a destination branch but
#      not its consequence. The deny message now carries what landing there
#      MEANS, for pushes to the PUBLIC lifehack-brain repo (see the manifest
#      block below): `main` = ships to students NOW — a push here reaches people
#      immediately; `V2` = the next full version and does NOT ship to students
#      yet — Enver releases it when he says so, on the order of weeks or months.
#      It also computes, live, how far the checkout's local `main` sits behind
#      <remote>/main. ⚠ DELIBERATE-NORMAL RULE: V2 running far ahead of main is
#      the DESIGNED state of this repo — not a backlog, not a misroute, not
#      drift, and never something to close. These lines state meaning and
#      consequence, nothing more: no V2-vs-main counts, no language implying a
#      mistake. (A previous session read "V2 is N ahead" as a problem and sent
#      real work down a dead end on exactly that misread.)
# MARKER: FIXED 2026-09-18 (T3.2b) — the once-per-push marker is keyed on the
# RESOLVED repo plus the push subcommand OWN argv (remote + refspec(s)), not
# the raw command string: `git push origin main | tail -12` and `| tail -8`
# are the same push and must not deny twice. Empty argv (a bare `git push`,
# or argv extraction failed) falls back to the normalized command string.
# FAIL_POSTURE: closed — an unreadable hook payload denies. A command shlex cannot
#      tokenize falls back to the raw-text adjacency scan above and denies only if
#      that still reads as `git push`. SILENT (exit 0) when there is no command to
#      judge, or the command is a genuinely different git verb.
# UPDATED: 2026-10-30 (Round C fine-china switches, see ROUND C above)
# RULE: canon/hook-contract.md (mechanics)
# ROUND C (2026-10-30), three switches in roundB.conf, all OFF = the behaviour above, unchanged:
#      fc_force_push: `git push --force`/`-f`/`--force-with-lease`/`--force-if-includes`/`+refspec`/`--mirror` is a
#      HARD STOP, not the retryable signpost (exit 2 every time, no marker). Way through: the person runs it
#      themselves (`! git push ...`).
# WHO-COULD-THIS-BREAK: anyone who legitimately rewrites a branch (rebase then force-with-lease on a private feature
#      branch, or a repo owner repairing history) is stopped. WAY-THROUGH: the person runs the force push
#      themselves with `! git push ...` -- no hook sees a `!` command -- or turns fc_force_push off.
#      fc_private_push: a push to a remote other people can read (a host URL, not a local path, not the personal
#      code repo) whose OUTGOING commits fail the existing leakage scan (.github/scripts/check_no_internal_leakage.py,
#      imported not copied) is a HARD STOP. No remote, a local-path remote, or no scanner shipped = silent, no work.
# WHO-COULD-THIS-BREAK: a collaborator pushing a commit the scan flags wrongly (a fixture path, a quoted example) is
#      stopped, and so is anyone whose operator-identity file is missing (the scan cannot run, and a scan that did
#      not run is not a pass). WAY-THROUGH: remove or reword the flagged lines, or the
#      person reviews the finding and runs the push themselves with `! git push ...`. Students with no remote never see it.
#      fc_plain_push_quiet: WHY the signpost fired on a plain `git push origin main` -- it fires on the FIRST sighting
#      of every push, whether or not anything is unusual, because its job is to show the manifest once. It is
#      now silent only for the ordinary case: fast-forward, the checked-out branch to the branch it tracks, on a
#      configured remote that is NOT the public Lifehack repo (that one keeps its signpost: a push there ships).
# WHO-COULD-THIS-BREAK: nobody is blocked by this one; it only removes a speed bump, so the risk is a push that
#      wanted the manifest not getting it. WAY-THROUGH: turn fc_plain_push_quiet off to get the first-push signpost back;
#      a force push, a new branch, a diverged branch or any non-tracking refspec still gets the signpost or a hard stop.
#      fc_private_push_mode=block|warn (2026-11-02, Enver's ruling; no line = block): WARN = the same scan still runs on a
#      public-remote push, but a FLAGGED push is ALLOWED: the findings reach Claude at this step (PreToolUse
#      additionalContext, no permission decision), one JSON line per finding is appended to <notes>/state/push-warnings.log
#      (notes root from shared/person_roots.py; lib/push_warn.py), and guard_git_push_warn_report.sh (its Stop step) holds the turn until Claude
#      reports each to the person. Cannot write the log (or the per-session marker) -> BLOCK, saying why. A scan that
#      cannot run (HARD_PRIVATE_CANNOT) stays a HARD STOP in both modes. The first-push signpost still fires first (it
#      carries the findings too); the warning is logged when the hook ALLOWS the push.
#      ROUND C GAP CLOSURE (fc_force_push, fc_private_push; OFF = unchanged): the push is also read THROUGH `bash -c`/`sh -c`/
#      `eval`, an `env`/`VAR=x`/`command`/`exec`/`nohup` prefix and a subshell paren (lib/git_target_resolver.py candidates() +
#      skip_prefix()); `git <alias>` where the alias expands to a push (read with one `git config --get alias.<n>`, only
#      when the word is not a built-in verb); a `+` refspec in remote.<n>.push config (lib/push_facts.py) and a command that
#      SETS one (`git config ... remote.<n>.push +...`, `git -c remote.<n>.push=+... push`) -> the same HARD STOP.
#      STILL NOT SEEN: a script run by name (its text is not in the command), a push from a tool that is not Bash, the web UI.
# ─────────────────────────────────────────────────────────────────────────────
# guard_git_push_signpost.sh — PreToolUse hook (matcher: Bash)

INPUT=$(cat 2>/dev/null)

_LIB="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/lib/git_target_resolver.py"

# ROUND C gap closure (fc_force_push / fc_private_push): read the push THROUGH `bash -c`, `sh -c`, `eval`, an
# env/VAR=x/command/exec prefix and git aliases, and catch a `+` refspec set in remote.<n>.push config. Both OFF =
# the resolver is called exactly as before.
_FCU=""; _FCC=""
. "$(dirname "$0")/lib/roundb.sh" 2>/dev/null
if type roundb_on >/dev/null 2>&1; then
  roundb_on fc_force_push && { _FCU=1; _FCC=1; }
  roundb_on fc_private_push && _FCU=1
fi

VERDICT=$(printf '%s' "$INPUT" | GUARD_LIB="$_LIB" GUARD_FC_UNWRAP="$_FCU" GUARD_FC_CFGFORCE="$_FCC" python3 -c '
import sys, json, os, base64, importlib.util

try:
    d = json.load(sys.stdin)
except Exception:
    print("PARSE_ERROR"); raise SystemExit

cmd = ((d.get("tool_input") or {}).get("command") or "")
if not cmd.strip():
    print("NOT_OURS"); raise SystemExit

# Normalized (whitespace-collapsed) command, base64-carried so a stray tab
# or newline inside the real command text can never collide with the
# tab-delimited VERDICT protocol below. Bash folds this into the signpost
# hash so it identifies THIS push, not merely this session.
cmd_key = base64.b64encode(" ".join(cmd.split()).encode("utf-8", "surrogateescape")).decode("ascii")

_lib = os.environ.get("GUARD_LIB", "")
if not _lib or not os.path.isfile(_lib):
    print("BLOCK_NOLIB"); raise SystemExit

try:
    _spec = importlib.util.spec_from_file_location("git_target_resolver", _lib)
    _gtr = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_gtr)
    _unwrap = os.environ.get("GUARD_FC_UNWRAP") == "1"
    _cfgforce = os.environ.get("GUARD_FC_CFGFORCE") == "1"
    cmd_eff = cmd
    if _unwrap or _cfgforce:
        def _alias_lookup(d, name):
            import subprocess
            try:
                d = os.path.expandvars(os.path.expanduser(d)) if d else ""
                a = ["git"] + (["-C", d] if d and os.path.isdir(d) else []) + ["config", "--get", "alias." + name]
                r = subprocess.run(a, capture_output=True, text=True, timeout=5)
                return r.stdout.strip() if r.returncode == 0 else ""
            except Exception:
                return ""
        _cands = [cmd] + _gtr.candidates(cmd, _alias_lookup if _unwrap else None)
        if _cfgforce and any(_gtr.config_force(c) for c in _cands):
            print("CONFIG_FORCE"); raise SystemExit
        status, target = _gtr.resolve(cmd, "push", _unwrap)
        if _unwrap and status == "NOT_OURS":
            for _c in _cands[1:]:
                _s2, _t2 = _gtr.resolve(_c, "push", True)
                if _s2 != "NOT_OURS":
                    status, target, cmd_eff = _s2, _t2, _c
                    break
    else:
        status, target = _gtr.resolve(cmd, "push")
except Exception:
    print("BLOCK_NOLIB"); raise SystemExit

if status == "NOT_OURS":
    print("NOT_OURS"); raise SystemExit
if status == "REFUSE_AMBIGUOUS":
    print("REFUSE_AMBIGUOUS"); raise SystemExit
if status == "AMBIGUOUS":
    # a real outbound shape was found but the tokenizer itself failed. We
    # therefore do NOT know whether the command changes directory -- so we
    # cannot treat it as a bare in-place act, and we must not name a repo we
    # would only be guessing at. Refuse instead.
    print("REFUSE_TOKENIZE"); raise SystemExit
if status != "DENY":
    print("BLOCK_NOLIB"); raise SystemExit

# The shared resolver contract (system/hooks/lib/git_target_resolver.py) is
# (status, target) only -- extracting the matched push subcommand OWN argv
# (needed for the REFSPEC manifest below, see the LLM CONTEXT block above) is
# this guard own concern, not the resolver own job. Re-walk the command with
# the resolver OWN tokenizer/segmenter (never a bare shlex.split -- that gap,
# an unpadded `;` like `exit;` gluing to the next token, is exactly what this
# port replaces; see MATCHING note above) so argv extraction can never
# disagree with the target resolution that already succeeded above.

# FIXED: a shell redirection ([n]<word, [n]>word, [n]>>word, [n]>&word,
# [n]&>word, ...) is consumed by the SHELL before git ever sees it -- it is
# never part of git own argv. Measured live: `git -C <path> push -u origin
# <branch> 2>&1 | tail -3` printed a manifest row for a phantom refspec named
# literally "2>&1" (UNRESOLVED 2>&1 -> origin/2>&1). Root cause: shlex, even
# in punctuation_chars mode, cannot glue an fd-number word onto the following
# punctuation-only redirect operator the way a real shell lexer does, so
# "2>&1" surfaces as three separate tokens here: "2", ">&", "1" -- and those
# then look like three ordinary positional refspec arguments to everything
# downstream. Recognise that shape (and the simpler undigited forms) and drop
# every token a redirection consumes, so it can never masquerade as a
# refspec, a remote name, or any other positional git argument.
def _strip_shell_redirections(tokens):
    redir_punct = ("<", ">", "<<", ">>", "<&", ">&", "&>", "&>>", "<>")
    out = []
    i = 0
    n = len(tokens)
    while i < n:
        j = i
        if tokens[i].isdigit() and (i + 1) < n and tokens[i + 1] in redir_punct:
            j = i + 1
        if tokens[j] in redir_punct:
            k = j + 1
            if k < n and (tokens[k].isdigit() or tokens[j] not in ("<&", ">&", "&>", "&>>")):
                k += 1
            i = k
            continue
        out.append(tokens[i])
        i += 1
    return out

push_argv = []
try:
  for seg, _op in _gtr._segment(_gtr._tokenize(cmd_eff)):
      idx = 0
      if _unwrap:
          idx = _gtr.skip_prefix(seg)
      while idx < len(seg) and "=" in seg[idx] and not seg[idx].startswith("-"):
          idx += 1
      if idx >= len(seg) or not _gtr._is_git(seg[idx]):
          continue
      j = idx + 1
      while j < len(seg) and seg[j].startswith("-"):
          if seg[j] in ("-C", "-c"):
              if (seg[j] == "-C" or _unwrap) and j + 1 < len(seg):
                  j += 2
              else:
                  j += 1
          else:
              j += 1
      if j < len(seg) and seg[j] == "push":
          push_argv = _strip_shell_redirections(seg[j + 1:])
          break
except Exception:
    push_argv = []

argv_b64 = base64.b64encode(json.dumps(push_argv).encode("utf-8", "surrogateescape")).decode("ascii")
print("DENY\t" + target + "\t" + cmd_key + "\t" + argv_b64)
' 2>/dev/null)

case "$VERDICT" in
  PARSE_ERROR|BLOCK_NOLIB|"")
    printf '%s\n' "BLOCKED (push signpost): the hook payload was unreadable, or the shared repo-matcher library is missing or errored ($_LIB). WHY: failing open would let an unreadable/unmatchable push slip past unseen. REDIRECT: retry the command; if it recurs, restore system/hooks/lib/git_target_resolver.py. RULE: canon/hook-contract.md -- FAIL_POSTURE: closed." >&2
    exit 2
    ;;
esac

if [ "$VERDICT" = "CONFIG_FORCE" ]; then
  # fc_force_push: this command makes every later push a force push (a + refspec in remote.<n>.push)
  {
    printf 'HARD STOP (push guard): this sets a force push in git config -- a leading + in a remote.<name>.push refspec makes every later push of that remote a force push.\n'
    printf 'WHY: a force push overwrites history on the remote, and putting the + in config hides it from the next plain push.\n'
    printf 'WAY THROUGH: this one is the person'"'"'s own call, not retryable by the assistant. Ask them to set it themselves in their terminal (prefix the command with !), or drop the + from the refspec.\n'
    printf 'RULE: system/hooks/guard_git_push_signpost.sh (switch fc_force_push in system/hooks/roundB.conf).\n'
  } >&2
  exit 2
fi

_RAW_VERDICT="$VERDICT"
VERDICT="${_RAW_VERDICT%%$'\t'*}"
_REST1="${_RAW_VERDICT#*$'\t'}"
[ "$_REST1" = "$_RAW_VERDICT" ] && _REST1=""
REQUESTED_DIR="${_REST1%%$'\t'*}"
_REST2="${_REST1#*$'\t'}"
[ "$_REST2" = "$_REST1" ] && _REST2=""
CMD_B64="${_REST2%%$'\t'*}"
_REST3="${_REST2#*$'\t'}"
[ "$_REST3" = "$_REST2" ] && _REST3=""
PUSH_ARGV_B64="$_REST3"

# Two distinct roads into the same refusal: (1) the resolver could not prove
# a cd/-C target at all (REFUSE_AMBIGUOUS), or (2) it extracted a target but
# that path does not exist on disk (the resolver's job is extraction only --
# existence-checking has always belonged to the caller). Either one refuses
# rather than falling through to the identity/print block below, which is
# exactly the block that would otherwise name a confident, wrong repo.
# fc_private_push_mode=warn: the push is being ALLOWED and the scan flagged it. Log every finding (lib/push_warn.py) and
# hand Claude the warning as additionalContext, then exit 0. The log or marker cannot be written -> BLOCK (exit 2), saying why.
_push_warn_allow() {
  local _o _rc _shared
  _shared="$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)/shared"
  _o=$(printf '%s' "$INPUT" | python3 "$(dirname "$0")/lib/push_warn.py" log --warn-b64 "$PUSH_WARN_B64" --repo "$REPO_DIR" --shared "$_shared" 2>/dev/null)
  _rc=$?
  if [ "$_rc" -eq 0 ] && [ -n "$_o" ]; then
    printf '%s\n' "$_o"
    exit 0
  fi
  [ -n "$_o" ] || _o="push_warn.py failed (exit $_rc) with no reason"
  {
    printf 'HARD STOP (push guard, warn mode): the leakage scan flagged this push, and warn mode lets it through ONLY when the finding is written down -- and it could not be: %s\n' "$_o"
    printf 'FOUND: %s\n' "$(python3 "$(dirname "$0")/lib/push_warn.py" text --warn-b64 "$PUSH_WARN_B64" 2>/dev/null | tr '\n' '|' | cut -c1-600)"
    printf 'WHY: a warning nobody can find later is the same as no warning; so an unloggable warning falls back to the block.\n'
    printf 'WAY THROUGH: make <notes>/state/push-warnings.log writable (the notes root comes from shared/person_roots.py), or remove the flagged material, or the person runs the push themselves: ! %s\n' "$(printf '%s' "$CMD_B64" | base64 -d 2>/dev/null)"
    printf 'RULE: system/hooks/guard_git_push_signpost.sh + lib/push_warn.py (fc_private_push_mode in system/hooks/roundB.conf).\n'
  } >&2
  exit 2
}

_refuse_unresolved() {
  printf '📍 PUSH · cannot determine the target repo\n' >&2
  # FIXED 2026-10-30 (fix-signpost): fail toward CAUTION. An unresolved repo is never
  # presented as private -- say plainly that it may be the PUBLIC (student) repo.
  printf '   ⚠ UNKNOWN REPO — check before pushing: may be PUBLIC\n' >&2
  printf '   %s\n' "$1" >&2
  printf '   WHY: printing a guess about which repo this pushes to is worse than admitting the guard cannot tell.\n' >&2
  printf '   REDIRECT: verify the path, then re-run.\n' >&2
  exit 2
}

case "$VERDICT" in
  OK|NOT_OURS)
    exit 0
    ;;
  REFUSE_AMBIGUOUS)
    # the resolver found a real `git push`, but the only cd information came
    # from an unprovable `cd X || <non-exit-shaped>` construct -- refuse
    # rather than guess.
    _refuse_unresolved "The command changes directory in a way this guard cannot resolve with confidence (an unprovable cd/-C)."
    ;;
  REFUSE_TOKENIZE)
    # the tokenizer failed outright, so whether a cd/-C is present is unknown.
    # Naming the repo of $PWD here would assert knowledge this guard does not
    # have -- the exact wrong-repo failure this file exists to prevent.
    _refuse_unresolved "The command could not be tokenised, so this guard cannot tell which repo it targets."
    ;;
  DENY)
    # TILDE: FIXED 2026-09-18 (T3.2a) — shlex-based target extraction above
    # performs NO shell expansion, so a cd/-C target written as "~", "~/repo",
    # "$HOME/repo" or "${HOME}/repo" arrives here as that LITERAL string — the
    # existence check below then fails on a path that really exists, and the
    # guard refuses "cannot determine the target repo" on a perfectly
    # resolvable push (observed live 2026-09-18: `cd ~/lifehack-brain && git
    # push origin main` — the session is denied but told nothing useful,
    # blinding the identity line, the MEANING lines, the STALENESS line and
    # the whole manifest). Expand using THIS HOOK OWN $HOME — never a
    # hard-coded path — exactly as the twin guard guard_commit_identity.sh
    # does (commit 3f03efcd, which fixed this identical bug there and its
    # comment names this file), so the two guards cannot drift apart.
    case "$REQUESTED_DIR" in
      '~')
        REQUESTED_DIR="$HOME"
        ;;
      '~/'*)
        REQUESTED_DIR="$HOME/${REQUESTED_DIR:2}"
        ;;
      '$HOME')
        REQUESTED_DIR="$HOME"
        ;;
      '$HOME/'*)
        REQUESTED_DIR="$HOME/${REQUESTED_DIR:6}"
        ;;
      '${HOME}')
        REQUESTED_DIR="$HOME"
        ;;
      '${HOME}/'*)
        REQUESTED_DIR="$HOME/${REQUESTED_DIR:8}"
        ;;
    esac

    # a -C/cd target was resolved but does not exist on disk -- refuse rather
    # than guess. (Same behaviour as the original inline-matcher check; now
    # fed by the resolver's own extracted target instead.)
    if [ -n "$REQUESTED_DIR" ] && [ ! -d "$REQUESTED_DIR" ]; then
      _refuse_unresolved "The command names a path ($REQUESTED_DIR) that does not exist here."
    fi

    REPO_DIR="$PWD"
    if [ -n "$REQUESTED_DIR" ] && [ -d "$REQUESTED_DIR" ]; then REPO_DIR="$REQUESTED_DIR"; fi

    # ── ROUND C (fine china): HARD STOPS + the quiet plain push, each behind its own switch ──────────────
    # roundB.conf: fc_force_push, fc_private_push, fc_plain_push_quiet. All three OFF = this block does
    # nothing (no python is even started) and the signpost below behaves exactly as before.
    # The facts come from lib/push_facts.py (it reuses the existing leakage scanner; nothing is copied here).
    # A HARD STOP exits 2 on EVERY attempt -- no once-per-session marker, so a retry cannot pass it. Way
    # through: the person runs the push themselves in their own terminal (`! git push ...`), which no hook sees.
    . "$(dirname "$0")/lib/roundb.sh" 2>/dev/null
    _fc_force=""; _fc_priv=""; _fc_quiet=""; PUSH_WARN_B64=""
    if type roundb_on >/dev/null 2>&1; then
      roundb_on fc_force_push && _fc_force="--force-on"
      roundb_on fc_private_push && _fc_priv="--private-on"
      # fc_private_push_mode (2026-11-02 ruling): warn | block; no line or any other value = block (the old hard stop)
      if [ -n "$_fc_priv" ] && type roundb_val >/dev/null 2>&1 && [ "$(roundb_val fc_private_push_mode)" = "warn" ]; then
        _fc_priv="--private-on --private-mode warn"
      fi
      roundb_on fc_plain_push_quiet && _fc_quiet="--quiet-on"
      roundb_on fc_local_push_quiet && _fc_quiet="$_fc_quiet --local-on"
    fi
    if [ -n "$_fc_force$_fc_priv$_fc_quiet" ]; then
      _fc_shared="$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)/shared"
      _fc=$(python3 "$(dirname "$0")/lib/push_facts.py" --repo "$REPO_DIR" --argv-b64 "$PUSH_ARGV_B64" --shared "$_fc_shared" $_fc_force $_fc_priv $_fc_quiet 2>/dev/null)
      _fc_kind="${_fc%%$'\t'*}"; _fc_detail="${_fc#*$'\t'}"
      _fc_cmd=$(printf '%s' "$CMD_B64" | base64 -d 2>/dev/null)
      [ -n "$_fc_cmd" ] || _fc_cmd="git push ..."
      case "$_fc_kind" in
        HARD_FORCE)
          {
            printf 'HARD STOP (push guard): this is a force push -- %s.\n' "$_fc_detail"
            printf 'WHY: a force push rewrites what the remote holds and the old commits are gone for everyone who pulls from it; after it runs there is nothing to undo.\n'
            printf 'WAY THROUGH: this one is the person'"'"'s own call, not retryable by the assistant. Ask them to run it themselves in their terminal: ! %s\n' "$_fc_cmd"
            printf 'RULE: system/hooks/guard_git_push_signpost.sh (switch fc_force_push in system/hooks/roundB.conf). A plain, non-force push is not stopped here.\n'
          } >&2
          exit 2 ;;
        HARD_PRIVATE)
          {
            printf 'HARD STOP (push guard): this push would publish private material to a remote other people can read.\n'
            printf 'FOUND (existing leakage scan, .github/scripts/check_no_internal_leakage.py): %s\n' "$_fc_detail"
            printf 'WHY: once a commit is on a public remote it is cached and copied within minutes; deleting it later does not take it back.\n'
            printf 'WAY THROUGH: remove the material from the outgoing commits and push again; if the scan is wrong, the person reviews it and runs the push themselves: ! %s\n' "$_fc_cmd"
            printf 'RULE: system/hooks/guard_git_push_signpost.sh (switch fc_private_push in system/hooks/roundB.conf); the rules live in .github/scripts/check_no_internal_leakage.py -- change them there.\n'
          } >&2
          exit 2 ;;
        HARD_PRIVATE_CANNOT)
          {
            printf 'HARD STOP (push guard): this pushes to a remote other people can read, and the leakage scan could not run, so nothing proves the commits are clean.\n'
            printf 'DETAIL: %s\n' "$_fc_detail"
            printf 'WHY: an unchecked push to a public remote cannot be taken back; a scan that did not run is not a scan that passed.\n'
            printf 'WAY THROUGH: the person runs this push themselves, if they mean to, in their own terminal: ! %s\n' "$_fc_cmd"
            printf 'Do not work around this stop: no other command, script or remote. Tell the person and leave the choice with them.\n'
            printf 'RULE: system/hooks/guard_git_push_signpost.sh (switch fc_private_push in system/hooks/roundB.conf).\n'
          } >&2
          exit 2 ;;
        QUIET)
          exit 0 ;;   # fc_plain_push_quiet: an ordinary push the branch tracks -- nothing unusual to signpost
        WARN_PRIVATE)
          # fc_private_push_mode=warn: the scan flagged the push, and it is allowed. detail = <next verdict>\t<base64 facts>
          PUSH_WARN_B64="${_fc_detail#*$'\t'}"
          [ "${_fc_detail%%$'\t'*}" = "QUIET" ] && _push_warn_allow ;;   # would have been quiet: log, tell Claude, allow
      esac
    fi

    # FIXED 2026-09-15 (double-registration race): this hook is registered
    # TWICE for the same PreToolUse Bash event -- hooks/hooks.json loads it via
    # ${CLAUDE_PLUGIN_ROOT} AND .claude/settings.json loads the identical
    # script via ${CLAUDE_PROJECT_DIR} -- so both copies run in PARALLEL on
    # every single push attempt. The marker used to be keyed on session id
    # ALONE and DELETED itself on the allow branch: one copy created it and
    # denied, the other found it, deleted it, and allowed -- so the marker was
    # gone before either copy (or the next real attempt) could see it, and
    # every attempt denied, forever.
    #
    # Fix: key the marker on session id + WHICH push this is, and NEVER delete
    # it. WHICH push is (T3.2b, 2026-09-18) the RESOLVED target dir plus the
    # push subcommand OWN argv (remote + refspec(s), extracted by the VERDICT
    # python into PUSH_ARGV_B64) -- NOT the raw command string: `git push
    # origin main | tail -12` and `| tail -8` are THE SAME push, and keying on
    # the command text denied each spelling separately (observed live
    # 2026-09-18). A genuinely different remote or refspec still gets its own
    # first-sight deny. When the argv is EMPTY (a bare `git push`, or argv
    # extraction failed) fall back to the normalized command string --
    # conservative: a byte-identical re-run still yields. A genuine repeat is
    # then recognized as "already signposted" by both racing copies alike.
    # Creation uses mkdir, which is atomic on POSIX filesystems, so at most
    # one of the two parallel copies can ever win the create -- the loser
    # sees the directory already there and allows, instead of racing on a
    # plain `[ -f ] && rm` check.
    # PUSH_ARGV_B64 is always the base64 of a JSON list; the base64 of the
    # EMPTY list is exactly the constant W10= -- anything else means real
    # argv (remote + refspec(s)) was recovered and identifies THIS push.
    if [ -n "$PUSH_ARGV_B64" ] && [ "$PUSH_ARGV_B64" != "W10=" ]; then
      _push_key="$PUSH_ARGV_B64"
    else
      _push_key="$CMD_B64"
    fi
    _key="${CLAUDE_CODE_SESSION_ID:-$PWD}|${_push_key}|${REPO_DIR}"
    _hash=$(printf '%s' "$_key" | shasum 2>/dev/null | cut -c1-16)
    [ -n "$_hash" ] || _hash="default"
    _bump="$HOME/.claude/.push-signpost.$_hash"
    if mkdir "$_bump" 2>/dev/null; then
      : # first sighting of this exact push in this session -- fall through and signpost
    elif [ -d "$_bump" ]; then
      [ -n "$PUSH_WARN_B64" ] && _push_warn_allow   # warn mode: log + tell Claude, then allow (or block if it cannot log)
      exit 0   # already signposted (this copy or a racing sibling copy) -- allow
    fi
    # else: mkdir failed for some other reason (e.g. $HOME/.claude unwritable)
    # -- fail closed like the rest of this hook: fall through and signpost
    # rather than silently allow an un-recorded push.

    _branch=$(git -C "$REPO_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null)
    [ -n "$_branch" ] || _branch="UNKNOWN"
    _repo_name=$(basename "$(git -C "$REPO_DIR" rev-parse --show-toplevel 2>/dev/null)" 2>/dev/null)
    [ -n "$_repo_name" ] || _repo_name="UNKNOWN"

    # last-resort default remote guess -- used only when the push command names no
    # remote at all AND the current branch has no configured remote either.
    _remote_guess="origin"
    if ! git -C "$REPO_DIR" remote get-url --push origin >/dev/null 2>&1; then
      _first_remote=$(git -C "$REPO_DIR" remote 2>/dev/null | head -1)
      [ -n "$_first_remote" ] && _remote_guess="$_first_remote"
    fi

    # ── manifest: what would actually leave the machine ──────────────────────
    # See the REFSPEC note in the LLM CONTEXT block above: this resolves the push
    # command's OWN argv (PUSH_ARGV_B64, captured by the VERDICT python) into
    # remote + refspec(s) and summarises each NAMED ref against its OWN
    # remote-tracking counterpart -- never the checkout's current branch.
    _py_out=$(python3 -c '
import sys, json, base64, subprocess

repo_dir = sys.argv[1]
current_branch = sys.argv[2]
default_remote_guess = sys.argv[3]
argv_b64 = sys.argv[4] if len(sys.argv) > 4 else ""

def run(args):
    try:
        r = subprocess.run(["git", "-C", repo_dir] + args, capture_output=True, text=True, timeout=10)
        return r.returncode, (r.stdout or "").strip("\n")
    except Exception:
        return 1, ""

def resolves(rev):
    rc, out = run(["rev-parse", "--verify", "--quiet", rev])
    return rc == 0

argv_ok = True
push_argv = []
if argv_b64:
    try:
        push_argv = json.loads(base64.b64decode(argv_b64).decode("utf-8", "surrogateescape"))
        if not isinstance(push_argv, list):
            argv_ok = False
            push_argv = []
    except Exception:
        argv_ok = False
else:
    argv_ok = False

VALUE_FLAGS = ("-o", "--push-option", "--repo", "--receive-pack", "--exec", "--recurse-submodules")

positional = []
do_all = False
do_tags = False
do_mirror = False
delete_all = False
force_all = False
set_upstream = False
i = 0
n = len(push_argv)
saw_dashdash = False
while i < n:
    t = push_argv[i]
    if not isinstance(t, str):
        i += 1
        continue
    if not saw_dashdash and t == "--":
        saw_dashdash = True
        i += 1
        continue
    if not saw_dashdash and len(t) > 1 and t[0] == "-":
        base = t.split("=", 1)[0]
        if base in VALUE_FLAGS and "=" not in t:
            i += 2
            continue
        if base == "--all":
            do_all = True
        elif base == "--tags":
            do_tags = True
        elif base == "--mirror":
            do_mirror = True
        elif base in ("--delete", "-d"):
            delete_all = True
        elif base in ("--force", "-f", "--force-with-lease", "--force-if-includes"):
            force_all = True
        elif base in ("--set-upstream", "-u"):
            set_upstream = True
        i += 1
        continue
    positional.append(t)
    i += 1

explicit_remote = positional[0] if positional else ""
refspec_tokens = positional[1:] if positional else []
bare_push = (len(positional) == 0) and (not do_all) and (not do_tags) and (not do_mirror)

remote = ""
if explicit_remote:
    remote = explicit_remote
elif bare_push and current_branch not in ("", "UNKNOWN", "HEAD"):
    rc, out = run(["config", "--get", "branch." + current_branch + ".remote"])
    if rc == 0 and out.strip():
        remote = out.strip()
if not remote:
    remote = default_remote_guess if default_remote_guess else "origin"

print(remote)

rows = []
notes = []
seen_dsts = []   # T3.5: every destination branch this push names, for the MEANING lines below

def commit_file_summary(range_expr):
    rc1, out1 = run(["rev-list", "--count", range_expr])
    commit_count = out1.strip() if rc1 == 0 and out1.strip().isdigit() else "UNRESOLVED"
    rc2, out2 = run(["diff", "--name-only", range_expr])
    if rc2 == 0:
        files = [f for f in out2.split("\n") if f]
        shown = files[:10]
        extra = len(files) - len(shown)
        file_count = str(len(files))
    else:
        file_count, shown, extra = "UNRESOLVED", [], 0
    return commit_count, file_count, shown, extra

def find_remote_default(rname):
    rc, out = run(["symbolic-ref", "--short", "-q", "refs/remotes/" + rname + "/HEAD"])
    if rc == 0 and out.strip():
        return out.strip()
    for cand in ("main", "master"):
        if resolves("refs/remotes/" + rname + "/" + cand):
            return rname + "/" + cand
    return ""

# A brand-new branch (no existing remote-tracking ref of its own) needs a
# comparison base to summarise against -- find_remote_default() alone always
# picked origin/main, even for a branch actually built on V2, showing
# everything V2 has ahead of main as if it were this branch own content
# (100+ phantom commits). Ranked resolution, most authoritative first:
#   1. the branch own configured upstream, if set -- short-circuits the
#      heuristic entirely, since it is an explicit human decision, not a guess.
#   2. nearest-by-merge-base among a small fixed candidate set: the default
#      main/master/HEAD candidate, plus <remote>/V2 if it resolves -- whichever
#      gives the smallest `rev-list --count <cand>..<src_token>` is the
#      tighter real ancestor. Evaluated in this order so an exact tie keeps
#      main as the winner (todays behaviour) rather than V2.
#   3. neither resolves -- caller falls through to its own no-base message.
def choose_new_branch_base(src_token):
    rc, up_out = run(["rev-parse", "--abbrev-ref", "--symbolic-full-name", src_token + "@{u}"])
    up_out = up_out.strip()
    if rc == 0 and up_out and "/" in up_out:
        return up_out
    candidates = []
    default_cand = find_remote_default(remote)
    if default_cand:
        candidates.append(default_cand)
    v2_cand = remote + "/V2"
    if v2_cand not in candidates and resolves(v2_cand):
        candidates.append(v2_cand)
    best = ""
    best_count = None
    for cand in candidates:
        rc2, out2 = run(["rev-list", "--count", cand + ".." + src_token])
        if rc2 == 0 and out2.strip().isdigit():
            count = int(out2.strip())
            if best_count is None or count < best_count:
                best = cand
                best_count = count
    return best

def render_ref(label, src_token, dst_name, force_marked, delete_only):
    seen_dsts.append(dst_name)
    if delete_only:
        remote_ref = remote + "/" + dst_name
        if resolves(remote_ref):
            _rc, _sha = run(["rev-parse", "--short", remote_ref])
            tip = _sha.strip() if _rc == 0 and _sha.strip() else "unknown"
            rows.append("   DELETE " + remote_ref + "  (remote tip " + tip + ")")
        else:
            rows.append("   DELETE " + remote_ref +
                         "  (remote tip unknown locally -- refs/remotes/" + remote_ref +
                         " not fetched; fetch to see it)")
        return
    if not resolves(src_token + "^{commit}"):
        rows.append("   UNRESOLVED  " + label + " -> " + remote + "/" + dst_name + "  (does not resolve to a known local commit -- verify by hand)")
        return
    remote_ref = remote + "/" + dst_name
    force_flag = " [FORCE]" if force_marked else ""
    if resolves(remote_ref):
        commit_count, file_count, shown, extra = commit_file_summary(remote_ref + ".." + src_token)
        rows.append("   " + label + " -> " + remote_ref + force_flag)
        rows.append("      " + commit_count + " commit(s), " + file_count + " file(s):")
        for f in shown:
            rows.append("        " + f)
        if extra > 0:
            rows.append("        +" + str(extra) + " more")
    else:
        default_ref = choose_new_branch_base(src_token)
        if default_ref:
            commit_count, file_count, shown, extra = commit_file_summary(default_ref + ".." + src_token)
            rows.append("   " + label + " -> " + remote_ref + force_flag + "  [NEW BRANCH vs " + default_ref + "]")
            rows.append("      " + commit_count + " commit(s), " + file_count + " file(s):")
            for f in shown:
                rows.append("        " + f)
            if extra > 0:
                rows.append("        +" + str(extra) + " more")
        else:
            rc, out = run(["rev-list", "--count", src_token])
            total = out.strip() if rc == 0 and out.strip().isdigit() else "UNRESOLVED"
            rows.append("   " + label + " -> " + remote_ref + force_flag + "  [NEW BRANCH -- no local " + remote + "/HEAD or main/master remote-tracking ref to diff against]")
            rows.append("      " + total + " commit(s) total (verify manually -- cannot compute the delta this push would add)")

if not argv_ok:
    rows.append("   UNRESOLVED  -- the push command argument structure could not be recovered (heredoc/unbalanced-quote fallback); verify manually with git log/diff before pushing.")
else:
    if do_mirror:
        notes.append("--mirror also deletes any remote ref absent locally -- that cannot be enumerated without contacting the remote.")
        do_all = True
        do_tags = True
    if do_all or do_tags:
        if do_all:
            rc, out = run(["for-each-ref", "--format=%(refname:short)", "refs/heads/"])
            branches = [b for b in out.split("\n") if b]
            if not branches:
                rows.append("   (--all: no local branches found)")
            for b in branches:
                render_ref(b, b, b, force_all, False)
        if do_tags:
            rc, out = run(["for-each-ref", "--format=%(refname:short)", "refs/tags/"])
            tags = [t for t in out.split("\n") if t]
            if not tags:
                rows.append("   (--tags: no local tags to push)")
            else:
                notes.append("--tags requests ALL local tags; git silently skips any already up to date on the remote -- these are the local candidates, not confirmed-new.")
                for t in tags:
                    render_ref(t, t, t, force_all, False)
    elif refspec_tokens:
        for raw in refspec_tokens:
            s = raw
            force_this = force_all
            if s.startswith("+"):
                force_this = True
                s = s[1:]
            if delete_all:
                render_ref(raw, "", s, force_this, True)
                continue
            if ":" in s:
                src, dst = s.split(":", 1)
            else:
                src, dst = s, s
            if src == "":
                render_ref(raw, "", dst, force_this, True)
                continue
            if src == "HEAD":
                if current_branch in ("", "UNKNOWN", "HEAD"):
                    rows.append("   UNRESOLVED  " + raw + " -> " + remote + "/" + dst + "  (HEAD is detached or unknown -- verify manually)")
                    continue
                if dst == src:
                    dst = current_branch
                render_ref("HEAD (" + current_branch + ")", "HEAD", dst, force_this, False)
                continue
            render_ref(src, src, dst, force_this, False)
    else:
        if current_branch in ("", "UNKNOWN", "HEAD"):
            rows.append("   UNRESOLVED  no refspec given and HEAD is detached or unknown -- git would refuse this push (not on a branch); verify manually.")
        else:
            rc, up_out = run(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
            up_out = up_out.strip()
            if rc == 0 and up_out and "/" in up_out:
                prefix = remote + "/"
                if up_out.startswith(prefix):
                    up_branch = up_out[len(prefix):]
                else:
                    up_branch = up_out.split("/", 1)[1]
                render_ref(current_branch + " (current branch, no refspec)", current_branch, up_branch, force_all, False)
                notes.append("no refspec was given; resolved via the current branch configured upstream (" + remote + "/" + up_branch + ").")
            else:
                render_ref(current_branch + " (current branch, no refspec)", current_branch, current_branch, force_all, False)
                notes.append("no refspec and no upstream configured; assumed push.default of simple/current (same-name branch) -- verify this matches your push.default.")

if set_upstream:
    notes.append("-u/--set-upstream: this push also sets the pushed branch upstream tracking.")

if not rows:
    rows.append("   UNRESOLVED  -- could not determine what this push would send; verify manually with git log/diff before pushing.")

# ── T3.5 (2026-09-18): what the destination MEANS, not just its name ──────────
# The manifest names WHERE this push lands; these lines say what landing there
# MEANS. The main/V2 meaning is stated only when the push URL is the PUBLIC
# lifehack-brain repo (same substring the bash identity line matches):
#   `main` = ships to students NOW -- a push here reaches people immediately.
#   `V2`   = the next full version. It does NOT ship to students yet -- Enver
#            releases it when he says so (on the order of weeks or months).
# ⚠ DELIBERATE-NORMAL RULE: V2 sitting far ahead of main is the DESIGNED state
# of this repo -- not a backlog, not a misroute, not drift. These lines state
# meaning and consequence, nothing more: no V2-vs-main counts, no language that
# implies the gap should be closed or that being on V2 is a mistake. (A
# previous session read "V2 is N ahead" as a problem and sent work down a dead
# end on exactly that misread.)
# STALENESS is computed LIVE from the checkout: how many commits the named
# remote has on its `main` that the local `main` lacks. Printed only when N > 0 --
# a zero-behind warning is noise, not a warning.
meaning_rows = []
rc_url, push_url = run(["remote", "get-url", "--push", remote])
if rc_url == 0 and "LifehackMethod/lifehack-brain" in push_url:
    seen_unique = []
    for d in seen_dsts:
        if d and d not in seen_unique:
            seen_unique.append(d)
    for d in seen_unique:
        if d == "main":
            meaning_rows.append("   MEANING: `main` = ships to students NOW -- a push here reaches people immediately.")
        elif d == "V2":
            meaning_rows.append("   MEANING: `V2` = the next full version. It does NOT ship to students yet -- Enver releases it when he says so (on the order of weeks or months).")
if resolves("main") and resolves(remote + "/main"):
    rc_n, n_out = run(["rev-list", "--count", "main.." + remote + "/main"])
    if rc_n == 0 and n_out.strip().isdigit() and int(n_out.strip()) > 0:
        meaning_rows.append("   STALENESS: your local `main` is " + n_out.strip() + " commit(s) behind `" + remote + "/main`.")
rows = meaning_rows + rows

for nline in notes:
    rows.append("   NOTE: " + nline)

for r in rows:
    print(r)
' "$REPO_DIR" "$_branch" "$_remote_guess" "$PUSH_ARGV_B64" 2>/dev/null)

    _remote_name=$(printf '%s\n' "$_py_out" | head -1)
    [ -n "$_remote_name" ] || _remote_name="$_remote_guess"
    _manifest=$(printf '%s\n' "$_py_out" | tail -n +2)
    [ -n "$_manifest" ] || _manifest="   UNRESOLVED  -- the refspec parser produced no output; verify manually with git log/diff before pushing."

    _push_url=$(git -C "$REPO_DIR" remote get-url --push "$_remote_name" 2>/dev/null)
    # PRIVATE = the push is FROM the person's personal code repo OR a linked worktree of it. Identity is the git
    # COMMON dir compared by push_facts.py --is-personal (the same test fc_private_push uses), never --show-toplevel
    # (it differs in a worktree) and never a remote-name match. NOT-SET / POINTER-MISSING / any error -> never PRIVATE.
    # One python call, only reached on a push, and skipped when the remote is already PUBLIC.
    _is_personal=""
    case "$_push_url" in
      *LifehackMethod/lifehack-brain*) ;;
      *)
        _shared="$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)/shared"
        _is_personal=$(python3 "$(dirname "$0")/lib/push_facts.py" --repo "$REPO_DIR" --shared "$_shared" --is-personal --url "$_push_url" 2>/dev/null)
        ;;
    esac
    case "$_push_url" in
      *LifehackMethod/lifehack-brain*) _kind="⚠⚠ PUBLIC -- SHIPS TO STUDENTS ⚠⚠" ;;
      *)
        if [ "$_is_personal" = "yes" ]; then
          _kind="PRIVATE — students never see this"
        elif [ -z "$_push_url" ]; then
          _kind="UNKNOWN — no push remote resolved; STOP and verify by hand"
        else
          _kind="UNKNOWN — unrecognized remote ($_push_url); STOP and verify by hand"
        fi ;;
    esac

    {
      printf '📍 PUSH · %s (%s)\n' "$_repo_name" "$_kind"
      printf '%s\n' "$_manifest"
      printf '   Not sure which repo this belongs in? STOP and ask. Never guess harness vs personal.\n'
      printf '   WHY: "by push time I just approve, because I cant tell whats in it" -- this is the fix. Identity above was read from the real git remote, not guessed.\n'
      printf '   (run the same push again to proceed -- this fires once per distinct push in a session)\n'
      if [ -n "$PUSH_WARN_B64" ]; then
        printf '   ⚠ LEAKAGE SCAN (warn mode): the outgoing commits were flagged. Re-running lets the push through, and each finding is logged and must be reported to the person:\n'
        python3 "$(dirname "$0")/lib/push_warn.py" text --warn-b64 "$PUSH_WARN_B64" 2>/dev/null | sed 's/^/     - /'
      fi
    } >&2
    exit 2
    ;;
  *)
    printf '%s\n' "BLOCKED (push signpost): the hook payload itself was not readable JSON. WHY: failing OPEN would let an unreadable push slip past unseen. REDIRECT: retry the command. RULE: canon/hook-contract.md -- FAIL_POSTURE: closed." >&2
    exit 2
    ;;
esac
