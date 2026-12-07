# Revisione del Task 2 (C4b-1): la coda per le bacheche

Revisore: Fable. Pacchetto: `review-t2-88c4f7e..9c6a78a.diff` (commit `9c6a78a`). Sola lettura; nessun test lanciato (nessun dubbio che la lettura non chiudesse).

Controlli mirati fuori dal diff (con `git show 9c6a78a:…`, sola lettura), ognuno per un rischio nominato:
- **F4 lascia una classe vecchia su una voce già riuscita?** `ghqueue.mark_done` (`ghqueue.py:240`) azzera `error_class`, `retry` anche (`:285`): no, la classe `transient` resta solo su una voce davvero fallita e poi sostituita.
- **Chi altro legge `error_class` della coda?** Solo `ghdrain` (`_held_by_first_wait`, `_failed`, `Target.last_error`): nessun lettore sorpreso da F4.
- **Chiamanti delle firme cambiate.** `ghdrain.drain` (`board_cli.py:189`, `:212`) e `ghdrain.kick` (`tollgate_hooks/runner.py:214`) usano firme invariate; `_drain` non ha altri chiamanti; `_one` è chiamata solo da `_Run.passes`.
- **Quali client usa davvero ogni operazione (F5).** `_run_item` e `set_field` con `target == "issue"` leggono l'issue con l'agente (`ghops.py:375`, `:452`, `:570`); `project`, `field`, `draft` solo `board`; le operazioni dell'agente solo `agent`.
- **`broken()` filtra per tipo?** No (`ghqueue.py`, `SELECT … WHERE state = 'pending'` senza tipo): vedi Minor 1.
- **Pulizia dell'ambiente nei test nuovi.** `DrainCase.setUp` usa `mock.patch.dict(os.environ, …)` (`tests/test_ghdrain.py:106-113`): `os.environ[KICK_ENV] = "1"` nei test nuovi viene ripristinato.
- **Evidenza della suite.** `suite-task-2.log`: 4877 test, `OK` con Python 3.11.16 e 3.13.5, `exit 0`; 0 righe con `ResourceWarning`, `unclosed` o `warning`.

## Aderenza

- ✅ **Tipi sconosciuti tenuti (decisione 11, D8).** Il salto sta in `ghqueue._due_rows` (`row["kind"] not in KINDS`, anche sotto `force`), quindi `due`, `summary["due"]` e `kick` dicono lo stesso; il ramo di `_one` per un tipo senza operazione resta. `test_unknown_kind_held_not_abandoned` lo prova con e senza `force`, senza tentativi, senza evento, con il controllo positivo su `kick`.
- ✅ **`peek` e `Peek(payload, state, updated_at, result)`.** Solo `SELECT`, qualunque stato, illeggibile → nullo. Provato anche su `ReadDb`.
- ✅ **F4.** `CASE WHEN error_class = 'transient' THEN error_class END`; `attempts = 0`, `next_at` e `updated_at` = ora. `test_replace_keeps_transient` copre le quattro classi e la voce abbandonata.
- ✅ **F5.** `Op.uses`, `Op.clients`; `item` e `field_value` con `("board", "agent")`; in `_one` il blocco si toglie per `rate_limit` sempre, per `auth`/`auth_agent` solo se il client sta in `op.clients`. `test_success_clears_only_own_block` ha i casi negativi (fallirebbe senza F5). `repo_card` non è ancora in `OPS` (Task 5): corretto.
- ✅ **F6.** `submit` riprova `record_event` senza lavoro su `ValueError`. `test_submit_forbidden_without_work` con controllo positivo.
- ✅ **`Target.last_error`** riempito con `item.error_class`; `test_drain_passes_last_error` (None, `transient`, None per una voce nuova).
- ✅ **O3, «provata» = (`id`, `rev`).** `_Run.tried`, `untried()` richiama `due()` a ogni giro; `DRAINED` senza voci non provate, `STALLED` se un giro non manda niente, `CLOSED` per blocco, rete, budget. Ogni giro che continua aggiunge almeno una coppia a `tried`: termina senza tetto. Una `rejected` sotto `force` parte una volta sola per `rev`.
- ✅ **Gruppi fermi.** `FAILED` e `HELD` → `self.stopped` (tutto lo svuotamento, ricontrollo compreso); `REPLACED` → `paused` (solo il giro in corso). `HELD` non si segna provata e non conta come mandata. Conforme a D7; la forma è scritta nel report.
- ✅ **R (D6).** Solo dopo `DRAINED`; una chiamata a `due()` fuori dal lucchetto; lucchetto ripreso solo se c'è una coppia non provata e solo se libero; una volta sola. Dentro il lucchetto `passes()` rilegge `due()`: se nel frattempo un altro svuotatore ha mandato quelle voci, non partono due volte. `test_recheck_after_unlock` (una volta sola; non dopo il budget), `test_replaced_after_send_resent_by_recheck`; «non dopo `STALLED`» lo tiene `test_passes_stop_when_nothing_sent` (al più 2 chiamate), «non dopo un blocco» il terzo caso di `test_passes_until_no_untried` (`calls == [2]`).
- ✅ **K2.** `if not urgent and _stamp_recent(…)`: `urgent` ignora solo il timbro; token, blocco, voci scadute e token leggibile restano. `test_kick_urgent_ignores_stamp` copre anche il blocco attivo e il lucchetto preso.
- ✅ **Connessione dopo il rilascio del lucchetto.** Chiusa in ogni uscita normale e su eccezione dentro il lucchetto; suite verde con `error::ResourceWarning`. Un caso limite in Minor 2.
- ✅ **Canarino sul punto d'ingresso.** `bin_sources` sostituisce `rglob("*.py")` nelle due guardie; `test_entry_script_is_checked`.
- ✅ **Niente della parte 2.** Nessun `AFTER_DONE`, `HOLD_WHILE_PENDING`, canale, `notify`, Telegram in `ghdrain.py` e `ghqueue.py`.
- ✅ **`runner.py` intatto; `mark_failed` senza `rev` invariato; strati rispettati** (`ghops` senza DB, SQL di `gh_queue` solo in `ghqueue.py`).
- ✅ **Commit.** Uno, oggetto `tollgate C4b-1: …`, riga `Co-Authored-By` di opus, sei file come da brief.
- ⚠️ **RED di due test.** `test_passes_stop_when_nothing_sent` e `test_entry_script_is_checked` erano verdi prima del codice; l'implementatore lo dichiara e motiva. Dalla lettura il primo è una guardia vera (una O3 senza la regola «niente mandato» farebbe scattare il tetto di 20 chiamate; R dopo `STALLED` darebbe 3 chiamate). Accettabile.

## Punti di forza

- `_Run` tiene in un posto solo ciò che deve sopravvivere al ricontrollo (`tried`, `stopped`, `Clients`, scadenza): R non può «dimenticare» un gruppo fermo né rimandare una coppia provata.
- Gli esiti con nome (`FAILED`/`HELD`/`REPLACED`, `DRAINED`/`STALLED`/`CLOSED`) rendono leggibile una logica che con tre booleani non lo sarebbe.
- Il ricontrollo legge fuori dal lucchetto ma decide dentro: nessun doppio invio tra due svuotatori.
- `count_due` con il tetto a 20 trasforma un ciclo infinito in un test rosso invece che in una suite appesa.
- Test con controlli positivi quasi ovunque; scostamenti e test non rossi dichiarati apertamente nel report.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor

1. **Un tipo sconosciuto con il payload illeggibile viene ancora abbandonato** (`ghdrain.py` circa `:201-207`, ciclo su `ghqueue.broken` in `_Run.passes`; `ghqueue.broken` non guarda il tipo). La decisione 11 dice «si tiene, non si abbandona». Serve una riga corrotta (o una versione futura con un payload che non è un oggetto JSON), quindi è raro; ma è l'unica strada rimasta per cui una voce sconosciuta si perde. Correzione: in `broken()` saltare le righe con `kind not in KINDS` (restano ferme per `_due_rows`), con un caso in `test_unknown_kind_held_not_abandoned`.
2. **Se `_release_lock` solleva, la connessione non si chiude** (`ghdrain.py:171-172`): il `finally` del primo blocco propaga senza passare da `conn.close()`. Caso già eccezionale (`ftruncate` che fallisce). Più semplice e senza buchi: un solo `try/finally` esterno con `conn.close()` che avvolge i due blocchi, togliendo l'`except BaseException`.
3. **Commento fuorviante** (`ghdrain.py:176`): «preso: un altro svuotatore manda lui le voci nuove» sta sul ramo `lock is not None`, ma descrive il caso opposto. Spostarlo o riscriverlo («se è preso, le manda l'altro svuotatore»).
4. **Ramo di R con il lucchetto preso da un altro non provato da un test** (`ghdrain.py:175-176`): il ricontrollo trova una voce ma `_take_lock` dà `None`. Il codice è giusto alla lettura; un test con un `flock` preso dentro l'involucro di `_release_lock` lo fisserebbe.
5. **Effetto collaterale di F4 sull'evento `retry`** (`ghdrain.py`, `_failed`: `if item.error_class is None`): dopo una sostituzione che tiene `transient`, il primo fallimento del payload nuovo non registra più il `sync` `retry` (prima la classe tornava nulla e l'evento usciva). È solo osservabilità; va almeno scritto, o la condizione va legata ad `attempts == 0`.
6. **F5 con `uses` statico toglie `auth_agent` anche dopo una `field_value` su una bozza**, che l'agente non lo chiama mai (`ghops.py:452`: `_issue` solo per `target == "issue"`). Viene dalla decisione 10 (etichetta «imposto dal piano»); si corregge da solo al primo uso dell'agente (il blocco torna). Da tenere scritto, non da correggere ora.
7. **Riga oltre il margine nel docstring di `ghqueue.py`** («DB in sola lettura), come `peek`. L'unico ingresso…»): la frase è stata inserita senza rifare l'a capo.

### Note per il controller (non sono difetti dell'implementatore)

- **Conseguenza di D6.** Senza `force`, una creazione `check_first` sostituita dopo un guasto passeggero (F4) è `HELD` per 60 s: ogni svuotatore che la incontra finisce `STALLED` e quindi **non ricontrolla**. In quei 60 s la riga 3 della tabella della decisione 22 («in corso, ha già letto la sua lista → O3 o R nel primo») ha una finestra: una voce di `Status` arrivata dopo l'ultima `due()` e prima del rilascio del lucchetto aspetta il primo hook dopo. È ciò che D6 chiede alla lettera; lo segnalo perché il Task 6 (K2 da `run_hook`) ci conta.
- **`Peek.result` dopo una sostituzione** resta quello vecchio (scelta dichiarata dall'implementatore): chi lo userà nei Task 5 e seguenti deve saperlo.
- **Una sostituzione dopo la lettura conta come «mandata»** (scelta dichiarata): coerente con «una voce sostituita mentre lo svuotatore era vivo parte nello stesso svuotamento» e non può ciclare senza un produttore che sostituisce a ogni giro (e il budget chiude).

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutti i requisiti del brief e le decisioni D6, D7, D8 sono implementati come scritto, la logica di concorrenza (giri, gruppi fermi, ricontrollo, lucchetto) regge alla lettura e ai test, e la suite è verde senza avvisi. Restano solo rilievi minori; l'1 e il 2 valgono una correzione breve al prossimo giro.
