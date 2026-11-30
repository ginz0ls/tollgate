# Task 5: revisione (`86d02ec..3200279`)

Revisore in sola lettura. Letti: regole, brief con le decisioni del controller, rapporto della sonda (`git show 3200279:docs/verifiche/2026-11-25-c4-sonda.md`), report, pacchetto del diff per intero, decisioni 8, 9, 15, 25, `scritture.md`, `review-focus.md`, `global-constraints.md`.

Controlli fuori dal diff (ognuno per un rischio nominato), tutti su una copia `git archive 3200279` in una cartella temporanea mia, con `HOME` e stato temporanei, `python3 -B`, cancellata alla fine (nessun `gh` vero, nessuna rete, niente in `W/sonda-c4/`):
- `tests.test_fakegh` + `tests.test_ghcli`: 72 test, OK. `tests.test_c4_probe.FieldAbsentTest`: 2, OK. `tests.test_c4_probe.ControllaTest` (la prova a secco della sonda): 7, OK, quindi `controlla` resta a uscita 0.
- Rischio «`Secret("")` rompe un chiamante»: l'unico costruttore in `bin/` fuori da `ghcli` è `boardtoken.py:154`, dopo `check_value(value)`, che scarta già il vuoto. Nessun chiamante rotto.
- Rischio «il 500 dopo la scrittura non colpisce la creazione»: nove sonde mie su `fakegh` (sotto, I-1 e «Aderenza»).
- Rischio «bordi delle pagine»: 100 esatti, oltre la fine, cursori.
- Rischio «rumore nella suite»: la riga `guard: la PR è avanzata…` di `suite-task-5.log` c'è identica (2 volte) in `suite-baseline.log`: non è di questo task. `exit 0`, 4681 + 4681, nessun «unclosed».

### Aderenza

- ✅ **500 dopo la scrittura, applicato prima di rispondere.** `tests/fakegh.py:1274-1291`: esegue `_answer` con lo stdout catturato, salva, poi esce 1 senza stdout con `unexpected end of JSON input`. Provato da me su ogni creazione che il Task 6 protegge: Project (test del task), campo (`CreateField`), bozza (`AddDraft`), elemento (`AddItem`), issue, commento, sotto-issue, dipendenza, assegnazione: tutte applicate nei dati, tutte `transient` senza stato. ❗ Ma in GraphQL il guasto non si può puntare sulla mutazione: vedi I-1.
- ✅ **`api_flaky` resta prima della scrittura**, i guasti nuovi dopo (`fakegh.py:1448-1462`; `test_500_after_comes_after_api_flaky`). Il corpo di `main` spostato in `_answer` è lo stesso di prima, riga per riga, con `_method` al posto di `_flag(…, "--method")`.
- ✅ **Valori «visti» col numero del fatto e uguali al rapporto.** S11 e S12 parola per parola (`fakegh.py:147-150`, confrontati col rapporto); S7/S9 «Could not resolve to DraftIssue node with the global id of '<ID>'.» con `NOT_FOUND`; S1 «Could not resolve to a Unions::ProjectV2FieldConfiguration with the name <nome>» (senza punto né apici, come nel rapporto); S5 parziale, senza maiuscole, subito; S6 stesso id; S9 due schede e `creator`; S13 201 col login; S16 PR escluse e costo 1; S22 `list_lag` (vero = una lettura; provato anche con 2: `[0, 0, 1]`).
- ✅ **Forme non viste dichiarate.** Nel codice e nella tabella del report: `type`/`path`/campo nullo di S1, messaggio di `node(id:)`, scope (`INSUFFICIENT_SCOPES`, pagine), limiti, rete assente, variabili, titolo vuoto, stderr di gh per un errore a 200. Una sola non etichettata: M-4.
- ✅ **`classify` con `NOT_FOUND`.** Tutti `NOT_FOUND` → `rejected`; misto con un errore senza `type` → `transient`; misto con `INSUFFICIENT_SCOPES` → `auth` (`test_classify_table`). Un errore parziale con `data` non nullo e soli `NOT_FOUND` (la forma di S7: prima mutazione applicata, seconda no) è `rejected`: giusto per i documenti di C4a, che hanno una mutazione sola; da ricordare in C4b.
- ✅ **Campo assente di `FieldByName` riconoscibile da chi chiama.** `classify` lo dà `rejected` (col `type` supposto), ma `Reply` porta ciò che serve per distinguerlo: campo assente = `data.node` presente con `field` nullo, `path` `["node","field"]`, messaggio «…with the name <nome>»; Project inesistente = `data.node` nullo, `path` `["node"]`, messaggio «…global id of…» (verificato). Vedi «Per il Task 6».
- ✅ **Le cinque correzioni di `ghcli`, ognuna col suo test:** confine a sinistra (`ghcli.py:60`, `test_redact_has_no_left_boundary`, col minimo di 16 tenuto); `args = list(args)` (`test_call_accepts_a_tuple`); `errors` + `remaining` 0 solo sotto 400 (`test_classify_table`, 422 e 404); `retry-after: 120` → 120; `Secret("")` → `ValueError` (`test_empty_secret_is_refused`).
- ✅ **Pagine.** REST: 100 esatti → `[100, 0, 0]`; 101 → `[100, 1, 0]`; `per_page` oltre 100 tagliato a 100. GraphQL: 100 esatti → `hasNextPage` falso con `endCursor`; 101 → due pagine; oltre la fine e lista vuota → nessun nodo, `endCursor` nullo.
- ✅ **`probe.py` (S1).** `_field_absent` non aggiunge chiamate né variabili: stessa `FieldByName` di prima, letta in un altro modo; ogni altro errore resta `StepFailed` (`FieldAbsentTest`).
- ✅ **Allineamenti del Task 3:** 404 REST senza `repo`, variabile obbligatoria mancante → `errors` senza `data`, titolo vuoto → 422, `issues_recent` decrescente con tutti gli stati.
- ✅ **Igiene.** Nei sei file: 0 righe col nome utente o l'host, 0 forme di token lunghe (le forme sono costruite a pezzi), nessun id di nodo vero, nessun `__pycache__` tracciato.
- ✅ **Scostamenti dichiarati, accettabili:** un file solo; il 404 guarda gli scope (con `board_scopes: "project"` di base `test_ops_use_declared_client` può fallire, e nel verso opposto l'agente senza `project` dà `auth`); `graphql_errors` non esegue; il 500 su una scrittura rifiutata resta il rifiuto.
- ❌ **Due asserzioni tolte in GREEN:** il requisito «30 per pagina senza `per_page`» non è perso nel codice (`_page`, provato: 30) ma resta senza test: M-1.
- ⚠️ **Non verificabile dal diff né dal rapporto:** la forma vera di gh 2.46 per un 500 a corpo vuoto con `--include` (qui: nessuno stdout, come chiede il brief; con o senza riga di stato la classe è comunque `transient`); lo stderr vero di un errore GraphQL a 200 (S15 non visto); il `type` di S1.

### Punti di forza

- Ogni forma d'errore passa da `ghcli.call` con un processo vero di `fakegh` (`test_classify_matches_fakegh_forms`, 18 casi): il legame tra finto e `classify` è provato, non dichiarato.
- `test_fakegh_500_after_write_applies` mostra anche il doppione alla ripetizione: il finto non è gentile su quel punto.
- La distinzione tra visto e supposto è scritta accanto a ogni valore, e la sezione «Dove `fakegh` resta più gentile» del report è onesta e utile.
- `_field_absent` è stretto: riconosce solo il messaggio col nome chiesto e ferma il passo per tutto il resto.
- Il 500 su una risposta d'errore non consuma il guasto: scelta giusta e provata.

### Rilievi

#### Critical

Nessuno.

#### Important

**I-1. In GraphQL il 500 dopo la scrittura (e il limite) non si può puntare su una mutazione: lo consuma la lettura che la precede.** `tests/fakegh.py:1457` (chiave), `:1274` (`_after_write_500`).
- Cosa: la chiave di ogni GraphQL è `"POST graphql"`. Con `api_500_after: {"POST graphql": 1}` la prima chiamata GraphQL riuscita, qualunque sia, prende il 500. Provato: `FindProject` → `transient`, contatore a 0; la `CreateProject` che segue riesce.
- Perché conta: ogni operazione del Task 6 legge prima di creare (decisione 15). `test_project_after_500_does_not_duplicate`, `test_field_…` e `test_draft_…` (Review Focus 3), scritti nel modo ovvio, vedrebbero il 500 sulla lettura e mai sulla creazione: passerebbero anche con un controllo sbagliato (per esempio un confronto del titolo che non trova il Project appena creato). È proprio il «`fakegh` più gentile di GitHub» che il task deve evitare. In REST il problema non c'è (metodo e percorso distinguono lettura e scrittura). Lo stesso limite vale per `api_rate_limit` e `api_flaky`.
- Etichetta: in parte **imposto dal piano** (la forma `"<METODO> <percorso>"` della chiave).
- Come correggere: accettare anche la chiave col nome dell'operazione, più specifica e guardata per prima, per esempio `"POST graphql CreateProject"`, per `api_500_after`, `api_rate_limit` e `api_flaky`; la chiave `"POST graphql"` resta. Un test: guasto su `POST graphql CreateProject` → `FindProject` riesce, `CreateProject` è applicata e risponde 500. Poche righe.

#### Minor

- **M-1.** `tests/fakegh.py:971`, `tests/test_fakegh.py:395`: il «30 se manca `per_page`» non ha un test, e dai modelli di `ghqueries.REST` non si raggiunge (hanno tutti `per_page=100`). Basta un test diretto di `fakegh._page` importato (30 senza, 100 con 500, pagina oltre la fine).
- **M-2.** `tests/fakegh.py:140`: `-XPOST` attaccato non è riconosciuto (esce «chiamata non prevista»); `-X POST` e `--method=POST` sì. `ghcli` usa `--method`, quindi oggi non pesa.
- **M-3.** `tests/fakegh.py:468`: il commento promette che un cursore non dato dal finto esce con 1, ma `cursore-7` è accettato (93 nodi), e un cursore di `FindProject` vale per `ProjectItems`. Correggere il commento o ricordare i cursori dati.
- **M-4.** `tests/fakegh.py:1224-1225`: il 404 per una scrittura in un repo pubblico senza `repo` non è stato visto e non è etichettato «supposto».
- **M-5.** `tests/fakegh.py:1253`: una voce di `api_rate_limit` senza `retry_after`, `remaining` o un `message` che nomini il limite secondario dà una risposta che `classify` chiama `transient` (403 nudo; GraphQL a 200 senza `remaining`). Dirlo nella docstring. Il limite GraphQL non ha `type` (dichiarato supposto).
- **M-6.** `tests/fakegh.py:428`: un solo `viewer` per i due client. Un'operazione che confronta l'autore col `viewer` del client sbagliato non si vede. Non è nell'elenco del report; un dato facoltativo `board_viewer` lo chiuderebbe.
- **M-7.** `tests/fakegh.py:1432`: `api --paginate pulls` (forma del gate) esce prima dei guasti; la docstring dice «per ogni `gh api`».
- **M-8.** `api_rate_limit` non si consuma (vale finché sta nei dati) mentre `api_500_after` è un contatore: la docstring lo dice solo per il secondo.

### Per il Task 6

- **500 su una mutazione GraphQL:** finché I-1 non è corretto, `"POST graphql": 1` colpisce la prima chiamata GraphQL (di solito una lettura). Per provare «creato, poi 500» serve la chiave per operazione (dopo la correzione) oppure la mutazione lanciata a mano col guasto e poi l'operazione.
- **Campo assente (`find_or_create_field`):** `error_class` è `rejected`, non `None`. Va riconosciuto **prima** del ramo generico degli errori, dal messaggio («Could not resolve to a … with the name <nome>») e da `data.node.field` nullo con `node` presente; mai dal `type` né dalla classe (su GitHub vero il `type` potrebbe mancare e la classe diventare `transient`). Un Project inesistente ha `data.node` nullo e resta un errore. La variante senza `type` si prova con `graphql_errors: {"FieldByName": [{"message": …}]}` (lì `data` è nullo).
- **`UpdateDraft`** vuole l'id del `DraftIssue` (`projectItem.content.id`); con l'id dell'elemento risponde `NOT_FOUND` → `rejected`.
- **REST con il token delle bacheche:** 404 → `rejected` con `board_scopes: "project"` (il valore di base). Non mettere `repo` in `board_scopes` nei dati di `test_ops_use_declared_client`.
- **`issues_recent`:** contiene anche le PR e le issue chiuse; con `list_lag` (vero o un numero di letture) l'issue appena creata non compare, mentre `issue_get` la vede subito. `list_lag` più `api_500_after` su `POST …/issues` danno il doppione di S22: è il test del limite.
- **Liste:** REST 100 per pagina, quindi con 100 esatti serve la seconda lettura (vuota); GraphQL con `hasNextPage` vero a 101.
- **Limiti:** `api_rate_limit` resta attivo finché non lo togli dai dati; serve `retry_after`, `remaining: "0"` o un `message` col limite secondario perché sia `rate_limit`.
- **Variabile obbligatoria mancante o di tipo sbagliato:** `errors` senza `data`, `transient` (non `rejected`).
- **`assign_ignored`:** 201 senza il login: l'operazione deve guardare la lista, non lo stato.
- **`graphql_errors`** non esegue il documento; `network_down` e `sleep_s` valgono solo per `gh api`.
- Più gentile di GitHub, ancora: `AddItem` col solo `project` riesce sempre; un solo `viewer` per i due client; un commento appena scritto compare subito.

### Valutazione

**Qualità del task:** Da correggere

**Motivo:** il lavoro è accurato e fedele alla sonda, ma il guasto più importante del task (500 dopo la scrittura) in GraphQL non può colpire la creazione dentro un'operazione che legge prima, e i test del Task 6 su Project, campo e bozza risulterebbero verdi senza provare niente (I-1). La correzione è piccola; gli otto Minor possono seguirla o restare annotati.
