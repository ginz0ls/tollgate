# Scan pre-flight di C3 («il profilo `ci`», Task 1-10)

Analista Fable, sola lettura. Codice letto: worktree `c3`, ramo `c3-profilo-ci`, HEAD `67e0c7d` (uguale a `main`).

**Stato del file: COMPLETO** (riepilogo nella sezione 9; le sezioni sono nell'ordine in cui sono state scritte: 1, 7, 2, 3, 4, 5, 6, 8, 7 seguito, 9).

## 1. Metodo e limiti

- Letti per intero: il brief con tutte le regole di cautela; il piano `2026-12-15-tollgate-c3-profilo-ci.md` (440 righe); delle istruzioni d'esecuzione «La suite», «Scan pre-flight», «Ordine», «Ruling nel ledger»; del progetto di C le sezioni 11 (intera), 2, 12, 14; del piano principale le sezioni 1, 2 (riga C3), 3 (riga «C2 → C3»), 6, 7 e le voci della 8 che nominano C3 o `ci`; del catalogo le righe `ci` (2, 2.1, 2.3), `rules-ci` (4) e la nota 1 della 5; della spec del nucleo rev 41 le sezioni cercate con `/usr/bin/grep -n`; il codice di `main` della «Mappa dei file», dei campi **Interfaces** e della tabella «Fatti verificati», con i test citati.
- `main` è a `67e0c7d`, il piano dice `8c50b75`: tra i due cambiano solo sette file sotto `docs/superpowers/` (`git diff --stat 8c50b75 main`), nessun file di codice né di test. I numeri di riga del piano valgono su `main`.
- Gli esperimenti girano solo su copie `git archive main` in `/tmp/tollgate-scan-*`, con `HOME` e `TMPDIR` dentro la cartella temporanea, `GIT_CONFIG_GLOBAL=/dev/null`, senza rete, senza `gh` vero, senza `claude`, senza Telegram. Le copie del secondo giro sono rese repo con `git init` più un commit (`sonda-preflight/prepara_repo.sh`). Gli script delle sonde stanno in `sonda-preflight/` e rifiutano un percorso che non comincia con `/tmp/tollgate-scan-`. Le copie si cancellano alla fine.
- Non letti e non toccati: la cartella del token e dei file di Telegram, `~/.config/gh/`, lo stato vero, `~/.claude/`, ogni file `.env` (la copia `git archive` non ne contiene). Nessun `grep` ricorsivo sulla radice del worktree: solo su cartelle nominate (`bin`, `tests`, `agents`, `skills`, `templates`, `spikes`, `evals`, `docs/uso`, `docs/profili`, `hooks`, `gate`).
- Non lanciati: nessun comando di tollgate con la `HOME` vera, nessun `spikes/run-b1-flow.sh`, nessun programma vietato, nessun subagente. Il worktree vivo e la baseline (`suite-baseline.log`) non sono stati toccati.
- Limite: i file nuovi dei Task 4-9 (skill, pagina, agenti, progetto di prova) non esistono, quindi «il test X regge» per quei task è un giudizio su firme e codice, non una corsa. La simulazione copre solo le decisioni 2, 3, 4 (Task 1 e 2) e il frammento candidato; le decisioni 8, 13 e 19 (Task 3) sono provate con una sonda a parte (sezione 7.3); la decisione 10 (Task 7) è solo letta sul codice, non simulata.
- Le pagine ufficiali non sono state riaperte (niente rete): le righe dei «Fatti verificati» che citano una pagina sono segnate «pagina: non verificata qui».
- Gravità: **A** = blocca o falsa un test o un esito; **M** = difetto reale ma aggirabile; **B** = precisazione (nome, firma, riga spostata, test da nominare).

Sigle dei rimandi: `P:<riga>` piano di C3, `C:<riga>` progetto di C, `S:<riga>` spec del nucleo, `I:<riga>` istruzioni d'esecuzione, `PP:<riga>` piano principale di C, `K:<riga>` catalogo.

## 7. La sonda della decisione 5 (messa qui in testa: è l'esito che gli altri capitoli usano)

### 7.1 Come è fatta la simulazione

`sonda-preflight/simula.py` cambia **solo** `bin/tollgate_core/fragments.py` e `bin/tollgate_flow/init.py` della copia, con sostituzioni esatte (ognuna deve comparire una volta sola, altrimenti lo script si ferma):

- **decisione 2**: `_ROOT_PATH` (almeno due segmenti di `_SEGMENT`, senza gruppo per segmento, `name` = il tratto prima di `/**`), provato dopo `root_folder` e prima di `name`; in `_match` un file non documento con `path.startswith(name + "/")` dà `("dir", name)` prima delle altre forme;
- **decisione 3**: `fragments.ALLOWABLE_PREFIXES`, `Fragment.allow_prefixes`, la chiave `[detect] allow_prefixes` in `_parse` (lista di stringhe, ognuna tra le ammissibili); `init._excluded(allow)`; `allow=()` in `_match`, `concrete_for`, `_concrete_paths`, `_is_detectable`; `detect_files` con `allow=fragment.allow_prefixes`; in `profile_blocks` i candidati filtrati con i prefissi che nessun frammento caricato ammette, poi per ogni frammento i candidati meno `_excluded(fragment.allow_prefixes)` per i file che lo accendono, per lo `skip` del rilevamento e per la riga «lo accendono»;
- **decisione 4**: `protected.is_tollgate_file` come primo controllo di `_match` e nel filtro dei candidati; `_tollgate_negations(paths)` con il rappresentante `t.lstrip("/").replace("*", "x")` e `globs.match_any`; le negazioni in coda ai percorsi ordinati nella proposta; in `_drift` una riga «aggiungi in coda a paths» per ogni negazione di `_tollgate_negations([*paths, *proposed])`;
- **runtime invariato**: `profiles.py` e `globs.py` non sono toccati.

Il frammento candidato è `sonda-preflight/ci.toml` (pattern nell'ordine `.github/workflows/**`, `.github/actions/**`, `**/.gitlab-ci.yml`, `scripts/ci/**`; `[detect] allow_prefixes = [".github/workflows/", ".github/actions/"]`, `keep_paths = true`; `min_level = "L2"`, `final_specialist = "tollgate:final-security"`, la `checklist` del Task 4 Step 3a). La sonda dei casi (`sonda-preflight/sonda_k.py`) usa una radice temporanea con i sette frammenti (i sei veri più il candidato), una skill finta approvata e gli agenti finti per ciascuno, e confronta la proposta **in ordine** (non ordinata), il runtime di **ogni** file del caso e gli attivi dove la tabella li scrive.

### 7.2 Primo giro: i 42 casi K e le righe P36, S25, S44

Esito completo in `sonda-preflight/esito-k-giro1.txt`. Riassunto (NW = `!.github/workflows/tollgate-*.yml`, NA = `!.github/actions/tollgate-*/**`):

| Caso | Esito | Proposta ottenuta | Runtime, attivi ottenuti |
|---|---|---|---|
| K1 | come in tabella | ci: `.github/workflows/**`, NW | `ci.yml` → ci |
| K2 | come in tabella | ci: `.github/workflows/**`, NW | tutti e due → ci; attivi su `tollgate-guard.yml`: nessuno |
| K3 | come in tabella | nessun blocco | nessuno |
| K4 | come in tabella | ci: `.github/workflows/**`, NW | `tollgate-extra.yaml` → ci (attivo: ci) |
| K5 | come in tabella | ci: `.github/actions/**`, NA | ci |
| K6 | come in tabella | nessun blocco | nessuno |
| K7 | come in tabella | ci: `.github/actions/**`, NA | tutti e due → ci; `Dockerfile` attivi: ci |
| K8 | come in tabella | ci: `/.gitlab-ci.yml` | ci |
| K9 | come in tabella | ci: `services/api/.gitlab-ci.yml` | ci |
| K10 | come in tabella | ci: `scripts/ci/**` | ci |
| K11 | come in tabella | nessun blocco | nessuno |
| K12 | come in tabella | backend: `scripts/ci/routes/**`; ci: `scripts/ci/**` | backend; attivi backend, ci |
| K13 | come in tabella | ai: `scripts/ci/review.py`; ci: `scripts/ci/**` | ai; attivi ai, ci |
| K14 | come in tabella | ci: `scripts/ci/**`; database: `**/*.sql` | ci; attivi ci, database |
| K15 | come in tabella | ci: `scripts/ci/**`; security: `scripts/ci/security/**` | security; attivi ci, security |
| K16 | come in tabella | nessun blocco | nessuno |
| K17 | come in tabella | ci: `.github/workflows/**`, NW | `README.md` → ci |
| K18 | come in tabella | nessun blocco | nessuno |
| K19 | come in tabella | nessun blocco | nessuno |
| K20 | come in tabella | nessun blocco | nessuno |
| K21 | come in tabella | ci: `.github/workflows/**`, NW; infra: `/infra/**` | `pipeline.yml` → infra; `deploy.yml` → ci |
| K22 | come in tabella | nessun blocco | nessuno |
| K23 | come in tabella | ci: `.github/actions/**`, NA | ci |
| K24 | come in tabella | ci: `.github/workflows/**`, NW; security: `src/auth/**` | `security.yml` → ci; `x.ts` → security |
| K25 | come in tabella | ci: `scripts/ci/**`; security: `scripts/ci/middleware.ts` | security; attivi ci, security |
| K26 | come in tabella | ci: `.github/actions/**`, NA | ci |
| K27 | come in tabella | nessun blocco | nessuno |
| K28 | come in tabella | ci: `scripts/ci/**`; infra: `scripts/ci/Dockerfile` | infra; attivi ci, infra |
| K29 | come in tabella | ci: `scripts/ci/**` | ci |
| K30 | come in tabella | ai: `scripts/ci/agents/**`; ci: `scripts/ci/**` | ai; attivi ai, ci |
| K31 | come in tabella | backend: `scripts/ci/api.ts`; ci: `scripts/ci/**` | backend; attivi backend, ci |
| K32 | come in tabella | ci: `.github/workflows/**`, NW | `notes.yml` → ci |
| K33 | come in tabella | ci: `scripts/ci/**`; database: `/supabase/**` | `index.ts` → database; `x.sh` → ci |
| K34 | come in tabella | ci: `scripts/ci/**`; frontend: `scripts/ci/components/**` | frontend (attivi ci, frontend: la tabella non li scrive) |
| K35 | come in tabella | ci: `scripts/ci/**`; frontend: `**/*.tsx` | ci (attivi ci, frontend: la tabella non li scrive) |
| K36 | come in tabella | (solo runtime, blocchi a mano) | `tollgate-guard.yml` → ci; attivi ci, infra |
| K37 | come in tabella | (solo runtime) | `.github/actions/tollgate-x/action.yml` → ci; attivi ci, infra |
| K38 | come in tabella | (solo runtime) | `deploy.yml` → ci; attivi ci, infra |
| K39 | come in tabella | (solo runtime) | `tollgate.toml` → nessuno; attivi nessuno |
| K40 | come in tabella | ci: `.github/workflows/**`, NW | tutti e due → ci |
| K41 | come in tabella | ci: `infra/.gitlab-ci.yml`; infra: `/infra/**` | `main.tf` → infra; `.gitlab-ci.yml` → ci; attivi ci, infra |
| K42 | come in tabella | ci: `.github/workflows/**`, NW; frontend: `**/*.css` | `a.css` → frontend; `x.css` → ci; attivi ci, frontend |

**42 casi K su 42 come in tabella.** In più:

- la frase sotto la tabella (P:107): con il blocco proposto su un albero con workflow, azioni e `scripts/ci/` (`paths = [".github/actions/**", ".github/workflows/**", "scripts/ci/**", NW, NA]`: i percorsi ordinati, poi le negazioni nell'ordine di `TOLLGATE_FILES`) `active_profiles` è vuoto su `.github/workflows/tollgate-guard.yml`, `.github/workflows/tollgate-run.yml`, `.github/actions/tollgate-x/action.yml`, `.github/tollgate/VERSION` e `tollgate.toml`, uno per uno e tutti insieme (il PR di `init --update`): **torna**;
- **P36** (attesa nuova): proposta `frontend: **/*.css, **/*.tsx` e `ci: .github/actions/**, NA`; a runtime `.github/actions/a/index.css` → ci, gli altri cinque file → frontend (`.github/tollgate/x.css` compreso): **come dice la decisione 5**;
- **S25** (attesa nuova): proposta `ci: .github/workflows/**, NW`; `.github/workflows/security/a.yml` → ci, gli altri tre senza profilo: **come dice la decisione 5**;
- **S44** (attesa nuova): proposta `security: .github/security/**` e `ci: .github/workflows/**, NW`; `.github/workflows/security.yml` → ci: **come dice la decisione 5**;
- **Q18** e **P16** con le attese di oggi: **invariate** (Q18: `database: **/*.sql`, senza negazioni, e `.github/tollgate/x.sql` → database a runtime; P16: nessun blocco).

Poi `python3 -B -m unittest tests.test_init tests.test_fragments tests.test_profiles` sulla copia simulata con il frammento candidato e **senza** la skill finta (`sonda-preflight/giro1-tre-moduli.log`): **368 test, 6 rossi, esattamente i 6 della decisione 5**:

```
FAIL: test_real_precedence_p36 (tests.test_init.FrontendPrecedenceTest.test_real_precedence_p36)
FAIL: test_real_trees_light_no_profile (tests.test_init.ProfileBlocksTest.test_real_trees_light_no_profile) [file spinti dalla CLI]
FAIL: test_real_precedence_s25 (tests.test_init.SecurityPrecedenceTest.test_real_precedence_s25)
FAIL: test_real_precedence_s44 (tests.test_init.SecurityPrecedenceTest.test_real_precedence_s44)
FAIL: test_load_rejects_other_pattern_forms (tests.test_fragments.FragmentsTest.test_load_rejects_other_pattern_forms) (pat='src/ai/**')
FAIL: test_parse_pattern_rejects (tests.test_fragments.FragmentsTest.test_parse_pattern_rejects) (pat='src/x/**')
```

### 7.3 Primo giro, in più: i Task 1, 2 e 3 simulati **senza** il frammento

Per provare gli Step 4 dei Task 1-3 («nessun altro rosso» prima che il frammento esista) la copia simulata ha ricevuto anche il Task 3 (`sonda-preflight/simula3.py`: `ci_globs` con `.github/actions/**`, `VERSION` e `plugin.json` a `0.4.0`, le otto coppie in `_GH_WRITE`, `("glab",)` in `_DEFAULT_EFFECTS`, l'alternativa di `gh` in `_TEXT_EFFECTS`) e il frammento candidato è stato tolto.

- **Decisione 19** (`sonda-preflight/sonda_t3.py`, uscita in `esito-task3.txt`; le righe di comando sono solo stringhe passate a `bash.effect_reason` e `bash.text_effect`, nessun comando è stato lanciato): **0 differenze dalle attese del Task 3**. Le otto scritture danno «gh in scrittura» da sole e con `-R o/r` prima, anche come testo con un apice non chiuso; `gh run list`, `gh run view 1`, `gh variable list`, `gh cache list`, `gh workflow view ci.yml` danno `None` nei due modi; `glab ci run`, `glab ci list`, `glab variable set X 1` danno «effetto esterno: glab», e lo stesso dietro `npx`, un percorso o `env` (la voce entra da sola in `launcher_candidates` e in `_TEXT_EFFECTS`).
- I moduli scelti (27 moduli, `giro1-task123-senza-frammento.log`): 1.426 test, **4 rossi, tutti attesi**: `test_load_rejects_other_pattern_forms` (`src/ai/**`) e `test_parse_pattern_rejects` (`src/x/**`), che il Task 1 sposta; `test_version_is_0_3_0` e `test_version_in_docs_matches`, che il Task 3 cambia. `tests.test_layers` verde.

- `_tollgate_negations` simulata sui casi del Task 2 Step 1 (`esito-negazioni.txt`): `[".github/workflows/**"]` → NW; `[".github/actions/**"]` → NA; `["scripts/ci/**"]` → niente; `["**/*.yml"]` → NW soltanto; il blocco con NW già in coda → niente; `[".github/workflows/**", NW, ".github/**"]` → NW (più NA e `!.github/tollgate/**`, che `.github/**` copre: il test del piano chiede solo che NW ci sia, e regge); `["/*.toml"]` → `!/tollgate.toml`; `["**/*.css", "**/*.sql", "**/*.tsx"]` → niente (Q18 e P36 non ricevono negazioni: torna con la decisione 4).

## 2. La tabella «Fatti verificati» contro il codice di `main`

Ogni riga è stata riaperta sul codice. «Torna» = il fatto e le righe citate corrispondono; dove una riga è spostata c'è la riga vera.

| N. | Fatto (in breve) | Esito | Riga vera, note |
|---|---|---|---|
| 1 | Quattro forme di pattern; `[detect]` con `content`, `exclude`, `keep_paths` | torna | `fragments.py:16-23` (forme), `:17` `_SEGMENT`, `:39-45` `parse_pattern`, `:95` chiavi di `[detect]`, `:106-114`. Sulla copia: `.github/workflows/**` e `scripts/ci/**` oggi sono rifiutati (`FragmentError`) |
| 2 | `init.EXCLUDED_PREFIXES` e dove vale | torna | `init.py:37-38`; `_match` `:213-238` (lo scarto ai `:217-219`); `_is_detectable` `:266-269`; candidati `:377`; `skip` `:382` |
| 3 | Percorsi concreti, precedenza, ordine alfabetico dei blocchi | torna | `init.py:213-263`; `profiles.py:23` `_score`, `:28` `vertical_for`; `globs.py:34`, `:173` |
| 4 | `globs.match` falso per `!…`; `match_any` applica le negazioni; `vertical_for` le ignora, `active_profiles` le rispetta | torna | `globs.py:150`, `:161`; `profiles.py:28-38`, `:40-43`. Provato dal vivo con K36-K39 |
| 5 | `protected.TOLLGATE_FILES`, `is_tollgate_file`, `install.files` | torna | `protected.py:8-9`, `:18`; `install.py:12-14`, `:86-98` |
| 6 | Profili attivi nel gate, `is_work`, ramo `tollgate-config/<versione>`, comandi dei profili attivi in `run` | torna | `evaluate.py:84-90`, `:191-196`, `:562-568`, `:725-735`; `guard.py:47-55`; `init.py:573`, `:781`; `run.py:112` |
| 7 | guard sui workflow del progetto | torna | `workflows.py:7`, `:8`, `:39`, `:194`; `guard.py:57-60`; spec 9.2 (`S:1234`, `S:1245`) |
| 8 | `ci_globs` predefinito, `ci_changed`, deroga in attesa, `open-pr` | torna, **una riga spostata** | `config.py:62`; `testguard.py:223-224`; `diffcheck.py:36`; `evaluate.py:516`; `openpr.py:348`. La riga 1461 della spec è nella sezione **11.4** (l'esempio di `tollgate.toml`), non nella 8.2: la 8.2 (`S:965-991`) dice solo «CI modificata» (`S:982`). Vedi D6 |
| 9 | `verdicts.is_blocking` e le regole note | torna | `verdicts.py:79`, `:96-101`; `task_verdict.py:54`, `:60-62`; `apply.py:120-121`; `reviews.py:171` |
| 10 | Specialisti in L2, `checklist` nel brief, `final_specialist` solo se l'agente esiste, sezione «Area `security`» senza condizioni | torna | `finalreview.py:117` (`final_specialists`), `:205-218` (`_final_brief`; `mine` e `checklists` ai `:207-211`); `brief.py:283-298`, `:328-329`; `config.py:111`; `init.py:310-312` (`_agent_exists`); `final-security.md:34-38` |
| 11 | `dod` senza veto, frammenti con `dod = []` e `commands = {}` | torna | `runner.py:60-70`; `infra.toml:41-45`; `database.toml:38-42`. I frammenti veri sono **sei** (`ai`, `backend`, `database`, `frontend`, `infra`, `security`) |
| 12 | `uncounted` rosso salvo `allow_no_tests` o `approve unverified-tests` | torna | `runner.py:73-83`, `:92-94`; `evaluate.py:262-266`, `:312-320`; `finishcheck.py:118-119`; `docs/profili/infra.md:86` |
| 13 | `tests/test_manifest.py`: `AREAS`, `FINAL_AREAS`, i test nominati; `test_version_in_docs_matches` | torna | `test_manifest.py:9-11`; `test_version_is_0_3_0` è a `:96-100` (fuori dagli intervalli citati); `:184-300`; `:450-480`; `tests/test_docs.py:473-480` |
| 14 | Paragrafo delle aree uguale nei tre revisori finali; elenco in `finding-verifier` | torna | `final-reviewer.md:38`, `final-database.md:44`, `final-security.md:44` (md5 uguale); `finding-verifier.md:13` |
| 15 | `READONLY_TYPES` e `readonly_agents` allineati agli agenti | torna | `hooks/run:61` (commento `:56-60`); `config.py:78`; `tests/test_wrapper.py:274` |
| 16 | Effetti esterni: `_GH_WRITE`, `_DEFAULT_EFFECTS`, `_TEXT_EFFECTS`, laboratorio dei test | torna | `bash.py:984-1016`, `:1301-1304`, `:1359-1381`, `:1636-1637`, `:1704-1706`; `tests/test_check_effects.py:95-118`; `tests/test_bash.py:152` (`EffectsTest`) |
| 17 | Pagine approvate che dicono il contrario | torna | `docs/profili/infra.md:45`, `:106`; `docs/profili/frontend.md:146`. In più `tests/test_rules_infra.py:339` vuole nella pagina di `infra` «`.github/workflows/`… non accend»: la pagina non si tocca in C3, il test resta verde |
| 18 | Un solo workflow nel repo; progetti di prova sotto `spikes/<fetta>/flow/` | torna | `git ls-files .github` → `.github/workflows/ci.yml`; `spikes/c2/flow/`, `spikes/c2/input/` |
| 19 | `spikes/run-b1-flow.sh`: valori di `B1_FLOW_CASE`, `solo_l2`, caso `security` | torna | `:65` (`CASE`), `:74` (`OUT` di `security`), `:141-153` (caso `security`), `:190` (valori ammessi), `:554` (`solo_l2`), `:564-570` (`libero`) |
| 20 | `VERSION = "0.3.0"`, cambiata col gate | torna | `__init__.py:3`; `git log -G'^VERSION = '`: `347a728` (P1), `8f92827` (P5, 0.2.0), `31b032f` (C5, 0.3.0) |
| 21-31 | Permessi del token, `pull_request` da fork, regola predefinita su `pull_request_target`, azioni di terzi e lockfile, iniezione di script, runner self-hosted, cartella dei workflow, azioni del progetto, `actions/checkout`, GitLab, actionlint | **pagina: non verificata qui** | Niente rete. Dal codice si conferma solo che `gate/workflows/PINS` ha `actions/checkout v7.0.1` con il suo SHA (serve a `test_real_flow_case_ci_checkout_pin_matches_pins` del Task 8) |

## 3. Confronto piano / codice: quello che non torna, riga per riga

Ogni nome, firma e riga dei Task 1-10 è stato cercato nel codice. Qui sotto solo ciò che **non** torna o che il piano lascia implicito; il resto torna (nomi dei test da modificare: tutti esistono; nomi dei test nuovi: nessuno coincide con un test esistente, controllati 16 nomi a campione con `/usr/bin/grep`).

| Task | Cosa dice il piano | Cosa c'è nel codice | Correzione proposta | Conflitto |
|---|---|---|---|---|
| 1 | cambia il commento «Le quattro forme» di `fragments.py` | il messaggio d'errore di `_parse` nomina le quattro forme (`fragments.py:93-94`) e `tests/test_fragments.py:234-240` (`test_parse_error_message`) lo fissa per intero; anche `Pattern.kind` (`:35`) e la docstring di `parse_pattern` elencano le forme | il Task 1 nomina il messaggio e il test tra i file da cambiare | D1 |
| 1 | `_match` per `root_path`: `path.startswith(name + "/")` dà `("dir", name)` | `_match` oggi (`init.py:213-238`) scorre i pattern nell'ordine del frammento; con il frammento candidato l'ordine dei pattern non cambia l'esito (42 casi) | nessuna | — |
| 2 | il filtro dei candidati scarta i file di tollgate | i file trovati **per contenuto** (`found`, `init.py:393-394`) non vengono dai candidati ma da `detected`, e `_is_detectable` (`:264-274`) non guarda `is_tollgate_file` | una riga in più nel Task 2 (filtro di `found`), con un test | D2 |
| 2 | `test_update_keeps_negations_without_drift` | provato: `config.load_config_text` carica un blocco con le negazioni, e una seconda corsa sul blocco proposto non dà righe né testo (`esito-deriva.txt`, casi 1 e 2) | nessuna | — |
| 3 | «alla voce `waiver <id>`… e alla voce `effect <id>`» di `comandi.md` | è **una** voce sola: «- `waiver <id>` e `effect <id>`: …» (`docs/uso/comandi.md:71`) | le due frasi vanno nella stessa voce (o la voce si divide in due): lo decide chi scrive, il test del Task 3 non la fissa | — (precisazione) |
| 3 | Step 4: «i test che contano le violazioni su alberi con `.github/actions/` si aggiornano» | **non ce n'è nessuno**: `.github/actions/` compare solo in `tests/test_init.py` e `tests/test_workflows.py`, che non passano da test-guard; `tests/test_testguard.py:7` ha il suo `ci_globs` esplicito. Con il Task 3 simulato i soli rossi sono i due della versione | la frase resta come cautela; non c'è niente da aggiornare | — |
| 3, 10 | «spec 8.2 (riga 1461)» | la riga 1461 è nell'esempio di `tollgate.toml` della **11.4**; la 8.2 (`S:965-991`) dice «CI modificata» (`S:982`) senza i percorsi | il Task 10 tocca tutte e due: `S:1461` (11.4) e la frase della 8.2 | D6 |
| 4 | `CiPrecedenceTest` con `check = FrontendPrecedenceTest.check` e `check_active = SecurityPrecedenceTest.check_active` | esistono (`tests/test_init.py:1342`, `:1924`); `_real_fragments_root` (`:680`) carica i frammenti veri con skill finte approvate, quindi il frammento `ci` vale nei test delle precedenze dal Task 4, prima dell'approvazione: torna con il piano (P36, S25, S44 e «file spinti dalla CLI» cambiano nel Task 4) | nessuna | — |
| 4 | `test_real_repo_workflows_unchanged` con `git ls-files .github/workflows` | la suite gira in un worktree git; `tests/test_b1_scripts.py:517` usa già `git -C ROOT ls-files` | nessuna | — |
| 6 | la frase «I file in `.github/workflows/` e `.github/actions/` non accendono nessun profilo» e «lo fa solo `security`» | ci sono tutte e due, parola per parola, in `docs/uso/comandi.md:129` | nessuna | — |
| 7 | i test `test_real_ci_*` di `tests/test_finalreview.py` «frammento vero proposto da `init`» | l'helper `real_toml` (`tests/test_finalreview.py:137-157`) copia `agents/{implementer,reviewer,final}-<area>.md`: per `ci` il file `final-ci.md` non esiste (lo specialista è `final-security`) | il Task 7 dice come si adatta l'helper | D3 |
| 7 | `description` di `final-security` «sicurezza e workflow»; frase di condizione in testa a «Area `security`» | `test_area_agents_derive_from_generic` vuole `\bsecurity\b` nella `description`; `test_area_agents_name_area_rules` (`tests/test_manifest.py:236-300`) vieta nella sezione d'area di uno specialista le frasi sul report e gli id fuori posto | due righe di vincolo nel brief di chi scrive | D4 |
| 7 | «`specialist_profiles=mine` per gli specialisti (vuoto per `final-reviewer`)»; campo «predefinito vuoto» | per `final-reviewer` `mine = names` (`finalreview.py:208`): le voci «`<profilo>`: <testo>» cambiano anche il brief del revisore generale; `FinalBrief` (`brief.py:283-298`) non ha predefiniti, `role` è l'ultimo campo; `_bullets([])` (`brief.py:27`) rende «(nessuno)» | il campo va in coda con `field(default_factory=list)` e la sezione si rende solo se la lista non è vuota | D5 |
| 8 | «i test dei casi `database` e `security` restano verdi» | `tests/test_b1_scripts.py:2307` fissa la frase di `solo_l2` «…esiste solo con B1_FLOW_CASE=database o B1_FLOW_CASE=security» (`spikes/run-b1-flow.sh:554`; la stessa frase è nell'uso, `:5`, `:727`) | il Task 8 dice se la frase cambia e nomina il test | D7 |
| 8 | i test «sul modello dei test del caso `security`» | l'helper della sorgente finta (`tests/test_b1_scripts.py:505-527`) copia `templates/` intera ma solo le skill elencate: senza `skills/rules-ci` il caso `ci` non propone niente | il Task 8 aggiunge `skills/rules-ci` e `ci_approved` all'helper | D8 |
| 8 | `flowreg.py` «titolo della skill `rules-ci`» | `AREA_TITLES` (`spikes/b1/flowreg.py:30-31`) è una tupla fissa di titoli «# Regole <area> (versione 1)» | si aggiunge «# Regole ci (versione 1)»; il titolo della skill (Task 4, `test_has_title`) deve avere quella forma | — (torna, da tenere allineato) |
| 8 | caso `ci` «come il caso `security`» | `PROPOSE`/`SERVICES` (`:156`), `DEPLOY_CLIS` del caso (`:178`), `OUT` (`:74`), l'elenco dei valori ammessi (`:190`), `solo_l2` (`:554`) sono cinque punti separati con il nome del caso scritto a mano | nessuna: sono i punti da toccare, elencati qui per chi implementa | — |

## 4. Coppie di task: chi produce, chi consuma

| Produce → consuma | Cosa passa | Campo **Interfaces** | Esito |
|---|---|---|---|
| 1 → 2 | `_match(path, patterns, exclude=(), allow=())`, `_excluded(allow)`, `profile_blocks` e `_drift` con `allow` | 1 Produces, 2 Consumes | torna: simulati insieme, `is_tollgate_file` come primo controllo di `_match` non cambia nessun test del Task 1 |
| 1 → 4 | `Pattern(kind="root_path")`, `Fragment.allow_prefixes`, `ALLOWABLE_PREFIXES` | 1 Produces, 4 Consumes | torna: il frammento candidato si carica e dà i 4 pattern `root_path`, `root_path`, `name`, `root_path` |
| 2 → 4 | `_tollgate_negations`, negazioni in coda alla proposta | 2 Produces, 4 Consumes | torna: 42 casi su 42, ordine compreso |
| 2 → 3 | la frase della pagina `emergenze-e-aggiornamenti.md` sulle negazioni | solo testo | torna (il Task 3 viene dopo il 2) |
| 3 → 5, 9 | `ci_globs` con le azioni, `0.4.0`, comandi della CI tra gli effetti | 3 Produces | torna: la pagina (Task 5) li nomina; nella prova (Task 9) la deroga nasce dal workflow, che è già in `ci_globs` oggi |
| 4 → 5, 6 | skill senza `approved`, frammento, `RulesCiTest` | 4 Produces | torna |
| 4 → 7 | almeno una regola sul report e una sul diff (`test_has_report_and_diff_rules`) | 4 Step 1 | torna con `test_area_agents_name_area_rules` (`tests/test_manifest.py:236-300`) |
| 6 → 7 | skill approvata: `init` propone il blocco, i test `test_real_ci_*` | 7 Consumes | torna; con il rinvio (decisione 16) il Task 7 non parte, e i test del Task 7 che usano la skill vera sarebbero rossi senza `approved` |
| 7 → 8 | `agents/implementer-ci.md`, `reviewer-ci.md`: `init` propone `agent`, `reviewer`, `final_specialist` solo se i file esistono (`init.py:310-312`); `proponi_profilo` in L2 vuole `final_specialist` e `checklist` (`spikes/run-b1-flow.sh:373-383`) | 8 Consumes | torna: `final-security.md` esiste già, la `checklist` è nel frammento |
| 7 → 9 | `specialist_profiles`, voce «`ci`: …» nel brief | 7 Produces | torna |
| 8 → 9 | `B1_FLOW_CASE=ci`, `sicurezza.txt` | 8 Produces | torna |
| 1-9 → 10 | nomi veri per spec, catalogo, piano principale | — | torna, con D6 |

## 5. Task per task

| Task | I test previsti reggono sul codice reale? | File toccati anche da altri task | Coerenza con gli altri task |
|---|---|---|---|
| 1 | Sì. Forme provate sulla copia: `.github/workflows/**`, `scripts/ci/**`, `a/b/c/**` → `root_path`; `server/**` → `root_folder`; `src/*/x/**`, `/src/x/**`, `src//x/**`, `a/../b/**`, `./a/b/**` rifiutati. Con i Task 1-3 simulati e senza frammento, 1426 test di 27 moduli: rossi solo `test_parse_pattern_rejects` (`src/x/**`) e `test_load_rejects_other_pattern_forms` (`src/ai/**`), che il Task 1 sposta, e i due della versione (Task 3). `tests.test_layers` verde: `fragments` non importa `init`, `init` non importa `hooks` né `checks`. Vedi D1 | `init.py` (2), `tests/test_init.py` (2, 4, 6, 7), `tests/test_fragments.py` (4, 6), `docs/uso/comandi.md` (2, 3, 4, 6, 7), `tests/test_docs.py` (2, 3, 6) | precede il 2 e il 4, che ne usano le firme |
| 2 | Sì. Deriva provata (`esito-deriva.txt`): seconda corsa senza righe; blocco a mano senza negazione → «aggiungi in coda a paths»; blocco `scripts/ci/**` più un workflow nuovo → il percorso e la negazione; albero di soli file di tollgate → «non proposto». `tests.test_gate_evaluate` verde sulla copia simulata. Vedi D2 | come il Task 1, più `tests/test_gate_evaluate.py` | usa le firme del Task 1; il 4 ne usa le negazioni |
| 3 | Sì. Decisione 19: 0 differenze (sezione 7.3). `ci_globs`: nessun test esistente conta violazioni su `.github/actions/`. Versione: rossi solo `test_version_is_0_3_0` e `test_version_in_docs_matches`, che il task cambia; le altre righe con `0.3.0` sono storia (`gestionale.md:47`, `:80`; `limiti.md:125`; `bacheche.md:174`, `:208`, `:214`, `:229`; `comandi.md:20`) e nessun test le guarda. `tollgate-config/{VERSION}` in `emergenze-e-aggiornamenti.md` è voluto da `tests/test_docs.py:473-480` | `config.py` (7), `tests/test_manifest.py` (7), `docs/uso/comandi.md`, `tests/test_docs.py`, `emergenze-e-aggiornamenti.md` (7 solo con la 0.4.1) | indipendente dal 4; viene dopo il 2 perché la pagina nomina le negazioni |
| 4 | Sì per frammento e precedenze (42 su 42; P36, S25, S44 e «file spinti dalla CLI» rossi come previsto). I test della skill non si possono provare (il file non esiste). `test_every_skill_documented` (`tests/test_docs.py:83-102`) diventa rosso appena esiste `skills/rules-ci/SKILL.md` senza la sezione di `comandi.md`: il task la scrive nello stesso commit | `tests/test_init.py`, `tests/test_fragments.py`, `docs/uso/comandi.md`, `skills/rules-ci/SKILL.md` e `ci.toml` (5, 6), `tests/test_rules_ci.py` (5, 6) | usa 1 e 2; fino al Task 7 il frammento nomina agenti che non esistono (come `security.toml` in C2): `init` non li propone (`init.py:310-312`) |
| 5 | Giudizio sul codice: i test sono sulla forma di `RulesSecurityPageTest`, che esiste (`tests/test_rules_security.py`) | `tests/test_rules_ci.py`, skill e frammento (solo con una fonte che non passa) | usa il 4 |
| 6 | `HintsTest.test_existing_workflow_violations_listed` (`tests/test_init.py:411`) diventa rosso con la skill approvata: confermato dal secondo giro (sezione 7.4) | `docs/uso/comandi.md`, `tests/test_init.py`, `tests/test_fragments.py`, `tests/test_docs.py`, `tests/test_rules_ci.py` | fermata dell'utente; il 7 parte solo dopo |
| 7 | Sì sulle firme; vedi D3, D4, D5. `test_readonly_list_matches_config_and_agents` (`tests/test_wrapper.py:274`) vuole `tollgate:reviewer-ci` in `hooks/run:61` e in `config.py:78` nello stesso commit dell'agente. `test_area_agents_derive_from_generic` vuole la parola `ci` nella `description` dei due agenti e `security` in quella di `final-security` | `config.py` (3), `tests/test_manifest.py` (3), `tests/test_init.py`, `docs/uso/comandi.md` | usa 4 e 6 |
| 8 | Sì sulle firme; vedi D7, D8. Nessun progetto di prova esistente ha file di CI del progetto: gli altri casi non accendono `ci` (sezione 6, punto «alberi») | `spikes/run-b1-flow.sh`, `spikes/b1/flowreg.py`, `tests/test_b1_scripts.py` (solo questo task) | usa 7 (gli agenti nella copia del plugin) |
| 9 | Non provabile qui (prova reale) | evidenze nuove | usa 8 |
| 10 | Solo documenti; vedi D6 | spec, catalogo, progetto, piano principale | ultimo |

### I paralleli

- **Revisione del Task 3 ∥ Task 4 Step 0 del controller: confermato.** Lo Step 0 scrive solo in `W/fonti/ci/` (fuori dai file tracciati) e non legge niente che la revisione del Task 3 possa cambiare; un giro di correzione del Task 3 tocca `config.py`, `bash.py`, le due pagine d'uso e i loro test, che lo Step 0 non usa.
- **Revisione del Task 5 ∥ preparazione della pagina breve: confermato, con una condizione.** La pagina breve nasce da `docs/profili/ci.md` e da `W/task-5-proposte.md`: se la revisione del Task 5 cambia la pagina o le proposte, la pagina breve si rifà sul testo corretto prima di mostrarla all'utente. Niente è condiviso in scrittura.

### I «mai in parallelo»

- **Task 1 e Task 2: confermato.** Cambiano le stesse funzioni di `init.py` (`_match`, `profile_blocks`, `_drift`), `tests/test_init.py`, la stessa sezione di `comandi.md` e `tests/test_docs.py`.
- **Revisione del Task 2 con il Task 4: confermato.** Una correzione del Task 2 cambia le negazioni o l'ordine della proposta, cioè le attese di `CiPrecedenceTest` e delle righe P36, S25, S44 che il Task 4 scrive; e tutti e due toccano `tests/test_init.py`.
- **Revisione del Task 7 con il Task 8: confermato.** Il Task 8 legge gli agenti del Task 7 (la proposta di `prepara` ha `agent`, `reviewer` e `final_specialist` solo se i file esistono) e il brief finale con le voci «`<profilo>`: <testo>»: una correzione del Task 7 cambierebbe le attese di `test_real_flow_case_ci_prepara_proposes_profile`.
- **In più, da tenere in fila:** Task 3 e Task 7 (tutti e due `config.py` e `tests/test_manifest.py`); ogni task che tocca `docs/uso/comandi.md` (1, 2, 3, 4, 6, 7).

## 6. I punti da guardare apposta, uno per uno

1. **Strati.** `init.py` importa già `tollgate_analysis` e `tollgate_gate`; `tests/test_layers.py:11` vieta a `tollgate_flow` solo `tollgate_hooks` e `tollgate_checks`, quindi `from tollgate_analysis import protected` è lecito. `fragments.py` (`tollgate_core`) non deve importare `init` (`tests/test_layers.py:82`): `ALLOWABLE_PREFIXES` sta in `fragments` e il confronto con `init.EXCLUDED_PREFIXES` è nel test, come dice il piano. `tests.test_layers` verde sulla copia simulata. **Nessun conflitto.**
2. **Chiamanti di `_match`, `concrete_for`, `_concrete_paths`, `_is_detectable`, `detect_files`, `_drift`.** Usati solo dentro `init.py` (e in `tests/test_init.py`, più `detect_files` in `tests/test_rules_security.py:363`, con la firma che non cambia); nessun uso in `bin/` fuori da `init`, né in `hooks/`, `spikes/`, `evals/`. I parametri nuovi hanno un predefinito: nessun chiamante si rompe. `profiles.py` e `globs.py` non cambiano (la simulazione non li tocca e i 42 casi tornano). **Nessun conflitto.**
3. **Chiamanti di `bash.effect_reason` e `text_effect`; test che contano gli effetti di `gh`.** Un solo chiamante fuori da `bash.py`: `bin/tollgate_checks/effects.py:116`, `:128`. Nessun test elenca per intero `_GH_WRITE`, `_DEFAULT_EFFECTS` o `_TEXT_EFFECTS`; `EffectsTest.test_not_effects` non contiene nessuno dei comandi nuovi; nessuna skill, agente, pagina d'uso o modello del gate dice a un agente di lanciare `gh run rerun|cancel|delete`, `gh workflow enable|disable`, `gh variable`, `gh cache` o `glab` (l'unico `gh run list` è in `tests/test_p5_scripts.py:291`, lettura). `tests.test_bash` e `tests.test_check_effects` verdi con la decisione 19 simulata. **Nessun conflitto.**
4. **Alberi dei test e progetti di prova (decisione 14).** File tracciati fuori dalle evidenze che corrispondono ai pattern di `ci`: **uno solo**, `.github/workflows/ci.yml` alla radice del repo di tollgate. Nessun `scripts/ci/`, nessun `.gitlab-ci.yml`, nessun `.github/actions/`, e nessun `.github/workflows/` sotto `spikes/*/flow/` o `evals/`. I repo di prova costruiti dai test e dagli script (`tests/flowkit.py:26`, `evals/_kit/scaffold.py:231`, `spikes/run-b1-flow.sh:438`) hanno solo `.github/workflows/tollgate-<nome>.yml` e `.github/tollgate/VERSION`: file di tollgate, mai proposti (provato: caso 6 di `esito-deriva.txt`). Quindi **nessun progetto di prova esistente accende `ci`** e nessun e2e cambia livello. I test del gate che cambiano un workflow del progetto (`tests/test_criteria_p4.py:275-276`, `spikes/p4/make_case.py:197`) usano un `tollgate.toml` senza blocco `ci`: il profilo non c'è. L'unico test che cambia è `HintsTest.test_existing_workflow_violations_listed` (Task 6). Le 845 voci sotto `docs/verifiche/evidenze/` sono evidenze ferme, non alberi letti da `init`.
5. **test-guard.** Nessun test conta violazioni su un albero con `.github/actions/`; `ci_globs` è letto in `testguard.py:223`, passato da `diffcheck.py:36`, e i test che lo nominano sono `tests/test_testguard.py:7` (valore esplicito, non il predefinito). Nel gate la voce `ci_waived_workflow` (`evaluate.py:904-917`) guarda solo i workflow del progetto (`_project_workflow`), non le azioni: un'azione cambiata con la deroga `ci` passa senza quella voce informativa. Non è un conflitto del piano (la decisione 8 non la promette); è scritto come D9, precisazione.
6. **Versione.** Fissano `0.3.0` come corrente: `tests/test_manifest.py:100`, `tests/test_docs.py:479`, `bin/tollgate_core/__init__.py:3`, `.claude-plugin/plugin.json:3`, `docs/uso/emergenze-e-aggiornamenti.md:13`. Storia, da non toccare: `gestionale.md:47`, `:80`, `limiti.md:125`, `bacheche.md:174`, `:208`, `:214`, `:229`, `comandi.md:20`; `tollgate-config/0.2.0` in `tests/test_gate_evaluate.py:1020`, `:1055` e in `spikes/run-p5-gate.sh` (nomi di rami di prova). `FINGERPRINT` è calcolato da `install.fingerprint(root / "bin")` (`install.py:33`, `:98`) a ogni corsa: nessun test ne fissa il valore (i moduli con `VERSION` simulata a `0.4.0` e `bash.py`, `config.py`, `init.py`, `fragments.py` cambiati sono verdi).
7. **`finalreview._final_brief` e i test che leggono la lista di controllo.** `tests/test_finalreview.py:127`, `:168` cercano il titolo «Lista di controllo dell'area» e sottostringhe del testo con `assertIn`; `tests/test_brief.py:315`, `:337` passano `checklists` già fatte a `FinalBrief`. Le voci «`<profilo>`: <testo>» non rompono nessuno dei due. Nessuno script di `spikes/` né `evals/` legge quella sezione. Vedi D5.
8. **`verdicts.is_blocking`.** Confermato sul codice (`verdicts.py:96-101`): una regola `R-…` fuori da `known_rules` è bloccante, quindi `test_security_rule_with_only_ci_active_is_blocking` documenta un fatto vero. Le regole note vengono dai profili attivi sul diff del task (`task_verdict.py:54`, `:60-62`).
9. **`spikes/run-b1-flow.sh`.** Il caso `security` è il modello giusto: `:141-153` (progetto, spec, piano, `PROFILE_AREA`, `PROFILE_FILE`, `START_LEVEL=L2`, `SLICES=1`), `:156` (`PROPOSE`, `SERVICES`), `:164-184` (`DISALLOWED` nelle quattro forme per ogni programma di `DEPLOY_CLIS`), `:178` (i programmi in più del caso), `:353-390` (`proponi_profilo`, che in L2 vuole `min_level = "L2"`, `final_specialist` e `checklist`), `:554` (`solo_l2`, che guarda `START_LEVEL` e non il nome del caso), `:638` (`modo_registra`). `sicurezza.txt` oggi non esiste in nessun punto dello script né di `flowreg.py`. Vedi D7, D8.
10. **`docs/uso/comandi.md`, sezione `/tollgate:init`.** È un solo paragrafo (riga 129). Le frasi che cambiano ci sono tutte: «quattro forme… per le prime due… per la terza… per l'ultima» (Task 1), «I file in `.github/workflows/` e `.github/actions/` non accendono nessun profilo.» e «lo fa solo `security`» (Task 6). Nessun test di `tests/test_docs.py` fissa oggi quelle frasi; `tests/test_rules_infra.py:339` cerca «`.github/workflows/`… non accend» nella **pagina di `infra`**, non in `comandi.md`. `test_every_skill_documented` (`tests/test_docs.py:83-102`) vuole la sezione `### \`/tollgate:rules-ci\`` appena la skill esiste, senza «Argomenti:» se la skill non ha `argument-hint` e senza «solo l'utente» se il modello può lanciarla.
11. **`hooks/run` e `readonly_agents`.** `READONLY_TYPES` (`hooks/run:61`) e `config.DEFAULTS["review"]["readonly_agents"]` (`config.py:78-86`) hanno gli stessi quattordici tipi `tollgate:…` (in `config` c'è in più `Explore`); `test_readonly_list_matches_config_and_agents` (`tests/test_wrapper.py:274`) li confronta con gli agenti senza `Edit` né `Write`: `tollgate:reviewer-ci` va aggiunto in tutti e due nello stesso commit dell'agente, come dice il Task 7 Step 2. `implementer-ci` no (scrive).

## 8. Conflitti

Nessun conflitto di gravità **A** e nessuno di gravità **M**, né dalle letture né dai due giri della sonda. Tutti quelli sotto sono **B** (precisazioni): nessuno blocca un task, ognuno evita un rosso non previsto o un giro di revisione in più. Il secondo giro (sezione 7.4) non ne aggiunge.

### D1 (B) — Task 1: il messaggio d'errore delle forme e il test che lo fissa

- **Dove:** `P:211` (Files del Task 1: «anche il commento «Le quattro forme»»); `bin/tollgate_core/fragments.py:93-94`, `:35`, `:39-45`; `tests/test_fragments.py:234-240` (`test_parse_error_message`), `:228-232`.
- **Cosa:** il messaggio di `_parse` dice «i pattern di paths devono avere la forma `**/<cartella>/**`, `<cartella>/**`, `**/<nome-file>` o `**/*.<estensione>`» e `test_parse_error_message` lo confronta per intero. Con la quinta forma il messaggio è incompleto; se chi implementa lo aggiorna (come chiede il senso del task), quel test diventa rosso e il piano non lo nomina («nessun altro rosso»).
- **Proposta di ruling:** il Task 1 aggiorna il messaggio con la quinta forma (per esempio «…, `<cartella>/**`, `<cartella>/<cartella>/**`, `**/<nome-file>` o `**/*.<estensione>`», tenendo `**/*.<estensione>` in coda perché `test_load_rejects_other_pattern_forms` lo cerca), il commento di `Pattern.kind` e la docstring di `parse_pattern`, e aggiorna `test_parse_error_message` nello stesso commit. **Costo se sbagliata:** nessuno sul comportamento; un messaggio lasciato a quattro forme direbbe all'utente che `scripts/ci/**` non è ammesso mentre lo è.

### D2 (B, tocca i **file di tollgate**) — Task 2: i file trovati per contenuto non passano dal filtro

- **Dove:** `P:105` (decisione 4, punto (a)); `P:242` (Task 2 Step 3); `bin/tollgate_flow/init.py:264-274` (`_is_detectable`), `:393-394` (`found`).
- **Cosa:** la decisione 4 dice che «la proposta non nasce mai da un file di tollgate». Il Task 2 mette `is_tollgate_file` in `_match` e nel filtro dei candidati; ma i file rilevati **per contenuto** (`found`) arrivano da `detected`, non dai candidati, e `_is_detectable` scarta solo i prefissi. Un frammento con `allow_prefixes = [".github/actions/"]` **e** dei marcatori `content` proporrebbe il percorso esatto di un sorgente sotto `.github/actions/tollgate-x/`, e `_tollgate_negations` non lo negherebbe (il rappresentante `.github/actions/tollgate-x/xx` non è quel file). Oggi non succede: `ci` non ha `content`, e nessun altro frammento ammette prefissi.
- **Proposta di ruling:** nel Task 2 Step 3 il filtro di `found` (`init.py:393-394`) scarta anche `protected.is_tollgate_file(f)`, con un test in più (`test_detected_tollgate_file_is_not_proposed`: frammento finto con `allow_prefixes` e `content`, `detected` dato dal test con un file sotto `.github/actions/tollgate-x/`). Una riga di codice. **Costo se sbagliata:** nessuno oggi; senza, la frase della decisione 4 è vera solo finché nessun frammento con `allow_prefixes` ha marcatori.

### D3 (B) — Task 7: l'helper `real_toml` non regge il profilo `ci`

- **Dove:** `P:334` (Step 1: `test_real_ci_specialist_in_l2`, `test_real_ci_only_final_brief_has_ci_checklist_only`, `test_real_ci_and_security_one_specialist_two_checklists`, `test_real_ci_specialist_not_in_l1`); `tests/test_finalreview.py:137-157`.
- **Cosa:** `real_toml(areas, files)` copia `agents/implementer-<area>.md`, `reviewer-<area>.md` e `final-<area>.md`. Per `ci` il terzo non esiste (lo specialista è `final-security`): `shutil.copy` solleva `FileNotFoundError`. E con il solo `ci` nella lista `agents/final-security.md` non verrebbe copiato, quindi `init` non proporrebbe `final_specialist` (`init.py:310-312`).
- **Proposta di ruling:** il Task 7 adatta l'helper: copia `final-<area>.md` solo se esiste e, per ogni area, il file dell'agente che il frammento dichiara in `final_specialist`. Il nome del file del brief resta `final-<n>-security.md` anche con il solo `ci` attivo (`finalreview._area`): i test nuovi lo leggono con quel nome. **Costo se sbagliata:** quattro test del Task 7 in errore al primo lancio; si vede subito.

### D4 (B) — Task 7: vincoli dei test esistenti sul testo di `final-security` e dei due agenti

- **Dove:** `P:336` (Step 3: `description` «sicurezza e workflow», frase di condizione in testa a «Area `security`»); `tests/test_manifest.py:200-228` (`test_area_agents_derive_from_generic`), `:236-300` (`test_area_agents_name_area_rules`).
- **Cosa:** (a) `assertRegex(description, r"\b<area>\b")`: la `description` di `final-security` deve tenere la parola `security`, quelle di `implementer-ci` e `reviewer-ci` la parola `ci` da sola (non basta «CI» maiuscolo, né «workflow»); (b) nella sezione «Area `security`» di `final-security` l'insieme degli id `R-SECURITY-NN` nominati deve restare uguale alle regole giudicate sul diff, deve esserci **una sola** frase con «si giudicano sul diff» e nessuna con «si giudicano sul report»: la frase di condizione nuova non deve contenere né quelle parole né id numerati (va bene `R-SECURITY-…` con i puntini); (c) la sezione finisce al primo `\n## ` successivo: «## Area `ci`» subito dopo la chiude correttamente; (d) per `implementer-ci` e `reviewer-ci` il test vuole una frase sul report e una sul diff con gli id esatti, più «WebFetch», «dati non fidati», «senza modifiche», «si segnala una volta sola» nel revisore, come per le altre aree.
- **Proposta di ruling:** le quattro righe entrano nel brief di chi scrive le sezioni (Fable) come vincoli; nessun cambio al piano. **Costo se sbagliata:** un giro di correzione sul testo degli agenti.

### D5 (B) — Task 7: `specialist_profiles` e le voci «`<profilo>`: <testo>»

- **Dove:** `P:164` (decisione 10); `P:336` (Step 3); `bin/tollgate_flow/finalreview.py:205-218`; `bin/tollgate_analysis/brief.py:27`, `:283-298`, `:328-329`.
- **Cosa:** (a) `FinalBrief` è una dataclass senza predefiniti con `role` in coda: «predefinito vuoto» vuol dire campo in coda con `field(default_factory=list)`, altrimenti i chiamanti e `tests/test_brief.py:315`, `:337` si rompono; (b) `_bullets([])` rende «(nessuno)»: la sezione «## Profili attivi con questo specialista» va resa solo con la lista non vuota, come già fa la lista di controllo (`brief.py:328`); (c) per `final-reviewer` `mine = names` (`finalreview.py:208`): le voci «`<profilo>`: <testo>» compaiono anche nel brief del revisore generale. I test esistenti cercano sottostringhe (`tests/test_finalreview.py:94`, `:127-128`, `:168-169`, `:189-195`) e restano verdi.
- **Proposta di ruling:** (a) e (b) come scritto; (c) va bene così e il report del Task 7 lo dice (il revisore generale vede di quale profilo è ogni voce). **Costo se sbagliata:** per (a) rossi immediati in `tests.test_brief`; per (b) un brief del revisore generale con una sezione «(nessuno)», che `test_reviewer_brief_has_no_specialist_profiles` prende.

### D6 (B) — Fatti verificati e Task 10: la riga 1461 della spec è nella 11.4

- **Dove:** `P:26` («spec 8.2 (riga 1461), 8.3»); `P:378` (Task 10 Step 1: «8.2 (`ci_globs` con `.github/actions/**`, riga 1461)»); `S:965-991` (8.2), `S:982`, `S:1406`, `S:1461`.
- **Cosa:** `ci_globs = [".github/workflows/**"]` alla riga 1461 è nell'esempio di `tollgate.toml` della sezione 11.4. La 8.2 dice solo «CI modificata» nell'elenco di cosa guarda test-guard.
- **Proposta di ruling:** il Task 10 cambia `S:1461` (11.4) e aggiunge alla voce della 8.2 che la CI sono i workflow e, dalla rev 42, le azioni del progetto. **Costo se sbagliata:** nessuno sul codice; la spec resterebbe con il valore vecchio in un punto.

### D7 (B) — Task 8: la frase di `solo_l2` è fissata da un test del caso `security`

- **Dove:** `P:354` (Step 1: «i test dei casi `database` e `security` restano verdi»); `spikes/run-b1-flow.sh:5`, `:553-554`, `:727`; `tests/test_b1_scripts.py:1961-1967`, `:2300-2312`.
- **Cosa:** `solo_l2` guarda `START_LEVEL`, quindi il caso `ci` funziona senza toccarla; ma il suo messaggio dice «esiste solo con B1_FLOW_CASE=database o B1_FLOW_CASE=security», e `test_flow_case_l2_steps_refused_for_other_cases` (`:2307`) cerca quella frase per intero. Se il Task 8 la aggiorna per nominare `ci` (come è giusto: con `ci` la frase vecchia è falsa), quel test diventa rosso; se non la aggiorna, lo script dice una cosa non vera.
- **Proposta di ruling:** il Task 8 aggiorna la frase («…database, B1_FLOW_CASE=security o B1_FLOW_CASE=ci»), le due righe d'uso (`:5`, `:727`), il commento (`:553`) e `test_flow_case_l2_steps_refused_for_other_cases`, nominati nel report; `test_flow_case_database_steps_only_for_database` (`:1961-1967`) cerca solo `B1_FLOW_CASE=database` e resta verde. **Costo se sbagliata:** un rosso non previsto nel Task 8, che le istruzioni tratterebbero come fermata.

### D8 (B) — Task 8: l'helper della sorgente finta non copia `skills/rules-ci`

- **Dove:** `P:354`; `tests/test_b1_scripts.py:505-527`.
- **Cosa:** l'helper copia `templates/` intera (quindi anche `ci.toml`) ma le skill una per una, e ha un parametro `<area>_approved` per caso. Senza `skills/rules-ci` nella lista il caso `ci` non propone il profilo, e `test_real_flow_case_ci_prepara_refuses_without_profile` non ha il suo `ci_approved=False`.
- **Proposta di ruling:** il Task 8 aggiunge `skills/rules-ci` a `parts` e `ci_approved` ai parametri e ai due dizionari. Per gli altri casi la skill in più non cambia niente (nessun progetto di prova ha file di CI). **Costo se sbagliata:** i test `prepara` del caso `ci` rossi al primo lancio.

### D9 (B) — decisione 8: nel gate la voce informativa resta sui soli workflow

- **Dove:** `P:160` (decisione 8); `bin/tollgate_gate/evaluate.py:896`, `:904-917`.
- **Cosa:** con `.github/actions/**` in `ci_globs` un'azione cambiata chiede la deroga `ci` (locale e gate). La voce «workflow del progetto modificati con una deroga ci» (`ci_waived_workflow`) però elenca solo i file per cui `_project_workflow` è vero: un'azione cambiata con la deroga non compare in quella voce. La deroga in sé resta segnalata dal gate come ogni deroga (`waiver_ci`).
- **Proposta di ruling:** va bene così per C3 (la decisione 8 promette la deroga, non la voce); la pagina (Task 5, «Cosa cambia nei tuoi progetti») non deve dire che il gate elenca le azioni cambiate. Se si vuole la voce anche per le azioni è una scelta nuova, da portare all'utente dopo C3. **Costo se sbagliata:** una pagina che promette più del gate.

### Conflitti che toccano una scelta dell'utente, un file di tollgate o un profilo approvato

- **File di tollgate:** solo **D2** (rafforza la decisione 4, non la cambia).
- **Scelte dell'utente:** nessun conflitto le tocca. D9 riguarda la scelta del 15/12/2026 sulla deroga `ci` per le azioni, e la conferma: la deroga c'è; resta fuori solo una voce informativa che la scelta non nominava.
- **Profili approvati:** nessun conflitto. Le tre frasi di pagine approvate superate (`infra.md:45`, `:106`; `frontend.md:146`) e le righe P36, S25, S44 sono già nel piano (decisioni 5 e 17) e la sonda le conferma; nessuna regola approvata cambia. `tests/test_rules_infra.py:339` continua a volere la frase vecchia nella pagina di `infra`, che C3 non tocca: coerente con il rinvio alla voce 3 di «Dopo C».

## 7 (seguito). Il secondo giro e il riepilogo della sonda

### 7.4 Secondo giro: `tests/run` intera su due copie rese repo

Due copie `git archive main` rese repo (`git init`, un commit), con `HOME` e `TMPDIR` nella cartella temporanea, `GIT_CONFIG_GLOBAL=/dev/null`, `PYTHONWARNINGS=error::ResourceWarning`, lanciate in background insieme (e insieme alla baseline del controller: per questo 7.830 secondi l'una):

- **copia intatta** (`giro2-intatta.log`): 5.333 test, **5 rossi**, tutti d'ambiente:
  - `tests.test_eval_cases.S9DryRun.test_s9_dry_run`
  - `tests.test_eval_run.DryRunRealRegistryTest`: `test_dry_run_reads_real_registry`, `test_held_lock_gives_skip_not_error`, `test_lock_held_detection`, `test_p5_registry_untouched_by_b8`
- **copia simulata** (Task 1 e 2, frammento candidato, skill finta `rules-ci` approvata, nessun agente `-ci`; `giro2-simulata.log`): 5.333 test, **13 rossi** = gli stessi 5 d'ambiente più 8:
  - i **6 del primo giro**, tutti previsti dalla decisione 5 e dal Task 1: `test_real_precedence_p36`, `test_real_precedence_s25`, `test_real_precedence_s44`, `test_real_trees_light_no_profile` [file spinti dalla CLI], `test_load_rejects_other_pattern_forms` (`src/ai/**`), `test_parse_pattern_rejects` (`src/x/**`);
  - `tests.test_init.HintsTest.test_existing_workflow_violations_listed`: **previsto** (decisione 5, Task 6 Step 2): con la skill approvata `lint.yaml` compare anche nei «Profili proposti»;
  - `tests.test_docs.DocsTest.test_every_skill_documented` (`skill='rules-ci'`): **effetto della skill finta**, che non ha la sezione di `docs/uso/comandi.md`; il Task 4 scrive la sezione nello stesso commit della skill (punto 10 della sezione 6). Non è un conflitto.

**Nessun altro rosso: nessun conflitto A dal secondo giro.** In particolare restano verdi con il frammento e la skill accesi: tutti i `prepara` veri di `tests/test_b1_scripts.py` (ripetuti anche da soli: 13 test verdi), `tests.test_manifest` (il frammento nomina agenti che ancora non esistono: nessun test li vuole prima del Task 7), `tests.test_finalreview`, `tests.test_taskcmd`, `tests.test_rules_*`, i test del gate e dei criteri, `tests.test_eval_*` (a parte i 5 d'ambiente).

Limite: `tests/run` usa `set -e`, quindi con un rosso si ferma dopo Python 3.11.16 e non arriva al secondo interprete; le due corse sono confrontabili tra loro (stesso interprete, stessi 5 rossi d'ambiente). I moduli del primo giro sono girati con `python3` di sistema (Python 3.13.5).

### 7.5 Riepilogo della sonda

| Giro | Cosa | Esito |
|---|---|---|
| primo | 42 casi K (38 con la proposta, K36-K39 a mano) | **42 su 42 come in tabella** |
| primo | frase «attivi vuoti sui file di tollgate», P36, S25, S44 (attese nuove), Q18, P16 (attese di oggi) | tutte come previste |
| primo | `tests.test_init tests.test_fragments tests.test_profiles` con il frammento, senza skill finta | 368 test, **6 rossi, i 6 attesi** |
| primo, in più | Task 1-3 simulati senza frammento, 27 moduli | 1.426 test, **4 rossi attesi** (i due delle forme che il Task 1 sposta, i due della versione che il Task 3 cambia) |
| primo, in più | decisione 19 (`effect_reason`, `text_effect`), `_tollgate_negations`, deriva | 0 differenze dalle attese dei Task 2 e 3 |
| secondo | `tests/run` sulla copia intatta | 5.333 test, 5 rossi d'ambiente |
| secondo | `tests/run` sulla copia simulata | 5.333 test, 13 rossi: i 5 d'ambiente, i 6 del primo giro, `test_existing_workflow_violations_listed` (previsto), `test_every_skill_documented` (skill finta) |

File della sonda in `sonda-preflight/`: `ci.toml` (frammento candidato), `simula.py`, `simula3.py`, `sonda_k.py`, `sonda_t3.py`, `sonda_deriva.py`, `prepara_repo.sh`; uscite `esito-k-giro1.txt`, `giro1-tre-moduli.log`, `giro1-task123-senza-frammento.log`, `esito-task3.txt`, `esito-negazioni.txt`, `esito-deriva.txt`, `giro2-simulata.log`, `giro2-intatta.log`.

## 9. Riepilogo

- **Conflitti: 0 A, 0 M, 9 B** (D1-D9). Tocca i file di tollgate: D2. Nessuno tocca una scelta dell'utente o un profilo approvato.
- **Sonda:** 42 casi K su 42; primo giro 6 rossi su 368 (gli attesi); secondo giro 13 rossi su 5.333 nella copia simulata contro 5 d'ambiente nella copia intatta, e gli 8 in più sono tutti spiegati (6 previsti dalla decisione 5 e dal Task 1, 1 previsto dal Task 6, 1 dovuto alla skill finta).
- **Paralleli:** i due confermati (il secondo con la condizione di rifare la pagina breve se la revisione del Task 5 cambia la pagina); i tre «mai in parallelo» confermati.
- **Fatti verificati:** tutte le righe sul codice tornano; una riga spostata (la riga 1461 della spec è nella 11.4, D6); le righe sulle pagine ufficiali non sono verificate qui.

**Stato del file: COMPLETO.** Cartelle temporanee cancellate; nessun file fuori da `W/preflight-scan.md` e `W/sonda-preflight/` è stato scritto.
