## Mappa dei file

| File | Task | Responsabilità |
|---|---|---|
| `bin/tollgate_analysis/specdoc.py`; `tests/test_specdoc.py` | 1 | forma delle dipendenze, regola che vale |
| `bin/tollgate_hooks/apply.py`, `bin/tollgate_flow/start.py` (`claim_board`), `bin/tollgate_core/board_cli.py` (`CONFIRM`); `tests/test_check_post_edit.py` (prova `apply._plan`), `tests/test_start.py`, `tests/test_board_cli.py` | 2 | ritocchi rinviati fuori da `ghops` |
| `tests/fakegh.py`; `tests/test_fakegh.py` | 3 | `GET …/parent`, `parent_issue_url`, PATCH dell'issue con `state_reason`, chiusura con `Closes` |
| `bin/tollgate_analysis/outbound.py`, `bin/tollgate_core/ghqueries.py`, `bin/tollgate_core/ghops.py`, `bin/tollgate_core/ghcli.py`, `bin/tollgate_core/ghqueue.py` (commento); `tests/test_outbound.py`, `tests/test_ghops.py`, `tests/test_ghcli.py`, `tests/test_ghqueue.py`, `tests/test_outbound_canaries.py` (`CLEAN`, `GHOPS_WRITES`), `spikes/c4/queries.py` (una riga tolta) | 4 | `parent_close`, `issue_close`, `_own_repo`, `Reply.errors`, docstring, guardia di `HOLD_WHILE_PENDING` |
| `bin/tollgate_core/slicing.py` (nuovo); `tests/test_slicing.py` (nuovo), `tests/test_outbound_canaries.py` | 5 | il produttore |
| `bin/tollgate_flow/l2acts.py`, `bin/tollgate_core/boards.py`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py` (`board sync` con la cartella); `tests/test_l2acts.py`, `tests/test_boards.py`, `tests/test_board_cli.py`, `tests/test_cli.py` | 6 | aggancio ad `approve spec`, `refresh` (con le schede delle fette), `board sync` |
| `bin/tollgate_core/slicing.py` (`advance`, la chiusura); `tests/test_slicing.py`, `tests/test_sync.py` | 7 | chiusura della madre dallo stato locale |
| `bin/tollgate_analysis/prblock.py`, `bin/tollgate_analysis/prbody.py`, `bin/tollgate_flow/openpr.py`; `tests/test_prblock.py`, `tests/test_prbody.py`, `tests/test_openpr.py`, `tests/test_finishcheck.py` | 8 | `Closes #S1`, il campo `slice`, l'avviso sulla versione del gate |
| `bin/tollgate_gate/github.py`, `bin/tollgate_gate/model.py`, `bin/tollgate_gate/verdict.py`, `bin/tollgate_gate/evaluate.py`, `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json`; `tests/test_gate_evaluate.py`, `tests/test_gate_github.py`, `tests/test_criteria_p4.py` (prova `verdict`), i test che fissano la versione corrente | 9 | il gate e la versione `0.3.0` |
| `bin/tollgate_flow/gh.py`, `bin/tollgate_flow/slicegh.py` (nuovo), `bin/tollgate_flow/start.py`, `bin/tollgate_flow/adopt.py`; `tests/test_start.py`, `tests/test_gh.py`, `tests/test_slicegh.py` (nuovo), `tests/test_adopt.py` | 10 | la fetta riconosciuta da GitHub, `start --spec`, `adopt` |
| `bin/tollgate_core/snapshot.py`; `tests/test_snapshot.py` | 11 | `slice_of` e `depends_on` |
| `docs/uso/bacheche.md`, `docs/uso/comandi.md`, `docs/uso/gestionale.md`, `docs/uso/limiti.md`, `docs/uso/emergenze-e-aggiornamenti.md`, `skills/approve/SKILL.md`, `skills/start/SKILL.md`, `agents/spec-adversary.md`, `evals/_kit/` (solo se il caso `e3-start-spec` dipende da un testo che cambia), la spec del nucleo (rev 41), il progetto di C, il piano principale; `tests/test_docs.py` | 12 | pagine d'uso, testi per il modello, revisione 41 |

Un test nuovo va nel file della mappa; se un nome nuovo coincide con uno esistente, l'implementatore lo dice nel rapporto e sceglie un nome diverso.
