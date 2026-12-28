"""Esecuzione quotidiana: controlla quali mercati hanno chiuso, elabora la seduta e aggiorna i JSON."""
import datetime as dt
import json
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import calendars
from .costs import CONFIG, CostModel, TaxStatus
from .lifecycle import next_state
from .panel import WINDOW, Panel, build
from .providers.alpaca import Alpaca
from .providers.base import DataProvider, History, SourceError
from .providers.yahoo import Yahoo
from .quality import Reason, evaluate, reasons_at
from .store import ROOT, Store, read, stamp, write
from .strategies import FAMILIES, TEXTS, atr_pct, candidates, pick
from .trades import CANCELLED, HOLD, PENDING, STATUS, follow, levels, net_returns
from .universe import BENCHMARK, current

LOAD = WINDOW + 5
CURRENCY = {"XMIL": "EUR", "XNYS": "USD"}
OPENING = {"XMIL": dt.time(9, 0), "XNYS": dt.time(9, 30)}
UPCOMING = 15


@dataclass
class Loaded:
    panel: Panel
    index: History
    reasons: dict[str, list[Reason]]
    second: dict[str, History]
    sources: list[str]
    retrieved_at: dt.datetime


def load(market: str, session: dt.date, names: list[str], first: DataProvider,
         second: DataProvider | None, extra: frozenset[str] = frozenset()) -> Loaded:
    """`extra`: titoli usciti dall'indice con un segnale ancora aperto. Si seguono, ma non danno nuovi segnali."""
    sessions = calendars.sessions(market, session - dt.timedelta(days=int(LOAD * 1.7)), session)[-LOAD:]
    start = sessions[0].date()
    index = first.daily(BENCHMARK[market], start, session)  # senza indice non si elabora il mercato
    histories, others, reasons = {}, {}, {}
    for t in [*names, *sorted(extra)]:
        try:
            histories[t] = first.daily(t, start, session)
        except SourceError:
            if t not in extra:
                reasons[t] = [Reason.SOURCE_UNREACHABLE]
            continue
        if second is not None:
            try:
                others[t] = second.daily(t, start, session)
            except SourceError:
                pass  # il titolo resta "fonte singola"
    members = pd.DataFrame(True, index=sessions, columns=sorted(histories))
    members[[t for t in members if t in extra]] = False
    panel = build(market, histories, index, members, sessions, others, unreachable=len(reasons))
    for t in names:
        if t not in histories:
            continue
        h = histories[t]
        reasons[t] = reasons_at(evaluate(h, sessions, WINDOW, market, others.get(t)), sessions[-1])
    sources = [first.name, *([second.name] if second is not None and others else [])]
    return Loaded(panel, index, reasons, others, sources, dt.datetime.now(dt.UTC))


def make_signal(data: Loaded, costs: CostModel, entry: dict, ticker: str, company: str) -> dict:
    p, market = data.panel, data.panel.market
    family, q, session = entry["family"], entry["params"], p.sessions[-1].date()
    k = p.eligible.columns.get_loc(ticker)
    stop, target, limit = (float(x[-1, k]) for x in levels(p, q["stop"], q["target"]))
    # px è rettificato solo per split futuri: all'ultima seduta coincide con il prezzo originale.
    close = float(p.raw_close[ticker].iloc[-1])
    entry_session = calendars.add_sessions(market, session, 1)
    c = costs.at(ticker, market, entry_session)
    gain = target * (1 - c.sell) / (close * (1 + c.buy)) - 1
    loss = 1 - stop * (1 - c.sell) / (close * (1 + c.buy))
    flags = ["EARNINGS_UNVERIFIED"]
    if ticker not in data.second:
        flags.append("SINGLE_SOURCE")
    if c.tax_status == TaxStatus.UNVERIFIED:
        flags.append("TAX_UNVERIFIED")
    if c.tax_pending:
        flags.append("TAX_PENDING")
    chart = p.raw_close[ticker].dropna().iloc[-60:]
    why, wrong = TEXTS[family]
    return {
        "id": f"{market}-{session}-{ticker}-{family}", "market": market, "ticker": ticker, "company": company,
        "currency": CURRENCY[market], "strategy": family, "strategy_label": FAMILIES[family].label,
        "strategy_state": entry["state"], "signal_session": str(session), "entry_session": str(entry_session),
        "exit_deadline_session": str(calendars.add_sessions(market, session, HOLD)),
        "last_close": round(close, 4), "max_entry": round(limit, 4), "stop": round(stop, 4),
        "target": round(target, 4), "atr": round(float(atr_pct(p)[ticker].iloc[-1]) * close, 4),
        "net_risk_reward": round(gain / loss, 2),
        "costs": {"buy": round(c.buy, 6), "sell": round(c.sell, 6), "tax": c.tax, "tax_status": str(c.tax_status)},
        "probability": None, "probability_note": "Probabilità non disponibile: manca una calibrazione fuori campione.",
        "reliability": "bassa" if len(flags) > 1 else "media", "flags": sorted(flags),
        "reasons": [why], "invalidation": wrong,
        "sources": [{"name": n, "retrieved_at": stamp(data.retrieved_at), "session": str(session)}
                    for n in data.sources if n == data.sources[0] or ticker in data.second],
        "chart": [{"d": str(d.date()), "c": round(float(v), 4)} for d, v in chart.items()],
    }


def settle(data: Loaded, costs: CostModel, open_signals: list[dict], now: dt.datetime) -> list[dict]:
    """Esito dei segnali aperti, con i livelli pubblicati e le stesse regole del backtest."""
    p, out = data.panel, []
    rows = {str(d.date()): i for i, d in enumerate(p.sessions)}
    columns = list(p.eligible.columns)
    factor = p.raw_close / p.px["close"]  # azioni di oggi per ogni azione di allora
    for s in open_signals:
        if s["ticker"] not in columns or s["signal_session"] not in rows:
            continue
        i, k = rows[s["signal_session"]], columns.index(s["ticker"])
        f = factor.iloc[:, k].ffill().bfill()
        grid = [np.full(p.eligible.shape, np.nan) for _ in range(3)]
        for g, name in zip(grid, ("stop", "target", "max_entry"), strict=True):
            g[i, k] = s[name] / f.iloc[i]
        o = follow(p, *grid)
        code = int(o.status[i, k])
        if code == PENDING:
            continue
        cancelled = code == CANCELLED
        end = i + (1 if cancelled else int(o.days[i, k]))
        c = costs.at(s["ticker"], p.market, p.sessions[i + 1].date())
        net = net_returns(o, np.full(len(columns), c.buy), np.full(len(columns), c.sell))[i, k]
        x = p.index_close
        benchmark = float(x.iloc[end] / x.iloc[i] - 1)
        out.append({
            "signal_id": s["id"], "status": STATUS[code],
            "entry_price": None if cancelled else round(float(o.entry[i, k] * f.iloc[i + 1]), 4),
            "exit_price": None if cancelled else round(float(o.exit[i, k] * f.iloc[end]), 4),
            "exit_session": str(p.sessions[end].date()), "net_return": None if cancelled else round(float(net), 6),
            "index_return": None if cancelled or np.isnan(benchmark) else round(benchmark, 6),
            "recorded_at": stamp(now)})
    return out


def current_state(entry: dict, store: Store, session: dt.date) -> str:
    """Stato della strategia ricavato dagli esiti pubblicati, quindi sempre riproducibile."""
    if entry["state"] == "bocciata":
        return "bocciata"
    market, outcomes = entry["market"], store.outcomes(entry["market"])
    days = [str(d.date()) for d in calendars.sessions(market, dt.date.fromisoformat(entry["since"]), session)]
    done = sorted((outcomes[s["id"]]["exit_session"], days.index(s["signal_session"]), outcomes[s["id"]]["net_return"])
                  for s in store.signals(market) if s["strategy"] == entry["family"] and s["id"] in outcomes
                  and outcomes[s["id"]]["net_return"] is not None and s["signal_session"] in days)
    state = "prova"
    for n in range(len(done) + 1):
        elapsed = days.index(done[n - 1][0]) + 1 if n and done[n - 1][0] in days else len(days)
        if n == len(done):
            elapsed = len(days)
        state = next_state(state, entry["expected_mean"], [r for *_, r in done[:n]], [i for _, i, _ in done[:n]],
                           elapsed)
    return state


def too_late(market: str, session: dt.date, now: dt.datetime) -> bool:
    """Un segnale vale solo se pubblicato prima dell'apertura in cui si dovrebbe entrare."""
    day = calendars.add_sessions(market, session, 1)
    return now >= dt.datetime.combine(day, OPENING[market], calendars.MARKETS[market])


def upcoming(market: str, now: dt.datetime) -> list[dict]:
    today = now.date()
    end = min(today + dt.timedelta(days=30), dt.date(2027, 12, 31))
    out = []
    for d in calendars.sessions(market, today - dt.timedelta(days=1), end):
        at = calendars.close_time(market, d.date()) + calendars.SETTLE
        if at > pd.Timestamp(now):
            out.append({"session": str(d.date()), "settled_at": stamp(at.to_pydatetime())})
    return out[:UPCOMING]


def process(market: str, now: dt.datetime, store: Store, registry: list[dict], costs: CostModel,
            names: dict[str, str], first: DataProvider, second: DataProvider | None,
            previous: dict | None) -> tuple[dict, str]:
    """Elabora l'ultima seduta conclusa. Ripetuta sulla stessa seduta non cambia nulla."""
    session = calendars.last_completed_session(market, now)
    base = {"market": market, "last_completed_session": str(session), "upcoming_closes": upcoming(market, now)}
    if previous and store.signals_path(market, session).exists() and previous["processed_session"] == str(session):
        return {**previous, **base}, "già elaborata"
    done = store.outcomes(market)
    open_before = [s for s in store.signals(market) if s["id"] not in done]
    extra = frozenset(s["ticker"] for s in open_before) - set(names)
    data = load(market, session, sorted(names), first, second, extra)
    share = float(data.panel.valid_share.fillna(0).iloc[-1])
    publishable = share >= 0.9
    excluded = Counter(str(r) for rs in data.reasons.values() for r in rs[:1])
    kept = {"processed_session": previous["processed_session"] if previous else None,
            "processed_at": previous["processed_at"] if previous else None}
    status = {**base, "publishable": publishable, "valid_share": round(share, 4), "tickers": len(names),
              "excluded": dict(sorted(excluded.items())), "new_signals": 0, "sources": data.sources,
              "open_prices": previous["open_prices"] if previous else {}}
    if not publishable:
        text = f"Solo il {share * 100:.0f}% dei titoli supera i controlli sui dati, meno del 90% richiesto."
        return {**status, **kept, "message": text}, "non pubblicabile"

    store.add_outcomes(market, session, settle(data, costs, open_before, now))
    done = store.outcomes(market)
    still_open = [s for s in store.signals(market) if s["id"] not in done and s["signal_session"] < str(session)]

    signals, late = [], too_late(market, session, now)
    live = [{**e, "state": current_state(e, store, session)} for e in registry if e["market"] == market]
    live = [e for e in live if e["state"] != "bocciata"]
    published = store.signals_path(market, session)
    if published.exists():  # valgono i segnali già pubblicati, anche se la fonte ha poi rivisto i dati
        signals = read(published, "signals_file")["signals"]
    elif not late:
        for e in live:
            busy = {s["ticker"] for s in still_open if s["strategy"] == e["family"]}
            row = candidates(data.panel, e["family"], e["params"]).iloc[-1]
            signals += [make_signal(data, costs, e, t, names[t]) for t in pick(row, busy)]
    if not published.exists():
        store.add_signals(market, session, stamp(now), signals)
    if signals:
        text = f"{len(signals)} nuovi segnali." if len(signals) > 1 else "Un nuovo segnale."
    elif not live:
        text = "Nessuna strategia ha superato la validazione: non si pubblicano segnali operativi."
    elif late:
        text = "Elaborazione riuscita dopo l'apertura successiva: nessun segnale pubblicato."
    else:
        text = "Nessun titolo soddisfa oggi le condizioni delle strategie."
    closes = {t: data.panel.raw_close[t].dropna() for t in {s["ticker"] for s in still_open + signals}
              if t in data.panel.raw_close}
    status["open_prices"] = {t: {"price": round(float(c.iloc[-1]), 4), "session": str(c.index[-1].date())}
                             for t, c in sorted(closes.items()) if len(c)}
    return ({**status, "processed_session": str(session), "processed_at": stamp(now), "message": text,
             "new_signals": len(signals)}, "troppo tardi" if late and live else "ok")


def run(folder: Path, now: dt.datetime, first: DataProvider, second: Callable[[str], DataProvider | None],
        registry: list[dict], costs: CostModel, universe: Callable[[str], dict[str, str]] = current) -> dict:
    path, store = folder / "status.json", Store(folder)
    old = read(path, "status") if path.exists() else {"markets": [], "runs": []}
    before = {m["market"]: m for m in old["markets"]}
    markets, runs, changed = [], list(old["runs"]), False
    for m in calendars.MARKETS:
        status, result = process(m, now, store, registry, costs, universe(m), first, second(m), before.get(m))
        markets.append(status)
        if result != "già elaborata":
            changed = True
            runs.append({"at": stamp(now), "market": m, "session": status["last_completed_session"], "result": result})
        print(m, status["last_completed_session"], result, status["message"], flush=True)
    data = {"schema_version": 1, "generated_at": stamp(now), "markets": markets,
            "strategies": [{"market": e["market"], "family": e["family"], "state": current_state(
                e, store, calendars.last_completed_session(e["market"], now))} for e in registry],
            "runs": runs[-30:]}
    if changed or not path.exists():
        write(path, "status", data)
    return data


def main() -> None:
    registry = json.loads((CONFIG / "strategies.json").read_text(encoding="utf-8"))

    def second(market: str) -> DataProvider | None:
        try:
            return Alpaca() if market == "XNYS" else None
        except SourceError as e:
            print("Seconda fonte assente:", e)
            return None

    data = run(ROOT / "data", dt.datetime.now(dt.UTC), Yahoo(), second, registry, CostModel())
    # Uscita con errore se un mercato non è aggiornato: il workflow apre una issue. I JSON restano validi.
    stale = [m["market"] for m in data["markets"] if m["processed_session"] != m["last_completed_session"]]
    if stale:
        sys.exit(f"Mercati non aggiornati: {', '.join(stale)}")


if __name__ == "__main__":
    main()
