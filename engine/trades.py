"""Esito delle operazioni con le regole di SPEC.md, calcolato per ogni seduta e titolo in una volta."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .panel import Panel
from .strategies import MAX_ENTRY_ATR, atr_pct, pick

HOLD = 5
PENDING, CANCELLED, STOP, TARGET, EXPIRED = 0, 1, 2, 3, 4
STATUS = {PENDING: "aperto", CANCELLED: "annullato", STOP: "stop", TARGET: "target", EXPIRED: "scadenza"}


@dataclass(frozen=True)
class Outcomes:
    """Riga T = segnale calcolato a T. Prezzi rettificati per split. `days` = sedute dall'ingresso, 1..5."""
    status: np.ndarray
    entry: np.ndarray
    exit: np.ndarray
    dividends: np.ndarray
    days: np.ndarray
    path: np.ndarray  # valore (chiusura o uscita, più dividendi) alla fine di ognuna delle 5 sedute


def _ahead(a: np.ndarray, k: int) -> np.ndarray:
    out = np.full_like(a, np.nan)
    if k < len(a):
        out[:-k] = a[k:]
    return out


def levels(p: Panel, stop_atr: float, target_atr: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stop, target e prezzo massimo di ingresso per ogni seduta e titolo."""
    c, atr = p.px["close"].to_numpy(float), atr_pct(p).to_numpy(float)
    return c * (1 - stop_atr * atr), c * (1 + target_atr * atr), c * (1 + MAX_ENTRY_ATR * atr)


def simulate(p: Panel, stop_atr: float, target_atr: float) -> Outcomes:
    return follow(p, *levels(p, stop_atr, target_atr))


def follow(p: Panel, stop: np.ndarray, target: np.ndarray, limit: np.ndarray) -> Outcomes:
    """Segue le operazioni con livelli dati: nel backtest quelli calcolati, dal vivo quelli pubblicati."""
    o, h, low, c = (p.px[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    div = p.dividends.to_numpy(float)
    n, m = c.shape
    entry = _ahead(o, 1)
    status = np.zeros((n, m), int)
    known = (np.arange(n) + 1 < n)[:, None]
    cancelled = known & ~(entry <= limit)  # anche se manca l'apertura
    status[cancelled] = CANCELLED
    active = known & ~cancelled
    exit_, got, days = np.full((n, m), np.nan), np.zeros((n, m)), np.zeros((n, m), int)
    last, path = entry.copy(), np.full((HOLD, n, m), np.nan)
    for j in range(1, HOLD + 1):
        ok, hj, lj, cj, dj = (_ahead(x, j) for x in (o, h, low, c, div))
        exists = (np.arange(n) + j < n)[:, None]
        live = active & exists & (status == PENDING)
        if j > 1:  # il dividendo spetta a chi possedeva il titolo alla chiusura precedente
            got = np.where(live, got + np.nan_to_num(dj), got)
        bar = live & ~np.isnan(cj)
        gap, hit = bar & (ok <= stop), bar & (lj <= stop)
        win = bar & ~hit & ~gap & (hj >= target)
        last = np.where(bar, cj, last)
        end = live & ~hit & ~gap & ~win & (j == HOLD)
        for mask, price, code in ((hit | gap, np.where(gap, ok, stop), STOP), (win, target, TARGET),
                                  (end, last, EXPIRED)):
            exit_, days = np.where(mask, price, exit_), np.where(mask, j, days)
            status[mask] = code
        path[j - 1] = np.where(live, np.where(status == PENDING, last, exit_) + got, np.nan)
    return Outcomes(status, entry, exit_, got, days, path)


def net_returns(o: Outcomes, buy: np.ndarray, sell: np.ndarray) -> np.ndarray:
    """Rendimento netto per operazione chiusa; NaN se annullata o ancora aperta."""
    r = (o.exit * (1 - sell) + o.dividends) / (o.entry * (1 + buy)) - 1
    return np.where(o.status >= STOP, r, np.nan)


def run_strategy(scores: pd.DataFrame, o: Outcomes, columns: list[str]) -> list[tuple[int, int]]:
    """Segnali scelti seduta per seduta: coppie (riga, colonna). Esclude i titoli con posizione aperta."""
    where = {t: k for k, t in enumerate(columns)}
    busy: dict[str, int] = {}  # ticker -> riga in cui la posizione si chiude
    chosen = []
    values = scores.notna().any(axis=1).to_numpy()
    for i in map(int, np.flatnonzero(values)):
        open_now = {t for t, end in busy.items() if end > i}
        for t in pick(scores.iloc[i], open_now):
            k = where[t]
            chosen.append((i, k))
            s = o.status[i, k]
            busy[t] = i + (1 if s == CANCELLED else int(o.days[i, k]) if s >= STOP else HOLD)
    return chosen
