# Task 1 (C4b-1): token delle bacheche con `project` e `repo`, `VALIDATION` come rifiuto

Implementatore: opus. Base `a4261b0`, ramo `c4b-bacheche`.

## Cosa ho implementato

- `bin/tollgate_core/board_cli.py`: `REQUIRED_SCOPES = ("project", "repo")` (con `_SCOPES_TEXT = "project e repo"`).
  - `token check`: gli scope fuori da `REQUIRED_SCOPES` danno `il token ha scope in più (<elenco>): bastano project e repo` (uscita 0); per ogni scope mancante `manca lo scope <s>` (uscita 1), nella forma `rifiuto: manca lo scope project e manca lo scope repo: rifai il token classico con gli scope project e repo e salvalo con <programma> board token set`.
  - Il rifiuto `fine_grained` e l'avviso `not_classic` di `set` dicono `con gli scope project e repo`.
- `bin/tollgate_core/ghcli.py`: `REJECTED_GRAPHQL_TYPES = frozenset({"NOT_FOUND", "VALIDATION"})`, commento aggiornato (C4b S15, decisione 3 con il suo costo).
- `bin/tollgate_checks/token_file.py`: docstring, la difesa vera è una sola (i permessi 0600); il token ha `project` e `repo`, chi prende il file ha l'accesso pieno a tutti i repo.
- `tests/fakegh.py`: in `SetField` un valore che non è `singleSelectOptionId` su un campo a scelta singola dà `type` `VALIDATION` con il messaggio visto dalla sonda («Did not receive a single select option Id to update a field of type single_select»), commento `C4b S15`. Prima era un errore senza `type` con un messaggio inventato.
- `skills/setup/SKILL.md` passo 5: «gli scope `project` e `repo`», perché serve `repo`, e la conseguenza da dire all'utente («accesso pieno a tutti i suoi repo», la sola difesa sono i permessi del file).
- `docs/uso/bacheche.md`: `:11` (scope `project` e `repo`, cosa vuol dire `repo`, perché serve, la conseguenza «accesso pieno a tutti i tuoi repo», una sola difesa vera); `:23` passo «Spunta `project` e `repo`. Non spuntare altro.»; `:38` diventa la nota datata («Nota del 30/11/2026: …», l'unico posto che ricorda il solo `project`) seguita dal paragrafo sul login di `gh` riscritto senza la difesa del solo `project`; `:45` `bastano project e repo` ed «esce con 1 se manca `project` o `repo` e dice quale manca»; `:263-267` la sezione «Le difese vere / Sono due» diventa «La difesa vera / Ce n'è una sola: i permessi 0600 …», con la conseguenza del token largo. Il titolo è cambiato: nessun link puntava a `#le-difese-vere` (controllato con `grep` su `docs/`, `skills/`, `tests/`, `bin/`).
- `docs/uso/comandi.md`: `:133` (scope `project` e `repo` più la conseguenza), `:139` («esce con 1 se manca `project` o `repo`»), `:142` (la difesa vera è una sola, più la conseguenza).
- `docs/uso/limiti.md:121`: solo il testo sotto il titolo (il titolo resta, `test_docs.py:101-107` confronta i titoli con la spec).

## Test

Nuovi:
- `test_board_cli.CheckTest.test_check_requires_project_and_repo`: `REQUIRED_SCOPES`; `project, repo` → 0 senza «in più»; `project` → 1 con «manca lo scope repo» (e non «project»); `repo` → 1 con «manca lo scope project» (e non «repo»); `project, repo, gist` → 0, uscita esatta `il token ha scope in più (gist): bastano project e repo`, stderr vuoto.
- `test_board_cli.SetTest.test_messages_name_both_scopes`: avviso di `set` e rifiuto `fine_grained` con «con gli scope project e repo»; nessun `_REFUSALS` con «solo scope».
- `test_ghcli.ClassifyTest.test_classify_validation_rejected`: `VALIDATION` → `rejected`; con `NOT_FOUND` → `rejected`; con un errore senza `type` → `transient`; con `INSUFFICIENT_SCOPES` → `auth`; limite esaurito a 200 → `rate_limit`.
- `test_fakegh.ProbeFormsTest.test_fakegh_validation_like_probe`: `SetField` con `{"text": …}` sullo `Status` → 200, `rejected`, `type` e messaggio della sonda; come processo uscita 1, intestazioni, JSON con `VALIDATION`; niente scritto; con `singleSelectOptionId` riesce.
- `test_docs.DocsTest.test_no_page_promises_project_only`: in ogni `docs/uso/*.md`, in `skills/setup/SKILL.md`, in `board_cli.py` e in `token_file.py`, riga per riga, nessuna di «solo scope», «il solo `project`», «il solo project», «**solo** `project`», «basta project»; esclusa solo la riga di `bacheche.md` che comincia con «Nota del 30/11/2026», che deve esserci una volta.

Aggiornati:
- `test_check_prints_scopes` (D20): `project, repo` → 0 e uscita `scope del token: project, repo` sola; senza scope → 1 con «manca lo scope project» e «manca lo scope repo».
- `test_classify_table` (D20, `test_ghcli.py:551`): `frozenset({"NOT_FOUND", "VALIDATION"})`.
- `test_classify_matches_fakegh_forms`: un caso in più, «input non valido (C4b S15)» → `rejected`.
- `test_setup_skill_runs_only_token_status`: «gli scope `project` e `repo`» e «accesso pieno» al posto di «`project`».
- `test_boards_page`: in più «gli scope `project` e `repo`», «accesso pieno a tutti i tuoi repo», «bastano project e repo».
- **Non previsto dal piano:** `test_board_cli.CheckTest.test_check_passes_token_only_in_child_env` usava un finto `gh` d'ambiente (`envgh`) con `X-Oauth-Scopes: project` e si aspettava l'uscita 0: con la decisione 2 è un rifiuto. Ho portato l'intestazione a `project, repo` (stesso spirito di D20); il test resta sul suo scopo (il token solo nell'ambiente del figlio).

### RED

`python3 -B -m unittest tests.test_board_cli tests.test_ghcli tests.test_fakegh tests.test_manifest tests.test_docs`, prima del codice:

```
Ran 181 tests in 16.659s
FAILED (failures=26, errors=1)
ERROR: test_check_requires_project_and_repo (AttributeError: REQUIRED_SCOPES)
FAIL: test_check_prints_scopes
FAIL: test_messages_name_both_scopes
FAIL: test_classify_table
FAIL: test_classify_validation_rejected (2 sottocasi: VALIDATION, VALIDATION+NOT_FOUND)
FAIL: test_fakegh_validation_like_probe
FAIL: test_classify_matches_fakegh_forms (what='input non valido (C4b S15)')
FAIL: test_setup_skill_runs_only_token_status
FAIL: test_boards_page (3 needle nuovi)
FAIL: test_no_page_promises_project_only (17 sottocasi: bacheche.md 11, 23, 38, 45, 267; board_cli.py 25, 92, 130, 132; comandi.md 133, 142; limiti.md 121; SKILL.md 22; token_file.py 10; più la nota datata assente)
```

Le righe trovate dal test RED coincidono con la tabella dei fatti (`fatti-verificati.md:23`) più `bacheche.md:23` («Spunta **solo** `project`»).

### GREEN

`python3 -B -m unittest tests.test_board_cli tests.test_ghcli tests.test_fakegh tests.test_manifest tests.test_docs tests.test_check_token_file` → `OK`; lo stesso con `python3.11` → `OK`.

Suite completa (`PYTHONWARNINGS=error::ResourceWarning tests/run`, log `suite-task-1.log`): Python 3.11.16 `Ran 4864 tests in 2470.764s OK (skipped=16)`; Python 3.13.5 `Ran 4864 tests in 2237.193s OK (skipped=14)`; `exit 0`; nessun «unclosed».

Commit: `88c4f7e tollgate C4b-1: token delle bacheche con project e repo in ogni testo, VALIDATION come rifiuto`.

## Scostamenti dal piano

- Un terzo test esistente cambia esito (`test_check_passes_token_only_in_child_env`), non nominato né dal piano né da D20: aggiornato l'`X-Oauth-Scopes` del finto `gh` a `project, repo`.
- `test_no_page_promises_project_only` controlla anche `token_file.py` (è nella lista dei file del task e nella tabella dei fatti) e la frase «basta project», oltre a quelle del brief.
- In `bacheche.md` la riga `:38` è diventata la nota datata **più** il paragrafo sul login di `gh`, riscritto: le informazioni sul login di `gh` (scope in più, rinnovo che lascia il file col valore vecchio) restano utili e il paragrafo seguente («Anche in questo caso …») vi si riferisce.
- Titolo «Le difese vere» → «La difesa vera» (nessun riferimento all'ancora).

## Autorevisione

- Valori del brief alla lettera: `REQUIRED_SCOPES`, `REJECTED_GRAPHQL_TYPES`, `il token ha scope in più (gist): bastano project e repo`, «manca lo scope repo/project», «gli scope `project` e `repo`», «accesso pieno», «accesso pieno a tutti i tuoi repo».
- Parte 1: nessun testo su avvisi, Telegram, macchina o allineamento.
- Spec, progetto di C e piano principale non toccati (Task 8).
- `test_outputs_never_contain_token` resta verde.
- Nessun file nuovo; nessun token, nome utente o host nei file.
- I `board_scopes` `project` degli altri test (carry D2) restano.

## Dubbi

- Le docstring di `tests/fakegh.py` dicono ancora «S15 non visto / non registrato» in due punti (`_not_found`, `_gql_reply`), e il messaggio supposto di `node(id:)` non ha il punto finale che la sonda di C4b ha visto per un id cancellato. Fuori dal perimetro del task (il brief chiede solo `VALIDATION`): li lascio, li segnalo.
- `test_no_page_promises_project_only` non copre la spec del nucleo (1.2, 7.4, 11.2) né il piano: li aggiorna il Task 8.
