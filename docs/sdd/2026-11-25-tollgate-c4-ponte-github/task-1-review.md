# Task 1 — revisione (commit 85e54b3, base b8ff62a)

Revisore in sola lettura. Letti: regole, brief, report, pacchetto di revisione (una volta), decisioni 7, 8, 9, vincoli globali, Review Focus 1 e 7. Nessun test lanciato (nessun dubbio che la lettura non chiudesse); nessun comando nel worktree vivo oltre a `git show`/`git grep`/`git ls-tree` sul commit.

Controlli mirati fuori dal diff (rischio → controllo):
- Messaggio d'errore non redatto fuori da `_failed` (decisione 7) → `git show 85e54b3:bin/tollgate_core/ghcli.py | grep stderr` e `git grep` di `.stderr` e dei chiamanti di `run` in `bin/`. In `ghcli` ogni uso di `r.stderr` che finisce in un messaggio o in `ApiResult` passa da `redact` (righe 189, 301, 310). Resta `bin/tollgate_flow/gh.py:28` (vedi ⚠️).
- `envgh.py` eseguibile e nessun `__pycache__` → `git ls-tree`: 100755 come `fakegh.py`; 0 voci `__pycache__`.
- `state.root` esiste → `paths.py:24`.

## Aderenza

- ✅ `Secret` (`__slots__`, `reveal`, `repr`/`str` = `Secret(***)`), `ghcli.py:78-91`.
- ✅ `TOKEN_ENV_DROP` identico alla decisione 7 (`ghcli.py:51-52`); con `token` `run` lo toglie e mette `GH_TOKEN` (`:133-137`); senza `token` l'ambiente è quello di prima.
- ✅ `call`: una sola prova (chiama `run`, non `_run_retrying`), `--include` sempre, `cwd = state.root`, non solleva per HTTP, `gh` assente, non eseguibile o timeout (`:366-392`). D8: `api` in testa, `--hostname github.com` subito dopo `api` solo con il token, intestazioni in minuscolo.
- ✅ `classify` nell'ordine della decisione 8 (riuscita, limite, autorizzazione, lista chiusa, resto `transient`), `:327-348`. Tutte le righe della tabella del brief sono nel test, compresa quella «non `auth`».
- ✅ `retry_after_s`: `retry-after`, poi reset solo con `remaining` 0, poi 60, mai sotto 60 (`:351-363`); robusto a valori non numerici, `nan`, `inf`.
- ✅ `graphql` e `rest`: corpo solo in `--input`, file 0600 (`mkstemp`) in cartella 0700, cancellato nel `finally`; ordine degli argomenti come nella decisione 9; `rest` con `GET` senza `--method` (D8).
- ✅ `redact` in `_failed` e, per D14, su `ApiResult.stderr` nei due rami, con test (`test_api_stderr_is_redacted`). `bin/tollgate_flow/gh.py` non toccato.
- ✅ Costanti e `Reply` come da interfaccia; `REJECTED_GRAPHQL_TYPES` vuoto.
- ✅ Funzioni esistenti invariate: `_split_include` ricostruito su `_split_response` con lo stesso esito (stesso calcolo del corpo); `_failed` uguale salvo `redact`; messaggio di timeout con il `timeout` dato (con il default resta «60 s»).
- ✅ Strati: solo `tempfile` e `pathlib` in più; niente `sqlite3`, niente stato, niente moduli nuovi.
- ✅ `tests/envgh.py`: 100755, `sys.dont_write_bytecode = True` in testa (D4), registra solo i nomi delle variabili e per `GH_TOKEN` solo `absent`/`match`/`other`. D18 non si applica (nessun messaggio con un comando).
- ✅ Regole dei segreti nei test: forme costruite a pezzi, nessuna asserzione che stampi ambiente o valore (`assertFalse(... in ...)` con messaggio fisso), `mock.patch.dict` ripristina `os.environ` anche dopo i `pop`.
- ✅ Evidenza: 4539 test verdi su 3.11 e 3.13, `exit 0`, nessun avviso nuovo (dal report; non rilanciata).
- ⚠️ In più, non richiesto ma coerente: `call` solleva `ValueError` senza `api` in testa e aggiunge `--include` se manca; `rest("GET", body=…)` solleva `ValueError`; `call` prende anche `OSError`; corpo non JSON con esito riuscito → `transient`. Li considero accettabili (chiudono casi che la decisione 8 vuole `transient` o che cambierebbero una GET in POST).
- ⚠️ Scostamento da confermare al controller: `redact` restringe «ogni forma» con un minimo di 16 caratteri e un confine a sinistra (rilievo Minor 1).
- ⚠️ Decisione 7 («anche per le chiamate dell'agente»): `bin/tollgate_flow/gh.py:28` costruisce un messaggio dallo stderr grezzo di `_run` senza `redact`. D14 vieta di toccare quel file in questo task, quindi non è un difetto del Task 1; resta un punto aperto per il controller (un task successivo o la revisione finale).
- ⚠️ Non verificabile dal diff: che `gh` 2.46 accetti `--hostname` prima degli altri flag e il corpo GraphQL con `--input` (lo dice la sonda, S20).

## Punti di forza

- Il token entra solo nell'`env` del figlio: nessun percorso lo porta in `argv`, in un messaggio o in `Reply`. `TimeoutExpired` e `GhError` citano solo `args[:2]`.
- `classify` è una funzione pura, leggibile, con la lista chiusa dei rifiuti; `_error_types` regge forme sconosciute (`type` non testo, elementi non dizionario) senza sollevare.
- Un solo parser dell'uscita `--include` (`_split_response`), senza duplicare logica e senza cambiare `_split_include`.
- `envgh` è minimo e non può registrare valori; il caso base `EnvGhCase` toglie dall'ambiente del test le variabili vere prima di lanciare il finto.
- I test coprono ciò che può andare storto del brief uno per uno, più casi utili (file rimosso anche col timeout, `gh` non eseguibile, `TOLLGATE_GH_RETRY_DELAYS` impostato con una sola chiamata nel registro, modo 0600 visto dal figlio).
- Il report dichiara gli scostamenti e i due rinforzi senza RED separato: affermazioni verificate sul diff, corrispondono.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. `bin/tollgate_core/ghcli.py:59` — il confine a sinistra `(?<![A-Za-z0-9_])` di `_TOKEN_SHAPE` lascia passare una forma di token attaccata a una lettera o a una cifra: dopo una sequenza scritta come testo (`\n` o `\t` letterali in un testo tra virgolette di Go o JSON, `%20`, `%3D`) il token non diventa `[token]`. La decisione 7 dice «ogni forma» e accetta per iscritto il costo opposto (una parola lunga illeggibile). Il minimo di 16 caratteri va bene (i token veri ne hanno 36 o più); il confine a sinistra invece toglie protezione senza un guadagno reale. Correzione: togliere il lookbehind e aggiungere a `test_redact_secret_and_token_shapes` un caso con la forma preceduta da `%20` e da `n`. Decide il controller (scostamento dichiarato solo in parte nel report: cita il confine ma non il suo effetto).
2. `ghcli.py:371` — `args[:1] != ["api"]` è vero per una tupla (`("api",) != ["api"]`): `call(state, ("api", "user"))` solleva `ValueError` con un messaggio fuorviante, mentre `run` accetta tuple. Correzione: `args = list(args)` in testa a `call`.
3. `ghcli.py:337` — `(errors and exhausted)` non guarda lo stato: la decisione dice «200 con `errors` e `x-ratelimit-remaining: 0`». Un 422 REST di validazione (il cui corpo ha `errors`) arrivato con l'ultima richiesta della finestra diventa `rate_limit` invece di `rejected`. Effetto: un blocco fino al reset e poi il rifiuto, quindi nessuna perdita; ma è fuori dal testo. Correzione: limitare a `status is not None and status < 400`, o lasciare e scriverlo nel docstring.
4. `ghcli.py:387` — `Reply.errors` si prende da qualunque corpo con la chiave `errors`, anche REST (dubbio 3 del report). Una risposta REST riuscita con un campo `errors` a lista darebbe `transient` su un successo. Nessun endpoint di C4a ha quella forma; va tenuto presente nel Task 5/6 (o limitato a `graphql`).
5. `ghcli.py:133-137` — un `Secret("")` mette `GH_TOKEN` vuoto: `gh` lo tratta come assente (da verificare su `gh` vero) e userebbe le credenziali salvate dell'agente al posto del token delle bacheche. `board token set` rifiuta il vuoto, ma un file svuotato a mano no. Rafforzamento: `run` (o `Secret`) rifiuta un valore vuoto con `ValueError`; in alternativa lo garantisce `boardtoken.read` nel Task 2.
6. `ghcli.py:402` — `os.chmod(tmpdir, 0o700)` segue un link simbolico e `parents=True` crea le cartelle madri con i permessi di default. `tmpdir` è `<stato>/tmp`, sotto una cartella dell'utente, quindi il rischio è basso; un `lstat` prima (rifiuto se è un link) lo chiuderebbe.
7. `ghcli.py:376-379` — `call` promette di non sollevare, ma un'uscita di `gh` non UTF-8 dà `UnicodeDecodeError` da `subprocess.run(text=True)` (comportamento ereditato da `run`). Raro con l'API di GitHub; lo svuotatore (Task 9) registra comunque gli errori inattesi. Si può aggiungere `ValueError` all'`except` o lasciarlo scritto.
8. `ghcli.py:374` — `--include` si riconosce solo nella forma lunga: con `-i` verrebbe aggiunto due volte. Solo uso interno; basta una riga nel docstring.
9. `tests/test_ghcli.py:522` — `test_retry_after_min_60` non ha il caso `retry-after` sopra 60 (per esempio `120` → 120): il ramo `retry-after` è provato solo sotto il minimo.
10. `tests/test_ghcli.py:544` e `test_input_file_removed_on_failure` — `timeout=0.5` con un finto che dorme 5 s: regge anche sotto carico (l'esito non dipende dall'avvio del figlio), ma non c'è un'asserzione che il figlio sia stato davvero avviato; va bene così, lo segnalo solo perché il registro non si controlla.
11. `ghcli.py:360` — `time.time()` diretto in `_retry_after`: il test usa una tolleranza (295-300). Va bene; un `now` iniettabile lo renderebbe esatto, ma non serve ora.

## Valutazione

**Aderenza ai requisiti:** ✅ (con i ⚠️ sopra: scostamento di `redact` da confermare, `flow/gh.py:28` fuori dal task per D14).

**Qualità del task:** Approvato

**Motivo:** l'implementazione rispetta le decisioni 7, 8, 9 e D8, D14, D4; il token non può uscire dall'ambiente del figlio, le funzioni esistenti non cambiano comportamento e i test provano il comportamento reale con un finto che non registra valori. Restano solo rilievi minori; il primo (confine a sinistra in `redact`) conviene correggerlo subito perché costa una riga.
