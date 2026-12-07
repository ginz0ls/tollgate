# Task 7 (C4b-1): pagine d'uso delle due bacheche — report

## Cosa ho fatto

- `docs/uso/bacheche.md`
  - `:3`/`:5`: l'introduzione parla delle due bacheche; «Per ora c'è solo la base…» sostituita: con il token tollgate mette già le scritte in coda alla fine degli hook di un repo attivo.
  - `:11`: «Il token serve solo per le bacheche» → «tollgate lo usa solo per le bacheche» (minore del Task 1).
  - Sezione nuova **«Le due bacheche»** (al posto di «Accendere e spegnere: `[board] enabled`»): bacheca principale `tollgate` (bozza per repo, i sei campi con le forme del codice, da dove vengono), bacheca del repo `<repo> · tollgate` (solo lavori medi e grandi, il lavoro sceso a piccolo tiene la scheda, colonne e regole di `boardview.column`, campi di `WORK_FIELDS` con le etichette di `boardview`), titoli riconosciuti (un Project tuo con quel titolo viene usato), vista «Board», riparazione da sé (D-T5: colonne dell'utente dopo le cinque, riscritte com'erano, dopo ogni fallimento di una voce; collegamento), caso raro delle due macchine (decisione 5), «Quando si aggiornano» (fine degli hook, nessuna rete, errori in `board-errors.log`, via subito per `Status`/`Fase`; D13: terminale → primo hook, `board sync` non ricalcola; campi morbidi e soglia di 10 minuti, «fino al prossimo evento»), «Quanto costano» (una scrittura per campo cambiato, `AddItem` una volta, letture una volta per svuotamento, 1 s tra le scritture, circa 25 e una quindicina di scritture la prima volta; D17: 30 valori per scheda), «Quando la scheda resta indietro» (due computer fino a C4b-2, PR chiusa senza merge, merge dal sito e rimedio `/tollgate:sync`, Esc, veto degli effetti, due versioni: decisione 11), «Doppioni» (le due righe di `board status` copiate dal codice, la prima bozza nell'ordine di GitHub, bacheca del repo doppia non segnalata), «Scritte rifiutate dal filtro» (D14: nome del repo che contiene come parola nome utente o macchina, codici `user`/`host`), «Repo di altri account» (decisione 18, riga di `board status`, `board retry`).
  - Sezione nuova **«Accendere e spegnere»**: «La prima volta» (decisione 16: partono da sole, documenti alla prima prova con l'uso, scritture che cambiano l'esistente solo sui due titoli, ordine consigliato), «Spegnere» (decisione 19: `board token remove` immediato e locale; `[board] enabled = false` sul ramo predefinito, non per i lavori già aperti, «aperti prima sono chiusi»; niente interruttore locale per repo), `[board] project_board` (decisione 17).
  - `board status`: le righe delle bacheche, con le parole di `board_cli.status` (rifiutate, altro account, doppioni); `--json` senza quelle righe. `board retry`: riapre anche le voci dei repo di altri, e il messaggio d'errore di `--id` com'è nel codice («non è abbandonata né chiusa per un repo di altri, o non esiste»).
  - `:221` (menzioni nei valori): non più «lo verificherà C4b», ma valori da elenchi chiusi, numeri, ore e `#<n>`, provato da `test_card_values_only_safe_values`.
- `docs/uso/gestionale.md`: l'evento `sync` nomina i tipi `field_value` e `repo_card` e il `reason` `foreign`.
- `docs/uso/comandi.md` (riga della CLI `board …`): le due bacheche, aggiornamento alla fine degli hook o al primo hook dopo un comando dal terminale, i due interruttori e `project_board`.
- `tests/test_docs.py`: `test_boards_page` con le parole del brief e del carry, le righe di `board status`/`board retry` copiate dal codice, i testi vecchi che non devono più esserci, `repo_card`/`foreign` in gestionale e `project_board` in comandi; `test_boards_page_part1_only` (niente `telegram`, `board align`, `notify-wait`, `board notify` senza maiuscole, niente `Macchina`) su tutte e tre le pagine; `test_no_page_promises_project_only` prende anche «solo `project`» e «solo lo scope».

## TDD

RED: `python3 -B -m unittest tests.test_docs` → `FAILED (failures=37)`, tutte su `test_boards_page` (le parole nuove assenti, i testi vecchi presenti). Log: `task-7-red.log`. `test_boards_page_part1_only` e la frase in più di `test_no_page_promises_project_only` erano già verdi (guardie: nessuna pagina li dice oggi, come prevede il carry).

GREEN: `python3 -B -m unittest tests.test_docs` e `python3.11 -B -m unittest tests.test_docs` → `Ran 10 tests … OK`. Log: `task-7-green.log`.

Suite completa: vedi in fondo.

## Scostamenti e scelte

- Il test vecchio-testo cerca «Stampa quattro righe ed esce» (non «Stampa quattro righe»), perché la frase nuova comincia ancora così.
- `test_boards_page_part1_only` controlla anche `comandi.md` e `gestionale.md` e due nomi della parte 2 in più (`notify-wait`, `board notify`): costo zero, il Task 15 lo toglie.
- La riga sulle due versioni (decisione 11) dice anche che una versione più vecchia delle bacheche (C4a) abbandona le voci nuove e che `board retry` le rimette: lo dice la decisione 11.
- I numeri «circa 25» e «una quindicina» di scritture la prima volta li ho contati sul codice (`set_field`/`_heal`/`ensure_columns`/`_create_field`/`AddItem`/`SetField`; `update_repo_card`): sono stime, scritte come tali.
- `Fette` con `project_board = false`: ho scritto che guarda solo ciò che resta sulla bacheca del repo (`_slices` legge la bacheca se c'è), non «`—`» sempre.

## Autorevisione

Ogni frase nuova l'ho controllata sul codice: `boardview` (colonne, etichette, campi), `boards` (soglie, `_has_card`, chiusi, `refresh`), `ghops` (`set_field`, `_heal`, `ensure_columns`, `update_repo_card`, `_slices`, `find_project`), `board_cli` (`status`, `retry`), `runner.py:374-389`, `outbound._names`. Niente avvisi, Telegram, campo macchina o allineamento. Nessun percorso della macchina, nome utente o host nel diff (`/usr/bin/grep -ciF` = 0).

## Dubbi

- «le trovi nella scheda **Projects** del tuo profilo» e «cambia il layout della vista in **Board**» descrivono l'interfaccia di GitHub a parole mie: non verificabili qui.

## Suite completa

`PYTHONWARNINGS=error::ResourceWarning tests/run` → con i due interpreti `Ran 4976 tests … OK` (skipped=16 e 14), `exit 0`, nessun «unclosed». Log: `suite-task-7.log`.

## Commit

`e78c32f tollgate C4b-1: pagine d'uso delle due bacheche` (solo `docs/uso/bacheche.md`, `docs/uso/comandi.md`, `docs/uso/gestionale.md`, `tests/test_docs.py`).

Status: DONE.

## Fix round 1

Partito da HEAD `8036619` (giro 1 del Task 6 sopra il mio commit).

Cambiato:
- **I1** `bacheche.md` («La prima volta»): con un lavoro già aperto la riga non basta (legge la configurazione dalla sua base, i suoi hook aggiornano tutto il repo); chiudi prima quei lavori, o togli il token con `board token remove` finché non sono chiusi. `comandi.md`: «unito sul ramo predefinito di un repo e inviato a GitHub, solo per i lavori che partono dopo».
- **M1** la scheda del repo parte solo dopo un'attività locale e al più ogni 10 minuti: CI rossa o issue chiusa dal sito si vedono alla prossima partenza. **M2** «alla fine degli hook che seguono un'azione (e di quelli che aprono una domanda o fermano un comando con effetti) … con tollgate acceso». **M3** «La coda»: subito, senza i 30 secondi, per una colonna o la `Fase` della scheda del repo. **M4** `board-errors.log` prende anche gli errori del giro delle schede. **M5** nome del repo nei titoli in minuscolo, `Mio-Sito · tollgate` non adottato. **M6** anche `Fase` solo se l'attività non è più vecchia. **M7** le descrizioni delle cinque colonne si riscrivono. **M8** «o tu non approvi». **M9** «se cambi tu la taglia».
- Dal giro del Task 6: `ultima scritta` (e `last_done_at` in `gestionale.md`) non conta le voci chiuse per un repo di altri; i rifiuti si riprovano quando cambia la parte rifiutata o nome utente, macchina, cartella personale (impronta sui soli campi rifiutati). La riga dei Project doppi era già scritta come riga unica.
- **M10** test: `vista «Board»` al posto di `Board`; le righe di `board status` per rifiuti e doppioni ora vengono da `board_cli._rejected_line` e `board_cli._duplicate_lines` (il conto sostituito con `<n>`) e si cercano nella pagina; la riga dei repo di altri resta scritta a mano (sta dentro `status`, senza una funzione sua). Parole nuove: «la riga non basta», «chiudi prima quei lavori», «alla prossima partenza della scheda del repo», «in minuscolo», «riscrive le loro descrizioni», e in comandi «solo per i lavori che partono dopo».

RED: `python3 -B -m unittest tests.test_docs` → `FAILED (failures=6)` (le cinque parole nuove e la frase di comandi). Log `task-7-fix-1-red.log`.
GREEN: `python3 -B -m unittest tests.test_docs` e `python3.11 -B …` → `Ran 10 tests … OK`. Log `task-7-fix-1-green.log`. Nome utente e host nel diff: 0.

Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `Ran 4981 tests … OK` con i due interpreti (skipped=16 e 14), `exit 0`, nessun «unclosed». Log `suite-task-7-fix-1.log`.
Commit: `bb7592f tollgate C4b-1: giro 1 della revisione del Task 7, repo spento con un lavoro già aperto`. Status: DONE.
