# Task 9: il gate legge la madre, versione 0.3.0 (report)

Commit: `31b032f` «tollgate C5: il gate accetta la sotto-issue della fetta 1, versione 0.3.0» (base `843b378`).

## Cosa ho fatto

- `bin/tollgate_gate/github.py`: `parent(state, cwd, slug, n) -> int | None`. Fa `GET repos/{slug}/issues/{n}/parent` con `--include`, nello stesso stile di `github.issue`. Un 404 dà `None`. Ogni altro stato, o una risposta senza un `number` intero (booleani esclusi), dà `GhError`. `n` passa da `_number`, quindi un booleano o un numero non positivo dà `ValueError`.
- `bin/tollgate_gate/model.py`: `GateInputs` prende `closes_issue: IssueFacts | None = None` e `closes_parent: int | None = None`, con una riga nel docstring.
- `bin/tollgate_gate/evaluate.py`:
  - `declared_slice(block) -> (S, N) | None` (D9) è l'unica funzione pura che controlla la forma di `slice`: serve un oggetto con `issue` e `parent` interi, booleani esclusi.
  - `slice_child(pr, block) -> S | None` si appoggia su `declared_slice` e applica la regola. Serve un ramo `tg/N` dello stesso repo (niente fork), «Closes #S» con S ≠ N, e un blocco che dichiara proprio `(S, N)`. La usano `verdict` (per decidere se leggere S e `…/parent`), `issue` e `Context.slice_ok`/`waiver_issue`.
  - `Context.slice_ok` vale se valgono tutte e tre le condizioni della decisione 10: `slice_child` non nullo, S aperta e non una PR, `closes_parent` uguale all'issue del ramo.
  - `waiver_issue` accetta `closes` = S solo quando `slice_ok` è vero. Il resto non cambia: l'issue N deve essere aperta e il blocco deve avere `issue` = N.
  - Famiglia `issue`: se `slice_child` è non nullo, `_issue_state` gira su S (voce `issue_invalid` con il numero S) e `slice_not_child` scatta se la madre letta non è N. Se invece «Closes #S» ≠ N e `slice` ha la forma giusta ma non dichiara (S, N), la voce è `slice_mismatch`. In tutti gli altri casi resta `closes_mismatch`, come prima. `_issue_state` sull'issue N gira sempre (la madre deve essere aperta). I testi sono quelli della decisione 10, alla lettera.
- `bin/tollgate_gate/verdict.py`: `inputs_from_github` legge il blocco una volta sola e calcola `slice_child`. Solo se il risultato non è nullo legge `github.issue(S)` e `github.parent(S)`, dentro lo stesso `try` delle altre letture, così un `GhError` diventa «lettura da GitHub non riuscita», senza voci.
- `VERSION = "0.3.0"` in `bin/tollgate_core/__init__.py` e `"version": "0.3.0"` in `.claude-plugin/plugin.json`.
- D8: `tests/test_p5_scripts.py:844` usa `VERSION` importata. `test_version_is_0_3_0` sta in `tests/test_manifest.py`. Non ho toccato `tests/test_b1_scripts.py` né `tests/test_gate_evaluate.py:934`, `:969`.

## Test

Test nuovi:
- `tests/test_gate_evaluate.py`, `IssueTest`, con l'aiuto `slice_gate`:
  - `test_slice_pr_green_when_child_of_branch_issue`, con la madre chiusa che resta rossa con `issue_invalid` su #7;
  - `test_slice_pr_red_when_not_child` (madre 3 e `None`, con il testo esatto);
  - `test_slice_pr_red_when_block_lies`: `slice.issue` ≠ Closes e `slice.parent` ≠ N danno `slice_mismatch` con il testo esatto. Le forme `"x"`, `[]`, `{"issue": "12", …}`, `{"issue": True, …}`, `{"parent": True}`, senza `parent` e `None` danno `closes_mismatch` senza errori. Senza blocco escono `block_missing` e `closes_mismatch`;
  - `test_slice_pr_red_when_child_closed_or_pr`: S chiusa, S che è una PR, S assente (`issue_invalid` con #12 più `slice_not_child`);
  - `test_slice_pr_keeps_branch_issue_waivers`: valgono le deroghe dell'issue 7, non quelle della 12, e nessuna deroga si applica se la regola non vale (non figlia, chiusa, blocco che mente). Il livello minimo viene dalle etichette dell'issue 7, non da quelle di S.
- `tests/test_gate_github.py`, `SliceTest`:
  - `test_github_parent_404_is_none`: 200 dà il numero, 404 dà `None`, l'argv contiene il percorso e `--include`, 403 e 500 danno `GhError`, un booleano dà `ValueError`;
  - `test_github_parent_malformed_reply_is_an_error`;
  - `test_slice_pr_green_from_verdict`, con una sola lettura di `…/parent`;
  - `test_slice_pr_red_from_verdict_when_not_child`;
  - `test_parent_read_failure_is_an_error_without_items`: un 403 dà `error` con «lettura da GitHub non riuscita»;
  - `test_verdict_reads_parent_only_for_slice_pr`: PR normale, PR normale con `slice`, nessun blocco, blocco che mente sull'issue o sulla madre, le quattro forme di D9. In tutti i casi il log di `fakegh` non ha nessun `…/parent` e nessuna lettura di #12.
- `tests/test_criteria_p4.py`, `SliceInGateTest.test_slice_pr_judged_by_the_program`: passa da `bin/tollgate gate evaluate --publish` come processo. Con la figlia il verdetto è verde, con la deroga di #7. Con la non figlia è rosso con `slice_not_child`, e la deroga non compare.
- `tests/test_manifest.py`, `test_version_is_0_3_0`.
- `test_tg_branch_with_other_closed_issue_is_red_and_no_waivers` è rimasto uguale ed è verde.

RED (`task-9-red.log`): `python3 -B -m unittest tests.test_gate_evaluate.IssueTest tests.test_gate_github.SliceTest tests.test_criteria_p4.SliceInGateTest tests.test_manifest tests.test_p5_scripts` dà `Ran 174`, `FAILED (failures=6, errors=22)`, `exit 1`. Gli errori vengono da `GateInputs` senza i campi nuovi e da `github.parent` assente; i fallimenti sono il verdetto, il programma e la versione. `test_verdict_reads_parent_only_for_slice_pr` era già verde, come deve essere: fa da guardia.

GREEN (`task-9-green.log`): `python3 -B -m unittest tests.test_gate_evaluate tests.test_gate_github tests.test_criteria_p4 tests.test_manifest tests.test_p5_scripts` dà `Ran 370`, `OK`, `exit 0`.

## Suite

`suite-task-9.log`, `PYTHONWARNINGS=error::ResourceWarning tests/run`:
- Python 3.11.16: `Ran 5283 tests in 3046.790s`, `OK (skipped=16)`
- Python 3.13.5 (`python3`): `Ran 5283 tests in 2496.694s`, `OK (skipped=14)`
- `exit 0`. Nessun «unclosed» né `ResourceWarning` nel log (0 righe).

## File cambiati

- `.claude-plugin/plugin.json`
- `bin/tollgate_core/__init__.py`
- `bin/tollgate_gate/evaluate.py`
- `bin/tollgate_gate/github.py`
- `bin/tollgate_gate/model.py`
- `bin/tollgate_gate/verdict.py`
- `tests/test_criteria_p4.py`
- `tests/test_gate_evaluate.py`
- `tests/test_gate_github.py`
- `tests/test_manifest.py`
- `tests/test_p5_scripts.py`

## Scostamenti

- D9 chiede «una sola funzione pura» che dia (S, N). Ho messo il controllo della forma in una sola funzione, `declared_slice`, e il confronto con il ramo e con «Closes» in `slice_child`, che la chiama. La famiglia `issue` deve distinguere `slice_mismatch` (forma giusta, numeri sbagliati) da `closes_mismatch` (forma sbagliata), quindi le servono tutte e due. La forma si decide comunque in un punto solo.
- `verdict` legge S e `…/parent` solo quando il blocco dichiara proprio (S, N), non per ogni `slice` ben formato. Un blocco che mente è rosso `slice_mismatch` senza letture: ne fanno una in meno, e il brief vuole già «nessuna lettura» per le forme sbagliate.
- La prova «nessuna lettura di `…/parent`» per le forme di D9 sta in `test_verdict_reads_parent_only_for_slice_pr` (`test_gate_github.py`), perché `evaluate` non legge GitHub. `test_slice_pr_red_when_block_lies` (`evaluate`) controlla `closes_mismatch` e l'assenza di eccezioni.
- C'è un test di programma in più in `test_criteria_p4.py`: la mappa dei file lo nomina per `verdict`.

## Autorevisione

- La regola della decisione 10 è coperta nelle tre parti: blocco, S aperta e non una PR, madre = N. Le voci e i testi sono alla lettera. `closes_mismatch` resta per una PR senza `slice` valido. Etichette, livello minimo e deroghe restano dell'issue N (`issue_no` dal ramo non cambia; `min_level` legge `inputs.issue`, cioè N).
- Una PR da fork (`cross_repo`) non entra mai nella regola: `slice_child` dà `None`.
- Un `GhError` di `parent` diventa `error` con «lettura da GitHub non riuscita» e nessuna voce, come dice la decisione 10.
- Per gli strati non ho aggiunto import nuovi: `evaluate` usa già `prref`, e `verdict` usa `evaluate` e `github`.
- Niente `__pycache__` nel commit. Il workspace non è nel commit.
- Non ho toccato i file approvati né i permessi del workflow del gate.

## Dubbi

- Una PR della fetta 1 in cui il blocco dichiara (S, N) ma il corpo non ha nessun «Closes» resta `closes_mismatch`, come prima. Mi sembra giusto, perché senza «Closes» non c'è una sotto-issue da chiudere.
- Una PR con «Closes #S» e un blocco con `slice` ben formato ma con `issue` del blocco ≠ N dà sia `block_issue_mismatch` sia, se i numeri di `slice` tornano, il giudizio sulla fetta. Le deroghe non valgono, perché `waiver_issue` chiede `block.issue` = N. Non credo serva altro.
