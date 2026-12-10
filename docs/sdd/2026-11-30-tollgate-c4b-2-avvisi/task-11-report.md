# Task 11 (parte 2): la chiave del bot e la chat in file protetti: report

**Status:** DONE_WITH_CONCERNS (un solo dubbio: `claude plugin validate --strict .` esce con 1 anche sulla base, vedi «Dubbi»)
**Commit:** `e50a2b7` «tollgate C4b-2: chiave del bot e chat in file protetti, comandi board telegram set, status, remove» (BASE 034010a)
**Modello:** opus

## Cosa ho fatto

- `bin/tollgate_core/boardtoken.py`: `SecretSpec(name, env, check, what="del token")` (dataclass frozen; `what` è un campo in più, con un valore di default, che serve solo a nominare il file nei messaggi d'errore: «cartella della chiave del bot non sicura», «valore della chat non valido»). `BOARD` (`board-token`, `TOLLGATE_BOARD_TOKEN_FILE`, `check_value`), `TG_BOT` (il file della chiave del bot, `TOLLGATE_TG_BOT_FILE`, `check_bot_key`), `TG_CHAT` (il file della chat, `TOLLGATE_TG_CHAT_FILE`, `check_chat`), con i nomi della decisione 27. `default_token_path`, `token_path`, `status`, `read`, `write`, `remove` prendono `spec=BOARD`: i chiamanti di oggi non cambiano. Tutto il resto del disegno è lo stesso per i tre file: cartella `~/.config/tollgate/` 0700, file 0600, temporaneo `<nome>.` con `mkstemp` e `os.replace`, resti cancellati solo con il prefisso del proprio file, `read` con `O_NOFOLLOW` e `fstat`, in modo di test solo la variabile del file e mai il percorso vero (stesse tre forme, nessun `resolve()` della cartella vera). `read` valida con `spec.check`.
  - `check_bot_key(value) -> (rifiuto, None)`: `empty`, `too_long` (oltre `TOKEN_MAX_LEN` = 255), `shape` (non `fullmatch` di `[0-9]+:[A-Za-z0-9_-]+`, solo ASCII: spazi, `/`, `?`, `#`, accentate, senza `:`, lettere prima dei due punti, a capo finale, cifre non ASCII).
  - `check_chat(value) -> (rifiuto, None)`: `empty`, `too_long`, `shape` (non `-?[0-9]{1,20}`). Il brief non ne dava la forma: ho preso l'`id` numerico di Telegram, negativo ammesso (il Task 12 salva solo chat `private`, positive).
  - `check_value` è salito sopra `SecretSpec` (serve per costruire `BOARD`): spostato, non cambiato.
- `bin/tollgate_core/paths.py`: `TOLLGATE_TG_BOT_FILE`, `TOLLGATE_TG_CHAT_FILE`, `TOLLGATE_TG_FAKE` in `TEST_ENVS`.
- `bin/tollgate_core/ghcli.py` e `bin/tollgate_analysis/outbound.py`: `_TOKEN_SHAPE` aggiunge `|\d{5,}:[A-Za-z0-9_-]{30,}` (decisione 29, alla lettera); commenti e docstring di `redact` aggiornati.
- `bin/tollgate_checks/token_file.py`: `TELEGRAM_MENTION = (?:^|/)tollgate-telegram-(?:key|chat)(?:\.[^/]*)?$` (decisione 27), `TOKEN_MENTION` = quella di prima `|` `TELEGRAM_MENTION`. Bash: una parola che nomina un file di Telegram è negata (ovunque, anche fuori dalla cartella). `Read`/`Grep` (D11): negati anche quando una delle `path_forms` finisce con il nome di un file di Telegram, fuori dalla cartella vera (il percorso di test, una copia altrove, un resto `<nome>.<suffisso>`). Il messaggio per Telegram è a parte (`_deny_telegram`: «chiave del bot di Telegram o della chat», rimedio `board telegram status`); quello del token resta identico. La regola è sempre `token_file`.
- `hooks/run`: l'uscita rapida di `PreToolUse` Read/Grep fa partire Python anche per `*tollgate-telegram-*` (prima di `*/tollgate*`), con il commento aggiornato.
- `bin/tollgate_core/board_cli.py`: D12, `_no_tty(command)` con il comando intero (`board token set`, `board token remove`, `board telegram set`, `board telegram remove`); la frase finale è diventata «Token e chiavi non passano da una pipe, da un argomento né dalla chat». Nuovi `telegram_set` (terminale, `getpass`, `check_bot_key`, rifiuti `_KEY_REFUSALS`: «chiave vuota», «la chiave supera 255 caratteri», «la chiave non ha la forma di una chiave di bot di Telegram (…)»; esito «chiave del bot salvata»), `telegram_status` (solo `lstat`; righe alla lettera del brief: `avvisi Telegram: attivi`, `avvisi Telegram: spenti (manca la chiave del bot)`, `avvisi Telegram: spenti (manca la chat): <programma> board telegram chat`, `avvisi Telegram: non sicuri (<motivo>)`; uscita 0 solo se attivi; un file non sicuro vince sull'assenza dell'altro), `telegram_remove` (terminale, conferma solo `sì`, cancella tutti e due i file, una riga per file cancellato, «avvisi Telegram: chiave del bot e chat assenti, niente da cancellare» se non c'era niente; un errore su un file non ferma l'altro).
- `bin/tollgate_core/cli.py`: parser `board telegram set|status|remove` e un ramo `telegram` in testa a `_board`, prima di ogni apertura del DB (D12).

## TDD

**RED** (prima del codice), un modulo per volta, `python3 -B -m unittest tests.<modulo>`; uscita in `W/task-11-red.log`:
- `test_boardtoken`: 4 errori (`test_specs_share_rules`, `test_tg_files_test_mode_never_real`, `test_bot_key_checks`, `test_chat_checks`): `AttributeError: module 'tollgate_core.boardtoken' has no attribute 'TG_BOT'`.
- `test_board_cli`: 6 errori (`test_telegram_set_needs_tty`, `test_telegram_set_writes_file`, `test_telegram_status_lines`, `test_telegram_remove_both`, `test_telegram_outputs_never_contain_key`, `test_telegram_commands_dispatch_without_db`), stessa causa.
- `test_check_token_file`: il modulo non si importa (`KEY_NAME = boardtoken.TG_BOT.name`), stessa causa: rossi `test_read_of_telegram_key_denied`, `test_bash_other_telegram_names_allowed`, `test_telegram_names_denied_anywhere` e il `TOKEN_MENTION` esteso di `test_registered_for_read_and_bash`.
- `test_wrapper`: `test_pretool_read_naming_telegram_runs_python` in errore (stessa causa).
- `test_ghcli`: `test_redact_telegram_shape` FAIL (4 sottocasi: la forma non era redatta).
- `test_outbound`: `test_token_shapes_equal` FAIL (`["token"]` atteso, `[]` avuto).

**GREEN**: `python3.11 -B -m unittest` e `python3 -B -m unittest` su `tests.test_boardtoken tests.test_board_cli tests.test_check_token_file tests.test_wrapper tests.test_ghcli tests.test_outbound tests.test_skill_contract tests.test_layers`: `Ran 227 tests … OK` con tutti e due (`W/task-11-green.log`).

**Suite**: `PYTHONWARNINGS=error::ResourceWarning tests/run` in `W/suite-task-11.log`: Python 3.11.16 `Ran 5047 tests in 2273.004s OK (skipped=16)`; Python 3.13.5 `Ran 5047 tests in 2245.552s OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning` nel file.

## Test nuovi

- `tests/test_boardtoken.py` (`TelegramSpecsTest`): `test_specs_share_rules` (i tre file: variabile in `TEST_ENVS`, stesso percorso vero, 0700/0600, resti del proprio prefisso cancellati, `present`/`unsafe`/`read`/`remove`, contenuto rifiutato da `check`, ogni file solo dalla sua variabile; il token senza `spec` come prima); `test_tg_files_test_mode_never_real` (per chiave e chat: senza variabile, percorso vero, `/./`, collegamento al file, collegamento alla cartella, sotto-cartella, nome diverso → assente, `read` `None`, `write`/`remove` `TokenPathError`, file veri intatti; fuori dal modo di test il percorso vero e mai la variabile); `test_bot_key_checks` (tutti i casi del brief più `:` senza cifre, a capo finale, cifre non ASCII, il limite esatto di 255); `test_chat_checks`.
- `tests/test_board_cli.py` (`TelegramTest`, `TelegramCliTest`, in fondo al file per non toccare le classi del Task 10): `test_telegram_set_needs_tty` (anche D12 per il token), `test_telegram_set_writes_file` (0600/0700, nessun `tollgate.db`, il token non toccato, rifiuti senza il valore, interruzioni, senza variabile), `test_telegram_status_lines` (le quattro righe alla lettera; `open` vietato durante `status`), `test_telegram_remove_both`, `test_telegram_outputs_never_contain_key` (anche attraverso `cli.main`: né la chiave, né il pezzo dopo i due punti, né la chat), `test_telegram_commands_dispatch_without_db` (`db.open_db` vietato).
- `tests/test_check_token_file.py`: `test_bash_other_telegram_names_allowed` (`cat src/telegram-bot.ts`, `cd telegram-bot`, `python telegram-bot.py` e nomi vicini, anche con `Read`), `test_telegram_names_denied_anywhere` (Bash, `Read`, `Grep`, resti, messaggio con `board telegram status`), `test_read_of_telegram_key_denied` (D11, attraverso `run_hook`: il percorso di test di `TOLLGATE_TG_BOT_FILE` fuori dalla cartella con `Read`, `Grep` e Bash; un Bash che nomina il file della chat altrove; il messaggio senza il valore; il `Read` nella cartella vera).
- `tests/test_wrapper.py`: `test_pretool_read_naming_telegram_runs_python` (Python parte per i due nomi e un resto, assoluti e relativi; non parte per `telegram-bot.ts`, `telegram-key`, `tollgate-telegram`).
- `tests/test_ghcli.py`: `test_redact_telegram_shape`. `tests/test_outbound.py`: `test_token_shapes_equal`.
- Nei test i nomi dei due file vengono da `boardtoken.TG_BOT.name` e `TG_CHAT.name` (mai scritti per intero), la chiave è `"123456" + ":" + "A" * 34`, la chat `424242`.

## File cambiati

`bin/tollgate_core/boardtoken.py`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_core/paths.py`, `bin/tollgate_core/ghcli.py`, `bin/tollgate_analysis/outbound.py`, `bin/tollgate_checks/token_file.py`, `hooks/run`; `tests/test_boardtoken.py`, `tests/test_board_cli.py`, `tests/test_check_token_file.py`, `tests/test_wrapper.py`, `tests/test_ghcli.py`, `tests/test_outbound.py`. Nessun file del Task 10 toccato (salvo `tests/test_board_cli.py`, solo classi nuove in fondo).

## Scostamenti dal piano

1. **`board telegram chat` non c'è ancora.** I Files del brief dicono `cli.py` (`board telegram set|chat|status|remove`), ma `telegram_chat` è del Task 12 (mappa dei file, «Interfaces» del brief, oggetto del commit): senza la funzione e senza il client il sottocomando non si può collegare. Il Task 12 aggiunge `chat` al sottoparser `board_telegram_cmd` e al ramo `telegram` di `_board`. La riga di `telegram_status` cita già `<programma> board telegram chat`, come chiede il brief.
2. **`SecretSpec` ha un quarto campo `what`** (con valore di default): i messaggi d'errore di `write`/`remove` nominano il file giusto («della chiave del bot», «della chat») invece di «del token». Per `BOARD` i testi sono identici a prima.
3. **`check_bot_key` e `check_chat` danno `(rifiuto, None)`**, la stessa forma di `check_value`, così `SecretSpec.check` è uniforme e `read` valida con `spec.check(value)[0]`.
4. **`Read`/`Grep` per nome solo per Telegram.** Il nome del file del token fuori dalla cartella resta permesso a `Read` (comportamento di C4a, non riaperto); per i file di Telegram D11 chiede il diniego anche fuori dalla cartella.
5. La frase finale del rifiuto senza terminale è diventata «Token e chiavi non passano da una pipe, da un argomento né dalla chat» (prima «Il token non passa …»): con `_no_tty(command)` generico la frase vale per tutti e due i comandi. Nessun test né pagina la citava.

## Autorevisione

- Completezza: tutte le voci di Step 1, D11 (rosso vero sul percorso fuori cartella e sul Bash altrove, più il test del wrapper), D12 (`_no_tty(command)`, ramo `telegram` prima del DB) e le righe del brief alla lettera.
- Sicurezza: nessuna uscita contiene la chiave o la chat (test dedicato, anche via `cli.main`); `status` non apre i file (test con `open` vietato); in modo di test mai i percorsi veri (test dedicato); messaggi d'errore dei test senza valori (`assertTrue`/`assertFalse` con testo fisso); nessuna forma di chiave come letterale.
- Strati: `boardtoken` importa solo `re`, `dataclasses`, `typing` in più; `outbound` resta senza import fuori da `tollgate_analysis` (`tests.test_layers` verde).
- `TEMP_PREFIX` resta (la spec lo cita per nome) e vale per il token; ogni file ha i resti `<nome>.`.
- Nessun `__pycache__`, nessun file nuovo, nessun file del workspace nel commit.

## Dubbi

- **`claude plugin validate --strict .` esce con 1**, con due avvisi che non dipendono da questo task: «claude.ai refuses a plugin with files in its bin/ folder» e «No icon (ICON_MISSING)». Ho rifatto la prova su una copia `git archive HEAD` della base (034010a) in una cartella temporanea: stesso esito, stessi due avvisi (Claude Code 2.1.339). Senza `--strict` gli avvisi non fanno fallire. Da decidere fuori da questo task (cartella `bin/`, icona) o da accettare come avvisi noti.
- La forma della chat (`-?[0-9]{1,20}`) non è scritta nel piano: se il Task 12 vuole solo chat private, può restringerla a positiva.
