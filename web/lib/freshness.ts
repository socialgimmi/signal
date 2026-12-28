import type { MarketStatus } from "./types";

/** Ultima seduta conclusa adesso, dal calendario scritto dal motore. Null se il calendario è esaurito. */
export function lastCompleted(m: MarketStatus, now: Date): string | null {
  const last = m.upcoming_closes.at(-1);
  if (!last || new Date(last.settled_at) <= now) return null;
  return m.upcoming_closes.filter((c) => new Date(c.settled_at) <= now).at(-1)?.session ?? m.last_completed_session;
}

/** Vero se l'ultimo aggiornamento riuscito è più vecchio dell'ultima seduta conclusa. */
export function isStale(m: MarketStatus, now: Date): boolean {
  const done = lastCompleted(m, now);
  return done === null || m.processed_session === null || m.processed_session < done;
}
