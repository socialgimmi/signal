"""Dati sintetici, ammessi solo nei test."""
import datetime as dt

import numpy as np
import pandas as pd

from engine import calendars
from engine.providers.base import ACTION_COLUMNS, History


def make_sessions(n=60, market="XMIL", end=dt.date(2026, 12, 23)):
    return calendars.sessions(market, dt.date(2020, 1, 1), end)[-n:]


def make_bars(index, close=None, volume=1e6):
    c = pd.Series(np.full(len(index), 100.0) if close is None else close, index=index, dtype=float)
    return pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c, "volume": float(volume)})


def make_actions(*rows):
    return pd.DataFrame([(pd.Timestamp(d), k, v) for d, k, v in rows], columns=ACTION_COLUMNS)


def make_history(bars, actions=None, source="A"):
    return History("X", source, dt.datetime.now(dt.UTC), bars, make_actions() if actions is None else actions)
