#!/usr/bin/env python3
"""doc_read_check.py -- does this Bash command pull a document's CONTENT through raw gws?

Used by ingest_gate_enforce.sh, clause (f2). Command on stdin. Exit 7 = it does (stdout: the route, "doc" or
"sheet-values"), exit 0 = it does not. Reads real gws invocations only, through the parser the gws guards share
(gws_guard.gws_segments), so a commit message or a grep that mentions the words is not a read.

Content reads: docs documents get, slides presentations (pages) get, sheets spreadsheets get asking for cell data,
sheets +read, drive files|revisions get for content (alt=media, or an output file). Metadata and listing calls pass.
`drive files export` has its own older arm in the gate.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gws_guard import gws_segments  # noqa: E402

_FLAGS_WITH_VALUE = ("--params", "--json", "--format", "--sanitize", "-o", "--output", "--page-limit", "--page-delay")
_ALT_MEDIA = re.compile(r"""alt\\*["']?\s*[:=]\s*\\*["']?media""")
_META_FIELDS = {"documentid", "presentationid", "title", "revisionid"}
_CELL_DATA = re.compile(r"includeGridData\\*[\"']?\s*:\s*true|rowData|effectiveValue|formattedValue|userEnteredValue|sheets[./(]data")
_SAFE_READER = re.compile(r"safe_(read|docx|pdf|xlsx|csv)\.py")
_TO_FILE = re.compile(r"(^|[^0-9&>])1?>{1,2}\s*[^&\s>]|\s(-o|--output)[\s=]")


def _words(tokens):
    """The resource words after the binary: leading flags and their values skipped, stops at the next flag."""
    out, skip = [], False
    for t in tokens[1:]:
        t = t.strip("\"'")
        if skip:
            skip = False
        elif t.startswith("-"):
            if out:
                break
            skip = t in _FLAGS_WITH_VALUE
        elif re.match(r"^\+?[A-Za-z][A-Za-z.]*$", t):
            out.extend(t.split("."))
        else:
            break
    return out


def _metadata_only(seg):
    m = re.search(r"""fields\\*["']?\s*:\s*\\*["']([^"'\\]*)""", seg)
    return bool(m) and all(f.strip().lower() in _META_FIELDS for f in m.group(1).split(","))


def route(cmd):
    for tokens in gws_segments(cmd):
        w = _words(tokens)
        seg = " ".join(tokens)
        if w[:3] in (["docs", "documents", "get"], ["slides", "presentations", "get"]) \
                or w[:4] == ["slides", "presentations", "pages", "get"]:
            if not _metadata_only(seg):
                return "doc"
        elif w[:3] == ["sheets", "spreadsheets", "get"] and _CELL_DATA.search(cmd):
            return "doc"
        elif w[:2] == ["sheets", "+read"]:
            return "sheet-values"
        elif w[:3] in (["drive", "files", "get"], ["drive", "revisions", "get"]):
            if _ALT_MEDIA.search(cmd) or re.search(r"(^|\s)(-o|--output)([\s=]|$)", seg):
                return "doc"
    return ""


def main():
    cmd = sys.stdin.read()
    # Capture to a file, then read that through a safe reader: the older sanctioned shape, still allowed.
    if _SAFE_READER.search(cmd) and _TO_FILE.search(cmd):
        return 0
    found = route(cmd)
    if found:
        print(found)
        return 7
    return 0


if __name__ == "__main__":
    sys.exit(main())
