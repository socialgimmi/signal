"""Matrici sedute x titoli usate da strategie, backtest e produzione."""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .adjust import fully_adjusted, split_adjusted, split_factor
from .providers.base import History
from .quality import MIN_VALID_SHARE, SELECTION, evaluate

WINDOW = 250


@dataclass(frozen=True)
class Panel:
    """`adj`: prezzi rettificati per split e dividendi, per gli indicatori.

    `px`: prezzi rettificati solo per split, per eseguire le operazioni. `raw_close`: prezzo originale.
    `eligible`: appartenenza all'indice, controlli superati e mercato pubblicabile in quella seduta.
    """
    market: str
    adj: dict[str, pd.DataFrame]
    px: dict[str, pd.DataFrame]
    dividends: pd.DataFrame
    raw_close: pd.DataFrame
    index_close: pd.Series
    eligible: pd.DataFrame
    valid_share: pd.Series

    @property
    def sessions(self) -> pd.DatetimeIndex:
        return pd.DatetimeIndex(self.eligible.index)

    def until(self, session: pd.Timestamp) -> "Panel":
        def cut(d: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
            return {k: v.loc[:session] for k, v in d.items()}
        return replace(self, adj=cut(self.adj), px=cut(self.px), dividends=self.dividends.loc[:session],
                       raw_close=self.raw_close.loc[:session], index_close=self.index_close.loc[:session],
                       eligible=self.eligible.loc[:session], valid_share=self.valid_share.loc[:session])


def build(market: str, histories: dict[str, History], index: History, members: pd.DataFrame,
          sessions: pd.DatetimeIndex, others: dict[str, History] | None = None,
          unreachable: int = 0) -> Panel:
    """`unreachable`: titoli attesi di cui la fonte non ha risposto. Contano come difetti nella quota del 90%."""
    names = sorted(histories)
    adj: dict[str, dict] = {c: {} for c in ("open", "high", "low", "close", "volume")}
    px: dict[str, dict] = {c: {} for c in ("open", "high", "low", "close")}
    raw, divs, good, sound, aged = {}, {}, {}, {}, {}
    for t in names:
        h = histories[t]
        flags = evaluate(h, sessions, WINDOW, market, (others or {}).get(t))
        good[t] = ~flags.any(axis=1)
        sound[t] = ~flags.drop(columns=list(SELECTION)).any(axis=1)
        # Un titolo quotato da meno di WINDOW sedute non è ammissibile, ma non è un difetto dei dati:
        # non entra nella quota del 90%. Le barre mancanti successive restano difetti.
        listed = sessions >= h.bars.index.min()
        aged[t] = pd.Series(listed.cumsum() >= WINDOW, index=sessions)
        bars = h.bars[~h.bars.index.duplicated()].reindex(sessions)
        a, s = fully_adjusted(bars, h.actions), split_adjusted(bars, h.actions)
        for c in adj:
            adj[c][t] = a[c]
        for c in px:
            px[c][t] = s[c]
        raw[t] = bars["close"]
        d = pd.Series(0.0, index=sessions)
        factor = split_factor(sessions, h.actions)
        for e in h.actions[h.actions["kind"] == "dividend"].itertuples():
            if e.date in d.index:
                d[e.date] += e.value / factor[e.date]
        divs[t] = d

    def frame(d: dict) -> pd.DataFrame:
        return pd.DataFrame(d, index=sessions, columns=names)

    inside = members.reindex(index=sessions, columns=names, fill_value=False).astype(bool)
    counted = inside & frame(aged).astype(bool)
    count = counted.sum(axis=1) + unreachable
    share = (frame(sound).astype(bool) & counted).sum(axis=1) / count.where(count > 0, np.nan)
    eligible = (frame(good).astype(bool) & inside).mul(share >= MIN_VALID_SHARE, axis=0).astype(bool)
    ib = index.bars[~index.bars.index.duplicated()]["close"].reindex(sessions)
    return Panel(market, {k: frame(v) for k, v in adj.items()}, {k: frame(v) for k, v in px.items()},
                 frame(divs), frame(raw), ib, eligible, share)
