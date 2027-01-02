#!/usr/bin/env bash
# LHB fire-journal (B4.1): observes only; never alters this hook's decision/exit/stdout/stderr.
_lhb_src="${BASH_SOURCE[0]}"; case "$_lhb_src" in */*) _lhb_dir="${_lhb_src%/*}" ;; *) _lhb_dir=. ;; esac; . "$_lhb_dir/lib/journal.sh" 2>/dev/null || lhb_journal_fire() { :; }
trap 'lhb_journal_fire "$?" "skill_stamp_watch.sh" "PreToolUse" "Skill" 2>/dev/null || true' EXIT
# skill_stamp_watch.sh — PreToolUse(Skill): read the invoked skill's review mark, WATCH ONLY.
#
# ── LLM CONTEXT ──────────────────────────────────────────────────────────────
# WHY: a command-shape skill has no step runner, so nothing reads its review mark when it runs: a
#      folder edited after review, or never reviewed, runs silently (CONTRACT.md §5.2 names this
#      hook as the gate for commands; coordinator ruling 2027-01-01, build-skill-v2 Round 1).
# GUARDS: nothing. Round 1 is watch-only: it logs every Skill call and warns when a folder in reach
#      (has .stamp.json, or is on the stamped-folder list) would be refused. It NEVER blocks.
# REDIRECT: on a warning, run `python3 system/parts/review_mark.py status <folder>` to see why, and
#      send the folder through the review lane; `review_mark.py reviewed <folder>` promotes it.
# SIGNPOST: system/templates/skill-template/CONTRACT.md §5 (gate and reach); a change to the rule
#      goes to the person.
# UPDATED: 2027-01-01
# FAIL_POSTURE: open — watch-only: any internal error exits 0 and says so on stderr.
# REACH: fires only when the model calls the Skill tool. A typed /name does not pass PreToolUse.
# LOG: ~/.cache/lifehack/skill-stamp/log.jsonl (LIFEHACK_SKILL_STAMP_LOG overrides).
# ─────────────────────────────────────────────────────────────────────────────
HOOK_INPUT="$(cat 2>/dev/null)"
_HOOKDIR="$(cd "$_lhb_dir" 2>/dev/null && pwd)"
export HOOK_INPUT
export HOOK_REPO="${_HOOKDIR%/system/hooks}"

PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY' || echo "skill_stamp_watch: internal error, nothing checked (the skill runs as usual)" >&2
import datetime, json, os, signal, sys

repo = os.environ["HOOK_REPO"]
sys.path.insert(0, os.path.join(repo, "system", "parts"))
import review_mark

data = json.loads(os.environ.get("HOOK_INPUT") or "")
if data.get("tool_name") != "Skill":
    sys.exit(0)
skill = str((data.get("tool_input") or {}).get("skill") or "").strip().lstrip("/")
if not skill:
    sys.exit(0)
home = os.path.expanduser("~")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def plugin_skill_dirs(plugin):
    """Skill roots of the named plugin: this hook's own plugin first, then installed ones."""
    roots = [os.environ.get("CLAUDE_PLUGIN_ROOT"), repo]
    installed = load(os.path.join(home, ".claude", "plugins", "installed_plugins.json")).get("plugins", {})
    for key, entries in installed.items():
        if key.split("@")[0] == plugin:
            roots += [e.get("installPath") for e in entries]
    for root in filter(None, roots):
        manifest = load(os.path.join(root, ".claude-plugin", "plugin.json"))
        if manifest.get("name") != plugin:
            continue
        rel = manifest.get("skills") or "./skills"
        for r in rel if isinstance(rel, list) else [rel]:
            yield os.path.normpath(os.path.join(root, r))


def find_folder(name):
    cwd = data.get("cwd") or os.getcwd()
    candidates = []
    if ":" in name:
        prefix, leaf = name.rsplit(":", 1)
        # a plugin name, or a directory-scoped skill ("apps/web:deploy")
        candidates += [os.path.join(d, leaf) for d in plugin_skill_dirs(prefix)]
        candidates.append(os.path.join(cwd, prefix, ".claude", "skills", leaf))
    else:
        candidates.append(os.path.join(home, ".claude", "skills", name))
        d = os.path.abspath(cwd)
        while True:
            candidates.append(os.path.join(d, ".claude", "skills", name))
            if os.path.dirname(d) == d:
                break
            d = os.path.dirname(d)
    for c in candidates:
        if os.path.isfile(os.path.join(c, "SKILL.md")) or os.path.isfile(os.path.join(c, ".stamp.json")):
            return os.path.abspath(c)
    return None


def on_stamp_list(folder):
    try:
        with open(review_mark._stamp_list_path(), encoding="utf-8") as f:
            listed = {os.path.realpath(ln.rstrip("\n")) for ln in f if ln.strip()}
    except OSError:
        return False
    return os.path.realpath(folder) in listed


rec = {"time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "skill": skill, "folder": None, "stamped": False, "status": None, "would_refuse": False,
       "reason": "folder_not_found", "session": data.get("session_id")}
folder = find_folder(skill)
if folder:
    rec["folder"] = folder
    stamped = os.path.lexists(os.path.join(folder, ".stamp.json"))
    if not stamped and not on_stamp_list(folder):
        rec.update(status="unstamped", reason="examined_unstamped")
    else:
        def late(*_):
            raise TimeoutError("gate check over 20s")
        signal.signal(signal.SIGALRM, late)
        signal.alarm(20)
        try:
            gate = review_mark.gate_status(folder)
            rec.update(stamped=gate["stamped"], status=gate["status"],
                       would_refuse=gate["would_refuse"], reason=gate["reason"])
        except Exception as e:
            rec.update(stamped=stamped, reason="gate_error: %s" % e)
        finally:
            signal.alarm(0)

log = os.environ.get("LIFEHACK_SKILL_STAMP_LOG") or os.path.join(home, ".cache", "lifehack", "skill-stamp", "log.jsonl")
try:
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
except OSError as e:
    print("skill_stamp_watch: log not written: %s" % e, file=sys.stderr)

if rec["would_refuse"]:
    msg = ("SKILL REVIEW MARK (watch only, nothing is blocked): '%s' would be refused: %s. Folder: %s. "
           "Tell the person in one line; to check: python3 system/parts/review_mark.py status <folder>. "
           "Rule: system/templates/skill-template/CONTRACT.md section 5."
           % (skill, str(rec["reason"])[:160], folder))
    print(msg, file=sys.stderr)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}))
PY
exit 0
