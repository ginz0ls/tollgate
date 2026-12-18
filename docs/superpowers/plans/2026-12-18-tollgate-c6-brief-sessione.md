# Brief per le sessioni che eseguono C6

Ogni sessione parte con il contesto pulito, e qui trova quello che le serve per eseguire la sua parte di C6 senza riscoprire niente. Leggi questo file per intero prima di fare qualsiasi altra cosa.

## Cosa fare

C6 è **in due parti**, scelta dell'utente del 18/12/2026. Ognuna ha la sua sessione, il suo ramo e il suo merge:
- **C6a** (Task 1-9): ramo `c6a-storia`, worktree `.claude/worktrees/c6a`;
- **C6b** (Task 10-13): ramo `c6b-prova`, worktree `.claude/worktrees/c6b`. Comincia solo dopo il merge di C6a.

Esegui il piano `docs/superpowers/plans/2026-12-18-tollgate-c6-storia-prova-chiusura.md` con `superpowers:subagent-driven-development`, seguendo **alla lettera** `docs/superpowers/plans/2026-12-18-tollgate-c6-esecuzione.md`. La sessione si avvia dalla radice del repo. I task, con file, firme e test, stanno **nel piano**.

**C6a consegna:**
- il comando `tollgate board history`. Senza opzioni mostra l'anteprima; con `--apply` mette in coda le schede dei lavori già fatti, lette da tre fonti: le PR unite con il blocco di tollgate, i registri `docs/sdd/` e i commit `merge <ramo>: …`. Si ripete senza doppioni e non inventa niente;
- le chiavi della coda con `slot` per le bozze, i titoli senza i caratteri di direzione, i colori chiusi in `fakegh`;
- le correzioni delle fette: il costo per hook, il piano guasto con `board slices rebuild`, la fetta vecchia dopo una nuova approvazione, `adopt`, `start` e `advance`;
- `tool_name` letto solo al primo livello, il notificatore con una voce illeggibile, la pagina delle bacheche;
- il gate che confronta anche il repo della madre, e la versione 0.5.0;
- i profili `c6` e `c6-flusso` della guardia, lo script della prova `spikes/c6/prova.py` e i materiali del repo di prova in `spikes/c6/`;
- la revisione 43 della spec.

**C6b consegna:**
- la prova vera su un repo di prova privato creato dal controller, con:
  - tre lavori veri: piccolo, medio, e grande con tre fette e l'audit a lenti;
  - una caduta finta di GitHub;
  - un'issue chiusa a mano;
  - una domanda dal vivo con l'utente;
  - il recupero della storia, ripetuto senza doppioni;
  - la pulizia;
- il rapporto in `docs/verifiche/`;
- il recupero della storia di tollgate stesso, con il sì dell'utente;
- la chiusura di C: spec alla revisione 44, progetto e piano principale con lo stato finale, «Dopo C» come elenco unico.

## Il lavoro è finito quando

- lo scan pre-flight è chiuso prima del primo task, con ogni conflitto scritto come `Ruling:`. In C6b lo scan è la riga dopo i controlli del Task 10;
- i task della parte sono `complete` nel ledger, ognuno con la revisione pulita;
- **solo C6b:**
  - la prova ha una riga `Prova: …` per ogni passo;
  - c'è la riga `Esito della prova: …` uguale al rapporto;
  - la storia di tollgate è fatta, oppure rinviata dall'utente;
  - oppure l'utente ha chiuso la prova non riuscita con «chiudi senza»;
- la revisione finale (Fable) è chiusa, con i rilievi `critical` e `important` corretti e ri-revisionati;
- la suite è verde tre volte in C6a; in C6b una volta, oppure tre se C6b ha cambiato codice;
- il rapporto del merge è salvato e consegnato, e la riga `Presenze prima del merge: …` precede la domanda;
- **dopo il merge**, che si fa solo con l'OK dell'utente, sono fatti tutti i passi del punto 5 di «Chiusura»: push, CI, stato nel piano principale, memoria, trascrizioni, rapporto di chiusura, registro anonimizzato, push, CI, subagenti fermati, domanda sul worktree, copia finale del ledger;
- oppure la parte è «finita per ora», in attesa dell'utente o a una fermata, o l'utente ha detto no al merge;
- nell'ultimo messaggio hai lanciato dalla radice `python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a` (o `b`), senza `--senza-rete`, e ne hai incollato l'uscita.

**Il merge su `main` non si fa senza l'OK dell'utente.** Con l'OK è uno solo, `git merge --no-ff <ramo>`, con l'oggetto della tabella in testa alle istruzioni.

**Le condizioni esatte stanno nel brief corto** `docs/superpowers/plans/2026-12-18-tollgate-c6-brief-goal.md`, e lo script le controlla tutte sui file.

## Cosa dire all'utente all'inizio

Nel primo messaggio, in parole semplici e in poche righe.

**In C6a:**
- **cosa fa:** tollgate impara a portare sulle bacheche di GitHub i lavori già fatti, leggendo i registri e la storia del repo, senza inventare niente e senza creare issue. Nella stessa parte si sistemano alcuni difetti piccoli rimasti da C4 e C5;
- **quando lo chiameremo:** solo prima dell'unione (`merge`) e alla fine per la copia di lavoro (`worktree`), più i casi rari dell'elenco delle istruzioni;
- **il costo:** nessuna spesa in denaro. Consumo della quota dell'abbonamento: circa 25-35 subagenti; niente GitHub vero oltre all'invio di `main`;
- **la durata:** circa 10-14 corse della suite (ognuna da 1 a 2,5 ore), 3-4 giorni di calendario. Le **tre corse finali** costano da 3 a 5 ore: il lavoro sembra fermo, ma sta provando tutto tre volte;
- **cosa deve preparare:** niente.

**In C6b:**
- **cosa fa:** la prova dal vivo di tutto C su un repo di prova privato, poi le bacheche con la storia di tollgate, poi la chiusura di C;
- **quando lo chiameremo:**
  - prima di creare il repo (`github repo`);
  - prima dei lavori di prova (`github lavori`);
  - a metà, per 5 minuti di prova a mano (`domanda dal vivo`);
  - per guardare la bacheca;
  - prima della storia di tollgate (`github storia tollgate`);
  - prima della pulizia (`github pulizia`);
  - prima dell'unione e per la copia di lavoro;
  - nei casi rari dell'elenco (token, stato non vuoto, prova non riuscita, repo sparito);
- **il costo:** nessuna spesa in denaro. Quota dell'abbonamento: da 55 a 85 dollari equivalenti per la prova (con l'audit a lenti, sua scelta), nessun addebito; la stima è incerta. GitHub: gratis, i minuti di Actions rientrano nella quota del piano gratuito;
- **la durata:** circa 1-2 giorni, più il tempo delle sue risposte;
- **cosa deve preparare:** che il token delle bacheche ci sia (la sessione lo controlla da sola, senza leggerlo). Telegram è facoltativo: se è attivo, nella prova a mano riceverà un avviso.

## Da leggere, in quest'ordine

1. `docs/superpowers/plans/2026-12-18-tollgate-c6-esecuzione.md`: le istruzioni.
2. Il piano di C6, per intero.
3. Il progetto di C, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`: sezioni 7, 8, 9, 13, con le scelte del 18/12/2026.
4. Il piano principale di C: sezioni 1, 2 (riga C6), 3 (righe verso C6), 5, 7 (decisione 12) e 8.
5. La spec del nucleo (revisione 42): 1.2, 5, 6, 9.1-9.2, 12, 18, 20.
6. Le pagine d'uso: `docs/uso/bacheche.md`, `gestionale.md`, `limiti.md`, `installazione.md`.
7. I registri di C5 e C3 (`README.md`, `progress.md`, `cautele.md`, `rapporto-merge.md`). Per C6b anche `docs/verifiche/2026-11-30-c4b-sonda.md` e `docs/verifiche/2026-12-15-c3-prova-flusso.md`.
8. Il codice che il piano cita nei «Fatti verificati».
9. La memoria del progetto: `plugin-workflow-decisioni.md` (le righe di C e «- Piano C6 scritto»), `feedback-modelli-fable-opus.md`, `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.

## Come abbiamo lavorato (non cambiarlo)

- **L'ordine di autorità** è progetto di C, poi spec, poi piano; per i nomi vale il codice reale. I conflitti si risolvono con una `Ruling:` che dice il costo.
- **Brief e report su file.** Il dispatch contiene il percorso del brief, le voci di `carry.md` del task, le regole di cautela e le tre righe sulla suite.
- **Modelli:** chi cerca i difetti su Fable, chi scrive o corregge su opus, mai sonnet né haiku (scelta dell'utente del 22/11/2026, da non riproporre).
- **Minori** nel ledger come `Task N: minor (deferred): …`.
- **Commit dopo ogni task**, con `Co-Authored-By` e il prefisso della parte. Mai amend, `--no-verify`, `git stash`, `reset --hard` o push forzato.
- **Lingua e tono:** risposte brevi, in parole semplici, con il costo (gratis, quota dell'abbonamento, spesa vera) e il consiglio. **L'utente non è del mestiere:** ogni passo glielo dici uno per uno. `si` vale come `sì`.
- **Miglioramenti utili, compatibili e a basso costo** si fanno senza chiedere.

## Scelte dell'utente, da non riaprire

- **C6 in due parti** (18/12/2026).
- **La prova vera automatica** (18/12/2026): i lavori li fa girare il controller con `claude -p`. L'utente fa la prova a mano della domanda e guarda le bacheche.
- **Il repo di prova lo crea il controller** («lo crei tu, non io», 18/12/2026): privato, nuovo, vuoto.
- **Il gate nel repo di prova** (18/12/2026).
- **Con l'audit a lenti** sul lavoro grande (18/12/2026).
- **Lo stato vero di tollgate** per la prova (18/12/2026).
- **La storia di tollgate alla fine**, con il suo sì (18/12/2026), senza issue nuove sul repo pubblico.
- **Niente GitHub vero nei test; niente di delicato su GitHub**, nemmeno dal recupero.
- **Il valore di un token, della chiave del bot o della chat non si legge mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun `.env`.
- **I profili e le regole approvati non si toccano.**
- Il repo è pubblico: `REPO-DI-PROVA` e `OWNER` nei file. Non si tocca `docs/trascrizione edo aws workflow.md`.

## Punti delicati

- **Doppioni:** la chiave della bozza porta lo `slot` (decisione 6), e una seconda corsa dà tutto `kept`. Il test che lo prova è il primo della Review Focus.
- **Il recupero non scrive lo stato locale:** nessuna riga `work_items` e un solo evento `history_run` senza lavoro (decisione 9).
- **I canarini:** `history.py` non importa `ghqueue`, e le scritture passano da `boards` (decisione 2).
- **Il gate cambia** (decisione 13): nei repo arriva solo con `init --update` 0.5.0.
- **Lo stato vero in C6b:** se non è vuoto, ci si ferma. Il controller non legge mai i file dello stato, solo i comandi dell'eccezione 7.
- **La guardia `c6`:** un rifiuto non si aggira, si chiede.
- **«GitHub giù»** è un file interruttore che fa uscire il `gh` della prova con 1 e senza testo. Si accende solo a lavoro avviato.
- **I passi dell'utente** (Task 12, passo 7): il controller gli dà le righe esatte e aspetta «fatto».

## Stato al momento di questo brief (18/12/2026)

- **`main`** contiene il nucleo, B, C1, C2, C4a, C4b, C5 e C3 (unita il 18/12/2026, `4afacf7`), e il piano di C6 con i suoi documenti. La spec del nucleo è alla revisione 42, il plugin alla 0.4.0.
- **Suite:** 5498 test verdi dopo C3.
- **Il repo locale non ha un remoto:** il push di `main` va al repo pubblico del progetto, con l'indirizzo costruito da `git config user.name` e dopo `gitcheck` con `P4_PROFILE=p5`.
- **Il plugin non è installato** nella cache di Claude Code: le prove usano `--plugin-dir`, e l'installazione da marketplace locale è un passo dell'utente alla fine (Task 13).
- **Sulla macchina:** nessun worktree aperto per C6.

## Costo e tempi

- **Nessuna spesa in denaro.**
- **C6a:** circa 25-35 subagenti, 10-14 corse della suite, 3-4 giorni di calendario.
- **C6b:** la prova da 55 a 85 USD equivalenti di quota, circa 10-15 subagenti, 1-2 giorni più le risposte dell'utente.
- **Sessioni:** due, una per parte.
