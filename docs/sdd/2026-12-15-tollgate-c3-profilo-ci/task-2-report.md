# Task 2: i file di tollgate non sono mai proposti in un profilo verticale (report)

Implementatore: opus. Ramo `c3-profilo-ci`, base 65eed18.

## Cosa ho implementato

`bin/tollgate_flow/init.py` (decisione 4 e D2):
- import di `tollgate_analysis.protected` (ammesso dalla Global Constraints; `tests.test_layers` verde);
- `_match`: il primo controllo è `protected.is_tollgate_file(path)` → `None`;
- `profile_blocks`: il filtro dei candidati scarta i file di tollgate (oltre ai prefissi che nessun frammento ammette); i file trovati per contenuto (`found`) scartano anch'essi i file di tollgate (D2);
- `_tollgate_negations(paths)`: `"!" + t` per ogni `t` di `protected.TOLLGATE_FILES` il cui rappresentante `t.lstrip("/").replace("*", "x")` è coperto da `globs.match_any(paths, …)`, in ordine di `TOLLGATE_FILES`;
- la proposta: `paths += _tollgate_negations(paths)` dopo i percorsi ordinati;
- `_drift`: dopo le righe «paths: aggiungi … (N file)», per ogni negazione mancante sul blocco dichiarato più i percorsi proposti (`_tollgate_negations([*paths, *proposed])`) una riga `profilo <area>: [profiles.<area>] aggiungi in coda a paths: "!<pattern>"`, senza conteggio.

`docs/uso/comandi.md`, sezione `/tollgate:init`: la frase del piano, con un esempio e il rimando a `init --update` («`init` non propone mai un profilo a partire da un file di tollgate e aggiunge ai blocchi proposti le negazioni dei file di tollgate che i loro percorsi coprono (per esempio `!.github/workflows/tollgate-*.yml` in coda a `.github/workflows/**`), da tenere anche in un blocco scritto a mano: se mancano, `init --update` ti dice di aggiungerle.»). Messa subito dopo la frase «I file in `.github/workflows/` e `.github/actions/` non accendono nessun profilo.», che non ho toccato (non è del mio task: la cambierà chi porta `ci`).

## Minori m1-m6 del Task 1

- **m1** `RootPathAllowTest.test_detection_honours_allow_prefixes`: frammento `paths = [".github/workflows/**", "scripts/ci/**"]` con `content`, `detected={"x": [".github/actions/b.py"]}`; con `allow_prefixes = [".github/actions/"]` i `paths` sono `[".github/actions/b.py"]`, senza nessuna proposta. Mutazione `skip = EXCLUDED_PREFIXES + fragment.exclude`: il test diventa rosso (provato su una copia).
- **m2** `bin/tollgate_core/fragments.py`: `_PLAIN_SEGMENT` definito prima, `_SEGMENT = "(" + _PLAIN_SEGMENT + ")"`; un commento di una riga. `tests.test_fragments` verde.
- **m3** `profile_blocks`: `shared = _excluded(...)` una volta per corsa, `own_skip = _excluded(allow)` una volta per frammento (usato per `skip` e per `own_candidates`).
- **m4** commento di `EXCLUDED_PREFIXES`: dice l'eccezione di `[detect] allow_prefixes` con il rimando a `fragments.ALLOWABLE_PREFIXES`.
- **m5** sottocaso in `test_root_path_proposes_concrete_path`: frammento `["a/b/c/**", "a/b/**"]` (il più lungo per primo), `_match("a/b/c/d.py")` è `("dir", "a/b")` e `concrete_for` è `"a/b/**"`.
- **m6** `tests/test_fragments.py`, `test_allow_prefixes_rejects_other_prefixes`: `f'["{init.FOLDER}/"]'` con `from tollgate_flow import init` dentro il test (come fa già `test_allowable_prefixes_are_excluded_by_init`).

## Test

Nuovi in `tests/test_init.py`, classe `TollgateFilesTest` (con il mixin `FragmentRootMixin`, estratto da `RootPathAllowTest` perché le due classi condividono `root`, `blocks`, `paths`, `blocks_detected`; nessun test duplicato):
- `test_match_never_proposes_tollgate_files`: frammento finto con `.github/workflows/**`, `.github/actions/**`, `scripts/ci/**` e i due `allow_prefixes`, sull'albero `tollgate-guard.yml`, `tollgate-run.yml`, `.github/actions/tollgate-x/action.yml`, `.github/tollgate/VERSION`, `tollgate.toml`: nessuna proposta, `_match` `None` per ognuno; in più `tollgate-x.yaml` resta del progetto (`[".github/workflows/**", NW]`).
- `test_proposal_adds_tollgate_negations`: `ci.yml` → `[".github/workflows/**", NW]`; `action.yml` → `[".github/actions/**", NA]`; tutti e due → `[".github/actions/**", ".github/workflows/**", NW, NA]`; `scripts/ci/deploy.sh` → `["scripts/ci/**"]` (sempre con i file di tollgate nell'albero); `y` con `**/*.yml` senza `allow_prefixes` su `config/a.yml` → `["**/*.yml", NW]`; la riga «proposto con paths = […]; lo accendono 1 file» porta la negazione e conta un file solo.
- `test_detected_tollgate_file_is_not_proposed` (D2): `detected` con `.github/actions/tollgate-x/main.py` → nessuna proposta; con anche `src/a.py` → `["src/a.py"]`.
- `test_drift_adds_tollgate_negations`, `test_drift_proposes_missing_negation` (con anche il caso del blocco che ha già NW: nessuna riga), `test_negation_before_a_covering_path_counts_as_missing` (anche `/*.toml` → `!/tollgate.toml`, `.github/**` → le tre di `.github/`, `**/*.css`/`**/*.sql`/`src/**` → nessuna).
- `ProfilesProposeTest.test_update_keeps_negations_without_drift`: `init --update` sul flusso vero (albero di `install.files`, con i workflow di tollgate) con il blocco `x` che ha già `NW`: nessuna riga `profilo x`, nessun blocco nuovo.

Nuovi in `tests/test_gate_evaluate.py` (classe `TollgateFilesTest`, costante `CI_BLOCK_TOML` con il blocco proposto: `.github/actions/**`, `.github/workflows/**`, NW, NA, `min_level = "L2"`):
- `test_proposed_block_activates_nothing_on_update_pr`: PR su `tollgate-config/9.9.9` che cambia `tollgate-run.yml`, `.github/actions/tollgate-x/action.yml`, `.github/tollgate/VERSION` (più il piano che `GateLab` registra sempre): `active_profiles` sui file del `Context` è `[]`.
- `test_project_workflow_still_raises_level`: PR di lavoro che cambia `.github/workflows/ci.yml`: `active_profiles` è `["ci"]`, `Context.min_level` è `L2`, il gate dà `level_below_minimum` «minimo L2».

`tests/test_docs.py`: `test_init_section_names_tollgate_negations` (la frase del piano, «da tenere anche in un blocco scritto a mano» e `!.github/workflows/tollgate-*.yml`).

### Test esistenti cambiati
- `RootPathAllowTest.test_allow_prefixes_lets_fragment_see_workflows`, `test_allow_prefixes_only_for_that_fragment`, `test_other_fragments_lines_unchanged`: la proposta su `.github/workflows/ci.yml` ora è `[".github/workflows/**", NW]` (effetto voluto della decisione 4; sono test del Task 1).
- `RootPathAllowTest.test_drift_proposes_allowed_prefix`: alla riga «paths: aggiungi ".github/workflows/**" (1 file)» segue la riga della negazione, con un commento che rimanda al test nuovo.

## Evidenza TDD

RED, prima del codice: `python3 -B -m unittest tests.test_gate_evaluate.TollgateFilesTest tests.test_init.TollgateFilesTest tests.test_init.RootPathAllowTest tests.test_init.ProfilesProposeTest.test_update_keeps_negations_without_drift` → `Ran 22 tests … FAILED (failures=10, errors=1)`: `AttributeError: module 'tollgate_flow.init' has no attribute '_tollgate_negations'`; `test_match_never_proposes_tollgate_files` e `test_detected_tollgate_file_is_not_proposed` con un blocco proposto da file di tollgate; `test_proposal_adds_tollgate_negations` (5 sottocasi) senza negazioni e con `.github/actions/**` nato da `tollgate-x/action.yml`; `test_drift_*` con la riga «aggiungi ".github/actions/**"» nata da un file di tollgate e senza negazione; `test_drift_proposes_allowed_prefix` senza la seconda riga. `tests.test_docs.DocsTest.test_init_section_names_tollgate_negations` → `FAILED (failures=3)` prima della frase.

Verdi già prima del codice (di caratterizzazione, li chiede il piano o i minori): i due test del gate (il runtime non cambia, decisione 4), `test_update_keeps_negations_without_drift` (oggi la negazione presente basta; il test tiene fermo che la negazione si decide con `match_any` e che i file di tollgate dell'albero non diano deriva), m1 e m5 (il comportamento del Task 1 è giusto, mancava il test).

GREEN: stesso comando → `Ran 22 tests … FAILED (failures=3)`: i tre test del Task 1 elencati sopra, aggiornati; poi `python3 -B -m unittest tests.test_init tests.test_fragments tests.test_profiles tests.test_gate_evaluate tests.test_docs tests.test_layers` → `Ran 554 tests in 47.620s OK`; `python3.11 -B -m unittest tests.test_init tests.test_fragments tests.test_gate_evaluate tests.test_docs` → `Ran 526 tests OK`.

Mutazioni su una copia dei file tracciati (scratchpad, cancellata dopo), con `TollgateFilesTest` e `RootPathAllowTest`:
- `skip` con `EXCLUDED_PREFIXES` (m1) → rosso `test_detection_honours_allow_prefixes`;
- `found` senza `is_tollgate_file` (D2) → rosso `test_detected_tollgate_file_is_not_proposed`;
- `_match` senza il primo controllo → rosso `test_match_never_proposes_tollgate_files`;
- negazione decisa dalla presenza nella lista → rosso `test_negation_before_a_covering_path_counts_as_missing`;
- `_drift` senza i percorsi proposti → rossi `test_drift_adds_tollgate_negations`, `test_drift_proposes_allowed_prefix`;
- **il filtro dei candidati senza `is_tollgate_file` resta verde**: è ridondante con il primo controllo di `_match` (i file che accendono passano tutti da `concrete_for`) e con le negazioni (la riga «lo accendono N file» usa `match_any` sui percorsi con le negazioni; `.github/tollgate/` non è mai ammissibile). L'ho tenuto perché la decisione 4 (a) lo chiede alla lettera, come seconda difesa; nessun test può vederlo da fuori.

Suite completa: `PYTHONWARNINGS=error::ResourceWarning tests/run` (log in `W/suite-task-2.log`): Python 3.11.16 `Ran 5359 tests in 2815.043s OK (skipped=16)`; Python 3.13.5 `Ran 5359 tests in 2761.660s OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning` nel log.

Commit: `d6ab464 tollgate C3: i file di tollgate non sono mai proposti in un profilo verticale`.

## File cambiati

`bin/tollgate_flow/init.py`, `bin/tollgate_core/fragments.py` (m2), `docs/uso/comandi.md`, `tests/test_init.py`, `tests/test_gate_evaluate.py`, `tests/test_docs.py`, `tests/test_fragments.py` (m6). `profiles.py`, `globs.py`, `guard.py`, `workflows.py` non cambiano.

## Scostamenti dal piano

1. Testo della riga di deriva: `profilo <area>: [profiles.<area>] aggiungi in coda a paths: "!<pattern>"` (il piano dà «aggiungi in coda a `paths`: `!<pattern>`»; sul terminale le righe di `_drift` non usano i backtick e il valore va scritto come elemento TOML con `_toml_item`, come le altre righe).
2. `test_project_workflow_still_raises_level`: il piano dice «un PR di lavoro su `tg/1-x`»; `GateLab` ha il ramo di lavoro fisso `tg/7-x` (`tests/gatekit.py:20`), che è un ramo di lavoro come `tg/1-x`: ho usato quello (`ctx.is_work` è vero, verificato nel test).
3. `test_proposed_block_activates_nothing_on_update_pr`: i file del `Context` comprendono anche il piano, che `GateLab` registra sempre sul ramo; `active_profiles` resta vuoto con quel file in più.
4. Nella pagina, oltre alla frase del piano, un esempio della negazione e il rimando a `init --update`.

## Autorevisione

Completezza rispetto al brief, a D2 e ai minori m1-m6: sì. Nessun extra fuori dal task, salvo l'estrazione del mixin di test (per non duplicare i test di `RootPathAllowTest` ereditandoli). Output dei test pulito.

## Dubbi

- La frase esistente «I file in `.github/workflows/` e `.github/actions/` non accendono nessun profilo.» resta nella pagina accanto alla mia: con un frammento che ammette quei prefissi non è più vera alla lettera. Non è del Task 2 (la toccherà il task che porta il frammento `ci` o la pagina); lo segnalo.
- Un blocco a mano con i percorsi aggiunti dopo una negazione: la riga «paths: aggiungi X» non dice dove metterlo; la negazione si calcola su `[*paths, *proposti]` (proposti in coda), quindi se l'utente aggiunge X in coda, `init --update` gli ripropone la negazione dopo X. Coerente con «aggiungi in coda».

## Minori notati fuori dal task

Nessuno.
