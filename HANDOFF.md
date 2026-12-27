# Dove sta il lavoro

Scritto il **27 dicembre 2026, 01:00**, aggiornato alle **11:20**. Vale solo oggi: invecchia apposta.
Le tre scritture del progetto non si sovrappongono — [`docs/findings.md`](docs/findings.md) tiene ciò che è
stabilito e resta vero, [`TECH_DEBT.md`](TECH_DEBT.md) ciò che è rotto, questo file dove sta il lavoro adesso.

## In una riga

**La fase 0 è chiusa**: vEcoli ha riprodotto il suo risultato pubblicato, r = 0,7332 contro Schmidt 2015.
E **la fase 1 ha già dato il suo primo risultato vero** — con un percorso ai dati che costa un minuto
invece di 160 GB.

## Lo stato delle fasi

| | Stato | Che cosa la chiude |
|---|---|---|
| **0** fondamenta | ✅ **chiusa** il 27/12 alle 02:33 | [`studies/vecoli-reproduction/results.md`](studies/vecoli-reproduction/results.md) |
| **1** `expression/` | 🔄 **CRISPRi fatto, CRISPRa in ricalcolo** | il verdetto su TNFRSF1A deve reggere anche su GSE190604 |
| **2** `signalling/` | ⬜️ non iniziata | Reactome è utilizzabile (CC0) |
| **3** `metabolism/` | ⬜️ non iniziata | Human-GEM, **non** Recon3D |
| **4** vista 3D | ⬜️ non iniziata | |

## Che cosa sta girando adesso

**Il download della matrice CRISPRa ristimolata**, partito alle 11:05:

```bash
cd ~/projects/tcell-sim
uv run python scripts/data/activation_matrix.py --condition re-stimulated
```

Scrive `data/phase1/HuTcellsCRISPRaPerturbSeq_Re-stimulated.h5Seurat.raw.partial` e riprende da dove sta
(`src/tcell_sim/expression/archive.py`): se muore, **si rilancia lo stesso comando** e richiede solo i byte
che mancano. Il nome finale compare solo quando il CRC-32 dell'archivio torna. Circa 1.364 MB da prendere
a ~55 MB/min: una ventina di minuti.

Il baseline su TNFRSF1A, secondo tentativo, è finito prima:

```bash
cd ~/projects/tcell-sim
uv run python scripts/data/perturbation_effect.py --gene TNFRSF1A --condition Rest \
    --baseline --sample 200 --seed 0 --progress data/phase1/tnfrsf1a_rest_baseline.csv
```

- **Finito alle 03:53**, e i file parziali si sono cancellati da soli. Risultato: **47 geni contro una
  mediana di 2**, percentile 93,0 su 200 perturbazioni, 23,5× la mediana. La regola 10 è soddisfatta.
- **Il primo tentativo è fallito** alle 03:28 con `fsspec.exceptions.FSTimeoutError` dopo ~15 minuti,
  e ha perso tutto: i conteggi stavano in memoria. Ora ogni riga è scritta e chiusa prima di chiedere
  la successiva (`src/tcell_sim/resuming.py`), quindi un secondo timeout costa una riga, non quindici minuti.
- **Se è morto di nuovo**: rilancia lo stesso comando. Riprende dalle righe già fatte e richiede quelle
  che avevano fallito.
- Il Parquet del risultato c'è già: `data/phase1/tnfrsf1a_rest.parquet`, 47 righe, 3514 byte.

Il ciclo di salvataggio ogni 2 minuti è fermo, e la sessione Colab `vecoli` è stata spenta alle 03:10.

⚠️ `colab sessions` mostra **una sessione GPU T4 orfana** (`gpu-t4-s-ft-ass1a0-22w0ki2qqc6z6`) che non è di
questo progetto. **Non toccata.** Se non serve a nessuno, consuma.

## La decisione che bloccava la fase 1, e come è stata presa

Il README dice che la fase 1 si chiude quando *«il verdetto su TNFRSF1A regge il confronto con entrambi i
dataset, CRISPRi e CRISPRa»*. **Quel confronto non si può fare con i dati già calcolati, e ora è misurato.**

Primo ostacolo — i geni significativi non si toccano:

| | |
|---|---|
| CRISPRi (GSE314342), TNFRSF1A spento | **47 geni** al 10% FDR: recettori e componenti NF-κB |
| CRISPRa (GSE190604), TNFRSF1A attivato | **173 letture**, tutte e sole le citochine di GO:0005125 |
| Geni in comune fra i significativi | **zero** |

Secondo ostacolo — allargando a tutte le letture misurate da entrambi, **non c'è accordo**:

| Condizione del CRISPRi | n | Pearson dei log2FC | Stessa direzione |
|---|---|---|---|
| Rest | 87 | **−0,1384** | 40/87 (46%) |
| Stim8hr | 87 | **+0,1668** | 47/87 (54%) |
| Stim48hr | 87 | **−0,1362** | 36/87 (41%) |

Il segno cambia con la condizione e la quota di accordo è quella del caso. **Non è una contraddizione fra i
due esperimenti: è assenza di potenza.** Nessuna delle 12 citochine significative nel CRISPRa ha un FDR sotto
1 nel CRISPRi in condizione stimolata — le citochine sono poco espresse e DESeq2 non le chiama.

> Questo smonta il consiglio che avevo dato alle 04:00. Avevo visto IFNG −0,611 a riposo contro +1,148
> attivato e l'avevo preso per accordo: quel −0,611 ha **FDR nan**, cioè nessuna stima utilizzabile. Corretta
> la condizione e guardati tutti e 87 i geni invece di una manciata scelta bene, l'accordo sparisce.

Le due strade erano: ricalcolare la DE su tutto il trascrittoma dal CRISPRa, oppure cambiare il criterio nel
README. **Presa la prima**, alle 11:05 del 27/12, su «continua» dell'utente dopo che nome, fonte e dimensione
erano stati detti (regola 12).

Prima di scaricare un byte è stato letto, per nulla, lo script degli autori dentro lo stesso archivio
(`Perturb-seq/R/11_cytokine-pseudobulk-DE-re-stim.R`): legge `meta.data$gene` (il bersaglio della guida,
`NO-TARGET` per i controlli) e `meta.data$crispr` (`perturbed` / `NT`), e chiama `FindMarkers` sull'assay SCT
con `features = ` citochine e granzimi, `logfc.threshold = 0`, `min.pct = 0`. **La limitazione alle 173
citochine sta in quell'argomento, non nei dati.** Tolto l'argomento, la stessa chiamata è trascrittomica.
Questo dice che il download non è sprecato, e lo dice prima di farlo.

Due numeri corretti nel farlo:

- i membri sono **1.413,38 MB** e **1.354,07 MB non compressi** (1.364,11 e 1.314,08 deflated), non gli
  «1,30 GB» che avevo detto: quello era il compresso letto in GiB;
- il moltiplicatore di Bonferroni della tabella pubblicata è **esattamente 23.384** su tutte e 679 le righe
  con q < 1, quindi quell'oggetto ha **23.384 feature** contro i **10.282 geni** del CRISPRi.

## Come è chiusa la fase 0

Il run di vEcoli `configs/two_generations.json` è andato a termine su una VM Colab CPU (2 core, 12,35 GB),
**14 task su 14 COMPLETED, uscita 0**. I quattro numeri che il protocollo chiedeva:

| | |
|---|---|
| Pearson contro **Schmidt 2015** | **0,7332** su n = 2131 proteine |
| Pearson contro **Wisniewski 2014** | **0,5999** su n = 2124 proteine |
| Tempo | **5303 s = 88,4 min**, 2,37× i 37 min 20 s della loro CI |
| Picco di memoria | **4,01 GiB** (`runParca`); 4,73 GiB sommando i task sovrapposti |
| Fallimenti | nessuno |

I coefficienti sono **ricalcolati dai punti** del grafico da
[`studies/vecoli-reproduction/read_run.py`](studies/vecoli-reproduction/read_run.py), non letti dal titolo
arrotondato — e arrotondano esattamente allo 0.73 e 0.60 che vEcoli stampa. Il grafico, le 14 righe del trace
e il log sono committati in `studies/vecoli-reproduction/results/`; la VM non esiste più, la ricetta che la
ricostruisce è `setup_colab.sh` nella stessa cartella.

**Il numero che contraddice una nostra decisione**: il picco vero è 4,73 GiB contro gli 8,73 GiB della
macchina locale. La RAM non era il motivo per spostare il lavoro su Colab — il carico sì, e il fatto che
Nextflow confronta la memoria **dichiarata** (8 GB nel default) con quella **totale** della macchina e
fallisce prima di partire, senza guardare quanto il task userà davvero. Due domande separate.

## Il primo risultato della fase 1

Misurato il 2026-12-27 con `scripts/data/perturbation_effect.py`, **senza scaricare niente**:

```
TNFRSF1A spento, condizione Rest
  TNFRSF1A   -2.554   FDR 6.22e-30   <- sul bersaglio: il CRISPRi ha funzionato
  TNFAIP3    -1.009   FDR 8.68e-05
  BIRC3      -0.857   FDR 8.68e-05
  NFKB2      -0.654   FDR 4.90e-05
  RELB       -0.602   FDR 6.21e-04
  TRAF3      -0.518   FDR 3.55e-04
  TNIP1      -0.410   FDR 4.90e-05
  47 geni significativi al 10% FDR
```

I geni a valle sono **la via NF-κB non canonica, tutta in discesa**. È la biologia che TNFRSF1A dovrebbe fare,
e nessuno gliel'ha detto: viene dai dati.

Costo: **58 secondi e pochi MB**, contro i 16,79 GB del file.

## Che cosa è stato deciso e scartato, e perché

Le decisioni che sono costate di più non hanno lasciato codice. Sono queste.

| Scartato | Perché |
|---|---|
| **State** | codice CC BY-NC-SA (ShareAlike, incompatibile con Apache-2.0); la §1.4 esclude la ricerca finanziata da un'entità commerciale, cioè la strada SNEE/Pepite; la lista ordinata dei 2000 geni non è pubblicata; nessun modello rilasciato perturba geni in T primarie |
| **Recon3D** | nessuna licenza dichiarata su vmh.life, solo «For research purposes only»; dentro VMH ci sono dati DrugCentral CC BY-SA 4.0 — **ShareAlike di nuovo** |
| **CELLxGENE per la fase 1** | non ha dati di perturbazione CRISPR |
| **I 51 file bulk di GSE314342** | 31 geni bersaglio, verificati tutti: **TNFRSF1A non c'è**, PLEKHG6 nemmeno |
| **`GSE314342_RAW.tar`** | **160 GB**, e il bucket intero è **1.843 GB**. Evitato: le statistiche erano già calcolate |

## I numeri misurati su cui poggiano le decisioni

Copiati da ciò che li ha prodotti, non ricordati.

| | |
|---|---|
| `GWCD4i.DE_stats.h5ad` | **16,79 GB** · 33.983 perturbazioni × 10.282 geni · 6 layer float64 |
| layer: chunk e compressione | **`None` entrambi** — è questo che rende possibile leggere una riga sola |
| una riga | 10.282 × 8 byte ≈ **82 KB** per layer |
| GSE314342 | **577 campioni**, `RAW.tar` **160 GB**, un `.h5` per corsia ~600 MB |
| bucket CZI | **1.843,7 GB** in 57 oggetti |
| vEcoli | clone **407 MB** con `--filter=blob:none` (1,43 GB senza), **576** pacchetti, Python **3.14.11** |
| questa macchina | **8,73 GiB** di RAM, 18 core, nessuna GPU, 794 GB liberi |
| vEcoli `two_generations` | **5303 s** su 2 core; picco **4,01 GiB**, 4,73 GiB sovrapposti; r 0,7332 e 0,5999 |
| VM Colab CPU | **12,35 GB** di RAM, 2 core, 116 GB liberi, Python 3.13.18, uv 0.13.17 da aggiornare |

## Che cosa è stato fatto in questa sessione (dalle 01:00)

1. **Fase 0 chiusa**: vEcoli riprodotto su Colab, i quattro numeri registrati, la VM spenta.
2. **`src/tcell_sim/expression/`** scritto: `measured.py` (il lettore, spostato da `scripts/`) e
   `baseline.py` (il confronto che la regola 10 richiede).
3. **`src/tcell_sim/results/`** scritto: il Parquet con la provenienza su ogni riga — **il file che
   ms-contradictions leggerà**, ed è l'unico punto di contatto fra i due progetti. Già prodotto una volta.
4. **I test rispecchiano l'albero del sorgente**, e il `sys.path` che ognuno si portava dietro è in
   `tests/conftest.py`, che risale fino a `pyproject.toml`. 101 test.
5. **Il toolbox ha ricevuto la correzione** della radice del progetto, in forma generica, e `toolbox_sync.py`
   dice che le tre copie sono identiche. **Committato ma NON ancora pushato**: serve il via libera.

## Che cosa deve fare la prossima sessione, in ordine

1. **Chiudere la fase 1**, che secondo il README chiede che il verdetto su TNFRSF1A regga su **entrambi** i
   dataset. Oggi regge su uno solo, GSE314342 (CRISPRi). Manca GSE190604 (CRISPRa, CC-BY-4.0, matrici
   `.mtx.gz` da 950 MB + Zenodo 3,05 GB): **nessuno dei due è stato scaricato, e non va scaricato senza
   chiedere.** Prima serve capire se esistono statistiche DE già calcolate, come per GSE314342.
2. **Decidere se mettere in cache le annotazioni**: leggere le `obs` del file remoto costa ~35 s ogni volta, e
   ogni interrogazione le rilegge. Un `data/` locale le renderebbe istantanee.

## Che cosa resta ignoto

✅ *Risolto alle 01:05: la licenza dei dati CZI è **MIT**, letta sulla pagina del dataset. Niente ShareAlike, niente divieto commerciale. Era l'ultima licenza non letta fra quelle su cui il progetto poggia.*


- **I 10.282 geni misurati nelle statistiche sono meno dei 18.130 della matrice.** Con quale criterio sono
  stati filtrati? Il `data_sharing_readme.md` non lo dice.
- **PLEKHG6 non è fra i 10.282**, quindi il caso di prova TNFRSF1A contro PLEKHG6 si percorre in una
  direzione sola. Resta da decidere se cercare un secondo gene di controllo che sia misurato.
- **Il repository non ha un remote**, e `CITATION.cff` dichiara un URL GitHub che non esiste ancora.
