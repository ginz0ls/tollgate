# Task 7: la madre chiusa da tollgate — report

Stato: DONE. Commit `5635e11` «tollgate C5: la madre si chiude dopo il merge dell'ultima fetta» (ramo `c5-fette`, padre `af4bfbc`).

## Cosa hai fatto

`slicing.advance` (`bin/tollgate_core/slicing.py`) ha un passo nuovo dopo quello dei piani, come dice la decisione 8:

- `_merged(conn, repo_key)` è un solo `SELECT`. Prende le chiavi `slice_plan:<id>` e `slice_of:<id>` dei lavori del repo che sono in fase `closed` e hanno un evento `merge_detected`. Le prende anche quando il piano è `complete`, e anche per un lavoro con solo `slice_of:`, cioè senza il piano della madre su questa macchina.
- `_close_parent(...)` lavora su un lavoro alla volta:
  - per il lavoro madre il `child` è S1, se nota (`issues[1]`);
  - per un lavoro fetta il `child` è l'issue del lavoro, solo se la madre è nota;
  - con `close_sent` già vero, o senza `child`, non fa niente;
  - altrimenti fa `ghqueue.submit("parent_close", issue=<issue del lavoro unito>, payload {"issue": N, "child": child, "n": n}, work=<lavoro unito>)` e, nella stessa `tx`, segna `close_sent` vero nella chiave di quel lavoro. Lo segna solo se la voce è accettata (`queued`, `kept`, `replaced`).
- Con la coda spenta vale l'uscita di `queue_on` già presente: 0 e nessun segno. La voce arriva al primo `advance` dopo che il token torna.
- Una chiave illeggibile non ferma gli altri lavori. Alla fine sale il primo `DbError`, come per i piani.
- Ho aggiornato il docstring del modulo e quello di `advance`. `prstate.detect` non è cambiato.

## Test, con evidenza RED e GREEN

Test nuovi:
- `tests/test_slicing.py`, classe `ParentCloseTest`:
  - `test_merge_of_last_slice_queues_parent_close`
  - `test_merge_of_mother_queues_parent_close` (con il piano `complete`)
  - `test_merge_of_slice_without_s1_queues_nothing` (S1 in coda, poi abbandonata; anche `slice_of` con la madre nulla)
  - `test_abandoned_slice_queues_nothing` (fetta `abandoned`, madre `closed_unmerged`)
  - `test_parent_close_queued_after_queue_was_off` (token tolto e poi rimesso, più `OFF_CFG`)
  - `test_parent_close_for_slice_without_local_plan_queued_once` (due `advance`, una voce; il secondo `advance` non scrive niente)
  - `test_bad_slice_key_does_not_stop_parent_close`
- `tests/test_sync.py`, classe `SliceMergeTest`, con `FlowLab`, `fakegh`, il comando vero `sync.sync` dal worktree di ogni lavoro, `merge_pr_closing` (D13) e `board_cli.sync` dalla cartella del repo:
  - `test_parent_close_after_second_merge_closes`: dopo la fetta 1 la madre resta aperta (`incomplete`, found 2, open 1); dopo la fetta 2 è `closed` con `completed`; un altro `board sync` non mette niente in coda.
  - `test_parallel_slices_merged_out_of_order_close_mother`: spec `1. Prima / 2. Seconda / 3. Terza (dopo 1)`, merge nell'ordine 1, 3, 2. La madre si chiude solo dopo la 2.
  - D5: il `board sync` che crea e collega le sotto-issue fa `forces == [True, False]`, cioè primo svuotamento `force` e poi senza.

RED (`task-7-red-slicing.log`, `task-7-red-sync.log` in W):
```
python3 -B -m unittest -v tests.test_slicing.ParentCloseTest
... 5 FAIL (merge_of_last_slice, merge_of_mother, without_local_plan, after_queue_was_off, bad_slice_key: 0 != 1 / nessuna voce)
2 ok (abandoned, without_s1: sono test di guardia, già veri senza il codice)
FAILED (failures=5)

python3 -B -m unittest -v tests.test_sync.SliceMergeTest
AssertionError: Lists differ: [] != [('done', {'closed': False, 'reason': 'incomplete', ...})]
('open', None) != ('closed', 'completed')
FAILED (failures=3)
```
La preparazione dei test end-to-end (piano, creazione e collegamento, merge e `sync`) è passata già in RED. Il fallimento arrivava solo dove manca `parent_close`.

GREEN (`task-7-green.log`):
```
python3 -B -m unittest -v tests.test_slicing tests.test_sync.SliceMergeTest
Ran 51 tests in 5.651s
OK
python3 -B -m unittest tests.test_slicing tests.test_sync
Ran 82 tests in 42.636s
OK
```

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `W/suite-task-7.log`:
- Python 3.11.16: `Ran 5253 tests in 3054.197s`, `OK (skipped=16)`
- Python 3.13.5 (`python3`): `Ran 5253 tests in 3027.100s`, `OK (skipped=14)`
- `exit 0`. Nessun «unclosed» né ResourceWarning nel log.

La suite copre anche il commit `af4bfbc` del Task 6. `l2acts`, `boards` e `board_cli` sono verdi.

## File cambiati

- `bin/tollgate_core/slicing.py`: `advance` (passo nuovo), `_merged`, `_close_parent`, i docstring
- `tests/test_slicing.py`: import di `events`, classe `ParentCloseTest`
- `tests/test_sync.py`: import nuovi, costante `SLICE_CFG`, classe `SliceMergeTest`

## Scostamenti

- Le PR dei test end-to-end hanno il corpo `Closes #Sk` scritto a mano (`open_pr` del test). La riga `Closes #S1` di `open-pr` arriva con il Task 8, e qui il soggetto è la chiusura della madre.
- Il lavoro madre del banco è un `FlowLab` in `execution` con `set_pr`, non `pr_open_lab`, perché `detect` chiude da qualunque fase. Le fette 2 e 3 sono lavori con un worktree proprio (`git worktree add`) e `record_slice_of`.
- Il banco su github.com (togliere `insteadOf`, impostare `repo_key`) è scritto in linea in `SliceMergeTest.setUp` e non importato da `test_boards.github`: `test_boards` importa già `test_sync` e l'import sarebbe circolare.
- Ho aggiunto un test che il brief non elenca, `test_bad_slice_key_does_not_stop_parent_close`. Fissa il contratto di `advance` («un valore illeggibile non ferma gli altri») per il passo nuovo.

## Autorevisione

- Brief e decisione 8:
  - una voce per lavoro, con `close_sent` nella sua chiave;
  - `issue` e `work` di `submit` sono quelli del lavoro unito;
  - la voce parte anche con il piano `complete` o assente;
  - niente voce per un lavoro abbandonato o chiuso senza merge;
  - niente voce senza S1 o con la madre nulla;
  - con la coda spenta niente voce e niente segno.
- Review Focus 1: la madre non si chiude prima che tutte le n fette siano chiuse. Lo provano i due test end-to-end con `fakegh` (`incomplete` fino all'ultima).
- `test_complete_plan_not_reread` e `test_advance_is_quiet_when_nothing_changes` restano verdi: il passo nuovo legge solo `work_items`, `meta` ed `events`, e scrive solo quando mette una voce.
- Nessun token né titolo non fidato in argomenti o log: il payload ha solo numeri. Niente rete, niente `gh` vero. Le cartelle temporanee sono quelle di `FlowLab` e `board_token`, chiuse con `addCleanup`.

## Dubbi

- `_merged` rilegge a ogni `advance`, quindi a ogni hook attraverso `boards.refresh`, le chiavi di fetta di tutti i lavori chiusi con merge del repo, anche quelle con `close_sent` già vero. Il filtro su `close_sent` è fatto in Python: il codice non usa json1 di SQLite, e `json_extract` su un valore guasto farebbe fallire tutta la query. È una lettura SQL in più a ogni `advance`, con una decodifica JSON per ogni lavoro-fetta chiuso: poco, ma cresce con la storia del repo.
- Una madre che ha `close_sent` falso e S1 che diventa nota solo dopo il merge (`board retry` della fetta 1) mette la voce in quel momento. In quel caso la PR aveva `Closes #N` e la madre è già chiusa, quindi `close_parent` dà `already`. È innocuo.

## Giro 1

Commit `de158f6` «tollgate C5: la madre chiusa da tollgate, correzioni della revisione» (padre `5635e11`, senza amend).

**I1 (`slicing.py`).** `_merged` è diventata `_closed_slices`. La query non tocca più `events`: legge solo le chiavi di fetta dei lavori chiusi del repo, con due ricerche per chiave primaria in `meta` per ogni lavoro. Poi `_close_parent` decodifica e scarta i lavori con `close_sent` vero o senza `child`. Solo per i candidati rimasti cerca `merge_detected` (`_merge_detected`: `SELECT 1 … LIMIT 1` sull'indice `events_work`). La decisione 8 resta tutta com'era, e anche la tolleranza ai valori guasti.
Test nuovo: `test_parent_close_reads_events_only_for_candidates`. Un lavoro chiuso con merge e senza chiave di fetta ha tre eventi `commit`. Una fetta unita ha già la sua voce. Al secondo `advance`, `set_trace_callback` non vede nessuna istruzione che nomini `events`.

**I2 (`test_sync.py`).** `SliceMergeTest.setUp` mette `GIT_ALLOW_PROTOCOL=file` nello stesso `mock.patch.dict` dell'ambiente del banco, come `test_boards.py:119`. Con una regressione, un `git fetch` di `sync` verso github.com fallisce senza uscire in rete.

**M1.** In coda a `test_merge_of_slice_without_s1_queues_nothing`: `ghqueue.retry` della voce di S1 abbandonata, poi S1 creata (11). Il primo `advance` dopo dà 2: il collegamento di S1 e `parent_close (7, 11, 2)` con `issue` = N e `work` = la madre. `close_sent` diventa vero.

**M2.** Tolto l'import di `tests.test_ghops._row`. Al suo posto c'è un helper locale `github_row` in `test_sync.py`.

**M3.** Non toccato: si scrive in `limiti.md` nel Task 12, come chiede la revisione.

RED (`W/task-7-fix1-red.log`):
```
python3 -B -m unittest -v tests.test_slicing.ParentCloseTest
test_parent_close_reads_events_only_for_candidates ... FAIL
AssertionError: Lists differ: ["SELECT w.id AS work, w.issue AS issue, m[295 chars]key"] != []
Ran 8 tests  FAILED (failures=1)
```
Il test di M1 è passato già in RED: il caso funzionava, mancava solo il test che lo fissa, come ha verificato il revisore.

GREEN (`W/task-7-fix1-green.log`):
```
python3.11 -B -m unittest tests.test_slicing tests.test_sync   Ran 83 tests in 43.888s  OK
python3    -B -m unittest tests.test_slicing tests.test_sync   Ran 83 tests in 42.626s  OK
```
La suite completa non l'ho lanciata, come da istruzioni: la copre il task successivo.

**Dubbio rimasto.** Resta un candidato «a vita»: una fetta abbandonata o chiusa senza merge che ha `close_sent` falso e un `child` noto. Per lei, a ogni hook, parte una lettura indicizzata di `events` che non trova `merge_detected`. Restringere la query con `closed_reason = 'merged'`, che solo `prstate.detect` scrive insieme all'evento, la toglierebbe. Non l'ho fatto perché la decisione 8 nomina l'evento come criterio.
