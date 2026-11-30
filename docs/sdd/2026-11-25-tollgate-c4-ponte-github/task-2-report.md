# Task 2: report dell'implementatore (opus)

**Status:** DONE. Commit `2dd6b8e` «tollgate C4a: token delle bacheche in un file protetto, comandi board token, [board] e passo di setup» sul ramo `c4-ponte-github`, sopra `85e54b3`.

## Cosa ho implementato

- `bin/tollgate_core/boardtoken.py` (nuovo): `TOKEN_ENV`, `TOKEN_MAX_LEN = 255`, `TOKEN_DIR_REL` (`.config/tollgate`, single source per hook e controllo), `TEMP_PREFIX = "board-token."` (D19), `default_token_path()`, `token_path(state)`, `TokenPathError`, `status`, `read`, `write`, `remove`, `check_value`.
  - `token_path`: fuori dai test il percorso vero; in modo di test solo `TOLLGATE_BOARD_TOKEN_FILE`, e `None` se la variabile, in forma lessicale (`abspath`) o risolta (`resolve()` del solo candidato), è il file vero, la sua cartella o un file dentro quella cartella. Il percorso vero si confronta solo in forma lessicale e come `Path.home().resolve()` + percorso fisso (D15): nessun `resolve()` né `lstat` sul percorso vero.
  - `status`: solo `lstat` di cartella e file, motivi `dir`, `owner`, `dir_mode` (cartella scrivibile da gruppo o altri), `symlink`, `not_file`, `owner`, `mode` (permessi oltre 0600).
  - `read`: `status`, poi `os.open(O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC)` e ricontrollo con `fstat`; valore in `ghcli.Secret`, `None` se vuoto o non UTF-8.
  - `write`: rifiuta un valore che `check_value` respinge (`ValueError` senza il valore), crea la cartella 0700, rifiuta con `TokenPathError` una cartella non sicura, cancella i resti `board-token.*`, `mkstemp(prefix="board-token.", dir=cartella)`, `fsync`, `os.replace` (sostituisce un collegamento senza seguirlo), temporaneo cancellato nel `finally` se `replace` non avviene.
  - `remove`: cancella file e resti; rifiuta una cartella che è un collegamento (vedi scostamenti).
- `bin/tollgate_core/board_cli.py` (nuovo): `token_set`, `token_status`, `token_check`, `token_remove` con le firme del brief. Righe di `status` esatte della decisione 4 (uscite 0, 1, 1). `check` fa `ensure_dirs`, crea `<stato>/tmp` 0700, chiama `ghcli.call(state, ["api", "--include", "rate_limit"], token=…)` (argv finale `api --hostname github.com --include rate_limit`), stampa `scope del token: …`, `il token ha scope in più (<elenco>): basta project`, esce 1 senza `project`. Ogni comando suggerito passa da `paths.program_command(db.BIN_PATH)` (D18).
- `bin/tollgate_core/cli.py`: sottoparser `board` (`dest="board_cmd"`) → `token` (`dest="board_token_cmd"`) → `set|status|check|remove`; dispatch `_board` subito dopo `models`, prima dell'apertura del DB (`set` con `getpass.getpass`, `remove` con `input`).
- `bin/tollgate_core/paths.py`: `TEST_ENVS` con `TOLLGATE_BOARD_TOKEN_FILE` e `TOLLGATE_BOARD_KICK`.
- `bin/tollgate_core/config.py`: `DEFAULTS["board"] = {"enabled": True}` (il tipo lo controlla `_set_key` come per ogni chiave); `MODEL_ALIASES` e avviso (mai errore) per ogni valore di `[review] models` che non è un alias, con valore e agente troncati a 80 caratteri e in `repr` (nessun a capo).
- `bin/tollgate_hooks/context.py`: `protected_roots` aggiunge `home/.config/tollgate` e `home.resolve()/.config/tollgate` (D15).
- `bin/tollgate_hooks/adapter.py` e `model.py`: `PreToolUse` di `Read` e `Grep` → `pre_read`, in `INPUT_EVENTS` e `CONTROL_EVENTS`. `pre_read` non entra in `_TARGET_KINDS` (D6).
- `bin/tollgate_checks/token_file.py` (nuovo): `CHECK` (`pre_read`, `pre_bash`, ordine 5), `TOKEN_MENTION` alla lettera della decisione 10, `names_token`, `reads_token_dir`; regola `token_file`.
- `bin/tollgate_checks/cli_calls.py`: `board` in `_COORDINATOR_ONLY`.
- `hooks/hooks.json`: matcher di `PreToolUse` con `Read|Grep`.
- `hooks/run`: uscita rapida di `PreToolUse` per `Read` e `Grep` subito dopo l'uscita anticipata delle letture, prima di `OFF` e della ricerca del repo (D7); percorso unito alla cartella corrente se relativo, `/./` e `//` compressi in un ciclo; Python parte solo se il testo contiene `.config/tollgate` o `board-token`.
- `skills/setup/SKILL.md`: passo 5 e frase finale «Non eseguire altri comandi oltre a `board token status` e non scrivere in `~/.claude/`.» (decisione 5). Nient'altro della skill è cambiato.
- `docs/uso/comandi.md`: sezione `/tollgate:setup` con il passo del token, i quattro comandi `board token` e il limite dichiarato («non è una cassaforte»).
- `tests/fakegh.py`: solo il ramo `rate_limit` (`_rate_limit`) con `X-Oauth-Scopes` dal dato `scopes`, dopo `api_flaky` e `api_status` (così un 401 si simula con `api_status`). `fakegh` non importa moduli di `bin/`: D4 non serve qui.

## Test

Nuovi: `tests/test_boardtoken.py` (20), `tests/test_board_cli.py` (16), `tests/test_check_token_file.py` (17). Cambiati: `test_wrapper.py` (4 test nuovi più il segnale `FAKE_SIGNAL` del finto `bin/tollgate`), `test_config.py` (3), `test_manifest.py` (riga 50 rovesciata, `Glob` resta fuori; `test_setup_skill_runs_only_token_status`), `test_check_cli_calls.py` (`test_board_coordinator_only`, anche il comando non analizzabile di D24), `test_skill_contract.py` (`test_setup_board_token_calls_exist`, terzo livello del parser), `test_hook_engine.py` (`PreToolUse-Read`/`-Grep` → `pre_read`, `PreToolUse-Glob` → `None`, `pre_read` in `INPUT_EVENTS` e `CONTROL_EVENTS`).

### RED
`python3 -B -m unittest tests.test_boardtoken tests.test_board_cli tests.test_check_token_file tests.test_wrapper tests.test_config tests.test_manifest tests.test_check_cli_calls tests.test_skill_contract tests.test_hook_engine` (con i test scritti e nessun codice):
```
Ran 241 tests in 179.148s
FAILED (failures=26, errors=5)
```
Gli errori sono gli import di `boardtoken`, `board_cli`, `token_file`; fra i fallimenti `test_board_coordinator_only` (`0 != 2`), `test_mapping` (`None != 'pre_read'`, `'pre_read' not found in (...)`), i test del wrapper e della skill. Coda dell'uscita in `W/task-2-red.log` (ho tagliato l'uscita con `tail -40`: ci sono solo le ultime righe).

Più tardi, per la correzione di `remove` su una cartella collegamento: `test_remove_does_not_follow_dir_link` con il controllo tolto → `FAILED (failures=1)` (il file nel bersaglio del collegamento veniva cancellato); con il controllo → `OK`.

### GREEN
- Stessi file più `tests.test_docs tests.test_layers tests.test_analysis_isolation tests.test_ghcli tests.test_criteria_p2`, `python3 -B`: 358 test, un solo fallimento, un mio errore nel test (`dashboard-token.ts` in `test_pretool_read_exits_before_python`: la decisione 10 (c) fa partire Python per il testo `board-token`, e Python poi ammette; tolto il caso). Dopo: `tests.test_wrapper` → `Ran 42 tests … OK`.
- `python3.11 -B -m unittest` dei file del task (senza wrapper): `Ran 248 tests … OK`.
- `claude plugin validate --strict .` → `✔ Validation passed`, uscita 0.
- Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `W/suite-task-2.log`:
```
== Python 3.11.16
Ran 4602 tests in 2502.296s
OK (skipped=16)
== Python 3.13.5
Ran 4602 tests in 2425.126s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log (`grep -aci unclosed` → 0), nessun `__pycache__` nel worktree.

## Scostamenti dal piano e perché

1. **`token_path` rifiuta anche un file dentro la cartella vera** (`~/.config/tollgate/altro`), non solo il file vero: altrimenti `write` creerebbe file nella cartella vera dell'utente (cautela «mai toccare la cartella»). Coperto in `test_test_mode_never_uses_real_path`.
2. **`remove` rifiuta una cartella che è un collegamento** (`TokenPathError`): senza, `unlink` passerebbe dal collegamento e cancellerebbe un file altrove. Test `test_remove_does_not_follow_dir_link` (RED/GREEN sopra). Con `dir_mode` o `owner` la cancellazione resta possibile.
3. **`write` rifiuta anche un valore che `check_value` respinge** (`ValueError` con il solo codice): difesa in più, `board_cli` controlla già prima.
4. **Il controllo Bash divide anche sul backtick**, oltre a spazi, virgolette e `<>|;&()`: è una virgoletta della shell, e `` `cat board-token` `` altrimenti passava. Nessun limite dichiarato cambia.
5. **`Read`/`Grep` con `~` o `~/…`**: il controllo espande la tilde prima di unire alla cartella corrente (come fa per Bash). Il wrapper non espande: il testo `.config/tollgate` c'è comunque.
6. **Il file «si chiama sempre `board-token`»** l'ho trattato come convenzione dei test, non come controllo nel codice: una variabile con un altro nome funziona.
7. **`docs/uso/comandi.md:196`** diceva «tollgate non lo controlla» per `[review] models`; con l'avviso della decisione 27 era falso, l'ho corretto in una frase. È fuori dalla sezione `/tollgate:setup` nominata nel brief.
8. In `test_board_cli.py` uso anche `tests/envgh.py` (del Task 1) per verificare che il token arrivi solo come `GH_TOKEN` del figlio (`gh_token: match`) e mai in un argomento; `fakegh` resta per gli scope.

## Cosa può andare storto, e il test che lo impedisce

- Il valore in un'uscita o in un'eccezione: `test_outputs_never_contain_token` (ogni comando, con errori e un 401 il cui messaggio contiene il token), `test_set_refusals`, `test_write_refuses_bad_value_without_showing_it`, `test_message_names_no_value`, `test_read_present` (la `repr` del `Secret`).
- La suite che legge, scrive o cancella il token vero: `test_test_mode_never_uses_real_path` (variabile assente, sul file vero, `/./`, collegamento al file, collegamento alla cartella, file nella cartella vera: `absent`, `read` `None`, `write`/`remove` `TokenPathError`, file e cartella intatti), `test_test_path_only_in_test_mode`, `test_set_refused_in_test_mode_without_variable`.
- Un collegamento che porta la scrittura altrove: `test_write_does_not_follow_symlink`, `test_write_refuses_unsafe_dir`, `test_remove_does_not_follow_dir_link`.
- Un file 0644 usato: `test_read_refuses_unsafe`, `test_status_unsafe_reasons`, `test_status_lines`.
- Il file cambiato tra controllo e apertura: `test_read_checks_descriptor` (collegamento: `O_NOFOLLOW`; 0644: `fstat`).
- Un temporaneo rimasto: `test_write_survives_leftover_temp`, `test_interrupted_write_leaves_no_temp`, `test_remove`.
- Il modello che legge il file con `Read`, `Grep` o `cat`: `CheckAloneTest` e `ThroughHookTest` di `test_check_token_file.py`, `test_pretool_read_naming_token_runs_python`, `test_edit_token_denied_as_protected`, `test_token_dir_in_both_lexical_forms_without_resolving_it`.
- Un comando normale negato per un nome simile: `test_bash_other_paths_allowed` (anche `~/.config/tollgate-old`), `test_read_other_files_allowed`, `test_pretool_read_exits_before_python`.
- Una pagina che promette più di ciò che ferma: `test_declared_limits_pass`, `test_pretool_grep_parent_exits_before_python` (con il collegamento di D5); la pagina dice «non è una cassaforte».
- Il setup che esegue altro: `test_setup_skill_runs_only_token_status` (nessun `<programma> …` oltre a `board token status` e al `board token set` mostrato all'utente), `test_setup_board_token_calls_exist`.

## Come ho garantito che nessun test tocchi il file vero

- Ogni test che arriva a `boardtoken`, a `board_cli`, al controllo o al wrapper sostituisce la cartella personale: `mock.patch.dict(os.environ, {"HOME": <temporanea>})` più `mock.patch.object(Path, "home", …)`; il wrapper riceve `HOME` temporanea nell'ambiente. Il token dei test sta in `<temporanea>/conf/board-token` via `TOLLGATE_BOARD_TOKEN_FILE`, con lo stato di test (sentinella).
- Il processo `bin/tollgate board token status` di `test_program_status_from_a_process` gira con `HOME`, stato e variabile temporanei.
- In modo di test `token_path` non fa `resolve()` né `lstat` sul percorso vero (D15), e `protected_roots` non risolve la cartella del token.
- Io non ho mai lanciato `bin/tollgate board …` fuori da un test, non ho guardato `~/.config/tollgate/` né `~/.config/gh/`, non ho usato `gh` vero né la rete; i comandi Bash dei test sono solo testo dato al controllo.
- Nessuna asserzione stampa il valore: i confronti col token sono `assertTrue(x == TOKEN, "…")` / `assertFalse(TOKEN in …, "…")`; le forme di token sono costruite a pezzi.

## Autorevisione

- Completezza rispetto al brief e a `carry.md` (D5, D6, D7, D8, D15, D18, D19, `pre_read` in entrambi gli elenchi, `dest` proprio del sottoparser, riga intera `board token status`): fatto.
- Strati: `boardtoken` e `board_cli` importano solo `tollgate_core` (`paths`, `ghcli`, `db`); `ghcli` non importa niente di nuovo; `config` (nel gate) non importa `boardtoken`. `test_layers` e `test_analysis_isolation` verdi.
- Nessun `tollgate board …` nudo nelle stringhe di `bin/` (`BareProgramInMessagesTest` verde).
- Il gate (`bin/tollgate_gate/`), `skills/` diversi da `setup`, `agents/`, `templates/`, `docs/profili/` non sono toccati.

## Dubbi

- `hooks/run`: l'uscita rapida aggiunge circa 10 ms a ogni `Read` e `Grep` di ogni sessione (misura dello scan, 0.3); non l'ho rimisurata.
- Un `Read` di un file qualunque il cui nome contiene `board-token` (`dashboard-token.ts`) fa partire Python (testo, come dice la decisione 10 (c)), che poi lo ammette: costo di un avvio di Python solo per quei nomi.
- Il passo 5 della skill descrive dove creare il token («nelle impostazioni per sviluppatori di GitHub, sotto **Tokens (classic)**») a parole mie, senza un percorso dell'interfaccia verificato.


## Fix round 1

Istruzioni: `task-2-fix-1.md`; revisione: `task-2-review.md`. Commit nuovo `f53b084` «tollgate C4a: protezione del file del token, correzioni del giro 1 di revisione (bash vecchio, cartella di configurazione collegata, lettura rigorosa)».

### Cosa ho cambiato

- **I1, `hooks/run`**: compressione senza barra rovesciata nella sostituzione, `P="${P//\/.\///}"; P="${P//\/\///}"`, con un commento sul perché. Test `test_pretool_compression_with_old_bash_semantics` (`tests/test_wrapper.py`): wrapper con `BASH_COMPAT=3.2`, i `Read` di `test_pretool_read_naming_token_runs_python` e i `Grep` su `<home>/.config/./tollgate`, `<home>/.config//tollgate`, `./tollgate` e `.//tollgate` da una cartella `.config`. Tutti fanno partire Python.
- **I2, cartella di configurazione collegata** (strada (a) del controller): `boardtoken.token_dir_forms()` dà la cartella del token in tre forme, cioè lessicale, con la cartella personale risolta e con la sola `~/.config` risolta (`(home / ".config").resolve() / "tollgate"`). La usano `token_file._token_dirs`, `Ctx.protected_roots` e `token_path`, che in modo di test rifiuta anche un percorso nella cartella reale raggiunta dal collegamento. Nessun `resolve()` né `lstat` sulla cartella del token o sul file (D15). Test: `ConfigLinkTest` in `tests/test_check_token_file.py` (`HOME` temporanea con `.config` collegata a un'altra cartella: `Read` del file reale, `Grep` sulla cartella reale e `Grep` con `path: tollgate` dalla cartella reale negati dal controllo; attraverso `run_hook` il `Read` è negato con `token_file` e l'`Edit` del file reale con `protected`, file intatto), `test_test_mode_refuses_real_dir_reached_by_config_link` in `tests/test_boardtoken.py`; in `test_token_dir_in_both_lexical_forms_without_resolving_it` c'è la terza forma.
- **m1, `boardtoken.read`**: `None` se il file supera `TOKEN_MAX_LEN` (più un a capo finale: mai troncato) o se il valore non passa `check_value` (vuoto, spazi, a capo interni, grana fine) o non è stampabile (NUL e altri caratteri di controllo). Test `test_read_refuses_bad_content` (3000 byte, 256 caratteri, vuoto, spazio interno, a capo interno, NUL, grana fine; 255 caratteri più a capo dà un `Secret`).
- **m2, `token_path`**: «sta sotto» la cartella vera, non solo «è figlio» (`<cartella vera>/sub/board-token` e `<cartella vera>/board-token/board-token` rifiutati). Se la variabile nomina il percorso vero in forma lessicale si esce prima di ogni `resolve()`: `test_test_mode_real_path_refused_without_resolving` sostituisce `Path.resolve` con un errore.
- **m3**: in `test_test_mode_never_uses_real_path` il caso `/./` è costruito per concatenazione, con un'asserzione che la stringa contenga davvero `/./`.
- **m4**: in modo di test una variabile con un ultimo componente diverso da `board-token` dà `None` (`test_test_mode_file_is_always_board_token`); il collegamento al file vero del test si chiama ora `l/board-token`, perché sia il controllo di `resolve()` a rifiutarlo e non il nome.
- **m5**: `test_declared_limits_pass` prende `cd ~/.config && grep -r . tollgate` e `tar -C ~/.config -c tollgate`; `test_pretool_grep_parent_exits_before_python` prende il collegamento al file (`Read <link>`), il collegamento alla cartella di configurazione (`Grep <link>/tollgate`) e la cartella corrente raggiunta da un collegamento alla cartella del token (`Grep` senza `path`). Questi tre il controllo in Python li nega (`path_forms` risolve il collegamento), ma il wrapper non lo fa partire: restano limiti della catena intera. Dopo I2 il caso «`~/.config` collegamento, percorso reale nominato» **non** è più un limite: il wrapper fa partire Python (il testo `.config/tollgate` o `board-token` c'è) e Python lo nega.
- **m7, `skills/setup/SKILL.md`** (solo il passo 5): con `symlink` o `mode` `board token set` riscrive il file; con `not_file`, `dir`, `dir_mode` o `owner` (del file o della cartella) va sistemato prima il percorso a mano.
- **m9, non fatto, e il motivo**: `_rate_limit` è già uniforme a `_api_status` e a `_ok` di `fakegh`, perché tutti e tre scrivono la riga di stato con `\n` e le intestazioni con `\r\n`. È la forma osservata del `gh` vero (V2, docstring di `tests/fakegh.py:16-18`). Passare a `\r\n` allontanerebbe il finto dal vero, e `ghcli._split_response` regge entrambe le forme. Lo segnalo al controller.
- **m11**: `test_status_dir_owner` (proprietario della cartella, `status` `owner` e `write` rifiutato). Il codice c'era già: il test è verde da subito.

### RED

`python3 -B -m unittest tests.test_boardtoken tests.test_check_token_file tests.test_wrapper.WrapperTest.test_pretool_compression_with_old_bash_semantics tests.test_wrapper.WrapperTest.test_pretool_grep_parent_exits_before_python`, prima delle correzioni (uscita intera in `W/task-2-fix-1-red.log`):
```
FAIL: test_read_refuses_bad_content (size=3000), (size=256), (size=9) x3, (size=12)
FAIL: test_test_mode_file_is_always_board_token
FAIL: test_test_mode_never_uses_real_path (value='…/.config/tollgate/board-token/board-token')
FAIL: test_test_mode_never_uses_real_path (value='…/.config/tollgate/sub/board-token')
FAIL: test_test_mode_real_path_refused_without_resolving
FAIL: test_test_mode_refuses_real_dir_reached_by_config_link
FAIL: test_real_path_denied_by_check (Read file reale), (Grep cartella reale), (Grep 'tollgate')
FAIL: test_real_path_denied_through_hook
FAIL: test_pretool_compression_with_old_bash_semantics (grep='…/.config/./tollgate'), (grep='…/.config//tollgate'), (grep='./tollgate'), (grep='.//tollgate')
FAILED (failures=19, errors=1)
```
L'unico `ERROR` di quella corsa era un mio difetto nel test: la riga `def` di `test_pretool_grep_parent_exits_before_python` era sparita mentre inserivo il test nuovo. L'ho ripristinata e il test è verde, sia prima sia dopo il codice (i casi m5 sono limiti che il wrapper aveva già).

### GREEN

Nessun «unclosed» nel log, nessun `__pycache__`.

- `python3 -B -m unittest tests.test_boardtoken tests.test_board_cli tests.test_check_token_file tests.test_wrapper tests.test_manifest tests.test_skill_contract tests.test_hook_engine tests.test_check_writes tests.test_check_bash tests.test_layers`: `Ran 304 tests in 106.328s`, `OK`.
- `python3.11 -B -m unittest tests.test_boardtoken tests.test_check_token_file`: `OK`.
- `claude plugin validate --strict .`: `✔ Validation passed`.
- Suite, `W/suite-task-2-fix-1.log`:
```
== Python 3.11.16
Ran 4610 tests in 5244.377s
OK (skipped=16)
== Python 3.13.5
Ran 4610 tests in 1963.842s
OK (skipped=14)
exit 0
```

### Limiti dichiarati finali (per la pagina d'uso del Task 10)

Il blocco ferma solo le letture che nominano il file del token o la sua cartella, dove tollgate è attivo (cartella corrente in un repo attivo, o sessione legata) e non è spento con `OFF`. Passano:
- un `Grep` o un `grep -r` da una cartella che contiene quella del token: la cartella personale, `~/.config`, `/`, anche scritta `../..`; un `Grep` senza `path` da una di quelle cartelle;
- un glob (`cat ~/.config/toll*/*`);
- un percorso Bash che passa da un'altra cartella con `..` (`grep -r x ~/.config/git/../tollgate`), o un `Grep` con quel percorso (il wrapper confronta solo il testo, con `/./` e `//` compressi);
- un nome con le maiuscole cambiate su un disco che non le distingue (`~/.Config/Tollgate/BOARD-TOKEN` su macOS);
- il nome relativo in due parole: `cd ~/.config && grep -r . tollgate`, `tar -C ~/.config -c tollgate`;
- un collegamento al file del token letto con `Read <collegamento>`;
- un collegamento alla cartella del token letto con `Grep <collegamento>` o con Bash (`cat <collegamento>/x`);
- un collegamento alla cartella di configurazione seguito dal nome della cartella del token (`Grep <collegamento>/tollgate`);
- un `Grep` senza `path` con la cartella corrente raggiunta da un collegamento alla cartella del token;
- un collegamento fatto in più passi;
- un comando offuscato (virgolette in mezzo ai nomi: `cat ~/.con"fig"/toll"gate"/boa"rd-tok"en`);
- un programma che il modello scrive e lancia (`python3 -c` che costruisce il percorso a pezzi);
- uno strumento MCP che legge file, o uno strumento che esegue comandi e non passa dal matcher di `PreToolUse`;
- l'ambiente dello svuotatore in `/proc/<pid>/environ` mentre gira (`cat /proc/1/environ`);
- un `PATH` cambiato prima di `board sync` o `board token check`;
- una sessione non legata la cui cartella corrente non è in un repo attivo (D6).

Le difese vere restano due: i permessi 0600 tengono fuori gli altri utenti della macchina, e il token ha il solo scope `project`.

Chiuso in questo giro, quindi **non** più un limite: `~/.config` collegamento a un'altra cartella con il file o la cartella nominati per il percorso reale (I2), e le forme `/./` e `//` con un bash vecchio (I1).

### Dubbi

- I1 è provato con l'emulazione `BASH_COMPAT=3.2` di bash 5.2, non con un bash 3.2 vero.
- La terza forma di I2 costa un `resolve()` di `~/.config` a ogni `Read`/`Grep` che arriva a Python (solo quelli che nominano il token: gli altri escono dal wrapper) e a ogni chiamata di `protected_roots` (controlli di `Edit`/`Write` e di Bash), come già `home.resolve()`.
- m9 non è fatto: il motivo è sopra.


## Fix round 2

Istruzioni: `task-2-fix-2.md` nella versione riscritta (il limite si chiude nel wrapper); ri-revisione: `task-2-rereview-1.md`. Commit nuovo `04bfed9` «tollgate C4a: protezione del file del token con la cartella di configurazione collegata, anche per Grep (giro 2 di revisione)».

**Correzione al giro 1.** Nel «Fix round 1» avevo scritto che dopo I2 il caso «`~/.config` collegamento, percorso reale nominato» non era più un limite. Era vero solo per `Read` del file ed `Edit`. Il `Grep` sulla cartella reale (`<dotfile>/tollgate`) usciva dal wrapper prima di Python, e nessun test passava dal wrapper vero. Lo chiude questo giro.

### Cosa ho cambiato

- **`hooks/run`, uscita rapida di `Read` e `Grep`**: dopo il confronto con `.config/tollgate` e `board-token`, un percorso (già unito alla cartella corrente e compresso) che contiene `/tollgate` esce solo se `"${HOME:-}/.config"` **non** è un collegamento (`[ -L … ]`, test interno di bash, nessun processo in più). Altrimenti decide Python, che conosce la forma reale della cartella (`token_dir_forms`). Chi non ha la cartella collegata non paga niente in più.
- **Test dal wrapper vero** (`tests/test_wrapper.py`):
  - `test_pretool_linked_config_real_path_runs_python`: `HOME` temporanea con `.config` collegata a `<tmp>/dotfile`. Cinque casi, con la semantica di bash 5.2 e con `BASH_COMPAT=3.2`: `Grep` sulla cartella reale, `Grep` con `path: tollgate` da `<dotfile>`, `Grep` senza `path` con la cartella corrente nella cartella reale, `Read` di un altro file nella cartella reale, `Grep` su `<dotfile>/./tollgate`. In tutti Python parte (un repo attivo nel registro fa proseguire le cartelle correnti fuori dal repo fino a Python).
  - `test_linked_config_real_path_denied_by_whole_chain`: **wrapper vero e programma vero** (`bin/` del repo). Dal repo attivo del test, il `Grep` con `output_mode: content` sulla cartella reale e il `Read` del file reale escono con 2 e il messaggio del token delle bacheche. Il programma nega prima di ogni lettura.
  - `test_pretool_tollgate_dir_costs_nothing_without_linked_config` (controllo opposto): con `.config` cartella vera, un `Read` in `<tmp>/tollgate/src/a.py` e un `Grep` su `<tmp>/tollgate` escono dal wrapper senza Python, anche con `BASH_COMPAT=3.2`.
  - `test_pretool_linked_home_needs_nothing_more` (limite vicino, provato): con la cartella personale stessa collegata, il percorso reale contiene ancora `.config/tollgate` e Python parte. Non è un limite.
  - `test_pretool_without_home_is_a_declared_limit` (limite vicino, provato e dichiarato): senza `HOME` nell'ambiente il wrapper si ferma già alla riga dello stato (`set -u`, `hooks/run:9`) con un'uscita che non è 2, prima di ogni controllo. Vale per ogni controllo di tollgate, non solo per questo. Il codice di prima, non toccato.
- **`tests/test_check_token_file.py`**: `test_real_path_denied_through_hook` diventa `test_real_path_denied_by_run_hook`, con una docstring che dice che passa da `run_hook` in processo e rimanda al test della catena intera.

### RED

`python3 -B -m unittest` dei tre test nuovi del wrapper, prima della correzione (uscita intera in `W/task-2-fix-2-red.log`):
```
FAIL: test_pretool_linked_config_real_path_runs_python … (10 casi: i 5 casi × compat {} e 3.2)
FAIL: test_linked_config_real_path_denied_by_whole_chain (tool='Grep')
Ran 3 tests in 0.609s
FAILED (failures=11)
```
Il `Read` del file reale della catena intera era già negato (il testo `board-token` c'è). Il controllo opposto era verde già prima, ed è giusto: protegge da un allargamento sbagliato.

Prima della correzione, nei cinque casi in cui la cartella corrente è fuori dal repo, il test sbagliava in un altro modo: senza un repo attivo nel registro il wrapper esce comunque al passo 3. L'ho corretto con `register_active(self.repo)` prima di toccare il wrapper. Il RED sopra è quello giusto: i casi falliscono per l'uscita rapida.

### GREEN

- `python3 -B -m unittest tests.test_wrapper tests.test_check_token_file tests.test_boardtoken tests.test_manifest`: `Ran 161 tests in 30.993s`, `OK`.
- `python3.11 -B -m unittest tests.test_wrapper`: `OK`.
- Suite, `W/suite-task-2-fix-2.log`:
```
== Python 3.11.16
Ran 4615 tests in 2320.222s
OK (skipped=16)
== Python 3.13.5
Ran 4615 tests in 2193.317s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log, nessun `__pycache__`.

### Chiuso (la catena intera nega)

- `Read`, `Grep` ed `Edit`/`Write` che nominano il file del token o la sua cartella con `~`, `$HOME`, assoluti o relativi, con `/./` e `//` (anche con bash 3.2).
- Gli stessi con `~/.config` raggiunta da un collegamento e il percorso **reale** nominato: `Read` del file, `Read` di un altro file nella cartella reale, `Grep` sulla cartella reale, `Grep` con `path: tollgate` dalla cartella reale (dove tollgate è attivo), `Grep` senza `path` dalla cartella reale (dove tollgate è attivo), `Edit` del file reale.
- La cartella personale raggiunta da un collegamento, con il percorso reale nominato.
- Bash con una parola che nomina i componenti della cartella o il nome del file, anche dentro redirezioni, `$(…)`, backtick e comandi non analizzabili.

### Limiti dichiarati finali (per la pagina d'uso del Task 10)

Il blocco ferma solo le letture che nominano il file del token o la sua cartella, dove tollgate è attivo (cartella corrente in un repo attivo, o sessione legata) e non è spento con `OFF`. Passano:
- un `Grep` o un `grep -r` da una cartella che contiene quella del token: la cartella personale, `~/.config`, `/`, anche scritta `../..`; un `Grep` senza `path` da una di quelle cartelle;
- un glob (`cat ~/.config/toll*/*`);
- un percorso che passa da un'altra cartella con `..` (`grep -r x ~/.config/git/../tollgate`, e lo stesso percorso in un `Grep`: il wrapper confronta solo il testo);
- un nome con le maiuscole cambiate su un disco che non le distingue (`~/.Config/Tollgate/BOARD-TOKEN` su macOS);
- il nome relativo in due parole in Bash: `cd ~/.config && grep -r . tollgate`, `tar -C ~/.config -c tollgate`;
- un collegamento al file del token letto con `Read <collegamento>`;
- un collegamento alla cartella del token letto con `Grep <collegamento>` o con Bash (`cat <collegamento>/x`);
- un collegamento alla cartella di configurazione seguito dal nome della cartella del token (`Grep <collegamento>/tollgate`), quando `~/.config` è una cartella vera;
- un `Grep` senza `path` con la cartella corrente raggiunta da un collegamento alla cartella del token;
- un collegamento fatto in più passi;
- un comando offuscato (virgolette in mezzo ai nomi: `cat ~/.con"fig"/toll"gate"/boa"rd-tok"en`);
- un programma che il modello scrive e lancia (`python3 -c` che costruisce il percorso a pezzi);
- uno strumento MCP che legge file, o uno strumento che esegue comandi e non passa dal matcher di `PreToolUse`;
- l'ambiente dello svuotatore in `/proc/<pid>/environ` mentre gira (`cat /proc/1/environ`);
- un `PATH` cambiato prima di `board sync` o `board token check`;
- una sessione non legata la cui cartella corrente non è in un repo attivo (D6);
- un ambiente degli hook senza `HOME`: il wrapper si ferma prima di ogni controllo di tollgate.

Le difese vere restano due: i permessi 0600 tengono fuori gli altri utenti della macchina, e il token ha il solo scope `project`.

### Dubbi

- Con `~/.config` collegamento, ogni `Read`/`Grep` il cui percorso contiene `/tollgate` (per esempio un checkout che si chiama `tollgate`, come questo repo) fa partire Python: costa un avvio di Python solo per chi ha la cartella collegata, come deciso.
- Il comportamento senza `HOME` viene da `set -u` alla riga 9 di `hooks/run`, che non è di questo task: l'ho provato e dichiarato, non cambiato.
- Su un bash 3.2 vero non ho potuto provare: solo con `BASH_COMPAT=3.2`.
