# Task 9 (C4b-2) — Riaperture, attese e canali della coda: report dell'implementatore

## Cosa ho fatto

**`bin/tollgate_analysis/outbound.py`**
- `CHANNELS = ("github", "telegram")`; `Kind` prende `channel: str = "github"` (ultimo campo, con default: i `Kind(...)` per posizione esistenti non cambiano) e rifiuta un canale fuori elenco (`ValueError` in `__post_init__`); `_kind(..., channel="github")`.
- D5: `KINDS["assignee"]` ha il campo facoltativo `episode` (`int`), fuori dalla chiave.

**`bin/tollgate_core/ghops.py`**
- `Op(..., prepare=None)` (ultimo campo): `Callable[[Clients, Target, dict], dict | None] | None`.
- D9: `Target(..., prepared: dict | None = None)` in fondo ai campi; `ghdrain` lo passa per nome (`dataclasses.replace`), l'ordine posizionale di `Target`/`Clients` non cambia.

**`bin/tollgate_core/ghqueue.py`**
- `channel_of(kind)` (tipo sconosciuto → `github`), `group_of(kind, repo_key, issue) -> (repo_key, issue, canale)`, `_in_channel(channel)` (condizione SQL: i tipi sconosciuti stanno con `github`).
- `due` / `_due_rows`: solo canale `github`; gruppo = `group_of`; O2 con `HOLD_WHILE_PENDING` (vuoto): una voce trattenuta non parte, non ferma il gruppo (nemmeno se non scaduta) e non conta tentativi; trattenuta solo da **altre** voci `pending` del gruppo (una voce non trattiene sé stessa). `summary["due"]` e `kick` dicono lo stesso perché passano da `_due_rows`.
- `submit(..., not_before=None)` → `_enqueue(..., not_before=None)`: riga nuova e sostituzione partono da `not_before`; una `kept` non cambia.
- `reopen(conn, key, *, now, include_abandoned=False) -> bool`: `done` (e con il flag `abandoned`) → `pending`, `attempts = 0`, `error_class = NULL` (D7), `rev + 1`, `next_at = updated_at = now`; una voce `pending` o assente resta com'è. Si unisce alla transazione aperta (`tx`).
- `PREP_PREFIX = "gh_prep:"`, `prep(conn, key)` (solo `SELECT`; illeggibile → `None`), `set_prep(conn, key, value)` (solo oggetti, transazione sua), `clear_prep(conn, key)`.
- D2: `broken(conn, channel="github")`.
- `retry(conn, None)` rimette solo le voci `github` (tipi sconosciuti compresi); con `ident` qualunque voce.
- `summary`: `pending`, `due`, `abandoned` e `last_done_at` solo del canale `github` (`last_done_at` esclude ancora `FOREIGN_RESULT`: minore 29 m4 rifatto per canale); campo nuovo `notify: {"pending", "abandoned"}` dalle voci `telegram`. `summary_without_db` ha `notify` a zero.

**`bin/tollgate_core/ghdrain.py`**
- `AFTER_DONE: dict[str, Callable[[conn, QueueItem], list[str]]] = {}` (O1): dopo `mark_done` riuscito, nella stessa transazione del `sync` `done`, `ghqueue.reopen(conn, key, now=at())` (senza `include_abandoned`) per ogni chiave. Le voci riaperte hanno `rev` nuovo: O3 le manda alla chiamata dopo di `due()`.
- `_prepared(conn, cl, op, target, payload)` (decisione 21): con `op.prepare`, usa il «prima» salvato; se non c'è chiama `prepare` e, se non nullo, lo salva con `set_prep` (transazione breve) **prima** di `run`; passa `Target.prepared`. Sta dentro lo stesso `try` di `run`: un `CallFailed` (anche `ForeignRepo`) di `prepare` è trattato come quello di `run`.
- Il gruppo di `_Run.passes` è `ghqueue.group_of`.
- `RefreshResult.signals` per le `assignee`: nessun cambio qui (lo riempie il Task 10, come dice il brief).

**Test**
- `tests/test_ghqueue.py`: `ChannelTest` (`test_kind_channel`, `test_channels_are_separate_groups`, `test_unknown_kind_counts_as_github`, `test_hold_while_pending`) e `ReopenTest` (`test_reopen` con la riga D7, `test_prep_roundtrip`, `test_summary_and_retry_by_channel`, `test_broken_by_channel`); `test_summary_counts` prende `notify`. Tipi di prova `prova` / `prova_tg` aggiunti a `KINDS` con `mock.patch.dict` e tolti in `addCleanup`.
- `tests/test_ghdrain.py`: `OrderRulesTest` (`test_drain_sees_only_github` con la riga D2 su `broken`, `test_not_before`, `test_prep_saved_before_run`, `test_after_done_reopens`, `test_after_done_skips_abandoned`, `test_hold_while_pending_does_not_stop_group`, `test_assignee_resent_by_recheck`). Tipi di prova in `outbound.KINDS` e `ghops.OPS`, regole in `HOLD_WHILE_PENDING` e `AFTER_DONE`, tutto con `mock.patch.dict` + `addCleanup`.
- `tests/test_outbound.py`: `FIELDS["assignee"]` con `episode`, `episode` facoltativo, `channel == "github"` per ogni tipo.
- `tests/test_snapshot.py`: `QUEUE_KEYS` ed `EMPTY_COUNTS` (`:22-23`) con `notify`.
- `tests/test_board_cli.py`: `status --json` ha `notify` (e resta uguale a `ghqueue.summary`).

## TDD

**RED 1** (copia `git archive HEAD` in `/tmp/tollgate-red-*`, con i soli test nuovi):
```
python3 -B -m unittest tests.test_ghdrain.OrderRulesTest tests.test_outbound.KindsTest tests.test_snapshot
FAILED (failures=6, errors=16)
  10 AttributeError: 'Kind' object has no attribute 'channel'
   5 TypeError: Kind.__init__() got an unexpected keyword argument 'channel'
   FAIL test_fields_required_and_key_fields (kind='assignee'): mappingproxy({'issue','on'}) != {... 'episode': 'int'}
   FAIL test_snapshot_has_queue / test_snapshot_without_db_has_queue / test_cli_snapshot_* (manca notify)
python3 -B -m unittest tests.test_ghqueue
TypeError: Kind.__init__() got an unexpected keyword argument 'channel'   (all'import)
```
**RED 2** (stessa copia, più i soli `outbound.py` e `ghops.py` nuovi: firme senza comportamento):
```
python3 -B -m unittest tests.test_ghdrain.OrderRulesTest tests.test_ghqueue.ChannelTest tests.test_ghqueue.ReopenTest
Ran 15 tests — FAILED (failures=1, errors=13)
  no attribute 'AFTER_DONE' / 'group_of' / 'HOLD_WHILE_PENDING' / 'prep' / 'reopen'
  TypeError: submit() got an unexpected keyword argument 'not_before'
  KeyError: 'notify'
  FAIL test_broken_by_channel: [(1, 1), (2, 1)] != [(1, 1)]
```
`test_assignee_resent_by_recheck` è verde già su `HEAD`: prova O3 e R della parte 1 su un `assignee` vero di `fakegh` (`no` mandato, riga sostituita con `yes` prima dell'uscita, `POST assignees` nel ricontrollo); il brief lo chiede come rete di sicurezza, non c'è codice nuovo da far nascere.

**GREEN**
```
python3 -B -m unittest tests.test_ghqueue tests.test_ghdrain.OrderRulesTest tests.test_outbound tests.test_snapshot
Ran 94 tests — OK
python3 -B -m unittest tests.test_ghdrain tests.test_board_cli tests.test_ghops tests.test_outbound_canaries tests.test_layers tests.test_check_session
Ran 196 tests in 460.230s — OK
```
Suite completa: vedi sotto, «Suite».

## File cambiati
- `bin/tollgate_analysis/outbound.py`, `bin/tollgate_core/ghqueue.py`, `bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/ghops.py`
- `tests/test_ghqueue.py`, `tests/test_ghdrain.py`, `tests/test_outbound.py`, `tests/test_snapshot.py`, `tests/test_board_cli.py`

## Scostamenti dal piano e scelte
1. **O1 non scatta su una voce chiusa senza invio** (`ghops.ForeignRepo`, `FOREIGN_RESULT`): lì GitHub non è cambiato e il repo è segnato come di altri, quindi niente da riallineare. La decisione 22 dice «quando una voce va `done`»; ho letto «done per un successo». Coperto in `test_after_done_reopens` (ultima parte).
2. **O2: una voce non trattiene sé stessa** (conta le *altre* voci `pending` del gruppo). Il testo della decisione non lo dice; senza, un tipo che aspettasse i suoi simili resterebbe fermo per sempre anche da solo. Con le regole previste (`align` → `field_value`) non cambia niente.
3. **O2 prima dell'attesa**: una voce trattenuta non ferma il gruppo nemmeno se non è scaduta (la decisione dice «senza fermare il suo gruppo»).
4. **`prep` illeggibile → `None`** (lo svuotatore richiama `prepare`), come `peek` e `_json_or_none`; `set_prep` rifiuta un valore che non è un oggetto (`ValueError`, che nello svuotatore diventa un fallimento `transient` registrato in `board-errors.log`). Un `prepare` che dà `None` non salva niente (per `assignee` con `on = no`, decisione 21).
5. **Un'eccezione in una funzione di `AFTER_DONE`** fa tornare indietro la transazione della chiusura: la voce resta `pending` e lo svuotatore la conta come fallimento `transient` (il ramo generico di `_Run.passes`). È la conseguenza di «nella stessa transazione»; le funzioni di `AFTER_DONE` del Task 10 fanno solo letture e `item_key`.
6. Nessun nome del brief che non tornasse con il codice.

## Minori della parte 1
- **Minore 6** (tipo sconosciuto illeggibile abbandonato da `broken`): chiuso e non riaperto; `broken` salta ancora i tipi sconosciuti prima del filtro per canale, e `test_unknown_kind_held_not_abandoned` resta verde.
- **Minore 29 m4**: `last_done_at` riscritto per canale (`_in_channel("github")`), sempre senza le voci `FOREIGN_RESULT` (`test_last_done_skips_foreign` verde; `test_summary_and_retry_by_channel` prova che un avviso mandato dopo non conta).

## Autorevisione
- Completezza: tutte le firme dell'«Interfaces» del brief, D2, D5, D7, D9 e i due minori. `HOLD_WHILE_PENDING` e `AFTER_DONE` nascono vuoti. Nessun `notify` reale: i tipi telegram sono solo di prova nei test (il tipo vero è del Task 13).
- Strati: `ghqueue` importa solo `outbound` (e `collections.Counter`); `ghops` resta senza DB; `test_layers` verde.
- Nessuna transazione aperta durante `prepare` o `run`: `prep` è una `SELECT`, `set_prep` ha la sua transazione breve.
- La fotografia resta `v` 1 (solo un campo nuovo in `queue`); `board status --json` resta uguale a `summary` (test).
- Dai test ho tolto le asserzioni «`AFTER_DONE` / `HOLD_WHILE_PENDING` vuoti»: i Task 10 e 14 le dovrebbero solo cancellare.
- Righe entro 120 caratteri; nessun `__pycache__`; nessun file nuovo.

## Dubbi
- Punto 1 (O1 non scatta su `FOREIGN_RESULT`) e punto 2 (O2 senza auto-trattenuta) sono mie letture: da confermare in revisione.
- Il Task 10 cambierà le sequenze di `assignee` (D6); `test_assignee_resent_by_recheck` usa la sequenza di oggi (`assignees_remove`, `assignees_add`) e andrà aggiornata lì insieme agli altri test della D6.

## Suite
Comando (strumento Bash in background): `cd "<worktree>" && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > "<W>/suite-task-9.log" 2>&1`

```
== Python 3.11.16
Ran 4999 tests in 5522.355s
OK (skipped=16)
== Python 3.13.5
Ran 4999 tests in 3331.228s
OK (skipped=14)
exit 0
```
Nessun «unclosed» né `ResourceWarning` nel file (`grep -ci` = 0).

## Commit
`9a9478f` tollgate C4b-2: riaperture e attese esplicite, canali, «prima» salvato prima di scrivere
