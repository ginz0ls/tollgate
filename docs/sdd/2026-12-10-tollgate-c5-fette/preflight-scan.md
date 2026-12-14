# Scan pre-flight di C5 («il piano a fette», Task 1-12)

Analista Fable, sola lettura. Codice letto: worktree `c5`, ramo `c5-fette`, HEAD `4b42870` (uguale a `main`).

**Stato del file: vedi l'ultima riga.**

## 1. Metodo e limiti

- Letti per intero: il brief con tutte le regole di cautela; il piano `2026-12-10-tollgate-c5-piano-a-fette.md` (425 righe); delle istruzioni d'esecuzione «La suite», «Scan pre-flight», «Ordine», «Ruling nel ledger», «Righe del ledger»; del progetto di C le sezioni 3.1, 4.2, 5, 7, 8, 10, 12, 13, 14; del piano principale le sezioni 1, 2 (riga C5), 3 e le voci della sezione 8 citate dal piano (righe 160, 178, 182, 198, 199, 203, 230, 235, 239); della spec del nucleo rev 40 le sezioni cercate con `grep -n`; il codice di `main` nominato dalla «Mappa dei file» e dai campi **Interfaces**.
- Gli esperimenti girano solo su copie `git archive main` in `/tmp/tollgate-scan-*` (rese repo con `git init` e un commit, `GIT_CONFIG_GLOBAL=/dev/null`), con una `HOME` temporanea dentro la copia, senza rete, senza `gh` vero, senza Telegram. Gli script delle sonde stanno in `sonda-preflight/` (ognuno rifiuta un percorso che non comincia con `/tmp/tollgate-scan-`). Le copie sono cancellate alla fine; nessun processo resta vivo.
- Non letti e non toccati: la cartella del token, `~/.config/gh/`, lo stato vero, ogni file `.env` (la copia `git archive` non ne contiene). Nessun `grep` sulla radice del worktree.
- Non lanciati: `tests/run`, la suite, nessun comando di tollgate con la `HOME` vera, nessuna sonda vera, nessun subagente.
- Limite: `slicing.py`, `slicegh.py` e i test nuovi non esistono ancora, quindi «il test X regge» è un giudizio sul codice e sulle firme, non una corsa. Dove ho provato qualcosa sulla copia lo dico, con il nome della sonda.
- Gravità: **A** = blocca o falsa un test o un esito; **M** = difetto reale ma aggirabile; **B** = precisazione (nome, firma, riga spostata).

Sigle dei rimandi: `P:<riga>` piano di C5, `C:<riga>` progetto di C, `S:<riga>` spec del nucleo, `I:<riga>` istruzioni d'esecuzione, `PP:<riga>` piano principale di C.


## Sonde eseguite sulla copia

| Sonda | Cosa prova | Esito |
|---|---|---|
| `p1_issue_close.py` | riga `issue_close` tolta da `PROBE_REST` (`spikes/c4/queries.py:96`) e aggiunta a `ghqueries.REST`; poi `tests.test_c4_probe` e `tests.test_p4_ghguard` | 127 test, **OK** |
| `p2_own_repo.py` | `_own_repo` in testa a `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_field_value`; poi `test_ghops`, `test_outbound_canaries`, `test_boards`, `test_ghdrain`, `test_board_cli` | 301 test, **4 rossi**, tutti in `tests/test_ghops.py`: `test_foreign_repo_rejected` (`:1121`, due classi), `test_refusals_without_a_call_have_no_status` (`:671`), `test_malformed_payloads_are_rejected` (`:763`); gli altri quattro file verdi: vedi D4 |
| `p3_refresh_cost.py` | costo dell'uscita rapida di `boards.refresh` e di un `advance` minimo (prototipo di sola lettura) | oggi 3 istruzioni SQL, circa 0,7 ms; `advance` aggiunge 1 istruzione con zero piani, 2 con un piano `complete` e la madre non chiusa, 5 con un piano aperto di tre fette; meno di 0,11 ms in ogni caso |
| `p4_stub_modules.py` | `slicing.py` e `slicegh.py` finti, importati da `boards`, `snapshot`, `l2acts`, `openpr`, `start`, `adopt`; poi `test_layers`, `test_analysis_isolation`, `test_gate_workflows`, `test_naming`, `test_symlinks`, `test_docs`, `test_manifest`, `test_snapshot` e `test_submit_callers_are_covered` | tutti verdi salvo `test_submit_callers_are_covered`, rosso finché `tollgate_core/slicing.py` non è in `COVERED_PRODUCERS` (il Task 5 lo prevede) |
| `p5_version.py` | `VERSION` e `plugin.json` a `0.3.0`; poi 13 file di test (856 test: `test_p5_scripts`, `test_gate_evaluate`, `test_manifest`, `test_init`, `test_start`, `test_prereq`, `test_paths`, `test_flowkit`, `test_gate_workflows`, `test_docs`, `test_openpr`, `test_criteria_p4`, `test_statusline`) | **un solo rosso**: `tests/test_p5_scripts.py:844` |
| `p6_outbound.py` | `outbound.normalize` e `check` sui payload della decisione 5; `specdoc` oggi | titolo `A (fetta 1/3)`, corpo fisso e `slot` `fetta 1` passano; chiave `issue\|<repo>\|7\|fetta 1`; 256 caratteri passano, 257 no (`type`); un percorso di casa o `//` nel titolo sono rifiutati (ripiego); una `@menzione` è solo disinnescata |
| `p7_three_drains.py` | tre svuotamenti con `force` di fila su una voce che GitHub rifiuta (422) | la voce passa da 0 a 3 tentativi ed è `abandoned` in un solo comando; con il solo primo svuotamento forzato resta a 1 tentativo e una voce nuova parte lo stesso: vedi D5 |

## Punti guardati apposta (una riga per punto)

1. **Strati.** `test_layers` verde con `slicing` in `tollgate_core` importato da `boards` e `snapshot` (sonda P4). Nessun test vieta `slicing` → `boards`: è un vincolo solo del piano (P:71), va tenuto a mano (e `boards` importa già `ghqueue`, quindi un import al contrario darebbe un ciclo). Il gate: i file del Task 9 usano solo `ghcli` di `tollgate_core`, già in `GATE_CORE_ALLOWED` (`tests/test_layers.py`); `test_hook_import_does_not_load_network_modules` resta verde se `slicing` non importa `ghops` né `ghcli` (P:239) e se `ghdrain` in `refresh` resta un import locale nel ramo dell'errore. **Torna.**
2. **`FINGERPRINT` e versione.** `install.py:83-101` calcola l'impronta al momento su tutta `bin/`; nessun test la fissa (`tests/test_gate_workflows.py:472` la ricalcola, `tests/test_gate_evaluate.py:972`, `:983` usano `abc123`). File nuovi e file del gate cambiati non rompono niente (P4, P5). `0.2.0` **corrente**: `bin/tollgate_core/__init__.py:3`, `.claude-plugin/plugin.json:3`, `tests/test_p5_scripts.py:844` (il nome del ramo viene da `spikes/run-p5-gate.sh:374`, che legge `VERSION`). `0.2.0` **storia o nome di prova, da non toccare**: `tests/test_gate_evaluate.py:934`, `:969` (un ramo `tollgate-config/0.2.0` riconosciuto per prefisso: verdi con `0.3.0`), `tests/test_b1_scripts.py:1074`, `:1082` (percorsi d'esempio della cache dei plugin), `spikes/run-p5-gate.sh:1059`, `:1098`, `:1137`, `docs/uso/limiti.md:81`, `:93`, `:97`, `:101` («Dalla 0.2.0…»). Vedi D8.
3. **`test_submit_callers_are_covered`.** Guarda chi **importa** `ghqueue` (`tests/test_outbound_canaries.py:341-355`), non solo chi chiama `submit`: ogni modulo che lo importa deve stare in `COVERED_PRODUCERS` o in `QUEUE_READERS`. Con `slicing` in `COVERED_PRODUCERS` torna; `l2acts`, `openpr`, `start`, `adopt`, `slicegh` non devono importare `ghqueue` (oggi non lo fanno); `boards` (produttore) e `board_cli`, `snapshot` (lettori) lo importano già. Vedi D7 per «coda spenta» senza `ghqueue`.
4. **Ordine in `approve_spec` e in `apply._plan`.** `l2acts.py:152-190`: `_write` dell'approvazione a `:171-173`, `db.tx` a `:174-182`, `set_phase` a `:183`, proposta a `:186-187`. `slice_entries` va prima di `:171` (meglio subito dopo `:161`, prima dei controlli sui giri); `plan_slices` dopo `:183`. `phases.set_phase` rifiuta dentro una transazione (`phases.py:203-209`), quindi `plan_slices` apre la sua. `apply.py:47-57` oggi non ha una transazione comune; `approve_plan` (`l2acts.py:243-265`) è il modello giusto. **Torna.**
5. **Aggancio in `boards.refresh`.** `boards.py:853-860`: le due uscite ci sono, nell'ordine detto. Costo misurato (P3): vedi la tabella delle sonde. Con zero piani una sola `SELECT` su `meta` per prefisso (anche con 200 chiavi d'altro in `meta`: 0,08 ms). **Torna**, a patto che `advance` legga `meta` una volta sola e non apra transazioni quando non cambia niente.
6. **`advance` e la madre.** L'evento si chiama `merge_detected` (dati `pr`, `merged_at`), si registra solo in `prstate.py:44`, solo se la fase non è già `closed`, e subito dopo `set_phase(..., "closed", "merged")`. Chiamanti: `sync.py:164`, `start.py:162`, `openpr.py:117`, `finishcheck.py:82`. **Torna.** Nota: dopo il merge l'hook chiama `refresh` solo se c'è un lavoro corrente o il token presente e un `origin` (`runner.py:245-255`, `:404-409`), quindi «il primo hook o comando dopo» vale.
7. **`board sync` con la cartella.** `cli.py:322-324` passa `Path.cwd()` ad `align` e niente a `sync`; `_token_ready` `board_cli.py:380`, `_align_repo` `:391-409` (scrive il motivo su `err`). `run_main` dei test chiama `cli.main` nel processo, con la cartella della suite: i quattro `run_main("board", "sync")` di `tests/test_board_cli.py:368`, `:375`, `:381`, `:387` vanno fissati a una cartella. Vedi D5 e D6.
8. **`adopt`.** `spec_own` a `adopt.py:49`; l'issue si legge già **due** volte (`:188` in `_level`, `:486` in `_write_issue`); il passo nuovo va dopo `:398-400`. `adopt.ERRORS` (`:27`) fuori da `_adopt` trasformerebbe un errore in un rifiuto a lavoro già creato: il passo nuovo deve prendere i suoi errori sul posto. Vedi D10.
9. **`fakegh`.** Nessuna rotta `…/parent` oggi; `_rest_issue` (`:1119`) non dà `author_association` né `parent_issue_url`; `_r_set_state` (`:1298-1307`) legge solo `title`, `body`, `state`; `_c4_rest` (`:1383`) esce `None` con `--paginate`, `--jq` o senza `--include`; la forma paginata delle PR è a `:1605-1613` e sta **prima** del ramo generico `api` (`:1614`): la lista delle sotto-issue del Task 10 va messa lì accanto. Il 404 di `…/parent` senza madre resta una supposizione dichiarata (P:200). I campi nuovi sono aggiunte alla risposta: i test di oggi confrontano campi singoli, non l'oggetto intero. **Torna.**
10. **Gate.** `evaluate.py:68-94` e `:672-712`, `verdict.py:145-149`, `github.py:149-161`, `model.py:54-79` sono alle righe del piano. `waiver_issue` chiede `closes == n` e `block.issue == n` (`:89-92`): il blocco della fetta 1 tiene `issue` = N e mette S1 in `slice.issue`, quindi basta allargare `closes`. `IssueTest` è a `tests/test_gate_evaluate.py:900`; `test_tg_branch_with_other_closed_issue_is_red_and_no_waivers` (`:901`) resta rosso com'è, perché non ha `slice`. Vedi D9.
11. **`start --spec`.** Ordine in `start`: `_slice` (`:367-388`) → `_prerequisites` → `gh.issue` e `_existing_branches` nello stesso `try` (`:444-448`: senza rete rifiuta con «lettura da GitHub non riuscita») → `_checks` → conferme → `_create`. Il riconoscimento va dopo `:446`, il `record_slice_of` dopo `_create`. `StartSpecTest` è a `tests/test_start.py:601`. **Torna.** Vedi D7.
12. **`snapshot.work_summary`.** Firma `work_summary(conn, row, answered=None)` (`snapshot.py:80`): ha già `conn`, quindi `slicing.slice_info(conn, row)` entra senza cambiare la firma; `boards.py:318` non cambia. `KEYS` esatto a `tests/test_snapshot.py:18-20`, usato da `test_snapshot_shape` (`:68`). **Torna.**
13. **`submit` in un `db.tx` aperto e `peek`.** `db.tx` (`db.py:233-246`) si unisce alla transazione aperta; `submit` scrive con `_enqueue` dentro `with tx(conn)` e registra l'evento `sync` del rifiuto sulla stessa connessione: un'eccezione alla terza `submit` annulla tutto. `ghqueue.peek(conn, key) -> Peek | None` esiste (`ghqueue.py:452`, campi `payload`, `state`, `updated_at`, `result`); `result` a `:462-465`; `foreign(conn)` a `:417`. **Torna.**
14. **`issue_close`.** Provato (P1): 127 test verdi. `fakegh` serve già il `PATCH` dell'issue dalla rotta della sonda. **Torna.**

## 2. I «Fatti verificati» del piano, riga per riga

| # | Fatto (P:34-66) | Codice di `main` | Esito |
|---|---|---|---|
| 1 | `Fette previste`, voce `^\d+\.\s+(\S.*?)\s*$`, numero non controllato | `specdoc.py:8`, `:11`, `:30-40`; P6: `1.`, `1.`, `3.`, `10.` danno 4 fette | torna |
| 2 | `approve spec` | `l2acts.py:136-149`, `:152-190` | torna |
| 3 | `plan` senza transazione comune; rimedio in `approve_plan` e `adopt._register_plan` | `apply.py:47-57`, `scope.py:43-64`, `l2acts.py:243-265`, `adopt.py:458-465`; PP:160 | torna |
| 4 | il runner cattura quattro tipi | `runner.py:380-387` | torna |
| 5 | `claim_board` | `start.py:73-80` (la nota è «bacheca non aggiornata: …»); `minori.md:45` è la voce 43 dell'elenco | torna |
| 6 | `CONFIRM = ("sì",)`; `_restore` accetta `s`, `si`, `sì`, `y`, `yes` | `board_cli.py:36`; le tre funzioni cominciano a `:150`, `:220`, `:310`, gli usi sono a `:159`, `:260`, `:320`; `cli.py:287-293` | torna (righe: inizio delle funzioni) |
| 7 | tipi `issue`, `sub_issue`, `blocked_by`, tutti `keep` | `outbound.py:77-79` | torna |
| 8 | `OPS`, `create_issue`, niente `_own_repo` nelle tre | `ghops.py:867-907`, `:968-986`, `:1010-1023` | torna |
| 9 | `ghqueue.result` senza chiamanti | `ghqueue.py:462-465`; nessun chiamante in `bin/` | torna |
| 10 | `HOLD_WHILE_PENDING` e la condizione | `ghqueue.py:61`, `:270` | torna |
| 11 | `AFTER_DONE` | `ghdrain.py:85` | torna |
| 12 | `errors` da qualunque corpo | `ghcli.py:402`; PP:203 | torna |
| 13 | REST senza `PATCH`; `issue_close` della sonda; guardia | `ghqueries.py:215-228`; `spikes/c4/queries.py:96`, `:116-117`, `:120`; `probe.py:758`; `ghguard.py:627-640`; `tests/test_c4_probe.py:606` | torna, e la mossa è provata (P1) |
| 14 | le due uscite di `refresh` | `boards.py:853-860` | torna |
| 15 | `prbody`, `prblock` (29 campi), `openpr`, `finishcheck` | `prbody.py:54-63`; `prblock.py:11-36` (il piano dice `:10-36`); `openpr.py:212-225`, `facts` a `:400`; `finishcheck.py:210` | torna |
| 16 | gate su `tg/<N>` | `evaluate.py:68-94`, `:672-712`; `verdict.py:146`; `github.py:149-161` | torna |
| 17 | `issues: read` | `gate/workflows/tollgate-verdict.yml:8-13` | torna |
| 18 | copia del gate, avviso di `start`, ramo `tollgate-config/<VERSION>`, `0.2.0` | `install.py:83-101`, `start.py:276-282`, `__init__.py:3`, `plugin.json:3`. **`init.py:668` non è la riga del ramo**: lì comincia `propose`; il ramo è a `init.py:573` e `:781` | torna nel contenuto, **riga sbagliata** (D14) |
| 19 | `start --spec` | `start.py:367-388`, `:391-469` | torna |
| 20 | merge solo in `prstate.detect` | `prstate.py:34-52` | torna |
| 21 | fotografia | `snapshot.py:80-101`; `tests/test_snapshot.py:18-20` | torna |
| 22 | canarini | `tests/test_outbound_canaries.py:42-49`, `:313-362`. Precisazione: il test controlla chi **importa** `ghqueue`, e tra quelli chi chiama `submit` o `_enqueue` | torna (precisazione al punto 3) |
| 23 | `fakegh`: sotto-issue, dipendenze, PATCH, `subIssuesSummary`, niente `…/parent` | `fakegh.py:951-964`, `:1159-1254`, `:1298-1307` | torna |
| 24 | S11, S12 | `2026-11-25-c4-sonda.md:41-42`, `2026-11-30-c4b-sonda.md:39-40` | torna |
| 25 | S22 | `2026-11-25-c4-sonda.md:52`, `:59` | torna |
| 26 | mai visti su GitHub vero | sonde di C4a e C4b: nessuna riga li contiene | torna (assenza) |
| 27-32 | pagine ufficiali di GitHub (sotto-issue, limiti, permessi, dipendenze, PATCH, parole chiave) | **non verificabili qui**: lo scan è senza rete | non controllato; il piano ne dipende solo dove lo dichiara (decisioni 7, 8, 10) |
| 33 | limiti secondari, `WRITE_GAP_S = 1.0` | `ghops.py:41` (la costante); le pagine no | torna la costante |

## 3. Confronto piano/codice: ciò che non torna

Ogni riga ha il suo conflitto nella sezione 6. Tutto il resto dei nomi, delle firme e delle righe citate nei Task 1-12 è stato trovato com'è scritto.

| Task | Il piano dice | Nel codice c'è | Correzione proposta | Conflitto |
|---|---|---|---|---|
| 2 | `CONFIRM = ("sì", "si")`; «la conferma accetta solo `sì` e `si`, nient'altro» (P:188, P:190) | la risposta passa da `answer.strip().lower()` (`board_cli.py:159`, `:260`, `:320`), quindi con `si` nell'elenco passa anche `SI`; tre test esistenti rifiutano `si` e `SI` (`tests/test_board_cli.py:254-259`, `:713-717`, `:807-812`); il commento di `board_cli.py:36` dice «solo `sì`» | il Task 2 cambia i tre test e il commento; maiuscole accettate come oggi per `SÌ` | D1 |
| 1 | `slice_entries` con `SliceEntry(k, title, after)` | `_ITEM` accetta `2. (dopo 1)`: tolta l'annotazione il titolo è vuoto; `slice_titles` salta i recinti di codice e si ferma alla sezione dopo (`tests/test_specdoc.py:30`, `:35`) | titolo vuoto rifiutato; un test che lega `len(slice_entries(t))` a `specdoc.slices(t)` | D2 |
| 4 | «`ghcli.call` prende `errors` solo da una chiamata GraphQL» | `call` riceve solo `args` (`ghcli.py:377`); la chiamata GraphQL ha `graphql` come ultimo argomento (`ghcli.py:431`) | riconoscerla dall'ultimo argomento | D3 |
| 4 | `_own_repo` all'inizio di `_run_field_value` (e delle altre tre) | `set_field` chiama già `_own_repo` per la bacheca di progetto del repo (`ghops.py:531-585`); la voce PP:198 parla della bacheca principale | vedi D4 | D4 |
| 6 | «al più tre svuotamenti», tutti `ghdrain.drain(..., force=True)` | `force` ignora le attese e conta un tentativo per ogni rifiuto (`ghdrain.py:403-410`); `MAX_REJECTED = 3` | solo il primo con `force` | D5 |
| 6 | test in `tests/test_cli.py`; attese di `err` da aggiornare a `tests/test_board_cli.py:368-369` | `tests/test_cli.py` non ha test di `board`; i test del comando sono in `tests/test_board_cli.py` (`CliWiringTest` `:288`, `QueueCommandsTest` `:334`); fuori da un repo cambiano anche le attese di `:375` e `:381-383` | il test del passaggio della cartella accanto agli altri; elenco completo delle attese | D6 |
| 5, 8, 10 | «con la coda spenta (stessa condizione di `submit`)» in `start --spec`, `adopt`, `open-pr` | la condizione è scritta solo dentro `ghqueue.submit` (`ghqueue.py:211-214`); i moduli del flusso non possono importare `ghqueue` (canarino); `boards.board_on` (`boards.py:520`) è un'altra condizione (anche `foreign` e repo non di github.com) | una funzione sola in `slicing` | D7 |
| 9 | «i test che fissano la versione corrente (`tests/test_b1_scripts.py`, `tests/test_p5_scripts.py`, `tests/test_gate_evaluate.py`)»; `test_version_is_0_3_0` senza file | corrente solo `tests/test_p5_scripts.py:844`; gli altri due file hanno `0.2.0` come nome di prova (verdi con `0.3.0`, P5); `tests/test_manifest.py:89-90` confronta già `plugin.json` con `VERSION` | cambia una riga sola; il test nuovo in `tests/test_manifest.py` | D8 |
| 9 | `slice` del blocco letto dal gate | il blocco viene dal corpo della PR (`verdict.py`, `prblock.parse(facts.body)`): è testo di chi apre la PR, `slice` può non essere un oggetto | casi in più nel test del blocco che mente | D9 |
| 10 | «una seconda lettura `gh.issue`»; `test_adopt_off_reads_nothing`: «né una seconda lettura dell'issue» | `adopt` legge già l'issue due volte (`adopt.py:188`, `:486`), lo dice anche il piano | il test conta le letture rispetto a oggi; errori presi sul posto | D10 |
| 6 | scheda `Da fare` di Sk nel gruppo della madre | la scheda del lavoro Sk sta nel gruppo Sk (`ghqueue.group_of`, `ghqueue.py:126`): tra gruppi diversi non c'è ordine | `pending_cards` salta le Sk con un lavoro locale | D11 |
| 6 | eccezione del passo delle fette presa dentro `refresh` | il runner prende `(Exception, _Timeout)` e `_Timeout` è un `BaseException` (`runner.py:45`, `:412`) | dentro `refresh` solo `Exception` | D12 |
| 3 | «un aiuto di test `merge_pr_closing(number)`» | nessun test importa `tests/fakegh.py` come modulo; i test scrivono il file dei dati | dire dove sta e cosa prende | D13 |
| Fatti | `init.py:668`; `prblock.py:10-36` | `init.py:573`, `:781`; `prblock.py:11-36` | righe | D14 |
| 5, 6 | `plan_slices` dà `off` «con la coda spenta» | `submit` non guarda il repo segnato come di un altro account (`ghqueue.py:211-214`): le voci entrano in coda e finiscono `done` senza numero | `off` anche per un repo già `foreign` | D15 |
| 10 | `slicegh.recognize(..., owner)`: autore = proprietario del repo | `_own_repo` confronta senza maiuscole (`ghops.py:323`); `close_parent` (Task 4) usa il login dell'agente | stesso confronto senza maiuscole | D16 |

## 4. Per coppie di task

| Produce | Consuma | Cosa passa | Esito |
|---|---|---|---|
| 1 | 5, 6, 10 | `SliceEntry`, `slice_entries`, `slice_deps`, `SliceFormatError`, `MAX_SLICES` | coerente. `slice_deps` dà `dict[int, tuple]`, `slice_plan.deps` in `meta` ha chiavi di testo (`"<k>"`): la conversione è di `slicing`, da dire nel brief del Task 5 |
| 2 | 6 | `CONFIRM` non serve al 6; `board_cli.py` è toccato da tutti e due (righe lontane: `:36` e `:352-365`) | nessun conflitto di testo; mai in parallelo (non è previsto) |
| 3 | 4 | `PATCH` con `state_reason`, lista delle sotto-issue | coerente; il `PATCH` oggi è servito dalla rotta della sonda (`_C4_PROBE_ROUTES`), che il Task 3 allarga |
| 3 | 9 | `GET …/parent` (200, 404), lettura dell'issue S | coerente; `github.parent` usa `ghcli.api(..., include=True)` come `github.issue` |
| 3 | 10 | lista paginata con `--jq`, `author_association`, issue create dalla coda leggibili dal flusso | coerente; la forma va accanto a `fakegh.py:1605` |
| 3 | 7, 8 | `merge_pr_closing` | da precisare (D13) |
| 4 | 5 | `KINDS["parent_close"]`; `tests/test_outbound_canaries.py` toccato da tutti e due (`CLEAN`, `GHOPS_WRITES` il 4; `COVERED_PRODUCERS` e il caso nuovo il 5) | coerente; **mai in parallelo** |
| 4 | 7 | `OPS["parent_close"]`, `close_parent` con `transient` a stato non nullo | coerente con `ghdrain.py:364`, `:403-410` |
| 5 | 6 | `plan_slices`, `advance`, `pending_cards`, `mark_cards`, `first_issue` | coerente; manca la funzione «coda accesa» (D7) e il caso `foreign` (D15) |
| 5 | 7 | `advance` (il 7 lo allarga), `close_sent` nelle due chiavi | coerente; stesso file e stesso test (`slicing.py`, `tests/test_slicing.py`) |
| 5 | 8 | `advance`, `pr_target`, `SliceTarget` | coerente; `openpr.facts` ha già `conn`, `state`, `cfg` (`openpr.py:400`) |
| 5 | 10 | `record_slice_of`, `record_plan_from_github` | coerente; manca «coda accesa» (D7) |
| 5 | 11 | `slice_info` | coerente; `work_summary` ha già `conn` |
| 6 | 7 | `board sync` con la cartella, usato da `test_parent_close_after_second_merge_closes` | coerente; dipende da D5 (quale svuotamento manda `parent_close`) |
| 8 | 9 | la forma di `slice` (decisione 7) | coerente; i test del gate scrivono il blocco a mano con `prblock.render` di un dizionario (`tests/test_criteria_p4.py:68`, `tests/test_gate_github.py:52`), non passano da `FIELDS` |
| 9 | 8 | `VERSION` per l'avviso sul gate vecchio | coerente; `test_openpr` è verde con `0.3.0` (P5) |
| 10 | 12 | testi dei rifiuti e degli avvisi di `start --spec` | coerente; il Task 12 li copia nelle skill |
| 1-11 | 12 | nomi, testi, campi | coerente; `docs/uso` non cita oggi nessuna versione come corrente (D8) |

## 5. Per task

| Task | Test previsti contro il codice reale | Nomi che esistono già | File condivisi con altri task | Esito |
|---|---|---|---|---|
| 1 | fattibili; mancano titolo vuoto e legame con `slices` (D2) | nessuno | nessuno | coerente |
| 2 | `test_plan_registration_and_size_are_atomic`: fattibile (`sizes.decide` apre `db.tx` e si unisce, `sizes.py:27`); dopo la transazione serve `set_phase(..., "execution", "advance")` come `scope.py:63-64`. `test_claim_board_unexpected_error_is_a_note`: la nota è già «bacheca non aggiornata: …» (`start.py:79`). `test_confirm_accepts_si_without_accent`: **rompe tre test esistenti** (D1) | nessuno | `board_cli.py` e `tests/test_board_cli.py` con il 6; `start.py` e `tests/test_start.py` con il 10 | coerente dopo D1 |
| 3 | fattibili; `merge_pr_closing` da collocare (D13) | nessuno | `tests/fakegh.py` è letto da quasi tutti i test come programma | coerente |
| 4 | fattibili; `issue_close` provato (P1); `_own_repo`: D4; `errors`: D3 | nessuno | `tests/test_outbound_canaries.py` con il 5 | coerente dopo D4 |
| 5 | fattibili; il filtro si comporta come il piano prevede (P6); `test_submit_callers_are_covered` verde solo con `slicing` in `COVERED_PRODUCERS` (P4) | nessuno | `slicing.py`, `tests/test_slicing.py` con il 7; `tests/test_outbound_canaries.py` con il 4 | coerente; D7, D15 |
| 6 | fattibili; `test_three_slices_propose_issues_and_start_spec` esiste (`tests/test_l2acts.py:281`) e resta uguale senza token; `test_sync_prints_summary` esiste (`:363`); D5, D6, D11, D12 | i due esistenti, già nominati dal piano | `board_cli.py` con il 2; `boards.py` solo qui | coerente dopo D5 e D6 |
| 7 | fattibili: `merge_detected` e la fase `closed` sono come dice il piano | nessuno | `slicing.py` con il 5 | coerente |
| 8 | `test_fields_order_with_new_fields` esiste (`tests/test_prblock.py:44`); `prblock.build` oggi fa `list(DEFAULTS[key])` (rompe con `None`: il piano lo dice); `prereq.gate_status` esiste (`prereq.py:55`) | uno, già nominato | `openpr.py` solo qui | coerente |
| 9 | fattibili; `GateInputs` prende due campi con valore predefinito in coda (`model.py:54-79` ha già campi con predefinito in fondo); D8, D9 | `test_tg_branch_with_other_closed_issue_is_red_and_no_waivers` (`:901`), già nominato | `tests/test_gate_evaluate.py` solo qui | coerente |
| 10 | fattibili; D7, D10, D16 | nessuno | `start.py`, `tests/test_start.py` con il 2 | coerente dopo D7 |
| 11 | fattibili; `test_snapshot_shape` esiste (`:68`) | uno, già nominato | nessuno | coerente |
| 12 | `test_version_in_docs_matches`: oggi nessuna pagina d'uso cita la versione corrente (D8); gli altri fattibili | nessuno | tocca i documenti di tutti | coerente |

Nessun nome di test nuovo dei Task 1-12 coincide con un test esistente, salvo i cinque che il piano dichiara di cambiare o di lasciare uguali.

### Paralleli

| Coppia | Esito | Perché |
|---|---|---|
| revisione Task 1 con implementatore Task 2 | **confermato** | file disgiunti (`specdoc.py`, `tests/test_specdoc.py` contro `apply.py`, `start.py`, `board_cli.py` e i loro tre test); il Task 2 non usa niente del Task 1 |
| revisione Task 2 con implementatore Task 3 | **confermato** | il Task 3 tocca solo `tests/fakegh.py` e `tests/test_fakegh.py`. Avvertenza: i test del Task 2 (`tests/test_start.py`, `tests/test_board_cli.py`) lanciano `fakegh` come programma; un rosso visto mentre il Task 3 lo sta scrivendo si rilancia dopo il suo commit prima di contarlo |
| revisione Task 8 con implementatore Task 9 | **confermato** | nessun file di test in comune: il Task 8 ha `test_prblock`, `test_prbody`, `test_openpr`, `test_finishcheck`; il Task 9 `test_gate_evaluate`, `test_gate_github`, `test_criteria_p4`, `test_manifest` e la riga `tests/test_p5_scripts.py:844`. I test del gate scrivono il blocco a mano. `test_openpr` è verde con `0.3.0` (P5). Condizione: una correzione del Task 8 che cambi la forma di `slice` (decisione 7) ferma il Task 9 |
| revisione Task 10 con implementatore Task 11 | **confermato** | file disgiunti (`gh.py`, `slicegh.py`, `start.py`, `adopt.py` contro `snapshot.py`, `tests/test_snapshot.py`); il Task 11 consuma `slicing.slice_info` del Task 5, niente del Task 10 |

| Mai in parallelo | Esito | Perché |
|---|---|---|
| revisione Task 3 con Task 4 | **confermato** | i test del Task 4 (`close_parent`) girano sulle rotte di `fakegh` che la revisione può ancora cambiare |
| Task 4 e Task 5 | **confermato** | stesso file `tests/test_outbound_canaries.py`; il 5 consuma `KINDS["parent_close"]` |
| Task 5 e Task 6 | **confermato** | il 6 consuma tutte le firme di `slicing` |
| Task 6 e Task 7 | **confermato** | il 7 riscrive `advance`, che il 6 aggancia; il test del 7 usa `board sync` con la cartella |
| revisione Task 11 con Task 12 | **confermato** | il 12 documenta i campi del 11 (`gestionale.md`) e chiude con la suite intera sui testi di tutti |

## 6. Conflitti

Conteggio: **A 1, M 3, B 12.** Nessun conflitto tocca una scelta dell'utente (scritture solo dal codice di tollgate attraverso `ghqueue.submit`, modelli, token in un file protetto): vedi la nota in fondo.

### D1 (M) — `CONFIRM` con `si`: tre test esistenti dicono il contrario
- **Dove:** P:188, P:190, P:192 (Task 2); `bin/tollgate_core/board_cli.py:36`, `:159`, `:260`, `:320`; `tests/test_board_cli.py:254-259`, `:713-717`, `:807-812`.
- **Cosa:** i tre test rifiutano oggi `si` e `SI` («Decisione 4: la conferma è solo `sì`»). La risposta passa da `.strip().lower()`, quindi con `si` nell'elenco passa anche `SI`, mentre il Task 2 scrive «solo `sì` e `si`, nient'altro». Il piano nomina il file di test ma non dice che tre test esistenti cambiano.
- **Ruling proposto:** il Task 2 toglie `si` e `SI` dagli elenchi dei rifiuti dei tre test (restano `no`, vuoto, `EOFError`, `KeyboardInterrupt`), aggiunge il test nuovo con `si`, `SI` e `Sì`, e aggiorna il commento di `:36` («decisione 4 di C4a superata dalla decisione 20 di C5»). Le maiuscole restano accettate, come già oggi per `SÌ`. Il Task 12 lo annota nella revisione 41.
- **Costo se sbagliata:** una risposta in più accettata su tre comandi che girano solo da un terminale vero; nessun effetto fuori.

### D2 (B) — Task 1: titolo vuoto e numero di voci
- **Dove:** P:176, P:180; `bin/tollgate_analysis/specdoc.py:11`, `:30-40`; `tests/test_specdoc.py:30`, `:35`.
- **Cosa:** `2. (dopo 1)` è una voce valida per `_ITEM`; tolta l'annotazione il titolo è vuoto e la sotto-issue si chiamerebbe ` (fetta 2/3)`. Inoltre il piano non dice che `slice_entries` conta le stesse voci di `slice_titles` (recinti di codice saltati, fine alla sezione dopo): `approve_spec` confronta `specdoc.slices` e poi usa `len(entries)`.
- **Ruling proposto:** una voce il cui titolo resta vuoto è un `SliceFormatError` («manca il titolo della fetta k»); `slice_entries` usa lo stesso scorrimento di `slice_titles`; in `test_slice_entries_plain` un'asserzione `len(slice_entries(t)) == specdoc.slices(t)` sui due testi con i recinti.
- **Costo se sbagliata:** una spec con una voce di sola annotazione va riscritta; nessun altro.

### D3 (B) — Task 4: come `ghcli.call` riconosce GraphQL
- **Dove:** P:212, P:216 (`test_rest_errors_key_is_not_a_failure`); `bin/tollgate_core/ghcli.py:377-409`, `:428-433`.
- **Cosa:** `call` riceve solo la lista degli argomenti. `graphql()` la costruisce con `graphql` come ultimo argomento.
- **Ruling proposto:** `errors` si legge solo quando l'ultimo argomento è `graphql`. L'effetto è limitato a una risposta REST 2xx con la chiave `errors`: per i 4xx `classify` decide dallo stato (`ghcli.py:357`), e il limite secondario REST si legge da `stderr`. Unico lettore di `Reply.errors` in `bin/`: `ghops.py:406`, su una risposta GraphQL.
- **Costo se sbagliata:** nessuno visibile; un REST 2xx con `errors` tornerebbe `transient` come oggi.

### D4 (A) — Task 4: `_own_repo` «all'inizio» delle quattro `_run_*` rompe quattro test di `tests/test_ghops.py`
- **Dove:** P:212 («`_own_repo` all'inizio di `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_field_value`, `_run_parent_close`»), P:216 (`test_slice_ops_refuse_foreign_repo`), decisione 20 (P:121), PP:198; `bin/tollgate_core/ghops.py:319-324`, `:546-553`, `:961-988`; `tests/test_ghops.py:660-671`, `:749-763`, `:1119-1121`. Provato con la sonda P2.
- **Cosa:** due cose diverse.
  1. *L'ordine.* Un payload malformato oggi è `rejected` **senza nessuna chiamata** (`test_malformed_payloads_are_rejected`, `test_refusals_without_a_call_have_no_status`). Con `_own_repo` in testa parte prima la lettura `Viewer`, e i due test sono rossi.
  2. *Quale bacheca.* `test_foreign_repo_rejected` (`:1119-1121`, in `HealTest` e `HealSevereTest`) fissa che «una bacheca che non è di tollgate non si controlla (decisione 18: solo le bacheche di tollgate)»: un `field_value` su un Project qualunque da un repo di un altro proprietario oggi **passa**. Con `_own_repo` in testa a `_run_field_value` è `ForeignRepo`. La voce PP:198 chiede il controllo solo per il Project «tollgate» (bacheca principale); la bacheca di progetto del repo ce l'ha già in `set_field` (`:551-553`).
- **Ruling proposto:**
  - `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_parent_close`: `_own_repo` **dopo** `_args` e prima di ogni lettura dell'issue, come `_run_assignee` (`ghops.py:968-973`).
  - `field_value`: `_run_field_value` non cambia; in `set_field` la condizione di `:551-553` diventa «bacheca di progetto del repo **oppure** `project_title == boardview.MAIN_TITLE` con `target == "issue"`», sempre dopo i controlli che non chiamano.
  - `test_slice_ops_refuse_foreign_repo` prova `field_value` sulla bacheca principale e su quella del repo, e che un Project qualunque continui a passare (la riga `:1121` resta com'è); «nessuna lettura dell'issue» resta vero (`Viewer` è l'unica chiamata).
  - Il brief del Task 4 lo dice con queste parole, e il Task 12 corregge la frase della decisione 20.
- **Costo se sbagliata:** se l'utente volesse il controllo su ogni Project, un `field_value` verso un Project non di tollgate da un repo altrui resterebbe possibile; oggi nessun produttore lo manda.

### D5 (M) — Task 6: tre svuotamenti con `force` in un solo `board sync`
- **Dove:** decisione 6 (P:105), P:252; `bin/tollgate_core/board_cli.py:352-365`, `bin/tollgate_core/ghdrain.py:182-208`, `:403-410`, `bin/tollgate_core/ghqueue.py:251-283`. Provato con la sonda P7.
- **Cosa:** `force` ignora le attese e conta un tentativo a ogni rifiuto. Con tre svuotamenti forzati una voce estranea alle fette che GitHub rifiuta va da 0 a 3 tentativi ed è `abandoned` in **un** comando (oggi ne servono tre). Il piano non dice poi quale riga stampa `_drained` (una per svuotamento o una sola), né cosa fare se uno svuotamento dopo il primo torna `locked` o `blocked`.
- **Ruling proposto:** solo il primo svuotamento con `force=True`; il secondo e il terzo con `force=False` (le voci appena messe in coda da `advance` partono lo stesso: P7). Una sola riga alla fine, con `done`, `retry`, `abandoned` e `skipped` sommati; il ciclo si ferma al primo `locked` o `blocked`, e l'uscita è quella di oggi (`0` per `locked`, `1` con la riga del blocco). `test_board_sync_creates_and_links_in_one_run` resta com'è: bastano due svuotamenti per creare e collegare.
- **Costo se sbagliata:** una `sub_issue` che sta dietro una voce del gruppo ancora in attesa parte al primo hook invece che nello stesso comando.

### D6 (B) — Task 6: dove stanno i test di `board sync` e quali attese cambiano
- **Dove:** P:153-166 (mappa: `tests/test_cli.py`), P:252, P:256; `tests/test_board_cli.py:288-294`, `:363-387`; `bin/tollgate_core/cli.py:322-324`.
- **Cosa:** `tests/test_cli.py` non ha nessun test di `board`. I test del comando chiamano `cli.main` nel processo (`run_main`), quindi la cartella è quella della suite. Fuori da un repo la riga di `_align_repo` arriva su `err` a ogni `board sync` che supera `_token_ready`: cambiano le attese di `:368-369`, `:375` e `:381-383`; solo `:387` (token assente) resta uguale.
- **Ruling proposto:** il test «`cli.py` passa la cartella» va in `tests/test_board_cli.py`; la cartella si fissa con `mock.patch.object(Path, "cwd", …)` in `setUp` di `QueueCommandsTest`, mai con `os.chdir`; il brief elenca le quattro attese.
- **Costo se sbagliata:** un test che passa in locale e non in CI (o il contrario), come il piano già teme.

### D7 (M) — Manca la funzione «coda accesa» per `start --spec`, `adopt`, `open-pr`
- **Dove:** «Global Constraints» (P:76), decisioni 7, 11, 16, 18; P:224-238 (Interfaces del Task 5), P:301-304 (Task 10); `bin/tollgate_core/ghqueue.py:211-214`, `bin/tollgate_core/boards.py:520`; `tests/test_outbound_canaries.py:341-355`.
- **Cosa:** la condizione «token `present` e `[board] enabled`, repo di github.com» è scritta solo dentro `submit`. `start`, `adopt` e `slicegh` devono saperla **prima** di leggere GitHub, ma non possono importare `ghqueue` (il canarino diventa rosso), e `boards.board_on` risponde a un'altra domanda. Il piano dà la condizione a parole ma nessuna firma; `recognize(state, main, issue, owner)` non ha `cfg`.
- **Ruling proposto:** il Task 5 produce `slicing.queue_on(state, cfg, repo_key) -> bool`, la stessa espressione di `submit` più `outbound.repo_slug(repo_key) is not None`; la usano `plan_slices`, `advance`, `pr_target` e, nel Task 10, `start` e `adopt` (che chiamano `recognize` solo se è vera). Un test in `tests/test_slicing.py` lega `queue_on` falso a `submit` → `off` o `skipped`.
- **Costo se sbagliata:** due copie della condizione che si allontanano: `start --spec` che legge GitHub con le bacheche spente, o che salta il controllo delle dipendenze con le bacheche accese.

### D8 (B) — Task 9 e 12: quali test fissano la versione
- **Dove:** P:286, P:292 (`test_version_is_0_3_0`), P:328 (`test_version_in_docs_matches`); `tests/test_p5_scripts.py:844`, `tests/test_gate_evaluate.py:934`, `:969`, `tests/test_b1_scripts.py:1074`, `:1082`, `tests/test_manifest.py:89-90`, `docs/uso/limiti.md:81`, `:93`, `:97`, `:101`. Provato con la sonda P5.
- **Cosa:** con `0.3.0` l'unico rosso è `tests/test_p5_scripts.py:844`. Gli altri `0.2.0` sono nomi di prova o storia. `test_version_is_0_3_0` non ha un file. Nessuna pagina di `docs/uso` cita oggi la versione corrente; `limiti.md` cita `0.2.0` quattro volte come storia.
- **Ruling proposto:** il Task 9 cambia la sola riga `:844` (meglio: con `VERSION` importata) e mette `test_version_is_0_3_0` in `tests/test_manifest.py`; non tocca `test_b1_scripts.py` né `test_gate_evaluate.py:934`, `:969`. Il Task 12 scrive `test_version_in_docs_matches` sulla sola frase nuova di `emergenze-e-aggiornamenti.md` e non sulle righe «Dalla 0.2.0» di `limiti.md`.
- **Costo se sbagliata:** una riga di storia riscritta, o un test dei documenti che non controlla niente.

### D9 (B) — Task 9: `slice` nel blocco è testo di chi apre la PR
- **Dove:** decisione 10 (P:109), P:288, P:292; `bin/tollgate_gate/verdict.py:145-152`, `bin/tollgate_gate/evaluate.py:681-712`.
- **Cosa:** il blocco viene da `prblock.parse(facts.body)`, che non controlla i campi: `slice` può essere un testo, una lista, o avere `issue` non intero. `verdict` decide se leggere `…/parent` guardando proprio quel campo.
- **Ruling proposto:** una sola funzione pura in `evaluate` che dà `(S, N)` solo se `slice` è un oggetto con `issue` e `parent` interi (non `bool`); la usano `verdict`, `issue` e `waiver_issue`. `test_slice_pr_red_when_block_lies` prende anche `slice` = `"x"`, `[]`, `{"issue": "7", "parent": 7}`, `{"issue": true, "parent": 7}`: rosso `closes_mismatch`, nessuna eccezione, nessuna lettura di `…/parent`. `github.parent`: come `github.issue` (`github.py:152-157`), 404 → `None`, ogni stato diverso da 200 → `GhError`.
- **Costo se sbagliata:** un gate che si ferma con un errore invece di dare rosso su un blocco malformato.

### D10 (B) — Task 10: le letture dell'issue in `adopt` e gli errori del passo nuovo
- **Dove:** P:304, P:308 (`test_adopt_off_reads_nothing`, `test_adopt_github_error_is_a_warning`); `bin/tollgate_flow/adopt.py:27`, `:88`, `:188`, `:398-400`, `:484-490`.
- **Cosa:** oggi un'adozione legge l'issue due volte; quella del piano è la terza, e «nessuna seconda lettura» nel test non è verificabile alla lettera. Il passo nuovo può sollevare anche `db.DbError` o `sqlite3.Error` (`record_slice_of`, `record_plan_from_github` con `meta` illeggibile): fuori da `_adopt` finirebbero in `except ERRORS` (`:88`), cioè un rifiuto a lavoro già creato.
- **Ruling proposto:** il test conta le letture dell'issue e delle sotto-issue e le confronta con un'adozione senza token (stesso numero, nessuna `sub_issues`). Il passo nuovo prende sul posto `gh.GhError`, `sqlite3.Error`, `db.DbError` e `ValueError` e aggiunge un avviso, come `claim_board`.
- **Costo se sbagliata:** una lettura in più per adozione, oppure un'adozione riuscita riportata come fallita.

### D11 (B) — Decisione 19: la scheda `Da fare` di una fetta già partita
- **Dove:** decisione 19 (P:120), P:233, P:251; `bin/tollgate_core/boards.py:407-419`, `bin/tollgate_core/ghqueue.py:126-128`, `:251-283`.
- **Cosa:** la scheda `Da fare` di Sk sta nel gruppo della madre N, quella del lavoro Sk nel gruppo Sk: tra gruppi diversi la coda non tiene l'ordine. Se la voce `Da fare` è ancora in attesa quando la fetta parte, può arrivare dopo `In corso`. Inoltre tutte le voci delle fette stanno nel gruppo N, lo stesso delle schede della madre: una voce delle fette in attesa di riprova ferma le schede della madre fino alla riprova.
- **Ruling proposto:** `pending_cards` salta (e segna in `cards`) le Sk che hanno già un lavoro locale nello stesso repo; il resto si accetta e va in `limiti.md` («la scheda della madre può aggiornarsi in ritardo mentre le sotto-issue sono in coda»). Un test in più in `test_pending_cards`.
- **Costo se sbagliata:** una scheda in `Da fare` per una fetta in corso, finché il lavoro della fetta non cambia fase.

### D12 (B) — Task 6: cosa prende `refresh` attorno al passo delle fette
- **Dove:** P:251; `bin/tollgate_hooks/runner.py:45`, `:404-414`; `bin/tollgate_core/ghdrain.py:106`.
- **Cosa:** il runner prende `(Exception, _Timeout)`; `_Timeout` è un `BaseException` e deve arrivare al runner. `ghdrain.log_error(state, error, secrets, at)` esiste con questa firma.
- **Ruling proposto:** dentro `refresh` un `except Exception` (mai `BaseException`), con `from . import ghdrain` nel ramo dell'errore e `ghdrain.log_error(state, e, (), now)`. `test_refresh_advance_error_is_logged` controlla anche che un `_Timeout` passi.
- **Costo se sbagliata:** un hook che non rispetta il suo tempo massimo.

### D13 (B) — Task 3: dove sta `merge_pr_closing`
- **Dove:** P:200; `tests/fakegh.py` (programma, nessun test lo importa come modulo); `tests/test_sync.py`.
- **Cosa:** «un aiuto di test `merge_pr_closing(number)`» non dice il modulo né da dove prende i dati.
- **Ruling proposto:** una funzione in `tests/helpers.py`, `merge_pr_closing(data_path, number)`, che riscrive il file dei dati di `fakegh` (PR `MERGED`, issue della prima riga `Closes` chiusa solo se la base è il ramo predefinito); il Task 7 e il Task 8 la importano da lì.
- **Costo se sbagliata:** due aiuti uguali in due file di test.

### D14 (B) — Righe citate che non corrispondono
- **Dove:** P:51 (`bin/tollgate_flow/init.py:668`), P:48 (`bin/tollgate_analysis/prblock.py:10-36`), P:55 («controlla sull'AST chi chiama `submit`»), P:274 («Sicurezza» prima di «Files» nel Task 8).
- **Cosa:** il ramo `tollgate-config/<VERSION>` è a `init.py:573` e `:781` (a `:668` comincia `propose`); `FIELDS` comincia a `prblock.py:11`; il canarino guarda chi importa `ghqueue`.
- **Ruling proposto:** il Task 12 corregge le righe quando chiude il piano; nessun effetto sul codice.
- **Costo se sbagliata:** nessuno.

### D15 (B) — `plan_slices` su un repo già segnato come di un altro account
- **Dove:** P:229, decisione 7 (P:106); `bin/tollgate_core/ghqueue.py:211-214`, `:417-421`; `bin/tollgate_core/boards.py:520`.
- **Cosa:** `submit` non guarda `foreign`: su un repo già segnato le n voci `issue` entrano in coda, il messaggio di `approve spec` dice «sotto-issue in coda», e lo svuotatore le chiude senza numero. La PR poi ripiega su `Closes #N` (decisione 7), ma l'utente non riceve la proposta a testo.
- **Ruling proposto:** `plan_slices` dà `off` anche quando `repo_key` è in `ghqueue.foreign(conn)`, come `boards.board_on`; un caso in `test_plan_off_without_token`.
- **Costo se sbagliata:** n voci inutili in coda e un messaggio che promette sotto-issue che non arrivano.

### D16 (B) — Task 10: il proprietario del repo in `recognize`
- **Dove:** decisione 11 (P:110), P:302; `bin/tollgate_core/ghops.py:319-324`.
- **Cosa:** `recognize` confronta l'autore delle sotto-issue con il proprietario del repo; `_own_repo` e `close_parent` usano il login dell'agente, senza maiuscole. Su un repo proprio i due coincidono, ma il nome nello `slug` può avere maiuscole diverse dal login.
- **Ruling proposto:** confronto senza maiuscole (`.lower()`), con un caso in `test_recognize_statuses`.
- **Costo se sbagliata:** una fetta vera letta come `no_children` (avviso, dipendenze non controllate).

### Scelte dell'utente

Nessuno dei sedici conflitti chiede di cambiare una scelta dell'utente. Due note: **D1** cambia una decisione di C4a (decisione 4, «solo `sì`»), che non risulta registrata come scelta dell'utente: è la lezione di C4b riportata in I:279. **D4** tiene ferma la decisione 18 di C4b («solo le bacheche di tollgate»), fissata da un test, contro la lettera della decisione 20 di C5.

## Riepilogo

- Conflitti: **A 1** (D4), **M 3** (D1, D5, D7), **B 12** (D2, D3, D6, D8-D16).
- Paralleli: confermati tutti e quattro (revisione 1 con 2, revisione 2 con 3, revisione 8 con 9, revisione 10 con 11); confermati i cinque «mai in parallelo».
- I 33 «Fatti verificati»: 25 tornano sul codice, 1 torna con una riga sbagliata (D14), 6 sono pagine ufficiali non controllabili senza rete, 1 (limiti secondari) torna per la sola costante `WRITE_GAP_S`.
- Da decidere prima del Task 2: D1. Prima del Task 4: D3, D4. Prima del Task 5: D7, D15. Prima del Task 6: D5, D6.

**Stato: completo.** Copie temporanee cancellate, nessun processo lasciato vivo.
