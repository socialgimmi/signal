import datetime as dt
import json

import numpy as np
import pytest

from engine import publish
from engine.costs import CostModel
from engine.lifecycle import next_state
from engine.panel import build
from engine.providers.base import History, SourceError
from engine.store import Store, validate
from engine.strategies import candidates
from engine.trades import STATUS, net_returns, run_strategy, simulate
from engine.universe import BENCHMARK

from .test_backtest import random_panel

Q = {"trend": 100, "rsi_max": 60, "stop": 2, "target": 2}
ENTRY = {"market": "XMIL", "family": "ritracciamento", "state": "prova", "params": Q, "since": "2026-09-01",
         "expected_mean": 0.001}


class Fake:
    name = "Fonte di prova"

    def __init__(self, hs, index, broken=()):
        self.hs, self.index, self.broken, self.calls = hs, index, set(broken), 0

    def daily(self, ticker, start, end):
        self.calls += 1
        if ticker in self.broken:
            raise SourceError("HTTP 500")
        h = self.index if ticker in BENCHMARK.values() else self.hs[ticker]
        a = h.actions[(h.actions["date"] <= str(end)) & (h.actions["date"] >= str(start))].reset_index(drop=True)
        return History(ticker, self.name, dt.datetime.now(dt.UTC), h.bars.loc[str(start):str(end)], a)


def evening(session, hour=20):
    return dt.datetime.combine(session.date(), dt.time(hour), dt.UTC)


@pytest.fixture(scope="module")
def data():
    return random_panel()


def go(store, provider, data, now, previous=None, registry=(ENTRY,)):
    return publish.process("XMIL", now, store, list(registry), CostModel(), {t: t for t in data[0]}, provider, None,
                           previous)


def test_produzione_uguale_al_backtest_e_idempotente(data, tmp_path):
    """Giorno per giorno: stessi segnali e stessi esiti del backtest, anche ripetendo ogni esecuzione."""
    hs, index, members, i = data
    provider, store, previous = Fake(hs, index), Store(tmp_path), None
    days = i[-13:]
    for s in days:
        previous, result = go(store, provider, data, evening(s), previous)
        assert result == "ok"
        files = {p: p.read_bytes() for p in tmp_path.rglob("*.json")}
        calls = provider.calls
        assert go(store, provider, data, evening(s, 21), previous)[1] == "già elaborata"
        assert provider.calls == calls
        if s == days[-1]:
            go(store, provider, data, evening(s, 21), None)  # anche se lo stato è andato perso
        assert files == {p: p.read_bytes() for p in tmp_path.rglob("*.json")}

    panel = build("XMIL", hs, index, members, i)
    scores = candidates(panel, "ritracciamento", Q)
    scores.loc[: i[-14]] = float("nan")
    o, columns = simulate(panel, 2, 2), list(panel.eligible.columns)
    expected = run_strategy(scores, o, columns)
    published = store.signals("XMIL")
    assert len(published) > 20
    assert {(s["signal_session"], s["ticker"]) for s in published} == {
        (str(i[r].date()), columns[k]) for r, k in expected}
    outcomes, costs = store.outcomes("XMIL"), CostModel()
    c = [costs.at(t, "XMIL", dt.date(2026, 12, 1)) for t in columns]
    net = net_returns(o, *(np.array([getattr(x, side) for x in c]) for side in ("buy", "sell")))
    closed = 0
    for r, k in expected:
        got = outcomes.get(f"XMIL-{i[r].date()}-{columns[k]}-ritracciamento")
        if o.status[r, k] == 0:
            assert got is None
            continue
        assert got["status"] == STATUS[o.status[r, k]]
        if got["net_return"] is not None:
            closed += 1
            assert got["net_return"] == pytest.approx(net[r, k], abs=2e-5)
    assert closed > 5


def test_un_segnale_non_si_sovrascrive(data, tmp_path):
    store = Store(tmp_path)
    go(store, Fake(*data[:2]), data, evening(data[3][-1]))
    with pytest.raises(FileExistsError):
        store.add_signals("XMIL", data[3][-1].date(), "2026-12-23T20:00:00Z", [])


def test_valgono_i_segnali_pubblicati(data, tmp_path):
    """Ripresa dopo un'interruzione: con dati rivisti dalla fonte i segnali restano quelli già pubblicati."""
    session = data[3][-1]
    Store(tmp_path).add_signals("XMIL", session.date(), "2026-12-23T19:00:00Z", [])
    status, _ = go(Store(tmp_path), Fake(*data[:2]), data, evening(session))
    assert status["new_signals"] == 0 and status["open_prices"] == {} and Store(tmp_path).signals("XMIL") == []


def test_fonte_non_raggiungibile(data, tmp_path):
    broken = list(data[0])[:4]
    status, result = go(Store(tmp_path), Fake(*data[:2], broken), data, evening(data[3][-1]))
    assert result == "non pubblicabile" and status["excluded"]["SOURCE_UNREACHABLE"] == 4
    assert status["processed_session"] is None and not list(tmp_path.rglob("*.json"))
    # Il recupero, con la fonte tornata, pubblica normalmente.
    assert go(Store(tmp_path), Fake(*data[:2], broken[:1]), data, evening(data[3][-1], 22), status)[1] == "ok"


def test_troppo_tardi(data, tmp_path):
    """Dopo l'apertura della seduta di ingresso il segnale non è più eseguibile."""
    status, result = go(Store(tmp_path), Fake(*data[:2]), data, dt.datetime(2026, 12, 28, 9, tzinfo=dt.UTC))
    assert result == "troppo tardi" and status["new_signals"] == 0 and Store(tmp_path).signals("XMIL") == []


def test_strategia_bocciata_non_pubblica(data, tmp_path):
    status, _ = go(Store(tmp_path), Fake(*data[:2]), data, evening(data[3][-1]),
                   registry=[{**ENTRY, "state": "bocciata"}])
    assert status["new_signals"] == 0 and "Nessuna strategia" in status["message"]


def test_esecuzione_completa_e_schema(data, tmp_path):
    hs, index, *_ = data
    now = evening(data[3][-1], 15)  # New York ancora aperta: si elabora la sua seduta precedente
    out = publish.run(tmp_path, now, Fake(hs, index), lambda m: None, [{**ENTRY, "state": "bocciata"}], CostModel(),
                      lambda m: {t: t for t in hs})
    validate("status", out)
    text = (tmp_path / "status.json").read_text()
    publish.run(tmp_path, now, Fake(hs, index), lambda m: None, [{**ENTRY, "state": "bocciata"}], CostModel(),
                lambda m: {t: t for t in hs})
    assert json.loads(text)["markets"][0] == json.loads((tmp_path / "status.json").read_text())["markets"][0]


def test_registro_reale_coerente():
    registry = json.loads((publish.CONFIG / "strategies.json").read_text())
    assert len(registry) == 8 and {e["state"] for e in registry} == {"bocciata"}


def test_ciclo_di_vita():
    up, down = [0.01, -0.005, 0.012] * 20, [-0.01, 0.005] * 30
    rows = list(range(60))
    assert next_state("prova", 0.005, up, rows, 80) == "attiva"
    assert next_state("prova", 0.005, up, rows[:60], 59 + 1) == "attiva"
    assert next_state("prova", 0.005, up[:29], rows[:29], 80) == "prova"
    assert next_state("prova", 0.005, up[:40], rows[:40], 59) == "prova"
    assert next_state("prova", 0.05, up, rows, 80) == "prova"  # molto sotto le attese
    assert next_state("prova", 0.001, down, rows, 80) == "prova"
    assert next_state("attiva", 0.005, up + down[:50], list(range(110)), 120) == "prova"
    assert next_state("bocciata", 0.005, up, rows, 80) == "bocciata"
