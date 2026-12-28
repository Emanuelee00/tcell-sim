# Spegnere e accendere lo stesso gene, e guardare se il trascrittoma va nelle due direzioni opposte

**Questo chiude la fase 1.** Non è un modello: è una misura, fatta su due esperimenti pubblicati da due
laboratori diversi con due tecniche contrarie, per rispondere a una domanda sola — **TNFRSF1A fa qualcosa in
una cellula T, sì o no?**

> **Questo documento è scritto il 28 dicembre 2026, dopo i risultati, e descrive il metodo come è stato
> effettivamente eseguito.** Non è un protocollo pre-registrato e non va letto come tale: il lavoro è stato
> fatto il 27 e 28 dicembre a partire da una domanda e non da un piano scritto, e alcuni controlli sono nati
> *perché* un risultato intermedio li ha resi necessari. Dove è successo, sta scritto quale.
>
> **I numeri non stanno qui.** Stanno in [`docs/findings.md`](../../docs/findings.md), una voce per risultato,
> ciascuna con la fonte che la produce, perché quello è il quaderno del progetto e un secondo posto dove
> scriverli sarebbe un secondo posto da tenere aggiornato. Lo stato corrente, con il risultato e il suo limite
> affiancati, è in [`HANDOFF.md`](../../HANDOFF.md).

## Perché questa domanda e non un'altra

Il progetto nasce da un locus di rischio della sclerosi multipla, rs1800693, e dalla domanda su **quale** dei
due geni vicini conti, TNFRSF1A o PLEKHG6. Quella domanda **non è questa**, e confonderle è l'errore più facile:
quale gene una variante regola è questione di eQTL e fine-mapping, non di perturbazione. Un esperimento di
perturbazione risponde a qualcosa di più debole e di vero: *questo gene, acceso o spento, cambia la cellula?*

La fase 1 risponde solo a quella.

## Il disegno

Due esperimenti indipendenti che perturbano TNFRSF1A **in direzioni opposte** in cellule T CD4+ primarie umane:

| | tecnica | effetto | riferimento |
|---|---|---|---|
| CRISPRi | dCas9-KRAB sul promotore | **spegne** | GSE314342 |
| CRISPRa | dCas9-attivatore sul promotore | **accende** | GSE190604 |

Se l'effetto misurato è reale, i geni che si muovono spegnendo TNFRSF1A devono muoversi **in senso contrario**
accendendolo. La previsione è quindi una **correlazione negativa** fra i due vettori di effetto, e un numero di
geni di segno opposto più alto di quello che darebbe una monetina. Il segno era atteso prima di calcolarlo —
è aritmetica del disegno, non una lettura a posteriori — ma la sua *dimensione* no.

Il punto forte del disegno, e va detto perché è ciò che rende il risultato difficile da ottenere per caso: non
sono due misure dello stesso esperimento, dove un accordo sarebbe garantito. Sono due laboratori, due tecniche,
due coorti di donatori.

## Come si misura il lato CRISPRa, e perché non ci si fida subito

Il CRISPRa pubblica una tabella di effetti per **173 geni di citochine**. Serve l'intero trascrittoma, quindi
l'analisi è stata **rifatta** dall'oggetto grezzo, reimplementando il `FindMarkers` di Seurat v4 con le tre
scelte che è facile sbagliare: `avg_log2FC` calcolato come
`log2((mean(expm1(data_1))+1)/(mean(expm1(data_2))+1))`, un Wilcoxon a due code sulle cellule, e una correzione
di Bonferroni su **tutte** le feature dell'oggetto.

**La reimplementazione non è stata creduta finché non ha riprodotto la tabella pubblicata**, sui 173 geni degli
autori. Questo è stato il cancello: se non riproduceva, niente di ciò che segue valeva qualcosa.
`activation_transcriptome.py --check` esegue proprio quel confronto.

## I tre controlli, e quando sono nati

1. **La lista di geni potrebbe fabbricare l'accordo.** I due esperimenti misurano insiemi diversi, e
   restringere a un'intersezione scelta male può produrre una correlazione dal nulla. *Controllo:* ripetere il
   calcolo sotto tre restrizioni — tutti i geni misurati, solo quelli che ogni condizione poteva stimare, solo
   quelli che il CRISPRa chiama significativi. **Previsto dall'inizio**, il 27 dicembre.
2. **L'accordo potrebbe essere qualcosa che i due esperimenti fanno a qualunque gene** (regola 10 del progetto).
   *Controllo:* rifare l'intero calcolo per ogni gene che entrambi perturbano e vedere dove cade TNFRSF1A in
   quella distribuzione. **Previsto dall'inizio**, eseguito due volte: prima sull'accoppiamento sbagliato, poi
   su quello giusto.
3. **Gli stati cellulari potrebbero non combaciare.** Il CRISPRi misura tre condizioni (a riposo, stimolato 8 h,
   stimolato 48 h) e il CRISPRa pubblica due matrici (a riposo e ri-stimolata): **solo un confronto dentro lo
   stesso stato è un confronto**. *Controllo:* fare tutti e sei gli accoppiamenti e marcare quali sono appaiati.
   **Nato il 27 dicembre come limite dichiarato** — il primo confronto usava senza accorgersene una coppia
   spaiata — e trasformato in controllo il 28, quando entrambe le matrici erano sul disco.

## I due controlli nati dai risultati, e lo dichiarano

4. **Uno zero potrebbe essere un'assenza di misura.** I confronti appaiati sotto stimolo sono risultati piatti, e
   un numero piatto ha due letture opposte. *Controllo:* `scripts/audit/stimulation_power.py`, che verifica che
   il knockdown abbia funzionato in ogni condizione e calcola gli intervalli al 95% sulle correlazioni piatte.
   **Nato il 28 dicembre, dopo aver visto la piattezza.**
5. **Un effetto su un gene confinante potrebbe essere prossimità, o niente.** Attivare TNFRSF1A alza PLEKHG6, e
   la lettura ovvia è sbagliata almeno due volte su tre. *Controllo:* `scripts/audit/neighbour_lift.py`, che
   misura PLEKHG6 sotto ogni perturbazione della matrice per escludere che si muova sotto qualunque cosa.
   **Nato il 28 dicembre, dopo aver visto l'effetto.**

## Che cosa chiude la fase

- La reimplementazione riproduce la tabella pubblicata dei 173 geni. ✅
- Il confronto a condizioni pari esiste e il suo segno è quello atteso. ✅
- I controlli 1-3 sono stati fatti e il loro esito è scritto, qualunque sia. ✅
- Il limite del risultato è scritto accanto al risultato, non in fondo. ✅

## Quello che questa fase non può chiudere

Che PLEKHG6 non sia perturbabile in dati su T primarie era noto e scritto nel README. **Che non sia nemmeno
*misurato* dal CRISPRi si è scoperto il 28 dicembre**, eseguendo il controllo: non è fra i suoi 10.282 geni di
lettura. Quindi il confronto fra i due geni del locus non è rimandato, è impossibile con questi dati, e come
procedere è una decisione dell'owner del progetto, non un compito da eseguire.
