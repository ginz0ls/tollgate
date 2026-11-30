# Task 5: `fakegh` allineato alla sonda, e i guasti — report

**Status:** DONE_WITH_CONCERNS (i dubbi sono in fondo, nessuno blocca)
**Commit:** `3200279` «tollgate C4a: fakegh allineato alla sonda, 500 dopo la scrittura e limiti di frequenza» (BASE `86d02ec`)
**Suite:** `PYTHONWARNINGS=error::ResourceWarning tests/run` → `exit 0`; 4681 test con il primo interprete (6061 s, OK, 16 saltati), 4681 con il secondo (6418 s, OK, 14 saltati); nessun «unclosed». Log: `W/suite-task-5.log`.

## Cosa ho implementato

### `bin/tollgate_core/ghcli.py`
- `REJECTED_GRAPHQL_TYPES = frozenset({"NOT_FOUND"})` (S7, S9); `AUTH_GRAPHQL_TYPES` resta `{"INSUFFICIENT_SCOPES"}`, provvisorio (S4 non osservabile). Il commento lo dice.
- Le cinque correzioni della revisione del Task 1, ognuna con un test che prima falliva:
  1. `_TOKEN_SHAPE` senza confine a sinistra (resta il minimo di 16): `%20`, una lettera, `_` o una cifra prima della forma → `[token]`.
  2. `call` comincia con `args = list(args)`: una tupla funziona.
  3. La regola «`errors` con `x-ratelimit-remaining: 0`» vale solo con stato sotto 400: un 422 o un 404 così resta `rejected`.
  4. `test_retry_after_min_60` ha il caso `retry-after: 120` → 120 (il codice lo faceva già: il test non era rosso, come previsto dal brief).
  5. `Secret("")` solleva `ValueError` alla costruzione.

### `tests/fakegh.py` (un file solo, vedi «Scostamenti»)
Dati nuovi, per ogni `gh api`, con la chiave `"<METODO> <percorso senza ?query>"` (`"POST graphql"` per GraphQL), in quest'ordine: `sleep_s`, `network_down`, `api_flaky` (invariato, resta prima della scrittura), `api_rate_limit`, `api_500_after`. Poi `graphql_errors`, `assign_ignored`, `list_lag`; `-X` come `--method` (anche per le forme del gate e per la chiave di `api_flaky`); `PATCH issues/<n>` aggiorna titolo, corpo e stato; `DELETE` sulle rotte di C4 (assegnatari, sotto-issue, dipendenze, ramo). Le liste REST paginano (`per_page`, 30 se manca e al più 100; `page`); `FindProject` e `ProjectItems` danno 100 nodi per volta con `after` e `pageInfo` (cursore opaco; uno sconosciuto esce con 1).

Allineamenti alla revisione del Task 3:
- REST su `repos/…` con un client senza `repo` negli scope (il token delle bacheche, `board_scopes` di base `project`) → 404 in un repo privato (`repository.private`, vero se manca); in uno pubblico legge ma non scrive. Con `repo` negli scope riesce (era il token della sonda, S21). `rate_limit` non è toccato.
- Variabile GraphQL obbligatoria mancante o nulla, o `String`/`ID` che non è un testo → `errors` senza `data`, uscita 1, niente eseguito.
- `issue_create` senza titolo (o titolo vuoto, nullo) → 422 «Validation Failed».
- `issues_recent` per numero decrescente (cresce con la creazione), aperte e chiuse, PR comprese (come la REST).
- `FindProject` per sottostringa senza maiuscole resta (è proprio S5), ma con le pagine vere.

### `spikes/c4/probe.py` (per ruling)
`_field_absent(reply, name)`: vero per il campo nullo senza errori **o** per l'errore visto in S1 (HTTP 200, ogni messaggio «Could not resolve to a … with the name <nome>», con o senza il punto finale, con o senza `type`); falso se il campo c'è; ogni altro errore (un `NOT_FOUND` del nodo, il nome di un altro campo, un 5xx, un limite) → `StepFailed`. Il passo S1 lo usa per «Fetta». Gli altri `FieldByName` della sonda (pulizia, S15) chiedono `Status`, che c'è sempre, su Project presenti o cancellati: lì il `NOT_FOUND` del nodo è quello giusto e non cambia niente. `probe.py controlla` resta a uscita 0 (`test_controlla_passes_on_fakegh`, e S1 ora ha `custom_field_absent_before: true` dall'errore, non dal nullo).

### Test
- `tests/test_fakegh.py` (nuovo, 21 test): i dodici del brief (`test_fakegh_500_after_write_applies`, `test_fakegh_rate_limit_headers`, `test_fakegh_graphql_error_at_200`, `test_fakegh_dash_x_method`, `test_fakegh_sub_issue_repeat_like_probe`, `test_fakegh_dependency_repeat_like_probe`, `test_fakegh_assign_ignored`, `test_fakegh_network_down`, `test_fakegh_pages`, `test_fakegh_sleep`, `test_fakegh_scope_error_like_probe`, `test_classify_matches_fakegh_forms`) più `test_500_after_comes_after_api_flaky`, `test_500_after_a_rejected_write_is_the_rejection`, `test_update_draft_with_item_id_like_probe` (S9), `test_field_by_name_absent_like_probe` (S1), `test_find_add_draft_counts_like_probe` (S5, S6, S9, S16), e i quattro della revisione del Task 3 (`test_board_rest_is_404_on_private_repo`, `test_missing_required_variable_gives_errors_without_data`, `test_issue_create_rejects_empty_title`, `test_issues_recent_newest_first_all_states_and_lag`, che copre anche `list_lag`, S22).
- `tests/test_ghcli.py`: `test_redact_has_no_left_boundary`, `test_empty_secret_is_refused`, `test_call_accepts_a_tuple`, il caso 120 in `test_retry_after_min_60`, e in `test_classify_table` il 422/404 con `remaining` 0 → `rejected`, `NOT_FOUND` → `rejected`, `NOT_FOUND` misto a un errore senza `type` → `transient`, misto a `INSUFFICIENT_SCOPES` → `auth`; l'asserzione su `REJECTED_GRAPHQL_TYPES` aggiornata.
- `tests/test_c4_probe.py`: `test_s1_absent_field_is_the_seen_error` (sulla corsa di `controlla`) e `FieldAbsentTest` (due test su `_field_absent` con le forme vere e le altre).

`test_classify_matches_fakegh_forms` passa da `ghcli.call` (processo vero di `fakegh`) con: 500 dopo la scrittura → `transient`; rete assente → `transient`; 403 con `retry-after`, 429, 403 col limite secondario nel messaggio, GraphQL 200 con `remaining` 0 → `rate_limit`; errore GraphQL `NOT_FOUND` → `rejected`; errore GraphQL che nomina il limite secondario → `rate_limit`; errore senza `type` → `transient`; scope mancante → `auth`; id inesistente (S7, S9) → `rejected`; campo assente (S1) → `rejected`; variabile obbligatoria mancante → `transient`; sotto-issue ripetuta (S11) e dipendenza ripetuta (S12) → `rejected`; titolo vuoto → `rejected`; REST del token delle bacheche su un repo privato → `rejected`; riuscita → `None`.

## Evidenza TDD

**RED** (prima di ogni modifica al codice, con i test nuovi già scritti):
`timeout 900 python3 -B -m unittest tests.test_fakegh tests.test_ghcli tests.test_c4_probe` → `Ran 97 tests`, `FAILED (failures=46, errors=7)`. Log intero: `W/task-5-red.log`. Tra i rossi: tutti e dodici i test del brief su `fakegh` (salvo `test_fakegh_scope_error_like_probe`, che fissa una forma già presente, quella delle pagine), i quattro della revisione del Task 3, `test_redact_has_no_left_boundary` (4 sottocasi), `test_empty_secret_is_refused`, `test_call_accepts_a_tuple` (`ValueError`), `test_classify_table` (422/404 con `remaining` 0 → `rate_limit` invece di `rejected`; `NOT_FOUND` → `transient`), `FieldAbsentTest` (5 errori: `_field_absent` non esisteva). `test_retry_after_min_60` col caso 120 era già verde (atteso). `test_s1_absent_field_is_the_seen_error` era verde prima (il vecchio `fakegh` dava il nullo che il vecchio script capiva): il rosso che conta per S1 è `FieldAbsentTest`, e con il `fakegh` nuovo e lo script vecchio il passo S1 sarebbe caduto come sulla sonda vera.

**GREEN:**
- `timeout 600 python3 -B -m unittest tests.test_ghcli` → `Ran 51 tests … OK` (dopo `ghcli`).
- `timeout 900 python3 -B -m unittest tests.test_fakegh` → `Ran 21 tests … OK` (dopo `fakegh`).
- `timeout 1200 python3 -B -m unittest tests.test_c4_probe tests.test_fakegh tests.test_ghcli` → `Ran 97 tests in 215.080s OK` (dopo `probe.py`).
- Vicini che usano `fakegh`: `tests.test_gh tests.test_gate_github tests.test_board_cli tests.test_boardtoken` → `Ran 125 tests … OK`.
- Suite completa: `exit 0` (sopra).

## Forme di `fakegh` → fatto della sonda o pagina ufficiale

| Forma | Fonte | Nel codice |
|---|---|---|
| `FieldByName` (e `C4ProjectChecks`) per un campo che non c'è: HTTP 200, errore «Could not resolve to a Unions::ProjectV2FieldConfiguration with the name <nome>», `field` nullo | S1 (messaggio e stato); `type` `NOT_FOUND`, `path` e campo nullo **supposti** (regole GraphQL per un campo nullabile; il `type` lo conferma la sonda di C4b); per `C4ProjectChecks` supposto (stesso `field(name:)`) | `_field_missing` |
| `UpdateDraft` (e la seconda mutazione di `C4Aliased`) con un id che non è di una bozza: `NOT_FOUND`, «Could not resolve to DraftIssue node with the global id of '<ID>'.» | S7, S9 | `_not_found(id, "DraftIssue")` |
| Gli altri id inesistenti (`node(id:)`, Project, campo, elemento): `NOT_FOUND`, «Could not resolve to a node with the global id of '<ID>'» | `type` da S7/S9; messaggio **supposto** (S15 non registrato) | `_not_found(id)` |
| `POST sub_issues` ripetuto: 422, messaggio S11 | S11 | `SUB_ISSUE_REPEATED` |
| `POST blocked_by` ripetuto: 422, messaggio S12 | S12 | `BLOCKED_BY_REPEATED` |
| Sotto-issue di un altro padre, figlia = padre, id che non c'è: 422 «Validation Failed» | **non visto** (era la forma di prima) | `_r_sub_add`, `_r_blocked_add` |
| `issues_recent`: un'issue appena creata non compare nella prima lettura (`list_lag`) | S22 | `_r_issue_create`, `_r_issues_recent` |
| `issues_recent` per creazione decrescente, `state=all` | modello di `ghqueries.REST` (`sort=created&direction=desc`); revisione del Task 3 | `_r_issues_recent` |
| `FindProject`: per parte del titolo, senza maiuscole, subito | S5 | `_g_find_project` |
| `AddItem` ripetuto: stesso id | S6 | `_g_add_item` |
| Due bozze uguali = due schede; `creator.login` = login del token | S9 | `_add_draft` |
| `RepoCounts`: le PR escluse, costo 1 | S16 | `_g_repo_counts` |
| `assignees_add`: 201 con il login nella lista; `assign_ignored` lo ignora in silenzio | S13; pagine (assegnatari: «ignora in silenzio chi non si può assegnare») | `_r_assignees` |
| `--input` con `{query, variables}` | S20 | `_graphql` |
| Scope mancante: `INSUFFICIENT_SCOPES` a HTTP 200 | `type` dalle pagine (decisione 8, provvisorio); **messaggio supposto**; S4 non osservabile | `need_projects` |
| Limite: REST 403/429 con `Retry-After` / `X-Ratelimit-Remaining` / `X-Ratelimit-Reset`; GraphQL 200 con un errore e `X-Ratelimit-Remaining: 0`; secondario che si nomina nel messaggio | pagine sui limiti (fatti verificati, riga «Limiti»); **messaggio di base supposto** («API rate limit exceeded»), quello del secondario lo dà il test | `_rate_limited` |
| 500 dopo la scrittura: uscita 1, niente stdout, `unexpected end of JSON input` | prova P4 (fatti verificati, riga dei ritentativi; `ghcli._TRANSIENT`); S18 non visto | `EMPTY_500`, `_after_write_500` |
| Rete assente: uscita 1, niente stdout, «error connecting to api.github.com …» | **forma del sorgente di gh, non vista**; per `classify` conta solo l'assenza della riga di stato | `NETWORK_DOWN` |
| Variabile obbligatoria mancante: `errors` senza `data` | regole di GraphQL (errore di richiesta prima dell'esecuzione); **testo supposto**, senza `type` (→ `transient`, decisione 8) | `_variable_errors` |
| `issue_create` senza titolo: 422 «Validation Failed» con `missing_field` | **supposto** (forma degli errori di validazione REST, non vista) | `_r_issue_create` |
| REST senza `repo`: 404 su un repo privato | decisione 8 («GitHub risponde 404 invece di 403»); revisione del Task 3; con `repo` riesce (S21) | `_c4_rest` |
| Errore GraphQL a 200: uscita 1, JSON su stdout con le intestazioni, primo messaggio su stderr (`gh: <messaggio>`) | forma che `ghcli.call` ha classificato nei passi riusciti (S7, S9: stato 200, `errors` nel corpo); **lo stderr esatto di gh 2.46 non è registrato** (S15 non visto) | `_gql_reply` |

## File cambiati
- `bin/tollgate_core/ghcli.py`
- `tests/fakegh.py`
- `tests/test_fakegh.py` (nuovo)
- `tests/test_ghcli.py`
- `spikes/c4/probe.py`, `tests/test_c4_probe.py` (per ruling del controller)

## Scostamenti e perché
- **`fakegh` resta un file solo** (da 1263 a 1468 righe). Dividerlo avrebbe voluto un `KEEP_TESTS` in più in `evals/_kit/target.py` e un secondo file nella copia di `test_fakegh_loads_without_spikes`, per un guadagno solo di lettura; il motore di C4a è già separato da un'intestazione (`# ---- C4a`). Se il controller preferisce il modulo a sé, è una mossa meccanica.
- **La regola del 404 REST guarda gli scope, non solo `auth: board`**: con `repo` tra gli scope del token delle bacheche (come nella sonda vera, S21) GitHub avrebbe risposto; così `test_ops_use_declared_client` del Task 6 fallisce con i dati di base (`board_scopes: "project"`), e un test che vuole il token largo lo dice nei dati.
- **`api_rate_limit` ha due chiavi in più, facoltative** (`reset`, `message`): `reset` serve a provare l'attesa fino al reset di `ghcli._retry_after`, `message` il limite secondario (che `classify` riconosce dal testo).
- **`graphql_errors` non esegue il documento** (risponde con quegli errori e `data` nullo); un errore parziale con esecuzione si fa con i dati (id inesistenti).
- **`api_500_after` su una scrittura rifiutata** (4xx) dà la risposta del rifiuto e non consuma il guasto: GitHub non avrebbe applicato niente.
- **Errore di `C4ProjectChecks` per un campo assente**: in più rispetto al brief, perché è lo stesso `field(name:)` di S1 (altrimenti `fakegh` sarebbe stato più gentile lì); nella corsa della sonda non scatta (chiede sempre `Status`).
- **Due asserzioni tolte in GREEN da `tests/test_fakegh.py`**: chiedevano percorsi che il prodotto non spedisce (commenti senza `per_page`/`page`, issue senza `state`); i modelli di `ghqueries.REST` li hanno sempre, e `fakegh` riconosce solo i modelli esatti. Il «30 se manca» resta nel codice di `_page` (come nelle liste del gate), senza test diretto.
- **D22**: i messaggi di S11 e S12 sono di validazione, non nominano il limite secondario: restano `rejected` (chiusa come dice il brief, nessuna domanda al controller). `test_classify_matches_fakegh_forms` ha i due casi.

## Cosa può andare storto, e il test
- Un `fakegh` più gentile di GitHub fa passare un doppione → `test_fakegh_500_after_write_applies` (la scrittura c'è e la seconda chiamata crea il doppione), `test_issues_recent_newest_first_all_states_and_lag` (S22), `test_board_rest_is_404_on_private_repo`.
- `api_500_after` prima di `api_flaky` (un guasto «prima» che scrive) → `test_500_after_comes_after_api_flaky`.
- Una forma d'errore inventata spacciata per vista → la tabella sopra e i commenti nel codice; `test_classify_matches_fakegh_forms` lega ogni forma a una classe.
- Il campo assente di S1 abbandonato come `rejected` → non in `classify` (resta sui `type`, decisione del controller): lo riconosce chi chiama; per la sonda `FieldAbsentTest`, per `ghops` il Task 6.
- La regola del limite con `errors` che prende un 422 → `test_classify_table`.
- Un `Secret` vuoto che fa usare a `gh` le credenziali dell'agente → `test_empty_secret_is_refused`.
- `probe.py controlla` che non esce più 0 → `test_controlla_passes_on_fakegh`.

## Dove `fakegh` resta più gentile di GitHub
- `AddItem` riesce sempre con il solo `project`, anche per un'issue di un repo privato: S6 è riuscito ma con un token che aveva anche `repo`; la risposta vera con il solo `project` la dà la sonda di C4b.
- Un input non valido (`SetField` con `text` su un campo a scelta singola) ha un errore senza `type`, quindi `transient`: il `type` vero non è stato visto (S15).
- Lo stderr di gh 2.46 per un errore GraphQL a 200 è `gh: <messaggio>`; quello vero non è registrato (gh di solito scrive `GraphQL: …`). `classify` guarda lo stderr solo per «secondary rate limit», quindi conta solo lì.
- `INSUFFICIENT_SCOPES` senza le intestazioni `X-OAuth-Scopes`/`X-Accepted-OAuth-Scopes` nella risposta GraphQL; il 403 REST di scope (decisione 8, `x-accepted-oauth-scopes`) non è simulato (si fa con `api_status`).
- `list_lag` solo per le issue in `issues_recent`: un commento appena scritto compare subito in `comments_list` (un ritardo lì non è stato visto né provato).
- Il 500 dopo la scrittura ha una sola forma (senza riga di stato); un 502/504 con riga di stato dopo la scrittura non c'è (con riga di stato `ghcli.call` dà comunque `transient`).
- `issues_recent` ordina per numero (proxy della data di creazione: sui dati costruiti a mano con numeri fuori ordine l'ordine è per numero).
- `C4ProjectChecks` non pagina `items` (sola sonda).
- `sleep_s` e `network_down` valgono solo per `gh api`, non per `gh auth status`.

## Autorevisione
- Completezza rispetto al brief e a `carry.md`: dati del brief tutti presenti (`api_500_after`, `api_rate_limit`, `graphql_errors`, `assign_ignored`, `network_down`, `sleep_s`, pagine REST e GraphQL, `-X`, `DELETE`, `PATCH issues/<n>`, S11/S12, S4), più `list_lag`, 404 REST, variabili obbligatorie, ordine di `issues_recent`, titolo vuoto; le cinque correzioni di `ghcli`; `REJECTED_GRAPHQL_TYPES`; il passo S1 di `probe.py`. D4: `sys.dont_write_bytecode = True` resta in testa a `fakegh.py` e `probe.py`; nessun `__pycache__` (controllato con `find` prima del commit).
- Comportamenti esistenti: `api_flaky` invariato e prima dei guasti nuovi; le forme del gate passano da `_answer`, lo stesso codice di prima spostato in una funzione (necessario per catturare l'uscita di `api_500_after`); la suite intera è verde.
- Nessun valore di token nei file: nessuna forma `gh?_`/`github_pat_` lunga (controllo con `/usr/bin/grep -E` sui file toccati: 0 righe), nessun nome utente della macchina, nessun login vero (i test usano `prova`).
- Nessun `gh` vero, nessuna rete; di `probe.py` solo `controlla` su `fakegh` e i test in processo; nessuna apertura di `W/sonda-c4/`.

## Dubbi
1. Il `type` `NOT_FOUND` del campo assente (S1) è supposto: se la sonda di C4b mostra che manca, `classify` darà `transient` invece di `rejected` a quella forma; `probe._field_absent` la riconosce in tutti e due i casi (provato), e il Task 6 dovrà fare lo stesso in `find_or_create_field`.
2. La dimensione di `fakegh` (1468 righe): resta un file solo per non toccare la copia degli eval; se il controller vuole il modulo a sé, è una correzione meccanica con `target.py` e `test_fakegh_loads_without_spikes`.
3. Le forme marcate «supposte» nella tabella (messaggi di limite, rete assente, titolo vuoto, variabili) non sono state viste: `classify` non le legge (salvo il limite secondario, che il test fornisce), quindi un testo diverso su GitHub non cambia la classe.

## Fix round 1

Rilievi di `task-5-review.md`, istruzioni di `task-5-fix-1.md`.

- **I-1** (guasti per operazione GraphQL): `fakegh._fault_keys` dà le chiavi dalla più specifica: `"POST graphql <Operazione>"` (il nome letto dal file `--input`), poi `"<METODO> <percorso>"` (`"POST graphql"` resta per ogni documento). `api_flaky`, `api_rate_limit` e `api_500_after` le guardano in quest'ordine (`_fault`); `_after_write_500` consuma la chiave trovata. `api_flaky` resta prima della scrittura. Test: `OperationKeyTest.test_500_after_on_one_mutation_spares_the_read_before` (per `CreateProject`, `AddDraft`, `CreateField`: `FindProject` e `FieldByName` riescono, la mutazione è applicata nei dati e dà 500 una volta sola, quella dopo riesce) e `test_rate_limit_and_flaky_on_one_operation` (il limite su `AddDraft` lascia passare `Viewer` e non scrive; `api_flaky` per operazione non scrive; la chiave per operazione vince su quella generica).
- **M-1**: `PageTest.test_page_rules`, `fakegh._page` importato: 30 senza `per_page`, la pagina 2 comincia da 30, 100 con `per_page=500`, oltre la fine vuota, 100 esatti → `[100, 0]`. Il codice c'era già: il test era verde subito (nessun RED per questo punto).
- **M-2**: `_method` riconosce `-XPOST` attaccato (`test_dash_x_attached`).
- **M-3**: scelta la più semplice, il commento: il finto non ricorda i cursori; uno nella sua forma vale per ogni lista, uno in un'altra forma esce con 1.
- **M-4**: il 404 di una scrittura in un repo pubblico senza `repo` è etichettato «supposto (non vista)».
- **M-5, M-8**: la docstring dice che `api_rate_limit` non si consuma (vale finché sta nei dati), che `api_500_after` è un contatore, e che una voce del limite senza `retry_after`, `remaining: "0"` o un `message` col limite secondario è `transient` per `classify`.
- **M-6**: dato facoltativo `board_viewer` (`{id, login}`): `Viewer`, il proprietario di `CreateProject` e il creatore delle bozze per il client `board`; per la REST l'autore delle issue, dei commenti e l'assegnabile di base sono quelli del client che chiama. Senza il dato non cambia niente. Test `test_board_viewer_differs_from_agent`.
- **M-7**: la docstring dice che `api --paginate … pulls` (forma del gate) risponde prima dei guasti.

RED: `timeout 600 python3 -B -m unittest tests.test_fakegh.OperationKeyTest tests.test_fakegh.PageTest` → `Ran 5 tests`, `FAILED (failures=6)` (i tre sottocasi di I-1, limite/flaky per operazione, `-XPOST`, `board_viewer`; `PageTest` verde). Log: `W/task-5-fix-1-red.log`.
GREEN: `timeout 1500 python3 -B -m unittest tests.test_fakegh tests.test_ghcli tests.test_c4_probe tests.test_board_cli tests.test_p4_ghguard` → `Ran 217 tests in 317.864s OK`; `python3 -B spikes/c4/probe.py controlla <cartella temporanea>` → uscita 0. Suite: `W/suite-task-5-fix-1.log` (esito sotto).

File cambiati: `tests/fakegh.py`, `tests/test_fakegh.py`.
Suite: `exit 0`, 4686 + 4686 test, nessun «unclosed». Commit `edf71ad`.
