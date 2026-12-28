# Debito tecnico

Problemi noti e decisioni rimandate. Non è il quaderno (`docs/findings.md`): qui sta quello che è rotto o in
sospeso, e invecchia apposta; là sta quello che il progetto ha stabilito, e resta vero.

## Decisioni con una scadenza

- **Accordo di contribuzione, prima del primo contributore esterno.** Finché il codice è di una persona sola, la
  licenza si può cambiare quando si vuole. Appena arrivano contributi da altri, ri-licenziare richiede il permesso
  di ognuno. Se un giorno servirà una versione commerciale, questo va deciso *prima*, non dopo.
  Oggi non serve: non c'è nessun contributore esterno. (2026-12-26)

## Dipendenze che vivono fuori dal repository

Tre cose che servono alla fase 0 e che **nessun comando di questo repository installa**. `make env` dice quali
mancano e con quale comando si rimediano, ma nessuna di loro è versionata qui.

- **Il checkout di vEcoli** in `~/projects/vecoli`, 407 MB, con il suo venv su Python 3.14.11. Non può stare nel
  nostro ambiente: pin incompatibile. (2026-12-27)
- **Nextflow** copiato a mano in `~/.local/bin/nextflow`. È lo script di `get.nextflow.io`, che è esso stesso il
  lanciatore. Non è gestito da nessun gestore di pacchetti e non si aggiorna da solo. (2026-12-27)
- **`uv` almeno 0.14.0**, perché 0.11.26 non conosce Python 3.14.11. Nessun file qui lo impone: chi clona il
  progetto su una macchina con uv vecchio scopre il problema solo quando prova a installare vEcoli. (2026-12-27)

## In sospeso

- **Il repository non ha ancora un remote.** `CITATION.cff` dichiara
  `https://github.com/Emanuelee00/tcell-sim`, che **non esiste ancora**: va creato, o l'URL va corretto.
  (2026-12-26)
- **La fase 0 non è chiusa**: manca il risultato della riproduzione di vEcoli. Protocollo e criteri sono in
  [`studies/vecoli-reproduction/protocol.md`](studies/vecoli-reproduction/protocol.md). (2026-12-27)
- **Il picco di memoria di vEcoli su questa macchina è un calcolo, non una misura**: 8 GB richiesti contro 8,73
  disponibili. Il valore vero si legge nel `trace--*.csv` dopo il primo run. (2026-12-27)
- **`maturin` non è installato** sulla macchina. Serve solo se un giorno un nucleo in Rust diventerà necessario,
  e per ora non lo è. (2026-12-26)

## Il baseline non riprende da dove si era fermato

`src/tcell_sim/expression/baseline.py` legge 200 righe da 82 KB una alla volta e tiene i conteggi in memoria.
Se il processo muore a metà, tutte le richieste già fatte sono perse e si ricomincia da zero: contro la regola
globale dell'utente, che vuole un lavoro lungo che scrive mentre va e un file di avanzamento che dica che cosa
è già stato chiesto.

Oggi costa pochi minuti, quindi non blocca niente. Diventa un problema appena il campione cresce o appena si
calcola il baseline per più geni in fila. ms-contradictions ha già risolto lo stesso problema in
`src/ms_drylab/resuming.py`: **da ricopiare, non da reinventare**.

## `expression/` è a 6 moduli, e il settimo va diviso

`src/tcell_sim/expression/` tiene `measured.py`, `activation.py`, `archive.py`, `recomputed.py`,
`baseline.py` e `agreement.py`: sei, cioè oltre l'obiettivo di cinque e sotto il tetto di sette che
`make structure` segnala. Non è rotto, ma la divisione va decisa adesso e non durante un refactor.

**`archive.py` è quello che non c'entra.** Tira fuori un membro da un archivio zip remoto a pezzi:
è idraulica, non espressione genica, e il giorno in cui servirà a un'altra fase (una mappa SBML
dentro uno zip, per dire) starà nel posto sbagliato. La mossa è spostarlo in un posto suo appena
serve a qualcos'altro, non prima: oggi ha un solo chiamante.

Il resto si divide bene per responsabilità: `measured` e `activation` leggono tabelle pubblicate,
`recomputed` ricalcola, `baseline` e `agreement` giudicano. Se arriva un settimo modulo, quella è
la linea.


## `recompute()` sta in `scripts/data/` e viene importata da `scripts/audit/`

`scripts/audit/neighbour_lift.py` importa `recompute` da `scripts/data/activation_transcriptome.py`
manipolando `sys.path`. Funziona, ed è meglio che copiarne le venticinque righe di collante — due copie
da tenere allineate sono un difetto peggiore di un import brutto — ma uno script che ne importa un altro
è un odore: dice che quel pezzo non è uno script, è una funzione di libreria.

Il posto giusto è `src/tcell_sim/expression/recomputed.py`, dove stanno già `markers`, `features`,
`cohorts` ed `expression` di cui `recompute` è il collante. **Il motivo per cui non è stato spostato
subito**: quel modulo arriverebbe a sei funzioni pubbliche contro un obiettivo di cinque, quindi lo
spostamento va fatto insieme a una divisione per responsabilità, non da solo. Da fare quando
`expression/` viene toccato per un altro motivo, non prima: oggi sarebbe un rimaneggiamento che non
serve a nessun risultato.
