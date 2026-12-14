# Task 5: il produttore delle fette (report dell'implementatore)

Commit `94f31f9` «tollgate C5: il produttore delle fette», ramo `c5-fette`, su `cbe2bd0`.

## Cosa ho fatto

Nuovo modulo `bin/tollgate_core/slicing.py` (sta in `tollgate_core`; importa solo `outbound`, `specdoc`, `boardtoken`, `ghqueue`, `db`: niente `ghops`, `ghcli`, `boards`, niente strati sopra).

- `PLAN_PREFIX = "slice_plan:"`, `OF_PREFIX = "slice_of:"`; lo schema della decisione 4 con tutte le chiavi (`v`, `repo_key`, `mother`, `spec`, `n`, `deps`, `fallback`, `issues`, `failed`, `linked`, `blocked`, `cards`, `close_sent`, `complete`). Chiavi di `deps` e `issues` come testo in `meta`, intere in memoria: la conversione la fanno `_decode_plan` / `_encode_plan`. `blocked` come `"k:j"`. `slice_of:` con `v`, `mother`, `k`, `n`, `deps`, `close_sent`.
- Lettura: chi scrive (`plan_slices`, `advance`, `pending_cards`, `mark_cards`, `record_slice_of`) dà `db.DbError` con il nome della chiave (`il campo meta.slice_plan:<id> del DB …`) per JSON guasto, forma diversa, campi mancanti, versione diversa da 1; chi legge soltanto (`pr_target`, `first_issue`, `slice_info`) non solleva mai.
- **`queue_on(conn, state, cfg, repo_key)`** (D7): token `present`, `[board] enabled`, `outbound.repo_slug` non nullo, repo non in `ghqueue.foreign(conn)`. **La firma ha `conn` come primo argomento** (serve per `ghqueue.foreign`), come previsto da D7. È la stessa condizione di `boards.board_on` (`boards.py:520-523`), che non ho toccato.
- `PlanResult(outcome, queued, removed, fallback)` e `plan_slices(...)`: ordine `off` (coda spenta, D15 compreso) → `off` con meno di due voci e nessun piano → `not_mother` con `slice_of:` → in un `db.tx`: per ogni k da 1 a n la voce `issue` (`issue` di `submit` = N, `work` = lavoro madre, `slot` `fetta k`, titolo `<titolo> (fetta k/n)` accorciato a 256 tagliando il titolo, corpo `Fetta k di n del lavoro #N.\n\ntollgate: fetta k/n di #N`), poi `slice_plan:`. Titolo rifiutato (`skipped` con problemi) → subito il ripiego `Fetta k di n` e k in `fallback`; una k già in `fallback` usa direttamente il ripiego. Una `submit` che dà `off`, o `skipped` senza problemi, annulla la transazione (eccezione interna `_Off`) e dà `off`. Unione con il piano già scritto (decisione 14): `removed` = le k da n+1 al vecchio n, con il numero da `issues` o, se manca, dal risultato della voce; `deps` = unione vecchie ∪ nuove per k ≤ n; `failed` potato a k ≤ n; `complete` torna falso; zero voci con un piano → n = 1, `deps` = `{"1": []}`.
- `advance(...)`: con la coda spenta 0 e nessuna lettura di `meta` oltre `foreign`. Per ogni piano non `complete` dei lavori del repo (join `work_items` × `meta`, così un piano guasto di un altro repo non ferma questo), in un `db.tx`: numeri dalle voci `issue` `done` (`issues`), `failed` per `done` senza numero (`FOREIGN_RESULT`), `abandoned` o voce assente, via da `failed` quando la voce è di nuovo `pending` o `done` con numero; `sub_issue` (N, Sk) appena Sk è noto (`linked`); `blocked_by` (Sk, Sj) per le dipendenze con j > 1, appena Sk e Sj sono noti (`blocked`); `complete` ricalcolato. `meta` si riscrive solo se il piano codificato cambia. Ritorna le voci con esito `queued`. Niente passo di chiusura (Task 7).
- `SliceTarget(issue, parent, k, n, state)` e `pr_target(...)` (decisione 7), dettagli negli scostamenti.
- `pending_cards(conn, repo_key)` → `(lavoro madre, N, k, Sk)` per k ≥ 2 in `linked` con numero, non in `cards`; D11: le Sk con un lavoro locale nello stesso repo si saltano e si segnano subito in `cards`. `mark_cards(conn, work_id, ks)`.
- `record_slice_of(conn, work_id, *, mother, k, n, deps)`: madre e k nulli insieme o noti insieme, k ≤ n; tiene il `close_sent` già scritto; `ValueError` sugli argomenti sbagliati.
- `record_plan_from_github(conn, work_row, *, n, issues, deps, spec)` (decisione 18): campo per campo come la decisione (`failed` = 1..n non riconosciute, `linked` = `cards` = riconosciute, `blocked` = tutte le coppie di `deps`, `fallback` vuoto, `close_sent` falso, `complete` vero; `deps` vuote senza spec).
- `first_issue(conn, work_row)` e `slice_info(conn, work_row)` (decisione 15).
- `tests/test_outbound_canaries.py`: `COVERED_PRODUCERS` prende `tollgate_core/slicing.py`; nuovo `test_slicing_canaries`.

## Test

File: `tests/test_slicing.py` (37 test, nuovo) e `tests/test_outbound_canaries.py` (`test_slicing_canaries`).

Tutti quelli del brief: `test_plan_queues_one_issue_per_slice`, `test_plan_off_without_token` (con il caso D15 del repo `foreign`, il repo non di github.com, `enabled = false`, token assente), `test_plan_single_slice_without_plan_is_off`, `test_plan_slices_is_atomic`, `test_title_fallback_when_rejected`, `test_title_truncated_to_256`, `test_advance_links_and_blocks`, `test_advance_waits_for_numbers`, `test_advance_marks_failed_without_number`, `test_advance_is_quiet_when_nothing_changes` (con `set_trace_callback`: nessun `INSERT/UPDATE/DELETE/REPLACE`), `test_complete_plan_not_reread` (nessuna istruzione SQL su `gh_queue`, e controllo positivo che `meta` si è letto), `test_reapprove_merge`, `test_pr_target_states` (più tre test separati per `failed`, `sub_issue` `abandoned`, `meta` illeggibile, uno per la fetta k > 1 e madre nulla, uno per il piano ricostruito), `test_failed_slice_recovers_after_retry`, `test_advance_off_marks_nothing`, `test_pending_cards` (con il caso D11), `test_record_plan_from_github`, `test_bad_meta_is_db_error_for_writers`, `test_slicing_canaries`.

In più: `test_queue_on_matches_submit` (D7: `queue_on` falso ↔ `submit` `off` o `skipped` senza problemi, per `enabled = false`, remoto locale, altro host, token non sicuro, token assente; vero ↔ `queued`), `test_queue_on_false_for_foreign_repo`, `test_slicing_does_not_reach_the_network` (AST: niente `ghops`, `ghcli`, `boards`, `ghdrain`, `telegram`, `subprocess`, `socket`, `urllib`, strati sopra), `test_off_wins_over_not_mother` (decisione 16), `test_first_submit_off_writes_nothing`, `test_plan_keeps_written_dependencies`, `test_reapprove_adds_only_new_slice` (n da 3 a 4: una voce sola, per la fetta 4), `test_reapprove_unions_dependencies`, `test_reapprove_down_to_zero_or_one_entry`, `test_advance_blocks_written_dependencies`, `test_advance_only_plans_of_the_repo`, `test_first_issue`, `test_slice_info`, `test_record_slice_of`.

**RED** (`python3 -B -m unittest tests.test_slicing`, log in `W/task-5-red.log`):
```
ImportError: cannot import name 'slicing' from 'tollgate_core' (…/bin/tollgate_core/__init__.py)
Ran 1 test in 0.000s
FAILED (errors=1)
```
`test_slicing_canaries` l'ho scritto dopo il modulo: alla prima corsa è fallito per un errore del test (cercavo fra i canarini «strutturali» anche `CANARINO-1` e `CANARINO-3`, che non lo sono); corretto l'elenco. Per provare che il caso scatta davvero ho fatto una mutazione temporanea, senza toccare i file (`mock.patch` di `slicing._issue_payload` che aggiunge il titolo al corpo): il test fallisce con 8 errori «il corpo non è il testo fisso» (log in `W/task-5-mutation.log`).

**GREEN** (`python3 -B -m unittest tests.test_slicing tests.test_outbound_canaries tests.test_layers`, anche con `python3.11`; log in `W/task-5-green.log`):
```
Ran 65 tests in 17.069s
OK
```

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `W/suite-task-5.log`:
```
== Python 3.11.16
Ran 5219 tests in 3423.653s
OK (skipped=16)
== Python 3.13.5
Ran 5219 tests in 2999.457s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log (`grep -ci unclosed` → 0). `test_submit_callers_are_covered` verde.

## File cambiati

- `bin/tollgate_core/slicing.py` (nuovo, 502 righe)
- `tests/test_slicing.py` (nuovo)
- `tests/test_outbound_canaries.py` (`COVERED_PRODUCERS`, import, `test_slicing_canaries`)

## Scostamenti e scelte dove il brief lascia spazio

1. **`queue_on` ha `conn` come primo argomento** (D7 lo prevede): `queue_on(conn, state, cfg, repo_key)`.
2. **`plan_slices` non ripassa dal filtro le fette già note.** Per ogni k salta la `submit` se k è già in `issues` o se la voce `issue` della fetta c'è già in coda, in qualunque stato (`peek`). Così una nuova approvazione con un titolo cambiato non registra `sync` rifiutati per fette che non si ricreano (la voce è `keep`), e su una madre ricostruita da `adopt` (nessuna voce, `issues` da GitHub) crea solo le fette mancanti invece di rimettere in coda anche quelle note. Il conteggio `queued` resta quello delle voci nuove.
3. **`SliceTarget.issue`** è l'issue che la riga `Closes` nominerebbe: S1 solo per la fetta 1 `ready`, N (l'issue del lavoro) per `pending` e `fallback`; per un lavoro fetta, l'issue del lavoro. Così i `None` restano solo per il piano (o lo `slice_of:`) illeggibile, come dice il brief. Il Task 8 può usare `target.issue` direttamente per `Closes` e per `slice.issue`.
4. **`pr_target` per un lavoro fetta con la madre nota è sempre `ready`, anche con la coda spenta** (lettura letterale di «per k > 1 sempre `ready`»): la riga `Closes` è comunque l'issue del lavoro. Vale anche per un `slice_of:` con k = 1 (per esempio S1 adottata), trattata come le altre fette. Uno `slice_of:` illeggibile → `fallback` con i `None`.
5. **`pr_target`, S1 nota solo dal risultato della voce**: se `advance` non ha ancora girato, S1 si legge anche dal risultato della voce `issue` `done`; senza voce `sub_issue` e senza 1 in `linked` è `fallback` (la decisione 7 dà `pending` solo con voci `pending`; il Task 8 chiama `advance` prima).
6. **Voce `sub_issue` (N, S1) `done` con `FOREIGN_RESULT`** non conta come collegata: `fallback`.
7. **Ripiego anch'esso rifiutato** (caso quasi impossibile: il nome della macchina o dell'utente uguale a «Fetta»): nessuna voce, la k va in `failed`, il piano non diventa `complete`. Non c'è un test dedicato.
8. **`advance`: una k con la voce assente** va in `failed` (come l'ultimo caso); una k la cui voce è tornata `pending` (dopo `board retry`) esce da `failed`.
9. **Fette tolte in `meta`**: `issues` tiene anche le k oltre il nuovo n (così una fetta che torna riprende la sua sotto-issue); `deps` e `failed` si limitano a k ≤ n, e `complete` guarda solo 1..n. `fallback`, `linked`, `cards` restano come sono.
10. **`record_plan_from_github`**: `blocked` prende tutte le coppie di `deps`, anche quelle verso la fetta 1 (lettura letterale della decisione 18); `advance` comunque non considera mai le coppie con j = 1. Le `issues` con k fuori da 1..n sono `ValueError`.
11. **`mark_cards` senza piano** non fa niente.

## Autorevisione

- Brief e carry del Task 5: tutte le firme presenti; D7 (`queue_on` e test che lo lega a `submit`), D11 (`pending_cards` salta e segna), D15 (`off` sul repo `foreign`, caso in `test_plan_off_without_token`), conversione delle chiavi in testo: fatti. La voce di carry su `claim_board` riguarda `boards.claim`, che non ho cambiato; i messaggi d'errore di `slicing` contengono solo nomi di chiavi e testo fisso, mai un titolo.
- Titoli non fidati: il titolo va solo nel campo `title` del payload `issue`, passa da `normalize` e `check` dentro `submit`; corpo e `slot` sono testo fisso con numeri; in `meta` e negli eventi nessun titolo (provato dal caso dei canarini e da `test_title_fallback_when_rejected`).
- Atomicità: una `submit` che solleva annulla le voci e il piano; con una transazione già aperta del chiamante `db.tx` si unisce (come `submit`).
- Niente `__pycache__` nel commit; righe ≤ 120 caratteri.
- Il modulo è di 502 righe, più del previsto per un modulo solo, ma ogni funzione è una delle interfacce del brief o la loro convalida di `meta`.

## Dubbi

- I punti 2, 3 e 4 degli scostamenti sono letture mie dove il brief non dice: in particolare `SliceTarget.issue` per `pending`/`fallback` (N) e `ready` con la coda spenta per un lavoro fetta. Se il Task 8 li vuole diversi, sono una riga ciascuno.
- `queue_on` duplica la condizione di `boards.board_on`; `boards` non può essere importato da `slicing` (strati), mentre `boards.board_on` potrebbe chiamare `slicing.queue_on`. Non l'ho fatto: fuori dal task.
- `advance` apre una transazione (`BEGIN IMMEDIATE`) per ogni piano non `complete` anche quando non cambia niente: nessuna scrittura, ma prende il lucchetto per un attimo a ogni hook finché il piano non si completa.

## Giro 1 di correzione

Commit `7696c83` «tollgate C5: il produttore delle fette, correzioni della revisione» su `94f31f9`. File: `bin/tollgate_core/slicing.py`, `tests/test_slicing.py`.

### Cambi

- **Important 1.** Le chiavi numeriche di `meta` (`deps`, `issues`, le due parti delle coppie di `blocked`) si leggono con `_slice_number`. Una chiave valida ha solo cifre ASCII decimali (`isascii()` e `isdecimal()`), al più 3, e vale almeno 1. Una chiave fuori forma è un `DbError` con il nome della chiave, prima di arrivare a `int()`. In più `_read_plan` e `_read_of` catturano `(DbError, ValueError)`. Test `test_odd_keys_are_unreadable` con sei casi: `²` in `issues`, in `deps` e in `blocked`, una chiave di 5000 cifre in `issues` e in `blocked`, `1000`. Lo verifica su `pr_target` (`fallback` con i `None`), `slice_info` e `first_issue` (`None`), `advance` e `pending_cards` (`DbError` con il nome della chiave).
- **Important 2.** `test_queue_on_matches_board_on` confronta `slicing.queue_on` e `boards.board_on` su tutte le combinazioni: token presente, non sicuro e assente; `enabled` vero e falso; repo di github.com, repo segnato `foreign`, remoto locale, altro host, slug incompleto. C'è anche un controllo positivo. `boards.py` non è cambiato.
- **Minor 3.** `advance` e `pending_cards` saltano un piano illeggibile, finiscono gli altri e alla fine sollevano il primo `DbError`. Test `test_bad_plan_does_not_stop_the_others`: il piano guasto è quello del lavoro più vecchio, che si legge per primo. Il piano dopo si collega (3 `sub_issue`) e fa il suo passo D11 in `cards`.
- **Minor 4.** Il docstring di `plan_slices` dice che il chiamante non deve avere una transazione aperta. Con `conn.in_transaction` vero la funzione dà `ValueError` («plan_slices va chiamata fuori da una transazione aperta»): la connessione è in autocommit (`isolation_level=None`, `db.py:313`), quindi il controllo è affidabile. Test `test_plan_refuses_open_transaction`: niente in coda, niente piano, poi riesce fuori dalla transazione.
- **Minor 5.** `PlanResult.fallback` non comprende le k in `failed`. Test `test_fallback_title_also_rejected`: con un nome della macchina uguale a «Fetta» sono rifiutati sia il titolo sia il ripiego. Risultato `queued` con 0 voci e `fallback` vuoto; nessuna riga in coda; nel piano `failed` = `fallback` = [1, 2] e `complete` falso; 4 `sync` rifiutati.
- **Minor 6.** `_check_of` chiede `n` quando la madre è nota. Vale per `record_slice_of` (`ValueError`) e per la lettura di `slice_of:` (`DbError` per chi scrive, illeggibile per chi legge). È un caso in più in `test_record_slice_of`.
- **Minor 8.** `record_plan_from_github` dà `ValueError` («il lavoro ha già un piano a fette locale…») se il piano c'è già; il controllo e la scrittura stanno in una transazione. Casi in più in `test_record_plan_from_github`: il piano resta identico. Il caso con le fette fuori da 1..n ora usa un lavoro senza piano.
- Il Minor 7 non è cambiato, come chiesto.

### Test

RED (`python3 -B -m unittest tests.test_slicing`, log in `W/task-5-fix1-red.log`): `Ran 42 tests`, `FAILED (failures=6, errors=5)`. Fallivano `test_odd_keys_are_unreadable` (cinque `ValueError` più il caso `1000`), `test_record_plan_from_github`, `test_record_slice_of` (madre senza n), `test_bad_plan_does_not_stop_the_others` (`0 != 3`), `test_fallback_title_also_rejected` e `test_plan_refuses_open_transaction`. `test_queue_on_matches_board_on` è una guardia: è verde da subito, perché oggi le due funzioni coincidono.

GREEN (log in `W/task-5-fix1-green.log`):
```
for py in python3.11 python3; do PYTHONWARNINGS=error::ResourceWarning $py -B -m unittest tests.test_slicing tests.test_outbound_canaries tests.test_layers; done
== python3.11
Ran 70 tests in 11.939s
OK
== python3
Ran 70 tests in 11.721s
OK
```
Come chiesto, la suite completa non l'ho rilanciata.
