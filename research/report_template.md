# Risultati della validazione

Dati fino al 24 dicembre 2024 circa: il periodo dal <!-- FINALE --> in poi non è stato caricato. Metodo e soglie: `SPEC.md`, sezione 6, fissati prima del primo backtest.

**Nessuna delle cinque strategie provate in due giri supera i criteri. L'app non deve pubblicare segnali operativi.**

Survivorship bias: in Italia si usano solo i titoli oggi negli indici; negli USA mancano i prezzi di 101 titoli su 725, quasi tutti usciti dall'indice. In genere questa distorsione migliora i risultati, e nonostante ciò sono negativi.

## Primo giro: criteri

<!-- CRITERI -->

Il test finale si esegue solo dopo aver superato gli altri criteri: quei 24 mesi restano quindi utilizzabili.

## Primo giro: dettagli

<!-- DETTAGLI -->

Tutti i valori sono fuori campione e netti dei costi. La perdita massima è sul portafoglio a peso uguale, sempre investito nelle posizioni aperte.

## Primo giro: lettura

- **Non emerge un vantaggio nella scelta dei titoli, a prescindere dai costi.** Cinque combinazioni su sei non battono in modo significativo ingressi casuali negli stessi giorni.
- **Un'eccezione parziale**: la rottura negli USA batte gli ingressi casuali (99° percentile), ma resta in perdita e con Deflated Sharpe vicino a zero. Con sei confronti, un caso simile può essere fortuna.
- **I costi pesano molto su operazioni di 5 sedute**: 0,30% andata e ritorno negli USA, fino a 0,80% in Italia con l'imposta allo 0,4%.
- **USA al lordo dei costi**: circa +0,13% per operazione per ritracciamento e rottura, -0,09% per forza relativa. Non basta a coprire lo 0,30%.

## Secondo giro: solo USA

Ipotesi, regole e griglie registrate in `SPEC.md` prima dell'esecuzione. Il Deflated Sharpe conta tutti i 52 tentativi USA.

<!-- CRITERI2 -->

<!-- DETTAGLI2 -->

- **Salto con volumi**: prima media positiva (+0,11%), ma l'intervallo al 95% va da -0,35% a +0,57%. Il profit factor è 1,07 contro 1,3 richiesto, e con lo slippage doppio il guadagno scende a +0,01%. Con 319 operazioni non si distingue dal caso.
- **Inversione**: vince spesso (54%) ma perde in media, soprattutto nel 2020 e nel 2022.
- Il mercato USA era pubblicabile solo nel 22% delle sedute del 2020: l'inversione, che cerca mercati agitati, è quindi poco osservata proprio nella crisi.
- La regola del 25% con fonte singola toglie al salto le notizie più forti. Una seconda fonte (Alpaca) potrebbe confermarle.
- Come registrato in anticipo, non si provano altre varianti sugli stessi dati.

## Dati usati

<!-- DATI -->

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
