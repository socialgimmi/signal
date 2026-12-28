import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { PriceChart } from "@/components/price-chart";
import { Price, Quotes } from "@/components/quotes";
import { data, lastClose, outcomes } from "@/lib/data";
import { EXCHANGE, FLAGS, day, money, num, pct, time } from "@/lib/format";
import { isStale } from "@/lib/freshness";

type Props = { params: Promise<{ id: string }> };
const find = async (p: Props["params"]) => {
  const id = decodeURIComponent((await p).id);
  return data.signals.find((s) => s.id === id);
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await find(params))?.company ?? "Segnale" };
}

const STATUS = { annullato: "Annullato: apertura oltre l'ingresso massimo o assente", stop: "Chiuso in stop", target: "Chiuso a target", scadenza: "Chiuso alla scadenza" };

export default async function Detail({ params }: Props) {
  const s = await find(params);
  if (!s) notFound();
  const o = outcomes.get(s.id), market = data.status?.markets.find((m) => m.market === s.market);
  const stale = !market || isStale(market, new Date());
  return (
    <>
      <div className="row">
        <h1>{s.company} <span className="muted">{s.ticker}</span></h1>
        <span className="tag">{s.strategy_state === "prova" ? "In prova" : "Attiva"}</span>
      </div>
      <p className="muted">{EXCHANGE[s.market]}, {s.strategy_label}. Segnale calcolato sulla chiusura del {day(s.signal_session)}.</p>
      {s.strategy_state === "prova" && <div className="note"><p>Strategia in prova: il vantaggio dal vivo non è ancora dimostrato.</p></div>}
      {o ? (
        <div className="card">
          <h3>{STATUS[o.status]}</h3>
          {o.net_return !== null && (
            <p>Risultato netto <strong className={o.net_return > 0 ? "good" : "bad"}>{pct(o.net_return)}</strong>, da {money(o.entry_price!, s.currency)} a {money(o.exit_price!, s.currency)}, uscita il {day(o.exit_session)}.</p>
          )}
        </div>
      ) : stale && <div className="note"><p><strong>Segnale non valido finché i dati non sono aggiornati.</strong></p></div>}
      <h2>Livelli</h2>
      <div className="card stack">
        <dl>
          <div><dt>Ingresso massimo</dt><dd><strong>{money(s.max_entry, s.currency)}</strong></dd></div>
          <div><dt>Stop</dt><dd><strong>{money(s.stop, s.currency)}</strong></dd></div>
          <div><dt>Target</dt><dd><strong>{money(s.target, s.currency)}</strong></dd></div>
          <div><dt>Rendimento/rischio netto</dt><dd><strong>{num(s.net_risk_reward)}</strong></dd></div>
          <div><dt>Ingresso all&apos;apertura del</dt><dd>{day(s.entry_session)}</dd></div>
          <div><dt>Uscita al più tardi</dt><dd>chiusura del {day(s.exit_deadline_session)}</dd></div>
          <div><dt>Costi andata e ritorno</dt><dd>{pct(s.costs.buy + s.costs.sell, 2, false)}</dd></div>
          <div><dt>Imposta sull&apos;acquisto</dt><dd>{pct(s.costs.tax, 2, false)}, {s.costs.tax_status}</dd></div>
        </dl>
        {!o && <Quotes><Price ticker={s.ticker} currency={s.currency} close={s.last_close} last={lastClose(s)} /></Quotes>}
      </div>
      <h2>Prezzo</h2>
      <div className="card"><PriceChart s={s} /></div>
      <div className="grid">
        <section><h2>Perché</h2><ul>{s.reasons.map((r) => <li key={r}>{r}</li>)}</ul></section>
        <section><h2>Cosa lo invaliderebbe</h2><p>{s.invalidation}</p><p>Se l&apos;apertura supera l&apos;ingresso massimo, il segnale è annullato.</p></section>
      </div>
      <h2>Probabilità e affidabilità</h2>
      <div className="card">
        {s.probability
          ? <p>Probabilità di chiudere in guadagno: <strong>{pct(s.probability.value, 0, false)}</strong>, intervallo da {pct(s.probability.low, 0, false)} a {pct(s.probability.high, 0, false)}, su {s.probability.cases} casi simili.</p>
          : <p>{s.probability_note ?? "Probabilità non disponibile."}</p>}
        <p>Affidabilità dei dati: <strong>{s.reliability}</strong>.</p>
        {s.flags.length > 0 && <ul>{s.flags.map((f) => <li key={f}>{FLAGS[f]}</li>)}</ul>}
      </div>
      <h2>Fonti</h2>
      <ul>{s.sources.map((x) => <li key={x.name}>{x.name}: seduta del {day(x.session)}, dati recuperati il {time(x.retrieved_at)}.</li>)}</ul>
    </>
  );
}
