# Registro dell'esecuzione della parte 1 di C4b (le bacheche)

Copia del workspace di subagent-driven-development della parte 1 del piano `docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md` (Task 1-8, ramo `c4b-bacheche`, 13 commit `a4261b0..7e24b42`, unito su `main` il 7 dicembre 2026 con l'OK dell'utente con un commit di merge, `b830a5c`, `git merge --no-ff`; 4984 test). Nome utente e host non compaiono (i percorsi sono scritti con `USER`, ripuliti con `evals/scrub.py anonymize`); il login di GitHub è scritto `OWNER` e il nome del repo di prova `REPO-DI-PROVA`.

- `progress.md`: il ledger. Contiene:
  - la baseline (4859 test su Python 3.11 e 3.13);
  - lo scan dei conflitti prima del Task 1 (20 differenze) e le ruling che ne nascono;
  - gli 8 task con le revisioni, i giri di correzione (uno per ciascuno dei Task 4, 5, 6 e 7) e i minori rinviati;
  - le fermate con le risposte dell'utente (`scelta` per i crediti di Fable finiti e per il caso dei subagenti, `merge`, `worktree`);
  - le 39 righe `Ruling:` con il costo se sbagliate (dopo il rapporto del merge le decisioni sono righe `Nota:`);
  - la revisione finale con il suo giro di correzione, le tre corse finali della suite, il merge, la CI.
- `carry.md`: le decisioni del controller portate nei singoli task. `minori.md`: i 41 minori dati al triage della revisione finale.
- `preflight-brief.md` e `preflight-scan.md`: la richiesta e l'esito dello scan dei conflitti; le sonde in `sonda-preflight/`.
- File dati ai subagenti, copiati dal piano: `decisions.md`, `global-constraints.md`, `review-focus.md`, `coverage.md`, `file-map.md`, `fatti-verificati.md`, `interfacce.md`, `scritture.md`, `le-due-parti.md`, `prepara-utente.md`, `modelli.md`, `cautele.md`, `plan-path`. Regole di ruolo: `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`. `mkbrief.sh` compone il brief di ogni task (testo del task, voci di `carry.md`, cautele).
- Testo, report e revisioni dei task: `task-N-brief.md`, `task-N-report.md`, `task-N-review.md`, `task-N-rereview-1.md` (Task 4-7), con i log rossi e verdi dei test scritti prima del codice (`task-N-red.log`, `task-N-green.log`, `task-N-fix-1-*.log`).
- Revisione finale dell'intero ramo:
  - `final-review-brief.md` e `final-review.md`, la revisione Fable: 0 critical, 1 important (F1, i subagenti che chiudono l'attesa per un effetto, scritto come costo per scelta dell'utente e da correggere nella parte 2), 6 minor, e il triage dei 41 minori (8 da correggere, 30 nessuna azione, 3 rinviati); le sonde in `sonda-finale/`;
  - `final-fix-brief.md`, `final-fix-report.md` e i log `final-fix-1-*.log`, il giro di correzione;
  - `final-rereview.md`, la ri-revisione Fable: alla fine 0 critical e 0 important aperti.
- `rapporto-merge.md`: il rapporto all'utente prima del merge (`rapporto-testo.md` e `mkrapporto.py` lo compongono).
- `suite-finale.txt`: le tre corse finali di `PYTHONWARNINGS=error::ResourceWarning tests/run` (python3.11 e python3).

Non sono stati copiati:
- i pacchetti di revisione (`.diff`, si rigenerano con `git diff`);
- i log delle corse della suite (i loro esiti sono nel ledger);
- gli elenchi di `/tmp` prima e dopo le corse finali (nomi di cartelle di altre sessioni).
