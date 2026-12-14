# Task 2 — revisione (commit 8719fe4)

Revisore: Fable. Letti `cautele.md`, `reviewer-rules.md`, `task-2-brief.md`, `task-2-report.md`, il pacchetto `review-7784614..8719fe4.diff`, `global-constraints.md`, la decisione 20 di `decisions.md` e le voci del Task 2 di `carry.md`. Nessun test rilanciato: nessun dubbio a cui le esecuzioni riportate non rispondano.

## Aderenza

- ✅ `_plan` in una transazione (`bin/tollgate_hooks/apply.py:47-62`): `scope.register_plan(..., advance=False)` e `sizes.decide` dentro `with db.tx(conn)`, poi `phases.set_phase(..., "execution", "advance")` fuori se `d["advance"]`. È la forma di `l2acts.approve_plan` (`bin/tollgate_flow/l2acts.py:248-250`) e di `adopt._register_plan` (`adopt.py:458-460`).
- ✅ Voce di carry sulla transazione: `register_plan` e `sizes.decide` aprono `db.tx` e si uniscono a quella aperta (`db.py:233-246`, `scope.py:47`, `sizes.py:27`); `set_phase` rifiuta una transazione aperta (`phases.py:204-206`) ed è chiamato dopo il `with`.
- ✅ `claim_board` cattura `Exception` (`bin/tollgate_flow/start.py:80`); la nota resta «bacheca non aggiornata: …» (`:81`). `KeyboardInterrupt`, `SystemExit` e il `_Timeout` del runner (un `BaseException`) continuano a passare.
- ✅ D1: `CONFIRM = ("sì", "si")` con il commento che dice la decisione 4 di C4a superata dalla decisione 20 di C5 (`bin/tollgate_core/board_cli.py:36`); il confronto resta `.strip().lower()` nei tre punti (`:159`, `:260`, `:320`).
- ✅ D1, test: i tre elenchi dei rifiuti non hanno più `si` e `SI` (`tests/test_board_cli.py:255`, `:713`, `:807`); restano `no`, vuoto, `EOFError` e `KeyboardInterrupt` dove c'era. `test_confirm_accepts_si_without_accent` prova `si`, `SI`, `Sì` sui tre comandi (`:798-822`).
- ✅ I quattro test del brief ci sono, con i nomi chiesti: `test_plan_registration_and_size_are_atomic`, `test_plan_sets_phase_after_commit` (`tests/test_check_post_edit.py`), `test_claim_board_unexpected_error_is_a_note` (`tests/test_start.py:1407`), `test_confirm_accepts_si_without_accent`.
- ✅ File toccati: solo i sei del brief. Nessun file approvato, nessun `__pycache__`, nessun file nuovo.
- ✅ Commit: oggetto «tollgate C5: plan in una transazione, claim_board senza interruzioni, conferma con si», riga `Co-Authored-By: Claude Opus 5.5` (controllato con `git log -1 8719fe4`, perché il pacchetto non riporta il corpo).
- ✅ Suite: `suite-task-2.log` riporta `Ran 5157 tests … OK (skipped=16)` e `Ran 5157 tests … OK (skipped=14)`, `exit 0`, nessuna riga «unclosed» né «Warning».
- ✅ Affermazioni del report verificate sul codice: nessun chiamante apre una transazione attorno a `claim_board` (`start.py:252`, `:525`, `adopt.py:400` sono fuori da ogni `db.tx`); `apply.apply` (`apply.py:298`) non apre transazioni; `post_edit.py:43` manda sempre `advance=True`; in `bin/` e `tests/` non resta testo che dica «solo sì» oltre al commento di `board_cli.py:36`.
- ⚠️ RED non verificabile dal diff: i fallimenti iniziali (6 + 2 + 1) sono solo nel report. Sono coerenti con il codice di prima (lo spia vedeva `(False, 0, 1)` perché `set_phase` partiva da `register_plan` prima della taglia).
- ⚠️ I documenti che dicono «solo `sì`» (skill, spec) restano al Task 12 (voce D1 di carry per quel task): non verificato qui.

## Punti di forza

- Il test dell'atomicità controlla tutto ciò che `register_plan` scrive: fase, `plan_sha`, `plan_path`, scope, task, evento `scope_registered`, e che non resti una transazione aperta.
- Il test dell'ordine usa una spia che fotografa `conn.in_transaction` e il numero di eventi al momento della chiamata: prova «dopo il commit» sul comportamento reale, non su un mock.
- Il test della conferma asserisce l'effetto (file cancellati, chat salvata), non solo il codice d'uscita, e confronta la chat con `assertTrue(... == CHAT, "…")`, senza stampare il valore.
- Modifiche minime, commenti che spiegano il perché, stessa forma degli altri due chiamanti di `register_plan`.
- Effetto collaterale buono: la copia `fase-execution` del DB ora contiene già la taglia.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor

1. `bin/tollgate_core/scope.py:63-64` — dopo questo commit tutti e tre i chiamanti di `register_plan` passano `advance=False` (`apply.py:52`, `adopt.py:459`, `l2acts.py:248`): il ramo `if advance: phases.set_phase(...)` e il parametro sono codice morto in produzione. Fuori dai file del task, quindi giusto non toccarlo qui; da togliere (o da tenere con una riga che lo dice) nella revisione finale del ramo. Rischio nominato: contratto di una funzione condivisa; controllo: `git grep "register_plan(" 8719fe4 -- bin`.
2. `bin/tollgate_flow/start.py:81` — la nota interpola `str(e)` di un'eccezione qualunque. Per un `KeyError` esce «bacheca non aggiornata: 'scheda'», senza il tipo: poco utile a chi deve capire un difetto. Proposta: `f"{type(e).__name__}: {e}"` per le eccezioni fuori dall'elenco di prima. ⚠️ Collegato: con la cattura larga, il testo di ogni eccezione di `boards.claim` arriva nell'uscita di `start`. Oggi `claim` non maneggia titoli di fette, e `ValueError` era già catturato; i revisori dei Task 5 e 10 controllino che nessuna eccezione nuova porti nel messaggio un titolo non fidato.
3. `tests/test_start.py:1407-1416` — il test copre solo il lavoro nuovo (`start.py:525`); la ripresa (`:252`) e `adopt` (`adopt.py:400`) chiamano la stessa funzione ma non hanno un caso. La copertura potrebbe essere più ampia.
4. `tests/test_board_cli.py:255`, `:713`, `:807` — tolti `si` e `SI`, i rifiuti provano solo `no`, vuoto e le interruzioni. «Nient'altro» è garantito dal confronto esatto con la tupla, ma un quasi-sì (`s`, `sii`, `yes`) negli elenchi lo fisserebbe in un test.
5. `tests/test_check_post_edit.py` — nessun caso per `advance` falso (piano e taglia registrati, fase ferma) né per `set_phase` che rifiuta dopo il commit. Il produttore manda sempre `advance=True`, quindi è una rifinitura.

Osservazione, non un rilievo: l'ordine degli eventi cambia da `scope_registered, phase_change, size_decided` a `scope_registered, size_decided, phase_change`. La suite è verde su entrambi gli interpreti e l'ordine nuovo è quello di `approve_plan`.

## Valutazione

**Qualità del task:** Approvato

**Motivo:** i tre cambi e le due voci di carry sono implementati come chiesto, con test che provano il comportamento reale e una suite verde documentata. Restano solo rifiniture (5 Minor), nessuna blocca il task.
