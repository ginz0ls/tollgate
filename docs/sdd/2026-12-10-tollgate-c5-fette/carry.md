# Decisioni del controller da portare nei task (prevalgono sul testo del piano)

## Tutti i task
- I file di dati del piano sono in questa cartella: `decisions.md` (decisioni 1-21), `fatti-verificati.md`, `global-constraints.md`, `interfacce.md`, `scritture.md`, `review-focus.md`, `file-map.md`, `coverage.md`, `prepara-utente.md`, `modelli.md`, `cautele.md`.
- La spec del nucleo è alla revisione 40; la 41 la scrive il Task 12.
- Ogni commit di un task comincia con `tollgate C5:` e passa dalla suite verde (python3.11 e python3), anche il Task 12 di soli documenti.

## Task 1
- D2: una voce il cui titolo resta vuoto dopo aver tolto l'annotazione (`2. (dopo 1)`) è un `SliceFormatError` con il motivo «manca il titolo della fetta k». `slice_entries` scorre le voci esattamente come `slice_titles` (recinti di codice saltati, fine alla sezione dopo): in `test_slice_entries_plain` un'asserzione `len(slice_entries(t)) == specdoc.slices(t)` sui testi con i recinti di `tests/test_specdoc.py`.

## Task 2
- D1: `CONFIRM = ("sì", "si")`. I tre test esistenti che oggi rifiutano `si` e `SI` (`tests/test_board_cli.py:254-259`, `:713-717`, `:807-812`) tolgono `si` e `SI` dagli elenchi dei rifiuti (restano `no`, vuoto, `EOFError`, `KeyboardInterrupt`); `test_confirm_accepts_si_without_accent` prova `si`, `SI` e `Sì` sui tre comandi. Il commento di `board_cli.py:36` dice che la decisione 4 di C4a («solo `sì`») è superata dalla decisione 20 di C5. Le maiuscole restano accettate come oggi (`.strip().lower()`).
- `test_plan_registration_and_size_are_atomic`: dopo la transazione serve `phases.set_phase(..., "execution", "advance")` come `scope.py:63-64` e `l2acts.approve_plan`; `sizes.decide` apre `db.tx` e si unisce a quella aperta (`sizes.py:27`). La nota di `claim_board` è già «bacheca non aggiornata: …» (`start.py:79`).

## Task 3
- D13: l'aiuto di test `merge_pr_closing(data_path, number)` sta in `tests/helpers.py` (nessun test importa `tests/fakegh.py` come modulo): riscrive il file dei dati di `fakegh` mettendo la PR `MERGED` e chiudendo l'issue della prima riga «Closes #k» del corpo **solo** se la base della PR è il ramo predefinito. `test_merge_closes_issue_of_closes_line` sta in `tests/test_fakegh.py` e lo usa. I Task 7 e 8 lo importeranno da lì.
- Il `PATCH …/issues/{n}` oggi è servito dalla rotta della sonda (`_C4_PROBE_ROUTES` in `tests/fakegh.py`): allargala, non duplicarla.

## Task 4
- D4: `_own_repo` va **dopo** `_args` (un payload malformato resta `rejected` senza nessuna chiamata) e prima di ogni lettura dell'issue in `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_parent_close`, come `_run_assignee` (`ghops.py:968-973`). `_run_field_value` **non cambia**: in `set_field` la condizione di `ghops.py:551-553` diventa «bacheca di progetto del repo **oppure** `project_title == boardview.MAIN_TITLE` con `target == "issue"`», sempre dopo i controlli che non chiamano. `test_slice_ops_refuse_foreign_repo` prova `field_value` sulla bacheca principale e su quella del repo (`ForeignRepo`, `Viewer` unica chiamata) e che un Project qualunque continui a passare: `tests/test_ghops.py:1119-1121` (`test_foreign_repo_rejected`), `test_malformed_payloads_are_rejected` e `test_refusals_without_a_call_have_no_status` restano verdi senza modifiche.
- D3: `ghcli.call` legge `errors` solo quando l'ultimo argomento della chiamata è `graphql` (`ghcli.py:431`); l'unico lettore di `Reply.errors` in `bin/` è `ghops.py:406`, su GraphQL.
- `issue_close`: lo scan ha provato sulla copia che, tolta la riga da `PROBE_REST` (`spikes/c4/queries.py:96`) e aggiunta a `ghqueries.REST`, `tests/test_c4_probe.py` e `tests/test_p4_ghguard.py` restano verdi.

## Task 5
- Dalla revisione del Task 2: `claim_board` (start.py) cattura ogni eccezione di `boards.claim` e ne mette il testo nella nota «bacheca non aggiornata: …»; nessuna eccezione nuova o cambiata di `boards.claim` deve portare nel messaggio un titolo o altro testo non fidato.
- D7: produci anche `queue_on(state, cfg, repo_key: str) -> bool`, la stessa condizione di `ghqueue.submit` (`ghqueue.py:211-214`: token `present` e `[board] enabled`) più `outbound.repo_slug(repo_key) is not None` e il repo **non** in `ghqueue.foreign(conn)` (D15; se la firma ha bisogno di `conn`, aggiungilo come primo argomento: `queue_on(conn, state, cfg, repo_key)`, e dillo nel report). La usano `plan_slices`, `advance`, `pr_target`; il Task 10 la userà in `start` e `adopt` (non possono importare `ghqueue`). Un test in `tests/test_slicing.py` lega `queue_on` falso a `submit` che dà `off` o `skipped`.
- D15: `plan_slices` dà `off` anche quando il repo è in `ghqueue.foreign(conn)`; un caso in `test_plan_off_without_token`.
- D11: `pending_cards` salta, e segna in `cards` (con `mark_cards` o nello stesso passo), le Sk che hanno già un lavoro locale nello stesso repo (la sua scheda la scrive quel lavoro); un caso in più in `test_pending_cards`.
- `slice_deps` dà `dict[int, tuple]`; in `meta` le chiavi di `deps` e `issues` sono testo (`"<k>"`): la conversione è di `slicing`.

## Task 6
- Dalla ri-revisione del Task 5: `plan_slices` con una transazione già aperta dà `ValueError` prima ancora di guardare la coda (anche spenta): `approve spec` la chiama dopo il commit della propria transazione. `pending_cards` con un piano guasto solleva dopo aver letto gli altri e l'elenco va perso: in `refresh` l'errore è una riga d'avviso e le schede dei piani buoni aspettano che il guasto sparisca (rilievo rinviato alla revisione finale).
- Dalla revisione del Task 5: `boards.board_on` diventa `return slicing.queue_on(conn, state, cfg, repo_key)` (una sola condizione, niente copia; il test di equivalenza del Task 5 resta). `boards.refresh` cattura gli errori di `slicing.advance` e `slicing.pending_cards` (un `DbError` per un piano guasto non rompe l'hook: riga d'avviso). `approve spec` chiama `plan_slices` fuori da ogni transazione aperta. `PlanResult.fallback` non comprende le k in `failed`.
- `slice_entries("# Spec\n")` rende `[]` mentre `slices` rende 1 (per il suo `or 1`): chi usa le due funzioni insieme tratta il caso senza voci in modo esplicito.
- D5: in `board sync` solo il **primo** svuotamento usa `force=True`; il secondo e il terzo `force=False` (le voci appena messe in coda da `advance` partono lo stesso). Una sola riga di riepilogo alla fine, con `done`, `retry`, `abandoned`, `skipped` sommati; il ciclo si ferma al primo `locked` o `blocked`, con l'uscita di oggi (`0` per `locked`, `1` con la riga del blocco). `test_board_sync_creates_and_links_in_one_run` resta come nel piano.
- D6: `tests/test_cli.py` non ha test di `board`: il test «`cli.py` passa la cartella» va in `tests/test_board_cli.py` (`CliWiringTest` `:288`, `QueueCommandsTest` `:334`). La cartella si fissa con `mock.patch.object(Path, "cwd", …)` (o l'equivalente del modulo) nel `setUp` di `QueueCommandsTest`, **mai** con `os.chdir`. Fuori da un repo cambiano le attese di `tests/test_board_cli.py:368-369`, `:375` e `:381-383`; resta uguale `:387` (token assente).
- D12: dentro `refresh` il passo delle fette prende solo `Exception` (mai `BaseException`), con `from . import ghdrain` nel ramo dell'errore e `ghdrain.log_error(state, e, (), now)`. `test_refresh_advance_error_is_logged` controlla anche che un `_Timeout` del runner (`runner.py:45`, un `BaseException`) passi.
- D11: `pending_cards` (Task 5) salta le Sk che hanno già un lavoro locale; `refresh` non deve rifarlo.
- Lo scan ha misurato l'uscita rapida di `refresh` sulla copia: +1 lettura SQL con zero piani, +2 con un piano `complete`, +5 con un piano aperto.

## Task 7
- Dal Task 3: per la lista delle sotto-issue del flusso (forma `--jq`) i guasti di `fakegh` che scattano sono solo `api_status` e `network_down`; `api_flaky`, `api_rate_limit` e `api_500_after` sono ignorati. Un numero di issue sta in un solo deposito di `fakegh`: la madre di un test delle fette va in `open_issues`.
- D13: per i merge usa `merge_pr_closing` di `tests/helpers.py` (Task 3).
- D5: `test_parent_close_after_second_merge_closes` passa da `board sync` con il ciclo del Task 6 (primo svuotamento `force`, poi senza).

## Task 8
- Dalla revisione del Task 5: il campo `slice` del blocco JSON si scrive solo con `SliceTarget.state == "ready"`; con un altro stato `issue == parent` e non va copiato così com'è. Con `fallback` illeggibile `issue` è `None` e la riga `Closes` usa l'issue del lavoro.
- Dal Task 3: per la lista delle sotto-issue del flusso (forma `--jq`) i guasti di `fakegh` che scattano sono solo `api_status` e `network_down`; `api_flaky`, `api_rate_limit` e `api_500_after` sono ignorati. Un numero di issue sta in un solo deposito di `fakegh`: la madre di un test delle fette va in `open_issues`.
- D13: per i merge usa `merge_pr_closing` di `tests/helpers.py` (Task 3).
- D7: `pr_target` usa `slicing.queue_on` (Task 5) per la coda spenta.
- `prblock.build` oggi fa `list(DEFAULTS[key])`: con `DEFAULTS["slice"] = None` va cambiato (il piano lo dice). `prereq.gate_status` è a `prereq.py:55`.

## Task 9
- D8: per `0.3.0` cambia solo `tests/test_p5_scripts.py:844` (meglio con `VERSION` importata); `test_version_is_0_3_0` va in `tests/test_manifest.py` (che a `:89-90` confronta già `plugin.json` con `VERSION`). **Non** toccare `tests/test_b1_scripts.py` né `tests/test_gate_evaluate.py:934`, `:969`: lì `0.2.0` è un nome di prova o storia (lo scan li ha provati verdi con `0.3.0`).
- D9: una sola funzione pura in `evaluate` dà `(S, N)` solo se `slice` è un oggetto con `issue` e `parent` interi (non `bool`); la usano `verdict` (per decidere se leggere `…/parent`), `issue` e `waiver_issue`. `test_slice_pr_red_when_block_lies` prende anche `slice` = `"x"`, `[]`, `{"issue": "7", "parent": 7}`, `{"issue": true, "parent": 7}`: rosso `closes_mismatch`, nessuna eccezione, nessuna lettura di `…/parent`. `github.parent` come `github.issue` (`github.py:152-157`): 404 → `None`, ogni stato diverso da 200 → `GhError`.
- I test del gate scrivono il blocco a mano (`tests/test_criteria_p4.py:68`, `tests/test_gate_github.py:52`).

## Task 10
- Dalla ri-revisione del Task 5: prima di `slicing.record_plan_from_github` il chiamante rifiuta `n` oltre `specdoc.MAX_SLICES` (e numeri di fetta fuori da 1..n): la lettura rifiuta le chiavi oltre 3 cifre e il piano resterebbe guasto per sempre.
- Dalla revisione del Task 5: `slicing.record_plan_from_github` si chiama solo quando il piano locale non c'è; `record_slice_of` con la madre nota chiede anche `n`.
- Dal Task 3: per la lista delle sotto-issue del flusso (forma `--jq`) i guasti di `fakegh` che scattano sono solo `api_status` e `network_down`; `api_flaky`, `api_rate_limit` e `api_500_after` sono ignorati. Un numero di issue sta in un solo deposito di `fakegh`: la madre di un test delle fette va in `open_issues`.
- Dalla revisione del Task 2: `claim_board` (start.py) cattura ogni eccezione di `boards.claim` e ne mette il testo nella nota «bacheca non aggiornata: …»; nessuna eccezione nuova o cambiata di `boards.claim` deve portare nel messaggio un titolo o altro testo non fidato.
- `slice_entries("# Spec\n")` rende `[]` mentre `slices` rende 1 (per il suo `or 1`): chi usa le due funzioni insieme tratta il caso senza voci in modo esplicito.
- D7: con la coda spenta (`slicing.queue_on` falso, Task 5) `start --spec` e `adopt` non leggono GitHub per le fette; `recognize` si chiama solo con `queue_on` vero.
- D10: i test di `adopt` contano le letture dell'issue e delle sotto-issue nel log di `fakegh` e le confrontano con un'adozione senza token (stesso numero di letture dell'issue, nessuna `sub_issues`): `adopt` legge già l'issue due volte (`adopt.py:188`, `:486`). Il passo nuovo prende sul posto `gh.GhError`, `sqlite3.Error`, `db.DbError` e `ValueError` e aggiunge un avviso (come `claim_board`), così un errore non diventa un rifiuto a lavoro già creato (`adopt.py:88`).
- D16: `recognize` confronta l'autore con il proprietario del repo senza maiuscole (`.lower()`), come `_own_repo` (`ghops.py:323`); un caso in `test_recognize_statuses`.

## Task 11

## Task 12
- Dalla revisione del Task 5: in `limiti.md` va detto che `slicing.advance` prende per un attimo il lucchetto di scrittura a ogni hook finché un piano non è `complete`, anche per sempre se una k resta in `failed`.
- D14: correggi le righe citate sbagliate nei «Fatti» del piano di C5: `init.py:668` → `:573` e `:781`; `prblock.py:10-36` → `:11-36`; il canarino guarda chi importa `ghqueue` (non «sull'AST chi chiama `submit`»).
- D8: `test_version_in_docs_matches` controlla la frase nuova di `docs/uso/emergenze-e-aggiornamenti.md` sulla versione corrente `0.3.0`; non tocca le righe «Dalla 0.2.0» di `limiti.md` (storia).
- D11: in `limiti.md` anche «la scheda della madre può aggiornarsi in ritardo mentre le sotto-issue sono in coda» (stesso gruppo della coda).
- D1: la revisione 41 annota che la conferma accetta `si` (decisione 4 di C4a superata). D4: la frase della decisione 20 sul controllo dell'account per `field_value` si corregge (bacheca del repo e bacheca principale, non ogni Project).

## Revisioni in parallelo
- Una revisione in sola lettura può girare mentre l'implementatore del task dopo lavora su file diversi: il revisore legge il commit con `git show` e lancia i test solo su una copia `git archive` resa repo (`git init` più un commit, `GIT_CONFIG_GLOBAL=/dev/null`) in una cartella temporanea propria (`mktemp -d /tmp/tollgate-rev-XXXXXX`), mai nel worktree vivo.

## Dal Task 7
- Task 8: i test end-to-end di SliceMergeTest scrivono a mano «Closes #Sk» nel corpo della PR. Il Task 8 deve avere un test dalla riga vera di open-pr fino al merge e alla chiusura della madre.
- Task 12: limiti.md deve dire che una slice_of: guasta di un lavoro chiuso (unito o abbandonato) fa fallire advance con DbError e scrive una riga in board-errors.log a ogni hook.

## Dal Task 9
- Task 12: valutare per limiti.md che prref.closes_issue legge solo la prima riga Closes (più righe Closes chiudono anche altre issue al merge) e che github.parent confronta la madre solo per numero (C6).

## Dal Task 10
- Task 12: limiti.md (o pagina d'uso) deve dire che con due sotto-issue sulla stessa fetta vale quella col numero più basso (l'altra è rifiutata come non elencata), e che slicegh.children riconosce una fetta da riga e autore senza il marcatore tollgate:issue, mentre la chiusura della madre conta solo quelle con il marcatore.
- Task 12: la decisione 15 chiede di documentare slice_of e depends_on della fotografia in gestionale.md (dubbio 1 del Task 11).

## Dalla revisione finale (per la sezione 8 del piano principale, passo 5.3)
- F3 (costo per hook lineare nei piani) a C6.
- I 4 rinviati della tabella di triage di final-review.md.
- Dalla ri-revisione: il nome di test_adopt_github_error_without_foreign_approval_records_nothing non dice più quello che prova; advance salta un piano dalla riga letta fuori dal lucchetto (un DbError una volta se la riga guasta è stata riscritta buona nel frattempo); start._slice_of non prende GitError/OSError di git.text_at della spec (adopt ora sì).
