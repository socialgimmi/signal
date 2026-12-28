"""Prova delle fonti (fase 0). Stampa solo copertura e differenze, mai storici di prezzi.

Uso: python scripts/probe_sources.py [yahoo] [yahoo:IT] [yahoo:US] [yahoo:ENI.MI,AAPL] [sec] [alpaca]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

UA = "personal-research-probe/0.1"
IT = ["ENI.MI", "ENEL.MI", "ISP.MI", "UCG.MI", "RACE.MI", "STLAM.MI", "STMMI.MI", "TEN.MI",
      "G.MI", "BRE.MI", "ERG.MI", "SOL.MI", "TIP.MI", "MARR.MI"]
US = ["AAPL", "MSFT", "NVDA", "JPM", "XOM", "BRK-B", "KO", "PFE", "GE", "WMT", "T", "NEE"]


def get(url, headers=None):
    t = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(), time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, e.read(), time.time() - t
    except Exception as e:  # rete: si riporta, non si nasconde
        return 0, str(e).encode(), time.time() - t


def yahoo(only="", seconds=55):
    deadline = time.time() + seconds
    for mk, tickers in (("IT", IT), ("US", US)):
        if only in ("IT", "US"):
            tickers = tickers if mk == only else []
        elif only:
            tickers = [t for t in tickers if t in only.split(",")]
        for t in tickers:
            if time.time() > deadline:
                print(mk, t, "non provato: tempo esaurito")
                continue
            u = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
                 f"?period1=0&period2={int(time.time())}&interval=1d&events=div%2Csplits")
            codes = []
            for wait in (0, 4, 8):  # attese crescenti: si rispetta il limite, non lo si aggira
                time.sleep(wait)
                code, body, sec = get(u)
                codes.append(code)
                if code != 429 or time.time() > deadline:
                    break
            if code != 200:
                print(mk, t, "HTTP", codes, body[:60], flush=True)
                continue
            r = json.loads(body)["chart"]["result"][0]
            m, ts, q = r["meta"], r.get("timestamp", []), r["indicators"]["quote"][0]
            day = [dt.datetime.fromtimestamp(x + m["gmtoffset"], dt.UTC).date() for x in ts]
            recent = [i for i, d in enumerate(day) if d.year >= 2016]
            nulls = sum(q["close"][i] is None for i in recent)
            zero = sum(q["volume"][i] == 0 for i in recent)
            bad = sum(1 for i in recent if None not in (q["open"][i], q["high"][i], q["low"][i], q["close"][i])
                      and not (q["low"][i] - 1e-3 <= min(q["open"][i], q["close"][i])
                               and max(q["open"][i], q["close"][i]) <= q["high"][i] + 1e-3))
            ev = r.get("events", {})
            print(f"{mk} {t:9} {m.get('fullExchangeName')} {m['currency']} dal {day[0]} al {day[-1]} "
                  f"dal2016={len(recent)} null={nulls} vol0={zero} ohlc_incoerenti={bad} "
                  f"div={len(ev.get('dividends', {}))} split={len(ev.get('splits', {}))} "
                  f"ultimo={dt.datetime.fromtimestamp(m['regularMarketTime'], dt.UTC):%F %H:%MZ} "
                  f"{sec:.1f}s tentativi={codes}", flush=True)
            time.sleep(2)


def sec():
    for name, cik in (("AAPL", 320193), ("JPM", 19617), ("XOM", 34088)):
        code, body, s = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        if code != 200:
            print("SEC", name, "HTTP", code, body[:120])
            continue
        f = json.loads(body)["filings"]["recent"]
        e = [d for d, form, it in zip(f["filingDate"], f["form"], f["items"], strict=True)
             if form == "8-K" and "2.02" in it]
        print(f"SEC {name} documenti={len(f['form'])} 8-K risultati={len(e)} ultimi={e[:3]} {s:.1f}s")
        time.sleep(0.5)


def alpaca():
    k, s = os.getenv("ALPACA_API_KEY_ID"), os.getenv("ALPACA_API_SECRET_KEY")
    h = {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s} if k and s else {}
    code, body, sec_ = get(
        "https://data.alpaca.markets/v2/stocks/bars?symbols=" + ",".join(US).replace("-", ".")
        + "&timeframe=1Day&start=2015-01-01&end=2016-01-31&feed=sip&adjustment=raw&limit=10000", h)
    print("Alpaca chiavi presenti:", bool(h), "HTTP", code, f"{sec_:.1f}s")
    if code == 200:
        for t, b in json.loads(body)["bars"].items():
            print(" ", t, "prima barra", b[0]["t"], "barre", len(b))
    else:
        print(" ", body[:200])


if __name__ == "__main__":
    for name in sys.argv[1:] or ["yahoo", "sec", "alpaca"]:
        print("==", name, dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))
        fn, _, arg = name.partition(":")
        {"yahoo": yahoo, "sec": sec, "alpaca": alpaca}[fn](*([arg] if arg else []))
