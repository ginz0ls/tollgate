# Scan pre-flight della parte 2 di C4b (C4b-2: avvisi, Telegram e allineamento, Task 9-16)

Analista Fable, sola lettura. Codice letto: worktree `c4b2`, ramo `c4b-avvisi`, HEAD `698b4b2` (uguale a `main`, con il merge della parte 1 `b830a5c`).

**Stato del file: vedi l'ultima riga.**

## 1. Metodo e limiti

- Letti per intero: il piano dalla testa a «Fermate previste» (i Task 1-8 solo per ciò che dovevano consegnare), le istruzioni d'esecuzione («Scan pre-flight», «La suite», paralleli), il registro della parte 1 (`progress.md`: tutte le `Ruling:`, le `minor (deferred)`, le `Nota:`; `carry.md`; `minori.md`; `final-review.md` F1-F7 e triage), e il codice di `main` che i Task 9-16 toccano o consumano.
- Gli esperimenti girano solo su una copia `git archive HEAD` in una cartella `/tmp/tollgate-preflight-*` (resa repo con `git init` e un commit, `GIT_CONFIG_GLOBAL=/dev/null`), con una `HOME` temporanea, senza rete, senza `gh` vero, senza Telegram. Comandi, tempi ed esiti in `sonda-preflight/`. La cartella temporanea è cancellata alla fine; nessun processo resta vivo.
- Non letti e non toccati: la cartella del token, `~/.config/gh/`, lo stato vero, ogni file `.env`. Il `grep` di `telegram` è stato fatto solo su `tests/ bin/ docs/ skills/ hooks/` (mai sulla radice, dove sta il `.env`).
- Non lanciati: `tests/run`, la suite, nessun `board …` con la `HOME` vera, nessuna sonda vera.
- Limite: i test della parte 2 non esistono ancora, quindi «il test X regge» è un giudizio sul codice e sulle firme, non una corsa. Dove ho provato qualcosa sulla copia lo dico.
- Gravità: **A** = blocca o falsa un test o un esito; **M** = difetto reale ma aggirabile; **B** = precisazione (nome, firma, riga spostata).


Sigle dei rimandi: `P:<riga>` piano di C4b, `C:<riga>` progetto di C, `S:<riga>` spec del nucleo, `I:<riga>` istruzioni d'esecuzione, `R:<riga>` `progress.md` della parte 1.

## Punti guardati apposta (una riga di esito ciascuno)

| # | Punto | Esito |
|---|---|---|
| 1 | Prova a secco del notificatore (K1, N2) | **OK** con `python3` (3.13) e `python3.11` (`sonda-preflight/notificatore-esito.txt`): il primo hook torna in 0,23-0,26 s con uscita 0; il notificatore ha sessione e gruppo suoi e il suo PID nel file del lucchetto; un secondo avvio trova `board-notify.lock` preso, riprova, esce con 0 dopo 1,00 s; `board-drain.lock` resta libero; vivo oltre il cane da guardia del wrapper; fermato per gruppo, nessuno zombie. Nota: anche il secondo, uscendo, scrive `board-notify.exit` (vedi D13). |
| 2 | `ResourceWarning` e processi vivi nei test del Task 13 | **Da tenere d'occhio, nessun ostacolo nel codice**: nella sonda il padre ha fatto `waitpid` del figlio intermedio e chiuso i descrittori, zero zombie. Il modo già usato da `ghdrain._spawn` (`ghdrain.py:398`) regge. Il brief del Task 13 deve chiedere: PID letto dal file del lucchetto, `os.killpg` in `addCleanup`, mai per nome; una corsa con `PYTHONWARNINGS=error::ResourceWarning` dei soli `tests.test_notifier tests.test_ghdrain`. |
| 3 | `TEST_ENVS` con le quattro variabili nuove | **Mancano tutte e quattro, come atteso** (`paths.py:15-16`, sei nomi; un nome fuori elenco solleva `ValueError`). Il Task 11 ne aggiunge tre, il Task 13 `TOLLGATE_NOTIFY_TIMES`: l'ordine dei task basta (il Task 12 usa `TOLLGATE_TG_FAKE`, già aggiunta dal Task 11). Nessun test fissa l'elenco intero (solo `tests/test_ghcli.py:245`). |
| 4 | `TOKEN_MENTION`, grep di `telegram`, uscita rapida di `hooks/run` | **Nessun falso veto previsto.** 309 righe con `telegram` in `tests/ bin/ docs/ skills/ hooks/`: 0 in `bin/`, `hooks/`, `skills/`; 2 in `tests/` (`tests/test_docs.py:235`, `:239`, gli aghi di `test_boards_page_part1_only`); il resto in `docs/` (piani, registro, spec, `docs/verifiche/`, `docs/COSA-TENERE.md`). `tollgate-telegram-` compare solo nei documenti di piano e registro: nessun comando, script o test esistente lo nomina. `hooks/run:95-99` ha oggi `*.config/tollgate*|*board-token*`: il Task 11 aggiunge `*tollgate-telegram-*`. Vedi D11 per `test_read_of_telegram_key_denied`. |
| 5 | Import pigro di `urllib.request` | **OK oggi, con una precisazione per il test** (`sonda-preflight/import-esito.txt`): `import tollgate_core.ghdrain`, `boards` e `tollgate_hooks.runner` non caricano `urllib.request`, `ssl`, `_ssl`, `http.client`; caricano già `urllib`, `urllib.parse`, `socket`. Vedi D10. |
| 6 | `tests/helpers.no_network()` ferma `urlopen` | **Sì, provato** dentro `unshare -rn` (`sonda-preflight/no-network-esito.txt`): `urllib.request.urlopen`, `build_opener().open` e l'opener stretto di `modelsfetch` sollevano `AssertionError: rete in un test`, che passa attraverso `urllib` senza diventare `URLError`. Limite scritto nel docstring (`tests/helpers.py:44-46`): non copre i processi figli, quindi `test_test_mode_never_reaches_network` nel figlio deve contare sul rifiuto di `telegram.call` senza `TOLLGATE_TG_FAKE`, non su `no_network`. Attenzione: `telegram.call` deve lasciar salire `AssertionError` (non un `except Exception` largo, come fa `modelsfetch._get_json`, `modelsfetch.py:231-241`). |
| 7 | `_COORDINATOR_ONLY` e il comando che vuole un terminale | **OK**: `board` è già nell'elenco (`cli_calls.py:19-20`), quindi `board align`, `board telegram …`, `board notify-wait` sono negati ai subagenti e ammessi al coordinatore, come `board sync`. Il terminale vero lo chiede `_no_tty` (`board_cli.py:67`), con il testo fisso «board token <sub>»: vedi D12. |
| 8 | `FINGERPRINT` e docstring di `modelsfetch` | **Nessun test da aggiornare per l'impronta**: si calcola dai file di `bin/` al momento (`install.py:33-40`, `:98`), non è una costante. Con un `telegram.py` di prova nella copia, `tests.test_layers`, `tests.test_outbound_canaries`, `tests.test_analysis_isolation` restano verdi (25 test). La frase «È l'unico modulo del plugin che esce in rete» (`modelsfetch.py:3`) non è fissata da nessun test (`tests/test_modelsfetch.py` non la cerca): il Task 12 la cambia senza toccare test. |
| 9 | `QUEUE_KEYS`, `EMPTY_COUNTS`, `gestionale.md` | **Come dice il piano**: `tests/test_snapshot.py:22-23` (usati a `:127`, `:232`, `:281`, `:289`, `:297`) e `docs/uso/gestionale.md:49-56` senza `notify`. Il Task 9 cambia i test, il Task 15 la pagina: tra i due la pagina è indietro di un campo, e nessun test lo nota (vedi D14). |
| 10 | `test_boards_page_part1_only` e le frasi «fino a C4b-2…» | **Come dice il piano**: il test è a `tests/test_docs.py:234-243` e vieta anche `Macchina` nelle tre pagine; le frasi sono a `docs/uso/bacheche.md:74` e `:142`, fissate da `test_boards_page` (`tests/test_docs.py:179-180`). In più c'è `test_boards_page_effect_wait_subagent` (`:225-232`), che il piano non nomina: vedi D1. |
| 11 | La ruling F1 | **Non è in nessun task** (nel piano `F1` non compare). Vedi D1, che tocca una scelta dell'utente. |

## 2. Confronto del piano con il codice di `main`

### 2.1 Nomi e firme che la parte 2 consuma dalla parte 1

| Nome | Piano | Codice | Esito |
|---|---|---|---|
| `boards.refresh` | `refresh(conn, state, cfg, repo_key, *, now, session=None, progress=None)` | `boards.py:435`, uguale | torna |
| `RefreshProgress`, `signals` | `signals` conta i cambi di `Status`; conterà le `assignee` | `boards.py:55`; `RefreshResult(works, submitted, off, signals)` `:45`; i segnali nascono solo in `_card` per `Status` (`:326`) | torna; il Task 10 deve far salire `progress.signals` anche da `wait_signals` |
| `card_values` | `(conn, work_row, *, now)` | `boards.py:296` | torna (`now` non usato, minore 28) |
| `submit_card` | con `progress`, `session` | `boards.py:355` | torna |
| `ghqueue.peek` | `Peek` | `ghqueue.py:349`, `Peek` `:72` | torna |
| `Op.uses` | `Op(run, client, repeat, uses=None)` | `ghops.py:102`; il codice legge `op.clients` (proprietà), non `uses` | torna; chi scrive `telegram.OPS` usa `uses=("telegram",)` e `ghdrain` passa da `op.clients` (`ghdrain.py:283-335`) |
| `Target.last_error` | settimo campo | `ghops.py:88`: `Target(owner, name, repo_key, issue, key, ref_key=None, last_error=None)`; costruito per posizione a `ghdrain.py:310` | torna; `prepared` va aggiunto **in fondo, con il nome** (vedi D9) |
| `boardview.effective_turn`, `shown_turn`, `WaitItem`, `wait_episode` | decisione 20 | `boardview.py:85`, `:94`, `:75`, `:100` (`None` se il turno non aspetta l'utente) | torna |
| `boards.wait_items` | `wait_items(conn, work_row, answered=None)` | `boards.py:241` | torna; la regola del veto dentro `_effect_veto` (`:218-238`) è quella che F1 cambia (D1) |
| `kick(..., urgent)` | `kick(conn, state, *, now, urgent=False)` | `ghdrain.py:374`; `runner._kick` `runner.py:209` | torna; `kick` esce presto con un blocco attivo o senza voci scadute, quindi `kick_notifier` separato è la forma giusta |
| O3 (giri) e R (ricontrollo) | parte 1 | `_Run.passes` `ghdrain.py:216`, R `:173-180` | torna |
| riparazione da sé di `set_field` | parte 1 | `ghops.py:535-552` | torna; `Macchina` in `WORK_FIELDS` la eredita (D3) |
| `meta` `board_seen:`, `board_refused:`, `board_foreign:` | parte 1 | prefissi `boards.py:31-36`; `board_seen` = `{"seq","effect_wait"}` `:476`; `board_refused` = `{"fp","fields","codes"}` `:128` | torna |
| `test_assignee_on_and_off` | cambia (decisione 21) | `tests/test_ghops.py:557-563` | torna; diventa rosso appena cambia `_run_assignee` (D6) |
| `test_kinds_match_ops` | `set(KINDS) == set(ghops.OPS) | set(telegram.OPS)` | `tests/test_outbound.py:43-47` | torna (Task 13); il Task 14 lo eredita per `align` |
| `GHOPS_WRITES` | `telegram.OPS` chiamato solo da `ghdrain` | `tests/test_outbound_canaries.py:47`; `CLEAN` `:58`, `set(CLEAN) == set(outbound.KINDS)` `:400` | torna per il Task 13; manca nei Files del Task 14 (D4) |

### 2.2 Nomi nuovi della parte 2: nessuno esiste già

Cercati e assenti in `bin/` (quindi nessuno scontro di nomi): `reopen`, `group_of`, `prep`, `set_prep`, `clear_prep`, `HOLD_WHILE_PENDING`, `next_notify`, `not_before`, `AFTER_DONE`, `kick_notifier`, `notify_loop`, `NotifyResult`, `check_text`, `CHANNELS`, `notify_text`, `NOTIFY_LABELS`, `DIFFERENCE_CODES`, `wait_signals`, `notify_times`, `notify_skip`, `machine_id`, `claim`, `request_align`, `apply_align`, `reported`, `SecretSpec`, `telegram.py`, `tests/test_telegram.py`, `tests/test_notifier.py`. Esiste già `ghqueue.reopen_foreign` (`ghqueue.py:321`), che è un'altra cosa: non alza `rev` e azzera `error_class`.

### 2.3 Righe citate che non tornano (tutte B, salvo dove rimando a un conflitto)

| Piano | Dice | Nel codice | Task | Correzione |
|---|---|---|---|---|
| P:466 | `mark_failed` senza `rev` a `ghqueue.py:226` | `ghqueue.py:258` | 13 | riga |
| P:462 | `log_error` a `board_cli.py:209` | `board_cli.py:214`; gli altri chiamanti: `ghdrain.py:165`, `:255`, e `runner.py` nel ramo di `refresh` | 13 | elencare i quattro chiamanti: la firma nuova `secrets: tuple` li tocca tutti |
| P:426 | `tests/test_ghdrain.py:196` e `:410` | la sequenza `["Viewer", "assignees_add", "assignees_add"]` è a `:218`; `["Viewer", "assignees_add"]` a `:427` | 10 | vedi D6 per l'elenco misurato |
| P:426 | `tests/test_board_cli.py:317-333` | da ricontrollare al momento (il file è cresciuto con la parte 1); il test si trova per nome, `test_sync_prints_summary` | 10 | cercare per nome |
| piano, «svuotamento già in corso» | `board_cli.py:184-187` | `board_cli.py:190-192` | 14 | riga |
| P:96, P:125 | `runner.py:236-237`, `:239-242`, `:265-268`, `:271-272` | `run_hook` è a `runner.py:233`, `sessions.touch` intorno a `:271-272`: tornano | 10 | nessuna |

## 3. Coppie di task: chi produce, chi consuma

| Produce → consuma | Nomi | Esito |
|---|---|---|
| 9 → 10 | `Op(..., prepare=None)`, `Target(..., prepared=None)`, `prep`/`set_prep`/`clear_prep`, `AFTER_DONE`, `reopen`, `group_of` | torna, con D7 (`reopen` e `error_class`) e D9 (`prepared` per nome) |
| 9 → 13 | `Kind.channel`, `CHANNELS`, `due` solo `github`, `submit(..., not_before=)`, `summary` per canale, `retry` per canale | torna, con D2 (`broken` non ha canale) |
| 9 → 14 | `HOLD_WHILE_PENDING` (vuoto), O2 in `due` | torna |
| 10 → 13 | `wait_signals(...) -> list[SubmitResult]`, `KINDS["assignee"]["episode"]` | torna, con D8 (parametri) e D5 (Files) |
| 10 → 14 | `test_yielded_work_gets_nothing` chiede che `wait_signals` salti un lavoro ceduto | torna: il Task 14 modifica `boards.py`; dirlo nel suo brief (la regola sta in `wait_signals`, non solo in `_card`) |
| 11 → 12 | `SecretSpec`, `TG_BOT`, `TG_CHAT`, `read(spec=)`, `TOLLGATE_TG_FAKE` in `TEST_ENVS`, forma della chiave in `ghcli`/`outbound` | torna; `boardtoken.read` oggi dà `ghcli.Secret` (`boardtoken.py:127`): `telegram.call(state, bot, …)` riceve un `Secret`, non una stringa: scriverlo nel brief del 12 |
| 11 → 13 | `ghcli.redact` con la forma della chiave; `log_error(..., secrets: tuple, ...)` | torna |
| 12 → 13 | `telegram.send`, `TelegramError(error_class, status)`, il finto a file con `at` | torna; `at` nel registro del finto lo chiede il Task 13 (P:468) ma il finto nasce nel Task 12: **metterlo già nel Task 12** (B) |
| 13 → 14 | `Clients(..., telegram=None, forbidden=None)`; `session.py` (riga degli avvisi, poi `board_line`) | torna; `Clients` è costruito per posizione a `ghdrain.py:235`: i due campi nuovi in fondo con valore |
| 13, 14 → 15 | righe di `board telegram status`, di `board status`, di `board align`, codici di `DIFFERENCE_CODES`, esiti `ended`, `stale`, `no_telegram` | torna; `test_docs` confronta già le pagine con le righe del codice (`tests/test_docs.py:210-222`): fare lo stesso per le righe nuove |
| 15 → 16 | pagine → spec 3.1, 11.3, 12.2, 18.4 | torna |

## 4. Task per task, paralleli

| Task | Test previsti contro il codice | File condivisi con altri task | Coerenza |
|---|---|---|---|
| 9 | scrivibili; `test_drain_sees_only_github` e `test_unknown_kind_counts_as_github` toccano anche `broken` (D2) | `outbound.py` (9, 10*, 11, 13, 14), `ghqueue.py` (9, 13, 14), `ghdrain.py` (9, 10, 13, 14), `ghops.py` (9, 10, 13, 14), `test_snapshot.py`, `test_board_cli.py` | sì, con D2 e D7 |
| 10 | 7 test esistenti diventano rossi (misurato, D6); mancano F1, F2, F4 (D1, D15); mancano `outbound.py` e `tests/test_outbound.py` nei Files (D5) | `ghops.py`, `boards.py` (10, 13, 14), `ghdrain.py`, `test_board_cli.py` (9, 10, 11, 12, 14) | sì dopo D1, D5, D8 |
| 11 | `test_read_of_telegram_key_denied` può nascere verde (D11); `_no_tty` e `_board` da estendere (D12) | `board_cli.py` (11, 12, 13, 14), `cli.py` (11, 13, 14), `paths.py` (11, 13), `outbound.py`, `test_outbound.py` | sì |
| 12 | `test_hook_import_does_not_load_urllib` va scritto sui moduli giusti (D10); `tests/test_layers.py` è nei Files ma oggi resta verde con il file nuovo (provato): serve solo se si aggiunge una regola | `telegram.py` (12, 13), `board_cli.py`, `test_board_cli.py` | sì |
| 13 | `test_hook_kicks_after_alarm_off` (`tests/test_ghdrain.py:1087`) e `test_kick_and_spawn_named_only_in_hook_path` (`:1117`) reggono se `board_cli.notify_wait_cmd` non nomina `kick` né `_spawn` (li cerca per nome esatto in tutto `bin/`; `kick_notifier` è un altro nome); `log_error` ha quattro chiamanti | quasi tutti i file del nucleo delle bacheche | sì, con D2, D13 |
| 14 | `tests/test_boardview.py:134-143` diventa rosso con `Macchina` e non è nei Files (D3); `tests/test_outbound_canaries.py:400` diventa rosso con `align` e non è nei Files (D4) | `boards.py`, `ghops.py`, `ghqueue.py`, `ghdrain.py`, `board_cli.py`, `cli.py`, `session.py` (13, 14) | sì dopo D3, D4 |
| 15 | `test_boards_page_effect_wait_subagent` (`tests/test_docs.py:225`) va riscritto con F1 (D1); «i dieci campi» (`docs/uso/bacheche.md:136`) diventano undici (D3); il test di setup regge: la regex (`tests/test_manifest.py:615`) prende ogni `<programma> …` del testo, quindi il passo 6 non deve scrivere `<programma> board telegram set` né `chat` | `tests/test_docs.py` (15, 16) | sì |
| 16 | solo testo; i tre minori di testo della nota R:156 entrano qui (sezione 6) | `tests/test_docs.py` | sì |

**Paralleli.**

- **Revisione del Task 10 con l'implementatore del Task 11: confermato, con una condizione.** I file di codice non si toccano (10: `ghops.py`, `boards.py`, `ghdrain.py`; 11: `boardtoken.py`, `board_cli.py`, `cli.py`, `paths.py`, `ghcli.py`, `outbound.py`, `token_file.py`, `hooks/run`). Si toccano `tests/test_board_cli.py` (tutti e due) e, con D5, `outbound.py` e `tests/test_outbound.py` (il campo `episode` del 10, la forma della chiave dell'11). La lettura del revisore non scrive, quindi va bene insieme; **il giro di correzione del Task 10 non parte finché il Task 11 non ha fatto commit**, e se F1 entra nel Task 10 (D1) la correzione tocca anche `runner.py`, che l'11 non tocca. Se si preferisce tenere `episode` fuori dall'11: farlo entrare in `outbound.py` nel Task 9 (D5, seconda strada), e allora la coppia resta pulita.
- **Revisione del Task 14 con il Task 15: confermato, con una condizione.** File disgiunti (14 codice e suoi test; 15 pagine, `skills/setup/SKILL.md`, `tests/test_docs.py`, `tests/test_manifest.py`). Ma le pagine del 15 riportano alla lettera le righe stampate dal 14 (`board align`, `board status`, codici delle differenze, `Macchina`): se la revisione del 14 cambia un testo stampato, la correzione va portata nel 15 prima della sua revisione.
- **Mai in parallelo, confermati:** due task consecutivi tra il 9 e il 14 (condividono `ghqueue.py`, `ghdrain.py`, `ghops.py`, `outbound.py`, `boards.py`, `board_cli.py`, `cli.py` e i loro test, tabella sopra); la revisione del Task 15 con il Task 16 (`tests/test_docs.py`, e il 16 corregge frasi della spec che il 15 cita).
- **Da aggiungere ai «mai in parallelo»:** niente di nuovo.

## 5. Conflitti

### D1 — A — La ruling F1 non è in nessun task (tocca una scelta dell'utente)

- **Dove:** C:112 (nota del 7/12/2026: «nella parte 2 la regola cambia: un'attesa la chiude solo un hook del coordinatore, non un hook di un subagente né il suo ritorno»); R:146-156; P:125 e P:636 (la regola di oggi, strade (a) e (b)); `boards.py:218-238` (`_effect_veto`); `runner.py:271-272`; `tests/test_boards.py:760-782` (`test_subagent_hook_ends_effect_wait`); `tests/test_docs.py:225-232`; `docs/uso/bacheche.md:146`.
- **Cosa:** nel piano `F1` non compare, e nessuno dei Task 9-16 cambia `_effect_veto`. Oggi il veto è superato (a) da un evento del lavoro dopo il veto che non sia un veto degli effetti né un `sync`, o (b) da `session_seen.last_seen` più recente del veto. Tutte e due le strade le percorre anche un subagente: (b) perché `sessions.touch` gira per ogni hook con `session_id`, anche con `agent_id` e per `SubagentStop`, e la tabella `session_seen(session, last_seen)` non dice chi; (a) perché gli eventi nati dagli hook di un subagente (`subagent_stop`, `commit`, `receipt`, `cost`…) non portano l'agente (la tabella `events` non ha la colonna). Con l'avviso Telegram della parte 2 l'effetto è visibile: un comando di un subagente fermato in attesa del sì non manda nessun avviso.
- **Proposta di ruling:** F1 entra nel **Task 10** (dove nascono `wait_signals` e l'assegnazione, e dove sono già rinviati F2 e F4), con `bin/tollgate_hooks/runner.py` aggiunto ai suoi Files. Forma: (b) un segno suo degli hook del coordinatore, senza migrazione: una chiave di `meta` per sessione (per esempio `board_lead_seen:<sessione>` con l'ora) scritta in `run_hook` accanto a `sessions.touch`, solo se il payload non ha `agent_id` e l'hook non è `SubagentStop`, solo a bacheche accese; `_effect_veto` legge quella al posto di `session_seen`. Deve stare nel DB perché `notify_skip` (Task 13) ricalcola l'attesa in un altro processo, e non basta scriverla in `refresh`, perché un hook di controllo senza veto non fa `refresh`. (a) gli eventi che superano il veto si restringono a quelli che un subagente non può produrre (l'atto `approve effect`, `effect` eseguito, `question`/`answer`, `phase`), oppure la strada (a) si toglie e resta solo il segno, più l'atto di approvazione. Test: `test_subagent_hook_ends_effect_wait` riscritto al contrario (`test_subagent_hook_keeps_effect_wait`: hook con `agent_id` e `SubagentStop` dopo il veto → resta `Aspetta te`), `test_lead_hook_ends_effect_wait`, e nel Task 13 una riga in `test_effect_notifies_after_delay` (solo hook di subagente prima della scadenza → l'avviso parte). Task 15: la riga di `bacheche.md:146` e `test_boards_page_effect_wait_subagent` cambiano verso; Task 16: spec 12.2 «Le cose in attesa», progetto 4.3.
- **Costo se sbagliata:** se F1 resta fuori, la parte 2 esce contro una scelta scritta dell'utente e l'avviso manca proprio nel caso più comune in L2 (l'implementatore è un subagente). Se entra con la forma sopra, il costo nuovo è l'opposto: un subagente che cambia strada dopo il veto non chiude l'attesa, la scheda resta in `Aspetta te` e l'avviso può partire dopo 2 minuti finché il coordinatore non fa un hook; va detto nella pagina (Task 15) e nella fermata `merge`.
- **Scelta «utente»:** sì, del 07/12/2026 (C:112). La ruling esegue la scelta, non la cambia; il costo nuovo qui sopra però l'utente non l'ha ancora sentito: da dire alla fermata.

### D2 — M — `ghqueue.broken` e l'inizio dei giri non conoscono i canali

- **Dove:** `ghqueue.py:192-208` (`broken`: tutte le voci illeggibili di un tipo conosciuto), `ghdrain.py:216-232` (`_Run.passes` le abbandona prima di ogni giro); P:414 (`due` solo `github`), decisione 23 (P:221: le voci `telegram` le manda **solo** il notificatore), P:470 (`test_notify_loop_rules`: payload illeggibile → `abandoned` dal notificatore).
- **Cosa:** il piano mette il canale in `due`, `summary`, `retry`, ma non in `broken`. Dopo il Task 13 una `notify` illeggibile sarebbe abbandonata dallo svuotatore di GitHub, con il suo evento `sync`, mentre il notificatore la aspetta.
- **Proposta:** Task 9: `broken(conn, channel="github")` (un tipo sconosciuto conta `github`, decisione 24), una riga in `test_drain_sees_only_github`; il Task 13 chiama `broken(conn, "telegram")` da `notify_loop`.
- **Costo se sbagliata:** nessun danno fuori dalla macchina; un test del Task 13 che dipende dall'ordine tra svuotatore e notificatore (instabile).

### D3 — M — `Macchina` in `WORK_FIELDS`: un test rosso fuori dai Files e una pagina

- **Dove:** `tests/test_boardview.py:134-143` (`assertNotIn("Macchina", WORK_FIELDS)` e il dizionario intero fissato); `boards.py:41` (`_CARD_FIELDS`), `ghops.py:551-552` (il campo che manca si crea da sé); `docs/uso/bacheche.md:136` («i dieci campi»); P:476.
- **Cosa:** `tests/test_boardview.py` non è nei Files del Task 14 e diventa rosso alla prima riga. In più, con `Macchina` in `_CARD_FIELDS`, al primo hook dopo l'aggiornamento ogni macchina con un lavoro aperto scrive `Macchina` sulla scheda: il piano non dice se quella scrittura vale come `claim` o aspetta `start`/`adopt`.
- **Proposta:** aggiungere `tests/test_boardview.py` ai Files del 14; scrivere nel brief che `Macchina` si manda solo dopo `claim` (cioè `_values` la mette solo se il lavoro ha già una macchina in `meta`), e che un lavoro aperto prima dell'aggiornamento la prende al primo `board align` o al primo giro, a scelta del brief ma con un test (`test_old_work_claims_once`). Task 15: «undici campi» e circa una scrittura in più nel conto della prima volta.
- **Costo se sbagliata:** due macchine con lo stesso lavoro aperto prima dell'aggiornamento si contendono `Macchina` (vince l'ultima): è il caso che la decisione 25 vuole chiudere.

### D4 — M — `align` in `KINDS` senza `tests/test_outbound_canaries.py`

- **Dove:** `tests/test_outbound_canaries.py:58` (`CLEAN`), `:400` (`set(CLEAN) == set(outbound.KINDS)`), `:42` (`COVERED_PRODUCERS`); P:476.
- **Cosa:** il Task 13 elenca il file (per `notify`), il Task 14 no: con `align` in `KINDS` il test di `:400` è rosso, e serve il caso dei canarini del produttore (`request_align` sta in `boards.py`, già coperto, ma il payload di `align` e il suo `result` vanno provati).
- **Proposta:** aggiungere il file ai Files del 14, con un payload pulito in `CLEAN` e un caso dei canarini; `test_align_result_has_only_codes` resta dov'è.
- **Costo se sbagliata:** suite rossa al Task 14, scoperta subito; nessun danno.

### D5 — M — `episode` in `KINDS["assignee"]` senza `outbound.py` nei Files del Task 10

- **Dove:** P:426-428; `outbound.py:57-78` (`KINDS`, `_kind(fields, key_fields, upsert, optional=())` `:53`); `tests/test_outbound.py:22` (`FIELDS`, elenco chiuso) e `:59` (`test_fields_required_and_key_fields`).
- **Cosa:** l'interfaccia del Task 10 produce il campo, ma `bin/tollgate_analysis/outbound.py` e `tests/test_outbound.py` non sono nei suoi Files; il test dell'elenco chiuso diventa rosso.
- **Proposta:** due strade. (1) Aggiungerli ai Files del 10 (allora vedi la condizione del parallelo 10-11). (2) Far entrare `episode` nel Task 9, che tocca già `outbound.py` (consigliata: il 10 resta senza file in comune con l'11 salvo `tests/test_board_cli.py`).
- **Costo se sbagliata:** un implementatore che tocca un file fuori dai suoi Files, o un conflitto di merge con il Task 11.

### D6 — B — I test esistenti che l'assegnazione nuova fa diventare rossi (misurati)

- **Dove:** `sonda-preflight/assignee-prototipo-esito.txt`. Sulla copia, con un prototipo di `_run_assignee` (controllo dell'account, `issue_get` prima di scrivere, `no` senza «prima» che non chiama), 244 test di sei file: **7 rossi**: `tests.test_ghdrain` `test_agent_calls_pin_github_com`, `test_drain_sends_due_in_order`, `test_drain_stops_group_after_failure`, `test_refilter_before_call`, `test_passes_stop_when_nothing_sent`, `test_passes_until_no_untried`; `tests.test_ghops` `test_assignee_on_and_off`.
- **Cosa:** il piano ne cita due per riga («per esempio `:196` … e `:410`») e `test_sync_prints_summary`; l'elenco vero è più lungo. `test_sync_prints_summary` nel prototipo è rimasto verde: il prototipo non è il codice del Task 10, quindi il conto finale può cambiare di poco.
- **Proposta:** mettere i sette nomi nel brief del Task 10, con la regola: si aggiorna la sequenza attesa, non si cambia tipo di voce (salvo dove il test non parla di assegnazione).
- **Costo se sbagliata:** nessuno; tempo dell'implementatore.

### D7 — M — `reopen` non dice cosa fa di `error_class`

- **Dove:** P:414; `ghqueue.py:294-304` (`retry` azzera), `:321-345` (`reopen_foreign` azzera); `ghdrain.py:106-118` (`_held_by_first_wait`: `check_first` più `error_class == "transient"`); `ghops.py:88` (`Target.last_error`, da cui dipende la riparazione, ruling T5-M1).
- **Cosa:** con `include_abandoned`, una `repo_card` abbandonata con `transient` e riaperta da O1 resterebbe trattenuta 60 s (contro «mandata nello stesso svuotamento» di `test_after_done_reopens`), e una `field_value` riaperta con `last_error` non nullo rifarebbe la riparazione a ogni riapertura.
- **Proposta:** `reopen` mette `error_class = NULL`, come `retry`; una riga nel test.
- **Costo se sbagliata:** una scheda del repo aggiornata un minuto dopo l'assegnazione; chiamate di riparazione in più.

### D8 — B — La firma di `wait_signals` non porta ciò che `refresh` ha già

- **Dove:** P:428; `boards.py:184` (`_submit(..., memory, *, work, now, session)`), `:435-477` (`refresh` calcola `answered`, la memoria dei rifiuti e la sessione).
- **Proposta:** `wait_signals(conn, state, cfg, repo_key, work_row, *, now, progress=None, session=None, answered=None, memory=None)`: i tre in più per nome, con valore; chi la chiama da fuori (Task 14, `board align`) non li passa.
- **Costo se sbagliata:** `answered` riletto per ogni lavoro (minore 29, m3) e rifiuti del filtro non ricordati per le `assignee`.

### D9 — B — Campi nuovi di `Target` e `Clients` costruiti per posizione

- **Dove:** `ghdrain.py:310` (`Target(...)` con sette argomenti per posizione), `:235` (`Clients(self.state, self.secret, tmp, CALL_TIMEOUT_S, {})`).
- **Proposta:** `prepared`, `telegram`, `forbidden` in fondo, con valore, passati per nome; nessun cambio d'ordine dei campi esistenti (i test li costruiscono per posizione).

### D10 — M — `test_hook_import_does_not_load_urllib` cercherebbe il modulo sbagliato

- **Dove:** P:454-456; `sonda-preflight/import-esito.txt`.
- **Cosa:** `urllib` e `urllib.parse` sono già caricati da ogni hook; se il test guarda `urllib` è rosso per sempre, se guarda solo `ghdrain` al Task 12 è verde senza provare niente (`ghdrain` importa `telegram` solo dal Task 13).
- **Proposta:** il test, in un processo figlio, importa `tollgate_core.telegram`, `tollgate_core.ghdrain`, `tollgate_core.boards`, `tollgate_hooks.runner` e chiede che `urllib.request`, `ssl`, `http.client` non siano in `sys.modules`; prima rosso con un `import urllib.request` in testa a `telegram.py`. Resta valido dal Task 13. Nome consigliato: `test_hook_import_does_not_load_network_modules`.

### D11 — B — `test_read_of_telegram_key_denied` può nascere verde

- **Dove:** `token_file.py:25` (`TOKEN_MENTION`), `:63` (`reads_token_dir` nega `Read`/`Grep` per cartella); `hooks/run:95-99`.
- **Cosa:** un `Read` del file della chiave nella cartella vera è già negato oggi, perché è la cartella a essere negata.
- **Proposta:** il test rosso vero è sul nome fuori dalla cartella (il percorso di test dato da `TOLLGATE_TG_BOT_FILE`, e un Bash che nomina `tollgate-telegram-key` altrove), più `test_pretool_read_naming_telegram_runs_python` per l'uscita rapida del wrapper.

### D12 — B — `_no_tty` e `_board` parlano solo di `board token`

- **Dove:** `board_cli.py:67` (testo fisso «board token <sub>»), `cli.py:98-110` (parser), `:291-313` (`_board`: l'ultimo ramo cade su `args.board_token_cmd`).
- **Proposta:** Task 11: `_no_tty(command)` con il comando intero; `_board` con un ramo per `telegram` prima dell'apertura del DB (il piano lo chiede: `test_telegram_set_writes_file` non crea `tollgate.db`); Task 13 e 14 aggiungono `notify-wait` e `align` allo stesso punto.

### D13 — B — Anche il notificatore che trova il lucchetto preso scrive `board-notify.exit`

- **Dove:** `sonda-preflight/notificatore-esito.txt`; P:466 (K1), P:470 (`test_kick_notifier_crash_guard`: «avvio scritto 2 s fa senza uscita: no; con l'uscita scritta: sì»).
- **Cosa:** se l'uscita la scrive chiunque, un secondo avviato per errore cancella la guardia del primo. Non è un danno finché «notificatore vivo: nessun secondo» si decide sul lucchetto, ma le due regole vanno dette nell'ordine.
- **Proposta:** nel brief del 13: `kick_notifier` guarda prima il lucchetto (vivo → no), poi timbro e uscita; `exit_reason` `locked` scrive l'uscita solo se il timbro è il suo.

### D14 — B — `gestionale.md` indietro di un campo tra il Task 9 e il Task 15

- **Dove:** `docs/uso/gestionale.md:49-56`; `tests/test_snapshot.py:22-23`.
- **Proposta:** nessuna azione sul piano: il ramo non esce prima del Task 15. Da ricordare solo se la parte 2 si spezzasse in due merge.

### D15 — M — F2 e F4 sono rinviati al Task 10, ma il Task 10 non li nomina

- **Dove:** R:152; `boards.py:463` (`effect_wait` contato anche per un lavoro senza scheda), `:435-477` (nessun ricontrollo di `last_event_seq`).
- **Proposta:** nel brief del Task 10, due test: `test_two_hooks_refresh_rereads` (F2: se `last_event_seq` è cambiato tra la lettura e la scrittura di `board_seen`, il giro si rifà una volta) e `test_effect_wait_without_card` (F4: con la parte 2 un lavoro piccolo riceve `assignee` e `notify` anche senza scheda, quindi `effect_wait` per lui **deve** contare: F4 si chiude come «voluto», con il test `test_wait_signal_for_small_work` che lo fissa). Se non si vogliono nel 10, vanno scritti nella sezione 8 del piano principale dal Task 16.
- **Costo se sbagliata:** un'assegnazione rimasta dopo due hook insieme fino al prossimo hook (F2), cioè proprio il segnale che la parte 2 aggiunge.

### Scelte «utente» toccate

Solo **D1** (F1, scelta del 07/12/2026): la ruling la esegue, ma porta un costo nuovo da dire alla fermata. Nessun altro conflitto tocca una scelta dell'utente: le scelte del 30/11 e dell'1/12 (segnale più Telegram, circa 2 minuti, frase fissa più link, veto come attesa con i due limiti dichiarati, «Aspettano te» da GitHub) tornano con il piano. Il testo dell'avviso con il link a github.com passa il filtro di oggi (`outbound._string_codes` dà `[]`, provato sulla copia).

## 6. Minori rinviati della parte 1 che toccano i file dei Task 9-16

| Minore (`minori.md`) | Task che lo prende |
|---|---|
| 1 — `mark_failed` non guarda il `rev` (D18) | **13**: nasce `mark_failed(..., rev=)`; passare `rev=item.rev` anche da `ghdrain._failed` (`ghdrain.py:339`), così si chiude anche per GitHub |
| 6 — tipo sconosciuto illeggibile abbandonato da `broken` | **9**, insieme a D2 (già portato nel Task 6 della parte 1: verificare che sia chiuso, poi non riaprirlo) |
| 10 — F4 e l'evento `retry` dopo una sostituzione | resta rinviato (solo osservabilità) |
| 11 — `uses` statico che toglie `auth_agent` | resta rinviato; attenzione: `align` ha `uses = ("board", "agent")`, stesso costo |
| 22 — `field_value` sul Project «tollgate» senza `_own_repo` | resta rinviato (nessun produttore) |
| 24 — `_repo_card` legge ancora `found["id"]` | **10**, se tocca `_repo_card` per O1; altrimenti resta |
| 28 — `card_values(..., now)` non usa `now` | resta rinviato |
| 29 (m3) — `_answered` letto due volte | **10**, con D8 |
| 29 (m4) — «ultima scritta» che conta le voci `foreign` | **9**: `summary` per canale riscrive `last_done` (`ghqueue.py:431`) |
| 31 — nessun comando pulisce `board_refused:` | resta rinviato; il Task 14 può farlo in `board align` solo se costa una riga |
| 32, 41 — forma di `board_refused:` nella decisione 13 e nel docstring | **16** (spec 12.2), se non già chiusi dal giro finale |
| nota R:156 — spec `:1681` e progetto `:112` «il primo hook di quel subagente»; progetto `:98` frase ripetuta; storico spec `:2439` senza F1, F5, F6 | **16**, e i primi due cambiano comunque con D1 |
| F2, F4 (R:152) | **10** (D15) |
| F7 — `fakegh` accetta qualunque colore | resta a C6 |
| 13-18 (`boardview.minute`, `pr_label`, `_CI_LABELS`…) | restano rinviati: il Task 13 e il 14 toccano `boardview.py` ma non quelle funzioni |
| 19 (M1-M6 di `ghops`), 21, 25 | restano rinviati |

## Riepilogo

15 conflitti: **A** 1 (D1), **M** 7 (D2, D3, D4, D5, D7, D10, D15), **B** 7 (D6, D8, D9, D11, D12, D13, D14). Una scelta dell'utente toccata (D1). Paralleli confermati tutti e due, ciascuno con una condizione sul giro di correzione.

Pulizia: la cartella `/tmp/tollgate-preflight-*` è cancellata e nessun processo delle sonde è vivo (controllato alla fine).

**Stato del file: finito.**
