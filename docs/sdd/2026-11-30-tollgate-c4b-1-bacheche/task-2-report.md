# Task 2 (C4b-1): la coda per le bacheche. Report dell'implementatore (opus)

## Cosa ho implementato

**`bin/tollgate_core/ghqueue.py`**
- Tipi sconosciuti (decisione 11, D8): `_due_rows` salta una voce il cui `kind` non sta in `outbound.KINDS` e ferma il suo gruppo, anche sotto `force`, senza tentativi. `due`, `summary["due"]` e `kick` dicono quindi la stessa cosa. Il ramo di `ghdrain._one` per un tipo che non ha un'operazione resta com'era.
- F4 (decisione 10): quando `_enqueue` sostituisce una voce, `error_class` resta `transient` se lo era (`CASE WHEN error_class = 'transient' THEN error_class END`); con qualunque altra classe diventa nulla. `attempts` torna a 0, `next_at` e `updated_at` valgono l'ora della sostituzione. Così la prima attesa di 60 s di una creazione riparte dall'ultima sostituzione.
- F6: se `submit` riceve un payload rifiutato con un `work` che non c'è più, `record_event` solleva `ValueError`. Ora l'evento `sync` `skipped`/`forbidden` si registra lo stesso, senza lavoro, come fa già `ghdrain._sync`.
- `Peek(payload, state, updated_at, result)` e `peek(conn, key) -> Peek | None` fanno solo `SELECT` e leggono la voce in qualunque stato. Un payload o un risultato illeggibile diventa nullo, mai un errore. `result` è l'ultimo risultato scritto da `mark_done` e resta anche dopo una sostituzione (la voce torna `pending` ma il risultato vecchio rimane). È una mia scelta: il brief non dice cosa deve dare `result` per una voce sostituita, e così chi legge (le bacheche) sa che la scheda esiste già su GitHub.
- Docstring del modulo aggiornata (tipi sconosciuti, `peek`).

**`bin/tollgate_core/ghops.py`**
- `Op(run, client, repeat, uses=None)` con la proprietà `clients` (`uses`, oppure `(client,)` se nullo). `item` e `field_value` hanno `uses = ("board", "agent")`, perché leggono l'issue con l'agente (`_issue`). `repo_card` nella parte 1 non esiste ancora in `OPS` (arriva con il Task 5), quindi oggi non c'è.
- `Target(..., ref_key=None, last_error: str | None = None)`.

**`bin/tollgate_core/ghdrain.py`**
- `Target.last_error` riceve `item.error_class`.
- F5: un successo toglie un blocco `rate_limit` sempre. Toglie `auth` solo se `"board"` sta in `op.clients`, e `auth_agent` solo se ci sta `"agent"` (tabella `_BLOCK_CLIENT`).
- O3 (decisione 22): `_drain` è diventato la classe `_Run`. La classe tiene la connessione, un solo `Clients`, la scadenza del budget, l'insieme `tried` delle coppie (`id`, `rev`) provate e i gruppi `stopped`. Tutto questo vale per l'intero svuotamento, ricontrollo compreso. `passes()` fa questo:
  1. scarta le voci illeggibili e controlla il blocco, come prima;
  2. chiama `due()` (`untried()`) e tiene solo le voci non provate; se non ce ne sono finisce con `DRAINED`;
  3. manda le voci in ordine e salta i gruppi fermi;
  4. se il giro non ha mandato niente finisce con `STALLED`; per un blocco, la rete assente o il budget finisce con `CLOSED`.
  
  Una voce si segna provata, e conta come «mandata», quando arriva a `_one` e non è trattenuta dalla prima attesa.
- R: `drain` lascia il lucchetto, e se l'esito è `DRAINED` chiama `due()` una volta (`run.untried()`). Se trova una coppia (`id`, `rev`) non provata riprende il lucchetto, solo se è libero, e rifà `passes()` con gli stessi `tried` e `stopped` e la stessa scadenza. Il ricontrollo si fa una volta sola. La connessione resta aperta fino alla fine di `drain`: ora si chiude dopo il rilascio del lucchetto (il cambio di struttura atteso). Con un'eccezione dentro il lucchetto la connessione si chiude e l'eccezione risale.
- K2: `kick(conn, state, *, now, urgent=False)`. Con `urgent` non guarda il timbro dei 30 s; le altre condizioni restano. Il timbro si scrive comunque a ogni avvio, così i `kick` normali che seguono non ne avviano un altro entro 30 s.
- Docstring del modulo e di `drain` aggiornate: niente più «un solo giro».

### La forma scelta per il valore di ritorno di `_one` (D7)
`_one` dà `(contatore o None, effetto sul gruppo, ferma lo svuotamento)`. L'effetto è una delle costanti di modulo `FAILED`, `HELD`, `REPLACED`, oppure `None`:
- `None`: il gruppo va avanti. Vale per `done`, `skipped` e per l'abbandono di un tipo senza operazione o di un repo che non è di github.com.
- `FAILED`: la voce è fallita, anche quando `_failed` dà `ignored`. Il gruppo resta fermo per tutto lo svuotamento.
- `HELD`: la voce è trattenuta dalla prima attesa. Il gruppo resta fermo per tutto lo svuotamento; la voce **non** si segna provata e non conta come mandata.
- `REPLACED`: la riga è stata sostituita dopo la lettura (l'`abandon` con il `rev` non riesce, nel ramo del tipo senza operazione o del filtro) oppure durante la chiamata (`mark_done` falso). Il gruppo si ferma solo per il giro in corso (`paused`); nel giro dopo la riga nuova ha un `rev` non provato e parte. Conta come mandata, quindi ci sarà un altro giro.

`_failed` dà `(contatore, FAILED, whole)`.

Tre esempi di come si ferma, con le chiamate a `due()`:
- Sotto `force`, una testa fallita con una voce dietro: il giro 1 la prova; nel giro 2 la testa è già provata e la voce dietro è ferma. Il giro non manda niente e finisce `STALLED`: due chiamate, nessun ricontrollo (D6).
- Senza `force`, una `check_first` trattenuta: il giro 1 non manda niente, `STALLED`. Una chiamata.
- Una `rejected` sotto `force` si prova una volta sola per `rev`, perché la coppia resta in `tried`.

## Test (TDD)

Test nuovi:
- `tests/test_ghqueue.py`: `test_replace_keeps_transient`, `test_peek`.
- `tests/test_ghdrain.py`:
  - nella classe nuova `QueueRulesTest`: `test_unknown_kind_held_not_abandoned`, `test_success_clears_only_own_block`, `test_drain_passes_last_error`;
  - nella classe nuova `PassesTest`: `test_passes_until_no_untried`, `test_passes_stop_when_nothing_sent`, `test_replaced_during_call_not_stopped`, `test_replaced_after_send_resent_by_recheck`, `test_recheck_after_unlock`;
  - in `KickTest`: `test_kick_urgent_ignores_stamp`.
- `tests/test_outbound_canaries.py`: `test_submit_forbidden_without_work`, `test_entry_script_is_checked`.

Test esistenti cambiati perché il comportamento cambia per decisione:
- `test_replace_on_pending_resets_attempts_and_restarts`: dopo i guasti `transient` la classe ora resta `"transient"` (F4).
- `test_refilter_before_call`: la voce di tipo `boh` ora resta `pending` con 0 tentativi e senza evento; il conteggio degli abbandoni passa da 2 a 1 (decisione 11).

Strumenti dei test:
- `insert` si sposta da `DrainTest` a `DrainCase`, per usarlo nelle classi nuove.
- `DrainCase.count_due()` sostituisce `ghqueue.due` con un involucro che conta e registra quante voci dà ogni chiamata. Dopo 20 chiamate solleva, così uno svuotamento che non finisce fa fallire il test invece di bloccarlo.
- `bin_sources(root)` in `test_outbound_canaries.py` dà i `*.py` più i file senza estensione che cominciano con un `#!` di Python, e salta `__pycache__`. Ora lo usano le due guardie (`test_submit_callers_are_covered`, `test_only_submit_and_drain_write`) al posto di `rglob("*.py")`. È la «guardia su `bin/tollgate`» della mappa dei file.

### RED
Comando: `PYTHONPATH=bin python3 -B -m unittest tests.test_ghqueue tests.test_ghdrain tests.test_outbound_canaries`
```
ERROR: test_peek (tests.test_ghqueue.EnqueueTest.test_peek)
AttributeError: module 'tollgate_core.ghqueue' has no attribute 'peek'
ERROR: test_kick_urgent_ignores_stamp (tests.test_ghdrain.KickTest.test_kick_urgent_ignores_stamp)
TypeError: kick() got an unexpected keyword argument 'urgent'
ERROR: test_passes_until_no_untried (tests.test_ghdrain.PassesTest.test_passes_until_no_untried)
AttributeError: 'Op' object has no attribute 'uses'
ERROR: test_replaced_after_send_resent_by_recheck (tests.test_ghdrain.PassesTest.test_replaced_after_send_resent_by_recheck)
AttributeError: 'Op' object has no attribute 'uses'
ERROR: test_replaced_during_call_not_stopped (tests.test_ghdrain.PassesTest.test_replaced_during_call_not_stopped)
AttributeError: 'Op' object has no attribute 'uses'
ERROR: test_drain_passes_last_error (tests.test_ghdrain.QueueRulesTest.test_drain_passes_last_error)
TypeError: Op.__init__() takes 4 positional arguments but 5 were given
ERROR: test_success_clears_only_own_block (tests.test_ghdrain.QueueRulesTest.test_success_clears_only_own_block)
AttributeError: 'Op' object has no attribute 'clients'. Did you mean: 'client'?
ERROR: test_submit_forbidden_without_work (tests.test_outbound_canaries.CanaryTest.test_submit_forbidden_without_work)
ValueError: lavoro 1001 inesistente
FAIL: test_replace_keeps_transient (tests.test_ghqueue.EnqueueTest.test_replace_keeps_transient) (error_class='transient')
AssertionError: Tuples differ: ('pending', 2, 0, None, ...) != ('pending', 2, 0, 'transient', ...)
FAIL: test_replace_keeps_transient (tests.test_ghqueue.EnqueueTest.test_replace_keeps_transient)
AssertionError: Tuples differ: ('pending', None) != ('pending', 'transient')
FAIL: test_replace_on_pending_resets_attempts_and_restarts (...)
AssertionError: Tuples differ: (0, None, '2026-11-29T10:05:00.000000Z') != (0, 'transient', '2026-11-29T10:05:00.000000Z')
FAIL: test_refilter_before_call (tests.test_ghdrain.DrainTest.test_refilter_before_call)
AssertionError: Tuples differ: (1, 1, 2) != (1, 1, 1)
FAIL: test_recheck_after_unlock (tests.test_ghdrain.PassesTest.test_recheck_after_unlock)
AssertionError: 1 != 2
FAIL: test_unknown_kind_held_not_abandoned (tests.test_ghdrain.QueueRulesTest.test_unknown_kind_held_not_abandoned)
AssertionError: Lists differ: [1, 2, 3] != [3]
Ran 94 tests in 47.207s
FAILED (failures=6, errors=8)
```
Due test nuovi erano già verdi prima del codice, e lo dico apertamente:
- `test_passes_stop_when_nothing_sent`: il codice di prima faceva un giro solo, quindi si fermava comunque. Il test è una guardia contro una O3 sbagliata. L'ho controllato a mente su due varianti sbagliate. Se i giri continuassero finché `due()` dà voci non provate, senza la regola «nessuna voce mandata»: sotto `force` la voce dietro la testa fallita è sempre non provata, il ciclo non finisce, `count_due` solleva alla 21ª chiamata e il test è rosso. Se il ricontrollo scattasse anche dopo `STALLED`, sotto `force` le chiamate sarebbero 3 invece di al più 2, e il test è rosso.
- `test_entry_script_is_checked`: prova l'helper `bin_sources`, che sta nel file di test stesso. Il cambio vero sono le due guardie che ora lo usano, e su `bin/` di oggi passano.

### GREEN
`PYTHONPATH=bin python3 -B -m unittest tests.test_ghqueue tests.test_ghdrain tests.test_outbound_canaries tests.test_ghops`
```
Ran 143 tests in 74.207s
OK
```
`PYTHONWARNINGS=error::ResourceWarning PYTHONPATH=bin python3.11 -B -m unittest tests.test_ghqueue tests.test_ghdrain tests.test_outbound_canaries tests.test_ghops tests.test_board_cli tests.test_layers tests.test_snapshot`
```
Ran 195 tests in 78.433s
OK
```
Suite completa (`PYTHONWARNINGS=error::ResourceWarning tests/run`, python3.11 e python3): vedi la sezione «Suite» in fondo.

## File cambiati
- `bin/tollgate_core/ghqueue.py`, `bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/ghops.py`
- `tests/test_ghqueue.py`, `tests/test_ghdrain.py`, `tests/test_outbound_canaries.py`

Non ho toccato `runner.py`: il passaggio di `urgent` è del Task 6, e `test_hook_kicks_after_alarm_off` resta verde perché `urgent` ha un valore predefinito.

## Scostamenti dal piano e scelte mie
- `Peek.result` resta anche quando la voce è `pending` dopo una sostituzione. È una scelta mia, motivata sopra: il brief dice solo `Peek(payload, state, updated_at, result)`.
- `Peek.updated_at` è il testo del DB, come `QueueItem.next_at`, non un `datetime`.
- `kick(urgent=True)` scrive comunque il timbro. La decisione 22 dice solo che con `urgent` il timbro non si guarda.
- Una sostituzione dopo la lettura (`REPLACED` senza invio) conta come voce «mandata» per la regola di arresto. Il motivo: la riga ha un `rev` nuovo, non provato, e deve partire nello stesso svuotamento. La decisione 22 dice «non porta a mandare nessuna voce» senza parlare di questo caso.
- Dopo il ricontrollo, i giri ripresi rifanno anche lo scarto delle voci illeggibili e il controllo del blocco attivo, perché nel frattempo un altro processo può averli cambiati. Usano la stessa scadenza del budget di prima: lo svuotamento resta uno solo.
- F5 per `repo_card`: nella parte 1 il tipo non ha ancora un'operazione in `OPS`. Quando il Task 5 la aggiunge le deve dare `uses=("board", "agent")`, come dice la decisione 10.

## Autorevisione
- Completezza rispetto al brief e a `carry.md`: D6, D7, D8, la connessione dopo il rilascio, `mark_failed` senza `rev` invariato e `runner.py` intatto ci sono tutti; i test elencati nello Step 1 ci sono tutti, con i nomi del piano.
- Niente in più: nessun tipo, comando o testo della parte 2 (O1, O2 e notificatore assenti).
- `ghops` resta senza DB, `ghqueue` non importa strati superiori, l'unica SQL che scrive `gh_queue` resta in `ghqueue.py` (`test_layers` e i canarini sono verdi).
- I test lavorano solo con `fakegh`, il token `PROVA-123`, una `HOME` temporanea e `TempState`. Nessun processo staccato: `_spawn` è sostituito, e lo svuotatore con il lucchetto preso gira nel processo del test.

## Dubbi
- La classe `_Run` e la nuova `drain` fanno crescere `ghdrain.py` di circa 90 righe. La struttura resta lineare, ma lo segnalo.
- `test_passes_stop_when_nothing_sent` e `test_entry_script_is_checked` non sono stati rossi prima del codice (spiegato sopra).

## Suite
Comando: `PYTHONWARNINGS=error::ResourceWarning tests/run`, con l'uscita in `suite-task-2.log`.
```
== Python 3.11.16
Ran 4877 tests in 2236.549s
OK (skipped=16)
== Python 3.13.5
Ran 4877 tests in 2213.009s
OK (skipped=14)
exit 0
```
Nessun «unclosed» e nessun `ResourceWarning` nel log (`grep -c` dà 0).

Commit: `9c6a78a tollgate C4b-1: coda con i tipi sconosciuti tenuti, peek, last_error, i giri che finiscono, il ricontrollo e i rinvii F4, F5, F6`
