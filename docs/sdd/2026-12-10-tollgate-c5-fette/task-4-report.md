# Task 4: report dell'implementatore

Commit `cbe2bd0` «tollgate C5: chiusura della madre, controllo dell'account sulle issue, errors solo da GraphQL», sul ramo `c5-fette`, dopo `cc657e2`.

## Cosa ho fatto

- `outbound.KINDS["parent_close"]`: campi `issue`, `child`, `n`, tutti `int` e tutti obbligatori. Chiave `("issue", "child")`, `keep`, canale `github`.
- `ghqueries.REST["issue_close"] = ("PATCH", _REPO + "/issues/{number}")`. Il client è `agent`, preso dalla regola che vale per tutte le REST tranne `rate_limit`. Ho tolto la riga `issue_close` da `PROBE_REST` (`spikes/c4/queries.py`): ora il nome arriva a `C4_REST` e `C4_CLIENT` dal prodotto, con lo stesso percorso e lo stesso client. Sonda, guardia e `tests/test_c4_probe.py` non li ho toccati.
- `ghops.close_parent(cl, repo, parent, child, n) -> {"closed", "reason", "found", "open"}`:
  - legge la madre con `issue_get` ogni volta, senza cache. Se è chiusa rende `already`, non legge altro e i conteggi sono a zero;
  - legge tutte le pagine di `sub_issues_list` (`_rest_pages`). Una fetta di tollgate è una sotto-issue che ha nel corpo il prefisso `<!-- tollgate:issue:` (`_ISSUE_MARK`) e per autore `viewer(cl, "agent").login`;
  - i controlli vanno in quest'ordine: `child` assente dalla lista dà `not_child`; `child` aperta dà `CallFailed("transient", "agent", status=<stato della pagina che la elenca>)`, con uno stato mai nullo; poi il conteggio;
  - se le fette trovate sono almeno `max(n, 1)` e tutte chiuse, manda un `PATCH` `issue_close` con `{"state": "closed", "state_reason": "completed"}` e rende `closed`; altrimenti rende `incomplete`, senza scrivere.
- `ghops.OPS["parent_close"] = Op(_run_parent_close, "agent", "read_first")`.
- D4:
  - `_own_repo(cl, t)` va dopo `_args` in `_run_issue`, `_run_sub_issue`, `_run_blocked_by` e `_run_parent_close`;
  - `_run_field_value` non cambia. In `set_field` il controllo dell'account ora scatta su `ours` oppure su `repo` non nullo con `target == "issue"` e `project_title == boardview.MAIN_TITLE`. Resta dopo i controlli che non chiamano GitHub. La riparazione da sé resta solo su `ours`.
- D3: `ghcli.call` prende `errors` solo quando `argv[-1] == "graphql"`. In una REST, `Reply.errors` è `[]` e la chiave non conta come errore in `classify`. L'ho scritto nel docstring di `call`.
- Docstring e commenti:
  - `ghops.align`, docstring e commento: `machine` c'è sempre (`request_align` manda sempre l'id della macchina); una `Macchina` vuota è un lavoro che nessuno ha rivendicato e non è una differenza;
  - `_repo_card`: «una volta per giro di cache del client»;
  - il docstring del modulo `ghops`: `read_first` e `ForeignRepo` valgono anche per le issue di C5;
  - il commento di `ghqueue.HOLD_WHILE_PENDING`: C5 non aggiunge voci (decisione 9) e un tipo non si elenca da sé. Il valore non cambia.

## Test, con l'evidenza RED e GREEN

Test nuovi:
- `tests/test_outbound.py`: `ParentCloseKindTest.test_parent_close_kind`. Le tabelle `UPSERT`, `KEY_FIELDS`, `FIELDS` e `GOOD` hanno `parent_close`.
- `tests/test_ghops.py`:
  - `ParentCloseTest`: `test_close_parent_waits_for_all_n`, `test_close_parent_closes_when_all_closed`, `test_close_parent_child_still_open_is_transient`, `test_close_parent_ignores_foreign_and_unmarked`, `test_close_parent_already_closed_noop`, `test_close_parent_child_not_listed`. In più, `test_close_parent_reads_the_mother_every_time` e `test_close_parent_reads_all_pages` (101 fette, due pagine);
  - `SliceForeignRepoTest.test_slice_ops_refuse_foreign_repo`: `issue`, `sub_issue`, `blocked_by`, `parent_close` e `field_value` sulla bacheca del repo e su quella principale, con un proprietario diverso. Danno `ForeignRepo` con stato nullo e l'unica chiamata è `Viewer`. Un Project qualunque passa e scrive `SetField`;
  - `TABLE` ha `parent_close`. In `_all_payloads` c'è `parent_close` per ultima e `TableTest.run_all` scrive la 8 chiusa e di tollgate, così `issue_close` passa da `test_ops_use_declared_client` e `test_ops_use_only_ghqueries`.
- `tests/test_ghcli.py`: `CallTest.test_rest_errors_key_is_not_a_failure`. Copre REST GET 200, PATCH 201 e `call` con `errors` nel corpo, che non danno errore; GraphQL 200 con `errors` resta `transient`.
- `tests/test_ghqueue.py`: `HoldGuardTest.test_hold_while_pending_no_kind_lists_itself`, con la funzione `_hold_problems()` al livello del modulo. Il test verifica che `HOLD_WHILE_PENDING == {"align": ("field_value",)}`. Poi aggiunge un tipo di prova che si elenca, con `hold`, che lo toglie in `addCleanup`, e la guardia lo trova.
- `tests/test_outbound_canaries.py`:
  - `CLEAN["parent_close"] = {"issue": 4, "child": 2, "n": 2}`;
  - in `test_canaries_never_reach_github` la madre 4 è chiusa e sta solo in `open_issues`. La voce finisce `done` con il risultato `{"closed": False, "reason": "already", "found": 0, "open": 0}`, verificato con `ghqueue.result`;
  - `close_parent` è in `GHOPS_WRITES`.

RED, prima del codice: `python3 -B -m unittest tests.test_ghops tests.test_ghcli tests.test_ghqueue tests.test_outbound`. Il log intero è in `task-4-red.log`, in questa cartella.
```
Ran 212 tests in 100.144s
FAILED (failures=6, errors=15)
13 KeyError: 'parent_close'
 1 ValueError: tipo di voce sconosciuto: parent_close
 3 AssertionError: ForeignRepo not raised            (issue, sub_issue, blocked_by)
 1 FAIL test_rest_errors_key_is_not_a_failure         (errors REST = [{'type': 'X', ...}], 'transient')
 1 FAIL test_kinds_match_ops / test_ops_cover_table   (parent_close mancante)
 ERROR test_slice_ops_refuse_foreign_repo (field_value, project='tollgate')   (bacheca principale non controllata)
```
`test_hold_while_pending_no_kind_lists_itself` è verde già prima: è una guardia sul valore che c'è già.

GREEN, dopo il codice:
- `python3 -B -m unittest tests.test_ghops tests.test_ghcli tests.test_ghqueue tests.test_outbound` dà `Ran 212 tests in 99.173s` e `OK`.
- `python3 -B -m unittest tests.test_outbound_canaries tests.test_c4_probe tests.test_p4_ghguard` dà `Ran 146 tests in 96.377s` e `OK`.
- `python3 -B -m unittest tests.test_ghdrain tests.test_fakegh tests.test_layers` dà `Ran 134 tests in 163.130s` e `OK`.

## Suite

`cd "<worktree>" && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > "<W>/suite-task-4.log" 2>&1`, lanciata con `run_in_background`:
```
== Python 3.11.16
Ran 5181 tests in 2591.762s
OK (skipped=16)
== Python 3.13.5
Ran 5181 tests in 6197.278s
OK (skipped=14)
exit 0
```
Nel log non c'è nessun «unclosed» (`grep -c unclosed` dà 0).

## File cambiati

- `bin/tollgate_analysis/outbound.py`: il tipo `parent_close` e il commento di `align` su `machine`.
- `bin/tollgate_core/ghqueries.py`: `issue_close`.
- `bin/tollgate_core/ghops.py`: `_ISSUE_MARK`, `close_parent`, `_run_parent_close`, `OPS`, `_own_repo` nelle tre operazioni, la condizione di `set_field` e i docstring.
- `bin/tollgate_core/ghcli.py`: `errors` solo da GraphQL, e il docstring di `call`.
- `bin/tollgate_core/ghqueue.py`: solo il commento di `HOLD_WHILE_PENDING`.
- `spikes/c4/queries.py`: tolta la riga `issue_close` di `PROBE_REST`.
- `tests/test_outbound.py`, `tests/test_ghops.py`, `tests/test_ghcli.py`, `tests/test_ghqueue.py`, `tests/test_outbound_canaries.py`.

## Scostamenti

1. **`close_parent` chiude solo con almeno una fetta di tollgate** (`found >= max(n, 1)`). Il piano dice «almeno n». Con `n` = 0 (`outbound` lo accetta: è un `int` non negativo) e nessuna fetta di tollgate, la madre si chiuderebbe con la sola `child` chiusa e senza marcatore. Il produttore manda sempre `n` ≥ 2, quindi oggi non cambia niente: è una difesa in più, e la dico qui perché è una scelta mia.
2. **`already` non legge le sotto-issue e rende i conteggi a zero.** L'interfaccia mette «madre chiusa» come primo controllo e non dice cosa valgono i conteggi in quel caso. Ho scelto di non fare la lettura in più.
3. **`found` e `open` anche con `not_child`**: la lista è già letta, quindi li riporto.
4. **Il commento di `align` in `outbound.py`** diceva ancora «`machine` solo per un lavoro rivendicato da questa macchina». È lo stesso fatto superato del docstring di `ghops.align` (spec rev 40: `request_align` manda sempre `machine`), quindi ho corretto anche quello. Il file era già fra quelli del task.
5. **Test in più rispetto al brief**: `test_close_parent_reads_the_mother_every_time` e `test_close_parent_reads_all_pages`, sui due punti dello Step 3 (lettura senza cache, tutte le pagine). In `test_slice_ops_refuse_foreign_repo` ho provato anche `issue`. Seguendo D4, `field_value` è provato sulle due bacheche di tollgate e non nel runner.

## Autorevisione

- Brief e carry:
  - le firme sono quelle del brief;
  - l'ordine dei controlli è quello del brief;
  - lo stato del `transient` non è mai nullo, perché viene dalla pagina che elenca la `child`;
  - D4: `_own_repo` dopo `_args`; `_run_field_value` invariato; `test_foreign_repo_rejected`, `test_malformed_payloads_are_rejected` e `test_refusals_without_a_call_have_no_status` sono verdi senza modifiche;
  - D3 fatto;
  - `issue_close` è uguale a quello della sonda e `test_c4_probe` e `test_p4_ghguard` sono verdi;
  - `HOLD_WHILE_PENDING` è invariato.
- Sicurezza:
  - il repo di un altro account si ferma dopo il solo `Viewer`;
  - una sotto-issue senza marcatore o di un altro autore non conta e non trattiene la madre;
  - la `child` ancora aperta dà un guasto da riprovare, non `incomplete`;
  - il risultato porta solo numeri e codici, mai un testo di GitHub.
- Strati: `ghops` resta senza DB e `ghqueries` senza import (`test_layers` verde).
- Nei test e nei log non ci sono token né nomi veri: solo `prova`, `altro`, `PROVA-123`.
- Righe sotto i 120 caratteri, controllate sul diff.

## Dubbi

1. **Cosmetico**: nel docstring del modulo `ghops` la riga «di chiuderla (C5). Ogni operazione comincia dal» resta corta, perché non ho ridistribuito il paragrafo. L'ho visto dopo aver lanciato la suite, e per una sola riga di docstring non ho rifatto una corsa di quasi due ore. Si sistema nel prossimo giro con un commit qualunque.
2. **Il login dell'autore si confronta in modo esatto** (`_login(row, "user") == login`), come `create_issue` e `comment`. `_own_repo` invece confronta senza maiuscole. GitHub dà il login sempre con la stessa forma, quindi l'ho tenuto coerente con le altre letture del marcatore.
3. La regola della guardia `spikes/gh-p4/ghguard.py` per `issue_close` accetta solo `state`, mentre `close_parent` manda anche `state_reason`. Lo dice già il piano (interfacce C5→C6): la allarga C6 prima della prova dal vivo. Qui non è toccata.
