# Task 10 — giro di correzione 1

La revisione (`task-10-review.md`, in questa cartella: leggila per intero) non ha rilievi Critical; ha un **Important** sulla pagina d'uso e sedici minori. Per le parti di codice prima un test che fallisce, poi la correzione; per le pagine, `tests/test_docs.py` dove può fissare la frase.

## Important (da correggere)

**I1. Tre righe di «Cosa non ferma» di `docs/uso/bacheche.md` (`:229`, `:232`, `:233`) fanno credere che, con la cartella di configurazione collegata, quelle strade siano chiuse.** Solo testo, come dice il revisore: in `:229` la condizione vale solo per il `Grep` («il comando Bash passa sempre; lo stesso percorso in un `Grep` passa quando la cartella di configurazione è una cartella vera»); in `:232` e `:233` «passa sempre da Bash; con `Read` e `Grep` passa quando la cartella di configurazione è una cartella vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`». Verifica ogni frase sul codice (`bin/tollgate_checks/token_file.py`, `hooks/run`) e sui test (`test_declared_limits_pass`, `tests/test_wrapper.py`): se un caso non ha un test, aggiungilo.

## Minori da correggere nello stesso giro (decisione del controller)

- m1. `:219` «Le scritture con `Edit`, `Write` e i comandi Bash che tollgate riconosce come scritture» (non «ogni scrittura»).
- m2. `:147` «non creano e non migrano il database»; sotto `board drain` la riga nel registro degli errori con un token presente ma non leggibile.
- m3. `:117` «Lo dicono `board sync` e `board token check`».
- m4. `:42` la riga d'avvio arriva a Claude, dove tollgate è attivo, che la riferisce (forma di `comandi.md`).
- m5. `:33` il codice del motivo accanto a ogni descrizione di `non sicuro (<motivo>)` (`symlink`, `not_file`, `owner`, `mode`, `dir`, `dir_mode`), compresa la cartella di un altro utente.
- m6. `:29` login di `gh`: il valore si porta nel file sempre con `board token set`, in un terminale proprio, mai chiedendo a Claude di copiarlo e mai incollandolo in chat.
- m7. Prima di «Come si mette»: il passo «fai il token su GitHub» (dove si trova **Tokens (classic)** nelle impostazioni per sviluppatori, **Generate new token (classic)**, una nota, una scadenza, spuntare solo `project`), come nei passi del piano (`sonda.md`, «Cosa prepara l'utente», punto 2).
- m8. Una parola tra parentesi alla prima comparsa di «scope» (un permesso del token), «hook», «pipe», «glob», «sandbox», «coordinatore», «MCP»; `board token remove` vuole un terminale vero, come `set`.
- m9. I due limiti e il falso rifiuto del filtro che mancano (una chiave non prevista compare nel registro degli eventi; i valori dei campi di una bacheca non hanno le menzioni spente: lo verifica C4b; un testo con più del doppio del massimo contando i caratteri invisibili è rifiutato).
- m10. `docs/uso/comandi.md:135` «nessuno crea né migra il DB».
- m11. In «Cosa dice l'avvio di sessione»: `coda ferma: token non sicuro` all'avvio e `coda spenta: token delle bacheche non sicuro` in `board status` sono la stessa cosa.
- m12. `session._queue_line`: `except Exception` attorno al calcolo della riga accessoria (non deve far cadere il controllo `session`); `sqlite3.Error` resta libera di salire come fa il runner. Test.
- m13. Fotografia con un blocco illeggibile in `meta`: `queue` con lo stato dal solo token (la fotografia dei lavori non deve fallire per questo). Test.
- m14. `board_token` dei test spostato in `tests/helpers.py`.
- m15. `test_line_within_budget` con righe di checkpoint lunghe (spinge il limite dei 1500 caratteri); un caso attraverso l'hook con un file del token davvero non sicuro (permessi 0644, in una `HOME` temporanea); `test_boards_page` cerca anche l'issue doppia (S22) e un limite del filtro.
- m16. `docs/uso/gestionale.md:38-40`: la voce `sync` nello stesso elenco dei tipi.

## Come (questa volta in due tempi: decisione del controller)

1. Fai le correzioni e lancia SOLO i test mirati: `python3 -B -m unittest tests.test_docs tests.test_check_session tests.test_snapshot tests.test_check_token_file tests.test_wrapper tests.test_outbound_canaries tests.test_manifest`. **Non lanciare la suite completa e non committare**: la corsa unica e i commit li fa il passo successivo, che raccoglie anche le correzioni dei documenti del Task 11. Lascia le modifiche nel worktree, con `git add` dei soli file tuoi se ne crei di nuovi.
2. Aggiungi «Fix round 1» in fondo a `task-10-report.md` (per ogni punto: cosa, test, comando, output), con l'elenco esatto dei file che hai toccato (servirà per il commit).
3. Rispondi solo con: Status, elenco dei file toccati, una riga sui test mirati, dubbi.

Stesse cautele del brief: niente dati della macchina o dell'account nelle pagine; mai `bin/tollgate` con lo stato vero; mai il file vero del token; mai amend.
