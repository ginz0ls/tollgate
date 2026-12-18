# Task 1: report dell'implementatore

**Status:** DONE
**Commit:** `65eed18` tollgate C3: forma root_path dei frammenti e [detect] allow_prefixes (ramo `c3-profilo-ci`, sopra 67e0c7d)

## Cosa ho implementato

`bin/tollgate_core/fragments.py`
- `_ROOT_PATH`: almeno due segmenti con le stesse regole di `_SEGMENT` (`_PLAIN_SEGMENT`, senza gruppo di cattura per segmento), `name` = il tratto intero prima di `/**`. Provato in `parse_pattern` dopo `root_folder` e prima di `name` (ordine `folder`, `root_folder`, `root_path`, `name`, `ext`).
- `ALLOWABLE_PREFIXES = (".github/workflows/", ".github/actions/")`.
- `Fragment.allow_prefixes: tuple[str, ...] = ()`; la chiave `[detect] allow_prefixes` in `_parse` (lista di stringhe, ognuna in `ALLOWABLE_PREFIXES`; altrimenti `FragmentError` con il nome del file e «allow_prefixes»).
- D1: messaggio d'errore di `_parse` con la quinta forma («…, `<cartella>/**`, `<cartella>/<cartella>/**`, `**/<nome-file>` o `**/*.<estensione>`», con `**/*.<estensione>` in coda); commento «Le cinque forme»; commento di `Pattern.kind`; docstring di `parse_pattern`.

`bin/tollgate_flow/init.py`
- `_excluded(allow)`: `EXCLUDED_PREFIXES` meno i prefissi di `allow`.
- `allow=()` in `_match`, `concrete_for`, `_concrete_paths`, `_is_detectable`; `_match` e `_is_detectable` scartano `_excluded(allow)` e `exclude`.
- `_match`: per un file non documento, un pattern `root_path` con `path.startswith(name + "/")` dà `("dir", name)` prima delle altre forme.
- `detect_files`: `_is_detectable(..., fragment.exclude, fragment.allow_prefixes)`.
- `profile_blocks`: `loaded = fragments.load_approved(...)` una volta; `candidates` filtrati con `_excluded(<unione degli allow_prefixes dei caricati>)`; per frammento `own_candidates` = candidati meno `_excluded(fragment.allow_prefixes)`, usati per `lighting` e per la riga «lo accendono» (`lit`); `skip` del rilevamento = `_excluded(allow) + fragment.exclude`; `allow` passato a `concrete_for` e `_concrete_paths`.
- `_drift`: passa `fragment.allow_prefixes` a `_concrete_paths` (i file `lighting` e `found` arrivano già filtrati da `profile_blocks`).

`docs/uso/comandi.md` (sezione `/tollgate:init`, solo le frasi delle forme): «cinque forme», con «una cartella alla radice con più livelli (`.github/workflows/`)»; le frasi «per le prime due… per la terza… per l'ultima» riscritte nominando ogni forma, e per `root_path` «scrive la cartella trovata nel repo, che è quella stessa (`.github/workflows/**`)». Le frasi su `.github/workflows/` e `keep_paths` non le ho toccate (Task 6).

## Test

Nuovi in `tests/test_fragments.py`: `test_parse_pattern_root_path` (anche `src/x/**` e, via `load`, `src/ai/**`), `test_allow_prefixes_default_empty`, `test_allow_prefixes_loaded`, `test_allow_prefixes_rejects_other_prefixes` (`.claude/`, `.github/tollgate/`, `docs/`, la cartella della proposta, `.github/workflows` senza barra, una stringa non lista, un elemento non stringa, un numero), `test_allowable_prefixes_are_excluded_by_init`. Cambiati: `test_parse_pattern_rejects` e `test_load_rejects_other_pattern_forms` (senza `src/x/**` e `src/ai/**`; con `src/*/x/**`, `/src/x/**`, `src//x/**`, `a/../b/**`, `./a/b/**`, più `a/./b/**` e `a/b/../**` nel primo), `test_parse_error_message` (D1).

Nuovi in `tests/test_init.py`, classe `RootPathAllowTest(PluginMixin, unittest.TestCase)` con il frammento finto `x` (`paths = [".github/workflows/**", "scripts/ci/**"]`): `test_root_path_proposes_concrete_path`, `test_allow_prefixes_lets_fragment_see_workflows`, `test_allow_prefixes_only_for_that_fragment`, `test_never_allowed_prefixes_stay_out`, `test_detection_skips_excluded_prefixes_per_fragment`, `test_other_fragments_lines_unchanged`; in più `test_excluded_minus_allowed`, `test_drift_proposes_allowed_prefix` (la riga di `_drift` per `.github/workflows/**` c'è solo con `allow_prefixes`) e, in `DetectTest`, `test_detect_files_honours_allow_prefixes` (con `git grep` vero su un repo di prova).

Nuovo in `tests/test_docs.py`: `test_init_section_names_five_pattern_forms`.

### RED
`python3 -B -m unittest tests.test_fragments`: `Ran 41 tests`, `FAILED (failures=13, errors=4)`, tutti e soli nei test nuovi o cambiati (`test_parse_pattern_root_path` ×4 sottocasi + errore su `load`, `test_allow_prefixes_*` per `AttributeError`/messaggio «sconosciuta», `test_allowable_prefixes_are_excluded_by_init`, `test_parse_error_message`).
`python3 -B -m unittest tests.test_init`: `Ran 321 tests`, `FAILED (errors=9)`, i 9 test nuovi (firma `allow` e `_excluded` assenti, frammento con `allow_prefixes` rifiutato).
Docs: il test l'ho scritto dopo la modifica della pagina (svista d'ordine); ho verificato il rosso con la stessa logica sul testo di `HEAD` (`git show HEAD:docs/uso/comandi.md`): manca «cinque forme», ci sono «quattro forme» e «per le prime due».

### GREEN
`python3 -B -m unittest tests.test_fragments tests.test_init tests.test_profiles tests.test_docs tests.test_layers`: `Ran 408 tests`, `OK`.
Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` (`W/suite-task-1.log`): Python 3.11.16 `Ran 5348 tests in 6328.330s OK (skipped=16)`; Python 3.13.5 `Ran 5348 tests in 6263.551s OK (skipped=14)`; `exit 0`; nessun «unclosed» né `ResourceWarning` nel log.

## File cambiati
`bin/tollgate_core/fragments.py`, `bin/tollgate_flow/init.py`, `docs/uso/comandi.md`, `tests/test_fragments.py`, `tests/test_init.py`, `tests/test_docs.py`.

## Scostamenti dal piano
1. **Più `root_path` che coprono lo stesso file**: il piano dice «un pattern `root_path` con `path.startswith(name + "/")` dà `("dir", name)`» senza dire quale se ce ne sono due (`a/b/**` e `a/b/c/**`). Ho scelto il più corto, coerente con «vince la cartella più a sinistra» delle altre forme e indipendente dall'ordine dei pattern. Nessun frammento lo usa oggi.
2. **Test in più** rispetto al brief: `test_allow_prefixes_default_empty`, `test_excluded_minus_allowed`, `test_drift_proposes_allowed_prefix`, `test_detect_files_honours_allow_prefixes` (coprono `_excluded`, `_drift` e `detect_files`, che lo Step 3 cambia ma lo Step 1 non prova).
3. In `test_never_allowed_prefixes_stay_out` il frammento `x` ha anche `**/*.yml` e tutti e due i prefissi ammessi: senza, `.claude/x.yml` e `.github/tollgate/x.yml` non corrisponderebbero a nessun pattern e il test passerebbe anche senza filtro.

## Autorevisione
- Completezza: tutte le firme di «Produces» ci sono (`Pattern(kind="root_path")`, `ALLOWABLE_PREFIXES`, `Fragment.allow_prefixes`, `allow=()` nelle quattro funzioni, `_excluded`); D1 fatta per intero.
- Il rischio del task: `.claude/`, `.github/tollgate/` e la cartella della proposta non sono ammissibili (`FragmentError`) e restano scartati anche con entrambi i prefissi ammessi (`test_never_allowed_prefixes_stay_out`); un frammento senza `allow_prefixes` non vede `.github/workflows/` né nei candidati né nel rilevamento né nella riga «lo accendono» (`test_allow_prefixes_only_for_that_fragment`, `test_other_fragments_lines_unchanged`).
- Strati: `fragments` non importa `init`; il legame tra le due liste è nel test. `tests.test_layers` verde.
- Le tabelle P, Q, S restano verdi (nessun frammento vero usa la forma o la chiave).

## Dubbi
- `_PLAIN_SEGMENT` ripete la classe di caratteri di `_SEGMENT` (che ha il gruppo di cattura); si potrebbe scrivere `_SEGMENT = "(" + _PLAIN_SEGMENT + ")"`, ma avrei toccato una riga che il task non chiede. Lo lascio al revisore.

## Minori fuori dal task
- La spec dei profili verticali (`docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md:31`, «quattro forme») va aggiornata: la rev 42 la scrive il Task 10.
- La suite è durata circa 3,5 ore in tutto (1h45 per interprete) con la macchina carica, oltre le stime di brief e cautele.
