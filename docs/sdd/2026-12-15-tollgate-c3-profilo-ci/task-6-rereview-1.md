# Task 6: ri-revisione del giro di correzione 1 (Fable, sola lettura)

Pacchetto: `review-3a66303..9c55d96.diff` (un commit, `9c55d96`, tre file: `docs/profili/ci.md`, `docs/profili/verifiche/ci-fonti.md`, `tests/test_rules_ci.py`). Letti: regole della ri-revisione, cautele, `task-6-review.md`, le sezioni «Task 6, giro 1» di `task-5-pagina-report.md` (Fable) e «Giro 1» di `task-6-report.md` (opus).

La suite non è stata rilanciata: `suite-task-6-giro1.log` ha `Ran 5456 tests`, `OK` per python3.11 e per python3, `exit 0`. Controlli fuori dal diff, ognuno per un dubbio preciso:

- La frase nuova di I2 contro `bin/tollgate_analysis/bash.py:1303-1310` (`_GH_WRITE`, `_GH_WRITE_ANY`) e `:1365-1386` (`_gh_write`), letti nel worktree senza toccarlo.
- Le due regex nuove (`_SAME_SENTENCE`, `NOT_A_READ`) provate su frasi di esempio con `python3 -B` e il solo modulo `re`: nessun file del repo, nessuna copia, nessuna rete.
- Le righe `Co-Authored-By` del commit: Opus 5.5 e Fable 5.2, presenti.

I due report nominano i test (`tests.test_rules_ci`, `tests.test_docs`, 64 test, `OK (skipped=4)`) e ne riportano l'esito; il report di opus dà la prova del rosso per la regex di I1 e per `NOT_A_READ` sulla pagina di `3a66303`. Ciò che affermano corrisponde al diff.

## Verdetti sui rilievi

**I1. La pagina approvata diceva ancora «Finché non approvi, `init` non propone il profilo», e il test non lo vedeva.** INDIRIZZATO.
- `docs/profili/ci.md:154`: le due frasi sono uscite; ora «Ora che le regole sono approvate, la stessa PR porta anche la proposta del blocco `ci`, se il progetto ha file di CI.» Non contraddice più la riga 3 («Le regole sono approvate e il profilo si può accendere»).
- `tests/test_rules_ci.py:850`: la regex è `[Ff]inché non (le )?approvi|[Dd]opo che avrai approvato`; la frase di prima, che comincia con la maiuscola, ora farebbe fallire `test_approved_page_has_no_pending_sections`.

**I2. La frase q1 prometteva più di `bash.py` su `gh api` e sulle PR e le issue.** INDIRIZZATO.
- `docs/profili/ci.md:150`: i comandi sono nominati uno per uno, e sono quelli di `_GH_WRITE` (`bash.py:1303-1305`): `gh pr create`, `edit`, `review`, `close`, `merge`; `gh issue create`, `edit`, `close`. «Quelli di `gh secret` e di `gh release`» corrisponde a `_GH_WRITE_ANY` (`:1310`). «Cambiano» è uscito: `gh pr ready`, `gh pr reopen`, `gh issue reopen`, `gh issue delete` non sono più promessi.
- Per `gh api` la frase dice «in cui riconosce una scrittura: un metodo diverso da GET, dei campi o un file di dati», che sono i tre rami di `_gh_write`: `-X`/`--method` diverso da GET (`:1373-1379`), `-f`/`-F`/`--field`/`--raw-field` (`:1381-1382`, `:1385`), `--input` (`:1384-1385`). «Che non sono una lettura» è uscito.
- La frase nuova sul limite («una chiamata di `gh api` scritta in una forma che tollgate non riconosce passa senza chiedere») copre le due forme della revisione: il campo attaccato all'opzione (`-fbody=x`, che `:1381-1382` non prende) e la `mutation` in un file con `-F query=@file` (`:1383-1384`). Copre anche il dubbio di Fable su «dei campi» in `graphql`.
- `tests/test_rules_ci.py:441` e `:738`: `NOT_A_READ` impedisce che la promessa larga torni.
- Le due forme che sfuggono restano un rinvio sul codice (dichiarato nei due report): il controller le porta fra i rinvii, come chiedeva la revisione.

**m1. «Valgono le regole 6 e 13» detto anche per il push.** INDIRIZZATO. `docs/profili/ci.md:150`: le regole 6 e 13 ora sono dette solo per i workflow che partono da un commento; per il push la pagina rimanda alle regole sui permessi, sulle azioni richiamate e sui segreti, che nella skill esistono (R-CI-03, R-CI-04, R-CI-12 e 13).

**m2. `ci-fonti.md:115`, «li porta tra i punti da decidere».** INDIRIZZATO. `docs/profili/verifiche/ci-fonti.md:115`: «tra i punti che l'utente ha deciso».

**m3. `_SAME_SENTENCE` spezzava la frase a un'abbreviazione.** INDIRIZZATO. `tests/test_rules_ci.py:370`: la frase si chiude solo a un punto seguito da spazio e da una maiuscola. Provato: «nel lockfile (v. sopra) vale come fissata» ora scatta; «il lockfile esiste. Un'azione vale come fissata» non scatta; `actions.lock` scatta. Un limite nuovo in N1.

**m5. `assertTrue(a == b)` non mostrava la parola diversa.** INDIRIZZATO. `tests/test_rules_ci.py:873-874`: `assertEqual(normal(found[0]), proposal, …)`. I due valori sono testo del repo: nessun rischio di stampare l'ambiente.

Non portati nel giro, come da dispatch: m4 (i quattro test che saltano sempre), m6 e m7.

## Danni nuovi nel diff della correzione

Nessun Critical, nessun Important. Tre Minor:

- **N1 (Minor).** `tests/test_rules_ci.py:370`: con la regola nuova una frase che comincia con un accento grave, una virgoletta «, una cifra o una minuscola non chiude la precedente. Provato: «Il progetto ha un lockfile. `uses:` con un tag vale come fissato solo se…» e «c'è il lockfile. 40 caratteri: così vale come fissata» scattano su due frasi distinte. L'errore va dalla parte rumorosa: il test entra nel ramo che pretende «aderisce» e diventa rosso, non verde. Sul testo vero di R-CI-04 non scatta. Resta anche il caso «v. Sopra» (abbreviazione più maiuscola), che spezza ancora.
- **N2 (Minor).** `docs/profili/ci.md:150`: «un comando di `gh` fuori da questo elenco … passa senza chiedere». L'elenco è introdotto da «come», quindi è di esempi, e `gh project` (`bash.py:1310`) ne resta fuori ma è fermato. La frase dice meno del codice, mai di più: nessun fermo promesso che non c'è. Basterebbe nominare `gh project` accanto a `gh secret` e `gh release`.
- **N3 (Minor, forma).** `docs/profili/ci.md:150`: dopo «Non è una rete senza buchi: … passa senza chiedere.» la frase seguente comincia ancora con «Ma non tutto ciò che fa partire la CI chiede il permesso». Il «Ma» era l'avversativa della frase sui fermi; ora segue una frase che è già un limite e non contrappone più nulla («Inoltre» o «E» leggerebbe meglio).

## Osservazioni fuori ambito

- `docs/profili/ci.md:103`: «Arrivano nello stesso ramo di questa pagina, dopo la tua approvazione, e da quel momento ci sono» (gli agenti). È ancora al futuro e `test_approved_page_has_no_pending_sections` non la vede. Fable la dichiara nel suo report: va girata al presente quando il Task 7 scrive gli agenti.
- Le due forme di `gh api` che `_gh_write` non riconosce (`-fcampo=valore` attaccato, `mutation` in un file) restano nel codice: rinvio, perché in C3 `bash.py` cambia solo come dice la decisione 19.
- m4 resta aperto come dichiarato: quattro test che saltano sempre, con `RINVIO_NEEDLES`.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

I1, I2, m1, m2, m3 e m5 sono chiusi. Tre minori nuovi (N1, N2, N3), nessuno blocca il task.
