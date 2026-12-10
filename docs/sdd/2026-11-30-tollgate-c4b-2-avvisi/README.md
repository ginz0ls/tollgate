# Registro dell'esecuzione della parte 2 di C4b (avvisi, Telegram e allineamento)

Copia del workspace di subagent-driven-development della parte 2 del piano `docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md` (Task 9-16, ramo `c4b-avvisi`, 15 commit `9a9478f..a7ca1ea`, unito su `main` il 10 dicembre 2026 con l'OK dell'utente con un commit di merge, `7e8d416`, `git merge --no-ff`; 5144 test). Nome utente e host non compaiono (i percorsi sono scritti con `USER`, ripuliti con `evals/scrub.py anonymize`); il login di GitHub è scritto `OWNER` e il nome del repo di prova `REPO-DI-PROVA`. Nessun valore di token, chiave del bot o chat: i test usano solo valori finti, e le forme di chiave nei log sono sostituite da `[chiave di prova]`.

- `progress.md`: il ledger. Contiene:
  - la baseline (4984 test su Python 3.11 e 3.13);
  - lo scan dei conflitti prima del Task 9 e le ruling che ne nascono;
  - gli 8 task con le revisioni, i giri di correzione (uno per ciascuno dei Task 10, 12, 13, 14, 15 e 16) e i minori rinviati;
  - le fermate con le risposte dell'utente (`merge`, `worktree`);
  - le 43 righe `Ruling:` con il costo se sbagliate (dopo il rapporto del merge le decisioni sono righe `Nota:`);
  - la revisione finale con il suo giro di correzione, le tre corse finali della suite, il merge, la CI.
- `carry.md`: le decisioni del controller portate nei singoli task. `minori.md`: i 73 minori dati al triage della revisione finale.
- `preflight-brief.md` e `preflight-scan.md`: la richiesta e l'esito dello scan dei conflitti; le sonde in `sonda-preflight/`.
- File dati ai subagenti, copiati dal piano: `decisions.md`, `global-constraints.md`, `review-focus.md`, `coverage.md`, `file-map.md`, `fatti-verificati.md`, `interfacce.md`, `scritture.md`, `le-due-parti.md`, `prepara-utente.md`, `modelli.md`, `cautele.md`, `plan-path`. Regole di ruolo: `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`. `mkbrief.sh` compone il brief di ogni task (testo del task, voci di `carry.md`, cautele).
- Testo, report e revisioni dei task: `task-N-brief.md`, `task-N-report.md`, `task-N-review.md`, `task-N-rereview-1.md` (Task 10, 12-16), con i log rossi e verdi dei test scritti prima del codice.
- Revisione finale dell'intero ramo:
  - `final-review-brief.md` e `final-review.md`, la revisione Fable: 0 critical, 0 important, 6 minor (F1-F6), le decisioni su Q1, N1, O1 e S1, e il triage dei 73 minori (17 da correggere, 37 nessuna azione, 19 rinviati); le sonde in `sonda-finale/`;
  - `final-fix-brief.md`, `final-fix-report.md` e i log `final-fix-1-*.log`, il giro di correzione (`a7ca1ea`);
  - `final-rereview.md`, la ri-revisione Fable: alla fine 0 critical e 0 important aperti, 3 minor rinviati a C6.
- `rapporto-merge.md`: il rapporto all'utente prima del merge (`rapporto-testo.md` e `mkrapporto.py` lo compongono).
- `suite-finale.txt`: le tre corse finali di `PYTHONWARNINGS=error::ResourceWarning tests/run` (python3.11 e python3) su `a7ca1ea`.

Non sono stati copiati:
- i pacchetti di revisione (`.diff`, si rigenerano con `git diff`);
- i log delle corse della suite (i loro esiti sono nel ledger);
- gli elenchi di `/tmp` prima e dopo le corse finali (nomi di cartelle di altre sessioni).
