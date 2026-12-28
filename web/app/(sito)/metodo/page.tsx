import type { Metadata } from "next";
import { data } from "@/lib/data";
import { MARKET, day, time } from "@/lib/format";

export const metadata: Metadata = { title: "Metodo e stato" };
const STATE = { bocciata: "Bocciata", prova: "In prova", attiva: "Attiva" };

export default function MethodPage() {
  const { method, status } = data;
  const state = (m: string, f: string) => status?.strategies.find((s) => s.market === m && s.family === f)?.state ?? "bocciata";
  return (
    <>
      <h1>Metodo e stato</h1>
      <p>Una strategia pubblica segnali solo se dimostra un guadagno medio netto su dati mai usati per costruirla. I criteri sono stati fissati il {day(method.criteria_fixed_on)}, prima di qualsiasi prova. Inversione e salto sono stati aggiunti dopo aver visto fallire le prime tre strategie, con gli stessi criteri.</p>
      <h2>Strategie provate</h2>
      {method.strategies.map((s) => {
        const passed = s.criteria.filter((c) => c.passed).length;
        return (
          <details key={s.market + s.family}>
            <summary><strong>{s.label}, {MARKET[s.market]}</strong>. {STATE[state(s.market, s.family)]}. Criteri superati: {passed} su {s.criteria.length}</summary>
            <p>{s.rule}</p>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead><tr><th>Criterio</th><th>Soglia</th><th>Valore</th><th>Esito</th></tr></thead>
                <tbody>{s.criteria.map((c) => (
                  <tr key={c.label}><td>{c.label}</td><td>{c.threshold}</td><td>{c.value}</td>
                    <td className={c.passed ? "good" : c.passed === false ? "bad" : "muted"}>{c.passed ? "Superato" : c.passed === false ? "Fallito" : "Non eseguito"}</td></tr>
                ))}</tbody>
              </table>
            </div>
          </details>
        );
      })}
      <h2>Regole comuni</h2>
      <ul>
        <li>Il segnale si calcola a seduta chiusa. L&apos;ingresso è all&apos;apertura successiva, solo se non supera l&apos;ingresso massimo.</li>
        <li>Si esce per stop, per target o alla chiusura della quinta seduta. Se stop e target sono toccati lo stesso giorno, conta lo stop.</li>
        <li>I risultati comprendono commissioni, slippage e imposta italiana sulle transazioni finanziarie.</li>
        <li>Un titolo con dati mancanti, vecchi o incoerenti è escluso. Se meno del 90% dei titoli supera i controlli, il mercato non pubblica.</li>
        <li>Una strategia promossa resta in prova per almeno 60 sedute e 30 segnali chiusi.</li>
      </ul>
      <h2>Limiti noti</h2>
      <ul>
        <li>Per l&apos;Italia la composizione storica degli indici non è disponibile: il backtest usa i titoli di oggi e tende a essere ottimista.</li>
        {method.data.map((d) => <li key={d.market}>{MARKET[d.market]}: storico disponibile per {d.tickers_with_data} titoli su {d.tickers_wanted}; mercato pubblicabile in {d.sessions_publishable} sedute su {d.sessions}.</li>)}
        <li>Le date delle prossime trimestrali non sono verificate.</li>
        <li>I costi usano commissioni e slippage ipotizzati, non quelli del tuo broker.</li>
      </ul>
      <h2>Fonti</h2>
      <ul>
        <li>Prezzi: Yahoo Finance, fonte non ufficiale per uso personale, ritardo di circa 15 minuti.</li>
        <li>Composizione degli indici: Wikipedia per l&apos;Italia, index-constitution per l&apos;S&amp;P 500.</li>
        <li>Società esenti dall&apos;imposta: elenco del Ministero dell&apos;Economia e delle Finanze.</li>
        <li>Calendari di borsa: exchange_calendars, con correzioni.</li>
      </ul>
      <h2>Ultime esecuzioni</h2>
      {status?.runs.length ? (
        <div className="scroll" tabIndex={0} role="region" aria-label="Ultime esecuzioni">
          <table>
            <thead><tr><th>Quando</th><th>Mercato</th><th>Seduta</th><th>Esito</th></tr></thead>
            <tbody>{status.runs.toReversed().map((r) => (
              <tr key={r.at + r.market}><td>{time(r.at)}</td><td>{MARKET[r.market]}</td><td>{day(r.session)}</td>
                <td className={r.result === "ok" ? "good" : "bad"}>{r.result === "ok" ? "Riuscita" : r.result}</td></tr>
            ))}</tbody>
          </table>
        </div>
      ) : <div className="card"><p>Nessuna esecuzione registrata.</p></div>}
    </>
  );
}
