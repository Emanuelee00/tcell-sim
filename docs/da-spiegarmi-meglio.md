# Cose da spiegarmi molto meglio

Una voce per argomento. Ognuna ha: com'è venuta fuori, la spiegazione breve che ho già avuto, cosa non mi
torna ancora, e il progetto che ci potrebbe stare attaccato.

---

## 1. Cosa il compilatore mi prende e cosa no, e perché Rust non mi rende più preciso dove conta

**Quando.** 28 dicembre 2026, mentre nasceva `~/projects/granule`.

**La mia domanda.** «Rust non ha garbage collector e ti dice subito nel codice gli errori che fai, quindi
immagino che tu sia molto più preciso a scrivere in Rust no?»

**La risposta breve che ho avuto.**

Sì in parte, e la parte che manca conta più di quella che c'è.

*Cosa il compilatore prende davvero:* errori di memoria (uso dopo la liberazione, doppia liberazione, corse
fra thread), valori non inizializzati, un `Result` ignorato senza dirlo, un `match` che dimentica un caso.
Sono classi intere di bug che in Python scopri a runtime e in Rust non compilano proprio.

*Cosa non prende, ed è esattamente il rischio di granule:* leggere il campo all'offset sbagliato; scambiare
BSIZE per la dimensione del blocco quando è la dimensione **meno uno**; spacciare ISIZE per una taglia quando
è un resto modulo 2³²; un modello di costo concettualmente storto. Nessun compilatore ha mai preso un errore
di lettura di una specifica. Il verdetto esce pulito, compilato, veloce — e sbagliato.

*Il riscontro di quel giorno, misurato:* il compilatore non ha preso nemmeno uno degli errori fatti; clippy ne
ha preso uno di stile (`[b'B', b'C']` invece di `*b"BC"`). Le due trappole vere sono state fermate da test i
cui byte vengono da RFC 1952 e dalla specifica SAM, non dalla memoria di chi scriveva.

*Sul garbage collector:* senza GC un po' di attenzione se ne va in chi possiede cosa invece che nel problema.
In granule si leggono poche centinaia di byte per file, quindi la tassa è bassa — ma è una tassa.

**Cosa non mi torna ancora, e va spiegato meglio.**

1. Se il compilatore non prende l'errore che conta, **che cosa lo prende?** La risposta data è «i test», ma un
   test lo scrive la stessa persona che ha letto male la specifica. Perché un test scritto da chi ha sbagliato
   dovrebbe prendere lo sbaglio? (Risposta parziale già data: perché i byte del test vengono copiati dalla
   specifica e non dalla testa. Ma allora il controllo vero è *la copiatura*, non il test.)
2. Dove sta il confine fra un errore «di memoria» e un errore «di logica»? Sembra netto e probabilmente non lo è.
3. Quanto pesa davvero la tassa del borrow checker su un programma che fa I/O e non calcolo?

---

## 2. Progetto possibile: Rattle, e la cosa che Rust non sa fare

**Rattle esiste**, e il 28 dicembre 2026 chi scriveva non lo sapeva: la sua conoscenza si ferma a maggio 2026.
Verificato con una ricerca, non ricordato.

| | |
|---|---|
| cos'è | un linguaggio tipo Rust con **tipi dipendenti**, di Anthropic |
| uscito | 17 dicembre 2026, su GitHub (`anthropics/rattle`), Apache-2.0 |
| stato | **research preview**: non mantenuto, buchi noti, nessun audit di sicurezza |
| l'idea | una funzione dichiara cosa **richiede** e cosa **garantisce**, e il build non passa finché quelle promesse non sono **dimostrate**. Non eseguite: dimostrate |
| per cosa | roba di basso livello: kernel, driver, runtime di linguaggi |
| in più | due Agent Skill, `rattle` e `antt`, perché un agente scriva il programma **e la sua dimostrazione**; AnTT è l'assistente di prova, nello stesso repo |
| rapporto con Rust | ne segue sintassi, sistema di tipi, MIR e libreria standard, ma è un linguaggio a parte con il suo compilatore; c'è anche un dialetto Rust (`#![dialect(Rust)]` o estensione `.rs`) |

**Perché c'entra con la voce 1, ed è il motivo per cui è un progetto e non una curiosità.** Rattle attacca
esattamente il buco descritto sopra: non «la memoria è a posto», ma «**questa funzione fa quello che dice**».
In granule la domanda giusta non è «questo codice ha un use-after-free» — non ce l'ha, e non potrebbe averlo —
ma «il costo che stampo è davvero il costo?». Quella è una promessa, ed è il genere di cosa che Rattle chiede
di dimostrare.

**Il progetto, in una frase.** Prendere **una sola** funzione di granule — `Access::read_cost`, che è dieci
righe e porta tutta la promessa del prodotto — e riscriverla in Rattle con il contratto dimostrato: *il costo
restituito non è mai minore di quello che un lettore tocca davvero*. Poi raccontare cosa è costato farlo.

**Le trappole, da dire prima di cominciare.**

- «Non mantenuto, buchi noti, nessun audit» significa che **non ci va dentro un prodotto da vendere**. Questo è
  un esperimento e un pezzo da raccontare, non la base di granule.
- Il tempo di compilazione è il problema vero riportato da chi l'ha provato (un articolo racconta 4 ore e 43
  minuti). Prima di investirci, **misurare quanto ci mette a compilare una funzione di dieci righe**: è la
  stessa disciplina che ha chiuso la questione HDF5 in mezz'ora.
- Gli obiettivi di prestazione dichiarati (debug build 10× più veloci di Rust) sono **obiettivi**, non risultati.

**Domande a cui rispondere prima di decidere.**

1. Dimostrare il contratto di `read_cost` è mezza giornata o due settimane? Si scopre solo provandoci su quella
   funzione, e con un tetto di tempo deciso prima.
2. La skill `antt` scrive la dimostrazione da sola o va guidata passo passo?
3. Serve a granule o serve a te? Sono due risposte diverse e vanno tenute separate: a granule probabilmente no,
   a te come cosa da saper fare e da raccontare forse sì.
4. Un centro di ricerca a cui vendere granule capirebbe il valore di «dimostrato» o leggerebbe solo «esotico»?

**Fonti.** [The New Stack](https://thenewstack.io/anthropic-rattle-verified-language/) ·
[DevOps.com](https://devops.com/anthropic-releases-rattle-a-rust-like-language-that-proves-code-correct-down-to-the-machine) ·
[dev.to, l'esperienza di compilazione](https://dev.to/rumendimov/rattle-vs-rust-i-spent-4h-43m-compiling-anthropics-new-ai-programming-language-7fd).
La fonte ufficiale è il repo `anthropics/rattle`, **che non è stato aperto**: va letto prima di qualsiasi
decisione, perché tutto il resto qui sopra è di seconda mano.

---

## Come va usato questo file

Una voce si chiude quando la spiegazione sta in piedi senza che chi la legge debba fidarsi. Finché c'è un
«non mi torna», la voce resta aperta.

Le voci aperte vanno riproposte, non lasciate qui a invecchiare: dal 29 dicembre 2026 al 7 gennaio 2027, una
volta al giorno, a metà pomeriggio e non di notte.
