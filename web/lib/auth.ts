import { createHash, createHmac, timingSafeEqual } from "node:crypto";

export const COOKIE = "accesso";
export const DAYS = 30;
const digest = (s: string) => createHash("sha256").update(s).digest();
const sign = (password: string, expires: string) =>
  createHmac("sha256", password).update(`accesso:${expires}`).digest("hex");

export function passwordMatches(given: string, password: string | undefined): boolean {
  return Boolean(password) && timingSafeEqual(digest(given), digest(password!));
}

export function makeToken(password: string, now: number): string {
  const expires = String(now + DAYS * 86_400_000);
  return `${expires}.${sign(password, expires)}`;
}

/** Senza SITE_PASSWORD nessun accesso è valido: il sito resta chiuso, non aperto. */
export function tokenValid(token: string | undefined, password: string | undefined, now: number): boolean {
  const [expires, mac] = token?.split(".") ?? [];
  if (!password || !expires || !mac || !/^\d+$/.test(expires) || Number(expires) <= now) return false;
  return timingSafeEqual(digest(mac), digest(sign(password, expires)));
}
