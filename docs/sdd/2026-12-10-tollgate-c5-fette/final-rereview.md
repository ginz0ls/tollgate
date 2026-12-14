# Ri-revisione dell'ondata di correzioni della revisione finale di C5 (ec12c52..ad90149)

Revisore: Fable, sola lettura. Letti: `cautele.md`, `rereview-rules.md`, `final-review.md`, `minori.md`, `fix-finale-report.md`, il diff `review-ec12c52..ad90149.diff` (una volta), e il contesto fuori dal diff che serviva a giudicare F1, F2 e la riga 26 (`db.tx`, gli aiuti di `slicing`, `pr_target`, `boards._slices`, `slicegh.children`, `start._slice_of`). Letti i log `fix-finale-red.log`, `fix-finale-green.log` e la coda di `suite-task-finale.log`. Nessun test lanciato: nessun dubbio preciso lo chiedeva. Worktree intatto (HEAD ad90149, `git status` vuoto prima di questo file).

## Verdetti sui rilievi

**Riga 2 — la nota «bacheca non aggiornata» non dice il tipo dell'eccezione.** INDIRIZZATO. `bin/tollgate_flow/start.py:84` scrive `type(e).__name__` davanti al testo; `tests/test_start.py` (`test_claim_board_unexpected_error_is_a_note`) attende `bacheca non aggiornata: KeyError: 'scheda'`, rosso prima (`fix-finale-red.log:124`).

**Riga 4 — gli elenchi dei rifiuti della conferma non hanno un quasi-sì.** INDIRIZZATO. `s`, `sii`, `yes` nei tre elenchi: `tests/test_board_cli.py:256`, `:747`, `:866`. Solo test, come chiesto.

**Riga 6 — `_H2` quadratico su una riga `##` con molti spazi.** INDIRIZZATO. `bin/tollgate_analysis/specdoc.py:12` (`^## (.+)$`) e `:33` (`rstrip()` del nome); `_H2` ha un solo uso (`:31`). Il test dei tempi copre gli spazi in mezzo e in fondo (`tests/test_specdoc.py`, rosso prima con 10,4 s, `fix-finale-red.log:67`). Lo scostamento dichiarato (`##` più soli spazi dà `""` invece di `" "`) non tocca nessuna sezione vera.

**Riga 11 — nessun test per la difesa n = 0 di `close_parent`.** INDIRIZZATO. `tests/test_ghops.py:1468` (`test_close_parent_zero_n_needs_one_slice`); la prova di mutazione è nel log (`fix-finale-red.log:162-166`: senza `max(n, 1)` il test fallisce).

**Riga 12 — `parent_close` fuori da `test_malformed_payloads_are_rejected`.** INDIRIZZATO. Due payload (senza `n`, senza `issue`) in `tests/test_ghops.py:765`; il test tiene l'asserzione «nessuna chiamata».

**Riga 16 — `record_plan_from_github` accetta n oltre 3 cifre.** INDIRIZZATO. `bin/tollgate_core/slicing.py:580` rifiuta `n > MAX_SLICES` con `ValueError` prima di ogni scrittura; il test prova il rifiuto di `MAX_SLICES + 1` (nessun piano scritto) e l'accettazione di `MAX_SLICES`. L'unico chiamante (`adopt._slices`) passa n da `slice_line`, già entro il limite.

**Riga 17 — il docstring di `pending_cards` «si danno al giro dopo» non regge.** INDIRIZZATO. `slicing.py:517-520`: le schede trovate non si danno finché il piano guasto resta, e le fette con un lavoro locale dei piani buoni si segnano lo stesso; corrisponde al codice (`:538-545`). Comportamento invariato, come chiesto (riga 18 rinviata).

**Riga 22 — i due casi `not_mother` non asseriscono il testo del ramo.** INDIRIZZATO. `tests/test_l2acts.py:602` e seguenti: una frase attesa per `(None, None, None)` e una per `(5, 2, 3)`.

**Riga 23 — il caso «spento» non è spento.** INDIRIZZATO. `tests/test_l2acts.py:591`: il token si toglie dall'ambiente dentro `mock.patch.dict(os.environ)` (ripristinato all'uscita, nessuna asserzione che stampi l'ambiente), poi coda vuota, nessun piano, nessuna riga «sotto-issue». Rosso prima (`fix-finale-red.log:169`).

**Riga 26 — l'avviso di ripiego parla della fetta 1 anche per una fetta k > 1 con `slice_of:` illeggibile.** INDIRIZZATO. `bin/tollgate_flow/openpr.py:282-287`: con `fallback` e `k` nullo l'avviso è «dati delle fette illeggibili nello stato locale: la PR chiude l'issue #N». Controllato su `pr_target`: `k` è nullo solo nei due rami del meta illeggibile; ogni altro `fallback` ha `k` = 1. L'avviso porta solo il numero dell'issue. Test nuovo `tests/test_openpr.py:1088` e `test_open_pr_advance_error_is_a_warning` aggiornato; spec 6.4 (`:776`) e `docs/uso/bacheche.md:216` dicono l'avviso nuovo.

**Riga 27 — l'avviso del gate «solo per la fetta 1 pronta» non è provato.** INDIRIZZATO. `old_gate` (`tests/test_openpr.py:1051`) usato nel test della fetta k > 1 e in un ripiego, con «nessun `init --update`»; mutazione nel log (`fix-finale-red.log:182-186`: senza `and target.k == 1` fallisce).

**Riga 32 — M4, il caso fetta k > 1 nella guardia del gate.** INDIRIZZATO. `tests/test_gate_github.py:941`: `slice` = (issue del ramo, `parent` 3, k 2), nessuna lettura di `…/parent`, della figlia né dell'issue 3. M3 e M5 senza azione, come da triage.

**Riga 36 — con `GitError`/`OSError` da `git.text_at` una fetta riconosciuta perde la madre.** INDIRIZZATO. `bin/tollgate_flow/adopt.py:445-452`: i due errori si prendono solo attorno a `text_at`, il testo vale `None`, `spec_deps` dà la sola fetta 1, `slice_of:` si scrive con la madre. L'avviso aggiunto ha solo il numero della fetta. Test rovesciato per i due errori (`tests/test_adopt.py`, rossi prima, `fix-finale-red.log:144-151`).

**Riga 38 — il docstring di `_slices` dice «negli avvisi solo numeri».** INDIRIZZATO. `adopt.py:424-427`: solo numeri negli avvisi del riconoscimento; quello di un errore porta il testo dell'eccezione.

**Riga 41 — un `slice_of:`/`slice_plan:` annidato a fondo dà `RecursionError`.** INDIRIZZATO. `bin/tollgate_core/db.py:46` prende `(ValueError, RecursionError)` solo attorno a `json.loads`. `test_deeply_nested_meta_is_unreadable` (lettori senza errore, scrittori con `DbError` e il nome della chiave) e il caso nuovo di `test_snapshot_bad_slice_meta_does_not_break` (etichetta del sotto-test troncata a 20 caratteri); rossi prima con `RecursionError` (`fix-finale-red.log:92-98`).

**Riga 44 — `limiti.md:134` senza «se è l'ultima a essere unita».** INDIRIZZATO. `docs/uso/limiti.md:134`.

**Riga 45 — spec `:2344`, il «lo» ambiguo.** INDIRIZZATO. «il campo lo legge con `evaluate.declared_slice`», spec `:2344`.

**F1 — il piano si riscrive da una lettura fatta fuori dal lucchetto.** INDIRIZZATO. Guardato riga per riga:
- `advance` (`slicing.py:351-376`) usa la riga letta fuori solo per saltare i piani `complete`; `_advance_plan` (`:379-417`) rilegge con `_load_plan` dentro `with tx(conn)` (`:383`), calcola `before`, `mother`, `n` su quella lettura e scrive con la chiave ricavata dal lavoro. Un piano sparito o ormai `complete` esce con 0 dentro la transazione (che si chiude con `COMMIT`, senza scritture).
- `_close_parent` (`:438-471`): la lettura fuori serve solo a scartare i non candidati; sotto il lucchetto rilegge la chiave (`:458`), ricontrolla `close_sent` e la fetta, e payload e riscrittura usano solo il valore riletto. `row["issue"]` e `row["work"]` vengono da `work_items` e non cambiano.
- `pending_cards` (`:538-543`) segna le `owned` con `mark_cards`, che rilegge sotto il lucchetto.
- Lucchetti: `db.tx` si unisce a una transazione già aperta, quindi `_put` e `ghqueue.submit` dentro `_advance_plan` e `_close_parent` non annidano niente (era già così); `pending_cards` chiama `mark_cards` fuori da ogni transazione (`boards.py:888`).
- Errori: un `DbError` della rilettura esce dalla transazione (rollback se è la sua), arriva al `try` di `advance` e sale alla fine come primo errore; in `pending_cards` il `DbError` di `mark_cards` finisce in `broken`. Gli altri errori passano come prima.
- Test: quello chiesto (`test_advance_does_not_overwrite_concurrent_reapproval`: n resta 4, quattro `sub_issue`) più due per `_close_parent` e `pending_cards`; tutti e tre rossi prima (`fix-finale-red.log:4-62`).

**F2 — `start --spec` registra l'n della riga della fetta, `adopt` il massimo.** INDIRIZZATO. `bin/tollgate_flow/slicegh.py:86-88`: `n` è il massimo fra la riga di M e le righe delle sorelle, in `recognize`, quindi per tutti e due i chiamanti (`start.py:443`, `adopt.py`). `children` tiene solo le sotto-issue del proprietario con una riga valida e la madre giusta, quindi `slice_line` lì non è mai `None`, un'issue di un altro autore non può alzare n, e n resta entro `MAX_SLICES`. n può solo crescere: il lato sicuro per la chiusura della madre. I due test chiesti (sorelle 1/3, 2/3, io 3/3, una 4/5: n = 5) sono rossi prima (`fix-finale-red.log:111`, `:131`).

**F4 — spec 6.4: l'avviso del gate vecchio vale solo per la fetta 1.** INDIRIZZATO. Spec `:776`: «Con la fetta 1 `ready` e la versione del gate…»; il test è quello della riga 27.

**F5 — una madre senza piano locale apre la PR con `Closes #N` senza avviso.** INDIRIZZATO. Voce nuova in `docs/uso/limiti.md:137` e la stessa frase nella spec 1.2 (`:125`) con il rinvio a C6. Solo documentazione, come chiesto.

**Dubbio 1 (ruling del controller) — F2 copre solo le sorelle già su GitHub.** INDIRIZZATO. `docs/uso/limiti.md:138` e spec 1.2 (`:125`): la fetta vecchia avviata o adottata prima che una sotto-issue con l'n nuovo sia collegata tiene l'n vecchio e la madre può chiudersi presto; rinvio a C6 in tutti e due i punti. La frase corrisponde al codice (`recognize` guarda solo le sotto-issue elencate sotto la madre). Commit separato ad90149.

## Danni nuovi nel diff della correzione

Nessun Critical, nessun Important.

- **Minor (processo)** — il commit ad90149 (solo `docs/uso/limiti.md` e la spec) è passato da 112 test mirati (`tests.test_docs`, `tests.test_cli`, `tests.test_eval_kit`), non dalla suite intera: `suite-task-finale.log` vale per l'albero di f292bd0. Le cautele di C5 chiedono la suite a ogni commit, anche di soli documenti. Il rischio è basso (due file di testo, i test che li aprono sono verdi); decide il controller se basta.
- **Minor** — `tests/test_adopt.py`: `test_adopt_github_error_without_foreign_approval_records_nothing` ora, nel sotto-caso della spec che non si legge, prova che `slice_of:` **si scrive** con la madre: il nome dice il contrario.
- **Minor** — `slicing.py:361-365`: `advance` decide «salta» dalla riga letta fuori; se quella riga era guasta e nel frattempo è stata riscritta buona, il giro riporta comunque un `DbError` una volta. Nessuna scrittura sbagliata, si sistema al giro dopo.

## Osservazioni fuori ambito

- `start._slice_of` (`bin/tollgate_flow/start.py:430`) chiama `git.text_at` della spec senza prendere `GitError`/`OSError`; il commento del test della riga 36 dice «come `start --spec`». Non era nel triage e il diff non lo tocca.
- `children` tiene una sola sotto-issue per fetta (il numero più basso): l'n di un doppione scartato non entra nel massimo di F2. Caso già scritto in `limiti.md` come doppione.
- Le righe «nessuna azione» e «rinviato» e F3 non sono state toccate (controllato sul diff: `scope.py`, `boards.py`, `outbound`, `gh.py`, `tests/helpers.py` assenti; in `test_ghops.py` solo aggiunte). Nessun file approvato nel diff. I due commit cominciano con `tollgate C5:` e hanno il trailer.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

21 voci su 21 più il dubbio 1: INDIRIZZATO. Danni nuovi: 0 Critical, 0 Important, 3 Minor.
