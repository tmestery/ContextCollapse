# Context Collapse

Benchmark for measuring **how** small language models lose information as context grows—not only whether they can retrieve a single planted fact.

Context Collapse embeds controlled probe facts in long documents under seven conditions (position, repetition, contradiction, near-miss distractors, and topic-similar noise), then evaluates exact-match retrieval at **1K, 2K, 4K, 8K, and 16K** tokens. Results are reported as a **collapse profile**: per-condition accuracy across lengths, plus an ordered ranking of which information types degrade first.

## Install

```bash
pip install -e .
```

Requires Python 3.10+.

## Usage

```bash
# Ollama (default)
contextcollapse run --backend ollama --model qwen2.5:3b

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

### Options

```bash
contextcollapse run --model qwen2.5:3b
contextcollapse run --model qwen2.5:7b --lengths 1024,2048,4096,8192,16384,32768
contextcollapse report --input results/qwen2.5-3b.json
contextcollapse compare --a results/model-a.json --b results/model-b.json
```

Default evaluation grid: lengths `1024,2048,4096,8192,16384`, 20 trials per condition × length, seed `42`.

## Conditions

| Condition | Description |
|-----------|-------------|
| `early` | Probe fact near the start of the document |
| `middle` | Probe fact near the center |
| `late` | Probe fact near the end |
| `repeated` | Same fact stated three times at spaced positions |
| `contradiction` | Two conflicting values for the same attribute |
| `near_miss` | Correct fact plus semantically similar incorrect facts |
| `distractor_heavy` | Correct fact buried in topic-similar filler |

Probe facts use synthetic entities so answers cannot be recovered from pretraining memorization alone.

## Metrics

- **Accuracy** — normalized exact-match per condition and length (no LLM-as-judge)
- **Collapse length** — smallest tested length where accuracy falls below half of the shortest-length baseline
- **Collapse order** — conditions ranked by collapse length (degrades first → last)
- **Contradiction labels** — which conflicting value was preferred (`first`, `second`, `both`, `conflict_acknowledged`, `neither`)

## Design notes

Retrieval-only needle tests mainly measure whether a fact can be found. Context Collapse targets **degradation shape** under realistic failure modes: position bias, repetition effects, contradiction handling, and distraction. Token budgets are counted with `tiktoken` (`cl100k_base`) so length axes stay comparable across backends.

Supported runners: **Ollama**, **OpenAI-compatible** endpoints, and **Anthropic Claude**.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the standard evaluation grid and how to submit model results.

## License

MIT
