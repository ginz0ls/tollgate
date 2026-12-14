# Task 3: report dell'implementatore

**Stato:** DONE. Commit `1b19c87` «tollgate C5: fakegh con la madre di una sotto-issue e la chiusura al merge».

## Cosa ho fatto

In `tests/fakegh.py`:
- **Madre di un'issue.** È il dato `parent` (un numero). Lo scrive il `POST` della sotto-issue in `open_issues`, come già succedeva. Un test può metterlo anche su un'issue di `issues`.
- **`GET …/issues/{n}/parent`** (`_r_parent`, nella nuova tupla `_C5_ROUTES` che `_c4_rest` scorre dopo `_C4_PROBE_ROUTES`). Risponde nella forma `--include`, cioè quella di `ghcli.api(include=True)` che il Task 9 userà in `github.parent`. Dà 200 con l'issue madre presa da `issues` o da `open_issues`, `number` compreso. Dà 404 se l'issue non ha madre o non esiste (è una supposizione, come dice il brief). Se il dato `parent` punta a una madre che manca dai dati, esce con 1 (`_fail`): sono dati sbagliati, quindi meglio un errore che un 404.
- **`parent_issue_url`** nella risposta di `GET …/issues/{n}`: l'URL API della madre (`https://api.github.com/repos/<proprietario>/flow/issues/<N>`) oppure `null`. Vale per le righe di `open_issues` (`_rest_issue`) e per le issue di `issues` (`_issue_any`, che toglie il dato interno `parent` dalla risposta).
- **`author_association`** per le righe di `open_issues`: `OWNER` se il login dell'autore è il proprietario del repo, `NONE` altrimenti. Il proprietario è `repository.owner` se c'è, altrimenti il `viewer` dell'agente. Il confronto ignora le maiuscole. Le issue di `issues` lo dichiarano nei dati, come prima: non lo calcolo per loro, così i test esistenti che ne fanno a meno non cambiano.
- **`state_reason`**: `_rest_issue` lo restituisce (`null` di default). `PATCH …/issues/{n}` lo accetta e lo conserva: ho allargato la rotta della sonda `_r_set_state` senza duplicarla, come chiede carry. Un valore fuori da `completed`, `not_planned`, `duplicate`, `reopened` (o `null`) dà 422 e non scrive niente. La `PATCH` di `pulls/<n>` non lo conserva.
- **Lettura dell'issue del flusso** (`api repos/{owner}/{repo}/issues/<n>`, senza `--include`): legge prima `issues` e poi `open_issues` (`_issue_any`), quindi una sotto-issue creata dalla coda si legge come le altre e ha `author_association`. Anche `issue_get` (forma `--include`) passa ora da `_issue_any`.
- **Lista delle sotto-issue del flusso** (`_flow_sub_issues`), nella forma esatta del Task 10: `api --paginate repos/{owner}/{repo}/issues/<n>/sub_issues?per_page=100 --jq SUB_ISSUES_JQ`. Stampa una riga JSON `{number, state, body, author}` per ogni sotto-issue di `open_issues`, nell'ordine dei collegamenti. Il filtro non si valuta, come per la forma delle PR. Un `--jq` diverso da quello del Task 10 esce con 1. Senza `--paginate` dà solo la prima pagina (100). Una madre che non esiste dà 404 (uscita 1). Una madre presente solo in `issues` esce con 1 e un messaggio chiaro.
- Docstring del modulo aggiornata con un paragrafo sulle forme di C5.

In `tests/helpers.py` (D13): `merge_pr_closing(data_path, number)` riscrive il file dei dati.
- Mette la PR di `prs` `MERGED` e le dà un `mergedAt`.
- Solo se `baseRefName` è il ramo predefinito (`repository.default_branch`, `main` se manca, come `fakegh`), chiude l'issue della prima riga «Closes #k» del corpo. In `issues` la mette `CLOSED`; in `open_issues` la mette `closed` con `state_reason` `completed`.
- Restituisce k se ha chiuso l'issue, altrimenti `None`.
- Una PR che non esiste solleva `KeyError`; una PR senza `baseRefName` solleva `ValueError`.

## Test (TDD)

Ho aggiunto la classe `SliceFormsTest` in `tests/test_fakegh.py`, con gli 8 test del piano: `test_parent_of_sub_issue`, `test_parent_of_plain_issue_is_404`, `test_issue_has_parent_issue_url`, `test_issue_author_association`, `test_patch_state_reason`, `test_flow_lists_sub_issues_paginated`, `test_flow_reads_queue_created_issue`, `test_merge_closes_issue_of_closes_line`. L'ultimo controlla anche che una PR verso un ramo che non è il predefinito non chiuda l'issue.

**RED** (`python3 -B -m unittest tests.test_fakegh.SliceFormsTest`): `Ran 8 tests`, `FAILED (errors=11)`, tutti per l'assenza delle forme. Gli errori:
- `chiamata non prevista: api --include repos/prova/flow/issues/102/parent` (e gli altri `…/parent`);
- `KeyError: 'parent_issue_url'`, `KeyError: 'author_association'`, `KeyError: 'state_reason'`;
- `fakegh: issue 101 assente dai dati` (la lettura del flusso);
- `chiamata non prevista: api --paginate repos/{owner}/{repo}/issues/101/sub_issues?per_page=100 --jq …`;
- `ImportError: cannot import name 'merge_pr_closing'`.

**GREEN:** `python3 -B -m unittest tests.test_fakegh` dà `Ran 43 tests … OK`.

Test vicini (`test_ghops`, `test_ghqueue`, `test_c4_probe`, `test_gate_github`, `test_boards`, `test_p4_ghguard`): `Ran 403 tests … OK`.

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `suite-task-3.log`:
- Python 3.11.16: `Ran 5165 tests in 4597.686s`, `OK (skipped=16)`
- Python 3.13.5: `Ran 5165 tests in 2805.707s`, `OK (skipped=14)`
- `exit 0`; nessun «unclosed» nel log.

La suite copre anche il commit 6584c9e del Task 1: `specdoc` e `test_specdoc` sono verdi.

Nota: avevo lanciato una prima corsa, che ho fermato io stesso dopo pochi minuti (TaskStop) per accorciare una riga di docstring che avevo scritto troppo lunga (165 caratteri). La corsa riportata qui sopra è quella completa sul contenuto committato.

## File cambiati

- `tests/fakegh.py`
- `tests/helpers.py`
- `tests/test_fakegh.py`

## Scostamenti

- **Firma di `merge_pr_closing`.** È `merge_pr_closing(data_path, number)` (D13), non `merge_pr_closing(number)` come nel piano.
- **Una sola issue chiusa.** Si chiude solo l'issue della prima riga «Closes #k» (D13). Il GitHub vero chiude tutte le issue citate con le parole chiave (fino a 10) e non vuole che la parola stia a inizio riga. L'aiuto riconosce solo `closes` (maiuscole o no) a inizio riga, che è la forma che scrive `prbody`.
- **Solo la forma `--include` per `…/parent`.** Senza `--include` la rotta non c'è (esce con «chiamata non prevista»; il test lo prova solo come `GhError`). Il Task 9 dichiara «404 → None», che si legge solo con `--include`.
- **Guasti sulla lista del flusso.** `api_status` funziona (cerca su ogni argomento). Le chiavi `api_flaky`, `api_rate_limit` e `api_500_after` invece si costruiscono su `argv[-1]`, che in questa forma è il filtro `--jq`, non il percorso. I Task 10 che vogliono un guasto su questa lettura devono usare `network_down` o `api_status`. Non ho cambiato `_fault_keys`, che è fuori dal task.

## Autorevisione

- Ho coperto tutte le voci del brief e di carry (D13; la `PATCH` allargata, non duplicata).
- Il log dei comandi registra tutte le forme nuove; i test lo controllano per `…/parent`, per la lista e per la lettura del flusso.
- `fakegh` non è più gentile del vero: 404 senza madre, chiusura solo sul ramo predefinito, `state_reason` sconosciuto rifiutato, `--jq` diverso rifiutato, una sola pagina senza `--paginate`.
- Nessun test importa `fakegh` come modulo per i comandi nuovi.
- Nessun token, nome utente o host nei file.
- Le righe nuove restano entro 120 caratteri. Le righe 678 e 874 erano già più lunghe prima del task.

## Dubbi

1. L'insieme `STATE_REASONS` include `duplicate`. L'ho preso dalla mia conoscenza della pagina ufficiale; `fatti-verificati.md` elenca solo `completed`, `not_planned` e «…». Se `duplicate` non esistesse, il finto sarebbe solo un po' più permissivo.
2. L'URL di `parent_issue_url` usa il nome del repo `flow` scritto a mano, come gli `url` già presenti nei dati. Nessun test di prodotto dovrebbe dipendere dall'URL esatto.
3. Il GitHub vero, alla riapertura di un'issue, mette `state_reason` a `reopened`. Il finto conserva solo ciò che la `PATCH` manda.

## Giro 1 di correzione

Commit `cc657e2` «tollgate C5: fakegh, rifiniture della revisione».

### Cambi (i 7 minor di `task-3-review.md`)
1. **`merge_pr_closing` rifiuta i corpi ambigui.** Se il corpo, fuori dai recinti ``` o ~~~, contiene più di un riferimento con una parola chiave di chiusura (`close[sd]`, `fix(e[sd])`, `resolve[sd]`, anche a metà riga), solleva `ValueError` prima di scrivere. Il comportamento di D13 non cambia: chiude l'issue della prima riga `Closes`, cercata solo fuori dai recinti. `test_merge_closes_issue_of_closes_line` ora mette il secondo `Closes #7` dentro un recinto, perché un corpo con due `Closes` fuori dai recinti verrebbe rifiutato.
2. **Commento di `STATE_REASONS`.** `completed` e `not_planned` vengono dalla pagina ufficiale (fatti verificati); `duplicate` e `reopened` sono marcati come supposti. `fatti-verificati.md` non è toccato.
3. **Guasti sulla lista del flusso.** Il docstring di `_flow_sub_issues` e quello del modulo dicono che per questa forma i guasti sono `api_status` (chiave: il percorso) e `network_down`. Gli altri tre (`api_flaky`, `api_rate_limit`, `api_500_after`) si agganciano ad `argv[-1]`, che qui è il filtro, e con la chiave del percorso vengono ignorati.
4. **Un numero in un solo deposito: solo docstring.** Ho provato il rifiuto in `_issue_any` (tramite `_stores`), ma rompe due test esistenti che mettono l'issue 7 sia in `issues` sia in `open_issues`: `tests.test_adopt.AdoptBoardTest.test_adopt_on_fresh_machine_takes_over` e `tests.test_start.StartBoardTest.test_start_new_work_no_fake_difference`. L'errore era «fakegh: issue 7 sia in issues sia in open_issues». Come da istruzione ho ripiegato sul docstring: quello del modulo e quello di `_stores` dicono che un numero sta in un solo deposito, che le letture prendono `issues` mentre le `PATCH` cambiano `open_issues`, e che la madre di un test delle fette sta in `open_issues`. L'ordine resta: prima `issues`, poi `open_issues`. Ho tolto il test del rifiuto. Il mio `test_flow_reads_queue_created_issue` ora usa numeri diversi nei due depositi.
5. **`test_parent_of_plain_issue_is_404`.** La forma senza `--include` controlla il testo «chiamata non prevista»; ho tolto «come gh».
6. **Tre test nuovi:**
   - `test_merge_refuses_ambiguous_or_baseless_pr`: quattro corpi ambigui e una PR senza `baseRefName` danno `ValueError`, con i dati invariati;
   - `test_flow_sub_issues_refuse_mother_only_in_issues`;
   - `test_parent_missing_mother_fails`: uscita 1 con «issue madre 5 assente dai dati», senza riga di stato.
7. **`PageTest.test_default_branch_matches_helpers`:** controlla `FAKEGH_DEFAULT_BRANCH == fakegh.DEFAULT_REPOSITORY["default_branch"]`.

### Test
- **RED** (`python3 -B -m unittest tests.test_fakegh`): `FAILED (failures=8)`. Hanno fallito i 5 casi di `test_merge_refuses_ambiguous_or_baseless_pr` («ValueError not raised», e `('OPEN', 'CLOSED') != ('OPEN', 'OPEN')`) e i 3 casi del test del rifiuto dei due depositi, poi tolto. I test di copertura del punto 6 e quello del punto 7 sono passati subito: coprono rami che c'erano già.
- **GREEN:** `python3 -B -m unittest tests.test_fakegh` dà `Ran 48 tests … OK`.
- **Test mirati sui file con i due depositi:** `tests.test_adopt tests.test_boards tests.test_c4_probe tests.test_criteria_p4 tests.test_gate_github tests.test_gate_guard tests.test_gate_sentinel tests.test_ghdrain tests.test_ghops tests.test_gh tests.test_start`. Con il rifiuto: `Ran 642 tests`, `FAILED (failures=2)` (i due test del punto 4). Dopo il ripiego, quei due test più `test_fakegh` danno `Ran 49 tests … OK`.
- **Suite** (`suite-task-3-giro1.log`):
  - Python 3.11.16: `Ran 5169 tests in 2683.580s`, `OK (skipped=16)`;
  - Python 3.13.5: `Ran 5169 tests in 2566.096s`, `OK (skipped=14)`;
  - `exit 0`; nessun «unclosed».

### Sha
`cc657e2`
