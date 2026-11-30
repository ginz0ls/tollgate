# Task 9: revisione (svuotamento, avvio staccato, comandi `board`)

Revisore Fable, sola lettura, 29/11/2026. Pacchetto `review-cbbbf65..b70566b.diff` (un commit, `b70566b`), letto per intero una volta.

**Fuori dal diff ho guardato**, ognuno per un rischio preciso, su una copia `git archive b70566b` in `/tmp/tollgate-rev-…` (cancellata alla fine):
- `ghqueue.py` per intero: contratti di `due`, `mark_done`, `mark_failed`, `abandon`, `block` (rischio: `rev`, esiti, eccezioni che `kick` deve prendere).
- `ghops.py`: `OPS`, i nomi delle funzioni di scrittura, `MAX_PAGES` (rischio: elenco `GHOPS_WRITES` incompleto; di quanto sfora il budget).
- `boardtoken.status` e `read` (rischio: `kick` e `drain` che vedono il token in modo diverso).
- `cli.main`, `runner.py` (allarme e `finally`), `hooks/run` (cane da guardia), `cli_calls._COORDINATOR_ONLY` (rischio: un secondo aggancio di `kick`; il wrapper che aspetta o uccide il nipote; `board drain` rifiutato quando parte da un hook).
- `events.record_event`, `fakegh.py` (`message`, `sleep_s`, ordine tra registro e attesa).

**Sonde eseguite sulla copia** (stato e `HOME` temporanei, `fakegh`, `python3 -B`; nessun processo rimasto, controllato con `ps` sul percorso della copia):
- 7 sonde mie su `DrainCase` (esiti citati nei rilievi).
- Una mutazione: tolto il `flock` da `_take_lock`, `test_concurrent_drains_send_once` fallisce 3 volte su 3. Il test prova davvero la concorrenza.
- `closerange(3, 65536)`: 8 ms su 3.11.16, 0 ms su 3.13.5 (`SC_OPEN_MAX` 4096 qui).

Non ho rilanciato la suite. Evidenza letta: `suite-task-9.log` (4829 test OK su 3.11.16 e 3.13.5, `exit 0`, nessun avviso, nessun «unclosed»), `task-9-green.log` (56 test OK sui due interpreti), `task-9-red.log`.

## Aderenza

### Firme, costanti, file
- ✅ Costanti e nomi del brief (`ghdrain.py:29-37`); `DrainResult` con i sei campi più `locked` (scostamento 1, accettabile: serve a `board sync` e non cambia chi usa i sei campi).
- ✅ `drain`, `kick`, `_spawn`, `board_cli.sync|drain_cmd|retry|status`, `run_hook(..., kick=False)`: firme come da brief.
- ✅ Parser `board sync|drain|retry [--id N]|status [--json]` (`cli.py:108-113`).
- ✅ Nessun file vietato toccato (lo stat del pacchetto ha solo i sette file del task).

### Decisione 17 (avvio staccato)
- ✅ Un solo aggancio: `runner.py:377-378`, nel `finally`, dopo `signal.alarm(0)` e prima di `conn.close()`. `kick=True` solo in `cli.py:385`. Un `grep` su `bin/` e `hooks/` non trova altri chiamanti di `kick` né di `ghdrain` fuori da `board_cli`.
- ✅ `kick` non parla con GitHub (solo `lstat`, due `SELECT`, il timbro, `_spawn`) e non solleva (`try/except Exception` in `kick` e di nuovo in `runner._kick`). Un `fork` che fallisce nel padre è un `OSError` preso lì: il hook non si rompe (provato dal test con `_spawn` che solleva `OSError`).
- ✅ Doppio `fork` come da decisione: `setsid`, secondo `fork`, `os._exit(0)`; nipote con 0-2 su `/dev/null`, `closerange`, `execv` di `sys.executable -B <bin/tollgate> board drain`; padre con `waitpid`. D3: ogni ramo figlio in `try … finally: os._exit(127)`, con il suo test.
- ✅ Nessuna pipe tenuta: `hooks/run:200` dà a Python due file temporanei, il nipote rimette 0-2 su `/dev/null`. Il cane da guardia (`hooks/run:203-208`) uccide solo il PID di Python.
- ✅ Effetto sul budget del hook: `kick` gira con l'allarme già spento, ma costa pochi millisecondi (un `fork`, un `waitpid` di un figlio che esce subito). Resta sotto il cane da guardia del wrapper.
- ✅ Lucchetto: `flock(LOCK_EX | LOCK_NB)` su un descrittore `O_CLOEXEC`, tenuto da `drain` fino al `finally`; chi non lo prende torna `locked=True` e `board drain` esce 0 in silenzio; chi lo prende scrive il PID.
- ✅ Nessuna transazione aperta durante `gh`: connessione in autocommit, ogni scrittura è un `tx` breve di `ghqueue`, le letture sono `fetchall`/`fetchone` già chiuse. `test_drain_holds_no_transaction_during_call` sonda davvero durante la chiamata (`fakegh` registra prima di dormire).
- ✅ Budget: `ghdrain.py:170`, con il commento che un'operazione può sforare.
- ✅ Errori inattesi in `board-errors.log`, 0600, tipo e messaggio redatto.
- ⚠️ Che Claude Code lasci vivere il nipote di un hook e che gli hook girino fuori dalla sandbox resta «da verificare» (lo dice la decisione stessa): non si vede dal diff.

### Decisioni 12-14 (gruppi e blocco), caso per caso
Verificato sul codice (`ghdrain.py:200-244`):

| Fallimento | Tentativo contato | Blocco | Chiude lo svuotamento |
|---|---|---|---|
| `transient` con stato HTTP | sì | no | no (solo il gruppo) |
| `transient` senza stato, senza `force` | sì | no | sì |
| `transient` senza stato, con `force` | no | no | sì |
| `rejected` (anche senza stato) | sì | no | no |
| `rate_limit` | no | `rate_limit`, `strikes` + 1, `until` come da formula, tetto 3600 | sì |
| `auth`, client `board` | no | `auth` | sì |
| `auth`, client `agent` | no | `auth_agent` | sì |
| eccezione che non è `CallFailed` | sì (`transient`) | no | no |

- ✅ Tutte le righe corrispondono alla decisione 14 e alle decisioni del controller (stato nullo = rete assente solo per `transient`; blocco da `CallFailed.client`; `max(strikes, 1)`).
- ✅ `force` prova con `auth`/`auth_agent`, mai con un `rate_limit` non scaduto (`ghdrain.py:157-159`). Un successo toglie il blocco (`:215-217`), quindi anche gli `strikes` di un limite scaduto.
- ✅ Scostamento 6 (eccezione generica contata, non chiude): è ciò che chiede il controller («la voce fallisce come `transient` senza fermare la coda in silenzio»).
- ✅ Scostamento 5 (primo `retry` da `error_class` nullo): giusto, `attempts == 1` non regge dopo una sostituzione. Conseguenza da sapere: vedi Minor 4.
- ✅ `broken` abbandonate all'inizio con il loro `rev`, `sync` `abandoned` senza classe.
- ✅ Un solo `Clients`; `Target.ref_key` con `item_key("draft", …)`; `abandon` e `mark_done` con il `rev` letto; `"ignored"` non registra niente.
- ✅ D2: nessuna scrittura SQL su `gh_queue` fuori da `ghqueue.py` (solo `SELECT` in `_row`), e ora lo verifica un test.
- ❌ S22 sotto `force`: implementata alla lettera della ruling, ma la lettera trattiene anche le voci fallite per `auth` e `rate_limit`. Vedi Important 1.

### Decisioni 18, 19, 4, 7
- ✅ `sync` per `done`, `abandoned`, `skipped` e primo `retry`; solo numeri, classe, campo e codice.
- ✅ `check` senza `normalize` prima della chiamata; `skipped`/`forbidden` con `attempts: 0`, `error_class: null`, solo `{field, code}`.
- ✅ `token set` e `token remove`: blocco `auth` tolto solo se il DB c'è, con `sqlite3.connect` che non migra, chiusa in un `finally`; un DB senza `meta` non è un errore; `auth_agent` e `rate_limit` restano. Il test tiene uno schema 7 a 7.
- ✅ Scostamento 8 (`board status` e `board retry` migrano): coerente con la decisione 4 (solo i comandi del token non migrano) e con «Cosa C4a lascia pronto per C4b». Da scrivere nella pagina d'uso (vedi «Per il Task 10»).
- ✅ Decisione 7: nella coda, negli eventi e in `meta` solo la classe; nel log il messaggio passa da `ghcli.redact` con il `Secret`. Nessun token in `argv` del nipote.
- ✅ D18: i messaggi con un comando usano `paths.program_command`.

### Guardie e strati
- ✅ `QUEUE_READERS` = `board_cli.py`, `ghdrain.py`; `queue_writes` gira su ogni modulo di `bin/`, con il caso `tollgate_core.ghqueue.submit`.
- ✅ `ghdrain` importa solo `tollgate_analysis.outbound` e moduli di `tollgate_core`; `ghqueue` non importa `ghdrain`.

### Test del brief
- ✅ Tutti i test nominati ci sono (la seconda metà di `test_drain_stops_group_after_failure` è in `test_network_down_closes_drain_for_all_groups`), più S22, D3 e N1.
- ✅ D21: `stop_group` legge il gruppo dal PID, rifiuta il gruppo del test, verifica che il PID sparisca; registrato dopo le cartelle, quindi gira prima della loro cancellazione. `test_kick_conditions` sostituisce sempre `_spawn`.

## Punti di forza

- `_spawn` è pulito e commentato bene: dice perché non `Popen`, e ogni ramo figlio finisce in `os._exit`.
- La macchina del blocco sta in venti righe leggibili, con una sola tupla `failure` per le quattro cose che servono.
- I test hanno controlli positivi veri: `test_canaries_never_reach_github` verifica che le voci pulite arrivino, `test_drain_stores_only_error_class` conta le chiamate per provare che è passato dallo svuotamento, `test_cli_never_kicks` mostra che `kick` diretto sarebbe partito.
- La mutazione conferma che `test_concurrent_drains_send_once` fallisce senza lucchetto.
- Il report è onesto: i dieci scostamenti e i cinque dubbi corrispondono al codice.

## Rilievi

### Critical
Nessuno.

### Important

**1. `board sync` subito dopo aver rimediato a un accesso negato non prova niente e ripete il rimedio già fatto** (imposto dalla ruling S22: decide il controller). `ghdrain.py:93-99`, `:184-186`.
- Cosa: `_held_by_first_wait` trattiene ogni voce `check_first` con `error_class` non nullo per 60 s da `updated_at`. Ma anche `auth` e `rate_limit` scrivono la classe e `updated_at` (`mark_failed(count=False)`).
- Sonda: un 401 dell'agente su una voce `issue`, poi il guasto tolto e `board sync` subito. Esito: 0 chiamate, uscita 1, `bacheche: 0 scritte, 0 da riprovare, 0 abbandonate` e sullo stderr `bacheche: coda ferma: gh non autenticato: gh auth login`.
- Perché conta: per `auth_agent` l'unico rimedio è proprio `gh auth login` seguito da `board sync` (decisione 14). L'utente lo fa, e per un minuto tollgate gli risponde di rifarlo, senza aver chiamato GitHub. Con `auth` (token rifiutato) succede lo stesso dopo `board token set`: `board sync` esce 0 con tre zeri e nessuna spiegazione.
- S22 riguarda una creazione che GitHub può aver applicato senza mostrarla (un 500 o un timeout). Con 401, 403, 429 e 422 non c'è dubbio: non è stata applicata. È anche il dubbio 2 del report.
- Come correggere: trattenere solo se `item.error_class == "transient"` (una riga), più un caso in `test_force_respects_first_wait_for_check_first`: dopo un 401 su una voce `issue`, `board sync` immediato la ritenta. Costo: nessuno. Se il controller preferisce la lettera della ruling, allora la riga di `sync` deve almeno dire quante voci aspettano e fino a quando.

### Minor

1. **Token presente ma con contenuto non valido: uno svuotatore ogni 30 s, per sempre, in silenzio.** `ghdrain.py:146-147`, `:269`. `kick` guarda `boardtoken.status` (solo `lstat`), `drain` usa `read`, che dà `None` anche per un contenuto con spazi o vuoto. Sonda: `kick` vero due volte su due, `drain` non fa niente, `board sync` esce 0 con tre zeri. Serve un file scritto a mano (`set` valida), quindi è raro. Correzione: in `board sync` dire `token delle bacheche: non leggibile` e uscire 1; in `_drain` scrivere una riga in `board-errors.log`.
2. **Un'eccezione fuori dal `try` della voce chiude tutto lo svuotamento e si ripete a ogni avvio.** `ghdrain.py:211` e, in generale, `:175-199` e `:233-242`. Sonda: un'operazione che restituisce un risultato non serializzabile fa uscire un `TypeError` da `drain`; la voce resta `pending` con zero tentativi e le voci degli altri gruppi non partono mai. Oggi nessuna operazione di `ghops` lo fa (risultati solo numeri e id), quindi è una difesa in più: allargare il `try` a tutta la voce, con `log_error` e `mark_failed(..., "transient")`.
3. **Riga ed evento non stanno nella stessa transazione.** `ghdrain.py:211-213`, `:233-242`, `:154-156`. Un'interruzione tra `mark_done` e `_sync` lascia una voce `done` senza evento. `tx` si unisce a una transazione aperta (lo fa già `submit`): basta un `with tx(conn):` attorno alla coppia.
4. **Il `sync` `retry` di un `rate_limit` o di un `auth` consuma il «primo `retry`».** `ghdrain.py:240`. Dopo un limite di frequenza la voce ha `error_class` non nullo, quindi il suo primo fallimento vero non lascia più l'evento. Nella storia resta un `retry` con `attempts: 0` e classe `rate_limit` o `auth`. Scostamento 5 dichiarato; da scrivere nella spec (Task 11) o da stringere a `count` vero.
5. **`board-errors.log` cresce senza limite e tiene caratteri di controllo.** `ghdrain.py:58-67`. Sonda: una riga di 5064 caratteri con un `ESC` dentro; solo `\n` è tolto. Tagliare il messaggio (per esempio a 500 caratteri) e sostituire i caratteri `Cc`. Nota: il messaggio di un'eccezione generica può contenere un pezzo del payload o di una risposta (`invalid literal for int(): '…'`); il file è locale e 0600, e la decisione 17 chiede proprio «messaggio redatto», quindi resta Minor.
6. **Di quanto sfora il budget non è scritto.** `ghdrain.py:168-171`. Un timeout chiude lo svuotamento (stato nullo), quindi lo sforamento viene solo da chiamate lente che riescono: una voce comincia con almeno 20 s e fa da 2 a circa 6 chiamate, ma una lista paginata può arrivare a `ghops.MAX_PAGES = 100` pagine. Caso normale: budget più qualche decina di secondi. Caso limite teorico: molti minuti. Basta dirlo nel commento e nella pagina d'uso.
7. **`board status` mostra parole del codice.** `board_cli.py:221-226`. Sonda: `bacheche: coda on`, `bacheche: coda blocked (rate_limit, fino a 2026-…Z)`, e con un blocco attivo `da mandare adesso: 1`. Per l'utente servono parole semplici (`attiva`, `ferma`, `spenta`, il motivo come in `_BLOCK_LINES`); riusare `_BLOCK_LINES` evita due testi per lo stesso blocco.
8. **`board sync` non dice le voci che non ha toccato.** `board_cli.py:177-178`. Le voci trattenute (S22), dietro un gruppo fermo o fuori budget non compaiono: tre zeri con la coda piena. Aggiungere «, N in attesa» da `summary`.
9. **`_clear_auth_block` riceve `out` nel parametro `err`.** `board_cli.py:37`, `:93`, `:155`. L'avviso «blocco della coda non tolto» va sullo stdout. In `token_set` c'è `err` a disposizione.
10. **Un tipo sconosciuto viene abbandonato.** `ghdrain.py:176-183` (scostamento 4). Con due versioni di tollgate sulla stessa cartella di stato (checkout di sviluppo e plugin installato), la più vecchia abbandonerebbe le voci dei tipi nuovi di C4b. Oggi non può succedere (C4a non è uscito). Da ricordare a C4b: se aggiunge tipi senza una migrazione, lo svuotatore di C4a li butta.
11. **`LockAndProcessTest.popen` ferma solo il figlio diretto.** `tests/test_ghdrain.py:490-494`. Se un test fallisce a metà, `p.kill()` lascia il `fakegh` del figlio vivo fino a `sleep_s` (al più 3 s). Con `start_new_session=True` e `os.killpg` si ferma tutto il gruppo, come in `stop_group`.
12. **`test_hook_does_not_wait_for_drain` senza PID non registra nessuna fermata.** `tests/test_ghdrain.py:732-734`. Se lo svuotatore parte dopo i 10 s, il test fallisce (giusto) ma il processo resta vivo una ventina di secondi su una cartella cancellata. Solo nel ramo di fallimento.
13. **Soglia di 1 s su tempo vero.** `tests/test_ghdrain.py:547`. `BEGIN IMMEDIATE` più `COMMIT` sotto 1 s con la macchina a carico 8: finora verde, ma è il test più esposto. Basta il `timeout=0.5` della connessione (un blocco darebbe `OperationalError`); la soglia si può togliere o alzare.
14. **`test_cli_never_kicks` prova un solo comando.** `tests/test_ghdrain.py:648`. Un controllo sull'AST («`kick` e `_spawn` sono nominati solo in `runner.py` e `ghdrain.py`») coprirebbe tutti i comandi insieme.
15. **`GHOPS_WRITES` non ha i nomi privati.** `tests/test_outbound_canaries.py:44-45`. `ghops._rest`, `_gql`, `_send`, `_run_*` chiamati da un altro modulo sfuggono. La guardia ferma la distrazione, non l'aggiramento (come già detto per N1).
16. **Rifiniture.** Import `paths` non usato in `tests/test_ghdrain.py:28-29`; tre righe vuote in fondo a `tests/test_board_cli.py`; il timbro si scrive prima di `_spawn`, quindi un `fork` fallito rimanda di 30 s il tentativo dopo (`ghdrain.py:273-274`); con il lucchetto preso `kick` avvia lo stesso un processo ogni 30 s che esce subito.

### Sui cinque dubbi del report
1. Tempi dei test: accettabili; vedi Minor 13.
2. S22 dopo `rate_limit`: vale anche per `auth`, ed è l'Important 1.
3. `strikes: 1` per `auth`: va bene, `block` vuole un intero.
4. Voce sostituita durante la chiamata che ferma il gruppo: giusto, tiene l'ordine; costa un giro.
5. `status` e `retry` che migrano: coerente con il piano; da scrivere nella pagina d'uso.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** processi, lucchetto, transazioni e macchina del blocco reggono alla lettura e alle sonde, e i test provano ciò che dichiarano. Resta un solo Important, di una riga più un test: la prima attesa di S22 trattiene anche le voci fallite per accesso negato, così `board sync` dopo il rimedio risponde di rifare il rimedio. Viene dalla lettera della ruling, quindi può chiuderlo anche una decisione del controller.

## Per il Task 10

**File nella cartella di stato** (nomi in `ghdrain`): `board-drain.lock` (0600; contiene il PID solo mentre uno svuotatore gira: dopo un `SIGKILL` resta il PID vecchio, quindi vale il `flock`, non il contenuto), `board-drain.stamp` (ora dell'ultimo avvio da un hook), `board-errors.log` (0600, una riga per errore inatteso: ora, tipo, messaggio redatto; senza rotazione), `tmp/` (0700).

**`ghqueue.summary(conn, *, now, token)`**, che `board status --json` stampa tale e quale (chiavi ordinate, rientro 2): `state` (`on`, `off`, `blocked`), `reason` (`no_token`, `unsafe_token`, `rate_limit`, `auth`, `auth_agent`, o nullo), `until` (solo `rate_limit`), `pending`, `due`, `abandoned`, `last_done_at`. `token` è il primo elemento di `boardtoken.status(state)`.
- `pending` conta anche le voci con il payload illeggibile; `due` no. Il primo svuotamento con il token le abbandona.
- Con un blocco attivo `due` resta maggiore di zero: non vuol dire che partiranno.
- Nella tabella una voce fermata dal filtro è `abandoned` come le altre: la distingue solo l'evento (`skipped`/`forbidden`).

**Righe di oggi** (per la pagina d'uso; il Minor 7 propone di cambiarle):
- `board status`: `bacheche: coda <state>` con `(<reason>[, fino a <until>])`; `voci in attesa: N (da mandare adesso: M)`; `voci abbandonate: K` più `: per rimetterle in attesa <programma> board retry` se K > 0; `ultima scritta: <ora>|nessuna`. Uscita sempre 0.
- `board sync`: senza token la riga del token sullo stderr, uscita 1, nessun DB toccato. Con il lucchetto preso `bacheche: svuotamento già in corso`, uscita 0. Altrimenti `bacheche: <n> scritte, <m> da riprovare, <k> abbandonate` (k comprende le voci fermate dal filtro); se alla fine resta un blocco, una riga sullo stderr e uscita 1: `bacheche: coda ferma: token rifiutato: <programma> board token set`, `bacheche: coda ferma: gh non autenticato: gh auth login`, `bacheche: limite di frequenza di GitHub, coda ferma fino a <ora>`.
- `board retry [--id N]`: `bacheche: <n> voce rimessa|voci rimesse in attesa`, uscita 0; con `--id` di una voce non abbandonata `bacheche: la voce N non è abbandonata o non esiste`, uscita 1.
- `board drain`: nessuna uscita, mai; uscita 0, oppure 1 dopo un errore inatteso scritto nel log. Non è un comando per l'utente.
- `board token set|remove`: in più `bacheche: coda di nuovo attiva` quando tolgono il blocco `auth`.

**Cosa migra lo stato:** `board status`, `board retry`, e `board sync`/`board drain` quando il token c'è (aprono con `db.open_db`, che crea e migra). Non lo toccano: `board token …` (solo `meta`, senza migrare, e solo se il DB esiste) e `board sync`/`board drain` senza token.

**Quando parte lo svuotamento:** alla fine di ogni hook di un repo attivo, al più ogni 30 s, solo con token presente, almeno una voce scaduta e nessun blocco. Mai da un comando. `board sync` svuota subito e ignora le attese, salvo un limite di frequenza non scaduto e la prima attesa di 60 s di una creazione già fallita (S22; vedi Important 1).

**Eventi `sync` che la riga d'avvio e la fotografia possono incontrare:** `retry` con `attempts: 0` e classe `rate_limit` o `auth` (Minor 4); `abandoned` con `error_class` nullo per un payload illeggibile, un tipo sconosciuto o un `repo_key` non di github.com; `skipped` con `reason: forbidden` e `problems`.

**Guardia dei produttori:** `snapshot`, `session` e ogni altro modulo che importerà `ghqueue` va aggiunto a `QUEUE_READERS` in `tests/test_outbound_canaries.py:37`, e non deve nominare `submit` né `_enqueue`. Chi userà `ghops` fuori da `ghdrain` può usare solo `viewer` e `repo_counts` (`test_only_submit_and_drain_write`).

**Da dire nella pagina d'uso:** dopo `gh auth login` o `board token set`, `board sync` (oggi, aspettando un minuto se una creazione era già fallita); uno svuotamento può durare più del budget (Minor 6); `board drain` lanciato dal modello nella sandbox senza rete costa un tentativo alla prima voce, `board sync` nessuno.
