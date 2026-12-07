# Task 5 (C4b-1): le operazioni delle bacheche — report dell'implementatore

## Cosa ho implementato

`bin/tollgate_core/ghops.py`
- `find_project(cl, title) -> dict | None`: legge **tutte** le pagine di `FindProject`, tiene i Project dal titolo
  esatto e prende il `number` più basso; `{"id", "number", "duplicates"}` (`duplicates` = gli altri col titolo
  esatto). Non crea mai. Un nodo col titolo esatto senza `id` testo o `number` intero: forma inattesa (`transient`).
- `find_or_create_project`: passa da `find_project` (stessa scelta) e, se crea, mette il segno «creato ora» in
  `cache[("created", <id>)]`; il risultato ha anche `duplicates: 0`.
- `ensure_columns(cl, project) -> bool`: `FieldOptions` su `Status`; opzioni volute = le cinque di
  `boardview.COLUMN_OPTIONS` nell'ordine di `COLUMNS` (ognuna sull'opzione col suo nome o, altrimenti, con un alias di
  GitHub: `id` e colore tenuti, nome e descrizione di tollgate; le mancanti senza `id`, col colore di tollgate) e poi
  le opzioni dell'utente invariate (`id`, nome, colore, descrizione). Se uguali alle attuali: nessuna scrittura,
  `False`; altrimenti `SetOptions` con gli `id`, toglie dalla cache il campo `Status` letto prima, `True`. Uno
  `Status` che non è a scelta singola (`field: {}`) è `rejected`.
- `link_repo(cl, project, repo) -> None`: `LinkRepo` con l'`id` del repo letto da `RepoCard` (agente, in cache).
- `item_values(cl, project, item_id) -> dict` e `_values(node)`: valori **per nome di campo** (testo, numero anche
  `Float`, nome dell'opzione), nodi senza `field` saltati, ordine dei nodi indifferente; `{}` se l'elemento non c'è.
- `class ForeignRepo(CallFailed)` (`rejected`, client `agent`, stato nullo) e `_own_repo(cl, target)`: proprietario
  confrontato senza maiuscole col login del `Viewer` dell'agente. Accetta un `Target` o la coppia `(owner, name)`
  (D11: `set_field` non riceve il `Target`, ha già `repo`).
- `set_field(..., *, repo=None, last_error=None)`: sulla bacheca di progetto del repo (titolo esattamente
  `boardview.project_title(repo[1])`) prima `_own_repo`, poi la riparazione: (a) `_heal` → `link_repo` +
  `ensure_columns` se il Project è stato creato in questo svuotamento o se `last_error == "transient"`, una volta
  per svuotamento e per bacheca (`cache[("healed", <id>)]`); (b) un campo di `WORK_FIELDS` che manca si crea col suo
  tipo (`_create_field`, senza rileggere); (c) un'opzione di `Status` che manca → `ensure_columns` e, se ha scritto,
  rilettura del campo una volta. Su ogni altro titolo il comportamento di C4a resta identico (campo/opzione assente =
  `transient`). Firma e chiamanti esistenti invariati; `_run_field_value` passa `last_error=t.last_error`.
- `update_repo_card(cl, target, payload) -> dict` e `OPS["repo_card"] = Op(_run_repo_card, "board", "check_first",
  ("board", "agent"))`: controllo del payload senza chiamate (`rejected`), `_own_repo`, `RepoCard` (aperte, chiuse,
  assegnate al login dell'agente, CI), `Fette` da `_slices` (bacheca di progetto trovata **senza crearla**; issue
  `OPEN` con `Taglia` = `grande`, `Ultima attività` più alta, a parità numero più alto; `—` senza bacheca o lavoro),
  poi Project principale (`find_or_create_project`) e i sei `MAIN_FIELDS` (`find_or_create_field`, cache per
  svuotamento), bozza col marcatore `marker("repo_card", target.key)` e autore = login del token delle bacheche
  (`BoardItems`, tutte le pagine), creata o aggiornata (titolo = `payload["repo"]`, corpo =
  `https://github.com/<owner>/<name>` + marcatore). `Fase` e `Ultima attività` solo se `last` è **più recente** di
  quella sulla scheda (uguale = no; un valore non-ora sulla scheda = si scrive); `phase` vuota diventa `—`. Si scrive
  solo ciò che cambia (numeri confrontati come numeri). Risultato `{"id", "written", "duplicates",
  "duplicate_cards"}`.
- `upsert_draft`: corpo confrontato dopo `\r\n` → `\n` e `strip()` (`_same_body`, usato anche dalla scheda del repo).
- `_create_field` (estratto da `find_or_create_field`): un campo `SINGLE_SELECT` senza opzioni è `rejected` prima
  della chiamata (vedi «Scostamenti», minore 39).

`bin/tollgate_analysis/outbound.py`
- `KINDS["repo_card"]`: `main` (`title`), `repo` (`title`), `phase` (`enum:` con la stringa vuota e i valori di
  `boardview.PHASE_LABELS`), `last` (`stamp`), `tick` (`int`); chiave `("main",)`, `replace`, tutti obbligatori.
  `outbound` importa `boardview` (stesso pacchetto, ammesso dagli strati).

## Test

Nuovi in `tests/test_ghops.py` (classi `ProjectChoiceTest`, `ColumnsTest`, `HealTest`, `ItemValuesTest`,
`RepoCardTest`, `DraftBodyTest`): `test_duplicate_boards_pick_lowest`, `test_columns_keep_ids`,
`test_columns_keep_user_options`, `test_columns_idempotent`, `test_set_field_heals_deleted_board`,
`test_link_retried_after_transient`, `test_set_field_heals_renamed_column`, `test_set_field_heals_missing_field`,
`test_heal_only_by_title`, `test_foreign_repo_rejected`, `test_new_ops_use_declared_clients`,
`test_item_values_by_field_name`, `test_repo_card_first_time_creates_board`, `test_repo_card_values`,
`test_repo_card_writes_only_changes`, `test_repo_card_older_activity_does_not_overwrite`,
`test_repo_card_without_project_board`, `test_repo_card_reports_duplicates`, `test_draft_body_normalized_compare`.
Aggiornati: `TABLE` (+`repo_card`), `_all_payloads` (+`repo_card`, quindi `test_ops_use_declared_client` e
`test_ops_use_only_ghqueries` lo coprono), `test_titles_only_in_input_file` (+ titolo della scheda del repo e un
valore scritto dopo la riparazione), helper `target(..., last_error=, owner=)`.

`tests/test_outbound.py`: `UPSERT`, `KEY_FIELDS`, `FIELDS`, `GOOD`, `BAD` (nuova lista `stamp` con dieci valori
sbagliati) con `repo_card`; `test_kinds_match_ops` controlla anche `OPS["repo_card"]` (client, ripetizione, `uses`);
nuovo `test_repo_card_phase_is_closed_list`.

`tests/test_outbound_canaries.py`: `CLEAN["repo_card"]`, `GHOPS_WRITES` con `ensure_columns`, `link_repo`,
`update_repo_card`; nuovi `test_clean_covers_every_kind` (`set(CLEAN) == set(outbound.KINDS)`, D12) e
`test_only_drain_calls_new_writes`. `test_canaries_never_reach_github` ora porta anche una `repo_card` pulita fino a
`done` passando dallo svuotatore vero.

### RED
Comando: `python3 -B -m unittest tests.test_ghops tests.test_outbound tests.test_outbound_canaries`
(uscita in `task-5-red.log`): `Ran 99 tests … FAILED (failures=5, errors=43)`. Tutti i test nuovi falliscono per
`AttributeError` (`find_project`, `ensure_columns`, `item_values`, `ForeignRepo`…), `KeyError: 'repo_card'` o per
il confronto sul corpo (`test_draft_body_normalized_compare`: `UpdateDraft` chiamato). Passa già
`test_heal_only_by_title`: è un test di guardia (su un titolo che non è di tollgate il comportamento di C4a non
cambia), quindi verde prima e dopo.

### GREEN
Stesso comando (uscita in `task-5-green.log`): `Ran 99 tests … OK`. Con `python3.11`:
`tests.test_ghops tests.test_outbound` → `Ran 84 tests … OK`. Vicini: `tests.test_layers tests.test_ghdrain
tests.test_board_cli tests.test_boardview tests.test_ghqueue tests.test_fakegh` → `Ran 159 tests … OK`.

Suite completa: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `suite-task-5.log` (esito sotto, «Suite»).

## File cambiati
- `bin/tollgate_core/ghops.py`
- `bin/tollgate_analysis/outbound.py`
- `tests/test_ghops.py`, `tests/test_outbound.py`, `tests/test_outbound_canaries.py`

## Scostamenti dal piano e scelte (con il perché)
1. **`phase` come elenco chiuso** (`enum:` con `""` e le etichette di `PHASE_LABELS`) e non `title`: la tabella
   delle scritture vuole «elenchi chiusi» per i valori che escono; costo se sbagliata: un'etichetta nuova di
   `boardview` passa da sola (l'enum si costruisce da `PHASE_LABELS`), una non etichetta è rifiutata dal filtro.
2. **`phase` vuota → `—` sulla scheda** (la forma fissa di `boardview.NONE_LABEL`), invece di un testo vuoto.
3. **Minore 39 «campo senza opzioni»** (corretto nel Fix round 1): il minore di C4a parla di un campo **esistente**
   dello stesso tipo ma senza le opzioni chieste; lo copre la regola (c) per `Status` sulla bacheca di progetto.
   Il `rejected` che avevo aggiunto in `_create_field` è tolto.
4. **Descrizione delle colonne**: per le cinque colonne nostre scrivo la descrizione di `COLUMN_OPTIONS` (il colore
   resta quello esistente, come dice la decisione 5); le opzioni dell'utente restano intere.
5. **`link_repo` prende l'`id` del repo da `RepoCounts`** (corretto nel Fix round 1, ruling T5-M4): è il documento
   visto da GitHub vero (S16); `_repo_id` lo legge una volta per svuotamento con il `gh` dell'agente. `repo_counts`
   resta com'è (interfaccia di C4a per C5).
6. **`ForeignRepo`**: client `agent` (il controllo è sul `Viewer` dell'agente), stato nullo. Il trattamento in
   `ghdrain` resta al Task 6 (tra i due task è un `rejected` qualunque).
7. **Riconoscimento della bacheca di progetto**: `set_field` la riconosce se `project_title ==
   boardview.project_title(repo[1])`, dove `repo[1]` è il nome del repo dello slug (`outbound.repo_slug`, minuscolo).
   Il produttore del Task 6 deve costruire il titolo dallo stesso nome, altrimenti la riparazione non scatta.
8. **Marcatore della scheda del repo**: `marker("repo_card", target.key)` (la chiave della voce, che contiene il
   `repo_key`); la bozza si adotta solo se l'autore è il login del token delle bacheche (come `_own_draft`).
9. **Rilettura dopo la regola (c)** solo se `ensure_columns` ha davvero scritto: senza scrittura il campo non è
   cambiato e l'opzione resta assente (`transient`).

## Autorevisione
- Completezza rispetto al brief e a `carry.md` (Task 5): tutti i test elencati ci sono; D11 (parametri per nome,
  chiamanti invariati), D12 (`CLEAN`, asserzione, elenchi chiusi, `stamp` in `BAD`), D16c-e, lettura per nome dei
  `fieldValues` con salto dei `{}` e numeri come numeri, alias `assigned`, `uses` di `repo_card`. Niente `align`,
  `notify`, `Macchina` né assegnazione.
- Sicurezza: titoli e corpi solo in `--input` (`test_titles_only_in_input_file` esteso); opzioni sempre con `id`
  (`test_columns_keep_ids` controlla anche l'input di `SetOptions`); nessuna scrittura né lettura oltre il `Viewer`
  per un repo di altri; riparazione solo per titolo.
- Strati: `ghops` importa `tollgate_analysis.boardview` (ammesso), resta senza DB; `outbound` importa solo dal suo
  pacchetto. `tests.test_layers` verde.
- Nessuna riga oltre 120 caratteri; nessun `__pycache__`.

## Dubbi
- `_slices` legge l'`Ultima attività` dalla scheda del lavoro come testo nella forma `stamp`; un valore scritto a mano
  in un'altra forma conta come il più vecchio.
- La scheda del repo con `duplicate_cards` > 0 scrive sulla prima bozza nell'ordine di GitHub (la posizione), non su
  una scelta per numero: le bozze non hanno numero.

## Suite
`PYTHONWARNINGS=error::ResourceWarning tests/run` (`suite-task-5.log`): Python 3.11.16 `Ran 4924 tests in
6916.376s OK (skipped=16)`; Python 3.13.5 `Ran 4924 tests in 6903.690s OK (skipped=14)`; `exit 0`; nessun
«unclosed» né `ResourceWarning` nel log.

## Commit
`5c9b4f7` «tollgate C4b-1: operazioni delle bacheche, colonne con gli id, riparazione da sé, scheda del repo e solo
repo dell'account».

## Fix round 1

Dalla revisione Fable (`task-5-review.md`) e dalle decisioni del controller.

1. **I1, ruling T5-I1.** `update_repo_card`: `Fase` e `Ultima attività` entrano nei valori voluti se `last` **non è
   più vecchia** dell'ora sulla scheda (`_stamp(last) >= seen`); si scrive sempre solo ciò che cambia. Test:
   `test_repo_card_older_activity_does_not_overwrite` ora prova stessa ora e stessa fase → `[]`, stessa ora e fase
   diversa → `["Fase"]`, un'ora più vecchia → `[]`, un'ora dopo con la stessa fase → `["Ultima attività"]`.
2. **Ruling T5-M1.** `_heal` (regola a) ripara collegamento e colonne per ogni `last_error` non nullo (anche
   `rate_limit`, `auth`, `rejected`), una volta per svuotamento e per bacheca. Test: `test_link_retried_after_transient`
   con i casi `rate_limit`, `rejected`, `auth` (un `LinkRepo` per due voci dello stesso svuotamento); senza
   `last_error` nessun `LinkRepo`.
3. **Ruling T5-M4.** Nuovo `_repo_id` da `RepoCounts` (cache `("repo_id", owner, name)`) per `link_repo`. Test: in
   `test_link_retried_after_transient`, `RepoCounts` nel registro e `RepoCard` no. Scostamento 5 corretto.
4. **M2.** Tolto il `rejected` di `_create_field` per un campo a scelta singola senza opzioni; scostamento 3 corretto.
5. **M6.** Nuova classe `HealSevereTest(HealTest)`: rilancia tutti i casi di riparazione con `repository.private =
   true` e `board_scopes = "project, repo"` (più `test_data_is_severe`, che controlla che i dati siano quelli).
6. **M7.** `_own_draft_node(node, mark, login)` è il predicato comune di `_own_draft` e `update_repo_card`;
   `ghops._count` tolto: `boardview._count` diventa pubblico come `boardview.is_count` (stesso corpo, una docstring)
   e `ghops` lo usa; import in ordine (`dataclasses` prima di `datetime`); `_same_body` con una funzione interna al
   posto della `lambda`.

File: `bin/tollgate_core/ghops.py`, `bin/tollgate_analysis/boardview.py` (solo il nome `is_count`),
`tests/test_ghops.py`.

**RED** (`task-5-fix-1-red.log`, codice del commit `5c9b4f7`):
`python3 -B -m unittest tests.test_ghops.HealTest tests.test_ghops.HealSevereTest tests.test_ghops.RepoCardTest` →
`Ran 21 tests … FAILED (failures=3)`: `test_link_retried_after_transient` (in `HealTest` e `HealSevereTest`:
`'RepoCounts' not found` — l'asserzione sul documento viene prima dei casi `rate_limit`/`rejected`/`auth`, che quindi
non arrivano a girare sul codice vecchio; il revisore ha già verificato su una copia che con `rate_limit` non partiva
nessun `LinkRepo`) e `test_repo_card_older_activity_does_not_overwrite` (`[] != ['Fase']`).

**GREEN** (`task-5-fix-1-green.log`): `python3 -B -m unittest tests.test_ghops tests.test_outbound
tests.test_outbound_canaries tests.test_boardview tests.test_layers` → `Ran 127 tests … OK`.

**Suite**: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `suite-task-5-fix-1.log`: Python 3.11.16 `Ran 4932 tests in 3741.502s OK (skipped=16)`; Python 3.13.5 `Ran 4932 tests in 5578.038s OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning`.

**Commit**: `9e480eb` «tollgate C4b-1: giro 1 della revisione del Task 5, Fase nello stesso minuto, collegamento dopo ogni fallimento, id del repo da RepoCounts».
