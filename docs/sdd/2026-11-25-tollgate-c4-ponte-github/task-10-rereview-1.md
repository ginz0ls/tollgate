# Task 10: ri-revisione del giro di correzione 1 (commit `fca7f9f` su `4d722af`)

Ri-revisore: Fable. Sola lettura. Letti: `rereview-rules.md`, `task-10-review.md`, `task-10-fix-1.md`, «Fix round 1» di `task-10-report.md`, `review-t10-fix.diff` (una volta, per intero), la pagina intera al commit, `sonda.md` («Cosa prepara l'utente», punto 2). Codice al commit guardato con `git show fca7f9f:<percorso>`: `bin/tollgate_checks/token_file.py`, `hooks/run`, `bin/tollgate_core/boardtoken.py`, `_common.path_forms`, `tollgate_hooks/context.py` (`protected_roots`), `runner.py` (uscite per repo non attivo, `_budget`), `ghqueue.summary` e `summary_without_db`, `ghdrain.drain` e `log_error`, `board_cli.py`, `db.py` (`DbError` deriva da `Exception`).

Test mirati, solo su una copia `git archive fca7f9f` in `/tmp/tollgate-rev-…` (repo a sé, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`), cancellata alla fine:
- `tests.test_check_session.QueueLineTest`: 11 verdi;
- `tests.test_check_token_file`, `tests.test_docs`, `tests.test_snapshot`, `test_pretool_linked_config_link_without_tollgate_text_exits`: 50 verdi;
- una mutazione (la riga delle bacheche come iniezione a parte invece che riga di stato): `test_line_within_budget` diventa rosso (`'Prossimo passo: task 3 ULT…'`). Il test fissa ancora D1, anche con `assertLessEqual`;
- una sonda sul controllo `token_file` per le frasi della pagina (esiti sotto, in I1).

Il rapporto dell'implementatore nomina i test di ogni punto e mostra RED (2 rossi: m12, m13) e GREEN (198 verdi su 3.13 e 3.11). Le sue affermazioni corrispondono al diff. Nessun dato della macchina nelle tre pagine e nelle righe aggiunte dal diff (`/home/`, `/Users/`, `MEGA`, nome utente, host, login, nome del repo di prova: zero righe), nessuna forma di token, nessun trattino lungo, nessun URL nuovo (solo `github.com` come nome del sito nei passi).

### Verdetti sui rilievi

**I1. Tre righe di «Cosa non ferma» lasciavano intendere strade chiuse con la cartella di configurazione collegata.** INDIRIZZATO.
- `docs/uso/bacheche.md:245` (`..`): «da Bash passa sempre; lo stesso percorso in un `Grep` passa quando la cartella di configurazione è una cartella vera». Vero: Bash guarda solo il testo (`token_file.py:24`, `:46-49`; `.config/git/../tollgate` non combacia); il `Grep` esce dal wrapper se `~/.config` non è un collegamento (`hooks/run:97`), altrimenti Python parte e `normpath` lo nega. Test: `test_declared_limits_pass` (caso `linked`), `ConfigLinkTest.test_real_path_denied_by_check`, il test nuovo del wrapper.
- `:248` (collegamento al file) e `:249` (collegamento alla cartella): «da Bash passa sempre; con `Read` (e `Grep`) passa quando la cartella è vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`». Vero: `hooks/run:95-98`; quando Python parte, `path_forms` risolve il collegamento e nega (test in `ConfigLinkTest`).
- `:252` (corretto in più dall'implementatore, stesso difetto): vero, il wrapper usa la cartella corrente come percorso (`hooks/run:86`).
- Ogni altra frase di «Cosa non ferma» (`:243`, `:244`, `:246`, `:247`, `:250`, `:251`, `:253-260`) e di «Cosa ferma» (`:231-235`) confrontata con il codice: nessuna promessa in più introdotta dal giro, nessun limite elencato che sia chiuso. Riscontri: cartelle madri e glob non combaciano né nel wrapper né in `_inside`; maiuscole: wrapper e regex distinguono le maiuscole; `:250` giusta com'era (con la cartella collegata Python parte e nega); `:259` vero (`runner.py`: senza segnalino e fuori da un repo attivo esce con 0); `:260` vero (`set -u` con `${HOME}`, `hooks/run:9`); `:235` vero (`context.py:92` mette la cartella del token tra le radici protette). Due imprecisioni piccole, una fuori dal diff e una nuova, sono sotto («Osservazioni fuori ambito» e «Danni nuovi»): nessuna promette più del codice in modo che conti.

**m1. «Ogni scrittura» assoluto.** INDIRIZZATO. `docs/uso/bacheche.md:235`; `tests/test_docs.py` (`assertNotIn("Ogni scrittura sul file")`).

**m2. `board drain` senza token leggibile «non tocca niente».** INDIRIZZATO. `docs/uso/bacheche.md:160` («non creano e non migrano il database», con la cartella di stato e il lucchetto) e `:152` (la riga nel registro, uscita 0), come `ghdrain.py:138-158`.

**m3. «Lo dice solo `board sync`».** INDIRIZZATO. `docs/uso/bacheche.md:130`.

**m4. «All'avvio di ogni sessione vedi».** INDIRIZZATO. `docs/uso/bacheche.md:53` e `:94` (arriva a Claude, dove tollgate è attivo, che la riferisce).

**m5. I codici di `non sicuro (<motivo>)`.** INDIRIZZATO. `docs/uso/bacheche.md:44`: i sei codici con la descrizione giusta (`boardtoken.py:76-101`), compresa la cartella di un altro utente; `tests/test_docs.py` li cerca.

**m6. Login di `gh`: come arriva il valore nel file.** INDIRIZZATO. `docs/uso/bacheche.md:40`.

**m7. Manca «fai il token su GitHub».** INDIRIZZATO. `docs/uso/bacheche.md:17-24`, prima di «Come si mette»: i passi di `sonda.md` punto 2, nell'ordine giusto, senza il nome del repo di prova e senza URL.

**m8. Gergo non spiegato; `remove` vuole un terminale vero.** INDIRIZZATO. Alla prima comparsa: scope `:11`, pipe `:34`, hook `:76`, coordinatore `:109`, sandbox `:156`, glob `:244`, MCP `:256`; `remove` `:48` (`board_cli.py:140`).

**m9. Due limiti e un falso rifiuto del filtro mancanti.** INDIRIZZATO. `docs/uso/bacheche.md:205`, `:218`, `:219`.

**m10. `comandi.md`: «nessuno apre il DB».** INDIRIZZATO. `docs/uso/comandi.md:135`; fissato in `tests/test_docs.py`.

**m11. Due parole per lo stesso stato.** INDIRIZZATO. `docs/uso/bacheche.md:103`; le due stringhe sono quelle del codice (`session.py:22`, `board_cli.py:171`).

**m12. `_queue_line` prende solo `DbError`.** INDIRIZZATO. `bin/tollgate_checks/session.py:87-97`: `sqlite3.Error` risale, ogni altra `Exception` dà nessuna riga (`_Timeout` è `BaseException` e passa). Test `test_unexpected_error_keeps_session_start` (attraverso l'hook: legame fatto, stato presente, niente «in errore») e `test_sqlite_error_is_not_swallowed`.

**m13. Blocco illeggibile fa fallire la fotografia.** INDIRIZZATO. `bin/tollgate_core/snapshot.py:108-114`: con `DbError` `queue` è `summary_without_db(token)`, le stesse sette chiavi della decisione 21; i lavori restano. Test `test_unreadable_block_keeps_snapshot`. I contatori a 0 in quel caso sono ciò che l'istruzione chiedeva («lo stato dal solo token»).

**m14. `board_token` importato da un altro file di test.** INDIRIZZATO. `tests/helpers.py:55-68`; nessun altro import da `tests.test_snapshot`.

**m15. Copertura.** INDIRIZZATO. `test_line_within_budget` con righe da 400 caratteri (il limite dei 1500 lavora; mutazione verificata); `test_unsafe_token_through_hook` (file 0644 attraverso l'hook); `test_boards_page` cerca «issue doppia» e `/data/lavoro/x`.

**m16. `sync` staccata dall'elenco in `gestionale.md`.** INDIRIZZATO. `docs/uso/gestionale.md:32`.

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important.

- **Minor.** `docs/uso/bacheche.md:248-249`: «da Bash passa sempre» vale salvo quando il collegamento stesso si chiama `board-token` o il suo percorso contiene `.config/tollgate` (sonda: `cat <cartella>/board-token` su un collegamento con quel nome è negato). La pagina dichiara un limite un po' più largo del vero: non promette niente in più. Stessa cosa per «con `Read` passa quando la cartella è vera». Si può lasciare.
- **Minor.** `docs/uso/bacheche.md:152`: la riga del registro è citata senza l'ora che `log_error` mette davanti (`ghdrain.py:71`). Solo forma.
- **Minor.** `docs/uso/bacheche.md:53`: «All'avvio di una sessione, dove tollgate è attivo, l'avvio di sessione lo dice a Claude» ripete «avvio di sessione» due volte. Solo forma.

Controlli chiesti dal dispatch, senza rilievi: `except Exception` in `session` non inghiotte `sqlite3.Error` (testato); la forma di `queue` con il blocco illeggibile è quella della decisione 21; i passi del token sono chiari, in ordine, senza URL inventati, e dicono due volte di non incollare il token in chat (`:36`, `:40`); nessun dato della macchina o dell'account.

### Osservazioni fuori ambito

- `docs/uso/bacheche.md:231` (testo non toccato dal giro): «Un `Read` o un `Grep` … scritti con `~`, `$HOME`». Un `$HOME` letterale nel percorso di un `Read` o di un `Grep` non è negato (sonda: nessuna decisione), ma lo strumento non espande `$HOME`, quindi non legge niente: nessuna fuga. `$HOME` vale per Bash (`:234`). Basterebbe togliere `$HOME` da `:231` o spostarlo alla riga di Bash. Da ledger.
- `:254` («un comando offuscato, per esempio con le virgolette in mezzo ai nomi»): vero solo se le virgolette spezzano anche il nome del file (`board-tok""en` passa; `toll""gate/board-token` è negato perché la parola finisce con `/board-token`). Limite dichiarato per eccesso, non una promessa.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

### Per il rapporto del merge

Cosa cambia per l'utente nei progetti, in parole semplici:

- C'è una pagina nuova, `docs/uso/bacheche.md`: spiega il token delle bacheche, la coda delle scritte verso GitHub e i comandi `board`. Per ora è la base: nessuna parte di tollgate scrive ancora sulle bacheche (arriva con C4b e C5). Chi non mette il token non vede nessuna differenza.
- La pagina ora dice passo per passo come si fa il token su GitHub (un token classico, con il solo permesso `project` e una scadenza) e come si mette: da un terminale proprio con `board token set`, mai in chat e mai chiedendo a Claude di copiarlo.
- La pagina dice chiaro che la protezione del file del token non è una cassaforte, ed elenca le strade che restano aperte, anche per chi ha la cartella `~/.config` collegata a un'altra cartella. Le difese vere sono i permessi del file e un token che può toccare solo le bacheche.
- All'avvio di una sessione Claude riceve una riga sulle bacheche solo quando serve una mossa dell'utente (scritte abbandonate, token rifiutato o scaduto, `gh` non autenticato, file del token non sicuro), con il comando da lanciare. Un errore in questa riga non fa più perdere il resto dell'avvio.
- `board status` dice come sta la coda, `board sync` manda subito ciò che aspetta, `board retry` rimette in attesa le scritte abbandonate. `board token status` dice con un codice perché un file non è sicuro, e la pagina spiega ogni codice.
- Su GitHub non vanno mai note di ricerca, veti, rilievi, percorsi della macchina, nome del computer, nome utente, token, link di altri siti. Il filtro è severo e ferma anche qualche testo innocuo: la pagina dice quali.
- La fotografia per il gestionale ha un campo nuovo, `queue`, e gli eventi un tipo nuovo, `sync`. Se il dato del blocco della coda è rovinato, la fotografia dei lavori esce lo stesso.
- Limite dichiarato: in un caso raro (errore di GitHub subito dopo aver creato un'issue) può nascere un'issue doppia.
