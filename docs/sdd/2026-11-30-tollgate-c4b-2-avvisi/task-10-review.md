# Task 10 (C4b-2): revisione

Commit `034010a` su BASE `9a9478f`. Letti: regole del revisore, brief con le decisioni del controller (D1/F1, D6, D8, D15, M2, M3, minore 24), vincoli globali, decisioni 4, 12, 18, 20, 21, 22, report, pacchetto del diff. Numeri di riga: quelli dei file a `034010a`.

Controlli fuori dal diff (uno per rischio, tutti su una copia `git archive 034010a` in `/tmp/tollgate-rev-*`, cancellata alla fine):

| Rischio | Controllo | Esito |
|---|---|---|
| O1 vanificata dalla cache di `RepoCard` | lettura di `ghops._repo_card` e tre prove mirate sulla copia (sotto, I1) | **difetto confermato** |
| `prepare` chiamato una volta sola, «prima» salvato prima di `run` | lettura di `ghdrain._one` e `_prepared` | corretto |
| La memoria del segnale (`ghqueue.peek`) persa per una potatura della coda | `grep` di `DELETE FROM gh_queue` in `bin/` | nessuna potatura: corretto |
| `LEAD_EVENTS`: i tipi esclusi nascono davvero dagli hook, quelli tenuti no | `grep` dei `record_event` per tipo, `cli_calls._COORDINATOR_ONLY`, chiamanti di `finishcheck.check` e `phases.set_base` | le affermazioni del report reggono |
| `wait_episode` dà `None` per un lavoro chiuso; `_opened_seq` dà l'evento più recente; `is_count(0)` vero | lettura di `boardview.py:85-106`, `boards.py:215-225` | corretto |
| Forma di `board_reported` per `_ceded` | decisioni 25-26 in `decisions.md` | coincide (`{"<id>": [codici]}`) |
| Costo dell'import di `boards` in ogni hook di controllo | misura `-X importtime` sulla copia | 19 ms con `-B` (M1) |
| Rumore nelle evidenze | `suite-task-10.log`, `task-10-green.log`, `task-10-red.log` | 5031 test verdi su 3.11 e 3.13, `exit 0`, nessun avviso |

### Aderenza: ✅ (con una riserva ⚠️ su `LEAD_EVENTS`, da chiudere con una Ruling)

- **Interfacce** ✅ `assignee_prepare` (`ghops.py:786`), `set_assignee(..., prepared=None)` (`:797`), `_run_assignee` con `_own_repo` prima di ogni lettura (`:924`; `prepare` lo chiama a sua volta, quindi vale anche prima di `prepare`), `OPS["assignee"]` con `prepare`, `wait_signals` con la firma di D8 (`boards.py:393`), `AFTER_DONE["assignee"]` → chiave della `repo_card` con `MAIN_TITLE` (`ghdrain.py:59-67`), `clear_prep` solo per un `no` che va `done`, nella transazione di `mark_done` (`ghdrain.py:350-352`).
- **Decisione 21** ✅ una riga della tabella per test, tutte presenti in `AssigneeTest` più `test_new_episode_without_agent_turn` per la riga dell'episodio nuovo. Gli assegnati non entrano mai in `Clients.cache` (`ghops.py:776`).
- **Decisione 20** ✅ regole dell'episodio in `wait_signals` (`boards.py:404-420`): maggiore, nessuna voce o voce a `no` → `yes`; uguale o minore → niente; turno dell'agente e voce a `yes` → `no` con l'episodio della voce.
- **D1 (F1)** ✅ `_lead_seen` in `run_hook` accanto a `sessions.touch` (`runner.py:220-234`, `:304`), solo senza `agent_id`, non per `SubagentStop`, solo con il token; `_effect_veto` legge `board_lead_seen:` (`boards.py:234`); i due test con i nomi chiesti; tupla chiusa con `test_lead_events_closed`. ⚠️ `LEAD_EVENTS` è più stretta dell'elenco scritto in D1: vedi «Scostamenti».
- **D6** ✅ aggiornate le sequenze attese, non il tipo di voce; i tre test in più sono conseguenze dirette e spiegate.
- **D8** ✅ `refresh` passa `answered`, `memory`, `session`, `progress`; `progress.signals` sale per ogni `assignee` `queued`/`replaced`; il lavoro ceduto è saltato (`_ceded`, con il test).
- **D15** ✅ F2 (`boards.py:555-559`, `test_two_hooks_refresh_rereads`), F4 (`test_wait_signal_for_small_work`).
- **M2, M3** ✅ `_repo_card_after` fa solo `item_key`; `test_after_done_raising` fissa cosa succede; `test_after_done_has_no_chains`.
- **Minore 24** ✅ `_repo_card` non toccato, quindi lasciato com'era.
- **Non toccati** ✅ `outbound.py`, `docs/`, `tests/test_docs.py`. `tests/test_outbound_canaries.py` (fuori dai Files) cambia solo il conteggio atteso: conseguenza diretta, giustificata.
- **In più**: niente di non richiesto. `CLEARS_PREP` è un piccolo registro per un solo tipo, coerente con `AFTER_DONE`.

**Scostamenti dichiarati, giudicati**

1. **Due letture dell'issue all'inizio di un'attesa.** Accettabile: è il testo stesso della decisione 21 a volerle (`prepare` legge gli assegnati; `run` aggiunge «se manca» e con un episodio nuovo «non scrive niente», quindi deve leggere). Con il «prima» già salvato `run` non può sapere se è fresco. Sbagliata è solo la riga del costo della decisione («una lettura in più»): va corretta nella spec (Task 16). Nessun rilievo sul codice.
2. **`LEAD_EVENTS` più stretta di D1.** ⚠️ Le affermazioni reggono sul codice: `task_change` nasce anche da `tollgate_hooks/apply.py:269`, `finish_check` solo da `finish` e `sync` (`cli.py:519`, `sync.py:239`), `base_realigned` solo da `sync` e `approve rebase` (`phases.py:153`). L'elenco letterale di D1 («i tipi dei comandi in `_COORDINATOR_ONLY`») contraddice il suo stesso criterio («un tipo che un subagente non può produrre»): l'implementatore ha seguito il criterio, che è la scelta dell'utente. Lo ritengo giusto, ma è una decisione del controller: serve una Ruling in `progress.md`. Costo da scrivere: con il veto nato in una sessione ormai chiusa, una seconda sessione che lavora su quel lavoro (`task_change`, `commit`, blocchi) non lo supera più finché non arriva un atto, un `phase_change`, `finish`, `sync` o un suo `session_start` legato al lavoro; intanto la scheda resta in `Aspetta te`, l'issue assegnata, e il giro intero si rifà a ogni hook.
3. **`_lead_seen` protetto da eccezioni.** Giusto e necessario (decisione 12: un hook non si rompe per le bacheche), con il test `test_lead_seen_error_keeps_hook` e il rosso vero del primo giro della suite.
4. **Margine di `test_hook_does_not_wait_for_drain`.** Vedi M2.

### Punti di forza

- La tabella della decisione 21 è tradotta riga per riga, con i casi difficili provati davvero: `POST` applicato e poi 500 (`api_500_after`), `yes` sostituito dal `no` durante la sua stessa chiamata, «prima» tenuto dopo l'abbandono, `no` abbandonato e rimesso.
- `set_assignee` legge prima di scrivere in tutti e due i versi: un `no` senza «prima» non fa nessuna chiamata, un'assegnazione dell'utente non si tocca.
- `clear_prep` e le riaperture O1 stanno nella transazione di `mark_done`; una voce sostituita durante la chiamata non cancella il «prima».
- `_lead_seen` non può cambiare l'esito dell'hook; senza token non scrive.
- Il report è onesto: dichiara gli scostamenti, il test che era verde a vuoto e il margine di tempo.
- Nessun segreto in gioco: il payload ha solo numeri, il «prima» un solo booleano; i test usano solo `fakegh`, `PROVA-123` e una `HOME` temporanea; nessun processo staccato nuovo.

### Rilievi

#### Critical
Nessuno.

#### Important

**I1. O1 non aggiorna «Aspettano te» quando la scheda del repo parte nello stesso svuotamento dell'assegnazione** (`bin/tollgate_core/ghops.py:797-822` e `:920-925`, con `ghops.py:323-340`; test `tests/test_ghdrain.py:1320`, `tests/test_boards.py:1118`, `:1219`).

- **Cosa.** `ghops._repo_card` tiene la risposta di `RepoCard` in `Clients.cache` «una volta per svuotamento». La riga `repo_card` ha quasi sempre un `id` più basso della riga `assignee` (nasce al primo giro del repo) e una sostituzione tiene l'`id`. Se il produttore la sostituisce nello stesso giro in cui mette l'`assignee`, lo svuotatore manda prima la scheda (legge e mette in cache il conteggio di prima), poi assegna, poi O1 riapre la scheda e la rimanda nello stesso svuotamento con il conteggio in cache, cioè vecchio. Il `SetField` non parte.
- **Quando succede.** Nei casi normali, non in un caso raro: la scheda del repo entra in coda insieme al segnale quando cambia la fase (`pr_open`, `approval`: cambio di fase e inizio d'attesa nello stesso giro), a ogni chiusura (`closing`: fine dell'attesa per merge o abbandono) e ogni volta che sono passati i 600 s di `REPO_CARD_MIN_S`.
- **Prove (sulla copia, poi cancellata).**
  1. Dal produttore: lavoro piccolo, `refresh` e svuotamento, poi `review` → `pr_open`, `refresh`, svuotamento. Coda prima dello svuotamento: `repo_card` `pending` con `id` 1, `assignee` `pending` con `id` 2. Chiamate: `RepoCard`, `SetField`, `SetField`, `POST …/issues/7/assignees`, poi nessun `RepoCard` e nessun `SetField`. Alla fine l'issue è assegnata a `prova` e sulla scheda `Aspettano te` vale 0.
  2. Fine dell'attesa: `Aspettano te` a 1, poi `repo_card` sostituita e `assignee` `no` nello stesso svuotamento. Chiamate: `RepoCard`, …, `issue_get`, `assignees_remove`, `FindProject`, `BoardItems`. Alla fine l'issue non è più assegnata e `Aspettano te` vale ancora 1.
  3. Controprova: con la scheda già `done` in uno svuotamento precedente (lo scenario dei test del task) dopo il `POST` partono `RepoCard` e `SetField`.
- **Perché conta.** È lo scopo di O1 per questo task (decisione 20: «la scheda del repo la riapre lo svuotatore dopo l'assegnazione»; decisione 22: «la scheda del repo legge da GitHub»). Il numero sbagliato resta sulla bacheca principale fino alla prossima scrittura della scheda di quel repo in un altro svuotamento: dopo una chiusura, con il repo fermo, senza scadenza («1 ti aspetta» per un lavoro chiuso). I test passano perché mettono sempre la scheda `done` prima: `test_repo_card_after_assignment_existing_row` e `test_reopen_keeps_card_at` contano le chiamate in svuotamenti separati, `test_close_while_waiting_unassigns` non guarda la scheda.
- **Come correggere.** In `set_assignee` (o in `_run_assignee`), dopo un `assignees_add` o un `assignees_remove` riuscito, togliere dalla cache la lettura del repo: `cl.cache.pop(("repo_card", *repo), None)`, come già fa `ghops.py:624` per le opzioni di `Status`. Test rosso prima: `repo_card` `pending` con l'`id` più basso e `assignee` `yes` nello stesso svuotamento → due `RepoCard` nel registro, il secondo dopo il `POST`, e `Aspettano te` a 1 sul finto; lo stesso per il `no` (torna a 0). Vale la pena anche un'asserzione sul valore in `test_close_while_waiting_unassigns`.

#### Minor

- **M1. `boards` importato a ogni hook di controllo, anche senza token** (`bin/tollgate_hooks/runner.py:228`). `_lead_seen` importa `boards` prima di guardare il token: un `PreToolUse` senza veto prima non lo caricava. Misurato sulla copia: 19 ms in più per hook con `-B` (entrano `boards`, `ghqueue`, `snapshot`, `boardview`, `outbound`, `turn`, `prbody`, `prblock`, `level`). Il docstring dice «chi non usa le bacheche non paga la scrittura», ma paga l'import. Correzione: importare `boardtoken`, controllare `status`, e solo dopo importare `boards`.
- **M2. Margine di `test_hook_does_not_wait_for_drain`** (`tests/test_ghdrain.py:1750`). Quattro chiamate da 7 s fanno 28 s sui 40 dell'attesa (prima 20 su 40), più quattro avvii del finto. Sotto carico è il più stretto della suite. Basta `sleep_s=3`: lo svuotamento dura 12 s, sempre sopra la soglia di 8 s che prova che l'hook non aspetta, con 28 s di margine.
- **M3. Una riga `meta` `board_lead_seen:<sessione>` per sessione, mai cancellata** (`bin/tollgate_core/boards.py:228-231`). Cresce di una riga per sessione, e le letture per prefisso di `meta` (`_prefixed`, `foreign`) scorrono tutta la tabella. Piccolo, e `session_seen` cresce allo stesso modo; da scrivere tra i costi o da ripulire con le sessioni vecchie.
- **M4. Costo della decisione 21 da aggiornare**: le letture all'inizio di un'attesa sono due (`prepare` e `run`), non una. Per il Task 16.
- **M5. Test.** `tests/test_boards.py:25` importa `TUID` e non lo usa; `post_bash` e `pre_bash` di modulo (`:97`, `:104`) duplicano i metodi omonimi di `HookTest` (`:669`, `:674`); `test_no_abandoned_retry_unassigns` (`tests/test_ghdrain.py:1297`) usa `ghqueue.retry` e non il comando `board retry` nominato dal brief (la regola provata è la stessa); `test_no_signal_while_wait_stays` (`tests/test_boards.py:954`) è stato rafforzato dopo la corsa rossa, quindi la sua versione finale non ha un rosso registrato (dichiarato nel report).
- **M6. Rifiniture.** `wait_signals` dichiara `-> list` e non `list[SubmitResult]` (`boards.py:394`); `refresh` legge `last_event_seq` due volte di fila (`boards.py:555-556`): basta una variabile.

**Nota per il controller, non un rilievo sul codice.** Con D1 il veto nato in un subagente è superato dal primo hook del coordinatore, cioè di norma dal `PostToolUse` dello strumento `Agent` appena il subagente finisce: l'attesa dura quanto il subagente. È ciò che la scelta dice («solo un hook del coordinatore»), ma va scritto tra i costi nella spec 12.2 (Task 16).

### Valutazione

**Qualità del task:** Da correggere.

**Motivo:** l'assegnazione e il «torna com'era» sono costruiti bene e provati riga per riga, ma la riapertura O1 della scheda del repo non aggiorna `Aspettano te` nei casi più comuni (cambio di fase, chiusura, 10 minuti passati), perché la lettura di `RepoCard` resta in cache nello stesso svuotamento. La correzione è di una riga più un test; serve anche una Ruling su `LEAD_EVENTS`.
