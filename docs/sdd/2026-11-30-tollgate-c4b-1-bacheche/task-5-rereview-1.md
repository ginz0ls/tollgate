# Task 5 (C4b-1): ri-revisione del giro di correzione 1

Pacchetto: `review-t5-fix1-5c9b4f7..9e480eb.diff` (commit `9e480eb`). Ri-revisore: Fable. Sola lettura.
I numeri di riga sono quelli dei file al commit `9e480eb`. Nessun test rilanciato: le evidenze sono il diff, i log
`task-5-fix-1-red.log`, `task-5-fix-1-green.log`, `suite-task-5-fix-1.log` e `git show`/`git grep` sul commit.

Evidenza delle prove (controllata sui log): RED `Ran 21 tests … FAILED (failures=3)` con i tre fallimenti attesi
(`'RepoCounts' not found` in `HealTest` e `HealSevereTest`, `[] != ['Fase']` in `RepoCardTest`); GREEN `Ran 127 tests
… OK`; suite 3.11.16 e 3.13.5 `Ran 4932 tests … OK`, `exit 0`, nessun «unclosed» né `ResourceWarning`.

### Verdetti sui rilievi

**I1 — `Fase` non parte se cambia nello stesso minuto dell'ultima scrittura (ruling T5-I1).** INDIRIZZATO.
`bin/tollgate_core/ghops.py:755-757`: `if seen is None or _stamp(last) >= seen`, con il commento che cita la ruling.
`tests/test_ghops.py:1234-1250` (`test_repo_card_older_activity_does_not_overwrite`): ora più vecchia (14:00) → `[]`
e scheda invariata; stessa ora e stessa fase → `[]`; stessa ora e fase diversa → `["Fase"]`; 14:59 → `[]`; un'ora
dopo con la stessa fase → `["Ultima attività"]`. Il RED mostra il caso che prima falliva (`[] != ['Fase']`).

**M1 — il collegamento si perde se il guasto tra `CreateProject` e `LinkRepo` non è `transient` (ruling T5-M1).**
INDIRIZZATO. `ghops.py:647` (`_heal`): la condizione è `last_error is not None`; docstring di `_heal` e di
`set_field` (`:534`) allineate. `tests/test_ghops.py:1023-1030`: `rate_limit`, `rejected`, `auth`, ognuno con un
`Clients` nuovo e due voci → un solo `LinkRepo`; senza `last_error` nessun `LinkRepo` (`:1020-1022`). Nota: nel RED
questi tre casi non sono arrivati a girare (l'asserzione su `RepoCounts` viene prima), il report lo dice; che sul
codice vecchio fallissero è evidente dalla condizione di prima (`== "transient"`) e dal controllo della revisione.

**M4 — l'`id` del repo per `LinkRepo` viene da `RepoCard` (ruling T5-M4).** INDIRIZZATO. `ghops.py:623-633`
(`_repo_id`: `RepoCounts`, `repository.id`, forma inattesa → `transient`, cache `("repo_id", owner, name)`) e
`:636-638` (`link_repo` lo usa). `ghqueries.CLIENT["RepoCounts"]` è `agent` (`ghqueries.py:235`).
`tests/test_ghops.py:1016-1017`: `RepoCounts` nel registro delle chiamate e `RepoCard` no. Scostamento 5 del report
corretto.

**M2 — `rejected` in più di `_create_field`, senza test; report da correggere.** INDIRIZZATO. `ghops.py:438-442`: il
ramo è tolto e la riga è tornata identica a quella di prima del Task 5 (`for o in options or []`, come in `7ace086`).
Punto 3 degli scostamenti del report riscritto (il minore 39 coperto dalla regola c).

**M6 — nessun test fissa i dati severi del finto.** INDIRIZZATO. `tests/test_ghops.py:1128-1137`
(`HealSevereTest(HealTest)`): `set` mette `repository.private = true` e `board_scopes = "project, repo"` (anche per i
`self.set()` dentro i test ereditati; `update` li conserva), e `test_data_is_severe` controlla che i dati siano
quelli. La classe è nel RED e nel GREEN.

**M7 — rifiniture.** INDIRIZZATO.
- Predicato comune: `_own_draft_node` (`ghops.py:144-150`), usato da `_own_draft` (`:475`, che tiene in più il
  controllo `DRAFT_ISSUE`) e da `update_repo_card` (`:743`); le condizioni sono le stesse di prima in tutti e due.
- `_count`: tolto da `ghops`; `boardview._count` diventa `boardview.is_count` (`boardview.py:121`), stesso corpo;
  `git grep` sul commit non trova altri usi del vecchio nome (gli altri `_count` sono funzioni diverse di altri
  moduli). `ghops` importava già `boardview`: nessuno strato nuovo.
- Import in ordine (`ghops.py:32-33`); `_same_body` con una funzione interna, senza `noqa` (`:140-141`).
- La nota su `duplicate_cards` è per la pagina (Task 7): non era da correggere qui.

M3 e M5 non erano tra i rilievi da correggere in questo giro (annotazioni per la pagina): non toccati dal diff.

### Danni nuovi nel diff della correzione

Nessuno Critical o Important. Tre Minor, nessuno blocca:

- **Minor** — `ghops.py:323-329`: `_repo_card` legge e controlla ancora `found["id"]`, che dopo M4 nessuno usa più
  (la docstring lo elenca ancora). Innocuo, ma tiene la scheda del repo legata a un campo di `RepoCard` che non
  serve: una riga da togliere quando capita.
- **Minor** — `ghops.py:300-307` e `:623-633`: `repo_counts` e `_repo_id` leggono lo stesso documento `RepoCounts`
  senza una cache comune; nello stesso svuotamento sarebbero due letture. Oggi `repo_counts` non ha chiamanti nello
  svuotamento (è per C5): solo da annotare.
- **Minor** — `task-5-report.md`, sezione «Cosa ho implementato» (righe 16, 25-26, 37-38): dice ancora «`RepoCard`»
  per `link_repo`, «`last_error == "transient"`» e «più recente (uguale = no)». Il «Fix round 1» in fondo è giusto e
  prevale; la parte alta è rimasta vecchia.

Effetto atteso della ruling T5-M1, non un danno: `ensure_columns` ora gira dopo ogni fallimento, quindi il riordino
delle colonne dell'utente descritto in M3 capita più spesso. Da dire nella pagina del Task 7 insieme a M3.

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
