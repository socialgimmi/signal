import "server-only";
import raw from "@/generated/data.json";
import type { Data, Outcome, Signal } from "./types";

export const data = raw as unknown as Data;
export const outcomes = new Map<string, Outcome>(data.outcomes.map((o) => [o.signal_id, o]));
/** Ultima chiusura salvata dal motore, usata quando la quotazione non risponde. */
export function lastClose(s: Signal): { price: number; session: string } {
  return data.status?.markets.find((m) => m.market === s.market)?.open_prices[s.ticker]
    ?? { price: s.last_close, session: s.signal_session };
}
export const openSignals: Signal[] = data.signals.filter((s) => !outcomes.has(s.id));
