"""Rettifica unica per tutte le fonti: split e dividendi all'indietro, a partire da prezzi originali."""
import pandas as pd

PRICES = ["open", "high", "low", "close"]


def split_factor(index: pd.DatetimeIndex, actions: pd.DataFrame) -> pd.Series:
    """Azioni all'ultima data per ogni azione posseduta alla data della riga."""
    f = pd.Series(1.0, index=index)
    for a in actions[actions["kind"] == "split"].itertuples():
        f[index < a.date] *= a.value
    return f


def split_adjusted(bars: pd.DataFrame, actions: pd.DataFrame) -> pd.DataFrame:
    f = split_factor(pd.DatetimeIndex(bars.index), actions)
    out = bars.copy()
    out[PRICES] = bars[PRICES].div(f, axis=0)
    out["volume"] = bars["volume"] * f
    return out


def fully_adjusted(bars: pd.DataFrame, actions: pd.DataFrame) -> pd.DataFrame:
    """Prezzi rettificati per split e dividendi.

    Un evento successivo a T moltiplica tutte le barre fino a T per la stessa costante: indicatori
    basati su rapporti tra prezzi non cambiano, quindi calcolarli una volta non usa dati futuri.
    """
    idx = pd.DatetimeIndex(bars.index)
    out = split_adjusted(bars, actions)
    f = pd.Series(1.0, index=idx)
    for a in actions[actions["kind"] == "dividend"].itertuples():
        before = idx < a.date
        closes = bars["close"][before].dropna()
        if len(closes):
            previous = float(closes.iloc[-1])
            # Dividendo per azione nuova: se lo split è nello stesso giorno, anche il prezzo va riportato.
            for s in actions[(actions["kind"] == "split") & (actions["date"] == a.date)].itertuples():
                previous /= s.value
            if 0 < a.value < previous:
                f[before] *= 1 - a.value / previous
    out[PRICES] = out[PRICES].mul(f, axis=0)
    return out
