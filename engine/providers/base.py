"""Interfaccia comune delle fonti. Le strategie non sanno da quale fonte arrivano i dati."""
import datetime as dt
from dataclasses import dataclass
from typing import Protocol

import pandas as pd

BAR_COLUMNS = ["open", "high", "low", "close", "volume"]
ACTION_COLUMNS = ["date", "kind", "value"]


class SourceError(Exception):
    """Fonte non raggiungibile o risposta non valida."""


@dataclass(frozen=True)
class History:
    """`bars`: prezzi NON rettificati, indice = seduta. Possono contenere duplicati: li trova quality.py.

    `actions`: date (stacco), kind ("split" o "dividend"), value (azioni nuove per vecchia, o importo
    originale per azione).
    """
    ticker: str
    source: str
    retrieved_at: dt.datetime
    bars: pd.DataFrame
    actions: pd.DataFrame


@dataclass(frozen=True)
class Quote:
    ticker: str
    source: str
    price: float
    at: dt.datetime
    delay_minutes: int


class DataProvider(Protocol):
    name: str

    def daily(self, ticker: str, start: dt.date, end: dt.date) -> History: ...

    def quote(self, ticker: str) -> Quote: ...
