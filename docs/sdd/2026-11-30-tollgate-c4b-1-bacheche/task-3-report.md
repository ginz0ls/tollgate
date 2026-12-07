# Task 3 (C4b-1): le regole pure delle bacheche — report

## Cosa ho implementato

- **`bin/tollgate_analysis/boardview.py`** (nuovo, importa solo la libreria standard e `tollgate_analysis`: `level`, `worksize`, `turn`):
  - `MAIN_TITLE = "tollgate"`, `project_title(repo) = f"{repo} · tollgate"`, `STATUS_FIELD = "Status"`, `COLUMNS`.
  - `ColumnOption(name, color, description, aliases=())` (frozen) e `COLUMN_OPTIONS` nell'ordine di `COLUMNS`: `Da fare` GREEN (`Todo`), `In corso` YELLOW (`In Progress`), `In revisione` BLUE, `Aspetta te` RED, `Fatto` PURPLE (`Done`). Colori di C4b S1 e decisione 5; descrizioni in italiano, parole nostre (non le frasi inglesi di GitHub).
  - `effective_turn`, `WaitItem(kind, ident, seq, superseded)` (frozen), `WAIT_KINDS = ("block", "question", "effect_veto")`, `shown_turn`, `wait_episode`, `column` come da decisione 4. `shown_turn` passa a `turn.waiting_on` i `WaitItem` non superati (D11: `turn.py` non toccato).
  - `wait_episode`: `None` se `shown_turn` non è `user`/`decision` (copre il lavoro chiuso); altrimenti il `seq` più alto tra le cose non superate o, senza cose, `phase_seq`.
  - `WORK_FIELDS`, `MAIN_FIELDS` (nome → tipo, `MappingProxyType` in sola lettura; né `Status` né `Macchina`), `SOFT_FIELDS = frozenset({"Token (migliaia)", "Ultima attività"})`.
  - `PHASE_LABELS`, `LEVEL_LABELS` (da `level.LEVELS`), `SIZE_LABELS` (copia di `worksize.LABELS`, una sola fonte), `TURN_LABELS`: tutti in sola lettura.
  - `ratio`, `ci_label`, `minute`, `review_label`, `pr_label`; `NONE_LABEL = "—"`.
- **`bin/tollgate_analysis/outbound.py`**: tipo di campo `stamp` (`_STAMP` regex `AAAA-MM-GG HH:MM` + `datetime.strptime` per la validità di data e ora), nel docstring di `Kind`.

## Scelte dove il brief non fissava il valore

- `ratio`: percentuale per difetto (`999/1000` → `99%`); `—` anche con numeri non interi, negativi, booleani o `done > total`.
- `ci_label`: uno stato sconosciuto o non stringa → `nessuna` (resta nei quattro valori del campo `CI`, decisione 6).
- `minute`: un'ora con fuso si porta a UTC, senza fuso è già UTC; un valore che non è un'ora solleva `ValueError`/`TypeError` invece di dare `—` (così `Ultima attività` ha una forma sola, come vuole la decisione 6). Da tenere presente nel Task 6: le ore vengono dal DB di tollgate.
- `review_label`: esito sconosciuto o forma diversa da una coppia → `—`; `needs_fix` con rilievi non validi → `da correggere`; `needs_fix` con 0 → `da correggere (0 rilievi)`.
- `pr_label`: numero non valido → `—`; in `closed` solo `merged` dà `unita`, ogni altra causa (anche sconosciuta o `None`) `chiusa`.
- `column` con una fase o un turno sconosciuti → `In corso` (sempre una delle `COLUMNS`).

## Scostamenti dal piano

- `test_stamp_type` sta in `tests/test_outbound.py` (classe `StampTest`), non in `tests/test_boardview.py`: prova `outbound`, ed è il file di test che il piano dà come modificato. Prova `outbound._type_ok("stamp", …)` (carry, Task 3). `test_boardview.test_minute` verifica che le uscite di `minute` siano accettate dallo stesso controllo.
- Test aggiunti oltre l'elenco: `test_wait_item_is_frozen`.

## TDD

RED (`python3 -B -m unittest tests.test_boardview tests.test_outbound.StampTest`):
```
ImportError: cannot import name 'boardview' from 'tollgate_analysis'
ValueError: tipo di campo sconosciuto: stamp   (19 sottotest)
FAILED (errors=20)
```

GREEN (`python3.11` e `python3`, `-B -m unittest tests.test_boardview tests.test_outbound tests.test_analysis_isolation tests.test_layers tests.test_turn`):
```
Ran 40 tests in 0.690s
OK
Ran 40 tests in 0.671s
OK
```

Suite completa (`PYTHONWARNINGS=error::ResourceWarning tests/run`, log `suite-task-3.log`):
```
== Python 3.11.16
Ran 4891 tests in 3144.283s
OK (skipped=16)
== Python 3.13.5
Ran 4891 tests in 3933.946s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log.

Commit: `22eecf7 tollgate C4b-1: regole pure delle bacheche`.

## File cambiati

- `bin/tollgate_analysis/boardview.py` (nuovo)
- `tests/test_boardview.py` (nuovo)
- `bin/tollgate_analysis/outbound.py`
- `tests/test_outbound.py`

## Autorevisione

- Completezza: tutte le interfacce del brief ci sono, con i valori alla lettera; D11 rispettata (`turn.py` intatto); niente nomi della parte 2.
- Strati: `boardview` importa `level`, `worksize`, `turn` del suo pacchetto e la libreria standard (`test_analysis_isolation`, `test_layers` verdi).
- Sicurezza: `test_labels_are_closed_sets` passa valori ostili (un percorso, `None`, booleani, liste, stringhe quasi giuste) a ogni funzione d'etichetta e verifica che l'uscita stia nel suo insieme chiuso; i dizionari d'etichette non si modificano.
- Repo pubblico: nessun nome utente, host o token nei file nuovi (i nomi nei test sono finti).

## Dubbi

- Nessuno bloccante. Il comportamento di `minute` su un valore non valido (eccezione) va tenuto presente da chi lo chiama nel Task 6.
