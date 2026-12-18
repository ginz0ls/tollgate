# Revisione del Task 4 (C3): bozza di `rules-ci`, frammento `ci`, tabella K

Pacchetto: `review-c6e91db..e48a0d4.diff` (un commit, `e48a0d4`). Revisore in sola lettura, nessun test lanciato, nessuna copia `git archive` creata.

Controlli mirati fuori dal diff (rischio → controllo):
- «`check` confronta davvero proposta e runtime di ogni file» → letti `FrontendPrecedenceTest.check` (`tests/test_init.py:1564-1571`), `SecurityPrecedenceTest.check_active` (`:2150-2154`), `_real_fragments_root` (`:680-696`), `NW`/`NA`/`TOLLGATE_TREE` (`:1472-1475`).
- «un indirizzo inventato nella skill o nel frammento» → ognuno dei 17 indirizzi cercato in `W/fonti/ci/` e `W/fatti-verificati.md`: tutti presenti.
- «la `description` con `): ` rompe il frontmatter» → stessa forma delle altre sette skill di area: nessun rilievo.
- «un test dei minimi del catalogo che non lega» → contate le righe di regola che soddisfano le tre regex (sotto, m1).
- «R-CI-13 non decidibile sul diff» → letti i fatti sui fork in `fonti/ci/github/eventi.md` e `fonti/ci/gitlab-actionlint-checkout/gitlab-merge-request-pipelines.md`.
- Evidenza della suite: `suite-task-4.log` ha due `Ran 5431 tests`, `OK`, `exit 0`, nessuna riga di avviso.
- Nome utente e host nel commit: 0 righe (solo conteggio).

## Aderenza

- ✅ **Frammento** (`templates/profiles/ci.toml`): `min_level = "L2"`; i quattro pattern nell'ordine della decisione 1; `allow_prefixes` sui due prefissi (decisione 3); `keep_paths = true`, nessun `content` né `exclude` (decisione 6); `skills`, `reviewer_skills`, `commands`, `dod` vuoti (decisione 9); i due agenti e `final_specialist = "tollgate:final-security"` (decisione 10); `checklist` identica, carattere per carattere, a quella dello Step 3a. Commenti con la fonte di ogni pattern. `test_fragment_matches_decisions` lo fissa per intero, chiavi comprese.
- ✅ **Tabella K** (`tests/test_init.py:2609-2838`): i 42 casi confrontati uno per uno con la decisione 5. Proposta, runtime e attivi coincidono; ogni caso elenca nel runtime tutti i suoi file; K13 e K31 con `detected`; K36-K39 sui blocchi a mano, solo runtime e attivi. I file di tollgate (K2, K3, K6, K19, K36-K39) sono come in tabella. La sonda del report coincide con la sezione 7.2 dello scan.
- ✅ **P36, S25, S44 e albero «file spinti dalla CLI»**: cambiano solo come dice la decisione 5, ciascuno con il commento che la cita. Nessun'altra riga P, Q, S toccata.
- ✅ **Forma della skill**: titolo `# Regole ci (versione 1)`, frontmatter `name`/`description`/`version` senza `approved`, 129 righe, sezioni nell'ordine chiesto, id consecutivi R-CI-01…21, ogni regola con «Si giudica su» e «Fonte». 15 `[blocca]`: 12 sul diff, 3 sul report, nessuna sulla nota. La `[blocca]` sul report dello Step 3b c'è (R-CI-20).
- ✅ **Guard** (decisioni 7 e 17): nessuna riga di regola nomina `pull_request_target`, `workflow_run`, `write-all` o `permissions` di primo livello; il paragrafo iniziale descrive guard come la decisione 7, senza aggiunte. Nessuna regola ripete «`pull_request_target` con checkout».
- ✅ **Programmi vietati e workflow veri**: nessuna regola chiede di lanciare actionlint, act, glab, docker; il testo dice che actionlint lo lancia il `gate`. R-CI-20 e R-CI-21 chiedono al report di dire che nulla di vero è partito.
- ✅ **Sovrapposizioni** (decisione 12): solo i sei id ammessi, ognuno esistente in una skill approvata (lo verifica il test).
- ✅ **Trail of Bits**: nelle righe `Fonte:` sempre «idea di Trail of Bits» (R-CI-07, 08, 18).
- ✅ **`docs/uso/comandi.md:203-205`**: descrive guard con un sottoinsieme di ciò che fa; dice «bozza», niente «Argomenti:». Un punto più largo delle regole: vedi m4.
- ✅ **Nessun workflow nuovo**: il commit non tocca `.github/`; `test_real_repo_workflows_unchanged` lo fissa.
- ✅ **Minori del Task 2**: n1 (`:1508-1514`, con la mutazione riportata), n3 (`:2941-2943`), n4 (`tests/test_gate_evaluate.py:1293-1302`), n5 fatti come dice `carry.md`.
- ✅ **Due mani**: i due report sono coerenti con il diff; suite verde su due interpreti.
- ❌ **«Ogni regola si giudica con un sì o un no su ciò che il revisore vede»** (Global Constraints): R-CI-13, seconda frase. Vedi I1.
- ⚠️ **Nessuna frase copiata dalle fonti**: non verificato voce per voce (lo fa il Task 5). Visto solo che la skill cita titoli di sezione e fatti, in italiano, e che gli indirizzi vengono dalle schede.
- ⚠️ **Scelte che vanno all'utente nella pagina (Task 5)**: l'eccezione di R-CI-04 per `actions/*`, `github/*` e i repo dello stesso proprietario (più morbida del catalogo e della `checklist`, che dicono «fissate a uno SHA»); l'estensione di R-CI-16 a `services:` e `container:`, non coperta dalle schede; R-CI-06 «il permesso chiesto all'API», non nelle schede. Sono dichiarate «scelta nostra» nelle `Fonte:`; qui non sono rilievi, ma la pagina deve portarle in «Da decidere tu».

## Punti di forza

- La tabella K è scritta caso per caso con le stesse funzioni delle tabelle P e S, e in più `test_real_proposed_block_ignores_tollgate_files` fissa l'ordine della proposta `[AC, WF, SC, NW, NA]` e gli attivi vuoti sui file di tollgate, uno per uno e insieme.
- `test_fragments.py:358-373` lega anche il lato opposto: gli altri sei frammenti hanno `allow_prefixes == ()`.
- Le asserzioni su nome utente, host e token non stampano il valore; le forme dei token sono costruite a pezzi.
- Il testo delle regole distingue bene ciò che si vede nel diff da ciò che sta nelle impostazioni del servizio (R-CI-17 sul report, senza blocco) e dichiara ogni «scelta nostra» nella riga della fonte.
- Il report di Fable elenca da sé le dieci frasi incerte: è materiale pronto per la pagina del Task 5.

## Rilievi

### Critical

Nessuno.

### Important

**I1. `skills/rules-ci/SKILL.md:75` (R-CI-13, `[blocca]`, «Si giudica su: diff»), seconda frase: non si decide con un sì o un no sul diff.** «Nessun job che estrae o esegue codice di una PR o di una merge request da fork […] riceve segreti o un token in scrittura.»
- Per GitLab: dove gira la pipeline di una merge request da fork e con quali variabili dipende dalle impostazioni del progetto e da chi la lancia (scheda `gitlab-merge-request-pipelines.md`, righe 11-17, 29), non dal file. Il report di Fable lo dice («nel repo non c'è nulla da giudicare») e per questo ha messo il tema in R-CI-17, sul report e senza blocco; ma la frase di R-CI-13 nomina ancora la merge request da fork. Davanti a un job normale con `merge_request_event` e una variabile con un segreto, un revisore può bloccare e un altro no.
- Per GitHub: con `pull_request` da fork i segreti non arrivano e il token è in sola lettura (scheda `eventi.md:10`). La regola non dice quale forma, nel diff, è la violazione: un job di test su `pull_request` con `secrets.X` in `env:` (molto comune) si legge in due modi.
- Perché conta: è una regola che blocca, e un falso blocco sulle pipeline interne è proprio ciò che Fable voleva evitare scartando la regola sul diff.
- Come correggere (mano Fable, una frase): togliere «o di una merge request» e lasciare GitLab a R-CI-17; per GitHub dire cosa si vede, per esempio «un job che estrae il codice di una PR con un evento diverso da `pull_request` (un commento, un avvio a mano con il numero della PR) non ha `secrets.*` né permessi in scrittura». Tenere nella riga le parole `fork` e `segreti`, che `test_rules_cover_catalog_minimums` cerca. Se la frase di `comandi.md:205` («mai a un job che esegue il codice di una PR da fork») cambia senso, riallinearla (mano opus).

### Minor

**m1. `tests/test_rules_ci.py:247-258` (`test_rules_cover_catalog_minimums`): due asserzioni su tre non legano la regola che dicono (imposto dal piano).** `\bpermessi\b` compare in R-CI-01, 03, 06, 07, 08; `\bSHA\b` in R-CI-04 e R-CI-15. Tolta R-CI-03 o R-CI-04 (e rinumerato) il test resta verde. Solo «fork + segreti» lega una regola sola (R-CI-13). Il test non chiede nemmeno che le tre siano `[blocca]`. Correzione: restringere (per esempio `permessi` + `permissions` + `job`, `SHA` + `uses:`), e chiedere `[blocca]` e «diff».

**m2. `tests/test_rules_ci.py:33-41` (`OVERLAP_THEMES`): il tema è riconosciuto da una parola, e il testo delle regole si è piegato al test.** Fable ha scritto «credenziali» al posto di «segreti» in R-CI-01, 06, 07 e «codice di una PR» in R-CI-09 per non far scattare la regex (lo dice il suo report). Il senso regge, ma una regola futura sui segreti scritta con «credenziali» sfugge all'obbligo. Correzione suggerita dai due report: riconoscere il tema solo nelle regole che hanno già «Si sovrappone a:», più un elenco esplicito delle regole che devono averla.

**m3. `tests/test_rules_ci.py:207-211` e `:50` (`test_no_rule_asks_to_run_forbidden_programs`): lega solo la forma `` `programma argomenti` ``.** Una regola «lancia `actionlint`» (senza argomenti) passa. È un test in più del brief; basta dirlo nel docstring o allargare la regex al nome nudo preceduto da «lancia/esegui».

**m4. `docs/uso/comandi.md:205`: «per GitLab include fissati e immagini dei job per digest» sta nell'elenco delle cose che le regole impongono.** R-CI-16 non blocca, ammette un tag preciso con il motivo, e vale anche per GitHub. Spostare le immagini accanto a `persist-credentials` («come consiglio, senza blocco»).

**m5. `tests/test_init.py:1337-1341` (`test_real_trees_light_no_profile`): per i tre alberi senza profilo è sparito `assertEqual(got.text, "")`.** Ora si controlla solo che non ci siano blocchi `profiles` né righe «proposto con»: un testo senza blocchi passerebbe. Tenere l'asserzione vecchia quando `name` non è in `expected`.

**m6. `skills/rules-ci/SKILL.md:32` (R-CI-03): la condizione «aggiunge o cambia un workflow […] o un suo job» fa valere la regola sull'intero file.** Un ritocco a una riga di un workflow che ha già `contents: write` al livello del workflow diventa un blocco. Può essere voluto: va detto nella pagina (Task 5) o ristretto a «aggiunge o cambia un blocco `permissions` o un passo che scrive».

**m7. `skills/rules-ci/SKILL.md:62` (R-CI-10) e `:49` (R-CI-07): due criteri poco netti in regole che bloccano.** «un gruppo o un'etichetta dei runner propri del progetto»: meglio «un'etichetta che non è di un runner ospitato da GitHub». «un file di prompt che una PR può cambiare»: ogni file del repo lo è; meglio «un file di prompt letto dal codice estratto della PR».

**m8. `tests/test_gate_evaluate.py:13`: un modulo di test importa un helper privato da un altro (`_real_fragments_root`).** Funziona e non duplica classi; il posto giusto è `tests/helpers.py`. Da rinviare.

**m9. Commit `e48a0d4`: una sola riga `Co-Authored-By` (Opus), mentre `skills/rules-ci/SKILL.md` è di Fable.** Nessuna riscrittura della storia: basta annotarlo nel ledger.

**m10. `tests/test_rules_ci.py:319-323` (`test_real_repo_workflows_unchanged`): chiama `git ls-files` su `ROOT`.** Su una copia `git archive` che non è un repo fallisce (i revisori lavorano così). Agli atti; lo scan pre-flight usa copie «rese repo».

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** frammento, tabella K, righe P36/S25/S44, forma della skill e test sono aderenti e ben legati; resta una regola bloccante (R-CI-13, seconda frase) che non si giudica con un sì o un no sul diff, da restringere con un giro di Fable su una frase. I minori m1, m4 e m5 conviene chiuderli nello stesso giro (mano opus); gli altri si possono rinviare.
