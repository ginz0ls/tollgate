# Task 1 — La forma delle dipendenze: report dell'implementatore

## Cosa ho implementato

`bin/tollgate_analysis/specdoc.py`:
- `MAX_SLICES = 100`.
- `_ITEM` ora cattura anche il numero (gruppo 1) oltre al titolo (gruppo 2); le stesse righe di prima.
- `_items(text)`: le voci numerate della sezione `## Fette previste` (recinti saltati, fine alla sezione dopo). `slice_titles` la usa (gruppo 2): stesso comportamento di prima; `slices` invariata.
- `SliceFormatError(ValueError)`, `SliceEntry(k, title, after)` (dataclass congelata, `after` `None` senza annotazione).
- `slice_entries(text)`: scorre le stesse voci di `slice_titles`; rifiuta con `SliceFormatError` e un motivo in italiano:
  - più di 100 voci («più di 100 fette (N): GitHub non ne collega di più a un'issue»), controllo fatto per primo;
  - numero di voce diverso da k («numerazione delle fette: la voce k non ha il numero k (le voci vanno numerate da 1 a n, in ordine)»): anche la numerazione pigra `1.`, `1.`;
  - annotazione con contenuto non fatto di numeri separati da virgole, anche `1,` («fetta k: l'annotazione «(dopo …)» non è valida: …»);
  - annotazione sulla fetta 1 («fetta 1: la fetta 1 non può avere dipendenze»);
  - dipendenza fuori da 1..k-1 («fetta k: una dipendenza non è fra 1 e k-1»);
  - dipendenza ripetuta («fetta k: la dipendenza j è ripetuta»);
  - titolo vuoto dopo aver tolto l'annotazione («manca il titolo della fetta k», D2 di carry).
- L'annotazione: regex `\(\s*dopo ?([0-9][^()]*)\)$` con `re.IGNORECASE`, cercata in fondo al titolo; il contenuto si convalida dopo (`_after`). Nessuna ripetizione annidata: `[^()]*` si ferma alla parentesi seguente.
- `slice_deps(entries)`: la regola della decisione 2. Senza annotazioni ogni k > 1 dipende dalla k-1 (più la 1); con almeno un'annotazione, le voci senza dipendono solo dalla 1; la fetta 1 vale `()`; per k > 1 l'elenco ordinato comprende sempre 1. Lista vuota → `{}`.

## Test (`tests/test_specdoc.py`, classe `SliceEntriesTest`)

Del brief: `test_slice_entries_plain` (con l'asserzione D2 `len(slice_entries(t)) == specdoc.slices(t)` su `SPEC` e sui due testi con i recinti dei test esistenti), `test_slice_entries_with_after` (`(dopo 1, 2)`, `(Dopo 1, 2)`, `( dopo 1,2 )`), `test_parenthesis_not_after_stays_in_title`, `test_natural_language_dopo_stays_in_title`, `test_slice_entries_rejects` (tutti i casi del brief più: numerazione pigra `1, 1`, annotazione sulla fetta 1, titolo vuoto `2. (dopo 1)`; 100 voci accettate, 101 rifiutate; `SliceFormatError` sottoclasse di `ValueError`; `MAX_SLICES == 100`), `test_slice_deps_chain_without_annotations`, `test_slice_deps_with_annotations` (più un secondo caso con `(dopo 3, 2, 1)` → ordinato).

Aggiunti per la sezione «Sicurezza» del brief:
- `test_huge_numbers_are_rejected_not_crashing`: un numero di voce o una dipendenza di 5000 cifre danno `SliceFormatError`, non il `ValueError` di `int()` oltre il limite delle 4300 cifre (per questo `int` si chiama solo su stringhe di al più 3 cifre).
- `test_long_line_with_many_parentheses_is_fast`: una riga di ~240.000 caratteri con 50.000 parentesi aperte e 20.000 «(dopo 1» senza chiusura si legge in meno di un secondo, con il titolo intatto e `after` `None`.

I test esistenti di `slice_titles` e `slices` sono rimasti invariati e verdi.

## Evidenza TDD

RED (test scritti prima del codice):
```
$ python3 -B -m unittest tests.test_specdoc
...
AttributeError: module 'tollgate_analysis.specdoc' has no attribute 'slice_entries'. Did you mean: 'slice_titles'?
----------------------------------------------------------------------
Ran 17 tests in 0.006s

FAILED (errors=23)
```

Primo giro dopo il codice: 2 fallimenti, il motivo atteso nel test era «non valida» e il messaggio dice «non è valida»; ho allineato il test al messaggio (il codice era giusto).

GREEN:
```
$ python3 -B -m unittest tests.test_specdoc
.................
Ran 17 tests in 0.015s
OK
$ python3.11 -B -m unittest tests.test_specdoc
Ran 17 tests in 0.018s
OK
$ python3 -B -m unittest tests.test_layers
OK
```

Suite completa (`PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `suite-task-1.log`):
```
== Python 3.11.16
Ran 5153 tests in 4055.036s
OK (skipped=16)
== Python 3.13.5
Ran 5153 tests in 2427.989s
OK (skipped=14)
exit 0
```
Nessun «unclosed» nel log (grep: 0 righe).

Commit: `7784614 tollgate C5: la forma delle dipendenze tra le fette`.

## File cambiati
- `bin/tollgate_analysis/specdoc.py`
- `tests/test_specdoc.py`

## Scostamenti dal piano e scelte
- Annotazione sulla fetta 1 (`1. A (dopo 1)`): rifiutata con un motivo suo, «la fetta 1 non può avere dipendenze», invece di «fra 1 e 0». Stessa regola della decisione 2 (j fra 1 e k-1), solo un messaggio leggibile.
- I messaggi non ripetono il testo della spec (numero trovato, contenuto dell'annotazione, titolo): il titolo è testo non fidato e un numero può essere lunghissimo.
- Numero di voce: si confronta come intero, solo cifre ASCII e al più 3 cifre (`01.` vale 1, come in Markdown); una cifra non ASCII che `_ITEM` accetta (`\d`) è un errore di numerazione.
- «regex senza maiuscole» del brief letto come regex insensibile alle maiuscole (`re.IGNORECASE`), coerente con «`dopo` (maiuscole o no)» della decisione 2.
- «uno spazio facoltativo» preso alla lettera: `(dopo  2)` con due spazi non è un'annotazione e resta nel titolo. Gli spazi dopo la `(` e dentro l'elenco sono liberi.

## Autorevisione
- Completezza: tutte le firme e i test del brief, D2 di carry (titolo vuoto, conteggio uguale a `slices`). `slice_titles`/`slices` invariate nel comportamento; `_ITEM` non ha altri utenti fuori dal modulo (verificato con grep).
- Strati: `specdoc` importa solo `re`, `dataclasses` e `.plan` (`tests.test_layers` verde).
- Niente extra fuori dal task.

## Dubbi
- Nessuno bloccante. Da confermare al controller solo le due letture del brief sopra (fetta 1 annotata con un messaggio suo; «spazio facoltativo» alla lettera).

## Giro 1 di correzione

### Cosa ho cambiato
- **I1**: `_ITEM` ora è `^(\d+)\.\s+(\S.*)$`. `_items` applica `.rstrip()` al titolo e rende coppie (numero, titolo), che `slice_titles` e `slice_entries` usano entrambe. I titoli sono gli stessi di prima e la regex non è più quadratica su una serie di spazi. Nel test dei tempi ho aggiunto il caso `"2. a" + " " * 200000 + "b"` (più tre spazi in coda): sotto un secondo, con lo stesso titolo per `slice_titles` e per `slice_entries`.
- **M1** (decisione del controller): `_AFTER` ora è `\(\s*dopo\s*([0-9][^()]*)\)$` (IGNORECASE), con il commento aggiornato a «spazi liberi».
- **M2**: in `test_slice_entries_with_after`, `(dopo1)`, `(dopo  1)` e `(dopo\t1)` sono annotazioni. In `test_slice_entries_rejects`, `3. Pulizia (dopo 2 settimane)` è un rifiuto «non è valida».
- **M3**: il messaggio è «la fetta 1 non può avere dipendenze», senza prefisso; il test lo àncora con `^…$`. Gli zeri iniziali si tolgono prima di contare le cifre: `(dopo 0002)` vale 2 (test in `test_slice_entries_with_after`) e `(dopo 0000)` è «fra 1 e 2» (test in `test_slice_entries_rejects`).

### RED
Con i test nuovi, sul codice di `7784614`:
- `python3 -B -m unittest tests.test_specdoc` nel worktree è stato fermato da `timeout 300` (exit 143). È il caso dei 200.000 spazi, quadratico con il vecchio `_ITEM`.
- Gli altri casi li ho provati su una copia `git archive HEAD` in una cartella temporanea propria, con il nuovo `tests/test_specdoc.py`:
```
$ python3 -B -m unittest tests.test_specdoc.SliceEntriesTest.test_slice_entries_with_after tests.test_specdoc.SliceEntriesTest.test_slice_entries_rejects
ERROR: test_slice_entries_with_after  (il caso (dopo 0002): SliceFormatError «fra 1 e 2»)
FAIL: ... (line='2. B (dopo  1)')  SliceEntry(k=2, title='B (dopo  1)', after=None) != SliceEntry(k=2, title='B', after=(1,))
FAIL: ... (line='2. B (dopo\t1)')  SliceEntry(k=2, title='B (dopo\t1)', after=None) != ...
FAIL: test_slice_entries_rejects (items=('1. A (dopo 1)',))  "^la fetta 1 non può avere dipendenze$" does not match "fetta 1: la fetta 1 non può avere dipendenze"
Ran 2 tests in 0.002s
FAILED (failures=3, errors=1)
```

### GREEN
```
$ python3 -B -m unittest tests.test_specdoc
Ran 17 tests in 0.016s
OK
$ python3 -B -m unittest tests.test_specdoc tests.test_criteria_p3c tests.test_b1_scripts tests.test_l2acts tests.test_layers
Ran 255 tests in 292.653s
OK
$ python3.11 -B -m unittest tests.test_specdoc tests.test_criteria_p3c tests.test_b1_scripts tests.test_l2acts tests.test_layers
Ran 255 tests in 557.564s
OK
```
Come chiesto, la suite completa non è stata rilanciata.

### Commit
`6584c9e tollgate C5: dipendenze tra le fette, correzioni della revisione`. Contiene solo `bin/tollgate_analysis/specdoc.py` e `tests/test_specdoc.py`; i file del Task 2 non sono toccati.
