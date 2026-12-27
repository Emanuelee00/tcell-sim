# Dove sta il lavoro

Scritto il **27 dicembre 2026, 01:00**, aggiornato alle **15:30**. Vale solo oggi: invecchia apposta.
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

**Il baseline della regola 10 sull'accordo** (`scripts/data/agreement_baseline.py`). Alle 15:30 aveva
misurato **35 geni su 62**, e scrive una riga per gene prima di chiedere il successivo.

```bash
cd ~/projects/tcell-sim
uv run python -u scripts/data/agreement_baseline.py --gene TNFRSF1A \
    --progress data/phase1/agreement_baseline.csv
```

**Si puo uccidere in qualunque momento**: `data/phase1/agreement_baseline.csv.partial` tiene i geni gia
misurati e `.csv.progress` quelli gia chiesti. Rilanciando lo stesso comando riparte da li e non rilegge
nulla. Il nome finale `agreement_baseline.csv` compare solo a sweep finito.

Quello che si vede finora, su 35 geni: gli altri stanno fra circa **-0,12 e +0,34**, con la maggior parte
intorno a **-0,05**. TNFRSF1A sta a **-0,3123**. Se la coda tiene, e il piu negativo o quasi, ma **il numero
non e ancora misurato e non va riportato finche lo sweep non finisce**.

Il download della matrice CRISPRa ristimolata e finito alle 11:24: **1.413.380.644 byte, CRC-32 corretto,
1188 s**.

⚠️ `colab sessions` mostrava **una sessione GPU T4 orfana** (`gpu-t4-s-ft-ass1a0-22w0ki2qqc6z6`) che non e di
questo progetto. **Non toccata.** Se non serve a nessuno, consuma.

La memoria di Obscura e stata liberata alle 15:25: **1.435 MB**. I suoi strumenti MCP sono scollegati; per
riaverli serve `/mcp` dell'utente. Per leggere una pagina basta `obscura fetch <indirizzo> --dump text`.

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

## Il risultato della fase 1, e che cosa regge davvero

### 1. Il CRISPRi da solo

Misurato con `scripts/data/perturbation_effect.py`, **senza scaricare niente**:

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

I geni a valle sono **la via NF-κB non canonica, tutta in discesa**. Costo: **58 secondi e pochi MB**, contro
i 16,79 GB del file. **Regola 10 soddisfatta**: 47 geni contro una mediana di 2 su 200 perturbazioni estratte
a caso nella stessa condizione, percentile 93,0, cioè 23,5× la mediana.

### 2. Il CRISPRa ricalcolato, e il cancello che lo rende utilizzabile

La tabella pubblicata si ferma a 173 citochine perché lo script degli autori passa `features =` a
`FindMarkers`. `src/tcell_sim/expression/recomputed.py` rifà la stessa chiamata senza quell'argomento.

**Prima di crederci**: girato sui 173 readout che loro hanno pubblicato, la differenza massima è **5e-16** in
`avg_log2FC` e **4,17e-14** nel log10 del p-value, su tutti e 173. IFNG torna +1,147978736534007 contro il
loro +1,1479787365340068. È l'errore di macchina e nient'altro. Il comando che lo verifica, e che esce 1 se
un giorno smettesse di tornare:

```bash
uv run python scripts/data/activation_transcriptome.py --gene TNFRSF1A --check
```

Sul trascrittoma intero: **883 geni su 23.384 a q ≤ 0,05** (Bonferroni), in **sei secondi**, perché in una
matrice CSC una colonna è contigua e si leggono solo le 2.418 cellule delle due coorti — 452 MB densi invece
dei 5,3 GB dell'intera matrice.

### 3. Le due direzioni, che è quello che il README chiede

```
TNFRSF1A: knockdown (CRISPRi) against activation (CRISPRa, re-stimulated)
condition   shared   pearson  spearman  CRISPRi  CRISPRa   both  opposite         p
Rest          3104   -0.3123   -0.3156       46      304      8         7    0.0352
Stim8hr      10107    0.0647    0.1167        8      680      1         1       0.5
Stim48hr     10107   -0.0137   -0.0015        2      680      1         1       0.5
```

**Spegnere TNFRSF1A a riposo muove il trascrittoma nella direzione opposta ad accenderlo.** Accordo qui
significa anti-correlazione: due perturbazioni opposte devono dare segni opposti. Dei 304 geni che il CRISPRa
chiama significativi e che il CRISPRi stima a riposo: Pearson **−0,4871**, Spearman **−0,5081**.

Tre run indipendenti danno gli stessi numeri.

### 4. Il controllo che rende leggibile il numero 3

Il CRISPRi stima **3.148 geni su 10.282 a riposo** e tutti e 10.282 da stimolato, e l'insieme a riposo è un
**sottoinsieme stretto** di quello stimolato. Quindi una correlazione che compare solo a riposo poteva essere
la condizione oppure la lista di geni, e le due cose si assomigliano. Rifatto su una lista sola di 3.104 geni
per tutte e tre le condizioni (`--restrict common`):

| condizione | Pearson sugli stessi 3.104 geni |
|---|---|
| Rest | **−0,3123** |
| Stim8hr | **+0,0951** |
| Stim48hr | **−0,0546** |

**Parla la condizione, non la lista.** Il controllo sta nel repo, non in uno scratch file: `--restrict`
accetta `measured`, `common`, `called`, e i test verificano che le tre liste siano davvero diverse.

### 5. Il limite, detto e non nascosto

**L'accoppiamento che dà accordo è quello le cui condizioni non combaciano.** Il CRISPRa disponibile è
misurato su cellule *ristimolate*; l'anti-correlazione compare contro il CRISPRi *a riposo*. L'accoppiamento
che combacia — CRISPRi stimolato contro CRISPRa ristimolato — non dà niente.

Il confronto a condizioni pari richiede il secondo oggetto dell'archivio:
`Perturb-seq/data/HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat`, **1.354,07 MB non compressi** (1.314,08 MB
deflated), da `https://zenodo.org/records/5784651`. **Non scaricato**: il comando
`uv run python scripts/data/activation_matrix.py --condition resting` è pronto e aspetta un sì.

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

1. **Scaricare `HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat`** (1.354,07 MB, Zenodo 5784651) e rifare il
   confronto a condizioni pari: Rest contro Resting e Stim contro Re-stimulated. È l'unica cosa che manca
   perché il risultato della fase 1 sia quello che il README descrive, e il comando c'è già. **Serve un sì.**
2. **Riparare il salvataggio di `agreement_baseline.py`**: `at_rows` legge tutte le righe prima di scriverne
   una, ~20 minuti senza salvare. Ogni riga deve finire in `data/phase1/crispri/` appena letta.
3. **Un secondo gene di controllo.** PLEKHG6 non è fra i 10.282 geni misurati, quindi il caso TNFRSF1A contro
   PLEKHG6 si percorre in una direzione sola. Fra i 73 bersagli del CRISPRa ce n'è più d'uno perturbato anche
   dal CRISPRi: il baseline del punto 1 di «che cosa sta girando» li misura tutti, e uno di quelli serve come
   controllo negativo esplicito.
4. **Decidere che cosa fa la fase 2** con questo risultato: la via TNF meccanicistica dovrebbe riprodurre
   l'anti-correlazione, e questo è il primo numero contro cui tararla.
## Che cosa resta ignoto

✅ *Risolto alle 01:05: la licenza dei dati CZI è **MIT**, letta sulla pagina del dataset. Niente ShareAlike, niente divieto commerciale. Era l'ultima licenza non letta fra quelle su cui il progetto poggia.*


- **I 10.282 geni misurati nelle statistiche sono meno dei 18.130 della matrice.** Con quale criterio sono
  stati filtrati? Il `data_sharing_readme.md` non lo dice.
- **PLEKHG6 non è fra i 10.282**, quindi il caso di prova TNFRSF1A contro PLEKHG6 si percorre in una
  direzione sola. Resta da decidere se cercare un secondo gene di controllo che sia misurato.
- ✅ *Risolto alle 11:02: il repository è su `https://github.com/Emanuelee00/tcell-sim`, pubblico, ed è
  l'URL che `CITATION.cff` dichiarava.*
- ✅ *Risolto alle 12:05: le righe CRISPRi lette si tengono in `data/phase1/crispri/`, quindi ogni
  controllo dopo il primo costa zero invece di quattro minuti.*
- **Perché il CRISPRi stima 3.148 geni a riposo e 10.282 da stimolato?** DESeq2 non restituisce una stima
  dove il gene è troppo poco espresso, ma il `data_sharing_readme.md` non dice la soglia. Finché non si sa,
  l'anti-correlazione a riposo poggia su un insieme di geni scelto da un criterio che non conosciamo.
