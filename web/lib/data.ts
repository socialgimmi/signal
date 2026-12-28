import "server-only";
import raw from "@/generated/data.json";
import type { Data, Outcome, Signal } from "./types";

export const data = raw as unknown as Data;
export const outcomes = new Map<string, Outcome>(data.outcomes.map((o) => [o.signal_id, o]));
export const openSignals: Signal[] = data.signals.filter((s) => !outcomes.has(s.id));
