"""Aggiorna universo italiano ed emittenti: composizione degli indici ed elenco MEF degli esenti.

Da rilanciare dopo le revisioni trimestrali degli indici e a fine dicembre, quando esce il nuovo elenco MEF.
Uso: uv run --with openpyxl python scripts/update_italy.py
"""
import csv
import datetime as dt
import html
import io
import re
import time
import urllib.request
from pathlib import Path

import openpyxl

from engine.providers.http import USER_AGENT

CONFIG = Path(__file__).parents[1] / "engine/config"
INDICES = {"FTSE MIB": ("FTSE_MIB", 40), "FTSE Italia Mid Cap": ("FTSE_Italia_Mid_Cap", 60)}
MEF = "https://www.mef.gov.it"
YEARS = (2026, 2027)
# Sede legale all'estero: elenco di Milano Finanza, 19 dicembre 2025, coerente con la forma giuridica (N.V., S.A.).
MF = "https://www.milanofinanza.it/news/piazza-affari-le-azioni-che-non-pagano-la-tobin-tax-e-possono-correre-del-40-202512191306531277"
FOREIGN = {"BRE": "NL", "CPR": "NL", "CEM": "NL", "DIS": "LU", "RACE": "NL", "MFEA": "NL", "MFEB": "NL",
           "STLAM": "NL", "STMMI": "NL", "TEN": "LU"}


def get(url: str) -> bytes:
    time.sleep(3)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=30) as r:
        return r.read()


def members(page: str, expected: int) -> list[tuple[str, str, str]]:
    out = []
    text = get(f"https://it.wikipedia.org/wiki/{page}").decode()
    for row in re.findall(r"(?s)<tr.*?</tr>", text):
        cells = [html.unescape(re.sub(r"(?s)<[^>]+>", "", c)).strip() for c in re.findall(r"(?s)<td.*?</td>", row)]
        isin = next((c for c in cells if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", c)), None)
        if isin:
            out.append((cells[cells.index(isin) - 1], cells[0], isin))
    if len(out) != expected:
        raise SystemExit(f"{page}: {len(out)} titoli invece di {expected}, pagina da controllare")
    return out


def exempt(year: int) -> tuple[set[str], str]:
    page = f"{MEF}/pubblicita_legale/societa_{year}.html"
    link = re.search(r'href="([^"]+Sezione-A[^"]*\.xlsx)"', get(page).decode())
    assert link, page
    rows = list(openpyxl.load_workbook(io.BytesIO(get(MEF + link[1]))).active.iter_rows(values_only=True))
    # Il nome del file porta l'anno precedente: si controlla il contenuto.
    assert f"NOVEMBRE {year - 1}" in rows[1][3], rows[1]
    return {r[0].strip() for r in rows[2:] if r[0]}, page


def main() -> None:
    today = dt.date.today().isoformat()  # noqa: DTZ011
    lists = {y: exempt(y) for y in YEARS}
    with (CONFIG / "issuers.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ticker", "company", "isin", "index", "seat_country", "exempt_years", "source", "checked_on"])
        for index, (page, n) in INDICES.items():
            for code, company, isin in sorted(members(page, n)):
                seat = FOREIGN.get(code, "IT" if isin.startswith("IT") else "")
                years = ";".join(str(y) for y in YEARS if isin in lists[y][0])
                source = MF if code in FOREIGN else f"ISIN {isin[:2]}; {lists[YEARS[-1]][1]}"
                w.writerow([f"{code}.MI", company, isin, index, seat, years, source, today])


if __name__ == "__main__":
    main()
