# Task 3: revisione (commit 1b19c87, pacchetto `review-6584c9e..1b19c87.diff`)

Revisore: Fable. Sola lettura. Test mirati solo su una copia `git archive 1b19c87` in `/tmp/tollgate-rev-…`, con `python3 -B`, cancellata alla fine. La suite non è stata rilanciata.

## Aderenza

- ✅ `GET …/issues/{n}/parent`: 200 con l'issue madre e `number`, 404 senza madre o con un'issue che non c'è (`tests/fakegh.py:1209-1218`, rotta in `_C5_ROUTES`, `:1439-1442`). Vale per `issues` e per `open_issues` (`_raw_issue`, `:1158-1162`). Con il token delle bacheche senza `repo` dà 404, perché eredita il controllo di `_c4_rest` (provato: `HTTP/2.0 404`).
- ✅ `parent_issue_url` nella risposta di un'issue, URL o `null` (`_rest_issue` `:1151`, `_issue_any` `:1165-1174`). Il dato interno `parent` non esce nella risposta.
- ✅ `author_association` per le righe di `open_issues`: `OWNER` o `NONE` (`:1150`). ⚠️ Le issue di `issues` lo hanno solo se i dati lo dichiarano; se manca, `gh.issue` dà la stringa vuota, quindi il prodotto dirà `not_owner`. È più severo del vero, non più gentile: lo accetto. I Task 10 che mettono una fetta in `issues` devono scriverlo nei dati.
- ✅ `PATCH …/issues/{n}` con `state_reason` conservato, sulla rotta della sonda allargata e non duplicata (`_r_set_state`, `:1361-1375`), come chiede carry. Un valore sconosciuto dà 422 e non scrive niente. La `PATCH` di una PR non lo conserva.
- ✅ Lista delle sotto-issue nella forma esatta del Task 10 (`_flow_sub_issues`, `:1479-1499`): una riga JSON per elemento, filtro diverso rifiutato, una sola pagina senza `--paginate`, 404 per una madre assente.
- ✅ La lettura dell'issue del flusso legge `issues` e poi `open_issues` (`:1607`), con `author_association`.
- ✅ D13: `merge_pr_closing(data_path, number)` sta in `tests/helpers.py:119-150`. Chiude solo se la base è il ramo predefinito, e solo la prima riga «Closes #k». `test_merge_closes_issue_of_closes_line` sta in `tests/test_fakegh.py` e lo usa.
- ✅ Tutto registrato nel log: `main` registra ogni chiamata prima di rispondere, e i test lo controllano per `…/parent`, per la lista e per la lettura del flusso.
- ✅ Gli 8 test del piano ci sono, con il caso del ramo non predefinito.
- ✅ Suite: `suite-task-3.log` ha 5165 test `OK` su Python 3.11.16 e 3.13.5, `exit 0`, nessun «unclosed» e nessun avviso.
- ✅ Nessun token, nome utente o host nel diff. Nessuna riga nuova oltre 120 caratteri (le `:678` e `:874` c'erano già).
- ⚠️ Non verificati: il RED riportato e i 403 test «vicini». Li copre la suite verde.

### I quattro dubbi dell'implementatore

1. **`duplicate` in `STATE_REASONS`: accettabile.** `fatti-verificati.md` dice «`completed`, `not_planned`, …», quindi ammette altri valori. Il prodotto manda solo `completed`, e il rifiuto di un valore sconosciuto resta. Resta da sistemare il commento (Minor 2).
2. **`…/parent` solo con `--include`: giusto.** Il gate legge le issue con `ghcli.api(..., include=True)` (`bin/tollgate_gate/github.py:152`), e «404 → `None`, altro stato → `GhError`» del Task 9 si scrive solo così. Provato: `api_status` con 403 su quel percorso dà `status` 403.
3. **Guasti sulla lista del flusso: i test del Task 10 restano scrivibili.** Provato sulla copia:
   - `api_status` con la chiave `repos/{owner}/{repo}/issues/<n>/sub_issues?per_page=100` e stato 500 dà `GhError`, mentre la lettura dell'issue resta buona. Basta per `test_start_spec_refuses_when_github_fails` e `test_adopt_github_error_is_a_warning`.
   - `network_down` funziona come sempre.
   - `api_flaky`, `api_rate_limit` e `api_500_after` con la chiave del percorso sono ignorati in silenzio. Si agganciano solo con la chiave `GET <filtro jq>`. È un limite che `_fault_keys` aveva già; va scritto nel docstring (Minor 3).
4. **`merge_pr_closing`: conforme a D13.** Una PR senza `baseRefName` solleva `ValueError` prima di scrivere (provato: lo stato resta `OPEN`), e `pr create` del finto scrive sempre `baseRefName` (`tests/fakegh.py:1683`). Resta un rischio, vedi Minor 1.

## Punti di forza

- Dove il comportamento vero non è noto, il finto è severo: filtro `--jq` diverso rifiutato, madre presente solo in `issues` rifiutata con un messaggio chiaro, dato `parent` che punta a una madre assente rifiutato, `state_reason` sconosciuto rifiutato.
- Le supposizioni sono dichiarate nel docstring e nei commenti («mai viste da una sonda», «supposto»).
- La rotta `PATCH` è allargata con due righe, senza una seconda rotta.
- `_issue_any` e `_raw_issue` tengono in un punto solo la regola «prima `issues`, poi `open_issues`».
- I test passano dalle stesse funzioni del prodotto (`ghcli.api`, `ghcli.rest`, `gh.issue`, `run_json_lines`) e controllano anche il file dei dati e il log.
- L'aiuto scrive il file con `os.replace`, e i suoi errori arrivano prima di ogni scrittura.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. **`tests/helpers.py:112`, `:133-144`: l'aiuto chiude meno del vero (imposto da D13).** GitHub chiude tutte le issue citate con una parola chiave, fino a 10 e anche a metà riga. L'aiuto chiude solo la prima riga `closes` a inizio riga, e il test lo fissa (`tests/test_fakegh.py:889`). Provato: un corpo con «closes #k» a metà riga o con «Fixes #k» dà `None`. Oggi nessun difetto passa, perché `prbody._render` scrive una sola riga `Closes` e il resto del corpo sta nei recinti. Ma un corpo che un domani nominasse anche la madre la chiuderebbe subito sul vero e non nel finto (Review Focus 1). Correzione che resta dentro D13: l'aiuto solleva `ValueError` se il corpo, fuori dai recinti, ha più di un riferimento con una parola chiave di chiusura.
2. **`tests/fakegh.py:455-456`: il commento cita una fonte non registrata.** Dice «i valori della pagina ufficiale», ma `fatti-verificati.md` ne elenca due e l'implementatore dichiara di averli scritti a memoria. Correzione: scrivere «supposto» per `duplicate` e `reopened`, oppure aggiungere il fatto in `fatti-verificati.md`.
3. **`tests/fakegh.py:178-181`, `:1479-1483`: guasti ignorati in silenzio sulla lista del flusso.** `_fault_keys` usa `argv[-1]`, che qui è il filtro. Un test del Task 10 che scrive `api_flaky` con il percorso riceve una risposta buona senza alcun segnale. Correzione minima: una riga nel docstring di `_flow_sub_issues` e del modulo («per questa forma i guasti sono `api_status` e `network_down`»). In alternativa `_fault_keys` può cercare il percorso tra gli argomenti quando c'è `--jq`.
4. **`tests/fakegh.py:1365`, `:1165-1174`: un'issue presente in tutti e due i depositi diverge.** La `PATCH` cambia solo la riga di `open_issues`, mentre le letture preferiscono `issues`. Provato: dopo una `PATCH` riuscita (200) la lettura del flusso dà ancora `OPEN`. Una `PATCH` su un'issue solo di `issues` dà 404. `merge_pr_closing` invece chiude in tutti e due. Il guasto è visibile, non silenzioso, ma è una trappola per i Task 4, 7 e 8. Correzione: una riga nel docstring («un numero sta in un solo deposito; la madre di un test delle fette sta in `open_issues`»), oppure `_issue_any` rifiuta un numero presente in entrambi.
5. **`tests/test_fakegh.py:766-767`: asserzione debole.** Il commento dice «senza `--include` è un'uscita 1, come gh», ma il `GhError` nasce da «chiamata non prevista» e non da un 404. L'asserzione passerebbe per qualunque guasto. Correzione: controllare il testo dell'errore, o togliere «come gh».
6. **Copertura.** Mancano tre casi: `merge_pr_closing` su una PR senza `baseRefName` (`ValueError`), il rifiuto di una madre presente solo in `issues` nella lista del flusso (`tests/fakegh.py:1490-1491`), e il `_fail` di `_r_parent` con una madre assente dai dati (`:1216-1217`). Sono tre rami severi senza un test che li tenga.
7. **`tests/helpers.py:111`: `FAKEGH_DEFAULT_BRANCH = "main"` ripete `DEFAULT_REPOSITORY["default_branch"]`** di `tests/fakegh.py:431`. Il commento lo dice. Un'asserzione nel `PageTest`, che importa già `fakegh`, terrebbe uguali i due valori.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutte le forme del brief e le due decisioni di carry sono presenti, provate dai test e dalla suite verde. Il finto non è più gentile del vero sui punti che il task nomina. I sette rilievi sono rifiniture; l'1, il 3 e il 4 conviene chiuderli prima dei Task 7, 8 e 10, che useranno queste forme.
