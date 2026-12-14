# Registro dell'esecuzione di C5 (il piano a fette)

Copia del workspace di subagent-driven-development del piano `docs/superpowers/plans/2026-12-10-tollgate-c5-piano-a-fette.md` (Task 1-12, ramo `c5-fette`, 21 commit `7784614..ad90149`, unito su `main` il 14 dicembre 2026 con l'OK dell'utente con un commit di merge, `e1906e7`, `git merge --no-ff`; 5333 test). Nome utente e host non compaiono (i percorsi sono scritti con `USER`, ripuliti con `evals/scrub.py anonymize`); il login di GitHub è scritto `OWNER` e il nome del repo di prova `REPO-DI-PROVA`. Nessun valore di token, chiave del bot o chat: i test usano solo valori finti, e le forme di chiave nei log sono sostituite da `[chiave di prova]`.

- `progress.md`: il ledger. Contiene:
  - la baseline e lo scan dei conflitti prima del Task 1, con le ruling D1-D16 che ne nascono;
  - i 12 task con le revisioni, i giri di correzione (uno per ciascuno dei Task 1, 3, 5, 6, 7, 10 e 12) e i minori rinviati;
  - la fermata `scelta` per il limite di quota del revisore Fable (la revisione finale ha aspettato il reset del 14/12), le fermate `merge` e `worktree` con le risposte dell'utente;
  - le 43 righe `Ruling:` con il costo se sbagliate (dopo il rapporto del merge le decisioni sono righe `Nota:`);
  - la revisione finale con la sua ondata di correzioni, le tre corse finali della suite, il merge, la CI.
- `carry.md`: le decisioni del controller portate nei singoli task, e i rinvii della revisione finale. `minori.md`: i 45 minori dati al triage della revisione finale.
- `preflight-brief.md` e `preflight-scan.md`: la richiesta e l'esito dello scan dei conflitti; le sonde in `sonda-preflight/`.
- File dati ai subagenti, copiati dal piano: `decisions.md`, `global-constraints.md`, `review-focus.md`, `coverage.md`, `file-map.md`, `fatti-verificati.md`, `interfacce.md`, `scritture.md`, `prepara-utente.md`, `fermate.md`, `modelli.md`, `cautele.md`, `plan-path`. Regole di ruolo: `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`. `mkbrief.sh` compone il brief di ogni task (testo del task, voci di `carry.md`, cautele).
- Testo, report e revisioni dei task: `task-N-brief.md`, `task-N-report.md`, `task-N-review.md`, `task-N-rereview-1.md` (Task 1, 3, 5, 6, 7, 10, 12), con i log rossi e verdi dei test scritti prima del codice.
- Revisione finale dell'intero ramo:
  - `final-review-brief.md` e `final-review.md`, la revisione Fable: 0 critical, 0 important, 5 minor (F1-F5), e il triage dei 45 minori (17 da correggere, 24 nessuna azione, 4 rinviati);
  - `fix-finale-report.md` e i log `fix-finale-*.log`, l'ondata di correzioni (`f292bd0`, più `ad90149` per i documenti): i 17 minori, F1, F2, F4, F5; F3 rinviato a C6;
  - `final-rereview.md`, la ri-revisione Fable: alla fine 0 critical e 0 important aperti, 3 minor rinviati a C6.
- `rapporto-merge.md`: il rapporto all'utente prima del merge (una frase sulla regola mista delle dipendenze è corretta da una `Nota:` del ledger e dal rapporto di chiusura).
- `suite-finale.txt`: le tre corse finali di `PYTHONWARNINGS=error::ResourceWarning tests/run` (python3.11 e python3) su `ad90149`.

Non sono stati copiati:
- i pacchetti di revisione (`.diff`, si rigenerano con `git diff`);
- i log delle corse della suite (i loro esiti sono nel ledger e in `suite-finale.txt`);
- gli elenchi di `/tmp` prima e dopo le corse finali (nomi di cartelle di altre sessioni);
- la bozza del rapporto del merge.
