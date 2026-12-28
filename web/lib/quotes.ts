import type { Signal } from "./types";

export interface Quote { price: number; source: string; at: string; delay: string; live: boolean }

/** Prezzo ritardato di un titolo con segnale aperto. Serve a seguire la posizione, mai a creare segnali. */
export async function quote(s: Pick<Signal, "ticker" | "last_close" | "signal_session">,
  get: typeof fetch = fetch): Promise<Quote> {
  try {
    const r = await get(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s.ticker)}?range=1d&interval=1d`, {
      headers: { "User-Agent": "signal-engine/0.1 (personal, non-commercial)" },
      next: { revalidate: 60 }, signal: AbortSignal.timeout(6000),
    } as RequestInit);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const meta = (await r.json()).chart.result[0].meta;
    if (!(meta.regularMarketPrice > 0) || !meta.regularMarketTime) throw new Error("risposta non valida");
    return { price: meta.regularMarketPrice, source: "Yahoo Finance", live: true, delay: "ritardo di circa 15 minuti",
      at: new Date(meta.regularMarketTime * 1000).toISOString() };
  } catch {
    return { price: s.last_close, source: "Chiusura del giorno del segnale", live: false,
      delay: "quotazione non disponibile", at: s.signal_session };
  }
}
