#!/usr/bin/env bash
# Hook Stop di Claude Code: codice 2 = i controlli falliscono, il lavoro non è finito.
out=$("$(dirname "$0")/check.sh" 2>&1) || { echo "$out" | tail -60 >&2; exit 2; }
