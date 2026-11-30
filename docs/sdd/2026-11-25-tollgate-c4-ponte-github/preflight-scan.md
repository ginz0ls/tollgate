# Scan pre-flight del piano C4a (fondamenta del ponte con GitHub)

Analista Fable, sola lettura, 27/11/2026. Worktree `.claude/worktrees/c4`, ramo `c4-ponte-github`, HEAD `b8ff62a` (uguale a `main`; `git diff 1605ee4 HEAD -- bin hooks tests spikes skills templates agents evals` è vuoto: i «Fatti verificati» del piano, presi a `1605ee4`, valgono sul codice di oggi). Riferimenti: `P:<riga>` = piano `docs/superpowers/plans/2026-11-25-tollgate-c4-ponte-github.md`; `E:<riga>` = istruzioni d'esecuzione; `C:<riga>` = progetto di C; `PP:<riga>` = piano principale di C; `S:<riga>` = spec del nucleo rev 37; il codice come `file:riga`.

**Esito in una riga:** 24 conflitti: **1 A** (D1), **5 M** (D2-D6), **18 B** (D7-D24). La prova a secco del figlio staccato è **riuscita** (wrapper fuori in 0,2-0,7 s, nipote vivo oltre il cane da guardia, sentinella a 8,3-8,8 s, nessuno zombie, nessun `ResourceWarning`). Uscita rapida del wrapper per un `Read`: **circa 40 ms** con la macchina carica (carico 8), contro 30 ms dell'uscita rapida che c'è già e circa 410 ms quando parte Python. Nessun fatto «verificato» del piano è smentito sul codice (due righe sono imprecise, sezione 4; le righe sulle pagine web non si verificano da qui). Paralleli: tre confermati (uno con una condizione), uno tolto (revisione del Task 5 con il Task 6).

Ordine: 0 sonde, 1 metodo, 2 coppie di task, 3 task e paralleli, 4 fatti verificati, 4-bis punti da guardare, 5 conflitti.

## 0. Sonde: esito

File in `W/sonda-preflight/` (indice in `LEGGIMI.md`). **Rilancio con un solo comando:** `bash "<W>/sonda-preflight/rilancia.sh" [ref]` (fa la copia `git archive` in `/tmp/tollgate-preflight-XXXXXX`, la cancella all'uscita; `HOME` e `TOLLGATE_STATE` temporanei; nessuna rete, nessun `gh`, nessuno stato vero).

### 0.1 Il figlio staccato (decisione 17) attraverso `hooks/run`

Come: copia `git archive HEAD`; plugin di prova con `hooks/run` della copia e un `bin/tollgate` finto (`fake_tollgate.py`) che risponde al hook e poi fa il doppio `fork` della decisione (primo figlio `setsid`, rifà `fork`, esce con `os._exit(0)`; il padre fa `waitpid`; il nipote mette 0-2 su `/dev/null`, chiude i descrittori da 3 in su, fa `execv` di `sys.executable -B grandchild.py`); repo attivo con `make_origin_repo` di `tests/helpers.py` e `[hooks] timeout_s = 1` (cane da guardia a 3 s); `hooks/run SessionStart` lanciato con stdout e stderr **su pipe** (`capture_output`, come fa Claude Code); il nipote dorme 8 s e poi scrive la sentinella. Uscita completa in `detached-esito.txt`.

| Corsa | Wrapper | Nipote a 4 s (oltre il cane da guardia) | Sentinella | Zombie | Esito |
|---|---|---|---|---|---|
| driver python3 (3.13.5), nipote con chiusure | uscita 0 in 0,227 s, stdout `OUT` | vivo, sessione propria, padre = il raccoglitore della sessione utente (non il wrapper) | a 8,32 s | nessun figlio del driver | OK |
| driver python3, nipote **senza** chiusure (controllo) | uscita 0 in 0,408 s | vivo | a 8,42 s | nessuno | OK |
| driver python3.11 (3.11.16), con chiusure | uscita 0 in 0,700 s | vivo | a 8,81 s | nessuno | OK |
| driver python3.11, senza chiusure | uscita 0 in 0,453 s | vivo | a 8,52 s | nessuno | OK |

Cosa dice:
- **Il wrapper non aspetta il nipote**, né sul PID (`wait "$PID"` di `hooks/run:207` aspetta solo Python, che esce dopo il `waitpid` del primo figlio) né su una pipe: `hooks/run:200` dà a Python due file temporanei come stdout e stderr, quindi il nipote non eredita mai la pipe di Claude Code. Per questo passa anche il controllo «senza chiusure»: la chiusura dei descrittori resta giusta (decisione 17), ma l'uscita del wrapper non dipende da essa.
- **Il cane da guardia non uccide il nipote**: `hooks/run:203-208` uccide solo `$PID`, e il wrapper lo ferma appena il hook finisce; a 4 s (cane da guardia a 3 s) il nipote è vivo.
- Il nipote è finito da solo dopo la sentinella in tutte le corse; il driver lo ferma per PID se è ancora vivo (non è servito).
- **Non prova** ciò che il piano lascia «da verificare» (P:88): che Claude Code lasci vivere i discendenti di un hook e che gli hook girino fuori dalla sandbox. Lo dirà il primo uso vero (C4b, C6).

### 0.2 Il doppio `fork` dentro `unittest` con `ResourceWarning` come errore

`spawn_probe_test.py`, lanciato con `PYTHONWARNINGS=error::ResourceWarning` su python3 (3.13.5) e python3.11: 2 test verdi su entrambi (`spawn-esito.txt`). Dopo `_spawn` di un comando che dorme 2 s il processo di test **non ha figli** (`os.waitpid(-1, WNOHANG)` solleva `ChildProcessError`), il nipote ha un'altra sessione e un altro padre, nessun `ResourceWarning`. Con un thread vivo al momento del `fork`, Python 3.13 emette un `DeprecationWarning` (3.11 no): la suite non lo tratta da errore e in `bin/` non ci sono thread, quindi oggi non pesa (D21).

### 0.3 Costo dell'uscita rapida del wrapper per un `Read`

`fast_exit_measure.py`: 60 lanci per riga, tempo dell'intero processo `hooks/run`, macchina carica (carico medio 8,4; la baseline della suite girava insieme). Il prototipo (`fast_exit_snippet.sh`, tre `json_str` in più: `tool_name`, `file_path` o `path`, `cwd`; non è il codice del Task 2) è messo dove sta oggi l'uscita anticipata delle letture (`hooks/run:62`, prima di `OFF` e della ricerca del repo). Uscita completa in `fast-exit-esito.txt`.

| Caso | Mediana | p90 | Python |
|---|---|---|---|
| A. Oggi: `PostToolUse` di `Read`, sessione principale (uscita anticipata esistente) | 30,5 ms | 34,6 ms | no |
| B. Oggi: `PreToolUse` di Bash, repo attivo, Python finto minimo | 417 ms | 462 ms | sì |
| C. Prototipo in testa: `PreToolUse` `Read` di un file qualunque | **40,0 ms** | 46,6 ms | no |
| C2. Prototipo in testa: `Grep` senza `path` | 39,6 ms | 49,0 ms | no |
| C3. Prototipo in testa: `Read` in una cartella non attiva | 42,5 ms | 57,8 ms | no |
| D. Prototipo **dopo** il passo 3 (ricerca del repo attivo) | 74,7 ms | 88,1 ms | no |
| E. Prototipo in testa: `Read` che nomina il file del token (`/./` e `//` compresi) | 410-427 ms | 425-464 ms | sì |

- Il costo in più rispetto all'uscita anticipata di oggi è di **circa 10 ms** per ogni `Read` e `Grep` di ogni sessione (anche nei repo dove tollgate non è attivo: il matcher è del plugin). I 7,6 ms del piano (P:29, da S:815) sono una misura a macchina quasi scarica: qui la stessa uscita di oggi costa 30 ms, quindi il rapporto vale, il numero assoluto no. Messa dopo la ricerca del repo l'uscita rapida costa quasi il doppio: D7.
- Casi di coerenza tra wrapper e Python (5 lanci ciascuno): `Grep` su `$HOME` e su `$HOME/.config/git/../tollgate` non fanno partire Python (limiti dichiarati, come `test_pretool_grep_parent_exits_before_python`); un `pattern` che contiene il testo `"path": "…"` non inganna `json_str`. **Due casi da decidere:** un `Grep` con `path` relativo `tollgate` dalla cartella `~/.config` non fa partire Python se il registro `<stato>/active` è vuoto (con il registro non vuoto sì, riga E4-bis): D6. Un `Grep` su un **collegamento alla cartella del token** non fa partire Python, mentre il controllo in Python lo negherebbe con `path_forms`: D5.

## 1. Metodo e limiti

**Letto per intero:** il piano (472 righe); il brief; le sezioni «Dove lavorare», «Modelli», «La suite», «Scan pre-flight», «Ordine», «Ruling», «Righe del ledger», «Quando fermarsi» delle istruzioni; il progetto di C (tutto); del piano principale le sezioni 1, 2 (righe C4a, C4b, C5), 3, 6, 7 (decisioni 2, 3, 5, 7, 8), 8, 9 (righe su C4). **Della spec rev 37:** 3.1, 3.2, 7.1, le prime righe di 7.2 e 7.4, 11.2 (riga del token), 11.3, 18.4, il glossario («sessione viva»), le righe 815 e 2050. **Codice letto per intero:** `ghcli.py`, `paths.py`, `events.py` (testa), `snapshot.py` (parti), `context.py`, `model.py`, `adapter.py`, `writes.py`, `session.py`, `cli_calls.py`, `hooks/run`, `hooks/hooks.json`, `skills/setup/SKILL.md`, `ghwrap.py`, `tests/helpers.py`, `tests/test_layers.py`, `tests/test_analysis_isolation.py`. **Letto nelle parti citate:** `db.py`, `config.py`, `cli.py`, `intents.py`, `core/runner.py`, `hooks/runner.py`, `bash_rules.py`, `_common.py`, `bash.py`, `prbody.py`, `gate/github.py`, `guard.py`, `verdict.py`, `install.py`, `protection.py`, `flow/gh.py`, `ghguard.py`, `tests/fakegh.py`, `test_wrapper.py`, `test_manifest.py`, `test_db.py`, `test_docs.py`, `test_hook_engine.py`, `test_p4_ghguard.py`, `test_snapshot.py`, `test_skill_contract.py`, `test_criteria_p2.py`, `hookkit.py`, `evals/_kit/target.py`.

**Sonde:** le tre della sezione 0, tutte sulla copia. Nessun test della suite lanciato (non serviva: i punti si decidono leggendo); la baseline in background non è stata toccata.

**Non si verifica da qui:** le righe dei «Fatti verificati» sulle pagine di GitHub e di `gh` (P:42-50); i fatti S1-S22 (li vede solo la sonda del Task 4); che Claude Code lasci vivere il nipote di un hook; il comportamento di `gh` 2.46 vero. **Non letti:** 11.4, 12.2 e 16 della spec oltre le righe cercate con `grep`; il corpo di `ghguard.py` oltre `:1-75`, `:200-260`, `:361-383`; `spikes/p5/`. Il file vero del token, la sua cartella, `~/.local/state/tollgate`, `~/.config/gh/` e `~/.claude/` non sono stati toccati in nessun modo; nessun valore di chiave o token letto.

## 2. Coppie di task: cosa produce uno, cosa consuma l'altro

| Coppia | Produce | Consuma | Nomi e firme che devono coincidere | Esito |
|---|---|---|---|---|
| 1 → 2 | `Secret`, `call`, `Reply`, `redact` (P:220) | `boardtoken.read -> Secret`, `token_check` con `call` e `X-OAuth-Scopes` (P:250-251, P:257) | `Reply.headers`: il piano scrive `X-OAuth-Scopes` in `token_check` e `x-oauth-scopes` in `classify`; `call(state, args)`: non è detto se `args` comincia con `api` | **Da fissare prima del Task 1: D8.** Il resto coincide (`run(state, repo, args, *, token, timeout)` è compatibile con `ghcli.py:65`) |
| 1 → 3 | `graphql(state, query, variables, *, token, tmpdir, timeout)`, `rest(state, method, path, *, body, token, tmpdir, timeout)`, `tests/envgh.py` | sonda, guardia `c4` (forma dell'`argv`), `fakegh` | `argv` = `api [--hostname github.com] --method POST --include --input <file> graphql` (P:80, P:147, P:237): coincide tra decisione 9, profilo `c4` e test; ultimo argomento = percorso, come vuole `fakegh.py:211`, `:396` | OK. `tmpdir` e `cwd` vengono solo da `state` e dagli argomenti: nessun punto di `ghcli` tocca la cartella di stato vera (sezione 4-bis, «stato della sonda») |
| 1 → 6 | `Reply(status, headers, data, errors, error_class, retry_after_s)` | `CallFailed(error_class, retry_after_s, status, client)` (P:317) | `status` nullo senza stato HTTP: coincide (P:79, P:83, P:85) | OK |
| 2 → 3 | `boardtoken.read`, `status`; `board_cli.token_check`; `rate_limit` di `fakegh` con `scopes` | `probe.py` (`read` solo in `esegui`/`pulisci`), `token_check` riscritto su `ghqueries.REST["rate_limit"]` | stesso file `board_cli.py` e `tests/fakegh.py` nei due task | OK, **mai in parallelo** (confermato) |
| 2 → 8 | `boardtoken.status(state) -> (stato, motivo)`, `config.DEFAULTS["board"]["enabled"]` | `ghqueue.submit(conn, state, cfg, …)` → `off` | `cfg.get("board.enabled")` (forma di `Config.get`, `context.py:42`) | OK. L'ordine tra `off` e `skipped` (remoto locale) non è scritto: D23 |
| 2 → 9 | `boardtoken.read`, `token_set(state, *, stdin, ask, out, err)`, `token_remove(state, *, stdin, ask, out)` | `drain`, `kick`; `token_set`/`token_remove` tolgono il blocco senza migrare | firme uguali nei due task; la connessione che non migra: D16 | OK con D16 |
| 2 → 10 | `boardtoken.status` | `snapshot.build(conn, *, now, host, token: str)`, `session.queue_line` | `token` è lo stato (`"present"`, `"absent"`, `"unsafe"`), non il valore: coincide con `ghqueue.summary(conn, *, now, token: str)` (P:331) | OK; rompe due chiamate esistenti: D10 |
| 3 → 4 | `probe.py` (`controlla`, `esegui`, `pulisci`, `rapporto`), profilo `c4` in `ghguard.py` e `ghwrap.py` | il controller | ordine dei controlli di `esegui`: variabili, cartella, flag (P:279); `W/sonda-c4` ignorata da git: **verificato** (`git check-ignore -v` → `.superpowers/sdd/.gitignore:1:*`, anche per `sonda-c4/creati.json`) | OK |
| 3 → 5 | `fakegh` di base (documenti per nome, REST dei modelli, `--include`, `--hostname`, `auth`, registro con `auth` e `inputs`) | guasti e pagine (P:303) | `-X` come `--method`: oggi `fakegh.py:211`, `:398`, `:407` leggono solo `--method`; `api_flaky` resta prima della scrittura (`fakegh.py:396-403`) | OK. L'import di `ghqueries` da `fakegh`: D4 |
| 3 → 6 | `ghqueries.GRAPHQL` (11 nomi), `REST` (12 nomi), `CLIENT` | `ghops`: ogni chiamata per nome | i nomi di P:272 coprono le dieci operazioni di P:107-119 (`issue_get` per il `node_id` e l'`id`, `assignees_remove` per `on = no`) | OK |
| 5 → 6 | `api_500_after`, `api_rate_limit`, `graphql_errors`, `assign_ignored`, `network_down`, pagine REST e GraphQL | test del Task 6 (P:322) | ogni dato usato dai test del Task 6 è nel Task 5 | OK; ma la revisione del Task 5 non va in parallelo con il Task 6 (sezione 3) |
| 6 → 7 | `ghops.OPS` (10 chiavi) | `test_kinds_match_ops`: `set(KINDS) == set(ghops.OPS)` | le 10 chiavi di P:317 e i 10 tipi di P:331 sono gli stessi nomi | OK |
| 6 → 9 | `OPS`, `Clients(state, board, tmpdir, timeout, cache)`, `CallFailed` con `status` e `client`, `Target(owner, name, repo_key, issue, key, ref_key)`, `WRITE_GAP_S` | `drain` | `ref_key = item_key("draft", repo_key, issue, {"project": …})` deve essere la stessa stringa della `key` della voce `draft` (i `key_fields` di `draft` sono solo `project`: coincide) | OK. `Op.repeat` e `Op.client`: D11 |
| 7 → 8 | `Kind`, `KINDS`, `_enqueue`, `item_key`, tipo `sync` | `normalize`, `check`, `submit` | `submit` registra `sync` con `record_event(conn, "sync", data, now=, session=, work=)` (`events.py:28-30`: `now` è obbligatorio) | OK |
| 7 → 9 | `due`, `mark_done`, `mark_failed`, `retry`, `result`, `summary`, `block`, `set_block`, `clear_block` | `drain`, comandi `board` | **manca** una funzione per abbandonare subito una voce (`test_refilter_before_call`) e una per segnare un fallimento senza contare il tentativo (decisione 14) | **D2** |
| 7 → 10 | `summary(conn, *, now, token)` «solo `SELECT`» | `snapshot.build`, `session` con `ReadDb` | `ReadDb.execute` accetta solo `SELECT` (`context.py:24-27`) e non ha `tx`: `summary` e `block` devono usare solo `conn.execute` | OK se rispettato (lo dice già P:331) |
| 8 → 9 | `check(kind, payload, forbidden)`, `forbidden_now()` | il nuovo controllo prima della chiamata, senza `normalize` | coincide (P:90, P:363) | OK; l'abbandono che segue è D2 |
| 9 → 10 | `board status [--json]` uguale a `summary` | pagina `bacheche.md`, `cli.py` | `cli.py` toccato da 2, 9 e 10 | OK, mai in parallelo (confermato) |
| 10 → 11 | testi della riga d'avvio, `queue` | spec 3.1, 7.2, 18.4; progetto; piano principale | i testi della decisione 22 | OK (parallelo confermato, sezione 3) |

## 3. Task per task, file condivisi, paralleli

### 3.1 Tabella per task

| Task | Test citati che esistono oggi (riga) e cosa asseriscono | Test e file nuovi | Coerenza interna |
|---|---|---|---|
| 1 | `tests/test_ghcli.py` esiste (29 test); `:182` costruisce a mano «timeout dopo 60 s» (non lega il messaggio a `GH_TIMEOUT_S`: il cambio del messaggio non lo rompe); `tests/test_gh.py`, `tests/test_gate_github.py`, `tests/test_layers.py` esistono (Step 4) | `tests/envgh.py` (nuovo, va aggiunto a git eseguibile: `tests/fakegh.py` è `100755`) | Firme e test coerenti. Buchi: D8 (intestazioni, `call`), D14 (`ApiResult.stderr` non redatto) |
| 2 | `tests/test_manifest.py:50` `assertNotRegex("Read", pre)` (esiste, va rovesciato); `:591-595` `test_setup_skill_does_not_write_settings` (resta: «non modificare» c'è ancora); `tests/test_hook_engine.py:115` `("PreToolUse-Read", None)` (esiste; `sample("PreToolUse-Grep")` si costruisce da sé, `hookkit.py:39-50`); `tests/test_criteria_p2.py:45-48` passa da `hooks/run` (`:12`), quindi resta verde per l'uscita rapida; `tests/test_config.py`, `test_check_cli_calls.py`, `test_skill_contract.py`, `test_wrapper.py` esistono. I test esistenti di `test_wrapper.py` su `PreToolUse` usano Bash (`:147-208`): l'uscita rapida non li tocca | `test_boardtoken.py`, `test_board_cli.py`, `test_check_token_file.py`; `boardtoken.py`, `board_cli.py`, `token_file.py` | D5, D6, D7 (wrapper), D15 (percorso vero in modo di test), D18 (`tollgate board` nei testi), D19 (nome del temporaneo), D24. `model.py:7-11`: `pre_read` va in `INPUT_EVENTS` **e** in `CONTROL_EVENTS` (il registro rifiuta un evento fuori elenco, `registry.py:34`) |
| 3 | `tests/test_p4_ghguard.py` esiste (classi per profilo `script`, `flow`, `p5`, `:44-470`) | `test_c4_probe.py`, `ghqueries.py`, `spikes/c4/` | `test_other_profiles_unchanged` non ha un'asserzione sua: D12. D4 (`__pycache__`), D20 (`OWNER`) |
| 4 | `tests.test_docs` (per il commit del solo rapporto) | il rapporto | Niente da segnalare; `git check-ignore` di `W/sonda-c4` verificato |
| 5 | nessuno esistente | `tests/test_fakegh.py` | D22 (il 422 dei `POST` ripetuti) |
| 6 | nessuno esistente | `ghops.py`, `test_ghops.py` | D11 |
| 7 | `tests/test_db.py:198-199` `test_latest_version_is_7`; `MigrationV7Test` `:349-392`, con `assertEqual(db.latest_version(), 7)` a `:362` e `schema_version == "7"` a `:379-381`; `tests/test_docs.py:139-143` (riga `**Tipi:**`, `S:2269`); `tests/test_events.py` esiste | `ghqueue.py`, `outbound.py` (solo tipi), `test_ghqueue.py`, `test_outbound.py` | D9 (le righe esatte da cambiare), D2 (funzioni che servono al Task 9) |
| 8 | `tests/test_analysis_isolation.py`, `test_layers.py` | `test_outbound_canaries.py` | D17 (`getpass.getuser`), D23 (ordine `off`/`skipped`) |
| 9 | `tests/test_board_cli.py` (del Task 2) | `ghdrain.py`, `test_ghdrain.py` | D2, D3 (`execv` che fallisce), D16, D21 (pulizia dei processi) |
| 10 | `tests/test_snapshot.py:15-17` (`KEYS`), `:70` (`set(snap) == {"v","at","host","works"}`: va cambiato), `:52-53` (`build` senza `token`: si rompe); `tests/test_check_session.py` esiste (nessun test chiama `compose` da solo); `tests/test_docs.py:75-77` (insieme delle pagine), `:108-114` (`test_no_local_paths`: anche la parola `MEGA` è vietata) | `docs/uso/bacheche.md` | **D1** (budget di 10 righe), D10 |
| 11 | `tests.test_docs` (`test_limits_match_spec_1_2`: una voce nuova in 1.2 della spec vuole la stessa voce in `docs/uso/limiti.md`) | nessuno | D13 (3.2 «gli hook non usano mai la rete»; C 4.4 «Quando») |

### 3.2 File toccati da più task

`ghcli.py`: 1, 5. `tests/fakegh.py`: 2, 3, 5. `board_cli.py`: 2, 3, 9. `cli.py`: 2, 9, 10. `tests/test_board_cli.py`: 2, 9. `docs/uso/comandi.md`: 2, 10. `ghqueue.py`: 7, 8 (e 9 se D2 non si chiude nel Task 7). `outbound.py` e `tests/test_outbound.py`: 7, 8. `tests/test_outbound_canaries.py`: 8, 9. Spec del nucleo: 7 (solo la riga `**Tipi:**`), 11. Nessun altro file è di due task.

### 3.3 Paralleli

| Parallelo proposto (E:60) | Esito | Motivo |
|---|---|---|
| Revisione del Task 1 con l'implementatore del Task 2 | **Confermato, con una condizione** | File diversi (1: `ghcli.py`, `envgh.py`, `test_ghcli.py`; 2 non li tocca). Ma il Task 2 costruisce su `call` e `Reply.headers`: la `Ruling:` di D8 va nel brief del Task 1 **prima**, così la revisione non cambia il contratto mentre il Task 2 lo usa |
| Revisione del Task 5 con il Task 6 | **Tolto** | I file sono diversi, ma ogni test del Task 6 gira sui guasti di `fakegh` appena scritti (`api_500_after`, pagine, `assign_ignored`, `network_down`), che sono proprio ciò che la revisione del Task 5 mette in discussione («un `fakegh` più gentile di GitHub»). Una correzione del Task 5 non può partire mentre lavora il Task 6 (due implementatori mai) e poi gli cambia il terreno sotto. Costo di toglierlo: l'attesa di una revisione; costo di tenerlo: un giro di correzione del Task 6 con la sua corsa di 1,5-2,5 ore |
| Revisione del Task 6 con il Task 7 | **Confermato** | Il Task 7 consuma di `ghops` solo l'insieme delle chiavi di `OPS`, in un test |
| Revisione del Task 10 con il Task 11 | **Confermato** | File diversi (codice e `docs/uso/` contro spec, progetto, piano principale). Il Task 11 non tocca `docs/uso/`: se la revisione 38 aggiunge un limite alla 1.2 della spec serve `limiti.md`, e allora i due vanno in fila |
| «Mai in parallelo» (E:60): 1 e 5; 2, 3 e 5; 7 e 8; 8 e 9; 2, 9 e 10 | **Tutti confermati** dai file della sezione 3.2 | Da aggiungere: 7 e 9 se D2 si chiude toccando `ghqueue.py` nel Task 9 |

## 4. Verifica dei «Fatti verificati» (P:15-50)

Righe sul codice: **tutte confermate** sul codice di oggi, salvo due imprecisioni che non cambiano le decisioni. Le righe P:42-50 (pagine di GitHub e di `gh`) **non si verificano da qui**.

| Riga del piano | Esito | Dove |
|---|---|---|
| P:17 `ghcli.run`, ambiente, 60 s, `gh_cmd`, `cwd` assente | confermato | `ghcli.py:24`, `:60-74` (`FileNotFoundError` → «gh non è installato» vale anche per un `cwd` che manca) |
| P:18 `_failed` con lo stderr intero, nessuna redazione, una sola classe d'errore | confermato | `ghcli.py:47-48`, `:117-118` |
| P:19 ritentativi `(2, 4)`, 5xx riconosciuto | confermato | `ghcli.py:26`, `:38-42`, `:101-114` |
| P:20 `api` con file o `--input`, 403 e 404 con `--include`, niente `graphql` | confermato | `ghcli.py:173-224` |
| P:21 gate: creazioni senza ritentativo, stato e modifica con `retry=True`, `bot_comment` | confermato | `github.py:137-139`, `:171-176`, `:185-187`, `:201-209` |
| P:22 `GH_TOKEN` solo nel gate | confermato | `guard.py:117`, `verdict.py:122` |
| P:23 `TEST_ENVS`, sentinella, cartella fissa 0700, `TempState.env` | confermato | `paths.py:13`, `:40-62`; `helpers.py:63-66` |
| P:24 `repo_key` | confermato | `paths.py:68-83` |
| P:25 `record_event`, `EVENT_TYPES`, riga `**Tipi:**` | confermato | `events.py:16-24`, `:28-46`; `test_docs.py:139-143`; `S:2269` |
| P:26 schema 7, `meta` dalla V1, `tx`, lucchetto, test che fissano 7 | confermato | `db.py:55`, `:197-213`, `:216-251`; `test_db.py:198-199`, `:349-392` (il 7 è anche a `:362` e `:379-381`: D9) |
| P:27 `intents` | confermato | `intents.py:13`; `db.py` (tabella `intents`) |
| P:28 `config.DEFAULTS`, tipi, `review.models`, lettura da un ref | confermato | `config.py:28-103`, `:120-131`, `:154-191`, `:287-319`; `Config.warnings` c'è (`:137`) |
| P:29 20 s, wrapper, cane da guardia, matcher, test, latenza | confermato, **con due imprecisioni**: il test fissa che `Read` non è nel matcher di `PreToolUse` (`test_manifest.py:50`), di `Grep` non dice niente; i 7,6 ms valgono a macchina quasi scarica (S:815), qui 30 ms sotto carico | `hooks/runner.py:209-216`, `:363-367`; `hooks/run:141-207`; `hooks.json:6`; S:815, S:2050 |
| P:30 `protected_roots` solo sulle scritture, `path_forms` | confermato | `context.py:84-96`; `writes.py:27`; `bash_rules.py:37-46`; `_common.py:40-51` (la forma lessicale è `os.path.normpath`: comprime anche `..`) |
| P:31 «gh in scrittura» | confermato | `bash.py:1304`, `:1373-1379`, `:1704-1708`; le redirezioni `<` scartate a `:270-272` |
| P:32 nessun processo staccato in `bin/` | confermato | `core/runner.py:110-126` |
| P:33 `snapshot.build`, fotografia senza DB, chiavi fissate | confermato | `snapshot.py:14`, `:98-102`; `cli.py:512-517`, `:549-553`; `test_snapshot.py:15-17`, `:70` |
| P:34 SessionStart, 10 righe e 1500 caratteri, uscita senza lavoro | confermato | `session.py:12`, `:32-39`, `:51-59`; il budget è applicato anche da `hooks/runner.py:29`, `:88-95` (D1) |
| P:35 `tollgate sync`, `_COORDINATOR_ONLY` | confermato | `cli.py:164`; `cli_calls.py:19-20` |
| P:36 `fakegh` | confermato | `fakegh.py:38-41`, `:142-155`, `:209-259`, `:303-311`, `:393-412`; `evals/_kit/target.py:17-21` |
| P:37 `ghguard.py`, `ghwrap.py` | confermato | `ghguard.py:33-36`, `:51`, `:222-236`; `ghwrap.py:51-71`, `:74-102` |
| P:38 `/tollgate:setup` | confermato | `skills/setup/SKILL.md:21`; `test_manifest.py:591-595` |
| P:39 pagine di `docs/uso/` | confermato | `test_docs.py:75-77`, `:108-114` |
| P:40 `prbody.defuse`, `MAX_TEXT` | confermato | `prbody.py:10`, `:23-28` (una seconda passata aggiunge un altro spazio invisibile dopo ogni `@`) |
| P:41 `FINGERPRINT` | confermato | `install.py:26-40`, `:98` (senza `__pycache__` né `.pyc`) |
| P:42-50 pagine ufficiali | **non verificabili da qui** | le vede la sonda (S4, S5, S6, S9, S11-S15, S20, S21) o restano delle pagine |

## 4-bis. Punti da guardare apposta (uno per uno)

| Punto del brief | Esito in una riga |
|---|---|
| Prova a secco del figlio staccato | **Riuscita** (sezione 0.1): wrapper fuori in 0,2-0,7 s, nipote vivo oltre il cane da guardia, sentinella a 8,3-8,8 s, nessuno zombie; nipote finito da solo, fermata per PID prevista e non servita |
| `ResourceWarning` e processi lasciati vivi | Nessun `ResourceWarning` né zombie dal doppio `fork` su 3.11 e 3.13 (sezione 0.2). Punti dove un test del Task 9 può lasciare un processo: `test_spawn_leaves_no_zombie` (il comando che dorme 2 s), `test_hook_does_not_wait_for_drain` (lo svuotatore **e** il `fakegh` che dorme 10 s, suo figlio), `test_concurrent_drains_send_once` e `test_second_drainer_exits` (processi `board drain`), `test_kick_conditions` se `_spawn` non è sostituito. Se `execv` fallisce il nipote continua a eseguire il codice del padre: **D3**. Pulizia per gruppo di processi: D21 |
| Test che la migrazione 8 rompe | `test_db.py:198-199` (`test_latest_version_is_7`); `:362` (`latest_version() == 7` in `test_migration_7_adds_size_columns`); `:379-381` (`schema_version == "7"` dopo la riapertura in `test_migration_7_from_6_keeps_rows_and_backs_up`). Gli altri usi di `latest_version` e `MIGRATIONS` in `test_db.py` (`:43`, `:61`, `:78-83`, `:131-141`, `:161-175`, `:202-220`, `:259-273`, `:320-334`, `:456-484`, `:506-507`) sono generici e reggono; fuori da `test_db.py` nessun test fissa la versione (cercato con `/usr/bin/grep -rn "latest_version\|MIGRATIONS\|migrazione-\|user_version\|DbTooNew\|sqlite_master"`). D9 |
| Tipo `sync` e i tre «sync» | La riga `**Tipi:**` è una sola (`S:2269`) e il test la confronta con `EVENT_TYPES` (`test_docs.py:139-143`): stesso commit, come dice il piano. I tre nomi non si toccano: l'azione `sync` di `intents` (`intents.py:13`), il comando `tollgate sync` (`cli.py:164`, in `_SIGNALLED` e `_COORDINATOR_ONLY`), il tipo di evento `sync`. `cli_calls._subcommand` prende il **primo** argomento (`cli_calls.py:49-50`): per `board sync` è `board`, quindi nessun segnale `cli_call` di `sync` e nessuna confusione con `_SIGNALLED`. Da tenere: il sottoparser di `board` con un `dest` suo (non `cmd`), perché `cli.py:349` guarda `args.cmd == "status"` |
| Strati | `outbound` in `tollgate_analysis` può importare `prbody` (stesso pacchetto) e nient'altro di tollgate; attenzione alle **stringhe**: `test_analysis_isolation.py:22-25` vieta anche una costante che comincia con `tollgate_core.` e simili. `ghcli` resta tra i moduli ammessi al gate (`test_layers.py:13-16`) e non deve importare `sqlite3` né i moduli nuovi (`test_gate_runtime_has_no_db`). `boardtoken`, `ghqueries`, `ghops`, `ghqueue`, `ghdrain`, `board_cli` in `tollgate_core`: nessun import di `tollgate_hooks`, `tollgate_checks`, `tollgate_flow`, `tollgate_gate` (`test_layers.py:83`). `token_file` in `tollgate_checks` e `kick` chiamato da `tollgate_hooks/runner.py`: ammessi (gli strati alti importano il nucleo). `config.py` è nel gate: il predefinito `[board]` e l'avviso su `review.models` arrivano anche lì, senza errori (`Config.warnings`). Nessun conflitto |
| Matcher di `PreToolUse` con `Read\|Grep` | Test che fissano `hooks.json`: `test_manifest.py:41-63` (`:50` va rovesciato; `:79-87` su `PostToolUse` resta com'è: `Grep` lì resta fuori). `test_wrapper.py` non fissa il matcher. Costo: sezione 0.3 (circa 40 ms sotto carico, 10 ms più dell'uscita di oggi). Posizione dell'uscita rapida: D7 |
| Guardrail del file del token | Le otto forme negate di `test_bash_naming_token_denied` e le sette ammesse di `test_bash_other_paths_allowed` tornano tutte con `TOKEN_MENTION` applicata come dice la decisione 10 (verificato a mano, forma per forma). Wrapper e Python **non dicono la stessa cosa in un caso**: `Grep` su un collegamento alla cartella del token (D5). Con il `cwd` fuori da un repo attivo e la sessione non legata Python esce prima dei controlli (`hooks/runner.py:239-258`): D6. Limiti dichiarati non tutti in `test_declared_limits_pass`: mancano il collegamento in più passi, il comando offuscato, il programma scritto e lanciato, `/proc/<pid>/environ` (D5). `TOKEN_MENTION` **non nega niente che esista oggi**: `board-token` e `.config/tollgate` compaiono solo nei tre documenti di C4 (`/usr/bin/grep -rnI` su tutta la copia); nessuno script, test o skill li nomina |
| Nomi `board …`, `kick` solo da `run_hook` | `board` non esiste tra i sottocomandi di oggi (`cli.py:77-191`); entra in `_COORDINATOR_ONLY` senza toccare gli altri. Effetto collaterale: la regola per i comandi non analizzabili di un subagente (`cli_calls.py:123-134`) nega ora anche quelli che contengono `tollgate` e la parola `board` (D24). `kick`: `cli.py:345` è l'unico punto che chiama `run_hook` dalla CLI; il `finally` di `run_hook` (`hooks/runner.py:363-367`) ha `conn` solo dopo `db.open_db` (`:230`, `:259`): prima (repo non attivo, `OFF`, evento non mappato) non c'è connessione e quindi nessun `kick`, come vuole il piano |
| `FINGERPRINT` e i test che scorrono `bin/` | Otto file nuovi in `bin/` (`boardtoken`, `board_cli`, `ghqueries`, `ghops`, `ghqueue`, `ghdrain`, `outbound`, `token_file`). I test che scorrono `bin/` sono più dei tre del piano: `test_manifest.py:882-893` (nessun `tollgate <sottocomando>` nudo in una stringa: D18), `test_modelsfetch.py:214-222` (i quattro host dei fornitori di modelli: `github.com` non è tra quelli), `test_modelsfetch.py:774-806` (nessun import di `modelsfetch` da hook e controlli), e `test_real_markers_not_in_tollgate_bin` di `test_rules_ai.py:300`, `test_rules_backend.py:234`, `test_rules_database.py:302`, `test_rules_frontend.py:313`, `test_rules_security.py:322` (i marcatori sono righe di import di librerie: un file nuovo non li contiene, a meno di scriverli in un esempio). `fingerprint` salta `__pycache__` (`install.py:26-30`) |
| `fakegh` | I test che lo usano oggi passano da `tests/flowkit.py:22`, `evals/_kit/scaffold.py:33`, `tests/evalbin/gh`. `api_flaky` resta prima della scrittura se il ramo nuovo sta **dopo** `fakegh.py:396-403`. `-X`: oggi solo `--method` (`:211`, `:398`, `:407`); il Task 5 lo aggiunge. La copia degli eval tiene `tests/fakegh.py` e `bin/` allo stesso posto relativo (`target.py:17-21`): l'import di `ghqueries` regge, ma senza `-B` scrive `__pycache__`: D4 |
| `ghguard.py` e `ghwrap.py` con `c4` | `_check_endpoint` (`ghguard.py:222-236`) vuole `repos/<repo ammesso>` e quindi rifiuta `graphql` e `rate_limit`: il profilo `c4` ha bisogno di un ramo suo in `violation` (`:361-383`, come `p5` a `:370-374`), senza passare da lì. `PROFILES` (`:51`) è usato da `violation` (`:366`) e da `make_wrapper` (`ghwrap.py:85`): aggiungere `c4` lo rende accettato anche da `make-wrapper`, che però rifiuta comunque un repo fuori da `REPOS`. `ghwrap.main` è usato da `spikes/run-p4-flow.sh` e `spikes/gh-p4/flowcheck.py`: il ramo `c4` va scritto come condizione sul profilo a `ghwrap.py:59`, lasciando il resto com'è. `ghwrap.py:58` chiama comunque `repo_slug` (un `git remote get-url` nella cartella corrente): innocuo. `ghwrap.log` scrive l'`argv` in `P4_LOG`: nessun token (sta solo nell'ambiente). `test_other_profiles_unchanged`: D12 |
| Stato che usa la sonda | `W/sonda-c4` e `W/sonda-c4/creati.json` sono ignorati (`git check-ignore -v`: `.superpowers/sdd/.gitignore:1:*`). `ghcli.run` usa `cwd = str(repo)` e `gh_cmd(state)` (`ghcli.py:60-70`); `paths.test_env` legge solo l'ambiente; `paths.ensure_dirs(state)` crea solo `state.root` e `backup`: con `paths.State(C4_PROBE_DIR, False)` **nessun punto crea o tocca qualcosa sotto la cartella di stato vera**. Nessuna `Ruling:` da scrivere nel brief del Task 3 per questo. Da non fare nello script: `paths.resolve_state()` e `db.open_db` (non servono) |
| Test che leggono la `HOME` vera | Il percorso del token si calcola in: `boardtoken.default_token_path` e `token_path` (Task 2); `Ctx.protected_roots` (`context.py:84-96`, da `expanduser("~")`); `token_file` (Task 2); `board_cli` (Task 2, 9); `ghdrain.drain` e `kick` (Task 9); `snapshot` dalla CLI e `session` (Task 10); `probe.py` (Task 3). Un test arriva al file vero solo se usa uno stato **non** di test con la `HOME` vera: la suite di oggi non lo fa mai (toccherebbe anche il DB vero). In modo di test senza la variabile il token è `absent`, quindi `kick`, `submit`, `summary` e la riga d'avvio restano muti nei 4520 test esistenti. Due attenzioni: il confronto di `token_path` con il percorso vero e `protected_roots` non devono fare `resolve()` o `lstat` sul percorso vero durante la suite (D15); `test_test_path_only_in_test_mode` confronta solo percorsi, con `Path.home` sostituita |
| Test con la forma di un token | Il piano la costruisce sempre per concatenazione (P:60, P:231, P:256, P:352). Nel repo c'è già il prefisso corto `"ghp_"` in `tests/test_eval_run.py:377` (non è una forma di token). I prefissi `ghp_` e `github_pat_` che `check_value` e `redact` devono riconoscere sono prefissi o espressioni regolari, non token: ammessi. Nessun conflitto |

## 5. Conflitti

Gravità: **A** blocca o falsa un test o un esito; **M** difetto reale ma aggirabile con una `Ruling:`; **B** precisazione. Ogni proposta ha il costo se sbagliata e il task che la riceve.

### D1 (A): la riga delle bacheche all'avvio esce dal budget di 10 righe e viene tagliata — Task 10

- **Dove:** P:93 («dentro il budget di 10 righe… un'iniezione a sé»), P:376, P:381 (`test_line_within_budget`); `session.py:47`, `:51-59`; `hooks/runner.py:29`, `:88-95`, `:343`.
- **Cosa:** `compose` riempie già fino a 10 righe con stato e checkpoint. Il runner unisce tutte le iniezioni e applica di nuovo il budget: oltre 10 righe tiene le prime 9 e mette `…`. Una riga delle bacheche aggiunta come iniezione a sé porta il testo a 11 righe: sparisce la riga delle bacheche (se è l'ultima) o l'ultima riga del checkpoint, cioè il prossimo passo (se è la prima). Succede proprio con stato e checkpoint pieni, il caso del test. Un test scritto solo su `compose` o su `queue_line` resta verde mentre l'hook vero taglia.
- **Ruling proposta:** con un lavoro legato la riga entra in `compose` come riga di stato (`status_lines(...) + [riga]`), così il checkpoint cede una riga e il totale resta 10; senza lavoro resta un'iniezione a sé (lì è l'unica). `test_line_within_budget` passa da `run_hook` (o applica `runner._budget`) e asserisce che la riga delle bacheche **e** l'ultima riga del checkpoint ci sono. Costo se sbagliata: una riga di checkpoint in meno quando c'è la riga delle bacheche.

### D2 (M): alla coda mancano due funzioni che lo svuotamento deve usare — Task 7 (le riceve), Task 9 (le usa)

- **Dove:** P:331 (interfaccia di `ghqueue`), P:85 (`rate_limit` e `auth` «senza contare un tentativo»), P:90 e P:367 (`test_refilter_before_call`: la voce che non passa più il filtro diventa `abandoned`; `test_rate_limit_blocks_without_attempt`; `test_network_down_keeps_item` con `force`), P:359 (il Task 9 non ha `ghqueue.py` tra i file).
- **Cosa:** `mark_failed(conn, id, error_class, *, now)` conta sempre un tentativo e abbandona solo all'ottavo o al terzo `rejected`. Non c'è modo di abbandonare subito una voce (filtro) né di registrare la classe di un fallimento senza contarlo (`rate_limit`, `auth`, rete assente sotto `force`). Il Task 9 dovrebbe scrivere `gh_queue` con SQL suo o toccare `ghqueue.py` fuori dal suo perimetro.
- **Ruling proposta:** il Task 7 aggiunge `abandon(conn, id, *, now) -> None` (stato `abandoned`, `error_class` nullo) e il parametro `count: bool = True` a `mark_failed` (con `False` scrive solo `error_class` e `updated_at`, senza toccare `attempts` né `next_at`), con un test ciascuno; il Task 9 usa solo quelle. Costo se sbagliata: due funzioni piccole in più nell'interfaccia.

### D3 (M): se `execv` fallisce, il nipote continua a eseguire il codice del padre — Task 9

- **Dove:** P:88 (doppio `fork`), P:362 (`_spawn`), P:367 (`test_spawn_leaves_no_zombie`).
- **Cosa:** il piano dice `os._exit(0)` per il primo figlio, ma per il nipote solo «esegue `sys.executable -B …`». Se `execv` solleva (eseguibile assente, argomenti sbagliati in un test), il nipote torna nel codice del chiamante: nel hook rifà la chiusura e l'uscita del padre; dentro `unittest` diventa una seconda copia della suite che va avanti in silenzio, con i descrittori su `/dev/null`, sulle stesse cartelle temporanee. Lo stesso vale per un'eccezione tra il primo `fork` e `os._exit(0)`.
- **Ruling proposta:** in `_spawn` ogni ramo figlio sta in `try: … finally: os._exit(127)` (la sonda `fake_tollgate.py` è scritta così), e c'è un test con un eseguibile inesistente che verifica che il processo di test non abbia figli e che nessun secondo processo continui. Costo se sbagliata: nessuno.

### D4 (M): `fakegh` che importa `ghqueries` scrive `__pycache__` in `bin/`, e git non lo ignora — Task 3

- **Dove:** P:272 (`fakegh` riconosce i documenti di `ghqueries.GRAPHQL` e i modelli di `ghqueries.REST`), P:56 («Nessun `__pycache__`»); `.gitignore` (tre righe, nessuna su `__pycache__`); `tests/fakegh.py:1` (`#!/usr/bin/env python3`, oggi solo libreria standard); `tests/evalbin/gh:13`.
- **Cosa:** `fakegh` gira come processo a sé, senza `-B`: il primo import di `tollgate_core.ghqueries` crea `bin/tollgate_core/__pycache__/` nel worktree a ogni corsa dei test. `git status` lo mostra tra i file nuovi e un `git add` largo lo committa. Lo stesso per `spikes/c4/probe.py`, `spikes/c4/queries.py` (importa `ghqueries`) e `ghguard.py` quando gira senza `-B`.
- **Ruling proposta:** `sys.dont_write_bytecode = True` in testa a `tests/fakegh.py`, `tests/envgh.py`, `spikes/c4/probe.py` e, in `ghguard.py`, prima dell'import dei documenti; `test_fakegh_loads_without_spikes` asserisce anche che nella copia non nasce nessun `__pycache__`. Costo se sbagliata: nessuno (il `.gitignore` non si tocca).

### D5 (M): un `Grep` su un collegamento alla cartella del token passa dal wrapper, mentre Python lo negherebbe; e non tutti i limiti dichiarati sono nel test — Task 2 (tocca la decisione 10, scelta «utente», solo come precisazione)

- **Dove:** P:81 (decisione 10: (b) nega con `path_forms`, (c) il wrapper guarda solo il testo), P:258 (`test_read_via_symlink_denied`, `test_declared_limits_pass`), P:259; `_common.py:40-51`; sezione 0.3, riga E7.
- **Cosa:** `Read <link>/board-token` arriva a Python perché il nome contiene `board-token`. Ma `Grep` con `path = <link>` (o `Read` di un altro file dentro la cartella raggiunta dal link) non contiene nessuno dei due testi: il wrapper esce con 0 e Python non parte. Il controllo in Python, provato da solo, lo nega: il test del controllo resta verde e promette più di ciò che la catena fa. In più, dei limiti scritti nella decisione 10, `test_declared_limits_pass` copre cartelle madri, glob, `..` e maiuscole; mancano il collegamento in più passi, il comando offuscato, il programma scritto e lanciato, `/proc/<pid>/environ`.
- **Ruling proposta:** si dichiara, non si chiude (chiuderlo vorrebbe un `readlink` a ogni `Read` e `Grep`): «un collegamento alla cartella del token, letto con `Grep` o con Bash» entra tra i limiti della decisione 10 e della pagina d'uso; `test_pretool_grep_parent_exits_before_python` prende il caso del link; `test_declared_limits_pass` prende in più `cat <link>/x` da Bash, un comando offuscato (per esempio le virgolette in mezzo al nome), un `python3 -c` che costruisce il percorso a pezzi e `cat /proc/1/environ`. Costo se sbagliata: nessuna protezione persa (oggi il caso passa comunque); la pagina dice una riga in più. La scelta dell'utente («non è una cassaforte») non cambia: va detta nel rapporto del merge.

### D6 (M): con la cartella corrente fuori da un repo attivo il controllo del file del token non gira — Task 2

- **Dove:** P:258 (`test_grep_in_token_dir_denied`: «`tollgate` dalla cartella `~/.config`, oppure nessun `path` con la cartella corrente nella cartella del token»); `hooks/runner.py:35` (`_TARGET_KINDS = {"pre_edit", "pre_bash"}`), `:239-258`; `hooks/run:157-164`; sezione 0.3, righe E4 e E4-bis.
- **Cosa:** per una sessione non legata, se il `cwd` non è in un repo attivo `run_hook` esce con 0 prima dei controlli (`pre_read` non cerca il repo dal bersaglio), e il wrapper fa partire Python solo se il registro `active/` non è vuoto. Quei due casi del test, scritti alla lettera attraverso l'hook, non possono passare; passano solo sul controllo da solo o con una sessione legata (le regole valgono in ogni cartella, 6.6).
- **Ruling proposta:** nessun codice in più. I due casi si provano con una sessione **legata** a un lavoro (e sul controllo da solo); la pagina d'uso e la 7.4 dicono che cosa vuol dire «dove tollgate è attivo»: cartella corrente in un repo attivo, o sessione legata. Non si aggiunge `pre_read` a `_TARGET_KINDS`. Costo se sbagliata: una sessione non legata che lavora da `~/.config` legge il file (è già tra i limiti: «dove tollgate è attivo»).

### D7 (B): dove sta l'uscita rapida nel wrapper — Task 2, Task 11

- **Dove:** P:81 (c), `hooks/run:53-73`; S:7.1 («Uscita anticipata per le letture… prima di ogni altro passo, anche di `OFF` e della ricerca del repo attivo»); sezione 0.3 (40 ms in testa, 75 ms dopo il passo 3).
- **Ruling proposta:** l'uscita rapida di `PreToolUse` per `Read` e `Grep` sta nello stesso punto dell'uscita anticipata delle letture, prima di `OFF` e della ricerca del repo; un percorso che nomina il token prosegue nei passi normali (`OFF` compreso). Il Task 11 lo scrive in 7.1 con la misura dello scan. Costo se sbagliata: circa 35 ms in più a ogni `Read`.

### D8 (B): nomi delle intestazioni e argomenti di `call` — Task 1

- **Dove:** P:75 (`X-OAuth-Scopes`), P:79 e P:233 (`x-oauth-scopes`, `retry-after`), P:220, P:229.
- **Ruling proposta:** `Reply.headers` ha i nomi in **minuscolo** (`gh --include` li stampa come arrivano); `call(state, args)` riceve gli argomenti **con** `api` in testa e inserisce `--hostname github.com` subito dopo `api` quando c'è il token; `rest` con `GET` non scrive `--method`. Costo se sbagliata: un giro di correzione del Task 2 (`token_check`).

### D9 (B): le righe di `test_db.py` da cambiare con la migrazione 8 — Task 7

- **Ruling proposta:** `:198-199` diventa `test_latest_version_is_8`; a `:362` l'asserzione sul 7 si toglie (la versione la fissa già il test sopra); in `test_migration_7_from_6_keeps_rows_and_backs_up` la riapertura usa `saved[:7]`, così `:379-381` e la copia `migrazione-7` restano vere. Costo se sbagliata: nessuno.

### D10 (B): `snapshot.build` con `token` obbligatorio rompe due chiamate — Task 10

- **Dove:** `tests/test_snapshot.py:52-53`, `:70`; `cli.py:551-552`; `cli.py:512-517` (fotografia senza DB).
- **Ruling proposta:** si aggiornano l'aiuto `build` del test (con `token="absent"`), l'insieme delle chiavi a `:70` e i due rami della CLI; nel ramo senza DB `queue` viene da una funzione di `ghqueue` che non apre il DB (contatori a 0, stato dal token). Costo se sbagliata: nessuno.

### D11 (B): `Op.repeat` e `Op.client` non hanno una tabella — Task 6

- **Dove:** P:107-119, P:317, P:322 (`test_ops_cover_table`: «`repeat` di ognuna come nella tabella»).
- **Ruling proposta:** `repeat`: `safe` per `item`, `field_value`, `assignee`; `check_first` per `project`, `field`, `draft`, `issue`, `comment`; `read_first` per `sub_issue`, `blocked_by`. `client`: quello della **scrittura** (`board` per `project`, `field`, `item`, `draft`, `field_value`; `agent` per gli altri); il blocco si decide sempre da `CallFailed.client`. Costo se sbagliata: un'etichetta da correggere in revisione.

### D12 (B): `test_other_profiles_unchanged` non asserisce niente di suo — Task 3

- **Dove:** P:278.
- **Ruling proposta:** il test ha una tabella piccola di comandi con l'esito di oggi per `script`, `flow` e `p5` (uno ammesso e uno negato per profilo, presi dai test esistenti) e asserisce che `graphql` e `rate_limit` restino **negati** in quei tre profili. Costo se sbagliata: nessuno.

### D13 (B): due frasi dei documenti che il piano supera senza dirlo — Task 11 (la seconda tocca una scelta «utente»)

- **Dove:** S:286 («Gli hook non usano mai la rete») contro P:88 (`kick` da ogni hook avvia un processo che parla con GitHub); C:106 («Quando», utente 20/11: «a ogni comando o hook che registra un evento») contro P:88 e P:413 (nessun `kick` dalla CLI); C:108 («permessi minimi (Projects; issue e sotto-issue…)») contro P:73 (solo `project`, il resto dal `gh` dell'agente; già deciso in PP:131).
- **Ruling proposta:** il Task 11 scrive in 3.2 che l'hook non usa mai la rete **e** può avviare lo svuotatore staccato, che la usa; in C 4.4 una nota datata dice che un comando lanciato dal terminale dell'utente aspetta il primo hook o `board sync`, e che il token delle bacheche ha il solo `project`. La frase dell'utente non si riscrive: la differenza si dice nel rapporto del merge. Non è una fermata (i comandi del modello sono seguiti dal `PostToolUse` di Bash). Costo se sbagliata: una domanda in più all'utente alla chiusura.

### D14 (B): due messaggi di `gh` restano fuori dalla redazione — Task 1

- **Dove:** P:78 («`_failed` e ogni messaggio di `call` passano da lì, anche per… il gate»); `ghcli.py:224` (`ApiResult.stderr` grezzo, usato da `gate/protection.py:134`); `flow/gh.py:28`.
- **Ruling proposta:** `ghcli.api` passa `redact` anche su `ApiResult.stderr` (lo eredita il gate, come i messaggi); `flow/gh.py` resta fuori (non è di C4a): `Task 1: minor (deferred)`. Costo se sbagliata: nessuno (in quei percorsi non c'è il token delle bacheche).

### D15 (B): in modo di test nessun `resolve()` né `lstat` sul percorso vero del token — Task 2

- **Dove:** P:61, P:74 (confronto «nella forma risolta»), P:81 (a); `context.py:84-89`.
- **Ruling proposta:** `token_path` risolve solo il percorso **candidato** e lo confronta con il percorso vero lessicale e con `Path.home().resolve() / ".config/tollgate/board-token"` (si risolve solo la home, come `context.py:89`); `protected_roots` aggiunge la cartella del token nelle due forme lessicali, senza `resolve()` sulla cartella stessa. Così la suite, che gira con la `HOME` vera, non fa nemmeno uno `lstat` sul file. Costo se sbagliata: con `~/.config` raggiunta da un collegamento, una scrittura fatta dal percorso risolto non è negata da `protected_roots` (la nega comunque `TOKEN_MENTION` se nomina `board-token`).

### D16 (B): la connessione che non migra — Task 9

- **Dove:** P:75, P:367 (`test_token_set_and_remove_clear_block`).
- **Ruling proposta:** `sqlite3.connect(..., isolation_level=None)` con `busy_timeout`, chiusa in un `finally` (altrimenti «unclosed database» con `ResourceWarning` come errore); un DB senza la tabella `meta` (file vuoto) non è un errore: il comando va avanti. Costo se sbagliata: nessuno.

### D17 (B): `getpass.getuser()` può sollevare — Task 8

- **Dove:** P:90 (`forbidden_now`).
- **Ruling proposta:** se il nome utente non si ricava (`KeyError`, `OSError`), `Forbidden.user` è la stringa vuota e la regola `user` non scatta; `submit` non fallisce per questo. Costo se sbagliata: in un ambiente senza nome utente il nome non è filtrato (non c'è).

### D18 (B): `tollgate board …` nudo nei testi di `bin/` — Task 2, Task 9, Task 10

- **Dove:** `test_manifest.py:852-893` (con `board` nel parser, una stringa di `bin/` con «tollgate board …» fa fallire il test); `test_skill_contract.py:37`, `:55-73` (controlla due livelli: `board token`, non il terzo).
- **Ruling proposta:** ogni messaggio che dà un comando usa `paths.program_command` (`<programma> board …`), come la decisione 22; `test_setup_skill_runs_only_token_status` controlla da sé la riga intera `board token status`. Costo se sbagliata: nessuno.

### D19 (B): nome del file temporaneo della scrittura — Task 2

- **Dove:** P:75 (`tempfile.mkstemp` nella stessa cartella), P:256 (`test_write_survives_leftover_temp`).
- **Ruling proposta:** `mkstemp(prefix="board-token.", dir=<cartella>)`: un resto di una scrittura interrotta contiene il token, e così ha un nome che il wrapper riconosce; `write` cancella i resti con quel prefisso. Costo se sbagliata: nessuno.

### D20 (B): il login dell'account nei file — Task 3

- **Dove:** P:64 e la regola del brief («nei file niente login»); `ghguard.py:33` (`OWNER`, già pubblico) e P:278 (il piano scrive il login nel testo del test).
- **Ruling proposta:** i test e il profilo `c4` usano la costante `ghguard.OWNER` e non scrivono il login come letterale nuovo; il divieto pieno vale per il rapporto della sonda, per `esiti.json` e per la bozza (segnaposto). Costo se sbagliata: nessuno (il nome è già nel repo).

### D21 (B): pulizia dei processi nei test dello svuotamento — Task 9

- **Dove:** P:367; sezione 0.2.
- **Ruling proposta:** ogni test che avvia lo svuotatore staccato registra in `addCleanup`, prima di cancellare la cartella, la fermata **per gruppo di processi** letto dal PID (`os.killpg(os.getpgid(pid), SIGTERM)`: il nipote è in un gruppo suo e il `fakegh` che dorme è suo figlio), poi verifica che il PID non esista più; mai per nome. `test_kick_conditions` sostituisce sempre `_spawn`. Il `DeprecationWarning` di `fork` con un thread vivo (3.12 e oltre) non è un errore nella suite: si annota. Costo se sbagliata: un `fakegh` che resta vivo fino a 10 s dopo il test.

### D22 (B): il 422 dei `POST` ripetuti può essere un limite di frequenza — Task 5

- **Dove:** PP:185 («aggiunte e rimozioni rapide possono dare il limite secondario (422 sui POST ripetuti)»); P:79 (422 → `rejected`, abbandono in circa 6 minuti).
- **Ruling proposta:** il Task 5 guarda nel rapporto della sonda (S11, S12) il messaggio del 422: se nomina il limite secondario la regola dello stderr lo porta già in `rate_limit`, e `test_classify_matches_fakegh_forms` ha quel caso; se il messaggio è un altro, una `Ruling:` decide. Con la sonda rinviata resta `rejected` e si annota per C5. Costo se sbagliata: una sotto-issue abbandonata che `board retry` rimette.

### D23 (B): due precedenze non scritte — Task 7, Task 8

- **Ruling proposta:** in `submit` prima `off` (niente evento), poi `skipped` del remoto locale (niente evento), poi il filtro; in `summary` `off` vince su `blocked` (senza token il blocco non interessa). Costo se sbagliata: nessuno.

### D24 (B): due effetti del guardrail da sapere — Task 2

- **Cosa:** (1) con `board` in `_COORDINATOR_ONLY`, la regola dei comandi non analizzabili (`cli_calls.py:123-134`) nega a un subagente un comando non analizzabile che contiene `tollgate` e la parola `board`. (2) In **questo** repo tollgate non è attivo (`origin/main` non ha `tollgate.toml`): il guardrail del file del token descritto in E:25 non scatta per gli implementatori di C4a, salvo una sessione legata; la regola del brief («si riformula») resta buona pratica, ma un implementatore non vedrà il veto.
- **Ruling proposta:** si annota nel ledger; nessun cambio. Costo se sbagliata: nessuno.

### Conflitti che toccano una scelta «utente»

- **D5** (decisione 10, C:109: il blocco «non è una cassaforte»): si aggiunge un limite all'elenco dichiarato; la scelta non cambia.
- **D13** (C:106, «Quando»): un comando lanciato dal terminale dell'utente non avvia lo svuotamento; il piano lo dichiara già in P:88 e P:413. Va detto all'utente nel rapporto del merge.
- Nessun altro conflitto tocca una scelta «utente».
