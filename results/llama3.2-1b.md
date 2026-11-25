# Collapse Profile: `llama3.2:1b`

- Backend: `ollama`
- Seed: `42`
- Trials per cell: `20`
- Total trials: `700`

## Collapse order

_Dies first → dies last (or never within tested lengths)._

1. **near_miss** — 8192 tokens
2. **contradiction** — no collapse
3. **distractor_heavy** — no collapse
4. **early** — no collapse
5. **late** — no collapse
6. **middle** — no collapse
7. **repeated** — no collapse

## Accuracy grid

| condition | 1024 | 2048 | 4096 | 8192 | 16384 |
| --- | --- | --- | --- | --- | --- |
| early | 1.00 | 1.00 | 1.00 | 0.90 | 1.00 |
| middle | 1.00 | 0.95 | 1.00 | 0.90 | 0.95 |
| late | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 |
| repeated | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| contradiction | 0.30 | 0.75 | 0.80 | 0.45 | 0.30 |
| near_miss | 0.35 | 0.40 | 0.40 | 0.05 | 0.10 |
| distractor_heavy | 1.00 | 1.00 | 1.00 | 0.95 | 1.00 |

## Contradiction labels

- `corrected`: 52
- `neither`: 1
- `original`: 47

## Closed-book control

Probe questions asked with no document: 0/60 answered correctly (leak rate 0.00).

## How to read this

Context Collapse measures which *kinds* of facts degrade first as context grows,
not just overall long-context accuracy.
