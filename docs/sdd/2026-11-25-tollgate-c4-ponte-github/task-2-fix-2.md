# Task 2 — giro di correzione 2

La ri-revisione (`task-2-rereview-1.md`, in questa cartella: leggila per intero) lascia aperto un solo rilievo. **Questo file sostituisce il messaggio precedente del controller: la decisione è cambiata, il limite si chiude nel wrapper.**

## Important (aperto)

**I2, parte `Grep`.** Con la cartella di configurazione dell'utente raggiunta da un collegamento, un `Grep` sulla cartella **reale** del token (e un `Grep` con `path: tollgate` dalla cartella reale, e un `Grep` senza `path` con la cartella corrente nella cartella reale) esce dal wrapper (`hooks/run:92`) prima di Python, perché il testo del percorso reale non contiene né `.config/tollgate` né il nome del file; Python (`token_file.py:34`) lo negherebbe. Il report del giro 1 lo dà per chiuso; nessun test passa dal wrapper.

**Decisione del controller (ruling): si chiude nel wrapper, strada (a) del ri-revisore, a costo zero per gli altri.** In `hooks/run`, nell'uscita rapida di `Read` e `Grep`: se la cartella di configurazione dell'utente è un collegamento (`[ -L "$HOME/.config" ]`, test interno di bash, nessun processo in più), l'uscita rapida **non** scatta quando il percorso (già unito alla cartella corrente e compresso) contiene `/tollgate`: decide Python. Per chi non ha la cartella collegata il wrapper resta com'è. **Non** allargare il testo a `/tollgate` per tutti (un checkout che si chiama così farebbe partire Python a ogni `Read`). Deve reggere anche con bash 3.2 (`BASH_COMPAT=3.2`).

Cosa fare, per ognuno prima il test rosso:
1. Test in `tests/test_wrapper.py` che passano dal **wrapper vero**, con una `HOME` temporanea in cui `.config` è un collegamento a un'altra cartella: `Grep` sulla cartella reale del token, `Grep` con `path: tollgate` dalla cartella reale, `Grep` senza `path` con la cartella corrente nella cartella reale del token, `Read` di un altro file dentro la cartella reale: **Python parte** (e, dove il test arriva fino al controllo, la lettura è negata). Controllo opposto: con `.config` cartella vera, un `Read` in un percorso qualunque che contiene `/tollgate/` **non** fa partire Python (il costo non cresce per gli altri). Anche con `BASH_COMPAT=3.2`.
2. `test_real_path_denied_through_hook`: o passa davvero dal wrapper, o cambia nome (non «through hook»).
3. I test e i commenti che elencano i limiti restano coerenti: il caso «cartella di configurazione collegata, percorso reale nominato» è **chiuso** per `Read`, `Grep` ed `Edit` (ora davvero, per la catena intera). Se resta un limite vicino (per esempio un collegamento **più su**, a una cartella madre della cartella di configurazione, o `$HOME` non impostata nel wrapper), provalo, mettilo in `test_declared_limits_pass` o nel test del wrapper come limite dichiarato e scrivilo nell'elenco.
4. In fondo a `task-2-report.md` aggiungi «Fix round 2», con l'**elenco finale dei limiti dichiarati** (serve al Task 10 per la pagina d'uso) e l'elenco di ciò che è chiuso.

Non in questo giro (minori nuovi, nel ledger): il taglio in byte di `boardtoken.py:146`; `(home / ".config").resolve()` con un ciclo di collegamenti su Python 3.11-3.12.

## Come

Stesse regole e cautele del brief: mai il file vero del token né la sua cartella (nemmeno `[ -L … ]` o `ls` a mano sulla cartella di configurazione vera: nei test la `HOME` è temporanea), nessun valore stampato, mai amend. Test mirati (`python3 -B -m unittest tests.test_wrapper tests.test_check_token_file tests.test_boardtoken tests.test_manifest`), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-2-fix-2.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: protezione del file del token con la cartella di configurazione collegata, anche per Grep (giro 2 di revisione)», con la riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Rispondi poi solo con Status, commit, una riga sui test, dubbi.
