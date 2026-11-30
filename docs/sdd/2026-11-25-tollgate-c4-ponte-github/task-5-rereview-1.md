# Task 5: ri-revisione del giro di correzione 1 (`3200279..edf71ad`)

Ri-revisore in sola lettura. Letti: regole, `task-5-review.md`, `task-5-fix-1.md`, «Fix round 1» del report, il pacchetto del diff (una volta). Il report nomina i test della correzione e ne dà l'esito (RED 6 fallimenti, GREEN 217 test, suite 4686 + 4686, `exit 0`); la suite non è stata rilanciata.

Controlli miei, tutti su una copia `git archive edf71ad` in una cartella temporanea mia (repo a sé, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, nessun `gh` vero, nessuna rete, niente in `W/sonda-c4/`), cancellata alla fine:
- `tests.test_fakegh.OperationKeyTest`, `PageTest`, `FaultTest`, `tests.test_ghcli.FakeGhFlakyTest`, `tests.test_c4_probe.ControllaTest`: 21 test, OK.
- `python3 -B spikes/c4/probe.py controlla <cartella mia>`: uscita 0.
- Sette sonde mie su `fakegh` passate da `ghcli` (sotto, a ogni punto): tutte con l'esito atteso.

### Verdetti sui rilievi

**I-1. In GraphQL il 500 dopo la scrittura (e il limite, e `api_flaky`) non si può puntare su una mutazione.** INDIRIZZATO.
- Codice: `tests/fakegh.py:152-166` (`_fault_keys`: prima `"POST graphql <Operazione>"`, col nome letto dal file `--input`, poi `"<METODO> <percorso>"`), `:169-172` (`_fault`), `:1482-1495` (i tre guasti guardano le chiavi in quell'ordine; `_after_write_500` consuma la chiave trovata).
- Test: `tests/test_fakegh.py:430` (`CreateProject`, `AddDraft`, `CreateField`: `FindProject` e `FieldByName` riescono, la mutazione è nei dati, `transient` senza stato, contatore a 0, la successiva riesce), `:452` (limite e `api_flaky` per operazione; la chiave specifica vince, la generica resta).
- Provato da me: con `api_500_after: {"POST graphql CreateProject": 1}` `FindProject` e `Viewer` riescono e il contatore resta 1; `CreateProject` risponde `transient` senza stato **e il Project è nei dati**; `FindProject` dopo lo trova; la seconda `CreateProject` riesce (una volta sola: due Project con lo stesso titolo, il doppione si vede); una REST `POST …/issues` non è toccata. Una mutazione rifiutata (`ownerId` sbagliato) resta `rejected` e non consuma il guasto.
- La chiave generica resta: `{"POST graphql": 1}` colpisce la prima chiamata (`FindProject`), come prima; lo stesso per `api_rate_limit` e `api_flaky` con `"POST graphql"`, e per `api_flaky` col solo percorso `"graphql"`.
- Il limite per operazione lascia passare le altre: con il limite su `CreateField`, `Viewer`, `FindProject`, `AddDraft`, `FieldByName` e la REST riescono; `CreateField` è `rate_limit` e il campo non è nei dati.
- `api_flaky` per operazione resta prima della scrittura: niente applicato; con `api_flaky` e `api_500_after` sulla stessa operazione viene prima `api_flaky` (contatore del 500 intatto), poi il 500 con la scrittura applicata.

**M-1. «30 senza `per_page`» senza test.** INDIRIZZATO. `tests/test_fakegh.py:487-507` (`PageTest.test_page_rules`, `_page` importato: 30, pagina 2 da 30, 100 con 500, oltre la fine vuota, 100 esatti → `[100, 0]`). Verde subito, come dichiarato: il codice c'era.

**M-2. `-XPOST` attaccato non riconosciuto.** INDIRIZZATO. `tests/fakegh.py:146-149`; test `tests/test_fakegh.py:469`.

**M-3. Il commento sui cursori promette più del codice.** INDIRIZZATO (scelto il commento). `tests/fakegh.py:501-502`: dice che il finto non ricorda i cursori e che uno nella sua forma vale per ogni lista.

**M-4. 404 di una scrittura in un repo pubblico non etichettato.** INDIRIZZATO. `tests/fakegh.py:1257-1259` («supposta (non vista)»).

**M-5. Voce di `api_rate_limit` che `classify` chiama `transient`.** INDIRIZZATO. `tests/fakegh.py:89-91`.

**M-6. Un solo `viewer` per i due client.** INDIRIZZATO. `tests/fakegh.py:458-462` (`_viewer(data, auth)`), usi `:608`, `:628`, `:713`, `:993`, `:1130`, `:1152`; docstring `:94-95`; test `tests/test_fakegh.py:474`. Senza il dato: `Viewer` identico per i due client e nessuna chiave nuova nei dati (provato).

**M-7. `api --paginate … pulls` esce prima dei guasti.** INDIRIZZATO. `tests/fakegh.py:83`.

**M-8. `api_rate_limit` non si consuma, `api_500_after` sì.** INDIRIZZATO. `tests/fakegh.py:89` («non si consuma, vale finché sta nei dati») e `:91-92` («un contatore»).

### Danni nuovi nel diff della correzione

Nessuno Critical o Important. I quattro rischi nominati nel dispatch:
- Comportamento esistente cambiato per i test che già usano `fakegh`: no. Le chiavi `api_flaky` in uso (`tests/test_ghcli.py:298`, `tests/test_gate_guard.py:309-622`, `tests/test_fakegh.py:135,217`) sono percorsi REST, con o senza metodo: stesse chiavi di prima, e il solo percorso resta accettato (`fakegh.py:1484`).
- `board_viewer` assente: `_viewer` torna il ramo di prima (`fakegh.py:460`); `_rest_issue` (`:983`) non è toccato.
- Chiave per operazione confusa con un percorso REST: no. Si costruisce solo se il percorso è `graphql` (`fakegh.py:157`), e un percorso REST non ha spazi.
- `probe.py controlla`: uscita 0.

Minor (non bloccano):
- **N-1.** `tests/fakegh.py:169-172` contro `:1484`: precedenza non uniforme. Per `api_500_after` e `api_rate_limit` la chiave per operazione **presente** nasconde la generica anche quando il contatore è a 0 (provato: `{"POST graphql": 1, "POST graphql CreateProject": 1}` → dopo il primo 500 la seconda `CreateProject` riesce e il generico resta 1); per `api_flaky` una lista per operazione esaurita lascia passare alla generica. La docstring dice solo «guardata per prima». Da dire in una riga, e da ricordare nel Task 6: non mescolare chiave generica e chiave per operazione nello stesso test.
- **N-2.** `tests/fakegh.py:155`: per `api_flaky` su `graphql` senza `--method` la chiave col metodo era `"GET graphql"`, ora è `"POST graphql"`. Nessun test la usava (cercato in tutto il repo) e `ghcli` passa sempre `--method`: è la forma giusta, ma è un cambio non dichiarato nel report.
- **N-3.** `tests/test_fakegh.py:474`: la parte REST di `board_viewer` (autore di issue e commenti, assegnabile di base del client `board`) è dichiarata nel report ma provata solo dal lato dell'agente. Provato da me con `board_scopes: "project, repo"`: l'issue del client `board` ha `user.login` di `board_viewer`. Manca nella docstring (`fakegh.py:94-95` parla solo del `Viewer`).

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Per il Task 6 (aggiorna la nota della revisione): il 500 su una creazione GraphQL si punta con `api_500_after: {"POST graphql <Operazione>": 1}`; la chiave generica colpisce ancora la prima chiamata, di solito la lettura.
