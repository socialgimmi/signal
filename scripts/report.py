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


def tables(w: dict, cols: list[tuple[str, str]]) -> tuple[str, str]:
    """Tabella dei criteri e tabella dei dettagli per le strategie indicate."""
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
        found = [w[c]["by_year"].get(y) for c in cols]
        cells = [f"{pct(v[1])} ({v[0]})" if v else "-" for v in found]
        extra.append(f"| {y}, media netta (operazioni) | " + " | ".join(cells) + " |")
    return "\n".join(lines), "\n".join(extra)


def main() -> None:
    res = {k: json.loads((R / f"results_{k}.json").read_text(encoding="utf-8")) for k in ("XMIL", "XNYS", "XNYS_2")}
    first = {(m, f): x for m in NAMES for f, x in res[m]["strategies"].items()}
    second = {("XNYS", f): x for f, x in res["XNYS_2"]["strategies"].items()}
    (lines, extra), (lines2, extra2) = tables(first, list(first)), tables(second, list(second))
    quality = ["| | Italia | USA |", "|---|---|---|"]
    d = [res[m]["data"] for m in NAMES]
    for label, a, b in (("Titoli con storico", "tickers_with_data", "tickers_wanted"),
                        ("Sedute pubblicabili", "sessions_publishable", "sessions")):
        quality.append(f"| {label} | " + " | ".join(f"{x[a]} su {x[b]}" for x in d) + " |")
    for y in d[0]["publishable_by_year"]:
        quality.append(f"| Quota pubblicabile {y} | "
                       + " | ".join(num(x["publishable_by_year"][y] * 100, 0) + "%" for x in d) + " |")
    text = (R / "report_template.md").read_text(encoding="utf-8")
    for key, block in (("CRITERI", lines), ("DETTAGLI", extra), ("CRITERI2", lines2), ("DETTAGLI2", extra2),
                       ("DATI", "\n".join(quality))):
        text = text.replace(f"<!-- {key} -->", block)
    (R / "report.md").write_text(text.replace("<!-- FINALE -->", f"{FINAL_START:%Y-%m-%d}"), encoding="utf-8")
    rows = [{"study": x.get("study", 1), **r} for x in res.values() for r in x["experiments"]]
    with (R / "experiments.csv").open("w", newline="", encoding="utf-8") as fh:
        out = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
