# Task 8 (parte 1): revisione 39 della spec, progetto di C, piano principale — report

Implementatore: opus. Base: `bb7592f`. Solo documenti: nessun codice, nessun test toccato.

## File cambiati

- `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (rev 39)
- `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md` (note datate «a C4b-1 costruita»)
- `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` (stato, riga C4b, sezione 3, decisioni 3 e 8, sezione 8)

Le sostituzioni sono state fatte con uno script nella cartella temporanea della sessione che si ferma se un testo da sostituire non compare esattamente una volta (34 nella spec, 9 nel progetto, 9 nel piano principale).

## Step 1: spec del nucleo, revisione 39

Nomi controllati sul codice dei Task 1-7 (`git diff a4261b0..HEAD`): `boardview.py` (intero), `boards.py` (intero), e i diff di `ghqueue.py`, `ghdrain.py`, `ghops.py`, `ghqueries.py`, `board_cli.py`, `runner.py`, `config.py`, `outbound.py`, `ghcli.py`, `snapshot.py`, `token_file.py`, più `tests/test_config.py` (`test_project_board_key`) e `tests/test_outbound_canaries.py` (`COVERED_PRODUCERS`, `bin_sources`).

- **Intestazione:** «Revisione: **39**» con il riassunto; la 38 diventa «Revisione 38: …».
- **1.2** (limite della protezione del file del token): il titolo in grassetto non cambia (`test_docs` lo confronta con `limiti.md`); «le difese vere sono … e il solo scope `project`» diventa «la difesa vera è una sola, i permessi 0600», con `project` e `repo`, la conseguenza (accesso pieno a tutti i repo) e la nota sul passato.
- **3** (strati): `boardview` in `tollgate_analysis` (importato da `outbound` e `ghops`), `boards` in `tollgate_core` (importa `ghqueue` e `snapshot`; `runner` lo importa dentro la funzione), `FINGERPRINT`.
- **3.1** (ruling D4): riga `board token …` con `board_cli.REQUIRED_SCOPES = ("project", "repo")`, `bastano project e repo`, `manca lo scope <s>` (testo di `token_check`); riga `board sync/retry/status` con `reopen_foreign` senza e con `--id`, il messaggio d'uscita 1 di `retry` com'è nel codice, le righe nuove di `status` (`_rejected_line`, la riga dei repo di altri, `_duplicate_lines`), `last_done_at` che non conta le voci `FOREIGN_RESULT`, `--json` invariato.
- **3.2:** `refresh` dopo `adapter.render`, dentro l'allarme, per `control` falso e per un controllo con veto `effects` o `effect_execute` applicato (variabile `executed` di `run_hook`), `runner._board_repo_key`, eccezioni `Exception` e `_Timeout` in `board-errors.log` con `ghdrain.log_error` (D9), `_kick(..., urgent=…)`, `post_lookup`.
- **7.4:** «Le difese vere sono due» → una sola, con `project` e `repo` e la nota sul passato.
- **11.2:** token classico con `project` e `repo` (scelta del 30/11/2026, C4b S6 e S10, la conseguenza); «Serve solo alle» → «tollgate lo usa solo per le» chiamate GraphQL dei Projects. Il paragrafo del login di `gh` è marcato «dalla rev 39 è storia», con la frase finale corretta (la sonda di C4b è fatta).
- **11.3:** i passi del setup con `project` e `repo` e la conseguenza (allineato a `skills/setup/SKILL.md:22` del Task 1).
- **11.4:** riga `project_board = true` nel blocco d'esempio; paragrafo nuovo `[board] project_board` (decisione 17, `test_project_board_key`) e «Come si spegne» (decisione 19, con il caso del lavoro già aperto del giro 1 del Task 7).
- **12.2:** nei punti esistenti della coda: F6 e `ghqueue.peek` (`Peek(payload, state, updated_at, result)`) nell'ingresso; F4 nella sostituzione; i tipi sconosciuti tenuti (decisione 11, D8: `_due_rows`, `broken`) nell'ordine; F5 (`Op.clients`, `_BLOCK_CLIENT`) nel blocco; lo svuotamento che abbandona solo i tipi conosciuti senza operazione; un punto nuovo **«I giri»** (O3 e R: `_Run.passes`, `DRAINED`/`STALLED`/`CLOSED`, `FAILED`/`HELD`/`REPLACED`, ricontrollo una volta, D6, D7); K2 nell'avvio staccato (`kick(..., urgent=False)`, `RefreshProgress.signals`, D3, decisione 14); nelle operazioni `Op(..., uses=None)`, `set_field(..., last_error=None)`, `find_or_create_project` col `number` più basso; nelle classi `REJECTED_GRAPHQL_TYPES = {"NOT_FOUND", "VALIDATION"}`; nel filtro il tipo `stamp`, `COVERED_PRODUCERS = ("tollgate_core/boards.py",)` e `bin_sources`. Poi un blocco nuovo **«Le bacheche»** con sette punti: le due bacheche e il titolo (`MAIN_TITLE`, `project_title`, `find_project`); le regole pure (`COLUMNS`, `COLUMN_OPTIONS`, `WORK_FIELDS`, `MAIN_FIELDS`, `SOFT_FIELDS`, etichette, `effective_turn`, `shown_turn`, `WaitItem`, `wait_episode`, `column`); le cose in attesa (`boards.wait_items`, l'ultimo veto degli effetti, `session_seen`, D15); il produttore (`refresh` e `RefreshResult(works, submitted, off, signals)`, `last_event_seq`, `board_seen:` = `{"seq", "effect_wait"}`, chiusi e aperti, `CARD_SIZES`, `card_values`, `SOFT_MIN_S`, `submit_card`, la `repo_card` con `board_card_at:` = `{"at", "phase"}` e `REPO_CARD_MIN_S`, `RefreshProgress`, D13); i rifiuti ricordati (`board_refused:` = `{<chiave>: {"fp", "fields", "codes"}}`, impronta sui soli campi rifiutati e sulla macchina, come `_fingerprint` e `_Refused`; D14); la scheda del repo su GitHub (`update_repo_card`, `RepoCard`, `Fette` da `_slices`, `>=` di T5-I1, D16c, D16d, `duplicates`); la riparazione da sé (`_heal` con T5-M1, `link_repo` con T5-M4, `ensure_columns`, S2, S3, S7, S8); solo i repo dell'account (`_own_repo`, `ForeignRepo`, `FOREIGN_RESULT`, `set_foreign`, `foreign`, `reopen_foreign`, D5, D19); i documenti nuovi (D17, decisione 16).
- **16:** la frase «Si rifanno nella sonda di C4b» rimanda alla tabella nuova **«Verificato in C4b, il 30/11/2026»** (primo giro con il solo `project`, secondo giro con `project` e `repo`, i non visti, le pagine ufficiali del 30/11/2026, i documenti non visti da GitHub vero) e a «Non sono fatti».
- **18.4:** l'abbandono senza classe per un tipo «conosciuto ma senza operazione»; `sync` `skipped` con `reason` `foreign`, senza `problems` (`ghdrain._sync` non lo mette); «C4b aggiungerà `differences`» → «C4b-2».
- **20:** riga 39, con le decisioni 1-19 e O3, R, K2 della 22, le ruling D3, D5-D9, D11, D13-D19 e quelle dei giri di correzione (T5-I1, T5-M1, T5-M4, impronta del Task 6, repo spento del Task 7). D1, D2, D4, D10, D12, D20 sono di test o di documenti e non cambiano la spec: non elencate.

Controllo: nella spec «solo `project`» resta solo dove si parla del passato (intestazione, 1.2, 7.4, 11.2, 16, righe 38 e 39).

## Step 2: progetto di C

Nessuna scelta «utente» cambiata: solo note datate «Nota del 2/12/2026, a C4b-1 costruita».

- **Avanzamento** (riga 3): C4b-1 costruita sul ramo, merge da fare.
- **4.1:** la forma costruita della bacheca principale e due correzioni di «mia scelta» con il motivo: D16c («Aspettano te» conta le issue aperte assegnate, motivo: unico conteggio uguale da due macchine; nella parte 1 tollgate non assegna) e D16e (Project riconosciuto dal titolo, motivo: nessun modo stabile di marcarlo; il numero più basso; doppioni in `board status`).
- **4.2:** la forma costruita della bacheca di progetto (titolo, colonne, campi, `project_board`, piccoli fuori) e tre correzioni con il motivo: D16a (nessun commento, decisione 9), D16b (solo il conteggio dei task, anche per la riga «Medio» di 3.1; motivo: sezione 7), D16e. La nota dice anche che la riga «Piccolo» di 3.1 («se esiste») non vale, perché la scelta dell'utente di 4.2 dà la scheda solo a medi e grandi.
- **4.4:** D13 sotto «Quando» (le schede si ricalcolano al primo hook dopo un comando dal terminale; `board align` è della parte 2); decisione 18 sotto «Solo l'account personale»; «La forma costruita in C4b-1» del token (`project` e `repo`, la frase del 25/11 superata dalla scelta del 30/11).
- **8:** D16d sotto «Più computer» (vince l'attività più recente; motivo: GitHub non conosce la fase), con doppioni (decisione 7) e tipi sconosciuti (decisione 11); decisioni 17 e 19 sotto «Spento»; i giri, K2, F4-F6 e `VALIDATION` sotto «La coda costruita in C4a».

## Step 3: piano principale

- Riga 4: «39 dopo C4b-1». **Stato** (2 dicembre 2026): C4b-1 costruita sul ramo, merge da fare.
- **Riga `| **C4b`:** nota del 2/12/2026 con ciò che la parte 1 consegna e ciò che resta alla parte 2. Le parole «C4b-1 unita su» non compaiono in nessun file toccato (`grep -c` = 0).
- **Sezione 3, riga C4b:** i nomi reali della parte 1 dal codice (firme di `boards`, `boardview`, `ghops`, `ghqueue`, `ghdrain`, `ghqueries`, chiavi di `meta`).
- **Sezione 7:** nota del 2/12/2026 alle decisioni 3 e 8 (ruling D4).
- **Sezione 8:** sotto «Da C4a, per C4b» una nota con le voci chiuse dalla parte 1 (fatti della sonda, token largo, tipi sconosciuti, due bacheche, motivo di blocco, `kick`, campo senza opzioni, F4, F5, F6, riga 57 del triage) e quelle che restano (S22, avvisi, `deepcopy`, checkout di sviluppo, righe 1, 5, 15, 28, 30-32, 38, 53 del triage); un blocco nuovo «Da C4b-1, minori rinviati dalle revisioni dei task» con le voci «minor (deferred)» del ledger dei Task 1-7.

## Test

- `python3 -B -m unittest tests.test_docs` → `Ran 10 tests … OK` (dopo ogni file).
- Righe di tabella toccate: contati i separatori `|` non escapati (5 colonne nella sezione 2 del piano, 3 nella sezione 3 e nelle tabelle della spec): tutte giuste.
- Riservatezza: sul diff, 0 righe aggiunte con il nome utente, 0 con il nome della macchina, 0 forme di token (controllo con `grep -c`, senza stampare i valori).
- Suite completa: vedi in fondo.

## Scostamenti e dubbi

- Il Task 8 non ha TDD (solo documenti): la verifica è `tests/test_docs.py` più la suite.
- Le note del progetto sono datate «2/12/2026» (la data della sessione); le ruling dicono «1/12» per le conferme dell'utente, riportate così.
- Il brief nomina per la sezione 3.1 le righe `board token …` e `board retry`/`board status`: ho aggiornato anche `check` per il messaggio d'uscita 1 com'è nel codice. Ho aggiunto un paragrafo breve alla sezione 3 (strati), che il brief non elenca ma che la rev 38 aveva toccato per i moduli nuovi di C4a: senza, la spec non direbbe dove stanno `boards` e `boardview`.
- Nessun dubbio aperto sui nomi: dove la decisione e il codice differiscono ha vinto il codice (impronta con `fields`, `board_card_at:` con `phase`, riparazione dopo ogni fallimento e non solo `transient`, `Fette` dall'issue di taglia grande).

## Suite completa e commit

`PYTHONWARNINGS=error::ResourceWarning tests/run` (log `suite-task-8.log`): `Ran 4981 tests … OK (skipped=16)` sul primo interprete (8186 s) e `Ran 4981 tests … OK (skipped=14)` sul secondo (4603 s), `exit 0`, nessun «unclosed».

Commit `f9f5af9` «tollgate C4b-1: spec rev 39, progetto di C e piano principale».
