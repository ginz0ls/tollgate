# Task 6: revisione (Fable, sola lettura)

Pacchetto: `review-02f0cda..3a66303.diff` (un commit, `3a66303`). Letti: regole del revisore, cautele, brief con le decisioni del controller, `task-5-proposte.md`, `task-5-rereview-1.md` (N1-N3), il ledger dalla `Fermata aperta: regole` in giù, il report, `global-constraints.md`, le decisioni 5, 16 e 17, la pagina approvata di `security` su `main` per la forma.

La suite non è stata rilanciata. Controlli fuori dal diff, ognuno per un rischio preciso:

- Frasi rimaste in sospeso nella pagina approvata: `git grep` sul commit `3a66303` nei file del task.
- La frase q1 contro il codice: `bin/tollgate_analysis/bash.py:1303-1311`, `:1365-1386`, `:1709-1715`, e una prova di `bash._gh_write` e delle due regex dei test su una copia `git archive 3a66303` in `/tmp/tollgate-rev-*` (`python3 -B`, funzioni pure, nessuna rete, nessuno stato), cancellata alla fine.
- I tre rossi: `tests/test_wrapper.py:32` e `:517-536`, `hooks/run:216-237`, `tests/test_cli.py:216-265`, le righe di `suite-task-6.log`.
- Il messaggio del commit (`git show -s`), per le righe `Co-Authored-By`.

## Aderenza

- ✅ **Data e scelta dell'utente.** `skills/rules-ci/SKILL.md:5` ha `approved: 2026-12-16` dopo `version: 1`; la pagina ha «Approvata dall'utente il 2026-12-16.» (`docs/profili/ci.md:5`); `docs/uso/comandi.md`, sezione `/tollgate:rules-ci`, ha «approvate dall'utente (2026-12-16)». È la data della riga `Fermata chiusa: regole — approvate …` del ledger. Il rischio del task (un `approved` scritto senza la risposta) non c'è.
- ✅ **Nessuna regola ha cambiato testo.** Il diff della skill è la sola riga del frontmatter; la skill resta a 130 righe (129 più `approved`).
- ✅ **«Cosa hai deciso» riporta le 24 proposte senza cambiarne il senso.** Le 24 righe «Proposta:» della pagina sono uguali, a meno della rientranza, a quelle di `task-5-proposte.md` (confronto con `diff`: nessuna differenza); 24 righe «Hai approvato la proposta.»; l'introduzione è nella forma di `security.md:132`. Nei corpi dei punti cambia una sola frase, al punto 1 («per le azioni la proposta era questa»), e non cambia il senso.
- ✅ **Sezioni in sospeso uscite.** «Da decidere tu», «Come rispondere» e «**Rinvio.**» non ci sono più; la pagina chiude con «Regole tolte dalla verifica», come `security.md`. I cinque rimandi del rapporto e i tre del corpo della pagina puntano a «Cosa hai deciso».
- ❌ **Una frase in sospeso è rimasta** (`docs/profili/ci.md:154`): vedi I1.
- ❌ **La frase q1 promette più del codice** su `gh api` e sulle PR e le issue (`docs/profili/ci.md:150`): vedi I2. Per il resto q1 chiude N1: l'universale «L'elenco è questo e non di più» è uscito, e i comandi nominati (`gh secret`, `gh release`, `gh pr comment` non fermato) corrispondono al codice.
- ✅ **Le due frasi di `/tollgate:init`** in `comandi.md` sono quelle dello Step 3, alla lettera, e le due vecchie non ci sono più; il test `test_init_section_says_only_ci_takes_workflows` lega i due versi.
- ✅ **Test dello Step 2**: `test_frontmatter` invertito, `test_page_approval_date_matches_skill`, `test_approved_skill_leaves_no_pending_decisions`, `test_page_records_the_choices`, `test_approved_page_has_no_pending_sections`, `test_real_ci_fragment_approved`, tutti presenti.
- ✅ **`HintsTest.test_existing_workflow_violations_listed`** (decisione 5): `lint.yaml` è cercato solo nella sezione dei workflow che violano guard, con il commento sulla decisione; `tollgate-extra` resta negato su tutto il testo, quindi un file di tollgate continua a non far nascere niente nel README.
- ✅ **q2** (N2): `LOCKFILE_EXCEPTION` scatta con «lockfile» e con `actions.lock`, anche nel percorso `.github/workflows/actions.lock`; non scatta su due frasi distinte né sul testo vero di R-CI-04 (provato). Un limite minore in m3.
- ✅ **q3** (N3): `assertTrue(informarsi.strip(), "… è vuota")` dice il vero; il ciclo su `REPORT_SECTIONS` chiama `section`, che fallisce con il nome della sezione (`tests/test_rules_ci.py:105-112`).
- ✅ **File approvati non toccati**: otto file, tutti del task. Nessun workflow nuovo, nessun `__pycache__`, nessun token, nome utente o host nel diff. Le asserzioni nuove non stampano l'ambiente. Il commit ha le due righe `Co-Authored-By` (opus e Fable).
- ⚠️ **Suite**: il commit è stato fatto dopo un `exit 1`. Le cautele chiedono la suite verde sui due interpreti prima del commit; il controller ha deciso che il commit resta (ruling nel ledger). Vedi «I tre rossi».
- ⚠️ `claude plugin validate --strict .`: uscita 0 dichiarata, non verificabile dal diff. L'avviso sull'icona mancante è rumore già presente, fuori dal task.

## I tre rossi della suite di python3

La spiegazione del report è credibile.

- `test_db_restore_interactive_eof_and_ctrl_c [Ctrl-C]`: «nessun output dal pty: ''» viene da `tests/test_cli.py:243-245`, cioè 30 secondi senza output dopo il segnale. È il test che le cautele nominano come instabile sotto carico, e il report dà i due esiti ripetuti (verde da solo su entrambi gli interpreti), come le cautele chiedono.
- `test_linked_config_real_path_denied_by_whole_chain`, Grep e Read: il messaggio è «controllo non riuscito (uscita 143)». 143 è 128 + 15, il `SIGTERM` del cane da guardia di `hooks/run:231-234`, che ferma il programma dopo `TIMEOUT + 2` secondi; il repo di prova ha `timeout_s = 1` (`tests/test_wrapper.py:32`), quindi 3 secondi per avviare Python e decidere. Con un carico fra 18 e 25 è plausibile che non bastino. Non è un'asserzione sul contenuto: il programma non è arrivato a rispondere.
- Il commit non tocca `bin/`, `hooks/`, `tests/test_wrapper.py` né `tests/test_cli.py`. La stessa corsa è verde con python3.11 (5456 test), e la base `02f0cda` mostra lo stesso rosso.

Due limiti della prova, da sapere: il confronto fra ramo e base è di quattro giri per parte, pochi per dire che «la base fallisce più spesso»; ed è stato fatto con python3.11, mentre il rosso della suite è di python3. Non cambiano il giudizio, perché il meccanismo (uscita 143 a 3 secondi) basta da solo. Le tre corse finali verdi prima del merge restano necessarie, come dice la ruling.

## Punti di forza

- La costante `PROPOSALS` lega il testo delle 24 proposte: una proposta ritoccata dopo l'approvazione fa fallire il test.
- `check_choice_points` e `check_infra_choice` riusano gli stessi controlli prima e dopo l'approvazione: i punti dello Step 3 non possono sparire da «Cosa hai deciso» senza un rosso.
- In `HintsTest` l'asserzione aggiunta (`ci.yml` dentro la sezione ristretta) impedisce che il taglio diventi vuoto in silenzio.
- `test_commands_page_says_approved` dà un test alla data di `comandi.md`, sul modello di `test_rules_security`.
- Il report è onesto sulla suite: dichiara l'`exit 1`, dà le ripetizioni e non rilancia la suite.

## Rilievi

### Critical

Nessuno.

### Important

**I1. La pagina approvata dice ancora «Finché non approvi, `init` non propone il profilo», e il test che dovrebbe vederlo non lo vede.**
`docs/profili/ci.md:154`: «Dopo la tua approvazione delle regole la stessa PR porta anche la proposta del blocco `ci`, se il progetto ha file di CI. Finché non approvi, `init` non propone il profilo.» Tre righe sotto il titolo la pagina dice «Le regole sono approvate e il profilo si può accendere»: le due frasi si contraddicono, e la seconda è falsa da questo commit (`init` ora propone `ci`).
`tests/test_rules_ci.py:843`: la regex `finché non (le )?approvi` distingue maiuscole e minuscole, e la frase comincia con «Finché». Provato: `re.search` sulla frase vera dà `False`. `test_approved_page_has_no_pending_sections` dichiara nella docstring che la pagina «non chiede più di approvare», e resta verde con la frase dentro.
Correzione: riscrivere le due frasi al presente (per esempio «Ora che le regole sono approvate, la stessa PR porta anche la proposta del blocco `ci`, se il progetto ha file di CI.») e rendere la regex insensibile all'iniziale (`[Ff]inché non (le )?approvi`). La frase è testo della pagina: a Fable; la regex a opus.

**I2. La frase q1 promette più di `bash.py` su `gh api` e sulle PR e le issue.**
`docs/profili/ci.md:150`: «tollgate ferma anche altri comandi di `gh` che scrivono su GitHub, come quelli di `gh secret` e di `gh release`, quelli che creano, cambiano, chiudono o uniscono una PR o un'issue, e le chiamate di `gh api` che non sono una lettura.»
Contro `bin/tollgate_analysis/bash.py:1365-1386` (provato con `bash._gh_write` sulla copia del commit):
- `gh api repos/o/r/issues/1/comments -fbody=x` (il campo attaccato all'opzione, forma valida): non fermato. Il ripiego testuale (`:1714-1715`) vuole uno spazio dopo `-f` e non lo prende nemmeno lui. È una scrittura, e proprio un commento, cioè il modo di far partire un workflow che la stessa frase nomina subito dopo.
- `gh api graphql -F query=@file` con una `mutation` nel file: non fermato.
- «cambiano … una PR o un'issue»: `gh pr ready`, `gh pr reopen`, `gh issue reopen`, `gh issue delete` non sono in `_GH_WRITE` (`:1303-1310`) e passano.
È lo stesso difetto di I1 del Task 5 (la pagina promette un fermo che il codice non dà), in forma più stretta: l'utente legge che una scrittura con `gh api` chiede sempre il permesso. Il buco è del codice di prima e non di questo task; il task risponde della frase.
Correzione, solo testo: nominare i comandi come fa il primo capoverso («`gh pr create`, `edit`, `review`, `close`, `merge`; `gh issue create`, `edit`, `close`») e dire per `gh api` ciò che il codice riconosce («le chiamate di `gh api` in cui riconosce una scrittura: un metodo diverso da GET, dei campi, un file di dati»), senza «che non sono una lettura». Le due forme di `gh api` che sfuggono vanno segnate tra i rinvii: `_gh_write` in C3 cambia solo come dice la decisione 19.

### Minor

- **m1.** `docs/profili/ci.md:150`, in fondo: «valgono le regole 6 e 13» resta detto anche per il push. Era l'osservazione fuori ambito della ri-revisione del Task 5 («da stringere insieme a N1»): i workflow che partono a ogni cambio non sono il caso né della 6 né della 13. Si corregge insieme a I2.
- **m2.** `docs/profili/verifiche/ci-fonti.md:115`: «la pagina per l'utente li porta tra i punti da decidere». Dopo l'approvazione sono punti decisi. Il test cerca solo «Da decidere tu» e non lo vede.
- **m3.** `tests/test_rules_ci.py:372`: `_SAME_SENTENCE` chiude la frase a ogni punto seguito da uno spazio, quindi un'abbreviazione dentro la stessa frase la spezza («nel lockfile (v. sopra) vale come fissata» non scatta, provato). Caso improbabile nel testo di una regola.
- **m4.** `tests/test_rules_ci.py`: quattro test saltano ormai sempre (`skip_if_approved`), e con loro restano `RINVIO_NEEDLES` e i controlli del rinvio. Il report lo dichiara e il precedente di `test_rules_security` è lo stesso. Da togliere alla prossima revisione di `rules-ci`.
- **m5.** `tests/test_rules_ci.py:868-870`: `assertTrue(normal(found[0]) == proposal, …)` non mostra quale parola differisce. Qui il testo è del repo e non c'è nulla da nascondere: `assertEqual` aiuterebbe chi legge il rosso.
- **m6.** `docs/uso/comandi.md`, sezione `/tollgate:rules-ci`: la frase su dove `init` propone `ci` è dell'implementatore (il piano chiedeva solo la data). È coerente con la pagina e con la forma della sezione di `security`; non dice che un documento da solo non accende il profilo, ma lo dice la sezione di `init` poco sopra. Scostamento dichiarato, accettabile.
- **m7.** Rumore nell'evidenza: l'avviso sull'icona mancante di `claude plugin validate`. Già presente, fuori dal task.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** l'approvazione è scritta bene (data, 24 proposte alla lettera, regole intatte, test che legano), ma la pagina che porta la firma dell'utente ha ancora una frase che dice «finché non approvi», che un test dichiara di escludere e non vede, e la frase q1 promette un fermo su `gh api` e sulle PR che il codice non dà in tutte le forme. Sono due correzioni di testo e una regex; i tre rossi della suite sono di carico e non pesano sul giudizio.
