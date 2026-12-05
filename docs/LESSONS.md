# Lessons transferred from AutoResearch

This is the durable brief. Chronology stays in AutoResearch’s `docs/PROJECT.md`. Recursive starts from these conclusions.

## Thesis

Verified state and host tools beat hopeful end-to-end neural learning. Put relational structure in a simulator and tiny typed memories; let models fill only bounded, validated gaps.

## What worked

1. **Deterministic world simulator** (`lessons/mini_world.py`) as ground truth for labels and teaching.
2. **Typed entity trackers** (~562–626 params) with names as references, not features — 100% on in-scope suites, including drop and multi-object extensions.
3. **Rejection-only validation** — illegal events fail loudly; no silent repair.
4. **Frozen protocols + paired confirmation seeds** before promoting any training change.
5. **Immutable run snapshots** with source, config, data hashes, metrics, checkpoints.
6. **Direct-events controlled grammar** as an accepted narrow extraction path.
7. **Explicit caller/host modes** as useful opt-ins when autonomous routing fails.
8. **Intact-record corpora** when coherence matters (blank-line fragment packing destroys Q/A adjacency).

## What failed or misled

1. **Single-seed “wins”** — MATRIX_LR 0.020 looked better on seed 42, then failed confirmation (mean slightly worse). Keep **0.025**.
2. **Answer-only mini-world LM** — 55.5% overall; long stories 14%; length/distractor fragile.
3. **Deeper / contrastive GPT retries** — training fit ≠ rule transfer.
4. **Learned tool routers and combined adapters** — format gains with clarification/preservation regressions.
5. **Copying LoRAs on trackers** — narrow fixes that broke objectives/prose.
6. **Concise / stop-early reasoning adapters** — huge token cuts, worse or flat quality.
7. **Project-memory acceptance** — helped some exact queries; knowledge-cutoff/clarify gates failed.
8. **Treating mixed-v2 BPB 1.19 as better than 1.49** — different protocol, not a win.
9. **Unrecovered historical BPB ~0.65 claims** — not acceptance targets.

## Operating rules (non-negotiable)

- Understand → predict → build → measure → explain.
- Freeze hypothesis, one primary factor, metric, budget, and acceptance rule before results.
- Promote only after confirmation seeds; the exploratory seed that selected a candidate does not count.
- LM loss ≠ task success. Score exact answers and report regressions.
- Keep reserved tests sealed until after selection.
- Never edit completed runs. Preserve failed attempts.
- Prefer explicit interfaces over autonomous routers until a protocol beats the evidence above.
- MPS: report live tensors and driver allocation separately; clear caches at phase boundaries.

## Evidence pins

| Record | Role |
| --- | --- |
| `records/configured-baseline-run.json` | BPB 1.48953 baseline |
| `records/paired-seed-comparison.json` | LR confirmation reject |
| `records/corpus-recipe.json` | Reconstructed corpus recipe |
| `records/mini-world-first-training-summary.json` | Specialist failure |
| `records/entity-tracker-result-summary.json` | Tracker success |
| `records/drop-tracker-result-summary.json` | Drop extension |
| `records/multi-object-result.json` | Multi-object extension |
| `records/direct-events-results.json` | Accepted grammar path |
| `records/explicit-modes-results.json` | Opt-in modes |
| `records/combined-tools-results.json` | Router reject |
| `records/tool-learning-results-summary.json` | Tool-LoRA reject |

## North star

Build systems that recurse on verified state. Promote nothing that fails paired confirmation or preservation.
