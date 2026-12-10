# Task 16: rapporto (spec rev 40, progetto di C, piano principale)

Stato: **DONE_WITH_CONCERNS**. Commit `097fc06` «tollgate C4b-2: spec rev 40, progetto di C e piano principale» (base `0877119`). Ho toccato solo i tre documenti del brief: niente in `bin/`, niente nei file approvati, niente in W committato.

## Cosa ho fatto

Ho portato in tre documenti ciò che il codice del ramo `c4b-avvisi` a `0877119` fa davvero (Task 9-15). Ogni frase nuova l'ho controllata sul sorgente in `bin/` (e in `hooks/run`, `skills/setup/SKILL.md`, `tests/`), non sul piano. Le modifiche lunghe le ho fatte con due script Python nello scratchpad. Ogni ancora doveva comparire una volta sola, altrimenti lo script si fermava senza scrivere. Gli script li ho scritti con lo strumento Write, così nessun comando Bash nomina i file della chiave del bot e della chat.

## Sezioni toccate (righe dopo il commit)

Spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`:

| Sezione | Righe | Cosa |
|---|---|---|
| Intestazione | 4 | rev 40 con il suo riassunto; la 39 diventa la revisione precedente |
| 1.2 | 122 | il limite C4a si estende ai due file di Telegram: nega ovunque stiano; il limite `if=<nome>` senza cartella; il rimedio con @BotFather. Nessun titolo in grassetto nuovo (`test_docs` confronta i titoli con `limiti.md`) |
| 3 | 235, 237 | `modelsfetch` è uno dei due moduli che escono in rete; gli strati di `telegram`, la sua importazione dentro le funzioni, `telegram.OPS` solo dal notificatore, sei comandi con la rete, `FINGERPRINT` |
| 3.1 | 267 (`status` e `retry`), 268 (riga nuova) | `board status` con `questa macchina`, la riga Telegram, gli avvisi non mandati e le differenze da guardare; `retry` solo `github`; la riga nuova per `board align`, `board telegram set/chat/status/remove`, `board notify-wait [--stamp]` |
| 3.1, variabili di test | 275 | `TOLLGATE_TG_BOT_FILE`, `TOLLGATE_TG_CHAT_FILE`, `TOLLGATE_TG_FAKE`, `TOLLGATE_NOTIFY_TIMES` |
| 3.2 | 294 | `kick_notifier` dopo `kick`, che può avviare il notificatore con la rete verso Telegram; `signals` dalle `assignee`; `_lead_seen` |
| 7.1 | 821 | uscita rapida del wrapper anche per `tollgate-telegram-` |
| 7.2 | 831 (`SessionStart`), 838 (`PreToolUse` di `Read`/`Grep`) | `queue_line` con gli avvisi e le differenze; il rimedio della parte più grave |
| 7.4 | 872 (tabella), 883 (paragrafo nuovo) | «I file della chiave del bot e della chat»: `TELEGRAM_MENTION`, il diniego ovunque, il messaggio, i limiti |
| 11.3 | 1392 | paragrafo nuovo «Avvisi su Telegram» (passo 6); la frase finale e `test_setup_skill_runs_only_status_commands` |
| 12.2, tabelle | 1625 (`gh_queue`), 1626 (`meta`) | nessuna migrazione; le chiavi `meta` della rev 39 e della rev 40 (`gh_prep:`, `board_lead_seen:`, `board_machine`, `board_claimed`, `board_reported`) |
| 12.2, coda | 1674, 1680-1684 | `notify`, `align`, `episode`, `submit(..., not_before=)`; K2 con le `assignee` e `kick_notifier`; punti nuovi «I canali» (1681), «Il «prima»» (1682), «Le riaperture… O1 e O2» (1683); `Clients`, `Target`, `OPS` (1684) |
| 12.2, bacheche | 1688, 1689, 1690, 1692 | `Macchina` in `WORK_FIELDS`, `NOTIFY_LABELS`, `notify_text`, i codici; **«Le cose in attesa» riscritto** (D1, D1 bis, risposta in chat rovesciata); il produttore (F2, F4, ceduti, `COVERED_PRODUCERS`); la scheda del repo dopo l'assegnazione |
| 12.2, punti nuovi | 1696-1711 | «Il segnale d'attesa», «L'avviso su Telegram», «Il notificatore» (N2-N7, K1, uscite, memoria degli invii, costi N1 e N2), «La macchina che possiede un lavoro», «L'allineamento», «I file nella cartella di stato» |
| 16 | 2270-2278 | «Verificato per C4b-2» (API dei bot, limiti, @BotFather) e «Non sono fatti (rev 40)» |
| 18.4 | 2389 | `sync` con `differences`, `reason` `ended`/`stale`/`no_telegram`, il canale `telegram`; via la frase «C4b-2 aggiungerà `differences`» |
| 20 | 2472 (riga 39), 2473 (riga 40) | riga 39 con F1, F5 e F6; riga 40 nuova, datata 09/12/2026 |

Progetto di C `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`:
- `:98`: tolta la frase ripetuta, «(sceso a piccolo, che la tiene fino a `Fatto`)».
- `:112`: «al primo hook di quel subagente **che non è una lettura**, o al suo ritorno».
- `:113`: nota nuova in 4.3, «Nota del 9/12/2026, a C4b-2 costruita»: gli avvisi, la regola nuova del veto e i costi.
- `:181` e `:183`: note nuove in 8, la macchina che possiede un lavoro (con la cessione) e l'allineamento.

Piano principale `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`:
- `:4`: «40 dopo C4b-2».
- `:8`: stato al 9 dicembre, con «C4b-2 costruita il 9/12/2026… merge da fare».
- `:31`: riga di C4b, «Nota del 9/12/2026 (parte 2 costruita sul ramo `c4b-avvisi`, merge da fare)». Le parole «C4b-2 unita su» **non compaiono**: l'ho controllato con grep sul diff, 0.
- `:52`: sezione 3, «Nomi reali della parte 2».
- `:200`: sezione 8, la nota sui rinvii della parte 1 chiusi (F1, F2, F4, `mark_failed(..., rev=)`).
- `:228`: blocco nuovo «Da C4b-2, costi aperti e minori rinviati».

## Le decisioni del controller: dove stanno

| Decisione | Dove |
|---|---|
| Cessione anche per un lavoro non rivendicato | spec 12.2 «La macchina che possiede un lavoro» (1709) e «L'allineamento» (1710, `other_machine` anche con `machine` assente); progetto `:181` |
| La cessione resta dopo la chiusura: decisione 26 scritta così | spec 1709: `_forget_work` lascia `["other_machine"]`, solo `claim` la toglie, e la lettera della decisione 26 vale per tutti salvo i ceduti; riga 40 dello storico |
| `apply_align` toglie `status_moved` se la colonna è cambiata | spec 1710; riga 40 |
| Risposta solo in chat NON chiude l'attesa (rovesciata) | spec 1689 (con il motivo: `hooks/run`, `UserPromptSubmit` senza `<task-notification>`); progetto `:113`; riga 40. **Tolta ogni frase contraria**: la vecchia 1681 diceva «l'attesa finisce appena l'agente fa altro o l'utente risponde con un atto» e la regola `session_seen`; ora è storia, in una frase che comincia con «Fino alla rev 39» |
| La chiude il primo comando o atto, o il sì; con sole letture o solo testo resta e l'avviso parte dopo 2 minuti | spec 1689 (precisato: le letture con `Read`, `Grep`, `WebFetch`, `WebSearch`); progetto `:113` |
| `board align` rilegge `BoardItems` intero per ogni lavoro | spec 1710 (costo); progetto `:183`; piano `:228` |
| `notify` messa da `board align` parte al primo hook (K1) | spec 268 (3.1) e 1698 (K1) |
| Uscita `errors` accanto a `none`, `life`, `locked`, `no_token` | spec 1698 (N5 e «Uscite») |
| `sent` conta i messaggi partiti | spec 1698 |
| Memoria in processo dei (`id`, `rev`) mandati | spec 1698 («Un invio solo per voce in un processo») |
| Costi N1 e N2 accanto alle decisioni 23 e 29 | spec 1698, nel costo del notificatore, con «accanto alle decisioni 23 e 29»; piano `:228` |
| Notificatore N1-N7, K1, lucchetto, timbro, uscita, `TOLLGATE_NOTIFY_TIMES`, riga dell'avviso, avviso doppio | spec 1697 (N1, testo, client) e 1698 (N2-N7, K1); 275 (variabile) |
| D1 bis: veto nato in un subagente | spec 1689 (costo) |
| D1 bis: seconda sessione e veto di una sessione chiusa | spec 1689, con i nomi veri degli eventi: `act`, `phase_change`, `finish_check`, `base_realigned`, `session_start` |
| D1 bis: due letture all'inizio di un'attesa | spec 1696 (costo); riga 40 |
| D1 in «Le cose in attesa» e nel progetto 4.3 | spec 1689; progetto `:113` |
| Minori 32 e 41: forma di `board_refused:` | spec 12.2 «Un payload rifiutato non si ripropone» diceva già `{"fp", "fields", "codes"}` (rev 39): niente da cambiare. Docstring `boards.py:136`: già giusto. **Minore 32 resta aperto nel piano di C4b** (vedi Scostamenti) |
| Spec `:1681` e progetto `:112` «il primo hook di quel subagente» | spec: frase riscritta in 1689 («il primo hook di un subagente che non era una lettura»); progetto `:112` corretto |
| Progetto `:98` frase ripetuta | corretto |
| Storico `:2439` senza F1, F5, F6 | riga 39 (ora 2472) completata |

## Controlli sul codice (con riga)

- Veto: `boards.py:62` `LEAD_EVENTS`; `boards.py:268-288` `_effect_veto`. `runner.py:227-240` `_lead_seen`: senza `agent_id`, non `SubagentStop`, solo con il token presente. Chiamato a `runner.py` dopo `sessions.touch`, solo con il DB aperto.
- Uscite del wrapper: `hooks/run:18-25` (`UserPromptSubmit`); `:51-71` (letture senza `agent_id`); `:74-100` (uscita rapida, con `tollgate-telegram-`). Il test è `tests/test_wrapper.py:211-221`.
- Notificatore:
  - `ghdrain.py:493-506`: `NotifyResult` e le cinque uscite.
  - `:528-704`: `_Notifier`, cioè la memoria `sent`, `failures`, `NOTIFY_MAX_FAILURES`, `life` guardato prima del passo e `broken(conn,"telegram")`.
  - `:706-748`: `notify_loop`, cioè N2, l'uscita con il lucchetto preso solo per la propria stamp e N7 con una sola riprova.
  - `:784-813`: `kick_notifier`, con l'ordine dei controlli riportato.
- `boards.py:707-734` `notify_skip`: `ended`, `stale` e `now > evento + delay + 1800`.
- `boards.py:624-676` `wait_signals`: ceduti, `notify` prima di `assignee`, `not_before`, `signals` solo dalle `assignee`.
- `boards.py:803-868`: `_round` e `refresh`, il giro rifatto una volta (F2) ed `effect_wait` per tutti (F4).
- Macchina e cessione:
  - `boards.py:421-427` `ceded`; `:432-449` `machine_id`; `:483-500` `_forget_work`.
  - `:533-557` `request_align`; `:560-585` `claim`; `:588-621` `_column_changed` e `apply_align`.
  - `boards.py:344` `Macchina` solo se rivendicato.
- `ghops.py:780-818` `align`: issue riletta, `find_project`, `_board_items` senza cache, `other_machine` anche senza `machine`. `ghops.py:108-118` `Op(..., prepare=None)`.
- `ghqueue.py`:
  - `:61` `HOLD_WHILE_PENDING`;
  - `:147-153` `not_before`;
  - `:363-373` `retry`, solo `github` senza id;
  - `:376-386` `reopen`;
  - `:389-404` `prep`, `set_prep`, `clear_prep`;
  - `:526-531` `summary_without_db`.
- `ghdrain.py:77-88` `AFTER_DONE` e `CLEARS_PREP`; `:371-377` `apply_align` nel `done` con `differences`; `:389-400` `_prepared`; `:418` e `:672` `mark_failed(..., rev=)`, cioè lo svuotatore e il notificatore.
- `telegram.py:1-14` (docstring), `:34-37` (`MAX_BYTES`, `TIMEOUT_S`, `TEXT_MAX`), `:295-311` (`_run_notify`, `OPS`). Importato solo da `ghdrain.py:43` e `board_cli.py:20-21`.
- Token e file di Telegram: `boardtoken.py:43-46` (forme); `:86-102` (`SecretSpec`, `TG_BOT`, `TG_CHAT`); `:123-135` (`token_path` in modo di test). `token_file.py:29-32` e `:95-110` (diniego ovunque per `Read`/`Grep`, messaggio con `board telegram status`).
- `board_cli.py`:
  - `:182-275`: `telegram_set` e `telegram_chat`, con stringhe e uscite.
  - `:278-284`: `telegram_status`, che esce con 0 solo con `attivi`.
  - `:309-333`: `telegram_remove`.
  - `:413-481`: `align`.
  - `:559-607`: `status`, dove `machine_id` è chiamato solo senza `--json` (corretto nel Fix round 1).
- `session.py`: `queue_line` con `reported` e il rimedio della parte più grave.
- `start.py:73-80` `claim_board`: prende `sqlite3.Error`, `DbError`, `ValueError` e `OSError`.
- `tests/test_outbound_canaries.py:42` `COVERED_PRODUCERS` resta `("tollgate_core/boards.py",)`.
- `db.py`: nessuna migrazione nuova.
- `skills/setup/SKILL.md:28-35` (passo 6, frase finale); `tests/test_manifest.py:601` `test_setup_skill_runs_only_status_commands`.
- Esistono tutti i nomi di test citati nella spec. `test_subagent_hook_ends_effect_wait` non c'è più: il piano lo dice sostituito.
- Repo pubblico: nel diff aggiunto, 0 occorrenze di nome utente, login, nome della macchina, `/home/`, `MEGA` o forma di token. Controllo fatto con `/usr/bin/grep -a`.

## Test

- `python3 -B -m unittest tests.test_docs`, rifatto dopo ogni gruppo di modifiche: `Ran 12 tests … OK`.
- Suite completa, con la procedura in tre righe; il log è `W/suite-task-16.log`:
  ```
  == Python 3.11.16
  Ran 5136 tests in 2886.144s
  OK (skipped=16)
  == Python 3.13.5
  Ran 5136 tests in 2841.321s
  OK (skipped=14)
  exit 0
  ```

## Scostamenti e perché

1. **Il minore 32 è fuori dai miei file.** Il piano di C4b `docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md:172` (decisione 13) dice ancora `{"fp": …, "codes": [...]}`. Non è tra i tre file del brief, quindi non l'ho toccato. La spec e il docstring sono già giusti: resta da correggere solo quella riga del piano, alla chiusura o con un permesso.
2. **Lo storico ha una riga nuova, la 40**, oltre alla 39 completata.
3. **Le letture che non chiudono l'attesa le ho precisate.** La ruling dice «only reads». Il codice dice di più: non chiudono `Read`, `Grep`, `WebFetch` e `WebSearch` del coordinatore, perché il wrapper le fa uscire prima di Python. Un `cat` da Bash invece è un comando e chiude l'attesa. Nella spec ho scritto i nomi degli strumenti; nel progetto e nel piano ho lasciato «letture».
4. **«Una domanda» chiude l'attesa del veto, ma ne apre una sua** (N2 del Task 15). Nella spec l'ho detto accanto alla domanda, così non si legge come «la scheda torna In corso».
5. **Il costo O1 del Task 15 l'ho scritto come aperto.** Un avviso abbandonato resta nel conto anche dopo la chiusura del lavoro. Non ho scritto un rimedio con `board retry --id`, perché non è verificato.
6. **Ho aggiunto alla tabella `meta` della spec anche le chiavi della rev 39** (`board_seen:`, `board_refused:`, `board_card_at:`, `board_foreign:`). Mancavano già prima. Non cambia il comportamento.
7. **I «tre minori di testo» erano in W**, non nel registro `docs/sdd/` della parte 1. Ho seguito la riga 156 di `progress.md` della parte 1.

## Dubbi

- **D1 bis, i nomi «finish, sync».** La ruling parla di «finish, sync», ma `LEAD_EVENTS` contiene `finish_check` e `base_realigned`, nati in `finishcheck.py:174` e `phases.py:158`. Nella spec ho scritto i nomi del codice. Se «sync» voleva dire un evento `sync` della coda: quello **non** supera il veto, perché non è in `LEAD_EVENTS`.
- **`board status` scrive nel DB.** *(Corretto nel Fix round 1: era sbagliato.)* `board status` senza `--json` sceglie e salva l'id della macchina se manca (`machine_id` scrive in `meta`); con `--json` non lo chiama (`board_cli.py:566-572`, dentro `if not as_json:`).
- **Altri hook del coordinatore chiudono l'attesa.** Anche un `UserPromptSubmit` con `<task-notification>` (un subagente in background che finisce) e un `SessionStart` della stessa sessione arrivano a Python senza `agent_id` e scrivono `board_lead_seen:`. È coerente con «un hook del coordinatore», ma la ruling non li nomina. La spec dice la regola generale, senza elencarli.
- **Da decidere nella revisione finale.** Il costo N1 del Task 14 (un lavoro non rivendicato cede a sé stesso) e il minore O1 del Task 15 sono scritti come costi o minori aperti, non chiusi.

## Fix round 1

Commit `8623932` «tollgate C4b-2: correzioni della revisione del Task 16 (board status --json, hook che chiudono l'attesa, rimedio della chiave)». Commit nuovo, niente amend; solo i due documenti.

### Cosa ho cambiato (righe dopo il commit)

- **I1**, spec `:267`. Ora: «(`boards.machine_id`, che lo sceglie e lo salva in `meta` se manca; con `--json` non lo chiama)». Codice: `board_cli.py:566-572`, dove `machine_id` sta dentro `if not as_json:`. Corretti anche il dubbio 2 e la riga dei controlli qui sopra.
- **M1**, spec `:1698`. Prima: «comando nascosto». Ora: «comando `board notify-wait [--stamp T]`, che ha una riga in `board --help` ma lo avvia solo K1; nascosta è solo l'opzione `--stamp`». Codice: `cli.py:117-119`, dove `help=` è sul parser e `argparse.SUPPRESS` solo su `--stamp`.
- **M2**, spec `:1689` (12.2 «Le cose in attesa») e `:294` (3.2).
  - Chiudono l'attesa senza il sì anche altri hook del coordinatore:
    - `UserPromptSubmit` con `<task-notification>`;
    - `SessionStart` della stessa sessione (`resume`, `compact`);
    - `UserPromptExpansion` (un comando con la barra, salvo `/tollgate:off` e `/tollgate:on`, che il wrapper chiude da sé);
    - il `PreToolUse` di uno strumento `mcp__*` (il suo `PostToolUse` no).
  - Quindi «una risposta solo in chat» vale per il testo, non per un comando con la barra.
  - Gli strumenti senza hook (`Glob`, la lista delle cose da fare e simili) non la chiudono.
- **M3**, spec `:1689`: «o un `session_start` legato al lavoro». Codice: `boards.py:281-283`, `WHERE work = ?`.
- **M4**, progetto di C `:113`.
  - Prima: «un hook di un subagente, o il suo ritorno, non la chiude più». Ora: «non la chiudono più un hook di un subagente né il suo `SubagentStop` (il `PostToolUse` di `Agent` del coordinatore, subito dopo, sì)».
  - Prima: «il wrapper esce prima di Python a ogni prompt dell'utente». Ora: «a ogni prompt dell'utente senza `<task-notification>`».
- **M5**, spec `:122`. Ora: «il rimedio è creare un bot nuovo, o revocare la chiave, con @BotFather (11.3, 16)». È allineato a 11.3, alla sezione 16 (che non promette che `/token` invalidi la chiave vecchia) e alla pagina.
- **M6**, spec `:237`: `ghcli` tra gli import di `telegram`. Codice: `telegram.py:29`, `from .ghcli import Secret`.

### Verifiche sul codice per M2

- `hooks/run:18-25`: un `UserPromptSubmit` va avanti solo con `<task-notification>`.
- `hooks/run:115-155`: per `UserPromptExpansion` il wrapper chiude da sé solo `tollgate:off` e `tollgate:on`. Gli altri comandi proseguono verso Python dove tollgate è attivo (`:197-200`).
- `hooks/run:62-73`: il `PostToolUse` di `mcp__*` senza `agent_id` esce prima di Python.
- `hooks/run:81-101`: l'uscita rapida del `PreToolUse` vale solo per `Read` e `Grep`, quindi `mcp__*` arriva a Python.
- `hooks/hooks.json`:
  - il `PreToolUse` prende `mcp__.*` e il `PostToolUse` prende `Agent`;
  - né `Glob` né la lista delle cose da fare sono nei matcher;
  - `SessionStart`, `UserPromptExpansion` e `UserPromptSubmit` sono registrati senza matcher.
- `adapter.py:16-17`: `SessionStart`, `UserPromptExpansion` e `UserPromptSubmit` danno un evento (`_PLAIN`). `adapter.py:36-37`: un `PreToolUse` di `mcp__*` dà `pre_mcp`.
- `runner.py:303-306`: `_lead_seen` gira per ogni evento con una sessione, dopo che il DB è aperto. `runner.py:232`: esclude solo `agent_id` e `SubagentStop`.

### Test

- Prima delle modifiche: `python3 -B -m unittest tests.test_docs tests.test_manifest`, OK. Dopo: lo stesso comando, OK.
- Suite completa, prima corsa (copiata in `W/suite-task-16-fix-1-corsa1.log`):
  ```
  == Python 3.11.16
  Ran 5136 tests in 2882.469s
  OK (skipped=16)
  == Python 3.13.5
  Ran 5136 tests in 6608.408s
  FAILED (failures=1, skipped=14)
  exit 1
  ```
  - Il fallimento è `tests.test_ghdrain.NotifierProcessTest.test_signal_after_finished_drainer`, in `settle()`: «un processo del test è rimasto vivo».
  - La macchina era carica: carico 24 a fine corsa, e Python 3.13 ci ha messo 6608 s contro i soliti 2850.
  - Il commit tocca solo documenti: `git diff --stat -- bin tests` è vuoto.
  - Rifatta la sola classe:
    - Python 3.13 sotto carico: 2 fallimenti in 93 s.
    - Python 3.11: OK.
    - Python 3.13 a carico 10: `Ran 7 tests in 70.172s OK`.
  - È un test a tempo che soffre il carico della macchina, non un effetto delle modifiche. Lo segnalo per la revisione finale.
- Suite completa, seconda corsa (`W/suite-task-16-fix-1.log`):
  ```
  == Python 3.11.16
  Ran 5136 tests in 5317.378s
  OK (skipped=16)
  == Python 3.13.5
  Ran 5136 tests in 3587.353s
  OK (skipped=14)
  exit 0
  ```

### Dubbi

- La revisione segnala che la fine di un subagente in background (`UserPromptSubmit` con `<task-notification>`) chiude un'attesa che aspetta ancora il sì. È il comportamento del codice e va contro lo spirito di D1. Nella spec l'ho scritto come fatto: se è un costo da tenere o un difetto da correggere lo decide la revisione finale.
- `test_signal_after_finished_drainer` può fallire con la macchina molto carica (vedi sopra).

### Chiusura del giro 1 (decisione del controller sul fallimento a tempo)

- La suite intera, prima corsa, è verde su Python 3.11: 5136 test in 2882 s. Su 3.13 ha avuto 1 fallimento a tempo: `NotifierProcessTest.test_signal_after_finished_drainer`, in `settle()`. La corsa su 3.13 è durata 6608 s, contro circa 2850 di solito, con la macchina carica.
- La corsa intera successiva è verde su tutti e due gli interpreti (sopra). Il commit `8623932` l'ho fatto dopo quella corsa, prima che arrivasse la decisione del controller.
- Le sei corse mirate (`PYTHONWARNINGS=error::ResourceWarning <py> -B -m unittest tests.test_ghdrain.NotifierProcessTest`, tre per interprete, in `W/task-16-fix-1-notifier.log`) sono tutte verdi:
  - python3.11: corsa 1 `Ran 7 tests in 66.892s OK`, `exit 0`; corsa 2 `66.854s OK`, `exit 0`; corsa 3 `66.868s OK`, `exit 0`;
  - python3 (3.13.5): corsa 1 `66.894s OK`, `exit 0`; corsa 2 `71.159s OK`, `exit 0`; corsa 3 `67.089s OK`, `exit 0`.
- Il margine di `settle` (20 s) di `NotifierProcessTest` va alla revisione finale. `tests/test_ghdrain.py` non l'ho toccato.
