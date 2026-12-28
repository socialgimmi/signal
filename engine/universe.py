"""Composizione dei mercati. USA: storica. Italia: solo quella attuale, con survivorship bias dichiarato."""
import datetime as dt

import index_constitution as ic
import pandas as pd

from .costs import load_issuers

US_RELIABLE_FROM = dt.date(2016, 1, 1)
BENCHMARK = {"XMIL": "FTSEMIB.MI", "XNYS": "^GSPC"}


def _us_history() -> pd.DataFrame:
    from importlib.resources import files
    with (files(ic) / "_data/history/sp500.csv").open("rb") as f:
        d = pd.read_csv(f, parse_dates=["opt_in", "opt_out"])
    d["symbol"] = d["symbol"].str.replace(".", "-", regex=False)
    return d


def tickers(market: str) -> list[str]:
    """Tutti i titoli che servono al backtest, compresi quelli usciti dall'indice."""
    if market == "XMIL":
        return sorted(load_issuers())
    d = _us_history()
    return sorted(d[d["opt_out"].isna() | (d["opt_out"] > pd.Timestamp(US_RELIABLE_FROM))]["symbol"].unique())


def membership(market: str, sessions: pd.DatetimeIndex, columns: list[str]) -> pd.DataFrame:
    """Vero se il titolo apparteneva all'indice in quella seduta."""
    if market == "XMIL":
        return pd.DataFrame(True, index=sessions, columns=columns)
    out = pd.DataFrame(False, index=sessions, columns=columns)
    for r in _us_history().itertuples():
        if r.symbol in out.columns:
            inside = (sessions >= r.opt_in) & (pd.isna(r.opt_out) | (sessions < r.opt_out))
            out.loc[inside, r.symbol] = True
    return out


def current(market: str) -> dict[str, str]:
    """Titoli di oggi con il nome della società."""
    if market == "XMIL":
        return {t: r["company"] for t, r in load_issuers().items()}
    return {r["symbol"].replace(".", "-"): r["name"] for r in ic.latest("sp500").to_dict("records")}
