"use client";
import { useState } from "react";
import { pct } from "@/lib/format";
import type { Bin } from "@/lib/stats";
import { useWidth } from "./use-width";

/** Sulla diagonale la probabilità indicata coincide con quella osservata. */
export function CalibrationChart({ bins }: { bins: Bin[] }) {
  const [ref, width] = useWidth(360);
  const [at, setAt] = useState<number | null>(null);
  const S = Math.min(width, 420), L = 44, B = 40, T = 10;
  const x = (p: number) => L + p * (S - L - 12), y = (p: number) => T + (1 - p) * (S - B - T);
  const b = at === null ? null : bins[at];
  return (
    <div className="chart" ref={ref}>
      <p className="tip" aria-live="polite">
        {b ? `Previsti ${pct(b.predicted, 0, false)}, osservati ${pct(b.observed, 0, false)} su ${b.n} segnali` : "In verticale la frequenza osservata. Tocca un punto per i valori."}
      </p>
      <svg height={S} viewBox={`0 0 ${S} ${S}`} style={{ width: S }} role="img" aria-label="Probabilità prevista e frequenza osservata">
        {[0, 0.5, 1].map((p) => (
          <g key={p}>
            <line x1={L} x2={S - 12} y1={y(p)} y2={y(p)} stroke={p ? "var(--line)" : "var(--axis)"} />
            <text x={L - 6} y={y(p) + 4} textAnchor="end">{pct(p, 0, false)}</text>
            <text x={x(p)} y={S - B + 16} textAnchor="middle">{pct(p, 0, false)}</text>
          </g>
        ))}
        <line x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)} stroke="var(--ink-2)" strokeWidth={1.5} strokeDasharray="6 4" />
        <text x={(L + S) / 2} y={S - 6} textAnchor="middle">Probabilità prevista</text>
        {bins.map((d, i) => (
          <g key={d.predicted} tabIndex={0} aria-label={`Previsti ${pct(d.predicted, 0, false)}, osservati ${pct(d.observed, 0, false)}, ${d.n} segnali`}
            onPointerEnter={() => setAt(i)} onFocus={() => setAt(i)}>
            <circle cx={x(d.predicted)} cy={y(d.observed)} r={16} fill="transparent" />
            <circle cx={x(d.predicted)} cy={y(d.observed)} r={5} fill="var(--series)" stroke="var(--surface)" strokeWidth={2} />
          </g>
        ))}
      </svg>
    </div>
  );
}
