"""STUB parts: shared plumbing for the stand-ins of parts built later. Nothing here judges anything."""
import argparse
import os
import signal
import sys

TIME_LIMIT = 30


def fail(why, instead, spec):
    print(f"FAIL: {why}. Do instead: {instead}. Spec: SK1 {spec}.", file=sys.stderr)
    sys.exit(2)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        fail(f"wrong command ({message})", "run it with --help and pass what it asks for", "1.4")


def start(description, spec, answers=False):
    """Set the time limit, read the command and return the arguments with --design checked."""
    signal.alarm(TIME_LIMIT)
    ap = Parser(description=description)
    ap.add_argument("--design", required=True)
    if answers:
        ap.add_argument("--answers", required=True)
    args = ap.parse_args()
    if not os.path.isdir(args.design):
        fail(f"{args.design} is not a folder", "pass the design folder", spec)
    return args


def read(path, spec):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError) as err:
        fail(f"{path} cannot be read ({type(err).__name__})", "write that file first", spec)


def stub(folder, name, text):
    path = os.path.join(folder, name)
    with open(path + ".part", "w", encoding="utf-8") as fh:
        fh.write("STUB\n" + text.rstrip("\n") + "\n")
    os.replace(path + ".part", path)
    print(f"STUB wrote {name}")
