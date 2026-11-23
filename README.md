# Context Collapse

**Where do small models actually lose track?**

Most long-context benchmarks report a single accuracy number. Context Collapse asks a sharper question:

> As context grows, **which kinds of information disappear first?**

Give a model documents with facts planted early, late, in the middle, repeated, contradicted, surrounded by near-misses, or buried in topic-similar noise — then measure performance at **1K → 2K → 4K → 8K → 16K** tokens.

The headline artifact is a **collapse profile**: a condition × length heatmap and an ordered list of which fact types die first.

## Quickstart

```bash
pip install -e .

# Local small model via Ollama (default)
contextcollapse run --backend ollama --model qwen2.5:3b

# OpenAI-compatible endpoint
contextcollapse run --backend openai --model gpt-4o-mini \
  --base-url https://api.openai.com/v1 --api-key "$OPENAI_API_KEY"

# Claude as a long-context reference
contextcollapse run --backend claude --model claude-sonnet-4-5 \
  --api-key "$ANTHROPIC_API_KEY"
```

Outputs land in `results/`:

- `<model>.json` — full trial log + metrics
- `<model>.md` — collapse profile
- `<model>.png` — heatmap

## Conditions

| Condition | What we plant |
|-----------|----------------|
| `early` | Important fact near the start |
| `middle` | Important fact near the center |
| `late` | Important fact near the end |
| `repeated` | Same fact stated 3× at spaced positions |
| `contradiction` | Two conflicting values for one key |
| `near_miss` | Correct fact + semantically similar wrong facts |
| `distractor_heavy` | Correct fact buried in topic-similar noise |

## Metrics

1. **Exact-match accuracy** per condition × length (deterministic scoring)
2. **Collapse length** — smallest length where accuracy falls below half the 1K baseline
3. **Collapse order** — which conditions die first
4. **Contradiction labels** — first / second / both / conflict acknowledged

## CLI

```bash
contextcollapse run --model qwen2.5:3b
contextcollapse run --model qwen2.5:7b --lengths 1024,2048,4096,8192,16384,32768
contextcollapse report --input results/qwen2.5-3b.json
contextcollapse compare --a results/a.json --b results/b.json
contextcollapse run --model demo --dry-run --trials-per-cell 1 --lengths 1024,2048
```

## Why this exists

Needle-in-a-haystack tests whether a model can retrieve *a* fact. Context Collapse tests **degradation shape**: primacy vs recency, repetition protection, contradiction handling, and distraction — the failure modes that matter when you actually stuff a small model’s context window.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to submit a model’s collapse profile.

## LinkedIn blurb (copy/paste)

> I built Context Collapse — a benchmark that doesn’t just ask “how good is this model at long context?” It asks **which kinds of facts disappear first** as context grows: early, middle, late, repeated, contradictory, near-miss, and distractor-heavy. Small models get a collapse profile, not a vanity score. Repo: [link]

## License

MIT
