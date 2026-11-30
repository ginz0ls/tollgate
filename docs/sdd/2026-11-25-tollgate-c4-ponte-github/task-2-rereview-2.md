# Task 2: ri-revisione del giro di correzione 2 (commit `04bfed9` su `f53b084`)

Ri-revisore: Fable. Sola lettura. Letti: `rereview-rules.md`, `task-2-rereview-1.md`, `task-2-fix-2.md`, «Fix round 2» di `task-2-report.md`, il diff `review-f53b084..04bfed9.diff` (una volta). I numeri di riga sono quelli di `04bfed9`.

Sonde (su una copia `git archive 04bfed9` in `/tmp/tollgate-rev-*` resa repo, `GIT_CONFIG_GLOBAL=/dev/null`, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, nessuna rete; cartella cancellata alla fine, nessun `__pycache__`):

- S1. I cinque test nuovi del wrapper (`-k linked_config -k tollgate_dir_costs -k linked_home -k without_home`): `Ran 5 tests`, `OK`.
- S2. Catena intera (wrapper vero copiato, `bin/` vero), `HOME` temporanea con `.config` collegata a `<tmp>/dotfile`, cartella corrente nel repo attivo, con bash 5.2 e con `BASH_COMPAT=3.2`, stesso esito: `Grep` sulla cartella reale con `output_mode: content` esce 2 con il messaggio del token; `Read` di `<reale>/altro` esce 2; `Grep` su `<dotfile>/x/../tollgate` esce 2; `Read` di `<repo>/tollgate/a.py` esce 0 (Python parte e lascia passare); `Grep` su `<dotfile>` (cartella madre) esce 0 (limite dichiarato).
- S3. Stessa catena con la cartella dei dotfile **dentro** il repo attivo (così la cartella corrente è dove tollgate è attivo), con bash 5.2 e `BASH_COMPAT=3.2`: `Grep` con `path: tollgate` da `<dotfile>`, `Grep` senza `path` da `<dotfile>/tollgate`, `Grep` con `path: .` da lì, `Read` di `altro` da lì: tutti 2 con il messaggio del token.
- S4. Parità D6: con la cartella corrente fuori da ogni repo attivo e sessione non legata, `Grep` con `path: tollgate` da `<dotfile>` e `Grep` senza `path` da `<dotfile>/tollgate` escono 0; ma escono 0 allo stesso modo con `.config` cartella vera (`Grep` con `path: tollgate` da `~/.config`). È il limite D6 già dichiarato, non un resto di I2.
- S5. Mutazione: tolto `[ -L … ] || exit 0` da `hooks/run:96` (allargato a tutti), `test_pretool_tollgate_dir_costs_nothing_without_linked_config` fallisce in 4 casi su 4. Il controllo opposto discrimina.
- S6. `env -u HOME bash -c 'set -u; … "${HOME}" …'`: bash non imposta `HOME` da solo e si ferma con «variabile non assegnata». Con `HOME` vuota il wrapper esce 0 senza errori (`/.config` non è un collegamento).

### Verdetti sui rilievi

**I2, parte `Grep`: con `~/.config` collegamento, `Grep` sulla cartella reale del token (e `path: tollgate` dalla cartella reale, senza `path` dalla cartella reale, `Read` di un altro file nella cartella reale) esce dal wrapper prima di Python.** INDIRIZZATO.

- Correzione: `hooks/run:94-98`. Il ramo `*.config/tollgate*|*board-token*` resta com'è; un percorso che contiene `/tollgate` esce solo se `[ -L "${HOME:-}/.config" ]` è falso; il resto esce. Test interno di bash, nessun processo in più, e viene valutato solo se il testo contiene `/tollgate`.
- Catena intera negata: `tests/test_wrapper.py:478-499` (`test_linked_config_real_path_denied_by_whole_chain`: wrapper vero e programma vero, `Grep` con `output_mode: content` sulla cartella reale e `Read` del file reale, uscita 2 e messaggio del token). Gli altri tre casi sono provati come «Python parte» in `tests/test_wrapper.py:421-437` (cinque casi, con e senza `BASH_COMPAT=3.2`) e negati dal controllo in `tests/test_check_token_file.py:228-234`; S2 e S3 confermano l'uscita 2 per tutti e quattro attraverso la catena intera, dove tollgate è attivo. Il RED del report (10 casi più il `Grep` della catena) corrisponde a ciò che il wrapper di `f53b084` faceva.
- Costo per gli altri: `tests/test_wrapper.py:439-449`, con `.config` cartella vera un `Read` in `<tmp>/tollgate/src/a.py` e un `Grep` su `<tmp>/tollgate` escono senza Python, anche con `BASH_COMPAT=3.2`. S5 conferma che il test fallisce se il ramo viene allargato a tutti.
- `BASH_COMPAT=3.2`: il ramo nuovo usa solo `case` e `[ -L ]`, niente sostituzioni; coperto in `:427` e `:444`, confermato da S2 e S3. Resta da provare su un bash 3.2 vero, come già detto.
- Nome del test: `tests/test_check_token_file.py:236-238`, `test_real_path_denied_by_run_hook` con rimando al test della catena intera.
- Qualifica «dove tollgate è attivo» nei casi con la cartella corrente nella cartella reale: è onesta (S4: stessa uscita senza collegamento, limite D6 in elenco).

### Danni nuovi nel diff della correzione

Nessuno Critical o Important.

- **Minor**, `task-2-report.md:239-258` (elenco finale dei limiti): manca un limite che esiste. Con `~/.config` collegamento, un comando **Bash** che nomina la cartella reale senza il nome del file (`grep -r . <dotfile>/tollgate`, `cat <dotfile>/tollgate/*`) passa: `names_token` confronta solo il testo `.config/tollgate` o `board-token` (`bin/tollgate_checks/token_file.py:24,46-49`), non le forme di `token_dir_forms`. L'elenco «Chiuso» è corretto (nomina solo `Read`, `Grep`, `Edit`), ma nell'elenco dei limiti la riga non c'è, e la pagina d'uso direbbe «`Grep` negato» senza dire che lo stesso `grep -r` da Bash passa. Basta una riga nell'elenco e, volendo, un caso in `test_declared_limits_pass` con la `HOME` di `ConfigLinkTest`. Non è un difetto del codice di questo giro (il controllo Bash è per testo, per decisione).
- **Minor**, `task-2-report.md:244`: il limite «un percorso con `..` … e lo stesso percorso in un `Grep`» è scritto senza condizione, ma con `~/.config` collegamento quel `Grep` è negato (S2: `<dotfile>/x/../tollgate` esce 2, perché il testo contiene `/tollgate` e Python risolve). Lo stesso vale per `Read <collegamento al file>` e `Grep <collegamento>` quando il testo del collegamento contiene `/tollgate`. L'elenco dichiara più del vero solo per chi ha la cartella collegata: innocuo, ma la riga può dire «quando `~/.config` è una cartella vera», come già fa la riga del collegamento alla cartella di configurazione.
- **Minor**, `tests/test_wrapper.py:40` con `:421-437`: la cartella temporanea dei test si chiama `tollgate wrapper …`, quindi ogni percorso dei test contiene già `/tollgate`. I casi positivi restano validi (falliscono senza `[ -L ]`, come mostra il RED), ma non distinguerebbero un ramo scritto più stretto di `*/tollgate*`. Nessuna azione necessaria.
- Controllati e senza danno:
  - `$HOME` non impostata: il wrapper si ferma a `hooks/run:9` (`set -u`) prima del ramo nuovo; `${HOME:-}` a `:96` non aggiunge un secondo punto di arresto. S6 conferma che bash non imposta `HOME` da solo, quindi `tests/test_wrapper.py:463-476` passa per il motivo dichiarato e non tocca la cartella personale vera. `$HOME` vuota: `/.config`, uscita 0, nessun errore.
  - Nessun `[ -L ]` sulla cartella di configurazione vera nei test: `linked_config_home` (`:410-419`) e `test_pretool_linked_home_needs_nothing_more` (`:451-461`) passano una `HOME` sotto `self.tmp`; il controllo opposto usa la `HOME` di `pre_read` (`self.tmp/casa`, `:315,321`); il test della catena intera mette `HOME` temporanea prima di lanciare il programma vero e usa `PYTHONDONTWRITEBYTECODE`.
  - Wrapper e Python dicono la stessa cosa: tutto ciò che `token_dir_forms` (`boardtoken.py:42-49`) aggiunge per la cartella collegata è `<.config risolta>/tollgate`, il cui testo contiene sempre `/tollgate`; il wrapper lo fa arrivare a Python proprio quando `.config` è un collegamento. Con la cartella personale collegata il testo reale contiene `.config/tollgate` (`:451-461`).
  - Limiti dichiarati coerenti con i test: cartelle madri, `..`, collegamento alla cartella del token (`tests/test_wrapper.py:391-394`, `tests/test_check_token_file.py:121-124`); collegamento al file, collegamento alla cartella di configurazione seguito da `tollgate` con la qualifica «cartella vera», cartella corrente raggiunta da un collegamento (`tests/test_wrapper.py:403-408`); glob, due parole, maiuscole, offuscato, programma, `/proc` (`tests/test_check_token_file.py:125-134`); assenza di `HOME` (`tests/test_wrapper.py:463-476`).

### Osservazioni fuori ambito

- Il commento di testa del blocco (`hooks/run:75-78`) dice ancora che Python parte «solo se» il percorso contiene `.config/tollgate` o `board-token`; il ramo nuovo è spiegato tre righe sotto (`:92-93`). Si può allineare la frase di testa.
- Restano dal giro 1, nel ledger: il taglio in byte di `boardtoken.py:146`; `(home / ".config").resolve()` con un ciclo di collegamenti su Python 3.11-3.12; `expansion_json` con bash ≤ 4.2.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

- I2, parte `Grep`: indirizzato (`hooks/run:94-98`; `tests/test_wrapper.py:421-499`).
- Tre minori, tutti sul testo dell'elenco dei limiti o sui test: il più utile da sistemare prima del Task 10 è la riga mancante su Bash con la cartella reale quando `~/.config` è un collegamento.
