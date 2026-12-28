import { describe, expect, it } from "vitest";
import { makeToken, passwordMatches, tokenValid } from "@/lib/auth";
import { isStale } from "@/lib/freshness";
import { quote } from "@/lib/quotes";
import { type Closed, calibration, summarize, wilson } from "@/lib/stats";
import type { MarketStatus } from "@/lib/types";

const market = (processed: string | null) => ({
  last_completed_session: "2026-12-23", processed_session: processed,
  upcoming_closes: [{ session: "2026-12-28", settled_at: "2026-12-28T17:15:00Z" }, { session: "2026-12-29", settled_at: "2026-12-29T17:15:00Z" }],
}) as MarketStatus;

describe("freschezza", () => {
  it("vale fino alla chiusura successiva, anche dopo giorni festivi", () => {
    expect(isStale(market("2026-12-23"), new Date("2026-12-28T17:14:00Z"))).toBe(false);
    expect(isStale(market("2026-12-23"), new Date("2026-12-28T17:15:00Z"))).toBe(true);
    expect(isStale(market("2026-12-28"), new Date("2026-12-28T20:00:00Z"))).toBe(false);
  });
  it("segnala dati mai elaborati e calendario esaurito", () => {
    expect(isStale(market(null), new Date("2026-12-24T10:00:00Z"))).toBe(true);
    expect(isStale(market("2026-12-29"), new Date("2027-03-01T10:00:00Z"))).toBe(true);
  });
});

describe("accesso", () => {
  it("accetta solo la password giusta e resta chiuso se manca", () => {
    expect(passwordMatches("a", "a")).toBe(true);
    expect(passwordMatches("b", "a")).toBe(false);
    expect(passwordMatches("", undefined)).toBe(false);
    expect(passwordMatches("", "")).toBe(false);
  });
  it("rifiuta cookie scaduti, alterati o firmati con un'altra password", () => {
    const token = makeToken("segreta", 1000);
    expect(tokenValid(token, "segreta", 2000)).toBe(true);
    expect(tokenValid(token, "nuova", 2000)).toBe(false);
    expect(tokenValid(token, "segreta", 1000 + 31 * 86_400_000)).toBe(false);
    expect(tokenValid(token.replace(/^\d/, "9"), "segreta", 2000)).toBe(false);
    for (const bad of [undefined, "", "x", "1.2", "."]) expect(tokenValid(bad, "segreta", 0)).toBe(false);
    expect(tokenValid(token, undefined, 2000)).toBe(false);
  });
});

const row = (net: number, p?: number) => ({
  signal: { probability: p === undefined ? null : { value: p, low: 0, high: 1, cases: 200 } },
  outcome: { net_return: net, index_return: 0.01 },
}) as unknown as Closed;

describe("statistiche", () => {
  it("riassume guadagni e perdite", () => {
    const s = summarize([row(0.02), row(-0.01), row(-0.02), row(0.03)])!;
    expect(s.mean).toBeCloseTo(0.005);
    expect(s.profitFactor).toBeCloseTo(5 / 3);
    expect(s.drawdown).toBeCloseTo(0.03);
    expect(s.index).toBeCloseTo(0.01);
    expect(summarize([])).toBeNull();
    expect(summarize([row(0.1)])!.profitFactor).toBeNull();
  });
  it("coincide con l'intervallo di Wilson noto", () => {
    const [low, high] = wilson(8, 10);
    expect(low).toBeCloseTo(0.49, 2);
    expect(high).toBeCloseTo(0.943, 2);
  });
  it("raggruppa le probabilità", () => {
    expect(calibration([row(0.1, 0.62), row(-0.1, 0.64), row(0.1)])).toEqual([{ predicted: 0.63, observed: 0.5, n: 2 }]);
  });
});

describe("quotazioni", () => {
  const signal = { ticker: "ENI.MI", last_close: 10, signal_session: "2026-12-23" };
  const reply = (status: number, body: unknown) => (async () => new Response(JSON.stringify(body), { status })) as typeof fetch;
  it("riporta prezzo, fonte e ora", async () => {
    const q = await quote(signal, reply(200, { chart: { result: [{ meta: { regularMarketPrice: 11, regularMarketTime: 1798459200 } }] } }));
    expect(q).toMatchObject({ price: 11, live: true, source: "Yahoo Finance" });
  });
  it("se la fonte non risponde torna all'ultima chiusura e lo dichiara", async () => {
    for (const get of [reply(429, {}), reply(200, {}), (async () => { throw new Error("rete"); }) as typeof fetch]) {
      expect(await quote(signal, get)).toMatchObject({ price: 10, live: false, at: "2026-12-23" });
    }
  });
});
