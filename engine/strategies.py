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


def _shock(p: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variazione di T meno l'indice, in ATR della seduta precedente, e volume rispetto alla mediana."""
    c, v, i = p.adj["close"], p.adj["volume"], p.index_close
    rel = c.pct_change(fill_method=None).sub(i.pct_change(fill_method=None), axis=0)
    return rel / atr_pct(p).shift(), v / v.shift().rolling(20).median()


def reversal(p: Panel, q: Params) -> pd.DataFrame:
    c, i = p.adj["close"], p.index_close
    rel = c.pct_change(5, fill_method=None).sub(i.pct_change(5, fill_method=None), axis=0)
    rank = rel.where(p.eligible).rank(axis=1, pct=True)
    known = i.dropna()
    vol = known.pct_change().rolling(20).std()
    agitated = (vol > q["vol_min"] * vol.rolling(200).median()).reindex(i.index, fill_value=False)
    move, volume = _shock(p)
    news = ((move.abs() > 3) & (volume > 2.5)).astype(float).rolling(5).max() > 0
    # Se in una delle 5 sedute la variazione non è calcolabile, la notizia è ignota: titolo escluso.
    checked = (move.notna() & volume.notna()).astype(float).rolling(5).min() > 0
    return (-rel).where((rel < 0) & (rank <= q["q"]) & checked & ~news).where(agitated, axis=0)


def jump(p: Panel, q: Params) -> pd.DataFrame:
    move, volume = _shock(p)
    h, low = p.adj["high"], p.adj["low"]
    # Tolleranza: la parità esatta non deve dipendere dall'arrotondamento di rettifiche successive.
    strong = p.adj["close"] >= low + 0.75 * (h - low) - 1e-9 * p.adj["close"]
    return move.where((move > q["move"]) & (volume > q["vol_mult"]) & strong)


@dataclass(frozen=True)
class Family:
    label: str
    score: Callable[[Panel, Params], pd.DataFrame]
    grid: dict[str, list[float]]
    markets: tuple[str, ...] = ("XMIL", "XNYS")
    study: int = 1  # giro di ricerca

    def configs(self) -> list[Params]:
        return [dict(zip(self.grid, v, strict=True)) for v in product(*self.grid.values())]


FAMILIES = {
    "ritracciamento": Family("Ritracciamento in trend", pullback,
                             {"trend": [200], "rsi_max": [5, 10, 15], "stop": [2, 3], "target": [1, 2]}),
    "rottura": Family("Rottura di massimo con volumi", breakout,
                      {"n": [20, 55], "vol_mult": [1.5, 2], "stop": [2, 3], "target": [2, 3]}),
    "forza_relativa": Family("Forza relativa", strength,
                             {"n": [60, 120], "trend": [200], "stop": [2, 3], "target": [2, 3]}),
    "inversione": Family("Inversione in volatilità", reversal,
                         {"q": [0.05, 0.10], "vol_min": [1], "stop": [2, 3], "target": [1, 2]}, ("XNYS",), 2),
    "salto": Family("Salto con volumi", jump,
                    {"move": [2, 3], "vol_mult": [3], "stop": [2, 3], "target": [2, 3]}, ("XNYS",), 2),
}


def candidates(p: Panel, family: str, params: Params) -> pd.DataFrame:
    """Punteggio dove c'è un segnale su un titolo ammissibile, NaN altrove."""
    return FAMILIES[family].score(p, params).where(p.eligible & atr_pct(p).gt(0))


def pick(row: pd.Series, open_tickers: set[str]) -> list[str]:
    """Scelta della seduta, identica in backtest e produzione: punteggio decrescente, poi ticker."""
    s = row.dropna()
    s = s[~s.index.isin(open_tickers)]
    return sorted(s.index, key=lambda t: (-s[t], t))[:MAX_NEW_PER_SESSION]

# Testi mostrati nel sito: motivo del segnale e cosa lo invaliderebbe.
TEXTS = {
    "ritracciamento": ("Il titolo è in un trend rialzista di lungo periodo e ha avuto un calo breve e netto.",
        "La discesa sotto lo stop, o la fine del trend di lungo periodo."),
    "rottura": ("Il titolo ha chiuso sopra il massimo recente con volumi molto superiori al solito.",
        "Il ritorno sotto il livello appena superato."),
    "forza_relativa": ("Il titolo ha reso più dell'indice negli ultimi mesi e il mercato è in un trend rialzista.",
        "La discesa dell'indice sotto la sua media di lungo periodo."),
    "inversione": (
        "In cinque sedute il titolo ha perso molto più dell'indice, senza notizie evidenti, a mercato agitato.",
        "Una notizia negativa sulla società che spiega il calo."),
    "salto": ("Il titolo è salito molto più dell'indice con volumi eccezionali e ha chiuso vicino ai massimi.",
        "La perdita di gran parte del salto, cioè una discesa sotto lo stop."),
}
