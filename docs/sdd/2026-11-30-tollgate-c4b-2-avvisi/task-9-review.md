# Revisione del Task 9 (C4b-2): riaperture, attese e canali della coda

Commit `9a9478f` su BASE `698b4b2`. Revisore in sola lettura; nessun test rilanciato (non è nato nessun dubbio a cui le esecuzioni riportate non rispondano).

## Aderenza: ✅

Requisiti del brief, verificati sul diff:

- ✅ `Kind(..., channel="github")`, `CHANNELS`, rifiuto di un canale fuori elenco (`bin/tollgate_analysis/outbound.py:41,54-59`).
- ✅ `ghqueue.group_of(kind, repo_key, issue)` = (`repo_key`, `issue`, canale); un tipo sconosciuto conta `github` (`ghqueue.py:120-128`). Lo svuotatore usa lo stesso gruppo (`ghdrain.py:258`).
- ✅ `due` solo canale `github`, anche sotto `force`; `summary["due"]` e `kick` passano dalla stessa `_due_rows` (`ghqueue.py:254-283`).
- ✅ O2: `HOLD_WHILE_PENDING` vuoto (`ghqueue.py:61`); la voce trattenuta non parte, non ferma il gruppo, non conta tentativi (`ghqueue.py:270`).
- ✅ `reopen(conn, key, *, now, include_abandoned=False) -> bool`: `done` (e con il flag `abandoned`) → `pending`, `attempts = 0`, `rev + 1`, `next_at` = ora (`ghqueue.py:359-369`).
- ✅ `submit(..., not_before=None)`: riga nuova e sostituzione; una `kept` non si sposta (`ghqueue.py:152-178,196-222`).
- ✅ `prep` (solo `SELECT`), `set_prep` (transazione sua), `clear_prep`, `meta` `gh_prep:<chiave>` (`ghqueue.py:372-390`).
- ✅ `summary` per canale con `notify`, `summary_without_db` con `notify` a zero, `retry` senza `ident` solo `github` (`ghqueue.py:346-356,507-541`).
- ✅ `ghops.Op(..., prepare=None)`, `Target(..., prepared=None)` (`ghops.py:98,116`).
- ✅ `AFTER_DONE` vuoto; riapertura nella stessa transazione della chiusura, senza `include_abandoned` (`ghdrain.py:60,340-343`). `prepare` prima di `run`, «prima» salvato in una transazione breve (`ghdrain.py:324,353-364`).
- ✅ Gli undici test dello Step 1 ci sono tutti, con i nomi del brief; i tipi di prova entrano con `mock.patch.dict` ed escono in `addCleanup`.
- ✅ `tests/test_snapshot.py:22-24` e `tests/test_board_cli.py:398-399` prendono `notify`.

Decisioni del controller:

- ✅ D2: `broken(conn, channel="github")`, con la riga in `test_drain_sees_only_github` (`tests/test_ghdrain.py:863-868`) e `test_broken_by_channel`.
- ✅ D5: `episode` facoltativo in `KINDS["assignee"]`, fuori dalla chiave (`outbound.py:73-75`), fissato in `tests/test_outbound.py:31,68`.
- ✅ D7: `reopen` mette `error_class = NULL`, con la riga nel test (`tests/test_ghqueue.py:716-722`).
- ✅ D9: `prepared` in fondo, `None`, passato per nome con `dataclasses.replace` (`ghdrain.py:364`); nessun cambio d'ordine.
- ✅ Minore 6: `broken` salta ancora i tipi sconosciuti prima del filtro per canale (`ghqueue.py:240`). Minore 29 m4: `last_done_at` per canale, sempre senza `FOREIGN_RESULT` (`ghqueue.py:530-532`).

Le due letture dell'implementatore:

- **O1 non riapre dopo una voce chiusa come `foreign` non mandata: condivisa.** La decisione 22 intitola O1 «riaperture dopo un successo»; una chiusura `foreign` non ha cambiato GitHub e segna il repo, quindi la `repo_card` riaperta sarebbe dello stesso repo di altri e si richiuderebbe senza invio. Il ramo `ForeignRepo` resta com'era (`ghdrain.py:326-333`) ed è coperto (`tests/test_ghdrain.py:972-979`).
- **O2 conta solo le altre voci del gruppo: condivisa, con una riserva** (Minor 1). La lettura letterale fermerebbe per sempre un tipo che elenca sé stesso; con la regola prevista (`align` → `field_value`) le due letture coincidono.

Scostamenti 3, 4 e 5 del report: coerenti con le decisioni 21 e 22. Il 5 è il Minor 2.

Controlli fuori dal diff, uno per rischio:

- Il «prima» letto potrebbe non essere un oggetto: `_json_or_none` (`ghqueue.py:428-432`) dà solo `dict` o `None`. Chiuso.
- `reopen` dentro la transazione di `_one`: `db.tx` si unisce a quella aperta (`db.py:233-237`). Chiuso.
- Altri punti che calcolano il gruppo a mano: nessuno in `bin/` oltre a `ghdrain.py:258`. Chiuso.
- `kind NOT IN ()` con zero tipi `telegram` (lo stato di produzione di questo commit): lo esercitano `test_summary_counts` e i test di `retry` sui due interpreti, verdi. Chiuso.
- `os.environ[KICK_ENV] = "1"` nel test nuovo: `DrainCase.setUp` tiene l'ambiente sotto `mock.patch.dict`, che lo ripristina. Chiuso.
- `test_prep_saved_before_run` prova davvero la transazione chiusa: `ghdrain.drain` apre una connessione sua, quindi la lettura da `self.conn` dentro `run` vede solo dati già scritti. Chiuso.
- La suite copre il codice del commit: l'ultimo file toccato è delle 12:27:52, la suite è partita circa alle 12:28 ed è finita alle 14:55:42; commit alle 14:55:54.

⚠️ Non verificabile dal diff: `test_assignee_resent_by_recheck` era verde già su `HEAD` (lo dice il report): è una rete di sicurezza su O3 e R della parte 1, come chiede il brief, non un test nato rosso.

Nota per il controller, fuori dal task: `suite-baseline.log` riporta 4984 test con Python 3.11 e 4999 con 3.13. I 15 in più sono quelli di questo task: la metà 3.13 della baseline ha girato sul worktree già modificato, quindi non è una baseline pulita.

## Punti di forza

- Un solo punto dice il canale (`channel_of`) e uno il gruppo (`group_of`): coda e svuotatore non possono divergere.
- `_due_rows` resta l'unica fonte per `due`, `summary["due"]` e `kick`: O2 e i canali valgono per tutti e tre senza codice ripetuto.
- Nessuna transazione aperta durante `prepare` o `run`; un fallimento di `prepare` (anche `ForeignRepo`) segue la stessa strada di quello di `run`, senza «prima» salvato.
- Test che contano le chiamate a `due()` con un tetto di 20: una riapertura a vuoto o un giro che non finisce diventerebbero rossi.
- `test_after_done_reopens` asserisce `conn.in_transaction` dentro la funzione di `AFTER_DONE`; `test_after_done_skips_abandoned` ripete tre successi.
- Evidenza completa: 4999 test verdi su 3.11 e 3.13, `exit 0`, nessun «unclosed» né avviso nel log; messaggio del commit con oggetto e `Co-Authored-By` giusti; nessun `__pycache__`.
- Strati rispettati: `outbound` senza import esterni, `ghops` senza DB, `ghqueue` aggiunge solo `collections.Counter`.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. **`bin/tollgate_core/ghqueue.py:270`, `tests/test_ghqueue.py:697-701`: due voci dello stesso tipo che si elencano a vicenda restano ferme per sempre.** Con `HOLD_WHILE_PENDING = {"x": ("x",)}` e due voci `x` nel gruppo, ognuna è trattenuta dall'altra e nessuna parte mai; il test lo fissa come comportamento voluto («si aspettano a vicenda»). Oggi non succede (la tabella è vuota, `align` aspetta `field_value`), ma C5 aggiungerà le sue dipendenze. Correzione: per il tipo uguale contare solo le voci con `id` più basso, oppure vietare che un tipo elenchi sé stesso con un test sulla tabella.
2. **`bin/tollgate_core/ghdrain.py:340-343`: un'eccezione in una funzione di `AFTER_DONE` annulla la chiusura di una scrittura già riuscita su GitHub**, senza test. La voce conta un fallimento `transient`, viene rimandata fino a otto volte e poi abbandonata, per un errore della regola secondaria. È la conseguenza di «nella stessa transazione» (decisione 22) e il report la dichiara, ma nessun test la fissa. Correzione: un test che la fissi, e nel Task 10 una funzione che non possa sollevare; in alternativa isolare l'errore con il registro in `board-errors.log`.
3. **`bin/tollgate_core/ghdrain.py:340-343`: nessuna guardia contro una catena di riaperture.** Una funzione che dà la chiave della voce stessa, o due tipi che si riaprono a vicenda, girano finché il budget chiude (ogni riapertura ha un `rev` nuovo). La decisione 22 conta sul fatto che la `repo_card` non riapre niente. Correzione: nel Task 10 un test che nessun tipo riaperto sia a sua volta chiave di `AFTER_DONE`.
4. **`tests/test_ghqueue.py:647-651`: il verso «una scheda ferma non trattiene l'avviso» non è asserito.** Il commento lo dichiara, ma l'unica asserzione è `self.keys() == []`, che guarda solo il canale `github`; la separazione è provata da `group_of` e dal caso con O2. Manca ancora chi sceglie le voci `telegram` (`next_notify`, Task 13): lì va l'asserzione vera.
5. **`bin/tollgate_analysis/outbound.py:73`, `tests/test_outbound.py:30`: riferimento sbagliato.** `episode` nel tipo `assignee` è della decisione 20, non della 21.
6. **`bin/tollgate_core/ghqueue.py:270`: `waiting[group][k] > (k == row["kind"])`** confronta un conteggio con un booleano: giusto ma poco leggibile. Due righe con un nome (`others = count - (k == kind)`) direbbero la regola.
7. **`bin/tollgate_core/ghqueue.py:524,533`: `summary` scrive `"github"` e `"telegram"` a mano** invece di partire da `outbound.CHANNELS`. Rifinitura.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutte le firme, le quattro decisioni del controller e i due minori della parte 1 sono nel diff e coperti da test che provano il comportamento (ordine, giri contati, transazioni); i rilievi sono casi limite di regole oggi vuote e rifiniture, da portare ai Task 10, 13 e a C5.
