## Mappa dei file

| File | Task | Responsabilità |
|---|---|---|
| `bin/tollgate_core/ghcli.py`; `tests/test_ghcli.py`, `tests/envgh.py` | 1 | `Secret`, ambiente del figlio, `redact`, `Reply`, `classify`, `call`, `graphql`, `rest` |
| `bin/tollgate_core/boardtoken.py`, `bin/tollgate_core/board_cli.py` (token), `tests/fakegh.py` (`rate_limit` con `X-OAuth-Scopes`), `bin/tollgate_core/cli.py`, `bin/tollgate_core/paths.py`, `bin/tollgate_core/config.py`, `bin/tollgate_hooks/context.py`, `bin/tollgate_hooks/adapter.py`, `bin/tollgate_hooks/model.py`, `bin/tollgate_checks/token_file.py`, `bin/tollgate_checks/cli_calls.py`, `hooks/hooks.json`, `hooks/run`, `skills/setup/SKILL.md`, `docs/uso/comandi.md`; `tests/test_boardtoken.py`, `tests/test_board_cli.py`, `tests/test_check_token_file.py`, `tests/test_config.py`, `tests/test_wrapper.py`, `tests/test_manifest.py`, `tests/test_check_cli_calls.py`, `tests/test_skill_contract.py`, `tests/test_hook_engine.py` | 2 | token, `[board]`, protezione, setup |
| `bin/tollgate_core/ghqueries.py`, `spikes/gh-p4/ghguard.py`, `spikes/gh-p4/ghwrap.py` (profilo `c4`), `spikes/c4/probe.py`, `spikes/c4/queries.py`, `tests/fakegh.py`, `bin/tollgate_core/board_cli.py` (`rate_limit` da `ghqueries`); `tests/test_p4_ghguard.py`, `tests/test_c4_probe.py` | 3 | documenti e percorsi, profilo `c4`, script della sonda, `fakegh` di base |
| `docs/verifiche/2026-11-25-c4-sonda.md` | 4 | sonda (controller) e rapporto (opus, dalla bozza) |
| `tests/fakegh.py`, `bin/tollgate_core/ghcli.py` (solo forme di `classify`, S4 e S15); `tests/test_fakegh.py` | 5 | `fakegh` allineato e guasti |
| `bin/tollgate_core/ghops.py`; `tests/test_ghops.py` | 6 | operazioni |
| `bin/tollgate_core/db.py`, `bin/tollgate_core/events.py`, `bin/tollgate_core/ghqueue.py`, `bin/tollgate_analysis/outbound.py` (`Kind`, `KINDS`), spec 18.4 (riga `**Tipi:**`); `tests/test_db.py`, `tests/test_ghqueue.py`, `tests/test_outbound.py` | 7 | migrazione 8, coda, blocco, tipi di voce, tipo `sync` |
| `bin/tollgate_analysis/outbound.py` (filtro), `bin/tollgate_core/ghqueue.py` (`submit`); `tests/test_outbound.py`, `tests/test_outbound_canaries.py` | 8 | filtro, `submit`, F6 |
| `bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_hooks/runner.py`; `tests/test_ghdrain.py`, `tests/test_board_cli.py`, `tests/test_outbound_canaries.py` | 9 | svuotamento, `kick`, comandi `board` |
| `bin/tollgate_core/snapshot.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_checks/session.py`, `docs/uso/bacheche.md`, `docs/uso/gestionale.md`, `docs/uso/comandi.md`; `tests/test_snapshot.py`, `tests/test_check_session.py`, `tests/test_docs.py` | 10 | fotografia, avvio di sessione, pagine |
| spec del nucleo, progetto di C, piano principale | 11 | revisione 38 e stato |

---
