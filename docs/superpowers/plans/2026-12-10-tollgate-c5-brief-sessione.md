# Brief per la sessione che esegue C5

Questa sessione parte con il contesto pulito. Qui c'è quello che serve per eseguire C5 senza riscoprire niente. Leggi questo file per intero prima di fare qualsiasi altra cosa.

## Cosa fare

Esegui il piano `docs/superpowers/plans/2026-12-10-tollgate-c5-piano-a-fette.md` con `superpowers:subagent-driven-development`, seguendo **alla lettera** `docs/superpowers/plans/2026-12-10-tollgate-c5-esecuzione.md`, sul ramo `c5-fette` nel worktree `.claude/worktrees/c5`, con la sessione avviata dalla radice del repo. C5 è **una sola parte**: Task 1-12, un merge. I task, con file, firme e test, stanno **nel piano**: leggili lì.

In breve, C5 consegna:
- la forma delle dipendenze tra le fette (`3. Titolo (dopo 1, 2)`), controllata ad `approve spec`;
- le sotto-issue 1..n sotto l'issue del lavoro, create da tollgate attraverso la coda di C4a, con le dipendenze tra loro;
- la PR della fetta 1 che chiude la sua sotto-issue e non l'issue madre, e il gate che la accetta (versione `0.3.0`);
- la madre chiusa da tollgate dopo il merge dell'ultima fetta;
- `start --spec` che rifiuta una fetta con una dipendenza non unita e dice quale, e `adopt` che riconosce le fette, anche da un altro computer;
- le schede delle fette sulla bacheca di progetto, in `Da fare`;
- i campi `slice_of` e `depends_on` della fotografia;
- i ritocchi rinviati a C5 (`plan` in una transazione, `claim_board`, `_own_repo`, `Reply.errors`, docstring, guardia di `HOLD_WHILE_PENDING`, conferma `si`);
- le pagine d'uso e la revisione 41 della spec.

## Il lavoro è finito quando

- lo scan pre-flight è chiuso prima del Task 1, con ogni conflitto scritto come `Ruling:`;
- tutti i Task 1-12 sono `complete` nel ledger, ognuno con la revisione pulita;
- la revisione finale (Fable) è chiusa, con i rilievi `critical` e `important` corretti e ri-revisionati;
- la suite è verde tre volte su `python3.11` e `python3`, con `PYTHONWARNINGS=error::ResourceWarning`;
- il rapporto prima del merge è salvato in `W/rapporto-merge.md` e consegnato all'utente nella forma del punto 4 di «Chiusura» delle istruzioni, e prima della domanda di merge il ledger ha la riga `Presenze prima del merge: …`;
- **dopo il merge** (solo con l'OK dell'utente) tutti i passi del punto 5 di «Chiusura» sono fatti, uno per uno: push, CI verde, stato nel piano principale («C5 unita su»), riga `- C5 eseguito` nella memoria, trascrizioni, rapporto «Chiusura di C5» con i passi per l'utente, copia del registro in `docs/sdd/2026-12-10-tollgate-c5-fette/` anonimizzata e con login, nome del repo di prova e forme di chiave mascherati, un solo push dei documenti, di nuovo la CI verde sull'ultimo commit, subagenti fermati, domanda diretta sul worktree e copia finale del ledger;
- oppure il lavoro è «finito per ora» in una delle situazioni del brief corto (una fermata aperta, il merge o il worktree in attesa della risposta), o l'utente ha detto no al merge;
- nell'ultimo messaggio hai lanciato `python3 -B docs/superpowers/plans/2026-12-10-tollgate-c5-verifica-fine.py` dalla radice del repo, senza `--senza-rete`, e ne hai incollato l'uscita.

**Il merge su `main` non si fa senza l'OK dell'utente.** Con l'OK è uno solo: `git merge --no-ff c5-fette` con l'oggetto della tabella in testa al piano (mai in avanti veloce né `--squash`).

**Le condizioni esatte stanno nel brief corto** `docs/superpowers/plans/2026-12-10-tollgate-c5-brief-goal.md`, sezione «Finito quando», e lo script di verifica le controlla tutte **sui file**. Ogni fermata si scrive nel ledger (`Fermata aperta: <caso>`, poi `Fermata chiusa: <caso> — <risposta>`) e si accompagna a una **domanda diretta** con `AskUserQuestion`.

## Cosa dire all'utente all'inizio

Nel primo messaggio, in parole semplici e in poche righe:
- **cosa fa C5**: quando approva una spec con più fette, tollgate crea da solo su GitHub una sotto-issue per ogni fetta sotto l'issue del lavoro, segna quale fetta aspetta quale, e chiude l'issue del lavoro quando l'ultima fetta è unita;
- **il costo**: nessuna spesa in denaro. Niente `claude -p`, niente eval, niente GitHub vero oltre all'invio di `main` dopo l'unione: solo **quota dell'abbonamento**, per i subagenti (opus chi scrive, Fable chi controlla);
- **la durata** stimata dal piano (sezione «Costo e tempi»): circa 30-40 subagenti, 14-18 corse della suite, **3-4 giorni di calendario**. Una corsa della suite dura 1,5-3 ore;
- **le tre corse finali** della suite, alla fine, costano **circa cinque ore** in tutto: il lavoro sembra fermo, ma sta provando tutto tre volte;
- **dove ci si fermerà a chiedere**: prima dell'unione su `main` (`merge`) e alla fine per la copia di lavoro (`worktree`), sempre; e solo se serve per il disco temporaneo pieno (`ambiente`), per una scelta che tocca una sua decisione (`scelta`), per una prova rossa dopo l'unione (`perimetro`) o per un piano che non si può eseguire (`piano rotto`);
- **cosa deve preparare**: per l'esecuzione niente. Lo dici dopo aver lanciato `board token status` e `board telegram status` (eccezione 4 delle istruzioni). Dopo l'unione e l'aggiornamento del plugin: in ogni repo con tollgate, `/tollgate:init --update` e l'unione della PR che prepara (i passi stanno in «Cosa prepara l'utente» del piano).

## Da leggere, in quest'ordine

1. `docs/superpowers/plans/2026-12-10-tollgate-c5-esecuzione.md`: le istruzioni.
2. Il piano di C5, per intero: la tabella in testa, «Fatti verificati», «Global Constraints», «Decisioni di questo piano» (1-18), «Interfacce», «Le scritture verso GitHub (C5)», «Review Focus», «Mappa dei file», i Task 1-12, «Copertura», «Cosa prepara l'utente», «Fermate previste», «Costo e tempi», «Revisione del piano».
3. Il progetto di C, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`: sezione 5 per intero; poi 3.1, 4.2, 7, 8, 10, 12, 13 e 14.
4. Il piano principale di C, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`: sezioni 1, 2 (riga C5), 3, 7 e 8 (le voci per C5).
5. La spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (revisione 40): 5, 6.1, 9.2, 10, 12.2, 18.1.
6. I rapporti delle sonde: `docs/verifiche/2026-11-25-c4-sonda.md` e `docs/verifiche/2026-11-30-c4b-sonda.md` (S11, S12, S22).
7. Il registro di C4b-2 `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`: `README.md`, `progress.md`, `cautele.md`, `carry.md`, `preflight-brief.md`, `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`, `mkbrief.sh`, `final-review-brief.md`, `final-review.md`, `rapporto-merge.md`, `mkrapporto.py`.
8. Il codice che il piano cita nei «Fatti verificati» (con file e riga) e nella «Mappa dei file»: i nomi del piano valgono solo se il codice li conferma (regola 1 del piano principale).
9. La memoria del progetto: `plugin-workflow-decisioni.md` (voci di C, le righe «- C4b-2 eseguito» e «- Piano C5 scritto»), `feedback-modelli-fable-opus.md`, `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.

## Come abbiamo lavorato (non cambiarlo)

- **Il progetto di C è l'autorità, poi la spec, poi il piano; per i nomi vale il codice reale.** I conflitti si decidono con una `Ruling: <cosa> — <perché> — <costo se sbagliata>` e si va avanti.
- **Scan pre-flight prima del primo task**, con le ruling e `carry.md` aggiornati prima di lanciare i task che ne dipendono.
- **Brief e report su file.** Il dispatch contiene il percorso del brief, **tutte** le voci di `carry.md` che nominano il task, le regole di cautela e le tre righe sulla suite. Mai la storia della sessione. Ogni subagente di sola lettura scrive la sua uscita su un file del workspace.
- **Regole di cautela nel brief di ogni subagente, al lancio.** Le eccezioni del controller non vanno mai a un subagente.
- **Modelli:** chi cerca i difetti su Fable, chi scrive o corregge su opus, **mai sonnet né haiku** (scelta dell'utente del 22/11/2026, detta con forza: non riproporla e non chiederla di nuovo).
- **Minori nel ledger** come `Task N: minor (deferred): …`; il triage lo fa la revisione finale.
- **Commit dopo ogni task** con `Co-Authored-By`, oggetto che comincia con `tollgate C5:`. Mai amend, mai `--no-verify`, mai `__pycache__`. I file nuovi in git prima della suite.
- **Correzioni raccolte, una corsa sola**: una corsa della suite costa 1,5-3 ore.
- **Lingua e tono.** Testi in italiano, identificatori in inglese. Risposte all'utente brevi e in parole semplici: cosa è successo, cosa costa (gratis, consumo dell'abbonamento o spesa vera), cosa consigli. Niente gergo nelle domande. **L'utente non è del mestiere:** quello che deve fare glielo dici passo per passo, e se non sa fare una cosa lo guidi o la fai tu entro le regole, senza ripetere la domanda. Una conferma `si` vale come `sì`.
- **Non chiedere all'utente scelte tra miglioramenti utili, compatibili e a basso costo: falli.** Chiedi solo per compromessi veri o per i casi delle istruzioni.

## Scelte dell'utente, da non riaprire

- **Il piano a fette lo crea tollgate** dalla sola spec approvata.
- **Solo il codice di tollgate aggiorna GitHub**, tutto attraverso la coda di C4a; mai il modello.
- **Solo l'account personale.** I repo delle organizzazioni restano fuori da C.
- **Niente di delicato su GitHub**: la lista «non va mai» del progetto 7 è vincolante; ogni produttore nuovo entra in `COVERED_PRODUCERS` con il suo caso dei canarini; i tipi nuovi vanno in `outbound.KINDS` senza copiarlo.
- **Più computer, anche insieme**, con la macchina che possiede il lavoro e la cessione (C4b).
- **Modelli (22/11/2026)**: chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku.
- **Le prove dal vivo** l'utente le fa tutte alla fine, con C6. C5 non fa sonde.
- **Il valore di un token o di una chiave non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun `.env`, nemmeno quello nella radice di questo repo.
- Il repo è pubblico: niente nomi di progetti privati, nome utente, host, login, id, chat id o token nei file.
- I profili e le regole approvati non si toccano.

## Punti delicati di C5

- **La madre è l'issue da cui è partito il lavoro** (decisione 1 del piano). La fetta 1 lavora sul ramo `tg/N` ma la sua PR chiude la sotto-issue S1: per questo il gate cambia (decisione 10) e la versione sale a `0.3.0` (decisione 13). Ogni repo dell'utente si aggiorna una volta con `/tollgate:init --update`.
- **Le scritture dipendono l'una dall'altra.** Le sotto-issue si creano prima; il collegamento alla madre e le dipendenze partono solo quando i numeri ci sono (decisione 6, `slicing.advance`). Una PR della fetta 1 aspetta che S1 sia creata e collegata (decisione 7).
- **La madre la chiude tollgate** (decisione 8) solo quando tutte le n fette sono chiuse; la voce la mette in coda `slicing.advance` dallo stato locale dopo il merge, così riparte anche se al momento del merge la coda era spenta; un doppione nato da S22 non conta (decisione 12).
- **La fetta si riconosce da GitHub** (decisioni 11 e 18, `tollgate_flow/slicegh.py`), non dalla cartella dell'approvazione: così `start --spec` e `adopt` funzionano da qualunque computer; senza rete `start --spec` rifiuta, come oggi.
- **`open-pr` non blocca per sempre** (decisione 7): aspetta solo una scrittura ancora in coda; in ogni altro caso torna a `Closes #N` e lo dice.
- **Titoli non fidati.** Il titolo di una fetta è testo della spec: va solo nel payload e nel file `--input`, mai in un argomento o in un comando proposto.
- **Mai visti su GitHub vero** (piano, «Fatti verificati»): il corpo del 201 di una sotto-issue, la chiusura automatica della madre, `Closes` su una sotto-issue, `GET …/parent` con il `GITHUB_TOKEN`. Il piano non ne dipende; il rapporto prima del merge lo dice.
- **`fakegh` è l'unica verità dei test.** Un finto più gentile del vero fa passare un difetto: il revisore lo cerca, in particolare nella rotta `…/parent` e nella chiusura con `Closes`.
- **Il gate è copiato in ogni repo.** Un cambio del gate si vede solo dopo `init --update`; i test del gate girano sul codice del ramo.

## Cosa deve preparare l'utente

I passi esatti stanno nel piano, sezione «Cosa prepara l'utente»: si copiano da lì, uno per volta.
- **Per l'esecuzione: niente.** Il token delle bacheche è già nel file da C4a. Prima di dirlo il controller lancia `board token status` e `board telegram status` (eccezione 4 delle istruzioni) e, se il token manca o non è sicuro, lo dice nel primo messaggio con i passi di `/tollgate:setup`, uno per uno.
- **Dopo il merge e l'aggiornamento del plugin:** in ogni repo con tollgate, `/tollgate:init --update`, poi aprire e unire la PR `tollgate-config/0.3.0` quando i controlli sono verdi.
- **Per scrivere una spec con più fette:** in `## Fette previste`, le fette numerate da 1, una per riga, e `(dopo 2)` o `(dopo 1, 3)` in fondo alla riga di una fetta che deve aspettarne altre. Senza parentesi ogni fetta aspetta la precedente; con almeno una parentesi, le righe senza aspettano solo la fetta 1.

## Stato al momento di questo brief (10/12/2026)

- **`main`** contiene il nucleo, B, C1, C2, C4a e C4b (C4b-2 unita con il merge `7e8d416`, registro in `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`) e il piano di C5 con i suoi documenti d'esecuzione. La spec del nucleo è alla revisione 40.
- **Suite:** 5144 test verdi tre volte di fila su Python 3.11 e 3.13 con `PYTHONWARNINGS=error::ResourceWarning`.
- **C3** (profilo `ci`) non è iniziata e non ha un piano: è indipendente da C5 (regola 3 del piano principale per il numero della revisione della spec).
- **Sulla macchina:** `gh` 2.46.0 (`gh pr edit` rotto, nessun comando per le sotto-issue: memoria `github-500-transitorio`). Nessun worktree aperto.
- **Il repo locale non ha un remoto configurato**: il push di `main` si fa verso il repo pubblico del progetto, con l'indirizzo costruito da `git config user.name` e dopo `spikes/gh-p4/ghguard.py gitcheck` con `P4_PROFILE=p5` (eccezione 1 delle istruzioni).

## Costo e tempi

Stime del piano (sezione «Costo e tempi»), larghe.
- **Nessuna spesa in denaro.** Niente `claude -p`, niente eval, niente GitHub vero oltre al push.
- **Consumo dell'abbonamento:** circa 30-40 subagenti (implementatori e correzioni su opus; scan, revisori e revisione finale su Fable). Può essere di più se la revisione finale chiede due giri di correzione.
- **Tempo:** circa 14-18 corse della suite, **3-4 giorni di calendario**; le tre corse finali costano circa cinque ore. Più le fermate `merge` e `worktree`.
