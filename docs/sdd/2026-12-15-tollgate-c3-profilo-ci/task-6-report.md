# Task 6: rules-ci approvata dall'utente (report dell'implementatore opus)

**Status:** DONE_WITH_CONCERNS (la corsa della suite è uscita con `exit 1` per tre rossi di carico, solo con python3; vedi «Suite»).
**Commit:** `3a66303` tollgate C3: rules-ci approvata dall'utente (righe `Co-Authored-By` di opus e di Fable: la frase q1 è di Fable).

## Cosa ho fatto

Step 1 era già chiuso dal controller (risposta «approvate», data 2026-12-16, tutte le 24 proposte come sono).

**Step 2, i test che falliscono.**
- `tests/test_rules_ci.py`:
  - `APPROVED = "2026-12-16"`; `test_frontmatter` invertito (chiave `approved` dopo `version`, `research.enforced` vero).
  - Nuovi: `test_page_approval_date_matches_skill`, `test_approved_skill_leaves_no_pending_decisions` (pagina e rapporto), `test_approved_page_has_no_pending_sections`, `test_page_records_the_choices` (24 punti, `Costo:`, proposta uguale alla costante `PROPOSALS`, «Hai approvato la proposta.», «Su ventiquattro punti», «tutti e ventiquattro», introduzione «cosa hai deciso su ventiquattro punti dubbi» e «Le regole sono approvate e il profilo si può accendere.»), `test_commands_page_says_approved` (la data nella sezione `/tollgate:rules-ci` di `comandi.md`, nessuna «bozza»), come in `test_rules_security`.
  - `PROPOSALS`: copiato da `W/task-5-proposte.md`. Ho verificato con uno script che le 24 righe «Proposta:» di quel file, a spazi normalizzati, sono uguali alla costante (`24 True`).
  - I controlli dei punti sono passati in due metodi, `check_choice_points` e `check_infra_choice`. Valgono prima dell'approvazione su «Da decidere tu» e dopo su «Cosa hai deciso»: i casi K/P, i punti dello Step 3, le domande sulle sovrapposizioni, «difetto diverso», «scelta nostra» con i fatti e il punto 5 di `infra`.
  - **q2:** `LOCKFILE_EXCEPTION` prende `lockfile` o `actions\.lock`, nella stessa frase. Una frase finisce con un punto seguito da uno spazio, quindi il punto di `actions.lock` non la chiude: `(?:[^.]|\.(?!\s))*?`. Prova: le due forme del rilievo N2, «registrata nel lockfile delle azioni vale come fissata» e «vale come fissata se è nel file actions.lock» scattano. «il lockfile esiste. Un'azione vale come fissata…» (due frasi) non scatta. Il testo vero di R-CI-04 non scatta.
  - **q3:** in `test_where_to_look_names_skills` ora c'è `assertTrue(informarsi.strip(), "la sezione «## Dove informarsi» è vuota")`, perché `section` solleva da sé quando la sezione manca. Il ciclo su `REPORT_SECTIONS` di `test_sources_report_covers_every_rule` chiama `section(SOURCES, title)`, che fallisce con il nome della sezione. Non ripete più a mano il controllo dei titoli.
- `tests/test_fragments.py`: `test_real_ci_fragment_approved`.
- `tests/test_docs.py`: `test_init_section_says_only_ci_takes_workflows`. Controlla le due frasi nuove e l'assenza delle due vecchie.

RED, con `python3 -B -m unittest tests.test_rules_ci tests.test_fragments tests.test_docs`: `Ran 106 tests`, `FAILED (failures=10, errors=2)`, tutti test nuovi o invertiti:
- `test_frontmatter` e `test_page_approval_date_matches_skill` (ERROR, manca `approved`);
- `test_approved_page_has_no_pending_sections`, `test_approved_skill_leaves_no_pending_decisions` (ci.md e ci-fonti.md), `test_commands_page_says_approved`, `test_page_records_the_choices`;
- `test_real_ci_fragment_approved`;
- i quattro sottocasi di `test_init_section_says_only_ci_takes_workflows`.

**Step 3, l'approvazione.**
- `skills/rules-ci/SKILL.md`: solo `approved: 2026-12-16` dopo `version: 1`. Il testo delle regole non cambia.
- `docs/profili/ci.md`:
  - introduzione nella forma di `security.md` («cosa hai deciso su ventiquattro punti dubbi. Le regole sono approvate e il profilo si può accendere.»), poi la riga «Approvata dall'utente il 2026-12-16.»;
  - «## Da decidere tu» diventa «## Cosa hai deciso», con l'introduzione al passato come in `security.md` («Hai approvato la proposta in tutti e ventiquattro, il 16 dicembre…»);
  - in ogni punto, dopo la riga «Proposta:», una riga «Hai approvato la proposta.» con la stessa rientranza;
  - la sezione «Come rispondere», con il rinvio, è uscita: la pagina finisce con «Regole tolte dalla verifica», come `security.md`;
  - i tre rimandi «(punto N di «Da decidere tu»)» nel corpo (righe 59, 105, 109 di prima) ora dicono «Cosa hai deciso».
- `docs/profili/verifiche/ci-fonti.md`: i cinque rimandi a «Da decidere tu» diventano «Cosa hai deciso». È la sola correzione, e serve a `test_approved_skill_leaves_no_pending_decisions`.
- `docs/uso/comandi.md`:
  - sezione `/tollgate:rules-ci`: «Le regole sono approvate dall'utente (2026-12-16): `init` propone il profilo `ci` dove trova file del progetto sotto `.github/workflows/` o `.github/actions/` (non quelli di tollgate), un file `.gitlab-ci.yml` o file sotto `scripts/ci/`.» Prende il posto della frase sulla bozza.
  - sezione `/tollgate:init`: le due frasi del piano, alla lettera.
- Dopo lo Step 3, nei test mirati, è diventato rosso solo `HintsTest.test_existing_workflow_violations_listed`: `lint.yaml` compare nella riga «lo accendono 2 file» della proposta di `ci`. È il rosso previsto dalla decisione 5. L'asserzione `assertNotIn("lint.yaml", …)` ora guarda solo la sezione «## Workflow già presenti che violano le regole di `guard`», con un commento che cita la decisione 5. Nella stessa sezione ho aggiunto `assertIn(".github/workflows/ci.yml", violations)`, così il taglio non diventa vuoto senza che nessuno se ne accorga. `tollgate-extra` resta controllato su tutto il testo. Non è comparso nessun altro rosso fuori dallo scan.

**Step 4, verifica.**
- `claude plugin validate --strict .`: `✔ Validation passed`, uscita 0. C'è un avviso sull'icona mancante, che non cambia l'esito ed è indipendente dal task.
- `python3 -B -m unittest tests.test_rules_ci tests.test_fragments tests.test_docs tests.test_init`: `Ran 478 tests`, `OK (skipped=4)`. I 4 saltati sono i test «solo prima dell'approvazione» di `RulesCiPageTest`: aperte, `infra`, conteggio, rinvio.

## Suite

Una corsa sola, come da istruzioni: `W/suite-task-6.log`.
- python3.11: `Ran 5456 tests in 5728s`, `OK (skipped=20)`.
- python3 (3.13.5): `Ran 5456 tests in 9643s`, `FAILED (failures=3, skipped=18)`, `exit 1`. Il carico della macchina era fra 18 e 25.

I tre rossi:
- `tests.test_cli.CliTest.test_db_restore_interactive_eof_and_ctrl_c [Ctrl-C]`: «nessun output dal pty». È il test che le cautele segnalano come instabile sotto carico. Ripetuto da solo: **OK** con python3, **OK** con python3.11.
- `tests.test_wrapper.WrapperTest.test_linked_config_real_path_denied_by_whole_chain`, sottocasi Grep e Read: «controllo non riuscito (uscita 143)». Il repo di prova ha `[hooks] timeout_s = 1` (`tests/test_wrapper.py:32`), quindi il cane da guardia di `hooks/run` ferma Python dopo 3 secondi. Con il carico a 23 l'avvio di Python li supera. Ripetuto da solo, l'esito si alterna fra OK e FAILED.

Per escludere un effetto dell'approvazione ho fatto un confronto. Ho copiato il commit di base 02f0cda con `git archive` in `/tmp/tollgate-base-*` (poi cancellata) e lanciato il test con python3.11 per quattro giri, alternando la base e il ramo:
- ramo: FAILED, OK, OK, OK;
- base: FAILED, OK, FAILED, FAILED.

La base fallisce più spesso. Il rosso è di carico e non dipende dal task: il task tocca solo documenti, la chiave `approved` e dei test. Non ho rilanciato la suite intera, che va lanciata una volta sola. Ho committato con questa prova invece che dopo un `exit 0`: se il controller vuole una corsa verde prima della revisione, va rilanciata a macchina meno carica.

## File cambiati
`skills/rules-ci/SKILL.md`, `docs/profili/ci.md` (con la frase q1 di Fable, già nel worktree), `docs/profili/verifiche/ci-fonti.md`, `docs/uso/comandi.md`, `tests/test_rules_ci.py`, `tests/test_fragments.py`, `tests/test_init.py`, `tests/test_docs.py`.

## Frasi della pagina riscritte oltre il minimo
- Punto 1, «per le azioni lo proponiamo qui.» diventa «per le azioni la proposta era questa.». A pagina approvata, «lo proponiamo qui» parlava ancora di una proposta aperta. Il punto resta per il resto uguale, e «Hai deciso di tenere così» del punto 5 di `infra` resta citato.
- I tre rimandi «punto N di «Da decidere tu»» nel corpo della pagina ora puntano a «Cosa hai deciso». Senza, il test sui rimandi pendenti resterebbe rosso.
- Non ho toccato «Arrivano nello stesso ramo di questa pagina, dopo la tua approvazione, e da quel momento ci sono» (sezione «Gli agenti»). Resta vera, e la decisione 17 la vuole così.
- I corpi dei punti restano al presente, come in `security.md`. Lo stesso vale per le proposte, che il test confronta alla lettera: anche quelle che dicono «dimmelo», ai punti 12 e 14.

## Scostamenti dal piano
- `test_commands_page_says_approved` in `tests/test_rules_ci.py` non è nell'elenco dello Step 2. L'ho aggiunto perché lo Step 3 cambia la data in `comandi.md` e `test_rules_security` ha lo stesso test. Senza, la data non avrebbe nessun test.
- In `HintsTest` c'è un'asserzione in più (`ci.yml` nella sezione ristretta), spiegata sopra.
- Il testo della frase di `comandi.md` sulla proposta di `ci` è mio: il piano dice solo «la data». Ho seguito la forma della sezione di `security`, cioè dove `init` propone il profilo.

## Autorevisione
- Il brief è coperto: Step 2-5, la data in tre posti, q1 committato, q2 e q3 fatti.
- Le pagine e le skill approvate degli altri profili non sono toccate (`git show --stat 3a66303`: otto file, tutti del task). Nessun `__pycache__`. I file del workspace W non sono nel commit.
- Le asserzioni nuove non stampano l'ambiente, i token, il nome utente né l'host.

## Dubbi
- La suite ha chiuso con `exit 1` per i tre rossi di carico descritti sopra. Il controller decide se serve un'altra corsa.

## Minori fuori dal task
- `test_page_brings_the_open_choices_to_the_user` e `test_page_names_the_infra_choice` ora saltano sempre, perché la skill è approvata. I loro controlli girano dentro `test_page_records_the_choices`. Si potrebbero togliere alla prossima revisione di `rules-ci`, come i test «solo prima dell'approvazione» di `test_rules_security`, che sono rimasti.

## Giro 1

**Commit:** `9c55d96` tollgate C3: la pagina approvata di ci al presente, frasi sui comandi di gh come il codice. Ha le righe `Co-Authored-By` di Opus 5.5 e di Fable 5.2. Nel commit ci sono anche le frasi di Fable, che non ho cambiato: I1, I2, m1 in `docs/profili/ci.md` e m2 in `docs/profili/verifiche/ci-fonti.md`.

Correzioni di opus in `tests/test_rules_ci.py`:
- **I1, regex.** `test_approved_page_has_no_pending_sections` ora cerca `[Ff]inché non (le )?approvi|[Dd]opo che avrai approvato`, senza badare all'iniziale. Prova del rosso sulla pagina di `3a66303` (`git show 3a66303:docs/profili/ci.md`): la regex vecchia non trova la frase (`False`), la nuova la trova (`True`). Con la frase corretta da Fable il test è verde.
- **m3.** Ora `_SAME_SENTENCE` chiude la frase solo a un punto seguito da spazio e da una maiuscola: `\.(?!\s+[A-ZÀ-Ý])`. Prova:
  - «nel lockfile (v. sopra) vale come fissata»: `True` (prima `False`);
  - «il lockfile esiste. Un'azione vale come fissata…»: `False`, come prima;
  - le due forme con `actions.lock` e «registrata nel lockfile delle azioni vale come fissata»: `True`;
  - il testo vero di R-CI-04: `False`.
- **m5.** In `test_page_records_the_choices` il confronto è `assertEqual(normal(found[0]), proposal, …)`: se fallisce, mostra la parola diversa.
- **Test in più sulla frase dei comandi di `gh`**, utile e a basso costo. In `test_page_ci_commands_do_not_promise_more_than_the_code` ho aggiunto `NOT_A_READ = re.compile(r"che non (sono|è) una lettura", re.I)` con `assertIsNone`. Sulla pagina di `3a66303` la regex trova la frase (`True`, quindi il test sarebbe stato rosso); sulla pagina corretta non la trova.

Test mirati: `python3 -B -m unittest tests.test_rules_ci tests.test_docs`, `Ran 64 tests`, `OK (skipped=4)`.

Suite (`W/suite-task-6-giro1.log`):
- python3.11: `Ran 5456 tests in 5018s`, `OK (skipped=20)`;
- python3 (3.13.5): `Ran 5456 tests in 5657s`, `OK (skipped=18)`;
- `exit 0`, nessun «unclosed».

I tre rossi di carico della prima corsa questa volta non sono comparsi.

Dubbi: nessuno. Restano m4 (i test che saltano sempre dopo l'approvazione) e le due forme di `gh api` che `_gh_write` non riconosce (I2), da portare fra i rinvii: in C3 `bash.py` cambia solo come dice la decisione 19.
