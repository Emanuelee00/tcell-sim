# tcell-sim

Un simulatore ibrido di **un solo tipo di cellula umana**, la cellula T: un nucleo con regole note, una parte
appresa dai dati, e una vista 3D guidata dai risultati. Serve a capire **che cosa fa in una cellula T un gene
candidato di un locus di rischio della sclerosi multipla** — il primo è TNFRSF1A, al locus di rs1800693.

**Stato al 28 dicembre 2026: fase 1 di 6, con il suo primo risultato.** Spegnere TNFRSF1A in cellule T a riposo
muove il trascrittoma nella direzione opposta ad accenderlo: Pearson **−0,4847**, Spearman −0,5441, su 3.104 geni
condivisi, con **28 geni su 28** chiamati da entrambi gli esperimenti che si muovono in senso opposto
(p = 3,73 × 10⁻⁹). Due esperimenti indipendenti, due laboratori, due tecniche contrarie.

**E non è qualcosa che quei due esperimenti facciano a qualunque gene:** rifatto lo stesso calcolo su tutti
i 59 geni che entrambi perturbano, **nessun altro arriva lì** — la mediana degli altri 58 è −0,0217, e
TNFRSF1A è il più anticorrelato di tutti.

**E il limite, nella stessa riga del risultato:** l'opposizione c'è **a riposo** e non sotto stimolo, e quello
zero sotto stimolo è misurato, non mancante — il knockdown funziona in tutte e tre le condizioni e gli intervalli
al 95% escludono −0,48. Resta una sola spiegazione in piedi, biologica e non dimostrata: il segnale di TNFRSF1A
conta a riposo e viene coperto quando il recettore delle cellule T è acceso.

**Che cosa questo progetto non deciderà:** se al locus rs1800693 conti TNFRSF1A o PLEKHG6. **PLEKHG6 non è
perturbato in nessuno dei due esperimenti**, e nel CRISPRi non è nemmeno fra i 10.282 geni misurati. Era il caso
di prova di partenza; i dati non lo reggono, e sta scritto qui invece che in una nota.

## Cosa non è

- **Non è una cellula umana intera.** Nessun gruppo ne ha una completa, e questo progetto non si chiama
  "cellula virtuale" finché non lo è.
- **Non sostituisce il laboratorio né i trial clinici.** Produce ipotesi da verificare.
- **Non vale fuori dal tipo di cellula e dalle condizioni in cui è stato calibrato.**
- Non prevede effetti su organi o sull'organismo, né sicurezza o efficacia di un farmaco su persone.
- **Non dice attraverso quale gene agisce una variante.** Questo va detto chiaro, perché è la confusione più
  facile da fare: i dati di perturbazione rispondono a «che cosa fa questo gene in una cellula T», non a «quale
  gene la variante regola». La seconda domanda è di eQTL e fine-mapping. L'evidenza che questo progetto aggiunge
  è reale ma diversa, e più debole: *questo gene fa qualcosa in una cellula T, sì o no*.

## Le regole, in breve

1. Nessun modulo si aggiunge finché il precedente non riproduce dati sperimentali reali.
2. Ogni modulo si confronta con un metodo semplice di riferimento. Un modello complicato che non lo batte non serve.
3. Ogni risultato dichiara il suo stato: **simulato**, **appreso** o **misurato**.
4. **Un dato misurato batte una previsione, sempre.** Se un dataset pubblico risponde già alla domanda, la
   risposta si legge dai dati; il modello appreso serve solo per quello che i dati non coprono.
5. Ogni immagine 3D dichiara se è **illustrativa** o **guidata dal modello**. Solo la seconda è scientifica.
6. Formati standard: SBML per i modelli, Parquet per i risultati, AnnData per i dati di singola cellula.
7. Nessun numero, nome di dataset o risultato inventato. Quello che il progetto stabilisce sta in
   [`docs/findings.md`](docs/findings.md) con la sua fonte.

Le regole per intero, e la mappa delle cartelle, stanno in [`CLAUDE.md`](CLAUDE.md).

## Le fasi

| Fase | Cosa si costruisce | Verifica per chiudere |
|---|---|---|
| ✅ **0. Fondamenta** | Ambiente per vEcoli, repository con le regole, dataset verificati | **Chiusa il 27/12/2026**: vEcoli riproduce Schmidt 2015 con r = 0,7332 ([risultato](studies/vecoli-reproduction/results.md)) |
| 🔄 1. Espressione genica | Gene perturbato in ingresso, cambi di espressione in cellule T in uscita, **letti da dati misurati** | **Fatto a condizioni pari**: Pearson −0,4847 (28 geni su 28 di segno opposto, p = 3,73 × 10⁻⁹), e lo stesso numero sotto tutte e tre le restrizioni di lista, quindi non è la lista a produrlo. **È il più anticorrelato dei 59 geni che entrambi gli esperimenti perturbano** (mediana degli altri 58: −0,0217) |
| 2. Via di segnale | Via TNF, meccanicistica, con parametri tarati | Riproduce risposte nel tempo note dalla letteratura |
| 3. Metabolismo | Modello metabolico adattato alla cellula T | Consumi e produzioni coerenti con valori misurati |
| 4. Vista 3D | Visualizzatore web che legge i risultati | Ogni colore o posizione deriva da una colonna dei risultati |
| 5. Integrazione | Interfaccia comune, test, pagina di validazione per versione | Test passati e validazione pubblica a ogni versione |
| 6. Secondo tipo di cellula | Per esempio la microglia, riusando i moduli | Stessa verifica delle fasi 1 e 2 sul nuovo tipo |

## Da dove viene

L'**architettura a moduli** è modellata su [vEcoli](https://github.com/CovertLab/vEcoli) del Covert Lab: un modulo
per processo biologico, configurazione in file, risultati in Parquet. Di vEcoli si riusa **solo l'architettura, mai
i parametri**: i parametri di un batterio non valgono per una cellula umana.

**[State](https://github.com/ArcInstitute/state) dell'Arc Institute doveva essere il motore della fase 1, e non lo
è.** Le verifiche del 26 dicembre 2026 hanno trovato quattro ostacoli, ognuno sufficiente da solo: il suo **codice è
CC BY-NC-SA 4.0**, non una licenza open source, e la clausola ShareAlike renderebbe impossibile Apache-2.0 qui; la
licenza dei **pesi** esclude dall'uso non commerciale la ricerca «sponsored by a Commercial Entity»; la **lista
ordinata dei 2000 geni** che i suoi modelli consumano posizionalmente non è pubblicata ([issue
279](https://github.com/ArcInstitute/state/issues/279) e 280, aperte, senza risposta); e **nessun modello
rilasciato perturba geni in cellule T primarie** — quelli genetici girano su linee cellulari, Jurkat inclusa, che è
leucemica.

Al suo posto ci sono **dati misurati**: [GSE314342](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314342)
(CRISPRi, 12.779 geni spenti in cellule T CD4+ primarie, 4 donatori) e
[GSE190604](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190604) (CRISPRa, 73 geni accesi in T primarie).
**Entrambi contengono TNFRSF1A**, in direzioni opposte. Un dato misurato batte una previsione, sempre: è una
delle regole qui sotto. Il dettaglio, con licenze e dimensioni, è in [`docs/dati.md`](docs/dati.md).

Il modulo appreso non sparisce: cambia mestiere. Smette di prevedere quello che i dati già dicono e serve solo per
i casi che i dati **non** coprono — come PLEKHG6, che in nessun dataset su T primarie è perturbabile.

## Licenza

[Apache-2.0](LICENSE). Vedi [`NOTICE`](NOTICE) per la provenienza del progetto e le licenze dei backend opzionali.
I modelli e i dataset di terzi hanno licenze proprie, registrate in [`docs/dati.md`](docs/dati.md).
