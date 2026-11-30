# Task 2: revisione (commit `2dd6b8e` su `85e54b3`)

Revisore: Fable. Sola lettura. Letti: regole, brief, report, pacchetto di revisione per intero, decisioni 3, 4, 5, 6, 10, 22, 27, 32, `carry.md` (Task 2), scan pre-flight (0.3, D5, D6, D7), `suite-task-2.log`, `task-2-red.log`.

Sonde fatte (tutte su una copia `git archive 2dd6b8e` in una cartella `/tmp/tollgate-rev-*` resa repo, con `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, nessuna rete, nessun `gh`; cartella cancellata alla fine):

1. La compressione di `/./` e `//` del wrapper con `BASH_COMPAT=3.2`, `BASH_COMPAT=4.2` e `shopt -s compat42` (rischio: bash vecchio su macOS).
2. Wrapper (solo il tratto fino all'uscita rapida) contro `token_file.reads_token_dir` su 64 forme di percorso (rischio: il wrapper fa uscire un caso che Python negherebbe).
3. `~/.config` raggiunta da un collegamento, con il token leggibile dal percorso reale (rischio: limite non dichiarato).
4. `boardtoken.read` su file troppo lungo, con a capo interno, con NUL, vuoto; `token_path` in modo di test con percorsi dentro la cartella vera (finta, sotto la `HOME` temporanea).
5. `board token set|status|remove` su un terminale finto (pty) e da pipe, in modo reale con `HOME` temporanea.
6. `config.load_config_text` con valori non stringa in `review.models` (rischio: `value[:80]` su un intero). Esito: `ConfigError` prima dell'avviso, nessun problema.
7. Lettura mirata fuori dal diff: `hooks/run:1-64` (`json_str`), `runner.py:215-325` (flusso di `pre_read`, `CONTROL_EVENTS`), `_common.py` (`path_forms`, `_inside`, `is_protected_path`), `bash_rules.py:36-47`, `ghcli.call`, `paths.test_env`, `skills/setup/SKILL.md` (riga **Programma**).

### Aderenza

- ✅ Decisione 3: percorso fisso, cartella 0700 e file 0600 (sonda 5: `.config/tollgate` 0700, file 0600, `~/.config` creata con la umask), `status` solo `lstat` (`test_status_unsafe_reasons` sostituisce `open` e `os.open`), i sei motivi, `read` con `O_RDONLY|O_NOFOLLOW` (più `O_NONBLOCK|O_CLOEXEC`) e ricontrollo con `fstat` (`boardtoken.py:118-140`).
- ✅ Modo di test: senza la variabile `absent`, `write` e `remove` sollevano `TokenPathError`; forma lessicale e risolta del candidato confrontate con il percorso vero lessicale e con `Path.home().resolve()` più il percorso fisso (D15): nessun `resolve()` né `lstat` sul percorso vero. `protected_roots` e `_token_dirs` aggiungono le due forme lessicali; verificato che nessun consumatore (`_inside`, `is_protected_path`, `_removes_protected_form`) tocca il disco sulle radici.
- ✅ Decisione 4: `set` rifiuta senza terminale prima di chiedere, `getpass`, i quattro rifiuti, l'avviso `not_classic`, `mkstemp` con prefisso `board-token.` (D19), `os.replace`, temporaneo cancellato nel `finally`; le tre righe esatte di `status` con uscite 0, 1, 1; `check` con `ensure_dirs`, `<stato>/tmp` 0700, `x-oauth-scopes` in minuscolo e `api` in testa (D8), avviso degli scope in più, uscita 1 senza `project`; `remove` con terminale e conferma; `board` in `_COORDINATOR_ONLY`; nessun DB creato (sonda 5: nessun file di stato nasce con `set`, `status`, `remove`).
- ✅ Il valore non esce: nessun messaggio di `boardtoken` o `board_cli` contiene il valore; `check` stampa solo classe d'errore e stato HTTP; il token passa solo come `GH_TOKEN` del figlio (`test_check_passes_token_only_in_child_env`). Sonda 5: il valore non compare sul terminale.
- ✅ Requisito del revisore del Task 1: un file vuoto o di soli spazi dà `None` (`boardtoken.py:140`, `test_read_absent_and_empty`, sonda 4).
- ✅ Decisione 10 (a) e (b): `TOKEN_MENTION` alla lettera, eventi `pre_read` e `pre_bash`, ordine 5, `path_forms`, espansione di `~`, `$HOME`, `${HOME}`, compressione; `pre_read` in `INPUT_EVENTS` e `CONTROL_EVENTS`, fuori da `_TARGET_KINDS` (D6); D5 e D6 nei test come deciso.
- ❌ Decisione 10 (c), «il wrapper non deve far uscire un caso che Python negherebbe»: con il bash di serie di macOS la compressione di `/./` e `//` non funziona e il wrapper fa uscire casi che il piano vuole negati (Important 1).
- ❌ «I limiti dichiarati sono tutti in `test_declared_limits_pass`; una protezione che promette più di ciò che fa è un difetto»: c'è un limite non dichiarato quando `~/.config` è un collegamento (Important 2), e mancano alcune forme all'elenco (Minor 5).
- ✅ D7: uscita rapida prima di `OFF` e della ricerca del repo; un percorso che nomina il token segue i passi normali (`OFF` compreso, test).
- ✅ Decisione 5: passo 5 con il solo `board token status`, frase finale giusta, la riga **Programma** c'è già nella skill; nient'altro della skill è cambiato.
- ✅ Decisioni 6, 27, 32: `[board] enabled`, avviso (mai errore) su `review.models`, le due variabili in `TEST_ENVS`.
- ✅ D18 (`program_command` in ogni messaggio), D4 (`fakegh` non importa `bin/`), `dest` propri del sottoparser, riga intera `board token status` nel test della skill.
- ✅ Strati, file «che non cambiano», repo pubblico: nel diff nessun nome utente, host o forma di token (0 righe con `/usr/bin/grep`); le forme di token dei test sono costruite a pezzi.
- ✅ Scostamenti 2, 3, 4, 5, 7, 8: ragionevoli e coperti da test. Scostamento 1 incompleto (Minor 2), scostamento 6 contro il testo della decisione 3 (Minor 4).
- ⚠️ Non verificabile da qui: `claude plugin validate --strict` (solo dichiarato); il comportamento di un bash 3.2 vero (provato con l'emulazione `BASH_COMPAT`/`compat42` di bash 5.2); l'ordine dei campi nell'input degli hook di Claude Code, su cui `json_str` conta già da prima («prima occorrenza»); l'elenco completo dei limiti nella pagina d'uso, che la decisione 22 mette in `docs/uso/bacheche.md` (Task 10).
- Evidenze: `suite-task-2.log` conferma 4602 test verdi su 3.11 e 3.13, `exit 0`, nessun avviso. Il RED è solo una coda (Minor 10).

### Punti di forza

- `boardtoken` è piccolo e leggibile, con una sola funzione che legge il valore; l'ordine in `write` è giusto (controllo della cartella prima di cancellare i resti, `fsync`, `replace`, pulizia nel `finally`).
- `remove` che rifiuta una cartella collegamento (scostamento 2) chiude un caso vero, con RED e GREEN.
- I test non possono stampare il valore: confronti con `assertTrue(x == TOKEN, "…")`, mai l'ambiente in un messaggio.
- Il controllo Bash sul testo grezzo copre redirezioni, comandi non analizzabili e backtick; i falsi positivi tipici (`dashboard-token.ts`, `~/.config/tollgate-old`, `ls ~/.config`) sono provati.
- `test_pretool_read_exits_before_python` prova anche un `pattern` che contiene `"path": "…"`: `json_str` non si fa ingannare (ricontrollato sul codice).
- Il test del terminale finto conferma il giro intero: niente eco, niente stato creato.

### Rilievi

#### Critical

Nessuno.

#### Important

**1. `hooks/run:87-89`: su bash 4.2 o precedente (il `/bin/bash` 3.2 di macOS) la compressione produce `\/` e il wrapper fa uscire letture che Python negherebbe.**
`P="${P//\/.\//\/}"; P="${P//\/\//\/}"` sta tra virgolette doppie: fino a bash 4.2 la stringa di sostituzione non subisce la rimozione delle virgolette, quindi `/h/.config/./tollgate` diventa `/h/.config\/tollgate`, il testo `.config/tollgate` non c'è più e il wrapper esce con 0. Sonda 1: con `BASH_COMPAT=3.2`, `BASH_COMPAT=4.2` e `compat42` l'esito è `EXIT0`; con bash 5.2 è giusto. Sonda 2, con l'emulazione: `Grep` e `Read` su `<home>/.config/./tollgate`, `<home>/.config//tollgate`, `./tollgate` e `.//tollgate` da `~/.config` escono dal wrapper mentre Python li nega. Sono proprio le forme che la decisione 10 (c) e `test_pretool_read_naming_token_runs_python` vogliono negate; un `Grep` con `output_mode: content` sulla cartella mostra il token. Lo shebang è `#!/usr/bin/env bash` e il progetto considera macOS (la decisione 10 lo nomina, `iso_of` ha il ramo BSD). Il `Read` del file resta coperto dal testo `board-token`.
Correzione: sostituzione senza barra rovesciata, `P="${P//\/.\///}"; P="${P//\/\///}"` (provata: stesso esito con bash 5.2 e con `BASH_COMPAT=3.2`). Aggiungere un test che lancia il wrapper con `BASH_COMPAT=3.2` nell'ambiente sui casi di `test_pretool_read_naming_token_runs_python` (prima rosso, poi verde). Da confermare su un bash 3.2 vero quando c'è l'occasione.

**2. `bin/tollgate_checks/token_file.py:31-34`, `bin/tollgate_hooks/context.py:90-92`: limite non dichiarato quando `~/.config` è un collegamento.**
Le radici sono solo `home/.config/tollgate` e `home.resolve()/.config/tollgate`. Se `~/.config` è un collegamento (per esempio a una cartella di dotfile), il token è usabile (`status` dà `present`: `_dir_problem` guarda solo la cartella del token), ma il percorso reale non sta sotto nessuna delle due radici. Sonda 3: `Read <reale>/.config/tollgate/board-token` e `Grep` su `<reale>/.config/tollgate` sono **ammessi** da Python (il wrapper fa partire Python perché il testo c'è), e `Edit`/`Write` su quel percorso non sono protetti; lo stesso testo in Bash è negato. La lettura **nomina** file e cartella, quindi la frase della pagina («il modello non legge il file del token né la sua cartella nominandoli con `Read`, `Grep`…», `docs/uso/comandi.md:142`) qui promette più di ciò che il codice fa, e il caso non è tra i limiti di `test_declared_limits_pass`. È un effetto di D15 applicato anche fuori dal modo di test.
Correzione, a scelta del controller: (a) chiudere aggiungendo una terza forma che risolve solo la cartella madre, `(home / ".config").resolve() / "tollgate"`, in `_token_dirs` e in `protected_roots` (nessun `resolve()` né `lstat` sulla cartella del token: D15 resta rispettato; costo un `lstat` di `~/.config`); oppure (b) dichiararlo: caso in `test_declared_limits_pass`, riga nella pagina d'uso del Task 10 e nella frase di `comandi.md`. Così com'è non è né chiuso né dichiarato.

#### Minor

1. `bin/tollgate_core/boardtoken.py:131-140`: `read` non applica `check_value`. Sonda 4: un file di 3000 byte dà un `Secret` troncato a 1022 caratteri; un valore con a capo interno, spazio o NUL diventa un `Secret` (con NUL `subprocess` solleva `ValueError`, che `ghcli.call` non prende). Riguarda solo un file scritto a mano, ma `read` è l'unica porta: dare `None` se `check_value` rifiuta o se il file supera `TOKEN_MAX_LEN`.
2. `boardtoken.py:59-63`: lo scostamento 1 copre solo i figli diretti della cartella vera (`form.parent in dirs`). Sonda 4: `<cartella vera>/sub/board-token` è accettato, e `write` creerebbe file nella cartella vera. Usare «sta sotto» invece di «è figlio». In più `Path(raw).resolve()` è calcolato prima del confronto lessicale: se la variabile nomina già il percorso vero conviene uscire senza risolvere.
3. `tests/test_boardtoken.py:287`: `str(real.parent / "." / "board-token")` è uguale a `str(real)` (pathlib toglie il `.`), quindi il caso `/./` che il report dichiara non è provato. Costruire la stringa per concatenazione (il codice lo regge: sonda 4).
4. Scostamento 6: la decisione 3 dice «il file si chiama sempre `board-token`», il codice accetta qualunque nome. In modo di test `write`, `remove` e `read` agiscono sul file che la variabile nomina, qualunque sia; imporre il nome (`None` altrimenti) costa una riga e restringe il raggio.
5. `tests/test_check_token_file.py:115-132`, `tests/test_wrapper.py:363-374`: limiti veri che mancano all'elenco. Dalla sonda 2: collegamento al **file** (`Read <link>`), collegamento a `~/.config` (`<link>/tollgate`), cartella corrente raggiunta da un collegamento. Dalla lettura della regola: il nome relativo in due parole, `cd ~/.config && grep -r . tollgate` o `tar -C ~/.config -c tollgate` (ammessi, mentre il `Grep` con `path: tollgate` da `~/.config` è negato). Aggiungerli al test e passarli al Task 10 per la pagina.
6. `tests/test_wrapper.py`: nessun test fa girare il wrapper con la semantica di un bash vecchio; va aggiunto con la correzione dell'Important 1.
7. `skills/setup/SKILL.md:25`: il motivo `owner` vale sia per il file sia per la cartella (`boardtoken.py:77` e `:89`), ma il testo lo mette solo tra i casi «sistema prima la cartella»; con `not_file` per una cartella al posto del file `board token set` non «riscrive il file» (rifiuta). Due parole in più bastano. La `description` del frontmatter non nomina il passo del token.
8. `bin/tollgate_core/board_cli.py:20` e `:102`: `CONFIRM` accetta anche `si` (la decisione 4 dice `sì`); il rifiuto senza terminale di `remove` va su `out`, quello di `set` su `err` (imposto dalla firma del piano, senza `err`). Nota: «il modello non ha un terminale» non regge contro un pseudo-terminale creato da Bash; l'effetto è solo cancellare o sostituire il token, mai leggerlo.
9. `tests/fakegh.py:167`: la riga di stato di `_rate_limit` finisce con `\n`, le intestazioni con `\r\n`; uniformare a `_api_status`.
10. Evidenze: `task-2-red.log` ha solo le ultime 40 righe; il costo dell'uscita rapida non è stato rimisurato (ora quattro `awk` per ogni `Read`: `json_str tool_name` gira due volte, `hooks/run:49` e `:80`).
11. `tests/test_boardtoken.py:108-122`: `test_status_owner` prova il proprietario del solo file; quello della cartella (`_dir_problem`, `boardtoken.py:76-77`) non ha un test.

Fuori dal task, da tenere a mente: `expansion_json` in `hooks/run` usa lo stesso costrutto tra virgolette (`"${m//\\/\\\\}"`) e ha lo stesso difetto con bash 4.2 o precedente; gli strumenti che eseguono comandi ma non sono nel matcher di `PreToolUse` non passano da nessun controllo Bash, quindi nemmeno da questo.

### Valutazione

**Qualità del task:** Da correggere

**Motivo:** il nucleo (`boardtoken`, `board_cli`, test, cautele sul file vero) è solido e verificato anche con sonde, ma la protezione del file ha due buchi rispetto a ciò che il piano promette: su bash 4.2 o precedente il wrapper fa uscire le forme `/./` e `//` che Python nega, e con `~/.config` collegamento una lettura che nomina il file passa senza essere un limite dichiarato. Sono correzioni piccole (due righe nel wrapper con un test, una radice in più o una dichiarazione).
