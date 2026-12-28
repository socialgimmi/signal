"""Validazione di un mercato dai dati in .cache/. Stampa e salva solo metriche, mai prezzi.

Il Deflated Sharpe conta i tentativi di tutti i giri di ricerca. Opzioni: --help
"""
import argparse
import datetime as dt
import json
import pickle
from pathlib import Path

import pandas as pd

from engine import calendars
from engine.costs import CostModel
from engine.panel import WINDOW, build
from engine.quality import evaluate
from engine.universe import BENCHMARK, membership, tickers
from engine.validation import FAMILIES, FINAL_END, FINAL_START, Lab, all_trials, criteria, final_test, walk_forward

START = dt.date(2014, 6, 2)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("market", choices=["XMIL", "XNYS"])
    a.add_argument("--study", type=int, choices=[1, 2], default=1, help="giro di ricerca")
    a.add_argument("--mode", choices=["data", "walk-forward", "final"], default="data",
                   help="data: solo qualità, nessun rendimento; final: anche il test finale, una sola volta")
    a.add_argument("--overwrite", action="store_true", help="riscrive un risultato già salvato")
    args = a.parse_args()
    market, study, final = args.market, args.study, args.mode == "final"
    folder, out = Path(".cache/prices") / market, Path("research")
    target = out / f"results_{market}{'' if study == 1 else f'_{study}'}{'_final' if final else ''}.json"
    if args.mode != "data" and target.exists() and not args.overwrite:
        raise SystemExit(f"{target} esiste già")
    files = {p.stem: p for p in folder.glob("*.pkl")}
    load = {t: pickle.loads(p.read_bytes()) for t, p in files.items()}  # file creati da scripts/download.py
    index = load.pop(BENCHMARK[market])
    sessions = calendars.sessions(market, START, FINAL_END.date())
    if not final:  # il periodo del test finale non entra nemmeno in memoria
        sessions = sessions[sessions < FINAL_START]
    wanted = tickers(market)
    histories = {t: load[t] for t in wanted if t in load and len(load[t].bars)}
    members = membership(market, sessions, wanted)
    panel = build(market, histories, index, members, sessions)

    active = sessions >= pd.Timestamp("2016-01-01")
    started = pd.DataFrame({t: sessions >= h.bars.index.min() for t, h in histories.items()}, index=sessions)
    expected, present = members.sum(axis=1), (members[list(histories)] & started).sum(axis=1)
    used = panel.index_close[active]
    data: dict = {
        "tickers_wanted": len(wanted), "tickers_with_data": len(histories),
        "missing": sorted(set(wanted) - set(histories)),
        "coverage_by_year": {int(y): round(float(v), 3) for y, v in
                             (present / expected)[active].groupby(sessions[active].year).mean().items()},
        "sessions": int(active.sum()), "sessions_publishable": int((panel.valid_share[active] >= 0.9).sum()),
        "publishable_by_year": {int(y): round(float(v), 3) for y, v in
                                (panel.valid_share[active] >= 0.9).groupby(sessions[active].year).mean().items()},
        "eligible_mean": round(float(panel.eligible[active].sum(axis=1).mean()), 1),
        "index_missing": int(used.isna().sum()), "window": WINDOW,
    }
    out.mkdir(exist_ok=True)
    if args.mode == "data":
        reasons: dict = {}
        for t, h in histories.items():
            listed = (sessions >= h.bars.index.min()).cumsum() >= WINDOW
            keep = active & listed & members[t].to_numpy()
            f = evaluate(h, sessions, WINDOW, market)[keep]
            for y, row in f.groupby(f.index.year).sum().iterrows():
                for r, n in row.items():
                    reasons.setdefault(int(y), {}).setdefault(str(r), 0)
                    reasons[int(y)][str(r)] += int(n)
            zero = h.bars["volume"].eq(0) & h.bars.index.isin(sessions)
            if zero.any():
                data.setdefault("zero_volume_bars", {})[t] = int(zero.sum())
        days = members[list(histories)][active].groupby(sessions[active].year).sum().sum(axis=1)
        data["excluded_share_by_year"] = {y: {r: round(n / days[y], 3) for r, n in v.items() if n}
                                          for y, v in sorted(reasons.items())}
        data["index_missing_dates"] = [str(d.date()) for d in used.index[used.isna()]][:20]
        print(json.dumps(data, ensure_ascii=False))
        return
    costs = CostModel()
    lab = Lab(panel, costs, costs.validation_date(dt.date(2026, 12, 28)))
    trials = all_trials(lab)
    sharpes = [t["sharpe_daily"] for t in trials.values()]
    result: dict = {"market": market, "study": study, "trials": len(trials),
                    "cost_date": str(lab.cost_date), "data": data, "strategies": {}}
    for family, spec in FAMILIES.items():
        if spec.study != study or market not in spec.markets:
            continue
        w = walk_forward(lab, family, sharpes)
        w["criteria"] = criteria(w)
        w["passed_1_7"] = all(ok for _, ok in w["criteria"])
        result["strategies"][family] = w
        lock = out / "final_test.lock"
        done = lock.read_text().split() if lock.exists() else []
        if final and w["passed_1_7"] and f"{market}/{family}" not in done:
            with lock.open("a") as f:
                f.write(f"{market}/{family}\n")
            w["final"] = final_test(lab, family)
    rows = [{"market": market, "family": f, "config": n, "params": json.dumps(t["params"]), "trades": t["trades"],
             "mean_net": f"{t['mean']:.6f}", "profit_factor": f"{t['profit_factor']:.3f}",
             "sharpe_daily": f"{t['sharpe_daily']:.4f}"} for (f, n), t in trials.items() if FAMILIES[f].study == study]
    result["experiments"] = rows
    text = json.dumps(result, indent=1, ensure_ascii=False, default=float)
    target.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
