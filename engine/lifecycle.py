"""Passaggi tra prova e attiva, secondo SPEC.md. Una strategia bocciata non cambia mai stato da sola."""
import numpy as np

from .validation import bootstrap_interval

MIN_SESSIONS, MIN_CLOSED, LAST = 60, 30, 50


def next_state(state: str, expected_mean: float | None, returns: list[float], rows: list[int], sessions: int) -> str:
    """`returns`: rendimenti netti dei segnali chiusi, in ordine; `rows`: seduta del segnale contata dalla prova.

    `sessions`: sedute trascorse dall'inizio della prova.
    """
    r = np.array(returns)
    if state == "attiva" and len(r) and r[-LAST:].mean() < 0:
        return "prova"
    if state == "prova" and sessions >= MIN_SESSIONS and len(r) >= MIN_CLOSED and expected_mean is not None:
        low, high = bootstrap_interval(np.array(rows), r, (0, sessions))
        # Dopo un ritorno in prova servono anche gli ultimi 50 segnali in positivo, o lo stato oscillerebbe.
        if r.mean() > 0 and r[-LAST:].mean() > 0 and high >= expected_mean:
            return "attiva"
    return state
