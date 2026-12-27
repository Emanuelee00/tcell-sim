# Dove sta il lavoro

Scritto il **27 dicembre 2026, 01:00**. Vale solo oggi: invecchia apposta.
Le tre scritture del progetto non si sovrappongono — [`docs/findings.md`](docs/findings.md) tiene ciò che è
stabilito e resta vero, [`TECH_DEBT.md`](TECH_DEBT.md) ciò che è rotto, questo file dove sta il lavoro adesso.

## In una riga

La fase 0 è a un passo dalla chiusura, e **la fase 1 ha già dato il suo primo risultato vero** — con un
percorso ai dati che costa un minuto invece di 160 GB.

## Lo stato delle fasi

| | Stato | Che cosa la chiude |
|---|---|---|
| **0** fondamenta | 🔄 **in corso** | il run di vEcoli `two_generations`, vedi sotto |
| **1** `expression/` | 🟡 **dati in mano, modulo non scritto** | il lettore funziona; manca il modulo |
| **2** `signalling/` | ⬜️ non iniziata | Reactome è utilizzabile (CC0) |
| **3** `metabolism/` | ⬜️ non iniziata | Human-GEM, **non** Recon3D |
| **4** vista 3D | ⬜️ non iniziata | |

## Che cosa sta girando adesso

**Il run di riproduzione di vEcoli.** Avviato alle 00:32, criteri in
[`studies/vecoli-reproduction/protocol.md`](studies/vecoli-reproduction/protocol.md).

```bash
cd ~/projects/vecoli
export PATH="$HOME/.local/bin:$PATH"
uv run --env-file .env runscripts/workflow.py --config configs/two_generations.json
```

- Log: `/tmp/claude-1000/s/341761764585/scratchpad/vecoli-run.log` — **in `/tmp`, quindi si perde al riavvio.**
- Alle 00:54: `runParca` ✔, `createVariants` ✔, generazione 1 ✔, **generazione 2 in corso**, analisi iniziate.
- In CI lo stesso workflow impiega **37 min 20 s** su 3 core e 7 GB.

**Quando finisce**, i quattro numeri da registrare nel compendio sono nel protocollo: i Pearson contro Schmidt
2015 e Wisniewski 2014, il tempo, il picco di memoria vero (campo `peak_rss` nel `trace--*.csv` che Nextflow
scrive, finora 8 GB contro 8,73 è un calcolo e non una misura), e che cosa è fallito se fallisce.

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

## Che cosa deve fare la prossima sessione, in ordine

1. **Chiudere la fase 0**: leggere il log del run, registrare i quattro numeri in
   `studies/vecoli-reproduction/`, aggiungere i Pearson al quaderno.
2. **Scrivere `src/tcell_sim/expression/`**, ora che la regola 9 lo permette. Il contenuto c'è già: il modulo
   avvolge `scripts/data/perturbation_effect.py` e scrive un Parquet — **quello è il file che ms-contradictions
   leggerà**, ed è l'unico punto di contatto fra i due progetti.
3. **Decidere se mettere in cache le annotazioni**: leggere le `obs` del file remoto costa ~35 s ogni volta, e
   ogni interrogazione le rilegge. Un `data/` locale le renderebbe istantanee.

## Che cosa resta ignoto

✅ *Risolto alle 01:05: la licenza dei dati CZI è **MIT**, letta sulla pagina del dataset. Niente ShareAlike, niente divieto commerciale. Era l'ultima licenza non letta fra quelle su cui il progetto poggia.*


- **I 10.282 geni misurati nelle statistiche sono meno dei 18.130 della matrice.** Con quale criterio sono
  stati filtrati? Il `data_sharing_readme.md` non lo dice.
- **PLEKHG6 non è fra i 10.282**, quindi il caso di prova TNFRSF1A contro PLEKHG6 si percorre in una
  direzione sola. Resta da decidere se cercare un secondo gene di controllo che sia misurato.
- **Il repository non ha un remote**, e `CITATION.cff` dichiara un URL GitHub che non esiste ancora.
