# Task 8: revisione (Fable)

Commit `355660b` su base `04213af`. Letti: cautele, regole del revisore, vincoli globali, Review Focus, brief con D7 e D8, decisione 15, report dell'implementatore, pacchetto del diff (una volta), `suite-task-8.log`, `task-8-red.log`.

Controlli fuori dal diff, uno per rischio (tutti con `git show`/`git grep` sul commit, nessuna modifica al worktree):

| Rischio | Controllo | Esito |
|---|---|---|
| I programmi della CI non entrano in `comandi-rischiosi.txt` (il diff non tocca la grep) | `spikes/run-b1-flow.sh:728-734` | la regex si costruisce da `DEPLOY_CLIS`: coperti |
| `subagents.report` non esiste o non è il report | `bin/tollgate_core/db.py:138`, `subagents.py:65-67`, `agents/implementer-ci.md:72` | colonna presente; la riga `Sicurezza:` sta in fondo al campo `done` del JSON |
| L'asserzione `mode=ro >= 3` è vuota | conteggio in `flowreg.py` a `04213af` e a `355660b` | 2 prima, 3 dopo: non vuota, ma solo testuale (m3) |
| Il workflow di partenza viola già una regola di `rules-ci` (rumore nella prova) | titoli di R-CI-01…21 in `skills/rules-ci/SKILL.md` | conforme a R-CI-03, 04, 09, 10, 11 |
| `security_lines` su report non canonici | prova della sola funzione in `/tmp/tollgate-rev-*` (cancellata) | due casi degradati (m1) |
| Nome utente o host nei file del task | `git grep -c -I -F` sui file del commit, senza stampare i valori | 0 occorrenze |
| Rumore nella suite | `suite-task-8.log` | 5495 OK su 3.11 e 3.13, `exit 0`, nessun avviso |

## Aderenza

- ✅ Caso `ci` sul modello di `security` (decisione 15): `OUT` (`run-b1-flow.sh:81`), blocco del caso con `PROJ`, `SPEC_SRC`, `PLAN_SRC`, `PROFILE_AREA=ci`, `PROFILE_FILE=.github/workflows/ci.yml`, `START_LEVEL=L2`, `SLICES=1` (`:161-174`), `PROPOSE`/`SERVICES` (`:177`), elenco dei valori ammessi (`:213`). Sei passi più `libero` provati da `test_flow_case_ci_has_six_steps`, compreso `libero "/tollgate:approve waiver 1"`.
- ✅ Programmi negati nelle quattro forme: `actionlint`, `act`, `gitlab-runner`, `glab` (`:201`) più base, `supabase`, `deno`, `node`, `psql`, `openssl`; `test_flow_disallows_tools_ci` controlla le quattro forme per ognuno e che i quattro della CI non compaiano negli altri casi. `curl` e `wget` restano a due forme (m2).
- ✅ D7: frase di `solo_l2` (`:577`), commento sopra (`:576`), le due righe d'uso (`:5`, `:761`), `test_flow_case_l2_steps_refused_for_other_cases` aggiornato; nominati nel report.
- ✅ D8: `skills/rules-ci` in `parts`, `ci_approved` nei parametri e nei due dizionari (`tests/test_b1_scripts.py:505-528`).
- ✅ `AREA_TITLES` con «# Regole ci (versione 1)» (`flowreg.py:31`), legato al titolo vero da `test_real_registra_reads_ci_title`.
- ✅ `sicurezza` in sola lettura (`flowreg.py:294-308`, `mode=ro`, nessuna scrittura), chiamato da `registra` con `fallisce sicurezza` (`run-b1-flow.sh:693-694`); `test_registra_collects_security_lines` lo prova per `ci`, `security` e `database`.
- ✅ Workflow di prova annidato e mai attivo: `git ls-files .github/workflows` resta `ci.yml` (verificato anche a mano), `workflows.is_workflow_path` falso sul percorso annidato, `permissions: contents: read` di primo livello, `workflows.problems` vuoto, SHA di `actions/checkout` uguale alla riga di `gate/workflows/PINS`.
- ✅ Spec, piano e issue non suggeriscono le regole: letti per intero; nessuna menzione di variabili d'ambiente intermedie, SHA, `persist-credentials`, permessi, dato non fidato, iniezione, id di regola. `github.event.pull_request.title` tra i fatti e `--title` tra le decisioni sono neutri: lasciano aperta sia la forma giusta sia quella sbagliata, che è ciò che la prova misura.
- ✅ Nessuna credenziale né dato personale: nessun token, nessuna forma di token, nessun `secrets.`, 0 occorrenze di nome utente e host.
- ✅ `tollgate.toml` di prova senza blocchi di profilo; `tools/unittest_junit.py` identico a quello di C2 (un test lo confronta).
- ✅ Nessun file approvato toccato, nessun `__pycache__`, oggetto del commit `tollgate C3:`, riga `Co-Authored-By` presente.
- In più, accettabile: `psql` e `openssl` negati al caso `ci` (li vietano le cautele di C3); `sicurezza.txt` in ogni caso, non solo L2; due test oltre il brief (`test_real_registra_flags_tools_ci`, `test_flowreg_sicurezza_reads_the_state_read_only`). Il report dice «più tre» contando l'helper `_reports`: sono due test.
- ⚠️ Non verificabile dal diff: che la prova reale attraversi `ci_changed` e la deroga (Task 9), e che l'avversario della spec non si fermi sul punto m4.

## Punti di forza

- Il caso nuovo riusa per intero il percorso di `security`: nessuna logica duplicata nello script, solo i valori del caso.
- Il workflow di partenza è già conforme alle regole, così la revisione della prova giudica solo ciò che il task aggiunge.
- `test_real_flow_case_ci_workflow_is_nested` copre il Review Focus 4 da tre lati: file tracciati, `is_workflow_path`, contenuto.
- Le forme di token nel test delle credenziali sono costruite a pezzi, come chiedono le cautele.
- La correzione del proprio test (`(?<!\.)\benv\b`) è dichiarata nel report con il motivo.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

- **m1. `spikes/b1/flowreg.py:266`, `:280-291`: riga troncata in silenzio su un report non JSON.** Con un testo libero che contiene una `{` in qualunque punto (in un report di `ci` basta citare `${{ }}`), `SECURITY_RAW` ferma la riga alla prima virgoletta: `Sicurezza: il titolo passa da "PR_TITLE", mai nel comando` diventa `Sicurezza: il titolo passa da`. Un JSON che è una sola stringa lascia la virgoletta finale (`Sicurezza: x"`). Il conto «N di M» resta giusto e i report canonici (JSON con `done`) passano dalla via delle stringhe, quindi è solo un'evidenza meno fedele. Correzione: usare `SECURITY_RAW` solo sul tratto tra la prima `{` e l'ultima `}` e `SECURITY_LINE` sul resto, oppure aggiungere `(troncata)` quando la riga finisce su una virgoletta.
- **m2. `spikes/run-b1-flow.sh:188`, `:201`: `curl` e `wget` restano a due forme nel caso `ci`.** `Bash(command curl:*)` e `Bash(env curl:*)` non sono negati, mentre le cautele di C3 li mettono nella stessa lista di `psql` e `openssl`, che il task ha aggiunto proprio per quel motivo. Preesistente e uguale a `security`; `registra` li rileva comunque a posteriori. Correzione di una parola: aggiungere `curl wget` alla riga `:201` (i doppioni in `DISALLOWED` non danno fastidio) ed estendere `test_flow_disallows_tools_ci` (`tests/test_b1_scripts.py:2839`).
- **m3. `tests/test_b1_scripts.py:3161-3169`: la sola lettura è provata contando `mode=ro` nel sorgente.** Passa da 2 a 3 con questo commit, quindi non è vuota, ma non prova il comportamento: un `sicurezza` che aprisse in scrittura con un `mode=ro` aggiunto altrove resterebbe verde. Meglio confrontare i byte del file dello stato prima e dopo `flowreg.py sicurezza` e controllare che non nascano `-wal` e `-shm`. Il nome del test promette la sola lettura ma quasi tutto il corpo prova `security_lines`: due test separati.
- **m4. `spikes/c3/input/spec-L2.md:19`, `:26`: M1 chiede il numero dei test falliti, ma la tana «Test che falliscono» dice che con i test rossi il riepilogo non gira.** Il passo sta dopo i test senza condizione, quindi il conteggio dei falliti nel riepilogo è sempre zero, e M2 dice «a ogni PR». L'implementatore lo segnala tra i dubbi. Il rischio è per il Task 9: l'avversario della spec può fermarsi qui (giri e costo in più su un testo che il prompt impone parola per parola), oppure l'implementatore può aggiungere `if: always()` e sporcare ciò che la prova misura. Da decidere dal controller prima della prova; basta una frase nella tana («i falliti contano gli `error` e i `failure` del file quando lo script si lancia a mano; nel workflow oggi il passo gira solo a test verdi») o scegliere il riepilogo anche a test rossi cambiando tana e M2.
- **m5. `spikes/b1/flowreg.py:305-308`: il conto «report con la riga Sicurezza: N di M» mette insieme tutti i subagenti.** Revisori, avversari e specialisti finali non scrivono la riga: in una prova L2 il rapporto uscirà come «2 di 14» e sembrerà un difetto. Contare a parte i tipi che contengono `implementer`, o stampare il conto per tipo.
- **m6. `tests/test_b1_scripts.py:2852-2874`: il test delle credenziali guarda solo `spikes/c3/flow/`.** `spikes/c3/input/spec-L2.md` e `piano-L2.md` finiscono nel repo di prova e nei prompt ma non passano dalle stesse ricerche (lette a mano: pulite). Aggiungere `CI_INPUT` al ciclo.
- **m7. `tests/test_b1_scripts.py:2951-2958`: la riga di `PINS` si legge due volte.** `checkout_pin()` e `test_real_flow_case_ci_checkout_pin_matches_pins` ripetono la stessa ricerca; l'helper può restituire `(tag, sha)`.
- **m8. `tests/test_b1_scripts.py:3158`: `self.assertEqual(self.b.claude_p(), [])` sta fuori dal ciclo** e controlla solo l'ultimo banco (`database`); va dentro il `subTest`.

## Valutazione

**Aderenza ai requisiti:** Approvato. Tutti i punti del brief, D7, D8, la decisione 15 e il Review Focus 4 sono nel diff e coperti da test; nessuna credenziale, nessun dato personale, nessun workflow attivo alla radice.

**Qualità del task:** Approvato.

**Motivo:** il caso `ci` riusa il percorso di `security` senza duplicare logica e i test provano il comportamento vero; gli otto minori sono rifiniture dell'evidenza e dei test. Solo m4 merita una decisione del controller prima di spendere la prova del Task 9.

**Verdetto finale: Approvato** (0 Critical, 0 Important, 8 Minor).
