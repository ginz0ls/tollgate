# Ri-revisione del giro di correzione 1 del Task 12

Commit `e67a951` su FIX_BASE `21d0d39`. Ri-revisore in sola lettura. Pacchetto `review-21d0d39..e67a951.diff` letto una volta; per il controllo sugli altri test letti `git show e67a951:tests/test_board_cli.py`, `tests/test_telegram.py` e `tests/helpers.py`. La correzione tocca un solo file (`tests/test_board_cli.py`, 5 righe aggiunte e 3 tolte); `bin/` non cambia.

### Verdetti sui rilievi

**[I1: `TelegramChatTest` in `tests/test_board_cli.py` non gira sotto `tests.helpers.no_network()`]** — INDIRIZZATO.

- `tests/test_board_cli.py:19`: `no_network` importato da `tests.helpers`.
- `tests/test_board_cli.py:593-595`: `TelegramCase.setUp` chiama `self.enterContext(no_network())` subito dopo `super().setUp()`.
- `tests/test_board_cli.py:764-773`: `TelegramChatTest` eredita da `TelegramCase` e il suo `setUp` chiama `super().setUp()` prima del `patch.dict` di `TOLLGATE_TG_FAKE`. `no_network` entra quindi prima del finto, come chiedeva la revisione.
- La difesa sta nella classe base, più larga della riga proposta dalla revisione. È una scelta giusta: copre anche `TelegramCliTest` (`tests/test_board_cli.py:912-929`), il cui sottocaso `chat` passa da `cli.main` e arriverebbe a `telegram.call` se cadesse il controllo del terminale.
- `enterContext` registra l'uscita con `addCleanup`: le patch dei socket restano per tutto il test e si tolgono dopo il `patch.dict` del finto, in ordine inverso.

**Controllo sugli altri test nuovi o cambiati dal Task 12** (file di `e5cdb0a..e67a951`: `tests/test_board_cli.py`, `tests/test_boardtoken.py`, `tests/test_layers.py`, `tests/test_telegram.py`): nessuno resta fuori.

- `tests/test_board_cli.py`: `telegram_chat` e il sottocomando `chat` compaiono solo in `TelegramChatTest` (riga 782) e `TelegramCliTest` (riga 919), tutte e due sotto `TelegramCase`. Le classi fuori da `TelegramCase` (`SetTest`, `StatusTest`, `CheckTest`, `RemoveTest`, `OutputsTest`, `CliWiringTest`, `QueueCommandsTest`) non nominano il client.
- `tests/test_telegram.py:71-73`: `TelegramCase.setUp` entra in `no_network()`; `ClientTest` (riga 106) è l'unica classe di test e ne eredita.
- `tests/test_telegram.py:300-338`, il processo figlio di `test_test_mode_never_reaches_network`: `no_network` non copre i figli (`tests/helpers.py:45`), ma il figlio sostituisce da sé i socket prima di importare il modulo, come già verificato dalla revisione.
- `tests/test_layers.py:146`: importa i moduli in un figlio, senza chiamare `telegram.call`.
- `tests/test_boardtoken.py`: non arriva al client.
- Nel resto di `tests/` nessun file chiama `telegram.call`, `telegram.send`, `telegram.private_chats` o `telegram_chat` (ricerca sul commit: nessun risultato fuori dai due file).

**Il report.** Nomina la prova (un controllo temporaneo fuori dal repo, tre sonde per `TelegramChatTest`, `TelegramCliTest`, `TelegramTest`) e ne mostra l'output. I log ci sono e combaciano: `task-12-fix-1-red.log` (3 test, `FAILED (failures=3)`), `task-12-fix-1-green.log` (3 test OK, poi 54 test OK), `suite-task-12-fix-1.log` (5064 test OK per interprete, `skipped=16` e `skipped=14`). Le affermazioni sul diff sono vere. Limite dichiarato: la sonda non è nel repo, quindi nessun test fissa che `TelegramCase` resti sotto `no_network()`; è coerente con il resto della suite, dove nessuna classe ha una sonda simile, e non è un rilievo.

Nessun test eseguito: nessun dubbio preciso lo richiedeva. Nessuna cartella temporanea creata.

### Danni nuovi nel diff della correzione

Nessuno.

Cercati e non trovati:
- Effetti di `no_network` sui test di `TelegramTest` (`set`, `status`, `remove`): toglie solo le variabili delle chiavi dei modelli e sostituisce `socket.socket`, `socket.create_connection`, `socket.getaddrinfo` (`tests/helpers.py:42-52`). Quei test non aprono socket; `fakegh.py` gira in un processo figlio, non coperto e non toccato.
- Ordine delle pulizie: `no_network` fa il suo `patch.dict(os.environ)` dopo quello di `BoardCase` e prima di quelli di `TelegramCase` e `TelegramChatTest`; l'ordine inverso di `addCleanup` ripristina l'ambiente strato per strato.
- `enterContext` chiede Python 3.11: già usato in `tests/test_telegram.py:73` e la suite gira su 3.11 e 3.13.
- Il docstring nuovo di `TelegramCase` (`tests/test_board_cli.py:589-591`) dice il vero: nomina `chat` e la difesa aggiunta.

### Osservazioni fuori ambito

- I minori M1-M8 della revisione non sono toccati da questo giro (il dispatch ne chiedeva uno solo, I1). La revisione consigliava di chiudere M1-M5 nello stesso giro: restano aperti e vanno portati avanti o messi nel carry del Task 13, in particolare M3 (`ensure_ascii=False` con testo composto) e M4 (asserzioni che stamperebbero l'URL con la chiave finta), che il Task 13 rende più probabili.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
