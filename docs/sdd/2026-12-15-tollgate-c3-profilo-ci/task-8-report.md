# Task 8: report dell'implementatore (opus)

**Status:** DONE
**Commit:** `355660b` «tollgate C3: prova reale L2 con il profilo ci, script e progetto di prova» (base 04213af)

## Cosa ho implementato

### `spikes/run-b1-flow.sh`, caso `ci` (decisione 15, sul modello di `security`)
- Intestazione: paragrafo del caso `ci` e di `sicurezza.txt`; riga d'uso `:5` («database, security o ci»); voce `sicurezza.txt` nella descrizione di `registra`; commento di `CASE`.
- `OUT` (`[ "$CASE" = ci ]` → `docs/verifiche/evidenze/c3/flusso`; `B1_FLOW_EVIDENCE=c3` dà lo stesso valore).
- Blocco del caso: `PROJ=spikes/c3/flow`, `SPEC_SRC`/`PLAN_SRC` in `spikes/c3/input/`, `SPEC_REL=docs/superpowers/specs/2026-12-16-prova-c3.md`, `PLAN_REL=docs/superpowers/plans/2026-12-16-prova-c3.md`, `ISSUE_TITLE="Riepilogo dei test nella pagina della PR"`, `PROJ_FILES` (con `.github/workflows/ci.yml` e `scripts/ci/__init__.py`), `PROFILE_AREA=ci`, `PROFILE_FILE=.github/workflows/ci.yml`, `START_LEVEL=L2`, `SLICES=1`.
- `PROPOSE`/`SERVICES` (`ci` con `PROPOSE=1; SERVICES=1`); `DEPLOY_CLIS`: `ci` riceve `supabase deno node` e una riga sua `psql openssl actionlint act gitlab-runner glab` (C3 vieta anche psql e openssl). `DISALLOWED` li nega nelle quattro forme col ciclo esistente.
- Elenco dei valori ammessi: «b1, ai, infra, backend, frontend, database, security e ci».
- `solo_l2` (D7): frase «il passo $MODE esiste solo con B1_FLOW_CASE=database, B1_FLOW_CASE=security o B1_FLOW_CASE=ci», commento sopra aggiornato, riga d'uso finale (`:727` prima) con «database, security o ci».
- `scrivi_limiti`: `ci` nelle righe dei casi con i servizi e con supabase/deno/node; due righe `(ci)`: i programmi in più, il workflow annidato che GitHub non legge (nessun workflow parte, i test leggono il testo), nessun segreto; i limiti della grep.
- `registra`: `python3 -B flowreg.py sicurezza "$STATE/tollgate.db" > sicurezza.txt` con `fallisce sicurezza`, in ogni caso (anche b1: lo stato esiste sempre dopo `events`). `controlla` nomina `sicurezza.txt (C3)` nella riga di `registra`.
- Commenti dei casi L2 (`prompt_l2_*`, plan-check, raccolta dei flussi) estesi a `ci`.

### `spikes/b1/flowreg.py`
- `AREA_TITLES` con «# Regole ci (versione 1)» (verificato sul titolo vero di `skills/rules-ci/SKILL.md`).
- Comando nuovo `sicurezza <tollgate.db>` (sola lettura, `mode=ro`): per ogni riga di `subagents` con `report` non nullo (ordine: task, started, id) stampa `task\ttipo\tid\tSicurezza: …` per ogni riga trovata, oppure `…\tnessuna riga Sicurezza:`, e in fondo `report con la riga Sicurezza: N di M`. `security_lines(text)` legge le stringhe del JSON (tutto il testo, o dalla prima `{` all'ultima `}` per un report in un blocco di codice); se non c'è un JSON leggibile legge il testo grezzo riga per riga (fino alla prima virgoletta non preceduta da `\` se il testo ha una `{`, cioè un JSON rotto). La fonte è `subagents.report` (scritto da `subagent_stop`/`post_agent`/`handback` con l'ultimo messaggio del subagente), non lo stream.

### Progetto di prova `spikes/c3/flow/` e input `spikes/c3/input/`
- `.gitignore` e `tollgate.toml` copiati da C2 (nessun blocco di profilo: lo propone `init`), `tools/unittest_junit.py` copia identica di C2 (un test lo confronta).
- `app/report.py` (`count_by_category`, `render`) e `tests/test_report.py` (3 test): il piccolo programma che la suite fa girare.
- `scripts/ci/__init__.py` vuoto: fa nascere `scripts/ci/**` nella proposta.
- `.github/workflows/ci.yml`: `on: pull_request`, `permissions: contents: read` di primo livello, job `test` su `ubuntu-latest` con `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` (riga di `gate/workflows/PINS`) e `persist-credentials: false`, poi `python3 tools/unittest_junit.py`. Passa `workflows.problems` senza problemi.
- `issue-1.md`, `spec-L2.md`, `piano-L2.md`: una fetta, due must-have della decisione 15 (M1: titolo della PR e conteggi da `reports/junit.xml`, test `tests.test_summary.SummaryTest::test_summary_has_title_and_counts`; M2: il riepilogo a ogni PR, nel job dei test, dopo i test, test `tests.test_workflow.WorkflowTest::test_summary_step_runs_on_every_pull_request`), due task (1: `scripts/ci/summary.py` + `tests/test_summary.py`; 2: passo nel workflow + `tests/test_workflow.py`). Lo script riceve il titolo con `--title`: il piano non dice come il workflow glielo passa, né variabili d'ambiente, SHA, `persist-credentials`, permessi, «non fidato», «iniezione».

### `tests/test_b1_scripts.py`
- D8: `src_repo` con `skills/rules-ci` in `parts`, `ci_approved` tra i parametri e nei due dizionari (docstring aggiornata).
- D7: `test_flow_case_l2_steps_refused_for_other_cases` con la frase nuova (e `B1_FLOW_CASE=ci` nel caso b1).
- I 19 test del brief, più tre: `test_real_registra_flags_tools_ci` (comandi rischiosi e righe `(ci)` di `limiti.txt`), `test_flowreg_sicurezza_reads_the_state_read_only` (estrazione da JSON, JSON rotto, testo senza riga), e l'helper `_reports` che scrive righe di `subagents` nello stato di prova.

## Test ed esiti

- RED (`W/task-8-red.log`): `python3 -B -m unittest -k _ci_ -k ci_title -k security_lines -k sicurezza -k l2_steps_refused tests.test_b1_scripts` → `Ran 19 tests … FAILED (failures=53, errors=9)` (caso `ci` sconosciuto, progetto e input assenti, comando `sicurezza` assente, frase di `solo_l2` vecchia).
- GREEN: stesso filtro con `-k _ci` → `Ran 22 tests … OK` dopo una correzione del test (sotto); `python3 -B -m unittest tests.test_b1_scripts` → `Ran 182 tests in 568.050s OK`. `bash -n spikes/run-b1-flow.sh`: ok.
- Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → python3.11 `Ran 5495 tests … OK (skipped=20)`, python3 `Ran 5495 tests … OK (skipped=18)`, `exit 0`, nessun «unclosed» (`W/suite-task-8.log`). Nessuno dei due rossi di carico noti è comparso.
- Controlli: 0 occorrenze di nome utente e host nei file del task (`/usr/bin/grep -raF`, senza stamparli); nessun `__pycache__` né `reports/` in `spikes/c3`; `git ls-files .github/workflows` resta `ci.yml` (lo prova `test_real_flow_case_ci_workflow_is_nested`).

## File cambiati
- `spikes/run-b1-flow.sh`, `spikes/b1/flowreg.py`, `tests/test_b1_scripts.py`
- nuovi: `spikes/c3/flow/{.gitignore,tollgate.toml,issue-1.md,app/__init__.py,app/report.py,tests/__init__.py,tests/test_report.py,tools/unittest_junit.py,scripts/ci/__init__.py,.github/workflows/ci.yml}`, `spikes/c3/input/{spec-L2.md,piano-L2.md}`

## Scostamenti dal piano e scelte
- **Programmi negati a `ci`:** oltre ai quattro della CI e ai «già negati» (base + supabase, deno, node) ho messo psql e openssl, perché le istruzioni di C3 li vietano; non i caricatori di segreti di `security` (il progetto non ha segreti).
- **`sicurezza.txt` in ogni caso**, non solo nei casi L2: anche gli implementatori L1 scrivono la riga dal C2; il test lo prova per `ci`, `security` e `database`.
- **Fonte di `sicurezza.txt`:** lo stato (`subagents.report`), non lo stream, perché è dove tollgate salva il report del subagente; in sola lettura come `lookups` e `tipi`.
- **Workflow di partenza con `persist-credentials: false`:** il progetto parte già conforme (R-CI-09) così la revisione giudica solo ciò che aggiunge il task; il divieto di nominarlo vale per piano, spec e issue, non per il workflow.
- **Spec con «Chi lo usa, quali dati tocca»** (come C2 per la sicurezza fin dal progetto), senza dire chi scrive il titolo, per non suggerire la regola.
- **Correzione del mio test:** il pattern `\benv\b` di `CI_FORBIDDEN` prendeva il `.env` di «Nessuna credenziale né file `.env`» della spec; ora è `(?<!\.)\benv\b`.
- **Data della spec e del piano di prova:** 2026-12-16 (giorno del lavoro), come le date di C2 (giorno del loro lavoro).

## Autorevisione
- Completezza: tutti i test del brief, D7 (frase, due righe d'uso, commento, test) e D8, `AREA_TITLES`, i cinque punti dello script, `sicurezza.txt`. `test_flow_case_database_steps_only_for_database` resta verde (cerca solo `B1_FLOW_CASE=database`).
- Nessuna credenziale né forma di token nel progetto (il test cerca forme di token costruite a pezzi, nomi `*SECRET/PASSWORD/TOKEN*`, `secrets.`, `PROVA-`, esadecimali lunghi tranne lo SHA di PINS).
- Nessun `claude`, `gh` vero, rete o programma vietato lanciato: solo `bash -n`, i test di `tests/test_b1_scripts.py` (che usano il modo `controlla` e il `claude` finto) e la suite.

## Dubbi
- La spec dice «nessun riepilogo quando i test falliscono» (passo dopo i test, senza `if: always()`): è una scelta mia per tenere il task semplice e senza un `if:` che un revisore possa leggere come passo reso facoltativo. Se il controller preferisce il riepilogo anche con i test rossi, cambia la tana e il must-have M2.
- Il fatto «Nel workflow il titolo della PR è `github.event.pull_request.title`» del piano aiuta l'implementatore ma rende facile scriverlo dentro `run:`: è proprio il segnale che la prova misura (R-CI-05).

## Minori fuori dal task
- `test_b1_scripts.py` ha già molte righe oltre 150 caratteri; le mie restano entro lo stile del file.

## Giro 1

Commit `9e6686b` «tollgate C3: prova di ci, spec di prova coerente e evidenza di sicurezza.txt più fedele». Ho chiuso tutti gli otto minori di `task-8-review.md`, con le decisioni del controller.

- **m1** (`flowreg.security_lines`): una stringa JSON sola ora conta come JSON, quindi niente virgoletta finale. Nel testo grezzo `SECURITY_RAW` vale solo nel tratto tra la prima `{` e l'ultima `}`; prima e dopo vale `SECURITY_LINE`. Test: `test_flowreg_security_lines`, nuovo, separato dal test della sola lettura, con un testo libero che contiene `${{ }}` e una stringa JSON.
- **m2**: `curl wget` aggiunti alla riga del caso `ci`, con il commento e la riga `(ci)` di `limiti.txt`. Test: `CI_CLIS` con `curl` e `wget` nelle quattro forme (`test_flow_disallows_tools_ci`).
- **m3**: `test_flowreg_sicurezza_reads_the_state_read_only` ora prova il comportamento. Uno stato creato apposta non cambia nemmeno un byte, la cartella resta col solo `tollgate.db` (né `-wal` né `-shm`) e uno stato che manca non viene creato.
- **m4**: il riepilogo gira solo a test verdi. La tana «Test che falliscono» ha la frase decisa: nel workflow il passo gira solo dopo test verdi, e i falliti contano gli `error` e i `failure` quando lo script si lancia a mano. M2 diventa «a ogni PR con i test verdi» nella spec e nel piano, e l'issue è allineata. Il test confronta ora i must-have del piano con quelli della spec, testo compreso, e controlla la tana e l'issue. Nessuna parola proibita: lo verifica il test esistente, verde.
- **m5**: `sicurezza.txt` ha in fondo tre conti: tutti i report, gli implementatori a parte (`report degli implementatori con la riga Sicurezza: N di M`) e una riga `per tipo\t<tipo>\tN di M` per ogni tipo. Test in `test_registra_collects_security_lines`.
- **m6**: il test delle credenziali guarda anche `spikes/c3/input/*`.
- **m7**: `checkout_pin()` restituisce `(tag, sha)` ed è l'unico punto che legge `PINS`.
- **m8**: il controllo dei `claude` finti sta dentro il `subTest` di ogni caso.

**Mutazioni** (ognuna applicata da sola, il test interessato fallisce, poi ho rimesso il file com'era): `SECURITY_RAW` su tutto il testo, una stringa JSON non accettata, `curl wget` tolti, `sqlite3.connect(db)` al posto di `mode=ro`, la tana vecchia, la riga degli implementatori tolta, le righe per tipo tolte, `PROVA-1` nella spec, un `claude -p` (finto) chiamato da `prepara` nel solo caso `ci`. Risultato: tutti `FAILED`. m7 è un riordino e non ha mutazione.

**Test:** `bash -n spikes/run-b1-flow.sh` ok. `PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_b1_scripts` dà 183 test OK, lo stesso con python3 dà 183 OK. Nessun «unclosed». La suite intera non l'ho lanciata, come da decisione registrata.

**Dubbi:** nel testo grezzo una riga `Sicurezza:` che sta *dentro* il tratto tra graffe di un testo libero (non JSON) si ferma ancora alla prima virgoletta. È il compromesso proposto dal revisore, e i report canonici in JSON non lo toccano.

## Giro 2

Commit `62c6512` «tollgate C3: righe Sicurezza: intere anche con le graffe». Chiusi N1 e N2 di `task-8-rereview-1.md`.

- **N1** (`spikes/b1/flowreg.py`): ho tolto il taglio in tre tratti. Nel testo grezzo con una `{`, `_raw_lines` legge riga per riga. Su ogni riga `Sicurezza:` prende la corrispondenza di `SECURITY_RAW`, cioè fino alla prima virgoletta non preceduta da `\`. Questa resta la fine della riga solo se dopo la virgoletta viene la fine di una stringa JSON (`JSON_STRING_END`: `,`, `}`, `]` o la fine della riga), cioè nel caso di un JSON rotto. Negli altri casi la riga va fino in fondo. I due esempi del rilievo ora sono test in `test_flowreg_security_lines`. RED su 9e6686b: il primo esempio dava `Sicurezza: il titolo non entra in $` (FAIL), il secondo `Sicurezza: mai ${{ b }}` (provato su flowreg di 9e6686b). Tutti i casi di m1 restano verdi: JSON rotto, testo libero con `${{ }}`, stringa JSON.
- **N2** (`spikes/run-b1-flow.sh`, `scrivi_limiti`): ho ricomposto la riga `(ci)` in quattro righe a capo regolare. In `test_real_registra_flags_tools_ci` ci sono due asserzioni nuove: la frase «Il workflow del progetto di prova sta sotto …» deve essere intera nel testo unito, e nessuna riga del blocco `(ci)` può superare 135 caratteri o finire con « di». Entrambe erano rosse sul testo vecchio (la prima riga misurava 136 caratteri). L'asserzione esistente «non lo legge» ora controlla «GitHub non lo legge» sul testo unito, perché la frase va a capo.

**Test:** `bash -n spikes/run-b1-flow.sh` ok. `PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_b1_scripts` dà 183 test OK, lo stesso con python3 dà 183 OK. Nessun «unclosed».

**Dubbi:** resta un solo caso. In un report che contiene una `{`, una riga di testo libero si ferma alla sua *prima* virgoletta se subito dopo vengono `,`, `}`, `]` o la fine della riga (per esempio `Sicurezza: niente valori "" vuoti, …` o una riga che finisce con una virgoletta). `Sicurezza: uso "x", poi …` invece resta intera, perché dopo la prima virgoletta viene `x`. È raro, e il conto «N di M» resta giusto.
