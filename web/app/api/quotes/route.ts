import { NextResponse } from "next/server";
import { lastClose, openSignals } from "@/lib/data";
import { type Quote, quote } from "@/lib/quotes";

export const dynamic = "force-dynamic";

/** Solo i titoli con segnale aperto: l'elenco non arriva mai dal browser. */
export async function GET() {
  const unique = [...new Map(openSignals.map((s) => [s.ticker, s])).values()].slice(0, 40);
  const out: Record<string, Quote> = {};
  for (let i = 0; i < unique.length; i += 5) {
    await Promise.all(unique.slice(i, i + 5).map(async (s) => { out[s.ticker] = await quote(s.ticker, lastClose(s)); }));
  }
  return NextResponse.json(out, { headers: { "Cache-Control": "private, max-age=60" } });
}
