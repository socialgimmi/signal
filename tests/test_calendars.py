import datetime as dt

import pytest

from engine.calendars import add_sessions, close_time, last_completed_session, sessions

D = dt.date


def test_festivita_diverse():
    mi, ny = (set(sessions(m, D(2026, 1, 1), D(2026, 12, 31)).date) for m in ("XMIL", "XNYS"))
    assert D(2026, 5, 1) not in mi and D(2026, 5, 1) in ny        # festa del lavoro
    assert D(2026, 11, 26) in mi and D(2026, 11, 26) not in ny    # Thanksgiving
    assert D(2026, 12, 24) not in mi and D(2026, 12, 24) in ny
    assert D(2026, 12, 31) not in mi and D(2026, 12, 31) in ny


def test_milano_2027_corretto():
    mi = set(sessions("XMIL", D(2027, 1, 1), D(2027, 12, 31)).date)
    assert {D(2027, 12, 24), D(2027, 12, 31)} <= mi
    assert not {D(2027, 1, 1), D(2027, 3, 26), D(2027, 3, 29)} & mi


def test_mezza_seduta_new_york():
    assert close_time("XNYS", D(2026, 11, 27)).hour == 18  # 13:00 a New York
    before = dt.datetime(2026, 11, 27, 18, 30, tzinfo=dt.UTC)
    assert last_completed_session("XNYS", before) == D(2026, 11, 25)
    assert last_completed_session("XNYS", before + dt.timedelta(minutes=20)) == D(2026, 11, 27)


@pytest.mark.parametrize(("day", "mi", "ny"), [
    (D(2026, 3, 6), "16:30", "21:00"),    # entrambe ora solare
    (D(2026, 3, 16), "16:30", "20:00"),   # solo USA in ora legale
    (D(2026, 4, 7), "15:30", "20:00"),    # entrambe
    (D(2026, 10, 28), "16:30", "20:00"),  # solo USA
    (D(2026, 11, 4), "16:30", "21:00"),
])
def test_ora_legale_sfasata(day, mi, ny):
    assert f"{close_time('XMIL', day):%H:%M}" == mi
    assert f"{close_time('XNYS', day):%H:%M}" == ny


def test_seduta_in_corso_non_conclusa():
    assert last_completed_session("XMIL", dt.datetime(2026, 12, 28, 13, tzinfo=dt.UTC)) == D(2026, 12, 23)
    with pytest.raises(ValueError):
        last_completed_session("XMIL", dt.datetime(2026, 12, 28, 13))  # noqa: DTZ001


def test_calendario_scaduto_non_tace():
    with pytest.raises(ValueError):
        last_completed_session("XMIL", dt.datetime(2028, 1, 10, tzinfo=dt.UTC))


def test_quinta_seduta():
    assert add_sessions("XMIL", D(2026, 12, 21), 4) == D(2026, 12, 29)
