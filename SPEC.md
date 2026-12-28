# SPEC: segnali long Italia e USA

Uso personale, non commerciale. Nessun ordine, nessun collegamento operativo a broker.
Il testo della richiesta iniziale è la fonte dei requisiti; qui stanno le scelte che lo rendono verificabile.

## Stato delle fasi

| Fase | Stato |
|---|---|
| 0. Fonti e specifica | approvata; Alpaca e Sparcero da provare con chiavi |
| 1. Dati | completata; Alpaca scritto ma non provato dal vivo (mancano le chiavi) |
| 2. Strategie e validazione | eseguita in due giri: nessuna strategia promossa; test finale non usato |
| 3. Automazione | completata: CI, segnali, recupero e issue provati su GitHub; orari programmati ancora da osservare |
| 4. Sito | completata |
| 5. Messa online | preparata: guida in `README.md`; mancano token Vercel e password, che inserisce l'utente |

## 1. Principi

- "Nessun segnale" è un esito normale. Se nessuna strategia supera i criteri, non si pubblicano segnali operativi.
- Metrica principale: guadagno medio netto per operazione, non percentuale di successo.
- Dato assente = titolo escluso per quella seduta, con motivo registrato. Mai interpolare.
- Testi dell'interfaccia: mai "garantito", "sicuro" o equivalenti.

## 2. Dati

Fonti, licenze e limiti: `docs/fonti.md`. Ogni fonte implementa `DataProvider`:

| Metodo | Restituisce |
|---|---|
| `daily_bars(tickers, start, end)` | barre OHLCV **non rettificate**, con fonte e orario di recupero |
| `corporate_actions(tickers, start, end)` | split e dividendi con data di stacco |
| `delayed_quotes(tickers)` | ultimo prezzo, orario, ritardo dichiarato |

La rettifica è fatta dal motore, uguale per tutte le fonti: prezzi rettificati per split e dividendi per gli indicatori; prezzi non rettificati per confronto tra fonti, liquidità e livelli mostrati. Nel backtest la rettifica usa solo eventi con data di stacco fino a T.

### Motivi di esclusione (codici)

| Codice | Regola |
|---|---|
| `SOURCE_UNREACHABLE` | fonte non raggiungibile o risposta non valida |
| `STALE_LAST_BAR` | ultima barra diversa dall'ultima seduta conclusa |
| `MISSING_SESSION` | seduta mancante nella finestra usata |
| `DUPLICATE_DATE` | data ripetuta |
| `INCONSISTENT_BAR` | violato `low <= open, close <= high`, o prezzo non positivo |
| `ZERO_VOLUME` | volume nullo o assente |
| `UNEXPLAINED_MOVE` | variazione oltre 25% senza evento societario né conferma di una seconda fonte |
| `SOURCE_MISMATCH` | chiusure non rettificate distanti oltre 0,5% |
| `ILLIQUID` | controvalore mediano a 20 sedute sotto 2 M EUR (Italia) o 20 M USD (USA) |
| `EARNINGS_IN_WINDOW` | trimestrale prevista nel periodo di detenzione |

- Barre di sedute in corso: scartate prima dei controlli.
- Una sola fonte per il titolo: etichetta "fonte singola", classe di affidabilità massima non assegnabile.
- Meno del 90% dei titoli del mercato supera i controlli di qualità: il mercato non pubblica. `ILLIQUID` e `EARNINGS_IN_WINDOW` sono filtri di selezione, non difetti dei dati, quindi non contano in questo 90%.

### Calendari

`exchange_calendars` con correzione locale datata per `XMIL`, coperta da test. Verificato con la versione 4.13.4: 24 e 31 dicembre 2027 risultano chiusure e la libreria non conosce alcuna mezza seduta di Milano. Dettagli in `docs/fonti.md`.

## 3. Universo

FTSE MIB + FTSE Italia Mid Cap; S&P 500. Composizione storica dove disponibile (S&P 500). Per l'Italia manca finora una serie storica gratuita completa: ogni risultato italiano riporta l'avviso di survivorship bias. Lo stesso avviso vale per i titoli USA cancellati di cui la fonte non ha i prezzi, con il loro numero.

## 4. Regole operative

- Segnale a seduta T chiusa; ingresso all'apertura di T+1.
- Apertura oltre il prezzo massimo di ingresso: segnale annullato, nessuna operazione.
- Seduta 1 = seduta di ingresso. Uscita per stop, target o alla chiusura della seduta 5. È più stretto del limite generale di 7 sedute.
- Stop e target nella stessa barra: conta lo stop. Vale anche nella seduta di ingresso.
- Apertura oltre lo stop: uscita al prezzo di apertura. Apertura oltre il target: uscita al target (scelta prudente).
- Stop e target a multipli di ATR(14) calcolato a T.
- Nessun nuovo segnale su un titolo con segnale già aperto per la stessa strategia.
- Backtest e produzione chiamano la stessa funzione.

- Prezzo massimo di ingresso: chiusura di T + 0,5 ATR. ATR(14) a media semplice, come tutti gli indicatori.
- Massimo 5 nuovi segnali per strategia, mercato e seduta, scelti per punteggio.
- Le regole di qualità valgono anche nel backtest, su una finestra di 250 sedute.
- Dividendi staccati durante la detenzione: accreditati lordi. Imposte personali escluse.
- Barra assente durante la detenzione: si passa alla successiva; se manca l'ultima, si esce all'ultima chiusura nota.
- Le trimestrali non sono filtrate nel backtest, perché dal vivo le date future non sono disponibili: filtrarle solo nello storico lo renderebbe migliore del reale. I segnali riportano "data trimestrale non verificata".

### Famiglie (massimo tre, validate separatamente per mercato)

Griglie fissate in `engine/strategies.py` prima del primo backtest: 36 configurazioni in tutto per mercato.

| Famiglia | Condizioni a T | Punteggio | Griglia |
|---|---|---|---|
| Ritracciamento | chiusura sopra la media a `trend` sedute; RSI(2) sotto `rsi_max` | calo a 3 sedute in ATR | trend 200; rsi_max 5, 10, 15; stop 2, 3 ATR; target 1, 2 ATR |
| Rottura | chiusura sopra il massimo delle `n` sedute precedenti; volume oltre `vol_mult` volte la mediana a 20 | volume relativo | n 20, 55; vol_mult 1,5, 2; stop 2, 3; target 2, 3 |
| Forza relativa | rendimento a `n` sedute meno quello dell'indice, positivo e nel quintile alto; indice sopra la sua media a `trend` | rendimento relativo | n 60, 120; trend 200; stop 2, 3; target 2, 3 |

### Secondo giro di ricerca (registrato il 2026-12-28, prima di eseguirlo)

Solo USA, richiesto dall'utente dopo la bocciatura delle prime tre famiglie. Regole operative, costi, periodi e soglie invariati. Il limite di tre famiglie valeva per la prima versione: qui se ne provano altre due, poi ci si ferma.

| Famiglia | Perché dovrebbe funzionare | Condizioni a T | Punteggio | Griglia |
|---|---|---|---|---|
| Inversione | chi compra dopo vendite forzate è compensato di più quando il mercato è agitato | rendimento a 5 sedute meno l'indice nella quota `q` più bassa; volatilità dell'indice a 20 sedute oltre `vol_min` volte la sua mediana a 200; nessuna notizia nelle ultime 5 sedute | calo relativo | q 0,05, 0,10; vol_min 1; stop 2, 3; target 1, 2 |
| Salto con volumi | le notizie importanti sono assorbite con ritardo | rendimento di T meno l'indice oltre `move` ATR; volume oltre `vol_mult` volte la mediana a 20; chiusura nel quarto alto della barra | salto in ATR | move 2, 3; vol_mult 3; stop 2, 3; target 2, 3 |

- "Notizia" = seduta con variazione relativa oltre 3 ATR in valore assoluto e volume oltre 2,5 volte la mediana. ATR della seduta precedente.
- 16 configurazioni nuove. Per gli USA il Deflated Sharpe conta tutti i 52 tentativi, compresi i 36 del primo giro.
- I dati 2019-2024 sono già stati visti una volta. L'idea del salto è vicina alla "rottura" USA, unica ad aver battuto gli ingressi casuali: non è un'ipotesi del tutto indipendente. Il controllo pulito resta il test finale.
- Se entrambe falliscono, non si provano altre varianti sugli stessi dati senza una nuova decisione dell'utente.

## 5. Costi

File di configurazione con date di validità. Valori iniziali **da confermare dall'utente**:

| Voce | Italia | USA |
|---|---|---|
| Commissione per lato | 0,10% | 0,10% |
| Slippage per lato (spread incluso) | 0,10% | 0,05% |
| Imposta transazioni finanziarie, solo acquisto | vedi sotto | 0 |

- Imposta: 0,2% nel 2026 su mercati regolamentati. 0,4% dal 1° gennaio 2027 **solo dopo la conferma in Gazzetta Ufficiale**.
- Si applica per emittente: sede legale in Italia (tabella con fonte e data, non dedotta dalla quotazione né dal solo ISIN) e non presente nell'elenco MEF degli esenti per capitalizzazione media di novembre sotto 500 M EUR.
- Emittente con stato non verificato: imposta applicata, etichetta "imposta non verificata".
- Validazione: a tutto lo storico si applicano i costi in vigore alla data di esecuzione. Finché l'esito del Senato è incerto, l'Italia va validata con lo 0,4%.
- Costo totale indicativo andata e ritorno per un titolo italiano soggetto: 0,40% + 0,40% = 0,80% nel 2027 (0,60% con l'aliquota 2026). USA: 0,30%, escluso il cambio.

## 6. Validazione

**Criteri fissati il 2026-12-28, prima di qualsiasi backtest. Non si modificano dopo aver visto i risultati.**

### Periodi

- Test finale: segnali dal 2024-12-28 al 2026-12-27, una sola esecuzione per strategia e mercato, a parametri congelati. L'esecuzione è registrata in `research/final_test.lock`.
- Sviluppo: storico precedente, dal 2016 per entrambi i mercati (Italia: Yahoo, verificato; USA: Alpaca, da confermare con le chiavi, altrimenti Yahoo).
- Walk-forward: addestramento 36 mesi, verifica 6 mesi, passo 6 mesi. Intervallo di 10 sedute tra i due, così nessuna operazione di addestramento si sovrappone alla verifica. Stesso intervallo tra sviluppo e test finale.
- In addestramento si sceglie la configurazione con il guadagno medio netto più alto tra quelle con almeno 50 operazioni.

- Parametri per il test finale: scelti con la stessa regola sugli ultimi 36 mesi di sviluppo, poi congelati.
- Quota del 90%: nel backtest si calcola sui titoli di cui la fonte ha lo storico. I titoli cancellati e assenti dalla fonte sono contati e dichiarati a parte.

### Definizioni

- **Guadagno medio netto**: media dei rendimenti per operazione dopo tutti i costi, a peso uguale. Segnali annullati esclusi e contati a parte.
- **Bootstrap**: 10.000 ricampionamenti a blocchi di 10 sedute consecutive, sulle date di segnale; seme fisso.
- **Deflated Sharpe Ratio**: sui rendimenti giornalieri del portafoglio a peso uguale delle posizioni aperte (0 nei giorni senza posizioni). Numero di tentativi e varianza degli Sharpe = tutte le configurazioni registrate per quel mercato, di tutte le famiglie.
- **Ingressi casuali**: 1.000 simulazioni; per ogni data, stesso numero di titoli estratti tra quelli ammissibili quel giorno, stesse regole di uscita e stessi costi. Si confronta il guadagno medio netto.
- **Parametri ±20%**: ogni parametro della configurazione scelta in ciascuna finestra, variato da solo nei due sensi; tutte le varianti devono restare positive.

### Criteri di promozione, per strategia e mercato (tutti obbligatori)

| # | Criterio | Soglia |
|---|---|---|
| 1 | Operazioni fuori campione in walk-forward | >= 200 |
| 2 | Guadagno medio netto | limite inferiore dell'intervallo al 95% > 0 |
| 3 | Profit factor netto | >= 1,3 |
| 4 | Deflated Sharpe Ratio | >= 0,95 |
| 5 | Ingressi casuali | oltre il 95° percentile |
| 6 | Slippage raddoppiato | guadagno medio > 0 |
| 7 | Parametri ±20% | guadagno medio > 0 |
| 8 | Test finale di 24 mesi | guadagno medio netto > 0 e profit factor >= 1,1 |

Chi non supera 1-7 non esegue l'8. Ogni configurazione, anche fallita, va in `research/experiments.csv`.

### Stati

`bocciata` -> nessun segnale. `prova` -> almeno 60 sedute **e** 30 segnali chiusi. `attiva` -> solo se il guadagno medio netto dal vivo è > 0 e il guadagno atteso (walk-forward) cade nel suo intervallo bootstrap al 95%, oppure il risultato dal vivo è superiore. Ritorno automatico in `prova` se la media netta degli ultimi 50 segnali chiusi è < 0.

### Probabilità

Probabilità di chiudere con guadagno netto > 0. Calibrazione isotonica o logistica stimata solo su previsioni fuori campione, controllata sul test finale. Si mostra con intervallo di Wilson al 95% e numero di casi simili. Sotto 100 casi simili: "probabilità non disponibile".

## 7. JSON

Schema unico in `schema/signal.schema.json`, validato in Python alla scrittura e in TypeScript alla costruzione del sito.

- `data/signals/<mercato>/<seduta>.json`: scritto una volta, mai modificato. Vuoto se non ci sono segnali.
- `data/outcomes/<mercato>/<seduta>.json`: esiti stabiliti in quella seduta, solo in aggiunta.
- `data/status.json`: stato corrente, ultime 30 esecuzioni e ultima chiusura dei titoli con segnale aperto.
- `data/method.json`: strategie, criteri e risultati del backtest, scritto da `scripts/report.py`.
- Un segnale si pubblica solo prima dell'apertura in cui si dovrebbe entrare. Dopo, la seduta risulta elaborata senza segnali.
- Affidabilità: `alta` senza avvisi, `media` con uno, `bassa` con più di uno. Avvisi: fonte singola, trimestrale non verificata, imposta non verificata o non ancora in vigore. Con le fonti attuali la trimestrale non è mai verificata, quindi `alta` non è raggiungibile.
- `engine/config/strategies.json` è il registro delle strategie. Lo stato tra prova e attiva si ricava dagli esiti pubblicati.

**Segnale**

| Campo | Note |
|---|---|
| `schema_version`, `id` | `id` = mercato + seduta + ticker + strategia: rende il lavoro idempotente |
| `market`, `ticker`, `company`, `currency` | `XMIL` o `XNYS` |
| `strategy`, `strategy_version`, `strategy_state` | `prova` o `attiva` |
| `signal_session`, `entry_session`, `exit_deadline_session` | date del calendario di mercato |
| `max_entry`, `stop`, `target`, `atr`, `last_close` | prezzi non rettificati |
| `net_risk_reward`, `costs` | aliquote usate, stato dell'imposta |
| `probability` | valore, intervallo, casi simili; oppure `null` con motivo |
| `reliability_class`, `flags` | `SINGLE_SOURCE`, `EARNINGS_UNVERIFIED`, `TAX_UNVERIFIED` |
| `reasons`, `invalidation` | testo in italiano |
| `sources` | fonte, orario di recupero, seduta dei dati |
| `chart` | al massimo 60 chiusure, il minimo per il grafico |

**Esito**: `signal_id`, `status` (`annullato`, `stop`, `target`, `scadenza`), `entry_price`, `exit_price`, `exit_session`, `net_return`, `recorded_at`.

**Stato**: per mercato ultima seduta conclusa, ultima elaborata, percentuale di titoli validi, esclusi per codice, motivo dell'assenza di segnali; strategie con criteri superati e falliti; ultime esecuzioni.

## 8. Domande aperte

Vedi `docs/fonti.md` per quelle sulle fonti.

1. Confermi commissioni e slippage della sezione 5?
2. Test finale unico per strategia: se una strategia viene cambiata dopo averlo visto, quel periodo non è più utilizzabile. Va bene attendere nuovi dati prima di riprovarla?
3. Yahoo con chiamata diretta invece di `yfinance`, che si presenta come un browser?
4. Vuoi provare Sparcero come seconda fonte italiana, sapendo che il gestore non è identificato?
5. Date future delle trimestrali: nessuna fonte gratuita affidabile trovata. Accetti l'etichetta "data trimestrale non verificata" su tutti i segnali?
6. Backtest italiano con composizione attuale degli indici e survivorship bias dichiarato: accettabile per promuovere una strategia, oppure solo per la prova?
