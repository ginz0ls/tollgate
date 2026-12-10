# Decisioni del controller da portare nei task (prevalgono sul testo del piano)

## Tutti i task
- I file di dati del piano sono in questa cartella: `decisions.md` (decisioni 1-31; per la parte 2 valgono 20-31, sopra le 1-19 già consegnate dalla parte 1), `fatti-verificati.md`, `global-constraints.md`, `interfacce.md`, `scritture.md`, `review-focus.md`, `file-map.md`, `coverage.md`, `le-due-parti.md`, `prepara-utente.md`. Per i nomi vale il codice reale di `main` dopo la parte 1 (regola 1 del piano principale): se un nome o una riga citata non torna, usa quello del codice e scrivilo nel report.
- Questa è la **parte 2** (C4b-2): il codice della parte 1 è già su `main` (registro `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/`, con le sue `Ruling:` in `progress.md` e `carry.md`). Non si riapre ciò che la parte 1 ha deciso, salvo le ruling qui sotto.
- La spec del nucleo è alla revisione 39; la 40 la scrive il Task 16.

## Task 9
- D2: `ghqueue.broken(conn, channel="github")` (un tipo sconosciuto conta `github`); una riga in `test_drain_sees_only_github`. Il Task 13 la chiamerà con `"telegram"`.
- D5: il campo facoltativo `episode` (int) di `KINDS["assignee"]` lo aggiungi tu, qui, in `bin/tollgate_analysis/outbound.py` (con `tests/test_outbound.py`, che fissa l'elenco dei campi): il Task 10 lo usa.
- D7: `ghqueue.reopen` mette `error_class = NULL` (come `retry` e `reopen_foreign`), con una riga nel test.
- D9: `Target.prepared` va in fondo ai campi di `ghops.Target`, con valore `None`, passato per nome (oggi `Target` e `Clients` si costruiscono per posizione in `ghdrain.py` e nei test: nessun cambio d'ordine).
- Minori della parte 1: verifica che il minore 6 (tipo sconosciuto illeggibile abbandonato da `broken`) sia chiuso e non riaprirlo; il minore 29 m4: `summary` per canale riscrive `last_done` (`ghqueue.py:431`) senza contare le voci `foreign` chiuse non mandate.

## Task 10
- D1 (F1, scelta dell'utente del 07/12/2026, da eseguire qui): un veto degli effetti lo supera solo (b) un hook del **coordinatore**: in `run_hook` (`bin/tollgate_hooks/runner.py`, che entra nei tuoi Files), accanto a `sessions.touch`, scrivi `meta` `board_lead_seen:<sessione>` con l'ora dell'hook solo se il payload non ha `agent_id`, l'hook non è `SubagentStop` e il token delle bacheche è presente (`boardtoken.status`, solo `lstat`); `boards._effect_veto` legge quella chiave al posto di `session_seen`. Oppure (a) un evento del lavoro di un tipo che un subagente non può produrre: atto dell'utente, `session_start`, `phase_change` e i tipi dei comandi in `_COORDINATOR_ONLY` (`cli_calls.py`), in una tupla chiusa con un test; gli eventi nati dagli hook (`commit`, `receipt`, `cost`, `subagent_stop`…) non lo superano più. Test: `test_subagent_hook_keeps_effect_wait` al posto di `test_subagent_hook_ends_effect_wait` (hook con `agent_id` e `SubagentStop` dopo il veto: resta `Aspetta te`), `test_lead_hook_ends_effect_wait`. Non toccare `docs/` né `tests/test_docs.py` (lo fa il Task 15).
- D6: test esistenti che l'assegnazione nuova fa diventare rossi (misurati su un prototipo): `tests.test_ghdrain` `test_agent_calls_pin_github_com`, `test_drain_sends_due_in_order`, `test_drain_stops_group_after_failure`, `test_refilter_before_call`, `test_passes_stop_when_nothing_sent`, `test_passes_until_no_untried`; `tests.test_ghops` `test_assignee_on_and_off`; guarda anche `test_sync_prints_summary` (cercalo per nome). Si aggiorna la sequenza delle chiamate attesa, non il tipo di voce. Le sequenze `assignees_add` sono a `tests/test_ghdrain.py:218` e `:427`.
- D8: firma `boards.wait_signals(conn, state, cfg, repo_key, work_row, *, now, progress=None, session=None, answered=None, memory=None)`; `refresh` le passa ciò che ha già (chiude il minore 29 m3: `_answered` letto due volte); fa salire `progress.signals` per ogni `assignee` messa in coda; salta un lavoro ceduto (il Task 14 lo userà).
- D15: F2 e F4 della revisione finale della parte 1: `test_two_hooks_refresh_rereads` (se `last_event_seq` cambia tra la lettura e la scrittura di `board_seen`, il giro si rifà una volta); F4 si chiude come voluto: un lavoro piccolo riceve `assignee` e `notify` anche senza scheda, quindi `effect_wait` conta anche per lui (`test_wait_signal_for_small_work`).
- `episode` in `KINDS["assignee"]` c'è già dal Task 9 (D5): non toccare `outbound.py`.
- Dalla revisione del Task 9 (minori M2 e M3): la funzione di `AFTER_DONE["assignee"]` non deve poter sollevare (solo letture e `item_key`), con un test che fissi cosa succede se una funzione di `AFTER_DONE` solleva; e un test che nessun tipo riaperto da `AFTER_DONE` sia a sua volta chiave di `AFTER_DONE` (niente catene).
- Minore 24 della parte 1: se tocchi `_repo_card` per O1, togli la lettura di `found["id"]`; altrimenti lascialo.

## Task 11
- D11: il test rosso vero di `test_read_of_telegram_key_denied` è sul nome fuori dalla cartella (il percorso di test di `TOLLGATE_TG_BOT_FILE`, e un Bash che nomina il file della chiave del bot in un'altra cartella): un `Read` nella cartella vera è già negato oggi. Aggiungi `test_pretool_read_naming_telegram_runs_python` per l'uscita rapida del wrapper (`hooks/run:95-99`).
- D12: `board_cli._no_tty(command)` prende il comando intero (oggi il testo fisso «board token <sub>», `board_cli.py:67`); `cli._board` ha un ramo per `telegram` **prima** dell'apertura del DB.
- In un nome di test, in un messaggio di commit o in un comando non scrivere per intero i nomi dei file della chiave e della chat: riformula.

## Task 12
- Dal Task 11: `board telegram chat` non è ancora collegato: aggiungi `chat` al sottoparser `board_telegram_cmd` e al ramo `telegram` di `cli._board` (prima dell'apertura del DB), con `telegram_chat`.
- Dalla revisione del Task 11 (minori M1, M2, M5, in `bin/tollgate_core/boardtoken.py` e nei suoi test, che entrano nei tuoi Files): `check_chat` accetta solo id positivi (`[0-9]{1,20}`: la decisione 27 lega solo la chat privata; togli `"-1001234"` dai casi buoni di `tests/test_boardtoken.py`); `check_bot_key` rifiuta meno di 5 cifre o meno di 30 caratteri dopo i due punti, così ogni chiave salvabile ha la forma che la redazione riconosce (adatta il test che accetta una chiave corta); un sottocaso di `test_telegram_remove_both` senza le due variabili (due righe di rifiuto, uscita 1). Nei test le chiavi si costruiscono sempre a pezzi.
- `claude plugin validate --strict .`: vale «nessun avviso nuovo rispetto a main» (due avvisi noti: file in `bin/`, nessuna icona).
- D10: il test dell'import pigro si chiama `test_hook_import_does_not_load_network_modules`: in un processo figlio importa `tollgate_core.telegram`, `tollgate_core.ghdrain`, `tollgate_core.boards`, `tollgate_hooks.runner` e vuole che `urllib.request`, `ssl`, `http.client` non siano in `sys.modules` (`urllib` e `urllib.parse` sono già caricati). RED con un `import urllib.request` in testa a `telegram.py`.
- `boardtoken.read` dà un `ghcli.Secret`: `telegram.call` lo riceve così.
- L'ora `at` di ogni chiamata nel registro del finto Telegram nasce qui (il Task 13 la usa).
- `telegram.call` lascia salire `AssertionError` (di `tests.helpers.no_network`): mai un `except Exception` largo.
- La frase «È l'unico modulo del plugin che esce in rete» di `modelsfetch.py:3` non è fissata da nessun test.

## Task 13
- Minore M4 del Task 12, come regola per i tuoi test: un'asserzione su un URL o su un testo che può contenere la chiave (finta) si scrive `assertFalse(x in y, "testo fisso")`, mai `assertIn`/`assertNotIn`/`assertEqual` che stamperebbero il valore fallendo; se tocchi `tests/test_telegram.py:156` o `tests/test_board_cli.py:898`, sistemali così.
- Dal Task 12: `telegram.py` ha in più `private_messages(updates)` (pubblico) e `TelegramError(error_class, status, reason=None)`; `TIMEOUT_S = 10.0` vale per singola operazione di socket, senza scadenza complessiva: tienine conto nella durata di un giro del notificatore. Minore M3 della revisione del Task 12: in `telegram.call` togli `ensure_ascii=False` da `json.dumps` (il testo composto dell'avviso non deve poter sollevare `UnicodeEncodeError` fuori da `TelegramError`), con un caso di test con un surrogato isolato. Quando `ghdrain` importa `telegram`, il docstring di `telegram.py:13` diventa vero (M8).
- Dalla revisione del Task 11 (minore M4): `board telegram status` senza il token delle bacheche non dice «attivi»: senza token nessun avviso parte (decisioni 19 e 29); una riga che lo dica, con il rimedio.
- D2: `notify_loop` chiama `ghqueue.broken(conn, "telegram")` (nato nel Task 9).
- Dalla revisione del Task 9 (minore M4): in un test di `next_notify` asserisci che una voce `github` ferma (gruppo fermo) non trattiene una `notify` dello stesso lavoro.
- D9: i campi nuovi di `Clients` (`telegram`, `forbidden`) in fondo, con valore `None`, passati per nome.
- D13: `kick_notifier` guarda prima il lucchetto `board-notify.lock` (vivo: non avvia), poi timbro e uscita; un notificatore che esce perché trova il lucchetto preso scrive `board-notify.exit` solo se il timbro è il suo.
- D1: in `test_effect_notifies_after_delay` aggiungi il caso «solo hook di subagente dopo il veto, prima della scadenza: l'avviso parte».
- Minore 1 della parte 1: `mark_failed(..., rev=)` lo passa anche `ghdrain._failed` (`rev=item.rev`).
- Righe: `mark_failed` è a `ghqueue.py:258`; `log_error` ha quattro chiamanti (`ghdrain.py:165`, `:255`, `board_cli.py:214`, il ramo di `refresh` in `runner.py`): la firma `secrets: tuple` li tocca tutti.
- `board_cli.notify_wait_cmd` non nomina `kick` né `_spawn` (li cercano per nome `test_hook_kicks_after_alarm_off` e `test_kick_and_spawn_named_only_in_hook_path`).
- Processi veri nei test: PID letto dal file del lucchetto, `os.killpg` in `addCleanup`, mai per nome; prima della suite una corsa mirata `PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_notifier tests.test_ghdrain`.

## Task 14
- Dal Task 13: la riga di sessione delle bacheche (scritte abbandonate, coda ferma, avvisi) non ha ancora la parte «`<n>` differenze da guardare» della decisione 26: aggiungila nella stessa riga sola (`test_session_line_notify_failures` mostra la forma attuale).
- D3: `tests/test_boardview.py` entra nei tuoi Files (fissa `WORK_FIELDS` senza `Macchina`). `Macchina` si manda solo per un lavoro rivendicato da questa macchina (`claim` da `start`/`adopt`, segno in `meta`): un lavoro aperto prima dell'aggiornamento resta senza `Macchina` finché non viene avviato o adottato; `Macchina` vuota non è una differenza. Test `test_unclaimed_work_has_no_machine`.
- D4: `tests/test_outbound_canaries.py` entra nei tuoi Files: un payload pulito di `align` in `CLEAN` (`set(CLEAN) == set(outbound.KINDS)`) e un caso dei canarini per payload e risultato di `align`.
- D8: la regola «nessun segnale per un lavoro ceduto» sta anche in `wait_signals` (Task 10), non solo in `_card`; `board align` chiama `wait_signals` senza i parametri facoltativi.
- D12: `align` va nel ramo di `cli._board` accanto a `telegram`.
- «svuotamento già in corso» è a `board_cli.py:190-192`.

## Task 15
- Dal giro di correzione del Task 13: il notificatore può uscire con `errors` (pochi passi falliti di fila) e `NotifyResult.sent` conta i messaggi partiti; costi da dire nella pagina con parole semplici: con il DB che non si scrive può arrivare un avviso in più a ogni ripartenza del notificatore (al più per 30 minuti); un guasto breve del DB proprio alla scadenza può far perdere l'avviso se non torni al computer.
- Dal Task 13: nella pagina d'uso `board notify-wait` (il notificatore che parte da solo, non da lanciare a mano), l'avviso dopo 2 minuti e la riga degli avvisi nella riga di sessione; `board telegram status` dice anche quando manca il token delle bacheche.
- `claude plugin validate --strict .`: vale «nessun avviso nuovo rispetto a main» (due avvisi noti: file in `bin/`, nessuna icona).
- D1 bis: nella pagina, con le parole semplici, che con un comando fermato da un subagente l'attesa (scheda in «Aspetta te», avviso dopo 2 minuti) dura finché il coordinatore non riprende, di norma alla fine del subagente.
- D1: rovescia la riga di `docs/uso/bacheche.md:146` (un hook di un subagente non chiude più l'attesa; costo nuovo: un subagente che cambia strada dopo il veto la lascia aperta finché il coordinatore non fa un hook) e `test_boards_page_effect_wait_subagent` (`tests/test_docs.py:225`).
- D3: «i dieci campi» (`docs/uso/bacheche.md:136`) diventano undici, con il caso dei lavori aperti prima dell'aggiornamento (senza `Macchina` finché non sono avviati o adottati).
- D14: `docs/uso/gestionale.md` prende il campo `notify` qui.
- Il passo 6 di setup non scrive `<programma> board telegram set` né `chat`: la regex di `tests/test_manifest.py:615` li tratterebbe da comandi del coordinatore. Le righe nuove stampate dal codice (`board telegram status`, `board status`, `board align`, codici) si confrontano con le pagine come fa già `tests/test_docs.py:210-222`.

## Task 16
- Dal giro di correzione del Task 14: nella spec la cessione vale anche per un lavoro non rivendicato (cede quando trova sulla scheda la `Macchina` di un altro), la cessione resta dopo la chiusura (la voce `board_reported` di un lavoro ceduto e chiuso resta `["other_machine"]`: la decisione 26 va scritta così), e `apply_align` scarta `status_moved` se la colonna locale è cambiata dopo la richiesta.
- Dal Task 15 (ruling rovesciata, vedi ledger): nella spec 12.2, una risposta solo in chat NON chiude l'attesa: il wrapper `hooks/run` esce prima di Python per un `UserPromptSubmit` senza `<task-notification>`, quindi `board_lead_seen:` non si scrive; l'attesa la chiude il primo comando o atto di Claude dopo, o l'approvazione; con sole letture o solo testo dopo lo stop resta, e l'avviso parte dopo 2 minuti. Togli dalla spec ogni frase che dica il contrario.
- Dalla revisione del Task 14: nella spec, tra i costi, che `board align` rilegge `BoardItems` intero per ogni lavoro, e che una `notify` messa in coda da `board align` parte al primo hook (K1), non subito.
- Dal giro di correzione del Task 13: nell'interfaccia e nella spec l'uscita `errors` del notificatore (accanto a `none`, `life`, `locked`, `no_token`), `sent` che conta i messaggi partiti, la memoria in processo dell'(`id`, `rev`) mandato, e i due costi N1 (un avviso in più per riavvio finché la scrittura del DB è guasta, fino a `stale`) e N2 (avviso perso con un guasto breve del DB alla scadenza e l'utente via) accanto alle decisioni 23 e 29.
- Dal Task 13: nella spec (rev 40) il notificatore `board notify-wait` (N1-N7, K1, lucchetto, timbro, uscita, `TOLLGATE_NOTIFY_TIMES`), la riga degli avvisi e il costo del doppio avviso come resta dopo il giro di correzione del Task 13.
- D1 bis e minori del Task 10: nella spec 12.2 i costi della regola del veto (con un veto nato in un subagente l'attesa dura finché il coordinatore non fa un hook, di norma alla fine del subagente; una seconda sessione con il veto di una sessione chiusa non lo supera finché non arriva un atto, un `phase_change`, `finish`, `sync` o un suo `session_start`); il costo della decisione 21 è di due letture dell'issue all'inizio di un'attesa, non una.
- D1: spec 12.2 «Le cose in attesa» e progetto di C 4.3 con la regola nuova del veto (solo un hook del coordinatore lo supera).
- Minori della parte 1: 32 e 41 (forma di `board_refused:` nella decisione 13 e nel docstring); i tre minori di testo della ri-revisione finale della parte 1 (spec `:1681` e progetto `:112` «il primo hook di quel subagente»; progetto `:98` frase ripetuta; storico della spec `:2439` senza le ruling F1, F5, F6).

## Revisioni in parallelo
- Il Task 11 si implementa mentre un revisore in sola lettura guarda il Task 10 (ammesso dalle istruzioni). Il Task 11 non tocca i file del Task 10 (`bin/tollgate_core/ghops.py`, `boards.py`, `ghdrain.py`, `bin/tollgate_hooks/runner.py` e i loro test, salvo `tests/test_board_cli.py`, in comune): se ti servisse cambiarne uno, fermati e riporta NEEDS_CONTEXT. Un eventuale giro di correzione del Task 10 parte solo dopo il tuo commit.
