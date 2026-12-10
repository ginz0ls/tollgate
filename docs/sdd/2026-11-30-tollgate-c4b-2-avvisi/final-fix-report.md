# Giro di correzione 1 della revisione finale di C4b-2 (ramo `c4b-avvisi`, FIX_BASE 8623932)

Implementatore: opus. Un giro solo, una corsa della suite.

## Cosa ho cambiato, punto per punto

### Codice

1. **Q1 (minore 69).** `bin/tollgate_hooks/runner.py:229-235`: `_lead_seen` esce anche per `hook_event == "UserPromptSubmit"` (a Python arriva solo con `<task-notification>`, la fine di un subagente in background); docstring aggiornato.
   Test: `tests/test_boards.py:894` `HookTest.test_task_notification_keeps_effect_wait` (veto nato in un subagente, poi `UserPromptSubmit` con `<task-notification>`: scheda in `Aspetta te`, `effect_wait` vero, `board_lead_seen:` invariato; controllo positivo: un `PostToolUse` del coordinatore dopo chiude l'attesa). Resta valido `test_refresh_hooks`, che si aspetta il giro di `refresh` anche per quell'evento (è un evento senza controllo: il giro gira, solo l'ora del coordinatore non si scrive).
2. **N1 (minore 60).** `bin/tollgate_core/boards.py:548`: `request_align` mette sempre `machine` (l'id di questa macchina) nel payload; la rivendicazione (`_claimed`, `Macchina` sulla scheda) resta di `claim`. Docstring a `:535-537`.
   Test: `tests/test_boards.py:1628` `MachineAlignTest.test_unclaimed_work_does_not_yield_to_itself` (lavoro non rivendicato, `Macchina` su GitHub uguale al proprio id: nessuna differenza, non ceduto, la domanda dopo mette voci in coda). Adattati: `test_unclaimed_work_has_no_machine` (`:1442`, ora `machine` = proprio id nel payload e niente `Macchina` sulla scheda), `test_unclaimed_work_yields_to_other_machine` (tolta l'asserzione «niente `machine`», `:1619`), `tests/test_board_cli.py:991` `test_board_align_aligns_same_command` (`machine` = proprio id; il lavoro non è in `board_claimed`). Il caso di `tests/test_ghops.py` con `machine` assente resta (il confronto in `ghops.align` non cambia).
3. **O1 (minore 58).** `bin/tollgate_core/ghqueue.py:551-555`: `summary` conta in `notify.abandoned` solo le voci `telegram` abbandonate con `EXISTS` su `work_items` con `phase <> 'closed'` (una voce senza lavoro non conta: `notify_skip` la darebbe comunque `ended`). Docstring a `:538-539`.
   Test: `tests/test_notifier.py:554` `test_abandoned_notify_of_closed_work_not_counted` (tre 401 → abbandonata; conto 1 e riga d'avvio; chiuso il lavoro e 30 giorni dopo: conto 0, riga assente). Adattati: `tests/test_ghqueue.py:764` `test_summary_and_retry_by_channel` (un abbandonato di lavoro aperto conta, uno di lavoro chiuso no) e `tests/test_check_session.py:210` (la `notify` del test d'avvio ora ha `work=lab.work`).
4. **F2 e F3.** `bin/tollgate_core/boards.py:715-716`: `notify_skip` dà `ended` se `ceded(conn, row["id"])` o se `item.repo_key in ghqueue.foreign(conn)`. Docstring a `:709-710`.
   Test: `tests/test_boards.py:1532` `test_yielded_work_queued_notify_ends` (accanto a `test_yielded_work_gets_nothing`: `notify` in coda, controllo positivo `None`, poi la cessione: `ended`); `tests/test_notifier.py` `test_foreign_repo_queued_notify_not_sent` (giro vero del notificatore sul finto Telegram: `NR(skipped=1)`, nessun invio, `{"sent": false, "reason": "ended"}`).
5. **Minore 25.** `bin/tollgate_core/board_cli.py:216`: `_shown` sostituisce anche `Cs`. Test: `tests/test_board_cli.py:851` `test_chat_shown_without_surrogates` (unità su `_shown` e `board telegram chat` con surrogati nel nome e nel messaggio: esce 0, nessun `Cs` in uscita, l'uscita si codifica in UTF-8).
6. **Minore 24.** `tests/test_board_cli.py:801`: il U+202E letterale scritto come escape `‮` (verificato: nessun U+202E letterale resta nel file).
7. **S1 (minore 70) e minore 9.** `tests/test_ghdrain.py`: in `NotifierProcessTest` una costante `WAIT_S = 60` (`:2017`), usata da `settle` (`:2074-2075`), dai due `wait_for(..., 20)` (`:2136`, `:2153`) e dai cinque `communicate(timeout=20)` della classe (stessa famiglia di attese massime); docstring della classe aggiornato. `test_hook_does_not_wait_for_drain` con `sleep_s=3` (`:1830`, commento a `:1827-1829`): il hook deve finire sotto 8 s e lo svuotatore fa 12 s di chiamate, quindi il test distingue ancora un hook che aspetta. Nessun test rosso (margine).

### Pagine, skill, spec, progetto di C e piano

8. **F1.** `docs/uso/bacheche.md:230`: il nome dell'account e del repo passano sempre, dentro il link, anche quando contengono il nome utente o del computer; il resto del testo è fisso e dopo tre rifiuti l'avviso conta tra i non mandati. Spec `:1697`: tolta la stessa frase falsa («non riceve avvisi»), ora dice il vero con il riferimento al test. Test che fissa il fatto: `tests/test_outbound.py:282` `test_notify_link_carries_account_and_repo` (quattro coppie con nome utente o host come proprietario, repo o parte del repo: `check_text` dà `[]`; fuori dal link gli stessi nomi danno `user` e `host`). Verde anche prima della correzione: fissa il comportamento, non lo cambia.
9. **F4.** `docs/uso/bacheche.md:202`: nuovo punto «Un altro comando nello stesso messaggio» tra i casi in cui l'avviso non parte (scheda non in `Aspetta te`, issue non assegnata, avviso che non parte, perché gli hook non hanno un ordine certo). Spec `:1689`, nel «Costo»: la stessa cosa, con «da guardare nella prova reale di C6». Codice invariato. Da dire nel rapporto del merge (lo fa il controller).
10. **F6.** `docs/uso/bacheche.md:205`: `[board] enabled = false` messo dopo l'inizio di un'attesa non ferma l'avviso già in coda (come le altre voci in coda, link a «Spegnere»).
11. **Q1 nei testi.** Pagina `:147` e `:201`: la notifica di fine di un subagente in background non chiude l'attesa (la chiude il comando o atto dopo del coordinatore). Spec `:294` (`_lead_seen` esclude `UserPromptSubmit`, che arriva a Python solo con `<task-notification>`) e `:1689` (tolto `<task-notification>` dagli hook che chiudono l'attesa senza il sì; aggiunto tra quelli che non la chiudono). Progetto di C `:113`: la notifica di fine di un subagente in background non chiude l'attesa.
12. **Minore 72.** Spec `:294` e `:1689`: un `Read` o un `Grep` che nomina la cartella o i file del token arriva a Python (che lo nega) e chiude l'attesa (`hooks/run:96-97`).
13. **Minore 71.** Spec `:1698`: `board notify-wait` lo avviano K1 e, al tetto di vita, il notificatore stesso (N7).
14. **N1 nei testi.** Spec `:1709`: tolta la frase del costo «un lavoro non rivendicato qui cede anche quando `Macchina` porta l'id di questa stessa macchina…»; spec `:1710`: `align` ha sempre `machine`, solo per il confronto; «`machine` assente» resta come caso di `ghops.align` che `request_align` non manda più.
15. **F2/F3 nei testi.** Spec `:1701` (N4): `notify_skip` dà `ended` anche per un lavoro ceduto o un repo di un altro account.
16. **O1 nei testi.** Spec `:1681`: `notify.abandoned` conta solo i lavori aperti; tolto il costo «da decidere nella revisione finale». Pagina `:364`: un avviso non mandato resta nel conto finché il suo lavoro è aperto e sparisce alla sua chiusura. Piano principale `:231`: la voce O1 è «deciso e chiuso nella revisione finale», con la scelta e le alternative scartate; chiuse anche le voci (Task 14, N1) `:230` e (Task 12, M2) `:232`, e i minori di testo del Task 15 (M6, M8, M9, M11, N2, N3, N4). Non ho toccato la riga `| **C4b` del piano.
17. **Minore 54.** Pagina `:245`: rimedio per «avvisi Telegram: non sicuri (<motivo>)» (con `symlink` o `mode`: `board telegram remove` e i passi 2-5, che riscrivono i file; con `not_file`, `owner`, `dir`, `dir_mode`: il percorso a mano). `skills/setup/SKILL.md:32` (passo 6): lo stesso rimedio, senza eseguirlo.
18. **Minore 55.** Pagina `:479`: `board notify-wait` tra i comandi che creano e migrano il DB (`notify_loop` usa `db.open_db`); «`board token set` e `board token remove` toccano solo il blocco», e i comandi `board telegram …` non aprono il DB (verificato: `telegram_set`, `telegram_chat`, `telegram_remove`, `telegram_status` non chiamano `open_db` né `_clear_auth_block`).
19. **Minore 56.** Pagina `:497`: a Telegram vanno anche il messaggio di prova di `board telegram chat` e la sua lettura dei messaggi arrivati al bot.
20. **Minore 57.** Pagina `:257`: i nomi dei due file di Telegram scritti per intero (solo nella pagina; nel test l'ago li prende da `boardtoken.TG_BOT.name` e `TG_CHAT.name`, nei comandi e nel commit restano riformulati).
21. **Minore 65.** Pagina `:147`: tolta «una domanda» dall'elenco di ciò che fa tornare la scheda: chiude l'attesa del comando ma ne apre una sua.
22. **Minore 66.** Pagina `:294`: «delle bacheche doppie del repo cancella quella col numero più alto (o quelle, se sono più di due)».
23. **Minore 67.** Pagina `:269`: «dopo l'aggiornamento e con le bacheche accese».
24. **Minore 73.** Pagina `:259`: «creare un bot nuovo, o revocare la chiave, con @BotFather».

Ago dei testi: `tests/test_docs.py:355` `test_boards_page_final_review` (pagina, sezione «Quali comandi toccano lo stato locale», passo 6 della skill, spec: aghi nuovi e frasi vecchie che non devono più esserci). I messaggi d'errore dei test di questo giro non stampano testi interi né valori.

## TDD

- RED: `W/final-fix-1-red.log`. Su una copia `git archive` di HEAD 8623932 con i soli file di test di questo giro: 11 test, 26 fallimenti e 2 errori, ognuno al punto atteso (Q1 `'In corso' != 'Aspetta te'`; N1 `[other_machine] != []` e `KeyError: 'machine'` nei due adattati; F2 `None != 'ended'`; F3 `sent=1` invece di `skipped=1`; O1 `{'abandoned': 1} != {'abandoned': 0}` e il conto 2 invece di 1 in `test_ghqueue`; 25 `'Ada\ud800 …'`; l'ago dei testi con 19 sottocasi rossi; il test di F1 verde, come atteso). Dell'ago dei testi, la parte sulla spec non è arrivata a girare nella copia di HEAD: si ferma prima, sull'asserzione della sezione dei comandi; l'ho vista rossa nel worktree prima di correggere la spec (9 fallimenti: le tre frasi nuove e le cinque vecchie).
- GREEN: `W/final-fix-1-green.log`. Gli stessi 11 test più `test_session_line_notify_failures`, con `PYTHONWARNINGS=error::ResourceWarning` su `python3.11` (12 test, OK) e `python3` (12 test, OK).
- File di test interi lanciati mentre lavoravo (python3, `PYTHONWARNINGS=error::ResourceWarning`): `test_boards`, `test_notifier`, `test_outbound`, `test_board_cli`, `test_docs`, `test_check_session`, `test_ghops`, `test_manifest` (347 test; due fallimenti attesi dagli effetti di N1 e O1 sui test che ho poi adattato) e `test_adopt`, `test_ghqueue`, `test_start`, `test_outbound_canaries`, `test_snapshot`, `test_layers`, `test_wrapper`, `test_telegram`, `test_boardtoken`, `test_ghdrain.NotifierProcessTest`, `HookDoesNotWaitTest`, `ForeignTest` (341 test; un fallimento atteso in `test_ghqueue`, poi adattato: 49 OK).

## Suite

`PYTHONWARNINGS=error::ResourceWarning tests/run` (comando del brief, uscita in `W/suite-final-fix-1.log`; la prima corsa si era interrotta con il riavvio della sessione del controller, questa è la seconda, da capo): python3.11 5144 test in 5026 s, OK (skipped=16); python3 5144 test in 3065 s, OK (skipped=14); `exit 0`; nessun «unclosed» nel log.

## Scostamenti dal brief

- **F3**: il test non sta in `ForeignTest` (`tests/test_ghdrain.py`), che lavora su `DrainCase` senza un lavoro né un'attesa (`notify_skip` darebbe già `ended` per un lavoro assente: il test non sarebbe mai rosso). È in `tests/test_notifier.py` (`NotifierCase`, con lavoro, domanda e notificatore vero sul finto Telegram), dove `ghqueue.set_foreign` simula lo svuotatore che segna il repo.
- **S1**: oltre a `settle` e ai due `wait_for(..., 20)` ho portato a `WAIT_S` anche i cinque `communicate(timeout=20)` della stessa classe: sono attese massime dello stesso tipo, e allargarle non costa niente quando tutto va bene. Le attese a 10 s sull'avvio dei processi e il limite «esce in meno di 10 s» di `test_notifier_exits` (un limite, non un margine) non li ho toccati.
- **Minore 66**: ho aggiunto «(o quelle, se sono più di due)»: `find_project` usa la più bassa anche con tre doppioni.

## Autorevisione

- Tutti i punti del brief (Q1, N1, O1, S1, F1, F2, F3, F4, F6, minori 9, 24, 25, 54, 55, 56, 57, 58, 60, 65, 66, 67, 69, 70, 71, 72, 73) hanno una modifica; F5 non è nel giro (rinviato a C6 dalla ruling).
- Le frasi che ho toccato dicono il vero sul codice dopo il giro: ho riletto `hooks/run:81-101` (letture che arrivano a Python), `ghdrain.notify_loop` (`open_db`, N7 al tetto di vita), `board_cli` (i comandi `telegram` non aprono il DB), `boardtoken.write`/`remove` (cosa riscrivono `set` e `remove`), `ghops.find_project` (numero più basso).
- Strati: `boards` usava già `ghqueue.foreign`; `ghqueue.summary` legge `work_items` (stessa base, solo `SELECT`): `tests.test_layers` verde.
- Nessun nome utente o host nelle righe aggiunte (`/usr/bin/grep -ciF` con `whoami` e `hostname` sul diff: 0); nessun `__pycache__`; la riga `| **C4b` del piano non è toccata; nessun file approvato toccato (`skills/setup/SKILL.md` per il passo 6, come chiede il brief).
- Regole di cautela: nessun `gh` vero, nessuna rete, nessun Telegram vero, nessun comando `board` fuori dai test, nessuna lettura di `~/.config/`; i nomi dei file di Telegram li ho scritti solo con lo strumento di modifica nella pagina.

## Dubbi

- F4 resta un costo (nessuna correzione), come da ruling: va detto all'utente nel rapporto del merge.
- Con O1, un avviso abbandonato di un lavoro aperto resta nel conto finché il lavoro è aperto; `board retry --id N` lo toglie, ma nessun comando mostra l'id di una voce `notify` (minore già noto, non nel giro).
