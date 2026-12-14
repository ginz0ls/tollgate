# Task 6: report dell'implementatore

Commit `ac7b08c` «tollgate C5: approve spec crea le sotto-issue attraverso la coda», ramo `c5-fette`, sopra `7696c83`.

## Cosa ho fatto

**`bin/tollgate_flow/l2acts.py` (`approve_spec`)**
- Subito dopo la lettura della spec in HEAD, `specdoc.slice_entries(text)`. Un `SliceFormatError` diventa `Refused("<motivo>: correggi `## Fette previste` e rilancia <programma> audit prepare")`. Così non si scrive nessun `spec-approval.md` e la fase resta quella di prima, con le bacheche accese o spente (decisione 3).
- Dopo `set_phase` (quindi fuori dalla transazione di taglia e fette) c'è `_slice_lines`, che chiama **sempre** `slicing.plan_slices`:
  - eccezione (`Exception`): la riga «sotto-issue non messe in coda: <motivo>», più `_issue_proposal` solo con più di una fetta (decisione 21);
  - `off`: `_issue_proposal` come oggi, solo con più di una fetta;
  - `not_mother`: il testo della decisione 16. La madre si legge con `slicing.slice_info`. Se è nota: «questo lavoro è la fetta k di #N: le fette nuove le pianifica la madre #N con una nuova approvazione». Se è nulla o illeggibile: «questo lavoro è partito come fetta: tollgate non crea sotto-issue» più la proposta a testo;
  - `queued`: con più di una fetta, la riga «sotto-issue delle fette in coda: <queued> (le crea tollgate su GitHub; `/tollgate:board status` per vederle). Dopo il merge di questa fetta avvia ogni altra fetta con il comando qui sotto, al posto di #<numero> la sua sotto-issue (i numeri li trovi sotto l'issue #N)». Seguono `briefs.DATA_NOTE` e il recinto (`briefs.fence`) con il solo `/tollgate:start #<numero> --spec "<path>"`. Poi una riga per ogni fetta di `fallback` (solo numeri) e le righe `removed` (decisione 14). Se il numero non è noto: «fetta k tolta: la sua sotto-issue non è ancora su GitHub; se compare sotto l'issue #N, chiudila tu se non serve».

**`bin/tollgate_core/boards.py`**
- `board_on` ora è `return slicing.queue_on(conn, state, cfg, repo_key)`. Il test di equivalenza del Task 5 resta verde.
- `_slices`, il passo delle fette di `refresh`. Gira dopo `board_on` e **prima** dell'uscita «nessun evento nuovo». Contiene `slicing.advance` e poi, solo con `[board] project_board`, `slicing.pending_cards`. Per ogni riga (lavoro, N, k, Sk) chiama `submit_card(..., work_issue=N, target_issue=Sk, {Status: Da fare}, work=lavoro madre, progress=...)`, poi `slicing.mark_cards`. La fetta si segna anche se il filtro rifiuta la scheda (la memoria dei rifiuti non la ripropone), non se la coda ha detto `off`. `advance` e `pending_cards` stanno in due `try` separati: un piano guasto in `advance` non ferma le schede dei piani buoni. Ognuno prende solo `Exception` e la scrive in `board-errors.log` con `ghdrain.log_error(state, e, (), now)`, importato localmente (D12). Le voci messe in coda dal passo si sommano a `RefreshResult.submitted`, anche nell'uscita rapida.
- La scheda di S1 (decisione 19) è in `_work_card`. Dopo la scheda del lavoro manda lo stesso `Status` sulla scheda di `slicing.first_issue(conn, work_row)` (gruppo N, `target_issue` S1), quando S1 è nota. La usano il giro di `refresh` (`_round`, al posto della chiamata diretta a `_card`) e, attraverso il nuovo `submit_work_card`, `board align` (`board_cli.py`, al posto di `submit_card`).

**`bin/tollgate_core/board_cli.py` (`sync`)**
- La firma ora è `sync(state, cwd=None, *, out, err)`. L'ordine:
  1. `_token_ready`;
  2. `_align_repo` solo con `cwd`. Fuori da un repo `err` riceve solo la sua riga;
  3. `advance`, poi fino a `SYNC_DRAINS = 3` svuotamenti: solo il primo è `force=True`, il secondo e il terzo `force=False` (D5). Si continua finché l'`advance` dopo lo svuotamento mette in coda qualcosa.
- Il ciclo si ferma al primo `locked` (uscita 0, con la riga di riepilogo dei passi già fatti se ce ne sono) o al primo `blocked` (uscita 1, con la riga del blocco). La riga di riepilogo è una sola, con `done`, `retry`, `abandoned` e `skipped` sommati (`dataclasses.replace` sul `DrainResult`).
- `_advance` apre e chiude un suo DB. Un errore stampa la riga «bacheche: fette non avanzate: <motivo>» su `err` e vale 0.
- Senza `cwd` (le chiamate di `test_ghdrain`, `test_adopt` e `test_outbound_canaries`) il comportamento è quello di prima.

**`bin/tollgate_core/cli.py`**: `board sync` riceve `Path.cwd()`.

## Test, con evidenza RED e GREEN

Test nuovi:
- `tests/test_l2acts.py`, `ApproveSpecSlicesTest`: `test_approve_three_slices_queues_issues`, `test_approve_refuses_bad_dependencies` (dipendenza in avanti e numerazione pigra, con e senza token), `test_approve_on_spec_started_work_plans_nothing`, `test_approve_on_spec_started_work_off_keeps_text_proposal`, `test_reapprove_keeps_issues_adds_new_lists_removed`, `test_reapprove_down_to_one_slice_lists_removed`, `test_approve_survives_planner_error` (3 fette e 1), `test_approve_single_slice_with_token_queues_nothing`, `test_approve_message_has_no_titles_outside_fence` (in coda, errore del produttore, spento; titoli con percorso di casa, `$(...)` e un carattere di formato).
- `tests/test_boards.py`, `SliceCardsTest`: `test_refresh_advances_without_new_events`, `test_refresh_advance_error_is_logged` (anche `pending_cards`, e `runner._Timeout` che passa), `test_refresh_queues_slice_cards` (con e senza `project_board`), `test_adopted_mother_does_not_queue_slice_cards`, `test_slice_one_card_follows_mother_status` (`In corso`, poi `Fatto`), `test_slice_one_card_follows_mother_from_board_align`.
- `tests/test_board_cli.py`:
  - `QueueCommandsTest`: nel `setUp`, `mock.patch.object(Path, "cwd", lambda: self.tmp)`, mai `os.chdir`. Test nuovi: `test_sync_dispatch_passes_cwd` e `test_board_sync_outside_repo`;
  - `test_sync_prints_summary`: aggiornate le attese di `err` (riga `OUTSIDE`) alle righe di riepilogo, lucchetto e blocco. Resta uguale l'attesa del token assente;
  - `AlignCommandTest`: `test_board_sync_creates_and_links_in_one_run` (con `fakegh`: un solo `board sync` crea S1..S3, le collega, scrive `blocked_by` 3 dopo 2; svuotamenti `[True, False]`; riga «7 scritte») e `test_board_sync_loop_stops` (al più tre svuotamenti, `force` solo il primo, stop senza nuove voci, `locked`, blocco, errore di `advance`).
- Invariato e verde: `test_three_slices_propose_issues_and_start_spec`.

RED: tre lanci con `python3 -B -m unittest`, log nel workspace.
- `task-6-red-l2acts.log`: `FAILED (failures=8, errors=2)`, 9 test. Falliscono tutti salvo `test_approve_single_slice_with_token_queues_nothing` e `test_approve_message_has_no_titles_outside_fence`: senza codice nuovo erano già vere, e fanno da guardia.
- `task-6-red-boards.log`: `FAILED (failures=6, errors=1)`, 6 test.
- `task-6-red-board-cli.log`: `FAILED (failures=1, errors=8)`, 18 test. Gli errori sono `TypeError` sulla firma di `sync`; il fallimento è `test_sync_prints_summary`.

GREEN:
- `python3 -B -m unittest tests.test_l2acts tests.test_boards tests.test_board_cli tests.test_slicing tests.test_layers tests.test_cli tests.test_outbound_canaries` → `Ran 318 tests ... OK` (`task-6-green.log`).
- `tests.test_ghdrain tests.test_adopt tests.test_docs` → `Ran 136 tests ... OK`.

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `suite-task-6.log`:
- Python 3.11.16: `Ran 5243 tests in 3652.186s`, `OK (skipped=16)`
- Python 3.13.5: `Ran 5243 tests in 4560.076s`, `OK (skipped=14)`
- `exit 0`

Nessun «unclosed». La suite copre anche il commit `7696c83`: niente rosso in `slicing` né in `test_slicing`.

## File cambiati

- `bin/tollgate_flow/l2acts.py`
- `bin/tollgate_core/boards.py`
- `bin/tollgate_core/board_cli.py`
- `bin/tollgate_core/cli.py`
- `tests/test_l2acts.py`
- `tests/test_boards.py`
- `tests/test_board_cli.py`

`tests/test_cli.py` non è cambiato (D6).

## Scostamenti

1. **Riga del rifiuto.** Il brief scrive «… e rilancia `audit prepare`». Ho scritto `rilancia <programma> audit prepare`, come ogni altro rifiuto di `l2acts`. `tap.assert_program_before_prepare` vuole il programma davanti a ogni «audit prepare»: il test lo controlla anche su questo messaggio.
2. **«in coda: n».** Per n ho preso `PlanResult.queued`, cioè le voci nuove messe in coda da questa approvazione: 3 alla prima, 1 a una riapprovazione che aggiunge una fetta, 0 a una che ne toglie. Il brief non dice se n è il numero delle fette o quello delle voci nuove.
3. **Con una fetta sola e un piano già scritto** (riapprovazione che scende a 1) non stampo la riga «sotto-issue delle fette in coda» né il comando `start`, perché non ci sono altre fette da avviare. Restano le righe `removed`.
4. **Aggiunte piccole, non chieste alla lettera.**
   - Una riga per ogni fetta in `PlanResult.fallback`: «fetta k: titolo rifiutato dal filtro, la sotto-issue ha il titolo «Fetta k di n»», con soli numeri.
   - La riga del `removed` senza numero (testo mio, sopra).
   - `submit_work_card` come funzione pubblica di `boards`, quella che il brief chiede per il giro e per `board align`.
   - `test_slice_one_card_follows_mother_from_board_align` come test a parte. In quel test `ghdrain.drain` è finto, quindi l'allineamento resta trattenuto e `align` esce con 1. Il test lo dice e controlla solo che `err` sia vuoto.
5. **`board sync` e `locked` dopo il primo svuotamento.** Stampa prima la riga di riepilogo dei passi già fatti e poi «svuotamento già in corso», con uscita 0. Al primo svuotamento resta come oggi: la sola riga del lucchetto.

## Autorevisione

- Brief e `carry.md`, punto per punto:
  - `board_on` delega a `queue_on`;
  - `plan_slices` fuori da ogni transazione: dopo `set_phase`;
  - errori di `advance` e di `pending_cards` presi in `refresh`, solo `Exception`, con l'import locale di `ghdrain`;
  - D5: `force` solo al primo svuotamento, una riga sola, stop a `locked` o `blocked`;
  - D6: `Path.cwd` fissato con `mock.patch.object`, test del cablaggio in `test_board_cli`;
  - D11: `refresh` non rifà il salto delle Sk con un lavoro locale;
  - il caso «nessuna voce» di `slice_entries` è gestito da `plan_slices` (`len(entries) < 2 and old is None` → `off`; con un piano, n = 1 e le tolte).
- Titoli e percorso della spec: fuori dai recinti escono solo numeri e testo fisso. Lo verifica il test con i tre esiti (in coda, errore, spento). I messaggi di `SliceFormatError` hanno solo numeri.
- Il motivo di un'eccezione del produttore va nel messaggio così com'è (`str(e)`, o il nome del tipo se è vuoto). Le eccezioni possibili di `plan_slices`/`submit` hanno testo fisso con numeri e nomi di chiavi; il titolo non ci entra.
- Strati: `boards` importa `slicing`, `slicing` non importa `boards`; `test_layers` è verde.
- `refresh` legge in più quanto misurato dallo scan (zero piani: una `SELECT`), più `pending_cards` con `project_board` acceso: un'altra `SELECT` sugli stessi piani.

## Dubbi

1. Il punto 2 degli scostamenti: n in «sotto-issue delle fette in coda: n». Se deve essere il numero delle fette (`slices`), è una riga da cambiare in `_slice_lines` e due attese in `test_reapprove_keeps_issues_adds_new_lists_removed`.
2. Una fetta «tolta» la cui voce `issue` è ancora `pending` resta in coda e verrà creata lo stesso, perché `plan_slices` (Task 5) non la toglie. Il mio messaggio lo dice («se compare sotto l'issue #N, chiudila tu»). Il comportamento sta nel Task 5 e non l'ho cambiato.
3. Le voci `Status` `Da fare` delle fette, e lo `Status` di S1, passano `progress` a `_card`: contano come segnale urgente per lo svuotatore, come ogni `Status`. Mi sembra coerente con C4b; lo segnalo perché il brief non lo dice.

## Giro 1 di correzione

Commit `af4bfbc` «tollgate C5: approve spec, correzioni della revisione», sopra `ac7b08c`. Cambiano solo `bin/tollgate_flow/l2acts.py` e `tests/test_l2acts.py`; `slicing.py` non cambia e la voce in coda non si toglie. M3 e M5 non sono toccati, come chiesto.

**Cambi**
- **I1.** La riga della fetta tolta con la voce ancora in coda ora dice: «fetta k tolta: la sua sotto-issue non è ancora su GitHub; tollgate la creerà lo stesso, non collegata a #N: la trovi fra le issue aperte del repo e la chiudi tu se non serve». L'attesa di `test_reapprove_down_to_one_slice_lists_removed` è aggiornata.
- **M1.** La riga del ripiego ora è «fetta k: titolo di ripiego, senza il titolo della spec», senza n. Ne controlla l'esistenza `test_approve_message_has_no_titles_outside_fence`, nel caso «in coda»: è la fetta 1, quella con il percorso di casa, che il filtro rifiuta.
- **M2.** Con 0 voci nuove la riga comincia con «nessuna sotto-issue nuova da creare»; il resto è uguale. C'è un test nuovo, `test_reapprove_without_new_slices_says_nothing_new` (riapprovazione da 3 a 3 fette). In `test_reapprove_keeps_issues_adds_new_lists_removed` l'attesa del passo da 4 a 2 fette passa da «in coda: 0» a «nessuna sotto-issue nuova».
- **M4.** `test_approve_message_has_no_titles_outside_fence` copre ora anche `not_mother` (madre nulla e madre nota) e il rifiuto della forma (`(dopo 3)` sulla fetta 2). Nessun titolo né percorso della spec esce dai recinti, e nel rifiuto non compaiono affatto.

**Comandi e uscita**
- RED: `python3 -B -m unittest tests.test_l2acts.ApproveSpecSlicesTest` → `Ran 10 tests`, `FAILED (failures=4)`: `test_approve_message_has_no_titles_outside_fence` (caso «in coda»), `test_reapprove_down_to_one_slice_lists_removed`, `test_reapprove_keeps_issues_adds_new_lists_removed`, `test_reapprove_without_new_slices_says_nothing_new`. Log in `task-6-fix1-red.log`.
- GREEN: per `python3` e `python3.11`, `-B -m unittest tests.test_l2acts tests.test_boards tests.test_board_cli tests.test_outbound_canaries tests.test_layers` (log in `task-6-fix1-green.log`):
  - python3: `Ran 235 tests in 200.385s`, `OK`
  - python3.11: `Ran 235 tests in 184.692s`, `OK`
