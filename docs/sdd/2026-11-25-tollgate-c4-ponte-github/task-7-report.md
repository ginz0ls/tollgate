# Task 7: report dell'implementatore

**Status:** DONE. **Commit:** `250a5a5` «tollgate C4a: migrazione 8, coda delle scritture verso GitHub, tipi di voce e tipo di evento sync» (ramo `c4-ponte-github`, sopra `3785e4e`).

## Cosa ho implementato

- `bin/tollgate_core/db.py`: `SCHEMA_V8` (tabella `gh_queue` con le colonne e i `CHECK` della decisione 11, indice `gh_queue_due ON gh_queue(state, next_at)`, nessun `CHECK` su `kind`), `(8, SCHEMA_V8)` in `MIGRATIONS`. La copia `migrazione-8` la fa il meccanismo esistente.
- `bin/tollgate_core/events.py`: `"sync"` in `EVENT_TYPES`; nello stesso commit `sync` in fondo alla riga `**Tipi:**` della spec del nucleo 18.4 (solo quella riga). L'azione `sync` di `intents` e il comando `tollgate sync` non sono toccati.
- `bin/tollgate_analysis/outbound.py`: solo `TITLE_MAX = 256`, `TEXT_MAX = 2000`, `Kind(fields, required, key_fields, upsert)` (dataclass congelata) e `KINDS` con i dieci tipi. Tipi dei campi (decisione 19): `int` per i numeri delle issue (`item.issue`, `field_value.issue`, `assignee.issue`, `sub_issue.parent/child`, `blocked_by.issue/blocking`, `comment.issue`), `title` per i titoli e i nomi (`project.title`, i `project` dei tipi delle bacheche, `field.name`, `field_value.field`, `draft.title`, `issue.title`, gli `slot`), `text` per i corpi, `titles` per `field.options`, `enum:TEXT|NUMBER|DATE|SINGLE_SELECT`, `enum:issue|draft`, `enum:yes|no`, `value` per `field_value.value`. `required` = tutti i campi salvo `field.options` e `field_value.issue`. `upsert` `replace` per `draft`, `field_value`, `assignee`; `keep` per gli altri. Nessun import di tollgate e nessuna stringa che cominci con il nome di un altro pacchetto.
- `bin/tollgate_core/ghqueue.py`: `RETRY_DELAYS_S`, `MAX_ATTEMPTS`, `MAX_REJECTED`, `BLOCK_KEY`, `QueueItem` (congelata), `item_key`, `_enqueue` (privata, senza filtro), `due`, `mark_done`, `mark_failed` (con `count`, D2), `abandon` (D2), `retry`, `result`, `summary`, `block`, `set_block`, `clear_block`. Niente `submit` né `forbidden_now` (Task 8). Ogni scrittura in `db.tx`; `due`, `result`, `block` e `summary` fanno solo `SELECT` e girano anche con `ReadDb` (provato nei test).

Comportamenti, in breve:
- `_enqueue`: chiave nuova → `queued` (`pending`, `next_at` = ora). `keep` con la chiave già presente, in qualunque stato → `kept`. `replace`: payload uguale su `pending` o `done` → `kept` senza toccare niente; altrimenti `replaced`: payload nuovo, `rev + 1`, `state = pending`, `attempts = 0`, `error_class = NULL`; `next_at` = ora per una voce `done` o `abandoned`, invariato per una `pending` (tiene l'attesa in corso). Il confronto è sul JSON con `sort_keys`.
- `due`: le `pending` in ordine di `id`; in ogni gruppo (`repo_key`, `issue`) la prima non scaduta ferma le successive; `force` ignora le attese. Le voci `done`/`abandoned` non fermano niente.
- `mark_done(conn, id, rev, result, *, now)`: `UPDATE … WHERE id AND rev AND state = 'pending'`; `False` se il `rev` è vecchio (la voce resta `pending` con il payload nuovo).
- `mark_failed`: con `count` vero `attempts + 1`, poi `abandoned` se `attempts >= 8` o (`rejected` e `attempts >= 3`), altrimenti `next_at = ora + RETRY_DELAYS_S[min(attempts, 6) - 1]`; con `count = False` scrive solo `error_class` e `updated_at` e dà sempre `retry`. La classe la valida il `CHECK` (`IntegrityError`, la transazione si annulla). Id inesistente → `ValueError`.
- `retry(conn, None|id)`: solo le voci `abandoned`, tornano `pending` subito con zero tentativi; dà il numero.
- `summary`: `token` è lo stato di `boardtoken.status` (`present`/`absent`/`unsafe`, altro → `ValueError`). `off` con `no_token`/`unsafe_token` vince sul blocco (D23); con il token, `blocked` se c'è un `auth`/`auth_agent` o un `rate_limit` con `until` futuro (un `rate_limit` scaduto non blocca). `due` = `len(due(conn, now=now))`, cioè quante voci partirebbero adesso rispettando i gruppi; `last_done_at` = `max(updated_at)` delle `done`.
- `set_block(conn, reason, *, until, strikes)`: `until` è un `datetime` o `None`, salvato con `clock.fmt`; motivo fuori da `rate_limit|auth|auth_agent` → `ValueError`.

## TDD

RED: `python3 -B -m unittest tests.test_db tests.test_ghqueue tests.test_outbound tests.test_events tests.test_docs` (log in `task-7-red.log`):
```
ERROR: test_ghqueue (unittest.loader._FailedTest.test_ghqueue)      ImportError: cannot import name 'ghqueue'
ERROR: test_outbound (unittest.loader._FailedTest.test_outbound)    ImportError: cannot import name 'outbound'
FAIL: test_latest_version_is_8                                      AssertionError: 7 != 8
FAIL: test_migration_8_creates_gh_queue                             (nessuna colonna)
FAIL: test_migration_8_from_7_keeps_rows_and_backs_up               AssertionError: '7' != '8'
Ran 68 tests — FAILED (failures=3, errors=2)
```
GREEN: lo stesso comando, `Ran 98 tests … OK` (`task-7-green.log`); con anche `tests.test_layers tests.test_analysis_isolation`, `Ran 107 tests … OK` con `python3.11` e `python3`.

Prova di mutazione (a mano, file ripristinato e confrontato con `cmp`): ognuno di questi guasti fa fallire `tests.test_ghqueue`: `mark_done` senza la condizione su `rev`; `due` senza l'arresto del gruppo; chiave senza l'escape di `|`; `replace` che non dà mai `kept`; `summary` che ignora il token; `mark_failed` senza la regola dei tre `rejected`.

Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → Python 3.11.16 `Ran 4756 tests in 4492s OK (skipped=16)`; Python 3.13.5 `Ran 4756 tests in 3019s OK (skipped=14)`; `exit 0`; nessun «unclosed» (log `suite-task-7.log`).

## File cambiati

`bin/tollgate_core/db.py`, `bin/tollgate_core/events.py`, `bin/tollgate_core/ghqueue.py` (nuovo), `bin/tollgate_analysis/outbound.py` (nuovo), `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (solo la riga `**Tipi:**`), `tests/test_db.py`, `tests/test_ghqueue.py` (nuovo), `tests/test_outbound.py` (nuovo).

`tests/test_db.py` (D9): `test_latest_version_is_7` → `test_latest_version_is_8`; tolta l'asserzione sul 7 in `test_migration_7_adds_size_columns`; in `test_migration_7_from_6_keeps_rows_and_backs_up` la riapertura gira con `MIGRATIONS[:] = saved[:7]` (ripristinato nel `finally`), così `schema_version == "7"` e la copia `migrazione-7` restano vere. Nuova `MigrationV8Test` con `test_migration_8_creates_gh_queue` (colonne, NOT NULL, default, indice, chiave unica, `state = 'altro'` e `error_class` fuori elenco → `IntegrityError`, nessun `CHECK` su `kind`), `test_migration_8_from_7_keeps_rows_and_backs_up` (righe di `work_items` e di `meta` conservate, schema 8, copia `migrazione-8`), `test_fresh_db_makes_no_copy`.

## Scostamenti dal piano e perché

1. **Escape di `|` nei valori della chiave** (`item_key`): dentro un valore `|` diventa `%7C` e `%` diventa `%25`. Con la sola unione con `|` della decisione 12 due voci `field` diverse, `("a|b", "c")` e `("a", "b|c")`, avrebbero la stessa chiave e la seconda (`keep`) non partirebbe mai: è il rischio «una sostituzione persa». Per i valori senza `|` né `%` la chiave è identica a quella della decisione. Test: `test_item_key_separator_in_value_does_not_collide`. Se il controller preferisce la forma letterale, si toglie `_key_part` (una riga) e quel test.
2. **Sostituzione di una voce `pending`**: la decisione dice solo «sostituisce il payload»; io azzero anche `attempts` ed `error_class` e lascio `next_at`. Perché: con i tentativi del payload vecchio un payload nuovo potrebbe essere abbandonato al primo 422 (regola dei tre `rejected`); l'attesa in corso resta, perché dipende dallo stato di GitHub e non dal payload. Test: `test_replace_on_pending_resets_attempts_keeps_wait`.
3. **`replace` con lo stesso payload su una voce `abandoned`** dà `replaced` (torna `pending`): la decisione dà `kept` solo per `pending` e `done` e dice che `replace` rimette in `pending` una voce `abandoned`. Test: `test_replace_reopens_abandoned_even_with_same_payload`.
4. **`summary["due"]`** conta le voci che `due()` darebbe (gruppi rispettati), non tutte le `pending` scadute: è il numero che uno svuotamento manderebbe adesso. In `test_summary_counts` le due cose divergono (1 contro 2) e il test fissa la mia scelta.
5. Test in più rispetto all'elenco del brief: `test_new_item_is_queued_pending_and_due_now`, `test_enqueue_rejects_unknown_upsert`, `test_result_only_when_done`, `test_queue_item_fields`, `test_unknown_id`, `test_block_roundtrip`, `test_due_orders_by_id`, `test_item_key_unknown_kind`, `test_fields_required_and_key_fields`, `test_kind_is_frozen`, `test_limits`. I due test di D2 sono `test_mark_failed_without_count` e `test_abandon`.

## Cosa può andare storto, e il test

- **Sostituzione persa durante lo svuotamento:** `test_mark_done_with_stale_rev_stays_pending` (`rev` vecchio → `False`, resta `pending`, `due` dà il payload nuovo con `rev` 2); `test_assignee_last_request_wins`; `test_item_key_separator_in_value_does_not_collide`.
- **Un lavoro che salta l'ordine:** `test_group_order_blocks_behind_failure` (la voce 2 di A non parte dietro la 1 non scaduta, B, il gruppo del repo e lo stesso numero in un altro repo sì; poi in ordine; una voce abbandonata non ferma il gruppo); `test_force_ignores_next_at`; `test_due_orders_by_id`.
- **Una migrazione che rompe un DB a 7:** `test_migration_8_from_7_keeps_rows_and_backs_up`, più i test delle migrazioni precedenti ancora verdi.
- **Il testo d'un errore salvato:** `test_no_error_text_column` (nessuna colonna di testo per l'errore; `mark_failed` con un testo come classe → `IntegrityError` e la riga non cambia, anche con `count=False`).

## Autorevisione

- Completezza: tutte le firme del brief, D2, D9, D23; `"sync"` in `EVENT_TYPES` e nella spec nello stesso commit; niente `submit`/`forbidden_now`/filtro (Task 8). `ghops.py`, `ghcli.py`, `fakegh.py`, `board_cli.py` e il gate non toccati.
- Strati: `ghqueue` importa solo `tollgate_analysis.outbound`, `clock`, `db`; `outbound` solo `dataclasses` (`test_layers`, `test_analysis_isolation` verdi). `test_kinds_match_ops` importa `ghops` dal test.
- `ReadDb`: `due`, `result`, `block`, `summary` provati con `ReadDb`.
- Sicurezza: nessun token reale né forma di token; nei test solo `PROVA-123` dentro una stringa che il `CHECK` rifiuta. Nessuno stato vero, nessun `gh`, nessuna rete; nessun `__pycache__` nel commit.
- Stile: righe fino a 120 colonne come in `ghops.py`; commenti in italiano.

## Dubbi

- I quattro scostamenti sopra (escape, sostituzione su `pending`, `abandoned` con lo stesso payload, significato di `due` in `summary`): tutti piccoli, ognuno con il suo test, da confermare o rovesciare in revisione.
- `mark_done` lascia `attempts` com'è (conta solo i fallimenti): il `sync` `done` del Task 9 riporterà quindi i fallimenti precedenti, non il totale delle prove. `mark_failed` non riceve `rev`: un fallimento del payload vecchio arrivato dopo una sostituzione conta un tentativo sul payload nuovo (la firma del piano non porta `rev`).
- Una sostituzione lascia la colonna `result` della voce chiusa in precedenza; `result()` la nasconde finché la voce non torna `done`, e `mark_done` la riscrive.

## Fix round 1

**Commit:** `293e133` «tollgate C4a: coda, abbandono che tiene e stato delle voci nei fallimenti (giro 1 di revisione)», sopra `c39e542`. File toccati: `bin/tollgate_core/ghqueue.py`, `bin/tollgate_analysis/outbound.py`, `tests/test_ghqueue.py`, `tests/test_outbound.py` (nient'altro).

Cosa ho cambiato, punto per punto (secondo le decisioni del controller in `task-7-fix-1.md`):
- **I1:** con il payload uguale `_enqueue` dà `kept` in qualunque stato, anche `abandoned`. Una voce abbandonata si riapre solo con un payload diverso o con `retry`. Il test `test_replace_reopens_abandoned_even_with_same_payload` è sostituito da `test_abandoned_stays_with_same_payload`: tre `rejected` portano la voce ad `abandoned`, poi tre richieste con lo stesso payload danno `kept`; resta una sola riga, con `rev` 1, `attempts` 3 e `due` vuoto. Un payload diverso dà `replaced`.
- **I2:** `mark_failed` su una voce non `pending` dà `"ignored"` e non scrive niente (anche con `count=False`). La nuova firma è `abandon(conn, id, *, now, rev=None) -> bool`: abbandona solo con `state = 'pending'` e, se `rev` è dato, solo quel `rev`; dice se l'ha fatto. `mark_done` aveva già `state = 'pending'`. Un id inesistente dà ancora `ValueError`. Test: `test_writes_only_on_pending` (su una voce `done` dopo 7 fallimenti, e su una `abandoned`, `mark_failed`, `abandon` e `mark_done` non cambiano la riga, `result()` resta, `retry` dà 0) e `test_abandon_with_stale_rev_keeps_new_payload`. `test_abandon` ora verifica `True`, e `test_keep_ignores_existing` abbandona una voce `pending`.
- **m1:** il test `test_item_key_escapes_percent` (`50% a|b` → `50%25 a%7Cb`; `a%7Cb` diverso da `a|b`). La docstring del modulo ora dice che la chiave si calcola solo con `item_key`.
- **m2:** una sostituzione su una voce `pending` azzera `attempts` ed `error_class` e riparte subito (`next_at` = ora). Il test diventa `test_replace_on_pending_resets_attempts_and_restarts`: dopo sei `transient` l'attesa è oltre le 12 ore; dopo la sostituzione `next_at` è l'ora della richiesta e `due` dà la voce.
- **m3:** c'è una funzione interna `_due_rows(conn, now, force)` che dà (riga, payload) senza costruire `QueueItem`. La usano `due` (che costruisce gli item) e `summary` (che conta). Ho scelto la forma più semplice: **una voce con il payload illeggibile resta la testa ferma del suo solo gruppo**, come una voce non scaduta, anche con `force`. Gli altri gruppi partono e né `due` né `summary` sollevano. `_due_rows` legge il JSON del payload, perché una voce guasta va riconosciuta, ma non costruisce gli item. Test: `test_corrupt_payload_stops_only_its_group` (`due` dà solo il gruppo sano, anche con `force`; `summary` dà `pending` 3 e `due` 1).
- **m4:** `block()` rifiuta con `DbError` (il messaggio nomina `meta.gh_block`) un JSON guasto o che non è un oggetto, un `reason` assente o fuori elenco, `strikes` non intero (un `bool` è rifiutato), `until` che non è testo in formato data, e un `rate_limit` senza `until`. `active_block` e `summary` passano da `block` e danno quindi lo stesso `DbError`. Test: `test_corrupt_block_is_dberror`, con 10 forme guaste × 3 chiamate. **In più, per coerenza:** `set_block("rate_limit", until=None)` ora dà `ValueError`, altrimenti scriverebbe un blocco che `block()` rifiuta (assert aggiunto in `test_block_roundtrip`).
- **m5:** `active_block(conn, *, now) -> dict | None` è pubblica, e `summary` la usa. Test: `test_active_block` (con `ReadDb`; un `rate_limit` scaduto dà `None` ma `block()` lo rende ancora con `strikes` 3; `auth` è attivo anche dopo 99 giorni).
- **m6:** una sostituzione aggiorna `work`. Test: `test_replace_updates_work`.
- **m7:** `QueueCase.put` legge `KINDS[kind].upsert`. Nuovo test `test_repo_group_blocks_behind_failure`: due voci nel gruppo del repo (`issue` nullo), la prima ferma; parte solo la voce del lavoro 12, e `summary["due"]` vale 1.
- **m8:** `Kind.__post_init__` copia `fields` in un `MappingProxyType`, quindi i campi non si modificano nemmeno costruendo un `Kind` a mano. Test in `test_kind_is_frozen` (`TypeError`). Nell'annotazione `fields` è ora `Mapping[str, str]`.

TDD. RED con `python3 -B -m unittest tests.test_ghqueue tests.test_outbound` (`task-7-fix-1-red.log`): `Ran 40 tests — FAILED (failures=14, errors=6)`. Falliscono `test_abandoned_stays_with_same_payload`, `test_keep_ignores_existing`, `test_replace_on_pending_resets_attempts_and_restarts`, `test_replace_updates_work`, `test_abandon`, `test_writes_only_on_pending`, `test_abandon_with_stale_rev_keeps_new_payload`, `test_active_block`, `test_corrupt_payload_stops_only_its_group`, `test_corrupt_block_is_dberror` (10 sottocasi) e `test_kind_is_frozen`. `test_item_key_escapes_percent` e `test_repo_group_blocks_behind_failure` erano verdi già prima: sono test di copertura chiesti dai minori m1 e m7, non di difetti. Il controllo di `set_block` ha avuto il suo RED a parte (`test_block_roundtrip` FAILED, poi OK).
GREEN con `python3.11` e con `python3`: `tests.test_ghqueue tests.test_outbound tests.test_db tests.test_events tests.test_docs tests.test_layers tests.test_analysis_isolation` → `Ran 115 tests … OK` (`task-7-fix-1-green.log`).
Suite con `PYTHONWARNINGS=error::ResourceWarning tests/run` (`suite-task-7-fix-1.log`): Python 3.11.16 `Ran 4778 tests in 3969s OK (skipped=16)`, Python 3.13.5 `Ran 4778 tests in 2747s OK (skipped=14)`, `exit 0`, nessun «unclosed».

Dubbi:
- Su una voce non `pending`, `mark_failed` dà `"ignored"` prima di guardare la classe, quindi una classe fuori elenco lì non dà `IntegrityError`, perché non c'è nessuna scrittura.
- Per i Task 8 e 9 restano valide le note della revisione: il «primo `retry`» non si riconosce da `attempts == 1`, e ora `abandon` va chiamato con il `rev` del `QueueItem`.
