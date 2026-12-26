# vEcoli: come separa i processi, e che cosa si riusa

Letto sul clone `CovertLab/vEcoli` a `ceae293b`, il 27 dicembre 2026. Ogni numero qui è stato contato sul
codice o letto in un file di configurazione, non ripreso da una descrizione.

**vEcoli è di un batterio.** Di questo progetto si riusa **solo l'architettura, mai un parametro**: i valori di
*E. coli* non valgono per una cellula umana. È una regola, non una preferenza.

Licenza **MIT**, «Copyright (c) 2022 Covert Lab»: compatibile con Apache-2.0, quindi riusarne la forma è lecito.

## L'idea in una riga

Un file per processo biologico, ognuno che **dichiara le porte da cui legge e scrive**, una mappa separata che
dice a quale deposito condiviso ogni porta è cablata, e un file JSON che decide quali processi girano e in che
ordine. Cambiare il cablaggio non tocca il codice del processo.

## I numeri

| Cosa | Quanto |
|---|---|
| File di processo in `ecoli/processes/` | **32**, più 7 sotto-cartelle per dominio |
| Processi registrati per nome | **51** |
| Processi attivi nella configurazione di default | **29** |
| Dipendenze fra processi dichiarate (`flow`) | **27** |
| Chiavi di primo livello in `configs/default.json` | **65** |

## I tre pezzi da copiare

### 1. Il processo dichiara le sue porte

Da `ecoli/processes/tf_binding.py`, letto per intero:

```python
NAME = "ecoli-tf-binding"
TOPOLOGY = {  # porta -> percorso nel deposito condiviso
    "promoters": ("unique", "promoter"),
    "bulk": ("bulk",),
    "listeners": ("listeners",),
    "timestep": ("timestep",),
    "next_update_time": ("next_update_time", "tf_binding"),
    "global_time": ("global_time",),
}
topology_registry.register(NAME, TOPOLOGY)


class TfBinding(Step):
    name = NAME
    topology = TOPOLOGY
    defaults = {...}  # i parametri del processo, con i loro valori di partenza

    def ports_schema(self):  # tipo, valore iniziale e aggiornatore di ogni porta
        ...
```

Due cose separate, ed è la separazione che conta:

- **`ports_schema()`** dice *che tipo di dato* passa da ogni porta e come si aggiorna.
- **`TOPOLOGY`** dice *dove* quella porta è attaccata nella gerarchia dei depositi.

Un processo quindi non sa con chi parla. Si ricabla cambiando la mappa.

### 2. Il registro è minuscolo

`ecoli/processes/registries.py` è il file intero, tre righe:

```python
from vivarium.core.registry import Registry

#: Maps process names to topology
topology_registry = Registry()
```

Il nome del processo viene registrato altrove, in `ecoli/processes/__init__.py`, con 51 chiamate
`process_registry.register(...)`. Due registri: nome → classe, nome → topologia.

### 3. L'ordine sta nel JSON, non nel codice

Non c'è uno scheduler implicito. `configs/default.json` ha una chiave `flow` con 27 voci, ognuna un processo e
la lista di quelli che devono girare prima:

```json
"flow": { "ecoli-metabolism": [["ecoli-chromosome-structure"]], ... }
```

E la configurazione si compone: `inherit_from` carica altri JSON e li fonde, `add_processes`,
`exclude_processes` e `swap_processes` aggiungono, tolgono e sostituiscono a caldo.

## Che cosa prendere, e che cosa no

**Da prendere:**

1. **Un file per processo**, con il nome del processo come costante in cima.
2. **Le porte dichiarate dal processo, il cablaggio dichiarato fuori.** È ciò che permette di sostituire il
   modulo dell'espressione (misurato) con un altro (appreso) senza toccare chi lo usa.
3. **L'ordine di esecuzione come dato**, non come codice.
4. **I risultati in Parquet**, una riga per passo temporale, con i percorsi annidati appiattiti usando un
   doppio trattino basso: `listeners__mass__dry_mass`. Si legge con DuckDB.

**Da non prendere:**

1. **Nessun parametro.** Vedi sopra.
2. **`PartitionedProcess`**, lo sdoppiamento di ogni processo in un `Requester` e un `Evolver`. Esiste perché
   più processi competono per gli stessi pool di molecole e vanno razionati. Se i moduli di questo progetto non
   competono per una risorsa condivisa, è complessità senza un problema da risolvere.
3. **Nextflow e l'orchestrazione a workflow.** vEcoli lo usa per girare su cluster, AWS e Google Cloud. Qui
   gira una macchina sola.
4. **`vivarium-core` come dipendenza**, almeno per ora. Dà `Process`, `Step`, `Registry` ed `Engine` già fatti
   ed è MIT, ma vEcoli lo tiene bloccato a 1.6.5 e ci ha dovuto aggiungere un vincolo `networkx<3.6` perché una
   versione più nuova rompe il suo `plot_topology`. Un pacchetto bloccato che blocca anche i suoi vicini è un
   costo. L'architettura si copia senza di esso; se poi servirà davvero, si aggiunge.

## Trappole misurate su questa macchina

| Trappola | Il fatto |
|---|---|
| **Python** | vEcoli pinna `requires-python = "==3.14.11"`, esatto, non un minimo. Questo progetto sta su 3.12. **Non possono condividere un ambiente**: due checkout, due venv, e si parlano per file |
| **`uv` troppo vecchio** | `uv 0.11.26` non conosceva 3.14.11 e si fermava con «No interpreter found». Risolto con `uv self update` a **0.14.0** |
| **Memoria** | `parca_options.memory_gb = 8` nel default, e questa macchina ne ha **8,73**. Passa, ma di stretta misura. `configs/two_generations.json`, che in CI gira su un runner da 7 GB, lo abbassa a 6 |
| **Core** | `SIM_CPUS = 1`, e la documentazione dice che oltre 2 è spreco. Il `.env` forza `OMP_NUM_THREADS=1` per riproducibilità. **I 18 core di questa macchina non servono** |
| **Compilatore C** | obbligatorio: `setup.py` cythonizza tre estensioni. `gcc` c'era |
| **Java e Nextflow** | Nextflow gira su Java 17-26; qui c'è il 17. Il `.env` di vEcoli pinna `NXF_VER=25.10.4`, installato a mano in `~/.local/bin/nextflow` |

## Che cosa chiude la fase 0

Il comando del README (`configs/test_installation.json`) produce un grafico delle frazioni di massa e il README
chiede solo di guardarlo: **nessun valore atteso, nessuna figura di riferimento**. Non è la riproduzione di un
risultato pubblicato.

Il confronto con dati pubblicati che il repository esegue davvero è `configs/two_generations.json`, che produce
`protein_counts_validation`: «Plot average monomer counts in simulation against Schmidt 2015 and Wisniewski
2014», con un coefficiente di Pearson calcolato su `log10(conteggi+1)`. I dati di validazione sono committati in
`validation/ecoli/flat/`. In CI quel workflow impiega **37 minuti e 20 secondi** su 3 core e 7 GB.

**Quindi la fase 0 si chiude su `two_generations`, non sul test del README.** Lo stato di questa verifica è in
[`findings.md`](findings.md).
