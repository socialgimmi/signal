# Fonti dati

Verifica del 28 dicembre 2026. Ogni riga dice **come** è stata verificata:
- **misurato**: chiamata reale con `scripts/probe_sources.py`;
- **indiretto**: riassunto di un motore di ricerca. Le pagine ufficiali non erano raggiungibili dall'ambiente di sviluppo, quindi va riletto alla fonte.

## Esito in breve

| Uso | Fonte | Esito |
|---|---|---|
| Italia, prezzi | Yahoo Finance | funziona (misurato) |
| Italia, seconda fonte | Sparcero, dati MiFID II | candidata gratuita, **non ancora provata**: serve una chiave |
| USA, prezzi | Alpaca Basic | raggiungibile, **non ancora provata**: servono le chiavi |
| USA, seconda fonte | Yahoo Finance | funziona (misurato) |
| USA, comunicazioni societarie | SEC EDGAR | funziona (misurato) |
| Date future delle trimestrali | nessuna trovata | segnali con "data trimestrale non verificata" |

## Yahoo Finance (misurato)

Endpoint `query1.finance.yahoo.com/v8/finance/chart`, 14 titoli italiani e 12 USA.

| Misura | Italia | USA |
|---|---|---|
| Titoli riusciti da GitHub Actions | 14 su 14, primo tentativo | 12 su 12, primo tentativo |
| Barre dal 2016 per titolo | 2.792 | 2.761 |
| Sedute attese da `exchange_calendars` | 2.792 | 2.761 |
| Chiusure mancanti | 0 | 0 |
| Barre OHLC incoerenti | 0 | 0 |
| Barre con volume zero | 3 (SOL 2, STLAM 1) | 0 |
| Prima data nel campione | dal 1986 al 2016 | dal 1970 al 1999 |
| Tempo per titolo | 0,1-0,2 s | 0,2-0,6 s |

- **Blocchi 429**: dall'ambiente di sviluppo 21 chiamate su 26 rifiutate alla prima serie. Con attese crescenti hanno risposto 6 titoli su 8 e poi 5 su 7. Da GitHub Actions nessuno, ma su una sola esecuzione e 26 titoli: **non dimostra** la tenuta sui circa 600 dell'universo completo.
- **Ritardo**: circa 15 minuti per Milano (ultimo scambio 13:05 UTC, richiesta 13:20 UTC).
- **Seduta in corso**: la barra di oggi è già presente a mercato aperto. Va scartata.
- **Rettifiche**: da verificare in fase 1 se la chiusura è già rettificata per gli split. In tal caso il prezzo originale va ricostruito prima del confronto tra fonti.
- **Titoli cancellati**: non provati.
- **Licenza**: non ufficiale. Il README di `yfinance` indica l'API come destinata al solo uso personale (letto alla fonte). I prezzi storici non vanno salvati nel repository.
- **`yfinance`**: la versione 1.9.0 si presenta ai server come un browser Chrome (`_http.py`, `impersonate="chrome"`). Contrasta con la regola di non aggirare i blocchi. Le prove qui sopra usano una chiamata diretta con un nome client generico, senza travestimento, e bastano. Proposta: chiamata diretta, con attese crescenti.

## Alpaca Market Data

- **Misurato**: host raggiungibile, HTTP 401 senza chiavi. Copertura e profondità **non verificate**.
- **Indiretto** ([documentazione](https://docs.alpaca.markets/us/docs/about-market-data-api)): 200 chiamate al minuto; dati SIP solo se più vecchi di 15 minuti.
- Storico dal 2016: non confermato. Lo script chiede barre dal 2015 e, con le chiavi, darà la risposta.
- Da verificare: apertura di un conto gratuito dall'Italia, condizioni d'uso.

## SEC EDGAR (misurato)

- `data.sec.gov/submissions` risponde in 0,1-0,7 s per AAPL, JPM, XOM.
- I risultati trimestrali si riconoscono dai moduli 8-K, voce 2.02, con data di deposito.
- Dà le date **passate**, non quelle future: utile per il backtest, non per sapere se una trimestrale è imminente. Usare le date effettive nel backtest presuppone che fossero note in anticipo: limite da dichiarare.
- La risposta principale contiene solo i documenti recenti. Per JPM copre solo 4 trimestrali: lo storico richiede i file aggiuntivi.
- `www.sec.gov` risponde 403 a uno User-Agent senza contatto; `data.sec.gov` no.
- Lo User-Agent identificativo con un contatto va messo in una variabile d'ambiente, scelto dall'utente. Il limite di richieste va riletto alla fonte.

## Seconda fonte per l'Italia

**Esiste una candidata gratuita, Sparcero, ma non è ancora dimostrato che sia utilizzabile.**

Dati indiretti ([riferimento API](https://sparcero.com/documentation/mifid-ii-api/), [prezzi](https://sparcero.com/pricing/)):
- barre giornaliere non rettificate di Euronext Milan (XMIL), ritardo di 15 minuti;
- storico solo dal **10 ottobre 2025**: basta per il controllo quotidiano delle chiusure, **non** per il backtest;
- 50.000 richieste al giorno, chiave gratuita con sola email, obbligo di citare "Data by Sparcero";
- servizio recente (dominio di settembre 2025) e gestore non identificato: rischio di chiusura.

Conseguenze:
- backtest italiano su fonte singola, da dichiarare nei risultati;
- se la prova con chiave fallisce, tutti i segnali italiani sono "fonte singola", senza classe massima.

| Alternativa | Milano | Costo | Note (tutte indirette) |
|---|---|---|---|
| Twelve Data Pro | sì | circa 229 USD/mese, 191 con pagamento annuale | altre fonti riportano 99 USD: da verificare sul sito |
| EODHD | probabilmente no | da 19,99 USD/mese | [segnalazione di ottobre 2026](https://github.com/kayvonsalari/aristos-council/pull/173): errore 404 per Milano |
| Marketstack | sembra di sì | non trovato | da verificare |
| Stooq | non verificata | gratuita | chiave con CAPTCHA: esclusa dalle prove automatiche |

La migliore a pagamento con copertura di Milano risultante è Twelve Data Pro.

## Composizione storica degli indici

- **S&P 500** (misurato): pacchetto `index-constitution` 2.1.0, licenza MIT. Tra 499 e 504 titoli al 30 giugno di ogni anno dal 2016 al 2026, aggiornato al 21 dicembre 2026. Utilizzabile. Il file di `hanshof/sp500_constituents` si ferma invece ad agosto 2025.
- **FTSE MIB** (indiretto): variazioni su Wikipedia, revisioni dal 2015 e cambi straordinari solo dal 2022.
- **FTSE Italia Mid Cap**: nessuna serie storica gratuita trovata. I risultati italiani avranno survivorship bias.

## Calendari

`exchange_calendars` 4.13.4 (misurato):
- `XMIL` 2027: 24 e 31 dicembre indicati come chiusure. L'errore segnalato è confermato nella libreria.
- `XMIL`: nessuna mezza seduta prevista. Serve una correzione locale.
- `XMIL` 2026: 24 e 31 dicembre chiusi. Per il 24 lo conferma Yahoo: il numero di barre coincide.
- `XNYS`: mezze sedute e ora legale corrette nelle date controllate.

Mezze sedute a Milano il 24 e 31 dicembre 2027: indiretto ([segnalazione](https://github.com/gerrymanoim/exchange_calendars/issues/668), [calendario Euronext](https://live.euronext.com/en/resources/trading-hours-holidays)). Orario di chiusura non ancora certo.

## Imposta italiana sulle transazioni finanziarie (indiretto)

- La [scheda della Camera](https://documenti.camera.it/leg19/dossier/pdf/ID0016fvol1.pdf) porta l'aliquota base dallo 0,4% allo 0,8% dal 1° gennaio 2027, dimezzata sui mercati regolamentati: quindi **da 0,2% a 0,4%**.
- **Non ancora legge**: approvata dalla Camera il 22 dicembre, voto finale del Senato [atteso intorno al 29 dicembre](https://www.pmi.it/impresa/normativa/281376/legge-di-bilancio-iter-calendario.html). Configurare solo dopo la Gazzetta Ufficiale.
- Soglia di 500 milioni: un emendamento proponeva 1 miliardo; le fonti più recenti indicano che resta 500 milioni. Da ricontrollare sul testo finale.
- Elenco ufficiale degli esenti: [MEF, elenco 2026](https://www.mef.gov.it/pubblicita_legale/societa_2026.html). Trovato e caricato anche l'elenco 2027.
- La sede legale va verificata società per società.

## GitHub Actions

- **Misurato**: la prova completa dura circa 35 secondi per mercato ([esecuzione](https://github.com/socialgimmi/signal/actions/runs/52303519733)).
- **Indiretto**: campo `timezone` disponibile dal 2026; sospensione dopo 60 giorni di inattività, forse solo nei repository pubblici.
- Minuti gratuiti nei repository privati e limiti del piano Hobby di Vercel: non riverificati.
