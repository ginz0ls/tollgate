# Task 6: le operazioni verso GitHub (`ghops`), rapporto dell'implementatore

## Cosa ho implementato

`bin/tollgate_core/ghops.py` (nuovo) e `tests/test_ghops.py` (nuovo, 35 test su `fakegh`). Nessun altro file toccato.

Interfaccia, come nel brief:
- `Clients(state, board, tmpdir, timeout, cache)` (`cache` con `default_factory=dict`, resta posizionale);
- `CallFailed(error_class, client, *, status=None, retry_after_s=None, what="")`: attributi `error_class`, `client` (quello della chiamata fallita), `status` (`Reply.status`, nullo senza stato HTTP), `retry_after_s`; il messaggio nomina solo il documento o il percorso e la classe, mai un testo di GitHub;
- `WRITE_GAP_S = 1.0`; `marker(kind, key)` = `"<!-- tollgate:" + kind + ":" + sha256(key)[:16] + " -->"`;
- `Target(owner, name, repo_key, issue, key, ref_key=None)` (frozen); `Op(run, client, repeat)` (frozen); `Viewer(id, login)`, `Counts(open, closed)` (frozen);
- `OPS` con le dieci chiavi, `client` e `repeat` come D11;
- `viewer(cl, client)` (in `cache`, una lettura per client per svuotamento), `repo_counts(cl, owner, name)`;
- le funzioni della tabella: `find_or_create_project`, `find_or_create_field`, `add_item`, `upsert_draft`, `set_field`, `set_assignee`, `create_issue`, `link_sub_issue`, `add_blocked_by`, `comment`.

Meccanica comune:
- ogni chiamata passa da `_gql` / `_rest`, che prendono documento o modello di percorso **per nome** da `ghqueries.GRAPHQL` / `ghqueries.REST` e il client da `ghqueries.CLIENT` (`Viewer` = `any`: il client lo dà chi chiama); token solo per `board` (`Clients.board`), niente token per `agent`; un client `board` senza token dà `CallFailed("auth", "board")` senza chiamare `gh`;
- una risposta con `error_class` dà `CallFailed` con classe, stato, `retry_after_s` e client della chiamata; una risposta riuscita con una forma inattesa (chiave mancante, tipo sbagliato) dà `transient` (`_Answer.get`);
- l'attesa tra le scritture (`_send`): prima di ogni mutazione GraphQL o REST non `GET`, se l'ultima scrittura (`cache["last_write"]`, ora monotona, scritta nel `finally` anche se la chiamata fallisce) è più vicina di `WRITE_GAP_S`, dorme il resto; `_sleep` e `_clock` sono sostituibili nei test (come `ghcli._sleep`);
- liste per intero: GraphQL con `$after` fino a `hasNextPage` falso (`_gql_nodes`), REST con `page` da 1 fino a una pagina con meno di 100 elementi (`_rest_rows`); oltre `MAX_PAGES = 100` pagine `transient`; `issues_recent` una pagina sola (S22);
- marcatore in fondo al corpo: `corpo + "\n\n" + marcatore` (solo il marcatore se il corpo è vuoto); si adotta ciò che lo contiene **e** ha come autore il login del client che scrive (`viewer(cl, "agent")` per issue e commenti, `viewer(cl, "board")` per le bozze).

## Per ogni operazione: sequenza di chiamate e strategia

Tra parentesi quadre le chiamate che avvengono solo se serve; `[P]` è `find_or_create_project`: `FindProject` (board, tutte le pagine, confronto esatto del titolo nel client, S5) e, se nessun titolo è identico, `Viewer` (board) e `CreateProject` con `ownerId` = id del `Viewer` del token; il risultato resta in `cache` per titolo.

| Tipo | Sequenza | Strategia |
|---|---|---|
| `project` | `[P]` | `check_first` |
| `field` | `[P]` → `FieldByName` (board) → [`CreateField` con `color: GRAY`, `description: ""` in ogni opzione] | `check_first`; campo assente riconosciuto come S1 (sotto) |
| `item` | `issue_get` (agent, `node_id`, in `cache`) → `[P]` → `AddItem` (board) | `safe` (S6: ripetuto dà lo stesso elemento); il `node_id` si legge **prima** di creare il Project |
| `draft` | `[P]` → `Viewer` (board) → `ProjectItems` (board, tutte le pagine fino alla scheda) → `UpdateDraft` con l'id del `DraftIssue` (S9) se titolo o corpo sono diversi, oppure `AddDraft` | `check_first`: scheda col marcatore di `Target.key` e `creator.login` = `Viewer` del token |
| `field_value` (`issue`) | `issue_get` (agent) → `[P]` → `AddItem` (board, idempotente, per l'id dell'elemento) → `FieldByName` (board, in `cache`) → `SetField` | `safe`; campo assente o opzione assente → `transient` (decisione 13) |
| `field_value` (`draft`) | `[P]` → `Viewer` (board) → `ProjectItems` → `FieldByName` → `SetField` sull'elemento della scheda con `marker("draft", ref_key)` e il creatore giusto | senza `ref_key` → `rejected` (prima di ogni chiamata); scheda non trovata → `transient` |
| `assignee` | `Viewer` (agent) → `assignees_add` (`on = yes`) o `assignees_remove` (`no`) | `safe`; con `on` la lista `assignees` della risposta deve contenere il login, altrimenti `rejected` (non si guarda lo stato: `assign_ignored` dà 201) |
| `issue` | `Viewer` (agent) → `issues_recent` (una pagina) → [`issue_create`] | `check_first`: riga non PR col marcatore e `user.login` = agente (una chiusa si adotta); risultato `{number, id, node_id}` |
| `sub_issue` | `issue_get` (figlia, `id`) → `sub_issues_list` (tutte le pagine) → [`sub_issue_add` con `sub_issue_id`] | `read_first` |
| `blocked_by` | `issue_get` (bloccante, `id`) → `blocked_by_list` (tutte le pagine) → [`blocked_by_add` con `issue_id`] | `read_first` |
| `comment` | `Viewer` (agent) → `comments_list` (tutte le pagine) → [`comment_create`] | `check_first`: commento col marcatore e `user.login` = agente |

Risultati (solo numeri e id, mai testo): `project` `{id, number}`; `field` `{id}`; `item` `{id}`; `draft` `{id, draft_id}` (elemento e `DraftIssue`); `field_value` `{id}` (elemento); `assignee` `{number, assigned}`; `issue` `{number, id, node_id}`; `sub_issue` `{parent, child, id}`; `blocked_by` `{issue, blocking, id}`; `comment` `{id, node_id}`.

**S1, campo assente** (`_field_absent`, chiamato **prima** del ramo generico degli errori): è «assente» se lo stato è 200, c'è almeno un errore e **ogni** messaggio è «Could not resolve to a/an … with the name <nome chiesto>» (punto finale facoltativo), con o senza `type`, qualunque sia la classe, e i dati non dicono `node` nullo né un campo presente; oppure nessun errore e campo nullo con `node` presente. `node` nullo (Project che non c'è) è un errore (`rejected`), anche con il messaggio del nome. Ogni altro errore è `CallFailed` con la classe della risposta.

**S22** (`create_issue`): resta «controlla prima, poi crea»; la docstring dichiara il limite e rimanda alla decisione 15 e alla prima attesa di 60 s della coda.

## Evidenza TDD

RED (firme senza corpo, `OPS` vuoto):
```
$ python3 -B -m unittest tests.test_ghops
Ran 34 tests in 0.043s
FAILED (failures=2, errors=53)
```
(log in `W/task-6-red.log`; prima ancora, senza il modulo: `ImportError: cannot import name 'ghops'`.)

GREEN:
```
$ PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_ghops
Ran 35 tests in 27.040s
OK
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghops
Ran 35 tests in 26.731s
OK
```
(log in `W/task-6-green.log`.)

**Prova che i test sanno fallire** (mutazioni del modulo, una per volta, ripristinato dopo ognuna con `cmp`): autore dell'issue non confrontato → rosso; bozza confrontata col `Viewer` dell'agente → rosso; autore del commento non confrontato → rosso; niente attesa tra le scritture → rosso; `ProjectItems` di una sola pagina → rosso; `comments_list` di una sola pagina → rosso; `UpdateDraft` con l'id dell'elemento → rosso; `create_issue` senza controllo → rosso; assegnazione giudicata dallo stato → rosso; S1 riconosciuto dal `type` → rosso; `CallFailed.client` dall'`Op` invece che dalla chiamata → rosso; nessuna cache di `issue_get` → rosso; `sub_issue` senza lettura → rosso. Una mutazione era sopravvissuta (titolo del Project confrontato per sottostringa senza maiuscole): ho aggiunto `test_project_title_match_is_exact`, rosso con la mutazione e verde senza.

Altri test vicini (`test_layers`, `test_analysis_isolation`, `test_boardtoken`, `test_events`, `test_ghcli`, `test_manifest`, `test_docs`, `test_eval_kit`): 231 test, OK.

Suite (`PYTHONWARNINGS=error::ResourceWarning tests/run`, file nuovi già in git, log in `W/suite-task-6.log`): Python 3.11.16 `Ran 4721 tests in 3169.080s OK (skipped=16)`; Python 3.13.5 `Ran 4721 tests in 4370.792s OK (skipped=14)`; `exit 0`; 0 righe con «unclosed», `ResourceWarning` o `Traceback`.

Commit: `3785e4e` «tollgate C4a: operazioni verso GitHub con il controllo prima di ogni creazione».

## File cambiati

- `bin/tollgate_core/ghops.py` (nuovo)
- `tests/test_ghops.py` (nuovo)

## Test (35)

Dal brief: `test_ops_cover_table`, `test_ops_use_declared_client` (con `board_scopes: "project"` di base, senza `repo`; entrambi i client compaiono), `test_call_failed_names_client` (401 di `issue_get` via `api_status` → `auth`, `agent`, 401; nessun Project creato), `test_write_gap_inside_op` (orologio finto: `CreateProject` e `CreateField` a 1,0 s, una sola attesa), `test_ops_use_only_ghqueries`, `test_marker_from_other_author_is_ignored` (con `board_viewer`: issue e commento dell'autore `bacheca` e `altro` ignorati; bozza creata dall'agente `prova` ignorata dal client `board`), `test_item_creates_missing_project`, `test_field_value_missing_field_is_transient`, `test_field_value_on_draft_finds_card` (anche una bozza con lo stesso marcatore e l'altro autore, non toccata; senza `ref_key` → `rejected`), i cinque `test_<tipo>_after_500_does_not_duplicate` (guasto per operazione: `POST graphql CreateProject|CreateField|AddDraft`, `POST repos/…/issues`, `POST repos/…/issues/7/comments`; mai mescolato con la chiave generica), `test_sub_issue_read_first`, `test_blocked_by_read_first`, `test_item_repeat_safe`, `test_assign_ignored_is_rejected`, `test_comment_check_reads_all_pages`, `test_draft_check_reads_all_pages`, `test_titles_only_in_input_file`, `test_marker_has_no_names`, `test_errors_raise_call_failed` (limite REST 403 con `retry_after` 120; 502 via `api_status` con `status == 502`; `network_down` con `status` nullo), `test_cache_avoids_second_lookup`.

In più (ognuno chiude un punto del brief o di «Per il Task 6»):
- `test_issue_after_500_with_list_lag_is_the_declared_limit` (S22: con `list_lag` subito dopo il 500 nasce il doppione; con la lista aggiornata no);
- `test_field_absent_forms` (S1 su `Reply` costruite: con e senza `type`, con il punto finale, `data` nullo come `graphql_errors`, campo nullo senza errori; errori: `node` nullo anche col messaggio giusto, altro nome, un messaggio in più, senza stato HTTP), `test_field_absent_without_type_creates_field` (variante senza `type` con `graphql_errors`, da capo a fondo), `test_field_on_missing_project_node_is_an_error`;
- `test_draft_updates_title_and_body_with_draft_id` (S9; uguale → nessuna scrittura), `test_project_title_match_is_exact` (S5), `test_field_value_sets_each_kind` (`option`, `text`, `number`, `date`; opzione assente → `transient`), `test_issue_check_skips_pull_requests` (una PR col marcatore non si adotta, un'issue chiusa sì), `test_assignee_on_and_off`, `test_board_op_without_token_is_auth_board`, `test_viewer_and_repo_counts`.

## Cosa può andare storto (e il test)

| Rischio | Test |
|---|---|
| un doppione dopo un 500 a corpo vuoto | i cinque `…_after_500_does_not_duplicate`; il limite S22 dichiarato in `test_issue_after_500_with_list_lag_is_the_declared_limit` |
| issue, commento o bozza di un altro autore adottati | `test_marker_from_other_author_is_ignored` (anche il client sbagliato per il confronto), `test_field_value_on_draft_finds_card` |
| un controllo che legge una pagina sola | `test_comment_check_reads_all_pages`, `test_draft_check_reads_all_pages` |
| un titolo o un corpo in un argomento | `test_titles_only_in_input_file` |
| un'operazione col token sbagliato | `test_ops_use_declared_client`, `test_call_failed_names_client` |
| un documento scritto a mano | `test_ops_use_only_ghqueries` |
| un'assegnazione ignorata presa per riuscita | `test_assign_ignored_is_rejected` |
| un campo assente preso per errore (o un Project assente per campo assente) | `test_field_absent_forms`, `test_field_absent_without_type_creates_field`, `test_field_on_missing_project_node_is_an_error` |
| due scritture troppo vicine | `test_write_gap_inside_op` |
| un Project con un titolo simile adottato | `test_project_title_match_is_exact` |
| un marcatore con nomi o instabile | `test_marker_has_no_names` |

## Scostamenti dal piano e perché

1. **Firme delle funzioni della tabella con `repo` come coppia `(owner, name)`**: la tabella scrive `add_item(cl, project, repo, issue)` ecc. senza dire la forma di `repo`; `set_field` ha in più l'argomento per nome `repo` (serve solo con `target = "issue"`, per il `node_id`). Le funzioni le chiamano solo i `run` di `OPS`.
2. **`field_value` su un'issue ottiene l'id dell'elemento con `AddItem`** (idempotente per la pagina dell'API e S6) invece di cercarlo in `ProjectItems`: una chiamata invece di tutte le pagine, ma se l'issue non è nella bacheca la aggiunge. È una scelta mia: vedi Dubbi.
3. **S1 con `data` nullo**: la variante `graphql_errors` di `fakegh` risponde con `data: null`, quindi «`node` presente» non si può vedere; l'ho letto come «`node` non nullo nei dati» (un `node` nullo esplicito resta l'errore del Project assente). Con `data` nullo vale il solo messaggio col nome chiesto, che il Project assente non dà («…with the global id of…»). Un falso «assente» porterebbe a un `CreateField` che GitHub rifiuta (nome preso o Project assente), mai a un doppione.
4. **Opzione di un campo a scelta singola che non c'è → `transient`**: la tratto come la dipendenza mancante della decisione 13 (l'opzione può arrivare con un aggiornamento del campo di C4b). Un `value` malformato → `rejected`.
5. **`MAX_PAGES = 100`** per lista (10.000 elementi): oltre, `transient`, per non girare all'infinito su una risposta che non si conosce. Non chiesto, piccolo.
6. **Client `board` senza token → `CallFailed("auth", "board")`** senza chiamare `gh` (con il token assente `gh` userebbe le credenziali dell'agente). `ghdrain` non dovrebbe arrivarci (svuota solo con il token), ma la guardia è nel punto giusto.
7. Nessun messaggio di `ghops` dà un comando, quindi D18 (`paths.program_command`) non si applica.

## Autorevisione

- Completezza: ogni test del brief c'è col suo nome; D11, S1, S5, S9, S22, `board_viewer`, guasto per operazione, `assign_ignored`, 100 esatti (REST: la seconda lettura c'è perché si ferma solo su una pagina corta), `issues_recent` con PR e chiuse: coperti.
- Strati: `ghops` importa solo `ghcli` e `ghqueries` (più `hashlib`, `re`, `time`, `dataclasses`, `pathlib`, `typing`); niente `sqlite3`, `ghqueue`, `ghdrain`; nessuna chiave calcolata.
- Igiene: 0 righe con nome utente, host o forme di token nei due file (`/usr/bin/grep -raFc`, `-raEc`); nessun `__pycache__`; i test usano `TempState`, una cartella `tollgate-ghops-` con `addCleanup`, `fakegh` via `TOLLGATE_GH`, `GH_TOKEN` e le altre variabili di `TOKEN_ENV_DROP` tolte; nessuna asserzione stampa l'ambiente o il token.
- Dimensione: `ghops.py` 561 righe, con le docstring; nessun file esistente toccato.

## Dubbi

1. **`AddItem` dentro `field_value`** (scostamento 2): se l'utente toglie un'issue dalla bacheca, il valore successivo la rimette. L'alternativa è leggere `ProjectItems` per intero e dare `transient` se l'issue non c'è (più letture, e la voce aspetta una voce `item`). Da decidere col controller; il cambio è di poche righe.
2. **Confronto del corpo della bozza**: se GitHub normalizza il corpo (a capo, spazi in fondo), `upsert_draft` lo vedrebbe diverso e farebbe un `UpdateDraft` a ogni svuotamento (nessun doppione, una scrittura in più). La sonda non l'ha guardato.
3. **Adozione dei commenti** provata solo su `fakegh` (`comments_list` e `comment_create` non sono nella sonda, `interfacce.md`).
4. `create_issue` legge le ultime 100: con più di 100 issue create nel repo tra la creazione e il controllo, nasce un doppione (stesso limite di S22, più raro).


## Fix round 1

Istruzioni: `task-6-fix-1.md` (I-1 e M-1, M-2, M-3, M-5, M-6, M-7, la parte piccola di M-4; M-8 resta nel ledger). Toccati solo `bin/tollgate_core/ghops.py` e `tests/test_ghops.py`; HEAD di partenza `250a5a5` (Task 7), i suoi file non sono toccati.

### Cosa ho cambiato

- **I-1, lo stato HTTP nei fallimenti decisi dopo una risposta.** `_field` restituisce `(campo, stato)` (anche dalla `cache`, che ora tiene lo stato della lettura o di `CreateField`); `_own_draft` restituisce `(elemento, stato dell'ultima pagina letta)`. Campo assente, opzione assente e bozza assente danno `transient` con quello stato (200). «Troppe pagine» e una forma inattesa di `FindProject` portano lo stato dell'ultima risposta (`answer.shape()`). I rifiuti senza chiamate (valore non valido, bersaglio sconosciuto, `ref_key` o issue mancante, payload senza un campo) restano `rejected` con stato nullo; il token delle bacheche assente resta `auth` con stato nullo.
- **M-1.** `set_field` controlla prima ciò che non chiama, poi legge il `node_id` (agente, prima di creare il Project), il Project, il campo e l'opzione, e solo dopo cerca la bozza o chiama `add_item`, poi `SetField`. `add_item` tiene l'id dell'elemento in `cache` per `(project, repo, issue)`. Che `field_value` aggiunga l'issue alla bacheca se manca resta così (dichiarato: lo scrive il Task 11).
- **M-2.** `_gql_pages` (al posto di `_gql_nodes`): `hasNextPage` vero con `endCursor` nullo o vuoto è subito una forma inattesa, con lo stato della risposta. I generatori delle pagine danno `(righe, risposta)` e l'errore usa il client della risposta: niente più `_who(name, None)` nel ramo d'errore.
- **M-3.** `_FIELD_ABSENT` prende tutta la coda del messaggio; il nome è riconosciuto se la coda è `name` oppure `name + "."`.
- **M-4 (la parte piccola).** `find_or_create_field`: un campo che c'è già con un `dataType` diverso è `rejected` con lo stato della lettura; dello stesso tipo si adotta com'è, anche senza le opzioni chieste (sono di C4b).
- **M-5.** `_args(p, kind, *campi)` in ogni `run`: un campo richiesto che manca, o un payload che non è un dizionario, dà `rejected` senza nessuna chiamata, col client della scrittura dell'operazione. `on` diverso da `"yes"`/`"no"` dà `rejected`, e anche un `target` sconosciuto in `set_field`.
- **M-6.** Le opzioni che non sono dizionari si saltano; il controllo di `ref_key` sta in un punto solo (`set_field`); `create_issue` e `comment` passano da `_ids` (`number` e `id` interi, `node_id` testo, altrimenti `transient` con lo stato), sia per ciò che si adotta sia per ciò che si crea.

**Scostamento dalla firma della tabella:** `set_field` ora prende il **titolo** del Project (`project_title`) invece del Project già trovato, così i controlli senza chiamate e la lettura del `node_id` vengono prima di `find_or_create_project`, e `ref_key` si controlla in un punto solo. La chiama solo `_run_field_value`.

### Test (14 nuovi, 49 in tutto; `test_titles_only_in_input_file` esteso)

`FixRound1Test`: `test_missing_dependencies_carry_the_read_status` (campo, opzione e bozza assenti → `transient`, 200), `test_refusals_without_a_call_have_no_status` (valore con due chiavi, valore non dizionario, bozza senza `ref_key` → `rejected`, stato nullo, nessuna chiamata), `test_field_value_checks_before_add_item` (campo e opzione assenti: nessun `AddItem`, la bacheca resta vuota), `test_field_value_adds_item_once_per_drain`, `test_next_page_without_cursor_is_unexpected_shape` (una sola chiamata, `transient`, 200, `board`), `test_too_many_pages_carries_status` (`MAX_PAGES = 2`, 250 commenti e 250 bozze: `transient`, 200, nessuna creazione), `test_field_name_ending_with_dot`, `test_existing_field_of_another_type_is_rejected`, `test_malformed_payloads_are_rejected` (12 casi, nessuna chiamata, nessuna assegnazione tolta), `test_unexpected_ids_are_transient`, e per M-7 `test_write_gap_between_ops_and_after_failed_write` (nessuna attesa dopo sole letture; 1,0 s tra `project` e `comment` dello stesso `Clients`; 0,6 s dopo 0,4 s passati; 1,0 s dopo una scrittura fallita con un 500; nessuna attesa su `repo_counts`), `test_exactly_100_reads_second_page` (commenti: seconda lettura vuota, poi `comment_create`; 100 elementi: un solo `ProjectItems`), `test_graphql_error_branch_with_board` (`FindProject` con `NOT_FOUND` → `rejected`, senza `type` → `transient`, 200, `board`), `test_agent_failing_inside_field_value` (401 nella lettura del `node_id` → `auth`, `agent`, 401, nessun Project creato). `test_titles_only_in_input_file` ha ora un testo unico anche nel valore di `field_value`, nel nome di un campo a scelta singola e nel nome della sua opzione.

### Evidenza

RED (`W/task-6-fix-1-red.log`), dopo i test nuovi e prima delle correzioni:
```
$ python3 -B -m unittest tests.test_ghops
FAILED (failures=12, errors=10)
```
Cadono tutti i test dei punti da correggere (I-1, M-1, M-2, M-3, M-4, M-5, M-6, `MAX_PAGES`). I quattro test di sola copertura di M-7 (attesa tra operazioni, 100 esatti, ramo GraphQL generico, agente dentro `field_value`) e il test dei titoli esteso sono verdi già prima: il comportamento era giusto, mancava il test (la revisione lo aveva provato a mano).

GREEN (`W/task-6-fix-1-green.log`):
```
$ PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_ghops tests.test_outbound tests.test_layers
Ran 60 tests in 35.170s
OK
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghops tests.test_outbound tests.test_layers
Ran 60 tests in 34.321s
OK
```

Suite (`PYTHONWARNINGS=error::ResourceWarning tests/run`, log `W/suite-task-6-fix-1.log`): Python 3.11.16 `Ran 4770 tests in 2759.919s OK (skipped=16)`; Python 3.13.5 `Ran 4770 tests in 4069.639s OK (skipped=14)`; `exit 0`; 0 righe con «unclosed», `ResourceWarning` o `Traceback`.

Commit: `c39e542` «tollgate C4a: operazioni verso GitHub, stato HTTP nei fallimenti e correzioni del giro 1 di revisione».

Igiene: 0 righe col nome utente o l'host nei due file (`/usr/bin/grep -raFc`), nessun `__pycache__`.

### Per il Task 9 (aggiornato)

- `status` nullo arriva ora solo da una chiamata senza stato HTTP (rete assente, `gh` assente o lento, 500 a corpo vuoto) e dai rifiuti senza chiamata: `rejected` (payload, valore, `ref_key`) e `auth` (token delle bacheche assente). Lo stato nullo vale «rete assente» solo per la classe `transient` (ruling del controller).
- Le eccezioni che non sono `CallFailed` per un payload malformato non escono più dai `run` (`_args`, `_check_value`, `on`, `target`); restano possibili solo per un errore di programma.

### Dubbi

Nessuno nuovo. Restano quelli del primo giro: il corpo della bozza normalizzato da GitHub (M-8, sonda di C4b) e l'adozione dei commenti provata solo su `fakegh`.
