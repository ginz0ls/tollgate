# Task 4 (C4b-1): ri-revisione del giro di correzione 1 (`6c872be..7ace086`)

Ri-revisore: Fable, in sola lettura. Letti: regole, revisione, brief, report (con il «Fix round 1»), diff della correzione (una volta).

Un test mirato lanciato, su una copia `git archive 7ace086` in `/tmp/tollgate-rev-XXXXXX` (cancellata alla fine): `python3 -B -m unittest tests.test_fakegh.C4bFormsTest` → `Ran 8 tests ... OK`. Dubbio che chiudeva: se il test nuovo di M5 (indice `fields[1]`, `_GqlError` senza `type`) e l'uso di `assignees_add` nel test di I1 reggono davvero. Reggono.

Il report nomina i test che coprono la modifica e ne mostra l'uscita (RED in due passi, GREEN di 162 test, suite `exit 0` su due interpreti). Ciò che afferma torna con il diff.

### Verdetti sui rilievi

**I1. `fieldValues` di `fakegh` non dà mai un nodo `{}` per una scheda-issue** → INDIRIZZATO.
- `tests/fakegh.py:974-979`: con `row is not None` (issue o PR) un `{}` sempre, un secondo se `row.get("assignees")`; per una bozza `row` è `None`, quindi nessuno. Il commento porta le parole chieste («supposto dalla pagina ufficiale, mai visto da GitHub vero»). Docstring di `_field_values` allineata (`:968-972`).
- `tests/test_fakegh.py:694-700`: l'issue ha esattamente un `{}`, la bozza nessuno, dopo `assignees_add` sono due. Più severo di quanto chiesto («almeno uno»). Il RED del report (`0 != 1`) prova che l'asserzione morde.

**M1. Il confronto senza maiuscole di `assigned` non è dichiarato supposto** → INDIRIZZATO. `tests/fakegh.py:938-939`.

**M2. `BoardItems` non applica `hides_private` e non lo dice** → INDIRIZZATO. Docstring di `_g_board_items`, `tests/fakegh.py:1002-1004`.

**M3. `number` in `fieldValues` non è un `Float`** → INDIRIZZATO. `tests/fakegh.py:990` (`float(val)`), `tests/test_fakegh.py:689` (`assertIsInstance(..., float)`). La suite verde del report dice che non rompe niente.

**M4. La forma non nulla di `default_branch_rollup` non è dichiarata supposta** → INDIRIZZATO. `tests/fakegh.py:869`.

**M5. `SetOptions` su un campo che non è a scelta singola cade con `KeyError`** → INDIRIZZATO. `tests/fakegh.py:819-821`: `_GqlError` senza `type`, con il commento «testo supposto, mai visto». Test nuovo `tests/test_fakegh.py:589-597` (HTTP 200, errori presenti, il campo resta senza `options`). `dataType` c'è su ogni campo che il finto crea (`:658`, `:689`) ed è già letto con `[]` altrove (`:601`, `:779`, `:925`): la riga nuova non apre un `KeyError` diverso.

**M6. La docstring di `_field_missing` dice che la sonda di C4b conferma il `type`** → INDIRIZZATO. `tests/fakegh.py:510-512`.

### Danni nuovi nel diff della correzione

Nessuno.

Note senza gravità, da tenere presenti nel Task 5:
- Il controllo nuovo di M5 vale anche per `C4UpdateStatus` (stesso gestore): coerente, e il report lo dichiara.
- Il `{}` del repository sta in seconda posizione, subito dopo `Title`; l'ordine vero su GitHub non è noto. Il lettore del Task 5 non deve contare sulla posizione, solo saltare i nodi senza `field`.
- Il test di M5 guarda `reply.errors` e lo stato 200, non la classe dell'errore: basta per il rilievo.

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
