# Task 6: revisione di `ghops` (`edf71ad..3785e4e`)

Revisore in sola lettura. Letti: regole, brief con le decisioni del controller, `scritture.md`, il report, il pacchetto del diff (una volta, per intero), decisioni 8, 9, 12-17, vincoli, «Review Focus» 2 e 3, interfacce, «Per il Task 6» di `task-5-review.md` e `task-5-rereview-1.md`. La suite non è stata rilanciata (evidenza del report: 4721 + 4721 verdi, `exit 0`).

Codice fuori dal diff, un controllo per rischio:
- `git show 3785e4e:bin/tollgate_core/ghqueries.py`: rischio «una mutazione non riconosciuta come scrittura» (`_gql_reply` guarda `startswith("mutation")`) e «`CreateField` non restituisce le opzioni, quindi un `field_value` dello stesso svuotamento non trova l'opzione». Esito: tutti i documenti di scrittura cominciano con `mutation`; `CreateField` restituisce `options { id name }`.
- `git show 3785e4e:bin/tollgate_core/ghcli.py` (`Reply`, `classify`, `call`, `graphql`, `rest`): rischio «un'eccezione di `ghcli` che scavalca `CallFailed`» e «`errors` non lista». Esito: `call` non solleva per `gh` assente o timeout, `errors` è sempre una lista.
- Piano e decisioni 12 e 14, sull'uso di `CallFailed.status` nullo: vedi I-1.

Sonde mie (nove, su una copia `git archive 3785e4e` in una cartella temporanea mia resa repo, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, solo `fakegh`, nessuna rete; cartella cancellata alla fine). Gli esiti sono citati ai punti.

### Aderenza

- ✅ **Interfaccia** (`ghops.py:45-104`, `:545-561`): `Clients`, `CallFailed` (`error_class`, `client`, `status`, `retry_after_s`), `WRITE_GAP_S = 1.0`, `marker`, `Target` frozen con `ref_key`, `Op(run, client, repeat)`, `Viewer`, `Counts`, `OPS` con le dieci chiavi; `client` e `repeat` come D11 (`test_ops_cover_table`).
- ✅ **Ogni chiamata per nome da `ghqueries`, con il client di `CLIENT`** (`:130-193`): nessun documento né percorso scritto a mano; `Viewer` (`any`) vuole il client da chi chiama. `test_ops_use_only_ghqueries` confronta il documento intero; `test_ops_use_declared_client` gira con `board_scopes: "project"` e vede i due client.
- ✅ **Decisione 15, controllo prima di ogni creazione.** Tracciato per ogni `check_first` «creazione applicata, 500 a corpo vuoto, seconda esecuzione con `Clients` nuovo»: `project` (`FindProject` per intero, titolo esatto, `:280-281`), `field` (`FieldByName`, `:329-331`), `draft` (`ProjectItems` per intero, `:354-362`), `issue` (`issues_recent`, `:446-450`), `comment` (`comments_list` per intero, `:486-487`): il controllo trova ciò che c'è. I cinque test puntano il 500 sulla creazione con la chiave per operazione, verificano che il contatore sia a 0 (creazione applicata) e contano una sola cosa nei dati: senza il controllo sarebbero rossi.
- ✅ **S22** (`:436-440`, `test_issue_after_500_with_list_lag_is_the_declared_limit`): mostra il doppione con `list_lag` e la sua assenza a lista aggiornata; la docstring rimanda alla decisione 15 e alla prima attesa di 60 s.
- ✅ **Adozione solo dell'autore giusto** (`:358`, `:449`, `:487`): issue e commento col `viewer` dell'agente, bozza col `viewer` del client `board`. `test_marker_from_other_author_is_ignored` usa `board_viewer`: issue e commento scritti dal login delle bacheche sono ignorati, la bozza creata dal login dell'agente è ignorata dal client `board`. Una PR col marcatore non si adotta, un'issue chiusa sì.
- ✅ **S1** (`:296-316`): `_field_absent` è chiamato prima del ramo generico; riconosce dal messaggio col nome chiesto, con o senza `type`, qualunque sia la classe; `node` nullo resta errore anche col messaggio giusto (`rejected`); variante senza `type` da capo a fondo (`test_field_absent_without_type_creates_field`).
- ✅ **S9** (`:373`, test `:459`): `UpdateDraft` con l'id del `DraftIssue`. **S5** (`:281`, `test_project_title_match_is_exact`).
- ✅ **Liste per intero.** REST: `page` fino a una pagina corta; GraphQL: `$after` fino a `hasNextPage` falso. 101 nei due test del brief. 100 esatti provato da me: commenti → `Viewer, comments_list, comments_list, comment_create`; elementi → un solo `ProjectItems` (con 100 `hasNextPage` è falso), poi `AddDraft`.
- ✅ **Decisione 17** (`:145-158`): l'attesa vale per ogni mutazione GraphQL e ogni REST non `GET`, mai per le letture, con l'ora in `Clients.cache`. Provato da me con un solo `Clients`: nessuna attesa dopo le letture; 1,0 s tra `CreateProject` e un commento (altra operazione, altro client); 0,6 s dopo 0,4 s già passati; attesa anche dopo una scrittura fallita (502).
- ✅ **`set_assignee`** (`:420-431`): con `on` guarda la lista della risposta (201 senza login → `rejected`, client `agent`); con `off` non controlla la risposta (`DELETE` idempotente: coerente con la tabella).
- ✅ **Errori** (`:161-162`, `:176-193`): ogni `Reply.error_class` non nullo diventa `CallFailed` col client della chiamata, lo stato e `retry_after_s`. Il messaggio di `CallFailed` è `<nome del documento o del percorso>: <classe> (HTTP n)`: nessun testo di GitHub, nessun titolo, nessun percorso riempito, nessun token. Client `board` senza token → `auth`, `board`, senza chiamare `gh` (`:137-142`, test `:218`).
- ✅ **Testo non fidato solo in `--input`**: titoli, corpi, nomi di campo e di Project sono variabili o corpi JSON; nel percorso entrano solo proprietario, nome e numeri.
- ✅ **Strati**: importa solo `ghcli` e `ghqueries`; niente DB, niente `ghqueue`/`ghdrain`, nessuna chiave calcolata.
- ❌ **`CallFailed.status` nullo solo «senza stato HTTP»**: non rispettato in sette punti (I-1).
- ⚠️ **Scostamento 2** (`AddItem` dentro `field_value`): coerente con `repeat: safe`, non con la lettera della decisione 16 («trova gli id con le letture»). Giudizio sotto, M-1.
- ⚠️ **Non verificabile dal diff:** il corpo di una bozza come lo restituisce GitHub (dubbio 2); `comments_list`, `comment_create`, `issue_get`, `assignees_remove` mai visti dalla sonda (dubbio 3, già in `interfacce.md`); la forma del messaggio di S1 per un nome con spazi o punteggiatura.
- ⚠️ **Affermazione del report non esatta:** «100 esatti … coperti». Nessun test usa 100 elementi esatti (il comportamento è giusto, provato da me).

### Punti di forza

- `_field_absent` è stretto nel verso giusto: tutti i messaggi devono nominare il campo chiesto, e `node` nullo vince sul messaggio. Un falso «assente» porta a un rifiuto, mai a un doppione.
- Il `node_id` letto prima di creare il Project (`:505`, `:520`): un `gh` dell'agente rotto non lascia una bacheca creata a metà (`test_call_failed_names_client`).
- `_Answer.get`: una risposta riuscita con una forma inattesa è `transient` con lo stato, non un `KeyError`.
- L'ora dell'ultima scrittura si aggiorna nel `finally`: anche una scrittura fallita conta per l'attesa.
- I test del 500 verificano che la creazione sia avvenuta davvero prima della seconda esecuzione; le mutazioni del report (13 più una sopravvissuta poi chiusa) sono credibili alla lettura dei test.
- Il test dell'autore usa il client sbagliato come controprova (bozza dell'agente, issue del login delle bacheche).

### Rilievi

#### Critical

Nessuno.

#### Important

**I-1. `CallFailed` senza stato per fallimenti decisi dopo una risposta di GitHub: per le decisioni 12 e 14 lo stato nullo vuol dire «rete assente».** `ghops.py:385` (valore non valido, `rejected`), `:390` (opzione assente), `:402` e `:525` (manca la chiave della bozza, `rejected`), `:405` (bozza assente), `:411` (campo assente), `:233` e `:245` (troppe pagine), `:287` (`FindProject` forma inattesa).
- Cosa: provato da me, `field_value` con il campo assente dà `transient`, `board`, `status None`; lo stesso per l'opzione e la bozza assenti. GitHub però ha risposto (200).
- Perché conta: decisione 12, «un fallimento senza stato HTTP (`CallFailed.status` nullo) chiude lo svuotamento»; decisione 14, «sotto `force` un fallimento senza stato HTTP non conta il tentativo». Il caso canonico della decisione 13 (il campo che la voce `field` non ha ancora creato) verrebbe letto dal Task 9 come rete assente: lo svuotamento si chiude lì e le voci degli altri gruppi non partono; con `board sync` il tentativo non si conta, la voce non si abbandona mai e a ogni `board sync` (che ignora `next_at`) ferma di nuovo tutto. I due `rejected` senza stato hanno lo stesso effetto sotto `force`. Il test del brief (`test_ghops.py:413`, `:437`, `:457`) non guarda lo stato.
- Come correggere: le dipendenze mancanti portano lo stato della lettura che le ha stabilite (200: `_field` e `_own_draft` lo hanno o lo possono restituire), «troppe pagine» e la forma inattesa di `FindProject` quello dell'ultima risposta. Per i due rifiuti senza chiamata (`:385`, `:402`/`:525`) il controller sceglie: un attributo in più o la regola, nel Task 9, che lo stato nullo vale come rete assente solo per `transient`. Test: `status is not None` per campo, opzione e bozza assenti. Resta nullo, a ragione, solo il token assente (`auth`, nessuna chiamata).

#### Minor

- **M-1. Scostamento 2, `AddItem` dentro `field_value`: accettabile, da dichiarare, con un riordino.** `ghops.py:407-415`. Coerente con `safe` (S6) e con la decisione 16 nel punto che conta («una voce non dipende dall'esito di un'altra, salvo il campo»): cercare in `ProjectItems` farebbe dipendere `field_value` dalla voce `item`. Effetti: (a) un'issue tolta dalla bacheca a mano torna al primo valore impostato; (b) due scritture per voce, quindi almeno 1 s in più e la metà delle voci per svuotamento; (c) `AddItem` parte **prima** dei controlli: provato, con il campo assente l'issue è già nella bacheca e la scrittura si ripete a ogni tentativo (fino a 8), con un valore non valido due volte prima del rifiuto. Da fare: controllare valore, campo e opzione prima di `add_item`; tenere l'id dell'elemento in `cache` per `(project, issue)`; scrivere l'effetto (a) nella riga `set_field` della tabella e nella decisione 16 (Task 11). Se l'agente non legge il `node_id`: `CallFailed.client == "agent"` (provato: `auth`, `agent`, 401), come per `item`: giusto, ma il Task 9 deve saperlo.
- **M-2.** `ghops.py:225-233`: `hasNextPage` vero con `endCursor` nullo ripete la stessa pagina 100 volte prima di `transient` (provato: 100 chiamate). Trattarlo subito come forma inattesa. Nello stesso punto `_who(name, None)` solleverebbe `ValueError` per un nome `any`.
- **M-3.** `ghops.py:36`, `:305-307`: un campo il cui nome finisce con un punto non è riconosciuto assente (il punto finale facoltativo se lo mangia; provato: `transient`), quindi non si crea mai. Confrontare la coda del messaggio con `name` e con `name + "."`.
- **M-4.** `ghops.py:314-316`, `:323-331`: un campo esistente di un altro tipo, o senza le opzioni chieste, si adotta in silenzio (provato: `TEXT` restituito per una richiesta `SINGLE_SELECT`); poi l'opzione assente è `transient` (scostamento 4) e tiene la testa del suo gruppo per circa 2 giorni e 8 ore. Per C4a è accettabile (decisione 13, opzioni di C4b), ma va detto in «Cosa lascia pronto per C4b»; un tipo diverso da quello chiesto potrebbe già essere `rejected`.
- **M-5.** `ghops.py:532`, `:520-524`, `:496-541`: `on` diverso da `"yes"` toglie l'assegnazione (provato con `True`); un `target` sconosciuto è trattato come issue; un payload senza una chiave dà `KeyError`, non `CallFailed`. Il filtro (Task 8) li ferma prima; qui basterebbe un `rejected`.
- **M-6.** `ghops.py:384`, `:388`: `o.get` su un'opzione che non è un dizionario dà `AttributeError`; il controllo di `ref_key` è scritto due volte (`:401-402` e `:523-525`); `comment` e `create_issue` non controllano il tipo di `id` e `node_id` (`:457-459`, `:494`).
- **M-7. Copertura.** Nessun test per: attesa tra operazioni diverse dello stesso `Clients`, dopo una scrittura fallita, e nessuna attesa sulle letture (provato da me, giusto); 100 elementi esatti; `MAX_PAGES`; il ramo generico di un errore GraphQL con client `board` (c'è solo via `node` nullo); l'agente che fallisce dentro `field_value`. `test_titles_only_in_input_file` non mette un testo unico nel valore di `field_value` né nei nomi delle opzioni.
- **M-8.** Dubbio 2 (corpo della bozza normalizzato): l'effetto è piccolo, perché una voce `draft` con lo stesso payload resta `kept` e non riparte; un confronto senza spazi in fondo lo chiuderebbe. Da guardare nella sonda di C4b.

### Per il Task 9

- **Un solo `Clients` per svuotamento.** In `cache` stanno i `Viewer`, i Project per titolo, i campi, gli id delle issue e l'ora dell'ultima scrittura: un `Clients` per voce perde l'attesa di `WRITE_GAP_S` tra le voci.
- **Il blocco da `CallFailed.client`, mai da `Op.client`.** `item` e `field_value` su un'issue (operazioni `board`) possono fallire con `client == "agent"` (lettura del `node_id`).
- **`status`.** Finché I-1 non è corretto, campo, opzione e bozza assenti arrivano con `status` nullo: non trattarli come rete assente. `assignee` ignorata arriva `rejected` con `status` 201. Token delle bacheche nullo: `auth`, `board`, `status` nullo, nessuna chiamata.
- **Eccezioni che non sono `CallFailed`:** `KeyError`, `TypeError`, `AttributeError` per un payload malformato, `ValueError` da `ghcli`. Vanno prese, scritte in `board-errors.log` (tipo e messaggio redatto) e non devono fermare la coda in silenzio.
- **Messaggio di `CallFailed`:** solo nome del documento o del percorso, classe e stato. Nella coda va comunque solo la classe (decisione 7).
- **Chiavi.** `Target.key` è la chiave della voce e deve restare la stessa tra i tentativi e le sostituzioni: da lei nasce il marcatore di `draft`, `issue`, `comment`. Per `field_value` su una bozza `Target.ref_key` è la chiave della voce `draft` dello stesso Project; se non coincide la voce resta `transient` («bozza assente») fino all'abbandono; senza `ref_key` è `rejected`.
- **S22 e `force`.** Dopo un 500 su `issue` un secondo tentativo immediato può creare il doppione: l'attesa di 60 s lo copre in background, ma `board sync` ignora `next_at`. Da decidere lì (per esempio rispettare la prima attesa per le voci `issue` anche sotto `force`).
- **Tempo.** Un'operazione fa più chiamate (`field_value` su un'issue: fino a cinque, due scritture; `draft` e `comment`: una per ogni 100 elementi), ognuna col suo timeout: «restano più di `CALL_TIMEOUT_S`» non basta a restare nel budget.
- **Risultati** (solo numeri e id): `issue` → `{number, id, node_id}` (ciò che legge `ghqueue.result`); `project` → `{id, number}`; `draft` → `{id, draft_id}`; `field`, `item`, `field_value` → `{id}`; `assignee` → `{number, assigned}`; `sub_issue` → `{parent, child, id}`; `blocked_by` → `{issue, blocking, id}`; `comment` → `{id, node_id}`.
- **`field_value` su un'issue la aggiunge alla bacheca** se non c'è (M-1).

### Valutazione

**Qualità del task:** Da correggere

**Motivo:** il controllo prima delle creazioni, l'adozione per autore, S1 e l'attesa tra le scritture sono giusti e provati; ma sette fallimenti escono senza stato HTTP dopo una risposta di GitHub, e per le decisioni 12 e 14 lo svuotatore li leggerebbe come rete assente (I-1). La correzione è piccola e conviene farla prima del Task 9, insieme al riordino di M-1.
