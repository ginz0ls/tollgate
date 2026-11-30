# Brief per l'agente che esegue C4b (obiettivo)

## Prompt per /goal

Due prompt, uno per parte. La parte 2 si lancia solo dopo che la parte 1 è unita su `main`, in una sessione nuova avviata dalla radice del repo.

**Parte 1, «C4b-1: le bacheche»:**

```text
Leggi per intero docs/superpowers/plans/2026-11-30-tollgate-c4b-brief-goal.md e seguilo: esegui la parte 1 di C4b (C4b-1, le bacheche: Task 1-8 del piano docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md) con superpowers:subagent-driven-development, alla lettera secondo docs/superpowers/plans/2026-11-30-tollgate-c4b-esecuzione.md, sul ramo c4b-bacheche nel worktree .claude/worktrees/c4b, con la sessione avviata dalla radice del repo. Scan pre-flight, revisori e revisione finale su Fable, implementatori e correzioni su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token o di una chiave; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env (nemmeno quello nella radice del repo); usare gh vero, la rete o Telegram vero (solo i finti dei test); rifare la sonda; svuotare la coda dello stato vero. Verso GitHub solo il push di main dalla guardia dopo il merge e la lettura della CI. A ogni fermata scrivi la riga del ledger e fai una domanda diretta con AskUserQuestion, in parole semplici, con il costo e un consiglio; niente merge su main senza il mio OK. Hai finito quando valgono i punti della sezione «Finito quando» del brief per la parte 1, controllati sui file: nell'ultimo messaggio lancia python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 1 dalla radice del repo, senza --senza-rete, e mostrane l'uscita.
```

**Parte 2, «C4b-2: avvisi, Telegram e allineamento»:**

```text
Leggi per intero docs/superpowers/plans/2026-11-30-tollgate-c4b-brief-goal.md e seguilo: esegui la parte 2 di C4b (C4b-2, avvisi, Telegram e allineamento: Task 9-16 del piano docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md) con superpowers:subagent-driven-development, alla lettera secondo docs/superpowers/plans/2026-11-30-tollgate-c4b-esecuzione.md, sul ramo c4b-avvisi nel worktree .claude/worktrees/c4b2, con la sessione avviata dalla radice del repo. Lanciala dallo stesso computer della parte 1. Prima controlla che la parte 1 sia unita e chiusa su main: fa fede python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 2, che deve dire «lavoro non cominciato» senza «la parte 1 non è ancora unita» né «la chiusura della parte 1 non è finita»; se non è così, dimmelo con una domanda diretta (passo 0 della parte 2 nelle istruzioni). Lo stesso script con 1 è solo un'informazione: un «non finito» sulle condizioni 6.6 o 6.8 per commit arrivati dopo su main non è un blocco. Comincia con lo scan pre-flight che confronta il piano con il codice di main dopo la parte 1 e scrive ogni differenza come Ruling. Scan, revisori e revisione finale su Fable, implementatori e correzioni su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env (nemmeno quello nella radice del repo); usare gh vero, la rete o Telegram vero (solo i finti dei test); rifare la sonda; svuotare la coda dello stato vero. Verso GitHub solo il push di main dalla guardia dopo il merge e la lettura della CI. A ogni fermata scrivi la riga del ledger e fai una domanda diretta con AskUserQuestion, in parole semplici, con il costo e un consiglio; niente merge su main senza il mio OK. Hai finito quando valgono i punti della sezione «Finito quando» del brief per la parte 2, controllati sui file: nell'ultimo messaggio lancia python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 2 dalla radice del repo, senza --senza-rete, e mostrane l'uscita.
```

Leggi questo file per intero, poi `docs/superpowers/plans/2026-11-30-tollgate-c4b-brief-sessione.md`, che è il brief completo: lì ci sono come si capisce quale parte eseguire, l'ordine di lettura, le scelte dell'utente da non riaprire, i punti delicati, cosa dire all'utente all'inizio e lo stato del repo.

## Cosa fare

Esegui **una** parte del piano `docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md` con `superpowers:subagent-driven-development`, seguendo alla lettera `docs/superpowers/plans/2026-11-30-tollgate-c4b-esecuzione.md`:
- **parte 1**: Task 1-8, ramo `c4b-bacheche`, worktree `.claude/worktrees/c4b`, registro poi in `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/`;
- **parte 2**: Task 9-16, solo con la parte 1 unita su `main`, ramo `c4b-avvisi`, worktree `.claude/worktrees/c4b2`, registro poi in `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`;
- sessione avviata dalla radice del repo, una per parte;
- scan pre-flight (per la parte 2 con il confronto del piano con `main` dopo la parte 1), revisori, ri-revisioni e revisione finale su **Fable**; implementatori e ogni correzione su **opus**; **mai sonnet né haiku**;
- regole di cautela nel brief di ogni subagente, al lancio, con le tre righe sulla suite (uscita su file, ciclo `until` in primo piano, commit dopo `exit 0`);
- nessuna sonda (è fatta), nessun Telegram vero, nessuna rete; il valore di un token o di una chiave non si legge, non si stampa e non si scrive mai.

Scrivi nel ledger le righe esatte che le condizioni qui sotto cercano, con queste parole (elenco completo nella sezione «Righe del ledger che il brief corto cerca» delle istruzioni).

**Dove stanno i file** (con `<N>` = 1 o 2, la parte).
- **Ledger, revisione e rapporto del merge.** Il ledger è `progress.md` del workspace, nel worktree della parte: `<worktree>/.superpowers/sdd/<cartella>/progress.md` (una sola cartella sotto `.superpowers/sdd/`). Nella stessa cartella stanno `final-review.md` e `rapporto-merge.md`. Dopo il merge la copia del registro è nella cartella `docs/sdd/…` della parte su `main`, e se il worktree non c'è più lo script legge quella.
- **Piano principale.** `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` su `main`, riga che comincia con `| **C4b`.
- **Memoria.** `plugin-workflow-decisioni.md` nella cartella `memory/` del progetto sotto `~/.claude/projects/`.

## Fermate previste (non sono la fine del lavoro)

A ogni fermata la sessione scrive nel ledger `Fermata aperta: <caso>` (con uno dei sei nomi qui sotto, uguale nella riga di chiusura e senza altre parole: un altro nome per lo script è un errore), manda il messaggio e fa una **domanda diretta** all'utente (`AskUserQuestion`); quando l'utente risponde con un sì, un no o una scelta, scrive `Fermata chiusa: <caso> — <risposta>`. Se l'utente risponde con una domanda, la sessione risponde, ripete la richiesta e la fermata resta aperta. Sono le sei fermate del piano (sezione «Fermate previste»), uguali in tutte e due le parti; domande, strade e consigli si prendono da lì.
- **`ambiente`**: `/tmp` sotto 1 GB libero prima della prima corsa della suite o prima delle tre corse finali.
- **`scelta`**: un task, uno scan pre-flight o la revisione finale tocca una scelta dell'utente o aggiunge una sessione o un merge.
- **`perimetro`**: un'operazione che uscirebbe dalle regole di cautela, o la CI di `main` rossa per un difetto vero dopo il merge.
- **`piano rotto`**: un task non si può fare come è scritto senza cambiare una decisione o una scelta dell'utente, e una `Ruling:` non basta.
- **Prima del merge** (`merge`): il rapporto salvato in `rapporto-merge.md` e mandato all'utente, la riga `Rapporto del merge: consegnato`, poi la domanda. Senza OK non si unisce niente. Con la risposta «Prima voglio vedere una cosa» la fermata resta aperta: nessuna `Fermata chiusa: merge` e nessuna riga `Merge:` finché l'utente non sceglie l'1 o il 3.
- **Dopo il merge** (`worktree`): nel ledger, in quest'ordine e **prima** della copia del registro, `Chiusura di C4b-<N>: consegnata` e `Fermata aperta: worktree`; poi la copia del registro, il push, la CI, i subagenti; per ultima, la domanda sul worktree, e dopo la risposta la copia finale del ledger su `main`.

Le domande, i costi e i consigli sono nella sezione «Quando fermarsi e chiedere» delle istruzioni; il messaggio di ognuna, salvo `merge` e `worktree`, comincia con la riga `Fermata: <caso>`.

## Finito quando

**Ogni condizione si controlla leggendo un file su `main` o nel worktree, mai solo il transcript.** Lo script `docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py` prende la parte come argomento (`1` o `2`), le controlla tutte e stampa la situazione e l'esito di ognuna: **nell'ultimo messaggio della sessione lancialo dalla radice del repo con la parte e incollane l'uscita**. Esce con 0 quando il lavoro della parte è finito, anche «finito per ora» in attesa dell'utente, con 1 altrimenti. Non usa la rete salvo `git ls-remote` verso il repo del progetto, con l'indirizzo costruito dal login di `git config user.name`; non legge token né file vietati e non scrive niente; dei valori vietati dice solo **se** ci sono, mai il valore. **La verifica dell'ultimo messaggio si lancia senza `--senza-rete`**: con quell'opzione la condizione 6.8 non vale e l'esito è «non finito» (serve solo per guardare a metà lavoro).

**Prova a secco.** Lo script prevede **147 situazioni** (70 per la parte 1, 77 per la parte 2: le stesse 70 più sette della sola parte 2) ed è stato **provato a secco su tutte e 147, con 147 esiti attesi su 147**, il 01/12/2026: repo git finti con `main`, un vero `git merge --no-ff` (o in avanti veloce, o `--squash`, o con l'oggetto sbagliato), un worktree vero, ledger, rapporti e revisioni finti, una `HOME` finta con la memoria e un repo nudo al posto di GitHub, in una cartella temporanea fuori dal repo. Per ogni situazione negativa la prova controlla anche che lo script fallisca **solo** sulla condizione voluta, e per ogni situazione positiva che non ci siano righe `[NO]`. Lanciato sul repo vero il 01/12/2026: parte 1 «lavoro non cominciato», parte 2 «lavoro non cominciato (la parte 1 non è ancora unita su main)», tutte e due con uscita 1 e senza errori.

### Le situazioni

Le condizioni dipendono da **una sola** situazione, scelta da ciò che è scritto, in quest'ordine:
1. **Non cominciato** (uscita 1): nessun ledger della parte, né nel worktree né su `main`; oppure più di una cartella sotto `.superpowers/sdd/` del worktree. **Solo parte 2:** anche quando `git log --first-parent main` non ha un commit di merge (due genitori) con l'oggetto che comincia con `tollgate C4b-1:` (un merge della parte 1 in avanti veloce non conta), oppure quando su `main` manca la chiusura della parte 1 (le parole `C4b-1 unita su` nella riga `| **C4b` del piano principale, `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/README.md`, la riga `- C4b-1 eseguito` della memoria): la parte 2 non può cominciare, e se c'è già un suo ledger è un errore.
   **Ogni parte:** una riga di fermata con un caso che non è uno dei sei (`ambiente`, `perimetro`, `piano rotto`, `scelta`, `merge`, `worktree`) dà uscita 1 («caso di fermata non riconosciuto»), qualunque sia il resto.
2. **C, fermata aperta** (uscita 0, finito per ora): il ledger ha `Fermata aperta: <caso>` senza una `Fermata chiusa: <caso>` dopo, con un caso diverso da `merge` e `worktree` (`ambiente`, `scelta`, `perimetro`, `piano rotto`). **Prevale su tutte le altre.** Quando l'utente risponde si riprende.
3. **In corso** (uscita 1): nessuna fermata aperta e nessuna riga `Rapporto del merge: consegnato`.
4. **A, lavoro completo**: c'è la riga `Rapporto del merge: consegnato`. Valgono le condizioni 1-5 qui sotto, e la 6 decide fra:
   - **A, merge in attesa** (uscita 0, finito per ora): `Fermata aperta: merge` senza chiusura e nessuna riga `Merge:`;
   - **A, merge rifiutato** (uscita 0, finito qui): l'ultima riga `Merge:` è `Merge: no dell'utente`;
   - **A, unita su `main`, domanda sul worktree in attesa** (uscita 0, finito per ora): l'ultima riga `Merge:` è `Merge: OK dell'utente`, tutti i passi dopo il merge sono fatti e la fermata `worktree` è aperta, con il worktree ancora presente;
   - **A, unita su `main`, chiusura completa** (uscita 0, finito): come sopra, con la risposta sul worktree e lo stato del worktree e del ramo che le corrisponde.

### Situazione A: le condizioni

Con `<N>` = 1 o 2, i task della parte (1-8 o 9-16), `R` la cartella del registro della parte su `main` (`docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/` o `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`).

1. **Scan pre-flight.** Il ledger ha una riga che comincia con `Scan pre-flight: chiuso su main <sha>`, **prima** di ogni riga `Task N: complete` della parte; lo SHA esiste. **Parte 2:** il commit del merge della parte 1 è un antenato di quello SHA (o è lui): lo scan ha guardato il codice di `main` dopo la parte 1.
2. **Task.** Il ledger ha, per ciascuno dei task della parte, una riga che comincia con `Task N: complete`.
3. **Revisione e suite.** Il ledger ha una riga che comincia con `Revisione finale (Fable):` e, dopo, una che comincia con `Revisione finale chiusa: 0 critical, 0 important aperti`; e le tre righe che cominciano con `Suite finale corsa 1: verde su python3.11 e python3`, `Suite finale corsa 2: verde su python3.11 e python3`, `Suite finale corsa 3: verde su python3.11 e python3`.
4. **Rapporto del merge.** `rapporto-merge.md` del workspace (o, se il worktree non c'è più, la sua copia in `R`):
   - **parte 1**: ha le sezioni `## Commit e test`, `## Le bacheche`, `## Il token delle bacheche`, `## La prima volta su GitHub vero`, `## Decisioni prese durante il lavoro`, `## Rilievi minori rinviati`, `## Cosa cambia nei progetti`; la sezione «Il token delle bacheche» dice `accesso pieno`; la sezione «La prima volta su GitHub vero» dice `enabled = false` e `ramo predefinito` oppure `ramo principale` (il piano usa le due forme: decisione 19 e «Cosa prepara l'utente»);
   - **parte 2**: ha le sezioni `## Commit e test`, `## Gli avvisi`, `## Telegram: cosa prepari tu`, `## La macchina e l'allineamento`, `## Decisioni prese durante il lavoro`, `## Rilievi minori rinviati`, `## Cosa cambia nei progetti`; la sezione «Telegram: cosa prepari tu» dice `board telegram set` e `non incollare mai` (la frase del piano) oppure `mai incollare`, maiuscole o no;
   - in «Decisioni prese durante il lavoro» ha **un elemento di elenco (`- `) per ogni** riga `Ruling:` del ledger scritta **prima** della riga `Rapporto del merge: consegnato` (le decisioni dopo il rapporto sono righe `Nota:` e non contano);
   - in «Rilievi minori rinviati» ha **un elemento di elenco per ogni** riga della tabella di triage di `final-review.md` la cui **ultima cella** comincia con `rinviato`, maiuscole o no (e «Nessuno.» se non ce ne sono);
   - finisce con la riga «Posso unire su `main`?».
5. **Righe del rapporto.** Il ledger ha `Rapporto del merge: consegnato`.
6. **Dopo il rapporto**, vale l'ultima riga che comincia con `Merge:`:
   - nessuna riga `Merge:` e `Fermata aperta: merge` senza chiusura: finito per ora;
   - `Merge: no dell'utente`: finito qui;
   - un'altra riga `Merge:` che non è `Merge: OK dell'utente`: non finito;
   - `Merge: OK dell'utente`, e valgono **tutti** i passi dopo il merge, uno per uno:
     1. **Merge.** `git log --first-parent main` ha un commit con l'oggetto che comincia con `tollgate C4b-<N>:`; il più vecchio di questi è il commit del merge (da qui `M`). `M` è un commit di merge (due genitori: `git merge --no-ff`) con l'oggetto fissato nella tabella «Le due parti» del piano: parte 1 `tollgate C4b-1: le bacheche (bacheca principale e di progetto, token con project e repo)`, parte 2 `tollgate C4b-2: avvisi, Telegram e allineamento (assegnazione, notifica dopo 2 minuti, macchina del lavoro)`. **Parte 2:** il merge della parte 1 è un antenato di `M`. Un merge in avanti veloce porta i commit dei task nella storia `--first-parent` (il più vecchio non è un merge) e un `--squash` dà un genitore solo: in tutti e due i casi la condizione non vale.
     2. **Stato nel piano principale.** Il piano principale su `main` ha le parole `C4b-<N> unita su` nella riga che comincia con `| **C4b`.
     3. **Memoria.** `plugin-workflow-decisioni.md` della memoria ha una riga che comincia con `- C4b-<N> eseguito`.
     4. **Chiusura.** Il ledger ha `Chiusura di C4b-<N>: consegnata` e, dopo di essa, `Fermata aperta: worktree`.
     5. **Registro.** `R/README.md` è su `main`; `R` su `main` non contiene pacchetti `.diff` né log della suite (`suite-*.log`); nessun file di `R` su `main` contiene il login dell'account (da `git config user.name`, maiuscole o no), il nome del repo di prova, un percorso della cartella personale (`/home` seguito dal nome utente), il nome utente della macchina o il nome della macchina come parola, una forma di token di GitHub (`gh` seguito da una lettera tra `p`, `o`, `u`, `s`, `r`, un trattino basso e almeno 20 lettere, cifre o trattini bassi; oppure il prefisso dei token a grana fine di GitHub) o una forma di chiave di un bot di Telegram (almeno 5 cifre, due punti, almeno 30 tra lettere, cifre, `_` e `-`). I segnaposto dell'anonimizzazione (`USER` al posto del nome utente nei percorsi, `OWNER`, `REPO-DI-PROVA`) sono ammessi.
     6. **CI verde sull'ultimo commit di `main`.** L'ultima riga del ledger che comincia con `CI di main: verde su ` dà uno SHA che esiste; `M` è un suo antenato (o è lui); lui è un antenato di `main` (o è `main`); e i commit dopo di lui su `main` toccano **solo** file sotto `R` (al più la copia finale del ledger). Una riga `CI di main: verde su <M>` da sola non basta, perché dopo `M` ci sono i commit del piano principale e del registro.
     7. **Subagenti.** Il ledger ha, dopo `Chiusura di C4b-<N>: consegnata`, una riga che comincia con `Subagenti: nessuno in corso`.
     8. **GitHub allineato** (solo senza `--senza-rete`). `git ls-remote` del repo del progetto (indirizzo costruito da `git config user.name`) dà per `main` lo stesso SHA di `git rev-parse main`.
     9. **Worktree**, una di queste:
        - il ledger del worktree ha `Fermata aperta: worktree` senza chiusura e il worktree c'è ancora: finito per ora;
        - il ledger ha `Fermata chiusa: worktree — tieni tutto` e `git worktree list` mostra ancora il worktree della parte;
        - il ledger ha `Fermata chiusa: worktree — rimuovi solo il worktree`, `git worktree list` non lo mostra più e il ramo della parte esiste ancora;
        - il ledger ha `Fermata chiusa: worktree — rimuovi worktree e ramo`, `git worktree list` non lo mostra più e il ramo della parte non esiste più.
        Se il worktree non c'è più, lo script legge la copia del ledger in `R` su `main`, che deve avere la riga `Fermata chiusa: worktree — <risposta>` (la copia finale del ledger, passo 5.10 delle istruzioni); una copia con la sola `Fermata aperta: worktree` e il worktree assente non basta. **Se il worktree c'è ancora** (risposta «tieni tutto», o una rimozione non fatta), lo script vuole in più che la copia del ledger in `R` su `main` abbia la stessa riga `Fermata chiusa: worktree — <risposta>`: la copia finale del ledger si fa con ogni risposta. Lo script vuole anche `--utente` e `--host` non vuoti (con i valori predefiniti lo sono), sennò la condizione 5 non si può controllare.

### Le situazioni della prova a secco

Per ciascuna parte (70 situazioni ciascuna), con l'uscita attesa:
- non cominciato (1); due workspace (1); in corso (1);
- fermata aperta `ambiente`, `scelta`, `perimetro` (0 ciascuna); fermata aperta e poi chiusa, anche con i separatori ` - ` e ` – ` (1, in corso: tre situazioni); C che prevale su A con `piano rotto` aperta dopo la chiusura completa (0);
- merge in attesa (0); manca un `Task N: complete` (1); manca lo scan (1); scan dopo il primo task (1); scan con uno SHA inesistente (1); manca la revisione finale chiusa (1); manca la corsa finale 2 (1);
- rapporto senza una sezione propria della parte, due casi (1 ciascuno); senza le parole chieste (1); una `Ruling:` in più prima del rapporto (1); `Ruling:` e `Nota:` dopo il rapporto (0); zero rinviati con «Nessuno.» (0) e senza (1); rapporto senza la domanda finale (1);
- `Merge: no` (0); `Merge: OK` poi `no` (0); `Merge: no` poi `OK` con tutto fatto (0); riga `Merge:` non riconosciuta (1);
- chiusura completa con ciascuna delle tre risposte sul worktree (0 ciascuna); domanda sul worktree in attesa (0);
- CI solo sul merge (1); CI su un commit più vecchio del merge (1); CI su uno SHA inesistente (1); nessuna riga CI (1);
- subagenti non fermati (1); `Subagenti: nessuno in corso` solo prima della chiusura (1); manca la riga della memoria (1); manca «unita su» nel piano principale (1);
- merge in avanti veloce, con `--squash`, con un oggetto diverso (1 ciascuno);
- chiusura senza la fermata `worktree` dopo, o con la fermata prima (1 ciascuno); manca il README del registro (1);
- registro con il login, con il nome del repo di prova, con una forma di token di GitHub, con una forma di chiave di Telegram, con un percorso della cartella personale, con il nome utente, con il nome della macchina, con un log della suite, con un `.diff` (1 ciascuno, nove situazioni);
- «rimuovi worktree e ramo» con il ramo rimasto (1); «rimuovi solo il worktree» con il worktree rimasto (1); worktree tolto senza la copia finale del ledger (1);
- remoto diverso da `main` (1); verifica finale con `--senza-rete` (1);
- fermata con un caso fuori dai sei (1); fermata `merge` chiusa con «Prima voglio vedere una cosa» e nessuna riga `Merge:` (1); `final-review.md` assente (1); rapporto scritto con le parole del piano («ramo principale», «Non incollare mai») (0);
- risposta sul worktree fuori dalle tre (1); domanda sul worktree aperta con il worktree già tolto (1); «tieni tutto» senza la copia finale del ledger su `main` (1); `--utente` vuoto (1); `--host` vuoto (1).

Solo per la parte 2 (sette situazioni in più): parte 1 non unita e nessun ledger (1); parte 1 non unita con un ledger della parte 2 (1); scan su un `main` che non contiene il merge della parte 1 (1); parte 1 unita in avanti veloce (1); parte 1 unita senza la chiusura su `main`, senza e con un ledger della parte 2 (1 ciascuno); dopo il merge della parte 2 la riga del piano principale ha perso «C4b-1 unita su» (1).

**Dopo la chiusura della parte 1** lo script con `1` torna «non finito» sulle condizioni 6.6 o 6.8 appena su `main` arriva un altro commit (di soli documenti, o della parte 2): è atteso, e per cominciare la parte 2 fa fede lo script con `2`. **Nella riga `| **C4b` del piano principale** le parole «C4b-1 unita su» restano anche dopo la parte 2: lo script con `2` le vuole sempre.

Lo script della prova a secco sta nella cartella temporanea della sessione che ha scritto questi documenti e non entra nel repo; si rifà con le stesse situazioni a partire da questo elenco, con le opzioni `--repo`, `--home`, `--remote` (un repo nudo locale), `--senza-rete`, `--utente` e `--host` dello script.
