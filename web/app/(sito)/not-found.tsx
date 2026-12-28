import Link from "next/link";

export default function Missing() {
  return (
    <div className="card empty">
      <h2>Pagina non trovata</h2>
      <p>Il segnale o la pagina che cerchi non esiste.</p>
      <p><Link href="/">Torna a Oggi</Link></p>
    </div>
  );
}
