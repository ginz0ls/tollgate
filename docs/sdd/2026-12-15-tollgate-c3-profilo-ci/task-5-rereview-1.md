# Task 5: ri-revisione del giro di correzione 1 (Fable, sola lettura)

Pacchetto: `review-77c12cc..02f0cda.diff` (un commit, `02f0cda`). Letti: regole della ri-revisione, cautele, revisione `task-5-review.md`, `task-5-pagina-report.md` («Giro 3»), `task-5-report.md` («Giro 1»). La suite non è stata rilanciata (evidenza dichiarata: 5449 test verdi sui due interpreti). Nessun test eseguito; solo due regex nuove provate su frasi di esempio con `python3 -B -I -c` (solo `re`, nessun codice del repo). Controlli fuori dal diff: `bin/tollgate_analysis/bash.py:1303-1311`, `:1365-1386`, `:1642`, `:1700-1712`; `bin/tollgate_checks/bash_rules.py:104-139`; la spec del nucleo alle righe 1138-1139; le copie di actionlint in `W/fonti/ci/` (lette come dati).

## Verdetti sui rilievi

**I1. La pagina promette che tollgate ferma «ogni comando che fa partire o cambia la CI».** INDIRIZZATO. `docs/profili/ci.md:146`: l'universale è uscito («i comandi di `gh` e di `glab` fatti per far partire o cambiare la CI con le tue credenziali»), l'elenco è lo stesso di prima e coincide con `bash.py:1306-1310` più `("workflow", "run")` di `:1304`; `glab` intero è in `_DEFAULT_EFFECTS` (`:1015`). `docs/profili/ci.md:148` dice che un commento (`gh pr comment`) e il push del flusso possono avviare un workflow senza permesso, con il rinvio alle regole 6 e 13: `("pr", "comment")` e `("issue", "comment")` non sono in `_GH_WRITE` né nel ripiego testuale (`:1709-1711`), quindi è vero. Test nuovo `tests/test_rules_ci.py:692-702` (`EVERY_COMMAND` a `:432`, `NOT_STOPPED`), con le mutazioni dichiarate nel report. La frase nuova ha però un difetto suo nel verso opposto: vedi N1.

**m1. «non guarda i permessi dei singoli job».** INDIRIZZATO. `docs/profili/ci.md:111`: «non guarda quali altri permessi ha ogni job».

**m2. «P36 è un caso già scritto nella pagina di `frontend`».** INDIRIZZATO. `docs/profili/ci.md:176`: «P36 è il caso del punto 13 della pagina di `frontend`».

**m3. R-CI-10: un'espressione senza valori nel file.** INDIRIZZATO. `skills/rules-ci/SKILL.md:62`: «se i valori non stanno nel file, vale come un'altra etichetta»; riga 10 della tabella della pagina allineata (`docs/profili/ci.md:74`). La `Fonte:` già dichiara nostro il giudizio di un'espressione; la skill resta a 129 righe.

**m4. Regex di D9 che non prende «elencano».** INDIRIZZATO. `tests/test_rules_ci.py:676`: `\belenc\w*`.

**m5. Rapporto legato alla skill in un verso solo.** INDIRIZZATO. `tests/test_rules_ci.py:518-523` (ciclo a `:519`): ogni riga `ok` di «Regole e fonti» ha come cella «Fonte» una voce di oggi della sua regola (uguaglianza dopo `normal`).

**m6. Il ramo dell'adesione scatta solo con `actions.lock`.** INDIRIZZATO per il caso del rilievo (`tests/test_rules_ci.py:366`, `:546`: «registrata nel lockfile delle azioni vale come fissata» ora fa scattare il ramo; provato). La regex nuova ha però perso il caso che il vecchio ago prendeva: vedi N2.

**m7. Nessun ago per il costo di R-CI-13 e per «la domanda non è tenerla o toglierla».** INDIRIZZATO. `tests/test_rules_ci.py:400-401` («repository privato», «regola 17»), `:415`, `:751-760`. I due aghi stanno entrambi nel costo del punto 14 (`docs/profili/ci.md:217`), i due punti «stesso tema» alle righe `:229` e `:235`. Il limite dichiarato dall'implementatore (l'ago «repository privato» è soddisfatto anche dalla sola proposta, `:218`) resta, ed è accettabile.

**m8. «righe 1137-1138» della spec del nucleo.** INDIRIZZATO. `docs/profili/verifiche/ci-fonti.md:80-81`: «righe 1138-1139»; riscontrato su `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1138-1139`.

**m9. Parole usate prima di essere spiegate.** INDIRIZZATO. `docs/profili/ci.md:35-37`: «Lockfile delle azioni», «Prompt», «Frammento» nell'elenco delle parole, che precede la tabella delle regole.

**m10. «ogni modifica alla CI» e «le quattro cartelle».** INDIRIZZATO. `docs/profili/ci.md:103` («ogni modifica a un workflow o a un'azione»), `:95` («i percorsi del profilo»), `:252` («Nessuno dei quattro percorsi del profilo è uscito»). «quattro cartelle» non compare più.

**m11. L'accostamento che fa leggere «actionlint è a posto».** INDIRIZZATO. `docs/profili/ci.md:135`: «può lanciare altri programmi di controllo installati sul computer: prima di metterlo lì, guarda cosa lancia sul tuo»; niente sulla rete. Coerente con le copie (`fonti/ci/gitlab-actionlint-checkout/actionlint-readme.md:17`, `actionlint-usage.md:30`).

**m12. `section` e `page_section` ripetute.** INDIRIZZATO. `tests/test_rules_ci.py:102-112`: una sola `section(path, title)`; i due metodi tolti, il test di guard la usa (`:684`), le variabili locali rinominate `part`.

## Danni nuovi nel diff della correzione

- **N1 (Minor).** `docs/profili/ci.md:148`: «L'elenco è questo e non di più. Altri modi di far partire la CI non chiedono il permesso». Contro `bash.py` non regge, nel verso opposto a I1: il codice ferma anche tutto `gh secret`, `gh release` e `gh project` (`_GH_WRITE_ANY`, `:1311`), `gh pr create/edit/review/close/merge` e `gh issue create/edit/close` (`:1303-1305`), e ogni `gh api` che non è una lettura (`:1371-1384`). `gh secret set` cambia la CI con le credenziali dell'utente; `gh pr create` e `gh api … /dispatches` la fanno partire, e chiedono il permesso (dentro un lavoro `gh pr create` è negato del tutto, `bash_rules.py:138-139`); un commento scritto con `gh api` pure. La pagina promette meno, non di più, come m1: ma è un universale nuovo, falso alla lettera, nella pagina che l'utente approva, e l'utente si trova un fermo che la pagina esclude. Correzione: «Questi sono i comandi aggiunti per la CI; tollgate fermava già altre scritture di `gh` (i segreti, le release, la PR, le chiamate `gh api` che scrivono). Alcuni modi di far partire la CI però non chiedono il permesso: …». Il test nuovo (`:692-702`) non lo vede. Si può portare nel Task 6, che riscrive la pagina.
- **N2 (Minor).** `tests/test_rules_ci.py:366`: `LOCKFILE_EXCEPTION` vuole la parola «lockfile» e nessun punto fino a «vale come fissat». Un'eccezione rimessa con il nome del file («scritta in `.github/workflows/actions.lock` vale come fissata», oppure «nel lockfile delle azioni (`…/actions.lock`) vale come fissata») non fa scattare il ramo dell'adesione (provato: `False` nei due casi), mentre il vecchio ago `actions.lock` lo faceva scattare. La correzione di m6 ha scambiato un buco con un altro. Correzione: `(?:lockfile|actions\.lock).*?vale come fissat|vale come fissat.*?(?:lockfile|actions\.lock)` sul testo della regola (una frase sola, il punto di `actions.lock` non deve fermare la ricerca).
- **N3 (Minor).** `tests/test_rules_ci.py:223`: `self.assertTrue(informarsi, "manca la sezione «## Dove informarsi»")` non può più fallire per sezione mancante, perché `section` solleva da sé; resta solo come controllo di sezione vuota, con un messaggio che non dice più il vero. Lo stesso per il ciclo su `REPORT_SECTIONS` di `test_sources_report_covers_every_rule`, che ripete a mano il controllo dei titoli del rapporto. Cosmetico.

## Osservazioni fuori ambito

- `docs/profili/ci.md:148` chiude con «valgono le regole 6 e 13» anche per il push: i workflow che partono «a ogni cambio» (`push`, `pull_request`) non sono il caso di nessuna delle due (la 6 guarda i commenti, la 13 gli eventi diversi da `pull_request`). Per quei workflow valgono le altre regole del profilo. Da stringere insieme a N1.
- Le tre avvertenze della revisione (la frase sugli agenti di `docs/profili/ci.md:101`, che dipende dal Task 7; K34; la data della prima passata) restano come erano, come dichiara il report: non erano rilievi.
- `TERMS` (`tests/test_rules_ci.py:374-376`) non lega le tre voci nuove dell'elenco delle parole: toglierle resta verde. Non era chiesto da m9.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati (I1 e m1-m12), nessun danno nuovo Critical/Important. Tre minori nuovi (N1 sulla pagina, N2 e N3 sui test): N1 e N2 conviene portarli nel Task 6, che riscrive la pagina e i suoi test.
