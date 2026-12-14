# Task 10: report dell'implementatore

**Stato:** DONE_WITH_CONCERNS (i dubbi sono in fondo; nessuno blocca).
**Commit:** `6369a56` «tollgate C5: start --spec rifiuta una fetta con una dipendenza non unita, adopt riconosce le fette», sul ramo `c5-fette`, dopo `31b032f`.

## Cosa ho fatto

- **`gh.SubIssue` e `gh.sub_issues(state, cwd, n)`** (`bin/tollgate_flow/gh.py`). Gli argomenti sono quelli del brief alla lettera: `api --paginate repos/{owner}/{repo}/issues/{n}/sub_issues?per_page=100 --jq '.[] | {number, state, body, author: .user.login}'`. La funzione legge con `run_json_lines`, una riga per sotto-issue. `state` è in maiuscolo come in `gh.issue`. Un corpo o un autore nullo diventano `""` e `None`. Una riga senza numero intero (anche `bool`) dà `GhError`.
- **`bin/tollgate_flow/slicegh.py`** (nuovo):
  - `slice_line(body)` dà `(k, n, N)` dalla prima riga intera `tollgate: fetta k/n di #N` valida: solo cifre ASCII, k e n al più 3 cifre, `1 ≤ k ≤ n ≤ specdoc.MAX_SLICES`, `N ≥ 1`. Una riga fuori da queste condizioni non conta.
  - `children(state, main, n, owner)` dà le sotto-issue di tollgate di N per numero di fetta. Conta solo quelle con autore uguale al proprietario (con `.lower()`, D16) e con la riga che nomina proprio la madre N. Con due issue sulla stessa k vince il numero più basso.
  - `recognize(state, main, issue, owner)` dà uno dei cinque stati della decisione 11. Con `no_line` e `not_owner` non legge niente. Altrimenti fa una sola lettura delle sotto-issue della madre. Un `GhError` risale al chiamante.
  - `spec_deps(text, k)` dà le dipendenze della fetta k dalla spec (`slice_entries` più `slice_deps`). Se la spec non si legge per le dipendenze dà `(1,)` per k > 1 e il motivo. Questo vale per testo assente, `SliceFormatError`, nessuna voce (il caso `slice_entries == []` del carry, trattato in modo esplicito) e fetta non elencata.
- **`start --spec`** (`bin/tollgate_flow/start.py`): `_slice_of` gira dopo `gh.issue` e solo con `--spec`.
  - Con `slicing.queue_on` falso non legge niente: aggiunge la nota «bacheche spente: dipendenze non controllate» e usa la madre nulla.
  - Altrimenti chiama `recognize`. Un `GhError` è un rifiuto «lettura da GitHub non riuscita: …».
  - Rifiuti: `not_listed` (il testo della decisione 11), la fetta 1 («la fetta 1 è il lavoro #N: riprendilo con /tollgate:start #N») e ogni dipendenza j > 1 con la sotto-issue aperta. Le dipendenze aperte vengono rifiutate tutte, una riga per ciascuna, con il testo della decisione 11.
  - Avvisi, e il lavoro parte: `no_line`, `not_owner`, `no_children`, spec non leggibile per le dipendenze, sotto-issue di una dipendenza j > 1 che non esiste.
  - Il lavoro si crea, poi `_create` scrive sempre `slicing.record_slice_of` come registrazione (`steps.run("fetta", …)`), prima di `claim_board`. La madre resta nulla se la fetta non è riconosciuta.
- **`adopt`** (`bin/tollgate_flow/adopt.py`): `_slices` gira dopo la creazione del lavoro e dopo `issue.md`, prima di `claim_board`.
  - Con la coda spenta non legge niente. Scrive `slice_of:` a madre nulla solo se `ev.spec_header` non è nullo e `ev.spec_own` è falso.
  - Con la coda accesa fa una seconda lettura `gh.issue` e poi `recognize`.
  - Con `slice` scrive `record_slice_of`: madre, k e n dalla riga, dipendenze dalla spec dell'approvazione trovata (decisione 16). Aggiunge la riga «fetta k di n di #N, riconosciuta da GitHub».
  - Altrimenti legge `children` della sua issue. Se ce ne sono e non c'è un piano locale (`meta` `slice_plan:<id>`), scrive `record_plan_from_github`. Lì n è il massimo delle righe; `issues` sono le k riconosciute; `deps` e `spec` vengono dalla spec solo con l'approvazione propria, altrimenti `None`. Aggiunge la riga «piano a fette ricostruito da GitHub: x sotto-issue su n fette».
  - Senza sotto-issue e con un'approvazione d'altri scrive `slice_of:` a madre nulla.
  - `gh.GhError`, `sqlite3.Error`, `db.DbError` e `ValueError` diventano l'avviso «fette non riconosciute da GitHub: …» (D10), e l'esito resta `OK`.

## Test

Test nuovi:
- `tests/test_gh.py` `SubIssuesTest`: 4 test.
- `tests/test_slicegh.py`: 5 test, tra cui `test_recognize_slice`. `test_recognize_statuses` ha 11 casi: i cinque stati, le righe malformate e il caso D16 con le maiuscole. Ci sono anche il guasto di GitHub, `children` e `slice_line`.
- `tests/test_start.py` `StartSpecTest`: i 14 test del brief più `test_start_spec_refuses_every_open_dependency` e `test_start_without_spec_records_no_slice_of`.
- `tests/test_adopt.py` `AdoptSliceTest`: i 6 test del brief più `test_adopt_rebuilds_plan_without_own_spec`.

Come girano:
- `start` e `adopt` girano nel processo del test con `repo_key` = `github.com/prova/flow` (lo schema di `StartBoardTest`) e il token di prova `board_token(self)`.
- La madre e le sotto-issue stanno in `open_issues`.
- `test_adopt_off_reads_nothing` conta le letture nel log di `fakegh`, come chiede D10. Senza token e con `[board] enabled = false` si vedono le stesse letture: 2 dell'issue e 0 di `sub_issues`. Con la coda accesa: 3 e 1.
- `test_start_spec_off_skips_dependency_check` vede 1 lettura dell'issue e 0 di `sub_issues`.

**RED:**
- `task-10-red-slicegh.log`: `python3 -B -m unittest tests.test_gh.SubIssuesTest tests.test_slicegh` dà `ImportError: cannot import name 'slicegh'`, `FAILED (errors=7)`.
- `task-10-red-start.log`: `python3 -B -m unittest tests.test_start.StartSpecTest` dà `FAILED (failures=14, errors=2)`. Fallivano tutti i test nuovi salvo `test_start_without_spec_records_no_slice_of`, che è una guardia.
- `task-10-red-adopt.log`: `python3 -B -m unittest tests.test_adopt.AdoptSliceTest` dà `FAILED (failures=6, errors=1)`. Passava solo la guardia `test_adopt_without_spec_approval_records_no_slice_of`.

**GREEN** (`task-10-green.log`): `python3 -B -m unittest tests.test_gh tests.test_slicegh tests.test_start tests.test_adopt tests.test_layers tests.test_slicing` dà `Ran 252 tests … OK`. Ho girato a parte anche i test che leggono i moduli: `test_analysis_isolation`, `test_manifest`, `test_outbound_canaries`, `test_ghdrain`, `test_modelsfetch`, `test_eval_kit`. Risultato: `Ran 279 tests … OK`.

## Suite

`suite-task-10.log`, lanciata con le tre righe vincolanti (`PYTHONWARNINGS=error::ResourceWarning tests/run`):
- `== Python 3.11.16`: `Ran 5315 tests in 3314.911s`, `OK (skipped=16)`.
- `== Python 3.13.5`: `Ran 5315 tests in 2663.094s`, `OK (skipped=14)`.
- `exit 0`. Nel log 0 righe con «unclosed» o «ResourceWarning».

## File cambiati

- `bin/tollgate_flow/gh.py`
- `bin/tollgate_flow/slicegh.py` (nuovo)
- `bin/tollgate_flow/start.py`
- `bin/tollgate_flow/adopt.py`
- `tests/test_gh.py`
- `tests/test_slicegh.py` (nuovo)
- `tests/test_start.py` (helper `slice_row` e `mother_row` a livello di modulo, riusati da `test_adopt`)
- `tests/test_adopt.py`

## Scostamenti

1. **`record_slice_of` in `start` sta dentro `_create`**, come passo di `_Steps` prima di `claim_board`, e non dopo il ritorno di `_create`. Il motivo: `boards.claim` deve già vedere la fetta, e un errore di SQLite qui diventa «registrazione incompleta» come le altre registrazioni, non un'eccezione. Il risultato non cambia: la chiave si scrive sempre dopo la creazione.
2. **`slicegh.spec_deps` e `slicegh.slice_line` sono pubbliche**, anche se non sono nelle interfacce del brief. Le usano sia `start` sia `adopt`: la prima per le dipendenze della fetta, la seconda per calcolare n del piano ricostruito.
3. **Dipendenze con la spec non leggibile: `(1,)` per k > 1**, non `()`. La decisione 2 dice che la fetta 1 è sempre una dipendenza delle altre. Va in `slice_of.deps`, quindi in `depends_on` della fotografia.
4. **Le dipendenze aperte vengono rifiutate tutte insieme**, una riga ciascuna, non solo la prima.
5. **Il limite `n ≤ MAX_SLICES` e le fette in 1..n prima di `record_plan_from_github`** (carry del Task 5) li garantisce `slice_line`. Una riga che li viola non riconosce la sotto-issue, e n è il massimo delle righe valide. Non c'è quindi un secondo controllo in `adopt`, solo un commento che lo dice. Il test `test_recognize_statuses` («oltre 100», «riga oltre n») lo fissa.
6. **«Piano locale assente»** si controlla con la chiave `slicing.PLAN_PREFIX + id` in `meta`. Non c'è una funzione pubblica di `slicing` che lo dica senza confondere «assente» e «illeggibile». Comunque un `ValueError` di `record_plan_from_github` sarebbe un avviso.
7. **Con un errore di GitHub `adopt` non scrive `slice_of:`**, nemmeno con un'approvazione d'altri: non si sa se la fetta c'è. Lo fissa `test_adopt_github_error_is_a_warning`.

## Autorevisione

- **Completezza.** Ci sono tutti i test elencati nello Step 1 del brief, con quei nomi. Le voci del carry Task 10 sono coperte così:
  - `record_plan_from_github` si chiama solo senza piano locale, con n e k nei limiti.
  - Il caso `slice_entries == []` è trattato in modo esplicito.
  - D7: niente letture con la coda spenta.
  - D10: letture contate e i quattro tipi d'errore presi sul posto. Il test con `sqlite3`, `DbError` e `ValueError` usa un mock su `record_slice_of`.
  - D16: `.lower()` in `children`, con un caso in `test_recognize_statuses`.
  - `claim_board` non è toccata e nessun testo nuovo entra nelle sue eccezioni.
- **Sicurezza.**
  - La riga del corpo conta solo con `author_association == "OWNER"` sull'issue M, e per le figlie solo con l'autore uguale al proprietario (`repo_slug(key)[0]`).
  - Nei messaggi entrano solo numeri, il percorso della spec (dato dell'utente, già convalidato da `_slice`) e i testi di `SliceFormatError`, che citano solo numeri.
  - Nessun titolo o corpo letto da GitHub entra in un argomento di `gh`: gli argomenti sono numeri e costanti.
- **Stile.** Le righe di `bin/tollgate_flow/` stanno entro 100 colonne, come nei file vicini. I test stanno entro 117.
- **Nessun extra** fuori dal brief, salvo i due test di guardia e quello senza la spec propria, che servono a fissare i rami.

## Dubbi

1. **Dipendenze con la spec non leggibile.** Ho messo `(1,)` (scostamento 3). Se il controller vuole `()` quando la spec non si legge, si cambia una riga in `slicegh.spec_deps` e due attese nei test.
2. **Doppione sulla stessa k.** In `children` vince il numero più basso. Se M è un doppione collegato a mano su una k già presa da un'issue con numero più basso, `recognize` dà `not_listed`, e il testo di rifiuto dice di chiudere il doppione. Mi sembra coerente con la decisione 12, ma non è scritto da nessuna parte.
3. **`adopt` non avvisa** per `not_owner` e `not_listed`: il piano non lo chiede e non ho aggiunto righe. Con un'approvazione d'altri scrive comunque `slice_of:` a madre nulla.
4. **Righe malformate.** Il riconoscimento della riga è stretto: riga intera, niente spazi in testa o in coda, cifre ASCII. Un corpo modificato a mano su GitHub (per esempio con uno spazio aggiunto) diventa `no_line`, cioè un avviso e niente rifiuto.

## Giro 1

**Commit:** `14bed38` «tollgate C5: la fetta riconosciuta da GitHub, correzioni della revisione», dopo `ea40273`. Non è un amend.

### Cosa ho cambiato

- **I1** (`bin/tollgate_flow/adopt.py`, `_slices`). Il caso è un errore con un'approvazione della spec di un'altra issue (`foreign` vero). Nel ramo `except` l'avviso «fette non riconosciute da GitHub: …» resta. In più, ora scrivo `slice_of:` a madre nulla, dentro un suo `try` su `sqlite3.Error`, `db.DbError` e `ValueError`. Se anche quella scrittura fallisce, aggiungo l'avviso «chiave slice_of non scritta: …».
- **M1.** La tupla del ramo `except` di `_slices` ora prende anche `git.GitError` e `OSError`.
- **M2.** Ho tolto la lettura SQL diretta di `meta` (`planned`). Un piano locale già scritto lo rifiuta `record_plan_from_github` con `ValueError`, che diventa un avviso. Il ramo «senza sotto-issue e approvazione d'altri» ora è `elif foreign` e fa la stessa cosa di prima.
- **M3** (`slicegh.recognize`). Con `not_owner` ora `mother`, `k` e `n` sono nulli, come con `no_line`. Ho aggiornato anche il docstring di `Recognition`.
- **M5** (`tests/test_start.py`). `test_start_spec_off_skips_dependency_check` ora ha tre sotto-casi: senza token, `[board] enabled = false` con il token, e repo non di github.com (il `repo_key` vero dell'`origin` locale del banco). In tutti e tre: nessuna lettura di `sub_issues`, una sola lettura dell'issue, la nota, `slice_of:` a madre nulla. Per farlo, `slice_lab` prende `toml` e `start_here` prende `github`.
- **M7** (`adopt`). Ho aggiunto una riga d'avviso con soli numeri per ciascuno dei due casi:
  - `not_owner`: «#M porta la riga delle fette ma non l'ha scritta il proprietario del repo: fetta non riconosciuta».
  - `not_listed`: «#M dice di essere la fetta k di #N, ma GitHub non la elenca fra le sue sotto-issue: fetta non riconosciuta (collegala sotto l'issue #N con /tollgate:board retry e /tollgate:board sync, oppure a mano su GitHub)».
- **M9.** In `gh.SubIssue` ho messo `body: str = field(repr=False)`. `Recognition` non ha un campo corpo suo: i corpi stanno nelle `SubIssue` di `siblings`, che ora non lo stampano. Il docstring lo dice.
- M4, M6 e M8 non li ho toccati, come richiesto.

### Test

Test cambiati:
- `test_adopt_github_error_is_a_warning`: con l'approvazione d'altri ora si aspetta la chiave nulla.
- `test_recognize_statuses`, caso `not_owner`: ora si aspetta `(None, None, None)`.
- `test_start_spec_off_skips_dependency_check`: tre sotto-casi.

Test nuovi:
- `test_adopt_github_error_without_foreign_approval_records_nothing`. Un 500 della lista senza approvazione d'altri dà un avviso, nessuna chiave e l'esito `OK`. Poi un `GitError` e un `OSError` di `git.text_at` sulla sola spec, durante la lettura delle dipendenze: avviso, `OK`, chiave nulla per l'approvazione d'altri.
- `test_adopt_warns_not_owner_and_not_listed`. Gli avvisi esatti; un titolo canarino che non compare nelle righe; la chiave nulla.
- `test_body_not_in_repr` (`tests/test_slicegh.py`). Un corpo canarino non compare nel `repr` di `Recognition` né in quello di `SubIssue`.

**RED** (`task-10-fix1-red.log`). Comando: `python3.11 -B -m unittest tests.test_adopt.AdoptSliceTest tests.test_start.StartSpecTest tests.test_slicegh tests.test_gh`, e lo stesso con `python3`. Su tutti e due gli interpreti: `Ran 60 tests`, `FAILED (failures=7)`. I sette fallimenti:
- I1: `test_adopt_github_error_is_a_warning`.
- M1: i due sotto-casi `GitError` e `OSError`, che prima finivano nel rifiuto.
- M7: i due sotto-casi `not_owner` e `not_listed`.
- M9: `test_body_not_in_repr`.
- M3: il caso `not_owner` di `test_recognize_statuses`.

I tre sotto-casi di M5 erano già verdi. Il codice di `start` usa `slicing.queue_on`, che copre già i tre casi: quei sotto-casi aggiungono copertura, non correggono un difetto, quindi non potevano essere rossi.

**GREEN** (`task-10-fix1-green.log`). Comando: `python3.11 -B -m unittest tests.test_adopt tests.test_start tests.test_slicegh tests.test_gh`, e lo stesso con `python3`.
- `== python3.11`: `Ran 197 tests in 421.974s`, `OK`.
- `== python3`: `Ran 197 tests in 528.704s`, `OK`.

La suite completa non l'ho lanciata, come richiesto.
