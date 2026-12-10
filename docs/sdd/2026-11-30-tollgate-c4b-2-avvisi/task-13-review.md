# Task 13 (C4b-2): l'avviso dopo 2 minuti e il notificatore — revisione

Commit `a3bd5b8` su BASE `e67a951`. Revisore in sola lettura. Le righe citate sono quelle dei file al commit `a3bd5b8`.

**Verdetti:** aderenza ai requisiti ❌ (una guardia chiesta dal brief manca, e due regole del notificatore non reggono a un guasto del DB); qualità **Da correggere** (3 Important, nessun Critical).

## Cosa ho controllato, e come

- Letti: `reviewer-rules.md`, `task-13-brief.md` (con le decisioni del controller e le cautele), `global-constraints.md`, `interfacce.md`, le decisioni 12, 19, 20, 22-29, il report, il pacchetto del diff (una volta).
- Controlli mirati fuori dal diff, con `git show a3bd5b8:<file>`, uno per rischio:
  - chiave o chat nel registro: `ghcli.redact` e `_TOKEN_SHAPE` (`ghcli.py:63`, `:103-109`), `Secret.__repr__` (`ghcli.py:97`);
  - hook che aspettano il notificatore: `_spawn` (doppio `fork`, il padre raccoglie solo il primo figlio) e il punto in cui `run_hook` chiama `_kick` (`runner.py:429-433`, dopo `signal.alarm(0)`);
  - timbro e uscita alla risoluzione del secondo: `clock._FMT` ha i microsecondi, il rischio non c'è;
  - `forbidden` nullo in `check_text`: `ghqueue.forbidden_now()` dà sempre un `Forbidden`;
  - voci illeggibili: `ghqueue.broken` e `abandon(..., rev=)`;
  - la guardia «`telegram.OPS` chiamato solo da `ghdrain`»: `tests/test_outbound_canaries.py:378-394`.
- Prove mie, su una copia `git archive a3bd5b8` in una cartella `/tmp/tollgate-rev-*` (repo con `git init` e un commit, `GIT_CONFIG_GLOBAL=/dev/null`, `HOME` e stato temporanei, ambiente pulito con `env -i`), **solo nel processo del test, con l'orologio finto di `NotifierCase`, il finto Telegram a file e `no_network()`**: nessun processo staccato, nessuna rete, nessun `gh`. Quattro casi (E1, E1b, E2, E3, sotto nei rilievi), 4,7 s. La cartella è cancellata; nessun `board notify-wait` vivo dopo. La suite non l'ho rilanciata.
- Evidenze dell'implementatore: `suite-task-13.log` finisce con `OK` per i due interpreti (5099 test) ed `exit 0`, senza avvisi; `task-13-green-mirata.log` 94 test `OK` per interprete; `task-13-red.log` mostra i fallimenti per le ragioni giuste (nomi mancanti, `KeyError: 'notify'`, `UnicodeEncodeError`). Nel diff nessun letterale con la forma di un token o di una chiave (cercato con le due forme di `_TOKEN_SHAPE`).

## Aderenza

- ✅ `KINDS["notify"]` (`issue`, `reason` `enum:decision|user`, `episode`; chiave `issue`, `replace`, canale `telegram`), `check_text`, `NOTIFY_LABELS`, `notify_text` con il testo della decisione 29.
- ✅ `telegram.OPS = {"notify": Op(_run_notify, "telegram", "safe", uses=("telegram",))}`; il testo passa da `check_text` **prima** di `send` (`telegram.py:295-303`), un codice → `rejected` senza chiamata (provato da `test_notify_text_checked` e `test_notify_canaries`).
- ✅ `Clients.telegram` e `Clients.forbidden` in fondo, `None`, passati per nome (D9).
- ✅ `NotifyTimes`, `notify_times` (`None` in modo di test con la variabile assente o malformata), `NOTIFY_STALE_S`, `notify_skip`; `TOLLGATE_NOTIFY_TIMES` in `TEST_ENVS`.
- ✅ N1: la `notify` nasce prima dell'`assignee` `yes`, con `next_at` = ora + `delay`, solo con un'attesa nuova e chiave e chat presenti; giro interrotto tra le due: rifatte tutte e due, la `notify` resta `kept` con la sua scadenza.
- ✅ N2: 5 prove ogni 0,2 s, PID nel lucchetto, uscita scritta a ogni uscita; D13 (uscita per lucchetto preso scritta solo con il timbro proprio; `kick_notifier` guarda il lucchetto prima di timbro e uscita).
- ✅ N3, N4, N4 bis: `next_notify` senza `due`, `ended`/`stale`/`no_telegram` come `done` con `{"sent": false, "reason"}` e `sync` `skipped`; `mark_failed(..., rev=)` `ignored` su un `rev` diverso; anche `ghdrain._failed` passa `rev=item.rev`.
- ✅ N6: DB aperto e chiuso a ogni passo e intorno all'invio, nessun blocco di GitHub guardato, senza token esce (`no_token`) e le voci restano.
- ✅ K1: tutte le condizioni della decisione 23, il timbro scritto prima di `_spawn`, in modo di test solo con `TOLLGATE_BOARD_KICK=1` e una `TOLLGATE_NOTIFY_TIMES` valida; `runner._kick` chiama `kick` e poi `kick_notifier`, ognuno nel suo `try`, dopo la fine dell'allarme (decisione 12: l'esito dell'hook non cambia).
- ✅ `log_error(state, error, secrets: tuple, at)` e i cinque chiamanti aggiornati; `board notify-wait`; `notify_wait_cmd` non nomina `kick` né `_spawn`.
- ✅ La riga di sessione: «`<n>` avvisi Telegram non mandati» solo dalle `notify` abbandonate, una riga sola, rimedio della parte più grave.
- ✅ Decisioni del controller: M3 (`json.dumps` senza `ensure_ascii=False`, con il surrogato isolato), M8, M4 del Task 11 (`board telegram status` senza token), D2 (`broken(conn, "telegram")`), M4 del Task 9 (`test_next_notify`), D1 (caso del subagente), le due asserzioni di `test_telegram.py:156` e `test_board_cli.py:898` in `assertFalse`.
- ❌ **Mancante:** la guardia «`telegram.OPS` chiamato solo da `ghdrain`» in `tests/test_outbound_canaries.py` (riga «Files» del brief). Vedi I3.
- ❌ **Frainteso / fragile:** N5 e N7 non danno una fine al ciclo quando il DB non si scrive o non si apre (I1, I2); la decisione 22 elenca il ciclo del notificatore tra quelli che finiscono con N3, N7 e `life`.
- ⚠️ Non verificabile dal diff: la parte «`<n>` differenze da guardare» della riga di sessione (scostamento 4) non c'è ancora nel codice; resta da portare al task dell'allineamento, con il vincolo «una riga sola».
- ⚠️ «`TIMEOUT_S` vale per singola operazione di socket: tienine conto nella durata di un giro» (decisione del controller): nel codice e nel report non c'è traccia di come se ne è tenuto conto (M6).
- ⚠️ Documentazione (`docs/uso/bacheche.md`, spec) rinviata al Task 16: accettabile per la spec (rev 40), ma va scritto nel carry che il Task 15 o 16 deve nominare `board notify-wait`, il notificatore e la riga degli avvisi.

### Gli scostamenti del report (1-8)

1. `stamp` in `notify_loop`, `notify_wait_cmd` e `--stamp` nascosto: **accettato**, serve a D13 e nell'argomento passa solo un'ora. `spawn=None` risolto alla chiamata: accettato.
2. `no_telegram` deciso da `notify_loop` e `delay` per nome in `notify_skip`: **accettato** (l'ordine illeggibile, `ended`, `stale`, `no_telegram` è coerente con N4).
3. Righe diverse dal brief e cinque chiamanti di `log_error`: **accettato**, verificato sul diff.
4. Riga di sessione senza «differenze»: **accettato per ora** (⚠️ sopra).
5. Tempi larghi in `test_sync_not_blocked_by_notifier` e `UPDATE` di `next_at`: **accettato**, il test prova ancora che `board sync` non è fermato.
6. Lo svuotatore con `rev`: **accettato** (lo chiedeva il controller); manca un test a livello dello svuotatore (M7).
7. Riga per il token non sicuro in `telegram_status`: **accettato**, piccolo, provato.
8. Solo numeri finiti e positivi in `TOLLGATE_NOTIFY_TIMES`: **accettato** (un `poll` 0 darebbe un giro stretto).

### I dubbi del report (1-6)

1. **Ordine TDD:** i test sono stati lanciati la prima volta dopo il codice. Il RED riprodotto sulla copia della BASE è leggibile e fallisce per le ragioni giuste; i sette test con processi veri non hanno un RED. Lo tengo come scostamento di processo (M9), non come difetto del codice.
2. **Doppio avviso dopo un'eccezione successiva a un invio riuscito:** non è il costo scritto nella decisione 29. Vedi I1: con le scritture che falliscono l'avviso riparte a ogni `poll`.
3. **Redazione per valore dell'id della chat:** giusta. Redigere troppo in un registro di errori non costa niente; l'ora della riga non passa dalla redazione.
4. **`retried`:** conta ogni fallimento con attesa, l'evento `sync` `retry` solo il primo, come lo svuotatore; il docstring lo dice. Accettato.
5. **Documentazione al Task 16:** vedi ⚠️ sopra.
6. **Durata dei test con processi veri:** accettata; il brief li chiede con tempi veri e corti. La corsa mirata dei due moduli dura circa 158 s per interprete.

## Punti di forza

- Nessuna strada trovata per la chiave del bot o per la chat verso un avviso, un errore, il DB, il payload o un argomento: il payload ha solo numeri e un elenco chiuso, il risultato solo `message_id`, `--stamp` solo un'ora, `Bot` tiene due `Secret` (il `repr` non li mostra), il registro è redatto per valore con token, chiave e chat e per forma.
- Il testo dell'avviso passa da `check_text` dentro l'operazione, non nel chiamante: non si può mandare saltandolo.
- N6 rispettato alla lettera: nessuna connessione aperta durante il sonno o l'invio; `mark_done` e `mark_failed` con il `rev` letto chiudono la gara con una sostituzione durante l'invio (`test_failed_after_replace_ignored` la prova davvero, con l'episodio nuovo che nasce dentro l'`opener`).
- `kick_notifier` non solleva mai, costa un `lstat` senza token, e parte dopo la fine dell'allarme: l'hook non aspetta il notificatore.
- I test con processi veri hanno `HOME`, stato, `gh` e Telegram finti, tempi corti, `settle()` in `addCleanup` e la fermata per gruppo dal PID del lucchetto; `test_notifier_exits` controlla gli zombie.
- `test_telegram_failure_never_touches_github` e `test_notify_skipped_not_abandoned` provano le due promesse della decisione 24.

## Rilievi

### Critical

Nessuno.

### Important

**I1. Dopo un invio riuscito, se l'esito non si riesce a scrivere, l'avviso riparte a ogni `poll` senza limite** — `bin/tollgate_core/ghdrain.py:617-638` (`send`), `:550-561` (`run`), `:655-670` (`step_failed`).
- Cosa: `send` manda e poi apre il DB per `mark_done`. Se quella scrittura solleva, il passo finisce in `step_failed`, che prova `mark_failed` `transient`; se fallisce anche quella (stesso DB), resta solo la riga nel registro, la voce resta `pending` e scaduta, il ciclo dorme `poll` e **rimanda**. Le letture del passo (`broken`, `next_notify`, `notify_skip`, tutte `SELECT`) continuano a riuscire, quindi niente lo ferma fino a `stale`.
- Prova (E1, orologio finto): con `mark_done` e `mark_failed` che sollevano `DbError` (letture buone, come con il disco pieno o il DB in sola lettura) ho contato **361 `sendMessage` in 32 minuti finti** e 762 righe in `board-errors.log`; la voce è ancora `pending`. Con il solo `mark_done` che fallisce (E1b) gli invii sono 3, poi `stale`.
- Perché conta: la decisione 29 accetta «un avviso doppio dopo un timeout», non un messaggio ogni 5 secondi sul telefono dell'utente per mezz'ora. Il dubbio 2 del report lo presenta come lo stesso costo: non lo è.
- Come correggere: il notificatore ricorda in memoria l'(`id`, `rev`) appena mandato con successo e il suo risultato; al passo dopo, per quella coppia, **non rimanda** e riprova solo `mark_done`. Così il doppione possibile resta uno (un altro processo dopo un crash), come scritto. Test: invio riuscito, `mark_done` che solleva N volte → un solo `sendMessage`.

**I2. Il ciclo non ha una fine quando un passo solleva sempre: `life` non vale e il registro cresce senza limite** — `bin/tollgate_core/ghdrain.py:550-561` (`run`), `:591` (il controllo di `life`, dentro `step` dopo le letture).
- Cosa: `life` si guarda solo dentro `step`, dopo `open_db`, `broken` e `next_notify`. Se il passo solleva prima (DB che non si apre, `broken` che fallisce), `run` registra, dorme `poll` e ricomincia per sempre: nessun conto dei tentativi (la voce non è nota), nessun tetto, una riga nel registro ogni 5 s.
- Prova (E2, orologio finto): con `db.open_db` che solleva sempre, dopo **3 ore finte** (tre volte `life`) il notificatore è ancora vivo, con **2161 righe** in `board-errors.log` e nessun successore. Lo stesso vale con la voce nota quando `mark_failed` non scrive (I1): i tentativi non salgono e l'abbandono non arriva.
- Perché conta: è un processo staccato che in produzione non esce finché il guasto dura, e un file di registro senza tetto (circa 17 000 righe al giorno). La decisione 22 dice che il ciclo del notificatore finisce con N3, N7 e `life`; N5 chiede «niente giri stretti», non un ciclo senza fine.
- Come correggere: guardare `life` in `run` prima del passo (oltre il tetto il processo esce e scrive l'uscita; il successore solo se si riesce a leggere una voce entro `horizon`), e fermarsi dopo un numero piccolo di passi falliti di fila senza voce nota (per esempio uscire, lasciando a K1 il riavvio al prossimo hook). Test: `open_db` che solleva sempre → `notify_loop` ritorna entro `life`, con un numero limitato di righe.

**I3. Manca la guardia «`telegram.OPS` chiamato solo da `ghdrain`», e il report la dà per coperta** — `tests/test_outbound_canaries.py:378-394`.
- Cosa: la riga «Files» del brief chiede in `tests/test_outbound_canaries.py` la prova che `telegram.OPS` lo chiama solo `ghdrain`. Nel diff quel file riceve solo `CLEAN["notify"]`, `GITHUB_CLEAN` e `test_notify_canaries`. La guardia esistente usa `module_uses(source, "ghops", GHOPS_WRITES)`: guarda il solo modulo `ghops`. `board_cli.py:19` importa già `telegram`: un `telegram.OPS["notify"].run(...)` scritto lì domani non farebbe fallire nessun test. Il report («`telegram.OPS` lo usa solo `ghdrain` (le guardie dei canarini verdi)») afferma una copertura che non c'è.
- Perché conta: è la guardia che tiene vera la regola «le voci del canale `telegram` le manda solo il notificatore» (decisione 23) e il Global Constraint «solo il codice di tollgate scrive su Telegram», cioè che ogni invio di un avviso passi da `check_text`, dal lucchetto e da N4.
- Come correggere: nello stesso test, per ogni sorgente di `bin/` diverso da `tollgate_core/telegram.py` e `tollgate_core/ghdrain.py`, `module_uses(source, "telegram", ("OPS",))` deve essere vuoto, con il controllo positivo su `ghdrain.py` e un caso finto che la guardia riconosce.

### Minor

- **M1. N7 riprende il lucchetto con una prova sola** — `ghdrain.py:705`. N2 riprova 5 volte proprio perché la prova di K1 tiene il lucchetto per un istante; la ripresa di N7 ha la stessa esposizione e non riprova. Prova E3: con il lucchetto tenuto per un istante alla ripresa, il notificatore esce con `none`, la voce resta `pending` entro `horizon` e il lucchetto è libero. Di solito rimedia il K1 di quell'hook, ma se il timbro ha meno di 5 s e l'uscita non è ancora scritta K1 non avvia e l'avviso aspetta un altro hook (con l'utente via, nessuno). Finestra stretta. Correzione: le stesse 5 prove di N2.
- **M2. `notify_wait_cmd` registra con `()`** — `board_cli.py:389`. Un'eccezione che esce da `notify_loop` va nel registro senza i segreti: la forma della chiave è coperta lo stesso da `_TOKEN_SHAPE`, la chat no. Non ho trovato un'eccezione che la porti (per questo è Minor); la coerenza con `step_failed` chiede di leggere lì i tre segreti.
- **M3. Due asserzioni fuori dalla regola M4 del controller** — `tests/test_notifier.py:433` e `:437`: `assertIn(..., text)` sul contenuto del registro degli errori di un test che ci mette la chiave finta; se la redazione regredisce, il fallimento stampa il registro con la chiave. Vanno scritte `assertTrue(x in text, "testo fisso")`.
- **M4. `no_network()` manca in `NotifierProcessTest`** — `tests/test_ghdrain.py:1969` e `:2139-2161`: `test_notifier_retries_lock_briefly` chiama `ghdrain.notify_loop` nel processo del test (tre volte, con invio) senza `no_network()`. Il Global Constraint lo chiede per i test di Telegram nel processo del test; oggi regge solo la difesa del modo di test. Una riga in `setUp` (non tocca i processi figli).
- **M5. L'asserzione «a metà di `delay` il registro è vuoto» è condizionata** — `tests/test_ghdrain.py:2089`: con un hook lento non si asserisce niente. Regge `sent["at"] >= due`, che è la prova che conta; da dire nel commento, o togliere il ramo.
- **M6. Nessuna scadenza complessiva dell'invio** — `telegram.py:303`, `ghdrain.py:619`: `TIMEOUT_S` vale per operazione di socket; una risposta lenta a gocce tiene il notificatore (e il suo lucchetto) per molto. Solo un server ostile lo fa; il controller chiedeva di tenerne conto e nel report non c'è una riga.
- **M7. Lo svuotatore con `rev=item.rev` non ha un test suo** — `ghdrain.py:412`: il comportamento nuovo (fallimento `ignored` dopo una sostituzione durante la chiamata) è provato solo sulla funzione (`test_mark_failed_rev`), non su `_failed`.
- **M8. `_lock_free` apre in sola lettura per un lucchetto esclusivo** — `ghdrain.py:736`: su un file system di rete che emula `flock` con i lucchetti a intervalli, `LOCK_EX` vuole il file aperto in scrittura; lì K1 non avvierebbe mai (l'`OSError` finisce nel `return False`). `O_RDWR` non tocca il PID. Stato su NFS: raro.
- **M9. Ordine TDD** (dubbio 1): scostamento di processo, RED riprodotto dopo e senza i test con processi veri. Da annotare nel registro.
- **M10. Orologio che torna indietro** — `ghdrain.py:722`: un timbro nel futuro senza uscita tiene fermo K1 finché l'ora non lo raggiunge. Un `abs()` o un limite inferiore basta.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il percorso normale è costruito bene e i segreti sono tenuti con cura, ma il notificatore non regge un guasto del DB: può mandare lo stesso avviso centinaia di volte (I1) e può non uscire mai riempiendo il registro (I2); in più manca una guardia di sicurezza chiesta dal brief che il report dà per presente (I3).
