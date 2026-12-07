# Decisioni del controller da portare nei task (prevalgono sul testo del piano)

## Tutti i task
- I file di dati del piano sono in questa cartella: `decisions.md` (decisioni 1-31; per la parte 1 valgono 1-19 e, della 22, O3, R e K2), `fatti-verificati.md`, `global-constraints.md`, `interfacce.md`, `scritture.md`, `review-focus.md`, `file-map.md`, `coverage.md`, `le-due-parti.md`, `prepara-utente.md`. Per i nomi vale il codice reale di `main` (regola 1 del piano principale): se un nome o una riga citata non torna, usa quello del codice e scrivilo nel report.
- Questa è la **parte 1** (C4b-1): niente tipi di voce, comandi, chiavi o testi che parlino di avvisi, Telegram, macchina o allineamento (salvo le frasi «fino a C4b-2…» della pagina, Task 7).
- Commit: oggetto che comincia con `tollgate C4b-1:`, un commit per task (più quelli dei giri di correzione), suite verde prima di ogni commit.

## Task 1
- (D20) Aggiorna anche i due test esistenti che cambiano esito invece di lasciarli accanto ai nuovi: `test_check_prints_scopes` (`tests/test_board_cli.py:161-179`: oggi `project` da solo esce con 0 e `repo` è «in più») e l'asserzione `REJECTED_GRAPHQL_TYPES == frozenset({"NOT_FOUND"})` (`tests/test_ghcli.py:551`).
- Il `grep` dello scan trova le righe del piano più `tests/test_board_cli.py:172` (lo stesso test sopra). La spec (3.1, 1.2, 7.4, 11.x) e il piano principale li aggiorna il Task 8, non il Task 1.

## Task 2
- (D6) R alla lettera: il ricontrollo scatta solo se l'ultima chiamata a `due()` non ha dato nessun (`id`, `rev`) non provato; uno svuotatore finito su voci non provate ma ferme (testa fallita sotto `force`, prima attesa di 60 s) non ricontrolla. Il ricontrollo chiama `due()` una volta e riprende il lucchetto solo se trova un (`id`, `rev`) non provato. Così `test_passes_stop_when_nothing_sent` regge con «al più due chiamate a `due()`».
- (D7) Puoi cambiare liberamente il valore di ritorno di `ghdrain._one` (interna, oggi `(None, True, False)` in quattro casi: `ghdrain.py:223`, `:225`, `:233`, `:246`) per distinguere: sostituita dopo la lettura, trattenuta dalla prima attesa (ferma il gruppo per tutto lo svuotamento), sostituita durante la chiamata (non ferma il gruppo). Scrivi nel report la forma scelta.
- (D8) «Tipo conosciuto» = sta in `outbound.KINDS`. Il salto dei tipi sconosciuti si fa in `ghqueue._due_rows`, così `due`, `kick` e `summary["due"]` dicono lo stesso; il ramo di `_one` per un tipo senza operazione resta.
- Oggi `drain` chiude il DB prima di lasciare il lucchetto (`ghdrain.py:145-148`, `:209-210`): R vuole una connessione dopo il rilascio. È un cambio di struttura atteso.
- `mark_failed` senza `rev` resta com'è (D18, minore rinviato).
- Non toccare `runner.py` (il passaggio di `urgent` da `run_hook` è del Task 6).

## Task 3
- (D11) `turn.TurnFacts.waiting` è annotato `list[dict]` (`turn.py:13`) ma `waiting_on` guarda solo se la lista è vuota: passagli i `WaitItem` filtrati e **non** toccare l'annotazione né `turn.py` (il nucleo non cambia).
- `test_stamp_type` prova il tipo `stamp` dal controllo del tipo, non da `KINDS` (nessun `Kind` lo usa fino al Task 5).

## Task 4
- (minore del Task 1) Aggiorna le docstring di `tests/fakegh.py:485` (`_not_found`) e `:914` (`_gql_reply`), che dicono ancora «S15 non registrato/non visto»: la sonda di C4b l'ha visto (`docs/verifiche/2026-11-30-c4b-sonda.md:43`); e il messaggio supposto di `node(id:)` per un id cancellato prende il punto finale che la sonda ha visto.
- (D1) Tocchi anche `tests/test_p4_ghguard.py`: cinque campioni nuovi in `C4_SAMPLES` (`:1059`) per `FieldOptions`, `SetOptions`, `LinkRepo`, `RepoCard`, `BoardItems`, con gli id già registrati nei dati del test. Senza, diventano rossi `test_c4_allows_product_documents`, `test_c4_every_id_registered`, `test_c4_refuses_unknown_query`. `spikes/gh-p4/ghguard.py` e `spikes/c4/probe.py` **non** si toccano.
- (D2) `repository.private` esiste già in `fakegh` (`tests/fakegh.py:79`, `:1255-1260`; `tests/test_fakegh.py:332-347`) con difetto **vero** per le REST: resta così. La regola nuova di GraphQL (`AddItem` di un'issue e `LinkRepo` con il solo `project` → `NOT_FOUND`, C4b S6 e S10) scatta **solo** con `private` scritto vero nei dati; la docstring di `fakegh` dice le due letture. I test nuovi usano `board_scopes` `project, repo`. I cinque file con `board_scopes` `project` (`test_board_cli.py:315`, `test_fakegh.py:49`, `test_ghdrain.py:139`, `test_ghops.py:73`, `test_outbound_canaries.py:383`) restano verdi.
- (D17) Ogni pezzo di `RepoCard` e `BoardItems` non visto dalla sonda (filtro per assegnatario, `subIssuesSummary`, `fieldValues(first: 30)`, `after`/`pageInfo`, `DraftIssue` dove non vista in un documento della sonda) ha accanto il commento «mai visto da GitHub vero». `id`, i conteggi e `rateLimit` di `RepoCard` vengono da `RepoCounts` del prodotto (visto, S16); `pageInfo` e `DraftIssue` da `ProjectItems` del prodotto (visto).
- `fakegh` ha già i gestori della sonda da cui partire (`_g_update_status`, `tests/fakegh.py:782-798`; `_g_checks`, `:828-856`); lo `Status` di un Project nuovo oggi ha i colori `GRAY` (`:631-633`): portalo a quelli di C4b S1.

## Task 5
- (dalla ri-revisione del Task 4) Nei `fieldValues` l'ordine dei nodi non è noto: non contare sulla posizione, salta solo i nodi senza `field`. `SetOptions` (e `C4UpdateStatus`) su un campo che non è a scelta singola dà ora un errore GraphQL nel finto.
- (dal Task 4) I nomi scelti nel Task 4 si usano così: l'alias `assigned` di `RepoCard` (issue aperte assegnate al login), la forma di `fieldValues` di `BoardItems` (frammenti testo, numero, scelta singola, con il nome del campo). **Leggi i valori per nome di campo** e salta i nodi senza `field` (`{}`: su GitHub vero i campi incorporati non chiesti, come il repository e gli assegnatari, arrivano vuoti); un `number` può arrivare come `Float` (`2.0`): confrontalo come numero, non come testo. `repository(owner:)` di `fakegh` risolve solo il proprietario vero del repo.
- (D11) `set_field` non riceve il `Target`: prende parametri per nome in più (per esempio `last_error=None` e ciò che serve al controllo dell'account, decisione 18); i chiamanti e i test esistenti restano validi.
- (D12) Aggiungi `CLEAN["repo_card"]` e l'asserzione `set(CLEAN) == set(outbound.KINDS)` in `tests/test_outbound_canaries.py` (`:55-66`); aggiorna gli elenchi chiusi di `tests/test_outbound.py` (`UPSERT`, `KEY_FIELDS`, `FIELDS`, `GOOD`, `BAD`, `:14-34`, `:105-112`), con valori sbagliati di `stamp` in `BAD`.
- (D16c, D16d, D16e) Correzioni delle «mia scelta» del progetto, già decise: «Aspettano te» conta le issue; `Fase` e `Ultima attività` si scrivono solo se l'attività è più recente; i Project si riconoscono dal titolo.
- `find_or_create_project` oggi si ferma al primo trovato (`ghops.py:289-292`): leggere tutte le pagine cambia il numero di chiamate solo con più pagine.
- `ForeignRepo` nella parte 1: tra questo task e il Task 6 è un `CallFailed` `rejected` qualunque; il trattamento in `ghdrain` lo fa il Task 6.

## Task 6
- (dalla revisione del Task 5) Il titolo della bacheca di progetto si costruisce con `boardview.project_title(repo)` dove `repo` è il nome **minuscolo** dello slug (come `ghops` lo confronta, `ghops.py` circa `:538`): con le maiuscole la riparazione da sé e il controllo dell'account (`ForeignRepo`) non scattano, in silenzio. Un test lo fissa con un repo dal nome con maiuscole.
- (dalla revisione del Task 3) Il campo `Task` ha la forma `<fatti>/<totali>` senza percentuale (decisione 9): non riusare `boardview.ratio`, che dà `12/30 (40%)` (quella forma è di `Issue chiuse` e `Fette`). `boardview.minute` solleva su un'ora non valida: chi lo chiama in `card_values` lo sa.
- (minori del Task 2, `ghdrain.py` e `ghqueue.py` che tocchi anche tu) (1) `ghqueue.broken` non guarda il tipo: una voce di un tipo sconosciuto con il payload illeggibile è ancora abbandonata. Salta in `broken()` le righe con `kind` fuori da `outbound.KINDS` (restano ferme per `_due_rows`) e aggiungi il caso a `test_unknown_kind_held_not_abandoned`. (2) Se `_release_lock` solleva, la connessione non si chiude (`ghdrain.py:171-172`): un solo `try/finally` esterno con `conn.close()` che avvolge i due blocchi, senza `except BaseException`. (3) Commento fuorviante a `ghdrain.py:176` («preso: un altro svuotatore manda lui le voci nuove» sta sul ramo opposto): riscrivilo. (4) Un test per il ramo di R con il lucchetto preso da un altro (un `flock` preso dentro l'involucro di `_release_lock`: il ricontrollo trova la voce ma non riprende). (7) A capo del docstring di `ghqueue.py` («…DB in sola lettura), come `peek`. L'unico ingresso…»).
- (note del Task 2) `ghqueue.peek(...).result` resta quello dell'ultimo `mark_done` anche quando la voce è tornata `pending` dopo una sostituzione: per sapere se una scheda esiste già su GitHub va bene, per sapere se l'ultimo payload è partito no (guarda `state`). Una voce sostituita dopo la lettura conta come «mandata» nei giri dello svuotatore.
- (D3) Aggiorna `test_hook_kicks_after_alarm_off` (`tests/test_ghdrain.py:736-764`): il finto `kick` prende `urgent=False`, e aggiungi l'asserzione sul valore. `runner._kick` passa `urgent` sempre per nome.
- (D5) `ghqueue.reopen_foreign` sta in `ghqueue.py` (la guardia dei canarini vuole lì ogni SQL che scrive `gh_queue`): tocchi anche `bin/tollgate_core/ghqueue.py` e `tests/test_ghqueue.py`. `board retry` senza `--id` toglie ogni `board_foreign:*` e riapre le voci `foreign` di ognuno; con `--id` solo quella voce; la riga stampata conta anche le riaperte.
- (D9) Il `try` attorno a `refresh` in `run_hook` prende `Exception` **e** `_Timeout` per nome (mai `BaseException` nudo); `ghdrain.log_error` importato dentro la funzione, come in `_kick`.
- (D10) I test mettono il token di prova con `tests.helpers.board_token(self)` (in `os.environ`: `run_hook` non lo legge da `env=`); per ogni caso «no» un controllo positivo accanto (lo stesso hook con un evento che produce). Ogni chiamata a `run_hook` passa `lab.ts.env()` (mai lo stato vero).
- (D14) Un test con un lavoro medio in un repo il cui nome **contiene come parola** il nome utente di prova: tutte le chiavi rifiutate, un `sync` per chiave, `board status` lo dice.
- (D15) Un veto con la regola `effects` nato da un controllo che non si carica o va in errore conta anch'esso come attesa: scrivilo nel report, nessun test in più.
- (D19) Il prefisso `board_foreign:` e le due funzioni che lo leggono e lo scrivono stanno in `ghqueue` (che `ghdrain` già importa); `boards` li riusa (`boards.FOREIGN_PREFIX` può essere lo stesso nome riesportato). Una voce chiusa `foreign` non entra in nessun contatore di `DrainResult` (non è abbandonata né saltata). `ForeignRepo` si prende **prima** di `except ghops.CallFailed` in `_one`, con `mark_done` e il suo `rev`.
- (D16a, D16b, D16d) Già decise: nessun commento, solo campi; per la taglia media solo il conteggio dei task; vince l'attività più recente.
- `test_kick_and_spawn_named_only_in_hook_path` (`tests/test_ghdrain.py:765`) resta verde solo se `boards.py` non nomina `kick` né `_spawn`.
- Nei test, `sessions.touch` e il `veto` usano lo stesso `now` (`runner.py:272`, `:350-351`): due hook con lo stesso `now=` non si superano; per «l'hook dopo» dai un `now` più avanti.
- I test di chiusura usano gli strumenti esistenti: `fl.cli("abandon", "7")` dopo l'atto (`tests/test_closing.py:55-58`) e `run_sync` con `fl.set_gh(prs=[pr(1, "MERGED", …)])` (`tests/test_sync.py:155-159`); la chiave del repo di `flowkit` è `github.com/prova/flow`.

## Task 7
- (dalla ri-revisione del Task 5) La riparazione delle colonne gira dopo ogni fallimento di una voce (ruling T5-M1): il riordino delle colonne dell'utente in fondo succede quindi più spesso; la pagina lo dice insieme alla voce sopra.
- (dalla revisione del Task 5) La pagina dice che quando tollgate ripara le colonne (`Status`) rimette quelle dell'utente dopo le sue cinque e riscrive le loro descrizioni (nessun valore perso); e che con due bozze dello stesso repo sulla bacheca principale scrive sulla prima nell'ordine di GitHub.
- (minori del Task 1) `test_no_page_promises_project_only` (`tests/test_docs.py:182`) prende anche «solo `project`» e «solo lo scope» (oggi nessuna pagina li dice); in `docs/uso/bacheche.md:11` «Il token serve solo per le bacheche» diventa «tollgate lo usa solo per le bacheche».
- (D13) La pagina dice che dopo un comando dal terminale la scheda si aggiorna al primo hook in quel repo: `board sync` da solo svuota la coda ma non ricalcola le schede.
- (D14) La pagina dice che un repo il cui nome **contiene come parola** il nome utente o il nome della macchina ha le due bacheche vuote (scritte rifiutate dal filtro, dette da `board status`).
- (D17) La pagina dice che i documenti nuovi sono alla prima prova con l'uso (decisione 16) e che, oltre ai campi di tollgate, i campi dell'utente sulla bacheca di progetto possono non essere letti (`fieldValues(first: 30)`).
- Le parole che la pagina copia da `board status` e `board retry` devono essere quelle stampate dal codice del Task 6 com'è dopo la sua revisione.

## Task 8
- (dal Task 6) La voce di `meta` `board_refused:<repo_key>` ha la forma `{<chiave>: {"fp", "fields", "codes"}}`: l'impronta si calcola solo sui campi che il filtro ha rifiutato (giro 1 della revisione del Task 6). La spec 12.2 lo scrive così; nella nota datata del piano principale e nel progetto di C vale la stessa forma. Il segno dei repo di altri sta in `ghqueue` (`FOREIGN_PREFIX`, `set_foreign`, `foreign`, `reopen_foreign`), `boards` lo riusa (D19). `board_card_at:` vale `{"at", "phase"}`.
- (D4) La revisione 39 aggiorna anche la sezione 3.1 della spec (le righe dei comandi `board token …` e `board retry`/`board status`); allo Step 3 una nota datata alle decisioni 3 e 8 della sezione 7 del piano principale (oggi dicono «basta project», `:131`, `:136`).
- (D13) Nota datata in 4.4 del progetto di C: nella parte 1 dopo un comando dal terminale le schede si aggiornano al primo hook; il comando esplicito è `board align` della parte 2.
- (D16a-e) Le cinque correzioni delle «mia scelta» vanno nelle note datate «a C4b-1 costruita» del progetto di C (4.1, 4.2, 4.4, 8), con il loro motivo.
- Per i nomi vale il codice dei Task 1-7 (per esempio `board_foreign:` in `ghqueue`, D19; `reopen_foreign`).

## Revisioni in parallelo
- Una revisione in parallelo con l'implementatore del task dopo è in sola lettura: il revisore legge il pacchetto di revisione e, se lancia un test, lo fa su una copia `git archive <commit>` resa repo (`git init` più un commit, `GIT_CONFIG_GLOBAL=/dev/null`) in `mktemp -d /tmp/tollgate-rev-XXXXXX`, mai nel worktree vivo. Le correzioni chieste aspettano la fine dell'implementatore in corso.
