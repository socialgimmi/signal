# Segnali long Italia e USA

Sito personale che, dopo ogni chiusura di borsa, controlla i titoli di FTSE MIB, FTSE Italia Mid Cap e S&P 500 e pubblica eventuali segnali di acquisto con stop, target e data di uscita.

**Oggi non pubblica segnali.** Le 5 strategie provate non hanno mostrato un guadagno al netto dei costi. I numeri sono in [research/report.md](research/report.md).

Strumento informativo personale, non è consulenza finanziaria. Puoi perdere il capitale investito.

## Come funziona

1. GitHub Actions scarica i prezzi, li controlla e salva i risultati nella cartella `data/`.
2. Subito dopo, un secondo lavoro pubblica il sito aggiornato su Vercel.
3. Tu apri il sito e inserisci la password.

Non serve tenere acceso il computer.

## Messa online

Servono un account GitHub (questo) e un account gratuito su [vercel.com](https://vercel.com/signup). Il piano gratuito di Vercel vale solo per uso personale e non commerciale.

Le chiavi si inseriscono solo nelle pagine indicate qui sotto. Non scriverle in chat, nelle issue o nei file.

### 1. Rendi privato il repository

Su GitHub: **Settings > General > Danger Zone > Change visibility > Make private**.

### 2. Crea il token di Vercel

1. Apri [vercel.com/account/settings/tokens](https://vercel.com/account/settings/tokens).
2. Crea un token di nome `github`, con accesso al tuo account e la scadenza che preferisci. Alla scadenza andrà rifatto.
3. Copialo: si vede una volta sola.

### 3. Inseriscilo su GitHub

**Settings > Secrets and variables > Actions > New repository secret**. Nome: `VERCEL_TOKEN`. Valore: il token.

### 4. Pubblica

Scheda **Actions > Sito > Run workflow**. Al termine il progetto `segnali-long` compare su Vercel. Il sito esiste ma resta chiuso, perché manca la password.

Non collegare il repository dalla pagina di Vercel: non serve.

### 5. Scegli la password del sito

1. Su Vercel apri **segnali-long > Settings > Environment Variables**.
2. Aggiungi `SITE_PASSWORD` per l'ambiente **Production**. Usane una lunga e non usata altrove.
3. Ripeti il passo 4: la password vale dalla pubblicazione successiva.

L'indirizzo del sito è nella pagina del progetto, alla voce **Domains**.

### 6. Seconda fonte per gli USA (facoltativa)

Con un account gratuito [Alpaca](https://alpaca.markets) i prezzi USA vengono confrontati tra due fonti. Aggiungi su GitHub, come al passo 3, `ALPACA_API_KEY_ID` e `ALPACA_API_SECRET_KEY`. Questa parte non è ancora stata provata con chiavi reali.

## Come verificare che funzioni

- **Sul sito**: in **Oggi** i due mercati risultano "Aggiornato". In **Metodo**, in fondo, ci sono le ultime esecuzioni.
- **Su GitHub**: nella scheda **Actions** le esecuzioni di "Segnali" e "Sito" hanno la spunta verde.

Orari di "Segnali", ora di Roma: 18:37 e 23:17 dal lunedì al venerdì, recupero alle 7:23 dal martedì al sabato. GitHub può ritardarli anche di molti minuti.

## Se qualcosa si blocca

| Cosa vedi | Cosa fare |
|---|---|
| Avviso rosso "Dati non aggiornati" | Tra la chiusura e l'esecuzione della sera è normale. Se resta il giorno dopo: **Actions > Segnali > Run workflow** |
| Issue "Segnali: esecuzione non riuscita" | Di solito la fonte dei prezzi non rispondeva. Rilancia "Segnali": ripeterlo non crea doppioni |
| Issue "Sito: pubblicazione non riuscita" | Controlla che `VERCEL_TOKEN` non sia scaduto, poi rilancia "Sito" |
| "Sito" ha la spunta verde ma nulla cambia | Apri l'esecuzione: se dice che manca `VERCEL_TOKEN`, ripeti i passi 2 e 3 |
| "Accesso non configurato" | Manca `SITE_PASSWORD`: ripeti il passo 5 |
| Le esecuzioni programmate non partono più | GitHub può sospenderle nei repository fermi da tempo: **Actions > Segnali > Enable workflow** |

Chiudi tu le issue quando il problema è risolto. Per cambiare password modifica `SITE_PASSWORD` e rilancia "Sito": chi era già entrato dovrà rientrare.

## Cosa controllare nel tempo

- **Imposta italiana 2027**: l'aliquota dello 0,4% è segnata come non ancora in vigore. Quando è in Gazzetta Ufficiale, va aggiornata in `engine/config/costs.toml`.
- **Commissioni**: i costi in quel file sono ipotesi. Vanno sostituiti con quelli del tuo broker.
- **Calendari**: arrivano a fine 2027. Dopo, il motore si ferma con un errore finché non si aggiorna la libreria.
- **Titoli italiani**: indici ed elenco delle società esenti cambiano nel tempo. Si aggiornano con `scripts/update_italy.py`.

## Per chi sviluppa

Regole in [SPEC.md](SPEC.md), fonti in [docs/fonti.md](docs/fonti.md), comandi in [CLAUDE.md](CLAUDE.md).
