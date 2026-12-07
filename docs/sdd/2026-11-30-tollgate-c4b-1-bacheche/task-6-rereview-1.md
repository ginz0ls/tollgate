# Task 6 (C4b-1): ri-revisione del giro di correzione 1

Pacchetto: `review-t6-fix1-e78c32f..8036619.diff` (commit `8036619`). Ri-revisore in sola lettura. Nessun test rilanciato: non è rimasto un dubbio preciso dopo la lettura del diff e del codice chiamato (`outbound.check`, `ghqueue.forbidden_now`, `ghqueue.mark_done`, `boardtoken.token_path`, `runner._board_repo_key`). I numeri di riga sono quelli dei file al commit `8036619`.

Evidenza del report: nomina i test di ogni rilievo, mostra il RED sul codice di `9934b49` (3 rossi: D14 `14 != 12`, m4, m7) e dichiara che gli altri tre test nascono verdi (m1, m2 test mancanti; m3 sola efficienza). `task-6-fix-1-green.log`: `Ran 273 tests … OK`. `suite-task-6-fix-1.log`: 4981 test su 3.11 e 3.13, `exit 0`.

### Verdetti sui rilievi

**I1. Una chiave morbida rifiutata si ripropone a ogni minuto.** INDIRIZZATO.
- `boards.py:119-126` (`_fingerprint`): l'impronta è su `{name: payload.get(name) for name in fields}` più la macchina; `boards.py:155-159` (`note`): `fields` sono i `p.field` di `result.problems`, salvati nella voce; `boards.py:143-152` (`remembered`): ricalcola l'impronta sui `fields` della voce. `_submit` passa il payload, non più un'impronta di tutto il payload.
- Il ragionamento regge: `outbound.check` giudica ogni campo dal suo valore e da `Forbidden`, quindi stessi valori nei campi rifiutati e stessa macchina danno lo stesso rifiuto. I nomi dei `field` sono chiavi di primo livello del payload (`project`, `value`, `repo`), come li costruiscono `_card_payload` (`boards.py:306-307`) e `_repo_card`.
- La macchina nell'impronta è un'aggiunta rispetto alla richiesta, motivata e giusta: senza, un rifiuto dovuto a `repo` o `project` non si riproverebbe mai dopo un cambio di nome utente. Sta solo dentro l'hash troncato, in `meta` locale; `board status` continua a stampare solo conto e codici.
- Test: `tests/test_boards.py`, `test_word_in_repo_name_refuses_every_key`, tre giri a 1, 2 e 15 minuti con `Ultima attività` e `Token (migliaia)` cambiati: sempre 12 `sync` `skipped` e 12 chiavi (il giro a 15 minuti passa anche la soglia della `repo_card`). RED mostrato (`14 != 12`). Controllo positivo: `test_submit_card_refused_and_signals` (cambia il campo rifiutato, si riprova) e il già presente `test_rejected_payload_not_resubmitted` (cambia il nome utente, il payload passa e la chiave esce).

**m1. Nessun test per «nessun `git` senza token».** INDIRIZZATO. `tests/test_boards.py`, `test_no_git_without_token`: spia `wraps` su `git.origin_url`, `SessionStart` senza lavoro, conti `[1, 0]`. Senza la variabile il token è assente per costruzione (`boardtoken.py:57-64`, modo di test): il test non arriva al file vero. La variabile tolta torna con `patch.dict`.

**m2. `submit_card` senza test.** INDIRIZZATO. `test_submit_card_refused_and_signals`: due campi (`Status` in coda, `Fase` rifiutata con `("value", "abs_path")`), voce ricordata in `board_refused:`, `progress.signals == 1`, nessun `sync` in più sullo stesso valore, uscita dalla memoria all'accettazione.

**m3. `_answered` letto due volte per lavoro.** INDIRIZZATO. `snapshot.py`: `_answered` → `answered_ids` (pubblica, tre chiamanti interni aggiornati); `boards.py:445-446` la chiama una volta in `refresh` e la passa a `wait_items` (`:461`) e, via `_values` (`:465`, `:268`), a `work_summary`. `test_answered_read_once_per_round`: due lavori con scheda, `call_count == 1`.

**m4. «ultima scritta» conta le voci chiuse `foreign`.** INDIRIZZATO. `ghqueue.py:438-440`: `state = 'done' AND result IS NOT ?` con `_dump(FOREIGN_RESULT)`, la stessa forma che scrive `mark_done` (`ghqueue.py:254`); `IS NOT` tiene anche un `result` nullo. `tests/test_ghqueue.py`, `test_last_done_skips_foreign` (RED mostrato).

**m5. Soglia dei campi morbidi da `updated_at`.** INDIRIZZATO. Docstring di `boards._old` (`boards.py:318-320`).

**m7. Riga dei Project doppi.** INDIRIZZATO. `board_cli.py:254-266`: `_duplicate_lines(doubled)` stampa una riga sola con `max` dei conti, più una riga per repo per le schede in più; in `status` sparisce il filtro per testo. `tests/test_board_cli.py`, `test_status_one_line_for_duplicate_boards` (conti 1 e 3: una riga con 3; RED mostrato).

m6 e m8: nessun cambio richiesto, nessuno fatto.

### Danni nuovi nel diff della correzione

Nessuno Critical o Important.

- **Minor.** `boards.py:119-126`, `:155-159`: un rifiuto il cui `field` non è una chiave di primo livello del payload (`?` per un nome non dichiarato, `payload`, `host` per una chiave annidata, un campo `missing`) ha un'impronta che dipende solo dalla macchina: la chiave non si riprova più finché non cambia la macchina o il lavoro si chiude, anche se il payload cambia. Prima della correzione si riprovava a ogni payload diverso. Oggi non è raggiungibile: i payload del produttore hanno forma fissa con soli nomi dichiarati, e un rifiuto di quel tipo sarebbe un difetto del codice, che lo stesso payload riproposto non guarirebbe. Conta solo dopo un aggiornamento che corregga la forma del payload: la voce vecchia terrebbe ferma la chiave, e nessun comando pulisce `board_refused:` (`board retry` non lo tocca). Rimedio possibile, non urgente: se un `field` rifiutato non è nel payload, usare l'impronta di tutto il payload.
- **Minor (documenti).** Il formato della voce di `board_refused:` è ora `{"fp", "fields", "codes"}`; la decisione 13 dice `{"fp", "codes"}`. Il report lo dichiara: va allineato nei documenti dal controller.

### Osservazioni fuori ambito

- `board_cli.py:263-264`: «1 schede del repo in più» (singolare non gestito). C'era già prima della correzione; il test nuovo lo fissa con `assertIn`.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
