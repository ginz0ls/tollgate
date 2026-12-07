# Revisione finale del ramo `c4b-bacheche` (C4b-1: le bacheche)

Pacchetto: `review-finale-a4261b0..f9f5af9.diff` (12 commit, `a4261b0..f9f5af9`). Revisore Fable, in sola lettura. Il codice è stato letto al commit (`git show HEAD:…`); le sonde sono girate su una copia `git archive HEAD` in `/tmp/tollgate-finale-*`, con `HOME` temporanea e `TOLLGATE_GH` = il `fakegh` della copia. La copia è cancellata; gli script restano in `W/sonda-finale/`. Nessun processo lasciato vivo, nessun `gh` vero, nessuna rete.

## 1. Verdetto

**Da correggere prima del merge: un important (F1), che si chiude con una frase nella pagina e nella spec più una scelta dell'utente, e 8 minori del ledger.** Il resto del ramo regge: nessun critical.

Conteggi dei rilievi nuovi: **0 critical, 1 important, 6 minor**.

## 2. Rilievi

### F1 (important): un hook di un subagente chiude l'attesa per un effetto, anche se l'agente è davvero fermo

- **Dove:** `bin/tollgate_core/boards.py:236` (`_effect_veto`, regola b: `session_seen.last_seen` più recente dell'ora del veto); `bin/tollgate_hooks/runner.py:287` (`sessions.touch` per ogni hook con un `session_id`, anche con `agent_id`); la promessa in `docs/uso/bacheche.md:146` e nella spec `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1681`.
- **Cosa:** gli hook di un subagente portano lo stesso `session_id` del coordinatore (lo dicono i campioni reali di `spikes/fixtures/hook-inputs/samples.json`: nelle sessioni con un subagente, i campioni con `agent_id` e quelli senza hanno la stessa sessione). Quindi ogni hook di un subagente aggiorna `session_seen` e supera il veto. Due casi, tutti e due provati:
  - il veto nasce **dentro un subagente** (un implementatore lancia un comando con effetti): il subagente si ferma e torna, il suo `SubagentStop` supera il veto, la scheda torna a `In corso` / `agente`. Il coordinatore poi chiede all'utente di approvare e si ferma: la scheda dice `In corso` per tutta l'attesa (sonda S4: `Aspetta te` dopo il veto, `In corso` e `effect_wait` falso dopo `SubagentStop`);
  - il veto nasce nel coordinatore **mentre un subagente lavora**: il primo hook del subagente lo supera (sonda S1, stesso esito).
- **Perché conta:** la pagina promette «la scheda va in `Aspetta te` finché l'agente non fa altro o tu non approvi», e la decisione 4 (confermata dall'utente l'1/12/2026) elenca i costi, ma questo non c'è. Nell'uso di tollgate i comandi li lanciano spesso gli implementatori, che sono subagenti: per loro l'attesa di un'approvazione dura sulla bacheca pochi secondi. Nella parte 1 il danno è una colonna sbagliata; nella parte 2 la stessa regola (`notify_skip`, `assignee`) farebbe saltare l'avviso su Telegram.
- **Gravità:** important, perché una frase che l'utente legge è falsa in un flusso normale. Non è un critical: nessun dato esce, nessun esito di hook cambia.
- **Come correggere prima del merge (costa poco):** scrivere il costo, senza cambiare il codice.
  - `docs/uso/bacheche.md`, «Quando la scheda resta indietro», nella riga del veto: se il comando fermato l'ha lanciato un subagente, o se un subagente sta ancora lavorando, la scheda torna a `In corso` al suo primo hook, anche se serve ancora il tuo sì;
  - spec 12.2, «Le cose in attesa», tra i costi; una nota datata nel progetto di C accanto alle note di 4.2 o 4.3.
  - **Test che deve prima fallire:** in `tests/test_docs.py`, un test che vuole la parola `subagente` nella riga del veto di «Quando la scheda resta indietro» (oggi rosso). In più, un test che fissa il comportamento dichiarato in `tests/test_boards.py` (veto con `agent_id`, poi `SubagentStop`: `In corso`), così la parte 2 lo trova scritto.
- **La regola vera** (cambiare quando un veto è superato) chiede una scelta: è nella sottosezione qui sotto.

### F2 (minor): due hook insieme possono lasciare in coda il valore vecchio di `Status`

- **Dove:** `bin/tollgate_core/boards.py:326-352` (`_card`: i valori si calcolano, poi si mettono in coda in transazioni separate).
- **Cosa:** l'hook A legge lo stato prima del veto, l'hook B registra il veto e mette `Aspetta te`, poi A mette `In corso` (sostituzione, `rev` nuovo). A scrive un `board_seen.seq` vecchio, quindi il giro dopo rimette a posto. Ma dopo un veto il modello di solito si ferma: senza un altro hook la scheda resta `In corso`.
- **Perché:** la decisione 12 dice che due hook insieme sono «idempotenti»; vale per le voci uguali, non per un giro partito prima che finisce dopo. La finestra è di pochi millisecondi e serve che i due hook siano in parallelo (strumenti lanciati insieme).
- **Come correggere:** alla fine del giro, se `last_event_seq` è cambiato rispetto a quello letto all'inizio, rifare il giro una volta. Si può portare nella parte 2 (Task 10), dove da questa voce dipende anche l'avviso.

### F3 (minor): `log_error` può sollevare, e allora l'esito dell'hook cambia

- **Dove:** `bin/tollgate_core/ghdrain.py:77-80` (prende solo `OSError`); `bin/tollgate_hooks/runner.py:386-388` (la chiamata non è protetta).
- **Cosa:** un messaggio d'errore con un carattere che `utf-8` non scrive (un surrogato, da un percorso con byte non validi) fa sollevare `UnicodeEncodeError` a `log_error`. In `run_hook` l'eccezione arriva all'`except Exception` esterno: `errore interno`, e per un hook di controllo che aveva **eseguito** un effetto approvato l'esito diventa un veto (sonda S2: `log_error` solleva; l'hook non di controllo esce 0 con «errore interno» su stderr).
- **Perché:** la decisione 12 dice «ogni eccezione di `refresh` si ferma lì». Oggi nessun messaggio di `refresh` porta un percorso, quindi il caso non è raggiungibile in pratica: per questo è un minore.
- **Come correggere:** `errors="backslashreplace"` nell'`os.fdopen` di `log_error` (una parola), oppure `except Exception` attorno alla chiamata in `runner`.

### F4 (minor): un'attesa per un effetto di un lavoro senza scheda tiene il giro acceso a ogni hook

- **Dove:** `bin/tollgate_core/boards.py:463`.
- **Cosa:** `effect_wait` diventa vero anche per un lavoro piccolo senza scheda, o con `project_board` falso (sonda S3: scheda vuota, `board_seen` con `effect_wait` vero, il giro senza eventi nuovi gira lo stesso). Il turno di quel lavoro non serve a nessuna voce, ma il giro intero si rifà a ogni hook del repo finché il veto non è superato; se la sessione del veto è chiusa, per sempre.
- **Come correggere:** contare `effect_wait` solo per i lavori che hanno la scheda (`project_board` vero e `_has_card`). Nella parte 2 il turno servirà anche a `assignee`: si decide lì.

### F5 (minor): un processo morto tra `CreateProject` e `LinkRepo` lascia la bacheca scollegata

- **Dove:** `bin/tollgate_core/ghops.py:643-651` (`_heal`).
- **Cosa:** la riparazione del collegamento scatta se il Project è stato creato in questo svuotamento o se `last_error` non è nullo. Uno svuotatore ucciso (spegnimento, `kill`) tra le due chiamate non registra nessun fallimento: la voce resta con `error_class` nullo, lo svuotamento dopo trova il Project già fatto e non collega. Le colonne si riparano lo stesso (regola c), il collegamento no, finché una voce di quella bacheca non fallisce.
- **Perché:** la ruling T5-M1 nomina proprio «un processo morto tra `CreateProject` e `LinkRepo`» come caso coperto; il codice copre il limite di frequenza e ogni fallimento registrato, non la morte del processo. La spec (12.2) non lo promette, quindi nessuna frase per l'utente è falsa.
- **Come correggere:** dirlo tra i costi della spec 12.2 («un processo ucciso tra la creazione e il collegamento lascia la bacheca scollegata fino al primo fallimento di una sua voce»). Una correzione vera vorrebbe leggere i repo collegati al Project: da valutare con C6.

### F6 (minor): spec e pagina dicono due cose sul collegamento tolto a mano

- **Dove:** spec `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1685` («un collegamento tolto a mano non torna»); `docs/uso/bacheche.md:116` («Un collegamento al repo tolto a mano torna alla prossima riparazione»).
- **Cosa:** per il codice ha ragione la pagina: `_heal` ricollega dopo ogni fallimento di una voce. La frase della spec è quella della decisione 5, di prima della ruling T5-M1.
- **Come correggere:** nella spec, «un collegamento tolto a mano torna solo alla prossima riparazione (dopo un fallimento di una voce)».

### F7 (minor): `fakegh` accetta qualunque colore per un'opzione

- **Dove:** `tests/fakegh.py:613`.
- **Cosa:** `_new_options` vuole `name`, `color` e `description`, ma non controlla che `color` sia uno dei colori di GitHub (la pagina ufficiale li dà come elenco chiuso). I colori che tollgate manda oggi sono tutti validi, quindi nessun danno dimostrato: un colore sbagliato in `boardview.COLUMN_OPTIONS` passerebbe i test e fallirebbe su GitHub vero.
- **Come correggere:** un elenco chiuso dei colori in `fakegh`, con il commento «dalla pagina ufficiale». Si può fare con la prova dal vivo di C6.

### Rilievi che chiedono una scelta dell'utente

- **F1, la regola.** La decisione 4 (confermata dall'utente l'1/12/2026) dice che l'attesa per un effetto finisce «appena l'agente fa qualcos'altro», e lo deduce da un hook qualunque della sessione. Con i subagenti questo chiude l'attesa troppo presto. Le strade:
  1. **Accettare il costo e scriverlo** (pagina, spec, progetto): gratis, si fa prima del merge. È la correzione proposta sopra.
  2. **Cambiare la regola nella parte 2**, prima che gli avvisi su Telegram ci si appoggino: per esempio, un veto è superato solo da un hook del coordinatore che avvia uno strumento nuovo, non da un hook con `agent_id` né dal ritorno di un subagente. Tocca `boards`, `runner` e i test; costa un task della parte 2.
  
  Consiglio: la 1 adesso, e la 2 come ruling dello scan pre-flight della parte 2. Senza la 2, un comando con effetti lanciato da un implementatore non farà mai partire l'avviso.

## 3. Triage dei minori del ledger

| # | Task | Rilievo | Motivo | Esito |
|---|---|---|---|---|
| 1 | 2 | `mark_failed` non guarda il `rev` | La parte 2 aggiunge `mark_failed(..., rev=)` per il notificatore (decisione 23, N4 bis): va fatto lì anche per lo svuotatore. | rinviato |
| 2 | 1 | `fakegh`: «S15 non registrato», punto finale del messaggio di `node(id:)` | Corretto nel ramo: `tests/fakegh.py:501-505` ha il messaggio con il punto e cita C4b S15. | nessuna azione |
| 3 | 1 | `test_no_page_promises_project_only` non prende «solo `project`» né «solo lo scope» | Corretto: le due frasi sono nell'elenco (`tests/test_docs.py:232-233`). | nessuna azione |
| 4 | 1 | `bacheche.md:11` «Il token serve solo per le bacheche» | Corretto: ora dice «tollgate lo usa solo per le bacheche». | nessuna azione |
| 5 | 1 | messaggio lungo con tutti e due gli scope assenti | È alla lettera del piano e si legge bene. | nessuna azione |
| 6 | 2 | tipo sconosciuto con payload illeggibile abbandonato da `broken` | Corretto: `ghqueue.broken` salta i tipi fuori da `KINDS`. | nessuna azione |
| 7 | 2 | `_release_lock` che solleva lascia aperta la connessione | Corretto: la connessione si chiude nel `finally` esterno di `drain`. | nessuna azione |
| 8 | 2 | commento fuorviante sul lucchetto | Corretto: il commento ora dice i due casi (libero, preso da un altro). | nessuna azione |
| 9 | 2 | ramo di R con il lucchetto preso da un altro senza test | Corretto: `test_recheck_lock_taken_by_another` (`tests/test_ghdrain.py:796`). | nessuna azione |
| 10 | 2 | F4 e l'evento `retry` dopo una sostituzione | Solo osservabilità: la voce e i suoi tentativi sono giusti. | nessuna azione |
| 11 | 2 | F5 con `uses` statico toglie `auth_agent` dopo una `field_value` su una bozza | Imposto dalla decisione 10; il blocco torna da solo al primo uso dell'agente. | nessuna azione |
| 12 | 2 | riga oltre il margine in `ghqueue.py` | Corretto: nessuna riga oltre 120 caratteri nei moduli del ramo. | nessuna azione |
| 13 | 3 | `boardview.minute` con anni sotto il 1000 | Le ore di tollgate non stanno mai lì; un errore finirebbe in `board-errors.log` senza toccare l'hook. | nessuna azione |
| 14 | 3 | `boardview.minute` accetta una data senza ora | Chi la chiama passa solo ore di `clock.fmt`. | nessuna azione |
| 15 | 3 | `pr_label(0, …)` dà `#0 aperta` | Il numero di una PR viene da GitHub e non è mai 0. | nessuna azione |
| 16 | 3 | scelte senza test esatto | I valori sono elenchi chiusi e innocui; un test in più non protegge niente. | nessuna azione |
| 17 | 3 | `_CI_LABELS` è un `dict` modificabile | È privato e nessuno lo scrive. | nessuna azione |
| 18 | 3 | `effective_turn` in `column` non cambia niente | Tenuta apposta: la regola resta in un punto solo. | nessuna azione |
| 19 | 4 | M1-M6 della revisione del Task 4 | Corretti nel giro 1: i commenti «supposto» e «mai visto da GitHub vero», `hides_private` e il campo non a scelta singola ci sono in `tests/fakegh.py`. | nessuna azione |
| 20 | 5 | ogni riparazione rimette le colonne dell'utente in fondo | La pagina lo dice (`bacheche.md:116`). | nessuna azione |
| 21 | 5 | `field_value` `safe` che crea campi: «nome già preso» dopo un 500 | Si sistema da sé: al tentativo dopo il campo si trova e la scrittura passa (un rifiuto su tre). | nessuna azione |
| 22 | 5 | `field_value` sul Project «tollgate» senza `_own_repo` | Oggi nessun produttore la manda; chi la aggiunge (C5 o C6) deve passare dal controllo dell'account. | rinviato |
| 23 | 5 | M2, M6, M7 | Corretti nel giro 1: `_create_field` non ha più il `rejected` in più. | nessuna azione |
| 24 | 5 | `_repo_card` controlla ancora l'`id` di `RepoCard` | Un controllo in più su un campo che `RepoCard` dà sempre; se fallisse, fallirebbe solo la scheda del repo. | nessuna azione |
| 25 | 5 | `repo_counts` e `_repo_id` senza una cache comune | `repo_counts` avrà chiamanti con C5: la cache comune si fa lì. | rinviato |
| 26 | 5 | parte alta di `task-5-report.md` superata | È un file del workspace, vale il «Fix round 1». | nessuna azione |
| 27 | 6 | `tests/test_hook_engine.py` non toccato | I test dell'esito ci sono, in `tests/test_boards.py`. | nessuna azione |
| 28 | 6 | `card_values(..., now)` non usa `now` | È la firma dell'interfaccia per la parte 2 e per C6. | nessuna azione |
| 29 | 6 | m1-m5, m7 | Corretti nel giro 1: i test `test_no_git_without_token`, `test_submit_card_refused_and_signals`, `test_answered_read_once_per_round` ci sono, e `_duplicate_lines` stampa una riga sola. | nessuna azione |
| 30 | 7 | M1-M10 della revisione del Task 7 | Corretti nel giro 1: le frasi sono nella pagina (`bacheche.md:65`, `:73`, `:78`, `:116`, `:122`, `:146`). | nessuna azione |
| 31 | 6 | impronta di un rifiuto con un `field` fuori dal payload | Non raggiungibile: i payload del produttore hanno forma fissa. | nessuna azione |
| 32 | 6 | voce di `board_refused:` con `fields` | La spec 12.2 dice già `{"fp", "fields", "codes"}`; la docstring è la riga 41. | nessuna azione |
| 33 | 6 | «1 schede del repo in più» | È una riga che l'utente legge (`board_cli.py:265`): una riga di codice e un caso di test. | da correggere |
| 34 | 7 | `bacheche.md:78` e `:122` incomplete; singolare controllato a mano | Tre rilievi, il più severo è da correggere: due frasi che l'utente legge (la scheda del repo parte subito anche alla chiusura; l'hook che esegue un effetto approvato). | da correggere |
| 35 | 8 | nota del progetto `:98`: la riga «Piccolo» «non vale» | La ruling D16f dice di ammorbidirla in questo giro. | da correggere |
| 36 | 8 | spec 11.2 «rifatta con una chiave piccola» | I fatti sono del secondo giro, con `project` e `repo`: una frase. | da correggere |
| 37 | 8 | spec 16: automazioni senza la loro pagina, notifiche | Un fatto senza la sua fonte nella tabella dei fatti: una riga. | da correggere |
| 38 | 8 | D18 tra le ruling che cambiano la spec | Non cambia nessuna sezione: si toglie dall'elenco. | da correggere |
| 39 | 8 | spec `:1685` «prima di tutto il controllo dell'account» | Prima c'è solo il controllo della forma, che non chiama GitHub: la frase non inganna. | nessuna azione |
| 40 | 8 | progetto `:119` senza l'eccezione degli hook di controllo | Un rimando alla spec 3.2: una frase. | da correggere |
| 41 | 8 | docstring di `boards.refused` | Dice ancora `{"fp", "codes"}` (`boards.py:93`): una riga. | da correggere |

Esiti: 8 da correggere, 30 nessuna azione, 3 da portare nella sezione 8 del piano principale.

## 4. Le ruling del controller

Le ho rilette tutte (37 righe `Ruling:`). Non ne contesto nessuna nel merito. Due note:

- **T5-M1.** Il motivo nomina «un processo morto tra `CreateProject` e `LinkRepo`», ma il codice copre solo i fallimenti registrati (`last_error` non nullo). La regola va bene; il motivo promette più di quanto fa (F5).
- **D6.** Confermo la conseguenza già scritta nel ledger: dopo `STALLED` niente ricontrollo. In più, sotto `force` (`board sync`) una voce dietro una testa fallita resta sempre «non provata», quindi `board sync` finisce `STALLED` e non ricontrolla mai: va bene, perché `board sync` lo rilancia l'utente.

Le decisioni «utente» (1, 2, 4, 6, 16) non le discuto. Della 4 segnalo solo il costo non scritto (F1).

## 5. Cosa ho controllato e non ha dato rilievi

- **Token.** Nessun valore di token nel registro di `fakegh`, negli argomenti, negli eventi o in `board-errors.log` (sonda S5: 76 chiamate, `PROVA-123` assente dal registro). Nessuna forma di token nelle righe aggiunte.
- **Titoli fuori dalla riga di comando.** Nella sonda S5 il titolo della bacheca non compare in nessun `argv`.
- **Dal produttore a `fakegh`.** I task 2, 4, 5 e 6 insieme funzionano: primo hook, 12 voci chiuse, bacheca del repo creata, collegata e con le cinque colonne, scheda con gli 11 valori, scheda del repo con i sei campi; dopo un veto, `Aspetta te` e `una tua decisione`; nessuna voce rimasta, nessun errore.
- **Dati della lista «non va mai».** I valori vengono solo da `boardview` (elenchi chiusi), numeri, `AAAA-MM-GG HH:MM` e `#<n>`; il corpo della scheda del repo è solo il link.
- **Hook.** `refresh` gira dopo `render`; esce senza token prima di ogni lettura del DB; nessun `git` senza token; `_Timeout` e `sqlite3.Error` presi; `tx` fa `ROLLBACK` anche su `BaseException`.
- **Chiusura.** Scelta per `seq`, mai per ora; un `board_seen` vecchio scritto da un giro lento fa solo rifare il giro.
- **Doppioni.** Project col `number` più basso; la scheda del repo in più è «la prima nell'ordine di GitHub», e la pagina lo dice.
- **Riparazione da sé.** Solo sui Project col titolo `<repo> · tollgate`; le opzioni dell'utente restano con il loro `id`; solo le due colonne nuove partono senza `id`.
- **Repo di altri.** `_own_repo` è la prima chiamata di `set_field` e di `update_repo_card`: nessuna scrittura prima.
- **O3, R, K2.** Nessun doppio invio tra due svuotatori (il secondo esce sul lucchetto, e R rilegge `due()` dopo averlo ripreso); ogni (`id`, `rev`) parte al più una volta; una sostituzione durante la chiamata riparte nel giro dopo.
- **Ciò che non doveva cambiare.** `git diff main..HEAD --stat` vuoto su `bin/tollgate_gate/`, `skills/rules-*`, `templates/`, `docs/profili/`, `agents/`, `spikes/c4/probe.py`, `spikes/gh-p4/ghguard.py`; di `skills/` solo `skills/setup/SKILL.md`; nessuna migrazione, busta degli eventi e fotografia invariate; nessun `__pycache__` tracciato.
- **Nomi.** Nome utente, host, login e nome del repo di prova: zero nelle righe aggiunte (i conteggi nei file sono tutti di prima del ramo). Nessun nome della parte 2 in codice e pagine, salvo le due frasi «fino a C4b-2». Nella riga `| **C4b` del piano principale non c'è «C4b-1 unita su».
- **Test mirati sulla copia**, con `PYTHONWARNINGS=error::ResourceWarning`: `test_layers`, `test_analysis_isolation`, `test_boardview`, `test_boards`, `test_outbound_canaries`, `test_docs`: 88 test, verdi.

Non ho lanciato la suite completa (la fa il controller). Non ho riletto riga per riga il progetto di C e il piano principale: di quelli ho controllato le righe dei minori 35 e 40, le note nuove e la riga `| **C4b`; il resto l'ha coperto la revisione del Task 8.

## 6. Osservazioni positive

- La pagina d'uso dice il token con `project` e `repo` senza giri di parole, in ogni punto.
- `fakegh` perde davvero i valori delle schede senza gli `id` (S2): i test della riparazione provano qualcosa.
- Il giro del produttore non fa nessuna scelta con un'ora: regge alle corse tra hook e comandi.
- Ogni pezzo dei documenti mai visto da GitHub vero ha il commento accanto.
