// Forma dei dati descritta in schema/signal.schema.json, che li valida prima della costruzione del sito.
export type Market = "XMIL" | "XNYS";
export type Live = "prova" | "attiva";

export interface Signal {
  id: string; market: Market; ticker: string; company: string; currency: "EUR" | "USD";
  strategy: string; strategy_label: string; strategy_state: Live;
  signal_session: string; entry_session: string; exit_deadline_session: string;
  last_close: number; max_entry: number; stop: number; target: number; atr: number; net_risk_reward: number;
  costs: { buy: number; sell: number; tax: number; tax_status: string };
  probability: { value: number; low: number; high: number; cases: number } | null;
  probability_note: string | null;
  reliability: "alta" | "media" | "bassa";
  flags: ("SINGLE_SOURCE" | "EARNINGS_UNVERIFIED" | "TAX_UNVERIFIED" | "TAX_PENDING")[];
  reasons: string[]; invalidation: string;
  sources: { name: string; retrieved_at: string; session: string }[];
  chart: { d: string; c: number }[];
}
export interface Outcome {
  signal_id: string; status: "annullato" | "stop" | "target" | "scadenza";
  entry_price: number | null; exit_price: number | null; exit_session: string;
  net_return: number | null; index_return: number | null; recorded_at: string;
}
export interface MarketStatus {
  market: Market; last_completed_session: string; processed_session: string | null; processed_at: string | null;
  publishable: boolean; valid_share: number; tickers: number; excluded: Record<string, number>;
  new_signals: number; message: string; sources: string[];
  open_prices: Record<string, { price: number; session: string }>;
  upcoming_closes: { session: string; settled_at: string }[];
}
export interface Status {
  schema_version: 1; generated_at: string; markets: MarketStatus[];
  strategies: { market: Market; family: string; state: "bocciata" | Live }[];
  runs: { at: string; market: Market; session: string; result: string }[];
}
export interface Strategy {
  market: Market; family: string; label: string; study: number; rule: string; promoted: boolean;
  trades: number; mean: number; ci: number[]; win_rate: number; win_rate_ci: number[];
  profit_factor: number; max_drawdown: number; random_mean: number;
  criteria: { label: string; threshold: string; value: string; passed: boolean | null }[];
}
export interface Method {
  schema_version: 1; criteria_fixed_on: string; validated_through: string; strategies: Strategy[];
  data: { market: Market; tickers_with_data: number; tickers_wanted: number; sessions_publishable: number;
    sessions: number }[];
}
export interface Data { status: Status | null; method: Method; signals: Signal[]; outcomes: Outcome[] }
