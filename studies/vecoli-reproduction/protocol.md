# Riprodurre un risultato pubblicato di vEcoli

**Questo è ciò che chiude la fase 0.** Non è lavoro sul simulatore: è la prova che l'architettura che vogliamo
riusare gira davvero su questa macchina, e che chi l'ha scritta sa dire quando è corretta.

Aperto il 27 dicembre 2026. Stato: **chiuso lo stesso giorno**, il run è andato a termine.
Il risultato è in [results.md](results.md); questo file resta com'era scritto **prima** di vederlo.

> Due cose sono andate diversamente da come questo protocollo le prevedeva: il run è girato su una VM
> Colab e non sulla macchina locale, e il file `trace--*.csv` non esiste. Tutte e due sono spiegate in
> `results.md`, non qui: un protocollo che si riscrive dopo il risultato non è più un protocollo.

## Perché non il test del README

Il README di vEcoli propone `configs/test_installation.json`, che produce un grafico delle frazioni di massa e
chiede di «guardarlo». Nessun valore atteso, nessuna figura di riferimento: **non è la riproduzione di un
risultato pubblicato**, è una prova che il codice gira.

Il confronto con dati pubblicati che il repository esegue davvero è `configs/two_generations.json`, perché fra
le sue analisi c'è `protein_counts_validation`, il cui scopo dichiarato è:

> «Plot average monomer counts in simulation against **Schmidt 2015** and **Wisniewski 2014**»

con un coefficiente di Pearson calcolato su `log10(conteggi+1)` contro ciascuno dei due dataset proteomici. I
dati di validazione sono committati in `validation/ecoli/flat/`, quindi il confronto non dipende dalla rete.

Lo stesso workflow gira nella loro CI a ogni pull request, dove impiega **37 minuti e 20 secondi** su un runner
da 3 core e 7 GB.

## Il vincolo della macchina

| | Richiesto | Qui |
|---|---|---|
| RAM per la ParCa | 8 GB nel default, **6 GB** in `two_generations.json` | **8,73 GiB** totali |
| Core | `SIM_CPUS = 1`, oltre 2 è spreco | 18, inutili |
| GPU | nessuna | nessuna |
| Python | `==3.14.11` esatto | nel venv di vEcoli, non nel nostro |

Nextflow confronta la memoria richiesta da un task con quella **totale** della macchina e fa fallire il run se
la supera. Con 8,73 GiB disponibili, gli 8 GB del default passano di stretta misura; i 6 GB di
`two_generations.json` passano comodi. **Si usa quello**, che è anche la configurazione già provata in CI su
una macchina più piccola di questa.

## I comandi

Da eseguire nel checkout di vEcoli, che **non è dentro questo repository**: `~/projects/vecoli`.

```bash
cd ~/projects/vecoli
uv sync --frozen --extra dev          # richiede uv >= 0.14.0, vedi findings.md
export PATH="$HOME/.local/bin:$PATH"  # per nextflow
uv run --env-file .env runscripts/workflow.py --config configs/two_generations.json
```

Prima: `make env` in questo repository deve dire che il checkout, il suo venv su 3.14.11, java e nextflow ci
sono tutti.

## Che cosa si registra qui

1. **Il risultato numerico**: i coefficienti di Pearson contro Schmidt 2015 e Wisniewski 2014, copiati dal
   grafico o dal file che li produce, **non riassunti**.
2. **Quanto ci ha messo**, confrontato con i 37 min 20 s della loro CI.
3. **Il picco di memoria vero**, letto dal file `trace--<experiment_id>--<data>.csv` che Nextflow scrive: il
   campo `peak_rss`. Finora 8 GB contro 8,73 è un calcolo, non una misura.
4. **Che cosa è fallito**, se qualcosa fallisce, con l'errore esatto e senza aggirarlo.

Finché queste quattro cose non sono qui, la fase 0 non è chiusa.
