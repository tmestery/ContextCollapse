# Contributing results

Context Collapse is most useful when many small models share the same grid.

## Standard run (comparable results)

Use the default lengths and trial count:

```bash
pip install -e .
contextcollapse run --backend ollama --model YOUR_MODEL
```

Defaults:

- Lengths: `1024,2048,4096,8192,16384`
- Trials per cell: `20`
- Seed: `42`
- All 7 conditions

## Submit a profile

1. Run the command above.
2. Open a PR that adds:
   - `results/<model-slug>.json`
   - `results/<model-slug>.md`
   - `results/<model-slug>.png` (optional but welcome)
3. In the PR description, note hardware + backend (`ollama` / `openai` / `claude`).

Please do not change the probe set or scoring when submitting leaderboard results.
