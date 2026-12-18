# Task 1: revisione (commit 65eed18 su 67e0c7d)

Revisore in sola lettura. Letti: regole del revisore, cautele, brief (testo del task e D1), report, pacchetto `review-67e0c7d..65eed18.diff`, vincoli globali, decisioni 2 e 3, Review Focus 2.

Controlli fuori dal diff, ognuno per un rischio nominato:
- **Forma nuova di `Pattern.kind` ignorata da un consumatore.** `git grep` sul commit di `.kind`, `parse_pattern`, `Fragment(`: i soli consumatori sono `fragments.parse_pattern` e `init._match`. Nessun altro ramo sulle forme.
- **Chiamanti delle firme cambiate, e usi residui di `EXCLUDED_PREFIXES` o di `candidates`.** `git grep` sul commit e lettura di `detect_files` e `profile_blocks` per intero (`git show 65eed18:bin/tollgate_flow/init.py`): `EXCLUDED_PREFIXES` resta solo nella definizione e in `_excluded`; `candidates` è usato solo per costruire `own_candidates`; i `pathspecs` di `git grep` non escludono prefissi (il filtro è solo `_is_detectable`).
- **Rallentamento del percorso caldo** (`_excluded` ricalcolato per file; la suite è durata 3,5 ore). Confronto dei log: base 7475 s + 4648 s, task 6328 s + 6263 s. Nessuna regressione attribuibile al task.
- **Copertura dei tre punti della decisione 3.** Copia `git archive 65eed18` in `/tmp/tollgate-rev-XXXXXX` (cancellata), `python3 -B`, sola classe `tests.test_init.RootPathAllowTest` su sette mutazioni di `profile_blocks` e `_match`, più due sonde (regex di `root_path`, `profile_blocks` con `detected`). Esiti sotto.

La suite non è stata rilanciata. `suite-task-1.log`: 5348 test `OK` su 3.11.16 (16 saltati) e 3.13.5 (14 saltati), `exit 0`, nessun avviso.

### Aderenza

- ✅ **Una sola forma nuova, `root_path`** (`fragments.py:20-22`, `:46-57`). Almeno due segmenti con la classe di `_SEGMENT`, `name` = tratto intero, ordine `folder`, `root_folder`, `root_path`, `name`, `ext`. Sonda: accettati `a/b/**`, `.github/workflows/**`, `a/b/c/d/e/**`; rifiutati `../a/**`, `./**`, `a/../b/**`, `a/b/../**`, `a/**/b/**`, `a/b/***`, `a/b/**/`, `/src/x/**`, `src//x/**`; `server/**` e `.a/**` restano `root_folder`.
- ✅ **Una sola chiave nuova di `[detect]`, `allow_prefixes`** (`fragments.py:106`, `:120-124`). Lista di stringhe, ognuna in `ALLOWABLE_PREFIXES`; altrimenti `FragmentError` con il nome del file. `Fragment.allow_prefixes` predefinito `()` (`:67`).
- ✅ **`ALLOWABLE_PREFIXES = (".github/workflows/", ".github/actions/")`** alla lettera (`fragments.py:33`); `.claude/`, `.github/tollgate/`, la cartella della proposta rifiutati (`test_allow_prefixes_rejects_other_prefixes`) e scartati anche con entrambi i prefissi ammessi (`test_never_allowed_prefixes_stay_out`, in `_match` e in `_is_detectable`).
- ✅ **`_excluded(allow)`** (`init.py:213-216`) e `allow=()` nelle quattro firme di «Produces» (`:219`, `:252`, `:263`, `:277`). I chiamanti esistenti restano compatibili.
- ✅ **`_match`**: scarta `_excluded(allow)` e `exclude`; per un non documento `root_path` con `path.startswith(name + "/")` dà `("dir", name)` prima delle altre forme (`init.py:226-235`). Sonda: `a/bc/x.sh` non accende `a/b/**`; `a/b/README.md` non accende; ancoraggio a runtime confermato (`globs.match(".github/workflows/**", "apps/web/.github/workflows/ci.yml")` falso).
- ✅ **`profile_blocks`** (`init.py:390-442`): filtro dei candidati con i prefissi che nessun frammento caricato ammette; `own_candidates` per i file che accendono e per la riga «lo accendono»; `skip = _excluded(allow) + fragment.exclude`; `allow` a `concrete_for`, `_concrete_paths` e, in `_drift`, a `_concrete_paths` (`:361-362`).
- ✅ **`detect_files`** passa `fragment.allow_prefixes` a `_is_detectable` (`init.py:309-310`), provato con `git grep` vero (`test_detect_files_honours_allow_prefixes`).
- ✅ **Gli altri frammenti non vedono `.github/workflows/` né `.github/actions/`.** Mutazioni: `lit` su `candidates` → rosso; `own_candidates = candidates` → rosso; `_concrete_paths` senza `allow` → 3 rossi; `startswith(name)` senza barra → rosso. Sonda: un frammento `y` senza `allow_prefixes`, anche con `detected` che gli assegna a mano un file dei workflow, propone solo `**/*.css` con 1 file.
- ✅ **Strati**: `fragments` non importa `init`; il legame tra le due liste sta nel test (`test_allowable_prefixes_are_excluded_by_init`).
- ✅ **D1** per intero: messaggio di `_parse` con la quinta forma e `**/*.<estensione>` in coda (`fragments.py:101-105`), commento di `Pattern.kind` (`:42`), docstring di `parse_pattern` (`:47-49`), `test_parse_error_message` nello stesso commit.
- ✅ **`docs/uso/comandi.md`**: cambiate solo le frasi delle forme; le frasi su `.github/workflows/` e `keep_paths` intatte (Task 6). La pagina oggi dice insieme «(`.github/workflows/`)» come esempio e «I file in `.github/workflows/` … non accendono nessun profilo»: voluto dal piano fino al Task 6.
- ✅ **Tutti i test dello Step 1** presenti con i nomi del brief; i rifiuti chiesti (`src/*/x/**`, `/src/x/**`, `src//x/**`, `a/../b/**`, `./a/b/**`) in entrambi i test.
- ✅ **File toccati**: i sei del brief e nessun altro. Nessun frammento approvato, nessun workflow, nessun `__pycache__`, nessun nome utente, host o token nel diff.
- ✅ **Scostamenti dichiarati**, tutti accettabili: (1) tra più `root_path` vince il più corto: coerente con `_concrete_paths`, che toglie comunque i percorsi coperti (sonda: `a/b/**` e `a/b/c/**` → `a/b/**`); (2) quattro test in più, tutti su codice che lo Step 3 cambia; (3) `**/*.yml` e i due prefissi in `test_never_allowed_prefixes_stay_out` rendono il test capace di fallire.
- ⚠️ **RED** di `tests.test_fragments` e `tests.test_init`: dichiarato, non riproducibile dal diff. Il test dei documenti è stato scritto dopo la modifica (svista dichiarata); il rosso è stato verificato a posteriori sul testo di `HEAD`.

### Punti di forza

- `own_candidates` e il filtro di `_match` proteggono due volte la stessa proprietà: togliere uno solo dei due non fa vedere i workflow a un altro frammento (mutazioni «`lighting` su `candidates`» e «`allow` di tutti a `concrete_for`» restano verdi perché l'altro filtro regge).
- `test_never_allowed_prefixes_stay_out` e `test_other_fragments_lines_unchanged` sono costruiti perché il file corrisponda davvero a un pattern: falliscono se il filtro manca.
- `test_drift_proposes_allowed_prefix` e `test_detect_files_honours_allow_prefixes` coprono due punti che il piano cambiava senza provarli.
- Nessun nome d'area nel codice di `init`; firme retrocompatibili; modifica chirurgica.

### Rilievi

**Critical:** nessuno.

**Important:** nessuno.

**Minor:**

1. `bin/tollgate_flow/init.py:400`, `skip` del rilevamento senza test. Riportare la riga a `skip = EXCLUDED_PREFIXES + fragment.exclude` lascia verdi gli 8 test di `RootPathAllowTest` (mutazione provata). È uno dei tre punti che la decisione 3 nomina. L'errore andrebbe dal lato sicuro (un file in meno), per questo è Minor. Correzione: un test con `detected={"x": [".github/actions/b.py"]}` e un frammento che ammette `.github/actions/` senza un pattern di percorso che lo copra: il file entra in `paths` con `allow_prefixes`, non entra senza.
2. `bin/tollgate_core/fragments.py:17` e `:21`, la classe dei segmenti scritta due volte (`_SEGMENT` e `_PLAIN_SEGMENT`). La decisione 2 dice «segmenti come quelli di `_SEGMENT`», ma nulla lega le due righe: chi stringe una non stringe l'altra. Correzione di una riga: `_SEGMENT = "(" + _PLAIN_SEGMENT + ")"` con `_PLAIN_SEGMENT` definito prima. L'implementatore l'ha lasciato al revisore: conviene farlo ora.
3. `bin/tollgate_flow/init.py:393-394` e `:401`, `_excluded(...)` ricalcolato per ogni file dentro la condizione della comprensione (alla riga 393 con un giro su tutti i frammenti per file). Nessun effetto misurabile sulla suite; più chiaro e più economico con una variabile calcolata una volta (`shared = _excluded(...)`, `own_skip = _excluded(allow)`).
4. `bin/tollgate_flow/init.py:34-36`, il commento di `EXCLUDED_PREFIXES` dice ancora che i workflow e le azioni «non accendono un profilo», senza l'eccezione di `allow_prefixes`. Una mezza riga con il rimando a `fragments.ALLOWABLE_PREFIXES`.
5. `bin/tollgate_flow/init.py:232-235`, la regola «tra più `root_path` vince il più corto» (scostamento 1) sta nella docstring ma non in un test. Un sottocaso con `a/b/**` e `a/b/c/**` in `test_root_path_proposes_concrete_path`.
6. `tests/test_fragments.py:240`, la cartella della proposta è scritta a mano (`docs/superpowers/tollgate-init/`) invece che presa da `init.FOLDER`: se la costante cambia, il caso smette di provare ciò che dice. Lo stesso file importa già `init` in `test_allowable_prefixes_are_excluded_by_init`.
7. `tests/test_docs.py:99-112`, rosso verificato a posteriori (dichiarato). Nessuna azione: resta agli atti.

### Valutazione

**Qualità del task:** Approvato.

**Motivo:** i vincoli del piano sono rispettati alla lettera e il rischio del task (un prefisso vietato ammesso, un frammento che vede i workflow senza dichiararlo) è chiuso da test che falliscono sotto mutazione. Restano sette Minor, di cui il primo (test dello `skip`) e il secondo (classe dei segmenti unica) conviene chiuderli prima del Task 2, che costruisce su queste funzioni.
