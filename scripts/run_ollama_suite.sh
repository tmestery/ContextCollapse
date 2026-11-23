#!/usr/bin/env bash
# Run the default Context Collapse grid on a list of Ollama models.
set -u
cd "$(dirname "$0")/.."
mkdir -p logs results
export PYTHONPATH=src

MODELS=(
  "llama3.2:1b"
  "llama3.2:3b"
  "phi4-mini"
  "qwen3:4b"
  "gemma3:4b"
  "gemma4:e4b"
  "qwen3:8b"
  "qwen3.5:9b"
)

for model in "${MODELS[@]}"; do
  slug="${model//[:\/]/-}"
  out="results/${slug}.json"
  log="logs/${slug}.log"
  if [[ -f "$out" ]]; then
    echo "[skip] $model already has $out"
    continue
  fi
  if ! ollama show "$model" >/dev/null 2>&1; then
    echo "[missing] $model — pull it first"
    continue
  fi
  echo "[start] $model  $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if .venv/bin/python -m contextcollapse.cli run \
      --backend ollama \
      --model "$model" \
      --out-dir results \
      >"$log" 2>&1; then
    echo "[done]  $model  $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  else
    echo "[fail]  $model  see $log"
  fi
done
