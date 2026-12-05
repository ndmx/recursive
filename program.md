# Recursive experiment discipline

Read `docs/RESUME.md` for the active task and `docs/LESSONS.md` before inventing a new direction.

## Current decision

Recursive is seeded from AutoResearch learnings. Runnable core today: miniature-world lesson + tests, and transferred tracker modules under `src/recursive/` as reference architecture. No new training campaign is authorized by the transfer alone.

## Before an experiment

1. State the concept, hypothesis, single primary change, metric, budget, and acceptance/disconfirm rule.
2. Name which prior lesson this extends or overturns.
3. Give the user a chance to predict.
4. Prefer smoke → pilot → confirmation seeds over long sweeps.

## Evidence rules

- Change one primary factor in controlled comparisons; label exploratory work.
- Promote only after confirmation seeds; exploratory selection seeds do not count.
- Score task answers / trajectories / citations — not LM loss alone for specialists.
- Keep reserved tests sealed until after selection.
- Preserve immutable snapshots; never edit completed runs.
- Distinguish simulator answers, model generations, hypotheses, and measured gains.
- Prefer explicit host interfaces over autonomous routers until evidence says otherwise.

## After an experiment

Write a short result note, pin a small JSON under `docs/records/`, update `docs/RESUME.md`, and append `docs/PROJECT.md`. Do not swap defaults or launch the next candidate automatically.
