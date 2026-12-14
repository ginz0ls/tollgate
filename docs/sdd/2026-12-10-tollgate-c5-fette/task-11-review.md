# Task 11 — revisione (commit ea40273, «la fotografia dice da quali fette dipende un lavoro»)

Revisore: Fable. Letti: cautele, regole del revisore, brief, report, log RED e GREEN, pacchetto `review-6369a56..ea40273.diff`, vincoli globali, decisioni (15, 4, 2, 11, 16), interfacce, review focus, copertura, `carry.md` (voci dei Task 11 e 12).

## Aderenza

- ✅ **`work_summary` prende `slice_of` e `depends_on` da `slicing.slice_info`** (`bin/tollgate_core/snapshot.py:91` e le due chiavi in fondo al dizionario). Con `None` valgono `null` e `[]`, come chiede il brief.
- ✅ **Forma della decisione 15.** Madre: `{"mother": N, "k": 1, "n": n, "plan": {"<k>": [j, …]}}` con le dipendenze di tutte le fette, `depends_on` `[]`. Fetta: `{"mother", "k", "n"}` e le sue dipendenze ordinate. Fetta non riconosciuta: tre `null`, `[]`. Fuori dalle fette: `null`, `[]`. I quattro casi sono asseriti con valori esatti in `test_snapshot_slice_fields`.
- ✅ **`v` resta 1** (`SNAPSHOT_VERSION` non toccato; `test_snapshot_version_unchanged` asserisce costante, campo e chiavi di primo livello).
- ✅ **`KEYS` prende i due nomi** e `test_snapshot_shape` asserisce anche `(None, [])`.
- ✅ **`boards.py` non cambia** (lo stat del commit ha solo `snapshot.py` e `tests/test_snapshot.py`); `boards.py:319` riceve due chiavi in più che non usa.
- ✅ **Solo numeri, mai titoli.** Verificato sul codice di `slicing` a ea40273 (rischio nominato: un valore di `meta` che porta testo nella fotografia). `_decode_of` passa da `_check_of` e `_ints`, `_decode_plan` da `_whole`, `_int_map` e `_ints`: `mother`, `k`, `n` sono interi (non booleani) o `null`, le dipendenze elenchi di interi, le chiavi di `plan` numeri di fetta scritti come testo. Prova mirata: `mother` = testo e `deps` = `["titolo"]`, su entrambe le chiavi, danno `None`/`[]`. Il test del canarino verifica che il titolo sia nel payload della coda e non nel JSON della fotografia.
- ✅ **Un `meta` illeggibile non rompe `snapshot` né il giro delle schede**, per le forme che `load_json` riconosce: JSON guasto, forma sbagliata, campi mancanti, versione sconosciuta (test del task), e in più, dalla prova mirata, bytes non UTF-8, numero nudo, `slice_of:` valido con `slice_plan:` guasto. Eccezione nota: il JSON annidato a fondo (vedi Minor 1).
- ✅ **I quattro test del brief ci sono**, con i nomi chiesti. RED per il motivo giusto (`KeyError: 'slice_of'`, `KEYS` diverse), GREEN 25 test senza avvisi. Suite: `suite-task-11.log` ha 5318 test `OK` su 3.11.16 e 3.13.5, `exit 0`, 0 righe con «unclosed», «Traceback» o «Warning».
- ✅ **Commit**: oggetto `tollgate C5:`, riga `Co-Authored-By` di opus, nessun `__pycache__`.
- ✅ **Strati**: `snapshot` importa `slicing` (stesso strato); `slicing` non importa `snapshot` né `boards`. `test_layers` è nella suite verde.
- ✅ **Dubbio 1** (`gestionale.md`): la decisione 15 lo chiede, il file non è tra quelli del Task 11, e il carry c'è (`carry.md:89`, Task 12). Non è un requisito mancante di questo task.
- ⚠️ La corsa «162 test» su `test_snapshot`, `test_boards`, `test_slicing` con python3.11 è dichiarata nel report senza log. La copre la suite verde.

## Punti di forza

- Modifica minima: una riga di lettura e due chiavi, nessun recinto doppio. L'assenza del `try/except` è giusta: `_read_of` e `_read_plan` prendono già `DbError` e `ValueError`, e il test fallirebbe se quel recinto sparisse.
- Il test del `meta` guasto copre entrambe le chiavi e passa dal punto vero delle schede (`boards._values`), non da un sostituto.
- Il piano della madre nel test viene da `plan_slices` vero, non da un JSON scritto a mano: la forma asserita è quella che il produttore scrive davvero.
- Il canarino prova tutti e due i lati: il titolo c'è nella coda e non c'è nella fotografia.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor

1. **`RecursionError` da un `meta` annidato a fondo (dubbio 2)** — `bin/tollgate_core/snapshot.py:91`, origine in `db.load_json` (`db.py:43-46`, prende solo `ValueError`).
   Riprodotto su una copia `git archive ea40273`: `slice_of:` o `slice_plan:` con 200000 parentesi aperte fanno sollevare `RecursionError` sia a `snapshot.build` sia a `boards._values`.
   Resta Minor per due motivi. `meta` lo scrive solo `slicing`, con `json.dumps` di strutture piatte, quindi serve una modifica a mano del DB. E l'esposizione c'era già: lo stesso valore in `gh_block` fa cadere `snapshot.build` allo stesso modo prima di questo commit (provato). Il task non allarga la classe del guasto, aggiunge due chiavi a un limite esistente.
   Correzione, fuori dai file del Task 11: `except (ValueError, RecursionError)` in `db.load_json`, un punto solo per tutti i lettori. Proposta di carry per la revisione finale o per `limiti.md`; non serve una difesa in `snapshot`.
   ⚠️ Non ho verificato se l'hook che lancia il giro delle schede ha un recinto più largo attorno a `boards.py:855`.

2. **Due casi limite non asseriti** — `tests/test_snapshot.py`, `test_snapshot_bad_slice_meta_does_not_break` (riga 310 circa).
   Mancano `slice_of:` guasto con `slice_plan:` valido sullo stesso lavoro (la precedenza dà `None`/`[]`) e un JSON ben formato con testo al posto di un numero (`"mother": "titolo"`), che è il caso che tocca il confine «solo numeri». Li ho provati entrambi: il comportamento è corretto. È copertura in più, non un difetto.

3. **Uso di `boards._values` nel test (dubbio 3)** — `tests/test_snapshot.py:320` circa.
   Accettabile: `tests/test_boards.py` usa già la stessa funzione privata, ed è il punto esatto che chiama `work_summary`. Passare da `boards.refresh` richiederebbe coda e `fakegh` senza provare di più. Nessuna correzione chiesta.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** i requisiti del brief e della decisione 15 sono tutti implementati e provati con valori esatti; il confine «solo numeri» regge anche con `meta` ben formato ma con testo; il solo guasto residuo (`RecursionError`) richiede un DB modificato a mano ed esisteva già per le altre chiavi di `meta`.

## Controlli fuori dal diff (rischio → controllo)

- Testo nella fotografia da un `meta` valido ma non numerico → lettura di `_decode_of`, `_check_of`, `_decode_plan`, `slice_info` a ea40273 e prova mirata.
- Eccezioni diverse da `DbError`/`ValueError` → prova mirata con JSON annidato, bytes, numeri nudi, e confronto con `gh_block`.
- Contratto di `work_summary` cambiato → chiamanti: solo `snapshot.build` e `boards.py:319`.
- Tipo della colonna `meta.value` → `TEXT NOT NULL` (`db.py:55`): un intero diventa testo, un `NULL` non entra.

Copia di prova `/tmp/tollgate-rev-hxY65W` cancellata. Nessun file del worktree toccato oltre a questo report.
