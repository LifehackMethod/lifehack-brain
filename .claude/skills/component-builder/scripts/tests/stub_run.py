#!/usr/bin/env python3
"""STUB design run: writes the files a bite, meal or redraft run returns, from the fixture family.

    python3 stub_run.py --design DIR --run bite|meal|redraft
        --outcome page-ready|unfinished|could-not-decide|redrafted [--resume PHASE] [--recipe DIR]

Nothing is drafted or reviewed. Each run has its own folder, DIR/runs/<run>-<n>/, and every file in
it starts with the line STUB. DIR also gets component.md and specs/<part>.md, written only when
missing. The tier and agent type of every launch role are read through recipe.py and written to
run-roles.json (in the run folder, with the latest copy in DIR), so a swapped recipe shows with no
code change. --resume goes on, in the same folder, with the latest run of that kind that ended
unfinished or could-not-decide.

Prints one JSON line: {"outcome": ..., "run": <folder name>, "resumed_from": <phase or null>}.
Exit 0 done, 2 unusable input.
"""
import argparse
import json
import os
import re
import signal
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import recipe  # noqa: E402

FAMILY = os.path.join(HERE, "fixtures", "family")
RUNS = ("bite", "meal", "redraft")
OUTCOMES = ("page-ready", "unfinished", "could-not-decide", "redrafted")
PHASES = ("opening", "slice", "slice-check", "rest", "reads", "shake", "review", "close")
MEAL_ONLY = ("shake",)
STOPPED = ("unfinished", "could-not-decide")
STOP_PHASE = "rest"
TIME_LIMIT = 30


def fail(why, instead, spec):
    print(f"FAIL: {why}. Do instead: {instead}. Spec: SK1 {spec}.", file=sys.stderr)
    sys.exit(2)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        fail(f"wrong command ({message})",
             "python3 stub_run.py --design DIR --run bite|meal|redraft --outcome "
             + "|".join(OUTCOMES), "3.1")


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError) as err:
        fail(f"{path} cannot be read ({type(err).__name__})", "restore the file", "3.1")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".part"
    with open(temp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(temp, path)


def stub(path, text):
    write(path, "STUB\n" + text.rstrip("\n") + "\n")


def run_folders(design, run):
    """Existing folders of one run kind, oldest first, as (number, path)."""
    root = os.path.join(design, "runs")
    names = os.listdir(root) if os.path.isdir(root) else []
    found = [(int(m.group(1)), os.path.join(root, name)) for name in names
             for m in [re.fullmatch(re.escape(run) + r"-([0-9]+)", name)] if m]
    return sorted(found)


def phases_of(run):
    return [p for p in PHASES if run == "meal" or p not in MEAL_ONLY]


def resume_point(design, run, asked):
    """Return (run folder, phase name) for --resume, or refuse."""
    order = phases_of(run)
    phase = PHASES[int(asked) - 1] if asked.isdigit() and 1 <= int(asked) <= len(PHASES) else asked
    if phase not in order:
        fail(f"'{asked}' is not a phase of a {run} run", "name one of " + ", ".join(order), "4.4")
    folders = run_folders(design, run)
    if not folders:
        fail(f"there is no {run} run to go on from", "start one without --resume", "4.4")
    folder = folders[-1][1]
    try:
        state = json.loads(read(os.path.join(folder, "progress", "state.json")))
        ended, reached = state["outcome"], state["reached"]
        next_index = order.index(reached) + 1
    except (ValueError, KeyError, TypeError):
        fail(f"the progress file of {os.path.basename(folder)} is not readable", "redo this run", "4.4")
    if ended not in STOPPED:
        fail(f"{os.path.basename(folder)} ended {ended}, so there is nothing to go on from",
             "redo this run instead", "4.4")
    if order.index(phase) > next_index:
        fail(f"phase '{phase}' is past the phase reached ('{reached}')",
             f"resume at '{order[min(next_index, len(order) - 1)]}' or earlier", "4.4")
    return folder, phase


def main(argv):
    signal.alarm(TIME_LIMIT)
    ap = Parser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--run", required=True, choices=RUNS)
    ap.add_argument("--outcome", required=True, choices=OUTCOMES)
    ap.add_argument("--resume")
    ap.add_argument("--recipe")
    args = ap.parse_args(argv)
    design = os.path.abspath(args.design)
    if os.path.exists(design) and not os.path.isdir(design):
        fail(f"{design} is not a folder", "pass the design folder", "3.1")

    try:
        loaded = recipe.load(args.recipe)
    except recipe.RecipeError as err:
        fail(f"the recipe was refused ({str(err).rstrip('.')})", "fix the recipe folder", "3.1")

    resumed = None
    if args.resume:
        folder, resumed = resume_point(design, args.run, args.resume)
    else:
        folders = run_folders(design, args.run)
        number = folders[-1][0] + 1 if folders else 1
        folder = os.path.join(design, "runs", f"{args.run}-{number}")
    name = os.path.basename(folder)

    stopped = args.outcome in STOPPED
    order = phases_of(args.run)
    reached = STOP_PHASE if stopped else order[-1]
    if resumed and order.index(resumed) > order.index(reached):
        reached = resumed
    first = order.index(resumed) if resumed else 0
    for phase in order[first:order.index(reached) + 1]:
        note = f"phase: {phase}\nrun: {name}\nstatus: done"
        if stopped and phase == reached:
            note = f"phase: {phase}\nrun: {name}\nstopped: stub stop, planted by --outcome {args.outcome}"
        stub(os.path.join(folder, "progress", f"{phase}.md"), note)
    write(os.path.join(folder, "progress", "state.json"),
          json.dumps({"stub": "STUB", "outcome": args.outcome, "reached": reached}) + "\n")

    open_text = read(os.path.join(FAMILY, "open.md"))
    if stopped:
        open_text = open_text.rstrip("\n") + (
            "\nITEM OPEN-9 | LISTED | The run ended " + args.outcome
            + " before every piece was drafted and re-checked.\n")
    stub(os.path.join(folder, "open.md"), open_text)
    stub(os.path.join(folder, "register.md"), read(os.path.join(FAMILY, "register.md")))
    page = [f"outcome: {args.outcome}", f"run: {name}",
            "page-first-line: " + ("UNFINISHED" if stopped else "none"),
            f"phase-reached: {reached}", ""]
    page.append(read(os.path.join(FAMILY, "page-inputs.md")))
    stub(os.path.join(folder, "page-inputs.md"), "\n".join(page))
    if args.outcome == "redrafted":
        stub(os.path.join(folder, "recheck-final.md"),
             "CHECKED ASK-1 | PASS | stub: nothing was redrafted\nVERDICT PASS")

    parts = sorted(os.listdir(os.path.join(FAMILY, "specs")))
    for relative in ["component.md"] + [os.path.join("specs", part) for part in parts]:
        path = os.path.join(design, relative)
        if not os.path.exists(path):  # never undo seed copies already placed
            stub(path, read(os.path.join(FAMILY, relative)))

    roles = {"stub": "STUB", "run": name, "recipe_version": loaded["version"],
             "roles": {role: loaded["roles"][role] for role in recipe.ROLES}}
    text = json.dumps(roles, indent=2) + "\n"
    write(os.path.join(folder, "run-roles.json"), text)
    write(os.path.join(design, "run-roles.json"), text)

    print(json.dumps({"outcome": args.outcome, "run": name, "resumed_from": resumed}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
