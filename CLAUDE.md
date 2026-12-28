# Segnali long Italia e USA

Leggi `SPEC.md` prima di lavorare: contiene fasi, criteri e schema. Fermati a fine fase 0, 2 e 4.

## Comandi

- `scripts/check.sh`: lint, tipi e test (lo lancia anche l'hook `Stop`)
- `uv run pytest tests/test_quality.py -q`: un solo file
- `uv run python scripts/probe_sources.py yahoo:IT`: prova reale di una fonte

## Decisioni

- I criteri di validazione in `SPEC.md` non si cambiano dopo aver visto risultati. Il test finale si usa una volta sola.
- Backtest e produzione chiamano le stesse funzioni. Mai duplicare una regola.
- I provider restituiscono prezzi originali; rettifica solo in `engine/adjust.py`.
- Yahoo si chiama direttamente, non con `yfinance`, che si presenta come un browser.
- Emittente non verificato in `issuers.csv`: imposta applicata e segnalata. Mai dedurre la sede dalla quotazione.
- Nel repository non entrano storici di prezzi. La cache sta in `.cache/`, ignorata da git.
- Dati sintetici solo in `tests/`.

## Trappole

- Yahoo rettifica prezzi, volumi e dividendi per gli split successivi: `yahoo.py` torna ai valori originali.
- Yahoo include la barra della seduta in corso.
- Yahoo risponde 429 dagli indirizzi condivisi: rallentare, mai aggirare.
- `exchange_calendars` sbaglia Milano al 24 e 31 dicembre 2027: correzione in `engine/calendars.py`.
- Gli indicatori usano solo medie mobili semplici: il risultato non deve dipendere da quando inizia lo storico.
- L'imposta 2027 in `costs.toml` è `pending` finché non è in Gazzetta Ufficiale.
