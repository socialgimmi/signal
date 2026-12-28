"use client";
import { createContext, type ReactNode, useContext, useEffect, useState } from "react";
import { day, money, pct, time } from "@/lib/format";
import type { Quote } from "@/lib/quotes";

type State = { quotes: Record<string, Quote>; failed: boolean } | null;
const Context = createContext<State>(null);

/** Una sola richiesta al minuto per tutta la pagina. */
export function Quotes({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>(null);
  useEffect(() => {
    const load = () => fetch("/api/quotes").then((r) => (r.ok ? r.json() : Promise.reject(new Error("quotes"))))
      .then((quotes) => setState({ quotes, failed: false })).catch(() => setState((s) => ({ quotes: s?.quotes ?? {}, failed: true })));
    void load();
    const timer = setInterval(() => { if (!document.hidden) void load(); }, 60_000);
    return () => clearInterval(timer);
  }, []);
  return <Context value={state}>{children}</Context>;
}

export function Price({ ticker, currency, close, last }:
  { ticker: string; currency: string; close: number; last: { price: number; session: string } }) {
  const state = useContext(Context);
  if (!state) return <span className="muted">Carico la quotazione…</span>;
  const q = state.quotes[ticker];
  if (!q || !q.live) {
    return <span>{money(last.price, currency)} <span className="muted small">ultima chiusura, {day(last.session)}; quotazione non disponibile</span></span>;
  }
  return (
    <span>
      <strong>{money(q.price, currency)}</strong> <span className="small">({pct(q.price / close - 1)} dal segnale)</span>{" "}
      <span className="muted small">{q.source}, {time(q.at)}, {q.delay}{state.failed ? "; ultimo aggiornamento non riuscito" : ""}</span>
    </span>
  );
}
