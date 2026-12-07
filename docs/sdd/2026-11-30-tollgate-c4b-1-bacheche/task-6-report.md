# Task 6 (C4b-1): il produttore delle schede — report dell'implementatore

## Cosa ho fatto

- **`bin/tollgate_core/boards.py` (nuovo).** Costanti `REPO_CARD_MIN_S`, `SOFT_MIN_S`, `SEEN_PREFIX`, `REFUSED_PREFIX`,
  `FOREIGN_PREFIX` (riesporta `ghqueue.FOREIGN_PREFIX`, D19), `CARD_AT_PREFIX`, `CARD_SIZES`; `RefreshResult(works,
  submitted, off, signals)`; `RefreshProgress` (il solo `signals`, mutabile); `last_event_seq`; `wait_items`
  (blocchi e domande da `snapshot.waiting_items` con il `seq` di `block_opened`/`stop_asked`, più l'ultimo veto con
  `rule` `effects`, superato da un evento del lavoro dopo che non è `sync` o da `session_seen.last_seen` della sua
  sessione più recente della sua ora); `card_values`; `submit_card`; `refresh`; `refused`, `foreign`, `duplicates`
  (letture per `board status`). Non nomina né `kick` né `_spawn`.
- **`runner.py`.** Dopo `render`: per `control` falso, o per un controllo che ha negato con `rule == "effects"`
  (compreso il veto nato da un controllo `effects` non caricato o in errore, D15), o che ha applicato un
  `effect_execute`, `boards.refresh` dentro `try … except (Exception, _Timeout)` con `ghdrain.log_error` importato
  nella funzione (D9). Il `repo_key` da `work["repo_key"]` o, senza lavoro, da `git.origin_url(repo)` solo con il
  token presente (`_board_repo_key`). `_kick(conn, state, now, urgent=…)` passa `urgent` per nome (D3), vero se
  `progress.signals > 0`, anche dopo un'eccezione di `refresh` (K2).
- **`ghdrain.py`.** `ForeignRepo` preso prima di `CallFailed` in `_one`: `mark_done` con il suo `rev` e
  `ghqueue.FOREIGN_RESULT`, `sync` `skipped` con `reason` `foreign`, `ghqueue.set_foreign`; nessun contatore
  (D19). Minori del Task 2: un solo `try/finally` esterno che chiude la connessione anche se `_release_lock`
  solleva (2); commento del ricontrollo riscritto sul ramo giusto (3).
- **`ghqueue.py`.** `FOREIGN_PREFIX`, `FOREIGN_RESULT`, `set_foreign`, `foreign`, `reopen_foreign(conn, repo_key, *,
  now, ident=None) -> int` (D5: l'SQL che scrive `gh_queue` resta qui). `broken()` salta i tipi fuori da
  `outbound.KINDS` (1). Docstring del modulo: a capo sistemato (7) e paragrafo sui repo di altri.
- **`board_cli.py`.** `status` (solo testo; `--json` invariato): per repo `<n> scritte rifiutate dal filtro
  (<codici>)` / `1 scritta rifiutata dal filtro (user)`, i repo di un altro account con il rimedio `board retry`, i
  doppioni (Project «tollgate» in più, schede del repo in più). `retry`: senza `--id` riapre le voci `foreign` di
  ogni repo segnato e toglie il segno; con `--id` riapre anche una voce `foreign` (solo quella, il segno resta); il
  conto stampato comprende le riaperte. Testo del rifiuto con `--id`: «non è abbandonata né chiusa per un repo di
  altri, o non esiste».
- **`config.py`**: `[board] project_board = true`. **`snapshot.py`**: `_work` → `work_summary(conn, row,
  answered=None)`, `last_event_at` com'era.
- **Test**: `tests/test_boards.py` (nuovo, 37 test), `tests/test_config.py` (`test_project_board_key`),
  `tests/test_board_cli.py` (`test_retry_reopens_foreign`, testo di `test_retry_and_status_json`),
  `tests/test_ghdrain.py` (D3 in `test_hook_kicks_after_alarm_off`; caso illeggibile in
  `test_unknown_kind_held_not_abandoned`; `test_recheck_lock_taken_by_another`; `ForeignTest.test_foreign_marks_repo`),
  `tests/test_ghqueue.py` (`test_foreign_mark_and_reopen`), `tests/test_outbound_canaries.py`
  (`COVERED_PRODUCERS = ("tollgate_core/boards.py",)`, `test_boards_canaries`).

## D15

Un veto con la regola `effects` nato da un controllo che non si carica o va in errore (il `rule` del veto è il nome
del controllo, `effects`, `runner.py` righe del ciclo `broken` e dell'`except Exception`) conta anch'esso come
attesa: `wait_items` guarda solo `rule == "effects"`, e `run_hook` fa girare `refresh` per `denial and rule ==
"effects"` qualunque sia l'origine del veto. Nessun test in più, come deciso.

## TDD

**RED** (comando e uscita in `task-6-red.log`): i test nuovi copiati su `git archive HEAD` (il codice prima del
task), `python3 -B -m unittest tests.test_boards tests.test_config tests.test_board_cli tests.test_ghdrain
tests.test_ghqueue tests.test_outbound_canaries`:

```
ERROR: test_boards … ImportError: cannot import name 'boards' from 'tollgate_core'
ERROR: test_project_board_key (tests.test_config.LoadTextTest.test_project_board_key)
ERROR: test_retry_reopens_foreign … AttributeError: module 'tollgate_core.ghqueue' has no attribute 'FOREIGN_RESULT'
ERROR: test_foreign_mark_and_reopen … (stesso)
ERROR: test_outbound_canaries … cannot import name 'boards'
FAIL: test_retry_and_status_json
FAIL: test_foreign_marks_repo (tests.test_ghdrain.ForeignTest.test_foreign_marks_repo)
FAIL: test_unknown_kind_held_not_abandoned (tests.test_ghdrain.QueueRulesTest.test_unknown_kind_held_not_abandoned)
Ran 156 tests — FAILED (failures=3, errors=5)
```

Più tre mutazioni sul codice nuovo (stesso file), per vedere che i test di sicurezza mordono:
- senza il `try` attorno a `refresh` in `run_hook`: rossi `test_refresh_never_breaks_hook` (RuntimeError e
  `_Timeout`), `test_refresh_sqlite_error_keeps_outcome`, `test_urgent_after_refresh_exception`;
- senza la memoria dei rifiuti: rosso `test_word_in_repo_name_refuses_every_key`;
- senza la soglia della scheda del repo: rossi `test_repo_card_throttled`, `test_repo_card_two_open_works`.

Nota: i test sono stati scritti dopo una prima stesura del codice, non prima; la prova RED è quindi sul codice di
partenza e per mutazione.

**GREEN**: `PYTHONPATH=bin python3 -B -m unittest tests.test_boards tests.test_config tests.test_board_cli
tests.test_ghdrain tests.test_ghqueue tests.test_outbound_canaries tests.test_layers tests.test_hook_engine` →
`Ran 246 tests … OK`. Suite completa: vedi in fondo.

## Scostamenti dal piano e scelte (da guardare in revisione)

1. **La chiave del repo nei banchi non è di github.com.** Il carry dice «la chiave del repo di `flowkit` è
   `github.com/prova/flow`»: nel codice di oggi non è così. `hookkit.Lab` mette `insteadOf` verso l'origin locale e
   `git remote get-url` lo espande: `work_items.repo_key` è il percorso dell'origin (verificato:
   `/tmp/tollgate lab …/origin`), e con quella chiave le bacheche restano spente. I test usano `github(lab)`: toglie
   `insteadOf`, mette `remote.origin.url` su github.com e porta `work_items.repo_key` alla chiave di github.com, con
   `GIT_ALLOW_PROTOCOL=file` nell'ambiente perché nessun `git` possa andare in rete. Nei test di chiusura `github` si
   applica dopo `open-pr` (che spinge sull'origin locale); `sync` riconosce la PR unita e rifiuta prima del `fetch`
   (`sync.py:162` contro `:181`), `abandon` non fa `fetch`.
2. **`board_card_at:` = `{"at", "phase"}`**, scritto per ogni invio deciso dal produttore, anche rifiutato dal
   filtro. «`phase` cambiata» si misura sulla `phase` dell'ultimo invio deciso, non sulla voce in coda: una scheda
   del repo rifiutata non ha una riga, e misurando sulla coda ogni giro sembrava un cambio di fase (tre `sync`
   invece di uno in `test_rejected_payload_not_resubmitted`). Il segnale (K2) conta la `repo_card` messa in coda
   (`queued`/`replaced`) con `phase` diversa da quella dell'ultimo invio deciso; la prima volta conta come cambiata.
3. **`last` della scheda del repo** = minuto dell'ultimo evento non `sync` dei lavori del repo (`tick` il suo
   `seq`); senza nessun evento di un lavoro del repo, il minuto dell'hook (`now`) e `tick` 0.
4. **Campi morbidi**: la soglia `SOFT_MIN_S` si conta da `peek(...).updated_at` della voce del campo (che anche
   `mark_done` e `mark_failed` aggiornano: la soglia può slittare dei secondi dello svuotamento). Senza riga in coda
   (prima volta, o chiave rifiutata) il campo parte. Una chiave morbida rifiutata con un valore che cambia si
   riprova (decisione 13: payload diverso).
5. **`submit_card`** prende in più `session=None` (per l'evento `sync` di un rifiuto); `card_values` accetta `now`
   ma non lo usa (i valori vengono tutti dallo stato). `Task` vale `—` senza task del piano; `Ultima attività` `—`
   senza eventi o con un'ora illeggibile (`boardview.minute` solleva: preso).
6. **`reopen_foreign`** ha un `ident=None` facoltativo per `board retry --id` (D5: «con `--id` solo quella voce»).
   Con `--id` il segno del repo resta (refresh resta spento su quel repo finché un `board retry` senza `--id` non lo
   toglie): scelta mia, da confermare.
7. **`superseded` (a)** è «un evento del lavoro dopo il veto che non è `sync`»: un altro veto `effects` dopo non
   può esserci (si prende quello di `seq` più alto).
8. **Senza `origin`**: `git remote get-url origin` senza indirizzo stampa il nome del remoto (`origin`), quindi
   `refresh` gira con la chiave `origin` ed esce subito come «remoto non di github.com», senza riga in
   `board-errors.log` (`test_no_origin_exits_quietly`). Un repo senza alcun `origin/*` non è attivo e l'hook esce
   prima.
9. **`tests/test_hook_engine.py` non è cambiato**: i test dell'hook (`HookTest`, `HookOutcomeTest`, con
   `test_refresh_never_breaks_hook` e `test_refresh_sqlite_error_keeps_outcome`) stanno in `tests/test_boards.py`.
10. **`test_refresh_hooks`**: il caso «no» dello strumento MCP lasciato passare da `mcp_allow` è il controllo
    accanto al «sì» dell'MCP approvato; il veto di uno strumento MCP non approvato fa girare `refresh` (è un veto
    `effects`). `UserPromptSubmit` va a `run_hook` con `<task-notification>` (senza, il wrapper esce prima: non
    cambia).
11. **La riga della lettura dopo il veto** in `test_effect_request_from_control_hook` passa da `hooks/run`
    (`PostToolUse` di `Read` senza `agent_id`): il wrapper esce prima di Python, `session_seen` non cambia, un giro
    dopo la scheda resta in `Aspetta te`.

## Autorevisione

- Completezza: tutti i test del brief ci sono (alcuni con nomi in più: `test_wait_items_effect_veto_superseded`,
  `test_project_title_lowercase`, `test_word_in_repo_name_refuses_every_key` per D14,
  `test_closed_then_new_work_keeps_keys`, `test_merge_with_open_veto_reaches_fatto`,
  `test_refresh_hooks_without_work_and_outside`, `test_recheck_lock_taken_by_another`). I minori del Task 2 (1, 2,
  3, 4, 7) sono fatti. Niente `assignee`, `notify`, `claim`, `align`, macchina, `board_reported`.
- Strati: `boards` importa solo `tollgate_analysis` e `tollgate_core` (`tests.test_layers` verde).
  `test_kick_and_spawn_named_only_in_hook_path` verde. Canarini: `boards.py` in `COVERED_PRODUCERS`, nessun SQL che
  scrive `gh_queue` fuori da `ghqueue.py`.
- Interazione già presente, non del task: `tests.test_ghdrain.SpawnTest` è rosso se gira **dopo**
  `tests.test_hook_engine` nello stesso processo con un ordine diverso da `discover` (verificato anche su `git
  archive HEAD`); nell'ordine della suite è verde.
- Dimensione: `boards.py` circa 420 righe, in linea con il piano.

## Dubbi

- Scelta 6 (`--id` e il segno del repo) e scelta 2 (`board_card_at` con `phase`, scritto anche sui rifiuti).
- La frase del carry sulla chiave di `flowkit` (scostamento 1) andrebbe corretta nei documenti dei task dopo.

## Suite completa

`cd <worktree> && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > suite-task-6.log 2>&1`:

```
== Python 3.11.16
Ran 4975 tests in 4759.361s
OK (skipped=16)
== Python 3.13.5
Ran 4975 tests in 4890.330s
OK (skipped=14)
exit 0
```

Nessun «unclosed» nel log. Commit `9934b49` «tollgate C4b-1: produttore delle schede alla fine degli hook, rifiuti
ricordati, repo di altri esclusi».

## Fix round 1

Rilievi di `task-6-review.md`: I1, m1, m2, m3, m4, m5, m7 (m6 e m8 senza cambi).

- **I1** (`boards.py`, `_Refused` e `_fingerprint`): l'impronta di una chiave rifiutata si calcola solo sui campi
  che il filtro ha rifiutato (`problems[].field`, salvati nella voce come `fields`) **più ciò che la macchina non
  lascia uscire** (`ghqueue.forbidden_now()`: home, host, utente, solo nell'hash). Una chiave rifiutata per
  `project` non si ripropone perché cambia `Ultima attività` o `Token (migliaia)`; si riprova se cambia il campo
  rifiutato o la macchina. La macchina è nell'impronta per una ragione concreta: senza, il controllo positivo di
  `test_rejected_payload_not_resubmitted` (nome utente cambiato → payload accettato → la chiave esce da
  `board_refused:`) diventava rosso, perché `repo` della scheda del repo non cambia mai e la chiave non si sarebbe
  più riprovata. Una voce di `board_refused:` scritta prima (senza `fields`) vale come non ricordata e si riprova
  una volta. Formato della voce: `{"fp", "fields", "codes"}` (decisione 13 diceva `{"fp", "codes"}`: aggiunta).
- **m1** `test_no_git_without_token`: spia su `git.origin_url`, hook senza lavoro: 1 chiamata con il token, 0 senza.
- **m2** `test_submit_card_refused_and_signals`: `Status` accettato e `Fase` rifiutata (`/home/...`, `abs_path`),
  `progress.signals` = 1; stesso valore: nessun `sync` in più; valore rifiutato cambiato: si riprova; valore buono:
  accettato e la chiave esce dalla memoria.
- **m3** `snapshot._answered` → `snapshot.answered_ids` (pubblica); `refresh` la chiama una volta per giro e la
  passa a `wait_items(conn, row, answered=None)` e a `work_summary`. Test `test_answered_read_once_per_round`.
- **m4** `ghqueue.summary`: `last_done_at` esclude le voci con `FOREIGN_RESULT` (`result IS NOT ?` sul testo di
  `_dump(FOREIGN_RESULT)`, la stessa forma che scrive `mark_done`). Test `test_last_done_skips_foreign`. Vale anche
  per `--json` e per la fotografia, che restano uguali a `ghqueue.summary`.
- **m5** docstring di `boards._old`: la soglia si conta da `updated_at`, che anche `mark_done` e `mark_failed`
  spostano.
- **m7** `board_cli._duplicate_lines(doubled)`: una riga sola per i Project «tollgate» in più, con il conto più
  alto; le schede del repo in più una riga per repo. Test `test_status_one_line_for_duplicate_boards`.
- D14 (`test_word_in_repo_name_refuses_every_key`): in più tre giri a 1, 2 e 15 minuti con `Ultima attività` e
  `Token (migliaia)` cambiati: sempre 12 `sync`.

**RED** (`task-6-fix-1-red.log`; test nuovi sul codice del commit `9934b49`):

```
FAIL: test_word_in_repo_name_refuses_every_key … AssertionError: 14 != 12
FAIL: test_last_done_skips_foreign … '2026-11-29T11:00:00.000000Z' != '2026-11-29T10:00:00.000000Z'
FAIL: test_status_one_line_for_duplicate_boards … Lists differ (due righe dei Project in più)
Ran 9 tests — FAILED (failures=3)
```

`test_no_git_without_token`, `test_submit_card_refused_and_signals` e `test_answered_read_once_per_round` erano
già verdi o coprono un comportamento già giusto (m1, m2: test mancanti) o un cambio di sola efficienza (m3, scritto
dopo il cambio).

**GREEN** (`task-6-fix-1-green.log`): `PYTHONPATH=bin python3 -B -m unittest tests.test_boards tests.test_config
tests.test_board_cli tests.test_ghdrain tests.test_ghqueue tests.test_outbound_canaries tests.test_layers
tests.test_hook_engine tests.test_snapshot` → `Ran 273 tests … OK`.

Suite completa (`suite-task-6-fix-1.log`):

```
== Python 3.11.16
Ran 4981 tests in 3727.993s
OK (skipped=16)
== Python 3.13.5
Ran 4981 tests in 4019.759s
OK (skipped=14)
exit 0
```

Nessun «unclosed». Commit `8036619` «tollgate C4b-1: giro 1 della revisione del Task 6, impronta dei rifiuti sui soli campi rifiutati».
