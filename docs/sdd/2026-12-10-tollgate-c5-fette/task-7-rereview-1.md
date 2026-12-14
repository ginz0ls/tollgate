# Task 7: la madre chiusa da tollgate — ri-revisione del giro 1

Commit `de158f6` (padre `5635e11`), pacchetto `review-5635e11..de158f6.diff`. Ri-revisore: Fable.

Controlli fatti, tutti su una copia `git archive de158f6` resa repo in `/tmp/tollgate-rev-*` (cancellata), con `python3 -B`, `HOME` temporanea, stato `TempState`, nessuna rete:
- test mirati `tests.test_slicing.ParentCloseTest` e `tests.test_sync.SliceMergeTest`: 10 test, OK;
- piano delle due query nuove (`EXPLAIN QUERY PLAN`);
- costo del candidato «a vita» (fetta abbandonata, `close_sent` falso, 300 eventi);
- chiave `slice_of:` guasta di una fetta abbandonata.

Il report nomina i test che coprono la correzione e ne mostra l'uscita: RED in `task-7-fix1-red.log` (1 fallito, quello nuovo, con la query vecchia nel messaggio), GREEN in `task-7-fix1-green.log` (83 test sui due interpreti). Le affermazioni del report corrispondono al diff.

### Verdetti sui rilievi

**I1. `_merged` scorre gli eventi di ogni lavoro chiuso del repo a ogni hook** — INDIRIZZATO.
- `bin/tollgate_core/slicing.py:415-423`: `_closed_slices` non nomina più `events`. Piano: `SCAN w`, poi `SEARCH m USING INDEX sqlite_autoindex_meta_1 (key=?)`.
- `slicing.py:425-427` (`_merge_detected`) e `:444`: il merge si cerca per ultimo nella catena `or`, quindi solo con `close_sent` falso e `child` noto. Piano: `SEARCH events USING INDEX events_work (work=?)`.
- Test `tests/test_slicing.py:590-606` (`test_parent_close_reads_events_only_for_candidates`): a regime nessuna istruzione nomina `events`; era rosso prima della correzione (`task-7-fix1-red.log`).
- Decisione 8, punto per punto, invariata: passo a parte per ogni lavoro, `close_sent` nella chiave del lavoro, `submit` e segno nella stessa `tx`, `issue` e `work` del lavoro unito, piani `complete` e lavori senza piano, coda spenta, niente voce senza merge (`test_abandoned_slice_queues_nothing` verde), niente voce senza S1 o con madre nulla.
- Tolleranza ai valori guasti: il `try/except` di `advance` (`slicing.py:405-409`) non è cambiato; `test_bad_slice_key_does_not_stop_parent_close` verde. Vedi però il Minor nuovo sotto.
- Ruling del controller (fetta abbandonata candidata a vita): il costo è davvero una lettura indicizzata. Misura con 300 eventi e nessun merge: `_merge_detected` 0,04 ms, `advance` intero 0,32 ms. La lettura scorre i soli eventi di quel lavoro (l'indice è `(work, seq)`, il tipo non c'è), non quelli del repo. Niente da segnalare.

**I2. Banco su github.com senza `GIT_ALLOW_PROTOCOL=file`** — INDIRIZZATO.
- `tests/test_sync.py:571-573`: la variabile è nello stesso `mock.patch.dict` dell'ambiente del banco, prima di ogni comando git del test; stessa forma di `tests/test_boards.py:119`. Niente dopo la toglie (`:578-579` toglie solo le variabili dei token, dei ritardi e del `kick`).

**M1. Manca il test «S1 nota dopo il merge»** — INDIRIZZATO.
- `tests/test_slicing.py:543-549`: `ghqueue.retry` della voce di S1, S1 creata (11), `advance` dà 2, voce `parent_close (7, 11, 2)` con `issue` N e `work` la madre, `close_sent` vero.

**M2. Import di `_row` privato da `test_ghops`** — INDIRIZZATO.
- `tests/test_sync.py`: la riga dell'import non c'è più; nel file non resta nessun `gh_issue` né `_row`. Al suo posto `github_row` (`:553-557`), usato a `:589`.

**M3.** Rinviato al Task 12: non verificato.

### Danni nuovi nel diff della correzione

- **Minor — `bin/tollgate_core/slicing.py:415-423` e `:437-444`.** Una chiave `slice_of:` illeggibile di una fetta chiusa **senza merge** (abbandonata) ora fa sollevare `DbError` ad `advance` a ogni hook. Prima la query con `EXISTS` non la leggeva. Provato sulla copia: «il campo meta.slice_of:2 del DB non è un JSON leggibile». È lo stesso contratto di M3 (una riga in `board-errors.log`, gli altri lavori vanno avanti), ma su un caso più largo: M3 parlava di «un lavoro unito». Non serve cambiare il codice: nel Task 12 la riga di `limiti.md` deve dire «di un lavoro chiuso», non «di un lavoro unito».

Nessun Critical, nessun Important.

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
