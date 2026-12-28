import type { Market } from "./types";

export const MARKET: Record<Market, string> = { XMIL: "Italia", XNYS: "USA" };
export const EXCHANGE: Record<Market, string> = { XMIL: "Borsa Italiana", XNYS: "New York" };
export const REASONS: Record<string, string> = {
  SOURCE_UNREACHABLE: "Fonte non raggiungibile", STALE_LAST_BAR: "Ultima seduta assente",
  MISSING_SESSION: "Storico incompleto", DUPLICATE_DATE: "Date duplicate", INCONSISTENT_BAR: "Prezzi incoerenti",
  ZERO_VOLUME: "Volume nullo", UNEXPLAINED_MOVE: "Variazione oltre il 25% non spiegata",
  SOURCE_MISMATCH: "Fonti discordanti", ILLIQUID: "Scambi insufficienti",
};
export const FLAGS: Record<string, string> = {
  SINGLE_SOURCE: "Fonte singola", EARNINGS_UNVERIFIED: "Data trimestrale non verificata",
  TAX_UNVERIFIED: "Imposta non verificata: applicata per prudenza",
  TAX_PENDING: "Aliquota dell'imposta non ancora in vigore",
};

export const pct = (x: number, digits = 2, sign = true) => new Intl.NumberFormat("it-IT", {
  style: "percent", minimumFractionDigits: digits, maximumFractionDigits: digits,
  signDisplay: sign ? "exceptZero" : "auto",
}).format(x);
export const num = (x: number, digits = 2) => new Intl.NumberFormat("it-IT", {
  minimumFractionDigits: digits, maximumFractionDigits: digits,
}).format(x);
export const money = (x: number, currency: string) => new Intl.NumberFormat("it-IT", {
  style: "currency", currency, minimumFractionDigits: 2, maximumFractionDigits: x < 10 ? 3 : 2,
}).format(x);
/** Data di seduta: è un giorno di calendario, senza fuso. */
export const day = (d: string, year = true) => new Intl.DateTimeFormat("it-IT", {
  day: "numeric", month: "short", ...(year ? { year: "numeric" } : {}), timeZone: "UTC",
}).format(new Date(`${d}T12:00:00Z`));
export const time = (t: string) => new Intl.DateTimeFormat("it-IT", {
  day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Rome",
}).format(new Date(t));
