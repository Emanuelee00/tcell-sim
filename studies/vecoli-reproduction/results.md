# Risultato: vEcoli riprodotto, 27 dicembre 2026

**La fase 0 è chiusa.** Il workflow `configs/two_generations.json` è andato fino in fondo, tutti e 14 i task
`COMPLETED` con uscita 0, e ha prodotto il confronto con i due dataset proteomici pubblicati.

I numeri qui sotto non sono trascritti a mano: li stampa `read_run.py`, che legge i due file HTML che il run
ha scritto. Il comando che ha prodotto `results/summary.txt` e `results/nextflow_trace.csv` è:

```bash
uv run python studies/vecoli-reproduction/read_run.py \
    <out>/analyses/variant=0/plots/analysis=protein_counts_validation/protein_counts_validation.html \
    <out>/nextflow/two_generations_report.html \
    --trace-csv studies/vecoli-reproduction/results/nextflow_trace.csv
```

## 1. Il risultato numerico

| Dataset pubblicato | Pearson r | n proteine |
|---|---|---|
| Schmidt 2015 | **0,7332** | 2131 |
| Wisniewski 2014 | **0,5999** | 2124 |

Su `log10(conteggi + 1)`, conteggi medi di monomero nella simulazione contro conteggi misurati.

I due coefficienti sono **ricalcolati dai punti** incorporati nel grafico, non letti dal titolo. Il titolo che
vEcoli stampa dice «Pearson r: 0.73» e «Pearson r: 0.60»: i nostri 0,7332 e 0,5999 arrotondano esattamente a
quei due valori. Questo è il controllo che serviva — se avessimo letto il grafico sbagliato, o la colonna
sbagliata, i numeri non sarebbero coincisi.

Il grafico vero è committato qui: `results/protein_counts_validation.html` (254 KB). Si apre in un browser,
non serve nulla di installato.

## 2. Quanto ci ha messo

**5303 s = 88,4 minuti**, dal primo task sottomesso all'ultimo completato.

Sono **2,37 volte** i 37 min 20 s della loro CI. La CI gira su 3 core e 7 GB; questo run su una VM Colab CPU
da **2 core e 12,35 GB**. Un core in meno su un carico dove la ParCa da sola prende mezz'ora spiega il
rapporto senza bisogno di altro.

Dove sono andati i 5303 s (dal `nextflow_trace.csv`):

| Task | Secondi |
|---|---|
| `runParca` | 1823,8 |
| `sim_gen_1` ×2 | 1649,4 e 1577,8 |
| `sim_gen_2` ×2 | 1828,7 e 1652,4 |
| le 8 analisi | fra 11,4 e 44,0 ciascuna |

Le analisi — cioè la parte che produce il risultato pubblicato — costano **168 s in tutto, il 3%**. Il resto è
la ParCa e le quattro simulazioni, che girano a coppie in parallelo.

## 3. Il picco di memoria vero

**4,01 GiB**, misurato su `runParca`, il task più affamato dei 14.

**4,73 GiB** se si sommano i picchi di tutti i task che si sovrappongono nel momento peggiore. È un limite
superiore, non una misura: due task che girano insieme non toccano il proprio picco nello stesso istante.

### Questo numero contraddice il motivo per cui abbiamo spostato il lavoro

Il protocollo diceva: «8 GB contro 8,73 è un calcolo, non una misura». Ora la misura c'è, ed è **4,73 GiB
contro gli 8,73 GiB della macchina locale**. La RAM non era il problema.

Il problema era un altro, ed era reale: Nextflow confronta la memoria **dichiarata** da un task con quella
**totale** della macchina e fa fallire il run se la supera, senza guardare quanto il task userà davvero. Gli
8 GB dichiarati nel default sarebbero passati di 0,73 GiB. Questo resta vero. Ma la macchina locale aveva la
RAM per eseguirlo: a farla soffocare era il carico — 18 core occupati, un altro lavoro da tre ore in corso.

Lo scriviamo qui perché la prossima volta la domanda giusta non è «ci sta in RAM?» ma due domande separate:
**quanto dichiara** (che decide se Nextflow parte) e **quanto usa** (che decide se la macchina regge).

## 4. Che cosa è fallito

Niente. 14 task su 14 `COMPLETED`, uscita 0.

Due cose sono però da registrare, perché non sono andate come il protocollo prevedeva:

1. **Il file `trace--<experiment>--<data>.csv` non esiste.** Il protocollo lo dava per scritto; il workflow non
   lo scrive senza `-with-trace`. I campi che ci servivano (`realtime`, `peak_rss`, `exit`, `status`) sono però
   dentro `two_generations_report.html`, che Nextflow scrive sempre, in un `window.data` incorporato. Da lì li
   legge `read_run.py`, e li riscrive in `results/nextflow_trace.csv` — il report pesa 3 MB di JavaScript e non
   ha senso committarlo, le 14 righe sì.
2. **Quel JSON non è JSON valido.** Nextflow ci incorpora lo script di shell del task, dove le virgolette sono
   protette alla maniera di JavaScript (`\'`), che JSON rifiuta. `read_run.py` lo ripara prima di leggerlo, e
   c'è un test che lo prova con una pagina scritta a mano, perché `json.dumps` non sa produrre JSON invalido.

## Due aggiustamenti fatti prima di partire, e perché

Nessuno dei due è un aggiramento di un errore: sono due cose già nel quaderno, applicate prima che facessero
perdere venti minuti di installazione.

- **`uv self update` sulla VM.** Colab monta uv 0.13.17, che non conosce Python 3.14.11, la versione esatta che
  `vecoli/pyproject.toml` richiede. Serve ≥ 0.14.0.
- **`parca_options.cpus` da 3 a 2.** La VM ha 2 core; Nextflow confronta la richiesta con la macchina e fa
  fallire il task se la supera.

## Che cosa questo risultato autorizza, e che cosa no

Autorizza: riusare l'**architettura** di vEcoli, che adesso sappiamo gira, produce un numero confrontabile con
la letteratura e dice da sola quando è corretta. È quello che `docs/vecoli-note.md` descrive.

Non autorizza: riusare i suoi **parametri**. Un r di 0,73 su *E. coli* non dice nulla su una cellula T, e questo
run non è stato toccato — è vEcoli così com'è, che riproduce un risultato suo.
