import { connection } from "next/server";
import type { ReactNode } from "react";
import { Nav } from "@/components/nav";
import { data } from "@/lib/data";
import { MARKET, day } from "@/lib/format";
import { isStale, lastCompleted } from "@/lib/freshness";

export default async function Site({ children }: { children: ReactNode }) {
  await connection(); // la freschezza va valutata a ogni visita, non alla costruzione
  const now = new Date();
  const stale = data.status?.markets.filter((m) => isStale(m, now)) ?? [];
  return (
    <>
      {(stale.length > 0 || !data.status) && (
        <div className="stale" role="alert">
          <div className="wrap">
            <p><strong>Dati non aggiornati: non usare i segnali.</strong></p>
            {data.status ? stale.map((m) => {
              const expected = lastCompleted(m, now);
              return (
                <p key={m.market}>
                  {MARKET[m.market]}: {m.processed_session ? `dati fermi al ${day(m.processed_session)}` : "nessuna seduta elaborata"}
                  {expected ? `, ultima seduta conclusa ${day(expected)}.` : ". Il calendario salvato è esaurito."}
                </p>
              );
            }) : <p>Il motore non ha ancora completato la prima esecuzione.</p>}
          </div>
        </div>
      )}
      <Nav />
      <main className="wrap">{children}</main>
    </>
  );
}
