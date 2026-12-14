# Task 10: ri-revisione del giro 1 (commit `14bed38`, dopo `ea40273`)

Ri-revisore: Fable. Letto il pacchetto `review-ea40273..14bed38.diff` una volta sola. I numeri di riga sono quelli dei file al commit `14bed38`, presi da una copia `git archive 14bed38` in una cartella temporanea mia, poi cancellata. Sulla copia ho lanciato con `python3 -B` solo `tests.test_slicegh`, `tests.test_adopt.AdoptSliceTest` e `tests.test_start.StartSpecTest.test_start_spec_off_skips_dependency_check`: 16 test, `OK`. La suite non l'ho rilanciata.

Il report nomina i test che coprono ogni modifica e riporta RED (7 fallimenti su tutti e due gli interpreti, uno per I1, due per M1, due per M7, uno per M9, uno per M3) e GREEN (197 test, `OK` su `python3.11` e `python3`). Ciò che afferma corrisponde al diff.

### Verdetti sui rilievi

**I1. `adopt` con un errore di GitHub e un'approvazione d'altri non scrive `slice_of:`.** INDIRIZZATO.
- `bin/tollgate_flow/adopt.py:463-469`: nel ramo `except` l'avviso «fette non riconosciute da GitHub: …» resta (`:464`); con `foreign` vero `record_slice_of` a madre nulla gira dentro un suo `try` per `sqlite3.Error`, `db.DbError` e `ValueError` (`:465-469`).
- Test: `tests/test_adopt.py:663` `test_adopt_github_error_is_a_warning` ora si aspetta la chiave nulla per intero; `tests/test_adopt.py:681` copre il caso senza approvazione d'altri, dove la chiave resta assente.

**M1. `_slices` non prende `git.GitError` né `OSError`.** INDIRIZZATO.
- `adopt.py:463`: la tupla ha `git.GitError` e `OSError`. I due sotto-casi di `tests/test_adopt.py:681` (errore di `git.text_at` sulla sola spec) danno avviso ed esito `OK`.

**M2. `planned` legge `meta` con SQL diretto.** INDIRIZZATO.
- La lettura è tolta; resta `if kids:` (`adopt.py:450`) e il rifiuto di un piano già scritto lo dà `record_plan_from_github` con `ValueError`, che diventa l'avviso di `:464`. Il ramo senza sotto-issue è `elif foreign` (`:461`), equivalente a prima.

**M3. `Recognition("not_owner", …)` porta numeri scritti da chi non è il proprietario.** INDIRIZZATO.
- `bin/tollgate_flow/slicegh.py:81`: `Recognition("not_owner", None, None, None)`; il docstring lo dice (`:28`). `tests/test_slicegh.py:64` si aspetta `("not_owner", None, None, None)`. `start` nel ramo `not_owner` usa solo `#{issue}` e `adopt.py:435-437` pure: nessun chiamante leggeva quei numeri.

**M5. Copertura di `start` con la coda spenta.** INDIRIZZATO.
- `tests/test_start.py:912`: tre sotto-casi (senza token; `[board] enabled = false` con il token; repo non di github.com con il token), con le stesse attese: nessuna lettura di `sub_issues`, una sola lettura dell'issue, la nota, `slice_of:` a madre nulla. Verde sulla copia. È copertura, come dice il report: il codice di `start` non cambia.

**M7. `adopt` non avvisa per `not_owner` e `not_listed`.** INDIRIZZATO.
- `adopt.py:435-442`: una riga per stato, con soli interi (`issue`, `rec.k`, `rec.mother`) e testo fisso. `tests/test_adopt.py:705` fissa i due testi, con un titolo canarino che non compare, e la chiave nulla.

**M9. `SubIssue` e `Recognition` mostrano il corpo nel `repr`.** INDIRIZZATO.
- `bin/tollgate_flow/gh.py:70`: `body: str = field(repr=False)`. `Recognition` non ha un campo corpo: i corpi stanno nelle `SubIssue` di `siblings`. `tests/test_slicegh.py:110` prova i due `repr` con un corpo canarino.

M4, M6 e M8: rinviati, non verificati.

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Tre Minor.

- **N1 (Minor). Una fetta riconosciuta perde la madre se `git show` della spec fallisce** (`adopt.py:444`, `:463-466`). Con `rec.status == "slice"` un `GitError` o un `OSError` di `git.text_at` finisce nel ramo `except`: con l'approvazione d'altri la chiave è a madre nulla; con l'approvazione propria o senza `foreign` non c'è nessuna chiave, e una nuova `approve spec` su quel lavoro potrebbe pianificare (la conseguenza di I1, in un caso più stretto). Prima del giro era un rifiuto a lavoro creato, quindi il giro migliora; ma la madre era già nota da GitHub e mancavano solo le dipendenze. `spec_deps(None, k)` tratta già la spec non leggibile: basterebbe prendere i due errori attorno a `text_at` e passare `None`, così la chiave tiene madre, k e n. Il sotto-caso di `tests/test_adopt.py:695-703` oggi fissa la madre nulla. Serve un timeout di `git show` su un oggetto locale: raro, e l'avviso c'è.
- **N2 (Minor). Il ramo «chiave slice_of non scritta» non ha un test** (`adopt.py:468-469`). L'unico test con `record_slice_of` che fallisce (`tests/test_adopt.py:677`) usa un lavoro senza approvazione d'altri, quindi il `try` interno non gira mai sotto test. Nota: con la coda spenta e `foreign` vero un errore di `record_slice_of` (`:431`) dà due avvisi e un secondo tentativo, innocuo.
- **N3 (Minor). Il docstring dice «Negli avvisi solo numeri», ma l'avviso di `:464` porta il testo dell'eccezione** (`adopt.py:423-424`). Con M1 ci entra anche il messaggio di `GitError`, che per un timeout è `git show <sha>:<percorso della spec>: timeout…` (`bin/tollgate_core/git.py:51`): il percorso viene dall'approvazione del ramo, filtrato da `_safe_rel` ma non è un numero. Non è un'esposizione nuova (prima lo stesso testo usciva nel rifiuto) e gli avvisi di M7 sono davvero di soli numeri: va solo ristretta la frase del docstring agli avvisi di `not_owner` e `not_listed`.

### Osservazioni fuori ambito

- Con sotto-issue presenti, `foreign` vero e un errore di `record_plan_from_github` (`adopt.py:455-458`), il ramo `except` scrive `slice_of:` a madre nulla su un lavoro che è una madre (adottata dopo una nuova approvazione fatta da una fetta successiva). È ciò che la decisione su I1 chiede alla lettera; in pratica serve un errore di SQLite fra due scritture, e il `ValueError` del piano già scritto non è raggiungibile per un lavoro appena creato. Da tenere presente se C6 rende raggiungibile quel `ValueError`: un lavoro avrebbe tutte e due le chiavi.
- `SubIssue.author` resta nel `repr` (`gh.py:71`), mentre il docstring dice che corpo e autore non si stampano. M9 chiedeva solo il corpo. Anche `gh.Issue` mostra titolo e corpo nel `repr`: non è toccata dal giro.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Tre Minor nuovi (N1, N2, N3), non bloccanti.
