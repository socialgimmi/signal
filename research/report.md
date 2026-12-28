# Risultati della validazione

Dati fino al 24 dicembre 2024 circa: il periodo dal 2024-12-28 in poi non è stato caricato. Metodo e soglie: `SPEC.md`, sezione 6, fissati prima del primo backtest.

**Nessuna delle cinque strategie provate in due giri supera i criteri. L'app non deve pubblicare segnali operativi.**

Survivorship bias: in Italia si usano solo i titoli oggi negli indici; negli USA mancano i prezzi di 101 titoli su 725, quasi tutti usciti dall'indice. In genere questa distorsione migliora i risultati, e nonostante ciò sono negativi.

## Primo giro: criteri

| | Soglia | Italia: Ritracciamento in trend | Italia: Rottura di massimo con volumi | Italia: Forza relativa | USA: Ritracciamento in trend | USA: Rottura di massimo con volumi | USA: Forza relativa |
|---|---|---|---|---|---|---|---|
| Operazioni fuori campione | >= 200 | ✅ 3013 | ✅ 892 | ✅ 2091 | ✅ 5703 | ✅ 3197 | ✅ 4537 |
| Guadagno medio netto, limite inferiore al 95% | > 0 | ❌ -1,02% | ❌ -1,02% | ❌ -1,00% | ❌ -0,39% | ❌ -0,42% | ❌ -0,65% |
| Profit factor netto | >= 1,3 | ❌ 0,55 | ❌ 0,64 | ❌ 0,67 | ❌ 0,88 | ❌ 0,89 | ❌ 0,78 |
| Deflated Sharpe Ratio | >= 0,95 | ❌ 0,00 | ❌ 0,00 | ❌ 0,00 | ❌ 0,02 | ❌ 0,01 | ❌ 0,00 |
| Percentile rispetto a ingressi casuali | > 95 | ❌ 66,6 | ❌ 27,1 | ❌ 64,8 | ❌ 33,2 | ✅ 99,1 | ❌ 0,0 |
| Guadagno medio con slippage doppio | > 0 | ❌ -0,95% | ❌ -0,86% | ❌ -0,83% | ❌ -0,27% | ❌ -0,27% | ❌ -0,49% |
| Peggior guadagno medio con parametri ±20% | > 0 | ❌ -0,79% | ❌ -0,79% | ❌ -0,74% | ❌ -0,18% | ❌ -0,25% | ❌ -0,39% |
| Test finale di 24 mesi | > 0 e >= 1,1 | non eseguito | non eseguito | non eseguito | non eseguito | non eseguito | non eseguito |
| **Esito** | | **bocciata** | **bocciata** | **bocciata** | **bocciata** | **bocciata** | **bocciata** |

Il test finale si esegue solo dopo aver superato gli altri criteri: quei 24 mesi restano quindi utilizzabili.

## Primo giro: dettagli

| | Italia: Ritracciamento in trend | Italia: Rottura di massimo con volumi | Italia: Forza relativa | USA: Ritracciamento in trend | USA: Rottura di massimo con volumi | USA: Forza relativa |
|---|---|---|---|---|---|---|
| Guadagno medio netto | -0,76% | -0,66% | -0,63% | -0,17% | -0,17% | -0,39% |
| Media di ingressi casuali, netta | -0,78% | -0,60% | -0,65% | -0,16% | -0,30% | -0,22% |
| Percentuale di successo | 48,8% | 46,3% | 44,8% | 49,7% | 47,5% | 46,9% |
| Perdita massima | 91% | 84% | 70% | 54% | 54% | 66% |
| 2019, media netta (operazioni) | +0,68% (6) | -1,03% (3) | - | -0,03% (1159) | -0,09% (560) | -0,19% (1041) |
| 2020, media netta (operazioni) | -1,48% (253) | -1,50% (59) | -1,72% (185) | -1,91% (225) | -1,25% (162) | -1,74% (179) |
| 2021, media netta (operazioni) | -0,57% (952) | -0,51% (204) | -0,28% (665) | -0,09% (941) | +0,06% (651) | -0,14% (956) |
| 2022, media netta (operazioni) | -1,38% (412) | -1,05% (117) | -1,05% (177) | -0,43% (1073) | -0,60% (514) | -1,86% (188) |
| 2023, media netta (operazioni) | -0,59% (626) | -0,85% (236) | -0,83% (489) | +0,02% (1178) | +0,05% (808) | -0,54% (1054) |
| 2024, media netta (operazioni) | -0,56% (764) | -0,26% (273) | -0,38% (575) | +0,00% (1127) | -0,09% (502) | -0,18% (1119) |

Tutti i valori sono fuori campione e netti dei costi. La perdita massima è sul portafoglio a peso uguale, sempre investito nelle posizioni aperte.

## Primo giro: lettura

- **Non emerge un vantaggio nella scelta dei titoli, a prescindere dai costi.** Cinque combinazioni su sei non battono in modo significativo ingressi casuali negli stessi giorni.
- **Un'eccezione parziale**: la rottura negli USA batte gli ingressi casuali (99° percentile), ma resta in perdita e con Deflated Sharpe vicino a zero. Con sei confronti, un caso simile può essere fortuna.
- **I costi pesano molto su operazioni di 5 sedute**: 0,30% andata e ritorno negli USA, fino a 0,80% in Italia con l'imposta allo 0,4%.
- **USA al lordo dei costi**: circa +0,13% per operazione per ritracciamento e rottura, -0,09% per forza relativa. Non basta a coprire lo 0,30%.

## Secondo giro: solo USA

Ipotesi, regole e griglie registrate in `SPEC.md` prima dell'esecuzione. Il Deflated Sharpe conta tutti i 52 tentativi USA.

| | Soglia | USA: Inversione in volatilità | USA: Salto con volumi |
|---|---|---|---|
| Operazioni fuori campione | >= 200 | ✅ 2673 | ✅ 319 |
| Guadagno medio netto, limite inferiore al 95% | > 0 | ❌ -0,87% | ❌ -0,35% |
| Profit factor netto | >= 1,3 | ❌ 0,93 | ❌ 1,07 |
| Deflated Sharpe Ratio | >= 0,95 | ❌ 0,01 | ❌ 0,04 |
| Percentile rispetto a ingressi casuali | > 95 | ❌ 23,0 | ❌ 89,2 |
| Guadagno medio con slippage doppio | > 0 | ❌ -0,25% | ✅ +0,01% |
| Peggior guadagno medio con parametri ±20% | > 0 | ❌ -0,36% | ❌ -0,03% |
| Test finale di 24 mesi | > 0 e >= 1,1 | non eseguito | non eseguito |
| **Esito** | | **bocciata** | **bocciata** |

| | USA: Inversione in volatilità | USA: Salto con volumi |
|---|---|---|
| Guadagno medio netto | -0,15% | +0,11% |
| Media di ingressi casuali, netta | -0,10% | -0,12% |
| Percentuale di successo | 53,7% | 49,8% |
| Perdita massima | 62% | 38% |
| 2019, media netta (operazioni) | +0,66% (576) | -0,25% (81) |
| 2020, media netta (operazioni) | -2,92% (176) | -0,79% (14) |
| 2021, media netta (operazioni) | +0,32% (248) | +0,29% (41) |
| 2022, media netta (operazioni) | -0,61% (981) | +0,92% (27) |
| 2023, media netta (operazioni) | +0,23% (145) | +0,64% (64) |
| 2024, media netta (operazioni) | +0,41% (547) | -0,13% (92) |

- **Salto con volumi**: prima media positiva (+0,11%), ma l'intervallo al 95% va da -0,35% a +0,57%. Il profit factor è 1,07 contro 1,3 richiesto, e con lo slippage doppio il guadagno scende a +0,01%. Con 319 operazioni non si distingue dal caso.
- **Inversione**: vince spesso (54%) ma perde in media, soprattutto nel 2020 e nel 2022.
- Il mercato USA era pubblicabile solo nel 22% delle sedute del 2020: l'inversione, che cerca mercati agitati, è quindi poco osservata proprio nella crisi.
- La regola del 25% con fonte singola toglie al salto le notizie più forti. Una seconda fonte (Alpaca) potrebbe confermarle.
- Come registrato in anticipo, non si provano altre varianti sugli stessi dati.

## Dati usati

| | Italia | USA |
|---|---|---|
| Titoli con storico | 100 su 100 | 624 su 725 |
| Sedute pubblicabili | 1524 su 2287 | 2015 su 2262 |
| Quota pubblicabile 2016 | 49% | 100% |
| Quota pubblicabile 2017 | 62% | 100% |
| Quota pubblicabile 2018 | 73% | 100% |
| Quota pubblicabile 2019 | 3% | 100% |
| Quota pubblicabile 2020 | 28% | 22% |
| Quota pubblicabile 2021 | 100% | 80% |
| Quota pubblicabile 2022 | 99% | 100% |
| Quota pubblicabile 2023 | 85% | 100% |
| Quota pubblicabile 2024 | 100% | 100% |

- Fonte singola: Yahoo Finance. Nessuna conferma da una seconda fonte.
- Nel 2019-2020 Milano è quasi sempre sotto la soglia del 90%, soprattutto per barre a volume nullo in Yahoo. Negli USA il blocco del 2020-2021 dipende dalle variazioni oltre il 25% del marzo 2020, non confermabili senza seconda fonte.
- Le regole sui dati non sono state allentate per recuperare queste sedute.

## Revisione indipendente

Prima di leggere qualsiasi rendimento, un agente che non aveva visto la scrittura del codice ha controllato il motore. Ha riscritto da zero il calcolo degli esiti: 0 differenze su 56.919 casi. Nessun uso di dati futuri. Errori trovati e corretti, ognuno con un test:

1. i titoli di nuova quotazione bloccavano l'intero mercato italiano;
2. una sola chiusura mancante dell'indice spegneva la forza relativa per 200 sedute;
3. le ultime 5 sedute del test finale contavano solo se chiuse in anticipo;
4. dividendo e split nello stesso giorno rettificati male;
5. una variante senza operazioni poteva risultare superata.

## Limiti

- L'indice di confronto è di solo prezzo, i titoli includono i dividendi: rende un po' più facile risultare "forti".
- Le trimestrali non sono filtrate.
- Alcuni prezzi "originali" di Yahoo appaiono riscalati dopo aumenti di capitale (per esempio BPER e MPS).
- L'imposta italiana usa lo 0,4%, in attesa di approvazione definitiva. Con lo 0,2% il guadagno medio italiano migliorerebbe al massimo di 0,2 punti e resterebbe negativo.

Nel secondo giro la revisione ha controllato di nuovo le correzioni, confermandole, e le strategie nuove prima di leggerne i rendimenti. Ha trovato due difetti minori, corretti.

Tutte le 88 configurazioni sono in `experiments.csv`; le varianti ±20% sono in `results_*.json`. La copertura per anno in `results_XNYS.json` è un po' alta, perché conta anche titoli il cui storico inizia dopo: i valori corretti sono in `results_XNYS_2.json`.
