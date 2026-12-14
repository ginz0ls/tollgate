# Task 2 — report dell'implementatore

## Cosa ho fatto

- `bin/tollgate_hooks/apply.py` (`_plan`): `scope.register_plan(..., advance=False)` e `sizes.decide` stanno ora nello stesso `db.tx` (si uniscono alla transazione aperta, `db.py:233-246`); dopo il commit, se `d["advance"]`, `phases.set_phase(conn, state, work, "execution", "advance", ...)`, come `scope.py:63-64` e `l2acts.approve_plan` (`l2acts.py:243-265`). Aggiunto `db` all'import da `tollgate_core`. Commento aggiornato (il vecchio diceva «niente transazione attorno»).
- `bin/tollgate_flow/start.py` (`claim_board`): cattura `Exception` (prima solo `sqlite3.Error`, `db.DbError`, `ValueError`, `OSError`); la nota resta «bacheca non aggiornata: …». Docstring con la decisione 20 di C5. `KeyboardInterrupt` e `SystemExit` continuano a propagarsi (non sono `Exception`). Vale anche per `adopt`, che chiama la stessa funzione (`adopt.py:400`).
- `bin/tollgate_core/board_cli.py`: `CONFIRM = ("sì", "si")`, commento che dice che la decisione 20 di C5 supera la decisione 4 di C4a. Il confronto resta `.strip().lower()` (maiuscole accettate come prima).

## Test

Nuovi:
- `tests/test_check_post_edit.py::PlanSizeTest.test_plan_registration_and_size_are_atomic`: `apply.sizes.decide` sostituito per sollevare `sqlite3.OperationalError`; dopo l'eccezione fase `plan`, `plan_sha` e `plan_path` nulli, scope vuoto, nessun task, nessun evento `scope_registered`, nessuna transazione aperta.
- `tests/test_check_post_edit.py::PlanSizeTest.test_plan_sets_phase_after_commit`: una spia su `phases.set_phase` registra, al momento della chiamata, `conn.in_transaction` e il numero di eventi `size_decided` e `scope_registered`: deve essere `[(False, 1, 1)]` (una sola chiamata, fuori dalla transazione, con taglia e piano già confermati); poi fase `execution` e l'evento della taglia con `cause == "plan"` e 2 task.
- `tests/test_start.py::StartBoardTest.test_claim_board_unexpected_error_is_a_note`: `flow_start.boards.claim` sostituito per sollevare `KeyError`; `start` dà `OK`, il lavoro #7 è creato, una riga contiene «bacheca non aggiornata: ».
- `tests/test_board_cli.py::TelegramChatTest.test_confirm_accepts_si_without_accent`: per `si`, `SI` e `Sì`, `token remove` (token cancellato), `telegram chat` (chat salvata), `telegram remove` (chiave e chat cancellate) finiscono con 0. Sta in `TelegramChatTest` perché è l'unica classe con gli aiuti di tutti e tre i comandi (`token_remove` chiamato direttamente).

Modificati (D1): i tre elenchi dei rifiuti (`RemoveTest.test_remove_needs_tty_and_confirm`, `TelegramTest.test_telegram_remove_both`, `TelegramChatTest.test_chat_saves_and_sends_test`) non contengono più `si` e `SI`; restano `no`, vuoto, `EOFError` (e `KeyboardInterrupt` dove c'era). Il commento «Decisione 4: la conferma è solo `sì`» ora rimanda alla decisione 20 di C5.

### RED

`python3 -B -m unittest tests.test_board_cli`: `FAILED (failures=6)`, i sei subTest `si`/`SI` × tre comandi (`Sì` passava già: `.lower()` dà `sì`).

`python3 -B -m unittest tests.test_check_post_edit.PlanSizeTest`: `FAILED (failures=2)`:
- atomico: `('execution', 'aaaa…', 'docs/superpowers/plans/p.md') != ('plan', None, None)` (piano registrato e fase avanzata nonostante l'errore della taglia);
- dopo il commit: `[(False, 0, 1)] != [(False, 1, 1)]` (la fase passava prima della taglia).

`python3 -B -m unittest tests.test_start.StartBoardTest.test_claim_board_unexpected_error_is_a_note`: `FAILED (errors=1)`, `KeyError: 'scheda'` propagato da `start`.

### GREEN

`python3 -B -m unittest tests.test_board_cli tests.test_check_post_edit tests.test_start tests.test_adopt`: `Ran 217 tests in 212.379s — OK`.

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `suite-task-2.log`:
- Python 3.11.16: `Ran 5157 tests in 4000.029s` — `OK (skipped=16)`;
- Python 3.13.5 (`python3`): `Ran 5157 tests in 3360.770s` — `OK (skipped=14)`;
- `exit 0`; nessun «unclosed» nel log.

Commit: `8719fe4 tollgate C5: plan in una transazione, claim_board senza interruzioni, conferma con si`.

## File cambiati

- `bin/tollgate_core/board_cli.py`
- `bin/tollgate_flow/start.py`
- `bin/tollgate_hooks/apply.py`
- `tests/test_board_cli.py`
- `tests/test_check_post_edit.py`
- `tests/test_start.py`

## Scostamenti

- Nessuno sul comportamento. I test di `_plan` chiamano `apply.apply` con un `record("plan", ...)` scritto dal test (come `test_level_op_with_same_or_lower_level_does_not_decide_size`), non passano dall'hook: serve per sostituire `sizes.decide` nello stesso processo.
- Il test della conferma prova anche che `telegram chat` con `si` salva la chat (oltre al codice 0).

## Autorevisione

- Completezza: le tre modifiche del brief e le due voci di `carry.md` (D1 con i tre elenchi e il commento di `board_cli.py:36`; `set_phase(..., "execution", "advance")` fuori dalla transazione).
- `set_phase` rifiuta una transazione aperta (`phases.py:204-206`): la chiamata è dopo il `with db.tx`, provato dalla spia.
- Il produttore del record (`post_edit.py:42`) manda sempre `advance=True`; il ramo `advance` falso resta per compatibilità con il record.
- Nessun chiamante di `_plan` apre una transazione attorno (prima `register_plan` con `advance` chiamava già `set_phase` dallo stesso punto).
- `claim_board`: un errore a metà di `boards.claim` dentro un suo `db.tx` fa il rollback lì; fuori da una transazione non resta niente di aperto.
- Nessun `__pycache__`, nessun file nuovo, nessun token né dato reale nei test.

## Dubbi

- Nessuno bloccante. I documenti che dicono «solo `sì`» (skill e spec) li aggiorna il Task 12; in `bin/` non resta nessun testo che lo dica (i prompt dicono «Scrivi sì per confermare», che resta giusto).
