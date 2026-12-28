import type { Metadata } from "next";
import Link from "next/link";
import { CalibrationChart } from "@/components/calibration-chart";
import { data, outcomes } from "@/lib/data";
import { MARKET, day, num, pct } from "@/lib/format";
import { calibration, closed, summarize } from "@/lib/stats";
import type { Live } from "@/lib/types";

export const metadata: Metadata = { title: "Risultati" };
const tone = (x: number) => (x > 0 ? "n good" : x < 0 ? "n bad" : "n");

function LiveResults({ state }: { state: Live }) {
  const signals = data.signals.filter((s) => s.strategy_state === state);
  const rows = closed(signals, outcomes), t = summarize(rows);
  const cancelled = signals.filter((s) => outcomes.get(s.id)?.status === "annullato").length;
  if (!t) {
    return <div className="card"><p>Nessun segnale chiuso.{cancelled ? ` Annullati: ${cancelled}.` : ""}</p></div>;
  }
  return (
    <div className="stack">
      <div className="card">
        <dl>
          <div><dt>Segnali chiusi</dt><dd><strong>{t.n}</strong> (annullati {cancelled})</dd></div>
          <div><dt>Guadagno medio netto</dt><dd><strong className={t.mean > 0 ? "good" : "bad"}>{pct(t.mean)}</strong></dd></div>
          <div><dt>Indice, stesse sedute</dt><dd>{t.index === null ? "non disponibile" : pct(t.index)}</dd></div>
          <div><dt>Percentuale di successo</dt><dd>{pct(t.winRate, 0, false)} (da {pct(t.interval[0], 0, false)} a {pct(t.interval[1], 0, false)})</dd></div>
          <div><dt>Profit factor</dt><dd>{t.profitFactor === null ? "nessuna perdita" : num(t.profitFactor)}</dd></div>
          <div><dt>Perdita massima, sommando i segnali</dt><dd>{pct(t.drawdown, 1, false)}</dd></div>
        </dl>
      </div>
      <div className="scroll" tabIndex={0} role="region" aria-label="Segnali chiusi">
        <table>
          <thead><tr><th>Titolo</th><th className="n">Netto</th><th className="n">Indice</th><th>Esito</th><th>Segnale</th><th>Uscita</th></tr></thead>
          <tbody>
            {rows.toReversed().map(({ signal: s, outcome: o }) => (
              <tr key={s.id}>
                <td><Link href={`/segnali/${encodeURIComponent(s.id)}`}>{s.company}</Link><span className="small">{s.strategy_label}</span></td>
                <td className={tone(o.net_return)}>{pct(o.net_return)}</td>
                <td className="n">{o.index_return === null ? "n.d." : pct(o.index_return)}</td>
                <td>{o.status}</td><td className="d">{day(s.signal_session)}</td><td className="d">{day(o.exit_session)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function Results() {
  const bins = calibration(closed(data.signals, outcomes));
  return (
    <>
      <h1>Risultati</h1>
      <p className="muted">Backtest, prova e segnali attivi sono sempre separati. Tutti i valori sono al netto dei costi.</p>
      <h2>Segnali attivi</h2>
      <LiveResults state="attiva" />
      <h2>Segnali in prova</h2>
      <LiveResults state="prova" />
      <h2>Backtest fuori campione, dal 2019 al 2024</h2>
      <div className="note">
        <p><strong>Risultati simulati, probabilmente migliori del reale.</strong> Per l&apos;Italia contano solo i titoli oggi negli indici; per gli USA mancano i prezzi di molte società uscite dall&apos;indice (survivorship bias).</p>
      </div>
      <div className="scroll" tabIndex={0} role="region" aria-label="Risultati del backtest">
        <table>
          <thead><tr><th>Strategia</th><th className="n">Guadagno medio</th><th className="n">Ingressi casuali</th><th className="n">Successo</th><th className="n">Profit factor</th><th className="n">Perdita massima</th><th className="n">Operazioni</th><th>Esito</th></tr></thead>
          <tbody>
            {data.method.strategies.map((s) => (
              <tr key={s.market + s.family}>
                <td>{s.label}<span className="small">{MARKET[s.market]}</span></td>
                <td className={tone(s.mean)}>{pct(s.mean)}<span className="small">da {pct(s.ci[0]!)} a {pct(s.ci[1]!)}</span></td>
                <td className="n">{pct(s.random_mean)}</td>
                <td className="n">{pct(s.win_rate, 0, false)}<span className="small">da {pct(s.win_rate_ci[0]!, 0, false)} a {pct(s.win_rate_ci[1]!, 0, false)}</span></td>
                <td className="n">{num(s.profit_factor)}</td><td className="n">{pct(s.max_drawdown, 0, false)}</td>
                <td className="n">{new Intl.NumberFormat("it-IT").format(s.trades)}</td>
                <td>{s.promoted ? "Promossa" : "Bocciata"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted small" style={{ marginTop: 8 }}>Sotto ogni valore c&apos;è il suo intervallo al 95%. &quot;Ingressi casuali&quot; è il guadagno medio comprando titoli a caso negli stessi giorni, con le stesse uscite e gli stessi costi. La perdita massima del backtest è quella di un portafoglio a peso uguale, sempre investito.</p>
      <h2>Calibrazione delle probabilità</h2>
      <div className="card">
        {bins.length ? <CalibrationChart bins={bins} />
          : <p>Non ancora disponibile: servono segnali chiusi con una probabilità indicata.</p>}
      </div>
    </>
  );
}
