#!/bin/bash
# test_doc_read_gate.sh — ingest_gate_enforce.sh clause (f2): a shared document's CONTENT may not reach context raw.
# Content reads deny (exit 2) and name the safe command; metadata, list, write and safe-reader calls pass (exit 0).
# Run: bash system/hooks/tests/test_doc_read_gate.sh   (exit 0 = all pass)
HOOKDIR="$(cd "$(dirname "$0")/.." && pwd)"
HOOK="$HOOKDIR/ingest_gate_enforce.sh"
[ -f "$HOOK" ] || { echo "CANNOT RUN: no hook at $HOOK"; exit 1; }
pass=0; fail=0
TMP="$(mktemp -d "${TMPDIR:-/tmp}/docgate.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT

check() { # label, expected rc, command
  python3 -c "import json,sys; print(json.dumps(dict(tool_name='Bash', tool_input=dict(command=sys.argv[1]))))" "$3" \
    | bash "$HOOK" >/dev/null 2>"$TMP/err"; rc=$?
  if [ "$rc" != "$2" ]; then fail=$((fail+1)); echo "  FAIL [$1]: expected $2 got $rc"; return; fi
  if [ "$2" = 2 ] && ! python3 -c "import json,sys; d=json.load(open(sys.argv[1])); assert 'safe_' in d['reason']" "$TMP/err" 2>/dev/null; then
    fail=$((fail+1)); echo "  FAIL [$1]: the deny is not valid JSON naming a safe reader"; return; fi
  pass=$((pass+1))
}

echo "-- content reads (deny) --"
check "docs get"             2 "gws docs documents get --params '{\"documentId\":\"x\"}'"
check "docs get, full path"  2 "/opt/homebrew/bin/gws docs documents get --params '{\"documentId\":\"x\"}' 2>/dev/null"
check "docs get, leading flag" 2 "gws --format json docs documents get --params '{\"documentId\":\"x\"}'"
check "docs get, piped"      2 "gws docs documents get --params '{\"documentId\":\"x\"}' | jq .body"
check "docs get, body field" 2 "gws docs documents get --params '{\"documentId\":\"x\",\"fields\":\"title,body\"}'"
check "docs get after cd"    2 "cd /tmp && ID=x gws docs documents get --params \"{\\\"documentId\\\":\\\"x\\\"}\""
check "drive media"          2 "gws drive files get --params '{\"fileId\":\"x\",\"alt\":\"media\"}'"
check "drive media, params var" 2 "P='{\"fileId\":\"x\",\"alt\":\"media\"}'; gws drive files get --params \"\$P\""
check "drive media to file"  2 "gws drive files get --params '{\"fileId\":\"x\",\"alt\":\"media\"}' > /tmp/a.txt"
check "drive get -o"         2 "gws drive files get --params '{\"fileId\":\"x\"}' -o a.txt"
check "drive revision media" 2 "gws drive revisions get --params '{\"fileId\":\"x\",\"revisionId\":\"1\",\"alt\":\"media\"}'"
check "slides get"           2 "gws slides presentations get --params '{\"presentationId\":\"x\"}'"
check "slides page get"      2 "gws slides presentations pages get --params '{\"presentationId\":\"x\",\"pageObjectId\":\"p\"}'"
check "sheet grid data"      2 "gws sheets spreadsheets get --params '{\"spreadsheetId\":\"x\",\"includeGridData\":true}'"
check "sheet cell fields"    2 "gws sheets spreadsheets get --params '{\"spreadsheetId\":\"x\",\"fields\":\"sheets.data.rowData\"}'"
check "sheet +read"          2 "gws sheets +read --spreadsheet x --range A1"
check "drive export raw"     2 "gws drive files export --params '{\"fileId\":\"x\",\"mimeType\":\"text/plain\"}'"

echo "-- metadata, list, write and safe calls (allow) --"
check "docs title only"      0 "gws docs documents get --params '{\"documentId\":\"x\",\"fields\":\"documentId,title,revisionId\"}'"
check "drive metadata"       0 "gws drive files get --params '{\"fileId\":\"x\",\"fields\":\"id,name,mimeType\"}'"
check "drive list"           0 "gws drive files list --params '{\"pageSize\":10}'"
check "sheet metadata"       0 "gws sheets spreadsheets get --params '{\"spreadsheetId\":\"x\"}'"
check "sheet tab list"       0 "gws sheets spreadsheets get --params '{\"spreadsheetId\":\"x\",\"fields\":\"sheets.properties\"}'"
check "docs write"           0 "gws docs documents batchUpdate --params '{\"documentId\":\"x\"}' --json '{\"requests\":[]}'"
check "docs create"          0 "gws docs documents create --json '{\"title\":\"get\"}'"
check "safe docs"            0 "python3 system/tools/safe_gdoc.py docs documents get --params '{\"documentId\":\"x\"}'"
check "safe media, full path" 0 "python3 /x/system/tools/safe_gdoc.py drive files get --params '{\"fileId\":\"x\",\"alt\":\"media\"}' | head -40"
check "safe export"          0 "python3 system/tools/safe_gdoc.py drive files export --params '{\"fileId\":\"x\"}'"
check "safe after cd"        0 "cd /tmp && python3 /x/system/tools/safe_gdoc.py slides presentations get --params '{}'"
check "capture then safe_read" 0 "gws docs documents get --params '{\"documentId\":\"x\"}' > /tmp/d.txt && python3 system/tools/safe_read.py /tmp/d.txt"
check "a mention, not a read" 0 "git commit -m 'gate docs documents get behind safe_gdoc'"
check "grep for the words"   0 "grep -rn 'gws docs documents get' system/"
check "heredoc prose"        0 "$(printf "cat > /tmp/n.md <<'EOF'\nrun gws docs documents get to read\nEOF")"

echo ""
echo "RESULT: $pass passed, $fail failed."
[ "$fail" = 0 ] || exit 1
