# Registro dell'esecuzione di C3 (il profilo `ci`)

Questa cartella è la copia del workspace di subagent-driven-development del piano `docs/superpowers/plans/2026-12-15-tollgate-c3-profilo-ci.md`:
- Task 1-10, ramo `c3-profilo-ci`, 17 commit `65eed18..fac9f1b`;
- unito su `main` il 18 dicembre 2026, con l'OK dell'utente, con un commit di merge, `4afacf7` (`git merge --no-ff`);
- 5498 test.

Dati personali e chiavi:
- nome utente e host non compaiono: i percorsi sono scritti con `USER`, ripuliti con `evals/scrub.py anonymize`;
- il login di GitHub è scritto `OWNER`;
- non c'è nessun valore di token, chiave del bot o chat. La prova reale ha usato solo i finti di `gh` e di Telegram, e le forme di chiave sono sostituite da `[chiave di prova]`.

## Il ledger

`progress.md` contiene:
- **prima del Task 1:** la baseline e lo scan dei conflitti, con le ruling D1-D9 che ne nascono;
- **i 10 task:** le revisioni, i giri di correzione e i minori rinviati;
- **le fermate, con le risposte dell'utente:**
  - `regole`: regole approvate il 16/12/2026, 21 regole, 15 bloccanti;
  - `prova`: il blocco `permission` della prova chiuso dal controller;
  - `merge`;
  - `worktree`;
- **la prova reale (Task 9):** una riga `Prova:` per ogni passo;
- **le decisioni:** le 44 righe `Ruling:`, ciascuna con il costo se sbagliata. Dopo il rapporto del merge le decisioni sono righe `Nota:`;
- **la fine:** la revisione finale con la sua ondata di correzioni, le tre corse finali della suite, il merge, la CI.

## Gli altri file

- **Decisioni e minori:**
  - `carry.md`: le decisioni del controller portate nei singoli task;
  - `minori.md`: i 61 minori dati al triage della revisione finale.
- **Scan dei conflitti:** la richiesta in `preflight-brief.md`, l'esito in `preflight-scan.md`, le sonde in `sonda-preflight/`.
- **Fonti delle regole:** `fonti-brief-comune.md` e `task-5-fonti*.md`, la verifica delle fonti. Le copie delle pagine lette non sono qui (vedi sotto). La pagina pubblica delle verifiche è `docs/profili/verifiche/ci-fonti.md`.
- **File dati ai subagenti, copiati dal piano:** `decisions.md`, `global-constraints.md`, `review-focus.md`, `coverage.md`, `file-map.md`, `fatti-verificati.md`, `modelli.md`, `cautele.md`, `plan-path`.
- **Regole di ruolo:** `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`.
- **Brief dei task:** `mkbrief.sh` compone il brief di ogni task, con il testo del task, le voci di `carry.md` e le cautele.
- **I task:**
  - `task-N-brief.md`, `task-N-report.md` e `task-N-review.md` per ogni task;
  - le ri-revisioni `task-N-rereview-*.md`;
  - i log rossi dei test scritti prima del codice;
  - i brief e i report delle mani di Fable: le regole al Task 4, la pagina al Task 5, le sezioni degli agenti al Task 7;
  - per il Task 9, i file della correzione della grep di `registra` (`task-9-grep-*`) e il brief del rapporto della prova.
- **La revisione finale dell'intero ramo:**
  - `final-review-brief.md` e `final-review.md`: la revisione Fable, con 0 critical, 1 important (F1, la deroga `ci` che l'agente non sapeva di dover registrare) e 1 minor (F2, rinviato). Il triage dei 61 minori dà 12 da correggere, 35 nessuna azione e 14 rinviati;
  - `fix-finale-report.md` e `fix-finale-red.log`: l'ondata di correzioni (`fac9f1b`), con F1 e i 12 minori;
  - `final-rereview-1.md`: la ri-revisione Fable. Alla fine restano 0 critical e 0 important aperti; i 3 minor nuovi (N1-N3) sono chiusi o rinviati dal commit dopo il merge (`0ec612c`).
- **Il merge:**
  - `rapporto-merge.md`: il rapporto all'utente prima del merge;
  - `suite-finale.txt`: le tre corse finali di `PYTHONWARNINGS=error::ResourceWarning tests/run` (python3.11 e python3) su `fac9f1b`.
- **La prova reale:** il rapporto e le evidenze sono in `docs/verifiche/2026-12-15-c3-prova-flusso.md` e `docs/verifiche/evidenze/c3/`.

## Cosa non è stato copiato

- I pacchetti di revisione (`.diff`): si rigenerano con `git diff`.
- I log delle corse della suite: i loro esiti sono nel ledger e in `suite-finale.txt`.
- Le copie delle pagine delle fonti (`fonti/`): sono testo di terzi.
- L'elenco di `/tmp` prima delle corse finali: contiene nomi di cartelle di altre sessioni.
- La bozza del rapporto della prova: quello finale è in `docs/verifiche/`.
