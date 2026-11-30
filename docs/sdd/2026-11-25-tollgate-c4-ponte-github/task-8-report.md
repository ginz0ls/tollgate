# Task 8: il filtro di ciò che esce, `submit`, `repo_key`. Report dell'implementatore

Modello: opus. Ramo `c4-ponte-github`, base 293e133.

## Cosa ho implementato

**`bin/tollgate_analysis/outbound.py`** (resta puro: importa solo `prbody` dal suo pacchetto, nessuna stringa che cominci con il nome di un altro pacchetto di tollgate).
- Costanti: `NAME_MIN = 3`, `SYSTEM_ROOTS` (le 18 radici della decisione 19), `TITLES_MAX = 50`, `CODES` (i dieci codici: `type`, `field`, `missing`, `host`, `abs_path`, `url`, `home`, `user`, `token`, `control`), `VALUE_KINDS`.
- `Forbidden(home, host, user)` e `Problem(field, code)`, dataclass congelate. `Problem` non ha un campo per il valore.
- `normalize(kind, payload) -> dict`: una copia con `prbody.defuse` sui campi `title`, `text` e su ogni testo di `titles`. Il payload del produttore non cambia. I valori di tipo sbagliato restano come sono e li rifiuta `check`. Con un tipo sconosciuto solleva `ValueError`.
- `check(kind, payload, forbidden) -> list[Problem]`: problemi senza doppioni, nell'ordine dei campi.
  - Tipi. `int` è un intero ≥ 0 e un `bool` non conta come intero. `title` è un testo di una riga (né `\n` né `\r`) lungo al più 256. `titles` è una lista di al più 50 `title`. `text` è lungo al più 2000. `date` è `AAAA-MM-GG` e deve essere una data vera. `enum:` vuole uno dei valori. `value` ha una sola chiave tra `text`, `number` (finito, non `bool`), `date` e `option`, che vale come un `title`. Le lunghezze si misurano senza gli spazi invisibili di `defuse`. Un tipo di campo sconosciuto in `KINDS` dà `ValueError`: è un errore di chi dichiara il tipo.
  - `field` per un campo non dichiarato. Il suo nome si mostra solo se è un identificatore che non fa scattare nessuna regola, altrimenti compare come `?`. `missing` per un campo di `required` che manca, e per `field_value.issue` quando `target = "issue"`. `host` per una chiave `host` a qualunque profondità. `type` per un payload che non è un oggetto (campo `payload`).
  - Regole su ogni stringa, a ogni profondità, dopo aver tolto gli spazi invisibili. `control`: un carattere `Cc` diverso da `\n` e `\t`. `token`: una forma di token cercata in tutto il testo, con lo stesso pattern di `ghcli._TOKEN_SHAPE`, e un test li tiene uguali. `home`: la home in qualunque punto, senza maiuscole, ignorata se vuota o `/`. Poi il testo si divide in parole. `url`: una parola con `<schema>://` che non è `https://github.com/` seguito da caratteri di percorso, oppure una parola che comincia con `www.`. `abs_path`: una parola che comincia con `~/` o con `~` e una lettera, con una lettera seguita da `:\` o `:/`, oppure con `/<radice>` seguito da `/` o dalla fine. `host` e `user`: il nome della macchina e quello dell'utente come parola, senza maiuscole, se hanno almeno 3 caratteri, ma fuori dal proprietario e dal repo di un link di github.com ammesso.
- `repo_slug(repo_key)`: accetta solo `github.com/<proprietario>/<repo>` in minuscolo. Il proprietario usa caratteri alfanumerici e `-`, non comincia con `-` e ha al più 39 caratteri. Il repo usa `[a-z0-9._-]` ed esclude `.` e `..`. In ogni altro caso dà `None`.

**`bin/tollgate_core/ghqueue.py`**
- `SubmitResult(outcome, key, problems=())`.
- `forbidden_now()`: `Path.home()`, `socket.gethostname()` e `getpass.getuser()`. Per D17, se `getuser` solleva `KeyError` o `OSError` l'utente è `""`. Lo stesso vale per la home se `Path.home()` solleva, vedi gli scostamenti.
- `submit(conn, state, cfg, kind, repo_key, issue, payload, *, work, now, session=None)`. Ordine D23:
  1. `off` senza riga e senza evento, se `boardtoken.status(state)` non è `present` oppure se `cfg.get("board.enabled")` è falso.
  2. `skipped` senza evento, se `repo_slug(repo_key)` è `None`.
  3. `normalize`, una sola volta, poi `check` con `forbidden_now()`. Se ci sono problemi registra un `sync` con `data = {"item": None, "kind", "outcome": "skipped", "attempts": 0, "error_class": None, "reason": "forbidden", "problems": [{"field", "code"}…]}`, con `work` e `session` della richiesta, e dà `skipped` con i problemi.
  4. Altrimenti `item_key` sul payload normalizzato e `_enqueue` con l'`upsert` del tipo (`KINDS[kind]`, senza copie).

  Un tipo sconosciuto solleva `ValueError` prima di tutto.
- `broken(conn) -> list[tuple[int, int]]`: solo `SELECT`, dà `(id, rev)` delle voci `pending` il cui payload non si legge come oggetto JSON. Questo comprende la stringa vuota, che `load_json` leggerebbe come `{}` (Minor 3 della ri-revisione 7). `'{}'` invece è un oggetto, e non conta.

**Test.** `tests/test_outbound.py` (+10 test), `tests/test_outbound_canaries.py` (nuovo, 7 test, la fixture `canary_state(test)` e `COVERED_PRODUCERS = ()`), `tests/test_ghqueue.py` (+1 test, `test_broken_lists_unreadable_pending`).

## Evidenza TDD

RED (`W/task-8-red.log`):
```
$ python3 -B -m unittest tests.test_outbound tests.test_outbound_canaries tests.test_ghqueue
AttributeError: module 'tollgate_analysis.outbound' has no attribute 'Forbidden'
$ python3 -B -m unittest tests.test_outbound_canaries
Ran 7 tests in 0.568s
FAILED (failures=1, errors=109)
$ python3 -B -m unittest tests.test_ghqueue
AttributeError: module 'tollgate_core.ghqueue' has no attribute 'broken'
Ran 37 tests in 0.436s
FAILED (errors=1)
```
Dopo il solo filtro, prima di `submit`, `tests.test_outbound` dava 13 test su 14 verdi. L'unico errore era `test_submit_normalizes_once`, con `AttributeError: module 'tollgate_core.ghqueue' has no attribute 'submit'`.

GREEN (`W/task-8-green.log`), con `python3.11` e `python3`:
```
$ python3 -B -m unittest tests.test_outbound tests.test_outbound_canaries tests.test_ghqueue tests.test_analysis_isolation tests.test_layers
Ran 67 tests in 1.807s
OK
```
Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `W/suite-task-8.log`, `exit 0`: Python 3.11.16 «Ran 4796 tests in 2733.780s, OK (skipped=16)», Python 3.13.5 «Ran 4796 tests in 2680.342s, OK (skipped=14)», nessun «unclosed». Commit 4601a71.

## Regola del filtro → test

| Regola | Test |
|---|---|
| `int` ≥ 0, non `bool`, non testo numerico | `test_field_types` (`-1`, `True`, `False`, `"13"`, `1.5`, `None`, `[1]`) |
| `title`: testo, una riga, ≤ 256 | `test_field_types` (257 caratteri, `5`, `None`, lista, `\n`, `\r`; 256 passa) |
| `titles`: lista di `title`, ≤ 50 | `test_field_types` (testo, `[5]`, 51 voci, voce lunga o su due righe; 50 passano) |
| `text` ≤ 2000 senza gli spazi di `defuse` | `test_field_types` (2001), `test_submit_normalizes_once` (1.990 caratteri con venti `@` in coda) |
| `date` ISO e data vera | `test_field_types` (`25/11/2026`, `2026-02-30`, `2026-1-5`) |
| `enum` | `test_field_types` (`boh`, `1`, `None`, minuscolo) |
| `value`: una sola chiave tra le quattro | `test_field_types` (due chiavi, chiave ignota, `{}`, `NaN`, `inf`, `True`, testo; i quattro buoni passano) |
| campo non dichiarato → `field` | `test_unknown_field_rejected`, `test_problems_never_carry_values` (nome delicato → `?`) |
| `required` → `missing`; `field_value.issue` con `target = "issue"` | `test_required_fields` |
| chiave `host` ovunque | `test_host_key_anywhere` (in `value`, in cima, annidata in `options`) |
| `abs_path` | `test_forbidden_strings` (`/tmp/a/b`, `/home/x`, `/Users/x/y`, `~/x`, `~root/x`, `C:\x`, `d:/…`, `` `/tmp/x` ``, `--dir=/home/altro/x`, tra parentesi, virgolette, virgola, `\|`, `*`) |
| `url` | `test_forbidden_strings` (`file:///etc/x`, `ssh://h/x`, `https://example.com/x`, link Markdown, `<http://…>`, `www.`, `github.com.evil.org`, `www.github.com`, maiuscole, `https://github.com` nudo, `xhttps://…`) |
| `home` ovunque, senza maiuscole | `test_forbidden_strings` (anche dopo `casa:`; esito esatto `["home"]`) |
| `host` e `user` come parola, ≥ 3, fuori da proprietario e repo di github.com | `test_forbidden_strings` (maiuscole, `.local`, `_`, nome corto del FQDN, 2 caratteri non contano, dentro una parola non contano, nel resto del percorso di github.com contano), `test_links_and_routes_pass` (proprietario e repo uguali a utente e host passano) |
| `token` | `test_forbidden_strings` (forme costruite a pezzi, attaccate, spezzate da uno spazio invisibile, pattern uguale a `ghcli`) |
| `control` (`Cc` salvo `\n` e `\t`) | `test_forbidden_strings` (`\x07`, `\x00`, ESC in `title` e `text`; `\n\t` passano) |
| link a issue e PR, rotte, `e/o`, `~5`, `a=b` passano | `test_links_and_routes_pass` (più `/homepage`, `/tmpx/y`, `./tmp/x`, `a/tmp/x`, `/`, `~`) |
| limiti dichiarati | `test_links_and_routes_pass` (`/data/lavoro/x`, `casa:/tmp/a`) |
| `normalize` spegne `@` e i commenti HTML, una volta sola | `test_normalize_defuses`, `test_submit_normalizes_once` |
| un problema non porta mai il valore | `test_problems_never_carry_values`; `test_structural_canaries_refused` (dati del `sync`) |
| `repo_slug` | `test_repo_slug` |
| `submit` spento (D23: prima di `skipped` e del filtro) | `test_submit_off` |
| `submit` con un remoto locale o un altro host | `test_local_remote_skipped` |
| `submit` di un payload pulito, `kept`, `replaced` | `test_submit_queues_clean_payload` |
| canarini strutturali per ogni tipo e campo stringa | `test_structural_canaries_refused` (16 campi × 5 canarini = 80 `submit`) |
| nessun produttore senza canarini | `test_submit_callers_are_covered` |
| D17 | `test_forbidden_now_without_user` |
| `broken` | `test_broken_lists_unreadable_pending` (`{guasto`, `[]`, `5`, `''`, `"testo"`, `null`; non un'abbandonata, non `{}`; anche da `ReadDb`) |

## Limiti dichiarati del filtro

- Da decisione 19: passa un percorso assoluto fuori dalla home e da `SYSTEM_ROOTS` (`/data/lavoro/x`). Passa anche un percorso attaccato a una parola con un `:` (`casa:/tmp/x`). Un `x:/…` con una lettera sola è invece una lettera di unità, e si rifiuta.
- Un link senza `://` e senza `www.` passa: `mailto:x`, `example.com/x`, `//example.com`.
- La home si confronta come testo. Non vengono riconosciuti la sua forma risolta (se la home è un collegamento simbolico) né un pezzo che non comincia dalla radice (`home/utente/x` senza la `/` iniziale). In quel caso, però, il nome utente come parola scatta lo stesso.
- I caratteri di formato Unicode (`Cf`, per esempio i controlli bidirezionali) passano: la regola copre solo `Cc`.
- Il testo delle note, dei veti, dei rilievi e delle ruling non si riconosce, perché è una stringa qualunque. Resta fuori perché nessun codice lo mette in un payload (`test_submit_callers_are_covered`).
- Un nome dell'utente o della macchina lungo meno di 3 caratteri non si filtra. Uno corto e comune («dev») rifiuta i titoli che lo contengono come parola: è un costo dichiarato dalla decisione 19.

## File cambiati

- `bin/tollgate_analysis/outbound.py`
- `bin/tollgate_core/ghqueue.py`
- `tests/test_outbound.py`
- `tests/test_outbound_canaries.py` (nuovo)
- `tests/test_ghqueue.py`

## Scostamenti dal piano e perché

1. **`canary_state(test)` riceve il `TestCase`.** Serve per `addCleanup`: le sostituzioni di `Path.home`, `socket.gethostname` e `getpass.getuser`, la variabile del token, la cartella temporanea e la connessione si chiudono con il test. C4b e C5 la chiamano allo stesso modo. Ho aggiunto anche `test_fixture_holds_every_canary`, un controllo positivo. Verifica che i canarini 1-8 siano davvero nel DB, scritti da `lookups.set_note`, `lookups.record`, `events.record_event` (veto, con `host` passato), `reviews.add_report`, `ruling_cmd.add` e `phases.create_work`, e che `forbidden_now()` veda i canarini dell'utente e della home.
2. **Separatori delle parole: oltre a quelli della decisione 19 anche `{}|*`.** Sono le tabelle e l'enfasi del Markdown (`|/mnt/x|`, `*/tmp/x*`): senza, un percorso passerebbe in una cella di tabella. Costo: nessuno per i nomi, perché i confini di parola di `host` e `user` sono comunque i caratteri non alfanumerici.
3. **`www.` all'inizio di una parola è `url`.** GitHub trasforma in link anche gli indirizzi `www.` senza schema. Costo: un titolo con `www.qualcosa` non esce, e l'evento lo dice.
4. **Nome corto della macchina.** Se `gethostname` dà un nome completo (`scatola.lan`), si cerca anche la parte prima del primo punto.
5. **`forbidden_now` tollera anche `Path.home()` che solleva** (`RuntimeError`, `KeyError`, `OSError`), con la stessa logica di D17: la home diventa vuota e la regola non scatta.
6. **`check` toglie gli spazi invisibili da ogni stringa, non solo dalle lunghezze.** Così `check(normalize(p))` e `check(p)` danno le stesse regole sulle stringhe. Se la home o il nome utente contengono `@`, dopo `defuse` restano riconoscibili, e uno spazio invisibile non spezza un token.
7. **Un tipo sconosciuto in `submit` solleva `ValueError` prima di `off`.** È un errore del produttore, non un esito, e senza token sarebbe passato in silenzio. D23 vale per gli esiti.
8. **Il campo di un problema** è il nome dichiarato, oppure `host` (chiave in cima), `payload` (payload non oggetto) o `?` (un nome non dichiarato che non si mostra). La decisione 18 dice «nome del campo»: per un nome scelto da chi scrive il payload ho preferito non mostrarlo.
9. **Fuori dal file list del brief**: il test di `broken` è in `tests/test_ghqueue.py`, accanto a quelli della coda.

## Cosa può andare storto (e il test)

- Un testo interno che esce: `test_submit_callers_are_covered`, con un rivelatore provato su cinque forme di chiamata e una che non lo è. Fallisce appena un modulo di `bin/` chiama `ghqueue.submit` senza essere in `COVERED_PRODUCERS`.
- Il nome della macchina, la home o un percorso in un titolo: `test_forbidden_strings` e `test_structural_canaries_refused`.
- Un link di terzi: `test_forbidden_strings` (`url`).
- Un link a un'issue o una rotta come `/api/v1` rifiutati per sbaglio: `test_links_and_routes_pass`.
- Un remoto locale che manda il suo percorso: `test_local_remote_skipped`, che prova anche il percorso del worktree con il canarino.
- Un tipo nuovo di C4b senza filtro: `test_field_types` gira su ogni tipo di `KINDS`, e un tipo di campo sconosciuto fa sollevare `check`. `test_structural_canaries_refused` gira su ogni campo stringa di ogni tipo. Un tipo nuovo deve però aggiungere il suo payload pulito a `GOOD` e a `CLEAN`, altrimenti il test dà `KeyError`: è voluto, il test si ferma.
- Un evento `skipped` che porta il valore: `test_problems_never_carry_values`, `test_structural_canaries_refused`.
- `defuse` applicato due volte: `test_submit_normalizes_once`, dove il payload in coda è diverso da `normalize(normalize(p))`, ha un solo spazio invisibile e la seconda richiesta dà `kept`.

## Autorevisione

- Completezza rispetto al brief e a `carry.md`: firme del brief, `broken` con test, D17, D23, tipi rifiutati da `check` (un `bool` non è un intero), `KINDS` mai copiato, chiave solo con `item_key` sul payload normalizzato, `COVERED_PRODUCERS` vuoto, nessuna chiamata di `submit` in `bin/`. Non ho toccato `ghops`, `ghcli`, `fakegh`, `db`, `events`, `board_cli` né il gate.
- Strati: `test_analysis_isolation` e `test_layers` sono verdi. `outbound` importa solo `prbody`; `ghqueue` importa `boardtoken` ed `events`, cioè il nucleo.
- Riservatezza: nei cinque file non compaiono il nome utente, l'host o forme di token. Ho controllato con `/usr/bin/grep -caiF` e con il pattern dei token: 0 righe, senza stampare i valori. I token dei test sono costruiti a pezzi. I messaggi delle asserzioni sui canarini sono testi fissi.
- Nessun `__pycache__`.

## Dubbi

- Lo scostamento 2 (`{}|*`) e il 3 (`www.`) rendono il filtro più severo della lettera della decisione 19. Se il controller li vuole togliere bastano due righe, con i loro casi in `test_forbidden_strings`.
- `submit` registra il `sync` rifiutato con `attempts: 0` ed `error_class: null`, come chiede la forma della decisione 18 (tutte le chiavi presenti). Il Task 9 usi la stessa forma per l'abbandono del nuovo controllo.


## Fix round 1

Istruzioni: `W/task-8-fix-1.md`. Revisione: `W/task-8-review.md`. Per ogni punto ho scritto prima il test che fallisce, poi la correzione.

### Cosa ho cambiato

- **I1, la guardia per importazione** (`tests/test_outbound_canaries.py`).
  - Ci sono due elenchi espliciti, `COVERED_PRODUCERS` e `QUEUE_READERS`. In C4a sono vuoti tutti e due, e non possono avere voci in comune.
  - `imports_queue(source)` vede ogni import di `ghqueue`: `import …ghqueue [as x]`, `from … import ghqueue [as x]`, `from …ghqueue import <nome>`, gli import relativi, quelli dentro una funzione e una stringa `'….ghqueue'` passata a `import_module`.
  - L'insieme dei moduli di `bin/` che importano la coda deve essere uguale all'unione dei due elenchi. Così fallisce anche una voce vecchia rimasta in un elenco.
  - `queue_writes(source)` dà i nomi di `submit` e `_enqueue` usati sul modulo. Li cerca attraverso ogni nome legato al modulo: alias di `import` e di `from`, `x = ghqueue`, catene di assegnazioni semplici e annotate (`q: object = ghqueue`), catene `….ghqueue.<nome>`. Conta anche gli import per nome (`submit`, `_enqueue`, `*`) e `getattr(…, "submit")`.
  - Un lettore non deve avere nessun uso; un produttore non deve usare `_enqueue`.
  - Dentro `ghqueue.py`, `queue_internal_calls` verifica che `_enqueue` sia nominata solo in `submit` e che `submit` non sia nominata da nessun'altra funzione né al livello del modulo, quindi niente involucri.
  - Il rivelatore è provato su tutte le forme della tabella della revisione, più quattro forme d'import e due casi negativi.
- **I2, link senza schema** (`outbound.py`). Una parola che comincia con `//` seguito da una lettera o una cifra è `url`. Questo copre `[x](//…)`, `<a href=//…>` e lo schema scritto come entità `https&#58;//…`, perché `;` spezza la parola. «// nota», «a // b» ed «e//o» passano.
- **m1.**
  - `«»“”‘’` sono separatori delle parole.
  - Da un link ammesso si toglie la punteggiatura finale `!.,)` prima del confronto: `«https://github.com/o/r/issues/3»`, `…/3!` e `(…/pull/4).` passano.
  - Le radici di sistema si confrontano senza maiuscole: `/TMP/x` e `/users/x` sono `abs_path`.
  - `\\server\share` è `abs_path`.
- **m2.** `_visible` toglie, per il confronto e per le lunghezze, tutti i caratteri `Cf`: lo spazio invisibile di `defuse`, BOM, word joiner, ZWNJ, trattino morbido. Non li rifiuta: un'emoji con lo ZWJ passa.
- **m3.** `title`, `text`, `value.text` e `value.option` sono `type` anche quando la lunghezza grezza supera il doppio del massimo (`_length_ok`).
- **m4.** `submit` dà `ValueError` subito, anche da spento, per un `issue` che non è `None` o un intero ≥ 0 e per un `work` che non è `None` o un intero > 0. Un `bool` non vale come intero.
- **m5.** `host` e `user` si cercano nel testo intero (senza maiuscole, con i confini di parola). Prima si sostituiscono con spazi solo il proprietario e il repo dei link ammessi. Così un nome con un apostrofo si riconosce.
- **m6.** L'esenzione vale solo per un proprietario `[A-Za-z0-9-]{1,39}` e un repo `[A-Za-z0-9._-]+`, seguiti da `/`, `?`, `#` o dalla fine. `https://github.com/nome:22`, `https://github.com/#nome` e `https://github.com/nome.altro/r` non esentano niente.
- **m7.**
  - `test_structural_canaries_refused` passa `session="sessione-prova"` e lo controlla su ogni evento. Prova anche `value` con `option`, quindi i `submit` sono 85.
  - Nuovo `test_submit_joins_open_transaction`: dentro un `db.tx` aperto, un rollback toglie sia la riga sia l'evento, mentre un commit li tiene tutti e due.
  - Un `text` con `\r\n` dà `control`. Il test lo dice con un commento: il produttore normalizza gli a capo.
- Test nuovi o estesi: `test_submit_callers_are_covered`, `test_submit_checks_arguments`, `test_submit_joins_open_transaction`, `test_forbidden_strings`, `test_links_and_routes_pass`, `test_field_types` (tetto grezzo).

### RED (`W/task-8-fix-1-red.log`)

```
$ python3 -B -m unittest tests.test_outbound tests.test_outbound_canaries
FAIL: test_field_types …                      (tetto grezzo, m3)
FAIL: test_forbidden_strings … (text='[x](//evil.example/x)')   e le altre forme di I2, m1, m2, m6
FAIL: test_links_and_routes_pass … (text='«https://github.com/o/r/issues/3»')   e `…/3!`, `“…”`
FAIL: test_submit_checks_arguments … (kw={'issue': True})   e gli altri sette (m4)
FAILED (failures=33)
# I1: il rivelatore di 4601a71 (submit_callers) sulle forme della tabella della revisione
'from tollgate_core import ghqueue as queue\nqueue.submit(1)' NON VISTO
'from . import ghqueue as gq\ngq.submit(1)' NON VISTO
'import tollgate_core.ghqueue as gq\ngq.submit(1)' NON VISTO
'from . import ghqueue\nq = ghqueue\nq.submit(1)' NON VISTO
'from .ghqueue import _enqueue\n_enqueue(1)' NON VISTO
'from tollgate_core import ghqueue\nghqueue._enqueue(1)' NON VISTO
```

### GREEN (`W/task-8-fix-1-green.log`)

```
$ python3 -B -m unittest tests.test_outbound tests.test_outbound_canaries tests.test_ghqueue tests.test_analysis_isolation tests.test_layers
== python3.11
Ran 69 tests in 1.867s
OK
== python3
Ran 69 tests in 1.946s
OK
```
Suite: `PYTHONWARNINGS=error::ResourceWarning tests/run` → `W/suite-task-8-fix-1.log`, `exit 0`: Python 3.11.16 «Ran 4798 tests in 2707.910s, OK (skipped=16)», Python 3.13.5 «Ran 4798 tests in 2683.591s, OK (skipped=14)», nessun «unclosed». Commit cbbbf65.

### Limiti dichiarati del filtro (elenco aggiornato)

- Passa un percorso assoluto fuori dalla home e da `SYSTEM_ROOTS` (`/data/lavoro/x`), come prevede la decisione 19.
- Passa un percorso attaccato a una parola con un `:` (`casa:/tmp/x`). Un `x:/…` con una lettera sola è una lettera di unità, e si rifiuta.
- Passa un percorso preceduto da un segno che non separa le parole: `_/tmp/x_`, `~~/tmp/x~~`, `-/tmp/x`, `a→/tmp/x`, `/c/Users/altro/x`. Sono fuori dalla home, perché la home, l'utente e l'host si cercano in tutto il testo.
- Passa un link senza `://`, senza `//` iniziale e senza `www.`: `mailto:x`, `example.com/x`.
- La home si confronta come testo. Non si riconosce la sua forma risolta, se è un collegamento simbolico. Il nome utente come parola scatta lo stesso.
- Con `Path.home()` che solleva, la home è vuota e la regola `home` si spegne in silenzio. Lo stesso vale per il nome utente (D17).
- I caratteri `Cf` non si rifiutano: si tolgono solo per il confronto, e restano nel testo che esce. I controlli bidirezionali possono quindi cambiare l'ordine in cui il testo si vede.
- Il testo delle note, dei veti, dei rilievi e delle ruling non si riconosce. Resta fuori perché nessun modulo di `bin/` importa la coda senza stare in un elenco del test dei canarini.
- Una chiave non dichiarata a forma di identificatore compare nell'evento (m8, nel ledger): le chiavi sono costanti del codice.
- `value.text` e `value.option` non passano da `defuse`, alla lettera della decisione 19. Lo verifica C4b.

### Falsi rifiuti voluti (per la pagina d'uso, Task 10)

- Una tilde seguita da una lettera (`~circa`) è `abs_path`; `~5` passa.
- Le rotte che cominciano con una radice di sistema, in qualunque maiuscola, sono `abs_path`: `/home`, `/users/…`, `/media/…`, `/private/…`, `/dev/null`, `/run/…`, `/tmp`.
- Il nome della macchina o dell'utente come parola, anche corto e comune («dev», se è il nome utente), anche come parte corta di un nome completo della macchina, è `host`/`user`. Dentro una parola più lunga non conta.
- Un link fuori da github.com è `url`, anche nelle forme `www.…` e `//…`. Lo stesso vale per `https://www.github.com/…`, per lo schema o l'host in maiuscolo e per `https://github.com` senza la barra finale.
- Un `text` con `\r\n` è `control`: il produttore normalizza gli a capo prima di `submit`. Lo stesso vale per qualunque `Cc` diverso da `\n` e `\t`.
- Un `title` su due righe è `type`.
- Un testo con più del doppio del massimo in caratteri grezzi è `type`, anche se gli spazi invisibili lo farebbero stare nel massimo.

### Dubbi

- Nessun modulo di `bin/` importa oggi `ghqueue`. Il Task 9 (`ghdrain`, `board_cli`, `snapshot`, `session`) dovrà aggiungere i suoi moduli a `QUEUE_READERS`, altrimenti `test_submit_callers_are_covered` fallisce. `ghdrain` usa `due`, `mark_done` e simili, non `submit`.
