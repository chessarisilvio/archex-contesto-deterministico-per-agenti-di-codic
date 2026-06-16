#!/usr/bin/env bash
# run_llama.sh - Run llama.cpp with token-budgeted context from archex
#
# This script expects:
#   - MODEL_PATH: path to the GGUF model (e.g., ./models/qwen3.6-35b.gguf)
#   - CTX_SIZE: context size (default from budgeted_context.json?)
#   - INPUT_JSON: path to budgeted_context.json (default: budgeted_context.json)
#   - PROMPT: optional prompt to prepend; if not set, uses a default.
#
# The script extracts a textual representation of the context (e.g., concatenates
# file names and symbols) and feeds it to llama.cpp via the BeeLLama backend on P40.
#
# Example usage:
#   export MODEL_PATH="./models/qwen3.6-35b.gguf"
#   export CTX_SIZE=4096
#   ./run_llama.sh
#
# Note: Ensure the BeeLLama server is running on the P40 GPU (CUDA1) and listening
# on the appropriate port (default 8090). Adjust LLAMA_SERVER_URL if needed.

set -euo pipefail

# Defaults
INPUT_JSON="${INPUT_JSON:-budgeted_context.json}"
MODEL_PATH="${MODEL_PATH:-}"
CTX_SIZE="${CTX_SIZE:-4096}"
PROMPT="${PROMPT:-Context for code generation:}"
LLAMA_SERVER_URL="${LLAMA_SERVER_URL:-http://localhost:8090/completion}"  # BeeLLama default
LLAMA_CLI="${LLAMA_CLI:-./llama-cli}"  # path to llama.cpp client; adjust if needed

# Check model path
if [[ -z "$MODEL_PATH" ]]; then
  echo "Error: MODEL_PATH environment variable must be set to the GGUF model file."
  exit 1
fi
if [[ ! -f "$MODEL_PATH" ]]; then
  echo "Error: Model file not found at '$MODEL_PATH'"
  exit 1
fi

# Check input JSON
if [[ ! -f "$INPUT_JSON" ]]; then
  echo "Error: Input JSON file not found at '$INPUT_JSON'"
  exit 1
fi

# Generate a simple text summary of the token-budgeted context
# Using python to avoid dependency on jq
PROMPT_FILE=$(mktemp /tmp/archex_prompt.XXXXXX)
trap 'rm -f "$PROMPT_FILE"' EXIT

python3 << EOF
import json
import sys
with open('$INPUT_JSON', 'r') as f:
    data = json.load(f)
files = data.get('files', {})
lines = []
lines.append('$PROMPT')
lines.append('Token-budgeted repository context:')
for filepath, info in files.items():
    tb = info.get('token_budget', 0)
    symbols = info.get('symbols', [])
    imports = info.get('imports', [])
    lines.append(f"- {filepath} (tokens: {tb})")
    if symbols:
        lines.append(f"  Symbols: {', '.join(symbols[:10])}{'...' if len(symbols) > 10 else ''}")
    if imports:
        lines.append(f"  Imports: {', '.join(imports[:10])}{'...' if len(imports) > 10 else ''}")
    lines.append('')  # blank line
with open('$PROMPT_FILE', 'w') as out:
    out.write('\\n'.join(lines))
EOF

PROMPT_TEXT=$(cat "$PROMPT_FILE")

echo "Running llama.cpp with model '$MODEL_PATH', context size $CTX_SIZE..."
echo "Prompt preview (first 500 chars):"
echo "$PROMPT_TEXT" | head -c 500
echo ""

# Option 1: Use llama.cpp client (if available)
if [[ -x "$LLAMA_CLI" ]]; then
  echo "Using llama.cpp client at $LLAMA_CLI"
  "$LLAMA_CLI" -m "$MODEL_PATH" -c "$CTX_SIZE" -p "$PROMPT_TEXT" -n 128 --temp 0.7
  exit 0
fi

# Option 2: Use HTTP API (BeeLLama server)
echo "Using BeeLLama server at $LLAMA_SERVER_URL"
RESPONSE=$(curl -s -X POST "$LLAMA_SERVER_URL" \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"$(basename "$MODEL_PATH")\",
    \"prompt\": $(python3 -c "import json; print(json.dumps('$PROMPT_TEXT'))"),
    \"n_predict\": 128,
    \"temperature\": 0.7,
    \"ctx_size\": $CTX_SIZE
  }")
echo "Response:"
echo "$RESPONSE"