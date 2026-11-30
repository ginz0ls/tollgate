# Task 2 — giro di correzione 1

La revisione (`task-2-review.md`, in questa cartella: leggila per intero, sezione «Rilievi», con le sonde descritte) ha due rilievi **Important**. Vanno corretti tutti e due; per ognuno **prima un test che fallisce**, poi la correzione.

## Important (da correggere)

**I1. `hooks/run:87-89`: su bash 4.2 o precedente (il bash 3.2 di macOS) la compressione di `/./` e `//` produce `\/` e il wrapper fa uscire letture che Python negherebbe.**
Correzione: sostituzione senza barra rovesciata, `P="${P//\/.\///}"; P="${P//\/\///}"` (il revisore l'ha provata: stesso esito con bash 5.2 e con `BASH_COMPAT=3.2`). Un test in `tests/test_wrapper.py` lancia il wrapper con `BASH_COMPAT=3.2` nell'ambiente sui casi di `test_pretool_read_naming_token_runs_python` e sui `Grep` equivalenti (prima rosso, poi verde).

**I2. `token_file.py:31-34`, `context.py:90-92`: con la cartella di configurazione dell'utente raggiunta da un collegamento, un `Read`/`Grep`/`Edit` che nomina file e cartella per il percorso reale passa, e non è un limite dichiarato.**
Decisione del controller (ruling): si **chiude**, strada (a) del revisore. Una terza forma che risolve **solo la cartella madre**: `(home / ".config").resolve() / "tollgate"`, in `_token_dirs` e in `protected_roots`. Nessun `resolve()` né `lstat` sulla cartella del token né sul file (D15 resta rispettato). Test: con una `HOME` temporanea in cui `.config` è un collegamento a un'altra cartella, `Read` del file per il percorso reale, `Grep` sulla cartella reale e `Edit` del file reale sono negati.

## Minori da correggere nello stesso giro (decisione del controller: costano una o due righe e una corsa sola)

- m1. `boardtoken.read` dà `None` se il contenuto non passa `check_value` (rifiuto, non avviso) o se il file supera `TOKEN_MAX_LEN`: mai un `Secret` troncato, vuoto, con spazi, a capo interni o NUL. Test con un file di 3000 byte, uno vuoto, uno con uno spazio interno.
- m2. `token_path`: «sta sotto» la cartella vera invece di «è figlio» (`<cartella vera>/sub/board-token` rifiutato); se la variabile nomina già il percorso vero in forma lessicale si esce senza risolvere.
- m3. `tests/test_boardtoken.py:287`: il caso `/./` si costruisce per concatenazione di stringhe (pathlib toglie il `.`).
- m4. In modo di test il file si chiama sempre `board-token` (decisione 3): una variabile con un altro ultimo componente dà `None`. Aggiorna i test che usano un altro nome.
- m5. `test_declared_limits_pass` e `test_pretool_grep_parent_exits_before_python` prendono i limiti veri che mancano: collegamento al **file** (`Read <link>`), collegamento alla cartella di configurazione (`<link>/tollgate`) — attenzione: dopo I2 questo caso cambia, tieni solo ciò che resta davvero un limite e dillo nel report —, cartella corrente raggiunta da un collegamento, il nome relativo in due parole (`cd <cartella di configurazione> && grep -r . tollgate`, `tar -C <cartella di configurazione> -c tollgate`). Nel report elenca i limiti finali, uno per riga: servono al Task 10 per la pagina d'uso.
- m7. `skills/setup/SKILL.md:25`: `owner` vale per il file e per la cartella; con `not_file` `board token set` rifiuta (non «riscrive»). Solo il passo 5, due parole.
- m9. `tests/fakegh.py:167`: riga di stato di `_rate_limit` con `\r\n` come le intestazioni (uniforme a `_api_status`).
- m11. Un test per il proprietario della cartella (`_dir_problem`).

Non in questo giro (restano nel ledger come minori rinviati): m6 è coperto da I1; m8 (`CONFIRM` che accetta anche `si`, `out`/`err`); m10 (evidenze).

## Come

- Stesse regole di `implementer-rules.md` e delle cautele del brief (`task-2-brief.md`): mai il file vero del token né la sua cartella, `HOME` temporanea in ogni test, nessun valore di token stampato, mai amend, mai `--no-verify`.
- Prima i test mirati (RED, poi GREEN): `python3 -B -m unittest tests.test_boardtoken tests.test_board_cli tests.test_check_token_file tests.test_wrapper tests.test_manifest tests.test_skill_contract tests.test_hook_engine tests.test_check_writes` (o i file che coprono `protected_roots`).
- Poi **una** corsa della suite, con le tre righe vincolanti, sull'uscita `suite-task-2-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: protezione del file del token, correzioni del giro 1 di revisione (bash vecchio, cartella di configurazione collegata, lettura rigorosa)», con la riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- In fondo a `task-2-report.md` aggiungi «Fix round 1»: per I1 e I2 e per ogni minore, cosa hai cambiato, il test, il comando e l'output (RED e GREEN), e l'elenco finale dei limiti dichiarati.
- Rispondi poi solo con: Status, commit, una riga sui test, dubbi.
