# Guide

## Setup

```sh
cd /Users/ndmx0/Codehub/AI/recursive
uv sync
```

Requires Python ≥3.10. Torch is optional until tracker training resumes; the mini-world lesson needs only the standard library.

## Miniature world

```sh
uv run python -m lessons.mini_world
uv run python -m unittest discover -s tests -p 'test_mini_world.py' -v
```

Open `lessons/01_state_and_rules.ipynb` for the predict/run/explain lesson.

## Evidence

Pinned decisions live under `docs/records/`. Read `docs/LESSONS.md` before proposing a training change. Historical full dumps remain in `../autoresearch-macos/docs/records/` and `../autoresearch-macos/runs/`.

## Tracker modules

`src/recursive/` contains transferred entity / drop / multi-object tracker code from AutoResearch. Treat it as architecture reference until Recursive adds its own runners and package imports.

## Desktop runner

```sh
uv sync --extra desktop
uv run recursive-app
```

App data (settings + run history) lives under the platform Recursive folder. Use `--browser` to open the system browser instead of a native window.
