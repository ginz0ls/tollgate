# C3, correzioni della revisione finale (opus)

Ramo `c3-profilo-ci`, base `a6fc9f9`. Un solo commit. Fonti: `final-review.md` (F1, righe 17, 38, 42, 53, 54-61 del triage) e `task-10-review.md` (m1-m8).

## 1. F1 (= w1), la deroga `ci` detta all'implementatore

**Test rosso prima.** `tests/test_manifest.py:541`, `test_real_ci_agent_registers_ci_waiver`, accanto a `test_real_ci_agent_names_forbidden_tools`. Legge la sezione «Area `ci`» di `agents/implementer-ci.md` sul file vero e chiede `waiver add ci`, «in attesa» e `/tollgate:approve waiver`.
Rosso salvato in `fix-finale-red.log`: `AssertionError: 'waiver add ci' not found in "Questo task tocca la CI: …"`, `FAILED (failures=1)`, `exit 1`.

**Correzione.** `agents/implementer-ci.md:55`, un paragrafo «**La deroga `ci`.**» in fondo alla sezione «Area `ci`», con i sei punti della revisione:
1. un commit che cambia un workflow (`.github/workflows/`) o un'azione (`.github/actions/`) viene negato con «CI modificata»: è previsto, non è un errore;
2. si registra la proposta con il comando del messaggio, `<programma> waiver add ci <file> --choice … --why … --cost …`, un file per volta; il comando stampa l'id;
3. è una proposta, non un'autorizzazione: resta in attesa finché l'utente non dà `/tollgate:approve waiver <id>`, e fino ad allora la PR non si apre;
4. con la proposta il commit passa; nel commit entra anche `.tollgate/waivers/<issue>.toml`, ammesso fuori dallo scope;
5. id e motivo nel campo `done` del report;
6. per la deroga non si apre un blocco e non si chiude BLOCKED.

Fatti verificati sul codice prima di scriverli: il messaggio con il comando (`bin/tollgate_checks/_common.py:274-282`), `ci_globs` = workflow e azioni (`bin/tollgate_core/config.py:62`), la deroga `ci` nasce `pending` (`bin/tollgate_analysis/waivers.py:117-130`), una deroga in attesa scioglie la violazione in locale (`waivers.unresolved`, `:146-152`), il file delle deroghe è esente dallo scope (`bin/tollgate_core/diffcheck.py:54`), `waiver add` stampa l'id (`bin/tollgate_core/cli.py:575-576`, `waiver_cli.add_waiver` restituisce `wid`), `open-pr` rifiuta con «serve /tollgate:approve waiver <id>» (`openpr._waiting`). Il comando è scritto con `<programma>`, come nel resto dell'agente (`BareProgramInMessagesTest` resta verde).

Verde dopo la correzione: `tests.test_manifest`, 74 test OK.

**Non toccati**, come chiesto: `docs/profili/ci.md`, `skills/rules-ci/SKILL.md`, `bin/tollgate_checks/_common.py`, `skills/execute/SKILL.md`.

**Frasi di rinvio di w1 aggiornate** a «corretto il testo dell'agente; restano il messaggio dell'hook e la skill execute»:
- spec del nucleo, `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1049` (8.3, voce `test`, `ci`, `threshold`): «nominano» diventa «nominavano», poi la frase sulla correzione con il nome del test;
- piano principale, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md:262` (sezione 8, «Il messaggio della deroga `ci`»): «nominano» diventa «nominavano»; «Si corregge in una fetta che tocca gli hook e gli agenti (…)» diventa «Corretto il testo dell'agente (…); restano il messaggio dell'hook e la skill execute, da correggere in una fetta che tocca gli hook (…)».
- In più, stessa sezione, `:264` («Il file della deroga fuori dallo scope»): «nessuna regola dice chi deve committarlo» era diventata falsa per la deroga `ci`; ora dice che lo dice `implementer-ci` e che per gli altri implementatori resta aperto.

## 2. o4

`docs/uso/emergenze-e-aggiornamenti.md:18`: «Il profilo verticale `ci`, dopo la sua approvazione.» diventa «C'è il profilo verticale `ci`, già approvato: `init` lo propone quando il progetto ha workflow, azioni scritte nel progetto, file `.gitlab-ci.yml` o script sotto `scripts/ci/`.» (i quattro casi di `docs/profili/ci.md:49`).

## 3. t1

`bin/tollgate_analysis/verdicts.py` verificato: `BLOCKING = ("blocker", "major")` (`:14`), riga 79 `f["severity"] in BLOCKING and is_blocking(…)`; per la revisione finale `reviews.blocking_open` (`bin/tollgate_core/reviews.py:259-266`) chiede `blocking = 1` **e** gravità effettiva `blocker` o `major`. `is_blocking` (`verdicts.py:91-101`) dà `True` a un id `R-…` sconosciuto.

`agents/final-security.md:50`: «Un id che il lavoro non conosce conta come una regola che blocca, qualunque gravità tu gli dia.» diventa «Un id che il lavoro non conosce conta come una regola `[blocca]`: con `blocker` o `major` ferma il lavoro, con `moderate` o `minor` resta una nota.»

La riga sta nella sezione «Area `ci`», non nel paragrafo delle aree ripetuto negli agenti finali («Anche le regole di un'area che si giudicano sul report…», riga 56): la frase compare solo in `final-security.md` (`grep` su `agents/`), quindi gli altri agenti non cambiano. `test_final_reviewers_leave_report_rules_of_areas` verde. Aggiornati anche i due punti che la citavano come aperta: spec `:1402` (limiti rinviati della 10) e piano principale `:269` (voce t1, «corretto nella revisione finale»).

## 4. t5

`docs/uso/comandi.md:36`: «…altrimenti il report dice come ha controllato i workflow;» diventa «…e in ogni caso il report dice come ha controllato i workflow (con l'esito di actionlint, se è nel `gate`, altrimenti con la lettura riga per riga);», come chiede R-CI-20 e come dice `agents/implementer-ci.md:51`. Voce t5 del piano principale (`:269`) segnata «corretto nella revisione finale»; così anche o4 (`:266`).

## 5. m1-m8 del Task 10

| # | File e riga | Prima | Dopo |
|---|---|---|---|
| m1 | S:1438 | «Si prova dopo `folder` e `root_folder`, prima di `name` ed `ext`.» | «In `init._match` si prova per prima, davanti a `folder` e `root_folder`; l'ordine di `parse_pattern` è in 11.4.» (verificato su `bin/tollgate_flow/init.py:233-237`) |
| m2 | S:1402 | «`review_cycles.reviewers` i due revisori» | «`review prepare` ha chiesto i due revisori» |
| m3 | S:1301 | «nessun segreto in chiaro» | «nessun segreto in `pull_request` da fork» |
| m4 | PP:8 | registro in `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/` nel worktree | registro in `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/` |
| m5 | S:2364 | «Quasi mai con i repo pubblici: …» | aggiunto «anche in un repo privato o interno chi apre una PR da un fork può comprometterlo in modo che dura» (fonte: `docs/profili/verifiche/ci-fonti.md:51`) |
| m6 | S:709 e S:527 | elenchi senza K13 e senza K34 | K13 nel primo, K34 nel secondo |
| m7 | S:756 | «un file sotto `.github/actions/` che non è CI» | «un file sotto `.github/workflows/` o `.github/actions/` che non è CI» |
| m8 | S:527 e PP:50 | la sezione «Sicurezza fin dal progetto» anche per `reviewer-ci` | «la sezione … (l'implementatore) o la voce della lista di controllo (il revisore)» (verificato su `agents/reviewer-ci.md:48`) |

S = spec del nucleo, PP = piano principale. Nessun test di `tests/test_docs.py` teneva ferme queste frasi (cercate nei test: nessuna occorrenza).

F2 e i minori rinviati non sono entrati nella sezione 8: lì ho solo segnato «corretto nella revisione finale» sulle tre voci già elencate (o4, t1, t5) e aggiornato le due voci di w1, perché non restassero false.

## 6. Test

- Mirati, dopo tutte le modifiche: `tests.test_manifest tests.test_docs tests.test_finalreview`, 126 test OK con `python3` e con `python3.11`.
- Controllo del diff: 0 righe con il nome utente, 0 con l'host (`/usr/bin/grep -caF`).
- Suite intera: `PYTHONWARNINGS=error::ResourceWarning tests/run`, uscita in `suite-fix-finale.log`. Esito in fondo a questo report.

## 7. Dubbi

- Come dice la revisione, il test prova che la frase c'è, non che il modello la segue: rifare dal vivo il passo della deroga è una scelta del controller.
- Il paragrafo dice «fino ad allora tollgate non apre la PR»: è vero per `open-pr` (`openpr._waiting`); nel gate la deroga in attesa resta in `attenzione`. Non l'ho scritto all'agente perché non lo riguarda.
- m4: il percorso `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/` non esiste ancora nel ramo; la frase descrive dove starà il registro dopo lo spostamento deciso dal controller (`progress.md:182`).

## 8. Esito della suite

`suite-fix-finale.log`: Python 3.11.16, «Ran 5498 tests in 5914.733s», «OK (skipped=20)»; Python 3.13.5, «Ran 5498 tests in 4934.791s», «OK (skipped=18)»; `exit 0`. Nessun «unclosed database» (0 righe). Nessun test instabile da ripetere. 5498 = 5497 del Task 10 più il test nuovo.
