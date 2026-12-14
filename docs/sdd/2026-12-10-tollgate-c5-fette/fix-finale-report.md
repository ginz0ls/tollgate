# Ondata di correzioni della revisione finale di C5

Implementatore: opus. Base: `ec12c52` (ramo `c5-fette`). F3 non toccato (va a C6). Le righe del triage con esito `nessuna azione` o `rinviato` non sono state toccate.

Log: rosso in `fix-finale-red.log`, verde in `fix-finale-green.log` (828 test dei moduli toccati e vicini, `OK` con `python3.11` e con `python3`, `PYTHONWARNINGS=error::ResourceWarning`), suite in `suite-task-finale.log`.

## Tabella

| Rilievo | Correzione | file:riga | Test |
|---|---|---|---|
| Riga 2 | La nota dice il tipo dell'eccezione: `bacheca non aggiornata: KeyError: 'scheda'` | `bin/tollgate_flow/start.py:84` | `test_start.StartBoardTest.test_claim_board_unexpected_error_is_a_note` (rosso prima) |
| Riga 4 | `s`, `sii`, `yes` negli elenchi dei rifiuti di `token remove`, `telegram remove`, `telegram chat` (solo test) | `tests/test_board_cli.py:256`, `:747`, `:866` | gli stessi tre test (verdi: il codice era già giusto) |
| Riga 6 | `_H2` = `^## (.+)$` più `rstrip()` del nome della sezione | `bin/tollgate_analysis/specdoc.py:12`, `:33` | `test_specdoc.SliceEntriesTest.test_long_line_with_many_parentheses_is_fast`: titolo `##` con 30.000 spazi in mezzo, e `## Fette previste` con 30.000 spazi in fondo che vale ancora (rosso prima: 10,4 s) |
| Riga 11 | Solo test: la difesa `max(n, 1)` di `close_parent` | `tests/test_ghops.py` (`test_close_parent_zero_n_needs_one_slice`) | prova di mutazione nel log rosso: senza `max(n, 1)` il test fallisce (la madre si chiude con 0 fette) |
| Riga 12 | Solo test: due payload `parent_close` malformati (senza `n`, senza `issue`) in `test_malformed_payloads_are_rejected` | `tests/test_ghops.py:764-765` | `FixRound1Test.test_malformed_payloads_are_rejected` |
| Riga 16 | `record_plan_from_github` rifiuta `n > MAX_SLICES` con `ValueError` | `bin/tollgate_core/slicing.py:580` | `test_slicing.CardsAndInfoTest.test_record_plan_from_github` (rosso prima: `ValueError not raised`; anche `n = MAX_SLICES` accettato) |
| Riga 17 | Docstring di `pending_cards`: con un piano guasto le schede trovate non si danno finché il guasto resta; le fette con un lavoro locale si segnano lo stesso. Comportamento invariato | `bin/tollgate_core/slicing.py:515-520` | nessuno (solo parole) |
| Riga 22 | Asserzioni del testo dei due rami `not_mother` | `tests/test_l2acts.py` (`test_approve_message_has_no_titles_outside_fence`) | verde (il codice era giusto) |
| Riga 23 | Il caso «spento» toglie il token dall'ambiente nel sotto-test e asserisce coda vuota, nessun piano, nessuna riga «sotto-issue» | `tests/test_l2acts.py` (stesso test) | rosso prima (il caso non era spento: 3 voci `issue` in coda), poi verde |
| Riga 26 | Con il bersaglio `fallback` senza `k` (piano o `slice_of:` illeggibile) l'avviso è «dati delle fette illeggibili nello stato locale: la PR chiude l'issue #N», senza la fetta 1 | `bin/tollgate_flow/openpr.py:282-287` | `test_openpr.SlicePrTest.test_open_pr_unreadable_slice_of_does_not_name_slice_one` (nuovo) e `test_open_pr_advance_error_is_a_warning` (ora con l'avviso nuovo); rossi prima |
| Riga 27 | Solo test: gate vecchio su `origin/main` nel test della fetta k > 1 e in un ripiego, e niente avviso `init --update` | `tests/test_openpr.py` (`old_gate`, `test_open_pr_later_slice_names_its_mother`, `test_open_pr_falls_back_when_queue_off_now`) | prova di mutazione nel log rosso: senza `and target.k == 1` il test della fetta k > 1 fallisce |
| Riga 32 | Solo test (M4): sotto-caso «fetta k > 1, madre diversa» (`slice` = issue del ramo, `parent` 3, k 2); nessuna lettura della madre né dell'issue 3 | `tests/test_gate_github.py` (`test_verdict_reads_parent_only_for_slice_pr`) | verde |
| Riga 36 | In `adopt._slices` un `GitError`/`OSError` di `git.text_at` della spec non toglie la madre a una fetta riconosciuta: testo `None`, dipendenze la sola fetta 1, avviso con soli numeri | `bin/tollgate_flow/adopt.py:445-452` | `test_adopt.AdoptSliceTest.test_adopt_github_error_without_foreign_approval_records_nothing` (rovesciato: ora `slice_of:` con la madre 3, `deps` [1], l'avviso, e nessun «fette non riconosciute»); rosso prima |
| Riga 38 | Docstring di `_slices` ristretto: solo numeri negli avvisi del riconoscimento; quello di un errore porta il testo dell'eccezione | `bin/tollgate_flow/adopt.py:424-427` | nessuno (solo parole) |
| Riga 41 | `db.load_json` prende `(ValueError, RecursionError)` | `bin/tollgate_core/db.py:46` | `test_slicing.PrTargetTest.test_deeply_nested_meta_is_unreadable` (nuovo: `pr_target`, `slice_info`, `first_issue` non sollevano con `slice_plan:` e `slice_of:` annidati a 200.000 livelli; `advance`, `pending_cards`, `mark_cards`, `record_slice_of` danno `DbError` con la chiave) e `test_snapshot.SliceSnapshotTest.test_snapshot_bad_slice_meta_does_not_break` (caso nuovo: `snapshot.build`, `work_summary`, `boards._values`); rossi prima con `RecursionError` |
| Riga 44 | `limiti.md`: «se è l'ultima a essere unita» sulla fetta avviata senza `--spec` | `docs/uso/limiti.md:134` | nessuno (solo parole) |
| Riga 45 | Spec: «il campo lo legge con `evaluate.declared_slice`» | spec nucleo `:2344` | nessuno (solo parole) |
| F1 | `advance` decodifica la riga solo per saltare i piani `complete`, poi `_advance_plan` rilegge il piano dentro `with tx(conn)` e calcola su quello; `_close_parent` rilegge la chiave sotto il lucchetto e ricontrolla `close_sent` e la fetta; `pending_cards` segna le `owned` con `mark_cards` (un suo `DbError` non ferma gli altri piani) | `bin/tollgate_core/slicing.py:351-420`, `:438-471`, `:538-543` | `test_advance_does_not_overwrite_concurrent_reapproval` (quello chiesto: n resta 4, quattro `sub_issue`), più `test_parent_close_rereads_the_key_under_the_lock` e `test_pending_cards_keeps_concurrent_marks`; tutti e tre rossi prima |
| F2 | `recognize`: con le sorelle lette, `n` = massimo fra la riga di M e quelle delle sorelle | `bin/tollgate_flow/slicegh.py:86-88` (docstring `:25-33`) | `test_start.StartSpecTest.test_start_spec_records_max_n_of_siblings` e `test_adopt.AdoptSliceTest.test_adopt_records_max_n_of_siblings` (sorelle 1/3, 2/3, io 3/3, una 4/5: n = 5); rossi prima |
| F4 | Spec 6.4: «Con la fetta 1 `ready` e la versione del gate…»; nella stessa frase l'avviso nuovo della riga 26 | spec nucleo `:776` | il test della riga 27 |
| F5 | `limiti.md`: voce nuova nell'elenco della madre, per il lavoro madre adottato prima che le sotto-issue esistano; spec 1.2: la stessa frase nella voce «La madre di un lavoro a fette può restare aperta», con il rinvio a C6 | `docs/uso/limiti.md:137`, spec nucleo `:125` | nessuno (solo parole) |
| Dubbio 1 (ruling del controller) | Il limite residuo di F2 scritto: una fetta vecchia avviata o adottata prima che una sotto-issue con l'n nuovo sia collegata tiene l'n vecchio, e la madre può chiudersi presto; rinvio a C6. Commit separato `ad90149` | `docs/uso/limiti.md:138`, spec nucleo `:125` | nessuno (solo parole); `tests.test_docs`, `tests.test_cli`, `tests.test_eval_kit` (quelli che aprono `limiti.md` o la spec): 112 test OK con `python3.11` e `python3`, log in `fix-finale-docs.log` |

In più, per la riga 26: `docs/uso/bacheche.md:216` dice l'avviso nuovo accanto a quello del ripiego.

## Suite

`suite-task-finale.log`, una corsa sull'albero poi committato in `f292bd0`, `PYTHONWARNINGS=error::ResourceWarning tests/run`:

- python3.11 (3.11.16): `Ran 5333 tests in 2486.973s`, `OK (skipped=16)`;
- python3 (3.13.5): `Ran 5333 tests in 2444.441s`, `OK (skipped=14)`;
- `exit 0`. Nessun «unclosed», `ResourceWarning` o traceback nel log.

Commit: `f292bd0 tollgate C5: correzioni della revisione finale` (uno solo, codice e documenti).

## File cambiati

Codice: `bin/tollgate_core/slicing.py`, `bin/tollgate_core/db.py`, `bin/tollgate_analysis/specdoc.py`, `bin/tollgate_flow/slicegh.py`, `bin/tollgate_flow/start.py`, `bin/tollgate_flow/adopt.py`, `bin/tollgate_flow/openpr.py`.
Test: `tests/test_slicing.py`, `tests/test_specdoc.py`, `tests/test_snapshot.py`, `tests/test_start.py`, `tests/test_adopt.py`, `tests/test_board_cli.py`, `tests/test_ghops.py`, `tests/test_l2acts.py`, `tests/test_openpr.py`, `tests/test_gate_github.py`.
Documenti: `docs/uso/limiti.md`, `docs/uso/bacheche.md`, `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`.

## Scostamenti

- **F1, oltre al test chiesto**: due test in più, uno per `_close_parent` (la riga letta prima di una riapprovazione non riscrive il piano né manda l'n vecchio) e uno per `pending_cards` (un `mark_cards` arrivato tra lettura e scrittura non si perde). `_advance_plan` è il corpo di prima spostato in una funzione, con la lettura dentro la transazione.
- **Riga 36, un avviso**: il motivo dice solo «passare `None` a `spec_deps`». `adopt` ignorava il motivo di `spec_deps`; per non far sparire in silenzio l'errore di `git show` (prima era l'avviso «fette non riconosciute») ho aggiunto un avviso con soli numeri: «la spec non si legge per le dipendenze: per la fetta k vale la sola fetta 1». Gli altri motivi di `spec_deps` restano ignorati come prima.
- **Riga 26, il testo dell'avviso**: è quello proposto dalla revisione del Task 8 («dati delle fette illeggibili…»), con «nello stato locale». Vale anche per il piano illeggibile del lavoro madre (anche lì il bersaglio non ha `k`), quindi `test_open_pr_advance_error_is_a_warning` ora attende l'avviso nuovo.
- **Riga 6**: il nome di una sezione fatto di soli spazi (`##` seguito da spazi) prima dava `" "`, ora `""`; nessuna sezione vera ha quel nome.

## Dubbi

1. **F2 copre solo le sorelle già su GitHub** (risolto per ruling del controller: scritto in `limiti.md` e nella spec 1.2, vedi la riga «Dubbio 1» della tabella). Se la fetta vecchia parte (o è adottata) quando nessuna sotto-issue con l'n nuovo esiste ancora (tutte in coda o ferme), `slice_of.n` resta l'n vecchio; se al suo merge le fette nuove non sono ancora state create, `close_parent` trova n fette tutte chiuse e chiude la madre. È lo stesso caso stretto di F2, ridotto. Non l'ho scritto in `limiti.md` perché non era nel triage: da decidere se aggiungerlo (o rimandarlo a C6 insieme alla ricostruzione del piano).
2. **`pending_cards` con un piano guasto**: il docstring ora dice il vero, il comportamento resta (riga 18, rinviata a C6).
