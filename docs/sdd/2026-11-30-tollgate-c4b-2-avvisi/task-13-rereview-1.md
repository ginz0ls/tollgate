# Task 13 (C4b-2): ri-revisione del giro di correzione 1

Commit `58eab17` su FIX_BASE `a3bd5b8`. Ri-revisore in sola lettura. Le righe citate sono quelle dei file al commit `58eab17`.

**Come ho controllato.** Letti `rereview-rules.md`, i rilievi I1, I2, I3, M3, M4 di `task-13-review.md`, il brief (decisioni 22, 23, 29 e cautele), il «Fix round 1» del report con `task-13-fix-1-red.log`, `task-13-fix-1-green.log` e la coda di `suite-task-13-fix-1.log` (5103 test `OK` per i due interpreti, `exit 0`), e il diff una volta. Ho rifatto le prove E1, E1b ed E2 della revisione, più cinque sonde mie, su una copia `git archive 58eab17` in `/tmp/tollgate-rev-*` (repo con `git init` e un commit, `GIT_CONFIG_GLOBAL=/dev/null`, `env -i`, `HOME` e `TMPDIR` temporanei), solo nel processo del test con l'orologio finto di `NotifierCase`, il finto Telegram a file e `no_network()`: 10 casi, meno di 2 s, nessun processo staccato (`_spawn` sostituito), nessuna rete, nessun `gh`. La cartella è cancellata; nessun `notify-wait` vivo dopo. La suite non l'ho rilanciata. Il report nomina i test della correzione e ne mostra l'uscita; le sue affermazioni reggono sul diff.

### Verdetti sui rilievi

**[I1. Dopo un invio riuscito, se l'esito non si scrive, l'avviso riparte a ogni `poll` senza limite]** — **INDIRIZZATO.**
- `bin/tollgate_core/ghdrain.py:649-652`: l'(`id`, `rev`) e il risultato si ricordano in `self.sent` prima di aprire il DB; `:603-610`: al passo dopo, per quella coppia, solo `mark_done`, mai un invio; `:689-690`: nessun `transient` contato su una voce già partita.
- E1 rifatta (`mark_done` e `mark_failed` che sollevano, letture buone): **1 `sendMessage`** (prima 361), uscita `errors` dopo 20 s finti dalla scadenza, 5 righe nel registro (prima 762), voce `pending`, lucchetto libero, uscita scritta. E1b (solo `mark_done` guasto): **1 invio** (prima 3), `attempts` 0. `mark_done` che fallisce due volte e poi riesce: 1 invio, voce `done`, un solo `sync` `done`.
- Test: `tests/test_notifier.py:310-346` (`test_sent_once_when_outcome_not_recorded`); RED `361 != 1` nel log.

**[I2. Il ciclo non ha una fine quando un passo solleva sempre: `life` non vale e il registro cresce senza limite]** — **INDIRIZZATO.**
- `ghdrain.py:565-566`: `life` guardato in `run` prima di ogni passo; `:571-576`: uscita `errors` dopo `NOTIFY_MAX_FAILURES = 5` (`:68`) passi falliti di fila senza registrazione; `:731-735`: al tetto il successore solo se `upcoming()` legge una voce.
- E2 rifatta (`db.open_db` che solleva sempre): `notify_loop` **ritorna** dopo 20 s finti con `NR(exit_reason="errors")`, **5 righe** nel registro (prima 2161 in 3 ore, senza fine), nessun successore, lucchetto libero, uscita scritta. Con `life` 3 s e `poll` 1 s e lo stesso guasto: uscita `life` dopo 3 righe, nessun successore.
- Il ramo «passo che solleva ma la registrazione riesce» azzera il conto (`:571-572`), ma resta finito: ogni registrazione porta la voce verso l'abbandono (`MAX_ATTEMPTS`) e `life` vale comunque.
- Test: `tests/test_notifier.py:348-390`; RED: timeout a 120 s e successore avviato senza voci.

**[I3. Manca la guardia «`telegram.OPS` chiamato solo da `ghdrain`», e il report la dà per coperta]** — **INDIRIZZATO.**
- `tests/test_outbound_canaries.py:401-419` (`test_only_notifier_calls_telegram_ops`): ogni sorgente di `bin/` fuori da `telegram.py` e `ghdrain.py` con `module_uses(source, "telegram", ("OPS",))` vuoto, casi finti riconosciuti, controllo positivo su `ghdrain.py`. Rilanciato sulla copia: `OK`. Sonde mie sul riconoscimento: `import tollgate_core.telegram` con il nome intero, `from .telegram import OPS as T`, un alias del modulo e `getattr(telegram, 'OPS')` danno tutti `{'OPS'}`. Il RED mostra che un modulo di prova la fa scattare; nel worktree quel modulo non c'è più (controllato con `ls`). Il report è corretto nella frase che la dava per coperta.

**[M3. Due asserzioni fuori dalla regola M4 del controller (`assertIn` sul registro con la chiave finta)]** — **INDIRIZZATO.** `tests/test_notifier.py:515` e `:519`: `assertTrue(x in text, "testo fisso")`.

**[M4. `no_network()` manca in `NotifierProcessTest`]** — **INDIRIZZATO.** `tests/test_ghdrain.py:1977`: `self.enterContext(no_network())` in `setUp`, con l'import a `:27`; il docstring dice che non copre i figli.

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Due Minor, tutti e due costi che il report dichiara: li misuro qui perché vanno oltre la lettera delle decisioni 23 e 29 e li deve registrare il controller.

- **Minor N1. Un avviso in più per ogni riavvio del notificatore finché la scrittura del DB resta guasta** — `ghdrain.py:536` (memoria solo nel processo), `:575-576` (uscita `errors`).
  - Misurato: con E1 che dura, ogni `notify_loop` nuovo manda **un** avviso ed esce dopo 20 s finti (4 avvii → 4 invii, 5 righe di registro ciascuno); dopo l'uscita `errors` `kick_notifier` dà `True` (lucchetto libero, uscita scritta dopo il timbro). Oltre `stale` (30 minuti dalla prima scadenza) gli invii si fermano (provato: 0 invii a 31 minuti).
  - Giudizio contro la decisione 29 («un avviso doppio dopo un timeout»): il costo è più largo di quello scritto, ma non è più il difetto di I1. Servono insieme un guasto di scrittura che dura, un hook per ogni riavvio (K1 non parte da solo), il turno ancora dell'utente e meno di 30 minuti; il ritmo è al più uno ogni 20-25 s e solo con qualcuno che lavora alla macchina. Con il disco pieno nemmeno K1 parte (`:806` scrive il timbro prima di `_spawn`, e l'`OSError` lo ferma). Prima bastava il guasto, senza nessun hook: 361 in 32 minuti.
  - Accettabile senza un altro giro. Da scrivere nel registro accanto al costo della decisione 29. Rimedio possibile, non richiesto: un segno su file dell'(`id`, `rev`) mandato, letto dal notificatore successivo.

- **Minor N2. Un guasto breve del DB a cavallo della scadenza fa perdere l'avviso se l'utente è via** — `ghdrain.py:573-576`, `:736-737`.
  - Misurato: con `open_db` che solleva per 42 s finti intorno alla scadenza e poi torna, il notificatore esce con `errors` a 140 s, la voce resta `pending` e scaduta, 0 invii, nessun successore. La rilancia solo K1 al prossimo hook; con l'utente via (il caso per cui l'avviso esiste) nessuno, e dopo 30 minuti vale `stale`. Prima della correzione il ciclo avrebbe aspettato la fine del guasto e mandato.
  - È lo scambio suggerito dalla revisione in I2 («uscire, lasciando a K1 il riavvio al prossimo hook») e ha la stessa forma del costo già accettato nella tabella della decisione 23 («morto all'avvio … con l'utente via, nessuno»); ogni passo fallito costa anche l'attesa `busy_timeout`, quindi nel tempo vero la finestra è più larga di 25 s. Un guasto del DB che dura decine di secondi e poi guarisce è raro. Da registrare come costo; se si vuole stringerlo, il tetto può contare il tempo (per esempio qualche minuto di passi falliti di fila) invece di 5 passi.

Controllati senza trovare danni:
- l'avviso parte ancora nel caso normale (120 s finti, `NR(sent=1)`, voce `done`);
- lucchetto libero e `NOTIFY_EXIT` scritta a ogni uscita nuova (`errors`, `life` senza successore): niente blocca K1;
- una voce sostituita dopo un invio non registrato ha un `rev` nuovo e parte come attesa nuova (la chiave di `self.sent` ha il `rev`); la voce vecchia resta nel dizionario fino alla fine del processo, senza effetti;
- `NotifyResult.sent` ora conta i messaggi partiti (`:652`), anche se `mark_done` dà `False` per una sostituzione durante l'invio: dichiarato nel docstring (`:497-498`) e nel report; nessun altro modulo di `bin/` legge `exit_reason` o `sent`, e `notify_wait_cmd` ignora il risultato, quindi il nuovo `errors` non rompe nessun chiamante;
- al tetto `life` l'uscita si chiama `life` anche senza voci (prima `none`): solo il nome, il successore parte comunque solo con una voce letta.

### Osservazioni fuori ambito

- Il nuovo `exit_reason` `errors` e il nuovo significato di `sent` vanno portati nell'interfaccia scritta (il brief elenca `none`, `life`, `locked`, `no_token`) e nella documentazione del Task 15 o 16.
- `tests/test_notifier.py:285` ha ancora un `assertIn(..., self.errors_log())`: non era tra le due righe di M3 e non ho verificato se quel test mette la chiave finta nel registro; da guardare con i minori rimasti nel ledger (M1, M2, M5-M10).

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Due Minor (N1, N2), costi dichiarati dal report da registrare accanto alle decisioni 23 e 29.
