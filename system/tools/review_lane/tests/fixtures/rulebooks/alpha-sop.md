# Alpha SOP

## Runner
Every carded skill starts through `stage_runner.py` and its card.json.
A stage with a forbid check calls forbidden_content.py on its output.

## Reading
Outside files are read through safe_read.py, never raw.
This line names nothing the skill uses.
