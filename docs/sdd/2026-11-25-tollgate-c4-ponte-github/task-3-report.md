# Task 3: report dell'implementatore

**Status:** DONE_WITH_CONCERNS
**Commit:** `09a4405` «tollgate C4a: documenti verso GitHub in un solo modulo, profilo c4 della guardia e script della sonda, con prova a secco su fakegh» (sul ramo `c4-ponte-github`, padre `04bfed9`).

## Cosa ho implementato

- **`bin/tollgate_core/ghqueries.py`** (nuovo, senza import): `GRAPHQL` con gli 11 documenti (`Viewer`, `FindProject`, `CreateProject`, `FieldByName`, `CreateField`, `AddItem`, `ProjectItems`, `AddDraft`, `UpdateDraft`, `SetField`, `RepoCounts`), `REST` con i 12 modelli (`issue_get`, `issue_create`, `issues_recent`, `sub_issues_list`, `sub_issue_add`, `blocked_by_list`, `blocked_by_add`, `assignees_add`, `assignees_remove`, `comments_list`, `comment_create`, `rate_limit`), `CLIENT` (`Viewer` = `any`, i documenti dei Projects e `rate_limit` = `board`, `RepoCounts` e il resto del REST = `agent`). Segnaposto dei modelli: `{owner}`, `{name}`, `{number}`, `{page}` (`str.format`). Le liste REST hanno `per_page=100&page={page}`, `issues_recent` è `state=all&sort=created&direction=desc&per_page=100`. `FindProject` e `ProjectItems` hanno `first: 100` e `$after`.
- **`spikes/c4/queries.py`** (nuovo): `PROBE_GRAPHQL` (`C4UpdateStatus`, `C4Link`, `C4Aliased`, `C4Checks`, `C4DeleteProject`), `PROBE_REST` (`issue_close`, `sub_issue_remove`, `blocked_by_remove`, `ref_create`, `ref_delete`, `file_put`, `pull_create`, `pull_close`), `PROBE_CLIENT`, e le unioni `C4_DOCUMENTS`, `C4_REST`, `C4_CLIENT`. Se un nome della sonda coincide con uno del prodotto, l'import fallisce.
- **`spikes/gh-p4/ghguard.py`**: `C4_REPO = OWNER + "/REPO-DI-PROVA"`, `"c4"` in `PROFILES`, un ramo dedicato in `violation` (non passa da `_check_endpoint`) verso `_violation_c4(args, lenient)`, con la sezione «profilo c4». Ammette solo:
  - `--version`;
  - `auth status` senza opzioni;
  - `gh api` con `--include` obbligatorio, al più `--hostname github.com`, `--method` (POST/PATCH/PUT/DELETE) e `--input`, in qualunque ordine, ognuno una volta sola, e un solo endpoint;
  - `graphql` solo POST, con il corpo `{query, variables}` e `query` identica a un documento di `C4_DOCUMENTS`;
  - `rate_limit` in lettura;
  - `repos/<proprietario>/<repo>/…` solo per il repo di prova (maiuscole e minuscole indifferenti), con il percorso che corrisponde esattamente a un modello di `C4_REST` e il metodo di quel modello.

  La regola degli id: ogni chiave `id` o `…Id` delle variabili, a qualunque profondità (anche dentro le liste e negli alias di `C4Aliased`), deve avere un valore stringa registrato in `C4_CREATED`. `CreateProject` vuole come `ownerId` il Viewer registrato e un titolo che comincia con `REPO-DI-PROVA`. I documenti con `owner` (`RepoCounts`, `C4Checks`) devono nominare il repo di prova. Una scrittura REST vuole un numero di issue o di PR registrato e un corpo nelle forme di `_C4_BODY_RULES`; `blocked_by_remove` vuole un id registrato e `ref_delete` solo un ramo `c4-probe-*`. `--input` deve stare sotto `P4_TMP`. `GH_DEBUG` nell'ambiente: negato. La lettura dei documenti è pigra (`_c4_queries`), preceduta da `sys.dont_write_bytecode = True` (D4).
- **`spikes/gh-p4/ghwrap.py`**: il ramo `c4` è una sola condizione in più nella riga del controllo di `origin` (`and env.get("P4_PROFILE") != "c4"`): con `c4` niente controllo di `origin` né espansione, e l'ambiente arriva intatto a `execv`. Il resto non cambia, docstring a parte.
- **`spikes/c4/probe.py`** (nuovo, 0755): i modi `controlla`, `esegui`, `pulisci` e `rapporto`. `STEPS` ha 21 `Step(fact, client, run, swap_client=False)`, uno per ogni fatto salvo S8, che negli esiti e nella bozza ha l'esito fisso `non provato in C4a`; solo S4 ha `swap_client`. Ci sono anche `NOT_PROBED` e `run_controlla(work, *, seed=None, real_gh=None)`. Lo script chiama i documenti e i percorsi solo per nome (`Ctx.gql`, `Ctx.gql_raw`, `Ctx.rest`) e prima di ogni chiamata controlla che il `gh` usato sia quello della guardia (`_route`, altrimenti `ProbeStop`). Non chiama `paths.resolve_state()` né `db.open_db`.
- **`tests/fakegh.py`**:
  - `sys.dont_write_bytecode = True` in testa;
  - GraphQL con `--input`: riconosce il documento dal nome, che deve essere identico a uno di `ghqueries.GRAPHQL` o, se `spikes/c4/queries.py` esiste, di `PROBE_GRAPHQL`. L'import di `spikes` sta solo nel ramo `graphql` (`_documents()`). Un documento sconosciuto esce con 1;
  - un motore per i 16 documenti: Projects, campi, opzioni, elementi, bozze, `deleted`, scope `board_scopes`/`agent_scopes` con `INSUFFICIENT_SCOPES` e repo non risolto senza `repo`;
  - le REST dei modelli di `ghqueries.REST` (compilati dai modelli) e le forme di `PROBE_REST` (con espressioni sue, senza importare `spikes`);
  - nel registro `auth` (`board` se `GH_TOKEN` è il dato `board_token`, altrimenti `agent`; si confronta e basta) e `inputs`;
  - `auth status` con la riga `Token scopes` se c'è il dato `agent_scopes`;
  - `--hostname` va già bene, perché il finto guarda l'ultimo argomento.

  `api_flaky`, `api_status`, `rate_limit` e tutte le forme del gate restano com'erano e vengono prima. Le forme nuove valgono solo nella forma di `ghcli`: `--include`, niente `-f`, `-F`, `--jq` o `--paginate`.
- **`bin/tollgate_core/board_cli.py`**: `token_check` usa `ghqueries.REST["rate_limit"]` con `ghcli.rest(...)`. L'`argv` è identico a prima (`api --hostname github.com --include rate_limit`) e `test_check_prints_scopes` lo fissa.

## Test ed evidenza TDD

**RED** (prima del codice): `python3 -B -m unittest tests.test_p4_ghguard tests.test_c4_probe` → `Ran 95 tests`, `FAILED (errors=13)`. Gli errori sono i 12 test di `C4ProfileTest` (`FileNotFoundError: …/spikes/c4/queries.py`) più `test_c4_probe` (`ImportError: cannot import name 'ghqueries' from 'tollgate_core'`). Il log completo è in `W/task-3-red.log`.

**GREEN**:
- `python3 -B -m unittest tests.test_p4_ghguard tests.test_c4_probe` → `Ran 107 tests in 43.013s`, `OK`.
- `python3 -B -m unittest tests.test_board_cli tests.test_ghcli tests.test_boardtoken tests.test_layers tests.test_analysis_isolation` → `Ran 98 tests`, `OK`.
- I moduli che usano di più `fakegh`: `tests.test_gh`, `test_gate_github`, `test_gate_guard`, `test_gate_sentinel`, `test_init`, `test_openpr`, `test_flowkit`, `test_p4_ghguard`, `test_c4_probe`, `test_board_cli` → `Ran 731 tests in 198.445s`, `OK`.
- **Suite** (`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `W/suite-task-3.log`): `== Python 3.11.16` `Ran 4640 tests in 2031.082s` `OK (skipped=16)`; `== Python 3.13.5` `Ran 4640 tests in 2027.603s` `OK (skipped=14)`; `exit 0`. Nessun «unclosed», nessun `__pycache__` (`find` vuoto, `git status` pulito prima del commit).

Test nuovi:
- `tests/test_p4_ghguard.py`, classe `C4ProfileTest` (12 test):
  - `test_c4_allows_product_documents`
  - `test_c4_refuses_unknown_query`
  - `test_c4_create_project_title_prefix`
  - `test_c4_every_id_registered`: ogni id di ogni documento, anche annidato, sostituito; `fieldId` di `C4UpdateStatus`, `ownerId` diverso dal Viewer, liste, id numerico, senza file dei creati. Verifica anche che ogni `$…: ID` dei documenti sia coperto.
  - `test_c4_id_variables_named_id`
  - `test_c4_repo_names_only_the_probe_repo`
  - `test_c4_hostname_optional_and_auth_status`: usa anche l'`argv` esatto che `ghcli.graphql` e `ghcli.rest` costruiscono, catturato con `envgh`, con e senza token.
  - `test_c4_rest_only_probe_repo`
  - `test_c4_rest_forms_of_the_probe`
  - `test_c4_forbidden`
  - `test_c4_wrapper_keeps_gh_token_and_refuses_other_repo`
  - `test_other_profiles_unchanged` (D12: tabella con un comando ammesso e uno negato per `script`, `flow` e `p5`; `graphql`, `rate_limit` e il repo di prova negati in tutti e tre).
- `tests/test_c4_probe.py` (13 test):
  - `ControllaTest`: una corsa di `probe.py controlla` come processo con `HOME` temporanea e senza variabili `GH_*`, `TOLLGATE_*`, `C4_*`, `P4_*`. Contiene `test_controlla_passes_on_fakegh`, `test_s15_uses_deleted_registered_id`, `test_probe_uses_product_documents`, `test_rapporto_uses_placeholders`, `test_esiti_never_contain_token` e `test_fakegh_logs_board_or_agent`.
  - `InProcessTest`: `test_controlla_never_opens_real_path`, `test_created_recorded_before_next_call` (un finto che fotografa `C4_CREATED` a ogni chiamata e la risposta, con un Project col prefisso che `FindProject` trova), `test_pulisci_touches_only_recorded`.
  - `FakeghCopyTest.test_fakegh_loads_without_spikes`: copia `tests/fakegh.py` e `bin/`, lancia senza `-B` e senza `PYTHONDONTWRITEBYTECODE`; un documento della sola sonda dà «sconosciuto»; nessun `__pycache__` né `.pyc` nella copia.
  - `RefusalTest`: `test_esegui_refuses_without_flag` (anche `pulisci` e `rapporto`), `test_esegui_refuses_with_gh_env`, `test_dir_must_be_outside_git`. Tutti senza `C4_PROBE_REAL=1`; ognuno guarda il messaggio e verifica che la cartella non nasca.

## Uscita di `python3 -B spikes/c4/probe.py controlla`

Lanciato da `/tmp`, senza `GH_TOKEN`, `GITHUB_TOKEN`, `GH_DEBUG` e `GH_HOST`, dopo l'ultima correzione:

```
S21: visto (come atteso)
S14: visto (come atteso)
S20: visto (come atteso)
S19: visto (non osservabile)
S1: visto (come atteso)
S5: visto (come atteso)
S22: visto (come atteso)
S6: visto (come atteso)
S2: visto (dato)
S9: visto (come atteso)
S7: visto (dato)
S10: visto (dato)
S11: visto (come atteso)
S12: visto (come atteso)
S13: visto (come atteso)
S17: visto (dato)
S16: visto (dato)
S15: visto (come atteso)
S4: visto (come atteso)
S3: visto (dato)
S18: visto (non osservabile)
S8: non provato in C4a
pulizia: riuscita; Project non registrati col prefisso: 0
rapporto: bozza scritta in /tmp/REPO-DI-PROVA-<…>/sonda/rapporto-bozza.md
controlla: riuscita
uscita 0
```

Con l'ultima versione `controlla` riesce sempre (la suite lo prova in `ControllaTest`). La bozza di quella corsa ha `Esito: riuscita` e la tabella S1-S22 con atteso, visto ed esito. Al posto dei valori ha `<ID-PROGETTO>`, `<ID>` e `<repo di prova>` (anche nel titolo, «`<repo di prova>` Prova»); seguono la pulizia e i limiti. Nessun login, id o numero dei creati.

## File cambiati

- Nuovi: `bin/tollgate_core/ghqueries.py` (146 righe), `spikes/c4/probe.py` (1133), `spikes/c4/queries.py` (117), `tests/test_c4_probe.py` (440).
- Modificati: `spikes/gh-p4/ghguard.py` (+301), `spikes/gh-p4/ghwrap.py` (+4 −2, docstring compresa), `tests/fakegh.py` (+808), `tests/test_p4_ghguard.py` (+348), `bin/tollgate_core/board_cli.py` (+3 −2).

## Come usa lo script il controller

Prima, il controller verifica solo la presenza di `GH_TOKEN`, `GITHUB_TOKEN`, `GH_DEBUG` e `GH_HOST`; lo script lo ricontrolla, insieme a `GH_ENTERPRISE_TOKEN` e `GITHUB_ENTERPRISE_TOKEN`. Poi, dalla radice del worktree:

```
P4_PROFILE=c4 C4_PROBE_REAL=1 C4_PROBE_DIR=<W>/sonda-c4 python3 -B spikes/c4/probe.py esegui
P4_PROFILE=c4 C4_PROBE_REAL=1 C4_PROBE_DIR=<W>/sonda-c4 python3 -B spikes/c4/probe.py pulisci
P4_PROFILE=c4 C4_PROBE_REAL=1 C4_PROBE_DIR=<W>/sonda-c4 python3 -B spikes/c4/probe.py rapporto
```

- **Controlli, in quest'ordine, con l'uscita 2 e un messaggio ciascuno:**
  1. le variabili: il messaggio nomina la variabile, mai il valore;
  2. la cartella: impostata, assoluta, fuori da `<home>/.local/state/tollgate` (forma lessicale e con la sola cartella personale risolta, mai `resolve()` sulla cartella di stato), e, se sta in un repo git, ignorata da `git check-ignore`;
  3. `C4_PROBE_REAL=1`.

  `P4_PROFILE` dell'ambiente non serve: il `gh` della sonda lo fissa da sé. Valgono per tutti e tre i modi.
- **Cosa scrive in `C4_PROBE_DIR`** (0700):
  - `bin/gh` (0555): fa `unset GH_DEBUG DEBUG GH_HOST GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN` (mai `GH_TOKEN`), esporta `P4_PROFILE=c4 P4_REAL_GH=<gh trovato nel PATH prima> P4_LOG=<dir>/comandi.log P4_TMP=<dir>/tmp C4_CREATED=<dir>/creati.json` e lancia `exec python3 -B -I spikes/gh-p4/ghwrap.py`;
  - `tmp/` (0700): i file `--input` di `ghcli`, cancellati dopo ogni chiamata;
  - `creati.json` (0600): `viewer`, `logins`, `repo`, `projects` (con `deleted`), `ids`, `issues`, `pulls`, `branches`, `links`, riscritto a ogni aggiunta prima della chiamata dopo;
  - `esiti.json` (0600): `date`, `facts` S1-S22 con `status`, `verdict`, `seen`, `calls`, `error`, poi l'elenco ordinato `calls` e `pulizia`; ogni stringa passa da `ghcli.redact` con il token;
  - `comandi.log` (il registro della guardia) e `rapporto-bozza.md` (0600).

  Lo script mette `<dir>/bin` in testa al `PATH` del proprio processo e prima di ogni chiamata verifica con `shutil.which` che `gh` sia quel file.
- **`esegui`:** tutti i passi senza fermarsi. Un passo che non vede il suo fatto ha `errore` e la sonda va avanti; un passo a cui manca qualcosa da un passo precedente ha `errore` con «manca …». Ci sono due arresti di sicurezza (`ProbeStop`): il `gh` non passa dalla guardia, oppure il `gh` dell'agente non è il proprietario del repo di prova (o il token delle bacheche è di un altro account). In quel caso i passi che restano sono `non eseguito` e lo script stampa «Lancia comunque pulisci». Stampa una riga per fatto. Se `creati.json` esiste e gli esiti non hanno `pulizia`, rifiuta con l'uscita 2 («lancia prima pulisci»); se il giro precedente è già stato ripulito, sposta i suoi file in `giro-<n>/` (il rilancio unico della strada 1 di `scope repo`). Uscita 0 se tutti i fatti sono `visto` (S8 a parte), altrimenti 1.
- **`pulisci`:** per ogni Project registrato non ancora cancellato `C4DeleteProject`, poi una rilettura con `FieldByName`: `assente` solo con `node` nullo e `NOT_FOUND`. Toglie i legami sotto-issue e dipendenza registrati, chiude le issue e la PR registrate, cancella il ramo registrato. Rilegge lo stato di issue e PR con `issues_recent`. Con `FindProject(prefisso)` conta i Project col prefisso non registrati, solo come numero (i loro numeri restano in `esiti.json`, mai nella bozza). Uscita 0 se tutto è `assente`, `tolto`, `chiusa` e `cancellato`.
- **`rapporto`:** la bozza dagli esiti e dai creati, con i segnaposto: id → `<ID-PROGETTO>` o `<ID>`, numeri registrati → `<numero>` (tranne codici, conteggi e costo), login → `<proprietario>`, nome del repo → `<repo di prova>`. Riga `Esito: riuscita` | `riuscita con differenze`. `rinviata a C4b` è una scelta del controller, non dello script.

**Aggiornamenti del Fix round 1** (valgono sopra il testo qui sopra):
- `esegui` e `pulisci` verificano gli account prima di ogni scrittura. Prima la `Viewer` del `gh` dell'agente, da sola: deve riuscire ed essere `ghguard.OWNER`. Poi quella del token delle bacheche, che deve essere dello stesso account. Ogni fallimento è un arresto (`ProbeStop`): i passi che restano diventano `non eseguito` e lo script stampa «Lancia comunque pulisci». Una mutazione o un metodo non GET prima della verifica è un arresto anche lui.
- A un limite di frequenza la sonda si ferma, con `retry_after_s` in `esiti.json` (`rate_limit`, e in `pulizia` se capita lì).
- Un'eccezione inattesa in un passo dà `errore` con `<Tipo>: <messaggio>` e la sonda va avanti; vale lo stesso in `pulisci`.
- `esegui` rifiuta (uscita 2) se esiste `creati.json` e la pulizia non dice `riuscita`. I messaggi sono «lancia prima pulisci» o «l'ultima pulizia è «incompleta»: rilancia pulisci finché dice riuscita (o chiudi a mano), poi esegui».
- `pulisci` si può ripetere: un legame si rilegge con la sua lista, un ramo già cancellato (404 o 422) conta come cancellato, un Project `NOT_FOUND` come assente. Se non riesce stampa «Rilancia pulisci finché dice riuscita (o chiudi a mano)».
- `C4_PROBE_DIR` non può stare sotto la cartella di configurazione del token delle bacheche né sotto `~/.config/gh`. `comandi.log` nasce 0600.

## Scostamenti dal piano e perché

1. **Regola degli id più stretta:** vale anche per la chiave `id` (le opzioni di `C4UpdateStatus` con il loro id), non solo per `…Id`. Il fine è lo stesso: si toccano solo opzioni registrate del Project della sonda.
2. **Controlli in più nella guardia** (stessa forma, più prudenza):
   - `owner` e `name` di `RepoCounts` e `C4Checks` devono essere il repo di prova;
   - le scritture REST vogliono numeri e id registrati e corpi stretti (titolo dell'issue che comincia con `prova C4`; assegnatari solo login registrati; ramo e `head` `c4-probe-*`; `contents` solo sul ramo `c4-probe-1`; PATCH solo `state`);
   - `--input` sotto `P4_TMP`;
   - niente `-X` (`ghcli` scrive `--method`);
   - con `lenient` (rigiocare `comandi.log`, dove il file `--input` non c'è più) i controlli del contenuto si saltano, quelli della forma no.
3. **`C4Checks` con `@include(if: $withRepo)` e `@include(if: $withProject)`:** una sola parte per chiamata, il repo con il `gh` dell'agente e il Project con il token delle bacheche. Un errore `INSUFFICIENT_SCOPES` può far fallire il documento intero (vedi «Forme supposte»), e la sonda perderebbe S16 e S17.
4. **`PROBE_REST` ha anche `sub_issue_remove` e `blocked_by_remove`:** il profilo li elenca e `pulisci` toglie i legami che ha creato. Ho aggiunto `PROBE_CLIENT`, `C4_REST` e `C4_CLIENT` per la guardia, la sonda e i test.
5. **`RepoCounts` chiede anche `rateLimit { cost }`:** S16 misura il costo proprio della lettura dei conteggi del prodotto. Il Task 6 può ignorare il campo.
6. **In `fakegh` di base ci sono già DELETE, PATCH di `issues/<n>`, lo scope insufficiente (S4) e il 422 dei POST ripetuti,** nella forma delle pagine. Il Task 5 li elenca, ma senza di loro `controlla` non riesce (`pulisci` e S4, S11, S12). Ho lasciato al Task 5 le pagine vere (pagina 1 = tutto, le altre vuote; `hasNextPage` sempre falso), `-X`, i 500 dopo la scrittura, i limiti di frequenza e le forme viste dalla sonda.
7. **L'ordine di `STEPS` non è quello dei numeri:** segue le dipendenze. S21, S14, S20 (Viewer), S19 (repo), S1 (Project), S5, S22 (issue), S6 (elemento), S2, S9, S7, S10, S11, S12, S13, S17, S16 (ramo, file, PR), S15, S4 (scambiato), S3 (chiude l'issue), S18.
8. **S15 legge l'uscita di `gh` con `ghcli.run` e `ghcli._split_response`** (una funzione privata di `ghcli`), costruendo lo stesso `argv` di `ghcli.graphql`: `Reply` non porta l'uscita del processo.
9. **`rapporto` vuole gli stessi tre controlli di `esegui` e `pulisci`:** è una regola sola e non rischia niente.
10. **Due nomi in più rispetto al brief, per i test:** `run_controlla(work, *, seed, real_gh)` serve ai test nello stesso processo (dati di `fakegh` preparati, un finto che fotografa); `probe.py controlla [cartella]` tiene la cartella se la si dà.

## Cosa può andare storto, e il test che lo impedisce

| Rischio | Test |
|---|---|
| Una chiamata fuori dal repo di prova o non elencata | `test_c4_rest_only_probe_repo`, `test_c4_forbidden`, `test_c4_rest_forms_of_the_probe`, `test_c4_repo_names_only_the_probe_repo` |
| Una mutazione su un Project vero dell'utente | `test_c4_every_id_registered`; `test_created_recorded_before_next_call` (l'id da `FindProject` non entra nei creati) |
| Un documento provato diverso da quello spedito | `test_c4_refuses_unknown_query`, `test_probe_uses_product_documents` |
| Una cancellazione di qualcosa che la sonda non ha creato | `test_pulisci_touches_only_recorded`, `test_c4_rest_forms_of_the_probe` (DELETE di `main`, dipendenza non registrata) |
| Il token in `esiti.json` o nel rapporto | `test_esiti_never_contain_token` |
| `GH_DEBUG` che registra il traffico | `test_c4_forbidden` (GH_DEBUG nell'ambiente), `test_esegui_refuses_with_gh_env`; e il `bin/gh` fa `unset` |
| Il file dei creati dentro git | `test_dir_must_be_outside_git` |
| La cartella di stato vera usata dalla sonda | `test_dir_must_be_outside_git` (HOME sostituita, anche la cartella stessa); nessuna chiamata a `resolve_state` o `open_db` |
| La prova a secco che legge il token vero | `test_controlla_never_opens_real_path` |
| Un `gh` che salta la guardia o perde `GH_TOKEN` passando da `ghwrap` | `test_c4_wrapper_keeps_gh_token_and_refuses_other_repo`, `test_controlla_passes_on_fakegh` (una riga di `comandi.log` per chiamata, nessun RIFIUTATO) |
| Un `fakegh` che non si carica negli eval | `test_fakegh_loads_without_spikes` |

## Forme di GitHub supposte dalle pagine, non verificabili senza rete (da guardare nella sonda)

1. **`ProjectV2SingleSelectFieldOptionInput` con il campo `id`** per `updateProjectV2Field` (S2, S3). Il piano dice «con gli id delle opzioni», ma non ho potuto verificare il nome del campo. Se GitHub lo rifiuta, S2 e S3 lo scrivono come dato (`error_with_ids`, `rename_error`) senza fermarsi.
2. **`INSUFFICIENT_SCOPES` fa fallire tutto il documento o solo il campo:** l'ho evitato con `@include`. Suppongo che un campo escluso da `@include` non venga controllato sugli scope.
3. **gh 2.46 con un errore GraphQL a HTTP 200:** uscita 1, il corpo su stdout con le intestazioni, `gh: <messaggio>` su stderr. È la forma di `fakegh`, ed è S15.
4. **Messaggi e `type` di `fakegh`:**
   - `NOT_FOUND` con «Could not resolve to a node with the global id of '…'»;
   - `INSUFFICIENT_SCOPES` con un messaggio breve mio;
   - un errore senza `type` per un valore `text` su un campo a scelta singola e per le opzioni senza `color` o `description`;
   - 422 «Validation Failed» per sotto-issue e dipendenze ripetute.

   Le allinea il Task 5.
5. **Codici REST:** 201 per le creazioni (issue, sotto-issue, dipendenza, assegnatari, commento, ramo, file, PR), 200 per PATCH e DELETE dei legami, 204 per la cancellazione di un ramo. `POST sub_issues` restituisce l'issue madre; `POST blocked_by` restituisce l'issue bloccata.
6. **Opzioni predefinite di `Status` in `fakegh`:** `Todo`, `In Progress` e `Done` con colore `GRAY` e descrizione vuota (S1 dirà le vere). In `fakegh` l'automazione «chiusa → Done» non c'è (S3).
7. **La riga di `gh auth status`:** `Token scopes: '…', '…'` (S14).
8. **`projectsV2(query:)` in `fakegh`:** una sottostringa senza distinzione di maiuscole (S5 dirà quella vera).

## Autorevisione

- **Completezza rispetto al brief e a `carry.md` (Task 3):**
  - `rate_limit` di `token_check` su `ghqueries`, fatto;
  - D12 `test_other_profiles_unchanged` con la tabella e i negati, fatto;
  - D20: nessun letterale del login nei file nuovi (`/usr/bin/grep -rnF` sui file nuovi e sul diff: 0 righe); test e profilo usano `ghguard.OWNER`;
  - D4: `sys.dont_write_bytecode` in testa a `fakegh` e `probe.py` e prima dell'import dei documenti in `ghguard`; il test della copia lo asserisce;
  - il ramo `c4` di `violation` è separato, il ramo di `ghwrap` è una condizione;
  - D8 rispettato: `call` con `api` in testa, intestazioni in minuscolo.
- **Controlli dei file:** nessun nome utente, host, `/home/` o forma di token nei file nuovi (`/usr/bin/grep`: 0 righe); nessun `__pycache__`.
- **Output dei test:** pulito. La riga «guard: la PR è avanzata…» nel log della suite c'era già prima.
- **Non ho fatto:** non ho lanciato `esegui`, `pulisci` o `rapporto` con `C4_PROBE_REAL=1`, né un `gh` vero, né toccato la rete o il file del token vero o la sua cartella.
- **Stile:** `probe.py` ha 4 righe oltre 120 caratteri; `ghguard.py` ne ha già molte di suo.

## Dubbi e motivi del DONE_WITH_CONCERNS

1. **Dimensioni:** `tests/fakegh.py` è cresciuto di circa 800 righe (motore GraphQL e REST di C4a) e `spikes/c4/probe.py` ha 1133 righe. È più di quanto il piano lasci intendere per «`fakegh` di base»; non ho ristrutturato. Il Task 5 lavorerà sopra questo motore.
2. **Sovrapposizione con il Task 5** (scostamento 6): alcune forme che il Task 5 elenca ci sono già, nella forma delle pagine. Il Task 5 dovrà solo allinearle alla sonda.
3. **Due forme supposte toccano la riuscita della sonda vera** (punti 1 e 2 di «Forme supposte»). Lo script non si ferma e lo scrive negli esiti, ma il controller lo vedrà solo alla sonda.


## Fix round 1

Istruzioni in `task-3-fix-1.md`, revisione in `task-3-review.md`. Commit `a525034` «tollgate C4a: sonda e guardia c4, correzioni del giro 1 di revisione (arresto sull'account, eccezioni, pulizia ripetibile)».

**RED**: `python3 -B -m unittest tests.test_p4_ghguard tests.test_c4_probe tests.test_board_cli` → `Ran 137 tests`, `FAILED (failures=13, errors=6)`, con i test nuovi qui sotto e i vecchi campioni di `C4Checks`. Log in `W/task-3-fix-1-red.log`.

**GREEN**: lo stesso comando → `Ran 137 tests in 177.697s`, `OK`. Suite (`W/suite-task-3-fix-1.log`): `== Python 3.11.16` `Ran 4654 tests in 3476.359s` `OK (skipped=16)`; `== Python 3.13.5` `Ran 4654 tests in 2759.137s` `OK (skipped=14)`; `exit 0`; nessun «unclosed» né `__pycache__`.

| Punto | Correzione | Test (RED → GREEN) |
|---|---|---|
| I1 | `_verify_accounts`: la `Viewer` dell'agente viene per prima e da sola (riuscita e `== OWNER`, altrimenti `ProbeStop`), poi quella del token (riuscita, stesso account). I login si registrano solo dopo. `Ctx.verified` blocca con `ProbeStop` ogni mutazione GraphQL (anche in `gql_raw`) e ogni REST non GET fino alla verifica. Tolto il ripiego su `OWNER` in `Ctx.rest`: senza proprietario, `StepFailed`. | `test_viewer_failure_stops_before_any_write` (401 su ogni `graphql`: S20 `errore`, dopo tutto `non eseguito`, 0 issue, 0 Project nuovi, 0 rami, nessuna mutazione né scrittura REST nel registro), `test_other_account_stops_before_any_write` (`ProbeStop` «proprietario», 0 creazioni, il login estraneo mai nei creati) |
| I2 | `except Exception` nel ciclo dei passi (`<Tipo>: <messaggio>`, ripulito da `_clean`, mai il traceback) e in `attempt` di `pulisci`; `KeyboardInterrupt` resta fuori. | `test_unexpected_shape_keeps_going` (un finto che toglie `number` dalle risposte 201 delle issue: uscita 1, i 22 fatti negli esiti, S22 `errore` con `KeyError`, S9 `visto`, `pulizia` riuscita) |
| I3 | `_check_previous(probe_dir)`: rifiuto finché `pulizia.status != "riuscita"`, poi l'archivio. `pulisci` ripetibile (rilettura dei legami, 404 e 422 sui rami, `NOT_FOUND` sui Project); `unregistered_projects` resta `None` (e la pulizia `incompleta`) se `FindProject` non riesce. | `test_esegui_refuses_after_incomplete_cleanup`, `test_pulisci_is_repeatable` (`esegui`, `pulisci`, `pulisci` → 0, 0, 0; legami `tolto`, rami `cancellato`) |
| m1 | `C4DeleteProject` solo su un `projects[].id` non `deleted`. | `test_c4_delete_only_a_live_registered_project` |
| m2 | `object_pairs_hook` che rifiuta le chiavi ripetute in `--input` e in `creati.json`. | `test_c4_duplicate_keys_refused` |
| m3, m4 | `_c4_registered` controlla la forma di ogni campo; un file presente ma sbagliato (vuoto, non JSON, lista, `null`, tipi sbagliati) dà «file dei creati …»; nel wrapper diventa uscita 126 con una riga `RIFIUTATO`, senza traceback. | `test_c4_malformed_created_refused_with_a_reason` |
| m5 | PATCH di issue e PR solo con `state` uguale a `closed`; `pull_*` solo con un numero di `pulls`, il resto solo con un numero di `issues`. | `test_c4_patch_only_closed_and_pull_numbers_of_pulls` |
| m6 | `ghwrap`: con `c4` niente `repo_slug` (nessun `git`). | `test_c4_wrapper_does_not_run_git` (un `git` finto nel `PATH` non parte con `c4` e parte con `script`) |
| m7 | `pulisci` usa sempre `ghguard.OWNER`, dopo `_verify_accounts`. | coperto da `test_pulisci_touches_only_recorded`, `test_pulisci_is_repeatable`, `test_viewer_failure_stops_before_any_write` (pulizia `incompleta`, nessuna scrittura) |
| m8, m9 | La bozza mette i segnaposto prima del taglio (`_bozza_value`, che taglia dopo `_anonymize`); gli esiti non si tagliano più. I numeri registrati si sostituiscono solo nei valori visti e negli errori, non in «Atteso» né nel testo fisso; codici, conteggi e costo restano. In `fakegh` ci sono `issue_base` e `project_base`. | `test_bozza_keeps_small_numbers_outside_seen` (issue e Project da 1: «uscita 1, JSON su stdout» e «sì; 1» restano, nessun numero registrato nel Visto), `test_placeholders_before_the_cut` |
| m10 | `C4Checks` diviso in `C4RepoChecks($owner, $name)`, client `agent`, e `C4ProjectChecks($projectId, $field)`, client `board`, ognuno con le sue variabili, senza `@include`. `status` ripiega sul campo di `FieldByName` (S1) con GRAY e descrizione vuota, e S1 lo dice (`status_from`). I documenti della sola sonda ora sono 6: `C4UpdateStatus`, `C4Link`, `C4Aliased`, `C4RepoChecks`, `C4ProjectChecks`, `C4DeleteProject`. | `test_c4_allows_product_documents` e `test_c4_repo_names_only_the_probe_repo` con i nuovi nomi; `ControllaTest` |
| m12 | `Ctx._note`: un `rate_limit` è un `ProbeStop`, con `retry_after_s` negli esiti. | `test_rate_limit_stops_the_probe` (429 su `issue_create`: S22 `errore` «limite di frequenza», dopo `non eseguito`, `rate_limit.retry_after_s` = 60, «Lancia comunque pulisci», `pulisci` riuscito) |
| m13 | Un limite nuovo nella bozza: una creazione in timeout può essere applicata e non registrata; per issue e PR va guardata a mano. | `ControllaTest` (la bozza è generata) |
| m14 | `comandi.log` creato 0600 prima della prima chiamata; `_check_dir` rifiuta le cartelle del token (`boardtoken.token_dir_forms()`) e di `~/.config/gh` (forme lessicali, con la cartella personale risolta e con `~/.config` risolta). | `test_dir_must_be_outside_config_dirs`; in `test_controlla_passes_on_fakegh` `comandi.log`, `creati.json`, `esiti.json` e la bozza sono 0600 |
| m15 | I test mancanti. | `test_other_account_stops_before_any_write`, `test_c4_malformed_created_refused_with_a_reason`; `ControllaTest`, `StopsAndRobustnessTest` e `RefusalTest` girano in cartelle con spazi |

Non in questo giro, come deciso: m11 (`_split_response` privata), m16 (dimensioni di `fakegh`) e l'elenco dei punti in cui `fakegh` è più gentile di GitHub.

**`python3 -B spikes/c4/probe.py controlla <cartella con spazi>`** dopo le correzioni: le stesse 21 righe `visto` del report (S21, S14, S20, S1, S5, S22, S6, S9, S11, S12, S13, S15, S4 `come atteso`; S2, S7, S10, S17, S16, S3 `dato`; S19, S18 `non osservabile`), poi `S8: non provato in C4a`, `pulizia: riuscita; Project non registrati col prefisso: 0`, `rapporto: bozza scritta in …`, `controlla: riuscita`, uscita 0. Nessun `RIFIUTATO` in `comandi.log`, che è 0600.

**Dubbi:** il ripiego di m10 suppone le opzioni di `Status` in GRAY e con la descrizione vuota quando `C4ProjectChecks` non riesce. In quel caso un `C4UpdateStatus` con gli id le riscriverebbe così: è un dato di S2, ma cambia i colori della bacheca della sonda, che poi viene cancellata.
