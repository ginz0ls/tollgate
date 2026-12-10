# Task 13 (C4b-2): l'avviso dopo 2 minuti e il notificatore — report

Status: DONE_WITH_CONCERNS (i dubbi in fondo; nessuno blocca).
Commit: `a3bd5b8` «tollgate C4b-2: avviso Telegram dopo 2 minuti, mandato da un notificatore suo» (ramo `c4b-avvisi`).

## Cosa ho fatto

- `outbound`: `KINDS["notify"]` (`issue` int, `reason` enum `decision|user`, `episode` int; chiave `issue`, `replace`, canale `telegram`) e `check_text(text, forbidden) -> list[str]` (i codici di `_string_codes`, senza doppioni).
- `boardview`: `NOTIFY_LABELS` e `notify_text(owner, name, issue, reason)`.
- `boards`: `NotifyTimes`, `NOTIFY_TIMES = (120, 5, 600, 3600)`, `NOTIFY_STALE_S = 1800`, `notify_times(state)` (in modo di test da `TOLLGATE_NOTIFY_TIMES`, quattro numeri finiti e positivi, altrimenti `None`), `notify_skip(conn, item, *, now, delay=120)` (`ended`: lavoro assente o chiuso, turno mostrato non più `user`/`decision`, episodio di adesso minore di quello della voce; `stale`: evento dell'episodio assente o `now` oltre la sua ora + `delay` + 1800 s). In `wait_signals` la `notify` va in coda **prima** dell'`assignee` `yes`, solo con un'attesa nuova e chiave e chat presenti (`lstat`), con `not_before = now + delay` (120 s, salvo `TOLLGATE_NOTIFY_TIMES` valida in test); `reason` è il turno mostrato. `_submit` passa `not_before`. `progress.signals` conta ancora solo l'`assignee`.
- `ghqueue`: `next_notify(conn)` (la `telegram` `pending` leggibile con il `next_at` più vicino, nessun ordine per gruppo); `mark_failed(..., rev=None)` (`ignored` con un `rev` diverso, nessuna scrittura).
- `ghdrain`: `NOTIFY_LOCK`, `NOTIFY_STAMP`, `NOTIFY_EXIT = "board-notify.exit"`, `NOTIFY_KICK_S = 5`; `NotifyResult(sent, skipped, retried, abandoned, exit_reason)`; `notify_loop(state, *, now_fn, sleep_fn, opener=None, spawn=None, stamp=None)` con la classe `_Notifier` (N2-N7); `kick_notifier(conn, state, *, now)` (K1); `_take_lock(state, name=LOCK_FILE)` generico; `log_error(state, error, secrets: tuple, at)`; `_failed` passa `rev=item.rev` a `mark_failed`. Docstring del modulo aggiornato.
- `telegram`: `Bot(key, chat, opener)`, `_run_notify` (testo → `check_text`, un codice → `TelegramError("rejected")` senza chiamata; poi `send`), `OPS = {"notify": ghops.Op(_run_notify, "telegram", "safe", uses=("telegram",))}`; `json.dumps(body)` senza `ensure_ascii=False` (M3). Il docstring di `telegram.py:13` ora è vero (M8: `ghdrain` importa `telegram`).
- `ghops.Clients`: `telegram=None`, `forbidden=None` in fondo (D9).
- `cli`/`board_cli`: `board notify-wait [--stamp]` (`--stamp` nascosto dall'aiuto), `notify_wait_cmd(state, stamp=None)` (non nomina `kick` né `_spawn`); `telegram_status` senza il token delle bacheche dice «spenti (manca il token delle bacheche): `<programma> board token set`» (M4), e con il token non sicuro «spenti (token delle bacheche non sicuro): `<programma> board token status`».
- `runner._kick`: `kick`, poi `kick_notifier` in un `try` suo.
- `session.queue_line`: «`<n>` avvisi Telegram non mandati» (`summary["notify"]["abandoned"]`), una riga sola, rimedio: coda ferma, poi `board telegram status`, poi `board status`.
- `paths.TEST_ENVS`: `TOLLGATE_NOTIFY_TIMES`.

Come funziona il notificatore (N2-N7): 5 prove del lucchetto ogni 0,2 s (con `sleep_fn`); con il lucchetto preso esce `locked` e scrive l'uscita solo se `stamp` è uguale al timbro (D13). A ogni passo legge chiave e chat (servono anche per redigere il registro), apre il DB, abbandona le illeggibili (`broken(conn, "telegram")`, D2), prende `next_notify`, chiude il DB; oltre `horizon` esce, al tetto `life` lascia il lucchetto e avvia un successore (senza `--stamp`), nel futuro dorme `min(next_at − ora, poll)`; scaduta: `notify_skip`, poi `no_telegram` se manca chiave o chat → `done` con `{"sent": false, "reason"}` e `sync` `skipped`; repo non di github.com → abbandono; altrimenti invio con il DB chiuso e un `Clients` nuovo, poi `mark_done`/`mark_failed` con il `rev` letto. Un'eccezione di un passo va nel registro (redatta con token, chiave e chat), conta `transient` se la voce è nota, e il ciclo dorme `poll` anche se la registrazione fallisce. Senza token delle bacheche esce (`no_token`) e le voci restano. Prima di uscire senza voci lascia il lucchetto e ricontrolla una volta (N7). Scrive l'uscita in ogni caso (anche `life` e `no_token`).

K1: in modo di test solo con `TOLLGATE_BOARD_KICK=1` e `TOLLGATE_NOTIFY_TIMES` valida; token presente; una `notify` entro `horizon`; chiave e chat presenti oppure la voce già scaduta; lucchetto libero (prova non bloccante, subito rilasciata); nessun avvio di meno di 5 s senza un'uscita scritta dopo; timbro scritto prima di `_spawn(... "notify-wait", "--stamp", <timbro>)`. Non guarda blocchi di GitHub né il timbro dello svuotatore. Non solleva mai.

## RED

Ho scritto i test prima del codice, ma non li ho lanciati prima di cominciare l'implementazione (scostamento dall'ordine TDD, vedi sotto). Il RED l'ho riprodotto dopo, onestamente, lanciando i test nuovi e cambiati su una copia di HEAD `e67a951` (`git archive HEAD | tar -x` in una cartella `/tmp/tollgate-red-*`, poi cancellata), un modulo alla volta. Uscita completa in `task-13-red.log`; in sintesi:

```
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_notifier
Ran 16 tests — FAILED (errors=16)   (ghdrain senza notify_loop, boards senza notify_skip, ghqueue senza next_notify, «tipo di voce sconosciuto: notify»…)
$ … tests.test_boards.NotifyTest            Ran 7 — FAILED (failures=5, errors=1)  (nessuna notify in coda)
$ … tests.test_ghdrain.KickNotifierTest     Ran 2 — FAILED (errors=2)              (nessun kick_notifier)
$ … tests.test_check_session.QueueLineTest  Ran 12 — FAILED (failures=4, errors=1) (nessuna parte degli avvisi)
$ … tests.test_outbound / test_outbound_canaries   KeyError: 'notify' all'import
$ … tests.test_telegram                     Ran 11 — FAILED (errors=1): UnicodeEncodeError sul surrogato isolato
$ … tests.test_ghqueue.ChannelTest          Ran 4 — FAILED (failures=1)
```

I test con processi veri di `NotifierProcessTest` non li ho lanciati sulla copia di HEAD (aspetterebbero 20 s ciascuno per fallire).

## GREEN

Corsa mirata (`task-13-green-mirata.log`):

```
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_notifier tests.test_ghdrain
Ran 94 tests in 158.143s — OK
$ PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_notifier tests.test_ghdrain
Ran 94 tests in 157.417s — OK
```

Suite (`suite-task-13.log`), lanciata in background con le tre righe del brief:

```
== Python 3.11.16   Ran 5099 tests in 2352.700s   OK (skipped=16)
== Python 3.13.5    Ran 5099 tests in 2342.373s   OK (skipped=14)
exit 0
```

Dopo le corse: nessun processo `notify-wait` o `board drain` vivo, nessuna cartella `tollgate-*` dei test rimasta in `/tmp`, nessun `__pycache__`.

## File cambiati

Produzione: `bin/tollgate_analysis/boardview.py`, `bin/tollgate_analysis/outbound.py`, `bin/tollgate_checks/session.py`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/boards.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/ghops.py`, `bin/tollgate_core/ghqueue.py`, `bin/tollgate_core/paths.py`, `bin/tollgate_core/telegram.py`, `bin/tollgate_hooks/runner.py`.

Test: nuovo `tests/test_notifier.py` (16 test in processo); `tests/helpers.py` (`bot_key()` costruita a pezzi, `TG_CHAT_ID = "424242"`, `telegram_files`, `telegram_fake`, `telegram_calls`); `tests/test_ghdrain.py` (`KickNotifierTest`: `test_kick_notifier_rule`, `test_kick_notifier_crash_guard`; `NotifierProcessTest`: `test_notify_from_single_hook`, `test_signal_after_finished_drainer`, `test_one_notifier_one_send`, `test_notifier_exits`, `test_notifier_retries_lock_briefly`, `test_notifier_pid_in_lock`, `test_sync_not_blocked_by_notifier`; la chiamata a `log_error` con `()`); `tests/test_boards.py` (`NotifyTest`, 7 test, compreso il caso D1 del subagente); `tests/test_check_session.py` (`test_session_line_notify_failures`); `tests/test_outbound.py` (`test_kinds_match_ops` → `set(KINDS) == set(ghops.OPS) | set(telegram.OPS)`, tabelle con `notify`, canale atteso); `tests/test_outbound_canaries.py` (`notify` in `CLEAN`, `GITHUB_CLEAN` per i conti dello svuotatore, `test_notify_canaries`); `tests/test_telegram.py` (`:156` in `assertFalse`, `test_lone_surrogate_text`); `tests/test_board_cli.py` (`test_telegram_status_lines` con il token delle bacheche, `:898` in `assertFalse`); `tests/test_ghqueue.py` (`test_kind_channel`: sul canale `telegram` solo `notify` e il tipo di prova).

## Scostamenti dal piano, e perché

1. **`notify_loop(..., stamp=None)` e `notify_wait_cmd(state, stamp=None)`**, con `board notify-wait --stamp <ora>` nascosto: D13 vuole che un notificatore che trova il lucchetto preso scriva l'uscita solo se il timbro è il suo; per saperlo deve ricevere l'ora d'avvio da `kick_notifier`. Il successore di N7 parte senza `--stamp`. `spawn` ha valore di base `None` (risolto in `_spawn` alla chiamata), così un test che sostituisce `ghdrain._spawn` vale anche qui.
2. **`no_telegram` lo decide `notify_loop`, non `notify_skip`**: `notify_skip(conn, item, *, now)` non ha lo `state` per guardare i file. In più `notify_skip` ha `delay` per nome (il notificatore passa quello dei suoi tempi). Ordine: payload illeggibile, `ended`, `stale`, `no_telegram`.
3. **Righe del brief diverse dal codice**: `mark_failed` era a `ghqueue.py:310` (non `:258` né `:226`); i chiamanti di `log_error` erano cinque: `ghdrain.py:184` e `:274`, `board_cli.py:367` (non `:209`/`:214`), `runner.py:233` (`_lead_seen`) e `:405` (il ramo di `refresh`). Tutti passano ora una tupla.
4. **La riga di sessione non ha la parte «differenze da guardare»**: nel codice non c'è ancora (decisione 26, `board_reported`, arriva con l'allineamento). `test_session_line_notify_failures` prova una riga sola con scritte abbandonate, coda ferma e avvisi insieme, anche attraverso il hook `SessionStart`.
5. **`test_sync_not_blocked_by_notifier`**: con `delay` 8 s il `board sync` del test (molte chiamate a `fakegh`) durava più della scadenza e il notificatore usciva prima della prova. Ho allargato i tempi del solo test a `"60,0.1,120,300"` e, verificato il `sync`, il test anticipa `next_at` con un `UPDATE` sulla sua connessione, così il notificatore manda e finisce entro il test.
6. **Lo svuotatore con `rev`** (minore 1 della parte 1): un fallimento di una voce sostituita durante la chiamata ora è `ignored` e non conta un tentativo sul valore nuovo. Nessun test esistente dipendeva dal comportamento di prima.
7. **`telegram_status` con il token delle bacheche non sicuro**: oltre al caso «manca» chiesto da M4, una riga con `board token status` (stesso rimedio di `session._STOPPED`).
8. **`TOLLGATE_NOTIFY_TIMES` malformata**: valgono solo quattro numeri finiti e **positivi** (anche `poll` 0 è malformato: darebbe un giro stretto).

## Autorevisione

- Segreti: nessuna chiave o token letterale nei file; la chiave dei test è `"123456" + ":" + "A" * 34`, la chat `424242`. Le asserzioni su URL e testi con la chiave usano `assertFalse(x in y, "testo fisso")`. Il registro degli errori è redatto con token, chiave e chat (`test_notifier_log_redacts_both_secrets`). `TelegramError` resta a testo fisso; il testo dell'avviso passa da `check_text` prima di uscire. `/usr/bin/grep -ra` sul diff non trova forme di token.
- Rete e GitHub: tutti i test di Telegram stanno sotto `no_network()` con il finto a file o un `opener` del test; `test_telegram_failure_never_touches_github` verifica che il notificatore non chiami `gh`, non metta blocchi e non tocchi le voci `github`.
- Processi: i test con processi veri usano `HOME`, stato e Telegram temporanei e `TOLLGATE_NOTIFY_TIMES` corti; `settle()` in `addCleanup` aspetta lucchetti liberi e un'uscita scritta per ogni avvio, e solo se qualcosa resta vivo ferma il gruppo dal PID del lucchetto (`stop_group`, mai per nome); `popen` ferma il suo processo per PID. `test_notifier_exits` verifica nessuno zombie (`waitpid(-1)` → `ChildProcessError`).
- N6: il DB si apre e chiude a ogni passo e intorno all'invio; nessuna transazione aperta durante il sonno o la chiamata.
- I nomi `kick` e `_spawn` restano solo in `ghdrain.py` e `runner.py` (`test_kick_and_spawn_named_only_in_hook_path` verde). ~~`telegram.OPS` lo usa solo `ghdrain` (le guardie dei canarini verdi).~~ Corretto nel giro 1 (I3): nel commit `a3bd5b8` la guardia su `telegram.OPS` **mancava**; la guardia esistente guardava solo `ghops`.
- Hook: `kick_notifier` costa un `lstat` senza token, e con il token una `SELECT` sulle voci `telegram`; non solleva mai; `test_hook_import_does_not_load_network_modules` verde (`urllib` resta dentro le funzioni).

## Dubbi

1. **Ordine TDD**: i test li ho scritti prima del codice, ma il primo lancio è venuto dopo l'implementazione; il RED registrato è riprodotto su una copia di HEAD. Il controller valuti se basta.
2. **Doppio avviso possibile**: un'eccezione dopo un invio riuscito (per esempio il DB che non si apre per `mark_done`) conta come `transient` e l'avviso riparte. È il costo già scritto nella decisione 29 («un avviso doppio dopo un timeout»), qui esteso a questo caso.
3. **Redazione della chat**: `log_error` sostituisce con `[token]` ogni comparsa dell'`id` della chat nel messaggio; un `id` corto può coprire anche numeri che non c'entrano. Ho preferito redigere troppo.
4. **`retried`** conta ogni fallimento con attesa; l'evento `sync` `retry` resta solo al primo (come lo svuotatore).
5. **Documentazione**: `docs/uso/bacheche.md` e la spec non nominano ancora `board notify-wait`, il notificatore e la riga degli avvisi; li ho lasciati al Task 16 (spec rev 40).
6. **Durata**: i 7 test con processi veri prendono circa 70 s in tutto (attese reali di `delay` 2 s e della chiusura dei processi).


## Fix round 1

Rilievi corretti: I1, I2, I3, M3, M4 di `task-13-review.md` (gli altri minori restano nel ledger).

### Cosa ho cambiato

- **I1** (`bin/tollgate_core/ghdrain.py`, `_Notifier`): dopo un invio riuscito il notificatore ricorda in memoria (`self.sent`) l'(`id`, `rev`) e il risultato, **prima** di aprire il DB per `mark_done`. Se l'esito non si scrive, al passo dopo, trovata la stessa coppia con `next_notify`, non rimanda: riprova subito solo `mark_done` (con l'evento `sync` `done`). `step_failed` non registra un `transient` su una voce già partita (non conta un tentativo per un avviso arrivato, né la porta all'abbandono). `NotifyResult.sent` conta ora i messaggi partiti, anche se l'esito non si è scritto.
- **I2**: il tetto `life` si guarda in `run` prima di ogni passo (non più dentro `step`, dopo le letture); al tetto il successore parte solo se `upcoming()` legge una voce entro `horizon`. Nuovo `NOTIFY_MAX_FAILURES = 5`: dopo cinque passi falliti di fila **senza un fallimento registrato su una voce** (voce non nota, voce già mandata, registrazione fallita) il notificatore esce con il nuovo `exit_reason` `errors`, lascia il lucchetto e scrive l'uscita; K1 lo riavvia al prossimo hook. Un passo riuscito o un fallimento registrato azzera il conto (un fallimento registrato porta comunque la voce verso l'abbandono, quindi il ciclo resta finito).
- **I3** (`tests/test_outbound_canaries.py`): `test_only_notifier_calls_telegram_ops`: per ogni sorgente di `bin/` fuori da `tollgate_core/telegram.py` e `tollgate_core/ghdrain.py`, `module_uses(source, "telegram", ("OPS",))` vuoto; casi finti riconosciuti (attributo, `as`, `from .telegram import OPS`) e uno che non lo è (`telegram.send`); controllo positivo su `ghdrain.py`. Corretta la frase dell'autorevisione che la dava per coperta.
- **M3** (`tests/test_notifier.py`): le due `assertIn` sul registro con la chiave finta sono `assertTrue(x in text, "testo fisso")`.
- **M4** (`tests/test_ghdrain.py`): `NotifierProcessTest.setUp` entra in `no_network()` (copre le chiamate a `notify_loop` nel processo del test, non i figli).

### Test che coprono la modifica

- `tests.test_notifier.NotifyLoopTest.test_sent_once_when_outcome_not_recorded` (I1): `mark_done` e `mark_failed` che sollevano sempre → **un** `sendMessage`, `mark_done` provato `NOTIFY_MAX_FAILURES` volte, uscita `errors`, voce `pending`, registro entro 5 righe; poi `mark_done` che fallisce due volte e poi riesce → un invio, voce `done`, zero tentativi, un solo `sync` `done`.
- `test_notifier_exits_when_steps_keep_failing` (I2): `db.open_db` che solleva sempre → `NR(exit_reason="errors")`, 5 righe nel registro, nessun successore, uscita scritta, sonni sotto `life`; quattro fallimenti e poi il DB che torna → l'avviso parte (il conto si azzera).
- `test_life_checked_before_failing_step` (I2): `notify_skip` che solleva sempre, con la registrazione che riesce → esce a `life` con un successore; con `upcoming()` falso → esce a `life` senza successore.
- `tests.test_outbound_canaries.CanaryTest.test_only_notifier_calls_telegram_ops` (I3).

### Comandi e uscite

RED (`task-13-fix-1-red.log`), sul codice di `a3bd5b8` con i test nuovi:

```
test_sent_once_when_outcome_not_recorded      FAIL: AssertionError: 361 != 1
test_notifier_exits_when_steps_keep_failing   exit 124 (timeout 120 s: il ciclo non finisce)
test_life_checked_before_failing_step         FAIL: successore avviato senza voci leggibili
test_only_notifier_calls_telegram_ops         OK sul codice vero (nessun violatore); con un modulo temporaneo
                                              bin/tollgate_core/zz_prova_guardia.py che usa telegram.OPS (poi
                                              cancellato): FAIL ['tollgate_core/zz_prova_guardia.py'] != []
```

GREEN (`task-13-fix-1-green.log`):

```
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghdrain tests.test_notifier tests.test_outbound_canaries
Ran 115 tests in 166.115s — OK
$ PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_ghdrain tests.test_notifier tests.test_outbound_canaries
Ran 115 tests in 166.883s — OK
```

Dopo le corse nessun processo `notify-wait` o `board drain` vivo.

### Costi nuovi

- **Avviso doppio ancora possibile, uno per processo**: la memoria di (`id`, `rev`) vive solo nel processo. Se l'esito di un invio non si scrive per cinque passi di fila il notificatore esce (`errors`) e quello che K1 avvia al prossimo hook, non sapendo dell'invio, rimanda una volta. Con un guasto di scrittura del DB che dura, quindi, al più un avviso in più per ogni riavvio da un hook (e gli hook stessi, con il DB che non scrive, falliscono). Resta anche il doppione dopo un crash fra l'invio e `mark_done`.
- **Un nuovo `exit_reason`, `errors`**, oltre a `none`, `life`, `locked`, `no_token` dell'interfaccia del brief.
- **Con il DB guasto il notificatore esce dopo circa 5 `poll`** (25 s in produzione) invece di aspettare: l'avviso aspetta il prossimo hook. Il registro cresce di al più 5-10 righe per avvio (prima: una ogni 5 s senza tetto).
- `NotifyResult.sent` conta i messaggi partiti, non le voci chiuse: con l'esito non scritto, `sent` è 1 e la voce resta `pending`.

### Suite del giro 1

`suite-task-13-fix-1.log`, lanciata in background con le tre righe del brief:

```
== Python 3.11.16   Ran 5103 tests in 2897.007s   OK (skipped=16)
== Python 3.13.5    Ran 5103 tests in 3488.077s   OK (skipped=14)
exit 0
```
