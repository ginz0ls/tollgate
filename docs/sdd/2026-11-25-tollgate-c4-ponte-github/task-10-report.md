# Task 10: la fotografia, l'avvio di sessione, le pagine d'uso

Implementatore: opus. Base: `089eec9`. Ramo `c4-ponte-github`.

## Cosa ho implementato

- **`ghqueue`** (`bin/tollgate_core/ghqueue.py`): `_token_state(token)` (la validazione e lo stato `on`/`off` dal token, condivisi) e `summary_without_db(*, token)` (D10: contatori a 0, nessun blocco, stato dal solo token, non apre niente). `summary` usa `_token_state`; comportamento invariato (`tests.test_ghqueue` verde senza cambi).
- **`snapshot`** (`bin/tollgate_core/snapshot.py`): `build(conn, *, now, host, token)` aggiunge `queue = ghqueue.summary(...)`; nuova `empty(*, now, host, token)` per la fotografia senza DB (`queue` da `summary_without_db`). `SNAPSHOT_VERSION` resta 1.
- **CLI** (`bin/tollgate_core/cli.py`): i due rami di `snapshot` passano `token=boardtoken.status(state)[0]` (solo `lstat`); il ramo senza DB usa `snapshot.empty`. La CLI non importa `ghqueue`, quindi non va in `QUEUE_READERS`.
- **`session`** (`bin/tollgate_checks/session.py`): `queue_line(summary, program) -> str | None` e `_queue_line(ctx)` (`boardtoken.status(ctx.state)`, `ghqueue.summary(ctx.db, …)`, `program_command(ctx.plugin_bin)`, D18). D1: con un lavoro la riga entra come riga di stato (`status_lines(...) + [riga]`) e `compose` cede una riga del checkpoint; senza lavoro è un'iniezione a sé prima dell'uscita anticipata.
- **`hooks/run`**: il commento di testa dell'uscita rapida nomina il ramo `/tollgate` con `~/.config` collegamento (solo commento).
- **Pagine**: nuova `docs/uso/bacheche.md`; `docs/uso/gestionale.md` (campo `queue`, evento `sync`, titolo «I tipi nuovi»); `docs/uso/comandi.md` (rimando dopo i comandi del token e voce `board …` nella CLI, voce `snapshot` con la coda).
- **Test**: `tests/test_snapshot.py`, `tests/test_check_session.py`, `tests/test_docs.py`, `tests/test_outbound_canaries.py` (`QUEUE_READERS` + `tollgate_checks/session.py`, `tollgate_core/snapshot.py`), `tests/test_check_token_file.py` (aiuto `linked_config_home`, usato da `ConfigLinkTest` e dal caso nuovo di `test_declared_limits_pass`).

## Le righe esatte dell'avvio di sessione

`<programma>` = `program_command(<plugin>/bin/tollgate)`.

- `tollgate: bacheche: <n> scritte abbandonate: <programma> board status` (con `n == 1`: `1 scritta abbandonata`)
- `tollgate: bacheche: coda ferma: token rifiutato: <programma> board token set` (`auth`)
- `tollgate: bacheche: coda ferma: gh non autenticato: gh auth login` (`auth_agent`)
- `tollgate: bacheche: coda ferma: token non sicuro: <programma> board token status` (`off`/`unsafe_token`)
- due parti: `tollgate: bacheche: <n> scritte abbandonate, coda ferma: …: <rimedio della coda ferma>`
- nessuna riga: coda pulita, `no_token` senza abbandonate, `rate_limit`.

## Evidenza TDD

**RED** (`W/task-10-red.log`), prima del codice:
```
$ PYTHONPATH=bin python3 -B -m unittest tests.test_snapshot tests.test_check_session tests.test_docs tests.test_outbound_canaries tests.test_check_token_file
Ran 76 tests in 5.355s
FAILED (failures=6, errors=31)
```
Errori: `build()` senza `token` (TypeError) in tutta `test_snapshot`, `session.queue_line` assente, `bacheche.md` assente; fallimenti: `test_snapshot_without_db_has_queue`, `test_line_within_budget`, `test_session_line_with_work`, `test_session_line_without_work`, `test_docs_exist`, `test_submit_callers_are_covered`. Il caso nuovo di `test_declared_limits_pass` era verde già prima: fissa un limite che esiste (il controllo Bash è per testo), come previsto.

Dopo il codice un solo rosso in più, `test_snapshot_has_no_free_text`: la chiave `reason` di `queue` (un valore d'elenco, decisione 21) cadeva nel controllo delle chiavi di testo libero. Il test ora cerca le chiavi di testo libero in `works` e controlla che `queue.reason` sia nell'elenco chiuso.

**GREEN**:
```
$ PYTHONPATH=bin python3 -B -m unittest tests.test_snapshot tests.test_check_session tests.test_docs tests.test_outbound_canaries tests.test_check_token_file tests.test_ghqueue tests.test_wrapper tests.test_board_cli tests.test_cli tests.test_layers tests.test_manifest tests.test_analysis_isolation
Ran 302 tests … (unico rosso test_boards_page, «sessione legata»: frase della pagina riformulata)
$ PYTHONPATH=bin python3 -B -m unittest tests.test_docs          → Ran 8 tests, OK
$ PYTHONPATH=bin python3.11 -B -m unittest tests.test_snapshot tests.test_check_session tests.test_docs tests.test_outbound_canaries tests.test_check_token_file tests.test_ghqueue
Ran 113 tests in 5.760s
OK
```
Suite: vedi «Suite» in fondo.

## Indice di `docs/uso/bacheche.md` con le fonti

| Sezione | Fonte |
|---|---|
| Testa (solo la base in C4a, `<programma>`) | decisione 19 (nessun `submit` in `bin/`), interfacce |
| Il token: dove sta, come si mette, il login di `gh` con `project`, si controlla, si toglie, quando scade | decisioni 2, 3, 4, 5; carry Task 4 e `progress.md` (scelta dell'utente del 28/11, avviso degli scope in più, rinnovo del login → `token rifiutato`); `board_cli._clear_auth_block` (toglie solo `auth`) |
| `[board] enabled` | decisione 6 |
| La coda, quando una scritta fallisce, i tre blocchi | decisioni 13, 14, 17; `ghqueue.mark_failed` |
| Cosa dice l'avvio di sessione | decisione 22, D1 |
| `board status`, `board sync`, `board retry`, `board drain` | «Per il Task 10» di `task-9-rereview-1.md` (righe esatte), carry Task 10 («in attesa» comprende «da riprovare», token non leggibile) |
| Il modello e la rete | decisione 17, `task-9-review.md` |
| Quali comandi toccano lo stato locale | `task-9-rereview-1.md` («Cosa migra lo stato») |
| I file nella cartella di stato (`board-errors.log` riga per riga) | `task-9-rereview-1.md`, `ghdrain.log_error` |
| Quanto dura uno svuotamento (sforare il budget) | decisione 17, carry Task 10 |
| Cosa esce e cosa no, lista «non va mai» | decisione 19, canarini |
| Falsi rifiuti e limiti del filtro (radici per nome) | «Per il Task 10» di `task-8-rereview-1.md`, «Fix round 1» di `task-8-report.md` |
| Protezione del file: dove è attivo, cosa ferma, cosa non ferma, difese vere | decisione 10; «Chiuso» e «Limiti dichiarati finali» di `task-2-report.md` con le due correzioni di `task-2-rereview-2.md`; D5, D6 |
| L'issue doppia | S22 del rapporto della sonda |

## File cambiati

`bin/tollgate_checks/session.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_core/ghqueue.py`, `bin/tollgate_core/snapshot.py`, `hooks/run` (commento), `docs/uso/bacheche.md` (nuovo), `docs/uso/comandi.md`, `docs/uso/gestionale.md`, `tests/test_check_session.py`, `tests/test_check_token_file.py`, `tests/test_docs.py`, `tests/test_outbound_canaries.py`, `tests/test_snapshot.py`.

## Scostamenti e perché

1. **Singolare per una sola voce**: `1 scritta abbandonata` invece di `1 scritte abbandonate` (la decisione 22 scrive solo il plurale). Stesso criterio di `board retry` (`1 voce rimessa`). Se il controller vuole la forma letterale, è una riga in `queue_line` e una in `test_session_line_forms`.
2. **Abbandonate con `no_token`**: la riga c'è (la regola dice «`abandoned > 0`»); `no_token` da solo non dà riga. Lo fissa `test_no_line_when_clean`.
3. **Un blocco illeggibile in `meta`** (`DbError` da `ghqueue.block`) non fa fallire il controllo `session` (perderebbe legame, `expire_acts` e stato): niente riga, il resto c'è (`test_unreadable_block_keeps_session_start`). `board status` lo dice (la CLI stampa il `DbError`).
4. **`snapshot.empty`** al posto di un dizionario scritto nella CLI: la forma della fotografia sta in un posto solo e la CLI non importa `ghqueue`.
5. **`test_snapshot_has_no_free_text`** aggiornato come detto sopra.
6. **`gestionale.md`**: il titolo «I cinque tipi nuovi» diventa «I tipi nuovi» (si aggiunge `sync`); nessun collegamento puntava a quell'ancora (controllato con grep).
7. **Test in più** oltre al brief: `test_no_line_through_hook_without_token`, `test_session_line_with_work`, `test_unreadable_block_keeps_session_start`, `test_cli_snapshot_with_db_reads_token_state`.

## Cosa può andare storto, con il test

- La fotografia che apre il file del token → `test_snapshot_does_not_open_token` (spia su `builtins.open`, `io.open`, `os.open`, con e senza DB; lo stato `on` prova che il token è stato guardato).
- `v` cambiata → `test_snapshot_has_queue`, `test_snapshot_shape`.
- La riga dell'avvio oltre il budget, o il checkpoint che perde l'ultima riga → `test_line_within_budget` (attraverso `run_hook`: 3 blocchi lunghi, 3 task, 12 abbandonate con `auth`, checkpoint di 40 righe lunghe; 10 righe esatte, ≤ 1500 caratteri, ultima riga del checkpoint e riga delle bacheche presenti, nessun `…`).
- Una pagina con un percorso della macchina → `test_no_local_paths`, più il grep di nome utente e host sui file cambiati (0 righe nuove).
- Un lettore della coda non dichiarato → `test_submit_callers_are_covered`.
- La pagina che dimentica un limite → `test_boards_page` (le vie di `test_declared_limits_pass`, le radici per nome, i comandi).

## Autorevisione

- Brief: tutti i test nominati ci sono; D1, D10, D18, D5/D6, S22, le due correzioni del Task 2 e il commento di `hooks/run` fatti; `QUEUE_READERS` aggiornato.
- Non toccati: `ghdrain.py`, `ghops.py`, `ghcli.py`, `outbound.py`, `boardtoken.py`, `fakegh.py`, gate, skill, profili, agenti. Di `ghqueue.py` solo `summary_without_db` e l'aiuto condiviso `_token_state`.
- Nessun valore di token: i test usano `PROVA-123` in `TOLLGATE_BOARD_TOKEN_FILE`, in cartelle `mkdtemp(prefix="tollgate-…")` con `addCleanup`. Nessun `gh`, nessuna rete, nessuno stato vero.
- La pagina segue lo stile delle altre (frasi corte, nessun trattino lungo, nessun grassetto superfluo); dice in chiaro che la protezione non è una cassaforte e che con il login di `gh` lo scope `project` non è più una difesa.

## Dubbi

- Lo scostamento 1 (singolare) va confermato.
- La pagina dice che in C4a nessuna parte di tollgate mette ancora scritte in coda: è vero oggi (decisione 19), C4b dovrà togliere la frase.
- `test_check_session.py` importa `board_token` da `tests.test_snapshot`: comodo, ma lega due file di test. Se il controller preferisce, lo sposto in `tests/helpers.py`.

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run` → `W/suite-task-10.log`:
```
== Python 3.11.16
Ran 4851 tests in 2544.774s
OK (skipped=16)
== Python 3.13.5
Ran 4851 tests in 4979.329s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log, nessun `__pycache__`. Commit `402f3f5`.

## Fix round 1

Istruzioni: `W/task-10-fix-1.md`; revisione: `W/task-10-review.md`. HEAD di partenza `4d722af`. Per decisione del controller: niente suite completa e niente commit in questo giro (li fa il passo dopo). Nessun file nuovo.

### Cosa ho cambiato

- **I1** (`docs/uso/bacheche.md`, «Cosa non ferma»). Ho controllato su `token_file.py` (Bash guarda solo il testo: `names_token`), su `hooks/run` (ramo `*/tollgate*` solo con `~/.config` collegamento) e su `_common.path_forms` (Python normalizza `..` e risolve i collegamenti):
  - riga `..`: «da Bash passa sempre; lo stesso percorso in un `Grep` passa quando la cartella di configurazione è una cartella vera»;
  - collegamento al file e alla cartella del token: «da Bash passa sempre; con `Read` (e `Grep`) passa quando la cartella di configurazione è una cartella vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`»;
  - stessa precisazione sulla riga del `Grep` senza percorso con la cartella corrente collegata (non era nel rilievo, ma aveva lo stesso difetto).
  - Test nuovi, perché alcuni casi non avevano un test: `test_declared_limits_pass` (cartella collegata: Bash con `~/.config/git/../tollgate` e `cat <collegamento alla cartella>/x` passano); `ConfigLinkTest.test_real_path_denied_by_check` (cartella collegata, quando Python parte: `Grep` con `..`, `Read` di un collegamento al file, `Grep` di un collegamento alla cartella sono negati); `tests/test_wrapper.py::test_pretool_linked_config_link_without_tollgate_text_exits` (cartella collegata: un percorso senza `/tollgate` esce prima di Python, anche con `BASH_COMPAT=3.2`; uno con `..` che contiene `/tollgate` fa partire Python). Il percorso «senza `/tollgate`» del wrapper è solo testo: ogni cartella temporanea dei test contiene già `/tollgate` nel nome (prefisso obbligatorio), e il wrapper non guarda il disco.
- **m1** «Le scritture sul file o nella sua cartella fatte con `Edit`, `Write` e i comandi Bash che tollgate riconosce come scritture». `test_boards_page` controlla che «Ogni scrittura sul file» non ci sia più.
- **m2** «non creano e non migrano il database (`board drain` crea solo la cartella di stato e il suo lucchetto)»; sotto `board drain` la riga del registro con il token presente ma non leggibile (`ghdrain._drain`) e l'uscita 0.
- **m3** «Lo dicono `board sync` … e `board token check`».
- **m4** in «Quando scade» e in «Cosa dice l'avvio di sessione»: la riga arriva a Claude, dove tollgate è attivo, che te la riferisce.
- **m5** i codici `symlink`, `not_file`, `owner` (file o cartella di un altro utente), `mode`, `dir`, `dir_mode`, ognuno con la sua descrizione (`boardtoken._dir_problem`, `_file_problem`). `test_boards_page` li cerca.
- **m6** login di `gh`: il valore arriva nel file solo con `board token set`, in un terminale tuo; mai chiedere a Claude di copiarlo o leggerlo, mai in chat.
- **m7** nuova sezione «Come si fa su GitHub» prima di «Come si mette» (i passi di `sonda.md`, punto 2, senza il nome del repo di prova).
- **m8** una spiegazione tra parentesi alla prima comparsa di scope, pipe, hook, coordinatore, sandbox, glob, MCP; `board token remove` vuole un terminale vero (`board_cli.token_remove`, `isatty`).
- **m9** tra i falsi rifiuti il testo oltre il doppio del massimo contando i caratteri invisibili; tra i limiti la chiave non prevista nel registro degli eventi e le menzioni non spente nei valori dei campi (lo verificherà C4b).
- **m10** `docs/uso/comandi.md`: «nessuno crea né migra il DB di tollgate». Fissato in `test_boards_page`.
- **m11** riga che dice che `coda ferma: token non sicuro` (avvio) e `coda spenta: token delle bacheche non sicuro` (`board status`) sono la stessa cosa.
- **m12** `session._queue_line`: `except Exception` → nessuna riga; `sqlite3.Error` risale (`DbError` deriva da `Exception`, non da `sqlite3.Error`: un blocco illeggibile resta senza riga come prima). Test `test_unexpected_error_keeps_session_start` (con `boardtoken.status` che solleva `RuntimeError`, l'avvio lega la sessione, mostra lo stato e niente «in errore») e `test_sqlite_error_is_not_swallowed`.
- **m13** `snapshot._queue`: con `DbError` dal blocco, `queue` = `summary_without_db(token)`; i lavori restano. Test `test_unreadable_block_keeps_snapshot`.
- **m14** `board_token` spostato in `tests/helpers.py` (con `mode`, per il file non sicuro); `test_snapshot` e `test_check_session` lo importano da lì.
- **m15** `test_line_within_budget` con righe di checkpoint da 400 caratteri (il limite dei 1500 caratteri ora lavora davvero: il conto righe diventa `≤ 10`, perché il checkpoint perde righe per i caratteri); `test_unsafe_token_through_hook` (file 0644, riga `coda ferma: token non sicuro` attraverso l'hook); `test_boards_page` cerca anche «issue doppia», `/data/lavoro/x`, i passi del token e la frase di m6.
- **m16** la voce `sync` di `gestionale.md` è nello stesso elenco dei tipi.

### RED (`W/task-10-fix-1-red.log`)
```
$ PYTHONPATH=bin python3 -B -m unittest tests.test_docs tests.test_check_session tests.test_snapshot tests.test_check_token_file tests.test_wrapper
ERROR: test_unreadable_block_keeps_snapshot (tests.test_snapshot.QueueSnapshotTest…)
FAIL: test_unexpected_error_keeps_session_start (tests.test_check_session.QueueLineTest…)
Ran 118 tests in 58.468s
FAILED (failures=1, errors=1)
```
Le correzioni di testo erano già fatte quando ho lanciato il RED, quindi `test_boards_page` era già verde; i casi nuovi di I1 sono verdi da subito perché fissano un comportamento che c'è (sono limiti e negazioni del codice di oggi).

### GREEN (`W/task-10-fix-1-green.log`)
```
$ PYTHONPATH=bin python3 -B -m unittest tests.test_docs tests.test_check_session tests.test_snapshot tests.test_check_token_file tests.test_wrapper tests.test_outbound_canaries tests.test_manifest
Ran 198 tests in 73.178s
OK
$ PYTHONPATH=bin python3.11 -B -m unittest (gli stessi)
Ran 198 tests in 77.100s
OK
```
Nessun «unclosed», nessun `__pycache__`, nessun nome utente, host, `/home/`, `/Users/` o `MEGA` nelle righe aggiunte, nessun trattino lungo nella pagina. Suite completa e commit: al passo dopo.

### File toccati in questo giro (per il commit)

- `bin/tollgate_checks/session.py`
- `bin/tollgate_core/snapshot.py`
- `docs/uso/bacheche.md`
- `docs/uso/comandi.md`
- `docs/uso/gestionale.md`
- `tests/helpers.py`
- `tests/test_check_session.py`
- `tests/test_check_token_file.py`
- `tests/test_docs.py`
- `tests/test_snapshot.py`
- `tests/test_wrapper.py`

### Dubbi

- m13: con il blocco illeggibile `queue` perde anche i contatori (vengono da `summary_without_db`). L'istruzione chiedeva «lo stato dal solo token»; se servono i contatori, basta una funzione che conti senza leggere il blocco.
- I casi del wrapper «senza `/tollgate`» sono solo testo: un collegamento vero con un nome così non si può creare nelle cartelle temporanee ammesse.
