## Copertura: punti del progetto e del piano principale destinati a C3 → task

| Punto | Dove | Task o rinvio |
|---|---|---|
| Piano principale, riga C3: `skills/rules-ci/SKILL.md` | sezione 2 | Task 4, 5, 6 |
| Riga C3: pagina `docs/profili/ci.md` | sezione 2 | Task 5, 6 |
| Riga C3: frammento `templates/profiles/ci.toml` con `.github/workflows/**` esclusi i `tollgate-*`, `.gitlab-ci.yml`, `scripts/ci/**`; L2 | sezione 2 | Task 4 (decisioni 1, 2, 4) |
| Riga C3: `implementer-ci`, `reviewer-ci` | sezione 2 | Task 7 |
| Riga C3: l'eccezione per `ci` a `init.EXCLUDED_PREFIXES` | sezione 2 | Task 1 (decisione 3) |
| Riga C3: precedenze | sezione 2 | Task 4 (decisione 5) |
| Riga C3: prova reale | sezione 2 | Task 8, 9 |
| Riga C3, «Fatto quando»: pagina approvata, profilo acceso, revisione con Fable | sezione 2 | Task 6; revisione finale delle istruzioni di esecuzione |
| «C2 → C3»: `final_specialist = "tollgate:final-security"` nel frammento | sezione 3 | Task 4 |
| «C2 → C3»: come lo specialista riceve `rules-ci` | sezione 3 | Task 7 (decisione 10) |
| «C2 → C3»: le skill del revisore di `ci` | sezione 3 | Task 7 (decisione 11) |
| «C2 → C3»: `AREAS` con `ci`, `FINAL_AREAS` invariato | sezione 3 | Task 7 |
| «C2 → C3»: `R-CI-` nel paragrafo delle aree di `final-reviewer`, `finding-verifier`, e uguale in `final-database` e `final-security` | sezione 3 | Task 7 (decisione 10) |
| «C2 → C3»: `reviewer-ci` `fable`, `implementer-ci` `opus`, «Sicurezza fin dal progetto» copiata | sezione 3 | Task 7 |
| Regola 3: revisione della spec nella fetta | sezione 1 | Task 10 |
| Regola 4: l'utente approva; codice unibile con il profilo spento | sezione 1 | Task 6; decisione 16 (rinvio) |
| Sezione 6, il costo di Fable | sezione 6 | decisione 15 (stima), Task 9 (dato) |
| Sezione 7, decisione 1 (`ci` usa `final-security`) e 4 (Fable dove serve giudizio) | sezione 7 | decisioni 10, 11; «Modelli per ogni lavoro» |
| «Dopo C» 3: sovrapposizioni nella pagina del profilo nuovo | sezione 8 | Task 5 (decisione 12) |
| «Dopo C» 6: `ci` chiuso da C3 | sezione 8 | Task 6, 10 |
| «Dopo C» 9: il costo degli avversari su Fable, dato per C3 | sezione 8 | Task 9, 10 |
| «Da C2 (decisione 17)»: `ci` di C3, con `rules-ci` per `final-security` | sezione 8 | Task 7, 10 |
| «Da C2, `final-security` e la regola dell'area del file» | sezione 8 | Task 7 per `ci` (decisione 10); per le altre aree resta, motivo nella decisione 17 |
| «Da C2, la riga `Sicurezza:` senza una raccolta in `registra`» | sezione 8 | Task 8 (decisione 15) |
| «Da C2», la frase superata «I tre agenti del profilo …» delle pagine approvate | sezione 8 | rinvio (decisione 17): pagine approvate; la pagina di `ci` non la ripete (Task 5) |
| Progetto 11: `ci` costruito come `security` (Fable per giudizio, stessa approvazione) | progetto, sezione 11 | Task 4-7, «Modelli per ogni lavoro» |
| Progetto 11, scelte del 15/12/2026: prova completa; deroga sulle azioni | progetto, sezione 11 | decisione 15, Task 8-9; decisione 8, Task 3 |
| Catalogo 2.3: validazione dei workflow (actionlint) | catalogo | decisione 9 (`dod` vuoto con l'esempio nella pagina) |
| Catalogo 4: regole minime di `rules-ci` (permessi espliciti e minimi, azioni fissate per SHA, nessun segreto nei `pull_request` da fork, niente `pull_request_target` con checkout del codice della PR) | catalogo | Task 4 (decisione 7: le prime tre come regole, `test_rules_cover_catalog_minimums`); l'ultima resta a guard su GitHub (decisione 17), in «Da decidere tu» (Task 5) e nella riga 4 del catalogo (Task 10) |
| Pagina approvata di `infra`, punto 5 (workflow e azioni senza profilo, scelta dell'utente) e le frasi superate di `infra` e `frontend` | pagine approvate | decisione 1; «Da decidere tu» (Task 5, `test_page_names_the_infra_choice`); voce 3 di «Dopo C» (Task 10) |
| Sicurezza fin dal progetto: i comandi che muovono la CI con le credenziali dell'utente | progetto 11 (sicurezza in ogni lavoro) | decisione 19, Task 3 |
| Catalogo 5, nota 1: i workflow del progetto sono del profilo `ci`, guard rifiuta quelli che pubblicano stati falsi | catalogo | decisione 7, Task 5 (pagina) |

