# Task 14 — la macchina che possiede un lavoro e l'allineamento

Commit: `7939c65` «tollgate C4b-2: la macchina che possiede un lavoro e l'allineamento» (ramo `c4b-avvisi`, da 58eab17).

## Cosa ho fatto

- `boardview`: `MACHINE_FIELD = "Macchina"` in coda a `WORK_FIELDS`; `DIFFERENCE_CODES` e `FIXED_DIFFERENCES`.
- `outbound`: tipo `align` (`project`, `issue`, `status` = enum delle colonne, `machine`, `tick`; chiave `issue`,
  `replace`; facoltativi `project`, `status`, `machine`), tipo di campo nuovo `machine` (8 cifre esadecimali minuscole).
- `ghqueue`: `HOLD_WHILE_PENDING = {"align": ("field_value",)}` (O2).
- `ghops.align` + `OPS["align"] = Op(_run_align, "board", "safe", ("board", "agent"))`: controllo dell'account,
  `issue_get` fresco (non dalla cache), `find_project` senza crearlo, `BoardItems`, scheda riconosciuta da
  `content.id == node_id`; dà solo codici in ordine di `DIFFERENCE_CODES`. Non scrive mai.
- `boards`: `MACHINE_KEY`, `CLAIMED_KEY = "board_claimed"` (D3: `Macchina` solo per i lavori rivendicati),
  `machine_id`, `claim`, `request_align`, `apply_align`, `reported`; `board_on` (l'uscita di `refresh`, ora condivisa),
  `ceded` e `has_card` resi pubblici (usati da `board_cli.align`); `_round` salta del tutto i lavori ceduti (anche
  chiusi) e alla chiusura toglie il lavoro da `board_reported` e `board_claimed`.
- `ghdrain._one`: dopo `mark_done` di un `align`, nella stessa transazione, `apply_align` e `differences` nel `sync`.
- `board_cli`: `align(state, cwd, *, out, err)`; `status` con `questa macchina: <id>`, la riga degli avvisi
  (`_telegram_line`, estratta da `telegram_status`), le `notify` abbandonate e le differenze per lavoro; `sync` e
  `align` condividono `_token_ready` e `_drained`. `cli`: `board align` nel ramo di `_board` accanto a `telegram` (D12).
- `session.queue_line(summary, program, reported=None)`: la parte «<n> differenze da guardare» nella stessa riga.
- `flow/gh._run_checked`: stderr di `gh` passato da `ghcli.redact`.
- `start` (`_create` e `_resume`) e `adopt`: `start.claim_board` → `boards.claim`; un errore è un avviso.

## RED

Comando (un modulo alla volta, perché l'import rotto di `test_outbound_canaries` faceva cadere tutto il resto):
`PYTHONPATH=bin:. python3 -B -m unittest <test>` per i 18 nomi del Task 14. Uscita in `task-14-red.log`: tutti
`exit 1` (KeyError `align` all'import dei canarini, `AttributeError` su `boards.claim`/`machine_id`, `MACHINE_FIELD`,
`DIFFERENCE_CODES`, `board_cli.align`, asserzioni su `queue_line`, sullo stderr non redatto, su `TABLE`).

## GREEN

Stesso elenco in una corsa: `Ran 45 tests … OK`, `exit 0` (`task-14-green.log`). Poi i moduli interi toccati:
`test_boardview test_outbound test_outbound_canaries test_ghops test_ghqueue test_gh test_check_session` (217 OK),
`test_boards test_board_cli test_ghdrain` (197 OK), `test_start test_adopt` (144 OK).

Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → Python 3.11.16 `Ran 5132 tests … OK (skipped=16)`, Python
3.13.5 `Ran 5132 tests … OK (skipped=14)`, `exit 0` (`suite-task-14.log`). Il test instabile di `db restore` non è
stato rosso.

## File cambiati

`bin/tollgate_analysis/{boardview,outbound}.py`, `bin/tollgate_checks/session.py`,
`bin/tollgate_core/{board_cli,boards,cli,ghdrain,ghops,ghqueue}.py`, `bin/tollgate_flow/{adopt,gh,start}.py`;
test: `test_adopt, test_board_cli, test_boards, test_boardview, test_check_session, test_gh, test_ghdrain, test_ghops,
test_outbound, test_outbound_canaries, test_start`. Nessun file nuovo.

## Test aggiunti (oltre l'elenco dello Step 1)

`test_unclaimed_work_has_no_machine` (D3), `test_align_canaries` (D4), `DifferenceCodesTest`, `AlignKindTest`,
`test_board_align_without_token`, `test_align_dispatch` (D12). `test_retry_and_status_json` aggiornato con le due
righe nuove di `board status`; `test_status_not_in_work_fields` ora fissa `Macchina`.

## Scostamenti dal piano e perché

1. `session.board_line(reported, program)` non esiste: per la ruling della riga sola la parte delle differenze è
   dentro `queue_line` (argomento `reported`), e `_queue_line` passa `boards.reported(ctx.db)`.
2. «svuotamento già in corso» non è a `board_cli.py:190-192` ma dentro `sync` (era a 353-355); `align` ha il suo
   messaggio (decisione 26) ed esce con 1.
3. Il segno «rivendicato» è una chiave sola `board_claimed` (`{"<lavoro>": true}`), non nominata nel piano: serve a
   D3 (`Macchina` solo dopo `claim`).
4. `tick` di `align` è l'ultimo evento **del lavoro** che non è `sync` (non di tutto il DB): così `kept` vuol dire
   davvero «nessun evento locale di quel lavoro».
5. `board align` mette in coda anche la scheda (`submit_card(card_values)`) dei lavori non ceduti, oltre a
   `wait_signals` (chiamata senza i facoltativi, D8): l'allineamento confronta la colonna con lo stato di adesso, e
   senza la scheda aggiornata darebbe `status_moved` finti. Non rivendica (niente `Macchina` né `board_claimed`).
6. Uscite di `board align`: la riga di `sync`, poi `bacheche: #<n>: <codice>, sistemata|da guardare`, oppure
   `bacheche: allineamento: nessuna differenza (<n> lavori)`; con un `align` trattenuto la riga della decisione 26 e
   uscita 1; con la coda ferma la riga del blocco (stderr) e uscita 1, senza la riga del trattenuto.
7. `board status`: righe in coda (macchina, avvisi, `avvisi Telegram non mandati: <n>: … board telegram status`,
   `bacheche: #<n>: <codice>, da guardare`). `status` crea l'id della macchina se manca (scrive `meta`).
8. Il commit ha, dopo `Co-Authored-By`, la riga `Claude-Session` chiesta dall'harness: il brief voleva
   `Co-Authored-By` come ultima riga. Non ho fatto `amend` (vietato).

## Autorevisione

- Nessun testo di GitHub nello stato: `align` dà solo codici dell'elenco; `apply_align` filtra ancora sui codici noti
  (test con testo di GitHub nella scheda, nel titolo e in una colonna dell'utente).
- Issue chiusa: segnalata, nessuna scrittura sull'issue (test sul registro), fase locale invariata.
- Chi adotta prende: `claim` toglie `other_machine`, mette la scheda con `Macchina` (riapre anche le abbandonate) e
  l'`align`; con O2 lo `SetField` di `Macchina` parte prima del `BoardItems` dell'allineamento anche con la riga
  `align` di `id` più basso (test con `adopt` vero + `board sync`, e riadozione).
- Ceduto: niente campi, `assignee`, `notify`, nemmeno alla chiusura (controllo positivo su un secondo banco).
- Nei test i confronti d'ordine guardano solo `SetField`/`BoardItems` con il `projectId` della bacheca di progetto
  (`card_then_align`): la scheda del repo legge `BoardItems` della stessa bacheca per `Fette`.

## Costi e dubbi

- Uno `status` calcolato alla richiesta e diventato vecchio prima dell'invio può dare un `status_moved` finto (si
  sistema da solo riscrivendo la scheda).
- `board align` chiede l'allineamento anche dei lavori ceduti: se l'altra macchina ha liberato `Macchina` (vuota o
  di nuovo nostra), l'allineamento toglie `other_machine` e il lavoro torna a questa macchina senza un `claim`.
  Mi pare voluto (vuoto non è differenza), ma il piano non lo dice.
- `board_claimed` cresce di una voce per lavoro rivendicato e si pulisce alla chiusura vista da `refresh`; un lavoro
  chiuso prima del primo giro resta (piccolo).
- `docs/uso/bacheche.md` dice ancora «i dieci campi»: è del Task 15 (pagine), non toccato.

## Fix round 1

Base: f877c93 (Task 15). Non toccati: docs/uso, skills/setup, test delle pagine.

### Cosa è cambiato

- **I1** (`bin/tollgate_core/ghops.py`, `align`): `other_machine` quando `Macchina` è piena e diversa da `payload.get("machine")`, anche con `machine` assente (lavoro non rivendicato). `Macchina` vuota resta non una differenza (D3). Docstring aggiornata. Chiude anche M9: un lavoro avviato a bacheche spente ora cede al primo allineamento che trova la `Macchina` di un altro.
- **I2** (`bin/tollgate_core/boards.py`, `_forget_work`): alla chiusura via `board_claimed` e via i codici in `board_reported` tranne `other_machine`, che resta come unico codice della voce; lo toglie solo `claim`. Scrive solo se c'è qualcosa da togliere (chiude anche M7). Decisione 12 («pulire la voce in `board_reported`»): resta vera per ciò che si vede, perché `reported()` guarda solo i lavori aperti, quindi la riga di sessione e `board status` non mostrano più niente del lavoro chiuso; la voce sopravvive solo come segno di cessione (`ceded()`), non come differenza da guardare. Costo: una voce `{"<work>": ["other_machine"]}` per ogni lavoro ceduto e chiuso resta nel meta (come `board_claimed` già notato).
- **I3** (`bin/tollgate_core/boards.py`, nuova `_column_changed` usata da `apply_align`): `status_moved` si scarta se la colonna calcolata adesso (fase + `shown_turn` su `wait_items`) è diversa da `item.payload["status"]` (o il lavoro non c'è più). La scheda nuova è già partita prima (O2 tiene l'align dietro le `field_value`); il prossimo allineamento riguarda la colonna. Chiude anche la `status_moved` falsa di M6 (lavoro chiuso nel frattempo: «Fatto» ≠ colonna del payload); la voce in `board_reported` di M6 resta.

### Test

- `tests/test_ghops.py` `AlignTest.test_align_codes`: il caso `({}, {"machine": None}, [])` rovesciato in `["other_machine"]`; aggiunto `({"machine": ""}, {"machine": None}, [])` (Macchina vuota, D3).
- `tests/test_boards.py` `MachineAlignTest`:
  - `test_unclaimed_work_yields_to_other_machine` (I1): lavoro non rivendicato, scheda con `Macchina = ffff0000` e «In revisione» → differenze `status_moved` e `other_machine` entrambe `reported`, nessuna voce riaperta (tutte `done`), lavoro ceduto, scheda su GitHub invariata.
  - `test_ceded_closed_work_stays_ceded` (I2): la prova della revisione (ceduto, chiuso, giro, `board_seen` rimesso indietro, altro giro) → nessuna `field_value` in attesa; meta `{"<work>": ["other_machine"]}`; `reported() == {}`.
  - `test_status_changed_before_send_is_no_difference` (I3): claim, domanda («Aspetta te»), svuotamento → `differences == []`, nessuna riapertura (rev 1 o 2 sole, una `SetField` per voce), scheda «Aspetta te».
  - helper `set_on_github`: crea il campo se manca (l'altra macchina l'ha creato).

### Comandi e uscite

- Rossi: `W/task-14-fix-1-red.log` — `PYTHONPATH=bin:. python3 -B -m unittest` sui quattro test → `FAILED (failures=4)`, `exit 1` (I1: `[]` invece di `['other_machine']` e `status_moved fixed`; I2: `3 != 0` field_value; I3: `[[status_moved fixed]] != [[]]`).
- Verdi: `W/task-14-fix-1-green.log` — `tests.test_ghops tests.test_boards tests.test_ghdrain tests.test_board_cli tests.test_check_session tests.test_start tests.test_adopt` → `Ran 444 tests`, `OK`, `exit 0`.
- Suite: `W/suite-task-14-fix-1.log` → `Ran 5136 tests` OK (skipped=16) e `Ran 5136 tests` OK (skipped=14), `exit 0`. Nessun test instabile.

### Pagina d'uso (Task 15, non toccata)

`docs/uso/bacheche.md:266` («Un lavoro aperto prima dell'aggiornamento resta senza `Macchina` … fino ad allora, due computer con quel lavoro si scrivono sopra la scheda come prima») e `:270`: con I1 non è più del tutto vero. Se un computer avvia o adotta il lavoro (scrive la sua `Macchina`), l'altro, anche senza averlo mai rivendicato, cede al suo prossimo allineamento. Si scrivono sopra solo finché nessuno dei due l'ha avviato o adottato dopo l'aggiornamento (e finché non gira un allineamento). Vale lo stesso per un lavoro avviato con le bacheche spente. `:287` («`Macchina` vuota non è una differenza») resta vera.
- Commit: a6b13f0.
