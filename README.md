# tcell-sim

Un simulatore ibrido di **un solo tipo di cellula umana**, la cellula T: un nucleo con regole note, una parte
appresa dai dati, e una vista 3D guidata dai risultati. Serve a decidere **quale gene muove un locus di rischio
della sclerosi multipla** — il primo caso di prova è TNFRSF1A contro PLEKHG6, sulla variante rs1800693.

**Stato oggi, 26 dicembre 2026: fase 0 di 6.** Non simula ancora niente. Il repository contiene le regole del
progetto, i controlli automatici e la struttura; il primo modulo arriva quando la fase 0 è chiusa, cioè quando
gli ambienti di State e di vEcoli girano e ognuno dei due riproduce un risultato pubblicato.

## Cosa non è

- **Non è una cellula umana intera.** Nessun gruppo ne ha una completa, e questo progetto non si chiama
  "cellula virtuale" finché non lo è.
- **Non sostituisce il laboratorio né i trial clinici.** Produce ipotesi da verificare.
- **Non vale fuori dal tipo di cellula e dalle condizioni in cui è stato calibrato.**
- Non prevede effetti su organi o sull'organismo, né sicurezza o efficacia di un farmaco su persone.

## Le regole, in breve

1. Nessun modulo si aggiunge finché il precedente non riproduce dati sperimentali reali.
2. Ogni modulo si confronta con un metodo semplice di riferimento. Un modello complicato che non lo batte non serve.
3. Ogni risultato dichiara il suo stato: **simulato**, **appreso** o **misurato**.
4. Ogni immagine 3D dichiara se è **illustrativa** o **guidata dal modello**. Solo la seconda è scientifica.
5. Formati standard: SBML per i modelli, Parquet per i risultati, AnnData per i dati di singola cellula.
6. Nessun numero, nome di dataset o risultato inventato. Quello che il progetto stabilisce sta in
   [`docs/findings.md`](docs/findings.md) con la sua fonte.

Le regole per intero, e la mappa delle cartelle, stanno in [`CLAUDE.md`](CLAUDE.md).

## Le fasi

| Fase | Cosa si costruisce | Verifica per chiudere |
|---|---|---|
| **0. Fondamenta** | Ambienti per State e vEcoli, repository con le regole | Riprodurre un risultato pubblicato di ciascuno |
| 1. Espressione genica | Gene perturbato in ingresso, cambi di espressione in cellule T in uscita | Perturbazioni tenute fuori dall'addestramento, contro un metodo semplice |
| 2. Via di segnale | Via TNF, meccanicistica, con parametri tarati | Riproduce risposte nel tempo note dalla letteratura |
| 3. Metabolismo | Modello metabolico adattato alla cellula T | Consumi e produzioni coerenti con valori misurati |
| 4. Vista 3D | Visualizzatore web che legge i risultati | Ogni colore o posizione deriva da una colonna dei risultati |
| 5. Integrazione | Interfaccia comune, test, pagina di validazione per versione | Test passati e validazione pubblica a ogni versione |
| 6. Secondo tipo di cellula | Per esempio la microglia, riusando i moduli | Stessa verifica delle fasi 1 e 2 sul nuovo tipo |

## Da dove viene

L'**architettura a moduli** è modellata su [vEcoli](https://github.com/CovertLab/vEcoli) del Covert Lab: un modulo
per processo biologico, configurazione in file, risultati in Parquet. Di vEcoli si riusa **solo l'architettura, mai
i parametri**: i parametri di un batterio non valgono per una cellula umana.

Il modulo dell'espressione genica può usare [State](https://github.com/ArcInstitute/state) dell'Arc Institute come
**backend opzionale**, installato a parte, i cui pesi non vengono mai ridistribuiti qui. State ha una licenza
propria che limita l'uso commerciale, e quella licenza governa State, non questo progetto: per questo il modulo
dell'espressione porta sempre con sé anche un'implementazione di riferimento che non dipende da State.

## Licenza

[Apache-2.0](LICENSE). Vedi [`NOTICE`](NOTICE) per la provenienza del progetto e le licenze dei backend opzionali.
I modelli e i dataset di terzi hanno licenze proprie, registrate in [`docs/dati.md`](docs/dati.md).
