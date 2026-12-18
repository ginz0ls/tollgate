## Mappa dei file

| File | Task | Responsabilità |
|---|---|---|
| `bin/tollgate_core/fragments.py` (`_ROOT_PATH`, `parse_pattern`, `ALLOWABLE_PREFIXES`, `Fragment.allow_prefixes`, `_parse`), `bin/tollgate_flow/init.py` (`_match`, `concrete_for`, `_concrete_paths`, `_is_detectable`, `detect_files`, `profile_blocks`, `_drift`); `tests/test_fragments.py`, `tests/test_init.py` | 1 | forma `root_path`, `allow_prefixes` |
| `bin/tollgate_flow/init.py` (`_match`, filtro dei candidati e negazioni in `profile_blocks`, negazioni in `_drift`), `docs/uso/comandi.md` (sezione `/tollgate:init`; anche Task 1 per le cinque forme e Task 6 per la frase sui workflow); `tests/test_init.py`, `tests/test_gate_evaluate.py`, `tests/test_docs.py` | 2 | file di tollgate mai proposti |
| `bin/tollgate_core/config.py` (`test_guard.ci_globs`), `bin/tollgate_core/__init__.py` (`VERSION`), `.claude-plugin/plugin.json`, `bin/tollgate_analysis/bash.py` (`_GH_WRITE`, `_DEFAULT_EFFECTS`, `_TEXT_EFFECTS`), `docs/uso/emergenze-e-aggiornamenti.md`, `docs/uso/comandi.md` (`waiver`, `effect`); `tests/test_testguard.py`, `tests/test_config.py`, `tests/test_manifest.py`, `tests/test_docs.py`, `tests/test_bash.py`, `tests/test_check_effects.py` | 3 | deroga `ci` sulle azioni, comandi della CI tra gli effetti esterni, versione 0.4.0 |
| `skills/rules-ci/SKILL.md`, `templates/profiles/ci.toml`, `docs/uso/comandi.md` (`/tollgate:rules-ci`); `tests/test_rules_ci.py`, `tests/test_fragments.py`, `tests/test_init.py` (`CiPrecedenceTest`, righe P36, S25, S44, albero «file spinti dalla CLI») | 4 | bozza delle regole, frammento, precedenze |
| `docs/profili/verifiche/ci-fonti.md`, `docs/profili/ci.md`; `tests/test_rules_ci.py` | 5, 6 | verifica delle fonti, pagina, approvazione |
| `agents/implementer-ci.md`, `agents/reviewer-ci.md`, `agents/final-security.md`, `agents/final-reviewer.md`, `agents/final-database.md`, `agents/finding-verifier.md`, `bin/tollgate_flow/finalreview.py`, `bin/tollgate_analysis/brief.py` (`FinalBrief.specialist_profiles`), `hooks/run`, `bin/tollgate_core/config.py` (`readonly_agents`), `docs/uso/comandi.md`; `tests/test_manifest.py`, `tests/test_wrapper.py`, `tests/test_taskcmd.py`, `tests/test_finalreview.py`, `tests/test_brief.py`, `tests/test_init.py`, `tests/test_check_task_verdict.py` | 7 | agenti e specialista |
| `spikes/run-b1-flow.sh`, `spikes/b1/flowreg.py` (titolo di `rules-ci`, `sicurezza.txt`), `spikes/c3/flow/`, `spikes/c3/input/`; `tests/test_b1_scripts.py` | 8 | prova reale: script e progetto |
| `docs/verifiche/2026-12-15-c3-prova-flusso.md`, `docs/verifiche/evidenze/c3/flusso/` | 9 | esecuzione e rapporto |
| spec del nucleo, catalogo, progetto di C, piano principale di C | 10 | revisione 42 e stato |

