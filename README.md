# Recursive

Intelligence that **recurses on verified state** — simulator, entity memory, host tools, and checked answers — instead of hoping a language model becomes the world.

Recursive is the NAT/V3 lab’s research track that inherits what AutoResearch proved and rejected. AutoResearch (`autoresearch-macos`) remains the historical experiment archive. This repo is the clean continuation.

## Hard-won baselines

| Track | Result | Decision |
| --- | --- | --- |
| Reconstructed LM, 5-minute budget | BPB **1.48953** (seed 42) | Pin as protocol baseline |
| Matrix LR 0.020 vs 0.025 | Exploratory win, confirmation fail | **Keep 0.025** |
| Mini-world GPT specialist | **55.5%** overall; long stories **14%** | Failed reliability target |
| Typed entity tracker | **562→626 params**, 100% in-scope | Keep as architecture |
| Direct-events grammar | Accepted controlled path | Keep; not open NL |
| Learned tool routers / concise adapters / project-memory acceptance | Mixed or failed | Do not promote |

Details and citations live in [docs/LESSONS.md](docs/LESSONS.md) and [docs/records/](docs/records/).

## Start here

1. [docs/LESSONS.md](docs/LESSONS.md) — what we learned and will not re-learn the hard way  
2. [docs/RESUME.md](docs/RESUME.md) — current stopping point and next task  
3. [program.md](program.md) — experiment discipline  
4. [lessons/](lessons/) — miniature-world CS lesson  

```sh
uv sync
uv run python -m lessons.mini_world
uv run python -m unittest discover -s tests -p 'test_*.py' -v
```

## Desktop app

Handy-style research runner for macOS / Windows / Linux:

```sh
uv sync --extra desktop
uv run recursive-app
```

Point it at a project directory, run presets or a custom command, keep every attempt in local app data, and optionally note an external AI harness as the driver. Tag `recursive-v*` releases build installers via GitHub Actions.

## What this is / isn’t

- **Is:** a research lab for recursive state, tools, and measurable specialists under Native Systems (NAT/V3).  
- **Isn’t:** a dump of old `runs/`, a BPB hyperparameter swarm, or a rename sticker on AutoResearch.

## Provenance

Derived from [ndmx/autoresearch-macos](https://github.com/ndmx/autoresearch-macos), itself a Mac fork of Karpathy’s autoresearch line. Dataset licenses and access conditions remain separate from this repo’s code.
