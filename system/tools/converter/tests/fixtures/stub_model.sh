#!/usr/bin/env bash
# TEST-ONLY model stub for model.lib.sh (LIFEHACK_MODEL_STUB): <model-id> <prompt-file> <out-file>.
# Answers every ITEM by a fixed rule, including one value outside the allowed set, so the test can
# prove code throws bad answers away.
python3 - "$2" "$3" <<'PY'
import re, sys
items = re.findall(r"^ITEM (\S+)$", open(sys.argv[1]).read(), re.M)
ans = {"K1": "BANANA", "K2": "HIS STOP", "M2": "alone"}
with open(sys.argv[2], "w") as f:
    for i in items:
        f.write(f"ANSWER {i} = {ans.get(i, 'decisions.md' if i.startswith('B') else 'could not map')}\n")
    f.write("CONVERTER-ANSWERS-END\n")
PY
