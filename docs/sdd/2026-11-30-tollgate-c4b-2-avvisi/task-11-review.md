# Task 11 (parte 2): la chiave del bot e la chat in file protetti: revisione

**Commit:** `e50a2b7` (BASE `034010a`). **Revisore:** Fable, in sola lettura.
**Come ho lavorato:** pacchetto `review-034010a..e50a2b7.diff` letto una volta; per i rischi nominati sotto, controlli mirati con `git show e50a2b7:<file>` e `git grep … e50a2b7`. Nessun test lanciato (nessun dubbio che le esecuzioni riportate non coprissero), nessuna cartella temporanea creata, worktree vivo non guardato.

## Aderenza: ✅ (con due ⚠️ per il controller)

| Requisito | Esito | Dove |
|---|---|---|
| `SecretSpec`, `BOARD`, `TG_BOT`, `TG_CHAT`, nomi e variabili della decisione 27 | ✅ | `bin/tollgate_core/boardtoken.py:83-98` |
| `status`/`read`/`write`/`remove`/`token_path` con `spec=BOARD`, chiamanti di oggi invariati | ✅ | `boardtoken.py:101,119,174,184,247,283` |
| Stesso disegno del token (0700/0600, `mkstemp` + `os.replace`, resti del solo proprio prefisso, `O_NOFOLLOW` + `fstat`, in modo di test solo la variabile) | ✅ | `boardtoken.py:119-140, 228-234, 247-276` |
| `check_bot_key` (`empty`, `too_long`, `shape`), `check_chat` | ✅ | `boardtoken.py:64-80` |
| `telegram_set`, `telegram_status` (le quattro righe alla lettera), `telegram_remove` | ✅ | `bin/tollgate_core/board_cli.py:178-242` |
| D12: `_no_tty(command)` con il comando intero; ramo `telegram` prima del DB | ✅ | `board_cli.py:68-72`; `bin/tollgate_core/cli.py:302-310` |
| `TOKEN_MENTION` esteso con la regex della decisione 27 | ✅ | `bin/tollgate_checks/token_file.py:29-30` |
| D11: `Read`, `Grep` e Bash negati sul nome fuori dalla cartella; uscita rapida del wrapper | ✅ | `token_file.py:82-84, 102-110`; `hooks/run:97` |
| Forma della chiave nella redazione, uguale nei due moduli (decisione 29, alla lettera) | ✅ | `bin/tollgate_core/ghcli.py:63`; `bin/tollgate_analysis/outbound.py:105` |
| `TOLLGATE_TG_BOT_FILE`, `TOLLGATE_TG_CHAT_FILE`, `TOLLGATE_TG_FAKE` in `TEST_ENVS` | ✅ | `bin/tollgate_core/paths.py:18-20` |
| I 13 test dello Step 1, con i casi elencati dal brief | ✅ | tutti presenti, più `test_chat_checks`, `test_telegram_names_denied_anywhere`, `test_telegram_commands_dispatch_without_db` |
| Nomi dei due file mai scritti per intero in un nome di test o nel messaggio di commit | ✅ | i test li prendono da `boardtoken.TG_BOT.name` / `TG_CHAT.name` |
| File del Task 10 non toccati (salvo `tests/test_board_cli.py`, classi nuove in fondo) | ✅ | stat del pacchetto |
| Suite: `exit 0`, 5047 test con i due interpreti, nessun `warning` né `unclosed` nel log | ✅ | `suite-task-11.log` (controllato: 0 righe) |
| `claude plugin validate --strict .` uscita 0 (Step 4) | ⚠️ | l'implementatore riporta uscita 1 per due avvisi già presenti sulla base; non verificabile dal diff, e i report dei Task 9 e 10 non ne parlano. Lo decide il controller (già annotato in `progress.md:62`) |
| `board telegram chat` in `cli.py` (riga «Files» del brief) | ⚠️ | non c'è: vedi scostamento 1 |

### Giudizio sugli scostamenti dichiarati

1. **`board telegram chat` lasciato al Task 12: accettabile.** La riga «Files» lo nomina, ma «Interfaces» produce solo `telegram_set|status|remove`, l'oggetto del commit imposto dice «set, status, remove» e `file-map.md:18` assegna `telegram_chat` al Task 12 insieme al client. Collegare un sottocomando senza funzione né client sarebbe stato un guscio vuoto. Conseguenza da portare nel carry del Task 12: aggiungere `chat` al sottoparser e al ramo `telegram` di `_board` (prima del DB); fino ad allora la riga di `status` (`board_cli.py:210`) indica un comando che non esiste ancora.
2. **Quarto campo `what` di `SecretSpec`: accettabile.** Ha un valore di default, quindi la firma `SecretSpec(name, env, check)` dell'interfaccia resta valida; senza, i messaggi dei file di Telegram direbbero «del token». Vedi però il Minor 3: l'affermazione «per `BOARD` i testi sono identici» non è del tutto vera.
3. **`Read`/`Grep` negati per nome solo per Telegram: accettabile.** D11 lo chiede solo per i file di Telegram; il nome del file del token fuori dalla cartella era permesso a `Read` in C4a e il brief dice di non riaprire la parte 1. L'asimmetria è scritta nel docstring (`token_file.py:5-11`). In modo di test il file del token contiene solo `PROVA-123`.
4. **Frase del rifiuto senza terminale: accettabile.** Controllo mirato (rischio: un test o una pagina che cita la frase vecchia): `git grep` su `bin`, `tests`, `hooks`, `skills`, `docs/uso` e le spec non trova «il token non passa da una pipe»; l'unica frase vicina (`tests/test_manifest.py:603`) è un docstring su altro.
5. **Forma della chat `-?[0-9]{1,20}`: accettabile come scelta provvisoria**, ma più larga di ciò che serve: vedi Minor 1.

## Punti di forza

- **Nessun valore in uscita.** Ho seguito ogni `print` e ogni eccezione dei percorsi nuovi: i rifiuti di `telegram_set` sono testi fissi (`board_cli.py:169-174`), `ValueError` porta solo il nome del rifiuto (`boardtoken.py:253`), `TokenPathError` e `OSError` portano percorsi, mai il contenuto; `read` consegna un `Secret` (`repr` mascherato). `telegram_status` usa solo `lstat`, e il test lo prova vietando `builtins.open` e `os.open` (`tests/test_board_cli.py:681-685`).
- **File veri mai toccati in modo di test.** `token_path` è parametrico su `spec` senza cambiare la logica di C4a; `test_tg_files_test_mode_never_real` copre le sette forme (senza variabile, percorso vero, `/./`, collegamento al file, alla cartella, sotto-cartella, altro nome) per tutti e due i file e verifica che la variabile del token non «porti» la chiave. Controllo mirato (rischio: un test con la `HOME` vera): `BoardCase.setUp` mette `HOME` temporanea (`tests/test_board_cli.py:61`) e `run_main` sostituisce `stdin` con un finto non terminale (`:289`), quindi `getpass` non parte mai.
- **Nessun letterale con forma di chiave o di token.** `grep -E` sulle righe aggiunte del pacchetto: 0 righe. La chiave è sempre `"123456" + ":" + "A" * 34`.
- **Controllo dei nomi ben tarato.** `test_bash_other_telegram_names_allowed` copre i nomi normali di un progetto con Telegram (anche con `Read`), il wrapper ha il caso nuovo prima di `*/tollgate*` (altrimenti sarebbe uscito senza Python) e il test del wrapper prova anche i nomi vicini che non devono far partire Python.
- **Resti separati per file.** `_remove_leftovers(d, spec)` usa `<nome>.*`: i resti della chiave non cancellano quelli della chat né del token.
- Controllo mirato sui chiamanti (rischio: contratto cambiato di `TOKEN_MENTION`, `names_token`, `TEMP_PREFIX`, `TEST_ENVS`): usati solo in `token_file.py`, `boardtoken.py`, `paths.py:61` e nel test che confronta la regex; nessun altro elenco da tenere allineato.
- Strati rispettati: `boardtoken` aggiunge solo `re`, `dataclasses`, `typing`; `outbound` resta senza import.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor

1. **`check_chat` accetta id negativi (gruppi e canali)**, `bin/tollgate_core/boardtoken.py:43`. La decisione 27 lega solo l'unica chat `private`, che ha un id positivo; un id di gruppo scritto a mano nel file passerebbe `read` e gli avvisi andrebbero a un gruppo. Correzione: `[0-9]{1,20}` (e togliere `"-1001234"` dai casi buoni di `tests/test_boardtoken.py:484`), qui o nel Task 12, a scelta del controller.
2. **La forma accettata da `set` è più larga di quella redatta** (imposto dal piano: decisioni 27 e 29), `boardtoken.py:41` contro `ghcli.py:63`. `[0-9]+:[A-Za-z0-9_-]+` accetta `1:a`, che `\d{5,}:[A-Za-z0-9_-]{30,}` non riconosce: una chiave così salvata non sarebbe coperta dalla redazione per forma né da `outbound.check_text` (resta la redazione per valore con la tupla dei segreti). Le chiavi vere di BotFather rientrano nella forma redatta. Miglioria a costo zero: far rifiutare a `check_bot_key` meno di 5 cifre o meno di 30 caratteri dopo i due punti, così ogni chiave salvabile è redigibile (il test `tests/test_boardtoken.py` che accetta `"1" + ":" + "a-_9"` andrebbe adattato).
3. **Un messaggio del token è cambiato, contro ciò che dice il report**, `boardtoken.py:223`: prima «in modo di test il token sta solo in …», ora «in modo di test il file del token sta solo in …». Nessun test né pagina cita il testo vecchio (controllato con `git grep`), quindi nessun danno; va corretta l'affermazione del report («per `BOARD` i testi sono identici»).
4. **`telegram_status` dice «attivi» anche senza il token delle bacheche**, `board_cli.py:201-214`. Per la decisione 29 senza token non parte nessun avviso (e per la 19 `board token remove` spegne anche gli avvisi). Il brief chiede solo le quattro righe, quindi non è una mancanza del task: da decidere nel task che collega il notificatore (una quinta riga o una nota nella pagina d'uso).
5. **Percorso d'errore di `telegram_remove` senza test**, `board_cli.py:233-239`. Il report dichiara «un errore su un file non ferma l'altro», ma `test_telegram_remove_both` non lo esercita. Basta un sottocaso senza le due variabili: due righe di rifiuto, uscita 1.
6. **Asserzioni che, fallendo, stamperebbero un valore finto**: `tests/test_boardtoken.py:485` (`subTest(good=good)` con la chat) e `:490` (`value=value[:8]`); `tests/test_ghcli.py:406` (terzo caso: `assertEqual(got, want)` senza una guardia che copra quella forma); `tests/test_outbound.py:253` (`assertEqual(ghcli.redact(key), …)`). Sono valori di prova costruiti a pezzi, non segreti, ma la regola del brief chiede messaggi senza il valore: usare `size=len(…)` nei `subTest` e `assertTrue(got == want, "…")`.
7. **`CliWiringTest.run_main(self, *argv)` chiamato su un'istanza di un'altra classe**, `tests/test_board_cli.py:735`. Funziona perché usa solo attributi di `BoardCase`; più pulito mettere `run_main = CliWiringTest.run_main` in `TelegramCase` (come già fa `TelegramCliTest`).
8. **Limite ereditato, da scrivere tra i limiti dichiarati**: una parola Bash come `if=<nome del file della chiave>` relativa (senza `/` davanti al nome) non è negata, perché `_SPLIT` non divide su `=` (`token_file.py:34`). Vale già per il file del token; la difesa vera restano i permessi 0600.

## Valutazione

**Aderenza ai requisiti:** ✅ (⚠️ `claude plugin validate --strict` e `board telegram chat`, tutti e due da chiudere dal controller, non dal task).

**Qualità del task:** Approvato.

**Motivo:** il disegno del token è riusato senza duplicazioni, nessun percorso porta il valore della chiave o della chat in un'uscita, e i test coprono i file veri, le uscite e il controllo dei nomi; restano solo rifiniture (forma della chat, forma della chiave rispetto alla redazione, un percorso d'errore senza test).
