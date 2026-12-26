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
