# Task 2: revisione (commit d6ab464 su 65eed18)

Revisore in sola lettura (Fable). Letti: regole del revisore, cautele, brief (testo del task, D2 e i minori m1-m6), report, pacchetto `review-65eed18..d6ab464.diff`, vincoli globali, decisione 4, Review Focus 1, revisione del Task 1.

Controlli fuori dal diff, ognuno per un rischio nominato:
- **Usi di `paths` dopo l'aggiunta delle negazioni, e ramo di `_drift` che contiene il ciclo nuovo.** Lettura di `_drift` e `profile_blocks` per intero (`git show d6ab464:bin/tollgate_flow/init.py`): il ciclo delle negazioni sta nel ramo «`paths` è una lista di stringhe», non dipende dai file che accendono; a valle `paths` va a `tomlout.table`, a `match_any` (riga «lo accendono») e a `route.vertical_for` (sovrapposizioni), che applicano già le negazioni.
- **Una negazione proposta che non si riconosce al giro dopo (deriva senza fine), o che il runtime rifiuta.** Lettura di `globs.py` e `protected.py` al commit, più una sonda.
- **Il filtro dei candidati «non visibile da fuori»** (affermazione del report). Una sonda e una mutazione.
- **Il blocco a mano senza file che accendono, e il blocco a mano di un'area senza frammento.** Due sonde.

Sonde su una copia `git archive d6ab464` in `/tmp/tollgate-rev-XXXXXX` (cancellata), `python3 -B`, senza rete; esiti nei punti sotto. La suite non è stata rilanciata. `suite-task-2.log`: 5359 test `OK` su 3.11.16 (16 saltati) e 3.13.5 (14 saltati), `exit 0`, nessun «unclosed» né `ResourceWarning`.

### Aderenza

- ✅ **`_match` rifiuta per primo i file di tollgate** (`init.py:228`): `protected.is_tollgate_file(path)` è il primo termine della condizione, prima dei prefissi e di ogni pattern.
- ✅ **Il filtro dei candidati li scarta** (`init.py:408-410`), con `shared` calcolato una volta (m3).
- ✅ **D2**: `found` scarta i file di tollgate (`init.py:429-431`); vale anche per `_drift`, che riceve lo stesso `found`. Test `test_detected_tollgate_file_is_not_proposed` con `.github/actions/tollgate-x/main.py`, frammento con `allow_prefixes` e `content`, come chiede il ruling.
- ✅ **`_tollgate_negations`** (`init.py:280-286`) alla lettera: `"!" + t` per ogni `t` di `protected.TOLLGATE_FILES` con `globs.match_any(paths, t.lstrip("/").replace("*", "x"))`, in ordine di `TOLLGATE_FILES`. Firma di «Produces» rispettata.
- ✅ **Negazioni dopo i percorsi ordinati**: nella proposta `paths += _tollgate_negations(paths)` dopo `sorted(...)` (`init.py:441`); in `_drift` dopo le righe dei percorsi, calcolate su `[*paths, *proposed]` (`init.py:379-380`).
- ✅ **`_drift`, blocco già dichiarato**: una riga per negazione mancante, senza conteggio. Sonda: il blocco a mano `[".github/workflows/**"]` riceve la riga anche quando nell'albero non c'è nessun file che accende (solo `tollgate-run.yml`).
- ✅ **Idempotenza e runtime**. Sonda su `.github/**`, `/*.toml`, `**/*.toml`, `**/*.yml`, `**`, `*`, `.github/workflows`, `.github/`: `_tollgate_negations(paths + negazioni)` è sempre `[]`; `config.load_config_text` accetta ogni blocco con le negazioni (anche `!/tollgate.toml`) e con quel blocco `match_any` è falso per `tollgate.toml`, `tollgate-run.yml`, `.github/tollgate/VERSION`. Resta vero solo `.github/actions/tollgate-x/action.yml` sotto `["**/*.yml", NW]`: è il caso che la decisione 4 accetta per nome («`**/*.yml` riceve NW, non NA»).
- ✅ **Il runtime non cambia**: lo stat ha sette file; `profiles.py`, `globs.py`, `guard.py`, `workflows.py` non compaiono.
- ✅ **Tabelle P, Q, S**: nessuna riga delle tabelle nel diff; suite verde.
- ✅ **`init` non scrive `tollgate.toml` del progetto**: nessuna scrittura nuova; `profile_blocks` resta pura.
- ✅ **Strati**: il solo import nuovo è `tollgate_analysis.protected` in `init`, ammesso dai vincoli globali.
- ✅ **Test dello Step 1**: tutti presenti con i nomi del brief, più `test_detected_tollgate_file_is_not_proposed` (D2). I due del gate asseriscono ciò che il piano chiede (`active_profiles` vuoto sui file del PR di aggiornamento; `ci` attivo, `min_level` L2 e `level_below_minimum` su un PR di lavoro).
- ✅ **m1-m6**: tutti chiusi. m2: `_SEGMENT = "(" + _PLAIN_SEGMENT + ")"` è equivalente alla regex di prima (stesso gruppo, il lookahead entra nel gruppo); m5 e m6 come da ruling.
- ✅ **Pagina**: la frase del piano c'è, nella sola sezione `/tollgate:init`; `test_init_section_names_tollgate_negations` la fissa.
- ✅ **Scostamenti dichiarati 1-3** accettabili: il testo della riga di deriva usa `_toml_item` come le altre righe; `tg/7-x` è il ramo di lavoro fisso di `GateLab`; il piano in più nei file del `Context` è asserito.
- ⚠️ **Scostamento 4** (esempio e «se mancano, `init --update` ti dice di aggiungerle»): la promessa è più larga del codice, vedi Minor 2.
- ⚠️ **RED** dichiarato (10 fallimenti e 1 errore, poi 3 fallimenti dei test del Task 1 aggiornati): non riproducibile dal diff; coerente con i test.
- ❌ **Un'affermazione del report è sbagliata**: «il filtro dei candidati senza `is_tollgate_file` resta verde… nessun test può vederlo da fuori». Si vede da fuori, vedi Minor 1.

### Punti di forza

- La negazione è decisa con `match_any` sul rappresentante, non con la presenza nella lista: `test_negation_before_a_covering_path_counts_as_missing` fissa anche l'ordine (`.github/**` → le tre voci nell'ordine di `TOLLGATE_FILES`) e il caso senza negazioni.
- I test della proposta girano sempre con i file di tollgate nell'albero (`TOLLGATE_TREE`), quindi falliscono se un file di tollgate accende.
- `test_match_never_proposes_tollgate_files` tiene `tollgate-x.yaml` come file del progetto (Review Focus 1).
- Modifica piccola: una funzione di due righe, tre condizioni, due righe in `_drift` e una nella proposta. Il mixin di test evita di ereditare i test di `RootPathAllowTest`.
- Mutazioni dichiarate per ogni punto del codice, compresa quella che resta verde.

### Rilievi

**Critical:** nessuno.

**Important:** nessuno.

**Minor:**

1. `bin/tollgate_flow/init.py:410`, il filtro dei candidati non ha un test che fallisca se lo si toglie, e il report dice che non può averlo. Sonda: frammento `paths = ["**/*.yml"]` con `allow_prefixes` sui due prefissi, albero `config/a.yml` e `.github/actions/tollgate-x/action.yml`. Con il codice del commit la riga è «lo accendono 1 file: config/a.yml»; senza `is_tollgate_file` nel filtro diventa «lo accendono 2 file: .github/actions/tollgate-x/action.yml, config/a.yml», e i 15 test di `TollgateFilesTest` e `RootPathAllowTest` restano verdi. La proposta non nasce dal file di tollgate (lo ferma `_match`), ma la riga lo conterebbe: è la decisione 4 (a). Correzione: un sottocaso in `test_proposal_adds_tollgate_negations` con quel frammento e quell'albero, che asserisce `["**/*.yml", NW]` e «lo accendono 1 file: config/a.yml».
2. `docs/uso/comandi.md:129`, «se mancano, `init --update` ti dice di aggiungerle» promette più del codice. `_drift` gira solo per i blocchi di un'area con un frammento approvato: sonda con il blocco a mano `[profiles.mio] paths = [".github/workflows/**"]`, nessuna riga sulla negazione. Il piano mette la regola in `_drift`, quindi il codice è giusto; è la frase aggiunta (scostamento 4) a essere larga. Correzione: «…se mancano in un blocco di un profilo approvato, `init --update` ti dice di aggiungerle», o togliere la coda.
3. `tests/test_init.py:2689`, asserzione sotto condizione (`if (…/"tollgate.toml").exists(): …count == 1`): se il file non c'è non asserisce nulla. Le due asserzioni prima reggono il test; meglio asserire lo stato atteso del file (c'è o non c'è) senza `if`.
4. `tests/test_gate_evaluate.py:35`, `CI_BLOCK_TOML` è scritto a mano «come lo propone `init`»: niente lo lega a `test_proposal_adds_tollgate_negations` (`tests/test_init.py:1487`), che asserisce la stessa lista. Va bene per questo task; il Task 4 (K36-K39) lo lega ai frammenti veri.
5. `tests/test_gate_evaluate.py:1286-1287`, due righe vuote dentro la classe prima del test nuovo (erano la separazione dalla funzione `git_changes`). Estetico.
6. `docs/uso/comandi.md:129`, la frase vicina «I file in `.github/workflows/` e `.github/actions/` non accendono nessun profilo» resta accanto alla nuova (dubbio dichiarato). È del Task 6 per `carry.md`: nessuna azione qui.

Fuori dai rilievi, agli atti: con il blocco `["scripts/ci/**", NW]` e un workflow nuovo, `_drift` propone `.github/workflows/**` e di nuovo `NW` in coda (sonda): la lista finisce con la negazione due volte. È coerente con «aggiungi in coda» e senza effetti.

### Valutazione

**Qualità del task:** Approvato.

**Motivo:** i vincoli del piano e D2 sono rispettati alla lettera, il runtime non cambia e le sonde confermano che le negazioni proposte sono stabili e accettate dalla configurazione. Restano sei Minor: il primo (test del filtro dei candidati, che il report dava per impossibile) e il secondo (frase della pagina più larga del codice) conviene chiuderli nel prossimo task che tocca `init` o la pagina.
