# Minori rinviati della parte 2 (dal ledger, nell'ordine)

1. Task 9: minor (deferred): M1 `ghqueue.py:270` un tipo che elenca sé stesso in `HOLD_WHILE_PENDING` (o due che si elencano a vicenda) resta fermo per sempre; il test lo fissa come voluto; oggi la tabella è vuota (C5).
2. Task 9: minor (deferred): M2 `ghdrain.py:340-343` un'eccezione in una funzione di `AFTER_DONE` annulla la chiusura di una scrittura già riuscita, senza test (portato nel Task 10: un test e una funzione che non solleva).
3. Task 9: minor (deferred): M3 `ghdrain.py:340-343` nessuna guardia contro una catena di riaperture di `AFTER_DONE` (portato nel Task 10: un test che nessun tipo riaperto sia chiave di `AFTER_DONE`).
4. Task 9: minor (deferred): M4 `tests/test_ghqueue.py:647-651` il verso «una scheda ferma non trattiene l'avviso» non è asserito (portato nel Task 13, con `next_notify`).
5. Task 9: minor (deferred): M5 `outbound.py:73`, `tests/test_outbound.py:30` `episode` di `assignee` cita la decisione 21 invece della 20.
6. Task 9: minor (deferred): M6 `ghqueue.py:270` `waiting[group][k] > (k == row["kind"])` poco leggibile.
7. Task 9: minor (deferred): M7 `ghqueue.py:524,533` `summary` scrive i canali a mano invece di partire da `outbound.CHANNELS`.
8. Task 10: minor (deferred): M1 `runner.py:228` `_lead_seen` importa `boards` prima di guardare il token: circa 19 ms in più a ogni hook di controllo anche senza bacheche.
9. Task 10: minor (deferred): M2 `tests/test_ghdrain.py:1750` `test_hook_does_not_wait_for_drain` con 28 s di svuotamento sui 40 dell'attesa: il più stretto della suite sotto carico (basta `sleep_s=3`).
10. Task 10: minor (deferred): M3 `boards.py:228-231` una riga `meta` `board_lead_seen:<sessione>` per sessione, mai cancellata.
11. Task 10: minor (deferred): M4 il costo della decisione 21 è di due letture all'inizio di un'attesa (`prepare` e `run`), non una: da correggere nella spec (Task 16).
12. Task 10: minor (deferred): M5 test: `TUID` importato e non usato (`tests/test_boards.py:25`), `post_bash`/`pre_bash` di modulo duplicati, `test_no_abandoned_retry_unassigns` usa `ghqueue.retry` e non `board retry`, `test_no_signal_while_wait_stays` rafforzato dopo la corsa rossa senza un rosso registrato.
13. Task 10: minor (deferred): M6 `wait_signals` dichiara `-> list` e non `list[SubmitResult]`; `refresh` legge `last_event_seq` due volte di fila (`boards.py:555-556`).
14. Task 11: minor (deferred): M1 `boardtoken.py:43` `check_chat` accetta id negativi (gruppi e canali) mentre la decisione 27 lega solo la chat privata (portato nel Task 12: `[0-9]{1,20}`).
15. Task 11: minor (deferred): M2 `boardtoken.py:41` `set` accetta chiavi più corte della forma che la redazione riconosce (`\d{5,}:[A-Za-z0-9_-]{30,}`) (portato nel Task 12: `check_bot_key` rifiuta meno di 5 cifre o meno di 30 caratteri dopo i due punti).
16. Task 11: minor (deferred): M3 `boardtoken.py:223` un messaggio del token è cambiato («il file del token»), contro ciò che dice il report; nessun test né pagina lo cita.
17. Task 11: minor (deferred): M4 `board_cli.py:201-214` `telegram_status` dice «attivi» anche senza il token delle bacheche, senza il quale nessun avviso parte (portato nel Task 13).
18. Task 11: minor (deferred): M5 `board_cli.py:233-239` il percorso d'errore di `telegram_remove` non ha test (portato nel Task 12).
19. Task 11: minor (deferred): M6 asserzioni che fallendo stamperebbero un valore finto (`tests/test_boardtoken.py:485`, `:490`; `tests/test_ghcli.py:406`; `tests/test_outbound.py:253`).
20. Task 11: minor (deferred): M7 `tests/test_board_cli.py:735` `CliWiringTest.run_main` chiamato su un'istanza di un'altra classe.
21. Task 11: minor (deferred): M8 `token_file.py:34` una parola Bash `if=<nome relativo del file della chiave>` non è negata (`_SPLIT` non divide su `=`): limite ereditato dal token, da scrivere tra i limiti.
22. Task 10: minor (deferred): M7 `ghops.py:324` il docstring di `_repo_card` dice ancora «una volta per svuotamento» (ora due letture dopo una scrittura degli assegnati).
23. Task 10: minor (deferred): M8 l'aiuto `waiting` è duplicato in `tests/test_boards.py:215-223` e `tests/test_ghdrain.py:1337-1344`.
24. Task 12: minor (deferred): M1 `tests/test_board_cli.py:786` un U+202E letterale nel sorgente (scriverlo con l'escape).
25. Task 12: minor (deferred): M2 `board_cli.py:212` `_shown` non toglie i surrogati (`Cs`): un `getUpdates` con `\ud800` fa finire `board telegram chat` con un traceback.
26. Task 12: minor (deferred): M3 `telegram.py:218` `json.dumps(..., ensure_ascii=False).encode` può sollevare `UnicodeEncodeError` fuori dal contratto `TelegramError` (portato nel Task 13, che manda testo composto).
27. Task 12: minor (deferred): M4 asserzioni che fallendo stampano l'URL con la chiave finta (`tests/test_telegram.py:156`, `tests/test_board_cli.py:898`).
28. Task 12: minor (deferred): M5 `board_cli.py:233` gli errori di `getUpdates` escono senza rimedio (409: bot usato da un altro programma; 401/404: `board telegram set`).
29. Task 12: minor (deferred): M6 `board_cli.py:231` `getUpdates` dà al più 100 aggiornamenti, i più vecchi: limite da scrivere nella pagina.
30. Task 12: minor (deferred): M7 `tests/test_telegram.py:316` nessun caso prova che fuori dal modo di test la variabile del finto è ignorata.
31. Task 12: minor (deferred): M8 `telegram.py:13` il docstring dice che `ghdrain` importa il modulo, vero solo dal Task 13.
32. Task 13: minor (deferred): M1 `ghdrain.py:705` N7 riprende il lucchetto con una prova sola (N2 ne fa 5): con il lucchetto tenuto per un istante l'avviso aspetta un altro hook.
33. Task 13: minor (deferred): M2 `board_cli.py:389` `notify_wait_cmd` registra con `()` senza i segreti (la chat non sarebbe redatta).
34. Task 13: minor (deferred): M5 `tests/test_ghdrain.py:2089` l'asserzione «a metà di `delay` il registro è vuoto» è condizionata.
35. Task 13: minor (deferred): M6 `telegram.py:303`, `ghdrain.py:619` nessuna scadenza complessiva dell'invio: una risposta a gocce tiene il notificatore e il suo lucchetto.
36. Task 13: minor (deferred): M7 `ghdrain.py:412` lo svuotatore con `rev=item.rev` non ha un test suo (solo `test_mark_failed_rev`).
37. Task 13: minor (deferred): M8 `ghdrain.py:736` `_lock_free` apre in sola lettura per un `LOCK_EX` (su NFS K1 non avvierebbe mai).
38. Task 13: minor (deferred): M9 ordine TDD: i test lanciati la prima volta dopo il codice, RED riprodotto su una copia della base, nessun RED per i sette test con processi veri.
39. Task 13: minor (deferred): M10 `ghdrain.py:722` un timbro nel futuro (orologio tornato indietro) senza uscita tiene fermo K1.
40. Task 13: minor (deferred): N1 `ghdrain.py:536`, `:575-576` un avviso in più per ogni riavvio del notificatore (via K1, a un hook) finché la scrittura del DB resta guasta, fino a `stale` (30 minuti): costo più largo della decisione 29, da scrivere nella spec e nel rapporto.
41. Task 13: minor (deferred): N2 `ghdrain.py:573-576`, `:736-737` un guasto breve del DB a cavallo della scadenza fa uscire il notificatore con `errors` e perdere l'avviso se l'utente è via (stessa forma del costo accettato nella decisione 23).
42. Task 13: minor (deferred): N3 `tests/test_notifier.py:285` un `assertIn(..., self.errors_log())` rimasto: da verificare se il registro di quel test contiene la chiave finta.
43. Task 14: minor (deferred): M1 `start.py:79` `claim_board` prende solo quattro tipi d'errore: un'eccezione inattesa di `boards.claim` interrompe `start`/`adopt` dopo che il lavoro è creato.
44. Task 14: minor (deferred): M2 `board_cli.py:464-480` `held` conta ogni `align` rimasto `pending`, anche fallito di suo; il messaggio dice sempre «una scrittura della scheda è ferma».
45. Task 14: minor (deferred): M3 `board_cli.py:473` «(1 lavori)»; senza lavori aperti `board align` non dice niente.
46. Task 14: minor (deferred): M4 `board_cli.py:604-606` le righe «da guardare» di `board status` non dicono il rimedio (`board align`); `issue_closed` resta in `board_reported` fino al prossimo allineamento.
47. Task 14: minor (deferred): M5 `ghops.py:805` `BoardItems` riletto intero per ogni lavoro in `board align`: costo da scrivere nella spec.
48. Task 14: minor (deferred): M6 `boards.py:588-589` `apply_align` per un lavoro chiuso nel frattempo lascia la voce in `board_reported` per sempre e può dare una `status_moved` falsa.
49. Task 14: minor (deferred): M7 `boards.py:483-486` `_forget_work` apre due transazioni di scrittura per ogni lavoro chiuso del giro anche senza niente da togliere.
50. Task 14: minor (deferred): M8 test: `tests/test_boards.py:1403` `assertNotIn("macchina", first)` non può fallire; `tests/test_board_cli.py:953` `self.case = self` residuo; `test_readopt_with_existing_align_row` usa `claim`, non `adopt`.
51. Task 14: minor (deferred): M9 `boards.py:552` `claim` con le bacheche spente non toglie il lavoro dai ceduti (si chiude con I1).
52. Task 15: minor (deferred): M2 `tests/test_docs.py:309-321` confronto col sorgente più debole di un'esecuzione, con due righe controllate solo a metà.
53. Task 15: minor (deferred): M3 `tests/test_docs.py:245-246`, `:253-254` codici delle differenze come letterali, non presi da `boardview.DIFFERENCE_CODES` e `FIXED_DIFFERENCES`.
54. Task 15: minor (deferred): M6 `bacheche.md:240`, `skills/setup/SKILL.md:28` per «avvisi Telegram: non sicuri (<motivo>)» manca il rimedio.
55. Task 15: minor (deferred): M8 `bacheche.md:470` la frase su `set` e `remove` si legge anche per Telegram; manca `board notify-wait` tra i comandi che aprono il DB.
56. Task 15: minor (deferred): M9 `bacheche.md:488` «va solo il testo dell'avviso» lascia fuori il messaggio di prova e la lettura di `board telegram chat`.
57. Task 15: minor (deferred): M11 i nomi dei due file di Telegram non scritti nella pagina, mentre quello del token sì.
58. Task 15: minor (deferred): O1 (osservazione sul codice) un avviso `notify` `abandoned` di un lavoro chiuso resta nel conto di `ghqueue.summary` per sempre: la riga «1 avviso Telegram non mandato … board telegram status» torna a ogni avvio e l'utente non ha un modo per toglierla (`ghqueue.py:542-548`); da decidere nella revisione finale.
59. Task 15: minor (deferred): O2 `board_cli.py:468` «per 1 lavori».
60. Task 14: minor (deferred): N1 `ghops.py:816` con `boards.py:547-548` un lavoro non rivendicato con `Macchina` uguale all'id di questa macchina cede a se stesso (lavoro nuovo sulla stessa issue di uno chiuso, avviato con le bacheche spente, o DB ripristinato): niente scheda né avvisi finché non si rilancia `start`/`adopt`; correzione di poche righe (id di questa macchina sempre nel payload di `align` per il confronto) — da decidere nella revisione finale.
61. Task 14: minor (deferred): N2 `boards.py:611-614` una `status_moved` vera scartata senza traccia quando insieme la colonna è spostata a mano, quella locale cambia dopo la richiesta e la `field_value` nuova non arriva.
62. Task 14: minor (deferred): N3 `boards.py:483-500` la lettera della decisione 26 («`refresh` toglie la voce di un lavoro che si chiude») non vale per i ceduti: resta `["other_machine"]` per sempre (portato nel Task 16).
63. Task 14: minor (deferred): N4 `ghops.py:785` riga di 162 caratteri nella docstring.
64. Task 15: minor (deferred): N1 `tests/test_docs.py:248-249` due aghi del giro («con le bacheche spente», «repo di un altro account») passano anche senza la correzione.
65. Task 15: minor (deferred): N2 `bacheche.md:147` «una domanda» tra ciò che fa tornare la scheda: una domanda chiude l'attesa del veto ma ne apre una sua (la scheda resta in `Aspetta te`).
66. Task 15: minor (deferred): N3 `bacheche.md:291` «cancella a mano … la bacheca del repo in più (tollgate usa quella col numero più basso)» lascia da dedurre quale cancellare: un'azione irreversibile va detta dritta («cancella quella col numero più alto»).
67. Task 15: minor (deferred): N4 `bacheche.md:266` per il lavoro avviato con le bacheche spente la condizione giusta è «con le bacheche accese», non «dopo l'aggiornamento».
68. Task 16: minor (deferred): P1 il minore 32 della parte 1 resta nel piano di C4b (`docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md:172`, decisione 13: `{"fp": …, "codes": [...]}`), fuori dai file del Task 16; spec e docstring sono già giusti.
69. Task 16: minor (deferred): Q1 (osservazione sul codice) un `UserPromptSubmit` con `<task-notification>` — un subagente in background che finisce — arriva a Python senza `agent_id` e chiude un'attesa che aspetta ancora il sì dell'utente: va contro lo spirito di D1; da decidere nella revisione finale se costo da scrivere o da correggere.
70. Task 16: minor (deferred): S1 `tests/test_ghdrain.py:2070` `settle(seconds=20)` dei test con processi veri del notificatore troppo stretto sotto carico (fallito una volta su 3.13 con la corsa 2,3 volte più lenta): margine da allargare.
71. Task 16: minor (deferred): R1 spec `:1698` «lo avvia solo K1»: lo avvia anche il notificatore stesso al tetto di vita (N7, `ghdrain.py:735-737`).
72. Task 16: minor (deferred): R2 spec `:294` e `:1689` «mai … le letture»: un `Read` o `Grep` del coordinatore che nomina la cartella o i file del token arriva a Python (`hooks/run:96-97`) e chiude l'attesa.
73. Task 16: minor (deferred): R3 `docs/uso/bacheche.md:256` dice ancora solo «revocarla con @BotFather», mentre `:218` e la spec `:122` dicono prima «un bot nuovo».
