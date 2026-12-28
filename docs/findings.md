# What this project has established

One entry a thing settled: a result, a value, a verdict, a measurement, a procedure, a command that failed and
why. Written by `findings.py add`, never by hand, newest last. A number is copied from the thing that produced
it, with its units and whatever makes it readable again; a number with no source is not an entry, and `check`
refuses a source that does not resolve.

This is not the list of what is wrong and still to do, and not where the work stands today: it is what stays
true. It belongs to this project alone and travels by being copied.

## 2026-12-26 · vEcoli richiede Python 3.14.11 esatto, non >=
- **Value:** pyproject.toml di vEcoli: requires-python = "==3.14.11" (pin esatto, non un minimo), confermato in uv.lock riga 3. Mergiato il 2026-12-21 con la PR #458; prima era 3.12.16. Conseguenza: vEcoli e tcell-sim NON possono condividere un venv, e vEcoli vive in un clone suo. Il pin di tcell-sim a 3.12 resta valido solo se State lo accetta: da verificare.
- **Source:** CovertLab/vEcoli@ceae293bf611692997c92e5e6624ef26705916f8
- **Matters:** Avevo fissato tcell-sim a 3.12 dicendo che 3.14 era un rischio per vEcoli. Falso: vEcoli esige 3.14.11. I due ambienti vanno tenuti separati e comunicano per file, non per import.

## 2026-12-26 · vEcoli: la ParCa chiede 8 GB, e la macchina ne ha 8,73
- **Value:** configs/default.json di vEcoli: parca_options.memory_gb = 8, parca_options.cpus = 1, SIM_MEM = 4 GB, SIM_CPUS = 1. configs/test_installation.json alza solo cpus a 4 e lascia memory_gb a 8. Questa macchina: MemTotal 9150768 kB = 8,73 GiB, nproc 18. Nextflow (executor locale) fa fallire il run se un task chiede piu della RAM TOTALE, quindi 8 < 8,73 passa, ma di stretta misura. configs/two_generations.json, quello che gira in CI su un runner da 7 GB, abbassa parca_options.memory_gb a 6.
- **Source:** CovertLab/vEcoli@ceae293bf611692997c92e5e6624ef26705916f8
- **Matters:** La simulazione di prova gira qui, ma al limite: con una WSL2 configurata a 7,6 GiB fallirebbe prima di iniziare. Conviene copiare test_installation.json e mettere memory_gb a 6, come fa la configurazione che gira in CI.

## 2026-12-26 · vEcoli: la FBA non usa un solver commerciale
- **Value:** wholecell/utils/modular_fba.py ha _SOLVER_PREFERENCE = (S_GLPK, S_CPLEX_LINEAR, S_CPLEX_QUAD): GLPK e il default, via il pacchetto PyPI swiglpk 5.0.13. CPLEX e opzionale, importato in un try/except, e il modulo nf_cplex.py non e nemmeno nel repo. Il percorso nuovo (metabolism_redux.py) usa cvxpy 1.9.4 con solver=cp.GLOP, cioe GLOP di Google OR-Tools. Gurobi e MOSEK: zero occorrenze in tutto il repo. Licenza di vEcoli: MIT, "Copyright (c) 2022 Covert Lab". 39 stelle, creato 2020-09-08, ultimo push 2026-12-22, 26 contributori con account.
- **Source:** CovertLab/vEcoli@ceae293bf611692997c92e5e6624ef26705916f8
- **Matters:** Nessuna licenza accademica da chiedere e nessun solver a pagamento per far girare vEcoli. MIT significa anche che la sua architettura si puo riusare in un progetto Apache-2.0.

## 2026-12-26 · vEcoli non dichiara di riprodurre una figura pubblicata con un comando
- **Value:** Il test del README (configs/test_installation.json) produce mass_fraction_summary.html e il README chiede solo di "inspect" il grafico: nessun valore atteso, nessuna figura di riferimento. Il confronto con dati pubblicati che il repo esegue davvero e in configs/two_generations.json, che produce protein_counts_validation: "Plot average monomer counts in simulation against Schmidt 2015 and Wisniewski 2014", con un Pearson r su log10(conteggi+1); i dati di validazione sono committati in validation/ecoli/flat/. Il paper di riferimento scientifico e il wcEcoli, doi:10.1126/science.aav3751, non vEcoli stesso. Quello che vEcoli chiama "Reproducibility" in CI e il determinismo del codice (due run con le stesse impostazioni danno lo stesso output), non la riproduzione di un paper.
- **Source:** CovertLab/vEcoli@ceae293bf611692997c92e5e6624ef26705916f8
- **Matters:** La fase 0 chiede di "riprodurre un risultato pubblicato" di vEcoli. Il comando del README non lo fa. Il candidato vero e two_generations.json con protein_counts_validation, 37 minuti in CI: la fase 0 va riscritta su quello, o la sua condizione di chiusura e inverificabile.

## 2026-12-26 · vEcoli: 18 core non servono, il modello e quasi monothread
- **Value:** La documentazione di vEcoli su SIM_CPUS dice: "At the moment, anything higher than 2 just leads to wasted resources". Il file .env forza OMP_NUM_THREADS=1 e OPENBLAS_NUM_THREADS=1 per riproducibilita. Nessuna dipendenza CUDA nel pyproject.toml: la GPU non serve. Tempi misurati in CI su runner macos-latest (3 core, 7 GB), run 50873507221 del 2026-12-21: una ParCa 11-12 min, una simulazione da 1 generazione 7-8 min, il workflow two_generations completo 37 min 20 s.
- **Source:** https://covertlab.github.io/vEcoli/workflows.html
- **Matters:** I 18 core di questa macchina non comprano niente su vEcoli e la GPU mancante non e un ostacolo. Il collo di bottiglia e la RAM e il tempo seriale, non il parallelismo.

## 2026-12-26 · Il codice di State e CC BY-NC-SA 4.0, incompatibile con Apache-2.0
- **Value:** Il file LICENSE di ArcInstitute/state e il testo integrale di Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (438 righe). Non e una licenza approvata OSI. La clausola ShareAlike (sezione 3b) impone che qualsiasi Adapted Material esca sotto una licenza CC con gli stessi License Elements. I pesi hanno una licenza DIVERSA: Arc Research Institute State Model Non-Commercial License, aggiornata 2025-06-23. Sui modelli Parse c-e un terzo livello: Certain uses of a model trained with Parse data may require a license from Parse Biosciences, Inc. GitHub rileva la licenza del repo come NOASSERTION.
- **Source:** https://github.com/ArcInstitute/state/blob/main/LICENSE
- **Matters:** Se expression/ adattasse il codice di State, ShareAlike si propagherebbe e Apache-2.0 salterebbe. Il NOTICE scritto il 2026-12-26 diceva che la licenza di State governa State e non questo progetto: vero solo finche il suo codice non viene toccato. Via di uscita dichiarata da Arc: gli output sono liberi per qualsiasi uso.

## 2026-12-26 · State: la ricerca sponsorizzata da un-azienda non e uso non commerciale
- **Value:** Arc Research Institute State Model Non-Commercial License, sezione 1.4, verbatim: research, development, or educational activities engaged in or sponsored by a Commercial Entity (whether or not performed by a Non-Commercial Entity or otherwise undertaken for a purpose not associated with monetary compensation...) are not Non-Commercial Purposes. Sezione 1.3: Non-Commercial Entity esclude chi e posseduto o controllato da, o agisce per conto di, una Commercial Entity. Altre clausole: sezione 5, i feedback mandati ad Arc vengono irrevocabilmente assegnati ad Arc; sezione 7, responsabilita massima di Arc USD 20; sezione 9.1, foro esclusivo Santa Clara County, California.
- **Source:** https://github.com/ArcInstitute/state/blob/main/MODEL_LICENSE.md
- **Matters:** Lo statuto studente-imprenditore (SNEE), il Prix Pepite e qualunque sponsor commerciale mettono il progetto fuori licenza sul modello, anche senza generare un euro. Non basta che una versione commerciale non dipenda da State: essere sponsorizzati basta a romperlo.

## 2026-12-26 · State: la lista ordinata dei 2000 HVG non e pubblicata, e blocca l-input
- **Value:** I modelli ST-HVG-* consumano obsm[X_hvg] posizionalmente, ma la lista ordinata dei 2000 nomi di gene non e distribuita. Issue 279 (2026-09-12) e 280 (2026-10-06), entrambe aperte, nessuna risposta dei manutentori al 2026-12-26. Chi le ha aperte ha verificato che i nomi non sono nei checkpoint, che var_dims.pkl ha solo i 62710 gene_names e hvg_dim 2000, e che parse_hvg_names.txt citato dal codice di state-reproduce non e nell-archivio pubblico. Conclusione dell-autore, verbatim: Until the list is available we cannot construct a positionally-correct X_hvg, and we will not guess.
- **Source:** https://github.com/ArcInstitute/state/issues/279
- **Matters:** Oggi non si puo dare ai modelli ST-HVG-* rilasciati un input corretto senza indovinare l-ordine dei geni. Qualunque fase che dipenda da quei modelli non ha una condizione di chiusura verificabile.

## 2026-12-26 · State: nessun modello rilasciato perturba geni in cellule T primarie
- **Value:** I contesti Replogle rilasciati sono hepg2, jurkat, k562, rpe1: tutte linee cellulari, e Jurkat e una linea leucemica T (T-ALL), non una cellula T primaria. I modelli su cellule T primarie esistono (ST-HVG-Parse split_3 = CD4_Memory, 12 donatori) ma le loro perturbazioni sono CITOCHINE, non geni: la lista di test include TWEAK, BAFF, LIGHT, TRAIL, LT-alpha1-beta2, TL1A, CD27L, CD30L, 4-1BBL, GITRL, TGF-beta1, IFN-gamma, IL-2, IL-7, IL-17A e altre, 62 voci di test su 90. Numeri GitHub al 2026-12-26: 764 stelle, creato 2025-01-28, ultimo push 2026-07-24 (5 mesi), 16 contributori. PyPI arc-state fermo a 0.11.1 del 2026-06-29 mentre main e a 0.11.3.
- **Source:** https://huggingface.co/arcinstitute/ST-HVG-Parse
- **Matters:** Il buco al centro di questo progetto (perturbare un gene e leggere l-espressione in cellule T primarie) e esattamente cio che State non copre. Il codice e fermo da luglio 2026, la manutenzione si e spostata sui rilasci dei pesi.

## 2026-12-26 · GSE314342: Perturb-seq a scala di genoma su cellule T CD4+ primarie umane
- **Value:** Zhu R., Dann E., Yan J. et al., Cell 189, 2026-10-29. CRISPRi (ZIM3-KRAB-dCas9) su CD4+ naive PRIMARIE, 4 donatori sani, 3 condizioni (Rest, Stim 8h, Stim 48h). 26504 gRNA su 12779 geni secondo il paper (il preprint diceva 12748); un conteggio diretto sull-h5 di GSM9393828 da 12785 etichette-bersaglio distinte e 27272 feature CRISPR Guide Capture. 33.4M cellule dopo QC, di cui 21.99M (65.8%) con una sola guida; in media 575 cellule per gene perturbato per condizione; 23573/26504 guide (88.9%) viste in almeno 50 cellule. GEO: Public on Feb 06 2026, nessuna relazione dbGaP, FTP aperto. GSE314342_RAW.tar = 160 GB, ma i singoli .h5 si scaricano uno per uno. I processati sulla CZI Virtual Cells Platform sono sotto MIT License e includono GWCD4i.DE_stats.h5ad (33983 perturbazione x condizione, 10282 geni).
- **Source:** PMID 42664972
- **Matters:** E il dataset che permette la fase 1 su dati MISURATI invece che previsti, senza nessuno dei quattro problemi di State. I 160 GB del tar non si scaricano: si legge quello che serve.

## 2026-12-26 · TNFRSF1A e perturbato in cellule T primarie, PLEKHG6 no
- **Value:** Controllato sulle liste di guide reali, non sul testo dei paper. TNFRSF1A: presente in GSE190604 (CRISPRa, T primarie) con guide TNFRSF1A-1 e TNFRSF1A-2 e 559+701 = 1260 cellule a singola guida; presente in GSE314342 (CRISPRi, CD4+ primarie) con guide TNFRSF1A-1 e TNFRSF1A-2, circa 1700 cellule su 3 condizioni e 4 donatori; presente anche nella libreria Jurkat (GSE249595). PLEKHG6: ASSENTE da GSE314342 (ci sono PLEKHG1, G2, G3, G4, G5), assente da GSE190604, assente da GSE119450; presente solo nella libreria Jurkat, che pero e una linea leucemica e legge solo 374 geni. PLEKHG6 e pero MISURATO come lettura in entrambi i dataset primari (ENSG00000008323).
- **Source:** https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314342
- **Matters:** Il caso di prova TNFRSF1A contro PLEKHG6 si puo percorrere in una direzione sola: spegnere TNFRSF1A e leggere cosa succede a PLEKHG6, non il contrario. Su TNFRSF1A ci sono pero perdita E guadagno di funzione, nello stesso tipo cellulare, da due laboratori diversi.

## 2026-12-26 · GSE190604: CRISPRa Perturb-seq su cellule T primarie, 73 geni
- **Value:** Schmidt, Steinhart et al., Science 375(6580), 2022-02-04. CRISPRa (SAM) su primary bulk T cells (CD3+ primarie, 2 donatori), a riposo e ristimolate. Conteggio diretto sul file guide-calls: 154 guide, 73 geni bersaglio piu NO-TARGET (8 guide non-targeting), 2 guide per gene; il paper dice 70 hits and controls. 103805 barcode nella matrice, 89751 righe di guide-call non filtrate, 61041 cellule con esattamente una guida; il paper dice circa 56000 cellule T umane primarie dopo il loro QC. GEO Public on Feb 04 2022, nessun dbGaP. Il record Zenodo e CC-BY-4.0 e contiene CRISPRa-Perturb-seq.zip (3.05 GB) con oggetti Seurat gia processati.
- **Source:** PMID 35113687
- **Matters:** E il secondo dataset su TNFRSF1A in cellule T primarie, e lavora nella direzione opposta a GSE314342: accende invece di spegnere. Due direzioni sullo stesso gene valgono piu di una.

## 2026-12-26 · Il DOI Zenodo stampato in Schmidt et al. 2022 e sbagliato
- **Value:** Il paper stampa 10.5281/zenodo.578465, che restituisce 404 su doi.org. Il record vero e 10.5281/zenodo.5784651, Code repository for CRISPR activation and interference screens, CC-BY-4.0, pubblicato 2022-02-03, trovato cercando il titolo nell-API di Zenodo. Il README dentro al record rimanda a GSE174255 per i genome-wide screens, mentre il testo del paper cita GSE174292.
- **Source:** https://zenodo.org/api/records/5784651
- **Matters:** Senza questo, chi segue il DOI del paper trova un 404 e conclude che i dati non ci sono. Un fallimento letto come assenza e esattamente l-errore che questo progetto vuole evitare.

## 2026-12-26 · CELLxGENE non contiene nessun dataset di perturbazione CRISPR
- **Value:** API curation/v1 interrogata il 2026-12-26: 415 collezioni, 2311 dataset. Nessun campo assay contiene CRISPR, Perturb, CROP o screen; i tipi sono 10x 3-prime e 5-prime, Visium, Slide-seq, sci-RNA-seq3, Smart-seq. Due soli titoli contengono perturbation o knockout, entrambi irrilevanti (endometrio, nervo sciatico di topo). L-unica perturbazione presente e chimica (sci-Plex), non genetica. Anche l-Arc Virtual Cell Atlas non elenca cellule T primarie: Tahoe-100M e perturbazione chimica su 50 modelli tumorali (CC0 1.0), scBaseCount e osservazionale, Virtual Cell Challenge 2025 e su H1 hESC.
- **Source:** https://api.cellxgene.cziscience.com/curation/v1/collections
- **Matters:** Il piano elencava CELLxGENE fra le fonti della fase 1. Non lo e: e un archivio di atlanti non perturbati. Cercarlo di nuovo sarebbe lavoro rifatto a vuoto.

## 2026-12-26 · La Virtual Cell Challenge 2026 e chiusa
- **Value:** Scadenza finale 2026-11-05, vincitori annunciati a fine novembre 2026. Primo classificato BioInsight AI Lab (Illumina) con score 0.4399 e USD 100000; secondo FlowState 0.3348, USD 50000; terzo X-Team (Xaira Therapeutics) 0.3263, USD 25000. Partecipazione: 5441 registrazioni, 4257 team, 805 competitor finali, 28488 sottomissioni, 126 paesi. Il sito dice che la challenge e annuale, ma un-edizione 2027 non e annunciata: date e compito non trovati al 2026-12-26. Il regolamento non imponeva pesi o codice aperti, e infatti il primo classificato e di un-azienda.
- **Source:** https://virtualcellchallenge.org/
- **Matters:** Come fonte di risorse la challenge non e disponibile adesso. Se la cadenza regge, le registrazioni tornano verso agosto 2027.

## 2026-12-26 · Misurato da noi sul file GEO: TNFRSF1A perturbato, PLEKHG6 solo misurato
- **Value:** scripts/gene_in_library.py letto su GSM9393828_CD4i_R1L01_D1_Rest_sample_filtered_feature_bc_matrix.h5 (GSE314342), via range-request HTTP, senza scaricare il file. Il file dichiara 27272 feature CRISPR Guide Capture e 18130 feature Gene Expression. TNFRSF1A: perturbed=True, measured=True. PLEKHG6: perturbed=False, measured=True. PLEKHG5: perturbed=True, measured=True. IL2: perturbed=True, measured=True.
- **Source:** https://ftp.ncbi.nlm.nih.gov/geo/samples/GSM9393nnn/GSM9393828/suppl/GSM9393828_CD4i_R1L01_D1_Rest_sample_filtered_feature_bc_matrix.h5
- **Matters:** E la verifica di prima mano, non la relazione di una ricerca: lo stesso script la rifa in un minuto su qualunque altro campione. Conferma che il caso di prova si percorre in una direzione sola, e che l-asimmetria PLEKHG1-G5 contro G6 e reale.

## 2026-12-27 · uv 0.11.26 non conosce Python 3.14.11 e blocca l-installazione di vEcoli
- **Value:** uv sync --frozen --extra dev nel clone di vEcoli si ferma con: "error: No interpreter found for Python 3.14.11 in managed installations or search path" e il suggerimento "uv embeds available Python downloads and may require an update". uv python list --all-versions con 0.11.26 arrivava a 3.14.6. Risolto con uv self update, da 0.11.26 a 0.14.0, che elenca cpython-3.14.11-linux-x86_64-gnu come scaricabile.
- **Source:** https://github.com/astral-sh/uv/releases/tag/0.14.0
- **Matters:** vEcoli pinna requires-python ==3.14.11 esatto. Senza aggiornare uv, la fase 0 non parte affatto, e il messaggio di errore non dice che la cura e aggiornare uv.

## 2026-12-27 · Il clone di vEcoli: 407 MB con --filter=blob:none invece di 1,43 GB
- **Value:** git clone --filter=blob:none del repository CovertLab/vEcoli produce una cartella di 407 MB, misurata con du -sh il 2026-12-27. L-API di GitHub dichiara il repository a 1503888 KB, cioe 1,43 GiB. Il README di vEcoli consiglia esso stesso --filter=blob:none "to speed up the clone and save disk space". HEAD al momento del clone: ceae293bf611692997c92e5e6624ef26705916f8.
- **Source:** https://github.com/CovertLab/vEcoli
- **Matters:** Un quarto dello spazio e del tempo, e i file mancanti si scaricano da soli quando servono. Su una macchina con 8 GB di RAM e un progetto che ne avra altri da clonare, la differenza conta.

## 2026-12-27 · Nextflow: get.nextflow.io e il lanciatore, non un installatore
- **Value:** curl -fsSL https://get.nextflow.io restituisce uno script di 506 righe (Apache-2.0) che E il comando nextflow: scarica il jar in NXF_HOME alla prima esecuzione e poi si esegue. Non scrive nessun binario separato, quindi "installarlo" significa copiare quello script sul PATH. Fatto in ~/.local/bin/nextflow. Con NXF_VER=25.10.4 (il valore che il file .env di vEcoli pinna) risponde: version 25.10.4 build 11173, created 10-02-2026. Lo script accetta Java da 17 a 26; su questa macchina c-e il 17.
- **Source:** https://get.nextflow.io
- **Matters:** Cercare un binario installato dopo averlo lanciato non lo trova, e fa credere che l-installazione sia fallita quando invece aveva gia funzionato.

## 2026-12-27 · Recon3D non dichiara una licenza, e VMH contiene dati ShareAlike
- **Value:** Le pagine vmh.life (home, /general/About, /reconstructionDownload), lette il 2026-12-27, non dichiarano nessuna licenza per la ricostruzione metabolica. La home riporta solo "Disclaimer: For research purposes only", che e una limitazione d-uso e non una licenza. La pagina About dichiara invece le licenze dei dati di terzi incorporati, fra cui: "DrugCentral data are licensed under CC BY-SA 4.0, which requires attribution and share-alike". La stessa pagina dice che il modello umano attuale e "ReconX, the continuously curated successor of Recon3D", quindi il file scaricabile oggi potrebbe non essere il Recon3D del paper Brunk et al. 2018 (doi:10.1038/nbt.4072).
- **Source:** https://www.vmh.life/general/About
- **Matters:** E la trappola di State una seconda volta: ShareAlike piu uso non commerciale scoperti dopo aver costruito il piano. Recon3D esce dalla fase 3, sostituito da Human-GEM, che dichiara CC BY 4.0.

## 2026-12-27 · Reactome: dati CC0 e software Apache-2.0, ma la pagina non si legge con curl
- **Value:** reactome.org/license dice, parola per parola: "All data in the Reactome database and files derived from that data are licensed under the Creative Commons Public Domain Dedication (CC0). User may copy, modify, and distribute these data, even for commercial purposes, without asking for permission." E per il codice: "all Reactome software is licensed under the Apache License 2.0", con due eccezioni dichiarate, le dipendenze copyleft GPL-3 e FoamTree di Carrot Search. La pagina e un-applicazione Angular: curl restituisce 34 KB di involucro senza il testo, e va letta con un browser headless. Release 99 del 2026-12-14, dal loro Content Service.
- **Source:** https://reactome.org/license
- **Matters:** E la risorsa piu aperta delle quattro valutate e nessuno lo sapeva. Vale anche il metodo: una pagina resa in JavaScript che torna vuota non significa licenza assente.

## 2026-12-27 · Human-GEM: CC BY 4.0, versione 2.2.0, mantenuto
- **Value:** LICENSE.md di SysBioChalmers/Human-GEM dice "Creative Commons Attribution 4.0 International". L-API di GitHub conferma: spdx_id CC-BY-4.0, archived false, 182 stelle, ultimo push 2026-12-20. version.txt dice 2.2.0. Nessuna clausola ShareAlike e nessun divieto di uso commerciale: l-unico obbligo e l-attribuzione, e il modello si puo ridistribuire dentro un altro repository. Distribuito come .xml (SBML L3V1 FBC v2), .mat, .yml, .xlsx e .txt.
- **Source:** https://github.com/SysBioChalmers/Human-GEM
- **Matters:** Sostituisce Recon3D nella fase 3. Le 182 stelle sono sotto la soglia che usiamo per gli strumenti, ma quella soglia non vale per un modello scientifico curato con oltre 3.000 commit.

## 2026-12-27 · Le statistiche differenziali del Perturb-seq si leggono senza scaricare 16,79 GB
- **Value:** GWCD4i.DE_stats.h5ad sul bucket pubblico genome-scale-tcell-perturb-seq pesa 16,79 GB e contiene 33.983 perturbazioni per 10.282 geni misurati, in sei layer float64: log_fc, p_value, adj_p_value, baseMean, lfcSE, zscore. I layer hanno chunk=None e compression=None, cioe sono array contigui non compressi: una riga sola e una fetta di 10.282 x 8 byte, circa 82 KB, raggiungibile con una richiesta di intervallo HTTP. Misurato il 2026-12-27 con h5py su fsspec filesystem https: lettura delle annotazioni 34,7 s, lettura di una riga 23,0 s, totale 57,6 s e pochi MB. Il bucket intero e 1.843,7 GB in 57 oggetti, di cui GSE314342_RAW.tar su GEO e 160 GB.
- **Source:** https://virtualcellmodels.cziscience.com/dataset/genome-scale-tcell-perturb-seq
- **Matters:** E la differenza fra una fase 1 impossibile su 8 GB di RAM e una che costa un minuto. La condizione che lo rende possibile e che i layer siano non compressi: se una versione futura li comprimesse, il metodo cadrebbe.

## 2026-12-27 · TNFRSF1A spento in cellule T CD4+ a riposo: 47 geni, e sono la via NF-kB non canonica
- **Value:** Letto il 2026-12-27 da GWCD4i.DE_stats.h5ad, riga 29362, condizione Rest, soglia 10% FDR. Sul bersaglio: TNFRSF1A log2FC -2,554 con FDR 6,22e-30, quindi il knockdown CRISPRi ha funzionato. Geni significativi: 47. I piu forti, tutti in discesa: TNFAIP3 -1,009 (FDR 8,68e-05), BIRC3 -0,857 (8,68e-05), NFKB2 -0,654 (4,90e-05), IL2RB -0,652 (2,46e-02), RELB -0,602 (6,21e-04), CD74 -0,592 (2,63e-02), TRAF3 -0,518 (3,55e-04), TNIP1 -0,410 (4,90e-05). In salita, il primo e DPYD +0,395 (4,78e-02). TNFRSF1A e perturbato in tutte e tre le condizioni (Rest, Stim8hr, Stim48hr).
- **Source:** https://virtualcellmodels.cziscience.com/dataset/genome-scale-tcell-perturb-seq
- **Matters:** E il primo risultato vero del progetto, e regge da solo: NFKB2, RELB e TRAF3 sono la via NF-kB non canonica, TNFAIP3 e TNIP1 i suoi freni. Nessuno ha detto al dato quale via cercare.

## 2026-12-27 · PLEKHG6 non e fra i 10.282 geni misurati nelle statistiche differenziali
- **Value:** Verificato il 2026-12-27 sul file GWCD4i.DE_stats.h5ad: PLEKHG6 compare 0 volte come gene perturbato e non e fra i 10.282 geni misurati, mentre TNFRSF1A e entrambe le cose. Separatamente, sui 51 file bulk RNA-seq di GSE314342, letti tutti con richieste di intervallo, i geni bersaglio del CRISPRi sono 31: APPBP2 ATP2A2 ATP2A3 CD3G CDKAL1 CYB5R4 ELOB FAM120A FBXO32 GATA3 GPI HEXDC JAK2 KDM1A LAT MAMLD1 MED24 MEN1 MTA2 NAB2 NFKB2 NKTR PPP1R7 PTPN2 SGF29 SIK3 STAT6 STYXL1 TBX21 VAV1 ZMYND8, piu i controlli NTC. Ne TNFRSF1A ne PLEKHG6 sono fra questi.
- **Source:** https://github.com/emdann/GWT_perturbseq_analysis_2025
- **Matters:** Il caso di prova TNFRSF1A contro PLEKHG6 si percorre in una direzione sola, e questo e ora dimostrato su due file diversi. I 10.282 geni sono meno dei 18.130 della matrice: con quale criterio siano stati filtrati non e documentato.

## 2026-12-27 · Il dataset Perturb-seq su CZI e sotto licenza MIT
- **Value:** La pagina del dataset sulla CZI Virtual Cells Platform, letta il 2026-12-27 con un browser headless perche il valore e reso in JavaScript, dichiara nel campo License: "MIT License". Versione v1.0, processed, released 22 Dec 2025. Il campo Repository rimanda a github.com/emdann/GWT_perturbseq_analysis_2025, il cui LICENSE e anch-esso MIT confermato dall-API di GitHub (spdx_id MIT). Titolo del dataset: "Primary Human CD4+ T Cell Perturb-seq".
- **Source:** https://virtualcellmodels.cziscience.com/dataset/genome-scale-tcell-perturb-seq
- **Matters:** Sblocca la pubblicazione di qualunque numero derivato da questi dati: MIT non ha ShareAlike ne divieto commerciale, ed e compatibile con Apache-2.0. Era l-ultima licenza non letta fra quelle su cui il progetto poggia, dopo le trappole di State e Recon3D.

## 2026-12-27 · uv su Colab e 0.13.17, sotto la soglia che serve a vEcoli
- **Value:** Una sessione CPU di Colab creata il 2026-12-27 offre: 13.286.932 kB di MemTotal (circa 13,3 GB) con 12.352.372 kB disponibili, 2 CPU, 116 GB liberi su /content, Python 3.13.18, OpenJDK 21.0.13.1, e uv 0.13.17. Presenti gcc, make, git; nextflow assente. uv 0.13.17 e sotto 0.14.0, quindi non conosce Python 3.14.11 che vEcoli pinna: va aggiornato con uv self update prima di qualunque installazione. Anche parca_options.cpus di two_generations.json vale 3 e va abbassato a 2, perche Nextflow confronta la richiesta con i core della macchina e fa fallire il task.
- **Source:** https://colab.research.google.com
- **Matters:** Colab ha piu memoria di questa macchina (13,3 GB contro 8,73) e meno core (2 contro 18), quindi conviene per i lavori limitati dalla RAM come la ParCa. Le due correzioni vanno fatte entrambe prima di partire, o il run fallisce dopo minuti di installazione.

## 2026-12-27 · vEcoli riprodotto: Pearson contro i due proteomi pubblicati
- **Value:** Schmidt 2015 r = 0,7332 su n = 2131 proteine; Wisniewski 2014 r = 0,5999 su n = 2124. Su log10(conteggi+1), conteggi medi di monomero. Ricalcolati dai punti del grafico, non letti dal titolo arrotondato (0.73 e 0.60), che coincidono.
- **Source:** studies/vecoli-reproduction/results/summary.txt
- **Matters:** E' il risultato pubblicato che chiude la fase 0: l'architettura di vEcoli gira e sa dire da sola quando e' corretta. Autorizza a riusarne la struttura, non i parametri.

## 2026-12-27 · vEcoli two_generations: 88,4 minuti su 2 core
- **Value:** 5303 s dal primo task sottomesso all'ultimo completato, su VM Colab CPU 2 core / 12,35 GB. 2,37x i 2240 s (37 min 20 s) della loro CI su 3 core / 7 GB. Le 8 analisi costano 168 s in tutto, il 3%: il resto e' ParCa (1823,8 s) piu' quattro simulazioni.
- **Source:** studies/vecoli-reproduction/results/nextflow_trace.csv
- **Matters:** Dice quanto costa davvero rifare questa prova, e che il collo di bottiglia non e' l'analisi ma la ParCa.

## 2026-12-27 · La memoria vera di vEcoli e' meta' di quella temuta
- **Value:** Picco 4,01 GiB su runParca, il piu' affamato dei 14 task. 4,73 GiB sommando i picchi dei task sovrapposti nel momento peggiore (limite superiore). Contro 8,73 GiB della macchina locale.
- **Source:** studies/vecoli-reproduction/results/summary.txt
- **Matters:** La RAM non era il motivo per spostare il lavoro: la macchina locale ce l'aveva. Il vincolo vero e' che Nextflow confronta la memoria DICHIARATA da un task con quella TOTALE della macchina e fallisce prima di partire. Sono due domande separate: quanto dichiara, e quanto usa.

## 2026-12-27 · Nextflow non scrive il trace CSV, e il suo report non e' JSON valido
- **Value:** Il file trace--<experiment>--<data>.csv esiste solo con -with-trace. Gli stessi campi (realtime, peak_rss, exit, status, start, complete) sono in <experiment>_report.html, in un window.data incorporato, che pero' contiene lo script di shell del task con le virgolette protette alla maniera JavaScript (\\') e va riparato prima di json.loads.
- **Source:** studies/vecoli-reproduction/read_run.py
- **Matters:** Chi cerca il trace CSV che la documentazione nomina non lo trova e crede che il run non abbia misurato nulla. I numeri ci sono, in un altro file e in un formato rotto.

## 2026-12-27 · Il CRISPRa di GSE190604 si legge senza scaricare 3,1 GB
- **Value:** Zenodo risponde 206 Partial Content sullo zip da 3.055.676.205 byte, quindi zipfile.ZipFile su fsspec legge la directory centrale (148 membri) e estrae un membro solo. Perturb-seq/data/DE_NT-vs-sgRNA_cytokine-genes_re-stim.txt: 681.704 byte scompattati, 0,21 MB compressi, 11.937 righe, 69 geni attivati x 173 citochine lette.
- **Source:** https://zenodo.org/records/5784651
- **Matters:** Lo stesso trucco delle richieste range, su uno zip invece che su un HDF5. Evita un download da 3,1 GB che avrebbe richiesto il permesso dell'utente.

## 2026-12-27 · TNFRSF1A attivato fa salire IFNG, nel CRISPRa
- **Value:** crispr_gene TNFRSF1A, mRNA_gene IFNG: avg_log2FC +1.1479787365340068, p_val_adj 1.0126595193042032e-34, pct.1 0,79 contro pct.2 0,577. T primarie ristimolate, Schmidt e Steinhart et al. 2022 (PMID 35113687).
- **Source:** https://zenodo.org/records/5784651
- **Matters:** E' il guadagno di funzione sullo stesso gene su cui il CRISPRi mostra la perdita: le due direzioni esistono entrambe, da due laboratori.

## 2026-12-27 · I due dataset non condividono nemmeno un gene significativo
- **Value:** 47 geni significativi al 10% FDR nel CRISPRi (TNFRSF1A spento, Rest) contro i 173 geni letti nel CRISPRa per TNFRSF1A: intersezione VUOTA. Il CRISPRa precalcolato copre solo le citochine (GO:0005125); i 47 del CRISPRi sono recettori e componenti NF-kB, non citochine secrete.
- **Source:** data/phase1/tnfrsf1a_rest.parquet
- **Matters:** Il criterio di chiusura della fase 1 nel README chiede che il verdetto regga su entrambi i dataset. Sulle tabelle gia' calcolate quel confronto NON si puo' fare. Serve una decisione.

## 2026-12-27 · TNFRSF1A batte il baseline: 47 geni contro una mediana di 2
- **Value:** TNFRSF1A spento, condizione Rest: 47 geni rispondono al 10% FDR. Contro 200 altre perturbazioni estratte a caso nella stessa condizione (seed 0): mediana 2,0 geni, percentile 93,0, cioe' 23,5 volte la mediana. Letto dal file remoto GWCD4i.DE_stats.h5ad, 201 righe da 82 KB, ~19 minuti.
- **Source:** data/phase1/baseline.log
- **Matters:** E' il confronto con il baseline semplice che la regola 10 richiede, e TNFRSF1A lo supera: la sua perturbazione non e' una perturbazione qualunque. Senza questo numero, '47 geni' non significava niente.

## 2026-12-27 · Sulle citochine i due dataset non si accordano, in nessuna condizione
- **Value:** 87 delle 173 letture del CRISPRa sono misurate anche nel CRISPRi. Correlazione di Pearson fra i log2FC: Rest -0,1384 (40/87 stessa direzione, 46%), Stim8hr +0,1668 (47/87, 54%), Stim48hr -0,1362 (36/87, 41%). Nessuna delle 12 citochine significative nel CRISPRa ha FDR < 1 nel CRISPRi in condizione stimolata.
- **Source:** data/crispra/DE_NT-vs-sgRNA_cytokine-genes_re-stim.txt
- **Matters:** Chiude la strada economica: il confronto a due direzioni su TNFRSF1A NON si puo' fare sulle citochine. Non e' una contraddizione fra i due esperimenti, e' assenza di potenza statistica: le citochine sono poco espresse e il CRISPRi non le chiama. Restano solo scaricare 1,3 GB o cambiare il criterio.

## 2026-12-27 · Le due matrici CRISPRa pesano 1.413,38 MB e 1.354,07 MB, non 1,30 GB
- **Value:** Perturb-seq/data/HuTcellsCRISPRaPerturbSeq_Re-stimulated.h5Seurat: 1.413,38 MB non compressi, 1.364,11 MB deflated. _Resting.h5Seurat: 1.354,07 MB non compressi, 1.314,08 MB deflated. Il numero riportato il 27/12/2026 alle 04:40 (1,30 GB e 1,29 GB) era la dimensione compressa letta in GiB: giusto, ma non e lo spazio che il file occupa sul disco.
- **Source:** scripts/data/activation_matrix.py
- **Matters:** La regola 12 chiede nome, fonte e dimensione prima di scaricare: la dimensione da dire e quella non compressa, perche e quella che resta sul disco.

## 2026-12-27 · Il CRISPRa e ricalcolabile sull'intero trascrittoma: l'oggetto porta guida e condizione per cellula
- **Value:** Lo script degli autori (Perturb-seq/R/11_cytokine-pseudobulk-DE-re-stim.R, nello stesso archivio) legge meta.data$gene (il gene bersaglio della guida, NO-TARGET per i controlli) e meta.data$crispr (perturbed / NT), e chiama FindMarkers sull'assay SCT con features = cytokines+granzimi, logfc.threshold = 0, min.pct = 0. Tolto l'argomento features la stessa chiamata e trascrittomica: la limitazione alle 173 citochine sta nello script, non nei dati.
- **Source:** https://zenodo.org/records/5784651
- **Matters:** Dice che il download da 1,41 GB non e sprecato: la tabella pubblicata e un sottoinsieme scelto, e l'oggetto contiene quello che serve per rifare il confronto su tutti i geni.

## 2026-12-27 · Il p_val_adj del CRISPRa e Bonferroni su tutti i geni dell'oggetto, non sui 173 testati
- **Value:** FindMarkers di Seurat corregge p_val per il numero di feature dell'oggetto (nrow), non per il numero di feature passate in features=. Quindi il p_val_adj della tabella pubblicata e p_val moltiplicato per l'intero trascrittoma rilevato, mentre solo 181 readout erano in prova.
- **Source:** https://zenodo.org/records/5784651
- **Matters:** Rende il confronto con l'FDR 0,10 del CRISPRi ancora meno diretto di quanto detto finora: una soglia e un BH su 10.282 geni, l'altra un Bonferroni su un trascrittoma intero.

## 2026-12-27 · Il moltiplicatore di Bonferroni del CRISPRa e 23.384, misurato sulla tabella stessa
- **Value:** Su tutte e 679 le righe con p_val_adj < 1, il rapporto p_val_adj / p_val vale esattamente 23384, senza una sola eccezione. Quindi l'oggetto Seurat ristimolato ha 23.384 feature rilevate, e la correzione non ha niente a che vedere con i 181 readout messi in prova.
- **Source:** https://zenodo.org/records/5784651
- **Matters:** E il numero di geni del trascrittoma CRISPRa, che serve per confrontarlo con i 10.282 geni del CRISPRi, e conferma per misura (non per memoria di come funziona FindMarkers) che la correzione e su tutto l'oggetto.

## 2026-12-27 · La reimplementazione di FindMarkers riproduce la tabella pubblicata a meno dell'errore di macchina
- **Value:** Sui 173 readout che gli autori hanno pubblicato per TNFRSF1A: differenza massima in avg_log2FC 5e-16, differenza massima nel log10 del p-value 4,17e-14, su tutti e 173. IFNG torna +1,147978736534007 contro il loro +1,1479787365340068.
- **Source:** scripts/data/activation_transcriptome.py
- **Matters:** E il cancello che permette di usare numeri che gli autori non hanno mai pubblicato: senza, i 23.384 geni sarebbero una stima nostra senza controllo.

## 2026-12-27 · L'oggetto CRISPRa ristimolato: 23.384 geni, 28.453 cellule, 533 cellule TNFRSF1A contro 1.885 non bersaglio
- **Value:** assays/SCT/data e 23.384 x 28.453 in formato colonna-per-cellula (CSC) con 76.570.051 valori non nulli. meta.data$gene ha 74 livelli (73 bersagli piu NO-TARGET), meta.data$crispr due (perturbed 26.568, NT 1.885). TNFRSF1A ha 533 cellule. I 23.384 confermano il moltiplicatore di Bonferroni misurato sulla tabella.
- **Source:** scripts/data/activation_transcriptome.py
- **Matters:** Dice che una sola perturbazione si legge senza riempire la macchina: 2.418 colonne contigue, 452 MB densi, contro i 5,3 GB dell'intera matrice.

## 2026-12-27 · TNFRSF1A: spegnerlo a riposo muove il trascrittoma nella direzione opposta ad accenderlo
- **Value:** CRISPRi a riposo contro CRISPRa ristimolato, su 3.104 geni misurati da entrambi: Pearson dei log2FC **-0,3123**, Spearman -0,3156. Degli 8 geni chiamati significativi da entrambi, 7 hanno segno opposto (binomiale unilaterale p = 0,0352). Ristretto ai 304 geni che il CRISPRa chiama significativi e che il CRISPRi stima a riposo: Pearson **-0,4871**, Spearman -0,5081. Nelle condizioni stimolate non c'e nulla: Stim8hr +0,0647, Stim48hr -0,0137.
- **Source:** scripts/data/direction_agreement.py
- **Matters:** E il primo risultato della fase 1 che usa due esperimenti indipendenti con perturbazioni opposte: due laboratori, due direzioni, un gene.

## 2026-12-27 · L'anti-correlazione a riposo non e un effetto della lista di geni: il controllo lo esclude
- **Value:** Il CRISPRi stima 3.148 geni su 10.282 a riposo e tutti e 10.282 da stimolato, e l'insieme a riposo e un sottoinsieme stretto di quello stimolato. Rifatto il confronto sugli stessi 3.104 geni per tutte e tre le condizioni: Rest -0,3123, Stim8hr **+0,0951**, Stim48hr -0,0546. La differenza resta, quindi parla la condizione e non la lista.
- **Source:** scripts/data/direction_agreement.py
- **Matters:** Senza questo controllo il risultato non si poteva leggere: una correlazione che compare solo dove ci sono meno geni e indistinguibile da un artefatto di selezione.

## 2026-12-27 · Il confronto che chiude la fase 1 e tra condizioni diverse, e questo e il suo limite
- **Value:** Il CRISPRa disponibile e misurato su cellule *ristimolate*; l'anti-correlazione compare contro il CRISPRi *a riposo*, cioe l'accoppiamento che non combacia. L'accoppiamento che combacia (CRISPRi stimolato contro CRISPRa ristimolato) non da nulla: +0,0647 e -0,0137. Il confronto a condizioni pari richiede il secondo oggetto dell'archivio, HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat, 1.354,07 MB non compressi (1.314,08 MB deflated), zenodo.org/records/5784651, che non e stato scaricato.
- **Source:** scripts/data/direction_agreement.py
- **Matters:** E il modo onesto di riportare il risultato: il numero regge ai controlli fatti, ma il controllo piu importante -- stessa condizione in tutti e due gli esperimenti -- non e stato fatto.

## 2026-12-27 · Quattro dei 74 livelli del CRISPRa non hanno nemmeno una cellula, ed e per questo che i geni sono 69
- **Value:** HELZ2, IRX4, PRDM1 e TCF7 compaiono fra i livelli di meta.data$gene ma zero cellule li portano dopo il filtraggio degli autori. 74 livelli meno NO-TARGET meno questi quattro fa 69, che e esattamente il numero di geni della tabella pubblicata. La coorte piu piccola che resta e EOMES con 102 cellule.
- **Source:** src/tcell_sim/expression/recomputed.py
- **Matters:** Un livello e un'etichetta che la libreria portava, non la prova che qualcosa sia stato misurato: restituire una coorte vuota si legge a valle come un gene senza effetto.

## 2026-12-27 · I geni perturbati da entrambi gli esperimenti sono 62
- **Value:** Dei 73 geni bersaglio del CRISPRa (74 livelli meno NO-TARGET), 62 compaiono anche fra le 33.983 perturbazioni del CRISPRi nella condizione Rest. Quattro dei 73 non hanno cellule, quindi i geni davvero confrontabili sono al massimo 58.
- **Source:** scripts/data/agreement_baseline.py
- **Matters:** E la dimensione del campione su cui poggia la regola 10 per l'accordo fra le due direzioni: senza, -0,31 non si puo collocare.

## 2026-12-28 · GEO serve il CRISPRa grezzo, non quello normalizzato: 36.755 x 103.805, e non sostituisce l'oggetto Zenodo
- **Value:** GSE190604 pubblica quattro file supplementari: matrix.mtx.gz 950 MB, barcodes 419 KB, features 327 KB, guide calls 1,0 MB. L'intestazione della matrice, letta con una richiesta range da 400 byte sui 950 MB, dice '36755 103805 264594772': conteggi interi di CellRanger 5.0.1, 36.755 feature e 103.805 codici a barre, cioe tutte le cellule prima del filtraggio e tutte e due le condizioni insieme. L'oggetto degli autori ha 23.384 feature SCT e 28.453 cellule della sola condizione ristimolata.
- **Source:** https://ftp.ncbi.nlm.nih.gov/geo/series/GSE190nnn/GSE190604/suppl/
- **Matters:** Chiude la domanda se ci fosse un modo piu furbo del download: no. Il .mtx.gz e gzip, cioe un flusso unico senza accesso casuale, e Matrix Market e testo per coordinate non ordinato per colonna, quindi nemmeno decompresso si potrebbe saltare a una cellula. E soprattutto sono conteggi grezzi: per arrivare ai numeri degli autori servirebbe rifare filtraggio, assegnazione dei donatori e SCTransform, e il cancello che riproduce la loro tabella diventerebbe irraggiungibile.

## 2026-12-28 · Un walk che finisce puo perdere tutto: finish() cancella i parziali e non scrive il finale
- **Value:** Lo sweep del 28 dicembre 2026 ha misurato 59 geni in circa un'ora, stampato il verdetto e lasciato zero file su disco. resuming.finish() cancella <nome>.partial e <nome>.progress e si fida che il chiamante abbia gia scritto il file finale; agreement_baseline.py non lo faceva. I numeri sono sopravvissuti solo perche erano stati stampati anche a schermo.
- **Source:** scripts/data/agreement_baseline.py
- **Matters:** La regola 'solo un lavoro finito porta il nome finale' protegge dal kill a meta, non dal chiamante che dimentica di scrivere: sono due difetti diversi e il secondo e piu subdolo, perche il run sembra riuscito. Corretto con _save() prima di finish() e fissato da due test che provano proprio quell'ordine.

## 2026-12-28 · A condizioni pari le due direzioni si oppongono piu forte, non meno: Pearson -0,4847 a riposo
- **Value:** CRISPRi (DESeq2, Rest) contro CRISPRa ricontato sulla matrice Resting, TNFRSF1A: Pearson -0,4847, Spearman -0,5441, 3.104 geni condivisi, 28 geni chiamati da entrambi e 28 su 28 di segno opposto, p = 3,73e-09 (binomiale a una coda contro 0,5). L'accoppiamento a condizioni diverse (CRISPRi Rest contro CRISPRa re-stimolato) dava -0,3123 con 7 opposti su 8 e p = 0,0352. Controlli: --restrict common -0,4847 su 3.104 geni, --restrict called -0,4914 su 1.386.
- **Source:** run direction-agreement-resting-2026-12-28
- **Matters:** Toglie il limite dichiarato il 27 dicembre, cioe che l'unico accoppiamento che concordava era quello sbagliato. Far combaciare lo stato cellulare rafforza il segnale invece di scioglierlo, e le tre restrizioni danno lo stesso numero, quindi non e la lista di geni a produrlo.

## 2026-12-28 · Le due direzioni si oppongono solo a riposo: sotto stimolo i confronti appaiati sono piatti
- **Value:** Tutti e sei i confronti, CRISPRa ricontato per matrice contro CRISPRi per condizione, Pearson. Matrice Resting: Rest -0,4847 (appaiato), Stim8hr +0,0594, Stim48hr +0,0043. Matrice Re-stimulated: Rest -0,3123, Stim8hr +0,0647 (appaiato), Stim48hr -0,0137 (appaiato). I due confronti appaiati sotto stimolo sono entrambi indistinguibili da zero.
- **Source:** run direction-agreement-both-objects-2026-12-28
- **Matters:** E il limite vero del risultato della fase 1, e va detto prima che lo dica un revisore: l'esperimento mostra l'opposizione fra le due direzioni a riposo e non la mostra sotto stimolo. Due spiegazioni restano aperte, biologia (il segnale di TNFRSF1A conta a riposo e viene coperto dal TCR) o potenza statistica (il CRISPRi stima 3.148 geni su 10.282 a riposo e tutti e 10.282 da stimolato).

## 2026-12-28 · La piattezza sotto stimolo e una misura, non una mancanza di potenza
- **Value:** Il knockdown di TNFRSF1A funziona in tutte e tre le condizioni: log2FC -2,554 (Rest, adj p 6,22e-30), -2,472 (Stim8hr, 3,78e-42), -2,232 (Stim48hr, 1,24e-38). Geni stimati dal CRISPRi: 3.148 a riposo, 10.282 in entrambe le stimolate. Intervalli al 95% sulla correlazione (trasformazione di Fisher): Stim8hr r=+0,0647 su 10.107 geni, [+0,0453, +0,0841]; Stim48hr r=-0,0137 su 10.107, [-0,0332, +0,0058]. Entrambi escludono il -0,4847 del confronto appaiato a riposo.
- **Source:** scripts/audit/stimulation_power.py
- **Matters:** Chiude una delle due spiegazioni che la voce precedente lasciava aperte. Sotto stimolo c'e piu dato (tre volte i geni) e il knockdown e misurato meglio (p piu piccole), quindi lo zero non e una lettura mancata: e precisato. Resta in piedi la spiegazione biologica, cioe che il segnale di TNFRSF1A conti a riposo e venga coperto quando il TCR e acceso.

## 2026-12-28 · Regola 10 sull'accoppiamento spaiato: TNFRSF1A e al 98,3esimo percentile fra 59 geni
- **Value:** Sweep su tutti i geni perturbati sia nel CRISPRi (Rest) sia nel CRISPRa (matrice re-stimolata), un Pearson per gene, n = 59 geni. TNFRSF1A: -0,3123. Gli altri 58: mediana -0,0366. TNFRSF1A e piu negativo del 98,3% di loro, distante dalla mediana di +0,2756. Due esecuzioni indipendenti dello stesso comando, il 27 e il 28 dicembre 2026, danno gli stessi numeri.
- **Source:** run agreement-baseline-restim-2026-12-28
- **Matters:** E la regola 10 applicata: -0,31 da solo non dice niente finche non si sa cosa danno gli altri geni, e la risposta e che quasi nessuno arriva li. Attenzione pero: questo baseline usa la matrice re-stimolata, cioe l'accoppiamento a condizioni diverse. Il percentile del risultato vero (-0,4847, condizioni pari) e un'altra esecuzione, in corso.

## 2026-12-28 · PLEKHG6 non e perturbato in nessuno dei due esperimenti, e nel CRISPRi non e nemmeno misurato
- **Value:** CRISPRa (GSE190604): 74 perturbazioni nella matrice a riposo, PLEKHG6 non fra queste; 23.384 feature SCT, PLEKHG6 presente come lettura. CRISPRi (GWCD4i.DE_stats.h5ad): 33.983 coppie gene-condizione perturbate, nessuna e PLEKHG6; 10.282 geni di lettura, PLEKHG6 non fra questi. TNFRSF1A invece c'e in tutti e quattro gli elenchi.
- **Source:** src/tcell_sim/expression/measured.py
- **Matters:** Blocca il caso di prova fondante del progetto. Il confronto a due direzioni su PLEKHG6 non si puo fare, e non per come e organizzato il lavoro: il dato non esiste. Qualsiasi piano che preveda 'lo stesso su PLEKHG6' va riscritto, e il verdetto su quale gene del locus rs1800693 sia quello giusto non uscira da questi due esperimenti.

## 2026-12-28 · Attivare TNFRSF1A alza PLEKHG6, ma e il ritratto di un artefatto di prossimita del CRISPRa
- **Value:** Ricalcolo CRISPRa, TNFRSF1A contro NO-TARGET. Matrice a riposo: PLEKHG6 log2FC +0,0780, q = 7,31e-18, rilevato nel 5,5% delle cellule perturbate contro lo 0,1% dei controlli. Matrice ri-stimolata: +0,0245, q = 0,04, 1,9% contro 0,2%. Per confronto TNFRSF1A stesso: +1,1248 (q 1,59e-160) e +0,7044 (q 2,45e-83).
- **Source:** scripts/data/activation_transcriptome.py
- **Matters:** Il numero e vero e la sua lettura ovvia e sbagliata. Il CRISPRa posa un attivatore sul promotore di TNFRSF1A, e PLEKHG6 e un gene confinante sullo stesso locus -- e la premessa stessa di rs1800693. Un attivatore acceso li alza il vicino per prossimita, non per segnale, ed e un artefatto noto della tecnica. Serve quindi come avvertimento, non come prova di accoppiamento: prima di usarlo bisognerebbe un controllo su un gene confinante perturbato altrove.

## 2026-12-28 · A condizioni pari TNFRSF1A e il piu anticorrelato di tutti i 59 geni: percentile 100
- **Value:** Sweep su tutti i geni perturbati sia nel CRISPRi (Rest) sia nel CRISPRa ricontato sulla matrice Resting, un Pearson per gene, n = 59. TNFRSF1A: -0,4847. Gli altri 58: mediana -0,0217; nessuno piu negativo, quindi percentile 100,0, distante dalla mediana di +0,4630. Per confronto, lo stesso sweep sull'accoppiamento spaiato (CRISPRa re-stimolato) dava TNFRSF1A -0,3123, mediana degli altri -0,0366, percentile 98,3.
- **Source:** run agreement-baseline-resting-2026-12-28
- **Matters:** Chiude la regola 10 sul risultato della fase 1 nel modo piu netto: l'anticorrelazione non e qualcosa che i due esperimenti facciano a qualunque gene, perche su 59 geni nessun altro ci arriva. E far combaciare lo stato cellulare agisce su entrambi i lati, alzando il segnale di TNFRSF1A e abbassando il fondo (mediana da -0,0366 a -0,0217), che e quello che ci si aspetta se il segnale e reale e il resto e rumore.

## 2026-12-28 · L'effetto di TNFRSF1A su PLEKHG6 e specifico: il piu grande di 69 perturbazioni
- **Value:** Ricalcolo del CRISPRa sulla matrice a riposo per ogni perturbazione, leggendo PLEKHG6. 69 perturbazioni misurate su 73 (quattro livelli non hanno cellule sopravvissute). TNFRSF1A: log2FC +0,0780, il piu grande in valore assoluto di tutti. Le altre 68: mediana -0,0016. Le piu vicine: APOBEC3D +0,0421, LAT +0,0143, SLA2 +0,0127. Percentile 100,0.
- **Source:** scripts/audit/neighbour_lift.py
- **Matters:** Esclude la spiegazione piu economica, cioe che PLEKHG6 si muova sotto qualunque perturbazione e che il numero su TNFRSF1A sia ordinario. Non e cosi: e un estremo. Restano le due spiegazioni che questi dati NON separano -- segnale biologico contro artefatto di prossimita del CRISPRa, visto che PLEKHG6 confina con TNFRSF1A sul locus di rs1800693. Separarle vuole un dato diverso: un gene confinante perturbato in un altro esperimento, o una misura a livello di trascrizione nascente.

## 2026-12-28 · I geni dove le due direzioni si oppongono sono i geni centrali della cellula T: controllo positivo del metodo
- **Value:** Distribuzione dei 59 Pearson dello sweep a condizioni pari: media -0,0305, sd 0,1057, mediana -0,0237, q1 -0,0627, q3 +0,0037, minimo -0,4847, massimo +0,3105; 43 su 59 negativi, 8 sotto -0,09. TNFRSF1A e a 4,30 sd dalla media. Gli otto piu anticorrelati, in ordine: TNFRSF1A -0,4847, SLA2 -0,3177, TBX21 -0,2585, CD247 -0,1687, VAV1 -0,1175, CD2 -0,1163, EMP1 -0,1053, GATA3 -0,0957. I piu positivi: GRAP +0,3105, FOXQ1 +0,2443.
- **Source:** run agreement-baseline-resting-2026-12-28
- **Matters:** E un controllo positivo del metodo che non costa un dato nuovo. Sei degli otto estremi sono pezzi centrali della cellula T -- CD247 e la catena zeta del CD3, VAV1 e SLA2 sono adattatori del segnale TCR, CD2 e adesione, TBX21 e GATA3 sono i regolatori maestri di Th1 e Th2 -- quindi il metodo trova forte cio che in una cellula T conta davvero, e rumore altrove. ATTENZIONE: e un'osservazione sulla classifica, NON un test di arricchimento: non e stato fatto alcun test contro un insieme di geni definito, e finche non c'e non si puo dire 'arricchito'. GRAP a +0,3105 e un'anomalia non spiegata, perche e anch'esso un adattatore del TCR e va nella direzione sbagliata.

## 2026-12-28 · Il test di arricchimento sugli insiemi Reactome e negativo: la classifica restava una classifica
- **Value:** Mann-Whitney U a una coda sui 59 Pearson dello sweep a condizioni pari, membri dell'insieme contro il resto. TCR signaling (R-HSA-202403): 5 membri su 59, mediana dentro -0,0353 contro -0,0217 fuori, p = 0,3314. Adaptive Immune System: 10 su 59, -0,0240 contro -0,0197, p = 0,4318. Immune System: 26 su 59, -0,0248 contro -0,0147, p = 0,2436. Nessuno significativo.
- **Source:** scripts/audit/pathway_enrichment.py
- **Matters:** Corregge per misura un'impressione mia dello stesso giorno: avevo osservato che gli otto geni piu anticorrelati sembravano il macchinario centrale della cellula T e l'avevo chiamata un controllo positivo del metodo, scrivendo pero che era una classifica e non un arricchimento. Il test dice che non e sostenuta. Due motivi, e il secondo conta piu del primo: cinque membri su 59 sono pochissima potenza, e soprattutto gli insiemi Reactome non contengono cio che stavo guardando -- SLA2, TBX21, CD2 e GATA3 non sono in TCR signaling. Un'impressione che sceglie il proprio insieme dopo essersi formata non e verificabile da quell'insieme. L'osservazione resta un'osservazione.
