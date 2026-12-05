# Structure

```text
README.md                 Entry for humans
AGENTS.md                 Entry for coding sessions
program.md                Experiment discipline
docs/
  LESSONS.md              Durable transfer brief from AutoResearch
  RESUME.md               Current stopping point
  PROJECT.md              Append-only Recursive chronology
  GUIDE.md                Commands
  STRUCTURE.md            This map
  records/                Pinned JSON evidence (slim summaries + key pins)
lessons/
  mini_world.py           Ground-truth simulator
  01_state_and_rules.ipynb
src/recursive/            Transferred tracker architecture (reference)
scripts/                  Bounded runners (add as work starts)
tests/                    Contracts for lessons and future modules
experiments/              Named configs only
examples/                 Small demos
data/                     Local corpora (gitignored)
runs/                     Immutable snapshots (gitignored)
```

## Ownership rules

| Work | Place |
| --- | --- |
| New lessons | `lessons/`, numbered notebooks |
| Simulator changes | `lessons/mini_world.py` + tests |
| Tracker evolution | `src/recursive/` with protocols in `docs/` |
| Result pins | small JSON in `docs/records/` |
| Full training dumps | `runs/` (ignored), never rewrite |

AutoResearch keeps the long chronology and heavy artifacts. Do not copy them here.
