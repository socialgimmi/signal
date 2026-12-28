"""Alpaca Market Data, piano Basic: solo USA. Barre SIP non rettificate."""
import datetime as dt
import os
import urllib.parse
from zoneinfo import ZoneInfo

import pandas as pd

from .base import ACTION_COLUMNS, BAR_COLUMNS, History, Quote, SourceError
from .http import Client

URL = "https://data.alpaca.markets"
NY = ZoneInfo("America/New_York")


def _symbol(ticker: str) -> str:
    return ticker.replace("-", ".")


class Alpaca:
    name = "Alpaca (SIP)"

    def __init__(self, client: Client | None = None) -> None:
        if client is None:
            key, secret = os.getenv("ALPACA_API_KEY_ID"), os.getenv("ALPACA_API_SECRET_KEY")
            if not key or not secret:
                raise SourceError("chiavi Alpaca assenti")
            client = Client(0.35, {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
        self.client = client

    def daily(self, ticker: str, start: dt.date, end: dt.date) -> History:
        now = dt.datetime.now(dt.UTC)
        symbol = _symbol(ticker)
        # Il piano gratuito rifiuta dati SIP degli ultimi 15 minuti.
        stop = min(dt.datetime.combine(end + dt.timedelta(days=1), dt.time(), NY), now - dt.timedelta(minutes=16))
        params = {"timeframe": "1Day", "start": start.isoformat(), "end": stop.astimezone(dt.UTC).isoformat(),
                  "adjustment": "raw", "feed": "sip", "limit": "10000"}
        rows, token = [], None
        while True:
            q = urllib.parse.urlencode({**params, **({"page_token": token} if token else {})})
            page = self.client.get_json(f"{URL}/v2/stocks/{symbol}/bars?{q}")
            try:
                rows += [(pd.Timestamp(b["t"]).tz_convert(NY).tz_localize(None).normalize(),
                          b["o"], b["h"], b["l"], b["c"], b["v"]) for b in page.get("bars") or []]
                token = page.get("next_page_token")
            except (KeyError, TypeError, AttributeError) as e:
                raise SourceError("risposta non valida") from e
            if not token:
                break
        bars = pd.DataFrame(rows, columns=["date", *BAR_COLUMNS]).set_index("date").astype(float)
        return History(ticker, self.name, now, bars, self._actions(symbol, start, end))

    def _actions(self, symbol: str, start: dt.date, end: dt.date) -> pd.DataFrame:
        types = "forward_split,reverse_split,cash_dividend"
        rows: list[tuple[pd.Timestamp, str, float]] = []
        token = None
        while True:
            q = urllib.parse.urlencode({"symbols": symbol, "types": types, "start": start.isoformat(),
                                        "end": end.isoformat(), "limit": "1000",
                                        **({"page_token": token} if token else {})})
            page = self.client.get_json(f"{URL}/v1/corporate-actions?{q}")
            try:
                ca = page["corporate_actions"]
                for kind in ("forward_splits", "reverse_splits"):
                    rows += [(pd.Timestamp(a["ex_date"]), "split", a["new_rate"] / a["old_rate"])
                             for a in ca.get(kind, [])]
                rows += [(pd.Timestamp(a["ex_date"]), "dividend", float(a["rate"]))
                         for a in ca.get("cash_dividends", [])]
                token = page.get("next_page_token")
            except (KeyError, TypeError, ZeroDivisionError) as e:
                raise SourceError("risposta non valida") from e
            if not token:
                return pd.DataFrame(rows, columns=ACTION_COLUMNS).sort_values("date", ignore_index=True)

    def quote(self, ticker: str) -> Quote:
        """Ultimo scambio sul solo mercato IEX: serve a seguire una posizione, mai a creare segnali."""
        r = self.client.get_json(f"{URL}/v2/stocks/{_symbol(ticker)}/trades/latest?feed=iex")
        try:
            return Quote(ticker, "Alpaca (IEX)", float(r["trade"]["p"]),
                         pd.Timestamp(r["trade"]["t"]).to_pydatetime(), 0)
        except (KeyError, TypeError) as e:
            raise SourceError("risposta non valida") from e
