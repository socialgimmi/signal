import datetime as dt

import pytest

from engine.costs import CostModel, TaxStatus

ISSUERS = {"ENI.MI": {"seat_country": "IT", "mef_exempt": "no"},
           "PIC.MI": {"seat_country": "IT", "mef_exempt": "yes"},
           "RACE.MI": {"seat_country": "NL", "mef_exempt": ""}}
M = CostModel(issuers=ISSUERS)
D26, D27 = dt.date(2026, 6, 1), dt.date(2027, 1, 4)


@pytest.mark.parametrize(("ticker", "market", "tax", "status"), [
    ("ENI.MI", "XMIL", 0.002, TaxStatus.TAXED),
    ("PIC.MI", "XMIL", 0.0, TaxStatus.SMALL),
    ("RACE.MI", "XMIL", 0.0, TaxStatus.FOREIGN),
    ("BOH.MI", "XMIL", 0.002, TaxStatus.UNVERIFIED),
    ("AAPL", "XNYS", 0.0, TaxStatus.NOT_ITALIAN_MARKET),
])
def test_a_chi_si_applica(ticker, market, tax, status):
    c = M.at(ticker, market, D26)
    assert (c.tax, c.tax_status) == (tax, status)


@pytest.mark.parametrize(("day", "rate"), [
    (dt.date(2025, 12, 31), 0.001), (dt.date(2026, 1, 1), 0.002), (dt.date(2026, 12, 31), 0.002),
    (dt.date(2027, 1, 1), 0.004)])
def test_aliquota_per_data(day, rate):
    assert M.ftt_rate(day)[0] == rate


def test_solo_acquisto_e_aliquota_in_attesa_segnalata():
    c = M.at("ENI.MI", "XMIL", D27)
    assert c.buy == pytest.approx(0.006) and c.sell == pytest.approx(0.002)
    assert c.tax_pending and not M.at("ENI.MI", "XMIL", D26).tax_pending
    assert not M.at("RACE.MI", "XMIL", D27).tax_pending


def test_slippage_raddoppiato():
    assert M.at("AAPL", "XNYS", D26, 2).buy == pytest.approx(0.002)


def test_validazione_usa_l_aumento_in_attesa():
    assert M.ftt_rate(M.validation_date(dt.date(2026, 12, 28)))[0] == 0.004
