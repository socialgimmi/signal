import datetime as dt

import numpy as np
import pandas as pd
import pytest

from engine import trades as tr
from engine.costs import CostModel
from engine.panel import WINDOW, Panel, build
from engine.strategies import FAMILIES, candidates, pick
from engine.validation import Lab, bootstrap_interval, criteria, deflated_sharpe, final_fold, folds

from .helpers import make_actions, make_bars, make_history, make_sessions


def tiny(future, dividends=None):
    """Un titolo con ATR = 2 e chiusura 100 a T, poi le barre (open, high, low, close) indicate."""
    past = [(100.0, 101.0, 99.0, 100.0)] * 20
    i = make_sessions(20 + len(future))
    f = pd.DataFrame(past + future, index=i, columns=["open", "high", "low", "close"], dtype=float)
    px = {k: f[[k]].set_axis(["X"], axis=1) for k in f}
    zero = pd.DataFrame(0.0, index=i, columns=["X"])
    for j, v in (dividends or {}).items():
        zero.iloc[19 + j, 0] = v
    return Panel("XNYS", {**px, "volume": zero + 1e6}, px, zero, px["close"], f["close"],
                 zero.eq(0) | True, pd.Series(1.0, index=i))


FLAT = (100.0, 101.0, 99.0, 100.0)


def outcome(future, stop=2, target=2, dividends=None):
    """Stop a 96, target a 104, ingresso massimo 101."""
    o = tr.simulate(tiny(future, dividends), stop, target)
    return tr.STATUS[o.status[19, 0]], o.exit[19, 0], o.days[19, 0], o


@pytest.mark.parametrize(("future", "expected"), [
    ([(100, 105, 95, 100)] + [FLAT] * 4, ("stop", 96, 1)),                 # stop e target nella stessa barra
    ([FLAT, (100, 105, 95, 100)] + [FLAT] * 3, ("stop", 96, 2)),
    ([FLAT, (90, 92, 89, 91)] + [FLAT] * 3, ("stop", 90, 2)),              # apertura oltre lo stop
    ([FLAT, (107, 108, 106, 107)] + [FLAT] * 3, ("target", 104, 2)),       # apertura oltre il target: prudente
    ([FLAT] * 4 + [(100, 101, 99, 100.5)], ("scadenza", 100.5, 5)),        # quinta seduta
    ([FLAT] * 5 + [(50, 50, 50, 50)], ("scadenza", 100, 5)),               # la sesta non conta
    ([(101.0, 102, 100, 101)] + [FLAT] * 4, ("scadenza", 100, 5)),         # al prezzo massimo si entra
])
def test_uscite(future, expected):
    assert outcome(future)[:3] == expected


def test_ingresso_annullato():
    status, exit_, days, o = outcome([(101.1, 105, 101, 104)] + [FLAT] * 4)
    assert status == "annullato" and np.isnan(exit_) and days == 0
    assert np.isnan(tr.net_returns(o, np.zeros(1), np.zeros(1))[19, 0])


def test_operazione_non_conclusa_resta_aperta():
    assert outcome([FLAT] * 4)[0] == "aperto"
    assert outcome([])[0] == "aperto"


def test_barra_assente_durante_la_detenzione():
    nan = (np.nan,) * 4
    assert outcome([FLAT, (100, 101, 99, 99.5), nan, nan, nan])[:3] == ("scadenza", 99.5, 5)


def test_dividendo_e_costi():
    *_, o = outcome([FLAT] * 5, dividends={1: 9.0, 3: 1.0})  # lo stacco nel giorno di ingresso non spetta
    r = tr.net_returns(o, np.array([0.006]), np.array([0.002]))[19, 0]
    assert r == pytest.approx((100 * 0.998 + 1) / (100 * 1.006) - 1)


def random_panel(n=420, m=30, seed=1, market="XMIL"):
    rng, i = np.random.default_rng(seed), make_sessions(n, market)
    hs = {}
    for k in range(m):
        c = 50 * np.exp(np.cumsum(rng.normal(0.001, 0.02, n)))
        b = make_bars(i, c)
        b["open"] = b["close"].shift().fillna(b["close"]) * (1 + rng.normal(0, 0.004, n))
        b["high"] = b[["open", "close"]].max(axis=1) * (1 + rng.random(n) * 0.01)
        b["low"] = b[["open", "close"]].min(axis=1) * (1 - rng.random(n) * 0.01)
        b["volume"] = rng.lognormal(14, 0.6, n)
        actions = make_actions((i[-12], "split", 2.0), (i[-3], "dividend", 0.4)) if k % 3 == 0 else None
        if k % 3 == 0:
            b.loc[i[-12]:, ["open", "high", "low", "close"]] /= 2
        hs[f"T{k:02}"] = make_history(b, actions)
    index = make_history(make_bars(i, 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.005, n)))))
    return hs, index, pd.DataFrame(True, index=i, columns=sorted(hs)), i


def cut_history(h, session):
    return make_history(h.bars.loc[:session], h.actions[h.actions["date"] <= session].reset_index(drop=True))


@pytest.fixture(scope="module")
def data():
    return random_panel()


@pytest.mark.parametrize("family", FAMILIES)
def test_dati_futuri_e_coerenza_con_la_produzione(data, family):
    """Il Panel costruito come in produzione, con i soli dati fino a T, dà gli stessi segnali del backtest."""
    hs, index, members, i = data
    q = FAMILIES[family].configs()[-1]
    if family == "salto":  # nei dati casuali i salti veri sono troppo rari
        q = {**q, "move": 0.5, "vol_mult": 1}
    full = candidates(build("XMIL", hs, index, members, i), family, q)
    assert full.iloc[WINDOW:].notna().any(axis=None)
    for k in (-1, -2, -3, -4, -11, -12, -13, -14, -40, -90):
        s = i[k]
        # In produzione si caricano solo le ultime sedute necessarie.
        keep = i[: len(i) + k + 1][-(WINDOW + 5):]
        p = build("XMIL", {t: cut_history(h, s) for t, h in hs.items()}, cut_history(index, s),
                  members.loc[keep], keep)
        live = candidates(p, family, q).iloc[-1]
        pd.testing.assert_series_equal(live, full.loc[s], check_names=False)
        assert pick(live, set()) == pick(full.loc[s], set())


def test_mercato_non_pubblicabile(data):
    hs, index, members, i = data
    broken = {t: make_history(h.bars.drop(i[-5]), h.actions) if n < 4 else h for n, (t, h) in enumerate(hs.items())}
    p = build("XMIL", broken, index, members, i)
    assert p.valid_share.iloc[-1] < 0.9 and not p.eligible.iloc[-1].any()
    assert p.eligible.iloc[-6].any()


def test_nessun_doppione_e_massimo_per_seduta(data):
    hs, index, members, i = data
    lab = Lab(build("XMIL", hs, index, members, i), CostModel(), dt.date(2027, 1, 1))
    q = FAMILIES["forza_relativa"].configs()[0]
    picks, o = lab.picks("forza_relativa", q), lab.outcomes(q["stop"], q["target"])
    assert picks and max(np.bincount([r for r, _ in picks])) <= 5
    end: dict[int, int] = {}
    for r, k in picks:
        assert end.get(k, -1) <= r
        end[k] = r + max(int(o.days[r, k]), 1)


def test_rendimento_giornaliero_ricompone_l_operazione(data):
    hs, index, members, i = data
    lab = Lab(build("XMIL", hs, index, members, i), CostModel(), dt.date(2027, 1, 1))
    q = FAMILIES["ritracciamento"].configs()[-1]
    t = lab.run("ritracciamento", q)
    assert lab.daily(t, q)[:, 0].sum() == pytest.approx(t.net.sum())


def test_finestre_non_si_sovrappongono():
    days = pd.bdate_range("2015-01-01", "2026-12-24")
    fs = folds(pd.DatetimeIndex(days))
    assert len(fs) == 12
    for a, b in zip(fs, fs[1:], strict=False):
        assert a.test[1] == b.test[0] and b.train[1] + 10 == b.test[0]
    assert days[fs[-1].test[1] + 5] < pd.Timestamp("2024-12-28")


def test_statistiche():
    rng = np.random.default_rng(0)
    rows, r = np.repeat(np.arange(500), 2), rng.normal(0.01, 0.02, 1000)
    lo, hi = bootstrap_interval(rows, r, (0, 500))
    assert lo < 0.01 < hi and hi - lo < 0.005
    noise = [float(x) for x in rng.normal(0, 0.03, 36)]
    assert deflated_sharpe(rng.normal(0, 0.01, 1500), noise) < 0.5
    assert deflated_sharpe(rng.normal(0.002, 0.01, 1500), noise) > 0.95


def test_titolo_di_nuova_quotazione_non_blocca_il_mercato():
    hs, index, members, i = random_panel(560)
    late = {t: make_history(h.bars.iloc[290:], h.actions) if n < 5 else h for n, (t, h) in enumerate(hs.items())}
    p = build("XMIL", late, index, members, i)
    at = p.eligible.iloc[400]
    assert at.iloc[5:].all() and not at.iloc[:5].any()
    assert p.eligible.iloc[290 + WINDOW - 2].sum() == 25 and p.eligible.iloc[290 + WINDOW - 1].all()


def test_chiusura_mancante_dell_indice_non_spegne_la_strategia(data):
    hs, index, members, i = data
    hole = make_history(index.bars.drop(i[-50]))
    q = {"n": 60, "trend": 200, "stop": 2, "target": 2}
    c = candidates(build("XMIL", hs, hole, members, i), "forza_relativa", q).notna().any(axis=1)
    assert not c.iloc[-50] and c.iloc[-49:].any()


def test_test_finale_solo_con_cinque_sedute_disponibili():
    days = pd.DatetimeIndex(pd.bdate_range("2015-01-01", "2026-12-25"))
    assert final_fold(days).test[1] == len(days) - 5


def test_variante_senza_operazioni_non_passa():
    w = {"trades": 300, "ci": [0.1, 1], "profit_factor": 2, "dsr": 1, "random_percentile": 99,
         "double_slippage_mean": 1, "varied": {"a": 0.1, "b": float("nan")}}
    assert not criteria(w)[-1][1]


def test_salto_e_notizia(data):
    """Un salto con volumi dà un segnale; un crollo con volumi è una notizia ed esclude l'inversione."""
    hs, index, members, i = data
    calm = {t: h for t, h in hs.items() if t not in ("T01", "T02")}
    for t, k in (("T01", 1.10), ("T02", 0.85)):
        b = hs[t].bars.copy()
        b.loc[i[-1], ["open", "low"]] = b["close"].iloc[-2] * min(k, 1)
        b.loc[i[-1], ["high", "close"]] = b["close"].iloc[-2] * max(k, 0.85) + 1e-9
        b.loc[i[-1], "volume"] = b["volume"].iloc[-21:-1].median() * 5
        calm[t] = make_history(b)
    p = build("XMIL", calm, index, members, i)
    q = {"move": 2, "vol_mult": 3, "stop": 2, "target": 2}
    assert list(candidates(p, "salto", q).iloc[-1].dropna().index) == ["T01"]
    r = candidates(p, "inversione", {"q": 0.1, "vol_min": 0, "stop": 2, "target": 1}).iloc[-1].dropna()
    assert len(r) and "T02" not in r.index


def test_notizia_non_verificabile_esclude(data):
    hs, index, members, i = data
    q = {"q": 0.1, "vol_min": 0, "stop": 2, "target": 1}
    hole = make_history(index.bars.drop(i[-3]))
    c = candidates(build("XMIL", hs, hole, members, i), "inversione", q)
    assert not c.iloc[-1].notna().any() and c.iloc[-10].notna().any()
