# Correzioni della revisione finale di C4a: report

Commit `684e93b` sul ramo `c4-ponte-github` (base `58612c8`): «tollgate C4a: correzioni della revisione finale (prima attesa per ogni svuotamento, github.com fissato anche per l'agente, pagine e documenti)». Un solo giro, una sola corsa della suite, un solo commit.

## F1 (important): prima attesa in ogni svuotamento

- **Codice:** `bin/tollgate_core/ghdrain.py`, in `_one`: `if force and _held_by_first_wait(...)` diventa `if _held_by_first_wait(...)`. Docstring di `_held_by_first_wait` aggiornato: vale in ogni svuotamento; spiega che un fallimento non contato sotto `force` lascia `next_at` nel passato e che nei 60 s `kick` avvia al più uno svuotatore ogni `KICK_INTERVAL_S` (30 s), che non fa niente.
- **`kick` nei 60 secondi:** `kick` guarda `ghqueue.due` (la voce ha `next_at` passato, quindi è «scaduta») e il timbro di 30 s: avvia al più due svuotatori, ognuno trova la voce trattenuta, ferma il gruppo e esce senza chiamate. Nessun ciclo dannoso. Per i fallimenti contati (senza `force`) non cambia niente: `next_at` è già ≥ ultimo fallimento + 60 s.
- **Test:** `tests/test_ghdrain.py::DrainTest::test_first_wait_after_uncounted_failure_holds_every_drain`, accanto a `test_force_respects_first_wait_for_check_first`: voce `issue`, `api_500_after` sulla creazione e `list_lag`; `drain(at, force=True)` (tentativi 0, classe `transient`); `clear_log()`; `drain(at + 5 s)` senza `force`: nessuna chiamata e una sola issue col marcatore; poi la lista aggiornata (tolto `lag` dalle righe, come in `test_ghops`) e `drain(at + 60 s)`: voce `done`, sempre una sola issue.
- **RED:** `python3 -B -m unittest tests.test_ghdrain -k test_first_wait_after_uncounted` → `FAILED (failures=1)`, `AssertionError: Lists differ: [{'argv': ['api', '--method', 'POST', '--i[679 chars]}']}] != []` (`First list contains 3 additional elements`, la prima `Viewer`).
- **GREEN:** `python3 -B -m unittest tests.test_ghdrain` → `Ran 32 tests … OK`; i test esistenti sulle attese restano verdi.
- **Documenti:** `docs/uso/bacheche.md:271`, piano principale `:174`, progetto di C `:166`, spec `:2218`: riletti, tornano veri e non dicono «solo sotto `force`»: non toccati. La spec `:1670` (12.2) diceva «Sotto `force` una creazione … aspetta 60 s»: ora «In ogni svuotamento, con `force` o senza, …», con il perché (F1). Nella riga `| 38 |` la ruling S22 dice «prima attesa di 60 s in ogni svuotamento, anche sotto `force`, solo dopo `transient`».

## F2 (minor): github.com fissato anche per il client `agent`

- **Codice:** `bin/tollgate_core/ghcli.py`: parametro `pin_host: bool = False` in `call`, `graphql`, `rest` (e nel privato `_call_with_input`); con `token` o con `pin_host` l'`argv` comincia con `api --hostname github.com`. `ghcli.run`, l'ambiente ereditato senza token e i chiamanti del gate non cambiano (il gate non passa `pin_host`). Docstring del modulo e di `call` aggiornati. `bin/tollgate_core/ghops.py`: `_gql_reply` e `_rest` passano `pin_host=True` per ogni chiamata, dei due client; una frase nel docstring del modulo.
- **Test:** `tests/test_ghcli.py::ChildEnvTest::test_pin_host_without_token` (graphql, REST GET e REST POST con `pin_host=True` senza token: `argv` comincia con `api --hostname github.com`, c'è `--include`, `gh_token` non è `match`); `tests/test_ghdrain.py::DrainTest::test_agent_calls_pin_github_com` (con `GH_HOST=ghe.prova.invalid` nell'ambiente del test una voce `assignee` svuotata: due chiamate dell'agente, `Viewer` e `assignees_add`, ognuna con `--hostname github.com` in testa). `test_token_call_pins_hostname` resta vero e invariato.
- **RED:** `python3 -B -m unittest tests.test_ghcli.ChildEnvTest.test_pin_host_without_token` → `TypeError: graphql() got an unexpected keyword argument 'pin_host'`; `test_agent_calls_pin_github_com` → `AssertionError: Lists differ: ['api', '--method', 'POST'] != ['api', '--hostname', 'github.com']`.
- **GREEN:** `python3 -B -m unittest tests.test_ghcli tests.test_ghdrain tests.test_ghops` → `Ran 134 tests … OK` (dopo aver corretto una mia attesa sbagliata nel test: con `--method` già presente `--include` non si inserisce in quarta posizione, quindi il test guarda `argv[:3]` e la presenza di `--include`).
- **Sonda e guardia:** `spikes/c4/probe.py` non passa `pin_host` (agente e token come prima); `python3 -B spikes/c4/probe.py controlla` → uscita 0, «controlla: riuscita» (cartella temporanea propria, già tolta dallo script). `tests.test_c4_probe` e `tests.test_p4_ghguard` verdi.
- **Spec:** 11.2 (frase del token, `:1355`): dopo «senza token l'ambiente resta com'era» una frase sulle chiamate di `ghops` che fissano github.com anche per l'agente (`pin_host`, F2), gate e `ghcli.run` invariati. La pagina d'uso non parla dell'host: non toccata per F2.

## F3, F7 e il triage «da correggere»

- **F3:** `docs/uso/comandi.md:142`: aggiunta «(solo con un token fatto apposta, non con il login di `gh`)».
- **F7:** `docs/uso/bacheche.md:76`: «Con tollgate spento (`/tollgate:off`) gli hook non avviano lo svuotamento: le voci restano in coda e le manda `board sync`.» (verificato: `runner.py` esce con `_off_active` prima di aprire il DB).
- **Riga 13 (Task 2):** `CONFIRM = ("sì",)` in `board_cli.py`. I rifiuti di `token remove` (manca il terminale; `rifiuto: token non cancellato`) vanno sullo stderr: la firma ha già `err=None` (aggiunta nel Task 9, predefinito `sys.stderr`), quindi l'interfaccia del piano (`token_remove(state, *, stdin, ask, out)`) resta valida; `cli.py` passa già `err=sys.stderr`. «annullato: token non cancellato» (risposta diversa da `sì`) resta sullo stdout: è la scelta dell'utente, non un rifiuto. Pagina d'uso (`bacheche.md:49`, dove `remove` dice «come `set`, solo da un terminale vero»): una frase: il controllo guarda solo che l'ingresso sia un terminale, un terminale finto creato da un comando del modello lo passa, e allora il modello può sostituire o cancellare il token, mai leggerlo. Test: `test_remove_needs_tty_and_confirm` (rifiuto sullo stderr, stdout vuoto, `si` e `SI` rifiutati) e `test_board_commands_dispatch_without_db` (rifiuto di `remove` sullo stderr). RED: `AssertionError: 'serve un terminale' not found in ''` (due test); dopo i flussi, RED di `si`: `(answer='si') AssertionError: 0 != 1`, `(answer='SI') AssertionError: 0 != 1`. GREEN: `python3 -B -m unittest tests.test_board_cli` → `Ran 21 tests … OK`.
- **Riga 33 (Task 4):** rapporto della sonda `:78`: «Spiegazione del controller, non vista dalla sonda: GitHub non notifica …». Riga 34 del triage è «nessuna azione»: le righe 34 e 57 («basta: no») non toccate. Controllato: `Esito: riuscita con differenze` (riga 3) e 22 righe `| S<n> |`; nessun login, nome del repo, id o percorso aggiunto.
- **Riga 67 (Task 10):** `bacheche.md:53`: «… dove tollgate è attivo, tollgate lo dice a Claude …» (non più «avvio di sessione» due volte); `:152`: la riga del registro scritta `<ora> ValueError: …`, «(ogni riga del registro comincia con l'ora)», com'è in `ghdrain.log_error`.
- **Riga 68 (Task 10):** `bacheche.md:231`: tolto `$HOME` dalla riga di `Read` e `Grep`; `:234` (Bash): «(`.config/tollgate`, anche dopo `~` o `$HOME`)». Verificato in `token_file.py`: `_expand` espande `~`, `$HOME` e `${HOME}` solo per Bash; `_read_target` espande solo `~`.
- **Riga 69 (Task 11):** piano principale `:179`: un motivo sconosciuto lo dicono solo `board status` e `board sync`; dagli hook la coda si ferma in silenzio (`kick` torna falso senza scrivere niente, nessuno svuotatore parte) e manca la riga all'avvio di sessione. Verificato: `kick` prende ogni `Exception`, `session._queue_line` torna `None` su un errore che non è di `sqlite3`.
- **Riga 70 (Task 11):** piano principale `:181`: titolo «Dal checkout di sviluppo solo `board token …` non crea né migra il DB».

## Rinvii nuovi nel piano principale (sezione 8, «Da C4a, per C4b»)

Tre voci in fondo all'elenco, dalle parole del revisore: F4 (sostituzione di una bozza subito dopo un guasto; la sonda di C4b guarda `ProjectItems`), F5 (`auth` solo dopo una chiamata riuscita del client `board`, `auth_agent` solo dopo una del client `agent`), F6 (`submit` con un `work` che non esiste più registra lo `skipped` senza lavoro, come `ghdrain._sync`). Verificati sul codice: `ghqueue.py:108-110` (la sostituzione azzera `error_class` e mette `next_at` all'ora), `ghqueue.submit` (`record_event` con `work` solo nel ramo del filtro che rifiuta). Le altre voci della sezione 8 non toccate (salvo le righe 179 e 181 del triage).

## Spec rev 38

12.2 (`:1670`) e 11.2 (`:1355`) come sopra; nella riga `| 38 |` della sezione 20, prima di «Sezioni toccate», mezza frase: «Correzioni della revisione finale: la prima attesa vale per ogni svuotamento, non solo sotto `force` (F1), e le chiamate dell'agente fatte da `ghops` fissano github.com (F2).» Le sezioni toccate erano già nell'elenco (11.2, 12.2, 20).

## Test

- Mirati: `PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghdrain tests.test_ghcli tests.test_ghops tests.test_board_cli tests.test_docs tests.test_c4_probe tests.test_p4_ghguard tests.test_outbound_canaries tests.test_layers` → `Ran 305 tests in 193.141s`, `OK`. `python3 -B spikes/c4/probe.py controlla` → uscita 0.
- Prima della suite: nessun `fakegh` né `board drain` vivo (i soli processi `until` visti erano del controller).
- Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` in background → `W/suite-final-fix-1.log`: Python 3.11.16 `Ran 4859 tests in 2938.204s`, `OK (skipped=16)`; Python 3.13.5 `Ran 4859 tests in 2849.787s`, `OK (skipped=14)`; `exit 0`. Nessun «unclosed», `ResourceWarning` né `Traceback` nel log.
- Dopo il commit: `git status --short` vuoto, nessun `__pycache__`, `git diff --check` pulito.

## File toccati

`bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/ghcli.py`, `bin/tollgate_core/ghops.py`, `bin/tollgate_core/board_cli.py`, `tests/test_ghdrain.py`, `tests/test_ghcli.py`, `tests/test_board_cli.py`, `docs/uso/bacheche.md`, `docs/uso/comandi.md`, `docs/verifiche/2026-11-25-c4-sonda.md`, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`, `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`. Non toccati: il gate, le skill, i profili, gli agenti, `templates/`, `fakegh`, `probe.py`, la guardia.

## Ciò che non ho fatto, e perché

- Righe 34 e 57 del rapporto della sonda: la riga 34 del triage è «nessuna azione», come dice il brief.
- Frasi sui 60 s in `bacheche.md:271`, piano `:174`, progetto di C `:166`, spec `:2218`: dopo F1 sono vere e non dicono «solo sotto `force`»; lasciate.
- «annullato: token non cancellato» resta sullo stdout (non è un rifiuto, vedi sopra).
- Pagina d'uso per F2: non parla dell'host, nessuna frase da allineare.

## Dubbi

- F2 l'ho provato solo su `fakegh`: che `--hostname` vinca su `GH_HOST` in `gh api` viene dalla pagina di `gh` già citata nella spec (sezione 16), non da una prova dal vivo.
- `test_agent_calls_pin_github_com` imposta `GH_HOST` con un valore finto direttamente in `os.environ`, dentro il `mock.patch.dict` del `DrainCase` che lo ripristina alla fine del test.
