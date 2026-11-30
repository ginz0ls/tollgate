# Task 6: ri-revisione del giro di correzione 1 (`250a5a5..c39e542`)

Ri-revisore in sola lettura. Letti: `rereview-rules.md`, `task-6-review.md`, `task-6-fix-1.md`, «Fix round 1» di `task-6-report.md`, il pacchetto del diff (una volta), `scritture.md`, e `git show c39e542:bin/tollgate_core/ghops.py` per i numeri di riga (tutti i riferimenti `ghops.py:n` sono a quel commit). La suite non è stata rilanciata (evidenza del report: 4770 + 4770 verdi, `exit 0`).

Sonde mie (sei, su una copia `git archive c39e542` in una cartella `/tmp/tollgate-rev-…` resa repo, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, solo `fakegh`, nessuna rete; cartella cancellata alla fine). Esiti citati ai punti.

Il report nomina i test nuovi (14 in `FixRound1Test`, più `test_titles_only_in_input_file` esteso) e mostra RED (12 fallimenti, 10 errori) e GREEN (60 test sui tre moduli, 3.11 e 3.13). Verificati sul diff: ci sono tutti e guardano ciò che il report dice.

### Verdetti sui rilievi

**I-1. `CallFailed` senza stato per fallimenti decisi dopo una risposta di GitHub** — INDIRIZZATO.
- Campo assente: `ghops.py:444-446`, lo stato viene da `_field` (`:329-331`, `reply.status`). Opzione assente: `:423`, con lo stato della lettura del campo (o di `CreateField` se il campo viene dalla `cache`, `:335`, `:355`). Bozza assente: `:449-451`, stato dell'ultima pagina letta da `_own_draft` (`:378-387`; `_gql_pages` dà sempre almeno una pagina o solleva, quindi non è mai nullo). Test: `test_missing_dependencies_carry_the_read_status` (`transient`, 200, i tre casi).
- Troppe pagine: `:212` (GraphQL) e `:225` (REST), `answer.status` dell'ultima risposta; test `test_too_many_pages_carries_status` (`MAX_PAGES = 2`, commenti e bozze, nessuna creazione).
- Forma inattesa di `FindProject`: `:294-295`, `answer.shape()`. Provato da me con un `id` non testuale: `transient`, `board`, 200.
- Rifiuti senza chiamate, `rejected` con stato nullo: valore non valido `:411-412`; bersaglio sconosciuto `:436-437`; `ref_key` (o issue) mancante `:438-439`; payload malformato `:542-543`; `on` `:577-578`. Test: `test_refusals_without_a_call_have_no_status` e `test_malformed_payloads_are_rejected` (registro delle chiamate vuoto).
- Token delle bacheche assente: `:142-143`, `auth`, `board`, stato nullo. Provato da me: per `project` e per `field_value` su una bozza nessuna chiamata; per `field_value` su un'issue parte prima la lettura `issue_get` dell'agente (`:442`, com'era già nel primo giro: il `node_id` prima del Project), poi `auth` senza nessuna chiamata col client `board`.

**M-1. `field_value`: controlli prima di `add_item`, id dell'elemento in `cache`** — INDIRIZZATO. `ghops.py:436-447` (bersaglio, `ref`, valore, poi campo e opzione) prima di `:454` (`add_item`) e `:455` (`SetField`); `cache` per `(project, repo, issue)` a `:362-370`, scritta solo dopo un `AddItem` riuscito. Test: `test_field_value_checks_before_add_item`, `test_field_value_adds_item_once_per_drain`. Provato da me: ordine `issue_get, FindProject, FieldByName, AddItem, SetField`; con `AddItem` fallito la `cache` non tiene nulla e il tentativo dopo lo ripete.

**M-2. `hasNextPage` senza cursore; `_who(name, None)`** — INDIRIZZATO. `ghops.py:209-211` (subito forma inattesa con lo stato), `:212` e `:225` usano `answer.client`. Test: `test_next_page_without_cursor_is_unexpected_shape` (una sola chiamata).

**M-3. Nome di campo che finisce con un punto** — INDIRIZZATO. `ghops.py:37` (tutta la coda), `:311-312` (`name` o `name + "."`). Test: `test_field_name_ending_with_dot`.

**M-4 (parte piccola). Campo esistente di un altro tipo** — INDIRIZZATO. `ghops.py:343-346`, `rejected` con lo stato della lettura; stesso tipo adottato com'è. `FieldByName` e `CreateField` restituiscono `dataType` (`ghqueries.py:37`, `:49`), quindi il confronto regge anche sul campo preso dalla `cache` dopo `CreateField` (provato: due `field` uguali nello stesso svuotamento, il secondo adotta senza chiamate; tipo diverso dalla `cache` → `rejected`, 200). Test: `test_existing_field_of_another_type_is_rejected`.

**M-5. `on`, `target`, chiave mancante → `rejected`** — INDIRIZZATO. `ghops.py:539-544` (`_args` in ogni `run`, `:547-599`), `:577-578`, `:436-437`. Test: `test_malformed_payloads_are_rejected` (12 casi, nessuna chiamata, nessuna assegnazione tolta). Resta fuori, e non era chiesto, il tipo sbagliato di un valore presente: vedi il danno minore D-1.

**M-6. Opzione non dizionario, `ref_key` in un punto, tipo di `id` e `node_id`** — INDIRIZZATO. `ghops.py:420-421`; `:438-439` (unico punto); `_ids` a `:493-498`, usato da `create_issue` (`:490`) e `comment` (`:530`), per ciò che si adotta e per ciò che si crea. Test: `test_unexpected_ids_are_transient`.

**M-7. Test mancanti** — INDIRIZZATO. `tests/test_ghops.py`, `FixRound1Test`: `test_write_gap_between_ops_and_after_failed_write` (tra operazioni e client diversi, 0,6 s dopo 0,4 s, dopo una scrittura fallita, nessuna attesa sulle letture), `test_exactly_100_reads_second_page`, `test_too_many_pages_carries_status`, `test_graphql_error_branch_with_board`, `test_agent_failing_inside_field_value`; `test_titles_only_in_input_file` con il testo unico nel valore, nel nome del campo a scelta e nell'opzione.

### Danni nuovi nel diff della correzione

Critical: nessuno. Important: nessuno.

Controllati e a posto: l'ordine «controlla prima, poi crea» (i generatori a pagine si fermano al primo trovato come prima; `comment` e `find_or_create_project` creano solo a lista finita); nessun `rejected` dato a qualcosa di passeggero (tutti i nuovi `rejected` sono deterministici sul payload o sul tipo del campo); la `cache` dell'elemento e del campo si scrive solo dopo una risposta valida; `_send` non è toccato e ogni scrittura ci passa (`WRITE_GAP_S` non si salta); i messaggi di `CallFailed` nuovi sono testi fissi più il nome del tipo di voce o del documento, mai un valore del payload.

- **D-1 (Minor). L'affermazione del report «le eccezioni che non sono `CallFailed` per un payload malformato non escono più dai `run`» è troppo larga.** `ghops.py:539-544` controlla la presenza, non il tipo. Provato da me: `project` con `title` lista → `TypeError` (chiave di `cache` non hashabile, `:283-284`); `item` con `issue` dizionario → `TypeError` (`:268-269`); `field` con `options: 5` → `TypeError` a `:349`, **dopo** `CreateProject`; `options: "abc"` crea un campo con tre opzioni di una lettera. Il Task 9 deve ancora prendere le eccezioni generiche (vedi sotto). Il filtro del Task 8 ferma questi payload prima.
- **D-2 (Minor). La firma di `set_field` non è più quella della tabella** (`ghops.py:428-429`: `project_title` e `repo=` al posto di `project`; `scritture.md` riga `set_field`). Dichiarato nel report; la riga della tabella va riallineata (Task 11). Anche il docstring del modulo (`:17-18`) non nomina gli id degli elementi tra ciò che sta in `cache`.

### Osservazioni fuori ambito

- `field_value` crea il Project se manca, prima di scoprire che il campo non c'è (`ghops.py:443`; provato: `issue_get, FindProject, Viewer, CreateProject, FieldByName`, poi `transient` 200). Era così anche prima del giro; `CreateProject` è `check_first`, quindi non si ripete. Da dire accanto a «`field_value` aggiunge l'issue alla bacheca» (Task 11).
- Un `issue` del payload che è un testo finisce nel percorso REST, cioè in un argomento di `gh` (`:270`, `:522`; provato con `comment`). Non nasce dal giro (il codice di prima faceva lo stesso) e lo ferma il filtro del Task 8, ma `ghops` da solo non lo garantisce: un controllo «intero positivo» in `_args` lo chiuderebbe insieme a D-1.
- Un valore `option` che non è un testo dà `transient` (opzione assente) fino all'abbandono, non `rejected` (`:420-423`).

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. (Due minori nuovi, D-1 e D-2, per il ledger.)

### Per il Task 9

Vale ciò che è scritto in «Per il Task 9» di `task-6-review.md`, con questi cambi.

- **`status` nullo.** Arriva solo da: una chiamata senza stato HTTP (rete o `gh` assente, timeout, 500 a corpo vuoto), sempre `transient`; i rifiuti senza chiamata, `rejected` (payload senza un campo, `on` non `yes`/`no`, `target` sconosciuto, valore non valido, `ref_key` o issue mancante); il token delle bacheche assente, `auth`, `board`. Regola (ruling): lo stato nullo vale «rete assente» **solo** per la classe `transient`. Con `rejected` e `auth` a stato nullo il tentativo si conta e la voce segue la sua classe.
- **Dipendenze mancanti.** Campo, opzione e bozza assenti: `transient` con `status` 200, client `board`. Non chiudono lo svuotamento; valgono per la decisione 13.
- **Altri fallimenti con stato 200:** troppe pagine e forma inattesa (`transient`, client della lettura); campo esistente di un altro tipo (`rejected`, `board`); `assignee` ignorata resta `rejected` con 201.
- **Client di un rifiuto senza chiamata:** quello di `OPS[kind].client`. Non è un guasto di quel client: non deve portare a un blocco del client (lo si riconosce da `rejected` con `status` nullo).
- **Eccezioni che non sono `CallFailed`: vanno ancora prese.** Non arrivano più per una chiave mancante, ma sì per un valore di tipo sbagliato (`TypeError`: titolo o issue non hashabile, `options` non iterabile) e per un errore di programma (`ValueError` da `ghcli`). `board-errors.log` con tipo e messaggio redatto, la coda non si ferma in silenzio.
- **`cache`.** Oltre a `Viewer`, Project per titolo, id delle issue e ora dell'ultima scrittura: i campi come `(campo, stato)`, solo quando ci sono (un campo assente si rilegge a ogni voce, quindi una voce `field` e una `field_value` dello stesso svuotamento si vedono); gli id degli elementi per `(project, repo, issue)`, solo dopo un `AddItem` riuscito. Un solo `Clients` per svuotamento, come prima.
- **`field_value` su un'issue:** ordine delle chiamate `issue_get` (agente), `FindProject` (ed eventuale `CreateProject`), `FieldByName`, `AddItem`, `SetField`. Con il token delle bacheche assente parte comunque la lettura dell'agente, poi `auth`/`board`. Con il campo o l'opzione assenti nessun `AddItem`; il Project però viene creato se manca. Due scritture solo alla prima voce di quell'issue nello svuotamento, poi una.
- **Firma:** `set_field(cl, project_title, target, ref, field_name, value, *, repo=None)`; la chiama solo `OPS["field_value"].run`, che il Task 9 usa come le altre voci (`Target.ref_key` per una bozza).
- **Risultati:** invariati. `issue` e `comment` ora garantiscono `number` e `id` interi e `node_id` testo (altrimenti `transient` con lo stato), anche per ciò che si adotta.
