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
uv run python scripts/gene_in_library.py \
  --source "https://ftp.ncbi.nlm.nih.gov/geo/samples/GSM9393nnn/GSM9393828/suppl/GSM9393828_CD4i_R1L01_D1_Rest_sample_filtered_feature_bc_matrix.h5" \
  --gene TNFRSF1A --gene PLEKHG6 --gene PLEKHG5
```

Il file dichiara **27.272** feature `CRISPR Guide Capture` e **18.130** feature `Gene Expression`.

**Le altre due colonne non sono state rifatte qui.** Vengono da una ricerca che ha scaricato e contato i file,
e sono credibili, ma `scripts/gene_in_library.py` legge solo `.h5` in formato 10x, mentre GSE190604 e GSE119450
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

**Niente verificato.** I nomi (BioModels, Reactome, Recon3D, Human1) vengono dalla letteratura e dal piano
iniziale; licenza, versione e aggiornamento di ciascuno sono **da controllare prima dell'uso**, e finché non lo
sono questa sezione resta vuota apposta.

## Una trappola di conteggio, da non ripetere

I file `*_transcriptome_barcode.tsv.gz` di GSE249595 hanno 6.794.880 righe ciascuno: è la **whitelist 10x
completa, non le cellule**. Sommandoli verrebbe fuori «101 milioni di cellule», che è falso. Il numero vero
(586.000) sta solo nel paper.

## Come si controlla se un gene è nella libreria, senza scaricare 160 GB

La lista delle feature di un `.h5` 10x da 600 MB su GEO si legge **senza scaricarlo**, con `h5py` sopra
`fsspec.filesystem("https")`: HDF5 fa range-request e tira giù solo i chunk che servono, pochi MB. Per la regola 8
questa verifica è uno script del repo con un test, non un trucco usa-e-getta.
