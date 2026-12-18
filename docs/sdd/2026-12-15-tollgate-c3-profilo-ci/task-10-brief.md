### Task 10: Revisione 42 della spec, catalogo, progetto di C, piano principale

**Files:**
- Modify: `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, `docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md`, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md` (stato), `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`

**Rischio:** una spec o un catalogo che promettono più del codice del ramo (lo controlla la revisione finale, voce per voce).

- [ ] **Step 1: Revisione 42 della spec del nucleo.** 6.3 (agenti `-ci`, tabella K1-K42 come le tabelle P, Q e S, le righe P36, S25, S44 cambiate, i file di tollgate mai proposti con le negazioni), 7.1 e 7.3 (`reviewer-ci` di sola lettura), 8.2 (`ci_globs` con `.github/actions/**`, riga 1461), 8.3 (la deroga `ci` sulle azioni), 8.5 (i comandi di `gh` e `glab` della decisione 19), 8.7 (`dod` di `ci` vuoto, l'esempio di actionlint con `uncounted`), 9.2 (`ci` e guard, decisione 7), 10 (`final-security` con `rules-ci`, la riga «Profili attivi con questo specialista», le voci «`<profilo>`: <testo>»), 11.2 e 11.4 (forma `root_path`, `allow_prefixes`, frammento `ci`, negazioni dei file di tollgate), 16 (fatti delle pagine ufficiali con la data), versione 0.4.0 dove la spec la cita, riga 42 della sezione 20.
- [ ] **Step 2: Catalogo.** Riga `ci` di 2 (pattern veri, `.github/actions/**` aggiunto), 2.1 (`reviewer-ci` senza `rules-security`, con la decisione 11; specialista con `rules-ci`), 2.3 (`dod` vuoto con l'esempio), 4 (fonti vere: licenze e date; la regola minima su `pull_request_target` con checkout lasciata a guard, decisione 17), 5 nota 1 (guard e `ci`).
- [ ] **Step 3: Progetto di C e piano principale.** Stato in testa; riga C3 della sezione 2 (`unita su main il <data> (<commit>)`); riga «C2 → C3» della sezione 3 con i nomi reali; sezione 8 con la decisione 17 (rinvii chiusi e aperti, con le tre frasi di pagine approvate superate nella voce 3 di «Dopo C») e i minori della revisione finale.
- [ ] **Step 4: Suite completa e commit.** `tests/run` e `PYTHONWARNINGS=error::ResourceWarning tests/run` verdi, nessun «unclosed database». Commit «tollgate C3: spec rev 42, catalogo, progetto e piano principale».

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

## Verifica delle fonti (scrittura del piano)

Tre verificatori su **Fable**, in sola lettura, con `WebFetch` sulle pagine ufficiali e sui repository delle fonti, il 15/12/2026; la copia locale di `ci-cd-and-automation` con il suo `LICENSE` letta dalla sessione di scrittura. `WebFetch` dà un riassunto della pagina: le frasi da citare alla lettera e i fatti «da riverificare» si riaprono nel Task 4, Step 0. Il giro 1 della revisione del piano ha ricontrollato licenze e fatti sui rapporti (rilievi m3 e m4, corretti).

| Verifica | Chi | Data | Esito | Cosa non è confermato |
|---|---|---|---|---|
| GitHub Actions (permessi, eventi, `pull_request_target`, azioni di terzi, iniezione, runner, workflow riusabili, azioni del progetto, `actions/checkout`) | verificatore Fable | 15/12/2026 | i fatti della tabella «Fatti verificati» confermati sulle pagine citate | da quando vale il predefinito ristretto del token; la formula «SHA completo come unico riferimento immutabile» (la guida dice che gli SHA sono immutabili e più affidabili dei tag); `persist-credentials` e la scrittura in `GITHUB_ENV`/`GITHUB_OUTPUT` non sono nella guida di sicurezza (il primo sta nel README di `actions/checkout`); «un'azione locale gira con lo stesso token del job» si ricava (ogni azione legge `github.token`), non è scritto; da riverificare: lockfile `actions.lock`, `uses: $/percorso`, `actions/checkout` v7, data della regola predefinita su `pull_request_target` |
| GitLab CI/CD e actionlint | verificatore Fable | 15/12/2026 | confermati (percorso di `.gitlab-ci.yml`, `include`, sicurezza delle pipeline, pipeline delle merge request dai fork, variabili protette; actionlint: cosa controlla, codici d'uscita, installazione, licenza MIT © 2021 rhysd) | che actionlint non serva la rete: non c'è una frase esplicita (i dati delle azioni popolari sono nel programma) |
| Fonti di terzi: `gha-security-review` (getsentry), `agentic-actions-auditor` (Trail of Bits) | verificatore Fable | 15/12/2026 | licenze confermate: Apache-2.0 (© 2025 Functional Software, Inc. dba Sentry, nessuna licenza propria della skill); CC BY-SA 4.0 (senza titolare né anno) | i file sotto `references/` delle due skill, non aperti (nel Task 4, Step 0, il controller ne fa le copie o le schede) |
| `ci-cd-and-automation` (agent-skills 0.6.9) | sessione di scrittura, copia locale | 15/12/2026 | MIT, © 2025 Addy Osmani | nessuno |

## Revisione del piano

Giri di un revisore su Fable, in sola lettura e a contesto pulito, con le regole di cautela nel brief; a ogni giro rifà la sonda della decisione 5 sulla copia `git archive` di `main` con i frammenti veri. I minori si correggono; un giro si chiude «pronto» solo con 0 critical e 0 important.

| Giro | Data | Critical | Important | Minor | Esito | Cosa è cambiato |
|---|---|---|---|---|---|---|
| 1 | 15/12/2026 | 0 | 6 | 12 | non pronto | I1: tolto il punto (c) della decisione 4 (il controllo del livello gira solo sui rami `tg/*`, il PR di aggiornamento sta su `tollgate-config/*`; `active_profiles` applica già le negazioni): restano la proposta senza file di tollgate e le negazioni, anche in `_drift`; runtime e Q18 invariati, K2, K36, K37 riscritti, sonda rifatta alla lettera (42 casi su 42, 6 rossi attesi sui test esistenti). I2: `tests/test_docs.py` nel Task 3. I3: actionlint `uncounted` e `setup` nella decisione 9 e nella pagina. I4: la riga «Profili attivi con questo specialista» (`FinalBrief.specialist_profiles`), la condizione in testa ad «Area `security`», i test senza `checklist`. I5: il punto 5 di `infra` e le tre frasi superate in decisione 1, 17, «Da decidere tu», Task 10, Copertura. I6: decisione 19 e Task 3 (`gh run rerun` e simili, `glab`). Minori: m1 sonda alla lettera; m2 negazioni in `_drift`; m3 fonte dei runner; m4 riga di F3.7 e variabili protette di GitLab; m5 regola su `pull_request_target` a guard, detta; m6 test con parole intere e attese chiuse; m7 riga «Rischio:» in ogni task; m8 Mappa, Task 3 e Review Focus allineati; m9 «tre con `rules-base`»; m10 id `R-CI` legati alla skill; m11 K40-K42 e costi della decisione 1; m12 tabella della verifica delle fonti e righe dei Fatti |
| 2 | 15/12/2026 | 0 | 2 | 14 | non pronto | I1: con la skill approvata cambia anche `HintsTest.test_existing_workflow_violations_listed`: nominato nella decisione 5, dato al Task 6, e lo scan rifà la sonda con una skill finta approvata e `tests/run` intera. I2: la pagina della 0.4.0 dice cosa cambia davvero (proposte e negazioni, deroga sulle azioni, comandi della CI). Minori: decisione 19 nella variante del rinvio; frase di condizione e `finding-verifier` nella cautela sugli agenti; strati con `init` che importa `protected`; brief con 1-19 e la riga «Profili attivi»; Files del Task 7 con `brief.py` e `tests/test_brief.py`; righe 573 e 781 di `init.py`; ordine vero dei percorsi proposti; prova per rappresentante detta nella decisione 4; `_drift` propone la negazione mancante (`test_drift_proposes_missing_negation`); nomi dei profili con `_bullets`; `R-CI-…` solo con `ci` attivo; `test_has_report_and_diff_rules`; SHA di `actions/checkout` da `gate/workflows/PINS`. Da verificare chiusi: versione 0.4.1 se il profilo entra con un secondo merge dopo un rinvio; la deroga nella prova reale si dà e si ripete il passo, senza rendere l'esito composito |
| 3 | 15/12/2026 | 0 | 1 | 9 | non pronto | I1: la sezione `/tollgate:init` di `docs/uso/comandi.md` (forme dei percorsi, file di tollgate, workflow e azioni) cambia nei Task 1, 2 e 6, con tre test in `tests/test_docs.py`, e il commento di `fragments.py`. Minori: test dello SHA di `actions/checkout` contro `PINS` nel Task 8; versione 0.4.1 nel Task 7, nelle istruzioni e nel brief; eccezione della deroga nelle «Ripetizioni»; scan con la copia resa repo e i rossi d'ambiente; rappresentante senza barra iniziale e negazione mancante decisa con `match_any`; forma della riga di deriva e test nel Review Focus 1; Goal con quattro cose; le uscite di `WebFetch` dette riassunti in `FONTI.md` |
| 4 | 15/12/2026 | 0 | 0 | 7 | **Pronto** | Correzioni dei giri 2 e 3 provate alla lettera (42 casi K su 42; 6 rossi, 7 con la skill finta approvata; nessun rosso nuovo con due agenti `-ci` finti). Minori corretti dopo il giro: le altre frasi della sezione `/tollgate:init` (forme nominate una per una, `keep_paths` anche di `ci`); la frase del Task 2 detta come proposta, non come runtime; la decisione 4 allineata a `match_any` e alle quattro negazioni; `docs/profili/ci.md` con `0.4.1` nel caso del rinvio; `gha-security-review` come scheda nel punto (c); la fermata `piano rotto` con i test che il piano nomina. Il settimo (la sonda di lavoro con la formula vecchia) non tocca i documenti |
