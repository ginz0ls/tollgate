# Task 9 — giro di correzione 1

La revisione (`task-9-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Per il Task 10», con le sonde) non ha rilievi Critical; ha un **Important** e sedici minori. Per ognuno prima un test che fallisce, poi la correzione. Tocchi solo i file del tuo task (`ghdrain.py`, `board_cli.py`, `cli.py`, `tollgate_hooks/runner.py`, i tre file di test).

## Important (da correggere)

**I1. `board sync` subito dopo aver rimediato a un accesso negato non prova niente** (`ghdrain.py:93-99`, `:184-186`).
Decisione del controller (ruling, precisa quella su S22): la prima attesa sotto `force` vale **solo per `error_class == "transient"`** (una creazione che GitHub può aver applicato senza mostrarla: un 500 o un timeout). Con `auth`, `rate_limit` e `rejected` non c'è dubbio che non sia stata applicata: `board sync` le ritenta subito. Test: dopo un 401 su una voce `issue`, rimediato il guasto, `board sync` immediato la manda; dopo un 500 no (resta il caso che c'è).

## Minori da correggere nello stesso giro (decisione del controller: stessi file, stessa corsa)

- m1. Token presente ma con contenuto non leggibile (`boardtoken.read` dà `None` con `status` `present`): `kick` non avvia lo svuotatore (o lo svuotatore lo scrive una volta in `board-errors.log`: scegli la forma che non avvia un processo ogni 30 s); `board sync` dice `token delle bacheche: non leggibile` ed esce 1. Test.
- m2. Il `try` copre tutta la voce: un'eccezione in qualunque punto della voce (anche dopo l'operazione, per esempio un risultato non serializzabile) va in `board-errors.log`, la voce fallisce come `transient` e gli altri gruppi partono. Test.
- m3. Riga ed evento nella stessa transazione (`with tx(conn):` attorno a `mark_done`/`mark_failed`/`abandon` e al loro `sync`), sempre fuori dalla chiamata a `gh`. Test (un fallimento simulato dell'evento non lascia la voce `done`).
- m5. `board-errors.log`: il messaggio si taglia a 500 caratteri e i caratteri di controllo (categoria `Cc`) diventano uno spazio. Test.
- m6. Nel commento del budget: di quanto può sforare e perché (un'operazione fa più chiamate, ognuna col suo timeout; una lista paginata arriva a `ghops.MAX_PAGES`).
- m7. `board status` (senza `--json`) usa parole semplici: `attiva`, `ferma`, `spenta`, con il motivo scritto come nelle righe d'avvio (`_BLOCK_LINES`), niente parole del codice (`on`, `blocked`, `rate_limit`). `--json` resta uguale a `ghqueue.summary`. Aggiorna i test.
- m8. La riga di `board sync` aggiunge «, <n> in attesa» (le voci `pending` rimaste, da `summary`), così tre zeri con la coda piena non sembrano «tutto fatto». Aggiorna `test_sync_prints_summary` (la riga del piano resta l'inizio).
- m9. `_clear_auth_block` scrive il suo avviso sullo stderr (`err`), non sullo stdout.
- m11, m12. In `LockAndProcessTest` i processi si avviano con `start_new_session=True` e si fermano per gruppo (`os.killpg`), come `stop_group`; `test_hook_does_not_wait_for_drain` registra la fermata anche se il PID compare dopo l'attesa (per esempio rileggendo il file del lucchetto nel cleanup).
- m13. `tests/test_ghdrain.py:547`: togli la soglia di 1 s sul tempo vero (basta il `timeout` della connessione: un blocco darebbe `OperationalError`).
- m14. Un controllo sull'AST: `kick` e `_spawn` sono nominati solo in `tollgate_hooks/runner.py` e in `ghdrain.py` (più `cli.py` per il solo passaggio `kick=True` a `run_hook`, se serve: dillo nel test).
- m16. Rifiniture: l'import non usato e le righe vuote in fondo.

Non in questo giro (nel ledger): m4 (il `sync` `retry` di un limite o di un accesso negato consuma il «primo `retry`»: lo scrive il Task 11), m10 (un tipo sconosciuto abbandonato: nota per C4b), m15 (nomi privati di `ghops` fuori dalla guardia), il timbro scritto prima di `_spawn`.

## Come

Stesse regole di `implementer-rules.md` e delle cautele del brief: nessun processo lasciato vivo (controlla con `ps` prima della suite), mai `pkill`/`killall`, `kick` e `board …` solo su `fakegh` con stato e `HOME` temporanei, mai il file vero del token, nessun `gh` vero, mai amend. Test mirati (`python3 -B -m unittest tests.test_ghdrain tests.test_board_cli tests.test_outbound_canaries tests.test_manifest tests.test_layers`), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-9-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: svuotamento, prima attesa solo per i guasti passeggeri e correzioni del giro 1 di revisione», con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Aggiungi «Fix round 1» in fondo a `task-9-report.md`, con le righe esatte che ora stampano `board sync` e `board status` (servono al Task 10 per la pagina d'uso). Rispondi solo con Status, commit, una riga sui test, dubbi.
