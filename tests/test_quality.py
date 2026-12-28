
import pandas as pd
import pytest

from engine.providers.base import SourceError
from engine.providers.http import Client
from engine.quality import Reason, evaluate, market_publishable, reasons_at

from .helpers import make_actions, make_bars, make_history, make_sessions

W = 40


def run(bars, actions=None, other=None, idx=None):
    idx = make_sessions() if idx is None else idx
    return reasons_at(evaluate(make_history(bars, actions), idx, W, "XMIL", other), idx[-1])


def test_titolo_valido():
    assert run(make_bars(make_sessions())) == []


def test_barra_mancante():
    i = make_sessions()
    assert run(make_bars(i).drop(i[-10])) == [Reason.MISSING_SESSION]


def test_barra_mancante_fuori_finestra():
    i = make_sessions()
    assert run(make_bars(i).drop(i[2])) == []


def test_ultima_barra_vecchia():
    i = make_sessions()
    assert run(make_bars(i).iloc[:-1]) == [Reason.STALE_LAST_BAR]


def test_seduta_in_corso_scartata():
    i = make_sessions()
    today = pd.DatetimeIndex([pd.Timestamp("2026-12-28")])
    assert run(pd.concat([make_bars(i), make_bars(today, [1.0])])) == []


def test_data_duplicata():
    b = make_bars(make_sessions())
    assert run(pd.concat([b, b.iloc[[-5]]]).sort_index()) == [Reason.DUPLICATE_DATE]


def test_barra_incoerente():
    b = make_bars(make_sessions())
    b.iloc[-3, b.columns.get_loc("low")] = 105.0
    assert run(b) == [Reason.INCONSISTENT_BAR]


def test_prezzo_negativo():
    b = make_bars(make_sessions())
    b.iloc[-3, :4] = -1.0
    assert Reason.INCONSISTENT_BAR in run(b)


def test_volume_zero():
    b = make_bars(make_sessions())
    b.iloc[-3, 4] = 0
    assert run(b) == [Reason.ZERO_VOLUME]


def test_prezzo_anomalo():
    i = make_sessions()
    assert run(make_bars(i, [100.0] * 50 + [130.0] * 10)) == [Reason.UNEXPLAINED_MOVE]


def test_prezzo_anomalo_confermato_da_seconda_fonte():
    b = make_bars(make_sessions(), [100.0] * 50 + [130.0] * 10)
    assert run(b, other=make_history(b.copy())) == []


def test_split_spiega_la_variazione():
    i = make_sessions()
    b = make_bars(i, [100.0] * 50 + [50.0] * 10)
    assert run(b) == [Reason.UNEXPLAINED_MOVE]
    assert run(b, make_actions((i[50], "split", 2.0))) == []


def test_fonti_discordanti():
    i = make_sessions()
    b = make_bars(i)
    assert run(b, other=make_history(make_bars(i, [100.0] * 59 + [100.6]))) == [Reason.SOURCE_MISMATCH]
    assert run(b, other=make_history(make_bars(i, [100.0] * 59 + [100.4]))) == []


def test_illiquido():
    assert run(make_bars(make_sessions(), volume=1000)) == [Reason.ILLIQUID]


def test_nessun_uso_di_barre_future():
    """I motivi alla seduta T non cambiano se arrivano barre successive."""
    i = make_sessions(60)
    b = make_bars(i, [100.0] * 55 + [200.0] * 5)
    full = evaluate(make_history(b), i, W, "XMIL").loc[: i[54]]
    cut = evaluate(make_history(b.iloc[:55]), i[:55], W, "XMIL")
    pd.testing.assert_frame_equal(full, cut, check_freq=False)


def test_soglia_90_per_cento():
    ok, bad, small = [], [Reason.MISSING_SESSION], [Reason.ILLIQUID]
    assert market_publishable({str(n): ok if n < 9 else bad for n in range(10)}) == (True, 0.9)
    assert not market_publishable({str(n): ok if n < 8 else bad for n in range(10)})[0]
    assert market_publishable({str(n): small for n in range(10)})[0]
    assert not market_publishable({})[0]


def test_fonte_non_raggiungibile(monkeypatch):
    waits = []

    def refuse(*a, **k):
        raise OSError

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(SourceError):
        Client(0, sleep=waits.append).get_json("https://example.invalid")
    assert [w for w in waits if w] == [5, 15, 45]
