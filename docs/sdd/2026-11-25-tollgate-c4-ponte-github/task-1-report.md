# Task 1 — report dell'implementatore

## Cosa ho implementato

`bin/tollgate_core/ghcli.py` (esteso, senza stato, senza import nuovi di tollgate; solo `tempfile` e `pathlib` della libreria standard):

- `Secret` (`__slots__ = ("_value",)`, `reveal()`, `repr` e `str` = `Secret(***)`).
- `TOKEN_ENV_DROP` come nella decisione 7; `TOKEN_HOST = "github.com"`; `REDACTED = "[token]"`.
- `run(state, repo, args, *, token=None, timeout=GH_TIMEOUT_S)`: senza `token` l'ambiente è quello di oggi; con `token` toglie `TOKEN_ENV_DROP` e mette `GH_TOKEN = token.reveal()` (solo nell'`env` del figlio). Il messaggio di timeout cita il `timeout` dato (con il default resta «timeout dopo 60 s»).
- `redact(text, secrets=())`: i valori dei segreti (dal più lungo, vuoti saltati) e ogni forma `gh[pousr]_…` / `github_pat_…` diventano `[token]`.
- `_failed` passa lo stderr da `redact`; `api` passa `redact` anche su `ApiResult.stderr`, nei due rami (D14). `bin/tollgate_flow/gh.py` non è toccato.
- `ERROR_CLASSES`, `REJECTED_STATUS`, `REJECTED_GRAPHQL_TYPES = frozenset()`, `AUTH_GRAPHQL_TYPES = frozenset({"INSUFFICIENT_SCOPES"})`, `RATE_LIMIT_MIN_S = 60`.
- `Reply` (frozen) con i sei campi dell'interfaccia.
- `classify(returncode, status, headers, stderr, errors)` nell'ordine della decisione 8: riuscita → limite → autorizzazione → rifiuto (lista chiusa) → `transient`.
- `call(state, args, *, token=None, timeout=GH_TIMEOUT_S) -> Reply`: argomenti con `api` in testa (altrimenti `ValueError`); con il token `--hostname github.com` subito dopo `api` (D8); `--include` sempre (aggiunto se manca); `cwd = state.root`; una sola prova (chiama `run`, non `_run_retrying`); un `GhError` o `OSError` di `run` (gh assente, non eseguibile, timeout) dà `Reply(None, {}, None, [], "transient", None)`. Le intestazioni hanno i nomi in minuscolo (D8). `errors` è la lista `errors` del corpo se c'è. `retry_after_s` solo per `rate_limit`.
- `graphql(state, query, variables, *, token=None, tmpdir, timeout)` e `rest(state, method, path, *, body=None, token=None, tmpdir, timeout)`: il corpo solo nel file `--input`, creato con `mkstemp` (0600) in `tmpdir` creata e forzata a 0700, cancellato nel `finally`. `rest` con `GET` non scrive `--method` (D8) e rifiuta un corpo (`ValueError`: con `--input` gh passerebbe a POST).
- Il parser dell'uscita `--include` ora è `_split_response` (stato, intestazioni, corpo); `_split_include` resta con la stessa firma e lo stesso esito, costruito sopra.

`tests/envgh.py` (nuovo, 100755, `sys.dont_write_bytecode = True` in testa, D4): finto `gh` che legge la risposta da `$TOLLGATE_ENVGH_SPEC` e registra per ogni chiamata `argv`, `cwd`, i soli **nomi** delle variabili d'ambiente, per `GH_TOKEN` solo `absent`/`match`/`other` rispetto a `PROVA-123`, una copia del file `--input` e i suoi permessi; dorme se il test lo chiede.

`tests/test_ghcli.py`: 19 test nuovi (classi `SecretTest`, `ChildEnvTest`, `RedactedMessagesTest`, `ClassifyTest`, `CallTest`, base `EnvGhCase`); i 29 esistenti invariati.

## Test del brief e dove sono

| Test del brief | Test |
|---|---|
| `test_secret_repr_hides_value` | `SecretTest` (anche `f"{s}"`, `repr([s])`, `%s`, niente `__dict__`) |
| `test_token_only_in_child_env` | `ChildEnvTest` (con `GH_TOKEN` e `GITHUB_TOKEN` = `altro` nell'ambiente) |
| `test_token_drops_gh_host_and_debug` | `ChildEnvTest` (e il valore esatto di `TOKEN_ENV_DROP`) |
| `test_token_call_pins_hostname` | `ChildEnvTest` (`call`, `graphql`, `rest`, con e senza token; `call` senza `api` → `ValueError`) |
| `test_no_token_keeps_environment` | `ChildEnvTest` |
| `test_redact_secret_and_token_shapes` | `SecretTest` (più `gho_`, `ghu_`, `ghs_`, `ghr_` e un messaggio normale invariato) |
| `test_failed_message_is_redacted` | `RedactedMessagesTest` (`run_json`, `run_json_lines`, `api` senza e con `include`) |
| D14 | `RedactedMessagesTest.test_api_stderr_is_redacted` |
| `test_classify_table` | `ClassifyTest` (tutte le righe del brief, più `(0, None, …)` → `transient` e un `type` non testo → `transient`; costanti) |
| `test_retry_after_min_60` | `CallTest` (attraverso `call`, intestazioni in maiuscolo come le stampa gh) |
| `test_call_single_attempt` | `CallTest` (anche con `TOLLGATE_GH_RETRY_DELAYS=0,0` impostato: una sola riga nel registro) |
| `test_call_timeout_is_transient` | `CallTest` |
| `test_graphql_uses_input_file` | `CallTest` (anche il file 0600 visto dal figlio) |
| `test_graphql_errors_parsed` | `CallTest` |
| `test_rest_body_in_input` | `CallTest` |
| aggiunti | `test_call_cwd_is_state_root_and_headers_lowercase` (D8), `test_rest_get_has_no_method` (D8), `test_call_without_gh_is_transient`, `test_input_file_removed_on_failure` |

## Evidenza TDD

RED (test scritti, `ghcli` non ancora toccato):

```
$ python3 -B -m unittest tests.test_ghcli
...
AttributeError: module 'tollgate_core.ghcli' has no attribute 'Secret'
Ran 48 tests in 1.056s
FAILED (errors=43)
```

Gli errori sono solo dei test nuovi (contati con i sotto-test di `test_classify_table`); i 29 esistenti verdi.

Primo GREEN parziale: 1 fallimento, `test_graphql_errors_parsed` (`errors == []`). Causa: il mio helper `_http` dei test, senza intestazioni, metteva la riga vuota subito dopo la riga di stato; il parser esistente (`_HEADERS_END` cerca due a capo dopo la riga di stato) non trova il corpo. gh vero stampa sempre intestazioni, e `_split_include` non doveva cambiare: ho corretto l'helper (una `Content-Type` di default), non il parser.

GREEN:

```
$ python3 -B -m unittest tests.test_ghcli        → Ran 48 tests … OK
$ python3.11 -B -m unittest tests.test_ghcli     → Ran 48 tests … OK
$ PYTHONWARNINGS=error::ResourceWarning python3.11|python3 -B -m unittest tests.test_ghcli tests.test_gh \
    tests.test_gate_github tests.test_layers tests.test_gate_guard tests.test_gate_sentinel tests.test_gate_run
  → OK con entrambi (l'unica riga in più, «guard: la PR è avanzata dopo l'evento…», c'è già in suite-baseline.log)
```

Due rinforzi dopo il primo verde, ciascuno con un caso di test aggiunto nello stesso passo del codice (non ho visto il loro RED separato; il primo caso, col codice di prima, solleva `TypeError` per costruzione): un `type` GraphQL non testo (`{"type": {"x": 1}}`) faceva sollevare `TypeError` su `in frozenset` → ora è `None` e la risposta è `transient`; un `gh` presente ma non eseguibile (`PermissionError`, non `FileNotFoundError`) usciva da `call` → ora `transient`.

Suite completa: vedi in fondo.

## File cambiati

- `bin/tollgate_core/ghcli.py`
- `tests/test_ghcli.py`
- `tests/envgh.py` (nuovo, 100755)

## Scostamenti dal piano e perché

- `redact`: la forma di token vuole almeno 16 caratteri dopo il prefisso (`[A-Za-z0-9_]{16,}`) e un confine a sinistra. Il piano dice «ogni forma `gh[pousr]_…`»; senza una lunghezza minima diventerebbero `[token]` anche parole corte come `ghs_x` nei messaggi. I token veri hanno 36 caratteri (classici) o più (a grana fine). Da confermare in revisione se si preferisce un minimo diverso.
- `call` accetta anche argomenti senza `--include` e lo aggiunge (il piano dice «sempre con `--include`»); con argomenti che non cominciano con `api` solleva `ValueError` (D8 dice che cominciano con `api`).
- `rest("GET", body=…)` → `ValueError`: non è nel piano, ma senza questo controllo gh trasformerebbe la GET in POST (con `--input` e senza `--method`).
- `call` prende anche `OSError` (non solo `GhError`) da `run`: la decisione 8 vuole `transient` per «`gh` mancante», e un file presente ma non eseguibile dà `PermissionError`. `run` resta com'è oggi per gli altri chiamanti.
- Un corpo non JSON con un esito altrimenti riuscito dà `transient` («forma sconosciuta», decisione 8), non `None`.
- `_split_include` è ora costruito su `_split_response` (stesso esito, stessa firma): evita un secondo parser delle stesse righe.
- In `test_token_drops_gh_host_and_debug` `GH_DEBUG` è impostato nell'ambiente del test (lo chiede il brief) solo davanti a `envgh`, che non registra traffico; nel figlio non arriva.

## Cosa può andare storto e il test che lo impedisce

- Il token in un argomento: `test_token_only_in_child_env`, `test_token_call_pins_hostname` (nessun argomento lo contiene, senza stampare `argv`).
- Il token ereditato da `GH_TOKEN`/`GITHUB_TOKEN` dell'utente: `test_token_only_in_child_env`.
- `GH_HOST` che manda il token altrove: `test_token_drops_gh_host_and_debug` più `test_token_call_pins_hostname` (`--hostname github.com`).
- Il token in un messaggio: `test_redact_secret_and_token_shapes`, `test_failed_message_is_redacted`, `test_api_stderr_is_redacted`, `test_secret_repr_hides_value`.
- Un titolo nella riga di comando: `test_graphql_uses_input_file`, `test_rest_body_in_input`; il file non resta: `test_input_file_removed_on_failure`.
- Il gate che cambia comportamento: i 29 test esistenti di `test_ghcli` invariati e verdi, `test_gh`, `test_gate_github`, `test_gate_guard`, `test_gate_sentinel`, `test_gate_run` verdi; senza token l'ambiente resta com'è (`test_no_token_keeps_environment`).

## Autorevisione

- Completezza: tutte le firme e le costanti dell'interfaccia, D8 (minuscolo, `api` in testa, `--hostname` dopo `api`, `GET` senza `--method`), D14 (con test), D4 per `envgh`, `envgh` 100755 nell'indice.
- Il gate e `flow/gh.py` non sono toccati; `run_json`, `run_json_lines`, `api` cambiano solo per il messaggio redatto (e `ApiResult.stderr` redatto); `run` solo per il numero del timeout nel messaggio.
- Nessun valore di token nei file: la forma è costruita a pezzi nei test, nessuna asserzione stampa l'ambiente o il token (`assertFalse(... in ...)` con messaggi fissi; `envgh` registra per `GH_TOKEN` solo l'esito).
- Nessun `__pycache__` (`find` vuoto prima di `git add`).

## Dubbi

1. Lunghezza minima della forma di token in `redact` (16): vedi scostamenti.
2. `Reply.errors` è la lista grezza del corpo; i suoi `message` non sono redatti (`Reply` non ha messaggi e la coda salva solo la classe). Se un task dopo mostrasse un `message`, deve passarlo da `redact`.
3. `errors` si legge anche da un corpo REST con la chiave `errors` (per esempio un 422 di validazione): non cambia la classe (il 422 è `rejected` per stato), ma `Reply.errors` non è vuoto in quel caso.

## Suite completa

Lanciata una volta, con i file già in git, con lo strumento Bash in background:
`cd "<worktree>" && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > "<W>/suite-task-1.log" 2>&1`

```
== Python 3.11.16
Ran 4539 tests in 3263.609s
OK (skipped=16)
== Python 3.13.5
Ran 4539 tests in 3504.650s
OK (skipped=14)
exit 0
```

Nessun «unclosed», nessun `ResourceWarning`. L'unica riga in più («guard: la PR è avanzata dopo l'evento…») c'è già in `suite-baseline.log`.

## Commit

`85e54b3` — «tollgate C4a: ghcli con token nel solo ambiente del figlio, redazione, classi d'errore e GraphQL con --input» (3 file: `bin/tollgate_core/ghcli.py`, `tests/envgh.py` 100755, `tests/test_ghcli.py`).
