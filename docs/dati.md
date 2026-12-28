# I dati pubblici che servono

Ogni dataset qui ha **licenza, dimensione e link**, e dice esplicitamente **che cosa non è stato verificato**.
Un dataset non si usa finché la sua licenza non è stata letta e scritta qui (regola 12 del `CLAUDE.md`), e un file
grande non si scarica senza prima dire nome, fonte e dimensione e avere il permesso.

**Verifiche del 26 dicembre 2026.** I numeri qui sotto o sono citati dal paper, o sono stati contati direttamente
sui file primari: dove è l'uno e dove è l'altro, è scritto. Nessun file è stato ancora scaricato nel progetto.

## Fase 1 — espressione genica dopo una perturbazione

Tutti e tre sono **pubblici, senza dbGaP e senza EGA**: verificato scaricando davvero dall'FTP dell'NCBI e con una
range-request su Zenodo, senza autenticazione.

| Dataset | Che cos'è | Licenza | Dimensione | Link |
|---|---|---|---|---|
| **GSE314342** | CRISPR**i** su CD4+ naive **primarie**, 4 donatori, 3 condizioni (Rest, Stim 8h, Stim 48h). 26.504 gRNA su 12.779 geni; 33,4 M cellule dopo QC, 21,99 M (65,8%) con una sola guida; in media 575 cellule per gene per condizione | GEO: pubblico dal 6 feb 2026, nessun dbGaP. I processati sulla **CZI Virtual Cells Platform: MIT** | `GSE314342_RAW.tar` = **160 GB** (da non scaricare). I singoli `.h5` per campione si prendono uno per uno; 577 campioni | [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314342) · [CZI](https://virtualcellmodels.cziscience.com/dataset/genome-scale-tcell-perturb-seq) · PMID 42664972 |
| **GSE190604** | CRISPR**a** (SAM) su T primarie bulk (CD3+, 2 donatori), a riposo e ristimolate. 154 guide, 73 geni + 8 non-targeting; 61.041 cellule con esattamente una guida (conteggio diretto) | GEO: pubblico dal 4 feb 2022. Record Zenodo: **CC-BY-4.0** | matrice 10x (`matrix.mtx.gz` 950 MB) + guide-calls. Zenodo: `CRISPRa-Perturb-seq.zip` **3,05 GB**, oggetti Seurat già processati | [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190604) · [Zenodo](https://zenodo.org/records/5784651) · PMID 35113687 |
| **GSE119450** | CROP-seq su CD8+ **primarie**, 2 donatori, ± stimolazione TCR. 48 sgRNA su 20 geni + 8 non-targeting; 36.994 cellule con una sgRNA (conteggio diretto) | GEO: pubblico | matrice 10x, **328 MB** in tutto | [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE119450) · PMID 30449619 |

### Il caso di prova: TNFRSF1A contro PLEKHG6

Controllato **sulle liste di guide reali**, non sul testo dei paper. La colonna di GSE314342 è stata rimisurata
da questo repository; le altre due no, e la differenza è segnata.

| Gene | GSE314342 (CRISPRi) | GSE190604 (CRISPRa) | GSE119450 |
|---|---|---|---|
| **TNFRSF1A** | ✅ **perturbato e misurato** | presente, **1.260 cellule** a singola guida | assente |
| **PLEKHG6** | ✅ **non perturbato, solo misurato** | assente | assente |
| **PLEKHG5** | ✅ perturbato e misurato | — | — |
| | **misurato qui**, `make`-abile: vedi sotto | riferito da una ricerca | riferito da una ricerca |

**La colonna di GSE314342 si rifà in un minuto**, ed è il modo in cui è stata ottenuta:

```bash
uv run python scripts/data/gene_in_library.py \
  --source "https://ftp.ncbi.nlm.nih.gov/geo/samples/GSM9393nnn/GSM9393828/suppl/GSM9393828_CD4i_R1L01_D1_Rest_sample_filtered_feature_bc_matrix.h5" \
  --gene TNFRSF1A --gene PLEKHG6 --gene PLEKHG5
```

Il file dichiara **27.272** feature `CRISPR Guide Capture` e **18.130** feature `Gene Expression`.

**Le altre due colonne non sono state rifatte qui.** Vengono da una ricerca che ha scaricato e contato i file,
e sono credibili, ma `scripts/data/gene_in_library.py` legge solo `.h5` in formato 10x, mentre GSE190604 e GSE119450
distribuiscono matrici `.mtx.gz` con le chiamate delle guide in un file a parte. Rifarle richiederebbe un
lettore che oggi non serve: si scriverà quando quei dataset entreranno davvero nella fase 1.

Su TNFRSF1A ci sono quindi **perdita e guadagno di funzione**, nello stesso tipo cellulare, da due laboratori.
PLEKHG6 **non è perturbabile** in nessun dataset su T primarie, ma **è misurato come lettura** in entrambi i
principali (`ENSG00000008323`). Il caso di prova si percorre in una direzione sola.

**Non verificato**: *perché* PLEKHG6 manchi. L'ipotesi è che la libreria di GSE314342 sia l'unione dei geni che
coprono il >99% dell'espressione in DICE, ENCODE e Tabula Sapiens, e che PLEKHG6 sia sotto soglia nelle T. Il
criterio di costruzione della libreria è un fatto; che PLEKHG6 sia sotto soglia è un'inferenza, **da confermare**.
Se fosse vero, l'assenza sarebbe essa stessa un'evidenza.

## Quello che NON serve, verificato

Scritto qui perché cercarlo di nuovo sarebbe lavoro rifatto a vuoto.

| Fonte | Perché non serve |
|---|---|
| **CELLxGENE Discover** | **Nessun dataset di perturbazione CRISPR.** API interrogata il 2026-12-26: 415 collezioni, 2.311 dataset, nessun `assay` con CRISPR / Perturb / CROP / screen. È un archivio di atlanti non perturbati; l'unica perturbazione è chimica (sci-Plex). Il piano iniziale lo elencava fra le fonti della fase 1: **era un errore** |
| **Arc Virtual Cell Atlas** | **Nessuna cellula T primaria.** Tahoe-100M è perturbazione *chimica* su 50 modelli tumorali (CC0 1.0); scBaseCount è osservazionale; Virtual Cell Challenge 2025 è su H1 hESC |
| **Replogle et al. 2022** | **Nessuna cellula T**: K562 e RPE1. La stringa "primary human" compare 0 volte nel full text |
| **GSE249595** (Jurkat) | Linea leucemica T, non primaria, e la lettura TAP-seq misura **solo 374 geni**, non il trascrittoma. Contiene sia TNFRSF1A sia PLEKHG6, ma su una linea cellulare |
| **GSE171737** (Freimer/Weinstock) | Non è Perturb-seq: screen di knockout in bulk RNA-seq, nessuna lettura single-cell |
| **GSE297472** | La parte CRISPRi single-cell citata nell'abstract **non è depositata**: il SuperSeries contiene solo MPRA e conteggi gRNA in bulk. Concettualmente vicinissimo a questo progetto: da inseguire |

## Fase 2 — via di segnale, e fase 3 — metabolismo

I quattro nomi del piano iniziale (BioModels, Reactome, Recon3D, Human1) **sono stati controllati**: licenza,
versione e stato di manutenzione sono più in basso, in [«Le fasi 2 e 3: le licenze controllate
ora»](#le-fasi-2-e-3-le-licenze-controllate-ora-non-quando-serviranno). Tre su quattro si possono usare; uno,
Recon3D, è bloccato, e questo si sa **prima** di averci costruito sopra un piano, non dopo.

Che cosa resta **non verificato** di questi quattro: la dimensione dei file, se contengono una rete del TNF
adatta a una cellula T, e se la ricostruzione metabolica di Human-GEM si può specializzare su un tipo cellulare
immunitario. Sono domande della fase 2 e della fase 3, e si rispondono lì.

## Una trappola di conteggio, da non ripetere

I file `*_transcriptome_barcode.tsv.gz` di GSE249595 hanno 6.794.880 righe ciascuno: è la **whitelist 10x
completa, non le cellule**. Sommandoli verrebbe fuori «101 milioni di cellule», che è falso. Il numero vero
(586.000) sta solo nel paper.

## Come si controlla se un gene è nella libreria, senza scaricare 160 GB

La lista delle feature di un `.h5` 10x da 600 MB su GEO si legge **senza scaricarlo**, con `h5py` sopra
`fsspec.filesystem("https")`: HDF5 fa range-request e tira giù solo i chunk che servono, pochi MB. Per la regola 8
questa verifica è uno script del repo con un test, non un trucco usa-e-getta.

## Le fasi 2 e 3: le licenze controllate ora, non quando serviranno

State ci è costato una fase intera perché la licenza è stata letta **dopo** aver costruito il piano su di essa.
I modelli che servirebbero alle fasi 2 (segnalazione) e 3 (metabolismo) sono quattro, e tre su quattro sono già
nel piano come se fossero disponibili. Letti il 27 dicembre 2026, sulle pagine ufficiali.

| Risorsa | Licenza letta sulla pagina | Usabile in un progetto Apache-2.0? |
|---|---|---|
| **Reactome** | dati **CC0**, software **Apache-2.0**, illustrazioni CC BY 4.0 | ✅ **sì, senza condizioni** sui dati |
| **BioModels** | **CC0 1.0** | ✅ **sì, senza condizioni** |
| **Human-GEM** | **CC BY 4.0** | ✅ **sì, con attribuzione** |
| **Recon3D / ReconX (VMH)** | **nessuna licenza dichiarata** | ⛔️ **no: bloccato** |

### Reactome — il più aperto dei quattro, e l'avevamo dato per scontato

Dalla sua pagina `reactome.org/license`, resa in JavaScript (curl restituisce una pagina vuota, va letta con un
browser headless):

> «**Data**: All data in the Reactome database and files derived from that data are licensed under the Creative
> Commons Public Domain Dedication (**CC0**). User may copy, modify, and distribute these data, **even for
> commercial purposes**, without asking for permission. Attribution is encouraged but not required.»

E il software: «all Reactome software is licensed under the **Apache License 2.0**», con due eccezioni dichiarate
— le dipendenze con licenze copyleft (GPL-3), e **FoamTree**, software di Carrot Search sotto licenza speciale,
che però serve solo alla vista ReacFoam e non ai dati. Release **99**, del 2026-12-14, letta dal loro
Content Service.

### BioModels — CC0, e lo dice esplicitamente per l'uso commerciale

> «provided under the terms of the Creative Commons **CC0** Public Domain Dedication license. This means you are
> entitled to use the encoded models in absolutely any manner you deem suitable, verbatim, or with modification,
> alone or embedded in a larger context, redistribute them (**commercially or not**)»

**Non verificato**: la pagina copre il dataset nel suo insieme. I modelli autogenerati (Path2Models) e le note dei
singoli modelli non sono stati controllati uno per uno.

### Human-GEM — CC BY 4.0, vivo

`LICENSE.md` nel repository dice «Creative Commons **Attribution 4.0 International**». GitHub concorda:
`CC-BY-4.0`, non archiviato, **182 stelle**, ultimo push **2026-12-20** — una settimana fa. Versione **2.2.0**.
Nessuna clausola ShareAlike, nessun divieto commerciale: l'unico obbligo è l'attribuzione, e il modello si può
ridistribuire dentro questo repository.

182 stelle sono sotto la soglia che usiamo per gli strumenti. **Per un modello scientifico quella soglia non
vale**: è una ricostruzione metabolica a scala genomica del gruppo di Chalmers con oltre 3.000 commit, non un
plugin. Il criterio giusto qui è se è curata, citata e aggiornata, e lo è.

### Recon3D — bloccato, e per la stessa ragione di State

**Le pagine di VMH non dichiarano nessuna licenza per la ricostruzione.** La home porta solo
«Disclaimer: For research purposes only», che è una **limitazione d'uso, non una licenza**: non dice cosa è
permesso, dice cosa non lo è.

Peggio: la pagina About elenca le licenze dei dati di terzi che VMH incorpora, e fra queste c'è

> «DrugCentral data are licensed under **CC BY-SA 4.0**, which requires attribution **and share-alike**.»

**ShareAlike di nuovo** — la clausola esatta che ha reso State inutilizzabile. Non è detto che quei dati siano
dentro la ricostruzione metabolica; è detto che sono dentro VMH, e nessuno ha scritto dove finisce l'uno e
comincia l'altro.

C'è anche un secondo fatto: la pagina About dice che il modello umano attuale è «**ReconX**, the continuously
curated successor of Recon3D». Il file che si scarica oggi **potrebbe non essere Recon3D**, il modello del paper
che il piano cita (Brunk et al., Nature Biotechnology 36:272–281, 2018).

**Decisione: Recon3D esce dal piano della fase 3 e al suo posto c'è Human-GEM**, che fa la stessa cosa con una
licenza dichiarata. Una licenza non trovata è un blocco, non un permesso. Se un giorno Recon3D servisse davvero,
si scrive agli autori e si chiede per iscritto: è una domanda, non una ricerca.

---

## Reactome — gli insiemi di geni per via biologica

| | |
|---|---|
| file | `ReactomePathways.gmt.zip`, **303.347 byte** compressi, 1.048.701 scompattati |
| fonte | `https://reactome.org/download/current/ReactomePathways.gmt.zip` |
| preso il | 28 dicembre 2026 |
| licenza | **CC0** — dominio pubblico, nessuna condizione |
| dove sta | `data/reactome/`, **non committato**: si riscarica in due secondi |

Formato GMT standard: una riga per insieme, nome e identificatore stabile, poi i geni. Gli insiemi che
servono alla fase 1 e che apriranno la fase 2:

| insieme | identificatore | geni |
|---|---|---|
| TCR signaling | R-HSA-202403 | 113 |
| Adaptive Immune System | R-HSA-1280218 | 1.170 |
| Immune System | R-HSA-168256 | 2.530 |

**Una cosa da sapere prima di usarli**, trovata il 28 dicembre: gli insiemi Reactome **non contengono tutto
quello che un immunologo chiamerebbe «un gene della cellula T»**. SLA2, TBX21, CD2 e GATA3 non sono in «TCR
signaling», benché TBX21 e GATA3 siano i regolatori maestri di Th1 e Th2. Un'assenza da un insieme Reactome
non è un'assenza dalla biologia: è un'assenza da quella particolare annotazione, che ha i suoi criteri.

Questo ha conseguenze pratiche su un test di arricchimento. Dei 59 geni dello sweep della fase 1 solo **5**
cadono in «TCR signaling», il che lascia pochissima potenza, e il test risulta negativo (p = 0,33) senza che
questo dica granché in nessuna delle due direzioni. Il dettaglio è in [`findings.md`](findings.md) e lo
script che lo esegue è `scripts/audit/pathway_enrichment.py`.
