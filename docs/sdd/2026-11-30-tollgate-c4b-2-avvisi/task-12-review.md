# Revisione del Task 12 (parte 2): client Telegram e `board telegram chat`

Commit `21d0d39` su BASE `e5cdb0a`. Revisore in sola lettura; pacchetto `review-e5cdb0a..21d0d39.diff` letto una volta.

**Verdetti:** aderenza ai requisiti ❌ (un requisito dei vincoli globali mancante, I1; tutto il resto ✅). Qualità: **Da correggere** (una riga, poi approvabile).

## Aderenza

- ✅ `bin/tollgate_core/telegram.py`: `API_HOST`, `FAKE_ENV`, `MAX_BYTES` (1 MB), `TIMEOUT_S`, `TelegramError(error_class, status)`, `build_opener()`, `call(state, bot, method, body, *, opener=None, timeout=TIMEOUT_S)`, `send(...) -> dict`, `private_chats(...) -> list[int]`, il finto a file con `{"bot", "updates", "fail"}` e `calls: [{"method", "body", "bot_ok", "at"}]`.
- ✅ Decisione 28: solo `POST https://api.telegram.org/bot<chiave>/<metodo>` con corpo JSON; opener con solo `https`, `ProxyHandler({})`, nessun redirect (301, 302, 303, 307, 308 rifiutati dentro l'opener, gli altri 3xx arrivano come `HTTPError` e diventano `rejected`); `urllib.request` importato solo dentro le funzioni; lettura a pezzi fino a `MAX_BYTES + 1`; il corpo di una risposta d'errore non si legge; ogni `TelegramError` nasce fuori dagli `except` (`_post` restituisce una tupla, `call` solleva). Classi: 429, 5xx e rete `transient`; gli altri 4xx (409 compreso) `rejected`.
- ✅ Chi risponde: `opener` del chiamante; in modo di test solo `TOLLGATE_TG_FAKE` (`paths.test_env` dà `None` fuori dal modo di test, controllato su `paths.py:60-64`); senza il finto rifiuto prima di importare `urllib.request`; fuori dai test `build_opener()`.
- ✅ Carry: `chat` nel sottoparser e nel ramo `telegram` di `cli._board` prima del DB; M1 (`_CHAT = [0-9]{1,20}`, `-1001234` tolto dai buoni), M2 (`[0-9]{5,}:[A-Za-z0-9_-]{30,}`, test adattato), M5 (sottocaso senza le due variabili); D10 con il nome giusto e il RED vero (`task-12-red-d10.log`); `call` riceve un `Secret`; `at` nel registro; nessun `except Exception`, `AssertionError` sale (testato); docstring di `modelsfetch` corretto.
- ✅ Decisione 27 in `telegram_chat`: terminale, chiave leggibile, un solo `getUpdates`, le due frasi di rifiuto alla lettera, nome e ultimo messaggio solo sul terminale, `sì`, `id` salvato senza stamparlo, `tollgate: avvisi attivi`.
- ✅ Test del brief: tutti presenti (gli undici di `test_telegram`/`test_layers` e i quattro di `test_board_cli`), più `test_chat_send_failure_after_save`.
- ✅ Nessuna forma di chiave di Telegram né di token di GitHub come letterale: nel pacchetto 0 righe con `[0-9]{5,}:[A-Za-z0-9_-]{30,}`, 0 con le forme `gh?_`/`[chiave di prova]`. Le chiavi sono sempre costruite a pezzi, anche nel codice del processo figlio.
- ✅ Strati: `telegram` importa solo `boardtoken`, `paths`, `ghcli.Secret`; `tests/test_layers.py:82` scandisce l'intero pacchetto `tollgate_core`, quindi il modulo nuovo è coperto.
- ❌ **Vincolo globale «Telegram nei test solo il finto o un `opener`, sotto `tests.helpers.no_network()`»**: `TelegramChatTest` non è sotto `no_network()` (I1).
- ⚠️ Non verificabili dal diff: `claude plugin validate --strict` (affermazione del report); che la suite di `suite-task-12.log` sia girata proprio sul contenuto di `21d0d39` (il log è pulito: `exit 0`, 5064 test per interprete, nessun `warning`, `unclosed` o `Traceback`).

### Giudizio sugli scostamenti dichiarati

1. `private_messages` pubblico in più: **accettato**. Evita un secondo `getUpdates` o la duplicazione del filtro; `private_chats` resta `-> list[int]`. Va annotato in `interfacce.md`/carry per il Task 13.
2. `reason` terzo argomento di `TelegramError`: **accettato**. La firma a due argomenti vale ancora; i testi sono tutti letterali fissi nel modulo. Nessun chiamante passa testo variabile.
3. `TIMEOUT_S = 10.0`: **accettato**. Vale per singola operazione di socket (nessuna scadenza complessiva, come in `modelsfetch`): nota per il Task 13, che decide quanto può durare un giro del notificatore.
4. Classi per corpo non JSON (`transient`, 200), `ok` non vero (`rejected`, 200), redirect (`rejected`): **accettate**, coerenti con il costo della decisione 29 (un avviso doppio dopo un esito incerto).
5. Pulizia dei `Cf`: **accettata e giusta** (U+202E maschererebbe il nome). Resta scoperta la categoria `Cs` (M2).
6. Nome su tre righe da 80: **accettata** come lettura di «ciascuno»; l'username separato aiuta a riconoscere la chat.
7. Import di `urllib.request` dopo i rifiuti: **accettato**, verificato dal figlio (`... False`).

## Punti di forza

- Il disegno `_post` → tupla → `raise` fuori dagli `except` rende strutturale l'assenza di `__context__`/`__cause__`; `assert_clean` controlla `str`, `repr`, `args` e il traceback formattato su 15 esiti più i rifiuti senza chiamata, con l'URL vero messo apposta dentro le eccezioni e i corpi finti.
- Metodo (`[A-Za-z]{1,64}`) e chiave (`check_bot_key`) validati prima di comporre l'URL: host, percorso e query non sono manipolabili; `test_host_fixed` lo prova con casi ostili.
- Il finto registra solo `bot_ok`, mai la chiave; `fail` consumabile copre 4xx, 5xx, timeout e rete, quindi il finto non è più gentile di Telegram nei punti che il task usa.
- Il test del figlio sostituisce i socket prima di importare il modulo e verifica anche che `urllib.request` non sia stato caricato.
- `telegram_chat` non mostra nulla delle chat quando sono due, e il test controlla che nome e `id` dell'estraneo non escano.
- Le asserzioni sui valori segreti dei test usano quasi sempre `assertTrue(x == y, "...")` (eccezioni in M4).

## Rilievi

### Critical

Nessuno. Cercati e non trovati: chiave, URL o chat in `str`/`repr`/`args`/traceback di un errore; eccezioni concatenate; `Secret` con `repr` in chiaro (`ghcli.py:97` dà `Secret(***)`); `boardtoken.write` con il valore nel testo dell'errore (`boardtoken.py`, i tre `raise` nominano solo `spec.what`, il rifiuto e il percorso); una strada verso la rete vera in modo di test; redirect seguiti; letture senza limite; letterali con forma di chiave o di token.

### Important

**I1. `tests/test_board_cli.py:762-770`: `TelegramChatTest` non gira sotto `no_network()`.**
La classe eredita da `TelegramCase` → `BoardCase` (`tests/test_board_cli.py:48-71`), che non usa `no_network` (nel file il nome non compare mai), e i suoi cinque test fanno passare `telegram.call` nel processo del test. Oggi la rete non si raggiunge perché lo stato è di test e il finto è impostato, ma i vincoli globali e le regole di cautela chiedono entrambe le difese («solo il finto a file o un `opener`, **sotto** `tests.helpers.no_network()`»): se una regressione togliesse il modo di test o il finto, questi test chiamerebbero `api.telegram.org` invece di fallire con `AssertionError`.
Correzione: `self.enterContext(no_network())` in `TelegramChatTest.setUp` (import da `tests.helpers`), prima del `patch.dict` del finto.

### Minor

**M1. `tests/test_board_cli.py:786`: un U+202E letterale nel sorgente.** La riga `"Lovelace\x1b[31m\r\n" + "<U+202E>" + "N" * 5000` contiene il carattere di inversione vero (byte `E2 80 AE`), invisibile nell'editor e nel diff; GitHub lo segnala come testo bidirezionale nascosto. Scriverlo come `"‮"`.

**M2. `bin/tollgate_core/board_cli.py:212`: `_shown` non toglie i surrogati (`Cs`).** `json.loads` accetta `"\ud800"` e dà un surrogato isolato; `print` su un terminale UTF-8 solleva `UnicodeEncodeError` e il comando finisce con un traceback (nessun segreto dentro, la chat non si salva). Improbabile da Telegram vero, ma il testo è dell'utente di Telegram: aggiungere `Cs` (e volendo `Co`, `Cn`) alle categorie sostituite, con un caso nel test.

**M3. `bin/tollgate_core/telegram.py:218`: `json.dumps(body, ensure_ascii=False).encode("utf-8")` può sollevare `UnicodeEncodeError` fuori dal contratto «ogni errore è un `TelegramError`».** Succede con un surrogato isolato nel testo. Oggi i testi sono fissi, ma il Task 13 manda testo composto: basta togliere `ensure_ascii=False` (l'uscita diventa ASCII, nessun errore possibile).

**M4. Asserzioni che, se falliscono, stampano l'URL con la chiave (finta) dei test.** `tests/test_telegram.py:156` (`assertNotIn(piece, req.full_url)`) e `tests/test_board_cli.py:898` (`assertNotIn("api.telegram.org", self.text())`, che fallisce proprio quando l'uscita contiene l'URL). La regola di cautela vieta messaggi d'errore dei test con il valore della chiave, e nel log resterebbe una stringa con la forma di una chiave. Usare `assertFalse(piece in req.full_url, "...")` come nel resto del file.

**M5. `bin/tollgate_core/board_cli.py:233`: gli errori di `getUpdates` escono senza rimedio.** `rifiuto: chat non letta: Telegram: risposta di errore (rejected, HTTP 409)` non dice cosa fare. Il 409 è proprio il caso «il bot lo usa un altro programma» (webhook attivo o un altro `getUpdates`) e merita la frase della decisione 27 sul bot nuovo; 401 e 404 (chiave sbagliata) meritano `board telegram set`. Il finto li simula già con `fail`.

**M6. `bin/tollgate_core/board_cli.py:231`: `getUpdates` restituisce al più 100 aggiornamenti, i più vecchi.** Con più di 100 in attesa l'«ultimo messaggio» mostrato non è l'ultimo e una seconda chat privata più recente non si vede (il finto li dà tutti). La chat legata resta comunque quella mostrata e confermata, quindi è un limite da scrivere nel docstring o nella pagina d'uso, non un buco. Non usare `allowed_updates` né un `offset` negativo per aggirarlo: cambiano lo stato del bot.

**M7. `tests/test_telegram.py:316`: il commento promette «la variabile del finto senza la sentinella non conta», ma nessun caso lo prova.** Il figlio toglie `TOLLGATE_TG_FAKE`. Un sottocaso in `test_host_fixed` con lo stato non di test e la variabile impostata (e `build_opener` sostituito) fisserebbe che fuori dai test il finto è ignorato.

**M8. `bin/tollgate_core/telegram.py:13`: «Gli hook importano `ghdrain`, che importa questo modulo» non è ancora vero** (a `21d0d39` `ghdrain.py` non nomina `telegram`; lo farà il Task 13). Solo il docstring.

**Note di rafforzamento (non rilievi):** in `call` (`telegram.py:208-220`) `key` e `request` restano nelle variabili locali del frame da cui parte ogni `TelegramError`: nessun formato standard le stampa, ma uno strumento che mostra i locali le vedrebbe; costruire richiesta e invio in una funzione che ritorna prima del `raise` toglierebbe anche questo. `check_chat` accetta `"0"`, che `_chat_id` poi rifiuta (`> 0`): incoerenza innocua. `tests/test_board_cli.py:850` usa `subTest(n=len(updates))` con due casi a `n=1`.

## Controlli fuori dal diff (rischio → controllo)

- Chat o chiave nel testo di un errore di `boardtoken.write` → letti i `raise` di `boardtoken.py` a `21d0d39`: nessun valore.
- Il finto onorato fuori dal modo di test → `paths.test_env` (`paths.py:60-64`).
- `telegram` fuori dal controllo degli strati → `tests/test_layers.py:82`.
- Variabili d'ambiente dei test che restano dopo il test → `no_network()` e `BoardCase` usano `mock.patch.dict(os.environ)`: i `pop` e le assegnazioni dirette vengono ripristinati.
- `TelegramChatTest` sotto `no_network()` → `BoardCase.setUp` e conteggio di `no_network` nel file (0): da qui I1.
- Caratteri invisibili nei file nuovi → ricerca a byte: uno solo, M1.

Nessun test eseguito: nessun dubbio richiedeva un'esecuzione oltre le evidenze (`task-12-red.log`, `task-12-red-d10.log`, `task-12-green.log`, `suite-task-12.log`). Nessuna cartella temporanea creata.

## Valutazione

**Qualità del task:** Da correggere.
**Motivo:** il client è solido e nessun segreto esce da nessuna strada cercata, ma i test di `board telegram chat` non hanno la difesa `no_network()` che i vincoli globali impongono; è una riga. I minori M1-M5 conviene chiuderli nello stesso giro.
