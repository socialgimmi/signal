"use client";
import { useState } from "react";
import { day, money } from "@/lib/format";
import type { Signal } from "@/lib/types";
import { useWidth } from "./use-width";

const H = 260, TOP = 14, BOTTOM = 24;

export function PriceChart({ s }: { s: Signal }) {
  const [ref, W] = useWidth();
  const [at, setAt] = useState<number | null>(null);
  const levels = [["Target", s.target], ["Ingresso massimo", s.max_entry], ["Stop", s.stop]] as const;
  const all = [...s.chart.map((p) => p.c), ...levels.map(([, v]) => v)];
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.05 || 1;
  const x = (i: number) => 5 + (i / Math.max(1, s.chart.length - 1)) * (W - 10);
  const y = (v: number) => TOP + ((hi + pad - v) / (hi - lo + 2 * pad)) * (H - TOP - BOTTOM);
  const last = s.chart.length - 1, shown = s.chart[at ?? last];
  if (!shown) return <p className="muted">Grafico non disponibile.</p>;
  const move = (clientX: number, box: DOMRect) =>
    setAt(Math.max(0, Math.min(last, Math.round(((clientX - box.left - 5) / (W - 10)) * last))));
  return (
    <div className="chart" ref={ref}>
      <p className="tip" aria-live="polite">{day(shown.d)}: <strong>{money(shown.c, s.currency)}</strong></p>
      <svg height={H} viewBox={`0 0 ${W} ${H}`} role="img" tabIndex={0}
        aria-label={`Chiusure di ${s.company} dal ${day(s.chart[0]!.d)} al ${day(s.chart[last]!.d)}, con stop, ingresso massimo e target`}
        onPointerMove={(e) => move(e.clientX, e.currentTarget.getBoundingClientRect())} onPointerLeave={() => setAt(null)}
        onKeyDown={(e) => {
          const d = e.key === "ArrowLeft" ? -1 : e.key === "ArrowRight" ? 1 : 0;
          if (d) { e.preventDefault(); setAt((a) => Math.max(0, Math.min(last, (a ?? last) + d))); }
        }}>
        {levels.map(([label, v]) => (
          <g key={label}>
            <line x1={0} x2={W} y1={y(v)} y2={y(v)} stroke="var(--ink-2)" strokeWidth={1.5} strokeDasharray="6 4" />
            <text x={0} y={y(v) - 5} stroke="var(--surface)" strokeWidth={4} paintOrder="stroke">{label} {money(v, s.currency)}</text>
          </g>
        ))}
        <polyline fill="none" stroke="var(--series)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round"
          points={s.chart.map((p, i) => `${x(i)},${y(p.c)}`).join(" ")} />
        {at !== null && <line x1={x(at)} x2={x(at)} y1={TOP} y2={H - BOTTOM} stroke="var(--axis)" />}
        <circle cx={x(at ?? last)} cy={y(shown.c)} r={4.5} fill="var(--series)" stroke="var(--surface)" strokeWidth={2} />
        <line x1={0} x2={W} y1={H - BOTTOM} y2={H - BOTTOM} stroke="var(--axis)" />
        <text x={0} y={H - 6}>{day(s.chart[0]!.d)}</text>
        <text x={W} y={H - 6} textAnchor="end">{day(s.chart[last]!.d)}</text>
      </svg>
    </div>
  );
}
