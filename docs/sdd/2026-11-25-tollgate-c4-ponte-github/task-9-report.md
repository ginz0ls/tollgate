# Task 9: report dell'implementatore

**Status:** DONE_WITH_CONCERNS (i dubbi sono in fondo: niente di bloccante)
**Commit:** `b70566b` tollgate C4a: svuotamento staccato della coda con lucchetto, budget, attese e comandi board
**Suite:** `PYTHONWARNINGS=error::ResourceWarning tests/run` → `exit 0`; 3.11.16: 4829 test OK (16 saltati), 3.13.5: 4829 test OK (14 saltati); nessun «unclosed» (`suite-task-9.log`).

## Cosa ho implementato

- `bin/tollgate_core/ghdrain.py` (nuovo): le costanti del brief (`DRAIN_BUDGET_S`, `SYNC_BUDGET_S`, `CALL_TIMEOUT_S`, `KICK_INTERVAL_S`, `RATE_LIMIT_MAX_S`, `LOCK_FILE`, `STAMP_FILE`, `ERRORS_LOG`, più `KICK_ENV`), `DrainResult`, `drain`, `kick`, `_spawn`, `log_error`.
- `bin/tollgate_core/board_cli.py`: `sync`, `drain_cmd`, `retry`, `status`; `token_set` e `token_remove` tolgono il blocco `auth` con una connessione che non migra (`_clear_auth_block`, D16).
- `bin/tollgate_core/cli.py`: parser `board sync|drain|retry [--id N]|status [--json]` (dentro il sottoparser `board_cmd` già esistente); `run_hook(..., kick=True)` solo per `hook`.
- `bin/tollgate_hooks/runner.py`: parametro `kick: bool = False`; `_kick` nel `finally`, dopo `signal.alarm(0)` e prima di `conn.close()`, con l'import di `ghdrain` dentro la funzione (un hook senza connessione non carica i moduli della coda).
- Test: `tests/test_ghdrain.py` (nuovo, 26 test), `tests/test_board_cli.py` (+3), `tests/test_outbound_canaries.py` (+2 e la guardia estesa).

## L'ordine esatto dei passi

**`drain(state, *, budget, force, now=None)`**
1. `paths.ensure_dirs`; apre `LOCK_FILE` (0600, `O_CLOEXEC`) e prova `flock(LOCK_EX | LOCK_NB)`: se è preso torna `DrainResult(..., locked=True)` senza fare niente. Preso: tronca il file e scrive il suo PID.
2. Fissa la scadenza del budget con `_clock()` (monotono).
3. `boardtoken.read`: senza token torna subito (niente DB, niente chiamate; decisione 6).
4. `db.open_db`.
5. Abbandona le voci di `ghqueue.broken(conn)` con il loro `rev`; per ogni `True` un `sync` `abandoned` con `error_class: null`.
6. `active_block`: un `rate_limit` non scaduto ferma sempre; `auth`/`auth_agent` fermano se non c'è `force`. Torna con `blocked`/`until`.
7. Crea `<stato>/tmp` 0700; **un solo** `ghops.Clients` (token, `CALL_TIMEOUT_S`).
8. `ghqueue.due(conn, now, force)` letta una volta; per ogni voce, in ordine di `id`:
   - budget: se restano meno di `CALL_TIMEOUT_S` secondi si esce (il commento dice che un'operazione con più chiamate può sforare);
   - gruppo già fermo (`repo_key`, `issue`): si salta;
   - tipo fuori da `outbound.KINDS` o da `ghops.OPS`, o `repo_key` che non è di github.com: `abandon(rev=item.rev)` e `sync` `abandoned`; con `False` il gruppo si ferma;
   - S22 sotto `force`: tipo `check_first` con `error_class` non nullo e `updated_at + RETRY_DELAYS_S[0]` nel futuro → il gruppo si ferma, nessuna chiamata;
   - `outbound.check(kind, payload, forbidden_now())` senza `normalize`: con problemi `abandon(rev=item.rev)` e `sync` `skipped`/`forbidden` con `attempts: 0`, `error_class: null` e solo `{field, code}`; con `False` il gruppo si ferma;
   - `Target` (con `ref_key = item_key("draft", repo_key, issue, {"project": …})` per un `field_value` su una bozza);
   - `OPS[kind].run`: `CallFailed` dà classe, «rete assente» (solo `transient` con stato nullo), client e `retry_after_s`; un'altra `Exception` va in `board-errors.log` (ora, tipo, messaggio redatto con `ghcli.redact` e il `Secret`) e vale `transient` contato, senza «rete assente»;
   - successo: `mark_done(rev=item.rev)`; con `True` `sync` `done` (con gli `attempts` della riga, cioè i fallimenti precedenti) e, se in `meta` c'è un blocco (`rate_limit` scaduto o `auth`/`auth_agent` scavalcato da `force`), `clear_block`; con `False` il gruppo si ferma (sostituita durante la chiamata);
   - fallimento: il gruppo si ferma; `rate_limit` → `set_block` con `until = ora + min(max(retry_after_s, 60 * 2 ** (max(strikes, 1) - 1)), 3600)`, `strikes` del blocco di prima (anche scaduto) + 1; `auth` → `auth` se `CallFailed.client == "board"`, altrimenti `auth_agent`; `mark_failed(count=…)` con `count` vero solo per `transient`/`rejected`, e falso per la rete assente sotto `force`; `"ignored"` non registra niente; `"abandoned"` → `sync` `abandoned` con la classe; `"retry"` → `sync` `retry` solo se la voce letta aveva `error_class` nullo (il primo fallimento, o il primo dopo una sostituzione); `rate_limit`, `auth` e la rete assente chiudono lo svuotamento.
9. `DrainResult` con il blocco attivo alla fine; `conn.close()` nel `finally`; poi tronca il file del lucchetto e chiude il descrittore (il lucchetto si libera).

**`kick(conn, state, *, now)`** (tutto dentro `try/except Exception: return False`)
1. In modo di test, senza `TOLLGATE_BOARD_KICK=1` → `False` (nessuna lettura).
2. Timbro `board-drain.stamp` (contiene l'ora `clock.fmt(now)`): se dista meno di `KICK_INTERVAL_S` in valore assoluto → `False`.
3. `boardtoken.status` diverso da `present` → `False` (solo `lstat`).
4. `active_block` non nullo, o `ghqueue.due` vuota → `False`.
5. Scrive il timbro con `now`, poi `_spawn([sys.executable, "-B", db.BIN_PATH, "board", "drain"])`; `True`.
Nessun passo chiama `gh`.

**`_spawn(argv)`**: `fork`; il padre fa `waitpid` del primo figlio e torna. Il primo figlio, dentro `try: … finally: os._exit(127)`: `setsid`, `fork`, `os._exit(0)`. Il nipote: 0-2 su `/dev/null`, `closerange(3, min(SC_OPEN_MAX, 65536))`, `execv`; se `execv` fallisce, il `finally` lo fa uscire con 127 (D3). Il commento spiega perché non `Popen`.

## Evidenza TDD

**RED** (`task-9-red.log`): i tre file di test copiati su `git archive cbbbf65` (senza il codice del task):
- `tests.test_ghdrain`: `ImportError: cannot import name 'ghdrain' from 'tollgate_core'`, FAILED (errors=1).
- `tests.test_board_cli`: lo stesso `ImportError` (importa `ghdrain`), FAILED (errors=1).
- `tests.test_outbound_canaries`: FAILED (failures=1, errors=2): `test_submit_callers_are_covered` (gli elenchi nominano moduli che non ci sono), `test_canaries_never_reach_github` e `test_only_submit_and_drain_write` senza `board_cli.sync` e `ghdrain.py`.
- Prima di aggiornare la guardia, sul codice del task: `test_submit_callers_are_covered` falliva con «Items in the first set but not the second: 'tollgate_core/ghdrain.py' 'tollgate_core/board_cli.py'».

**GREEN** (`task-9-green.log`): `PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghdrain tests.test_board_cli tests.test_outbound_canaries`: python3 56 test OK in 45,8 s; python3.11 56 test OK in 46,5 s. Suite intera sopra.

Durante il lavoro due test sono stati corretti (non il codice): in `test_drain_stores_only_error_class` la voce con l'eccezione generica stava dietro il 401 che chiude lo svuotamento e non partiva mai (riordinata); in `test_sync_prints_summary` `force` riprova anche la voce rifiutata (attesa da «0 da riprovare» a «1 da riprovare») e il registro di `fakegh` andava tolto prima del caso senza token.

## I test (elenco del brief → dove)

`tests/test_ghdrain.py`
- `DrainTest`: `test_drain_sends_due_in_order` (ordine di `id` non dei numeri, un solo `Viewer`, un'attesa di `WRITE_GAP_S` sul tempo finto), `test_drain_stops_group_after_failure` (422 sulla testa di A: la 2 di A non parte, B sì), `test_network_down_closes_drain_for_all_groups` (la seconda metà di quel caso del brief: una sola chiamata, B senza tentativi), `test_drain_marks_done_and_records_sync`, `test_transient_schedules_retry_once_event`, `test_abandon_records_event`, `test_rate_limit_blocks_without_attempt` (60/120/240, 120/120/240, tetto 3600, `force` prima della scadenza non chiama, un successo toglie gli `strikes`), `test_auth_blocks_until_token_set` (anche `remove`, `sync` riuscito; un `sync` che non manda niente lascia il blocco), `test_auth_agent_blocks_with_own_reason` (401 su `issue_get` di una voce `item` del client `board`), `test_network_down_keeps_item` (60/300/1800, nessun abbandono, `force` non conta), `test_drain_passes_draft_ref_key` (un titolo con `|` e `%`), `test_refilter_before_call` (anche payload illeggibile e tipo sconosciuto), `test_force_respects_first_wait_for_check_first` (S22), `test_unexpected_exception_is_logged_and_transient`, `test_drain_stores_only_error_class` (canarino, `PROVA-123` e una forma di token nello stderr di `fakegh` per un 500 e un 401, più un `ValueError` col token: niente nel DB, niente in `board-errors.log`).
- `LockAndProcessTest` (tempo vero): `test_second_drainer_exits`, `test_concurrent_drains_send_once` (tre scritture, una volta ciascuna, due `board drain` insieme), `test_drain_holds_no_transaction_during_call` (`BEGIN IMMEDIATE` di un'altra connessione con 0,5 s di attesa mentre `fakegh` dorme 3 s: meno di 1 s), `test_drain_respects_budget`.
- `KickTest`: `test_kick_conditions`, `test_kick_never_runs_gh`, `test_hook_kicks_after_alarm_off` (ordine `alarm(0)` → `kick` con la connessione aperta; senza `kick=True` niente; un `kick` che solleva non cambia l'esito), `test_cli_never_kicks` (`ruling add` riuscito con token e voce scaduta: nessun `_spawn`; controllo positivo: `kick` diretto sì).
- `SpawnTest`: `test_spawn_leaves_no_zombie`, `test_spawn_failed_exec_never_continues` (D3).
- `HookDoesNotWaitTest.test_hook_does_not_wait_for_drain` (`hooks/run SessionStart` vero, `sleep_s: 10`).

`tests/test_board_cli.py` (`QueueCommandsTest`): `test_sync_prints_summary` (anche la riga del blocco che resta), `test_retry_and_status_json`, `test_token_set_and_remove_clear_block` (anche `auth_agent` e `rate_limit` che restano, schema 7 che resta 7 senza `gh_queue`, file vuoto senza `meta`).

`tests/test_outbound_canaries.py`: `test_canaries_never_reach_github` (dieci voci pulite tutte `done`, controllo positivo su `Bacheca` nel registro; 100+ voci ostili scritte a mano tutte `abandoned` con il loro `sync` `skipped`/`forbidden`), `test_only_submit_and_drain_write` (N1 con il caso `import tollgate_core` → `tollgate_core.ghqueue.submit`; le scritture di `ghops` solo da `ghdrain`; nessuna `INSERT|UPDATE|DELETE|REPLACE … gh_queue` fuori da `ghqueue.py`, con i controlli positivi). `QUEUE_READERS` = `board_cli.py`, `ghdrain.py`.

## Come ogni test che avvia un processo lo ferma

- `test_hook_does_not_wait_for_drain`: legge il PID dal file del lucchetto e registra subito `addCleanup(stop_group, pid)`; `stop_group` legge il gruppo con `os.getpgid(pid)` (rifiuta il gruppo del test), `os.killpg(gruppo, SIGTERM)` (il nipote e il suo `fakegh`), poi aspetta che il PID non esista più o sia raccolto, con `SIGKILL` al gruppo dopo 10 s e un'asserzione finale. Gli `addCleanup` stanno dopo quelli delle cartelle, quindi girano prima della loro cancellazione. Il test aspetta poi da sé che il lucchetto si liberi e che il PID sparisca.
- `test_spawn_leaves_no_zombie`: lo stesso `stop_group` sul PID scritto dal nipote; il test aspetta anche che finisca da solo.
- `test_spawn_failed_exec_never_continues`: nessun processo resta (il nipote esce con 127); se un secondo processo continuasse il codice del test, scriverebbe un segnale ed uscirebbe con `os._exit(0)`.
- `LockAndProcessTest`: i `board drain` sono figli diretti con `Popen`, `communicate` nel test e un `addCleanup` che li uccide per oggetto (PID) e li raccoglie se sono ancora vivi.
- `test_kick_conditions`, `test_kick_never_runs_gh`, `test_cli_never_kicks`: `_spawn` sempre sostituito.
- Mai `pkill`, `killall` o `kill` per nome.

**Controllo dei processi rimasti** (`ps -u <utente> -o pid,pgid,etime,args` filtrato sul percorso del worktree e su `board drain|fakegh`): «nessun processo rimasto» dopo i test mirati (prima della suite), dopo la suite e dopo le corse RED/GREEN registrate.

## File cambiati

`bin/tollgate_core/ghdrain.py` (nuovo), `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_hooks/runner.py`, `tests/test_ghdrain.py` (nuovo), `tests/test_board_cli.py`, `tests/test_outbound_canaries.py`. Nessun file vietato toccato (`ghqueue.py`, `ghops.py`, `ghcli.py`, `outbound.py`, `fakegh.py`, `boardtoken.py`, il gate).

## Scostamenti e perché

1. **`DrainResult.locked: bool = False`**, un campo in più in coda con il valore di default: `board sync` deve dire «svuotamento già in corso», e solo `drain` sa se ha preso il lucchetto (controllarlo da fuori sarebbe una corsa). I sei campi del piano restano.
2. **`ghdrain.KICK_ENV = "TOLLGATE_BOARD_KICK"`** e **`ghdrain.log_error`** pubblica (la usa anche `board_cli.drain_cmd`).
3. **Senza token `drain` non fa niente** (nemmeno l'abbandono delle voci guaste): decisione 6, e `kick` non parte comunque; `board sync` dice prima la riga del token ed esce 1.
4. **Il tipo sconosciuto e il `repo_key` non di github.com** (scritti a mano nella tabella) diventano `abandoned` con `sync` `abandoned` senza classe, non `skipped`/`forbidden`: non sono un contenuto rifiutato dal filtro, e `Problem` non ha un campo adatto.
5. **Il «primo `retry`»** (decisione 18) si riconosce da `error_class` nullo nella riga letta, non da `attempts == 1` (che una sostituzione azzera, come dice la ri-revisione del Task 7): vale anche per `rate_limit` e `auth`, che scrivono la classe senza contare il tentativo.
6. **Un'eccezione che non è `CallFailed`** conta un tentativo `transient` ma non chiude lo svuotamento: è un guasto della voce, non della rete.
7. **`sync` con un blocco che resta** esce 1 e aggiunge una riga sullo stderr con il rimedio (`… board token set`, `gh auth login`, o la scadenza del limite); la riga del brief resta la prima, su stdout. Le voci fermate dal filtro contano tra le «abbandonate» della riga (sono `abandoned` nella tabella).
8. **`board status`** apre il DB con `db.open_db` (come `retry`): migra e lo crea se manca; solo i comandi del token non lo toccano. Il testo stampa stato, motivo, attese, abbandonate (con il comando `… board retry`) e l'ultima scritta.
9. **`board drain` con il lucchetto preso** esce 0 in silenzio (stdout e stderr vuoti, verificato).
10. **`closerange`** al più fino a 65536: con Python 3.11 (senza `close_range`) `closerange(3, 2**30)` dura 120 s, misurato.

## Cosa può andare storto (e il test)

- Un hook che aspetta GitHub → `test_hook_does_not_wait_for_drain` (wrapper fuori entro 8 s con due chiamate da 10 s), `test_kick_never_runs_gh`.
- Uno svuotatore avviato da un comando del modello nella sandbox → `test_cli_never_kicks`, `kick=True` solo nel ramo `hook` di `cli.main`.
- Un hook che scrive e aspetta la transazione dello svuotatore → `test_drain_holds_no_transaction_during_call`.
- Due svuotatori che mandano due volte → `test_second_drainer_exits`, `test_concurrent_drains_send_once`.
- Una scrittura che salta `submit` o `ghdrain` → `test_only_submit_and_drain_write`, `test_submit_callers_are_covered`.
- Uno svuotamento che insiste con un limite di frequenza → `test_rate_limit_blocks_without_attempt`.
- Il testo di un errore nello stato → `test_drain_stores_only_error_class`, `test_unexpected_exception_is_logged_and_transient`.
- Un canarino che arriva alla chiamata → `test_canaries_never_reach_github`, `test_refilter_before_call`.
- Un nipote che continua il codice del padre se `execv` fallisce → `test_spawn_failed_exec_never_continues`.
- Uno zombie o un `ResourceWarning` → `test_spawn_leaves_no_zombie`, suite con `error::ResourceWarning`.
- Un doppione dopo un 500 sotto `force` (S22) → `test_force_respects_first_wait_for_check_first`.
- Una voce persa senza rete → `test_network_down_keeps_item`.
- Un comando del token che migra lo stato vero → `test_token_set_and_remove_clear_block` (schema 7 resta 7).

## Autorevisione

- Completezza rispetto al brief e a `carry.md` (Task 9): tutte le firme, le costanti e i test nominati; D2 (solo `abandon` con `rev` e `mark_failed(count=False)`, nessun SQL di scrittura su `gh_queue`: le mie letture sono `SELECT` di `kind`, `work`, `attempts`, `updated_at`), D3, D16, D18 (`paths.program_command` in ogni messaggio con un comando; `test_manifest` verde), D21, `broken` all'inizio, `max(strikes, 1)`, S22, `check` senza `normalize`, un solo `Clients`, blocco da `CallFailed.client`, stato nullo «rete assente» solo per `transient`, guardia N1.
- `kick` non solleva: tutto in un `try`, e `runner._kick` ha un secondo `try` attorno all'import.
- Nessuna asserzione stampa l'ambiente o il token; le forme di token si costruiscono a pezzi.
- Nessun `__pycache__`; i file nuovi aggiunti prima della suite.

## Dubbi

1. **`test_hook_does_not_wait_for_drain` dura circa 22 s** e `LockAndProcessTest` circa 10 s (tempo vero, voluto dal brief). Sotto carico la suite è passata; i tempi sono larghi (8 s per il wrapper, 40 s per il lucchetto).
2. **S22 vale anche dopo un `rate_limit`** su una creazione: la classe scritta non è nulla, quindi un `board sync` entro 60 s non la ritenta. È prudente (non si sa se GitHub ha applicato), ma è più largo della lettera della ruling («dopo un 500»).
3. **Blocco `auth` con `strikes: 1`**: per `auth` e `auth_agent` gli `strikes` non hanno senso; `set_block` vuole un intero e ho messo 1.
4. **Una voce sostituita durante lo svuotamento ferma il resto del suo gruppo** fino allo svuotamento dopo (entro 30 s, al hook successivo): tiene l'ordine per `id`, al costo di un giro.
5. **`board status` e `board retry` migrano lo stato**, come scritto in «Cosa C4a lascia pronto per C4b» per gli «altri comandi `board`»: se la sonda di C4b li usasse dal checkout di sviluppo, porterebbero lo stato vero allo schema 8.

## Fix round 1

Rilievi di `task-9-review.md` e istruzioni di `task-9-fix-1.md`: I1 e i minori m1, m2, m3, m5, m6, m7, m8, m9, m11, m12, m13, m14, m16. Fuori da questo giro, come da istruzioni: m4, m10, m15 e il timbro scritto prima di `_spawn`.

### Cosa ho cambiato

- **I1** (`ghdrain._held_by_first_wait`): sotto `force` la prima attesa S22 vale solo per `error_class == "transient"`. Dopo `auth`, `rate_limit` o `rejected`, una volta rimediato il guasto, `board sync` ritenta subito. Test: `test_force_respects_first_wait_for_check_first` ha un caso nuovo. Un 401 dell'agente su `issues_recent` di una voce `issue` dà `auth_agent`; tolto il guasto, `drain(force=True)` un secondo dopo la manda (`done`). Il caso del 500, che non si ritenta entro 60 s, resta com'era.
- **m1**: con il token `present` ma un contenuto non leggibile (`boardtoken.read` dà `None`):
  - `kick` dà `False` (legge il token solo dopo gli altri controlli, quindi non avvia un processo ogni 30 s);
  - `_drain` scrive una riga in `board-errors.log` e non fa niente;
  - `board sync` stampa sullo stderr `token delle bacheche: non leggibile` ed esce 1.
  Test: `test_unreadable_token_never_kicks`.
- **m2**: il corpo della voce sta in `_one`, e il `try` attorno copre tutta la voce. Un'eccezione in qualunque punto va in `board-errors.log`; la voce fallisce come `transient` (contata, senza «rete assente») e gli altri gruppi partono. I fallimenti passano tutti da `_failed`. Test: `test_exception_anywhere_in_item_fails_it` (un risultato non serializzabile: `TypeError` in `mark_done`).
- **m3**: ogni scrittura della coda e il suo `sync` stanno in un `with tx(conn):`, fuori dalla chiamata a `gh`. Vale per `abandon` più l'evento (guaste, tipo o repo, filtro), per `mark_done` più l'evento più `clear_block`, e per `set_block` più `mark_failed` più l'evento. Test: `test_row_and_event_in_one_transaction`. L'evento `done` che fallisce annulla `mark_done`: la voce resta `pending`, fallisce `transient` e nessuna transazione resta aperta.
- **m5**: in `log_error` i caratteri `Cc` diventano uno spazio e il messaggio si taglia a `ERROR_TEXT_MAX = 500`. Test: `test_errors_log_is_short_and_plain`.
- **m6**: il commento del budget dice di quanto si può sforare e perché.
- **m7**: `board status` senza `--json` usa parole semplici; `--json` è invariato. Righe sotto. Test: `test_status_plain_words` e `test_retry_and_status_json` aggiornato.
- **m8**: la riga di `board sync` finisce con `, <n> in attesa`, cioè le voci `pending` rimaste, prese da `ghqueue.summary` dopo lo svuotamento. Test: `test_sync_prints_summary` aggiornato.
- **m9**: l'avviso di `_clear_auth_block` va sullo stderr, «coda di nuovo attiva» resta sullo stdout. `token_remove` ha `err=None` (vale `sys.stderr`), e `cli` gli passa `sys.stderr`. Test: `test_clear_block_warning_on_stderr`.
- **m11**: in `LockAndProcessTest.popen` i processi partono con `start_new_session=True`. La fermata usa `os.killpg(p.pid, SIGKILL)`, poi `communicate`, poi un secondo `killpg` per un eventuale figlio rimasto.
- **m12**: in `test_hook_does_not_wait_for_drain` la fermata è registrata sempre. Se il PID non era comparso entro l'attesa, il cleanup rilegge il lucchetto prima che la cartella si cancelli.
- **m13**: ho tolto la soglia di 1 s; resta il `timeout=0.5` della connessione, con un commento.
- **m14**: `test_kick_and_spawn_named_only_in_hook_path` guarda l'AST di tutto `bin/`. `kick` e `_spawn` compaiono (nome, attributo, import, definizione) solo in `tollgate_core/ghdrain.py` e `tollgate_hooks/runner.py`. La parola chiave `kick=` compare una volta sola, in `tollgate_core/cli.py` (il passaggio a `run_hook` nel ramo `hook`).
- **m16**: ho tolto l'import `paths` non usato da `tests/test_ghdrain.py` e le righe vuote in fondo a `tests/test_board_cli.py`.

### Le righe esatte (per il Task 10)

`<programma>` è `paths.program_command(db.BIN_PATH)` (`python3 <percorso quotato>`).

**`board sync`**
- Token assente o non sicuro: sullo stderr `token delle bacheche: assente` oppure `token delle bacheche: non sicuro (<motivo>)`; uscita 1; il DB non si tocca.
- Token presente ma illeggibile: sullo stderr `token delle bacheche: non leggibile`; uscita 1.
- Lucchetto preso: sullo stdout `bacheche: svuotamento già in corso`; uscita 0.
- Altrimenti, sullo stdout: `bacheche: <n> scritte, <m> da riprovare, <k> abbandonate, <p> in attesa`. `<k>` comprende le voci fermate dal filtro, `<p>` sono le voci `pending` rimaste. Uscita 0.
- Se alla fine resta un blocco, una riga in più sullo stderr e uscita 1:
  - `bacheche: coda ferma: token rifiutato: <programma> board token set`
  - `bacheche: coda ferma: gh non autenticato: gh auth login`
  - `bacheche: limite di frequenza di GitHub, coda ferma fino a <AAAA-MM-GGTHH:MM:SS.ffffffZ>`

**`board status`** (uscita sempre 0). Prima riga, una tra:
- `bacheche: coda attiva`
- `bacheche: coda spenta: token delle bacheche assente`
- `bacheche: coda spenta: token delle bacheche non sicuro: <programma> board token status`
- con un blocco, la stessa riga che `board sync` usa per quel blocco

Poi:
- `voci in attesa: <pending> (da mandare adesso: <due>)`; la parte tra parentesi c'è solo con la coda attiva;
- `voci abbandonate: <k>`, seguita da `: per rimetterle in attesa <programma> board retry` se `<k>` > 0;
- `ultima scritta: <ora>` oppure `ultima scritta: nessuna`.

`board status --json` è invariato (`ghqueue.summary`, chiavi ordinate, rientro 2).

**`board token set|remove`**: sullo stdout `bacheche: coda di nuovo attiva` quando tolgono il blocco `auth`. Se non riescono a toglierlo, sullo stderr `avviso: blocco della coda non tolto (<TipoErrore>): lancia <programma> board sync`.

### Evidenza

- RED (`task-9-fix-1-red.log`): i test nuovi e quelli aggiornati, lanciati sul codice di `b70566b`, danno 7 fallimenti e 2 errori (`test_exception_anywhere_in_item_fails_it`, `test_row_and_event_in_one_transaction`, `test_errors_log_is_short_and_plain`, `test_unreadable_token_never_kicks`, `test_force_respects_first_wait_for_check_first`, `test_clear_block_warning_on_stderr`, `test_retry_and_status_json`, `test_status_plain_words`, `test_sync_prints_summary`). `test_kick_and_spawn_named_only_in_hook_path` è una guardia ed era già verde: il codice rispettava già la regola.
- GREEN: `python3 -B -m unittest tests.test_ghdrain tests.test_board_cli tests.test_outbound_canaries tests.test_manifest tests.test_layers` con `error::ResourceWarning`: 139 test OK con python3. I primi tre file passano anche con python3.11.
- Suite (`suite-task-9-fix-1.log`): `exit 0`; 3.11.16: 4836 test OK (16 saltati), 3.13.5: 4836 test OK (14 saltati); nessun «unclosed». Commit `089eec9`.
- Processi rimasti: nessuno dopo i test mirati, prima della suite e dopo la suite.

### Dubbi

- `board sync` apre il DB una seconda volta dopo `drain`, per leggere le voci in attesa (`summary`). Costa una connessione e una lettura in più; il DB a quel punto è già migrato da `drain`.
- Con il token illeggibile `drain` scrive una riga in `board-errors.log` a ogni corsa; `kick` però non lo avvia, quindi la riga compare solo quando l'utente lancia `board sync` o `board drain`.
