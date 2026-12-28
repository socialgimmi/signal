import datetime as dt

import pandas as pd
import pytest

from engine.adjust import fully_adjusted
from engine.providers.alpaca import Alpaca
from engine.providers.base import SourceError
from engine.providers.yahoo import parse

from .helpers import make_actions, make_bars, make_sessions

NOW = dt.datetime(2026, 12, 28, tzinfo=dt.UTC)


def ts(day):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(9), dt.UTC).timestamp())


def yahoo_payload():
    """Split 2:1 il 3 marzo. Yahoo mostra già dimezzati i valori precedenti."""
    q = {"open": [50, 51, 52], "high": [50, 51, 52], "low": [50, 51, 52], "close": [50, 51, 52],
         "volume": [200, 200, 200]}
    events = {"splits": {"a": {"date": ts("2026-03-03"), "numerator": 2, "denominator": 1}},
              "dividends": {"b": {"date": ts("2026-03-02"), "amount": 0.5}}}
    return {"chart": {"result": [{"meta": {"gmtoffset": 3600}, "events": events, "indicators": {"quote": [q]},
                                  "timestamp": [ts("2026-02-27"), ts("2026-03-02"), ts("2026-03-03")]}]}}


def test_yahoo_torna_ai_valori_originali():
    h = parse("X", yahoo_payload(), NOW)
    assert list(h.bars["close"]) == [100, 102, 52]
    assert list(h.bars["volume"]) == [100, 100, 200]
    assert list(h.actions.itertuples(index=False, name=None)) == [
        (pd.Timestamp("2026-03-02"), "dividend", 1.0), (pd.Timestamp("2026-03-03"), "split", 2.0)]


@pytest.mark.parametrize("payload", [{}, {"chart": {"result": None}}, {"chart": {"result": []}}])
def test_yahoo_risposta_non_valida(payload):
    with pytest.raises(SourceError):
        parse("X", payload, NOW)


def test_rettifica():
    i = make_sessions(4)
    b = make_bars(i, [100.0, 98.0, 49.0, 49.0])
    a = fully_adjusted(b, make_actions((i[1], "dividend", 2.0), (i[2], "split", 2.0)))
    assert list(a["close"].round(6)) == [49.0, 49.0, 49.0, 49.0]
    assert list(a["volume"]) == [2e6, 2e6, 1e6, 1e6]


def test_evento_futuro_non_cambia_i_rapporti():
    i = make_sessions(6)
    b = make_bars(i, [100.0, 103, 101, 104, 52, 53])
    full = fully_adjusted(b, make_actions((i[4], "split", 2.0), (i[5], "dividend", 1.0)))["close"].iloc[:4]
    cut = fully_adjusted(b.iloc[:4], make_actions())["close"]
    pd.testing.assert_series_equal(full / full.iloc[-1], cut / cut.iloc[-1], check_freq=False)


class FakeClient:
    def __init__(self, pages):
        self.pages, self.urls = pages, []

    def get_json(self, url):
        self.urls.append(url)
        return self.pages.pop(0)


def test_alpaca_pagine_ed_eventi():
    bar = {"o": 1, "h": 2, "l": 1, "c": 2, "v": 9}
    c = FakeClient([{"bars": [{"t": "2026-03-02T05:00:00Z", **bar}], "next_page_token": "p"},
                    {"bars": [{"t": "2026-03-16T04:00:00Z", **bar}], "next_page_token": None},
                    {"corporate_actions": {
                        "reverse_splits": [{"ex_date": "2026-03-05", "new_rate": 1, "old_rate": 10}],
                        "cash_dividends": [{"ex_date": "2026-03-04", "rate": 0.2}]}, "next_page_token": None}])
    h = Alpaca(c).daily("BRK-B", dt.date(2026, 3, 1), dt.date(2026, 3, 20))
    assert list(h.bars.index) == [pd.Timestamp("2026-03-02"), pd.Timestamp("2026-03-16")]
    assert list(h.actions["value"]) == [0.2, 0.1]
    assert "BRK.B" in c.urls[0] and "adjustment=raw" in c.urls[0] and "feed=sip" in c.urls[0]


def test_alpaca_senza_chiavi(monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY_ID", raising=False)
    with pytest.raises(SourceError):
        Alpaca()


def test_split_e_dividendo_nello_stesso_giorno():
    i = make_sessions(3)
    a = fully_adjusted(make_bars(i, [100.0, 49, 49]), make_actions((i[1], "split", 2.0), (i[1], "dividend", 1.0)))
    assert list(a["close"].round(6)) == [49.0, 49.0, 49.0]
