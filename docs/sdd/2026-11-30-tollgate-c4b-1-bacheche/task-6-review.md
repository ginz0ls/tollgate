# Task 6 (C4b-1): il produttore delle schede — revisione

Pacchetto: `review-t6-9e480eb..9934b49.diff` (commit `9934b49`). Revisore in sola lettura.

## Controlli fuori dal diff (rischio → controllo)

| Rischio | Controllo | Esito |
|---|---|---|
| Un `git` dei test va in rete dopo `github(lab)` (scostamento 1) | `git.py:42-47` (`_proc` parte da `os.environ`), `gitw.py:26`, `helpers.py:79-82` (`ts.env()` copia `os.environ` al momento della chiamata), `flowkit.py:150-162`; chi chiama `fetch`/`push` in `bin/` | Nessun hook fa `fetch` o `push` (solo `start`, `adopt`, `finish check`, `open-pr`, `sync`, `init` e il gate). Dopo `github()` i test lanciano solo `sync` (rifiuta a `sync.py:163-165`, prima del `fetch` di `:181`) e `abandon` (`closing.py` non ha `fetch` né `push`). `GIT_ALLOW_PROTOCOL=file` arriva a ogni processo `git`, in processo e nei figli: un `fetch` https sarebbe rifiutato da git prima di aprire una connessione. Regge. |
| `log_error` solleva e cambia l'esito dell'hook | `ghdrain.py:69-80` | Prende `OSError`: non solleva per un file non scrivibile. |
| `_Timeout` non preso da `except Exception` | `runner.py:45` | È `BaseException`: il `try` di `refresh` lo nomina (D9). |
| `tx` annidato in `_one` (`set_foreign` dentro `with tx`) | `db.py:233-246` | `tx` si unisce alla transazione aperta. |
| La voce `foreign` blocca o fa girare a vuoto lo svuotatore | `ghdrain.py:252-270` | Esito `None`: nessun contatore, la voce conta come provata, il gruppo va avanti. |
| Hook fuori da un repo attivo arriva a `refresh` | `runner.py:262-290` | Esce prima (`root is None`, `ConfigNotFound`, `ref is None`). |
| `git` chiamato senza token | prova mirata su una copia `git archive 9934b49` in `/tmp/tollgate-rev-*` (cancellata): spia su `git.origin_url` | Da `_board_repo_key`: 1 chiamata con il token, 0 senza. |
| Un rifiuto del filtro riproposto | stessa copia: lavoro medio in `app-ziggy`, 13 giri a un minuto l'uno | `sync` `skipped`: 12, 13, 14 … 21, 23, 24, 25 (vedi I1). |
| Evidenza della suite | `suite-task-6.log` | `exit 0`, 4975 test su 3.11 e 3.13, nessun «unclosed». La riga «guard: la PR è avanzata…» c'era già in `suite-task-5.log`. |

## Aderenza

- ✅ `boards.py` con costanti, `RefreshResult`, `RefreshProgress`, `last_event_seq`, `wait_items`, `card_values`, `submit_card`, `refresh`, `refused`, `foreign`; in più `duplicates` (serve a `board status`, richiesto).
- ✅ Decisione 12: `refresh` dopo `render`, dentro l'allarme, per `control` falso, veto con `rule == "effects"`, `effect_execute` applicato (`runner.py:377-388`); `except (Exception, _Timeout)` con `log_error` importato nella funzione (D9); `_kick(..., urgent=…)` per nome (D3), vero anche dopo un'eccezione (K2).
- ✅ Uscite rapide: token (`lstat`), `enabled`, remoto non di github.com, `board_foreign`, nessun evento nuovo salvo `effect_wait`; `board_seen` letto all'inizio e scritto alla fine; un giro interrotto si rifà.
- ✅ Chiusure scelte per `seq` (`_closed_since`), mai per ora; prima i chiusi, poi gli aperti; senza `board_seen` i chiusi non si guardano; pulizia di `board_refused:` che risparmia le chiavi di un lavoro aperto sulla stessa issue.
- ✅ Decisione 4: blocchi e domande da `snapshot.waiting_items` con il `seq` di apertura, effetti `requested` scartati, ultimo veto `effects` con (a) evento del lavoro dopo che non è `sync` e (b) `session_seen` più recente. I casi della tabella sono provati con `run_hook` e, per la lettura, con `hooks/run`. Non ho trovato attese che restano oltre i due costi dichiarati.
- ✅ D15 scritto nel report; il codice lo rispetta (`rule == "effects"` qualunque origine).
- ✅ Valori dei campi: solo `boardview` (elenchi chiusi con `.get(..., "—")`), numeri, `minute`, `pr_label`. `Task` senza percentuale. Titolo dal nome minuscolo dello slug, con il test `test_project_title_lowercase`.
- ✅ Decisione 13: chiave con `item_key` sul payload dato a `submit`, impronta a 16 caratteri, tolta all'accettazione o alla chiusura. Vedi però I1.
- ✅ Decisione 6 e 9: soglie della scheda del repo (`board_card_at:`) e dei campi morbidi; `urgent` da `Status` e da `repo_card` con `phase` cambiata, mai da `kept`.
- ✅ Decisione 18, D19, D5: `ForeignRepo` prima di `CallFailed`, `mark_done` con il `rev`, `sync` `skipped`/`foreign`, nessun contatore; prefisso e funzioni in `ghqueue`; `reopen_foreign` in `ghqueue.py`; `board retry` con e senza `--id`.
- ✅ Minori del Task 2: (1), (2), (3), (4), (7) fatti, con i test.
- ✅ D10: token solo da `board_token`, ogni `run_hook` con `lab.ts.env()`, un controllo positivo accanto a ogni «no» che ho guardato. `KICK_ENV` messo da un test viene tolto dal `patch.dict` di `setUp`.
- ✅ Parte 1 soltanto: niente `notify`, `align`, macchina. `boards.py` non nomina `kick` né `_spawn`. Commit con oggetto e `Co-Authored-By` giusti, nessun `__pycache__`.
- ✅ Scostamenti 1, 2, 3, 8, 9, 10, 11 del report: verificati e accettabili. Lo scostamento 1 corregge un fatto sbagliato del carry (la chiave di `flowkit` è un percorso): va corretto nei documenti dei task dopo.
- ⚠️ TDD: i test sono nati dopo una prima stesura (dichiarato). Il RED è sul codice di partenza più tre mutazioni; non ho rifatto le mutazioni.
- ⚠️ «`SpawnTest` rosso se gira dopo `test_hook_engine` in un altro ordine» (report, autorevisione): non verificato, dichiarato come già presente.
- ⚠️ Scelta 6 del report (`--id` lascia il segno del repo): coerente con D5, la decide il controller.

## Punti di forza

- `refresh` è costruito attorno al `seq` e non a un'ora, come vuole la decisione 12; il test `test_close_seen_by_seq_not_time` lo fissa davvero (chiusura con un'ora più vecchia del giro).
- `_Refused` rilegge il valore dentro la transazione prima di scriverlo: due produttori non si cancellano le chiavi.
- `RefreshProgress` letto nel `finally` di `run_hook`: il via subito sopravvive a un'eccezione, con il test.
- La ristrutturazione di `drain` (un solo `try/finally` esterno) è più semplice di prima.
- I test dell'hook passano da `run_hook` e, dove serve, dal wrapper vero; `GIT_ALLOW_PROTOCOL=file` è una difesa reale, non solo un commento.

## Rilievi

### Critical

Nessuno. Nessun valore di token o dato della lista «non va mai» in campi, `meta`, eventi o log; nessun test arriva ai file veri o alla rete.

### Important

**I1. Una chiave morbida rifiutata si ripropone a ogni minuto di attività** (`boards.py:325-327` con `:169-179`; test `tests/test_boards.py:397-411`).
In un repo il cui nome contiene il nome utente (il caso di D14) tutte le chiavi sono rifiutate per il campo `project`. Una chiave rifiutata non ha riga in coda, quindi `current[name] is None` e la soglia `SOFT_MIN_S` non vale; `Ultima attività` cambia a ogni minuto, l'impronta cambia, `submit` riparte e registra un altro `sync` `skipped`. Misurato: 12 `sync` al primo giro, poi uno in più a ogni minuto (25 dopo 13 minuti; la `repo_card` ne aggiunge uno ogni 10). Lo stesso per `Token (migliaia)`.
Perché conta: D14 chiede «un `sync` per chiave» e la decisione 13 dà come costo «una voce in `meta` per chiave». Qui la memoria dei rifiuti non serve per i campi morbidi: un evento e una riscrittura di `board_refused:` al minuto, per ogni lavoro medio o grande, senza fine. Un repo personale con il proprio nome utente dentro è un caso comune. Il test di D14 lo nasconde: prova solo il giro nello stesso minuto (lo dice il suo commento). La lettera della decisione 13 («con un payload diverso si riprova») lo ammette, e il report lo dichiara come scelta 4: la gravità non cambia.
Correzione: l'impronta si calcola solo sui campi che il filtro ha rifiutato (`problems[].field`), così un rifiuto dovuto a `project` non dipende da `value`. La chiave si riprova solo se cambia il campo rifiutato. Test: lo stesso di D14 con un secondo giro al minuto dopo, 12 `sync` anche lì; e un controllo positivo (cambia il campo rifiutato, si riprova).

### Minor

- **m1. Nessun test per «nessun `git` senza token»** (`runner.py`, `_board_repo_key`). Il codice è giusto (prova mia: 1 chiamata con il token, 0 senza), ma una regressione passerebbe. Test: spia su `git.origin_url` con e senza `TOLLGATE_BOARD_TOKEN_FILE`, per un hook senza lavoro.
- **m2. `submit_card` non ha nessun test** (`boards.py:338-349`). È un'interfaccia pubblica che la parte 2 userà; `refresh` chiama `_card` direttamente. Un test: due campi, un rifiuto ricordato, `progress.signals`.
- **m3. `_answered` letto due volte per lavoro e per giro** (`wait_items` a `boards.py:231`, poi `work_summary` a `:253`): due scansioni di tutti gli `stop_answered` del DB, a ogni hook quando `effect_wait` è aperta. Calcolarlo una volta in `refresh` e passarlo.
- **m4. «ultima scritta» conta anche le voci chiuse `foreign`** (`ghqueue.py:437`, `max(updated_at)` delle `done`): `board status` mostra un'ora per un repo su cui non è partito niente. Escludere le voci con `FOREIGN_RESULT`, o dirlo nella pagina.
- **m5. La soglia dei campi morbidi slitta** (`boards.py:302-306`): si conta da `updated_at`, che anche `mark_done` e `mark_failed` spostano (dichiarato nel report). Con tentativi falliti ripetuti il campo può restare indietro più di 600 s. Costo piccolo; una riga nel docstring basta.
- **m6. `tests/test_hook_engine.py` non toccato**: il brief lo elenca tra i file, i due test dell'esito stanno in `tests/test_boards.py`. Va bene così; aggiornare la mappa dei file.
- **m7. Riga dei Project doppi**: `board_cli.py` toglie i doppioni per testo, quindi due repo con conti diversi stampano due righe dello stesso fatto. Stampare il conto più alto una volta.
- **m8. `card_values(..., now)` non usa `now`** (dichiarato; la firma viene dal piano).

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** Il produttore è solido su ciò che contava di più (esito dell'hook, `seq`, attese degli effetti, dati delicati, rete nei test). Resta un solo rilievo Important, I1: nel caso che D14 voleva coprire i rifiuti dei campi morbidi si ripropongono a ogni minuto. La correzione è piccola e locale (`_submit` e `_Refused`).
