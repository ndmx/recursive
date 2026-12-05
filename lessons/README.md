# Lessons

Start with [Lesson 1: state and rules](01_state_and_rules.ipynb). Predict each result before running its cell.

The simulator in [mini_world.py](mini_world.py) is standard Python only:

```sh
uv run python -m lessons.mini_world
uv run python -m unittest discover -s tests -p 'test_mini_world.py' -v
```

This lesson survived the AutoResearch → Recursive transfer because verified state machines teach more than opaque LM runs. See `docs/LESSONS.md`.
