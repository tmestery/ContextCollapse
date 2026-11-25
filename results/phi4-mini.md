# Collapse Profile: `phi4-mini`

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
| early | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| middle | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| late | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| repeated | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| contradiction | 0.90 | 0.85 | 0.95 | 0.95 | 0.95 |
| near_miss | 0.65 | 0.65 | 0.50 | 0.30 | 0.30 |
| distractor_heavy | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Contradiction labels

- `both`: 2
- `corrected`: 92
- `original`: 6

## Closed-book control

Probe questions asked with no document: 0/60 answered correctly (leak rate 0.00).

## How to read this

Context Collapse measures which *kinds* of facts degrade first as context grows,
not just overall long-context accuracy.
