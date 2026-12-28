"""Scrive research/report.md e research/experiments.csv dai file research/results_*.json."""
import csv
import json
from pathlib import Path

from engine.strategies import FAMILIES
from engine.validation import FINAL_START

R = Path("research")
NAMES = {"XMIL": "Italia", "XNYS": "USA"}


def pct(x: float) -> str:
    return f"{x * 100:+.2f}%".replace(".", ",")


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def main() -> None:
    res = {m: json.loads((R / f"results_{m}.json").read_text(encoding="utf-8")) for m in NAMES}
    cols = [(m, f) for m in NAMES for f in FAMILIES]
    w = {(m, f): res[m]["strategies"][f] for m, f in cols}
    values = [
        ("Operazioni fuori campione", ">= 200", lambda x: str(x["trades"])),
        ("Guadagno medio netto, limite inferiore al 95%", "> 0", lambda x: pct(x["ci"][0])),
        ("Profit factor netto", ">= 1,3", lambda x: num(x["profit_factor"])),
        ("Deflated Sharpe Ratio", ">= 0,95", lambda x: num(x["dsr"])),
        ("Percentile rispetto a ingressi casuali", "> 95", lambda x: num(x["random_percentile"], 1)),
        ("Guadagno medio con slippage doppio", "> 0", lambda x: pct(x["double_slippage_mean"])),
        ("Peggior guadagno medio con parametri ±20%", "> 0", lambda x: pct(min(x["varied"].values()))),
    ]
    head = "| | Soglia | " + " | ".join(f"{NAMES[m]}: {FAMILIES[f].label}" for m, f in cols) + " |"
    lines = [head, "|---|---|" + "---|" * len(cols)]
    for n, (label, threshold, show) in enumerate(values):
        cells = [f"{'✅' if w[c]['criteria'][n][1] else '❌'} {show(w[c])}" for c in cols]
        lines.append(f"| {label} | {threshold} | " + " | ".join(cells) + " |")
    finals = ["non eseguito" if "final" not in w[c] else "✅" if w[c]["final"]["passed"] else "❌" for c in cols]
    lines.append("| Test finale di 24 mesi | > 0 e >= 1,1 | " + " | ".join(finals) + " |")
    lines.append("| **Esito** | | " + " | ".join(
        "**promossa**" if w[c].get("final", {}).get("passed") else "**bocciata**" for c in cols) + " |")
    extra = ["| | " + " | ".join(f"{NAMES[m]}: {FAMILIES[f].label}" for m, f in cols) + " |",
             "|---|" + "---|" * len(cols)]
    for label, show in [
        ("Guadagno medio netto", lambda x: pct(x["mean"])),
        ("Media di ingressi casuali, netta", lambda x: pct(x["random_mean"])),
        ("Percentuale di successo", lambda x: num(x["win_rate"] * 100, 1) + "%"),
        ("Perdita massima", lambda x: num(x["max_drawdown"] * 100, 0) + "%"),
    ]:
        extra.append(f"| {label} | " + " | ".join(show(w[c]) for c in cols) + " |")
    years = sorted({y for c in cols for y in w[c]["by_year"]})
    for y in years:
        cells = [pct(w[c]["by_year"][y][1]) + f" ({w[c]['by_year'][y][0]})" if y in w[c]["by_year"] else "-" for c in cols]
        extra.append(f"| {y}, media netta (operazioni) | " + " | ".join(cells) + " |")
    quality = ["| | Italia | USA |", "|---|---|---|"]
    d = [res[m]["data"] for m in NAMES]
    quality.append("| Titoli con storico | " + " | ".join(f"{x['tickers_with_data']} su {x['tickers_wanted']}" for x in d)
                   + " |")
    quality.append("| Sedute pubblicabili | " + " | ".join(f"{x['sessions_publishable']} su {x['sessions']}" for x in d)
                   + " |")
    for y in d[0]["publishable_by_year"]:
        quality.append(f"| Quota pubblicabile {y} | "
                       + " | ".join(num(x["publishable_by_year"][y] * 100, 0) + "%" for x in d) + " |")
    text = (R / "report_template.md").read_text(encoding="utf-8")
    for key, block in (("CRITERI", lines), ("DETTAGLI", extra), ("DATI", quality)):
        text = text.replace(f"<!-- {key} -->", "\n".join(block))
    (R / "report.md").write_text(text.replace("<!-- FINALE -->", f"{FINAL_START:%Y-%m-%d}"), encoding="utf-8")
    rows = [r for m in NAMES for r in res[m]["experiments"]]
    with (R / "experiments.csv").open("w", newline="", encoding="utf-8") as fh:
        out = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
