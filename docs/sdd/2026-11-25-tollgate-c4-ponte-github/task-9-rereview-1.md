# Task 9: ri-revisione del giro di correzione 1

Ri-revisore Fable, sola lettura, 29/11/2026. Pacchetto `review-b70566b..089eec9.diff` (un commit, `089eec9`), letto per intero una volta. Righe citate: quelle dei file a `089eec9`.

**Sonde e test** su una copia `git archive 089eec9` in `/tmp/tollgate-rev-…` (resa repo, `HOME` e `TOLLGATE_STATE` temporanei, `TOLLGATE_GH` = il `fakegh` della copia, `python3 -B`; copia e cartella delle sonde cancellate alla fine; `ps` sul percorso della copia e su `tollgate-drain-`: nessun processo rimasto):
- 10 sonde mie su `DrainCase` (esiti citati sotto).
- `tests.test_ghdrain` e `tests.test_board_cli` con `-W error::ResourceWarning`: 52 test OK in 43 s.
- Suite non rilanciata. Evidenza letta: `suite-task-9-fix-1.log` (4836 test OK su 3.13, `exit 0`) e il report («Fix round 1»: RED con 7 fallimenti e 2 errori sui test nuovi, GREEN 139 test).

Il report nomina un test per ogni correzione e i test ci sono nel diff. Una sola affermazione non regge: vedi m16.

### Verdetti sui rilievi

**I1. `board sync` subito dopo aver rimediato a un accesso negato non prova niente.** INDIRIZZATO.
- `ghdrain.py:104`: la prima attesa vale solo con `item.error_class == "transient"`. Test: `tests/test_ghdrain.py:433-442`.
- Sonda, con l'ora vera: 401 dell'agente su una voce `issue` (blocco `auth_agent`), guasto tolto, `board sync` subito: 3 chiamate, `bacheche: 1 scritte, 0 da riprovare, 0 abbandonate, 0 in attesa`, uscita 0, blocco tolto.
- Sonda: token delle bacheche rifiutato su una voce `project` (blocco `auth`), rimediato, `board sync` subito: voce `done`, uscita 0.
- Sonda: 422 su una voce `issue`, rimediato, `board sync` subito: voce `done`.
- Sonda di controllo: 500 su `POST …/issues`, rimediato, `board sync` subito: 0 chiamate, `bacheche: 0 scritte, 0 da riprovare, 0 abbandonate, 1 in attesa`, uscita 0. La protezione di S22 resta.
- Nessun buco nuovo: un fallimento successivo al `transient` (che cambierebbe la classe) arriva sempre almeno 60 s dopo, perché senza `force` vale `next_at` e con `force` la voce è trattenuta.

**m1. Token presente ma non leggibile.** INDIRIZZATO.
- `kick` dà `False` e non scrive il timbro (`ghdrain.py:301`, dopo gli altri controlli); `board sync` stampa `token delle bacheche: non leggibile` sullo stderr ed esce 1 senza chiamate (`board_cli.py:181-183`); `_drain` scrive una riga nel log (`ghdrain.py:153-158`). Test: `tests/test_ghdrain.py:492`.
- Sonda: `kick` falso due volte su due, nessun timbro; contenuto con spazi e file vuoto danno la stessa riga di `board sync`.
- Resto fuori dalla richiesta: `board status` dice ancora `coda attiva` (vedi «Danni nuovi», 3).

**m2. Un'eccezione fuori dal `try` chiude tutto lo svuotamento.** INDIRIZZATO.
- `ghdrain.py:192-196`: il `try` copre tutta `_one`; l'eccezione va nel log e la voce fallisce `transient` contata. Test: `tests/test_ghdrain.py:512`.
- Sonda: risultato non serializzabile: voce `pending` con 1 tentativo, l'altro gruppo `done`, nessuna transazione aperta. Eccezione prima dell'operazione (`outbound.check` che solleva): stessa cosa, gli altri gruppi partono.

**m3. Riga ed evento nella stessa transazione.** INDIRIZZATO.
- `with tx(conn):` attorno ad `abandon` più evento (`ghdrain.py:166`, `:216`, `:225`), a `mark_done` più evento più `clear_block` (`:241`), a `set_block` più `mark_failed` più evento (`:260`). La chiamata a `gh` (`:236`) è fuori da ogni `with`. Test: `tests/test_ghdrain.py:526`.
- Sonda: evento `done` che fallisce: voce `pending`, 1 tentativo `transient`, nessun `done` negli eventi, `in_transaction` falso. Evento `abandoned` che fallisce: l'abbandono è annullato.

**m5. `board-errors.log` lungo e con caratteri di controllo.** INDIRIZZATO.
- `ghdrain.py:66-67`: prima la redazione, poi i `Cc` in spazi, poi il taglio a 500. Test: `tests/test_ghdrain.py:542`.
- Sonda: messaggio di 5000 caratteri con `ESC`, `NUL`, `\r\n`, `DEL`, `U+0085`: riga di 541 caratteri, un solo a capo, nessun `Cc`, token redatto, file 0600. Token a cavallo del taglio: resta `[toke`, cioè il segnaposto tagliato, mai un pezzo del token.

**m6. Di quanto sfora il budget.** INDIRIZZATO. `ghdrain.py:182-186`: da 2 a 6 chiamate, `ghops.MAX_PAGES`, «qualche decina di secondi, al limite molti minuti».

**m7. `board status` con parole semplici.** INDIRIZZATO.
- `board_cli.py:239-246`, `_OFF_LINES` a `:169-172`. Test: `tests/test_board_cli.py:382` e `:350-355`.
- Sonde: le righe in «Per il Task 10». `--json` è identico, carattere per carattere, a `json.dumps(ghqueue.summary(…), ensure_ascii=False, indent=2, sort_keys=True)`.

**m8. `board sync` dice le voci in attesa.** INDIRIZZATO. `board_cli.py:188-196`; la riga comincia ancora con `bacheche: <n> scritte, <m> da riprovare, <k> abbandonate`. Test: `tests/test_board_cli.py:326`. Attenzione alla lettura: vedi «Danni nuovi», 2.

**m9. Avviso di `_clear_auth_block` sullo stderr.** INDIRIZZATO. `board_cli.py:38`, `:55-58`, `:94`, `:157`; `cli.py:312-313` passa `sys.stderr`. Test: `tests/test_board_cli.py:412`.

**m11. `popen` ferma solo il figlio diretto.** INDIRIZZATO. `tests/test_ghdrain.py:565-573`: `start_new_session=True`, `os.killpg`.

**m12. Nessuna fermata senza PID.** INDIRIZZATO. `tests/test_ghdrain.py:831-837`: `stop_late` è registrata sempre e rilegge il lucchetto.

**m13. Soglia di 1 s.** INDIRIZZATO. `tests/test_ghdrain.py:622`: tolta, resta il `timeout=0.5`.

**m14. Controllo sull'AST.** INDIRIZZATO. `tests/test_ghdrain.py:727-744`: nomi, attributi, import e definizioni di `kick` e `_spawn` solo in `ghdrain.py` e `runner.py`; la parola chiave `kick=` una volta sola, in `cli.py`.

**m16. Rifiniture (import non usato, righe vuote in fondo).** NON INDIRIZZATO per metà.
- L'import `paths` è tolto (`tests/test_ghdrain.py:29`).
- Le tre righe vuote prima di `if __name__` in `tests/test_board_cli.py` (`:477-479`) ci sono ancora: il diff non ha nessun pezzo in fondo a quel file. Il report dice «ho tolto … le righe vuote in fondo», ma non è così.
- Solo estetica: togliere una riga vuota.

### Danni nuovi nel diff della correzione

Nessun Critical, nessun Important. Controlli chiesti dal dispatch, tutti puliti:
- **Transazione durante `gh`:** nessuna. `ghops.OPS[…].run` (`ghdrain.py:236`) sta fuori da ogni `with tx`; `test_drain_holds_no_transaction_during_call` è verde sulla copia.
- **`try` allargato:** `except Exception` (`:194`) non prende `KeyboardInterrupt`. Sonda: l'interruzione esce da `drain`, la voce resta con 0 tentativi, il lucchetto è libero. Un `CallFailed` è preso dentro `_one` (`:237`) e chiude ancora lo svuotamento: sonda con la rete assente, la voce dell'altro gruppo non parte.
- **`kick`:** tutto dentro il suo `try/except Exception` (`:306`); `boardtoken.read` apre solo il file, non lancia `gh`. Novità da sapere: ora il processo del hook legge il valore del token (prima faceva solo `lstat`), ma solo quando c'è una voce scaduta, nessun blocco e il timbro è vecchio.
- **Processi dei test:** nessuno rimasto dopo i 52 test.
- **Riga di `board sync`:** comincia come nel piano.
- **`status --json`:** uguale a `ghqueue.summary`.

Minor:
1. **Un evento che non si scrive durante un limite o un accesso negato fa perdere il blocco.** `ghdrain.py:194-196`, `:260-275`. Se `_failed`, chiamata da `_one` per un `CallFailed`, solleva, il `tx` annulla anche `set_block`; il `try` esterno riclassifica la voce `transient` con un tentativo contato, e lo svuotamento passa agli altri gruppi. Sonda con l'evento `retry` che fallisce sempre: l'eccezione esce da `drain` (finisce nel log di `board drain`), nessun blocco. Serve un guasto del DB proprio in quel punto: raro.
2. **«in attesa» comprende le voci «da riprovare».** `board_cli.py:189-196`. Sonda con un 429 e due voci: `bacheche: 0 scritte, 1 da riprovare, 0 abbandonate, 2 in attesa`. Chi legge può contare tre voci. È ciò che chiedeva m8 (`pending` da `summary`): basta spiegarlo nella pagina d'uso.
3. **Con il token non leggibile `board status` dice `coda attiva` e `da mandare adesso: 1`.** `board_cli.py:242`. Lo svuotatore non parte mai e la coda sembra sana; lo scopre solo chi lancia `board sync`. `summary` conosce solo `present`/`absent`/`unsafe`, quindi correggerlo vuol dire toccare `ghqueue` (fuori dal task): nota per il ledger e per la pagina d'uso.
4. **`log_error` lascia `U+2028`, `U+2029` e i caratteri `Cf`.** `ghdrain.py:66`. Sonda: `U+2028` resta nella riga. La richiesta diceva `Cc`, e chi legge il file per `\n` non vede due righe.
5. **Secondo `killpg` dopo `communicate`.** `tests/test_ghdrain.py:572-573`. Il PID è già raccolto: in teoria può essere riusato da un altro gruppo, e `PermissionError` non è soppresso. Finestra di microsecondi: trascurabile.
6. **`_OFF_LINES` calcola il comando all'import**, `_BLOCK_LINES` alla chiamata (`board_cli.py:169-172`). Oggi `db.BIN_PATH` non cambia: solo incoerenza.

### Osservazioni fuori ambito

- Un blocco con un motivo che questa versione non conosce in `meta` fa sollevare `DbError` a `ghqueue.block`, quindi a `board status` (sonda). Era già così prima del giro; da ricordare a C4b se aggiunge motivi.
- `token_remove` stampa ancora i suoi rifiuti sullo stdout (`board_cli.py:141-153`): non era nel rilievo m9.

### Verdetto

**Giro di correzione:** Rilievi ancora aperti: solo **m16**, per la metà estetica (le tre righe vuote prima di `if __name__` in `tests/test_board_cli.py:477-479`, che il report dichiara tolte). I1 e gli altri dodici minori sono indirizzati; nessun danno nuovo Critical o Important. Il controller può chiudere m16 con una riga o metterlo nel ledger.

## Per il Task 10

**File nella cartella di stato:** `board-drain.lock` (0600; il PID dentro vale solo mentre il `flock` è preso), `board-drain.stamp` (ora dell'ultimo avvio da un hook), `board-errors.log` (0600; una riga per errore inatteso: ora, tipo, messaggio redatto, senza caratteri di controllo, al più 500 caratteri; senza rotazione), `tmp/` (0700).

**Stati di `ghqueue.summary`** (invariati; `board status --json` li stampa tali e quali, chiavi ordinate, rientro 2): `state` `on` | `off` | `blocked`; `reason` `no_token` | `unsafe_token` | `rate_limit` | `auth` | `auth_agent` | nullo; `until` solo con `rate_limit`; `pending`, `due`, `abandoned`, `last_done_at`.
- `pending` conta anche le voci con il payload illeggibile; `due` no.
- Con un blocco `due` può restare maggiore di zero (per questo la riga semplice non lo mostra).
- Un token presente ma non leggibile dà `state: on`.

**Righe esatte, verificate con le sonde** (`<programma>` = `python3 <percorso di bin/tollgate>`):

`board status` (uscita sempre 0), quattro righe:
1. Una tra:
   - `bacheche: coda attiva`
   - `bacheche: coda spenta: token delle bacheche assente`
   - `bacheche: coda spenta: token delle bacheche non sicuro: <programma> board token status`
   - `bacheche: coda ferma: token rifiutato: <programma> board token set`
   - `bacheche: coda ferma: gh non autenticato: gh auth login`
   - `bacheche: limite di frequenza di GitHub, coda ferma fino a <AAAA-MM-GGTHH:MM:SS.ffffffZ>`
2. `voci in attesa: <pending> (da mandare adesso: <due>)` con la coda attiva; solo `voci in attesa: <pending>` con la coda ferma o spenta.
3. `voci abbandonate: <k>`, più `: per rimetterle in attesa <programma> board retry` se k > 0.
4. `ultima scritta: <ora>` oppure `ultima scritta: nessuna`.

`board sync`:
- Token assente o non sicuro: stderr `token delle bacheche: assente` o `token delle bacheche: non sicuro (<motivo>)`, uscita 1, DB non toccato.
- Token non leggibile: stderr `token delle bacheche: non leggibile`, uscita 1, DB non toccato, nessuna riga nel log.
- Lucchetto preso: stdout `bacheche: svuotamento già in corso`, uscita 0.
- Altrimenti stdout `bacheche: <n> scritte, <m> da riprovare, <k> abbandonate, <p> in attesa`, uscita 0. `<k>` comprende le voci fermate dal filtro. `<p>` sono tutte le voci `pending` rimaste, comprese le `<m>` da riprovare: non si sommano.
- Se resta un blocco, in più sullo stderr la stessa riga «coda ferma» o «limite di frequenza» di `board status`, e uscita 1.

`board retry [--id N]`: `bacheche: <n> voce rimessa in attesa` o `bacheche: <n> voci rimesse in attesa`, uscita 0; con un `--id` non abbandonato `bacheche: la voce N non è abbandonata o non esiste`, uscita 1.

`board drain`: nessuna uscita; uscita 0, o 1 dopo un errore inatteso scritto nel log. Non è un comando per l'utente. Con il token non leggibile scrive nel log `ValueError: token delle bacheche non leggibile: rifallo con board token set` ed esce 0.

`board token set|remove`: stdout `bacheche: coda di nuovo attiva` quando tolgono il blocco `auth`; se non ci riescono, stderr `avviso: blocco della coda non tolto (<TipoErrore>): lancia <programma> board sync`.

**Cosa migra lo stato:** `board status`, `board retry`, e `board sync`/`board drain` quando il token c'è ed è leggibile (`db.open_db` crea e migra; `board sync` apre il DB due volte, la seconda per contare le voci in attesa). Non lo toccano: `board token …` (solo `meta`, senza migrare, solo se il DB esiste), `board sync` senza token o con il token non leggibile, `board drain` senza token leggibile.

**Quando parte lo svuotamento:** alla fine di ogni hook di un repo attivo, al più ogni 30 s, solo con token presente e leggibile, almeno una voce scaduta e nessun blocco. Mai da un comando. `board sync` svuota subito e ignora le attese, con due eccezioni: un limite di frequenza non scaduto, e una creazione (`check_first`) fallita per un guasto passeggero (`transient`: un 500, un timeout) da meno di 60 s. Dopo un accesso negato, un limite scaduto o un rifiuto, `board sync` ritenta subito.

**Eventi `sync` che la riga d'avvio e la fotografia possono incontrare:** `retry` con `attempts: 0` e classe `rate_limit` o `auth` (m4, nel ledger per il Task 11); `retry` con classe `transient` per un errore inatteso in qualunque punto della voce (anche dopo che GitHub ha applicato la scrittura); `abandoned` con `error_class` nullo per un payload illeggibile, un tipo sconosciuto o un `repo_key` non di github.com; `skipped` con `reason: forbidden` e `problems`. Riga della coda ed evento ora nascono insieme: una voce `done` ha sempre il suo evento.

**Guardie:** oltre a `QUEUE_READERS` e a `test_only_submit_and_drain_write`, ora `test_kick_and_spawn_named_only_in_hook_path` rifiuta ogni modulo di `bin/` che nomini `kick` o `_spawn` fuori da `ghdrain.py` e `runner.py`, e ogni secondo `kick=` passato per parola chiave.

**Da dire nella pagina d'uso:**
- Dopo `gh auth login` o `board token set`: `board sync`, che ritenta subito.
- Tre zeri con «N in attesa» dopo un errore del server: aspettare un minuto e rilanciare.
- «in attesa» comprende le voci «da riprovare».
- `coda attiva` in `board status` non garantisce un token valido: se le voci non partono, `board sync` o `board token check` dicono se il token è leggibile.
- Uno svuotamento può durare più del budget (di solito qualche decina di secondi).
- `board-errors.log` non ha rotazione.
- `board drain` lanciato dal modello nella sandbox senza rete costa un tentativo alla prima voce, `board sync` nessuno.
