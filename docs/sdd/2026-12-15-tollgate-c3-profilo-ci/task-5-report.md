# Task 5: report

## Mano 1 (opus): Step 2, commenti di `ci.toml`, minori p3 e p4

**Status:** DONE_WITH_CONCERNS (i dubbi sono in fondo; nessuno blocca). Nessun commit, nessuna suite completa, nessun subagente, nessuna rete. Pagina, rapporto, skill e `W/task-5-proposte.md` non scritti (sono di Fable). Nessun `git add`: i tre file cambiati sono nel solo albero di lavoro.

### File cambiati

- `tests/test_rules_ci.py`: classe nuova `RulesCiPageTest` (17 test) dopo `RulesCiTest`; minore p3 su `RUN_REQUEST`; docstring del modulo.
- `templates/profiles/ci.toml`: solo commenti (pattern e valori invariati, `test_fragment_matches_decisions` verde).
- `docs/uso/comandi.md`: minore p4, una frase della sezione `/tollgate:rules-ci`.

### Commenti di `templates/profiles/ci.toml` (da `task-5-fonti.md`, «Commenti da correggere»)

- Pattern `.github/workflows/**`: «le sottocartelle non sono lette» diventa «le sottocartelle di `workflows` non sono supportate», con l'indirizzo della pagina dei workflow riusabili (`https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows`), come `fatti-verificati.md:33`; l'indirizzo della sintassi resta per «`.github/workflows` alla radice, `.yml` o `.yaml`».
- Intestazione (ex riga 8): «i workflow annidati (GitHub non li legge)» diventa «i workflow annidati (GitHub vuole i workflow in `.github/workflows` alla radice del repository)»: il fatto che la copia della sintassi conferma (`F/github/workflow-syntax.md:10`), senza dire che cosa GitHub fa dei file annidati.
- Pattern `.github/actions/**`: tengo «nella cartella che GitHub consiglia» e aggiungo l'indirizzo del tutorial dell'azione composita (`https://docs.github.com/en/actions/tutorials/create-actions/create-a-composite-action`, `F/github/composite-action.md:12`); l'indirizzo della sintassi dei metadati resta accanto a «`action.yml` o `action.yaml`», che è ciò che quella pagina dice.
- Righe entro 100 caratteri (tranne `checklist`, com'era).

Per Fable: la riga «Pattern dei percorsi» del rapporto per `.github/workflows/**` e `.github/actions/**` va scritta sui commenti nuovi (le due note di `task-5-fonti.md` sono chiuse).

### Minori

- **p3** `RUN_REQUEST` prende anche `lanciano`, `esegue`, `eseguono`, `avvia`, `avviare` (oltre a `lancia`, `lanciare`, `esegui`, `eseguire`, `fai partire`), sempre tranne dopo «non ». Prova a mano: scattano «il revisore esegue `actionlint`», «avvia act sul repo», «lanciano docker», «avviare glab»; non scattano «non lancia actionlint», «lo lancia il `gate`», «nessuna pipeline avviata». La skill attuale resta verde (`test_no_rule_asks_to_run_forbidden_programs`).
- **p4** `docs/uso/comandi.md:205`: «…un evento diverso da `pull_request` (un commento, un avvio a mano): lì il codice può venire da un fork; per GitLab…».

### I test di `RulesCiPageTest` e cosa chiede ciascuno (per Fable)

Il modello è `RulesSecurityPageTest` nella forma di prima dell'approvazione. Importa da `tests.test_rules_security` solo funzioni e costanti (`NUMBERS`, `as_number`, `choice_points`, `normal`, `voci`), nessuna classe. Costanti nuove in testa alla classe: `REPORT_SECTIONS`, `REMOVED_SOURCE`, `LOCKFILE`, `LOCKFILE_CONDITION`, `APPROVED_ID`, `OUR_SOURCES`, `TERMS`, `CHOICE_CASES`, `CHOICE_POINTS`, `OUR_CHOICES_TITLE`, `OUR_CHOICES_FACTS`, `INFRA_CHOICE`, `DIFFERENT_DEFECT`, `RINVIO_NEEDLES`, `GUARD_REFUSALS`, `GUARD_LIMIT`, `DOD_EXAMPLE`, `NEGATIONS`; funzioni `table` (intestazione e righe), `table_rows`, `cases_named` (casi `K<N>` e `P<N>`, intervalli `K12-K15` espansi).

**Attenzione alle barre nelle tabelle.** `table` divide le celle solo sulle `|` non precedute da `\`, e rende `\|` come `|`. In una cella del rapporto o della pagina una barra si scrive `\|` (per esempio la voce di R-CI-14 «Actions That curl \| bash at Runtime», o `\|\| true` in R-CI-11 e R-CI-19), altrimenti la riga si spezza.

**Il rapporto** `docs/profili/verifiche/ci-fonti.md`:

1. `test_sources_report_covers_every_rule`: le quattro sezioni `## Regole e fonti`, `## Pattern dei percorsi`, `## Parti dichiarate «scelta nostra»`, `## Regole tolte dalla verifica`. Tabella «Regole e fonti» con la prima colonna l'id, la seconda la voce, l'ultima l'esito, che è **solo** `ok` o `no` (le note di `task-5-fonti.md` come «ok (la frase …)» vanno spostate nella colonna della citazione o sotto la tabella). Per ogni voce di ogni `Fonte:` (le parti separate da `;` fuori dalle parentesi, tolte quelle con «scelta nostra» o «esempi nostri») c'è una riga `ok` di quella regola la cui cella «Fonte» **contiene il testo intero della voce** (spazi normalizzati), come fa `security-fonti.md`: le celle corte di `task-5-fonti.md` non bastano. Ogni regola con «scelta nostra» nella `Fonte:` è nominata nella sezione «Parti dichiarate «scelta nostra»». Nota: una voce che ha «scelta nostra» dentro la sua stessa parte (fra due `;`) esce del tutto dal controllo; meglio tenere la frase «scelta nostra» in una parte sua.
2. `test_removed_sources_are_not_in_the_skill`: una sola riga `no`, di R-CI-04, la cui cella «Fonte» contiene `workflow-dependency-lockfiles`; R-CI-04 ha almeno una riga `ok`. Le due correzioni ammesse dal controller: (a) se il testo di R-CI-04 nomina ancora `actions.lock`, deve contenere «aderisce» (o «aderiscono») e c'è una riga `ok` di R-CI-04 con `workflow-dependency-lockfiles` (la voce riverificata); (b) se l'eccezione esce, la `Fonte:` di R-CI-04 non contiene più il testo della cella della riga `no`.
3. `test_path_patterns_verified`: tabella «Pattern dei percorsi» con la prima cella fra apici inversi; i pattern `ok` sono esattamente i quattro del frammento; una riga in più, la cui prima cella comincia con `` `allow_prefixes``, esito `ok`, con dentro `".github/workflows/"` e `".github/actions/"` fra doppi apici (per esempio `` `allow_prefixes = [".github/workflows/", ".github/actions/"]` ``).
4. `test_no_long_quotations`: nella skill nessuna citazione «…» oltre dodici parole; nel rapporto e nella pagina almeno una citazione «…», ognuna su una riga e al più trenta parole; il rapporto ha almeno una citazione di terzi di più di dieci parole (righe la cui cella «Fonte» non comincia con «progetto di», «catalogo», «spec del nucleo», «decisione»), e la pagina non ne riporta nessuna (confronto senza maiuscole).

**La pagina** `docs/profili/ci.md` (sezioni `## …` con questi titoli esatti: «Cosa sono», «Quando si accende», «Le regole», «Cosa cambia nei tuoi progetti», «Regole che si sovrappongono», «Da decidere tu», «Come rispondere»):

5. `test_page_lists_every_rule`: la tabella di «Le regole» ha le colonne (intestazione) `N.`, `In parole semplici`, `Blocca?`, `Si giudica su`, `Da dove viene` (la colonna «Si giudica su» c'è come nella pagina di `security`, anche se lo Step 3 nomina quattro colonne: serve a `test_page_judged_on_matches_skill`); una riga per regola nell'ordine, la cella `N.` è «`3 (R-CI-03)`»; la cella «In parole semplici» della regola 3 contiene «tutto il workflow» (minore m6 del Task 4).
6. `test_page_blocca_matches_skill`: «Blocca?» è `sì` o `no`, uguale a `[blocca]`.
7. `test_page_judged_on_matches_skill`: «Si giudica su» è «il diff» o «il report», come la skill.
8. `test_page_explains_what_changes`: in «Quando si accende» una frase con `` `/tollgate:init` ``, «propone» e «tu copi». In «Cosa cambia nei tuoi progetti» (anche nelle sue sottosezioni `###`): una frase con «lavoro», «L2», «spec» e «piano»; una con «specialista finale» e «L2»; una con «deroga» e «azion…» e una con «deroga» e «workflow» (anche la stessa frase); «guard»; una frase con «blocco» e «a mano»; «stesso ramo» (gli agenti arrivano nello stesso ramo dopo l'approvazione, decisione 17); i testi esatti `` `min_level = "L2"` ``, `` `level_below_minimum` ``, `` `final-security` ``, `` `/tollgate:finish` ``, `` `/tollgate:approve waiver` ``, `` `ci_globs` ``, `` `dod` ``, `commands = { actionlint = "actionlint" }`, `dod = ["actionlint"]`, `actionlint`, `` `allow_no_tests` ``, `` `unverified-tests` ``, `` `!.github/workflows/tollgate-*.yml` ``, `` `!.github/actions/tollgate-*/**` ``, `` `gh run rerun` ``, `` `glab` ``, `` `/tollgate:approve effect` ``, `` `implementer-ci` ``, `` `reviewer-ci` ``, `` `/tollgate:init --update` ``, `0.4.0`. In tutta la pagina nessuna frase con «gate», poi «elenca/elencano/elenco» e poi «azion…» (D9: il gate elenca solo i workflow).
9. `test_page_does_not_promise_more_than_guard`: un titolo `## Cosa fa già guard` o `### Cosa fa già guard`, seguito da un elenco di esattamente sei elementi `- …`, nell'ordine: (1) `` `permissions` `` e «primo livello»; (2) `` `write-all` ``; (3) `` `statuses` `` e `` `checks` ``; (4) `` `pull_request_target` ``; (5) `` `workflow_run` ``; (6) «ancore», «alias», «tag», «tabulazioni». Nessun altro elemento `- ` nella sezione fino al titolo successivo. Da qualche parte nella pagina la frase esatta «guard non guarda le azioni, `.gitlab-ci.yml` né `scripts/ci/`».
10. `test_page_lists_overlaps`: in «Regole che si sovrappongono» una tabella a tre colonne (regola di `ci`, regola approvata, differenza), una riga per ogni coppia delle righe «Si sovrappone a:» della skill (oggi undici: 05/SECURITY-12, 07/SECURITY-12, 12/SECURITY-10, 12/INFRA-05, 13/SECURITY-10, 13/INFRA-05, 16/INFRA-09, 17/INFRA-05, 18/SECURITY-12, 21/SECURITY-17, 21/INFRA-12), nessuna in più né ripetuta. La terza colonna contiene «difetto diverso» in **ogni** riga di R-CI-13 e R-CI-17, e in **nessuna** delle altre.
11. `test_page_brings_the_open_choices_to_the_user` (salta dopo `approved`): in «Da decidere tu» compaiono i casi K7, K9, K12, K13, K14, K15, K25, K26, K28, K30, K31, K34, K35, K41, K42, P36 (anche come intervallo `K12-K15`). I punti sono `N. **Titolo** …` (`choice_points`: il grassetto si chiude su `**` seguito da spazio). Punti cercati (parole nel titolo / nel punto intero): `` `.github/actions/**` `` / «catalogo»; `` `.gitlab-ci.yml` `` / «annidat»; `` `pull_request_target` `` / «guard», «checkout»; — / `` `.circleci/` ``, `` `Jenkinsfile` ``, `` `bitbucket-pipelines.yml` ``, `` `[profiles.ci] paths` ``; — / «K14», `` `.sql` ``, «`scripts/ci/»; — / «P36», `` `.css` ``, `` `frontend` ``, «punto 13»; «deroga» / «`scripts/ci/», `` `.gitlab-ci.yml` ``, `` `ci_globs` ``; `` `reviewer-ci` `` / `` `rules-security` ``; `` `dod` `` / —; «R-CI-13» / «avvio a mano» (minore p1). Per ogni regola con una riga «Si sovrappone a:» (oggi 05, 07, 12, 13, 16, 17, 18, 21) un punto con quell'id nel titolo. Un solo punto con «scelta nostra» nel titolo, che nomina ogni regola con «scelta nostra» nella `Fonte:` e i fatti `` `container:` ``, `` `services:` ``, `` `when: manual` ``, «pipefail».
12. `test_page_names_the_infra_choice` (salta dopo `approved`): il punto con `` `.github/actions/**` `` nel titolo contiene `` `infra` ``, «punto 5» e «Hai deciso di tenere così».
13. `test_page_choices_count_matches_list` (salta dopo `approved`): «Su N punti» in lettere (N = numero dei punti, fino a quaranta), almeno dieci punti; ogni punto ha «Costo: » e una sola riga rientrata `   Proposta: …`; nell'introduzione (prima di `## Cosa sono`) «su quali N punti» con lo stesso N.
14. `test_page_counts_match_skill`: in «Cosa sono» «Sono N regole in più» e «M di queste bloccano» (oggi ventuno e quindici); prima dell'approvazione, in «Da decidere tu» «N regole, di cui M bloccano».
15. `test_page_explains_the_terms`: i termini in grassetto `**Workflow**`, `**Azione**`, `**Job**`, `**Permessi del token**`, `**SHA**`, `**Fork**`, `**Deroga**`, `**Specialista finale**`, `**Profilo**`, `**Livello L2**`, `**Percorso esatto**`, `` **`dod`** ``.
16. `test_page_has_no_private_data`: pagina e rapporto senza `/home/`, nome utente, host, forme di token.
17. `test_page_rinvio_says_what_stays_on_the_branch` (salta dopo `approved`): in «Come rispondere» un solo paragrafo che comincia con `**Rinvio.**`, su una riga, con `` `main` ``, `` `c3-profilo-ci` ``, `` `c3-parziale` ``, «i Task 1, 2 e 3», «0.4.0», «deroga», «non vanno su `main`».

Prova di soddisfacibilità: una pagina e un rapporto minimi costruiti in una cartella `mkdtemp(prefix="tollgate-t5-")` (cancellata a fine corsa; script fuori dal repo, nello scratchpad), con la skill ritoccata in memoria con la correzione (a) di R-CI-04, fanno passare i 17 test. Mutazioni, ognuna rossa sul test atteso: cinque elementi in «Cosa fa già guard»; frase del limite di guard cambiata; «difetto diverso» tolto da una sola riga di R-CI-13; «punto 5» cambiato; `` `gh run rerun` `` tolto; «tutto il workflow» tolto; K30 tolto; «pipefail» tolto; «Il gate elenca le azioni cambiate» aggiunto (D9); esito «no (nota)»; lockfile senza la condizione «aderisce». La correzione (b) (eccezione e voce tolte) resta verde.

### Evidenza RED

`PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_rules_ci tests.test_fragments tests.test_docs` (uguale con `python3.11`):

```
Ran 98 tests
FAILED (errors=17)
```

I 17 rossi sono tutti di `RulesCiPageTest`, tutti `FileNotFoundError` (13 su `docs/profili/ci.md`, 4 su `docs/profili/verifiche/ci-fonti.md`). Verdi: i 21 di `RulesCiTest` (anche `test_fragment_matches_decisions` e `test_no_rule_asks_to_run_forbidden_programs`), tutti `tests.test_fragments` e `tests.test_docs`. Nessun «unclosed».

### Scostamenti dal piano

- La tabella delle regole ha cinque colonne (con «Si giudica su»), come la pagina approvata di `security`: lo Step 3 ne nomina quattro, ma lo Step 2 chiede `test_page_judged_on_matches_skill`. Le colonne si trovano per nome dall'intestazione.
- Test in più rispetto all'elenco dello Step 2, dentro test già nominati: «tutto il workflow» nella riga 3 (m6), D9 (il gate non elenca le azioni), «difetto diverso» per 13 e 17, il punto R-CI-13/«avvio a mano» (p1), i fatti «scelta nostra» (`container:`, `services:`, `when: manual`, pipefail), `` `ci_globs` `` e gli agenti nello stesso ramo: vengono dalle decisioni del controller in `carry.md`.
- `table` locale con le barre `\|` (la `table_rows` di `test_rules_base` spezzerebbe la voce di R-CI-14).

### Autorevisione

Completezza rispetto al brief e a `carry.md` per la mano opus: Step 2, i commenti, p3, p4. Messaggi d'errore fissi (nessun valore di nome utente o host stampato). Ogni ciclo controlla prima che l'elenco non sia vuoto. Righe entro 100 caratteri.

### Dubbi

1. `test_page_explains_what_changes` chiede «stesso ramo» e i nomi degli agenti in «Cosa cambia»: se Fable preferisce dirlo altrove, va spostato il controllo (un riga).
2. Il numero minimo di punti in «Da decidere tu» l'ho messo al numero di `CHOICE_POINTS` (dieci); con le otto domande sulle sovrapposizioni e il punto «scelta nostra» i punti saranno una ventina.
3. Il punto (b) di R-CI-04 (eccezione tolta) lascia passare una riga `ok` del lockfile rimasta nel rapporto senza voce nella skill: come in `security`, il test non vieta righe `ok` in più.

## Step 4-5 (opus)

**Status:** DONE. Commit `77c12cc` «tollgate C3: fonti di rules-ci verificate e pagina per l'utente», con le righe `Co-Authored-By` di opus e di Fable. Testi di Fable (pagina, rapporto, skill) non toccati.

- Test mirati: `PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_rules_ci tests.test_docs tests.test_fragments tests.test_init`: `Ran 470 tests … OK`, uguale con `python3.11`.
- `git status` prima di `git add`: solo i sei file del task (due nuovi: `docs/profili/ci.md`, `docs/profili/verifiche/ci-fonti.md`; cambiati: `docs/uso/comandi.md`, `skills/rules-ci/SKILL.md`, `templates/profiles/ci.toml`, `tests/test_rules_ci.py`); nessun `__pycache__`; il workspace è ignorato da git (`git check-ignore` su `W/task-5-proposte.md`: ignorato). I file nuovi aggiunti prima della suite.
- Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run`, uscita in `W/suite-task-5.log`: Python 3.11.16 `Ran 5448 tests in 3077.815s OK (skipped=16)`; Python 3.13.5 `Ran 5448 tests in 3083.264s OK (skipped=14)`; `exit 0`; nessun «unclosed».
- Dopo il commit `git status` è pulito.

## Giro 1 (opus, minori dei test di `task-5-review.md`)

**Status:** DONE. Commit `02f0cda` «tollgate C3: la pagina di ci non promette più del codice, test della pagina più stretti» (le due righe `Co-Authored-By`, Opus 5.5 e Fable 5.2). Nel commit anche le correzioni di Fable (pagina, rapporto, R-CI-10: I1, m1, m2, m3, m8, m9, m10, m11), non toccate da me.

Cambi in `tests/test_rules_ci.py`:
- **m4** regex D9: `\bgate\b[^.]*\belenc\w*[^.]*\bazion` (prende «elencano», «elencato»).
- **m5** in `test_sources_report_covers_every_rule` il verso inverso: ogni riga `ok` di «Regole e fonti» ha come cella «Fonte» (spazi normalizzati) una voce di oggi della sua regola, uguale (sul rapporto vero tutte le 55 righe `ok` lo sono già).
- **m6** `LOCKFILE` sostituita da `LOCKFILE_EXCEPTION` (`lockfile[^.]*vale come fissat` o il contrario): il ramo dell'adesione scatta con qualunque nome del lockfile. Oggi R-CI-04 dice «Lo SHA serve anche in un progetto che usa il lockfile delle azioni»: ramo (b).
- **m7** il punto di R-CI-13 (titolo con «R-CI-13», «avvio a mano») chiede anche «repository privato» e «regola 17»; nuova costante `NOT_KEEP_OR_DROP`: i due punti «stesso tema» di R-CI-13 e R-CI-17 dicono entrambi «toglierla lascerebbe» e uno dei due ««tenerla o toglierla»».
- **m12** una sola funzione di modulo `section(path, title)`: titolo `##` o `###`, fino al titolo successivo dello stesso livello o più alto; senza la sezione `AssertionError` con il nome. Tolti i metodi `section` e `page_section`; il test di guard la usa al posto della sua regex. Variabili locali `section` rinominate `part`.
- **I1** test nuovo `test_page_ci_commands_do_not_promise_more_than_the_code`: la sezione «I comandi che muovono la CI chiedono il permesso» non contiene «ogni comando» (tranne «ogni comando di `glab`», vero per la decisione 19) e nomina `` `gh pr comment` `` e «push».

Mutazioni (copie in `mkdtemp(prefix="tollgate-g1-")`, cancellate; script nello scratchpad), ognuna rossa sul test atteso: «I controlli del gate elencano le azioni cambiate» (m4); una riga `ok` di R-CI-04 con una voce che la skill non ha (m5); R-CI-04 con «registrata nel lockfile delle azioni vale come fissata» senza «aderisce» (m6); «repository privato» tolto dal punto 14 ovunque, «regola 17» tolta, ««tenerla o toglierla»» tolto dal punto 18, «toglierla lascerebbe» tolto dal punto 20 (m7); «ogni comando che fa partire la CI» aggiunto, `` `gh pr comment` `` tolto, titolo della sezione cambiato (I1, m12). Base verde (a parte `test_fragment_loads_through_the_loader`, che con la skill copiata altrove fallisce per costruzione).

Test: `PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_rules_ci tests.test_docs`: `Ran 58 tests … OK`, uguale con `python3.11`. Suite in `W/suite-task-5-giro1.log`: 3.11.16 `Ran 5449 tests … OK (skipped=16)`, 3.13.5 `Ran 5449 tests … OK (skipped=14)`, `exit 0`, nessun «unclosed». `git status` pulito dopo il commit.

Dubbio: l'ago «repository privato» del punto 14 è soddisfatto anche dalla sola proposta («in un repository privato lasciare spente…»); toglierlo dal costo e lasciarlo nella proposta resta verde.
