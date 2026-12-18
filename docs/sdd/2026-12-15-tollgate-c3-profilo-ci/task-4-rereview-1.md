# Ri-revisione del giro 1 del Task 4 (C3)

Pacchetto: `review-e48a0d4..f2590bd.diff` (un commit, `f2590bd`, quattro file). Revisore in sola lettura. Nessun test lanciato, nessuna copia `git archive` creata. Fuori dal diff ho letto solo: le schede `fonti/ci/github/eventi.md`, `pull-request-target.md`, `workflow-syntax.md`, `secure-use.md` (righe sui runner), e con `git show f2590bd:` le righe di regola della skill e gli helper di `tests/test_rules_ci.py`, per contare a mano quali regole soddisfano le regex nuove.

### Verdetti sui rilievi

**I1. R-CI-13, seconda frase: non si decideva con un sì o un no sul diff (GitLab da impostazioni, GitHub senza forma della violazione).** INDIRIZZATO.
- `skills/rules-ci/SKILL.md:75`: la frase ora ha una condizione che si vede nel file (un job che estrae il codice di una PR con un evento diverso da `pull_request`: un commento, un avvio a mano con il numero della PR) e due esiti che si vedono nel file (nessun passo legge `secrets.*`, tranne il token del job; il blocco `permissions` del job senza scope in scrittura). Il job di test su `pull_request` con `secrets.X` in `env:` non è più leggibile in due modi: è fuori dalla seconda frase.
- GitLab è uscito dalla regola e dalla `Fonte:` (`:78`); resta a R-CI-17 (`:93`), sul report e senza blocco.
- Le parole `fork` e `segreti` restano nella riga; contate a mano, R-CI-13 è la sola regola che le ha entrambe (R-CI-17 ha «segreto» al singolare, R-CI-01 e R-CI-10 non hanno «segreti»).
- Scheda `eventi.md:10`: «Il token è in sola lettura e i segreti non arrivano al runner, tranne `GITHUB_TOKEN`», sezione «Workflows in forked repositories». La frase nuova della `Fonte:` («con `pull_request` da un fork i segreti non arrivano e il token è in sola lettura, per questo la regola guarda gli altri eventi») resta vera; l'indirizzo è quello della scheda (`eventi.md:3`) e la sezione è quella giusta. Anche «tranne il token del job» regge sulla stessa riga della scheda.
- `docs/uso/comandi.md:205` riallineata alla frase nuova.

**m1. `test_rules_cover_catalog_minimums`: due asserzioni su tre non legavano la regola.** INDIRIZZATO.
- `tests/test_rules_ci.py:56-60` e `:258-270`: ogni minimo deve trovare una regola sola, `[blocca]`, «Si giudica su: diff». Contato a mano sulla skill di `f2590bd`: `permessi` + `` `permissions` `` + `job` → solo R-CI-03 (R-CI-08 non ha `` `permissions` ``, R-CI-13 non ha «permessi»); `SHA` + `` `uses:` `` → solo R-CI-04 (R-CI-15 non ha `` `uses:` ``); `fork` + `segreti` → solo R-CI-13. Il report nomina il test, le quattro mutazioni e l'esito.

**m3. `test_no_rule_asks_to_run_forbidden_programs` legava solo la forma `` `programma argomenti` ``.** INDIRIZZATO.
- `tests/test_rules_ci.py:52-53` (`RUN_REQUEST`) e `:217-222`: il nome nudo dopo «lancia», «lanciare», «esegui», «eseguire», «fai partire», tranne dopo «non »; il docstring dice che cosa copre. Le due frasi vere della skill («non lancia actionlint», `:18`; «lo lancia il `gate`», `:124`) non lo fanno scattare. Mutazione riportata. Limite residuo: vedi n3.

**m4. `docs/uso/comandi.md:205`: le immagini per digest stavano tra le cose imposte.** INDIRIZZATO.
- Ora «per GitLab include fissati» nell'elenco, e le immagini accanto a `persist-credentials`: «Come consiglio, senza blocco, […] e le immagini in cui girano i job fissate per digest, su GitHub e su GitLab». Coincide con R-CI-16 (`skills/rules-ci/SKILL.md:88`, senza `[blocca]`, entrambi i servizi).

**m5. `test_real_trees_light_no_profile`: sparito `assertEqual(got.text, "")`.** INDIRIZZATO.
- `tests/test_init.py:1337-1338`: l'asserzione torna per gli alberi che non sono in `expected`.

**m7. R-CI-10 e R-CI-07: due criteri poco netti in regole che bloccano.** INDIRIZZATO.
- R-CI-07 (`skills/rules-ci/SKILL.md:49`): «un file di prompt letto dal codice estratto di una PR», come suggerito.
- R-CI-10 (`:62`): «`runs-on` nomina solo etichette di runner ospitati da GitHub […]: non `self-hosted`, non un'altra etichetta, e un `group:` solo se un commento accanto dice che è di runner ospitati da GitHub»; il commento è dichiarato «scelta nostra» nella `Fonte:` (`:64`). Il criterio «runner propri del progetto» non c'è più. Resta un bordo: vedi n2.

### Danni nuovi nel diff della correzione

Nessun Critical, nessun Important.

**n1 (Minor). `skills/rules-ci/SKILL.md:75` e `:78` (R-CI-13): due cose della frase nuova non hanno la fonte dichiarata.**
- «un avvio a mano con il numero della PR»: le schede nominano come eventi con segreti solo `issue_comment` e `workflow_run` (`pull-request-target.md`, «Rischi», terza riga); l'avvio a mano non c'è in nessuna scheda e lo fa partire solo chi ha la scrittura. È la forma più esposta a un falso blocco (un maintainer che lancia a mano i test di una PR con i segreti). Non è detta «scelta nostra».
- «come `issue_comment`» è attaccato, nella `Fonte:`, alle sezioni «Deciding whether…» e «Hardening…»; nella scheda quel fatto sta in «Risks of `pull_request_target`», che la riga non nomina.
- La regola chiede zero segreti anche quando R-CI-06 è rispettata (controllo di chi commenta), mentre la scheda dice «solo i segreti necessari» e «il codice estratto va solo ispezionato». Lo zero c'era già prima del giro; ora però la regola è precisa e il caso «comando da commento di un maintainer che estrae la PR e usa un segreto» è un blocco certo.
- Correzione: aggiungere alla `Fonte:` «Risks of `pull_request_target`» e «l'avvio a mano e il divieto di ogni segreto sono una scelta nostra»; portare la scelta in «Da decidere tu» nella pagina del Task 5.

**n2 (Minor). `skills/rules-ci/SKILL.md:62` (R-CI-10): «non un'altra etichetta» non copre due forme comuni.**
- `runs-on` con un'espressione (`${{ matrix.os }}`, una variabile): la scheda `workflow-syntax.md:46` la elenca tra le forme; la regola non dice se vale il valore della matrice (visibile nel file) o se è un blocco.
- I runner più grandi ospitati da GitHub hanno un'etichetta scelta dall'organizzazione: con la sola etichetta sono un blocco, e la via del commento vale solo per `group:`.
- `ubuntu-latest` non è nelle schede (lo dice anche il report di Fable). Correzione: estendere il commento accanto a ogni etichetta non standard e dire che un'espressione si giudica sui valori scritti nel file.

**n3 (Minor). `tests/test_rules_ci.py:52` (`RUN_REQUEST`): le regole sono scritte in terza persona e il verbo «esegue» non c'è.** «il revisore esegue `actionlint`» o «avvia `act`» passano; «esegui» è solo l'imperativo. Per contro «mai lanciare actionlint» o «senza lanciare `docker`» farebbero scattare il test a torto (errore rumoroso, non silenzioso). Basta aggiungere `esegue|eseguono|lanciano|avvia|avviare`.

**n4 (Minor). `docs/uso/comandi.md:205`: «(un commento, un avvio a mano), che può venire da un fork».** La relativa si attacca all'avvio a mano o all'evento, non al codice. Meglio «…un evento diverso da `pull_request` (un commento, un avvio a mano): lì il codice può venire da un fork».

### Osservazioni fuori ambito

- R-CI-13, primo verbo della seconda frase: «il suo blocco `permissions`» non dice nulla del job senza blocco proprio, che eredita dal workflow. Lo copre R-CI-03 (il livello del workflow resta in sola lettura), quindi non è un buco.
- m2, m6, m8, m9, m10 della revisione non erano del giro e restano come li lascia `carry.md`.
- Il commit ha le due righe `Co-Authored-By` (lo dice il report; non ricontrollato con git).

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Quattro minori nuovi (n1-n4); n1 e n2 conviene portarli nella pagina del Task 5 («Da decidere tu») o chiuderli con una riga di Fable prima dell'approvazione.
