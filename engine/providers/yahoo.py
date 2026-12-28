"""Yahoo Finance, chiamata diretta. Fonte non ufficiale, solo uso personale: vedi docs/fonti.md.

Yahoo dà prezzi, volumi e dividendi già rettificati per gli split successivi: qui si torna ai valori originali.
"""
import datetime as dt
import urllib.parse
from typing import Any

import pandas as pd

from .base import ACTION_COLUMNS, BAR_COLUMNS, History, Quote, SourceError
from .http import Client

URL = "https://query1.finance.yahoo.com/v8/finance/chart/"


def _day(ts: int, offset: int) -> pd.Timestamp:
    return pd.Timestamp(dt.datetime.fromtimestamp(ts + offset, dt.UTC).date())


def parse(ticker: str, payload: Any, retrieved_at: dt.datetime) -> History:
    try:
        r = payload["chart"]["result"][0]
        offset = r["meta"]["gmtoffset"]
        quote = r["indicators"]["quote"][0]
        index = pd.DatetimeIndex([_day(t, offset) for t in r["timestamp"]])
        bars = pd.DataFrame({c: quote[c] for c in BAR_COLUMNS}, index=index, dtype=float)
        events = r.get("events", {})
        splits = sorted((_day(e["date"], offset), e["numerator"] / e["denominator"])
                        for e in events.get("splits", {}).values())
        dividends = sorted((_day(e["date"], offset), float(e["amount"]))
                           for e in events.get("dividends", {}).values())
    except (KeyError, IndexError, TypeError, ZeroDivisionError, ValueError) as e:
        raise SourceError(f"risposta non valida: {type(e).__name__}") from e
    for day, ratio in splits:
        before = bars.index < day
        bars.loc[before, ["open", "high", "low", "close"]] *= ratio
        bars.loc[before, "volume"] /= ratio
    rows: list[tuple[pd.Timestamp, str, float]] = [(d, "split", v) for d, v in splits]
    for day, amount in dividends:
        for split_day, ratio in splits:
            if split_day > day:
                amount *= ratio
        rows.append((day, "dividend", amount))
    actions = pd.DataFrame(rows, columns=ACTION_COLUMNS).sort_values("date", ignore_index=True)
    # Righe interamente vuote: seduta senza dati. Si tolgono, così risultano "seduta mancante".
    return History(ticker, "Yahoo Finance", retrieved_at, bars.dropna(how="all"), actions)


class Yahoo:
    name = "Yahoo Finance"

    def __init__(self, client: Client | None = None) -> None:
        self.client = client or Client(min_interval=1.0)

    def daily(self, ticker: str, start: dt.date, end: dt.date) -> History:
        """Scarica sempre fino a oggi: gli split successivi a `end` servono a ricostruire i prezzi originali."""
        now = dt.datetime.now(dt.UTC)
        begin = dt.datetime.combine(start, dt.time(), dt.UTC)
        q = urllib.parse.urlencode({"period1": int(begin.timestamp()), "period2": int(now.timestamp()) + 86400,
                                    "interval": "1d", "events": "div,splits"})
        h = parse(ticker, self.client.get_json(f"{URL}{urllib.parse.quote(ticker)}?{q}"), now)
        stop = pd.Timestamp(end)
        return History(ticker, h.source, now, h.bars.loc[h.bars.index <= stop],
                       h.actions.loc[h.actions["date"] <= stop].reset_index(drop=True))

    def quote(self, ticker: str) -> Quote:
        r = self.client.get_json(f"{URL}{urllib.parse.quote(ticker)}?range=1d&interval=1d")
        try:
            m = r["chart"]["result"][0]["meta"]
            return Quote(ticker, self.name, float(m["regularMarketPrice"]),
                         dt.datetime.fromtimestamp(m["regularMarketTime"], dt.UTC), 15)
        except (KeyError, IndexError, TypeError) as e:
            raise SourceError("risposta non valida") from e
