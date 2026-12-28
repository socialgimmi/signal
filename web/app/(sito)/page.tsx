import Link from "next/link";
import { Quotes } from "@/components/quotes";
import { SignalCard } from "@/components/signal-card";
import { data, openSignals } from "@/lib/data";
import { EXCHANGE, MARKET, REASONS, day, pct, time } from "@/lib/format";
import { isStale } from "@/lib/freshness";

export default function Today() {
  const { status } = data;
  if (!status) {
    return <div className="card empty"><h1>Oggi</h1><p>Il motore non ha ancora prodotto dati. Controlla l&apos;esecuzione &quot;Segnali&quot; su GitHub Actions.</p></div>;
  }
  const now = new Date();
  const stale = new Set(status.markets.filter((m) => isStale(m, now)).map((m) => m.market));
  const session = new Map(status.markets.map((m) => [m.market, m.processed_session]));
  const fresh = openSignals.filter((s) => s.signal_session === session.get(s.market));
  const older = openSignals.filter((s) => s.signal_session !== session.get(s.market));
  const validated = status.strategies.some((s) => s.state !== "bocciata");
  return (
    <>
      <h1>Oggi</h1>
      <p className="muted">{new Intl.DateTimeFormat("it-IT", { dateStyle: "full", timeZone: "Europe/Rome" }).format(now)}. Orari di Roma.</p>
      <Quotes>
        {fresh.length > 0 ? (
          <section>
            <h2>Nuovi segnali</h2>
            <div className="stack">{fresh.map((s) => <SignalCard key={s.id} s={s} valid={!stale.has(s.market)} />)}</div>
          </section>
        ) : (
          <div className="card empty">
            <h2>Nessun segnale oggi</h2>
            {validated
              ? status.markets.map((m) => <p key={m.market}>{MARKET[m.market]}: {m.message}</p>)
              : <p>Nessuna delle strategie provate ha dimostrato un vantaggio al netto dei costi. Finché è così, qui non compaiono segnali operativi.</p>}
            <p><Link href="/metodo">{validated ? "Come nasce un segnale" : "Quali strategie sono state provate e perché non bastano"}</Link></p>
          </div>
        )}
        {older.length > 0 && (
          <section>
            <h2>Segnali aperti</h2>
            <div className="stack">{older.map((s) => <SignalCard key={s.id} s={s} valid={!stale.has(s.market)} />)}</div>
          </section>
        )}
      </Quotes>
      <h2>Mercati</h2>
      <div className="grid">
        {status.markets.map((m) => {
          const next = m.upcoming_closes.find((c) => new Date(c.settled_at) > now);
          const excluded = Object.entries(m.excluded).sort(([, a], [, b]) => b - a);
          return (
            <section key={m.market} className="card stack">
              <div className="row">
                <h3>{MARKET[m.market]} <span className="muted">{EXCHANGE[m.market]}</span></h3>
                <span className={stale.has(m.market) ? "bad" : "good"}>{stale.has(m.market) ? "Da aggiornare" : "Aggiornato"}</span>
              </div>
              <dl>
                <div><dt>Ultima seduta elaborata</dt><dd>{m.processed_session ? day(m.processed_session) : "nessuna"}</dd></div>
                <div><dt>Elaborata il</dt><dd>{m.processed_at ? time(m.processed_at) : "mai"}</dd></div>
                <div><dt>Dati validi</dt><dd className={m.publishable ? "" : "bad"}>{pct(m.valid_share, 0, false)} dei titoli</dd></div>
                <div><dt>Prossima chiusura</dt><dd>{next ? day(next.session) : "da aggiornare"}</dd></div>
              </dl>
              {!m.publishable && <p className="bad">{m.message}</p>}
              <p className="muted small">Fonte: {m.sources.join(", ")}{m.sources.length < 2 ? " (fonte singola)" : ""}.</p>
              {excluded.length > 0 && (
                <p className="muted small">
                  Titoli esclusi su {m.tickers}: {excluded.map(([r, n]) => `${(REASONS[r] ?? r).toLowerCase()} ${n}`).join(", ")}.
                </p>
              )}
            </section>
          );
        })}
      </div>
    </>
  );
}
