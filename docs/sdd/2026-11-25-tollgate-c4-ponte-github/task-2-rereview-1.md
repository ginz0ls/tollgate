# Task 2: ri-revisione del giro di correzione 1 (commit `f53b084` su `2dd6b8e`)

Ri-revisore: Fable. Sola lettura. Letti: `rereview-rules.md`, `task-2-review.md`, `task-2-fix-1.md`, «Fix round 1» di `task-2-report.md`, il diff `review-2dd6b8e..f53b084.diff` (una volta). I numeri di riga sono quelli di `f53b084`.

Sonde (su una copia `git archive f53b084` in `/tmp/tollgate-rev-*` resa repo, `GIT_CONFIG_GLOBAL=/dev/null`, `HOME` e `TOLLGATE_STATE` temporanei, nessuna rete; cartelle cancellate alla fine):

- S1. La sostituzione nuova di `hooks/run:90` con bash 5.2, `BASH_COMPAT=3.2` e `BASH_COMPAT=4.2`: `/h/.config/./tollgate//x/.//y` diventa `/h/.config/tollgate/x/y` in tutti e tre i casi.
- S2. Il wrapper vero (`bash -x hooks/run PreToolUse`) con una `HOME` temporanea in cui `.config` è un collegamento a `<tmp>/dotfile`: `Grep` con `path: <tmp>/dotfile/tollgate` e `Grep` con `path: tollgate` da `<tmp>/dotfile` arrivano a `exit 0` di `hooks/run:92`, cioè escono prima di Python.
- S3. Lettura mirata: `tests/fakegh.py:148,167,187` (righe di stato), `tests/hookkit.py:110-113` (`Lab.hook` chiama `runner.run_hook` in processo, senza wrapper), `boardtoken.write` e `_status_at`.

### Verdetti sui rilievi

**I1. `hooks/run`: compressione di `/./` e `//` che su bash ≤ 4.2 produce `\/`.** INDIRIZZATO.
`hooks/run:88-90`: `P="${P//\/.\///}"; P="${P//\/\///}"`, senza barra rovesciata nella sostituzione, con il commento sul perché. S1 conferma lo stesso esito con le tre semantiche. Test `tests/test_wrapper.py:364-381` (`test_pretool_compression_with_old_bash_semantics`): wrapper con `BASH_COMPAT=3.2`, i quattro `Grep` (`/./`, `//`, `./tollgate`, `.//tollgate`) erano rossi nel RED e ora fanno partire Python. I quattro `Read` dello stesso test contengono `board-token` e passano comunque: non discriminano, ma non fanno danno. Resta da confermare su un bash 3.2 vero (già detto nella revisione e nel report).

**I2. Cartella di configurazione raggiunta da un collegamento: `Read`/`Grep`/`Edit` per il percorso reale negati.** NON INDIRIZZATO per il `Grep` (indirizzato per `Read` ed `Edit`).
- Fatto e giusto: la terza forma è in `bin/tollgate_core/boardtoken.py:42-49` (`token_dir_forms`: `(home / ".config").resolve() / "tollgate"`, nessun `resolve()` né `lstat` sulla cartella del token o sul file), usata da `bin/tollgate_checks/token_file.py:34`, `bin/tollgate_hooks/context.py:92` e `token_path` (`boardtoken.py:70-71`). Il controllo in Python nega i tre casi (`tests/test_check_token_file.py:228-234`); `Read` del file reale ed `Edit` del file reale sono negati attraverso `run_hook` (`:236-246`).
- Difetto che resta: il wrapper. `hooks/run:92` lascia arrivare a Python solo un percorso che contiene come testo `.config/tollgate` o `board-token`. Il percorso reale della **cartella** (`<dotfile>/tollgate`) non contiene né l'uno né l'altro, a meno che la cartella reale si chiami proprio `.config`. S2: `Grep` su `<tmp>/dotfile/tollgate` e `Grep` con `path: tollgate` da `<tmp>/dotfile` escono con 0 prima di Python. Con `output_mode: content` quel `Grep` mostra il token: è lo stesso caso della sonda 3 della revisione, ancora aperto sulla catena intera.
- Nessun test lo vede: i due `Grep` di `ConfigLinkTest` chiamano `token_file.decide` direttamente, e `test_real_path_denied_through_hook` usa `Lab.hook`, che non passa dal wrapper (`tests/hookkit.py:110-113`) e prova solo il `Read`.
- Il report lo dichiara chiuso («Dopo I2 il caso … non è più un limite: il wrapper fa partire Python (il testo `.config/tollgate` o `board-token` c'è)»): vale per il `Read` del file, non per il `Grep` sulla cartella. Così il caso non è né chiuso né nell'elenco dei limiti che va al Task 10.
- Strade, a scelta del controller: (a) chiuderlo nel wrapper a costo zero per gli altri: se `$HOME/.config` è un collegamento (`[ -L "$HOME/.config" ]`, un test interno di bash), non uscire quando il percorso contiene `/tollgate`; con un test in `tests/test_wrapper.py` che passa dal wrapper vero (`Grep` sulla cartella reale e `Grep` con `path: tollgate` dalla cartella reale: Python parte). Non allargare il testo a `*/tollgate*` per tutti: un repo che si chiama `tollgate` farebbe partire Python a ogni `Read`. (b) dichiararlo: caso in `test_pretool_grep_parent_exits_before_python`, riga nell'elenco dei limiti («`~/.config` collegamento: `Grep` sulla cartella reale del token»), frase del report corretta.

**m1. `boardtoken.read` rigorosa.** INDIRIZZATO.
`boardtoken.py:146-153`: `None` oltre `TOKEN_MAX_LEN + 2` byte (mai troncato), poi `check_value` come rifiuto e `isprintable()` (NUL e caratteri di controllo). Test `tests/test_boardtoken.py:159-168` (3000 byte, 256, vuoto, spazio, a capo interno, NUL, grana fine; 255 più a capo dà un `Secret`).

**m2. «Sta sotto» e uscita senza risolvere.** INDIRIZZATO.
`boardtoken.py:52-53` (`_under`), `:68-69` (uscita lessicale prima di `token_dir_forms` e di ogni `resolve()`), `:70-71`. Test `tests/test_boardtoken.py:308-312` (`Path.resolve` sostituito con un errore) e i due valori nuovi in `test_test_mode_never_uses_real_path` (`…/board-token/board-token`, `…/sub/board-token`).

**m3. Caso `/./` per concatenazione.** INDIRIZZATO. `tests/test_boardtoken.py:342-343`, con `assertIn("/./", dotted)`.

**m4. Nome fisso `board-token` in modo di test.** INDIRIZZATO. `boardtoken.py:66-67`; test `tests/test_boardtoken.py:300-306`; il collegamento del test rinominato `l/board-token` perché a rifiutarlo sia `resolve()` e non il nome.

**m5. Limiti mancanti nei test.** INDIRIZZATO per i casi chiesti; l'elenco finale è però incompleto per il caso di I2.
`tests/test_check_token_file.py:126-127` (`cd ~/.config && grep -r . tollgate`, `tar -C ~/.config -c tollgate`); `tests/test_wrapper.py:395-408` (collegamento al file, collegamento alla cartella di configurazione seguito da `tollgate`, cartella corrente raggiunta da un collegamento). I tre casi del wrapper sono limiti veri della catena (Python li negherebbe ma non parte) e il commento lo dice. L'elenco «Limiti dichiarati finali» del report va corretto secondo la strada scelta per I2.

**m7. Testo del passo 5 della skill.** INDIRIZZATO. `skills/setup/SKILL.md:25`: `symlink` o `mode` riscritti da `set`; `not_file`, `dir`, `dir_mode`, `owner` (del file o della cartella) a mano. Coerente con `boardtoken.write` (`os.replace` sostituisce il collegamento; `IsADirectoryError` dà il rifiuto). Solo il passo 5 è cambiato.

**m9. Riga di stato di `_rate_limit` in `fakegh`.** NON INDIRIZZATO per scelta, e il motivo regge: il rilievo era sbagliato, da chiudere senza correzione.
S3: `tests/fakegh.py:148` (`_api_status`), `:167` (`_rate_limit`) e `:187` scrivono tutti la riga di stato con `\n` e le intestazioni con `\r\n`; la docstring `:16-18` dice che è la forma osservata del `gh` vero (V2). `_rate_limit` è già uniforme a `_api_status`: cambiarla allontanerebbe il finto dal vero.

**m11. Proprietario della cartella.** INDIRIZZATO. `tests/test_boardtoken.py:124-141` (`status` `owner` e `write` rifiutato con `lstat` della cartella alterato).

### Danni nuovi nel diff della correzione

- **Important** (è la faccia nuova di I2, non un secondo difetto): il report e `test_pretool_grep_parent_exits_before_python` ora sostengono che «`~/.config` collegamento, percorso reale nominato» è chiuso, ma `hooks/run:92` fa uscire il `Grep` sulla cartella reale che Python (`token_file.py:34`) nega. Wrapper e Python non dicono la stessa cosa su un caso dichiarato chiuso. Vedi I2.
- **Minor**, `boardtoken.py:146`: il taglio è in byte (`TOKEN_MAX_LEN + 2` = 257) mentre `check_value` conta caratteri e `_READ_MAX` (`:31`) prevede 4 byte a carattere: un valore non ASCII che `set` accetta (per esempio 200 caratteri di due byte) viene scritto e poi `read` dà `None`. I token di GitHub sono ASCII: effetto pratico nullo; basta confrontare dopo la decodifica, o lasciarlo com'è con una riga di commento. `_READ_MAX` è ora più grande del necessario.
- **Minor**, `boardtoken.py:48`: `(home / ".config").resolve()` su Python 3.11 e 3.12 solleva `RuntimeError` se `~/.config` è un ciclo di collegamenti; ora passa da qui ogni `protected_roots` (`context.py:92`) e ogni `Read`/`Grep` che arriva a Python. Caso patologico, e `home.resolve()` aveva già la stessa esposizione: da tenere a mente, non da correggere ora.
- Controllati e senza danno: nessuna forma nuova tocca la cartella del token o il file (solo `~` e `~/.config` vengono risolte, come deciso dal controller); in modo di test `token_path` esce sul percorso vero prima di ogni `resolve()`; `ConfigLinkTest` mette `HOME` e `Path.home` su una cartella temporanea prima di creare `Lab`, come `TokenHomeCase`; i test del wrapper usano la `HOME` temporanea `self.tmp/casa`; nessun valore di token stampato (confronti con `assertTrue(x == …, "…")`).

### Osservazioni fuori ambito

- `test_real_path_denied_through_hook` si chiama «through hook» ma non passa dal wrapper: per la decisione 10 (c) i casi «negato dalla catena intera» vanno provati in `tests/test_wrapper.py`.
- Resta dalla revisione: `expansion_json` in `hooks/run` usa lo stesso costrutto tra virgolette doppie e ha lo stesso difetto con bash ≤ 4.2.

### Verdetto

**Giro di correzione:** Rilievi ancora aperti.

- **I2 (Important), parte `Grep`**: con `~/.config` collegamento, il `Grep` sulla cartella reale del token (e `Grep` con `path: tollgate` dalla cartella reale) esce dal wrapper (`hooks/run:92`) prima di Python; il report lo dà per chiuso. Da chiudere nel wrapper (strada (a)) o da dichiarare come limite (strada (b)), con un test che passa dal wrapper vero.
- m9: da chiudere senza correzione (il motivo dell'implementatore regge).
- I1, m1, m2, m3, m4, m5, m7, m11: indirizzati.
