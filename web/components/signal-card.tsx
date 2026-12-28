import Link from "next/link";
import { Price } from "@/components/quotes";
import { lastClose } from "@/lib/data";
import { FLAGS, MARKET, day, money, num } from "@/lib/format";
import type { Signal } from "@/lib/types";

export function SignalCard({ s, valid }: { s: Signal; valid: boolean }) {
  return (
    <article className="card stack">
      <div>
        <div className="row">
          <h3><Link href={`/segnali/${encodeURIComponent(s.id)}`}>{s.company}</Link> <span className="muted">{s.ticker}</span></h3>
          <span className="tag">{s.strategy_state === "prova" ? "In prova" : "Attiva"}</span>
        </div>
        <p className="muted small">{MARKET[s.market]}, {s.strategy_label}. Segnale del {day(s.signal_session)}, affidabilità {s.reliability}.</p>
      </div>
      {!valid && <p className="bad"><strong>Non valido finché i dati non sono aggiornati.</strong></p>}
      <dl>
        <div><dt>Ingresso massimo</dt><dd><strong>{money(s.max_entry, s.currency)}</strong></dd></div>
        <div><dt>Stop</dt><dd><strong>{money(s.stop, s.currency)}</strong></dd></div>
        <div><dt>Target</dt><dd><strong>{money(s.target, s.currency)}</strong></dd></div>
        <div><dt>Uscita entro</dt><dd>{day(s.exit_deadline_session)}</dd></div>
        <div><dt>Rendimento/rischio netto</dt><dd>{num(s.net_risk_reward)}</dd></div>
      </dl>
      <div className="small"><Price ticker={s.ticker} currency={s.currency} close={s.last_close} last={lastClose(s)} /></div>
      <p className="muted small">{s.flags.map((f) => FLAGS[f]).join(". ")}</p>
    </article>
  );
}
