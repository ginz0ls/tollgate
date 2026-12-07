# Task 4 (C4b-1): revisione di `22eecf7..6c872be`

Revisore: Fable, in sola lettura. Letti: regole, brief (con D1, D2, D17 e il minore del Task 1), report, pacchetto di revisione (una volta), decisioni 5, 6, 7, 9, 16, rapporto della sonda di C4b, `spikes/c4/queries.py`.

Controlli mirati fuori dal diff (rischio → controllo):
- «`SetOptions` senza `id` perde davvero i valori, o lo dice solo il test?» → letto `_g_update_status` e `_new_options` di `tests/fakegh.py` a `6c872be` (`:809-826`, `:605-618`).
- «`RepoCard` riusa bene `_g_checks` e `_counts`?» → letti `tests/fakegh.py:792-806` e `:868-905`.
- «I campioni di D1 portano un login o un nome veri?» → `/usr/bin/grep` di `OWNER` e `PROBE_NAME` in `tests/test_p4_ghguard.py` e `spikes/gh-p4/ghguard.py`.
- «Colori, messaggi e fatti citati tornano con il rapporto?» → letta la tabella S1-S22 di `docs/verifiche/2026-11-30-c4b-sonda.md`.
- Evidenza della suite: ultime righe di `suite-task-4.log` (`exit 0`, 0 righe con «unclosed» o «Warning»).

Nessun test lanciato: nessun dubbio che la lettura non chiudesse.

## Aderenza

- ✅ Cinque documenti in `GRAPHQL` (`bin/tollgate_core/ghqueries.py:128-132` del diff) e `CLIENT`: `RepoCard` → `agent`, gli altri quattro → `board`.
- ✅ `SetOptions` e `LinkRepo` uguali parola per parola a `C4UpdateStatus` e `C4Link` salvo il nome: confrontati a mano con `spikes/c4/queries.py` e fissati da `test_new_documents_follow_probe` con un'uguaglianza esatta.
- ✅ `FieldOptions`: la parte `field` di `C4ProjectChecks`, con `$name` al posto di `$field`.
- ✅ `RepoCard`: i campi di `C4RepoChecks` più `id`, aperte, chiuse (`RepoCounts`), `assigned` con `filterBy`, `rateLimit { cost }`.
- ✅ `BoardItems`: `first: 100`, `after`, `pageInfo`, `Issue { id number state subIssuesSummary { total completed } }`, `DraftIssue { id title body creator { login } }`, `fieldValues(first: 30)` con nome del campo e valore.
- ✅ D17: «mai visto da GitHub vero» accanto a `filterBy: {assignee:}`, `subIssuesSummary`, `fieldValues(first: 30)`; `after`/`pageInfo`/`DraftIssue`/`Issue { id }` dichiarati come copiati da `ProjectItems` (visto); l'intestazione dice che nessun documento intero è stato visto (decisione 16).
- ✅ Fatti citati nei commenti: S1 (colori e descrizioni), S2, S3, S6, S10, S15, S16, S17 tornano con il rapporto.
- ✅ `fakegh`: `Status` di S1 (`GREEN`, `YELLOW`, `PURPLE` con le tre descrizioni viste); `SetOptions` con `id` tiene i valori, senza li perde e non dà errore (verificato nel gestore: le opzioni senza `id` prendono un id nuovo e i valori delle schede che puntano a un id sparito vengono cancellati); `LinkRepo` ripetuto riesce.
- ✅ D2: la regola REST non cambia (`private` manca = vero, `tests/fakegh.py:1378`); la regola GraphQL scatta solo con `private is True` (`hides_private`); la docstring dice le due letture; i test nuovi usano `project, repo`.
- ✅ D1: cinque campioni in `C4_SAMPLES`, con gli id già registrati; `spikes/gh-p4/ghguard.py` e `spikes/c4/probe.py` non sono nel diff.
- ✅ Minore del Task 1: docstring di `_not_found` e `_gql_reply` aggiornate, punto finale aggiunto al messaggio di `node(id:)`.
- ✅ `test_probe_uses_product_documents` con `UNPROBED_C4B` e il commento chiesto; gli undici test del passo 1 ci sono tutti.
- ✅ Dati privati: nelle righe aggiunte nessun login, nome del repo di prova, id vero o forma di token (grep: 0 righe). I campioni usano le costanti `OWNER` e `PROBE_NAME` già esistenti.
- ✅ Evidenze: RED e GREEN nel report, suite `exit 0` su due interpreti, nessun avviso. Commit unico, oggetto e `Co-Authored-By` giusti, righe nuove entro 121 caratteri.
- ⚠️ `repository.owner`: il brief lo nomina senza dire a cosa serve. L'implementatore l'ha reso «il solo proprietario che `repository(owner:)` risolve». È una lettura ragionevole e più severa, ma la conferma è del controller (serve al Task 5?).
- ⚠️ L'alias `assigned` e la forma di `fieldValues` sono nomi scelti dall'implementatore: il Task 5 li deve usare così.
- ⚠️ Fuori dal task, preesistente: `spikes/gh-p4/ghguard.py:43` ha un login vero come letterale (`OWNER`), e i campioni lo raggiungono per riferimento. Il diff non lo scrive; lo segnalo solo perché il dispatch chiede di guardare i login.

## Punti di forza

- `SetOptions` e `LinkRepo` riusano i gestori della sonda invece di copiarli: il finto non può divergere tra il documento visto e quello del prodotto.
- `test_fakegh_set_options_without_ids_loses_values` controlla tutte e tre le cose di S2 (nessun errore, valore perso, id nuovi) e in più il rifiuto di un `id` estraneo.
- `test_probe_queries_still_import` prova anche il caso negativo (un nome in comune solleva davvero).
- `test_fakegh_add_item_private_without_repo` copre le tre letture di D2 in un test solo, con il messaggio di S6 confrontato per intero.
- `Title` in testa a `fieldValues` costringe il lettore a cercare per nome di campo: è la direzione giusta (più severo).

## Rilievi

### Critical

Nessuno.

### Important

**I1. `fieldValues` di `fakegh` è più gentile di GitHub vero per le schede che sono issue** (`tests/fakegh.py`, `_field_values`, righe `+474-499` del diff).

- Cosa: il finto mette un nodo vuoto `{}` solo per un valore di tipo data o iterazione. I campi di tollgate sono solo testo, numero e scelta singola (decisioni 6 e 9), quindi nei test di tollgate **non esce mai un nodo vuoto**.
- Perché conta: su GitHub vero `fieldValues` di una scheda-issue porta anche i valori dei campi incorporati che il documento non chiede (il repository sempre, poi assegnatari, etichette, milestone quando ci sono). Per le regole di GraphQL quei nodi arrivano come `{}`, senza `field`. La scheda della bacheca di progetto è l'issue vera (decisione 9) e dalla parte 2 è anche assegnata. Un lettore del Task 5 che scrive `v["field"]["name"]` passa tutti i test e si rompe alla prima scheda vera. Il fatto viene dalla pagina ufficiale, non dalla sonda: va scritto «mai visto da GitHub vero», ma il finto deve stare dal lato severo.
- Come correggere: in `_field_values`, per un elemento che è un'issue o una PR aggiungere sempre un `{}` (il valore del repository) e un altro quando la riga ha `assignees`; in `test_fakegh_board_items_pages` asserire che tra i nodi dell'issue c'è almeno un `{}` e che la bozza non ne ha. Commento accanto: «supposto dalla pagina ufficiale, mai visto».

### Minor

- **M1.** `RepoCard`, conteggio `assigned` (`_g_repo_card`): il finto confronta il login senza maiuscole. Che `filterBy.assignee` non distingua le maiuscole è una supposizione in più, non scritta; basta dirlo nel commento.
- **M2.** `BoardItems` non applica `hides_private`: con `private` scritto vero e il solo `project`, il finto mostra il contenuto dell'issue, GitHub vero no. Con il token scelto dall'utente non capita e D2 chiede la regola solo per `AddItem` e `LinkRepo`; una riga nella docstring evita che qualcuno ci conti.
- **M3.** `number` in `fieldValues`: GitHub lo dà come `Float` (`2.0`), il finto ridà ciò che è stato scritto (`2`). Per un confronto numerico non cambia niente; cambia se il Task 5 lo confronta come testo. Una nota nel commento, o il finto che risponde `float`.
- **M4.** `default_branch_rollup` (`_g_checks`): la sonda ha visto solo il nullo (S17); la forma non nulla `{state: …}` e i suoi valori sono supposti e il commento non lo dice.
- **M5.** `SetOptions` su un campo che non è a scelta singola: `_g_update_status` fa `field["options"]` e il finto cade con un `KeyError` invece di un errore GraphQL. Preesistente, ma ora lo raggiunge un documento del prodotto. Cade rumorosamente, quindi non nasconde difetti.
- **M6.** Docstring di `_field_missing` (non toccata): dice che il `type` `NOT_FOUND` «lo conferma la sonda di C4b», ma il rapporto dice che quel `type` non è nelle sue fonti. Va allineata come le altre due del minore del Task 1.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** i documenti, i commenti e le regole di D1, D2 e D17 sono a posto e ben provati; resta un punto in cui `fakegh` è più gentile di GitHub (I1: mai un nodo vuoto in `fieldValues` per una scheda-issue), che lascerebbe passare un difetto del Task 5. La correzione è piccola: due righe nel finto e un'asserzione.
