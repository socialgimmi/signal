"""Controlli di qualità. Un'unica funzione vale per il backtest (tutte le sedute) e la produzione (ultima)."""
from enum import StrEnum

import pandas as pd

from .adjust import fully_adjusted
from .providers.base import BAR_COLUMNS, History

MAX_MOVE = 0.25
MAX_MISMATCH = 0.005
MIN_VALID_SHARE = 0.90
LIQUIDITY_SESSIONS = 20
MIN_TURNOVER = {"XMIL": 2e6, "XNYS": 20e6}


class Reason(StrEnum):
    SOURCE_UNREACHABLE = "SOURCE_UNREACHABLE"
    STALE_LAST_BAR = "STALE_LAST_BAR"
    MISSING_SESSION = "MISSING_SESSION"
    DUPLICATE_DATE = "DUPLICATE_DATE"
    INCONSISTENT_BAR = "INCONSISTENT_BAR"
    ZERO_VOLUME = "ZERO_VOLUME"
    UNEXPLAINED_MOVE = "UNEXPLAINED_MOVE"
    SOURCE_MISMATCH = "SOURCE_MISMATCH"
    ILLIQUID = "ILLIQUID"


# Filtri di selezione, non difetti dei dati: non contano nella soglia del 90%.
SELECTION = {Reason.ILLIQUID}


def evaluate(history: History, sessions: pd.DatetimeIndex, window: int, market: str,
             other: History | None = None) -> pd.DataFrame:
    """Per ogni seduta, quali motivi escludono il titolo. Usa solo le `window` sedute fino a quella.

    Le barre fuori da `sessions` (per esempio di una seduta in corso) vengono scartate.
    """
    bars = history.bars[history.bars.index.isin(sessions)]
    duplicated = bars.index[bars.index.duplicated(keep=False)]
    b = bars[~bars.index.duplicated()].reindex(sessions)
    prices, eps = b[BAR_COLUMNS[:4]], b["close"].abs() * 1e-6
    present = b["close"].notna()
    ok = ((prices > 0).all(axis=1) & (b["low"] <= b[["open", "close"]].min(axis=1) + eps)
          & (b["high"] >= b[["open", "close"]].max(axis=1) - eps))

    adj = fully_adjusted(b, history.actions)["close"]
    big = adj.pct_change(fill_method=None).abs() > MAX_MOVE
    mismatch = pd.Series(False, index=sessions)
    if other is not None:
        ob = other.bars[~other.bars.index.duplicated()].reindex(sessions)
        mismatch = (ob["close"] / b["close"] - 1).abs() > MAX_MISMATCH
        # Una variazione anomala è confermata se la seconda fonte mostra la stessa variazione rettificata.
        move, omove = adj.pct_change(fill_method=None), fully_adjusted(ob, other.actions)["close"].pct_change(
            fill_method=None)
        big &= ~((move - omove).abs() <= MAX_MISMATCH * 2)

    def within(flag: pd.Series) -> pd.Series:
        return flag.astype(float).rolling(window, min_periods=1).max() > 0

    out = pd.DataFrame(index=sessions)
    out[Reason.STALE_LAST_BAR] = ~present
    # Prima di avere `window` sedute di storia il titolo è comunque escluso.
    enough = pd.Series(range(1, len(sessions) + 1), index=sessions) >= window
    out[Reason.MISSING_SESSION] = within(~present) | ~enough
    out[Reason.DUPLICATE_DATE] = within(pd.Series(sessions.isin(duplicated), index=sessions))
    out[Reason.INCONSISTENT_BAR] = within(present & ~ok)
    out[Reason.ZERO_VOLUME] = within(present & ~(b["volume"] > 0))
    out[Reason.UNEXPLAINED_MOVE] = within(big)
    out[Reason.SOURCE_MISMATCH] = mismatch
    turnover = (b["close"] * b["volume"]).rolling(LIQUIDITY_SESSIONS, min_periods=1).median()
    # Con barre mancanti il motivo è già MISSING_SESSION: qui conta solo il controvalore osservato.
    out[Reason.ILLIQUID] = turnover < MIN_TURNOVER[market]
    return out


def reasons_at(flags: pd.DataFrame, session: pd.Timestamp) -> list[Reason]:
    row = flags.loc[session]
    found = [Reason(c) for c in flags.columns if row[c]]
    # Senza l'ultima barra gli altri motivi sono conseguenze.
    return [Reason.STALE_LAST_BAR] if Reason.STALE_LAST_BAR in found else found


def market_publishable(reasons: dict[str, list[Reason]]) -> tuple[bool, float]:
    """Vero se almeno il 90% dei titoli supera i controlli sui dati, più la quota."""
    if not reasons:
        return False, 0.0
    good = sum(all(r in SELECTION for r in rs) for rs in reasons.values())
    share = good / len(reasons)
    return share >= MIN_VALID_SHARE, share
