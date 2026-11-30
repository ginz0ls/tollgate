# Registro dell'esecuzione del piano C4a (fondamenta del ponte con GitHub)

Copia del workspace di subagent-driven-development del piano `docs/superpowers/plans/2026-11-25-tollgate-c4-ponte-github.md` (ramo `c4-ponte-github`, 23 commit `b8ff62a..684e93b`, unito su `main` il 30 novembre 2026 con l'OK dell'utente con un commit di merge, `1f3b075`, `git merge --no-ff`; 4859 test). Nome utente e host non compaiono (i percorsi sono scritti con `USER`, ripuliti con `evals/scrub.py anonymize`); il login di GitHub è scritto `OWNER` e il nome del repo di prova `REPO-DI-PROVA`.

- `progress.md`: il ledger. Contiene:
  - la baseline (4520 test su Python 3.11 e 3.13);
  - lo scan dei conflitti prima del Task 1 e le ruling che ne nascono;
  - gli 11 task con le revisioni, i giri di correzione (due per il Task 2, uno per ciascuno degli altri dal 3 all'11) e i minori rinviati;
  - le fermate con le risposte dell'utente (`sonda`, `ambiente`, `merge`, `worktree`);
  - le righe `Sonda:` della prova su GitHub vero del Task 4 (presenza del token, `esegui`, `pulisci`, i passi diversi dall'atteso);
  - le 60 righe `Ruling:` con il costo se sbagliate (dopo il rapporto del merge le decisioni sono righe `Nota:`);
  - la revisione finale con il suo giro di correzione, le tre corse finali della suite, il merge.
- `carry.md`: le decisioni del controller portate nei singoli task. `rulings.md`: le ruling raccolte per i revisori. `minori.md`: i 70 minori dati al triage della revisione finale.
- `preflight-brief.md` e `preflight-scan.md`: la richiesta e l'esito dello scan dei conflitti. Le sonde del pre-flight stanno in `sonda-preflight/` (`LEGGIMI.md`, `rilancia.sh`).
- File dati ai subagenti: `decisions.md`, `global-constraints.md`, `review-focus.md`, `coverage.md`, `file-map.md`, `fatti-verificati.md`, `interfacce.md`, `scritture.md`, `modelli.md`, `cautele.md`, `plan-path`. Regole di ruolo: `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`. `mkbrief.sh` compone il brief di ogni task (testo del task, voci di `carry.md`, cautele).
- Testo, report e revisioni dei task: `task-N-brief.md`, `task-N-report.md`, `task-N-review.md`, `task-N-rereview-1.md`, `task-N-fix-1.md` (per il Task 2 anche `task-2-fix-2.md` e `task-2-rereview-2.md`), con i log rossi e verdi dei test scritti prima del codice (`task-N-red.log`, `task-N-green.log`); per il Task 4 `task-4-rapporto-brief.md` (il brief di chi ha scritto il rapporto della sonda) e `task-4-ledger.md` (le righe del ledger date ai revisori).
- Sonda su GitHub vero: le istruzioni sono in `sonda.md`, il rapporto è `docs/verifiche/2026-11-25-c4-sonda.md` (esito: riuscita con differenze).
- Revisione finale dell'intero ramo:
  - `final-review-brief.md` e `final-review.md`, la revisione Fable: 0 critical, 1 important (F1), 6 minor, e il triage dei 70 minori rinviati (6 da correggere, 48 nessuna azione, 16 rinviati); le sonde in `sonda-finale/`;
  - `final-fix-brief.md` e `final-fix-report.md`, il giro di correzione;
  - `final-rereview.md`, la ri-revisione Fable: alla fine 0 critical e 0 important aperti.
- `rapporto-merge.md`: il rapporto all'utente prima del merge (`rapporto-testo.md` e `mkrapporto.py` lo compongono).
- `suite-finale.txt`: le tre corse finali di `PYTHONWARNINGS=error::ResourceWarning tests/run` (python3.11 e python3).

Non sono stati copiati:
- i pacchetti di revisione (`.diff`, si rigenerano con `git diff`);
- i log delle corse della suite (i loro esiti sono nel ledger);
- `sonda-c4/` e le uscite di `esegui` e `pulisci` (il file dei creati e gli esiti della sonda: non entrano mai in git);
- gli elenchi di `/tmp` prima e dopo le corse finali (nomi di cartelle di altre sessioni).
