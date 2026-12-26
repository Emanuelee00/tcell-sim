# Debito tecnico

Problemi noti e decisioni rimandate. Non è il quaderno (`docs/findings.md`): qui sta quello che è rotto o in
sospeso, e invecchia apposta; là sta quello che il progetto ha stabilito, e resta vero.

## Decisioni con una scadenza

- **Accordo di contribuzione, prima del primo contributore esterno.** Finché il codice è di una persona sola, la
  licenza si può cambiare quando si vuole. Appena arrivano contributi da altri, ri-licenziare richiede il permesso
  di ognuno. Se un giorno servirà una versione commerciale, questo va deciso *prima*, non dopo.
  Oggi non serve: non c'è nessun contributore esterno. (2026-12-26)

## In sospeso

- **Il repository non ha ancora un remote.** `CITATION.cff` dichiara
  `https://github.com/Emanuelee00/tcell-sim`, che **non esiste ancora**: va creato, o l'URL va corretto.
  (2026-12-26)
- **`make test` non ha ancora un comando vero**: nella fase 0 l'unico test previsto è quello che controlla che gli
  ambienti funzionino. (2026-12-26)
- **`maturin` non è installato** sulla macchina. Serve solo se un giorno un nucleo in Rust diventerà necessario,
  e per ora non lo è. (2026-12-26)
