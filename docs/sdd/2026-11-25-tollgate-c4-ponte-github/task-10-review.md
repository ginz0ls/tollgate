# Task 10: revisione (commit `402f3f5` su `089eec9`)

Revisore: Fable. Sola lettura. Letti: `reviewer-rules.md`, `task-10-brief.md`, `decisions.md` (3, 4, 5, 6, 10, 13, 14, 17, 19, 21, 22), `task-10-report.md`, `global-constraints.md`, il diff `review-089eec9..402f3f5.diff` (una volta, per intero), le fonti della pagina («Fix round 2» di `task-2-report.md`, `task-2-rereview-2.md`, «Per il Task 10» di `task-8-rereview-1.md` e di `task-9-rereview-1.md`, S22 e S13 del rapporto della sonda).

Codice fuori dal diff guardato con `git show 402f3f5:<percorso>`, un controllo per rischio:
- «la pagina dice il vero sui comandi `board`»: `bin/tollgate_core/board_cli.py` (righe, uscite, stati), `ghdrain.py` (tempi, file, tentativi, blocchi), `ghqueue.py` (attese, abbandono), `boardtoken.py` (`status` solo `lstat`, motivi);
- «la pagina dice il vero sulla protezione del file»: `bin/tollgate_checks/token_file.py`, l'uscita rapida di `hooks/run`;
- «la riga passa dal budget vero»: `tests/hookkit.py` (`Lab.hook` chiama `runner.run_hook`), `runner._budget`, `_common.status_lines`;
- «un errore della riga fa perdere SessionStart»: il ciclo dei controlli di `runner.run_hook`.

Nessun test lanciato: nessun dubbio chiedeva un'esecuzione che la lettura del codice non chiudesse. Evidenza della suite controllata nel log `suite-task-10.log`: 4851 test verdi su 3.11.16 e 3.13.5, `exit 0`, nessun «unclosed» né avviso. Nessun dato della macchina nei 13 file del commit (nome utente, host, `/home/`, `/Users/`, `MEGA`: zero righe, salvo le tre asserzioni di `test_no_local_paths`), nessuna forma di token, nessun trattino lungo nella pagina.

### Aderenza

- ✅ **Fotografia (decisione 21, D10).** `queue` ha le sette chiavi esatte, da `ghqueue.summary`; `SNAPSHOT_VERSION` resta 1; chiavi di primo livello `{"v","at","host","works","queue"}`. Senza DB la CLI usa `snapshot.empty` con `ghqueue.summary_without_db` (contatori a 0, stato dal solo token, nessuna apertura) e il DB non nasce (`test_cli_snapshot_without_db`, `test_snapshot_without_db_has_queue`). I due rami della CLI passano `boardtoken.status(state)[0]`. `off` vince su `blocked`: `summary` guarda il blocco solo con `state == "on"` (`ghqueue.py`, `_token_state`).
- ✅ **Il file del token mai aperto.** `test_snapshot_does_not_open_token` spia `builtins.open`, `io.open` e `os.open`, con e senza DB; `boardtoken.read` usa `os.open`, quindi il test fallirebbe se la fotografia leggesse il valore. Lo stato `on` prova che il file è stato guardato.
- ✅ **Riga d'avvio (decisione 22).** Le forme di `queue_line` coincidono con la decisione: solo abbandonate (`… board status`), `auth` (`… board token set`), `auth_agent` (`gh auth login`), `unsafe_token` (`… board token status`), due parti unite da `, ` con il rimedio della coda ferma, programma da `program_command(ctx.plugin_bin)` (D18). Nessuna riga per `rate_limit`, `no_token` e coda pulita. La riga c'è senza lavoro legato (iniezione a sé prima dell'uscita anticipata).
- ✅ **D1.** Con un lavoro la riga entra in `compose` come riga di stato. `test_line_within_budget` passa da `Lab.hook` → `runner.run_hook` → `_budget` vero e asserisce 10 righe esatte, ≤ 1500 caratteri, riga delle bacheche presente, ultima riga del checkpoint in fondo, nessun `…`. Se la riga fosse un'iniezione a parte il totale sarebbe 11 e il test fallirebbe.
- ✅ **SessionStart non cade.** `DbError` dalla coda (blocco illeggibile) dà nessuna riga e il resto resta (`test_unreadable_block_keeps_session_start`); un token non sicuro è un valore di ritorno di `boardtoken.status`, non un'eccezione; `summary` fa solo `SELECT`.
- ✅ **`QUEUE_READERS`** con `tollgate_checks/session.py` e `tollgate_core/snapshot.py` (la CLI non importa `ghqueue`).
- ✅ **`test_declared_limits_pass`** con il caso nuovo (cartella di configurazione collegata, Bash che nomina la cartella reale senza il nome del file), sulla `HOME` di `ConfigLinkTest` (`linked_config_home`).
- ✅ **`hooks/run`**: solo il commento di testa, coerente con il ramo `*/tollgate*` sotto. Nessun cambio di codice.
- ✅ **`gestionale.md`**: `queue` campo per campo e `sync` con i campi di `data` come nel codice (`ghdrain._sync`, `ghqueue.submit`): `item`, `kind`, `outcome`, `attempts`, `error_class`, `reason`, `problems`. `comandi.md` rimanda a `bacheche.md`.
- ✅ **Pagina `bacheche.md`**: nomina tutto ciò che brief e decisioni del controller chiedono (token, `[board] enabled`, coda, comandi, «in attesa» comprende «da riprovare», token non leggibile, chi tocca lo stato locale, sforamento del tempo, `board-errors.log`, lista «non va mai», falsi rifiuti e limiti del filtro per nome delle radici, «dove tollgate è attivo», D5, il limite nuovo del Bash con la cartella collegata, difese vere con la variante del login di `gh`, S22, modello senza rete). Righe di `board status`, `board sync`, `board retry`, `board token …` confrontate parola per parola con `board_cli.py`: uguali. Valori confrontati con il codice: attese 60 s, 5 min, 30 min, 2 h, 6 h, 24 h; 8 tentativi, 3 con un rifiuto; 30 s tra due avvii; 120 s, 10 min, 20 s; al più un'ora per il limite di frequenza; 500 caratteri nel registro: tutti giusti.
- ❌ **«Che cosa ferma la protezione e che cosa no» non è del tutto vera**: vedi Important 1.
- ⚠️ **Singolare `1 scritta abbandonata`**: scostamento dichiarato dalla lettera della decisione 22 (che scrive solo il plurale). Sensato e coerente con `board retry`; lo conferma il controller.
- ⚠️ **«All'avvio di ogni sessione vedi»** (`docs/uso/bacheche.md:42`): dal diff non si verifica se la riga d'avvio la vede l'utente o solo il modello (vedi Minor 4).

### Punti di forza

- La forma della fotografia sta in un posto solo (`snapshot.empty`), e `_token_state` toglie la doppia validazione senza cambiare `summary`.
- Il test del budget passa davvero dal budget dell'hook e fissa tutte e due le cose che D1 chiede.
- La spia sulle tre `open` è il test giusto per «mai il contenuto».
- La pagina dice in chiaro che la protezione non è una cassaforte, che con il login di `gh` lo scope `project` non difende più, e che `coda attiva` non vuol dire token valido. Frasi corte, esempi concreti, righe dei comandi esatte.
- `test_no_line_through_hook_without_token` fissa il caso più comune (chi non usa le bacheche non vede niente, anche con un blocco rimasto).

### Rilievi

#### Critical

Nessuno.

#### Important

1. **Tre righe di «Cosa non ferma» fanno credere che, con la cartella di configurazione collegata, quelle strade siano chiuse. Non lo sono.** `docs/uso/bacheche.md:229`, `:232`, `:233`. In parte imposto dal controller (correzione 2 del brief: «le righe su `..` e sui collegamenti dicono "quando la cartella di configurazione è una cartella vera"»).
   - `:229`: la condizione sta in fondo alla riga e copre anche l'esempio Bash `grep -r x ~/.config/git/../tollgate`. Ma il controllo di Bash guarda solo il testo (`token_file.py:24`, `:46-49`): quel comando passa sempre, anche con la cartella collegata. La condizione vale solo per lo stesso percorso in un `Grep`.
   - `:233`: `cat <collegamento>/x` da Bash passa sempre, per lo stesso motivo.
   - `:232` e `:233` (parte `Grep`): con la cartella collegata un `Read` o un `Grep` su un collegamento è negato solo se il testo del percorso contiene `/tollgate` (`hooks/run`, ramo `*/tollgate*`; lo dice anche `task-2-rereview-2.md`: «quando il testo del collegamento contiene `/tollgate`»). Un collegamento con un altro nome esce dal wrapper prima di Python e passa.
   - Perché conta: chi ha `~/.config` collegata (dotfile) legge che per lui quelle letture sono fermate. È la pagina che promette più del codice, proprio sulla sezione che la decisione 10 vuole «in chiaro».
   - Correzione (solo testo): in `:229` mettere la condizione solo sul `Grep` («il comando Bash passa sempre; lo stesso percorso in un `Grep` passa quando la cartella di configurazione è una cartella vera»); in `:232` e `:233` dire «passa sempre da Bash; con `Read` e `Grep` passa quando la cartella di configurazione è una cartella vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`». La riga `:234` è giusta così (quel percorso contiene sempre `/tollgate`).

#### Minor

1. `docs/uso/bacheche.md:219`: «Ogni scrittura sul file o nella sua cartella» è assoluto. Un programma scritto dal modello che scrive lì non passa dai controlli. Meglio «Le scritture con `Edit`, `Write` e i comandi Bash che tollgate riconosce come scritture». ⚠️ Come `protected_roots` riconosce le scritture di Bash non l'ho verificato (fuori dal diff).
2. `docs/uso/bacheche.md:147`: «`board sync` e `board drain` senza un token leggibile non toccano niente». Per `board drain` non è esatto: `ghdrain.drain` crea la cartella di stato e `board-drain.lock`, e con un token presente ma non leggibile scrive una riga in `board-errors.log` (`ghdrain.py:138-139`, `:155-158`). La fonte diceva «non migrano lo stato». Scrivere «non creano e non migrano il database», e sotto `board drain` dire della riga nel registro.
3. `docs/uso/bacheche.md:117`: «Lo dice solo `board sync`». Anche `board token check` lo dice (`rifiuto: token delle bacheche: illeggibile o vuoto`, `board_cli.py:108-110`), e la frase dopo lo consiglia. Imposto dal controller nella forma; basta «Lo dicono `board sync` e `board token check`».
4. `docs/uso/bacheche.md:42`: «All'avvio di ogni sessione vedi». La riga è un'iniezione di SessionStart: arriva al modello, e solo dove tollgate è attivo. Meglio «all'avvio di una sessione, dove tollgate è attivo, tollgate lo dice a Claude, che te lo riferisce» (o la forma usata in `comandi.md`: «l'avvio di sessione dice»).
5. `docs/uso/bacheche.md:33`: i motivi di `non sicuro (<motivo>)` sono descritti a parole, ma l'utente vede i codici (`symlink`, `not_file`, `owner`, `mode`, `dir`, `dir_mode`, da `boardtoken.py:76-101`). Aggiungere il codice accanto a ogni descrizione; manca anche «una cartella di un altro utente» (`owner`).
6. `docs/uso/bacheche.md:29` (login di `gh`): la pagina dice che si può, non come. Manca il passo: il valore si porta nel file sempre con `board token set`, in un terminale proprio, mai chiedendolo a Claude in chat. Senza, chi non è del mestiere può chiedere al modello di copiarlo.
7. `docs/uso/bacheche.md:11-25`: manca il passo «fai il token su GitHub» prima di «Come si mette» (dove si trova **Tokens (classic)** nelle impostazioni, che cosa spuntare: solo `project`, una scadenza). Oggi il primo passo pratico è già `board token set`.
8. Gergo non spiegato per chi non è del mestiere: «scope» (un permesso del token), «hook», «pipe», «glob», «sandbox», «coordinatore», «MCP». Basta una parola tra parentesi alla prima comparsa. In `:36` `board token remove` non dice che vuole un terminale vero, come `set`.
9. `docs/uso/bacheche.md:195-203`: due limiti della fonte (`task-8-rereview-1.md`) non riportati: una chiave non prevista compare nel registro degli eventi; i valori dei campi di una bacheca non hanno le menzioni spente (lo verifica C4b). Tra i falsi rifiuti manca «un testo con più del doppio del massimo contando i caratteri invisibili». Sono casi interni: da riportare o da mettere nel ledger per C4b.
10. `docs/uso/comandi.md:135`: «nessuno apre il DB di tollgate» non è più esatto dal Task 9 (`set` e `remove` tolgono il blocco da un DB che c'è già, senza migrarlo); `bacheche.md:147` lo dice giusto. Allineare: «nessuno crea né migra il DB».
11. Due parole per lo stesso stato: l'avvio dice `coda ferma: token non sicuro` (decisione 22), `board status` dice `coda spenta: token delle bacheche non sicuro`. Tutte e due imposte dalle decisioni; la pagina le riporta fedelmente ma non dice che sono la stessa cosa. Una riga in «Cosa dice l'avvio di sessione».
12. `bin/tollgate_checks/session.py:80-86` (`_queue_line`): prende solo `DbError`. Un'altra eccezione nel calcolo della riga (per esempio `RuntimeError` di `Path.home()` in `boardtoken.token_path`) farebbe cadere tutto il controllo `session` (legame, `expire_acts`, stato) per una riga accessoria. Oggi non è raggiungibile (senza `HOME` il wrapper si ferma prima), ma `except Exception` qui costa niente; `sqlite3.Error` va lasciata salire come fa il runner.
13. `bin/tollgate_core/snapshot.py:104` con `ghqueue.block`: un blocco illeggibile in `meta` ora fa fallire tutta la fotografia (`DbError`), lavori compresi, mentre l'avvio di sessione lo tollera. Serve una manomissione del DB: da ledger, o `queue` con lo stato dal solo token in quel caso.
14. `tests/test_check_session.py:6`: importa `board_token` da `tests.test_snapshot` (lo segnala anche l'implementatore). Spostarlo in `tests/helpers.py`.
15. Copertura: `test_line_within_budget` non spinge il limite dei 1500 caratteri (circa 1000 in tutto: i motivi dei blocchi sono tagliati a 120). Il codice è sicuro per costruzione (`compose` toglie solo righe del checkpoint), ma un checkpoint con righe da 400 caratteri lo fisserebbe. Manca un caso attraverso l'hook con un file del token davvero non sicuro (permessi 0644): oggi `unsafe_token` è provato solo sul dizionario. `test_boards_page` non cerca l'issue doppia né un limite del filtro oltre le radici.
16. `docs/uso/gestionale.md:38-40`: la voce `sync` è staccata dall'elenco dei tipi da una riga vuota (diventa un secondo elenco). Solo forma.

### Valutazione

**Qualità del task:** Da correggere.

**Motivo:** codice e test sono a posto e rispettano le decisioni 21 e 22, D1 e D10; la pagina è fedele al codice quasi dappertutto, ma tre righe dell'elenco «Cosa non ferma» lasciano intendere una protezione che non c'è per chi ha la cartella di configurazione collegata. È una correzione di solo testo (tre righe), che conviene unire ai minori 1-5 e 10.

### Per il rapporto del merge

Cosa cambia per l'utente nei progetti, come lo dice la pagina:

- C'è una pagina nuova, `docs/uso/bacheche.md`, che spiega il token delle bacheche, la coda delle scritte verso GitHub e i comandi `board`. Per ora è solo la base: nessuna parte di tollgate scrive ancora sulle bacheche (arriva con C4b e C5).
- Chi non mette il token non vede nessuna differenza: senza token la coda è spenta e tollgate funziona come prima.
- Il token si mette da un terminale proprio con `board token set`, mai in chat. Sta in un file che solo il tuo utente legge. Il modello non può leggerlo chiamandolo per nome, ma la pagina dice chiaro che non è una cassaforte: le difese vere sono i permessi del file e un token che può toccare solo le bacheche.
- All'avvio di una sessione compare una riga sulle bacheche solo quando serve una tua mossa: scritte abbandonate, token rifiutato o scaduto, `gh` non autenticato, file del token non sicuro. La riga dice il comando da lanciare.
- `board status` dice come sta la coda, `board sync` manda subito ciò che aspetta, `board retry` rimette in attesa le scritte abbandonate.
- Su GitHub non vanno mai note di ricerca, veti, rilievi, decisioni, percorsi della macchina, nome del computer, nome utente, token, link di altri siti. Un filtro severo ferma anche qualche testo innocuo, e la pagina elenca quali.
- La fotografia per il gestionale (`snapshot`) ha un campo nuovo, `queue`, con lo stato della coda; gli eventi hanno un tipo nuovo, `sync`. La versione della fotografia non cambia.
- Limite dichiarato: in un caso raro (errore di GitHub subito dopo aver creato un'issue) può nascere un'issue doppia.
