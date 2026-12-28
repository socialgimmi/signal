"""Costi di negoziazione. Ogni funzione restituisce frazioni del controvalore."""
import csv
import datetime as dt
import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

CONFIG = Path(__file__).parent / "config"


class TaxStatus(StrEnum):
    TAXED = "soggetta"
    FOREIGN = "esente: sede estera"
    SMALL = "esente: capitalizzazione"
    NOT_ITALIAN_MARKET = "non applicabile"
    UNVERIFIED = "non verificata"  # si applica comunque l'imposta


@dataclass(frozen=True)
class Costs:
    buy: float
    sell: float
    tax: float
    tax_status: TaxStatus
    tax_pending: bool  # aliquota non ancora legge


def load_issuers(path: Path = CONFIG / "issuers.csv") -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as f:
        return {r["ticker"]: r for r in csv.DictReader(f)}


def tax_status(ticker: str, market: str, issuers: dict[str, dict[str, str]], year: int,
               mef_years: list[int]) -> TaxStatus:
    """Decide l'emittente (sede legale ed elenco MEF), mai la sola quotazione a Milano."""
    if market != "XMIL":
        return TaxStatus.NOT_ITALIAN_MARKET
    row = issuers.get(ticker)
    if row is None or not row["seat_country"]:
        return TaxStatus.UNVERIFIED
    if row["seat_country"] != "IT":
        return TaxStatus.FOREIGN
    if year not in mef_years:
        return TaxStatus.UNVERIFIED
    return TaxStatus.SMALL if str(year) in row["exempt_years"].split(";") else TaxStatus.TAXED


class CostModel:
    def __init__(self, path: Path = CONFIG / "costs.toml", issuers: dict[str, dict[str, str]] | None = None):
        cfg = tomllib.loads(path.read_text(encoding="utf-8"))
        self.mef_years = cfg["mef_years"]
        self.market, self.ftt = cfg["market"], sorted(cfg["ftt"], key=lambda r: r["from"])
        self.issuers = load_issuers() if issuers is None else issuers

    def ftt_rate(self, date: dt.date) -> tuple[float, bool]:
        """Aliquota alla data. Se è solo in attesa di approvazione la si usa lo stesso, segnalandolo."""
        valid = [r for r in self.ftt if r["from"] <= date]
        return (valid[-1]["rate"], valid[-1]["status"] == "pending") if valid else (0.0, False)

    def at(self, ticker: str, market: str, date: dt.date, slippage_multiple: float = 1.0) -> Costs:
        rows = [r for r in self.market if r["code"] == market and r["from"] <= date]
        if not rows:
            raise ValueError(f"costi non definiti per {market} al {date}")
        row = max(rows, key=lambda r: r["from"])
        side = row["commission"] + row["slippage"] * slippage_multiple
        status = tax_status(ticker, market, self.issuers, date.year, self.mef_years)
        rate, pending = self.ftt_rate(date)
        tax = rate if status in (TaxStatus.TAXED, TaxStatus.UNVERIFIED) else 0.0
        return Costs(side + tax, side, tax, status, pending and tax > 0)

    def validation_date(self, today: dt.date) -> dt.date:
        """Data a cui leggere i costi per la validazione: oggi, o l'entrata in vigore di un aumento in attesa."""
        pending = [r["from"] for r in self.ftt if r["status"] == "pending"]
        return max([today, *pending])
