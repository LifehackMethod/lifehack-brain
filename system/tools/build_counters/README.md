# build_counters: raw recording of build events (scope G9)

Success criterion 6 (builds get cheaper per release while quality holds) needs raw numbers first. This records
them and computes no trend.

## Where the records are

`<notes folder>/state/skill-builds/build-events.jsonl` by default, one JSON line per event. The setting
`LIFEHACK_BUILD_COUNTERS=<file>` moves it.
Local path note [machine guess]: no data-layout row exists yet; it is on the canon-update list.

## Use

    python3 record.py add --json '{...}'      # or the object on stdin
    python3 record.py summary                 # per-skill raw totals
    python3 -m unittest tests/test_record.py

`--out FILE` or `--notes DIR` override the location.

## The one call other pieces make

```python
sys.path.insert(0, '<plugin>/system/tools/build_counters')   # or load record.py by path
import record
record.log_event(skill, event, **fields)     # -> the stored row, or None (one warning on stderr; never raises)
```

Give what you know; the rest is null and the three tags default to `unreleased` / `unassigned`. Fields are the
table below, plus `out=` or `notes=` to place the file. `record.release_of(folder)` is the folder's release in
x.y.z form. From a shell or a model-run step (a fix):

    python3 record.py log --skill S --event fix --review-id R --wall-time-s 40 [--his-minutes 3] [--tokens-output N]

| who | event | what it gives |
|---|---|---|
| drafting engine, converter | `draft` | `builder_release`, `steps_drafted`, `wall_time_s`, `tokens` if known |
| `/autoplan` (at landing) | `plan` | `review_id` of the input's review, `wall_time_s`, `steps_drafted`, `decisions_asked`, `tokens` if known |
| a builder fixing findings | `fix` | `review_id` of the review being answered, `wall_time_s`, `his_minutes` |
| review lane (automatic, at `record_review.py`) | `prepare`, `merge`, `review` | one shared `review_id` |

Wired today: the converter, the review lane and `/autoplan`. No fix step exists in code yet, so a fix is counted only when its
builder calls this. `LIFEHACK_BUILD_COUNTERS=<file>` moves the events file (tests use it); `off` stops `log_event`.

## The record

Every field is required; `null` means not known. Code adds `recorded_at`.

| field | value |
|---|---|
| `skill` | kebab-case name |
| `event` | `draft`, `prepare`, `merge`, `review`, `plan`, `fix`, `real_use` |
| `builder_release` | `x.y.z` or `unreleased` |
| `skill_kind` | `new`, `known` (from the review lane's rule sheet), `unassigned` [machine guess] |
| `review_lane` | `full`, `difference`, `unassigned` [machine guess] |
| `review_id` | the review's id or null; required on `review` |
| `tokens` | `{input, output, cache}` or null; `cache` is cache write plus cache read [machine guess] |
| `wall_time_s` | seconds or null |
| `his_minutes` | `{value, source: entered or measured}` or null |
| `steps_drafted`, `decisions_asked` | whole number or null |
| `review_findings` | `{high, other, examined}` on `review`, otherwise null |
| `real_use_faults` | `{count, observed}` on `real_use`, otherwise null |

- The review's model cost is not recorded here. `review_lane/record_cost.py` holds it, so `tokens` and `wall_time_s`
  are null on a `review` event; join on `review_id`. `prepare` and `merge` are the lane's code steps: their own
  seconds, zero tokens.
- `observed: false` means nobody watched the use. Its zero is kept apart from a watched zero, and it cannot carry
  a fault count.
- `examined` is the count of things the review checked; for the review lane, its rule-sheet lines [machine guess].
- A rejected record is named (`REJECTED <name>: <detail>`), exits 1, and nothing is written.
- The converter's model step reports no token count, so its `tokens` is null when the model was asked.
- The anti-gaming checks wait for a second like skill.
