"""Calendari di borsa, con correzioni locali agli errori noti di exchange_calendars."""
import datetime as dt
from functools import lru_cache
from zoneinfo import ZoneInfo

import exchange_calendars as xc
import pandas as pd

MARKETS = {"XMIL": ZoneInfo("Europe/Rome"), "XNYS": ZoneInfo("America/New_York")}

# exchange_calendars 4.13.4 segna queste sedute come chiusure (issue #668 del progetto). Sono mezze sedute.
# L'orario non è ancora confermato: si usa la chiusura ordinaria, così una barra non è mai letta troppo presto.
EXTRA_SESSIONS = {"XMIL": [dt.date(2027, 12, 24), dt.date(2027, 12, 31)], "XNYS": []}
REGULAR_CLOSE = {"XMIL": dt.time(17, 30), "XNYS": dt.time(16, 0)}
# Margine dopo la chiusura: asta finale e ritardo delle fonti gratuite.
SETTLE = dt.timedelta(minutes=45)


@lru_cache
def _closes(market: str) -> pd.Series:
    """Istante di chiusura (UTC) per ogni seduta, indicizzato per data."""
    cal = xc.get_calendar(market, start="2000-01-01", end="2027-12-31")
    s = cal.schedule["close"].copy()
    extra = {pd.Timestamp(d): pd.Timestamp(dt.datetime.combine(d, REGULAR_CLOSE[market], MARKETS[market]))
             .tz_convert("UTC") for d in EXTRA_SESSIONS[market] if pd.Timestamp(d) not in s.index}
    if extra:
        s = pd.concat([s, pd.Series(extra)]).sort_index()
    return s


def sessions(market: str, start: dt.date, end: dt.date) -> pd.DatetimeIndex:
    s = _closes(market)
    if pd.Timestamp(end) > pd.Timestamp("2027-12-31"):
        raise ValueError("Calendario verificato solo fino al 2027-12-31: va aggiornato")
    return pd.DatetimeIndex(s.loc[pd.Timestamp(start):pd.Timestamp(end)].index)


def close_time(market: str, session: dt.date) -> pd.Timestamp:
    return _closes(market).loc[pd.Timestamp(session)]


def last_completed_session(market: str, now: dt.datetime) -> dt.date:
    """Ultima seduta conclusa (con margine) all'istante `now`, che deve avere il fuso."""
    if now.tzinfo is None:
        raise ValueError("serve un istante con fuso orario")
    c = _closes(market)
    if now > c.iloc[-1].to_pydatetime() + dt.timedelta(days=1):
        raise ValueError("Calendario scaduto: va aggiornato")
    return c.index[c + SETTLE <= pd.Timestamp(now)][-1].date()


def add_sessions(market: str, session: dt.date, n: int) -> dt.date:
    idx = _closes(market).index
    return idx[idx.get_loc(pd.Timestamp(session)) + n].date()
