"""Validazione secondo SPEC.md, sezione 6. Nessuna soglia va cambiata dopo aver visto i risultati."""
import datetime as dt
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats

from .costs import CostModel
from .panel import Panel
from .strategies import FAMILIES, Params, candidates
from .trades import HOLD, Outcomes, net_returns, run_strategy, simulate

DEV_START = pd.Timestamp("2016-01-01")
FINAL_START, FINAL_END = pd.Timestamp("2024-12-28"), pd.Timestamp("2026-12-27")
TRAIN_MONTHS, TEST_MONTHS, EMBARGO = 36, 6, 10
MIN_TRAIN_TRADES, BLOCK, BOOTSTRAPS, RANDOM_RUNS, SEED = 50, 10, 10_000, 1000, 20261228


@dataclass
class Trades:
    """Operazioni eseguite. `row` e `col` indicano seduta del segnale e titolo nel Panel."""
    row: np.ndarray
    col: np.ndarray
    net: np.ndarray
    cancelled: int = 0

    def between(self, a: int, b: int) -> "Trades":
        m = (self.row >= a) & (self.row < b)
        return Trades(self.row[m], self.col[m], self.net[m])


@dataclass
class Fold:
    train: tuple[int, int]
    test: tuple[int, int]
    params: Params | None = None


@dataclass
class Lab:
    """Esegue configurazioni su un Panel, tenendo in memoria gli esiti già calcolati."""
    panel: Panel
    costs: CostModel
    cost_date: dt.date
    _outcomes: dict[tuple[float, float], Outcomes] = field(default_factory=dict)
    _runs: dict[tuple, Trades] = field(default_factory=dict)
    _picks: dict[tuple, list[tuple[int, int]]] = field(default_factory=dict)

    def outcomes(self, stop: float, target: float) -> Outcomes:
        key = (stop, target)
        if key not in self._outcomes:
            self._outcomes[key] = simulate(self.panel, stop, target)
        return self._outcomes[key]

    def sides(self, slip: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
        cs = [self.costs.at(t, self.panel.market, self.cost_date, slip) for t in self.panel.eligible.columns]
        return np.array([c.buy for c in cs]), np.array([c.sell for c in cs])

    def picks(self, family: str, q: Params) -> list[tuple[int, int]]:
        key = (family, *q.items())
        if key not in self._picks:
            self._picks[key] = run_strategy(candidates(self.panel, family, q), self.outcomes(q["stop"], q["target"]),
                                            list(self.panel.eligible.columns))
        return self._picks[key]

    def run(self, family: str, q: Params, slip: float = 1.0) -> Trades:
        key = (family, slip, *q.items())
        if key not in self._runs:
            o = self.outcomes(q["stop"], q["target"])
            picks = np.array(self.picks(family, q), int).reshape(-1, 2)
            r = net_returns(o, *self.sides(slip))[picks[:, 0], picks[:, 1]]
            done = ~np.isnan(r)
            self._runs[key] = Trades(picks[done, 0], picks[done, 1], r[done], int((~done).sum()))
        return self._runs[key]

    def daily(self, trades: Trades, q: Params) -> np.ndarray:
        """Per ogni seduta: somma dei rendimenti giornalieri e numero di posizioni aperte (2 colonne)."""
        o = self.outcomes(q["stop"], q["target"])
        buy, sell = self.sides()
        out = np.zeros((len(self.panel.sessions), 2))
        for i, k in zip(trades.row, trades.col, strict=True):
            paid = o.entry[i, k] * (1 + buy[k])
            days = o.days[i, k]
            values = o.path[:days, i, k].copy()
            values[-1] -= o.exit[i, k] * sell[k]
            out[i + 1:i + 1 + days, 0] += np.diff(values, prepend=paid) / paid
            out[i + 1:i + 1 + days, 1] += 1
        return out


def folds(sessions: pd.DatetimeIndex) -> list[Fold]:
    def at(d: pd.Timestamp) -> int:
        return int(sessions.searchsorted(d))
    out, start = [], DEV_START + pd.DateOffset(months=TRAIN_MONTHS)
    last = at(FINAL_START) - EMBARGO
    while at(start) < last:
        end = min(at(start + pd.DateOffset(months=TEST_MONTHS)), last)
        train = (at(start - pd.DateOffset(months=TRAIN_MONTHS)), at(start) - EMBARGO)
        out.append(Fold(train, (at(start), end)))
        start += pd.DateOffset(months=TEST_MONTHS)
    return out


def final_fold(sessions: pd.DatetimeIndex) -> Fold:
    start = int(sessions.searchsorted(FINAL_START))
    # Solo segnali con tutte e cinque le sedute disponibili: gli altri conterebbero solo se chiusi in anticipo.
    end = min(int(sessions.searchsorted(FINAL_END, side="right")), len(sessions) - HOLD)
    return Fold((int(sessions.searchsorted(FINAL_START - pd.DateOffset(months=TRAIN_MONTHS))), start - EMBARGO),
                (start, end))


def choose(lab: Lab, family: str, span: tuple[int, int]) -> Params | None:
    best, best_mean = None, -np.inf
    for q in FAMILIES[family].configs():
        r = lab.run(family, q).between(*span).net
        if len(r) >= MIN_TRAIN_TRADES and r.mean() > best_mean:
            best, best_mean = q, float(r.mean())
    return best


def profit_factor(r: np.ndarray) -> float:
    loss = -r[r < 0].sum()
    return float(r[r > 0].sum() / loss) if loss > 0 else float("inf") if len(r) else float("nan")


def bootstrap_interval(rows: np.ndarray, r: np.ndarray, span: tuple[int, int]) -> tuple[float, float]:
    """Intervallo al 95% della media, a blocchi di sedute consecutive."""
    n = span[1] - span[0]
    total = np.bincount(rows - span[0], weights=r, minlength=n)
    count = np.bincount(rows - span[0], minlength=n)
    ct, cc = (np.concatenate([[0], np.cumsum(np.concatenate([x, x[:BLOCK]]))]) for x in (total, count))
    starts = np.random.default_rng(SEED).integers(0, n, (BOOTSTRAPS, -(-n // BLOCK)))
    s, c = ((x[starts + BLOCK] - x[starts]).sum(axis=1) for x in (ct, cc))
    lo, hi = np.percentile(s[c > 0] / c[c > 0], [2.5, 97.5])
    return float(lo), float(hi)


def sharpe(d: np.ndarray) -> float:
    return float(d.mean() / d.std(ddof=1)) if len(d) > 1 and d.std() > 0 else 0.0


def deflated_sharpe(d: np.ndarray, trials: list[float]) -> float:
    """Bailey e López de Prado (2014), con Sharpe giornalieri."""
    n, sd = len(trials), float(np.std(trials, ddof=1))
    g = np.euler_gamma
    ceiling = sd * ((1 - g) * stats.norm.ppf(1 - 1 / n) + g * stats.norm.ppf(1 - 1 / (n * np.e)))
    sr, skew, kurt = sharpe(d), float(stats.skew(d)), float(stats.kurtosis(d, fisher=False))
    var = 1 - skew * sr + (kurt - 1) / 4 * sr**2
    return float(stats.norm.cdf((sr - ceiling) * np.sqrt(len(d) - 1) / np.sqrt(var)))


def _mean_of(x: np.ndarray) -> np.ndarray:
    return np.divide(x[:, 0], x[:, 1], out=np.zeros(len(x)), where=x[:, 1] > 0)


def walk_forward(lab: Lab, family: str, trials: list[float]) -> dict:
    fs = folds(lab.panel.sessions)
    span = (fs[0].test[0], fs[-1].test[1])
    parts, daily = [], np.zeros((len(lab.panel.sessions), 2))
    doubled: list[np.ndarray] = []
    varied: dict[str, list[np.ndarray]] = {}
    rng = np.random.default_rng(SEED)
    random_sum, random_n = np.zeros(RANDOM_RUNS), 0
    eligible = lab.panel.eligible.to_numpy()
    for f in fs:
        f.params = q = choose(lab, family, f.train)
        if q is None:
            continue
        t = lab.run(family, q).between(*f.test)
        parts.append(t)
        daily += lab.daily(t, q)
        doubled.append(lab.run(family, q, slip=2).between(*f.test).net)
        for name in q:
            for k in (0.8, 1.2):
                r = lab.run(family, {**q, name: q[name] * k}).between(*f.test).net
                varied.setdefault(f"{name} x{k}", []).append(r)
        # Ingressi casuali: stesse date, stesso numero, stesse uscite e stessi costi.
        net = net_returns(lab.outcomes(q["stop"], q["target"]), *lab.sides())
        for i, count in zip(*np.unique(t.row, return_counts=True), strict=True):
            pool = net[i][eligible[i] & ~np.isnan(net[i])]
            order = np.argpartition(rng.random((RANDOM_RUNS, len(pool))), count - 1, axis=1)[:, :count]
            random_sum += pool[order].sum(axis=1)
            random_n += count
    rows = np.concatenate([p.row for p in parts]) if parts else np.array([], int)
    r = np.concatenate([p.net for p in parts]) if parts else np.array([])
    out: dict = {"trades": len(r), "folds": [{"test_start": str(lab.panel.sessions[f.test[0]].date()),
                                             "params": f.params} for f in fs]}
    if not len(r):
        return out
    d = _mean_of(daily)[span[0]:min(span[1] + HOLD, len(daily))]
    lo, hi = bootstrap_interval(rows, r, span)
    random_mean = random_sum / random_n
    equity = np.cumprod(1 + d)
    out |= {"mean": float(r.mean()), "ci": [lo, hi], "win_rate": float((r > 0).mean()),
            "profit_factor": profit_factor(r), "dsr": deflated_sharpe(d, trials), "sharpe_daily": sharpe(d),
            "random_mean": float(random_mean.mean()), "random_percentile": float((random_mean < r.mean()).mean() * 100),
            "double_slippage_mean": float(np.concatenate(doubled).mean()),
            "varied": {k: float(np.concatenate(v).mean()) for k, v in varied.items()},
            "max_drawdown": float((1 - equity / np.maximum.accumulate(np.maximum(equity, 1))).max()),
            "by_year": {int(y): [int(c), float(m)] for y, (c, m) in pd.Series(
                r, index=lab.panel.sessions[rows].year).groupby(level=0).agg(["size", "mean"]).iterrows()}}
    return out


def all_trials(lab: Lab) -> dict[tuple[str, int], dict]:
    """Ogni configurazione su tutto lo sviluppo: serve al registro e al Deflated Sharpe Ratio."""
    fs = folds(lab.panel.sessions)
    a, b = fs[0].test[0], fs[-1].test[1]
    dev = (int(lab.panel.sessions.searchsorted(DEV_START)), b)
    out = {}
    for family, f in FAMILIES.items():
        if lab.panel.market not in f.markets:
            continue
        for n, q in enumerate(f.configs()):
            t = lab.run(family, q).between(*dev)
            d = _mean_of(lab.daily(t.between(a, b), q))[a:min(b + HOLD, len(lab.panel.sessions))]
            out[family, n] = {"params": q, "trades": len(t.net), "sharpe_daily": sharpe(d),
                              "mean": float(t.net.mean()) if len(t.net) else float("nan"),
                              "profit_factor": profit_factor(t.net)}
    return out


def criteria(w: dict) -> list[tuple[str, bool]]:
    """Criteri 1-7. L'ottavo, il test finale, si esegue solo se questi sono tutti superati."""
    if not w["trades"]:
        return [("almeno una operazione", False)]
    return [("operazioni >= 200", w["trades"] >= 200), ("limite inferiore al 95% > 0", w["ci"][0] > 0),
            ("profit factor >= 1,3", w["profit_factor"] >= 1.3), ("Deflated Sharpe >= 0,95", w["dsr"] >= 0.95),
            ("oltre il 95° percentile casuale", w["random_percentile"] > 95),
            ("slippage doppio > 0", w["double_slippage_mean"] > 0),
            ("parametri ±20% > 0", all(v > 0 for v in w["varied"].values()))]


def final_test(lab: Lab, family: str) -> dict:
    """Da usare una sola volta per strategia e mercato: il chiamante registra l'esecuzione."""
    f = final_fold(lab.panel.sessions)
    q = choose(lab, family, f.train)
    if q is None:
        return {"params": None, "trades": 0, "passed": False}
    r = lab.run(family, q).between(*f.test).net
    ok = len(r) > 0 and r.mean() > 0 and profit_factor(r) >= 1.1
    return {"params": q, "trades": len(r), "mean": float(r.mean()) if len(r) else None,
            "profit_factor": profit_factor(r), "passed": bool(ok)}
