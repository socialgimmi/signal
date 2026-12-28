import type { Metadata } from "next";

export const metadata: Metadata = { title: "Accesso" };
const ERRORS: Record<string, string> = {
  password: "Password non corretta.",
  configurazione: "Accesso non configurato: manca la variabile SITE_PASSWORD su Vercel.",
};

export default async function Login({ searchParams }: { searchParams: Promise<{ errore?: string }> }) {
  const error = ERRORS[(await searchParams).errore ?? ""];
  return (
    <main className="wrap">
      <form className="card login" method="post" action="/api/login">
        <h1>Segnali long</h1>
        <p className="muted">Italia e USA. Accesso riservato.</p>
        <label htmlFor="password">Password</label>
        <input id="password" name="password" type="password" autoComplete="current-password" required
          aria-describedby={error ? "errore" : undefined} />
        {error && <p id="errore" role="alert" className="bad">{error}</p>}
        <button type="submit">Entra</button>
      </form>
    </main>
  );
}
