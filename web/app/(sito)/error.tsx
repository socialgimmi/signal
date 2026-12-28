"use client";
export default function Failure({ reset }: { reset: () => void }) {
  return (
    <div className="card empty" role="alert">
      <h2>Pagina non disponibile</h2>
      <p>Si è verificato un errore nel mostrare i dati. I segnali pubblicati non sono stati modificati.</p>
      <button type="button" onClick={reset}>Riprova</button>
    </div>
  );
}
