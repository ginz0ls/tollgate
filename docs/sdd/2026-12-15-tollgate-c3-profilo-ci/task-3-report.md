# Task 3: report dell'implementatore

**Status:** DONE
**Commit:** `c6e91db` «tollgate C3: la deroga ci copre le azioni del progetto, comandi della CI tra gli effetti esterni, versione 0.4.0» (base `d6ab464`).

## Cosa ho implementato

- `bin/tollgate_core/config.py`: `DEFAULTS["test_guard"]["ci_globs"] = [".github/workflows/**", ".github/actions/**"]` (decisione 8).
- `bin/tollgate_core/__init__.py`: `VERSION = "0.4.0"`; `.claude-plugin/plugin.json`: `"version": "0.4.0"` (decisione 13).
- `bin/tollgate_analysis/bash.py` (decisione 19), nei tre posti e solo lì:
  - `_GH_WRITE` aggiunge `("run","rerun")`, `("run","cancel")`, `("run","delete")`, `("workflow","enable")`, `("workflow","disable")`, `("variable","set")`, `("variable","delete")`, `("cache","delete")`, con un commento che cita la decisione 19;
  - `_DEFAULT_EFFECTS` aggiunge `("glab",)` in coda (entra da sola anche in `_TEXT_EFFECTS` e nei lanciatori, come gli altri prefissi);
  - l'alternativa di `gh` in `_TEXT_EFFECTS` diventa `workflow\s+(?:run|enable|disable)` e aggiunge `run\s+(?:rerun|cancel|delete)|variable\s+(?:set|delete)|cache\s+delete`.
- `docs/uso/comandi.md`:
  - la voce unica `waiver <id>` e `effect <id>` (riga 71, decisione del controller) è divisa in due voci: `waiver <id>` con la frase del piano alla lettera («Una modifica a un workflow o a un'azione scritta nel progetto (`.github/actions/`) chiede la deroga `ci` (scelta dell'utente del 15/12/2026)»); `effect <id>` con l'elenco `gh workflow run`, `gh run rerun|cancel|delete`, `gh workflow enable|disable`, `gh variable set|delete`, `gh cache delete` e ogni comando `glab` (anche una lettura come `glab ci list`);
  - minore n2 del Task 2: «se mancano, `init --update` ti dice di aggiungerle» → «se mancano in un blocco di un profilo approvato, `init --update` ti dice di aggiungerle».
- `docs/uso/emergenze-e-aggiornamenti.md`: «La versione corrente del plugin è la `0.4.0`», un elenco di cosa cambia rispetto alla 0.3.0 (file di tollgate mai proposti e negazioni, anche nelle righe di deriva per un blocco già dichiarato di un profilo approvato; deroga `ci` sulle azioni, con un `ci_globs` del progetto che resta com'è; comandi della CI che chiedono il permesso; il profilo `ci` dopo la sua approvazione), poi `/tollgate:init --update` e il ramo `tollgate-config/0.4.0`. Ho tenuto, come frase di storia, quello che la 0.3.0 aveva cambiato (prima fetta, `closes_mismatch` per i repo al gate 0.2.0): è ancora vero per chi aggiorna da 0.2.0. Le altre righe con `0.3.0` (storia, elenco in `carry.md`) non sono toccate.

## Test (TDD)

Nuovi o cambiati:
- `tests/test_config.py`: `LoadTextTest.test_ci_globs_default_has_actions` (`DEFAULTS` e `load_config_text(MIN).get("test_guard.ci_globs")`).
- `tests/test_testguard.py`: classe nuova `DefaultCiGlobsTest` con `test_actions_change_needs_ci_waiver` (configurazione predefinita via `load_config_text` + `diffcheck.guard_config`: `.github/actions/setup/action.yml` → `("ci_changed", path, "ci")`; `scripts/ci/x.sh` → nessuna violazione) e `test_project_ci_globs_override_kept` (`[test_guard] ci_globs = [".github/workflows/**"]`: l'azione non dà violazione, il workflow sì).
- `tests/test_manifest.py`: `test_version_is_0_3_0` → `test_version_is_0_4_0`, commento «C3, decisione 13».
- `tests/test_docs.py`: `test_version_in_docs_matches` vuole `0.4.0` e `tollgate-config/0.4.0`.
- `tests/test_bash.py` (`EffectsTest`): `test_gh_ci_commands_are_writes` (le otto scritture, anche con `-R o/r`, danno «gh in scrittura»; le cinque letture, anche con `-R o/r`, `None`), `test_glab_is_external` («effetto esterno: glab» per `glab ci run`, `glab ci list`, `glab variable set X 1`), `test_text_effects_have_gh_ci_commands` (le stesse righe con un apice non chiuso in coda a `text_effect`; le letture danno `None`; `glab ci run '` dà «effetto esterno: glab»).
- `tests/test_check_effects.py`: `test_ci_commands_need_approval` (hook del laboratorio: `gh run rerun 1`, `gh workflow enable ci.yml`, `glab ci run` escono con 2 e lo stderr contiene «effetto esterno»; `gh run list` esce con 0). I comandi sono solo testo dato all'hook.

**RED** — `python3 -B -m unittest tests.test_testguard tests.test_config tests.test_manifest tests.test_docs tests.test_bash tests.test_check_effects` (log in `W/task-3-red.log`): `Ran 330 tests`, `FAILED (failures=43)`: tutti e soli i test nuovi/cambiati, salvo `test_project_ci_globs_override_kept`, verde già prima (è un test di tenuta: il valore del progetto vince già oggi; resta verde dopo).

**GREEN** — stesso comando dopo codice e pagine: `Ran 330 tests`, `OK`.

**Suite** — `PYTHONWARNINGS=error::ResourceWarning tests/run` (log `W/suite-task-3.log`): Python 3.11.16 `Ran 5366 tests in 2738.069s OK (skipped=16)`; Python 3.13.5 `Ran 5366 tests in 2685.739s OK (skipped=14)`; `exit 0`; 0 righe «unclosed». Nessun rosso non previsto: come diceva lo scan, nessun test contava violazioni su alberi con `.github/actions/`, quindi nessun aggiornamento con il commento della decisione 8 è servito.

## File cambiati

`.claude-plugin/plugin.json`, `bin/tollgate_analysis/bash.py`, `bin/tollgate_core/__init__.py`, `bin/tollgate_core/config.py`, `docs/uso/comandi.md`, `docs/uso/emergenze-e-aggiornamenti.md`, `tests/test_bash.py`, `tests/test_check_effects.py`, `tests/test_config.py`, `tests/test_docs.py`, `tests/test_manifest.py`, `tests/test_testguard.py`. Nessun file del workspace nel commit; nessun `__pycache__`. `guard.py`, `workflows.py`, `profiles.py` e i workflow non toccati.

## Scostamenti dal piano

- La voce di `comandi.md:71` è divisa in due voci (ammesso dalla decisione del controller).
- In `effect <id>` cito anche `gh workflow run`, già effetto prima: la frase elenca così tutti i comandi della CI che chiedono il permesso.
- In `emergenze-e-aggiornamenti.md` aggiungo «finché non lo fai, il gate di quel repo non chiede la deroga `ci` per le azioni»: il gate usa la copia della CLI nel repo (stessa pagina, primo paragrafo), quindi il predefinito nuovo arriva lì solo con `init --update`.

## Autorevisione

Completezza rispetto al brief e a `carry.md`: tutti i punti degli Step 1-5, la n2, la forma della voce 71. Nessun extra fuori dal task. I test usano solo testo dato a `bash.parse`/`effect_reason`/`text_effect` e all'hook del laboratorio; il solo valore finto è `PROVA-123`. Nessun comando `gh` o `glab` vero lanciato.

## Dubbi

- Nessuno bloccante. Da notare (già D9 dello scan): con la deroga `ci` un'azione cambiata non compare nella voce informativa `ci_waived_workflow` del gate (`_project_workflow` guarda solo i workflow); la deroga resta segnalata come `waiver_ci`. Fuori dal task (il gate non si tocca).

## Minori notati fuori dal task

- Nessuno.
