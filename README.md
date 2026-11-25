# Context Collapse

**Where do small models actually lose track?**

Most long-context benchmarks report a single retrieval score. Context Collapse measures **which kinds of information degrade first** as context grows.

Controlled probe facts are planted in documents under seven conditions—position, repetition, contradiction, near-miss distractors, and topic-similar noise—then scored with exact-match retrieval at **1K → 2K → 4K → 8K → 16K** tokens. The output is a **collapse profile**: a condition × length heatmap and an ordered ranking of which fact types fail first.

<p align="center">
  <img src="results/llama3.2-1b.png" alt="Context Collapse heatmap for Llama 3.2 1B" width="720" />
</p>
<p align="center"><em><code>llama3.2:1b</code> — near_miss collapses at 8K</em></p>

<p align="center">
  <img src="results/llama3.2-3b.png" alt="Context Collapse heatmap for Llama 3.2 3B" width="720" />
</p>
<p align="center"><em><code>llama3.2:3b</code> — near_miss collapses earlier at 4K</em></p>

## Sample results: Llama 3.2

Plain retrieval holds through 16K on both sizes. Confusion does not. Closed-book leak rate: **0.00** on both runs.

### Accuracy @ 16K

| Condition | 1B | 3B |
|-----------|----|----|
| early / middle / late / repeated / distractor_heavy | 0.95–1.00 | **1.00** |
| contradiction | 0.30 | 0.30 |
| near_miss | 0.10 | 0.10 |

### Collapse order

| Model | Dies first | Notes |
|-------|------------|-------|
| [`llama3.2:1b`](results/llama3.2-1b.md) | `near_miss` @ **8K** | Position/repetition stay strong; contradiction chronically weak |
| [`llama3.2:3b`](results/llama3.2-3b.md) | `near_miss` @ **4K** | Perfect position retrieval; contradiction ~coin-flip until 16K drops to 0.30 |

Scaling 1B → 3B does not fix lookalike confusion or correction-following—it mainly cleans up already-strong position retrieval.

## Install

```bash
pip install -e .
```

Requires Python 3.10+.

## Quickstart

```bash
# Ollama (default)
contextcollapse run --backend ollama --model llama3.2:1b

# OpenAI-compatible API
contextcollapse run --backend openai --model gpt-4o-mini \
  --base-url https://api.openai.com/v1 --api-key "$OPENAI_API_KEY"

# Anthropic Claude
contextcollapse run --backend claude --model claude-sonnet-4-5 \
  --api-key "$ANTHROPIC_API_KEY"
```

Each run writes:

| File | Contents |
|------|----------|
| `results/<model>.json` | Full trial log and metrics |
| `results/<model>.md` | Collapse profile summary |
| `results/<model>.png` | Condition × length heatmap |

```bash
contextcollapse report --input results/llama3.2-1b.json
contextcollapse compare --a results/model-a.json --b results/model-b.json
```

Default grid: lengths `1024,2048,4096,8192,16384`, 20 trials per cell, seed `42`. Optional stretch length: `32768`.

## Conditions

| Condition | Description |
|-----------|-------------|
| `early` | Probe fact near the start of the document |
| `middle` | Probe fact near the center |
| `late` | Probe fact near the end |
| `repeated` | Same fact stated three times at spaced positions |
| `contradiction` | Original fact, then a later explicit correction; the corrected value is gold |
| `near_miss` | Correct fact plus the same attribute for similarly named entities |
| `distractor_heavy` | Correct fact buried in topic-similar filler |

## Metrics

- **Accuracy** — normalized exact-match per condition and length (no LLM-as-judge)
- **Collapse length** — smallest length where accuracy falls below half the shortest-length baseline
- **Collapse order** — conditions ranked by collapse length (degrades first → last)
- **Contradiction labels** — `corrected`, `original`, `both`, `conflict_acknowledged`, or `neither`
- **Closed-book leak rate** — probes answered correctly with no document (should be ~0)

## Data integrity

Every condition has exactly one unambiguous gold answer.

- **Synthetic entities** — 60 fictional probes so answers cannot come from pretraining alone
- **Closed-book control** — each run asks probe questions without a document and reports leak rate
- **Validated probe set** — tests enforce single-occurrence answers, no question leakage, distinguishable lookalikes, and no cross-probe entity collisions
- **Clean filler** — procedurally generated, digit-free, free of probe entities
- **Boundary-aware scoring** — `5` ≠ `15`, `18.5` ≠ `118.5`; hedging across gold and lookalike/original values scores incorrect

## Design notes

Needle-in-a-haystack tests whether a model can retrieve *a* fact. Context Collapse targets **degradation shape**: position bias, repetition protection, contradiction handling, and distraction. Token budgets use `tiktoken` (`cl100k_base`) so length axes stay comparable across backends.

Supported runners: **Ollama**, **OpenAI-compatible** endpoints, and **Anthropic Claude**.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to submit a model’s collapse profile under the standard grid.

## License

MIT
