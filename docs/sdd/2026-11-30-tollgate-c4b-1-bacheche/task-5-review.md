# Task 5 (C4b-1): revisione — le operazioni delle bacheche

Pacchetto: `review-t5-7ace086..5c9b4f7.diff` (commit `5c9b4f7`). Revisore: Fable. Sola lettura.
I numeri di riga di `ghops.py` sono quelli del file al commit `5c9b4f7`.

## Controlli fuori dal diff (rischio e controllo)

| Rischio | Controllo | Esito |
|---|---|---|
| `boardview` non ha i nomi usati (`COLUMN_OPTIONS`, `aliases`, `ratio`, `ci_label`, `SIZE_LABELS`, `WORK_FIELDS` tutti TEXT o NUMBER) | `git show 5c9b4f7:bin/tollgate_analysis/boardview.py` | ci sono; nessun campo di `WORK_FIELDS` è a scelta singola, quindi `_create_field(..., None)` della regola (b) non incontra mai il nuovo `rejected` |
| `_args` rifiuta una `phase` vuota | lettura di `_args` (`ghops.py:835`) | controlla solo la presenza della chiave: la `phase` vuota passa |
| `Target.name` e il titolo della bacheca | `ghdrain._one` (`ghdrain.py:286-309`) e `outbound.repo_slug` | `Target` nasce dallo slug minuscolo del `repo_key`; `last_error` = `item.error_class` |
| Classe che resta sulla voce dopo un limite di frequenza | `ghdrain._failed` (`ghdrain.py:329-345`) | `mark_failed(..., cls)` con `rate_limit`: il tentativo dopo ha `last_error = "rate_limit"` |
| I test nuovi passano solo con il finto «gentile» (repo senza `private`, token con il solo `project`) | corsa mirata su una copia `git archive 5c9b4f7` in `/tmp/tollgate-rev-…` (cancellata), con `repository.private = true` e `board_scopes = "project, repo"` su `HealTest`, `RepoCardTest`, `ColumnsTest` | 26 test, `OK`: il codice regge anche con i dati severi |
| Cambio di `Fase` nello stesso minuto | stessa copia, `run_card(last=15:00, "esecuzione")` poi `run_card(last=15:00, phase="")` | `written: []`, la scheda resta su `esecuzione` (rilievo I1) |
| Collegamento dopo un `rate_limit` | stessa copia, `field_value` con `last_error="rate_limit"` su un Project esistente | nessun `LinkRepo`, `links: []` (rilievo M1) |
| Ordine delle colonne dell'utente | stessa copia, colonna dell'utente messa per prima, poi una voce `transient` | `SetOptions` la rimette in fondo (rilievo M3) |
| Evidenza della suite | `suite-task-5.log` | 3.11.16 e 3.13.5: `Ran 4924 … OK`, `exit 0`, nessun «unclosed» né avviso |

## Aderenza

- ✅ `find_project` legge tutte le pagine, confronto esatto, `number` più basso, `duplicates`; non crea mai (`ghops.py:345-364`; `test_duplicate_boards_pick_lowest` con 100 Project davanti e due pagine). `find_or_create_project` passa dalla stessa scelta e lascia il segno «creato ora» (`:367-378`).
- ✅ `ensure_columns`: opzioni con gli `id`, colore tenuto, le due nuove senza `id` con `BLUE` e `RED`, poi le opzioni dell'utente intere; nessuna scrittura se sono già giuste; cache di `Status` tolta dopo la scrittura (`:582-619`; `test_columns_keep_ids` controlla anche l'input di `SetOptions` e i valori delle schede, `test_columns_keep_user_options`, `test_columns_idempotent`).
- ✅ Riparazione da sé (decisione 5): (a) `_heal` solo se «creato ora» o `last_error == "transient"`, una volta per svuotamento e per bacheca, segno messo solo dopo che collegamento e colonne sono riusciti (`:629-637`); (b) campo di `WORK_FIELDS` creato col suo tipo (`:546-548`); (c) `ensure_columns` e una sola rilettura (`:551-555`). Solo per titolo: `test_heal_only_by_title` copre sia un titolo qualunque sia la bacheca di un altro repo, anche con Project cancellato.
- ✅ Collegamento rifatto dopo un `transient` e non senza (`test_link_retried_after_transient`: 1 `LinkRepo` per due voci dello stesso svuotamento; nessuno con `last_error` nullo o `rejected`).
- ✅ `ForeignRepo(CallFailed)`, `rejected`, stato nullo, prima di `_issue` e del Project; messaggio senza nomi. `test_foreign_repo_rejected`: dopo il `Viewer` nessuna chiamata, nessuna scrittura; senza maiuscole passa.
- ✅ `item_values` e `_values` per nome di campo, nodi `{}` saltati, ordine indifferente, numeri come numeri (`:646-672`; `test_item_values_by_field_name` con un `{}` in più e un tipo non letto).
- ✅ `update_repo_card`: payload controllato senza chiamate, controllo dell'account, `RepoCard`, `Fette` senza creare la bacheca di progetto, Project principale e sei campi, bozza col marcatore e autore del token, una mutazione per campo, solo ciò che cambia, `duplicates` e `duplicate_cards` (`:706-754`).
- ✅ D11 (firma di `set_field` con parametri per nome, chiamanti invariati), D12 (`CLEAN["repo_card"]`, `test_clean_covers_every_kind`, elenchi chiusi e `stamp` in `BAD`), D16c-e, F5 (`uses = ("board", "agent")` per `item`, `field_value`, `repo_card`), `KINDS["repo_card"]` come da `scritture.md`.
- ✅ Titoli e testi solo nel file `--input` (`test_titles_only_in_input_file` esteso alla scheda del repo e a un valore dopo la riparazione).
- ✅ Parte 1 soltanto: niente `align`, `notify`, assegnazione, `Macchina`.
- ✅ Tutti i test dello Step 1 esistono con i nomi del brief. RED e GREEN riportati; suite verde sui due interpreti.
- ❌ `Fase` della scheda del repo non parte se cambia nello stesso minuto dell'ultima scrittura (I1): contraddice la garanzia della decisione 6.
- ⚠️ Scostamento 3 (minore 39): il testo vero è «un campo esistente dello stesso tipo ma senza le opzioni chieste si adotta, e un valore con un'opzione assente resta `transient` fino all'abbandono: le opzioni sono di C4b». L'implementatore l'ha letto come «campo a scelta singola creato senza opzioni» e ha aggiunto un `rejected` in `_create_field`. Il minore com'è scritto **è coperto**, ma da altro codice: la regola (c) (`:551-555`) per `Status` sulla bacheca di progetto (colonna rinominata o Project adottato con `Todo`/`In Progress`/`Done`: `test_set_field_heals_renamed_column`, `test_set_field_heals_deleted_board`); un'opzione che non è una colonna resta `transient` (stesso test, caso «Boh»); sulle bacheche che non sono di tollgate resta il comportamento di C4a (`test_heal_only_by_title`). `WORK_FIELDS` e `MAIN_FIELDS` non hanno altri campi a scelta singola, quindi non resta niente di scoperto. Il `rejected` aggiunto è un «in più» (M2).
- ⚠️ Non verificabile dal diff: che il produttore del Task 6 costruisca il titolo con lo stesso nome minuscolo dello slug. Da questo confronto (`:538`) dipendono **sia** la riparazione **sia** il controllo dell'account: con un titolo costruito dal nome con le maiuscole, `ours` è falso e `ForeignRepo` non scatta, in silenzio. Da portare in `carry.md` per il Task 6 con un test che lo fissi.
- ⚠️ Decisione 18 dice «`field_value` su una bacheca di tollgate»: una `field_value` sul Project `MAIN_TITLE` non passa da `_own_repo`. Oggi nessun produttore la manda (la principale la scrive `repo_card`).

## Punti di forza

- L'ordine dentro `set_field` è giusto: controlli senza chiamate, poi l'account, poi l'issue con l'agente, e solo dopo il Project; un agente non autenticato si ferma prima di `CreateProject`.
- Il segno `healed` si scrive dopo il successo di collegamento e colonne: un guasto a metà fa riprovare la voce dopo, nello stesso svuotamento o nel prossimo.
- `_wanted_columns` è una funzione pura e piccola; il confronto `wanted == current` evita ogni scrittura inutile.
- `update_repo_card` regge un'interruzione a metà: al tentativo dopo ritrova la bozza, rilegge i valori e scrive solo quelli che mancano.
- Test che guardano lo stato del finto (valori delle schede, `links`, opzioni) e non solo i nomi delle chiamate; `test_repo_card_values` copre le PR escluse, le issue chiuse, la parità d'attività e la taglia media.
- I test nuovi passano anche con i dati severi del finto (controllo mio, vedi tabella): nessuna severità aggirata.

## Rilievi

### Critical

Nessuno.

### Important

**I1. Un cambio di `Fase` nello stesso minuto dell'ultima scrittura non arriva mai sulla scheda del repo** — `bin/tollgate_core/ghops.py:741-742` (`if seen is None or _stamp(last) > seen`), fissato dal test `test_repo_card_older_activity_does_not_overwrite` (caso «uguale: non più recente»).
- Cosa: `last` ha la precisione del minuto. Se la scheda è stata scritta alle 15:00 e nello stesso minuto la fase cambia (o il lavoro si chiude: `phase` vuota), la voce nuova ha `last` uguale: `Fase` non entra in `wanted`, il risultato è `written: []` e la voce è `done`. Verificato su una copia: la scheda resta su `esecuzione`.
- Perché conta: la decisione 6 garantisce che «`Fase` della scheda del repo … parte sempre al primo giro dopo il cambio», e il cambio di `phase` è proprio ciò che fa partire la voce subito (fuori dalla soglia di 600 s). Più eventi nello stesso minuto sono il caso normale (approvazione e cambio di fase, merge e chiusura). Dopo, le voci con solo `last` e `tick` cambiati aspettano la soglia; se non arrivano altri eventi (lavoro chiuso, sessione finita) la scheda mostra la fase vecchia senza scadenza.
- Come correggere: confronto «non più vecchia» (`_stamp(last) >= seen`). Resta vero «si scrive solo ciò che cambia», quindi a parità di ora e di valori non parte nessuna scrittura; un'ora più vecchia continua a non sovrascrivere (D16d). Aggiornare il caso «uguale» del test: stessa ora e stessa fase → `[]`; stessa ora e fase diversa → `["Fase"]`. Il testo del piano dice «più recente»: è una precisazione da annotare.

### Minor

**M1. Il collegamento al repo si perde per sempre se tra `CreateProject` e `LinkRepo` il guasto non è `transient`** («imposto dal piano», decisione 5a) — `ghops.py:632-633`.
Dopo `CreateProject`, `link_repo` legge `RepoCard` con il `gh` dell'agente: se lì scatta un limite di frequenza la voce resta con `error_class = "rate_limit"` (`ghdrain.py:329-345`), al tentativo dopo il Project esiste, non è «creato ora» e `last_error` non è `transient`: nessun `LinkRepo`, mai più (verificato). Lo stesso se il processo muore tra le due chiamate (classe nulla). Colonne e campi si riparano con (b) e (c); resta solo la bacheca non collegata. Raro e con poco danno: lo lascio Minor, ma la scelta è del controller. Correzione possibile: riparare per ogni `last_error` non nullo, o almeno anche per `rate_limit`.

**M2. `_create_field` rifiuta un campo a scelta singola senza opzioni: non richiesto e senza test** — `ghops.py:436-438`.
Nasce dalla lettura sbagliata del minore 39 (vedi Aderenza). Cambia l'esito di una voce `field` con `SINGLE_SELECT` e senza `options` (prima una chiamata rifiutata da GitHub, ora `rejected` senza chiamata): innocuo, ma nessun test lo copre. O si toglie, o si aggiunge il test. Il report va corretto sul punto 3.

**M3. A ogni riparazione le colonne dell'utente tornano in fondo e le descrizioni delle cinque colonne vengono riscritte** — `ghops.py:582-597`.
`wanted == current` confronta anche ordine e descrizione: se l'utente sposta una sua colonna tra le nostre, o cambia una descrizione, la prima voce che arriva da un `transient` (o un'opzione mancante) riscrive tutto (verificato). Nessun valore perso e gli `id` restano; la decisione 5 fissa l'ordine («poi le opzioni dell'utente»). Va detto nella pagina (Task 7), oppure si confronta senza ordine quando nomi e `id` ci sono già tutti.

**M4. L'`id` del repo per il collegamento viene da `RepoCard`, il documento meno verificato** — `ghops.py:622-626` (scostamento 5 del report).
`RepoCard` ha il filtro `assigned`, mai visto da GitHub vero (decisione 16); `RepoCounts` dà lo stesso `id` ed è stato visto (S16). Se `RepoCard` fosse sbagliato, oltre alla scheda del repo fallirebbe la prima voce di ogni bacheca nuova (poi le altre proseguono senza collegamento). Il risparmio è una lettura per svuotamento. Da valutare.

**M5. `field_value` resta `safe` ma ora crea campi** — `ghops.py:546-548`, `OPS` (`:915`).
`_held_by_first_wait` vale solo per `check_first`: dopo un 500 su `CreateField` già applicato, un `board sync` immediato può non vedere ancora il campo, riprovare la creazione e ricevere «nome già preso» (`rejected`, voce abbandonata). Caso d'un caso, e `scritture.md` vuole `field_value` «come C4a»: solo da annotare.

**M6. I test nuovi girano solo con i dati «gentili» del finto** — `tests/test_ghops.py` (`set`, `board_scopes: "project"`, `repository.private` assente).
Con i dati severi passano (controllo mio), ma nessun test del repo lo fissa. Basterebbe una classe che rilancia `HealTest` con `repository.private = true` e `board_scopes = "project, repo"` (la configurazione della decisione 2).

**M7. Rifiniture.**
- La ricerca della bozza in `update_repo_card` (`:727-730`) ripete le condizioni di `_own_draft` (`:463-476`) su un altro documento: un aiutante comune per il predicato eviterebbe che divergano.
- `ghops._count` (`:308`) è la copia di `boardview._count`.
- `from datetime import datetime` sta prima di `from dataclasses …` (`:29-30`): ordine alfabetico rotto.
- `_same_body` usa una `lambda` con `noqa` (`:139`): una funzione interna è più leggibile.
- `duplicate_cards` porta a scrivere sulla prima bozza nell'ordine di GitHub (dubbio del report): giusto dirlo nella pagina.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il lavoro è completo, ordinato e ben provato, ma I1 lascia la `Fase` della scheda del repo ferma su un valore vecchio nel caso più comune (due eventi nello stesso minuto, compresa la chiusura), contro la garanzia della decisione 6; la correzione è una riga più un caso di test. I minori M1 e M4 chiedono una scelta del controller, M2 una riga nel report e un test.
