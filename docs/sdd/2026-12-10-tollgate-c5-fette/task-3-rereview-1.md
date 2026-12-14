# Task 3: ri-revisione del giro 1 di correzione (commit cc657e2, pacchetto `review-1b19c87..cc657e2.diff`)

Ri-revisore: Fable. Sola lettura. Test mirati solo su una copia `git archive cc657e2` resa repo (`GIT_CONFIG_GLOBAL=/dev/null`) in `/tmp/tollgate-rev-…`, con `python3 -B`, cancellata alla fine. La suite non è stata rilanciata.

Cosa ho eseguito sulla copia:
- `python3 -B -m unittest tests.test_fakegh`: `Ran 47 tests`, `OK`.
- Il rifiuto del Minor 4 rimesso a mano in `_issue_any` (solo nella copia), poi i due test dichiarati: `FAILED (failures=2)`, con «fakegh: issue 7 sia in issues sia in open_issues». Tolto il rifiuto, i due test tornano `OK`.
- Una sonda di `_outside_fences`, `_CLOSING_REF` e `_CLOSES_LINE` su undici corpi di prova.
- Lunghezza delle righe dei tre file: oltre 120 solo `tests/fakegh.py:681` e `:877`, che c'erano già (erano `:678` e `:874`).

### Verdetti sui rilievi

1. **[Minor 1: `merge_pr_closing` chiude meno del vero; serve un `ValueError` con più di un riferimento di chiusura fuori dai recinti]** INDIRIZZATO.
   - `tests/helpers.py:121-136`: `_CLOSING_REF` copre `close[sd]`, `fix(e[sd])`, `resolve[sd]`, anche a metà riga; `_outside_fences` toglie i recinti ``` e ~~~.
   - `tests/helpers.py:155-157`: il `ValueError` arriva prima di ogni scrittura.
   - D13 resta: `tests/helpers.py:162` cerca la prima riga `Closes`, ora solo fuori dai recinti.
   - Test: `test_merge_refuses_ambiguous_or_baseless_pr` (`tests/test_fakegh.py:935-954`), quattro corpi ambigui con i dati invariati. Il RED riportato («ValueError not raised») è coerente con il diff.
   - Restano due buchi piccoli, vedi «Danni nuovi» 1 e «Osservazioni fuori ambito» 1.
2. **[Minor 2: il commento di `STATE_REASONS` cita una fonte non registrata]** INDIRIZZATO. `tests/fakegh.py:456-457`: `completed` e `not_planned` dalla pagina ufficiale, `duplicate` e `reopened` «supposti».
3. **[Minor 3: guasti ignorati in silenzio sulla lista del flusso]** INDIRIZZATO.
   - Docstring del modulo, `tests/fakegh.py:122-123`: «i suoi guasti sono `api_status` e `network_down`».
   - Docstring di `_flow_sub_issues`, `tests/fakegh.py:1495-1497`: dice anche perché gli altri tre sono ignorati (`argv[-1]` è il filtro).
4. **[Minor 4: un'issue presente in tutti e due i depositi diverge]** INDIRIZZATO, con il ripiego permesso.
   - Le due rotture dichiarate sono vere: riprodotte sulla copia, tutte e due con l'errore riportato.
   - Docstring del modulo, `tests/fakegh.py:113-114`: un numero sta in un solo deposito, le letture prendono `issues`, le `PATCH` cambiano `open_issues`, la madre di un test delle fette sta in `open_issues`.
   - Docstring di `_stores`, `tests/fakegh.py:1165-1169`: dice la stessa cosa e perché non si rifiuta.
   - Basta a evitare la trappola: chi scrive i Task 4, 7 e 8 trova la regola nel punto in cui legge le forme di C5, con l'indicazione pratica su dove mettere la madre.
   - `test_flow_reads_queue_created_issue` (`tests/test_fakegh.py:887-890`) non mette più lo stesso numero nei due depositi.
5. **[Minor 5: asserzione debole in `test_parent_of_plain_issue_is_404`]** INDIRIZZATO. `tests/test_fakegh.py:774-776`: controlla «chiamata non prevista»; «come gh» è tolto.
6. **[Minor 6: tre rami severi senza test]** INDIRIZZATO.
   - PR senza `baseRefName`: `tests/test_fakegh.py:949-954`, con PR e issue invariate. Il corpo ha un solo `Closes`, quindi il `ValueError` viene proprio dalla base.
   - Madre solo in `issues`: `test_flow_sub_issues_refuse_mother_only_in_issues`, `tests/test_fakegh.py:870-875`, con il testo dell'errore.
   - Madre assente dai dati: `test_parent_missing_mother_fails`, `tests/test_fakegh.py:877-883`, uscita 1, messaggio, nessuna riga di stato.
7. **[Minor 7: `FAKEGH_DEFAULT_BRANCH` ripete `DEFAULT_REPOSITORY["default_branch"]`]** INDIRIZZATO. `PageTest.test_default_branch_matches_helpers`, `tests/test_fakegh.py:975-977`.

### Danni nuovi nel diff della correzione

1. **Minor, `tests/helpers.py:122`: `_CLOSING_REF` conta solo la forma `#N`.** GitHub chiude anche con `Closes proprietario/repo#N` e con l'URL dell'issue. Provato: «Closes #7» più «Closes o/r#8», e «Closes #7» più l'URL di un'altra issue, contano 1 e non sollevano. È lo stesso difetto del Minor 1 in una forma più rara; `prbody` oggi non scrive queste forme. Correzione: allargare il riferimento a `(?:[\w.-]+/[\w.-]+)?#\d+` e all'URL, oppure dirlo nel docstring.
2. **Minor, `tests/helpers.py:123`: `_FENCE` accetta un recinto con qualunque rientro.** In Markdown un recinto ha al più tre spazi; con quattro è testo rientrato e le righe dopo sono fuori. Provato: «Closes #7», poi una riga con quattro spazi e tre accenti, poi «fixes #8» conta 1. Qui l'aiuto è più gentile del vero, ma solo su un corpo che nessuno scrive. Correzione: `^ {0,3}(```|~~~)`.
3. **Minor, solo nel report: il GREEN dichiara `Ran 48 tests`, la copia di cc657e2 ne ha 47.** Il 48 è il conteggio di prima di togliere il test del rifiuto. Il resto torna: «49» sono i 47 più i due test, e la suite passa da 5165 a 5169. Nessun effetto sul codice.

Nessun danno Critical o Important. Nessun token, nome utente o host nel diff. Nessuna riga nuova oltre 120 caratteri.

Due severità in più, non danni: il `ValueError` scatta anche per una PR verso un ramo non predefinito (GitHub lì non chiude niente) e per un riferimento dentro il codice in linea (provato: «vedi `fixes #8`» conta). Sono rifiuti visibili, mai una chiusura in meno.

### Osservazioni fuori ambito

1. **Un solo riferimento che non è una riga `Closes` resta `None` in silenzio.** Provato: «Fixes #8» da solo e «Vedi, closes #7» contano 1, non sollevano e non chiudono, mentre GitHub chiuderebbe. La revisione lo aveva notato, ma la correzione decisa dal controller riguarda solo «più di un riferimento», quindi non è un rilievo aperto. Chiusura possibile, se la si vuole: `ValueError` anche quando c'è un riferimento ma nessuna riga `Closes`.
2. `bin/tollgate_analysis/prref.py:7` ha già un'espressione per le parole chiave di chiusura (`_CLOSES`). L'aiuto ne scrive una seconda, un po' più larga (accetta l'a capo tra la parola e `#N`, e una parola dopo un trattino). Le differenze vanno tutte verso il rifiuto.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
