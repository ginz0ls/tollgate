# Task 5: il produttore delle fette — ri-revisione del giro 1

Correzione: commit `7696c83` su `94f31f9`, ramo `c5-fette`. File: `bin/tollgate_core/slicing.py`, `tests/test_slicing.py`. `boards.py` non è nel diff.

Verifiche fatte su una copia `git archive 7696c83` resa repo in `/tmp/tollgate-rev-…` (cancellata alla fine), con `python3 -B`:
- `tests.test_slicing tests.test_outbound_canaries tests.test_layers`: 70 test, OK (come il report).
- Sei sonde mirate, citate sotto come S1…S6. La suite completa non è stata rilanciata.

I numeri di riga sono quelli dei file al commit `7696c83`.

## Verdetti sui rilievi

**Important 1 — un valore con cifre non ASCII o lunghissime fa sollevare `ValueError` a chi legge soltanto.** INDIRIZZATO.
- Forma stretta: `_slice_number` (`slicing.py:92-98`) chiede `isascii()`, `isdecimal()`, al più 3 cifre e valore ≥ 1, prima di `int()`. La usano `_int_map` (`:101-111`, per `deps` e `issues`) e le due parti delle coppie di `blocked` (`:137-140`).
- Una chiave fuori forma è un `DbError` con il nome della chiave (`_bad(key, …)`).
- `_read_plan` (`:187`) e `_read_of` (`:215`) catturano `(DbError, ValueError)`.
- Test: `test_odd_keys_are_unreadable` (`test_slicing.py:525`), sei casi, sui tre lettori (`pr_target`, `slice_info`, `first_issue`) e su due scrittori (`advance`, `pending_cards`).
- Nota sul requisito «due test»: il metodo è uno solo, non un caso in ciascuno dei due test esistenti. Copre però tutte e due le metà (chi legge e chi scrive). Gli scrittori che il test non esercita li ho provati io: sonda S1, `plan_slices` e `mark_cards` danno `DbError` con il nome della chiave per `²`, per la coppia da 5000 cifre e per `"0"`. Il difetto non esiste più.

**Important 2 — `queue_on` è la copia di `boards.board_on`, senza un test che le leghi.** INDIRIZZATO.
- `test_queue_on_matches_board_on` (`test_slicing.py:118-137`): tre stati del token × `enabled` vero e falso × cinque repo (github.com, `foreign`, remoto locale, altro host, slug incompleto), più il controllo positivo.
- `boards.py` non è toccato, come deciso. La riga per il Task 6 (`board_on` che chiama `queue_on`) resta in carico al controller.

**Minor 3 — un piano illeggibile ferma gli altri piani dello stesso repo.** INDIRIZZATO, con un residuo (vedi danno nuovo 2).
- `advance` (`:358-364`, `:402-403`) e `pending_cards` (`:453-459`, `:473-474`) saltano il piano guasto, finiscono gli altri e sollevano alla fine il primo `DbError`.
- Test `test_bad_plan_does_not_stop_the_others` (`test_slicing.py:455`): il piano guasto è il più vecchio, quello dopo si collega (3 `sub_issue`).

**Minor 4 — «annulla tutto» vale solo se la transazione la apre `plan_slices`.** INDIRIZZATO.
- Docstring (`:271-272`) e rifiuto con `ValueError` quando `conn.in_transaction` (`:273-274`). La connessione è in autocommit (`db.py:313`, `isolation_level=None`), quindi il controllo è affidabile.
- Test `test_plan_refuses_open_transaction` (`test_slicing.py:235`).

**Minor 5 — `PlanResult.fallback` elenca fette senza voce.** INDIRIZZATO.
- `shown` esclude le k in `failed` (`:328-329`).
- Test `test_fallback_title_also_rejected` (`test_slicing.py:246`): `queued` con 0 voci, `fallback` vuoto, coda vuota, nel piano `failed` = `fallback` = [1, 2].

**Minor 6 — `record_slice_of` accetta la madre nota con `n` nullo.** INDIRIZZATO.
- `_check_of` (`:224-225`). Vale anche in lettura: sonda S5, uno `slice_of:` con madre nota e `n` nullo dà `fallback` con i `None` per `pr_target`, `None` per `slice_info`, `DbError` per `record_slice_of`.
- Caso in più in `test_record_slice_of` (`test_slicing.py:611`).

**Minor 8 — `record_plan_from_github` sovrascrive un piano già presente.** INDIRIZZATO.
- Controllo e scrittura nella stessa transazione, `ValueError` se il piano c'è (`:519-523`).
- Casi in `test_record_plan_from_github` (`test_slicing.py:645-650`): il piano resta identico.

**Minor 7** — accettato dal controller (va in `limiti.md` al Task 12): non verificato.

### Chiamanti dei rifiuti nuovi (Minor 4 e Minor 8)

`git grep` su `7696c83`, fuori da `slicing.py` e `tests/test_slicing.py`: l'unico chiamante è `tests/test_outbound_canaries.py:564` (`plan_slices`) e `:586` (`advance`), fuori da ogni transazione, verde nella corsa mirata. Nessun chiamante in `bin/`, `skills/`, `hooks/`: `record_plan_from_github`, `record_slice_of`, `pending_cards` e `mark_cards` non hanno ancora chiamanti nel ramo. Nessun chiamante si rompe.

Sonda S6: `record_plan_from_github` dentro un `db.tx` del chiamante funziona (si unisce alla transazione).

## Danni nuovi nel diff della correzione

**1. Minor — `record_plan_from_github` può scrivere un piano che il modulo stesso non sa più leggere, e che non si può rifare.** `slicing.py:92-98` insieme a `:510-513` e `:519-523`.
La lettura ora rifiuta una chiave con più di 3 cifre. La scrittura da GitHub invece accetta qualunque `n` intero positivo e qualunque k ≤ n. Sonda S2: `record_plan_from_github(n=1000, issues={1000: 5})` riesce; subito dopo `pr_target` dà `fallback` con i `None`, e `advance`, `pending_cards`, `plan_slices` danno `DbError`. Un secondo `record_plan_from_github` è rifiutato dal controllo del Minor 8, quindi il piano resta guasto finché non si corregge `meta` a mano. Prima della correzione lo stesso piano si leggeva.
Serve una riga `tollgate: fetta k/n` con n oltre 999 nel corpo di una sotto-issue (testo di GitHub, non fidato): il caso è raro, ma l'effetto è permanente.
Correzione proposta: `record_plan_from_github` rifiuta `n` oltre `specdoc.MAX_SLICES` (100, già importabile: `slicing` importa da `specdoc`), con un caso in `test_record_plan_from_github`. In alternativa il limite lo mette il Task 10 quando legge le righe da GitHub, e va scritto in `carry.md`.

**2. Minor — in `pending_cards` le schede dei piani buoni non escono mai finché c'è un piano guasto.** `slicing.py:453-475`.
La funzione va avanti sugli altri piani, ma alla fine solleva e l'elenco trovato si perde. Sonda S4: con un piano guasto e uno buono con le fette 2 e 3 collegate, due chiamate di fila danno `DbError` e `cards` del piano buono resta vuoto. Il docstring dice «le schede trovate si danno al giro dopo», ma al giro dopo l'errore torna uguale. Per `pending_cards` l'effetto pratico del Minor 3 resta quindi lo stesso di prima, tranne il passo D11 (che scrive). Il requisito del controller («vanno avanti e sollevano alla fine») è rispettato alla lettera; per `advance` il rimedio è pieno.
Correzione possibile: nessuna in questo task, se il Task 6 lo sa. `boards.refresh` cattura l'errore e le schede delle fette di quel repo restano ferme finché il piano guasto non si sistema: va in `carry.md` o in `limiti.md`. L'alternativa è cambiare la firma (restituire l'elenco insieme all'errore), ma è una decisione del controller.

Nessun danno Critical o Important.

## Osservazioni fuori ambito

- Il rifiuto del Minor 4 viene prima di `queue_on` (`:273` contro `:276`). Sonda S3: dentro una transazione `plan_slices` dà `ValueError` anche con la coda spenta, dove altrimenti darebbe `off`. Non è un difetto (è un errore del chiamante e scatta subito), ma per il Task 6 vuol dire che una chiamata sbagliata da `approve spec` romperebbe l'approvazione anche a chi ha le bacheche spente: il test del Task 6 deve coprire la chiamata con la coda spenta.
- Due chiavi che valgono lo stesso numero (`"01"` e `"1"`) si leggono senza errore e la seconda vince (sonda S1). Era così anche prima della correzione; `_encode_plan` non scrive mai `"01"`.
- Il report dice che la suite completa non è stata rilanciata dopo la correzione: lo decide il controller.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Due danni nuovi Minor: il piano da GitHub con n oltre 999 (illeggibile e non rifacibile) e le schede che `pending_cards` non restituisce mai finché c'è un piano guasto.
