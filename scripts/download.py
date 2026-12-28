"""Scarica gli storici in .cache/ (mai nel repository). Riprende da dove si era fermato.

Uso: uv run python scripts/download.py XMIL|XNYS
"""
import datetime as dt
import pickle
import sys
from pathlib import Path

from engine.providers.base import SourceError
from engine.providers.http import Client
from engine.providers.yahoo import Yahoo
from engine.universe import BENCHMARK, tickers

market = sys.argv[1]
folder = Path(".cache/prices") / market
folder.mkdir(parents=True, exist_ok=True)
provider = Yahoo(Client(min_interval=1.0))
errors = {}
for t in [BENCHMARK[market], *tickers(market)]:
    path = folder / f"{t}.pkl"
    if path.exists():
        continue
    try:
        h = provider.daily(t, dt.date(2014, 6, 1), dt.date(2026, 12, 24))
        path.write_bytes(pickle.dumps(h))
        print(t, len(h.bars), flush=True)
    except SourceError as e:
        errors[t] = str(e)
        print(t, "ERRORE", e, flush=True)
(folder / "errors.txt").write_text("\n".join(f"{t},{e}" for t, e in errors.items()))
