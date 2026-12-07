# Minori rinviati della parte 1 (C4b-1), nell'ordine del ledger

41 righe. Ogni riga è una riga della tabella di triage.

1. Task 2: minor (deferred): D18 dello scan, `mark_failed` non guarda il `rev`: un payload sostituito durante una chiamata fallita eredita il fallimento (un tentativo e la prima attesa di 60 s).
2. Task 1: minor (deferred): `tests/fakegh.py:485` e `:914` dicono ancora «S15 non registrato/non visto» e il messaggio di `node(id:)` non ha il punto finale visto dalla sonda — portato nel Task 4 (carry).
3. Task 1: minor (deferred): `test_no_page_promises_project_only` (`tests/test_docs.py:182`) non prende «solo `project`» né «solo lo scope» — portato nel Task 7 (carry).
4. Task 1: minor (deferred): `docs/uso/bacheche.md:11` «Il token serve solo per le bacheche» si può leggere come «può toccare solo le bacheche» — portato nel Task 7 (carry): «tollgate lo usa solo per le bacheche».
5. Task 1: minor (deferred): `board_cli.py:133` con tutti e due gli scope assenti il messaggio è «manca lo scope project e manca lo scope repo» (lungo ma alla lettera del brief).
6. Task 2: minor (deferred): un tipo sconosciuto con payload illeggibile è ancora abbandonato da `ghqueue.broken` (contro la decisione 11) — portato nel Task 6 (carry).
7. Task 2: minor (deferred): se `_release_lock` solleva, la connessione non si chiude (`ghdrain.py:171-172`) — portato nel Task 6 (carry).
8. Task 2: minor (deferred): commento fuorviante a `ghdrain.py:176` sul lucchetto preso — portato nel Task 6 (carry).
9. Task 2: minor (deferred): ramo di R con il lucchetto preso da un altro senza test — portato nel Task 6 (carry).
10. Task 2: minor (deferred): F4 e l'evento `retry`: dopo una sostituzione che tiene `transient`, il primo fallimento del payload nuovo non registra il `sync` `retry` (solo osservabilità).
11. Task 2: minor (deferred): F5 con `uses` statico toglie `auth_agent` anche dopo una `field_value` su una bozza, che non chiama l'agente (imposto dal piano, decisione 10; si riapre da solo al primo uso dell'agente).
12. Task 2: minor (deferred): riga oltre il margine nel docstring di `ghqueue.py` — portato nel Task 6 (carry).
13. Task 3: minor (deferred): `boardview.minute` con un anno sotto il 1000 non dà la forma di `stamp` (niente zeri) e con `0001-01-01T00:00:00+02:00` solleva `OverflowError`; ore di tollgate mai lì.
14. Task 3: minor (deferred): `boardview.minute` accetta anche una data senza ora (diventa mezzanotte) e le settimane ISO; da dire nel docstring o fissare con un test.
15. Task 3: minor (deferred): `boardview.pr_label(0, …)` dà `#0 aperta`: il numero di una PR dovrebbe essere ≥ 1.
16. Task 3: minor (deferred): scelte senza test esatto: `review_label(("needs_fix", 0))` → `da correggere (0 rilievi)`; `column` con fase o turno sconosciuti → `In corso`.
17. Task 3: minor (deferred): `boardview._CI_LABELS` è un `dict` modificabile, le altre tabelle sono in sola lettura.
18. Task 3: minor (deferred): in `column` la chiamata a `effective_turn` non cambia niente (la fase non è mai `closed` lì); tenuta perché la regola resta in un punto solo.
19. Task 4: minor (deferred): M1-M6 della revisione (commenti «supposto» su `assigned` senza maiuscole, `hides_private` in `BoardItems`, `number` come `Float`, forma non nulla di `default_branch_rollup`; `SetOptions` su un campo non a scelta singola cade con `KeyError`; docstring di `_field_missing`) — portati nel giro di correzione 1 perché costano poco (commenti e una riga).
20. Task 5: minor (deferred): M3 ogni riparazione rimette le colonne dell'utente in fondo e riscrive le descrizioni delle cinque colonne (nessun valore perso, `id` tenuti; ordine fissato dalla decisione 5) — portato nel Task 7 (la pagina lo dice).
21. Task 5: minor (deferred): M5 `field_value` resta `safe` ma ora crea campi: dopo un 500 su `CreateField` già applicato un `board sync` immediato può avere «nome già preso» (`rejected`).
22. Task 5: minor (deferred): `field_value` sul Project «tollgate» non passa da `_own_repo` (decisione 18); nessun produttore la manda oggi.
23. Task 5: minor (deferred): M2, M6 e M7 (il `rejected` in più di `_create_field`, i test con i dati severi del finto, rifiniture) — portati nel giro di correzione 1.
24. Task 5: minor (deferred): `_repo_card` legge e controlla ancora `found["id"]` di `RepoCard`, che dopo T5-M4 nessuno usa (docstring compresa).
25. Task 5: minor (deferred): `repo_counts` e `_repo_id` leggono `RepoCounts` senza una cache comune (oggi `repo_counts` non ha chiamanti nello svuotamento: è per C5).
26. Task 5: minor (deferred): la parte alta di `task-5-report.md` dice ancora le regole di prima della correzione (vale il «Fix round 1»).
27. Task 6: minor (deferred): m6 `tests/test_hook_engine.py` non toccato, i test dell'esito stanno in `tests/test_boards.py` (va bene; la mappa dei file del piano lo elenca).
28. Task 6: minor (deferred): m8 `card_values(..., now)` non usa `now` (firma del piano).
29. Task 6: minor (deferred): m1, m2, m3, m4, m5, m7 (test di «nessun git senza token», test di `submit_card`, `_answered` letto due volte, «ultima scritta» che conta le voci `foreign`, docstring della soglia dei campi morbidi, riga dei Project doppi ripetuta) — portati nel giro di correzione 1, perché costano poco.
30. Task 7: minor (deferred): M1-M10 della revisione (valori letti da GitHub fermi senza attività locale, «alla fine di ogni hook», sezione «La coda», `board-errors.log`, titolo minuscolo, `Fase` solo se non più vecchia, descrizioni delle colonne, frase sul veto, `approve size`, test più stretti) — portati nel giro di correzione 1 del Task 7, perché costano poco.
31. Task 6: minor (deferred): un rifiuto con un `field` che non è una chiave di primo livello del payload ha un'impronta che dipende solo dalla macchina: la chiave non si riprova più finché non si chiude il lavoro, e nessun comando pulisce `board_refused:` (oggi non raggiungibile: i payload hanno forma fissa).
32. Task 6: minor (deferred): la voce di `board_refused:` è ora `{"fp", "fields", "codes"}`, la decisione 13 dice `{"fp", "codes"}` — portato nel Task 8 (spec 12.2).
33. Task 6: minor (deferred): `board_cli.py:263-264` stampa «1 schede del repo in più» (singolare non gestito).
34. Task 7: minor (deferred): `bacheche.md:78` «al più ogni 10 minuti se non cambia la Fase» non dice che parte subito anche alla chiusura di un lavoro; `:122` non nomina l'hook che esegue un effetto approvato; la forma al singolare di «scritta rifiutata» è controllata solo a mano nel test.
35. Task 8: minor (deferred): la nota del progetto `:98` dice che la riga «Piccolo» di 3.1 «non vale»: va ammorbidita come la ruling D16f.
36. Task 8: minor (deferred): spec `:1357` (11.2) «la sonda di C4b l'ha rifatta con una chiave piccola»: i fatti sono del secondo giro, con `project` e `repo`.
37. Task 8: minor (deferred): spec `:2241` (16) la frase sulle automazioni incorporate senza la sua pagina; quella sulle notifiche da dire «pagine lette dal controller».
38. Task 8: minor (deferred): spec `:2439` D18 elencata tra le ruling che cambiano la spec, ma non cambia nessuna sezione.
39. Task 8: minor (deferred): spec `:1685` «prima di tutto il controllo dell'account»: prima c'è il controllo della forma del payload (senza chiamate).
40. Task 8: minor (deferred): progetto `:119` «le schede si calcolano alla fine degli hook» senza l'eccezione degli hook di controllo: un rimando alla spec 3.2.
41. Task 8: minor (deferred): la docstring di `boards.refused` dice ancora `{"fp", "codes"}` invece di `{"fp", "fields", "codes"}`.
