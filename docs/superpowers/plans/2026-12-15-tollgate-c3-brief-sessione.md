# Brief per la sessione che esegue C3

Questa sessione parte con il contesto pulito. Qui c'è quello che serve per eseguire C3 senza riscoprire niente. Leggi questo file per intero prima di fare qualsiasi altra cosa.

## Cosa fare

Esegui il piano `docs/superpowers/plans/2026-12-15-tollgate-c3-profilo-ci.md` con `superpowers:subagent-driven-development`, seguendo **alla lettera** `docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md`, sul ramo `c3-profilo-ci` nel worktree `.claude/worktrees/c3`, con la sessione avviata dalla radice del repo. C3 è **una sola parte**: Task 1-10, un merge, con **una fermata prevista a metà** (Task 6) per l'approvazione delle regole da parte dell'utente. I task, con file, firme e test, stanno **nel piano**: leggili lì.

In breve, C3 consegna:
- il profilo `ci`: i workflow di GitHub Actions (`.github/workflows/`), le azioni scritte nel progetto (`.github/actions/`), `.gitlab-ci.yml` e gli script sotto `scripts/ci/`, al livello minimo L2;
- le regole `rules-ci`, scritte da fonti verificate e approvate dall'utente, con la pagina `docs/profili/ci.md`;
- gli agenti `implementer-ci` (opus) e `reviewer-ci` (Fable), e lo specialista finale `final-security` che riceve anche `rules-ci`;
- una forma nuova dei pattern dei frammenti (`root_path`) e la chiave `[detect] allow_prefixes`, l'eccezione per `ci` ai prefissi che `init` scarta;
- i file di tollgate mai proposti in un profilo verticale, con le loro negazioni nei blocchi proposti: il PR di `/tollgate:init --update` non accende `ci`;
- i comandi che fanno partire o cambiano la CI con le credenziali dell'utente (`gh run rerun`, `gh workflow enable`, `gh variable set`, `glab` e simili) chiedono il permesso, come già `gh workflow run`;
- la deroga `ci` di test-guard anche per `.github/actions/**` (scelta dell'utente del 15/12/2026), la versione 0.4.0;
- una prova reale di un lavoro L2 su un workflow fino alla revisione finale (scelta dell'utente del 15/12/2026);
- la revisione 42 della spec, il catalogo, lo stato nel progetto e nel piano principale.

## Il lavoro è finito quando

- lo scan pre-flight è chiuso prima del Task 1, con ogni conflitto scritto come `Ruling:`;
- i Task 1-5 sono `complete` nel ledger, ognuno con la revisione pulita;
- la fermata `regole` è chiusa con la risposta dell'utente, e il ledger ha **una** delle due righe: `Regole approvate: <data> — <n> regole, <n> bloccanti` (e allora anche i Task 6-10 sono `complete`, con la riga `Prova: …` per ogni passo della prova reale), oppure `Task 6: rinviato dall'utente` (e allora la variante del rinvio: ramo `c3-parziale` con i Task 1-3 e `Task 10 ridotto: complete`);
- la revisione finale (Fable) è chiusa, con i rilievi `critical` e `important` corretti e ri-revisionati;
- la suite è verde tre volte su `python3.11` e `python3`, con `PYTHONWARNINGS=error::ResourceWarning`;
- il rapporto prima del merge è salvato in `W/rapporto-merge.md` e consegnato all'utente nella forma del punto 4 di «Chiusura» delle istruzioni, e prima della domanda di merge il ledger ha la riga `Presenze prima del merge: …`;
- **dopo il merge** (solo con l'OK dell'utente) tutti i passi del punto 5 di «Chiusura» sono fatti, uno per uno: push, CI verde, stato nel piano principale («C3 unita su» o «C3 unita in parte su»), riga `- C3 eseguito` o `- C3 parziale` nella memoria, trascrizioni, rapporto «Chiusura di C3» con i passi per l'utente, copia del registro in `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/` anonimizzata e con login e forme di chiave mascherati, un solo push dei documenti, di nuovo la CI verde sull'ultimo commit, subagenti fermati, domanda diretta sul worktree e copia finale del ledger;
- oppure il lavoro è «finito per ora» in una delle situazioni del brief corto (la fermata `regole` o un'altra fermata aperta, il merge o il worktree in attesa della risposta), o l'utente ha detto no al merge;
- nell'ultimo messaggio hai lanciato `python3 -B docs/superpowers/plans/2026-12-15-tollgate-c3-verifica-fine.py` dalla radice del repo, senza `--senza-rete`, e ne hai incollato l'uscita.

**Il merge su `main` non si fa senza l'OK dell'utente.** Con l'OK è uno solo: `git merge --no-ff c3-profilo-ci` (o `c3-parziale` nella variante del rinvio) con l'oggetto della tabella in testa alle istruzioni (mai in avanti veloce né `--squash`).

**Le condizioni esatte stanno nel brief corto** `docs/superpowers/plans/2026-12-15-tollgate-c3-brief-goal.md`, sezione «Finito quando», e lo script di verifica le controlla tutte **sui file**. Ogni fermata si scrive nel ledger (`Fermata aperta: <caso>`, poi `Fermata chiusa: <caso> — <risposta>`) e si accompagna a una **domanda diretta** con `AskUserQuestion`.

## Cosa dire all'utente all'inizio

Nel primo messaggio, in parole semplici e in poche righe:
- **cosa fa C3**: tollgate impara a riconoscere i file che fanno girare i controlli automatici del progetto (i workflow di GitHub e simili) e li affida ad agenti con regole apposta, scritte da fonti verificate; un lavoro su quei file passa dal livello più attento (L2), con la revisione finale del revisore della sicurezza;
- **quando lo chiameremo**: a metà lavoro, per approvare le regole. Vedrà la pagina in breve (quante regole, quali bloccano, quali si sovrappongono a regole già approvate, cosa resta da decidere) e potrà approvare, correggere una regola, toglierne una o rinviare;
- **il costo**: nessuna spesa in denaro. **Quota dell'abbonamento** per i subagenti (opus chi scrive, Fable chi controlla) e per la prova reale con Claude su un progetto finto (circa 15-20 dollari equivalenti, nessun addebito: in C2 la prova completa valeva 19,55); niente GitHub vero oltre all'invio di `main` dopo l'unione;
- **la durata**: circa 30-40 subagenti, 12-16 corse della suite, **3-4 giorni di calendario** più il tempo della sua risposta sulle regole. Una corsa della suite dura da 40 minuti a 1,5 ore; le **tre corse finali** costano da due a quattro ore in tutto: il lavoro sembra fermo, ma sta provando tutto tre volte;
- **dove ci si fermerà a chiedere**: per le regole (`regole`), prima dell'unione su `main` (`merge`) e alla fine per la copia di lavoro (`worktree`), sempre; e solo se serve per una fonte che manca (`fonti`), per una precedenza che tocca un profilo approvato (`precedenza diversa dal piano`), per la prova reale (`prova`, `revisione finale della prova`), per il disco temporaneo pieno (`ambiente`), per una scelta che tocca una sua decisione (`scelta`), per una prova rossa dopo l'unione (`perimetro`) o per un piano che non si può eseguire (`piano rotto`);
- **cosa deve preparare**: per l'esecuzione niente. Dopo l'unione e l'aggiornamento del plugin: in ogni repo con tollgate, `/tollgate:init --update` e l'unione della PR che prepara.

## Da leggere, in quest'ordine

1. `docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md`: le istruzioni.
2. Il piano di C3, per intero: «Fatti verificati» (con le licenze e «Da verificare prima del codice»), «Global Constraints», «Modelli per ogni lavoro», «Decisioni di questo piano» (1-19, con la tabella K della decisione 5), «Review Focus», «Mappa dei file», i Task 1-10, «Copertura», «Revisione del piano».
3. Il progetto di C, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`: sezione 11 per intero; poi 2, 12 e 14.
4. Il piano principale di C, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`: sezioni 1, 2 (riga C3), 3 (riga «C2 → C3»), 6, 7 e 8.
5. Il catalogo `docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md` (righe `ci` e `rules-ci`, nota 1 della sezione 5) e la spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (revisione 41): 6.3, 8.2, 8.3, 8.7, 9.2, 10, 11.4.
6. Il registro di C2 `docs/sdd/2026-11-22-tollgate-c2-profilo-security/` (come si sono fatte fonti, pagina, approvazione e prova) e il registro di C5 `docs/sdd/2026-12-10-tollgate-c5-fette/` (`cautele.md`, `preflight-brief.md`, `final-review-brief.md`, `rapporto-merge.md`: metodo e chiusura).
7. Il modello del profilo: `skills/rules-security/SKILL.md`, `docs/profili/security.md`, `docs/profili/verifiche/security-fonti.md`, `templates/profiles/security.toml`, `agents/*-security.md`, `tests/test_rules_security.py`, `SecurityPrecedenceTest` in `tests/test_init.py`, il caso `security` di `spikes/run-b1-flow.sh`, `docs/verifiche/2026-11-22-c2-prova-flusso.md`.
8. Il codice che il piano cita nei «Fatti verificati» (con file e riga) e nella «Mappa dei file»: i nomi del piano valgono solo se il codice li conferma (regola 1 del piano principale).
9. La memoria del progetto: `plugin-workflow-decisioni.md` (voci di C, le righe «- C2 eseguito», «- C5 eseguito» e «- Piano C3 scritto»), `feedback-modelli-fable-opus.md`, `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.

## Come abbiamo lavorato (non cambiarlo)

- **Il progetto di C è l'autorità, poi la spec, poi il piano; per i nomi vale il codice reale.** I conflitti si decidono con una `Ruling: <cosa> — <perché> — <costo se sbagliata>` e si va avanti.
- **Scan pre-flight prima del primo task**, con le ruling e `carry.md` aggiornati prima di lanciare i task che ne dipendono; lo scan rifà la sonda della tabella K.
- **Brief e report su file.** Il dispatch contiene il percorso del brief, **tutte** le voci di `carry.md` che nominano il task, le regole di cautela e le tre righe sulla suite. Mai la storia della sessione. Ogni subagente di sola lettura scrive la sua uscita su un file del workspace.
- **Regole di cautela nel brief di ogni subagente, al lancio.** Le eccezioni del controller non vanno mai a un subagente.
- **Modelli:** chi cerca i difetti su Fable, chi scrive o corregge su opus, **mai sonnet né haiku** (scelta dell'utente del 22/11/2026, detta con forza: non riproporla e non chiederla di nuovo). Il testo delle regole, della pagina e delle sezioni «Area `ci`» lo scrive Fable (giudizio).
- **Le regole nascono come in C2**: bozza con una fonte per regola, verifica delle fonti da un agente in sola lettura su Fable, pagina semplice, approvazione dell'utente. Senza approvazione il profilo non si propone.
- **Minori nel ledger** come `Task N: minor (deferred): …`; il triage lo fa la revisione finale.
- **Commit dopo ogni task** con `Co-Authored-By`, oggetto che comincia con `tollgate C3:`. Mai amend, mai `--no-verify`, mai `__pycache__`. I file nuovi in git prima della suite.
- **Correzioni raccolte, una corsa sola**: una corsa della suite costa da 40 minuti a 1,5 ore.
- **Lingua e tono.** Testi in italiano, identificatori in inglese. Risposte all'utente brevi e in parole semplici: cosa è successo, cosa costa (gratis, consumo dell'abbonamento o spesa vera), cosa consigli. Niente gergo nelle domande. **L'utente non è del mestiere:** quello che deve fare glielo dici passo per passo, e se non sa fare una cosa lo guidi o la fai tu entro le regole, senza ripetere la domanda. Una conferma `si` vale come `sì`.
- **Non chiedere all'utente scelte tra miglioramenti utili, compatibili e a basso costo: falli.** Chiedi solo per compromessi veri o per i casi delle istruzioni.

## Scelte dell'utente, da non riaprire

- **`ci` è una fetta sua, C3, dopo C2, costruita come `security`**: Fable dove serve giudizio (verifica delle fonti, scrittura delle regole, revisione del piano, revisione finale), stessa approvazione dell'utente.
- **Il profilo è quello del catalogo** (percorsi, L2, specialista finale `final-security`); C3 aggiunge `.github/actions/**` con il motivo (decisione 1), che la pagina porta all'utente.
- **Le regole nascono come B2-B7 e C2**; senza approvazione il profilo non si propone.
- **I profili approvati non si toccano**; le sovrapposizioni si dicono nella pagina e le decide l'utente all'approvazione.
- **Modelli (22/11/2026)**: chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku; `reviewer-ci` su `fable`, `implementer-ci` su `opus`.
- **Sicurezza fin dal progetto in ogni lavoro**: gli agenti di `ci` hanno la stessa sezione dei generici.
- **Prova reale completa (15/12/2026)**: un lavoro L2 su un workflow fino alla revisione finale con `final-security`, fatta dal controller con `claude -p`. Le prove dal vivo su GitHub vero l'utente le fa alla fine, con C6.
- **La deroga `ci` copre anche `.github/actions/**` (15/12/2026).**
- **Il valore di un token, della chiave del bot o della chat non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun `.env`, nemmeno quello nella radice di questo repo.
- Il repo è pubblico: fatti con parole proprie, mai testo intero delle fonti; niente nomi di progetti privati, nome utente, host, login, id o token nei file. Non si tocca `docs/trascrizione edo aws workflow.md`.

## Punti delicati di C3

- **I file di tollgate fuori dalle proposte** (decisione 4). `init` non propone mai un profilo a partire da un file di tollgate e aggiunge le negazioni (`!.github/workflows/tollgate-*.yml`, `!.github/actions/tollgate-*/**`) ai blocchi proposti, anche nelle righe di deriva; il runtime (`profiles`) non cambia, perché il controllo del livello gira solo per le PR di lavoro e il PR di aggiornamento sta sul ramo `tollgate-config/*`. I test del Task 2 e i casi K2, K3, K6, K19, K36-K39 lo provano; un blocco scritto a mano senza negazione porta i file di tollgate a `ci` a runtime (K36, K37), senza effetto perché `ci` non ha comandi.
- **Una forma di pattern nuova** (decisione 2) e una chiave nuova (decisione 3): gli altri sei frammenti non devono vedere `.github/workflows/` né `.github/actions/`; le tabelle P, Q e S cambiano solo nelle righe che la decisione 5 elenca.
- **Gli id di un profilo spento contano come bloccanti** (`verdicts.is_blocking`): per questo `reviewer-ci` non precarica `rules-security` e la sezione «Area `ci`» di `final-security` usa le `R-SECURITY-…` solo con `security` nella riga «Profili attivi con questo specialista» del brief, e le `R-CI-…` solo con `ci` in quella riga (decisioni 10 e 11).
- **guard fa già una parte** (decisione 7): le regole non ripetono i suoi rifiuti; la pagina non promette di più.
- **La deroga `ci`** (decisione 8): ogni lavoro che cambia un workflow o un'azione la chiede; nella prova reale la dà il controller con `libero`, e lo scrive nel rapporto.
- **Nessun workflow nuovo alla radice del repo di tollgate**: gli esempi stanno nei test o sotto `spikes/c3/flow/` (GitHub legge solo la radice).
- **Il gate è copiato in ogni repo.** Un cambio del gate si vede solo dopo `init --update` (versione 0.4.0). Se l'utente rinvia le regole e il profilo entra più tardi con un secondo merge, quel merge porta la versione a 0.4.1 (decisione 16).

## Cosa deve preparare l'utente

- **Per l'esecuzione: niente.** C3 non usa le bacheche né Telegram; prima della domanda di merge il controller lancia `board token status` e `board telegram status` solo per scrivere la riga delle presenze (eccezione 6 delle istruzioni).
- **A metà lavoro:** leggere la pagina delle regole in breve e rispondere (approvi, correggi, togli, rinvii).
- **Dopo il merge e l'aggiornamento del plugin:** in ogni repo con tollgate, `/tollgate:init --update`, poi aprire e unire la PR `tollgate-config/0.4.0` quando i controlli sono verdi. Se vuole il controllo automatico dei workflow, aggiungere actionlint a mano come dice la pagina del profilo.

## Stato al momento di questo brief (15/12/2026)

- **`main`** contiene il nucleo, B, C1, C2, C4a, C4b e C5 (unita con il merge `e1906e7`, registro in `docs/sdd/2026-12-10-tollgate-c5-fette/`) e il piano di C3 con i suoi documenti d'esecuzione. La spec del nucleo è alla revisione 41; la versione del plugin è 0.3.0.
- **Suite:** 5333 test verdi tre volte di fila su Python 3.11 e 3.13 con `PYTHONWARNINGS=error::ResourceWarning` (dopo C5).
- **C6** (storia, prova vera, chiusura) aspetta C2 e C3 «unite o rinviate».
- **Sulla macchina:** nessun worktree aperto per C3.
- **Il repo locale non ha un remoto configurato**: il push di `main` si fa verso il repo pubblico del progetto, con l'indirizzo costruito da `git config user.name` e dopo `spikes/gh-p4/ghguard.py gitcheck` con `P4_PROFILE=p5` (eccezione 3 delle istruzioni).

## Costo e tempi

Stime larghe.
- **Nessuna spesa in denaro.**
- **Consumo dell'abbonamento:** circa 30-40 subagenti (implementatori e correzioni su opus; scan, verificatore delle fonti, scrittura delle regole e della pagina, revisori e revisione finale su Fable); la prova reale circa 15-20 dollari equivalenti (in C2 19,55, quasi metà negli avversari su Fable).
- **Tempo:** circa 12-16 corse della suite, **3-4 giorni di calendario**, più il tempo della risposta sulle regole; le tre corse finali costano da due a quattro ore. Più le fermate `regole`, `merge` e `worktree`.
- **Sessioni:** una sola, con la pausa per l'approvazione; due merge solo se l'utente rinvia le regole e le approva dopo.
