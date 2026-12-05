#!/usr/bin/env bash
# Start a local Ollama server in Docker and pull the given models.
# Used by .github/workflows/record.yml. Free, no keys. Usage: scripts/ollama_up.sh qwen2.5:3b llama3.2:3b
set -euo pipefail
: "${OLLAMA_CONTEXT_LENGTH:=8192}"
docker run -d --name ollama -p 127.0.0.1:11434:11434 \
  -e OLLAMA_CONTEXT_LENGTH="$OLLAMA_CONTEXT_LENGTH" -e OLLAMA_NUM_PARALLEL=2 -e OLLAMA_KEEP_ALIVE=24h \
  ollama/ollama:latest >/dev/null
for _ in $(seq 1 60); do
  if curl -fsS --max-time 5 http://127.0.0.1:11434/api/version >/dev/null; then break; fi
  sleep 2
done
curl -fsS --max-time 5 http://127.0.0.1:11434/api/version
echo
for m in "$@"; do
  timeout 1200 docker exec ollama ollama pull "$m"
  # Warm up so the first timed request does not pay the load cost.
  curl -fsS --max-time 600 http://127.0.0.1:11434/api/generate \
    -d "{\"model\": \"$m\", \"prompt\": \"Say OK.\", \"stream\": false, \"options\": {\"num_predict\": 2}}" >/dev/null
done
docker exec ollama ollama list
