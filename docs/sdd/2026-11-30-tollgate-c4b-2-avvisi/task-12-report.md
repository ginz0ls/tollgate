# Task 12 (parte 2): client Telegram e `board telegram chat`

**Status:** DONE. Commit `21d0d39` «tollgate C4b-2: client Telegram in HTTPS stretto, finto a file, board telegram chat» (ramo `c4b-avvisi`, sopra `e5cdb0a`).

## Cosa ho fatto

- **`bin/tollgate_core/telegram.py`** (nuovo, decisione 28):
  - `API_HOST = "api.telegram.org"`, `FAKE_ENV = "TOLLGATE_TG_FAKE"`, `MAX_BYTES = 1024 * 1024`, `TIMEOUT_S = 10.0`, `TEXT_MAX = 4096`.
  - `TelegramError(error_class, status, reason="chiamata non riuscita")`: testo fisso `Telegram: <reason> (<classe>[, HTTP n])`, con gli attributi `error_class`, `status`, `reason`. Si solleva sempre fuori da un `except`, quindi `__context__` e `__cause__` restano vuoti.
  - `build_opener()`: com'è in `modelsfetch`, con `ProxyHandler({})`, `HTTPSHandler`, `UnknownHandler`, `HTTPDefaultErrorHandler`, `HTTPErrorProcessor` e un `_RefuseRedirect` che chiude `fp` e solleva `TelegramError("rejected", code)`. La classe è definita dentro la funzione e `urllib.request` si importa lì.
  - `call(state, bot, method, body, *, opener=None, timeout=TIMEOUT_S)`: fa solo `POST https://api.telegram.org/bot<chiave>/<metodo>` con il corpo JSON. Prima di qualsiasi chiamata rifiuta (`rejected`, stato nullo) un metodo che non sia `[A-Za-z]{1,64}` e una chiave che non passi `boardtoken.check_bot_key`: nessuno dei due può cambiare host, percorso o query. Chi risponde: l'`opener` del chiamante; in modo di test solo il finto di `TOLLGATE_TG_FAKE` (senza, o con la variabile vuota, rifiuto prima ancora di importare `urllib.request`); fuori dai test `build_opener()`, costruito a ogni chiamata. Il corpo della risposta si legge fino a `MAX_BYTES` (oltre: `transient`). Le classi: 429 e 5xx `transient`; gli altri 4xx (409 compreso) e i 3xx `rejected`; rete, timeout, `URLError` e `OSError` `transient` con stato nullo; un corpo che non è JSON `transient` (stato 200); `ok` diverso da `true` o `result` assente `rejected` (stato 200). Le eccezioni prese per nome sono solo `TelegramError`, `HTTPError`, `URLError`, `TimeoutError`, `OSError`, `HTTPException`, `ValueError` e `RecursionError`: un `AssertionError` di `no_network` sale così com'è.
  - `send(state, bot, chat, text, **kw) -> dict`: `chat` è un `Secret` (quello che dà `boardtoken.read` per la chat) oppure l'`id` intero o in testo, e dev'essere positivo. Il testo va da 1 a 4096 caratteri e passa solo nel corpo (`{"chat_id", "text"}`).
  - `private_messages(updates) -> dict[int, dict]`: un nome pubblico in più (vedi gli scostamenti). Per ogni chat privata con `id` intero positivo tiene il suo ultimo `message`, nell'ordine in cui la chat compare la prima volta. Gruppi, canali, `edited_message` e voci malformate non contano.
  - `private_chats(state, bot, **kw) -> list[int]`: una sola chiamata `getUpdates`.
  - Il finto a file `_Fake`: i dati sono `{"bot", "updates", "fail"}`. Il registro sta nello stesso file, nella chiave `calls: [{"method", "body", "bot_ok", "at"}]`, scritto sotto `flock`. `at` sono i secondi dall'epoca (`time.time()`) e servono al Task 13. `bot_ok` dice solo se la chiave coincide, e la chiave non finisce mai nel registro. `fail` è una lista che perde una voce a ogni chiamata: un intero dà quella risposta HTTP, `"timeout"` un timeout, `"network"` un `URLError`, `null` nessun guasto. Dopo il guasto vengono la chiave sbagliata (401), `getUpdates` (che dà `updates`), `sendMessage` (che dà il messaggio con `message_id` = numero della chiamata) e qualsiasi altro metodo (404).
- **`board_cli.telegram_chat(state, *, stdin, ask, out, err, opener=None)`** (decisione 27):
  - Senza terminale rifiuta (`_no_tty("board telegram chat")`).
  - Senza una chiave leggibile e sicura rifiuta e indica come rimedio `board telegram status` e `board telegram set`.
  - Fa un solo `getUpdates`. Con zero chat private scrive «scrivi un messaggio al tuo bot e rilancia; se il bot lo usa anche un altro programma, crea un bot nuovo solo per tollgate». Con più di una scrive «al bot ha scritto anche qualcun altro: crea con @BotFather un bot nuovo solo per tollgate», senza mostrare niente delle chat.
  - Con una sola chat mostra sul terminale tre righe: `chat: <nome e cognome>`, `utente: @<username>` (solo se c'è) e `ultimo messaggio: <testo>`. Ogni valore perde i caratteri di categoria `Cc` e `Cf`, ha gli spazi uniti e resta entro 80 caratteri (`CHAT_SHOWN_MAX`).
  - Chiede `sì`. Poi salva l'`id` con `boardtoken.write(..., TG_CHAT)` senza stamparlo, scrive «chat salvata» e manda `tollgate: avvisi attivi`. Se l'invio fallisce la chat resta salvata, compare un avviso con il rimedio (rilanciare `board telegram chat`) e l'uscita è 1.
- **`cli.py`**: `chat` entra nel sottoparser `board_telegram_cmd` e nel ramo `telegram` di `cli._board`, prima dell'apertura del DB.
- **`boardtoken.py`** (minori M1, M2 del Task 11):
  - `_BOT_KEY = [0-9]{5,}:[A-Za-z0-9_-]{30,}`: ogni chiave che si può salvare ha la forma che `ghcli._TOKEN_SHAPE` redige.
  - `_CHAT = [0-9]{1,20}`: solo `id` positivi.
  - Commenti e docstring aggiornati.
- **`modelsfetch.py`**: il docstring non dice più «l'unico modulo che esce in rete». Adesso dice che è uno dei due moduli che escono in rete da sé, insieme a `tollgate_core.telegram`, e che GitHub passa da `gh`.
- **Test**:
  - `tests/test_telegram.py` (nuovo, tutto sotto `no_network()`): `test_send_posts_json`, `test_body_never_in_url`, `test_errors_never_contain_url_or_key` (400, 401, 403, 404, 409, 429, 500, timeout, `URLError`, `URLError(TimeoutError)`, reset, non JSON, oltre `MAX_BYTES`, `ok: false` con 200 e con 400, più i rifiuti decisi senza chiamata e il finto senza file; controlla `str`, `repr`, `args` e il traceback formattato), `test_error_has_no_context` (anche l'`AssertionError` che sale), `test_error_classes` (compreso il finto con `fail`), `test_opener_wins_over_fake`, `test_opener_refuses_redirect_and_proxy`, `test_test_mode_never_reaches_network` (nel processo e in un processo figlio senza `TOLLGATE_TG_FAKE`, con i socket sostituiti: risponde `True rejected None False`, cioè rifiuto senza socket e senza `urllib.request` caricato), `test_host_fixed`, `test_private_chats`.
  - `tests/test_layers.py`: `test_hook_import_does_not_load_network_modules` (D10).
  - `tests/test_board_cli.py`: la classe `TelegramChatTest` con `test_chat_saves_and_sends_test`, `test_chat_send_failure_after_save`, `test_chat_none_asks_to_write`, `test_chat_refuses_two_private_chats`, `test_chat_needs_tty_and_key`; il sottocaso M5 in `test_telegram_remove_both` (senza le due variabili: due righe `rifiuto:`, uscita 1); `chat` in `test_telegram_commands_dispatch_without_db`.
  - `tests/test_boardtoken.py`: M1 (tolto `"-1001234"` dai casi buoni, aggiunti come rifiuti `-1001234`, `-424242` e `+424242`, aggiunto come caso buono `"1" * 20`) e M2 (tolta la chiave corta buona, aggiunti come rifiuti 1 e 4 cifre e 29 caratteri dopo i due punti, aggiunto il minimo buono di 5 cifre e 30 caratteri). Le chiavi si costruiscono sempre a pezzi.

## TDD

**RED** (prima di `telegram.py`, di `telegram_chat` e di `boardtoken`):
```
python3 -B -m unittest tests.test_telegram tests.test_board_cli tests.test_boardtoken tests.test_layers
-> Ran 74 tests; FAILED (failures=6, errors=14)
   ModuleNotFoundError: No module named 'tollgate_core.telegram'
   AttributeError: module 'tollgate_core.board_cli' has no attribute 'telegram_chat' (12 volte)
   FAIL test_bot_key_checks (3 sottocasi shape), test_chat_checks (-1001234, -424242)
   FAIL test_hook_import_does_not_load_network_modules
```
(log: `task-12-red.log`). Il sottocaso M5 di `test_telegram_remove_both` passava già, come ci si aspetta: M5 aggiunge solo un test.

**RED di D10** con `import urllib.request` in testa a `telegram.py`:
```
python3 -B -m unittest tests.test_layers.LayersTest.test_hook_import_does_not_load_network_modules
- (0, "['http.client', 'ssl', 'urllib.request']")
+ (0, '[]')
FAILED (failures=1)
```
(log: `task-12-red-d10.log`). Tolto l'import, il test passa.

**GREEN**:
```
python3 -B -m unittest tests.test_telegram tests.test_board_cli tests.test_boardtoken tests.test_layers tests.test_modelsfetch tests.test_skill_contract
-> Ran 155 tests in 4.026s  OK   (log: task-12-green.log)
python3.11 -B -m unittest tests.test_telegram tests.test_board_cli tests.test_boardtoken tests.test_layers tests.test_modelsfetch
-> Ran 138 tests in 3.171s  OK
```

**Suite**: `PYTHONWARNINGS=error::ResourceWarning tests/run` → Python 3.11.16: 5064 test, OK (skipped=16); Python 3.13.5: 5064 test, OK (skipped=14); `exit 0`; nessun «unclosed» né `ResourceWarning` (log: `suite-task-12.log`).

**`claude plugin validate --strict .`**: uscita 1 con i soli due avvisi noti (file in `bin/`, nessuna icona). Nessun avviso nuovo rispetto a `main`.

## File cambiati

`bin/tollgate_core/telegram.py` (nuovo), `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_core/boardtoken.py`, `bin/tollgate_flow/modelsfetch.py`, `tests/test_telegram.py` (nuovo), `tests/test_board_cli.py`, `tests/test_boardtoken.py`, `tests/test_layers.py`.

## Scostamenti dal piano e perché

1. **`test_hook_import_does_not_load_urllib` → `test_hook_import_does_not_load_network_modules`** in `tests/test_layers.py`, come chiede D10. Sta in `test_layers` perché controlla gli import di quattro moduli, e `test_layers` era già tra i file del task.
2. **`private_messages(updates)` è un nome pubblico in più.** `board telegram chat` ha bisogno, oltre agli `id`, del nome e dell'ultimo messaggio. Con questo aiutante legge tutto con un solo `getUpdates`, e `private_chats` resta `-> list[int]`, come dice l'interfaccia.
3. **`TelegramError` ha un terzo argomento facoltativo, `reason`**, preso da un insieme di testi fissi: «redirect rifiutato», «tempo scaduto», «risposta non JSON» e simili. La firma `TelegramError(error_class, status)` vale ancora (il test la usa così).
4. **`TIMEOUT_S = 10.0`**: né il brief né il piano danno un valore. `modelsfetch` usa 5 s per gli elenchi, `ghdrain` 20 s per chiamata. Per due chiamate piccole 10 s mi è sembrato un compromesso ragionevole.
5. **Quando la risposta non è un buon `ok: true`**: un corpo non JSON (o oltre `MAX_BYTES`) con stato 200 è `transient`, perché può essere un guasto di passaggio e un messaggio doppio è un costo che si accetta (decisione 29). `ok` diverso da `true`, o `result` assente, è `rejected`. Il redirect (3xx) è `rejected`. La decisione 28 non copre questi casi.
6. **Testo da mostrare: tolgo anche i caratteri `Cf`**, non solo i `Cc` come fa `ghdrain.log_error`. Le inversioni di direzione (U+202E) servirebbero a mascherare sul terminale il nome di chi si lega. Costa poco e non tocca altro.
7. **Il nome compare su tre righe** (`chat:`, `utente:`, `ultimo messaggio:`), ciascuna con un valore di al più 80 caratteri. Leggo così il «ciascuno» della decisione 27: con un solo valore per nome e utente, un nome lungo nasconderebbe l'username, che è la cosa più utile a riconoscere la chat.
8. **In `call` l'import di `urllib.request` viene dopo i rifiuti.** Così, in modo di test e senza il finto, il rifiuto arriva prima ancora di caricare `ssl`. Il figlio di `test_test_mode_never_reaches_network` lo verifica: sostituisce `socket.socket` prima che `ssl` sia caricato, come avverte `tests/helpers.py`.
9. **Un test in più, `test_chat_send_failure_after_save`**: copre il caso in cui la chat è salvata ma il messaggio di prova fallisce (uscita 1, avviso con il rimedio).

## Autorevisione

- Il brief e `carry.md` (Task 12) sono coperti tutti: `chat` collegato in `cli.py` prima del DB; M1, M2 e M5; D10 con il nome giusto e il RED vero; `boardtoken.read` che dà un `Secret` a `call`; `at` nel registro; `AssertionError` che sale (testato); nessun `except Exception` in `telegram.py`; nessun avviso nuovo da `validate --strict`.
- Sicurezza:
  - Nessun messaggio contiene l'URL o la chiave (controllati `str`, `repr`, `args` e traceback per tutti i casi). La chat non compare in nessuna uscita.
  - Il nome della chat non finisce in nessun file: il test cerca nello stato, nella cartella temporanea e nella `HOME` temporanea, e controlla che `board-errors.log` non ci sia.
  - Il testo va solo nel corpo. Host fisso. Nessun proxy e nessun redirect.
  - Nel modo di test, senza il finto, nessun socket e nessun `urllib.request`.
- Tutte le chiavi dei test sono costruite a pezzi. La chat vale 424242. Nessun file segreto vero toccato: i test usano solo `HOME` temporanea e variabili di test. Nessuna rete, nessun Telegram vero, nessun `gh` vero.
- Le righe nuove restano entro i 100 caratteri del file.

## Dubbi

- Il Task 13 userà `fail` del finto: lo schema scelto (lista consumata, con interi, `"timeout"`, `"network"` e `null`) è documentato nel docstring di `_Fake`. Se il Task 13 vuole anche lo stato HTTP di ogni chiamata nel registro, va aggiunto lì: per ora `calls` ha solo `method`, `body`, `bot_ok` e `at`, come dice l'interfaccia.
- `getUpdates` legge gli aggiornamenti senza confermarli (nessun `offset`): a un secondo `board telegram chat` le stesse chat ricompaiono, che è quello che serve. Telegram però li tiene solo 24 ore (fatti verificati), quindi un messaggio scritto al bot più di un giorno prima non basta. Il rimedio «scrivi un messaggio al tuo bot e rilancia» copre il caso.

## Fix round 1

**Rilievo I1** (revisione, «Important»): `TelegramChatTest` non girava sotto `no_network()`.

**Cosa ho cambiato.** In `tests/test_board_cli.py` ho importato `no_network` da `tests.helpers` e ho aggiunto `self.enterContext(no_network())` in `TelegramCase.setUp`, subito dopo `super().setUp()`. Ho aggiornato anche il docstring della classe. La difesa sta nella classe base e non solo in `TelegramChatTest` perché `TelegramCliTest` (con il sottocomando `chat` in `test_telegram_commands_dispatch_without_db`) può arrivare a `telegram.call` anche lei, se la regressione toglie il controllo del terminale. Sotto la stessa difesa finisce anche `TelegramTest`. In `TelegramChatTest`, `no_network` entra prima del `patch.dict` del finto. Il codice di `bin/` non cambia.

**Gli altri test nuovi o cambiati del Task 12.**
- `tests/test_telegram.py`: era già tutto sotto `no_network()`, con `TelegramCase.setUp`.
- `test_hook_import_does_not_load_network_modules` in `tests/test_layers.py`: si limita a importare i moduli in un processo figlio, senza chiamare.
- `tests/test_boardtoken.py`: non arriva a `telegram`.
- Il figlio di `test_test_mode_never_reaches_network`: sostituisce da sé i socket.

**Prova di rosso** (`task-12-fix-1-red.log`). Ho usato un controllo temporaneo, fuori dal repo, nella scratchpad, poi l'ho cancellato. Per ciascuna delle tre classi (`TelegramChatTest`, `TelegramCliTest`, `TelegramTest`) crea una sottoclasse con un test che, dopo il `setUp`, toglie `TOLLGATE_TG_FAKE` e verifica che `socket.socket`, `socket.create_connection` e `socket.getaddrinfo` siano quelli di `no_network`. Non apre nessun socket. Senza la correzione:
```
PYTHONPATH="$PWD:$PWD/bin" python3 -B <scratchpad>/check_fix1.py
test_probe (__main__.TelegramChatTestProbe.test_probe) ... FAIL
test_probe (__main__.TelegramCliTestProbe.test_probe) ... FAIL
test_probe (__main__.TelegramTestProbe.test_probe) ... FAIL
AssertionError: False is not true : senza il finto la rete non è sbarrata da no_network
FAILED (failures=3)
```

**Verde** (`task-12-fix-1-green.log`):
```
PYTHONPATH="$PWD:$PWD/bin" python3 -B <scratchpad>/check_fix1.py   -> 3 ok, exit 0
python3 -B -m unittest tests.test_board_cli tests.test_telegram tests.test_layers   -> Ran 54 tests, OK
python3.11 -B -m unittest tests.test_board_cli tests.test_telegram tests.test_layers -> OK
```

**Suite** (`suite-task-12-fix-1.log`): `PYTHONWARNINGS=error::ResourceWarning tests/run` dà con Python 3.11.16 5064 test OK (skipped=16) e con Python 3.13.5 5064 test OK (skipped=14). `exit 0`, nessun «unclosed».

**Commit:** `e67a951` «tollgate C4b-2: i test di board telegram sotto no_network».
