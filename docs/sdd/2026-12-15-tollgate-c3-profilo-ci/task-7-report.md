# Task 7, primo tempo (opus): report

**Status:** DONE (primo tempo dei tre). Niente suite intera, niente commit, come da ruling.

## Cosa ho fatto

### Step 1: test che falliscono
- `tests/test_manifest.py`
  - `AREAS` con `ci`. `FINAL_AREAS` resta `("database", "security")`, con un commento: `ci` usa `final-security`.
  - Costante nuova `FINAL_SKILLS`: per `final-security` si attende `[rules-base, rules-security, rules-ci]`, con il commento che cita la decisione 10. La usa `test_code_agents_preload_rules_base`. Per i due agenti di `ci` l'attesa `[rules-base, rules-ci]` viene dal ciclo su `AREAS`.
  - Costante nuova `CI_FORBIDDEN`: i tredici programmi della Global Constraints di C3.
  - `test_agent_models_by_role`: in più due asserzioni esplicite, `reviewer-ci` su `fable` e `implementer-ci` su `opus`.
  - Coprono già `ci` attraverso `AREAS`: `test_area_agents_derive_from_generic`, `test_area_agents_attribution`, `test_area_agents_name_area_rules`, `test_security_by_design_in_every_implementer`, `test_reviewers_check_security_line` e `test_final_reviewers_leave_report_rules_of_areas` (`r-ci-` in `final-reviewer.md` e in `finding-verifier.md`).
  - `test_final_reviewers_leave_report_rules_of_areas`: in più il controllo che la riga del paragrafo delle aree sia identica in `final-database.md`, `final-security.md` e `final-reviewer.md`. Lo controllava già, in modo indiretto, `test_area_agents_derive_from_generic`; ora la richiesta del brief è scritta in chiaro.
  - `test_final_security_reviews_by_risk`: tolte le due asserzioni di assenza (`rules-ci` e `R-CI-`).
  - Nuovo `test_final_security_reviews_ci`. Controlla:
    - la `description` contiene `\bsecurity\b` e «workflow»;
    - c'è una sola «## Area `ci`», ed è la sezione subito dopo «Area `security`»;
    - la sezione contiene «rules-ci», «chi apre una PR» e «Profili attivi con questo specialista»;
    - c'è una frase con «`R-CI-…`» e «solo con `ci`», e una con «`R-SECURITY-…`» e «solo con `security`»;
    - gli id `R-CI-NN` nominati sono almeno uno, e tutti tra le regole che la skill segna «Si giudica su: diff»;
    - nessuna frase contiene «si giudicano sul report».
  - Nuovo `test_final_security_area_security_is_conditional`. La prima frase di «Area `security`» contiene «Profili attivi con questo specialista» e «`security`», nessun id numerato e nessuna delle due formule «si giudicano sul …» (D4 b).
  - Nuovo `test_real_ci_agent_names_forbidden_tools`. Nella sezione «Area `ci`» dell'implementatore cerca ogni programma di `CI_FORBIDDEN` tra accenti gravi, poi «credenziali vere», «workflow veri», «<programma> verify» e «Non lanci».
  - Un metodo statico `_sentences` divide le frasi come fa `test_area_agents_name_area_rules`.
- `tests/test_finalreview.py`
  - `real_toml` adattato come dice D3: copia `final-<area>.md` solo se esiste, poi l'agente dichiarato in `final_specialist` dal frammento (letto con `tomllib`).
  - Costanti nuove `CI_SEC_TOML` (`ci` senza `checklist`, `security` con la `checklist`, tutti e due su `probe:final-security`) e `PROFILES_HEADING`.
  - Test nuovi: `test_final_brief_names_checklist_profile`, `test_final_brief_lists_specialist_profiles_without_checklist` (con la sezione dei profili prima della lista di controllo), `test_reviewer_brief_has_no_specialist_profiles`, `test_real_ci_specialist_in_l2`, `test_real_ci_only_final_brief_has_ci_checklist_only`, `test_real_ci_and_security_one_specialist_two_checklists` e `test_real_ci_specialist_not_in_l1`. Il workflow dei test è un testo di prova: `.github/workflows/ci.yml` con `permissions: contents: read`.
- `tests/test_brief.py`: nuovo `test_final_brief_renders_specialist_profiles`. Controlla:
  - la sezione sta dentro il recinto ed è prima della lista di controllo;
  - un nome con un a capo seguito da «## Verdetto» e un nome con tre apici inversi restano dentro un recinto da quattro;
  - con la lista vuota, o senza l'argomento, la sezione non c'è.
- `tests/test_init.py`: `test_real_ci_proposes_final_specialist`, sul modello di quello di `security`.
- `tests/test_taskcmd.py`: le costanti `CI_BLOCK`, `CI_TOML` e `CI_SECURITY_TOML`, più `test_ci_task_routed_to_area_agents` e `test_ci_and_security_task_goes_generic`.
- `tests/test_check_task_verdict.py`: la classe `CiProfileTest`, con `test_ci_profile_blocking_rule_changes`, `test_ci_profile_non_blocking_rule_approves` e `test_security_rule_with_only_ci_active_is_blocking`. L'ultimo documenta il fatto della decisione 10.
- `tests/test_wrapper.py`: in `test_readonly_list_matches_config_and_agents` un `assertIn("tollgate:reviewer-ci", listed)`.
- `tests/test_rules_ci.py`, minore s1: nuovo `test_lockfile_exception_stays_in_one_sentence`, poi la correzione (sotto).

### Step 2: RED
Comando: `python3 -B -m unittest tests.test_manifest tests.test_wrapper tests.test_taskcmd tests.test_finalreview tests.test_brief tests.test_init tests.test_check_task_verdict tests.test_rules_ci`, con l'esito in `W/task-7-red.log`: 774 test, 9 failures e 18 errors, tutti attesi.
- Gli errori vengono dagli agenti di `ci` che non esistevano ancora e da `specialist_profiles`, che non era un campo.
- I fallimenti sono questi: le skill di `final-security`, `r-ci-` assente, le liste senza «`<profilo>`:», le due sezioni nuove, l'elenco in sola lettura.
- `test_readonly_list_matches_config_and_agents` era già rosso prima che l'agente esistesse, per via dell'`assertIn` esplicito che ho aggiunto. Senza quella riga diventa rosso solo con `reviewer-ci` presente e non elencato, come dice lo Step 2.
- `test_lockfile_exception_stays_in_one_sentence` aveva 6 sottocasi rossi, in un giro a parte: le cinque frasi spezzate e «v. Sopra».
- Restano verdi fin da subito, come atteso: `test_ci_task_routed_to_area_agents`, `test_ci_and_security_task_goes_generic` e i tre di `CiProfileTest`. L'instradamento e `verdicts` non cambiano (Global Constraints); quei test fissano il comportamento.

### Step 3: la mia parte
- `bin/tollgate_analysis/brief.py`: `FinalBrief.specialist_profiles: list[str] = field(default_factory=list)`, in coda (D5). La sezione «## Profili attivi con questo specialista» passa per `_bullets` e si rende prima di «## Lista di controllo dell'area», solo se la lista non è vuota.
- `bin/tollgate_flow/finalreview.py` (`_final_brief`): le voci sono ``f"`{n}`: {checklist}"``, e `specialist_profiles=[] if agent == REVIEWER else mine`. Come dice D5, le voci «`<profilo>`: <testo>» compaiono anche nel brief di `final-reviewer`, perché lì `mine = names`. Lo prova `test_reviewer_brief_has_no_specialist_profiles`.
- `hooks/run`: `READONLY_TYPES` e `bin/tollgate_core/config.py` (`readonly_agents`) hanno ora `tollgate:reviewer-ci`, subito dopo `reviewer-security`.
- `agents/implementer-ci.md`: copia di `implementer.md`. Cambiano `name` e `description` (che dice «area ci» e cosa copre), `skills: [rules-base, rules-ci]`. Gli strumenti, il modello e `maxTurns` sono quelli del generico. «## Area `ci`» con un segnaposto sta tra «Informati prima di scrivere» e «Il lavoro», come in `implementer-security`.
- `agents/reviewer-ci.md`: copia di `task-reviewer.md`. Cambiano `name` e `description`, `tools` ha in più `WebFetch` e `skills` è `[rules-base, rules-ci]`, senza `rules-security` (decisione 11). «## Area `ci`» con un segnaposto sta prima di «Standard del revisore (8.6)».
- `agents/final-security.md`: la `description` («Specialista della revisione finale per sicurezza e workflow, nelle aree security (…) e ci (…) … con le regole rules-security e rules-ci …») e `skills: [rules-base, rules-security, rules-ci]`. Il segnaposto della frase di condizione sta in testa a «Area `security`», e «## Area `ci`» con il suo segnaposto subito dopo quella sezione. Nel paragrafo delle aree c'è `le R-CI-… che rules-ci`.
- `agents/final-reviewer.md`, `agents/final-database.md` e `agents/finding-verifier.md`: lo stesso cambio del paragrafo delle aree, con lo stesso testo nei tre revisori finali.
- `docs/uso/comandi.md`. In `/tollgate:execute` c'è la frase di `ci`: agenti, `rules-ci` senza quelle di `security`, i programmi vietati, niente credenziali vere né workflow o pipeline veri, le prove da `verify` (actionlint solo se l'utente lo mette nel `gate`). In `/tollgate:finish` ci sono:
  - `ci` con `tollgate:final-security`;
  - lo sguardo su chi apre una PR;
  - il brief che dice quali profili sono attivi;
  - con `security` e `ci` un solo specialista con due voci, ognuna con il nome del suo profilo;
  - la frase «tutti e due gli specialisti», resa esplicita (`database` più uno degli altri due).

  Ho toccato solo quelle frasi.
- Minore s1 (`tests/test_rules_ci.py:366-371`): `_SAME_SENTENCE` chiude la frase a ogni punto seguito da uno spazio, qualunque cosa venga dopo. Un punto senza spazio dopo, come quello di `actions.lock`, non la chiude. Non la chiude nemmeno il punto di un'abbreviazione (`v.`, `es.`, `cfr.`, `ecc.`, con `_ABBREVIATION_DOT` e lookbehind a larghezza fissa). Così il caso m3 del Task 6 («v. sopra») resta come prima, e si chiude anche il resto di N1 («v. Sopra»). `test_removed_sources_are_not_in_the_skill` resta verde sul testo vero di R-CI-04.

## GREEN (parziale, in attesa di Fable)
Stesso comando, con l'esito in `W/task-7-tempo1.log`: 774 test e **5 failures**, tutti in `tests.test_manifest`, tutti per i segnaposto. Gli altri sono verdi.
In più ho lanciato `tests.test_docs`, perché ho toccato `comandi.md`: verde. La prova rapida con `python3.11` su `test_brief`, `test_rules_ci` e `test_manifest` dà gli stessi 5 rossi.

Rossi attesi, con ciò che ogni test chiede al testo di Fable:
1. `test_area_agents_name_area_rules` (`implementer-ci`). Nella sezione «## Area `ci`» (una sola) servono «rules-ci» e `R-CI-`. Serve una sola frase con «sul tuo report» che nomini esattamente `R-CI-01`, `R-CI-02`, `R-CI-17`, `R-CI-20` e `R-CI-21`.
2. `test_area_agents_name_area_rules` (`reviewer-ci`). La sezione nomina tutti i 21 id `R-CI-NN`. Serve una sola frase con «si giudicano sul report» con esattamente i cinque qui sopra. Serve una sola frase con «si giudicano sul diff» con esattamente le altre sedici (dal 03 al 16, il 18 e il 19). Servono anche «WebFetch», «dati non fidati», «senza modifiche» e «si segnala una volta sola».
3. `test_real_ci_agent_names_forbidden_tools` (`implementer-ci`). Nella sezione servono, ognuno tra accenti gravi, `actionlint`, `act`, `docker`, `node`, `npm`, `npx`, `pnpm`, `yarn`, `bun`, `bunx`, `deno`, `gitlab-runner` e `glab`. Servono poi «credenziali vere», «workflow veri», «<programma> verify» e «Non lanci».
4. `test_final_security_area_security_is_conditional`. La prima frase di «Area `security`» contiene «Profili attivi con questo specialista» e «`security`». Non contiene id numerati né «si giudicano sul diff» o «si giudicano sul report».
5. `test_final_security_reviews_ci`. La sezione «Area `ci`» viene subito dopo «Area `security`». Contiene «rules-ci», «chi apre una PR» e «Profili attivi con questo specialista». Ha una frase con «`R-CI-…`» e «solo con `ci`», e una con «`R-SECURITY-…`» e «solo con `security`». Nomina almeno un id `R-CI-NN`, tutti tra quelli sul diff, e nessuna frase contiene «si giudicano sul report».

Vincoli che oggi sono verdi e che il testo di Fable non deve rompere:
- `test_area_agents_name_area_rules` (`final-security`). Gli id `R-SECURITY-NN` della sezione «Area `security`» restano quelli giudicati sul diff, con una sola frase «si giudicano sul diff». La sezione finisce al primo `\n## `, e «## Area `ci`» la chiude.
- `test_final_security_reviews_by_risk`. Nella sezione «Area `security`» le parole del rischio vengono prima di «si giudicano sul diff».
- `test_security_by_design_in_every_implementer`. In «Area `ci`» non vanno id numerati né le formule del report e del diff fuori dalla sezione «Sicurezza fin dal progetto»; questa sezione è già copiata dal generico.
- `test_area_agents_derive_from_generic`. Ogni paragrafo del generico c'è già.

## Segnaposto per Fable (`<!-- FABLE: … -->`)
1. `agents/implementer-ci.md`, sezione «## Area `ci`»: come si riconosce un file di CI, `rules-ci` nel contesto, la frase sul report con le cinque regole e cosa scrivere in `done`, i programmi vietati, niente credenziali vere né workflow o pipeline veri, le prove da `<programma> verify`. Test: 1 e 3.
2. `agents/reviewer-ci.md`, sezione «## Area `ci`»: test 2. Niente id `R-SECURITY-` numerati (decisione 11).
3. `agents/final-security.md`, la frase di condizione in testa a «## Area `security`»: test 4.
4. `agents/final-security.md`, sezione «## Area `ci`»: test 5.

Nei segnaposto ho evitato apposta le formule e le parole che i test contano: un segnaposto non fa diventare verde nessun test. Per il test 3 le avevo scritte per intero e il test era verde col solo segnaposto; le ho tolte.

Per la fase di Fable (da `carry.md`): s2 (`docs/profili/ci.md:150`, `gh project`) e la frase di `docs/profili/ci.md:103` al presente. Non le ho toccate.

## File cambiati
`agents/implementer-ci.md` (nuovo), `agents/reviewer-ci.md` (nuovo), `agents/final-security.md`, `agents/final-reviewer.md`, `agents/final-database.md`, `agents/finding-verifier.md`, `bin/tollgate_analysis/brief.py`, `bin/tollgate_flow/finalreview.py`, `bin/tollgate_core/config.py`, `hooks/run`, `docs/uso/comandi.md`, `tests/test_manifest.py`, `tests/test_wrapper.py`, `tests/test_taskcmd.py`, `tests/test_finalreview.py`, `tests/test_brief.py`, `tests/test_init.py`, `tests/test_check_task_verdict.py`, `tests/test_rules_ci.py`.
I due file nuovi non sono ancora in git: vanno aggiunti con `git add` prima della suite, nel terzo tempo.

## Scostamenti dal piano
- `test_wrapper.py`: l'`assertIn` esplicito fa diventare rosso `test_readonly_list_matches_config_and_agents` anche prima che l'agente esista, non «solo quando `reviewer-ci` esiste senza le voci» come dice lo Step 2. Il test di uguaglianza fra i tre elenchi resta com'era.
- `test_final_security_reviews_ci`: per gli id `R-CI-NN` controllo che siano un sottoinsieme non vuoto delle regole sul diff, alla lettera del brief («ogni id … è una regola … con Si giudica su: diff»). Non chiedo l'uguaglianza che vale per «Area `security`». Se il controller vuole che la sezione nomini tutte le regole sul diff, basta cambiare `assertLessEqual` in `assertEqual`.
- In `/tollgate:finish` ho riscritto la frase «Se il lavoro tocca tutti e due i profili…», che con tre profili era ambigua.

## Autorevisione
- Il brief e `carry.md` sono coperti per il primo tempo: D3, D4 (a, b, c, d, rispettati dalle parti mie), D5, l'elenco in sola lettura e s1.
- Niente extra: `FINAL_AREAS` e il codice di `profiles`, `verdicts` e `task_routing` non cambiano.
- Gli strati restano rispettati: `brief.py` non importa niente di nuovo.
- Nessun programma vietato e nessuna rete. Nei test solo testi di prova.

## Dubbi
- La `description` di `final-security` dice «per sicurezza e workflow, nelle aree security (…) e ci (…)». È lunga, ma come le altre.
- `test_check_task_verdict` e `test_taskcmd` di `ci` sono verdi da subito: il comportamento non cambia, i test lo fissano.

## Step 4-5 (terzo tempo, opus)

- Segnaposto `FABLE:` rimasti in `agents/` e `docs/`: nessuno. Il testo di Fable non l'ho cambiato.
- Dubbio 2 di Fable accolto (utile e a basso costo). In `test_final_security_reviews_ci` gli id `R-CI-NN` nominati devono essere tutte e sole le regole sul diff (`assertEqual(named, on_diff)`), come per «Area `security`». Il testo di Fable lo regge già.
- Test del task (gli 8 file più `tests.test_docs`): 794 test, OK (4 skipped, quelli di prima dell'approvazione).
- `claude plugin validate --strict .`: «Validation passed», uscita 0. Gli avvisi sono quelli di sempre (`bin/`, icona, README) e non cambiano l'esito.
- `git add` dei due agenti nuovi prima della suite. In `git status` nessun `__pycache__` e nessun file del workspace.
- Suite `PYTHONWARNINGS=error::ResourceWarning tests/run` (`W/suite-task-7.log`): `exit 0`. Python 3.11: 5474 test, OK (skipped=20). Python 3.13: 5474 test, OK (skipped=18). Nessun «unclosed». I rossi di carico noti non sono comparsi.
- Commit `04213af` «tollgate C3: agenti implementer-ci e reviewer-ci, rules-ci nello specialista final-security», con le righe `Co-Authored-By` di Opus 5.5 e Fable 5.2. Worktree pulito.
