# Dove sta il lavoro

Scritto il **28 dicembre 2026, 03:50**. Vale solo oggi: invecchia apposta.
Le tre scritture del progetto non si sovrappongono — [`docs/findings.md`](docs/findings.md) tiene ciò che è
stabilito e resta vero, [`TECH_DEBT.md`](TECH_DEBT.md) ciò che è rotto, questo file dove sta il lavoro adesso.

## In una riga

La fase 1 ha il suo risultato, **ed è più forte di quanto si pensasse**: a condizioni pari le due direzioni
si oppongono con Pearson **−0,4847**, 28 geni su 28 di segno opposto, p = 3,73 × 10⁻⁹. Il limite dichiarato
il 27 dicembre è caduto. Al suo posto ce n'è uno nuovo, più preciso e dichiarato: **l'opposizione c'è a
riposo e non sotto stimolo**, e quello zero è misurato, non mancante.

## Lo stato delle fasi

| | Stato | Che cosa la chiude |
|---|---|---|
| **0** fondamenta | ✅ **chiusa** il 27/12 alle 02:33 | [`studies/vecoli-reproduction/results.md`](studies/vecoli-reproduction/results.md) |
| **1** `expression/` | 🔄 **il risultato c'è; manca il suo percentile** | il baseline a condizioni pari, in corso |
| **2** `signalling/` | ⬜️ non iniziata | Reactome è utilizzabile (CC0) |
| **3** `metabolism/` | ⬜️ non iniziata | Human-GEM, **non** Recon3D |
| **4** vista 3D | ⬜️ non iniziata | |

## Il risultato della fase 1, com'è adesso

Sei confronti, CRISPRa ricontato su ciascuna delle due matrici contro il CRISPRi per condizione.
`*` marca l'accoppiamento in cui lo stato cellulare combacia, cioè l'unico che è davvero un confronto.

| CRISPRa ↓ / CRISPRi → | Rest | Stim8hr | Stim48hr |
|---|---|---|---|
| **Resting** | **−0,4847** `*` | +0,0594 | +0,0043 |
| **Re-stimulated** | −0,3123 | +0,0647 `*` | −0,0137 `*` |

Sul confronto appaiato a riposo: Spearman −0,5441, 3.104 geni condivisi, **28 chiamati da entrambi e 28 su
28 di segno opposto**, p = 3,73 × 10⁻⁹ (binomiale a una coda contro 0,5).

**I controlli reggono.** Le tre restrizioni danno lo stesso numero, quindi non è la lista di geni a
produrlo: `measured` −0,4847 su 3.104 geni, `common` −0,4847 su 3.104, `called` −0,4914 su 1.386.

**Il limite, detto prima che lo dica un revisore.** I due confronti appaiati *sotto stimolo* sono piatti.
Non per mancanza di potenza: `make audit` lo ha verificato e il risultato è netto — il knockdown funziona
in tutte e tre le condizioni (log2FC −2,554, −2,472, −2,232, con le p più piccole proprio nelle stimolate),
sotto stimolo ci sono tre volte i geni (10.282 contro 3.148), e gli intervalli al 95% sono [+0,0453,
+0,0841] e [−0,0332, +0,0058], che escludono −0,48 di parecchio. **Quello zero è una misura.** Resta in
piedi una sola spiegazione, biologica: il segnale di TNFRSF1A conta a riposo e viene coperto quando il TCR
è acceso. Non è dimostrata, è ciò che rimane.

## Che cosa sta girando adesso

**Il baseline della regola 10 a condizioni pari**:

```
uv run python -u scripts/data/agreement_baseline.py --gene TNFRSF1A \
  --object data/phase1/HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat \
  --progress data/phase1/agreement_baseline_resting.csv
```

Scrive un gene alla volta e si può ammazzare: rilanciare lo stesso comando riprende da dove era.
Circa un'ora per 62 geni. Quando finisce, il file finale è `agreement_baseline_resting.csv` e i due
`.partial`/`.progress` spariscono — **adesso succede davvero**, vedi sotto.

Già fatto, sull'accoppiamento spaiato: `agreement_baseline_restim.csv`, 59 geni, TNFRSF1A al **98,3esimo
percentile** (mediana degli altri −0,0366). Il percentile del −0,4847 è quello che manca.

## Che cosa è stato sistemato oggi, e perché conta

1. **Un run finito perdeva tutto.** `resuming.finish()` cancella i parziali e si fida che il chiamante
   abbia già scritto il file finale; `agreement_baseline.py` non lo faceva. Lo sweep del 27 dicembre ha
   misurato 59 geni in un'ora e lasciato zero file: i numeri sono sopravvissuti solo perché erano stati
   stampati. Ora `_save()` scrive prima di `finish()`, e tre test fissano **l'ordine**, non la funzione.
   Provato su un run vero stamattina: il CSV c'è.
2. **Il report mentiva sull'etichetta.** Stampava «CRISPRa, re-stimulated» qualunque oggetto ricevesse. I
   numeri erano giusti e l'etichetta falsa, che è il peggiore dei due guasti: chi legge controlla
   l'etichetta e si fida del resto. Ora lo stato si legge dal file e la riga appaiata è marcata.
3. **Il verdetto passava su un confronto a cui non aveva diritto.** Contava qualsiasi condizione, quindi
   contro la matrice ri-stimolata annunciava accordo sulla forza della riga *Rest*. Ora conta solo le
   condizioni di cui quella matrice è la controparte, e i due oggetti danno verdetti diversi — che è il punto.

## Il prossimo passo, nell'ordine

1. Leggere il baseline a condizioni pari quando finisce e scriverne il percentile nel quaderno. **Se
   −0,4847 non è un estremo fra gli altri geni, il risultato della fase 1 va riletto da capo**: vorrebbe
   dire che i due esperimenti si anticorrelano a riposo per costruzione.
2. **Decidere che cosa fare del caso di prova**, perché il passo che c'era scritto qui non esiste più.
   «Rifare lo stesso su PLEKHG6» è **impossibile**: PLEKHG6 non è perturbato in nessuno dei due
   esperimenti, e nel CRISPRi non è nemmeno fra i 10.282 geni misurati. Quindi *quale* dei due geni del
   locus rs1800693 sia quello giusto non uscirà da questi dati, comunque li si giri. Le strade aperte:
   cercare uno screen che perturbi PLEKHG6; appoggiarsi alla genetica (eQTL, colocalizzazione) invece
   che alla perturbazione; oppure dichiarare che la fase 1 risponde su TNFRSF1A soltanto e cambiare la
   domanda del progetto. **È una decisione, non un compito.**
3. Fase 2, `signalling/`: Reactome è CC0 e utilizzabile.

## Trappole da non ricalpestare

- **Non lanciare due copie di uno sweep.** Il 28 dicembre ne giravano due insieme, per un `nohup` che
  sembrava fallito e invece era partito: hanno lasciato 75 righe per 58 geni nello stesso file parziale. Sui
  numeri non ha inciso — il calcolo finale passa per un dizionario per gene — ma controllare sempre con
  `pgrep -af agreement_baseline` **prima** di lanciare.
- **`ms-contradictions` ha un'altra sessione dentro.** Il 28 dicembre un file scritto lì è finito dentro un
  commit altrui. Non è il repo di questo progetto: non scriverci.
- Niente attribuzioni a Claude nei commit, nei push, nelle PR.
- **Un effetto su un gene confinante non è un segnale.** Attivare TNFRSF1A alza PLEKHG6 (log2FC +0,078,
  q = 7,3 × 10⁻¹⁸, rilevato nel 5,5% delle cellule perturbate contro lo 0,1% dei controlli), e la lettura
  ovvia è sbagliata: il CRISPRa posa un attivatore sul promotore di TNFRSF1A e PLEKHG6 gli sta accanto sul
  locus. È prossimità, non biologia, finché un controllo non dice il contrario.
- `data/` non si committa: dentro ci sono 2,7 GB di matrici, che `make data` riscarica.
