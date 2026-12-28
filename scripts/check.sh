#!/usr/bin/env bash
# Lint, tipi e test di motore e sito. Veloce e senza rete (dopo la prima installazione).
set -uo pipefail
cd "$(dirname "$0")/.."
uv sync --quiet --frozen || exit 1
pids=()
uv run --frozen ruff check . & pids+=($!)
uv run --frozen mypy & pids+=($!)
uv run --frozen pytest -q -n auto --dist worksteal & pids+=($!)
if [ -f web/package.json ]; then (cd web && npm run --silent check) & pids+=($!); fi
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
exit $status
