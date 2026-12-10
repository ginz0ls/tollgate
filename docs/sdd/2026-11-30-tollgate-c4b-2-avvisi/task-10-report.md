# Task 10 (C4b-2): report dell'implementatore

**Status:** DONE_WITH_CONCERNS
**Commit:** `034010a` tollgate C4b-2: assegnazione come segnale, com'era salvato prima di scrivere, scheda del repo dopo l'assegnazione

## Cosa ho fatto

### `bin/tollgate_core/ghops.py`
- `_assignees(cl, repo, issue)`: legge gli assegnati con `issue_get` ogni volta (mai in `Clients.cache`).
- `assignee_prepare(cl, target, payload) -> dict | None`: `_args`, poi `_own_repo` (decisione 18), poi con `on = yes` `{"was_present": <login dell'agente tra gli assegnati>}`; con `on = no` `None`.
- `set_assignee(cl, repo, issue, on, *, prepared=None)`: con `yes` legge gli assegnati e fa `POST` solo se il login manca (e verifica la risposta come prima); con `no` toglie solo se `prepared["was_present"] is False` e il login c'è (rilettura); senza «prima» o con `was_present` vero nessuna chiamata. Risultato `{"number", "assigned"}` come in C4a.
- `_run_assignee`: `_args`, controllo di `on`, `_own_repo` **prima** di ogni lettura o scrittura dell'issue, poi `set_assignee(..., prepared=t.prepared)`. `OPS["assignee"]` prende `prepare=assignee_prepare`.

### `bin/tollgate_core/ghdrain.py`
- `AFTER_DONE = {"assignee": _repo_card_after}`: `_repo_card_after` dà solo `item_key("repo_card", repo_key, None, {"main": boardview.MAIN_TITLE})`, non può sollevare (M2).
- `CLEARS_PREP = {"assignee": payload.on == "no"}`: in `_one`, nella transazione di `mark_done`, `ghqueue.clear_prep(conn, item.key)` per un `no` che va `done`. Un abbandono non lo cancella.
- Import di `boardview` (strato `tollgate_analysis`, ammesso; `test_layers` verde).

### `bin/tollgate_core/boards.py`
- D1 (F1): `LEAD_SEEN_PREFIX = "board_lead_seen:"`, `lead_seen(conn, session, *, now)` scrive `{"at"}`; `_effect_veto` legge quella chiave al posto di `session_seen` (b) e, per (a), solo gli eventi del lavoro dei tipi in `LEAD_EVENTS = ("act", "session_start", "phase_change", "base_realigned", "finish_check")` (tupla chiusa, con un test).
- `wait_signals(conn, state, cfg, repo_key, work_row, *, now, progress=None, session=None, answered=None, memory=None) -> list[SubmitResult]` (firma D8): salta un lavoro ceduto (`_ceded`: `other_machine` in `meta` `board_reported`, forma della decisione 26); turno ed episodio da `boardview.wait_episode` su `wait_items` (con `phase_seq` = `seq` dell'ultimo `phase_change` verso la fase attuale); memoria = `ghqueue.peek` della voce `assignee`; regole della decisione 20 (episodio maggiore, nessuna voce o voce a `no` → `yes` con l'episodio; turno dell'agente e voce a `yes` → `no` con l'episodio della voce); `progress.signals += 1` per ogni `assignee` `queued`/`replaced`.
- `refresh`: il giro è in `_round`; per ogni lavoro guardato (chiusi e aperti, con o senza scheda, con o senza `project_board`) chiama `wait_signals` con `answered` e `memory` del giro (minore 29 m3: niente seconda lettura di `answered`). F2 (D15): se alla fine del giro `last_event_seq` è cambiato, il giro si rifà una volta con il `seq` nuovo (le voci dei chiusi restano quelle dal `board_seen` di partenza). F4: `effect_wait` conta per tutti i lavori aperti (era già così; ora voluto, con il test).
- `RefreshProgress` e docstring del modulo aggiornati.

### `bin/tollgate_hooks/runner.py`
- `_lead_seen(conn, state, event, hook_event, now)` accanto a `sessions.touch`: solo senza `agent_id`, non per `SubagentStop`, solo con `boardtoken.status` `present`; ogni eccezione va in `board-errors.log` (come `refresh`), l'esito dell'hook non cambia.

## Test

Nuovi (`tests/test_ghdrain.py`, classe `AssigneeTest`, su `fakegh`): `test_assignee_foreign_repo_not_sent`, `test_assign_never_sent_then_no`, `test_assign_prepare_failed_then_no`, `test_assign_prepared_post_not_sent_then_no`, `test_assign_applied_then_500_replaced_by_no` (`api_500_after` sul `POST`), `test_assign_applied_then_500_user_was_present`, `test_assign_ok_then_no`, `test_assign_keeps_user_assignment`, `test_assign_retried_keeps_first_prep`, `test_assign_abandoned_keeps_prep`, `test_unassign_applied_then_500_retry`, `test_yes_then_no_same_drain_rereads`, `test_no_abandoned_retry_unassigns`, `test_repo_card_after_assignment_existing_row`, `test_after_done_raising` (M2), `test_after_done_has_no_chains` (M3).

Nuovi (`tests/test_boards.py`): classe `SignalTest` con `test_wait_start_assigns`, `test_wait_end_unassigns`, `test_no_signal_while_wait_stays`, `test_new_episode_without_agent_turn` (svuotamento su `fakegh` nel processo: un solo `POST`), `test_effect_request_assigns`, `test_abandoned_effect_does_not_block_signals`, `test_wait_signal_for_small_work`, `test_ceded_work_has_no_signal`, `test_signal_after_recent_drainer`, `test_two_hooks_refresh_rereads`, `test_reopen_keeps_card_at`; in `ClosingFlowTest` `test_abandon_with_open_question_unassigns`, `test_close_while_waiting_unassigns` (`tollgate sync` vero, hook dopo, svuotamento: «prima» cancellato, issue non assegnata); in `CardValuesTest` `test_lead_events_closed`; in `HookTest` `test_subagent_hook_keeps_effect_wait` (al posto di `test_subagent_hook_ends_effect_wait`), `test_lead_hook_ends_effect_wait`, `test_lead_seen_error_keeps_hook`.

Cambiati (sequenze attese, non il tipo di voce; D6): `test_ghops.test_assignee_on_and_off` (con `Target.prepared`, il login del `Viewer` dell'agente con un `board_viewer` diverso, un solo `POST`); `test_ghdrain`: `test_drain_sends_due_in_order`, `test_drain_stops_group_after_failure`, `test_refilter_before_call`, `test_agent_calls_pin_github_com`, `test_passes_until_no_untried`, `test_passes_stop_when_nothing_sent` (l'issue 99 nei dati del finto, così rifiuta solo il `POST`), più tre che D6 non elencava: `test_after_done_reopens` e `test_assignee_resent_by_recheck` (sequenze nuove), `test_hook_does_not_wait_for_drain` (`sleep_s` da 10 a 7: le chiamate sono quattro, non due, e devono stare nei 40 s dell'attesa). `test_boards.test_wait_items_effect_veto_superseded` (regola D1). `test_board_cli.test_sync_prints_summary`: l'issue 99 nei dati del finto (prima passava per caso: la lettura dell'issue assente finiva come rete assente). `test_outbound_canaries.test_boards_canaries`: `submitted` da 12 a 13 (la voce `assignee` in più, controllata dai canarini come le altre): file fuori dai miei Files, conseguenza diretta.

### RED
Copia di `HEAD` prima del task (`git archive 9a9478f` in una cartella temporanea `/tmp/tollgate-red-*`, poi cancellata) con i miei file di test:
```
python3 -B -m unittest tests.test_ghdrain.AssigneeTest tests.test_boards.SignalTest tests.test_boards.ClosingFlowTest.test_abandon_with_open_question_unassigns tests.test_boards.ClosingFlowTest.test_close_while_waiting_unassigns tests.test_boards.CardValuesTest tests.test_boards.HookTest.test_subagent_hook_keeps_effect_wait tests.test_boards.HookTest.test_lead_hook_ends_effect_wait tests.test_ghops.ReadFirstTest.test_assignee_on_and_off
Ran 35 tests in 27.073s
FAILED (failures=22, errors=12)
```
(registro intero in `task-10-red.log`). L'unico verde era `test_no_signal_while_wait_stays`, vuoto sul codice vecchio: l'ho rafforzato (la voce `yes` deve esserci) dopo la corsa. Il RED di `test_lead_seen_error_keeps_hook` è il primo giro della suite: `tests.test_check_session.QueueLineTest.test_unexpected_error_keeps_session_start` rosso (`'#7' not found in ''`: `boardtoken.status` che solleva faceva cadere l'hook), log in `suite-task-10-giro1.log`.

### GREEN
```
python3 -B -m unittest tests.test_ghops tests.test_ghdrain tests.test_boards tests.test_board_cli tests.test_outbound_canaries tests.test_layers
Ran 248 tests in 480.373s
OK
```
(`task-10-green.log`, prima della protezione di `_lead_seen`; dopo, `tests.test_check_session tests.test_boards.HookTest`: 32 test OK.)

Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `suite-task-10.log`:
```
== Python 3.11.16
Ran 5031 tests in 2502.632s
OK (skipped=16)
== Python 3.13.5
Ran 5031 tests in 2248.749s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel registro.

## Scostamenti dal piano e perché

1. **Due letture per l'inizio di un'attesa, non una.** La decisione 21 dice che `run` con `yes` aggiunge il login «se manca» e che con un episodio nuovo «`run` non scrive niente» (`test_new_episode_without_agent_turn`: nessun `POST` in più); con `no` toglie «se il login c'è». Senza una lettura in `run` non si distingue un ritentativo dopo un `POST` non applicato da un episodio nuovo con il login già messo da tollgate (il «prima» è lo stesso), quindi `run` rilegge sempre. Il primo `yes` fa così `issue_get` in `prepare` e `issue_get` in `run`. Il costo scritto nella decisione 21 era «una lettura in più per ogni inizio d'attesa»: sono due. Un'alternativa a una lettura sola (passare a `run` gli assegnati letti da `prepare` nella cache, presi una volta) va contro «gli assegnati non si tengono mai in `Clients.cache`»; non l'ho fatta.
2. **Tre test esistenti in più di quelli misurati in D6** (`test_after_done_reopens`, `test_assignee_resent_by_recheck`, `test_hook_does_not_wait_for_drain`), conseguenza del punto 1 e della regola «`no` senza «prima» non chiama niente». Per `test_after_done_reopens` la voce riaperta ora parte (lettura dell'issue) ma non rimanda il `POST`, perché il login c'è già: l'ho scritto nel test.
3. **`LEAD_EVENTS`**: D1 elenca «atto dell'utente, `session_start`, `phase_change` e i tipi dei comandi in `_COORDINATOR_ONLY`». Ho tenuto solo i tipi che nel codice nascono **soltanto** da comandi del coordinatore o dall'utente: `base_realigned` (`sync`, `approve rebase`) e `finish_check` (`finish`, `sync`). Ho escluso i tipi che i comandi del coordinatore scrivono ma che nascono anche dagli hook (e quindi da un subagente): `task_change`, `level_change`, `size_decided`, `review_cycle`, `finding`, `scope_registered`, `block_*`, `spec_audit_round`, `merge_detected` (anche da `open-pr`, che non è in `_COORDINATOR_ONLY`; arriva comunque con un `phase_change`). `phase_change` resta perché lo dice la scelta, anche se `apply` e `register_plan` lo scrivono anche da un hook.
4. **`_ceded`** legge `meta` `board_reported` nella forma della decisione 26 (`{"<id del lavoro>": [codici]}`, `other_machine`): la chiave e i codici li scrive il Task 14; `REPORTED_KEY` è in `boards`.
5. **`_lead_seen` protetto**: non era nel testo di D1; senza, un errore di `boardtoken.status` faceva cadere l'hook (test esistente di `test_check_session` rosso). Va in `board-errors.log`, come `refresh`.
6. Minore 24: `_repo_card` di `ghops` non l'ho toccato (O1 sta in `ghdrain`), quindi la lettura di `found["id"]` resta.

## Autorevisione
- Brief e carry: Interfaces (firme di `assignee_prepare`, `set_assignee`, `wait_signals`, `AFTER_DONE`), D1 (con i due test con il nome chiesto), D6, D8 (firma, `answered` una volta, `progress`, ceduto), D15 (F2 con il test chiesto, F4 con `test_wait_signal_for_small_work`), M2 e M3, `_own_repo` prima di `prepare` e di `run`: fatti. `outbound.py`, `docs/` e `tests/test_docs.py` non toccati.
- Sicurezza: il payload `assignee` ha solo numeri; nessun token, chiave o testo libero nuovo; i test usano solo `fakegh` e `PROVA-123`; nessun processo staccato (nei test nuovi `_spawn` è sostituito, e lo svuotamento è nel processo del test).
- Strati: `ghdrain` importa `boardview` (`tollgate_analysis`), come già `ghops`; `boards` non nomina lo svuotatore.

## Dubbi
- Le due letture per l'inizio d'attesa (scostamento 1): se il controller preferisce una lettura sola, serve una scelta sul passaggio di ciò che `prepare` ha letto a `run`.
- `LEAD_EVENTS` (scostamento 3): se la scelta dell'utente voleva tutti i tipi scritti dai comandi in `_COORDINATOR_ONLY`, la tupla va allargata, ma allora un subagente potrebbe superare il veto (per esempio con un `task_change` al suo avvio).
- `test_hook_does_not_wait_for_drain`: con 4 chiamate da 7 s lo svuotatore finisce in circa 28 s sui 40 dell'attesa; sotto carico il margine è più stretto di prima (20 s su 40).

## Fix round 1

**Commit:** `e5cdb0a` tollgate C4b-2: la scheda del repo riaperta dopo l'assegnazione rilegge RepoCard nello stesso svuotamento (sopra `e50a2b7` del Task 11; i suoi file non toccati).

### I1: cosa ho cambiato
- `bin/tollgate_core/ghops.py`, `set_assignee`: dopo un `assignees_add` riuscito (anche verificato) e dopo un `assignees_remove`, `cl.cache.pop(("repo_card", *repo), None)`, come fa `_ensure_status_options` per le opzioni di Status. Senza scrittura (login già presente, `no` senza «prima» o con `was_present` vero) la cache resta: niente `RepoCard` in più. Docstring aggiornato.

### Test che coprono la modifica
- Nuovo `tests/test_ghdrain.py::AssigneeTest.test_repo_card_same_drain_rereads_count`. La `repo_card` è in coda con l'`id` più basso e l'`assignee` `yes` va nello stesso svuotamento. Risultato atteso: due `RepoCard` nel registro di fakegh, l'ultimo dopo il `POST`, e «Aspettano te» a 1 sul finto. Poi la scheda viene sostituita (tiene l'`id`) e arriva il `no`: due `RepoCard`, l'ultimo dopo il `DELETE`, e «Aspettano te» a 0. Aiuto nuovo: `AssigneeTest.waiting`.
- `tests/test_boards.py::ClosingFlowTest.test_close_while_waiting_unassigns`: adesso mette prima in coda una scheda del repo di una fase precedente, così la sua riga ha l'`id` più basso, come nel caso reale. Asserisce «Aspettano te» a 1 dopo lo svuotamento dell'attesa e a 0 dopo quello della chiusura. Senza la scheda già in coda il test non riproduceva I1: la riga `assignee` aveva l'`id` 1 e la scheda il 2. Aiuto nuovo: `BoardsCase.waiting`.

### Comandi e uscite
RED (`task-10-fix-1-red.log`):
```
python3 -B -m unittest tests.test_ghdrain.AssigneeTest.test_repo_card_same_drain_rereads_count tests.test_boards.ClosingFlowTest.test_close_while_waiting_unassigns
FAIL: test_repo_card_same_drain_rereads_count ... AssertionError: 1 != 2      (un solo RepoCard)
FAIL: test_close_while_waiting_unassigns ... AssertionError: 0 != 1           («Aspettano te» rimasto a 0)
Ran 2 tests in 5.001s
FAILED (failures=2)
```
GREEN (`task-10-fix-1-green.log`):
```
python3 -B -m unittest tests.test_ghops tests.test_ghdrain tests.test_boards
Ran 202 tests in 192.892s
OK
```
Suite (`suite-task-10-fix-1.log`, `PYTHONWARNINGS=error::ResourceWarning tests/run`):
```
== Python 3.11.16
Ran 5048 tests in 2278.340s
OK (skipped=16)
== Python 3.13.5
Ran 5048 tests in 2261.746s
OK (skipped=14)
exit 0
```
Nessun «unclosed».

### Dubbi
Nessuno nuovo. Valgono ancora quelli del primo giro: le due letture all'inizio dell'attesa, `LEAD_EVENTS` e il margine di `test_hook_does_not_wait_for_drain`.
