import type { Outcome, Signal } from "./types";

export interface Closed { signal: Signal; outcome: Outcome & { net_return: number } }

export function closed(signals: Signal[], outcomes: Map<string, Outcome>): Closed[] {
  return signals.flatMap((signal) => {
    const outcome = outcomes.get(signal.id);
    return outcome && outcome.net_return !== null
      ? [{ signal, outcome: { ...outcome, net_return: outcome.net_return } }] : [];
  }).sort((a, b) => a.outcome.exit_session.localeCompare(b.outcome.exit_session) || a.signal.id.localeCompare(b.signal.id));
}

/** Intervallo di Wilson al 95%. */
export function wilson(wins: number, n: number): [number, number] {
  if (!n) return [0, 1];
  const z = 1.96, p = wins / n, d = 1 + (z * z) / n;
  const centre = p + (z * z) / (2 * n), half = z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n));
  return [Math.max(0, (centre - half) / d), Math.min(1, (centre + half) / d)];
}

export interface Summary {
  n: number; mean: number; winRate: number; interval: [number, number]; profitFactor: number | null;
  drawdown: number; index: number | null;
}

export function summarize(rows: Closed[]): Summary | null {
  if (!rows.length) return null;
  const r = rows.map((x) => x.outcome.net_return);
  const sum = (v: number[]) => v.reduce((a, b) => a + b, 0);
  const wins = r.filter((x) => x > 0), losses = -sum(r.filter((x) => x < 0));
  let total = 0, peak = 0, drawdown = 0;
  for (const x of r) {
    total += x;
    peak = Math.max(peak, total);
    drawdown = Math.max(drawdown, peak - total);
  }
  const index = rows.flatMap((x) => x.outcome.index_return ?? []);
  return {
    n: r.length, mean: sum(r) / r.length, winRate: wins.length / r.length, interval: wilson(wins.length, r.length),
    profitFactor: losses > 0 ? sum(wins) / losses : null, drawdown,
    index: index.length ? sum(index) / index.length : null,
  };
}

export interface Bin { predicted: number; observed: number; n: number }

/** Probabilità prevista e frequenza osservata, a gruppi di dieci punti. */
export function calibration(rows: Closed[]): Bin[] {
  const bins = new Map<number, { p: number; wins: number; n: number }>();
  for (const { signal, outcome } of rows) {
    if (!signal.probability) continue;
    const p = signal.probability.value, k = Math.min(9, Math.floor(p * 10 + 1e-9));
    const b = bins.get(k) ?? { p: 0, wins: 0, n: 0 };
    bins.set(k, { p: b.p + p, wins: b.wins + (outcome.net_return > 0 ? 1 : 0), n: b.n + 1 });
  }
  return [...bins.entries()].sort(([a], [b]) => a - b)
    .map(([, b]) => ({ predicted: b.p / b.n, observed: b.wins / b.n, n: b.n }));
}
