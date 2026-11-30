# Task 7 — giro di correzione 1

La revisione (`task-7-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Per i Task 8 e 9») ha due rilievi **Important** e otto minori. Per ognuno prima un test che fallisce, poi la correzione. Tocchi solo `bin/tollgate_core/ghqueue.py`, `bin/tollgate_analysis/outbound.py`, `tests/test_ghqueue.py`, `tests/test_outbound.py`.

## Important (da correggere)

**I1. Una voce `replace` abbandonata si riapre da sola a ogni richiesta con lo stesso payload** (`ghqueue.py:230`).
Decisione del controller (ruling, precisa la decisione 12): con il payload **uguale** `_enqueue` dà `kept` in **qualunque** stato, anche `abandoned`; una voce `abandoned` si riapre solo con un payload diverso (`replaced`) o con `retry`. Il test `test_replace_reopens_abandoned_even_with_same_payload` si rovescia; un test mostra che tre cicli di un produttore che ripete un valore rifiutato lasciano la voce `abandoned` senza altre righe né cambi di `rev`.

**I2. `mark_failed` e `abandon` non guardano lo stato della voce, e `abandon` nemmeno il `rev`** (`ghqueue.py:281-308`).
Decisione del controller (ruling): le `UPDATE` di `mark_failed`, `abandon` e `mark_done` valgono solo `AND state = 'pending'`. Su una voce non `pending`: nessuna scrittura; `mark_failed` restituisce `"ignored"` (terzo valore, oltre a `"retry"` e `"abandoned"`); `abandon(conn, id, *, now, rev: int | None = None) -> bool` abbandona solo se la voce è `pending` e, quando `rev` è dato, solo quel `rev`, e dice se l'ha fatto. Test: `mark_failed` e `abandon` su una voce `done` non cambiano niente (e `result()` resta); `abandon` con un `rev` vecchio lascia `pending` il payload nuovo; `mark_done` su una voce già chiusa dà `False`.

## Minori da correggere nello stesso giro (decisione del controller: stessi file, stessa corsa)

- m1. Un test di `item_key` con `%` nel valore; nella docstring: la chiave si calcola solo con `item_key`, non si ricostruisce a mano.
- m2. **Decisione del controller (ruling):** una sostituzione su una voce `pending` azzera `attempts` ed `error_class` **e riparte subito** (`next_at` = ora): vale l'ultimo valore, e non deve aspettare l'attesa maturata dal payload vecchio (fino a 24 ore). Aggiorna `test_replace_on_pending_resets_attempts_keeps_wait` di conseguenza (nome compreso).
- m3. `summary["due"]` resta «le voci che partirebbero adesso», ma si conta senza costruire i `QueueItem` (una funzione interna che dà gli `id`, usata da `due` e da `summary`): un payload guasto in una riga non fa sollevare `summary`. Per `due`: una riga con il payload illeggibile non ferma gli altri gruppi (scegli la forma più semplice, per esempio la voce guasta resta la testa ferma del suo solo gruppo, e dillo nel report). Test.
- m4. Un blocco illeggibile in `meta` (JSON guasto, non oggetto, `until` che non è una data ISO o non è testo, `reason` fuori da `rate_limit`/`auth`/`auth_agent`) dà sempre `DbError` con un messaggio, mai `ValueError`/`TypeError`. Test.
- m5. `active_block(conn, *, now) -> dict | None` pubblica (il blocco attivo, con la regola del `rate_limit` scaduto che non blocca ma resta in `meta` con i suoi `strikes`): la useranno `kick` e `drain`. Test, anche che i `strikes` del blocco scaduto restano.
- m6. `_enqueue` in sostituzione aggiorna anche `work`.
- m7. `QueueCase.put` legge `KINDS[kind].upsert`; un test con due voci nel gruppo del repo (`issue` nullo) con la prima ferma.
- m8. `Kind.fields` non modificabile (`types.MappingProxyType`), con un test.

## Come

Stesse regole di `implementer-rules.md` e delle cautele del brief (mai lo stato vero di tollgate, mai il file vero del token, nessun `gh` vero, mai amend). ATTENZIONE: HEAD è avanti rispetto al tuo commit (c'è il commit di correzione del Task 6 su `ghops.py`): non toccare `ghops.py` né `tests/test_ghops.py`. Test mirati (`python3 -B -m unittest tests.test_ghqueue tests.test_outbound tests.test_db tests.test_events tests.test_docs tests.test_layers tests.test_analysis_isolation`), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-7-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: coda, abbandono che tiene e stato delle voci nei fallimenti (giro 1 di revisione)», con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Aggiungi «Fix round 1» in fondo a `task-7-report.md`. Rispondi solo con Status, commit, una riga sui test, dubbi.
