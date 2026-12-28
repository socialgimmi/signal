# Segnali long Italia e USA

Leggi `SPEC.md` prima di lavorare: contiene fasi, criteri e schema. Fermati a fine fase 0, 2 e 4.

## Comandi

- `scripts/check.sh`: lint, tipi e test di motore e sito (lo lancia anche l'hook `Stop`)
- `uv run pytest tests/test_quality.py -q`: un solo file
- `uv run python scripts/probe_sources.py yahoo:IT`: prova reale di una fonte
- `uv run python -m engine.publish`: elabora l'ultima seduta conclusa e scrive `data/`
- `npm run dev --prefix web`: sito in locale (serve `SITE_PASSWORD`)

## Decisioni

- I criteri di validazione in `SPEC.md` non si cambiano dopo aver visto risultati. Il test finale si usa una volta sola.
- Backtest e produzione chiamano le stesse funzioni. Mai duplicare una regola.
- I provider restituiscono prezzi originali; rettifica solo in `engine/adjust.py`.
- Yahoo si chiama direttamente, non con `yfinance`, che si presenta come un browser.
- Emittente non verificato in `issuers.csv`: imposta applicata e segnalata. Mai dedurre la sede dalla quotazione.
- Nel repository non entrano storici di prezzi. La cache sta in `.cache/`, ignorata da git.
- Dati sintetici solo in `tests/`. `DATA_DIR` serve a provare il sito con altri dati e blocca la build su Vercel.
- `data/` è scritto solo dal motore: segnali ed esiti pubblicati non si modificano a mano.

## Trappole

- Yahoo rettifica prezzi, volumi e dividendi per gli split successivi: `yahoo.py` torna ai valori originali.
- Yahoo include la barra della seduta in corso.
- Yahoo risponde 429 dagli indirizzi condivisi: rallentare, mai aggirare.
- `exchange_calendars` sbaglia Milano al 24 e 31 dicembre 2027: correzione in `engine/calendars.py`.
- Gli indicatori usano solo medie mobili semplici: il risultato non deve dipendere da quando inizia lo storico.
- Vercel gratuito blocca i commit non scritti dal proprietario: si pubblica da `deploy.yml` con `VERCEL_TOKEN`, senza collegamento Git.
- L'imposta 2027 in `costs.toml` è `pending` finché non è in Gazzetta Ufficiale.
