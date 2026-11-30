# Task 7: ri-revisione del giro di correzione 1 (commit `293e133`, pacchetto `review-c39e542..293e133.diff`)

Metodo: regole, revisione, richiesta di correzione, «Fix round 1» del report e diff letti una volta. Il report nomina i test di ogni punto e ne riporta l'esito (RED 14 fallimenti e 6 errori, GREEN 115 test, suite 4778 `OK` su 3.11 e 3.13, `exit 0`): la suite non è stata rilanciata. Una prova mirata su una copia `git archive 293e133` in `/tmp/tollgate-rev-*` (repo a sé, `GIT_CONFIG_GLOBAL=/dev/null`, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, `PYTHONWARNINGS=error::ResourceWarning`, cartella cancellata): i sette casi del dispatch più i casi limite citati sotto come «provato»; sulla copia `tests.test_ghqueue tests.test_outbound` danno `Ran 40 tests … OK`. Righe riferite a `293e133`.

## Verdetti sui rilievi

**I1. Una voce `replace` abbandonata si riapre da sola con lo stesso payload.** INDIRIZZATO.
`bin/tollgate_core/ghqueue.py:89`: `kept` con il payload uguale in qualunque stato. Provato: tre cicli di un produttore che ripete un valore rifiutato → primo ciclo `['retry','retry','abandoned']` poi `kept`; secondo e terzo ciclo `due` vuoto anche con `force`, `kept`; la voce resta `abandoned`, `rev` 1, `attempts` 3, una sola riga. Un payload diverso dà `replaced` (`rev` 2, `pending`); `retry` con l'`id` e con `None` la riapre (1 voce, `attempts` 0, `next_at` = ora). Test: `tests/test_ghqueue.py:121` `test_abandoned_stays_with_same_payload`.

**I2. `mark_failed` e `abandon` non guardano lo stato, `abandon` nemmeno il `rev`.** INDIRIZZATO.
`ghqueue.py:152-153` (`mark_failed` dà `"ignored"` prima di ogni scrittura; lettura e scrittura stanno nella stessa `BEGIN IMMEDIATE` di `db.tx`, quindi vale quanto una condizione nella `UPDATE`); `ghqueue.py:169-178` (`abandon(conn, ident, *, now, rev=None) -> bool`, `WHERE id = ? AND state = 'pending' AND (? IS NULL OR rev = ?)`); `mark_done` aveva già la condizione (`:141`). Provato su una voce `done` (dopo 7 fallimenti) e su una `abandoned`: `mark_failed` contato e con `count=False` → `ignored`, `abandon` con e senza `rev` → `False`, `mark_done` → `False`, riga identica a prima, `result()` invariato, `retry` 0. `abandon` con il `rev` letto prima di una sostituzione → `False`, la voce resta `pending` con `rev` 2 e il payload nuovo. Un `id` inesistente dà ancora `ValueError`. Test: `test_ghqueue.py:285` e `:275`.

**m1. Test di `item_key` con `%`; docstring.** INDIRIZZATO. `test_ghqueue.py:62`; docstring del modulo (`ghqueue.py:12`: «La chiave si calcola solo con `item_key`, mai a mano»).

**m2. La sostituzione su `pending` azzera i tentativi e riparte subito.** INDIRIZZATO. `ghqueue.py:92-94`: `attempts = 0`, `error_class = NULL`, `next_at` = ora, per ogni stato. Provato: dopo 7 `transient` (`next_at` a +24 ore) la sostituzione cinque minuti dopo porta `next_at` all'ora della richiesta, `rev` 2, e `due` dà la voce. Lo stesso payload su una voce `pending` in attesa resta `kept` e non tocca l'attesa. Test: `test_ghqueue.py:146`.

**m3. `due` di `summary` senza costruire le voci; un payload guasto non ferma tutto.** INDIRIZZATO. `ghqueue.py:98-117` (`_due_rows`), `:120-125`, `:266`. Provato con sei voci in quattro gruppi e la testa di due gruppi guasta (`{guasto`, `[]`, `5`, byte non UTF-8): `due` e `due(force=True)` danno solo i gruppi sani, `summary` (anche da `ReadDb`) non solleva e dà `pending` 6, `due` 2. Forma scelta e dichiarata nel report: la voce guasta è la testa ferma del suo gruppo. Test: `test_ghqueue.py:384`. Due angoli nei «Danni nuovi» (Minor 2 e 3).

**m4. Blocco illeggibile come `DbError`.** INDIRIZZATO. `ghqueue.py:199-219`. Provato con 21 forme guaste (JSON guasto, non oggetto, stringa vuota, byte non UTF-8, `until` testo non data, data in un altro formato, numero, lista, oggetto, `rate_limit` senza `until`, `reason` assente, sconosciuto, lista, oggetto, `strikes` testo, assente, `bool`, decimale, infinito): `block`, `active_block` e `summary(token="present")` danno sempre `DbError`, mai `ValueError`/`TypeError`; `summary` con il token assente non legge il blocco e risponde (D23). Test: `test_ghqueue.py:437`. `set_block("rate_limit", until=None)` ora dà `ValueError` (`ghqueue.py:226-227`): coerente, e nessun chiamante esiste ancora.

**m5. `active_block` pubblica.** INDIRIZZATO. `ghqueue.py:238-247`, firma `active_block(conn, *, now) -> dict | None`; `summary` la usa (`:262`). Provato da `ReadDb`: prima di `until` dà il blocco; a `until` esatto e tre giorni dopo dà `None`, `block()` rende ancora `{"reason": "rate_limit", "until": …, "strikes": 3}` e `summary` torna `on` con `reason` e `until` nulli. Test: `test_ghqueue.py:425`.

**m6. La sostituzione aggiorna `work`.** INDIRIZZATO. `ghqueue.py:93` (`work = ?`); test `test_ghqueue.py:138`.

**m7. `QueueCase.put` legge `KINDS[kind].upsert`; test del gruppo del repo.** INDIRIZZATO. `test_ghqueue.py:27`; `test_repo_group_blocks_behind_failure` (`:376`). Anche i due test che la revisione diceva mancanti ci sono: seconda chiusura con `mark_done` → `False` (`:285`), `rate_limit` scaduto con i suoi `strikes` (`:425`).

**m8. `Kind.fields` non modificabile.** INDIRIZZATO. `bin/tollgate_analysis/outbound.py:22-28` (`MappingProxyType` in `__post_init__`, anche per un `Kind` costruito a mano); test `tests/test_outbound.py:51`. Provato: `KINDS["project"].fields == {"title": "title"}` resta vero. Un angolo nel Minor 1 sotto.

## Danni nuovi nel diff della correzione

Critical: nessuno. Important: nessuno.

Controlli chiesti dal dispatch, tutti senza danno: una sostituzione non si perde (`rev + 1` a ogni `replaced`, `mark_done` e `abandon` con il `rev` vecchio non chiudono); l'ordine dei gruppi è lo stesso (`_due_rows` è il ciclo di prima, per `id`); `retry` riapre ancora una voce abbandonata (non toccata dal diff, provato); `summary` è solo `SELECT` (provato da `ReadDb`, che rifiuta le scritture); la forma di `summary` è quella della decisione 21, sette chiavi; nessuna firma di `interfacce.md` cambia (`submit`, `result`, `summary`, `Kind(fields, required, key_fields, upsert)` restano; `abandon` guadagna solo un parametro opzionale e un valore di ritorno).

**Minor 1. `outbound.py:28` — un `Kind` non si può più copiare in profondità né serializzare con `pickle`.** Provato: `copy.deepcopy(KINDS["project"])` dà `TypeError: cannot pickle 'mappingproxy' object` (`copy.copy` passa). Oggi nessuno lo fa (in `bin/` `deepcopy` c'è solo in `config.py`, su altro). Nota per C4b e C5: `KINDS` non si copia con `deepcopy`.

**Minor 2. `ghqueue.py:110-115` — la voce con il payload guasto ferma il suo gruppo in silenzio e per sempre.** `due` non la dà mai, quindi lo svuotatore non la vede, non la fa fallire e non la abbandona; `summary` la conta tra le `pending` ma non dice che è guasta; `board retry` tocca solo le voci abbandonate. Si esce solo con `abandon(id)` (provato: dopo l'abbandono il resto del gruppo parte) o, per i tipi `replace`, con una nuova richiesta (un payload valido è sempre «diverso»: `replaced`). È la forma indicata dal controller ed è meglio di prima (un `DbError` fermava tutti i gruppi e la fotografia); resta da decidere nel Task 9 chi se ne accorge.

**Minor 3. `ghqueue.py:111` — un payload vuoto (`''`) non è riconosciuto come guasto.** `db.load_json` legge la stringa vuota come `{}`: la voce parte con un payload vuoto (provato). `_enqueue` scrive sempre un JSON, quindi succede solo con una riga toccata a mano; la fermerà l'operazione, che non trova i campi.

**Minor 4. `ghqueue.py:209` — `strikes` negativo passa i controlli di `block`** (provato con `-3`). Lo scrive solo `set_block`, che non lo controlla nemmeno: se il Task 9 calcola `2 ** (strikes - 1)` conviene un `max(strikes, 1)`.

## Osservazioni fuori ambito

- Decisione di m2 (del controller, non un difetto del diff): un produttore che alterna due valori a ogni hook ottiene una chiamata a ogni sostituzione e non accumula mai tentativi, quindi con due valori rifiutati la voce non viene mai abbandonata. È il costo di «vale l'ultimo valore»: una riga tra i costi della decisione 12.
- `decisions.md` 12 dice ancora «con il payload uguale a quello di una voce `pending` o `done` dà `kept`» e non dice che la sostituzione su `pending` riparte subito; la decisione 21 non dice che `due` sono «le voci che partirebbero adesso». Le righe del controller (I1, m2, m3) sono da riportare lì e in `interfacce.md` (`item_key`).
- `mark_failed` su una voce non `pending` dà `ignored` prima di guardare la classe: lì una classe fuori elenco non dà `IntegrityError` (provato; lo dichiara il report). Senza conseguenze.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

## Per i Task 8 e 9

Sostituisce, dove li contraddice, i punti della stessa sezione di `task-7-review.md`; gli altri restano validi.

**Task 8 (`submit`, filtro)**
- `_enqueue` dà `kept` con il payload uguale in **qualunque** stato: `kept` non vuol dire «in attesa o fatta». Una voce `replace` abbandonata (da tre `rejected`, o da `abandon` perché non passava più il filtro) resta abbandonata finché il produttore manda lo stesso valore; la riaprono solo un valore diverso o `board retry`. Se `SubmitResult` o l'evento `sync` devono distinguere il caso, `submit` deve leggere lo stato da sé.
- Una sostituzione su una voce `pending` riparte subito (`next_at` = ora, `attempts` 0, classe azzerata) e aggiorna `work` con quello della richiesta nuova (anche a `None`): `submit` passi sempre il `work` giusto, non solo alla prima richiesta.
- `Kind.fields` è un `MappingProxyType`: si legge come un dizionario (`in`, `.items()`, `==` con un `dict`), non si modifica e non passa da `copy.deepcopy`, `pickle`, `json.dumps` (serve `dict(kind.fields)`). C4b e C5 aggiungono tipi a `KINDS` con `_kind(...)`, non cambiando i campi di un tipo esistente.
- Restano: la chiave solo con `item_key` sul payload dopo `normalize`; `_enqueue` non valida niente; `int` del filtro rifiuta `bool` e stringhe numeriche; `_enqueue` si unisce a una transazione aperta.

**Task 9 (svuotatore, comandi `board`)**
- `mark_failed` ha tre esiti: `"retry"`, `"abandoned"`, `"ignored"` (voce non più `pending`: nessuna scrittura, quindi nessun evento `sync`). Non conosce il `rev`: dopo una sostituzione conta un tentativo sul payload nuovo (60 s di attesa), non può abbandonarlo.
- `abandon(conn, id, *, now, rev=None) -> bool`: passare sempre `rev=item.rev` del `QueueItem` letto e registrare il `sync` `abandoned` solo con `True`; `False` vuol dire «sostituita o già chiusa: ripassa».
- `mark_done` → `False` anche per una voce già chiusa o abbandonata, non solo per un `rev` vecchio.
- `active_block(conn, *, now) -> dict | None` è pubblica: è il blocco che ferma adesso (`auth`, `auth_agent` sempre; `rate_limit` fino a `until`, a `until` esatto non blocca più). Per gli `strikes` di un `rate_limit` scaduto si legge `block()`, che lo rende finché un successo non chiama `clear_block`. Sotto `force` con un blocco `auth`/`auth_agent` la decisione di provare lo stesso è di `drain`: `active_block` non conosce `force`.
- `set_block("rate_limit", until=None, …)` dà `ValueError`: un `rate_limit` ha sempre la scadenza. `strikes` non è controllato sul segno: scrivere sempre un intero ≥ 1 per `rate_limit`.
- `block`, `active_block` e `summary` (con il token presente) danno `DbError` per un blocco illeggibile, mai `ValueError`/`TypeError`; `due` e `summary` non sollevano più per un payload guasto. `kick` «non solleva mai» deve catturare `DbError` (e gli errori di SQLite). `summary` solleva ancora `ValueError` per uno stato del token sconosciuto.
- Una voce con il payload illeggibile è la testa ferma del suo gruppo: `due` non la dà (nemmeno con `force`), `summary["pending"]` la conta, `summary["due"]` no, e niente la sblocca da sola. Il Task 9 decida chi la segnala (per esempio `board status`, quando `pending > 0` e `due == 0` senza attese) e come si toglie (`abandon` con l'`id`; `board retry` vale solo per le abbandonate).
- `summary["due"]` sono le voci che partirebbero adesso, cioè `len(due(conn, now=now))`: `kick` può fidarsi di quel numero per decidere se avviare lo svuotamento.
- Restano: `due` dà anche le voci dietro una testa scaduta (dopo un fallimento della testa `drain` salta il resto del gruppo); il «primo `retry`» non si riconosce da `attempts == 1` (ora una sostituzione azzera anche l'attesa); `mark_done` non tocca `attempts`; il `ref_key` di una bozza si calcola con `item_key`; una voce `done` sostituita torna `pending` con il suo `id` vecchio.
