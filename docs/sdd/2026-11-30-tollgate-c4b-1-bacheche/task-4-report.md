# Task 4 (C4b-1): i documenti nuovi e `fakegh`, report

Implementatore: opus. Worktree `.claude/worktrees/c4b`, ramo `c4b-bacheche`.

## Cosa ho implementato

### `bin/tollgate_core/ghqueries.py`
Cinque documenti nuovi in `GRAPHQL`, con il fatto accanto (commento Python sopra ogni costante, decisione 16 e D17):
- `FieldOptions($projectId: ID!, $name: String!)`: la parte `field` di `C4ProjectChecks` (C4b S1), `$name` al posto di `$field`.
- `SetOptions($fieldId, $options)`: `C4UpdateStatus` salvo il nome (C4b S2, S3).
- `LinkRepo($projectId, $repositoryId)`: `C4Link` salvo il nome (C4b S10).
- `RepoCard($owner, $name, $login)`: `id`, `open`, `closed`, `rateLimit { cost }` come `RepoCounts` (visto, S16); `defaultBranchRef … statusCheckRollup { state }` e `pullRequests(states: OPEN)` come `C4RepoChecks` (visto, S17); `assigned: issues(states: OPEN, filterBy: {assignee: $login})` con «mai visto da GitHub vero».
- `BoardItems($projectId, $after)`: `items(first: 100, after: $after)`, `pageInfo`, contenuto `Issue { id number state subIssuesSummary { total completed } }` o `DraftIssue { id title body creator { login } }`, `fieldValues(first: 30)` con i frammenti `ProjectV2ItemFieldTextValue { text … }`, `…NumberValue { number … }`, `…SingleSelectValue { name optionId … }`, ognuno con `field { ... on ProjectV2FieldCommon { name } }`. Commenti: `after`/`pageInfo`/`DraftIssue`/`Issue { id }` come `ProjectItems` (visto); `subIssuesSummary` e `fieldValues(first: 30)` «mai visto da GitHub vero».
- `CLIENT`: `RepoCard` → `agent`, gli altri quattro → `board`.
- Nome scelto da me (il piano non lo fissava): l'alias del conteggio delle aperte assegnate è `assigned` (Task 5 lo legge).

### `tests/fakegh.py`
- `STATUS_OPTIONS` con i colori e le descrizioni di C4b S1 (`Todo` GREEN, `In Progress` YELLOW, `Done` PURPLE); prima `GRAY` e descrizione vuota.
- Gestori nuovi: `_g_field_options` (campo assente = errore di S1 come `FieldByName`; campo non a scelta singola = `{}`), `_g_repo_card` (riusa `_g_checks` per `defaultBranchRef`/`pullRequests`, `_counts` per aperte/chiuse, `assigned` dalle issue aperte con il login tra gli `assignees`, senza maiuscole; `rateLimit.cost` 1), `_g_board_items` con `_board_content` (`subIssuesSummary` dalle `sub_issues` e dagli stati delle figlie; `{}` per una PR) e `_field_values` (prima `Title` incorporato, supposto, poi i valori nell'ordine dei campi; data/iterazione = `{}`; al più 30). `SetOptions` e `LinkRepo` usano i gestori di `C4UpdateStatus` e `C4Link`.
- `repository.default_branch_rollup` (`statusCheckRollup` `{state}` o nullo, S17; vale anche per `C4RepoChecks`) e `repository.owner` (se c'è, `need_repo` risolve solo quel proprietario, senza maiuscole; vale per tutti i documenti con `repository(owner:)`, ma nessun dato esistente lo scrive).
- D2: `_Gql.hides_private()`: con `repository.private` **scritto** vero e senza `repo` negli scope, `AddItem` e `LinkRepo` (e `C4Link`) danno `NOT_FOUND` (C4b S6, S10). La regola REST (manca = vero) non cambia. La docstring dice le due letture.
- `_not_found` senza `kind`: il messaggio prende il punto finale visto (C4b S15/S6); docstring aggiornate di `_not_found`, `_gql_reply` (S15 ora visto) e `need_repo`. Docstring del modulo: chiavi di `repository`, paragrafo sulle forme di C4b, `BoardItems` tra le liste paginate.

### Test
- `tests/test_fakegh.py`, classe nuova `C4bFormsTest` (dati con `board_scopes` `project, repo`): `test_fakegh_default_status_like_probe`, `test_fakegh_set_options_keeps_values_with_ids`, `test_fakegh_set_options_without_ids_loses_values`, `test_fakegh_link_repeat_ok`, `test_fakegh_add_item_private_without_repo`, `test_fakegh_repo_card` (12 aperte, 18 chiuse, 2 assegnate con maiuscole diverse, una chiusa assegnata e una PR esclusa, `SUCCESS`, S17 nullo, S19, altro proprietario, agente senza `repo`), `test_fakegh_board_items_pages`.
- `tests/test_c4_probe.py`: `UNPROBED_C4B` con il commento «mai visti da GitHub vero: la prima prova è di C6»; `test_probe_uses_product_documents` ora `product - called == NOT_PROBED | UNPROBED_C4B`; classe nuova `C4bDocumentsTest` con `test_new_documents_registered`, `test_new_documents_follow_probe` (testo identico salvo il nome per `SetOptions`/`LinkRepo`; righe di `C4ProjectChecks`, `C4RepoChecks`, `RepoCounts`, `ProjectItems` contenute nei documenti nuovi), `test_probe_queries_still_import` (anche il caso negativo: con un nome in comune `queries.py` solleva davvero `ImportError`).
- `tests/test_p4_ghguard.py` (D1): cinque campioni in `C4_SAMPLES` con gli id già registrati (`PVT_p`, `PVTSSF_f`, `OPT_o`, `R_repo`; `RepoCard` con `OWNER`/`PROBE_NAME`). `spikes/gh-p4/ghguard.py` e `spikes/c4/probe.py` non toccati.

## Evidenza TDD

RED: `python3 -B -m unittest tests.test_fakegh.C4bFormsTest tests.test_c4_probe.C4bDocumentsTest tests.test_c4_probe.ControllaTest.test_probe_uses_product_documents tests.test_p4_ghguard.C4ProfileTest` (uscita completa in `task-4-red.log`):
```
ERROR: test_fakegh_board_items_pages ... KeyError: 'FieldOptions'
ERROR: test_fakegh_default_status_like_probe ... KeyError: 'FieldOptions'
ERROR: test_fakegh_link_repeat_ok ... KeyError: 'LinkRepo'
ERROR: test_fakegh_repo_card ... KeyError: 'RepoCard'
ERROR: test_fakegh_set_options_keeps_values_with_ids ... KeyError: 'FieldOptions'
ERROR: test_fakegh_set_options_without_ids_loses_values ... KeyError: 'FieldOptions'
ERROR: test_new_documents_follow_probe ... KeyError: 'SetOptions'
ERROR: test_c4_every_id_registered ... KeyError: 'FieldOptions'
FAIL: test_fakegh_add_item_private_without_repo ... Tuples differ: (200, None) != (200, 'rejected')
FAIL: test_new_documents_registered ... not less than or equal to {...}
FAIL: test_probe_queries_still_import ... not less than or equal to {...}
FAIL: test_probe_uses_product_documents ... Items in the second set but not the first: LinkRepo, BoardItems, ...
FAIL: test_c4_allows_product_documents ... Items in the first set but not the second: LinkRepo, BoardItems, ...
Ran 28 tests  FAILED (failures=5, errors=8)
```

GREEN: `python3 -B -m unittest tests.test_fakegh tests.test_c4_probe tests.test_p4_ghguard` → `Ran 161 tests ... OK` (`task-4-green.log`). In più, i cinque file con `board_scopes` `project` e gli strati: `python3 -B -m unittest tests.test_ghops tests.test_ghdrain tests.test_board_cli tests.test_outbound_canaries tests.test_layers` → `Ran 137 tests ... OK` (`test_fakegh` già sopra).

Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → vedi sotto, «Suite».

## Scostamenti dal piano
- Brief, «Files»: tocco anche `tests/test_p4_ghguard.py` (decisione D1 del controller).
- I tre test `test_new_documents_registered`, `test_new_documents_follow_probe`, `test_probe_queries_still_import` stanno in `tests/test_c4_probe.py` (lì c'è già il modulo `queries` della sonda); gli altri in `tests/test_fakegh.py`.
- `owner` di `repository`: il piano lo nomina senza dire a cosa serve; l'ho reso il proprietario che `repository(owner:)` risolve (senza maiuscole), facoltativo. Se il Task 5 intendeva altro, è una riga in `need_repo`.
- `fieldValues` di `fakegh` dà anche il campo incorporato `Title` (supposto dalla pagina ufficiale, non visto): più severo di un elenco con i soli campi di tollgate, così il Task 5 deve leggere per nome di campo.

## Autorevisione
- Ogni documento nuovo: variabili `ID` che finiscono in `Id` (`test_c4_id_variables_named_id` verde), nessun import in `ghqueries`, nessun nome che copre la sonda.
- Righe nuove ≤ 121 caratteri; nessun `__pycache__`; nessun token, login vero o nome del repo di prova nei file (solo `prova`, `PROVA-123`, gli id finti dei test).
- `spikes/c4/probe.py` e `spikes/gh-p4/ghguard.py` invariati; `ControllaTest` (la sonda a secco su `fakegh`) verde con i colori nuovi di `Status`.

## Dubbi
- L'alias `assigned` di `RepoCard` e la forma di `fieldValues` (frammenti text/number/single select) li deve usare il Task 5 così come sono.
- Il messaggio di `NOT_FOUND` per `LinkRepo` con il solo `project` non è nel rapporto della sonda: uso quello di S6, scritto «supposto» accanto.

## Suite
`PYTHONWARNINGS=error::ResourceWarning tests/run` (`suite-task-4.log`): Python 3.11.16 `Ran 4901 tests ... OK (skipped=16)`; Python 3.13.5 `Ran 4901 tests ... OK (skipped=14)`; `exit 0`; nessun «unclosed».

## Commit
`6c872be` tollgate C4b-1: documenti delle bacheche copiati da quelli visti dalla sonda, e fakegh

Status: DONE

## Fix round 1

Rilievi della revisione Fable (`task-4-review.md`): I1 e i minori M1-M6. File: `tests/fakegh.py`, `tests/test_fakegh.py`.

- **I1.** `_field_values`: per un elemento che è un'issue o una PR, dopo `Title`, un `{}` per il repository sempre e un altro `{}` se la riga ha `assignees` (commento: «supposto dalla pagina ufficiale, mai visto da GitHub vero»); docstring aggiornata. In `test_fakegh_board_items_pages`: l'issue ha esattamente un `{}`, la bozza nessuno; dopo `assignees_add` i `{}` diventano due.
- **M3.** `number` in `fieldValues` risponde `float` (`2.0`, il `Float` di GitHub); il test lo asserisce con `assertIsInstance(..., float)`. Nessun test esistente rotto.
- **M5.** `_g_update_status` (`SetOptions` e `C4UpdateStatus`) su un campo che non è a scelta singola: errore GraphQL senza `type` (testo supposto), non più `KeyError`. Test nuovo `test_fakegh_set_options_on_text_field_is_an_error`.
- **M1.** Commento in `_g_repo_card`: il confronto senza maiuscole di `assigned` è supposto.
- **M2.** Docstring di `_g_board_items`: non applica `hides_private`; nessun test ci deve contare.
- **M4.** Commento in `_g_checks`: la forma non nulla `{state: …}` di `default_branch_rollup` è supposta (S17 ha visto solo il nullo).
- **M6.** Docstring di `_field_missing`: il `type` `NOT_FOUND` è supposto, né la sonda di C4a né quella di C4b l'hanno registrato.

RED (`task-4-fix-1-red.log`), `python3 -B -m unittest tests.test_fakegh.C4bFormsTest`:
```
FAIL: test_fakegh_board_items_pages ... AssertionError: 2 is not an instance of <class 'float'>
FAIL: test_fakegh_set_options_on_text_field_is_an_error ... AssertionError: None != 200
Ran 8 tests  FAILED (failures=2)
```
Dopo il solo `float`, `test_fakegh_board_items_pages` di nuovo rosso sui nodi vuoti (I1):
```
    self.assertEqual(issue_node["fieldValues"]["nodes"].count({}), 1)
AssertionError: 0 != 1
FAILED (failures=1)
```
GREEN (`task-4-fix-1-green.log`): `python3 -B -m unittest tests.test_fakegh tests.test_c4_probe tests.test_p4_ghguard` → `Ran 162 tests ... OK`.

Suite (`suite-task-4-fix-1.log`), `PYTHONWARNINGS=error::ResourceWarning tests/run`: Python 3.11.16 `Ran 4902 tests ... OK (skipped=16)`; Python 3.13.5 `Ran 4902 tests ... OK (skipped=14)`; `exit 0`; nessun «unclosed».

Commit del giro: vedi `git log` (oggetto «tollgate C4b-1: fakegh meno gentile di GitHub in fieldValues, giro 1 della revisione del Task 4»).

Status: DONE
