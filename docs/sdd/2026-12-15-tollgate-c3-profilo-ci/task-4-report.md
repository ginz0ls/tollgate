# Task 4, giro dell'implementatore opus (Step 1, 2, 3a e minori n1, n3, n4, n5)

Status: DONE. Niente commit, niente suite intera, niente `skills/rules-ci/SKILL.md` (Step 3b, Fable), come dice la decisione «Due mani» di `carry.md`.

## Cosa ho fatto

- **`tests/test_rules_ci.py`** (nuovo), `RulesCiTest` sulla forma di `tests/test_rules_security.py`, con `rules(text, "ci")` di `test_rules_ai`. Test del brief: `test_frontmatter`, `test_has_report_and_diff_rules`, `test_has_title`, `test_first_section_is_prima_di_scrivere`, `test_rule_ids_consecutive`, `test_every_rule_has_a_source`, `test_every_rule_names_what_is_judged`, `test_blocking_rules_judged_on_diff_or_report`, `test_blocca_lines_have_text`, `test_at_most_150_lines`, `test_cc_by_sa_sources_are_ideas_only`, `test_where_to_look_names_skills`, `test_overlaps_name_approved_rules`, `test_no_rule_restates_guard`, `test_rules_cover_catalog_minimums`, `test_area_rules_of_research_match_rules`, `test_fragment_matches_decisions`, `test_fragment_loads_through_the_loader`, `test_skill_has_no_private_data`, `test_real_repo_workflows_unchanged`. In più uno: `test_no_rule_asks_to_run_forbidden_programs` (il «Rischio» del task: nessuno span `` `actionlint …` ``, `` `act …` ``, `` `glab …` ``, `` `docker …` ``, `` `npx …` `` ecc. nella skill).
- **`templates/profiles/ci.toml`** (nuovo): i valori della decisione 1, 3, 6, 9, 10 e la `checklist` dello Step 3a alla lettera, con i commenti che dicono la fonte di ogni pattern (catalogo 2 riga `ci`, decisioni 1, 3, 6, 9 del piano, pagine di GitHub e GitLab prese da `fatti-verificati.md`).
- **`tests/test_init.py`**: `CiPrecedenceTest` (K1-K35, K40-K42 con `check` e `check_active`; K36-K39 `…_manual_blocks` su `CI_MANUAL_TOML`, solo runtime e attivi); in più `test_real_proposed_block_ignores_tollgate_files` (la frase della decisione 5 sotto la tabella: proposta `[AC, WF, SC, NW, NA]` in ordine, `active_profiles` vuoto sui file di tollgate uno per uno e tutti insieme). Righe cambiate con il commento che cita la decisione 5: P36, S25, S44 (con il runtime di `.github/workflows/security.yml` → `ci` e `src/a.py` → nessuno), albero «file spinti dalla CLI» (`ci: [.github/workflows/**, NW]`, una riga «proposto con»; gli altri tre alberi vuoti).
- **`tests/test_fragments.py`**: `test_real_fragments_load` con `ci` (agente, specialista, niente `detect`/`exclude`, `keep_paths`, `allow_prefixes == ALLOWABLE_PREFIXES`, primo pattern `root_path`), e gli altri sei con `allow_prefixes == ()`.
- **`docs/uso/comandi.md`**: sezione `### \`/tollgate:rules-ci\`` dopo `rules-security`, senza «Argomenti:» (la skill non avrà `argument-hint`), detta bozza in attesa di approvazione.
- **Minori del Task 2**: n1 sottocaso in `test_proposal_adds_tollgate_negations` (frammento `**/*.yml` con i due `allow_prefixes`, albero `config/a.yml` + `.github/actions/tollgate-x/action.yml`: `["**/*.yml", NW]` e «lo accendono 1 file: config/a.yml»); n3 `test_update_keeps_negations_without_drift` asserisce che `files/tollgate.toml` **non** c'è (senza `if`); n4 `TollgateFilesTest.test_real_ci_block_is_the_init_proposal` in `tests/test_gate_evaluate.py` (confronta `paths` e `min_level` di `CI_BLOCK_TOML` con la proposta di `init` col frammento vero per `.github/workflows/ci.yml` + `.github/actions/x/action.yml`; importa `_real_fragments_root` da `tests.test_init`); n5 tolte le due righe vuote.

## TDD

RED (prima del frammento; comando: `python3 -B -m unittest tests.test_rules_ci tests.test_fragments tests.test_init tests.test_profiles tests.test_gate_evaluate tests.test_docs`): `Ran 611 tests`, `FAILED (failures=34, errors=22)`:
- 20 errori di `tests.test_rules_ci` (skill e frammento mancanti; `test_real_repo_workflows_unchanged` già verde), 1 di `test_real_ci_block_is_the_init_proposal`, 1 di `test_real_proposed_block_ignores_tollgate_files`;
- fallimenti: `test_real_fragments_load`, P36, S25, S44, albero «file spinti dalla CLI», e i casi K che chiedono un blocco `ci`: K1, K2, K4, K5, K7, K8, K9, K10, K12, K13, K14, K15, K17, K21, K23, K24, K25, K26, K28, K29, K30, K31, K32, K33, K34, K35, K40, K41, K42.
- **già verdi, come previsto dallo Step 2**: K3, K6, K11, K16, K18, K19, K20, K22, K27 (senza blocco `ci`) e K36-K39 (blocchi a mano, runtime invariato). Verdi anche i sottocasi n1 e n3 (il codice c'è già dal Task 2).

Dopo il frammento e la sezione (stesso comando): `Ran 611 tests`, `FAILED (errors=18)`. **Rossi attesi in attesa della skill (Step 3b)**, tutti `FileNotFoundError` su `skills/rules-ci/SKILL.md`: `test_area_rules_of_research_match_rules`, `test_at_most_150_lines`, `test_blocca_lines_have_text`, `test_blocking_rules_judged_on_diff_or_report`, `test_cc_by_sa_sources_are_ideas_only`, `test_every_rule_has_a_source`, `test_every_rule_names_what_is_judged`, `test_first_section_is_prima_di_scrivere`, `test_frontmatter`, `test_has_report_and_diff_rules`, `test_has_title`, `test_no_rule_asks_to_run_forbidden_programs`, `test_no_rule_restates_guard`, `test_overlaps_name_approved_rules`, `test_rule_ids_consecutive`, `test_rules_cover_catalog_minimums`, `test_skill_has_no_private_data`, `test_where_to_look_names_skills`. Tutto il resto verde: i 42 casi K, P36, S25, S44, l'albero, `test_fragment_matches_decisions`, `test_fragment_loads_through_the_loader`, `test_real_fragments_load`, n4, `tests.test_docs` (la sezione c'è già; `test_every_skill_documented` la vedrà appena la skill esiste).

Mutazione per n1 (copia in `/tmp/tollgate-mut-…`, cancellata): togliendo `protected.is_tollgate_file` dal filtro dei candidati (`init.py:410`) il sottocaso fallisce con «lo accendono 2 file: .github/actions/tollgate-x/action.yml, config/a.yml».

## Sonda dello Step 3a (i 42 casi con il frammento scritto)

Script in scratchpad (fuori dal repo): `_real_fragments_root` con i sette frammenti veri, `init.profile_blocks` (con `detected` per K13 e K31), poi `vertical_for` e `active_profiles` su **ogni** file del caso; K36-K39 sui blocchi a mano `ci = [".github/workflows/**", ".github/actions/**"]`, `infra = ["**/*.yml"]`. Proposta nell'ordine in cui `init` la scrive. **Esito: 42 casi su 42 come nella tabella della decisione 5; nessuna differenza** (nessuna su K2, K3, K6, K19, K36-K39 né su un profilo approvato). Gli «attivi» che la tabella non scrive (K34, K35: `ci,frontend`) sono quelli dello scan pre-flight.

| Caso | Proposta | Runtime | Attivi |
|---|---|---|---|
| K1 | ci: .github/workflows/**, NW | .github/workflows/ci.yml → ci | .github/workflows/ci.yml: ci |
| K2 | ci: .github/workflows/**, NW | .github/workflows/ci.yml → ci; .github/workflows/tollgate-guard.yml → ci | .github/workflows/ci.yml: ci; .github/workflows/tollgate-guard.yml: nessuno |
| K3 | nessun blocco | .github/workflows/tollgate-guard.yml → None; .github/workflows/tollgate-run.yml → None | .github/workflows/tollgate-guard.yml: nessuno; .github/workflows/tollgate-run.yml: nessuno |
| K4 | ci: .github/workflows/**, NW | .github/workflows/tollgate-extra.yaml → ci | .github/workflows/tollgate-extra.yaml: ci |
| K5 | ci: .github/actions/**, NA | .github/actions/setup/action.yml → ci | .github/actions/setup/action.yml: ci |
| K6 | nessun blocco | .github/actions/tollgate-x/action.yml → None | .github/actions/tollgate-x/action.yml: nessuno |
| K7 | ci: .github/actions/**, NA | .github/actions/build/action.yml → ci; .github/actions/build/Dockerfile → ci | .github/actions/build/action.yml: ci; .github/actions/build/Dockerfile: ci |
| K8 | ci: /.gitlab-ci.yml | .gitlab-ci.yml → ci | .gitlab-ci.yml: ci |
| K9 | ci: services/api/.gitlab-ci.yml | services/api/.gitlab-ci.yml → ci | services/api/.gitlab-ci.yml: ci |
| K10 | ci: scripts/ci/** | scripts/ci/deploy.sh → ci | scripts/ci/deploy.sh: ci |
| K11 | nessun blocco | scripts/build.sh → None | scripts/build.sh: nessuno |
| K12 | backend: scripts/ci/routes/**; ci: scripts/ci/** | scripts/ci/routes/x.ts → backend | scripts/ci/routes/x.ts: backend,ci |
| K13 | ai: scripts/ci/review.py; ci: scripts/ci/** | scripts/ci/review.py → ai | scripts/ci/review.py: ai,ci |
| K14 | ci: scripts/ci/**; database: **/*.sql | scripts/ci/seed.sql → ci | scripts/ci/seed.sql: ci,database |
| K15 | ci: scripts/ci/**; security: scripts/ci/security/** | scripts/ci/security/scan.sh → security | scripts/ci/security/scan.sh: ci,security |
| K16 | nessun blocco | .github/workflows/README.md → None | .github/workflows/README.md: nessuno |
| K17 | ci: .github/workflows/**, NW | .github/workflows/ci.yml → ci; .github/workflows/README.md → ci | .github/workflows/ci.yml: ci; .github/workflows/README.md: ci |
| K18 | nessun blocco | .github/dependabot.yml → None; .github/CODEOWNERS → None; .github/ISSUE_TEMPLATE/bug.md → None | .github/dependabot.yml: nessuno; .github/CODEOWNERS: nessuno; .github/ISSUE_TEMPLATE/bug.md: nessuno |
| K19 | nessun blocco | .github/tollgate/bin/x.py → None; .claude/workflows/x.yml → None; docs/superpowers/tollgate-init/files/.github/workflows/ci.yml → None | .github/tollgate/bin/x.py: nessuno; .claude/workflows/x.yml: nessuno; docs/superpowers/tollgate-init/files/.github/workflows/ci.yml: nessuno |
| K20 | nessun blocco | apps/web/.github/workflows/ci.yml → None | apps/web/.github/workflows/ci.yml: nessuno |
| K21 | ci: .github/workflows/**, NW; infra: /infra/** | infra/ci/pipeline.yml → infra; .github/workflows/deploy.yml → ci | infra/ci/pipeline.yml: infra; .github/workflows/deploy.yml: ci |
| K22 | nessun blocco | src/ci/x.py → None; ci/build.sh → None; .gitlab/ci/build.yml → None | src/ci/x.py: nessuno; ci/build.sh: nessuno; .gitlab/ci/build.yml: nessuno |
| K23 | ci: .github/actions/**, NA | .github/actions/auth/action.yml → ci | .github/actions/auth/action.yml: ci |
| K24 | ci: .github/workflows/**, NW; security: src/auth/** | .github/workflows/security.yml → ci; src/auth/x.ts → security | .github/workflows/security.yml: ci; src/auth/x.ts: security |
| K25 | ci: scripts/ci/**; security: scripts/ci/middleware.ts | scripts/ci/middleware.ts → security | scripts/ci/middleware.ts: ci,security |
| K26 | ci: .github/actions/**, NA | .github/actions/ui/index.tsx → ci | .github/actions/ui/index.tsx: ci |
| K27 | nessun blocco | action.yml → None; src/index.js → None | action.yml: nessuno; src/index.js: nessuno |
| K28 | ci: scripts/ci/**; infra: scripts/ci/Dockerfile | scripts/ci/Dockerfile → infra | scripts/ci/Dockerfile: ci,infra |
| K29 | ci: scripts/ci/** | scripts/ci/test_build.py → ci | scripts/ci/test_build.py: ci |
| K30 | ai: scripts/ci/agents/**; ci: scripts/ci/** | scripts/ci/agents/run.py → ai | scripts/ci/agents/run.py: ai,ci |
| K31 | backend: scripts/ci/api.ts; ci: scripts/ci/** | scripts/ci/api.ts → backend | scripts/ci/api.ts: backend,ci |
| K32 | ci: .github/workflows/**, NW | .github/workflows/ci.yml → ci; .github/workflows/sub/notes.yml → ci | .github/workflows/ci.yml: ci; .github/workflows/sub/notes.yml: ci |
| K33 | ci: scripts/ci/**; database: /supabase/** | supabase/functions/ci/index.ts → database; scripts/ci/x.sh → ci | supabase/functions/ci/index.ts: database; scripts/ci/x.sh: ci |
| K34 | ci: scripts/ci/**; frontend: scripts/ci/components/** | scripts/ci/components/Badge.tsx → frontend | scripts/ci/components/Badge.tsx: ci,frontend |
| K35 | ci: scripts/ci/**; frontend: **/*.tsx | scripts/ci/x.tsx → ci | scripts/ci/x.tsx: ci,frontend |
| K40 | ci: .github/workflows/**, NW | .github/workflows/ci.yml → ci; .github/workflows/actions.lock → ci | .github/workflows/ci.yml: ci; .github/workflows/actions.lock: ci |
| K41 | ci: infra/.gitlab-ci.yml; infra: /infra/** | infra/main.tf → infra; infra/.gitlab-ci.yml → ci | infra/main.tf: infra; infra/.gitlab-ci.yml: ci,infra |
| K42 | ci: .github/workflows/**, NW; frontend: **/*.css | src/a.css → frontend; .github/workflows/x.css → ci | src/a.css: frontend; .github/workflows/x.css: ci,frontend |
| K36 | (solo runtime, blocchi a mano) | .github/workflows/tollgate-guard.yml → ci | .github/workflows/tollgate-guard.yml: ci,infra |
| K37 | (solo runtime, blocchi a mano) | .github/actions/tollgate-x/action.yml → ci | .github/actions/tollgate-x/action.yml: ci,infra |
| K38 | (solo runtime, blocchi a mano) | .github/workflows/deploy.yml → ci | .github/workflows/deploy.yml: ci,infra |
| K39 | (solo runtime, blocchi a mano) | tollgate.toml → None | tollgate.toml: nessuno |

## File cambiati

- nuovi (da aggiungere a git nello Step 5, prima della suite): `templates/profiles/ci.toml`, `tests/test_rules_ci.py`
- modificati: `docs/uso/comandi.md`, `tests/test_fragments.py`, `tests/test_gate_evaluate.py`, `tests/test_init.py`
- `git status` pulito da `__pycache__`; `.github/workflows/` invariato.

## Scostamenti dal piano

1. `test_frontmatter` non fissa la `description` alla lettera (il piano non la dà): vuole l'inizio «Regole di tollgate per » e la fine «le caricano in automatico gli agenti dell'area ci, non serve invocarla.», la forma delle altre sei skill di area; chiavi `["name", "description", "version"]` e `research.enforced` falso.
2. `test_has_report_and_diff_rules` chiede in più la `[blocca]` sul report dello Step 3b: testo con «actionlint» e «workflow vero/veri».
3. `test_overlaps_name_approved_rules`: il piano non dice come riconoscere una regola «su segreti, input non fidato, servizi in linea, immagini fissate o pubblicazione». Il test cerca nella riga della regola (non nella fonte) `segreto/segreti` → uno tra `R-SECURITY-10`, `R-INFRA-05`; `non fidato/a/i/e` → `R-SECURITY-12`; `in linea` o `credenziali vere` → `R-SECURITY-17`; `immagine/immagini` → `R-INFRA-09`; `pubblicazione/i` o `pubblicare` → `R-INFRA-12`; ogni id nominato è uno dei sei della decisione 12 ed esiste nella skill approvata; almeno una riga «Si sovrappone a:». Conseguenza per Fable: anche la regola del catalogo su «fork» e «segreti» (che `test_rules_cover_catalog_minimums` vuole) deve avere «Si sovrappone a:» con `R-SECURITY-10` o `R-INFRA-05`, e la regola sul prompt di un agente di IA, se dice «non fidato», con `R-SECURITY-12`.
4. `test_no_rule_restates_guard` cerca `pull_request_target`, `workflow_run`, `write-all` e «primo livello» (per la presenza di `permissions` di primo livello).
5. `test_where_to_look_names_skills`: «nessun comando» = nessun blocco ``` e nessuno span `` `<programma> …` `` dei programmi vietati in «Dove informarsi».
6. `test_cc_by_sa_sources_are_ideas_only` vuole almeno una fonte «idea di Trail of Bits» (il tema del prompt di un agente di IA della decisione 7), come il test di `security`.
7. In più del brief: `test_no_rule_asks_to_run_forbidden_programs` e `test_real_proposed_block_ignores_tollgate_files` (utili, compatibili, a basso costo).
8. n4 importa `_real_fragments_root` da `tests.test_init` dentro `tests/test_gate_evaluate.py` (nessuna classe di test importata; il caricatore non la duplica).

## Autorevisione

Completezza: Step 1, 2, 3a e n1/n3/n4/n5 fatti; Step 3b, 4, 5 no, per decisione del controller. Valori alla lettera: pattern, `allow_prefixes`, `checklist`, agenti, specialista confrontati dal test con le costanti scritte dal brief. Le asserzioni su nome utente e host guardano `is None` e non stampano il valore; le forme dei token nel test sono costruite a pezzi. Nessun `mkdtemp` nuovo nei test (solo `_real_fragments_root`, che chiude con `addCleanup`).

## Dubbi

- La sezione di `docs/uso/comandi.md` riassume i **temi** della decisione 7 prima che le regole esistano: se Fable lascia fuori un tema (per esempio i runner self-hosted o `persist-credentials`), la frase va ristretta nello Step 4. Lo stesso per la frase sulle sovrapposizioni («servizi in linea, immagini e pubblicazione»).
- La regex dei temi di `test_overlaps_name_approved_rules` è un'approssimazione sul testo: può chiedere una riga «Si sovrappone a:» a una regola che usa la parola in un altro senso (per esempio «immagine» per un'immagine di un'azione Docker, che però è proprio `R-INFRA-09`). Se a Fable serve una parola diversa, il ritocco è del test (mano opus).

## Minori fuori dal task

- `_real_fragments_root` (`tests/test_init.py:680`) usa `tempfile.TemporaryDirectory()` senza prefisso `tollgate` (codice esistente, chiuso con `addCleanup`): non l'ho toccato.

## Step 4-5

- **Sezione `/tollgate:rules-ci` ristretta** alle regole di Fable (le tre precisazioni del suo report): `persist-credentials: false` detto come consiglio senza blocco, solo dove gira il codice di una PR; per GitLab le variabili protette e le pipeline dei fork sono ciò che il report dice all'utente di impostare a mano (non si controllano nei file); aggiunti il report su chi fa partire il job (R-CI-01), i segreti non scritti né stampati (R-CI-12) e lo script che si ferma al primo comando fallito (R-CI-19); il prompt dell'agente di IA «con strumenti, permessi o credenziali» (R-CI-07); i runner self-hosted per i job che partono da una PR di un fork (R-CI-10). Il testo della skill non è stato toccato.
- **Test mirati dello Step 4** (`tests.test_rules_ci tests.test_rules_security tests.test_rules_database tests.test_rules_frontend tests.test_rules_backend tests.test_rules_ai tests.test_rules_infra tests.test_fragments tests.test_docs tests.test_init tests.test_gate_evaluate`): `Ran 857 tests`, `OK (skipped=13)`.
- `git add` dei tre file nuovi prima della suite; `git status` senza `__pycache__` né file del workspace.
- **Suite** (`W/suite-task-4.log`): Python 3.11.16 `Ran 5431 tests`, `OK (skipped=16)`; Python 3.13.5 `Ran 5431 tests`, `OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning`.
- **Commit** `e48a0d4` «tollgate C3: bozza di rules-ci, frammento del profilo ci e tabella delle precedenze», con `Co-Authored-By: Claude Opus 5.5`.
- Nota di Fable sui test, agli atti: per non far scattare le regex di `test_overlaps_name_approved_rules` ha scritto «credenziali» invece di «segreti» in R-CI-01, R-CI-06, R-CI-07. Se si vuole allentare il vincolo, la via è riconoscere il tema solo nelle regole che hanno già «Si sovrappone a:» (giro di opus, non fatto qui).

## Giro 1

Base `e48a0d4`. La skill l'ha corretta Fable (I1 su R-CI-13, m7 su R-CI-07 e R-CI-10); io non ne ho toccato il testo.

- **`docs/uso/comandi.md`** (sezione `/tollgate:rules-ci`): la frase sui segreti segue la nuova R-CI-13 («mai a un job che estrae il codice di una PR con un evento diverso da `pull_request` (un commento, un avvio a mano), che può venire da un fork»). m4: le immagini dei job per digest sono passate tra i consigli senza blocco, accanto a `persist-credentials`, «su GitHub e su GitLab»; per GitLab nell'elenco restano solo gli include fissati.
- **m1** `test_rules_cover_catalog_minimums`: ogni regola minima deve essere una regola sola, riconosciuta da `CATALOG_MINIMUMS` (`permessi` + `` `permissions` `` + `job` → R-CI-03; `SHA` + `` `uses:` `` → R-CI-04; `fork` + `segreti` → R-CI-13), e deve essere `[blocca]` con «Si giudica su: diff». Mutazioni su una copia in `/tmp/tollgate-mut-…`, poi cancellata: tolte e rinumerate R-CI-03, R-CI-04 o R-CI-13, fallisce il sottocaso giusto; tolto `[blocca]` da R-CI-04, fallisce.
- **m3** `test_no_rule_asks_to_run_forbidden_programs`: in più `RUN_REQUEST`, cioè il nome nudo di un programma vietato dopo «lancia», «lanciare», «esegui», «eseguire», «fai partire», tranne quando c'è davanti «non» (il paragrafo iniziale dice «Chi scrive non lancia actionlint»). Mutazione: aggiungere «e lancia `actionlint`» lo fa fallire.
- **m5** `test_real_trees_light_no_profile`: torna `assertEqual(got.text, "")` per gli alberi che non sono in `expected`.
- **Test mirati**: `python3 -B -m unittest tests.test_rules_ci tests.test_docs tests.test_init` → `Ran 412 tests`, `OK`.
- **Suite** (`W/suite-task-4-giro1.log`): Python 3.11.16 `Ran 5431 tests`, `OK (skipped=16)`; Python 3.13.5 `Ran 5431 tests`, `OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning`.
- **Commit** `f2590bd` «tollgate C3: R-CI-13 sul diff, criteri netti in R-CI-07 e R-CI-10, test delle regole minime», con le righe `Co-Authored-By` di Opus e di Fable.
- Non fatti in questo giro, perché non assegnati: m2 (temi delle sovrapposizioni riconosciuti dalle parole) e m6 (R-CI-03 sull'intero file, da dire nella pagina del Task 5).
