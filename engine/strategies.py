"""Le tre famiglie di strategie. Ogni valore alla seduta T usa solo dati fino a T compreso."""
from collections.abc import Callable
from dataclasses import dataclass
from itertools import product

import pandas as pd

from .panel import Panel

ATR_SESSIONS = 14
MAX_ENTRY_ATR = 0.5
MAX_NEW_PER_SESSION = 5
Params = dict[str, float]


def atr_pct(p: Panel) -> pd.DataFrame:
    """ATR a media semplice, in frazione della chiusura: non dipende da rettifiche successive."""
    h, low, prev = p.adj["high"], p.adj["low"], p.adj["close"].shift()
    tr = (h - low).combine((h - prev).abs(), _max).combine((low - prev).abs(), _max)
    return tr.rolling(ATR_SESSIONS).mean() / p.adj["close"]


def _max(a: pd.Series, b: pd.Series) -> pd.Series:
    return a.where(a >= b, b)


def pullback(p: Panel, q: Params) -> pd.DataFrame:
    c = p.adj["close"]
    # Variazioni relative: la scala del prezzo non conta.
    d = c.diff()
    up, down = d.clip(lower=0).rolling(2).sum(), (-d).clip(lower=0).rolling(2).sum()
    rsi = 100 * up / (up + down).where(up + down > 0)
    ok = (c > c.rolling(round(q["trend"])).mean()) & (rsi < q["rsi_max"])
    return ((c.shift(3) / c - 1) / atr_pct(p)).where(ok)


def breakout(p: Panel, q: Params) -> pd.DataFrame:
    c, v = p.adj["close"], p.adj["volume"]
    relative = v / v.shift().rolling(20).median()
    ok = (c > p.adj["high"].shift().rolling(round(q["n"])).max()) & (relative > q["vol_mult"])
    return relative.where(ok)


def strength(p: Panel, q: Params) -> pd.DataFrame:
    n, i = round(q["n"]), p.index_close
    # Media sulle ultime chiusure note: una chiusura mancante dell'indice esclude solo le sedute che la usano.
    average = i.dropna().rolling(round(q["trend"])).mean().reindex(i.index)
    rel = p.adj["close"].pct_change(n, fill_method=None).sub(i.pct_change(n, fill_method=None), axis=0)
    rank = rel.where(p.eligible).rank(axis=1, pct=True)
    return rel.where((rel > 0) & (rank > 0.8)).where(i > average, axis=0)


@dataclass(frozen=True)
class Family:
    label: str
    score: Callable[[Panel, Params], pd.DataFrame]
    grid: dict[str, list[float]]

    def configs(self) -> list[Params]:
        return [dict(zip(self.grid, v, strict=True)) for v in product(*self.grid.values())]


FAMILIES = {
    "ritracciamento": Family("Ritracciamento in trend", pullback,
                             {"trend": [200], "rsi_max": [5, 10, 15], "stop": [2, 3], "target": [1, 2]}),
    "rottura": Family("Rottura di massimo con volumi", breakout,
                      {"n": [20, 55], "vol_mult": [1.5, 2], "stop": [2, 3], "target": [2, 3]}),
    "forza_relativa": Family("Forza relativa", strength,
                             {"n": [60, 120], "trend": [200], "stop": [2, 3], "target": [2, 3]}),
}


def candidates(p: Panel, family: str, params: Params) -> pd.DataFrame:
    """Punteggio dove c'è un segnale su un titolo ammissibile, NaN altrove."""
    return FAMILIES[family].score(p, params).where(p.eligible & atr_pct(p).gt(0))


def pick(row: pd.Series, open_tickers: set[str]) -> list[str]:
    """Scelta della seduta, identica in backtest e produzione: punteggio decrescente, poi ticker."""
    s = row.dropna()
    s = s[~s.index.isin(open_tickers)]
    return sorted(s.index, key=lambda t: (-s[t], t))[:MAX_NEW_PER_SESSION]
