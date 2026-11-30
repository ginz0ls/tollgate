# Task 11: ri-revisione del giro di correzione 1

Ri-revisore Fable, sola lettura. Oggetto: commit `58612c8` su `fca7f9f` (due file: spec del nucleo e piano principale; 18 righe aggiunte, 16 tolte). Metodo: diff a parole (`git diff --word-diff=porcelain -U0`), ogni frase nuova confrontata con il codice a `58612c8`, con il rapporto della sonda e con `fatti-verificati.md`.

Abbreviazioni: **S** = `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`; **C** = `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`; **P** = `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`. I numeri di riga sono quelli dei file a `58612c8`.

Il report («Fix round 1») nomina `tests.test_docs` e la suite con l'output (4856 test verdi su 3.11 e 3.13, `exit 0`); ciò che afferma sul diff corrisponde. `tests.test_docs` rilanciato su una copia `git archive 58612c8` in `/tmp/tollgate-rev-…` (repo con un commit, `GIT_CONFIG_GLOBAL=/dev/null`, `python3 -B`): `Ran 8 tests … OK`; cartella cancellata.

### Verdetti sui rilievi

- **I1. S 7.4: la frase sui resti delle scritture interrotte prometteva più del codice.** INDIRIZZATO. La frase è tolta dal punto «Comandi Bash» (S:880) e riscritta nel punto «Letture con `Read` e `Grep`» (S:879) con il testo del revisore. Controllata sul codice: il wrapper cerca `board-token` come testo (`hooks/run:96`), `token_file` nega perché il percorso sta nella cartella (`token_file.py:63-65`), `TOKEN_MENTION` finisce con `board-token$` e quindi non prende `board-token.<…>` (`token_file.py:24`); il limite citato «sotto» c'è (S:882, «con la cartella di configurazione collegata un comando Bash che nomina la cartella reale senza il nome del file»).
- **I2. P «Da C4a, per C4b»: mancava la voce su `kick` che legge il token.** INDIRIZZATO. P:180, con la frase del revisore; `ghdrain.py:301` chiama `boardtoken.read(state)` e scarta il valore. Il rientro è quello delle altre voci.
- **m1. S2, S3 e S15 detti «persi» senza distinguere.** INDIRIZZATO. S:4, S:2220, S:2413, P:172; corrisponde al rapporto della sonda (`docs/verifiche/2026-11-25-c4-sonda.md:32-33`, `:45`, `:65`).
- **m2. S:820, costo con `~/.config` collegato.** INDIRIZZATO. «di un percorso che contiene `/tollgate` (anche `tollgate.toml`), dove tollgate è attivo» (`hooks/run:97`).
- **m3. S:879, il controllo descritto da solo.** INDIRIZZATO. Aggiunto «quando il wrapper la fa arrivare a Python (7.1): un collegamento che non nomina il token non ci arriva (sotto)».
- **m4. S:1355, parentesi di `read`.** INDIRIZZATO. «(vuoto, con spazi, oltre 255 caratteri, a grana fine) né uno con caratteri non stampabili» (`boardtoken.py:149`, `:155-166`; `TOKEN_MAX_LEN = 255`).
- **m5. «che chiama solo `ghdrain`».** INDIRIZZATO. S:1672 «chiamato solo da `ghdrain`», P:51 «chiamate solo da `ghdrain`».
- **m6. S:267, «chi lo chiama».** INDIRIZZATO. «l'utente o il coordinatore».
- **m7. Tre dettagli di `ghcli`.** INDIRIZZATO. S:1355: nessun confine a sinistra (`ghcli.py:57-60`) e `Secret` vuoto come `ValueError` (`ghcli.py:85-87`, con il motivo scritto nel codice); S:1673: `retry_after_s` (`ghcli.py:357-369`, `RATE_LIMIT_MIN_S = 60`). Nota: `call` lo calcola solo per la classe `rate_limit` (`ghcli.py:399`), che è l'unico caso in cui il valore serve; la frase non dice il contrario.
- **m8. Sostituzione e `work`, campo di un altro tipo, tetto delle pagine.** INDIRIZZATO. S:1666 «aggiorna `work`» (`ghqueue.py:108-110`); S:1672 «Un campo esistente di un altro tipo è `rejected`» (`ghops.py:343-345`) e «al più `ghops.MAX_PAGES = 100` pagine: oltre è `transient`» (`ghops.py:35`, `:212`, `:225`).
- **m9. S:2211, fonti.** INDIRIZZATO. Aggiunte le due pagine; tutti e due gli indirizzi sono in `fatti-verificati.md` (righe 34 e 35), nessuno inventato. La riga ha ancora quattro `|`.
- **m10. P:179, «`board status` solleverebbe».** INDIRIZZATO. Il difetto non c'è più: «`board status` e `board sync` escono con un errore» (`cli.py:611-613`). La parte nuova sullo svuotatore staccato è imprecisa: vedi il danno N1.
- **m11. P, voce sul checkout di sviluppo.** INDIRIZZATO. P:181; il corpo è giusto (`board_cli.py:4-5`, `:188`, `:216`, `:231`; `ghdrain.py:161`; `cli.py:291-313`). Il titolo è più largo del corpo: vedi il danno N2.
- **m12. S:33, doppio «(7.4)».** INDIRIZZATO. Ne resta uno; la riga ha ancora tre `|`.

### Danni nuovi nel diff della correzione

Nessun Critical, nessun Important. Due Minor:

- **N1 (Minor). P:179: «lo svuotatore staccato lo scrive in `board-errors.log`».** È vero per il comando `board drain` (`board_cli.py:203-211`), ma con un motivo sconosciuto in `meta` un hook non avvia mai lo svuotatore: `kick` chiama `ghqueue.active_block` prima di lanciarlo (`ghdrain.py:299`), il `DbError` è preso da `except Exception` (`ghdrain.py:306`) e `kick` torna `False`, senza scrivere niente. In pratica la coda dagli hook si ferma in silenzio, la riga delle bacheche all'avvio manca (`session.py`, `_queue_line`), e lo dicono solo `board status` e `board sync` (con il token presente: senza token `summary` non legge il blocco, `ghqueue.py:357-358`). Era la frase proposta dal revisore, copiata com'era. Frase giusta: «`board status` e `board sync` escono con un errore; `kick` non avvia più lo svuotatore e non scrive niente (un `board drain` lanciato lo scriverebbe in `board-errors.log`), quindi dagli hook la coda si ferma in silenzio».
- **N2 (Minor). P:181, titolo «Dal checkout di sviluppo solo `board token …` non tocca lo stato».** Più largo del codice: `board token set` e `board token remove` tolgono il blocco `auth` da `meta` di un DB che c'è già (`board_cli.py:38-59`), quindi scrivono nello stato. Il corpo («non creano e non migrano il DB») è giusto. Titolo giusto: «Dal checkout di sviluppo solo `board token …` non crea né migra il DB» (com'è in `interfacce.md:14`).

Controlli senza rilievi:
- Nessuna garanzia di sicurezza scritta più larga del codice (la frase di I1 ora dichiara il limite; quella su `Secret` e su `redact` corrisponde al codice).
- Il progetto di C non è nel diff: nessuna frase «utente» riscritta.
- S:4 comincia con «Revisione: **38**»; S:2413 comincia con `| 38 | 29/11/2026 |` e ha quattro `|` come prima. Le altre righe di tabella toccate (S:33, S:267, S:2211, P:51) hanno lo stesso numero di `|` di prima.
- Nelle parole aggiunte: 0 occorrenze del nome utente della macchina, dell'host (lungo e corto), del proprietario e del nome del repo di `origin`, del nome e dell'indirizzo di git, di `/home/`, della cartella sincronizzata, di forme di token, di prefissi di id di nodo, di SHA, di indirizzi di posta.

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Due Minor nuovi (N1, N2) nel piano principale, una frase ciascuno.

### Frasi che diventano false al merge

- **P:8** «**C4a eseguita il 29/11/2026, in attesa del merge** (ramo `c4-ponte-github`)» e «data e commit del merge si scrivono al merge»: da sostituire con la data e il commit del merge. Nella stessa riga «Suite su `main` dopo C2: 4520 test verdi» va aggiornata al numero dopo C4a.
- **P:30** (riga C4a della sezione 2) «**eseguita, in attesa del merge** (Task 1-11 sul ramo `c4-ponte-github`)».
- **C:3** «**C4a eseguita** il 29/11/2026 sul ramo `c4-ponte-github`, in attesa del merge».
- Restano vere dopo il merge, ma cambiano appena si scrive il piano di C4b: **P:8** «Il piano di C4b si scrive dopo il merge di C4a», **P:31** «**Stato:** piano da scrivere dopo il merge di C4a», **C:3** «il cui piano si scrive dopo il merge di C4a».
- Promemoria, non una frase falsa: **C:108** «la differenza va nel rapporto del merge».
- Nella spec del nucleo (righe 4 e 2413 comprese) e in `docs/uso/limiti.md` non ci sono frasi legate al ramo o al merge di C4a.
