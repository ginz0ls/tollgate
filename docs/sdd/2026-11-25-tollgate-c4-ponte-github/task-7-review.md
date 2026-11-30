# Task 7: revisione (commit `250a5a5`, pacchetto `review-3785e4e..250a5a5.diff`)

Metodo: brief, report e diff letti per intero una volta. Controlli fuori dal diff, uno per rischio, con `git show 250a5a5:<file>`:
- confronto di `next_at` come stringa in `due` → `clock.py` (formato unico a larghezza fissa, UTC: regge);
- eccezione di un JSON guasto → `db.load_json` (`DbError`);
- import `tollgate_core` → `tollgate_analysis` → già usato da molti moduli del nucleo, `test_layers` non lo vieta;
- la chiave e il marcatore → `ghops.marker` fa `sha256(key)[:16]`: nessuno spezza la chiave su `|`;
- `ReadDb` → accetta solo `SELECT`: `due`, `result`, `block`, `summary` passano.

Una prova mirata su una copia `git archive 250a5a5` in `/tmp/tollgate-rev-*` (repo a sé, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, `PYTHONWARNINGS=error::ResourceWarning`, cartella cancellata): sei casi limite che nessun test esistente copre (esiti citati nei rilievi come «provato»). Suite non rilanciata: `suite-task-7.log` chiude con 4756 test `OK` su 3.11 e 3.13, `exit 0`, zero righe «unclosed»/`ResourceWarning`.

## Aderenza

- ✅ **Migrazione 8** (`db.py:86-97`, `:102`): colonne, `NOT NULL`, default, i due `CHECK` e l'indice `gh_queue_due(state, next_at)` come la decisione 11; nessun `CHECK` su `kind`; nessuna colonna di testo per l'errore. Un DB a 7 con righe si migra con la copia `-migrazione-8` e tiene `work_items` e `meta` (`test_db.py` `test_migration_8_from_7_keeps_rows_and_backs_up`).
- ✅ **D9** (`test_db.py`): `test_latest_version_is_8`; tolta l'asserzione sul 7; la riapertura della 7 gira con `saved[:7]` e ripristina nel `finally`.
- ✅ **`outbound.py`**: solo `TITLE_MAX`, `TEXT_MAX`, `Kind`, `KINDS`; dieci tipi, campi, `required`, `key_fields` e `upsert` come il brief e le decisioni 12 e 19; un solo import (`dataclasses`), nessuna stringa con il nome di un altro pacchetto.
- ✅ **`ghqueue.py`**: tutte le firme del brief; costanti della decisione 13; `BLOCK_KEY` e le tre funzioni del blocco (decisione 14); **D2** (`abandon`, `mark_failed(count=False)`, un test ciascuno); **D23** (`off` vince su `blocked`, `ghqueue.py:368-373`, provato in `test_summary_reads_block`); forma di `summary` con le sette chiavi della decisione 21. Niente `submit`, `forbidden_now`, filtro. Import: solo `outbound`, `clock`, `db`.
- ✅ **Decisione 11, `rev`**: `mark_done` chiude solo con `id`, `rev` e `state = 'pending'` (`ghqueue.py:275-278`); con `rev` vecchio dà `False` e la voce resta `pending` con il payload nuovo.
- ✅ **Decisione 12, ordine**: `due` in ordine di `id`, la prima `pending` non scaduta ferma il suo gruppo e non gli altri; `issue` nullo è un gruppo a sé per repo; `force` ignora le attese; `done` e `abandoned` non fermano niente.
- ✅ **Decisione 13**: attese 60, 300, 1800, 7200, 21600, 86400, 86400 ai tentativi 1..7, abbandono all'ottavo, o dal terzo se l'ultimo è `rejected`.
- ✅ **Decisione 18**: `"sync"` in `EVENT_TYPES` e in fondo alla riga `**Tipi:**`, stesso commit; della spec è cambiata solo quella riga.
- ✅ **Transazioni e risorse**: ogni scrittura in `db.tx`; la classe fuori elenco è rifiutata dal `CHECK` e la riga non cambia; connessioni chiuse nei test.
- ❌ **Decisione 12, senso dell'abbandono** per i tipi `replace`: vedi Important 1 (lo scostamento 3 del report).
- ⚠️ **Scostamenti 1, 2 e 4** (escape della chiave, sostituzione su `pending`, `summary["due"]`): costruiti come dice il report e con il loro test; sono scelte fuori dal testo delle decisioni 12 e 21, da confermare dal controller e da scrivere in `decisions.md`/`interfacce.md` (giudizio nei Minor 1-3: tutti e tre accettabili).
- ⚠️ Non verificabile dal diff: RED/GREEN e la prova di mutazione del report (ho solo i log citati); `tests.test_layers` e `tests.test_analysis_isolation` verdi li prendo dalla suite.

## Punti di forza

- `mark_done` è una sola `UPDATE` condizionata: nessuna finestra tra lettura e scrittura, e il test simula davvero la sostituzione a metà chiamata e poi la seconda passata con `rev` 2.
- `due` è breve e leggibile, legge i payload solo delle voci che partono, e `test_group_order_blocks_behind_failure` copre gruppo fermo, altro gruppo, gruppo del repo, stesso numero in un altro repo e voce abbandonata in testa.
- L'escape della chiave chiude una collisione vera (`("a|b","c")` contro `("a","b|c")` su un tipo `keep`: la seconda voce non sarebbe mai partita) ed è iniettivo sui valori: `%` è codificato prima di `|` (provato: `a%7Cb` e `a|b` danno chiavi diverse).
- Ogni test passa l'ora come parametro; `test_no_error_text_column` prova anche che un testo come classe non entra nemmeno con `count=False`.
- `test_db.py` verifica lo schema sul `PRAGMA`, non su una copia del testo SQL.

## Rilievi

### Critical

Nessuno.

### Important

**1. `bin/tollgate_core/ghqueue.py:230` — una voce `replace` abbandonata si riapre da sola a ogni richiesta con lo stesso payload: l'abbandono non tiene.**
Cosa: la condizione dà `kept` solo per `pending` e `done`; lo stesso payload su `abandoned` dà `replaced` (`rev + 1`, `attempts = 0`, `next_at` = ora). Fissato da `test_replace_reopens_abandoned_even_with_same_payload`.
Perché: la decisione 12 prevede proprio «un produttore che ripete lo stesso valore a ogni hook». Con un valore che GitHub rifiuta (un 422 certo) il ciclo è: tre `rejected` → `abandoned` → al hook dopo `replaced` → altri tre tentativi, senza fine (provato: tre cicli di fila, ogni volta `['retry','retry','abandoned'] -> replaced`). Effetti: tre chiamate a GitHub ogni sei minuti circa per sempre; un `sync` `abandoned` e un «primo `retry`» a ogni ciclo; il contatore `abandoned` della fotografia che va e viene; il gruppo della voce di nuovo fermo durante le attese, cioè ciò che la regola dei tre `rejected` voleva evitare (decisione 13). La decisione 13 dice che una voce abbandonata la rimette in attesa `board retry`.
Come: `kept` quando il payload è uguale in qualunque stato (`row["payload"] == data` senza la condizione sullo stato); una voce `abandoned` si riapre solo con un payload diverso o con `retry`. Il test si rovescia. È la lettera della decisione 12 a lasciare il caso aperto («uguale a quello di una voce `pending` o `done`»): serve una riga del controller in `decisions.md`.

**2. `bin/tollgate_core/ghqueue.py:281-300` e `:303-308` — `mark_failed` e `abandon` non guardano lo stato della voce, e `abandon` nemmeno il `rev`.**
Cosa: le due funzioni aggiornano la riga per solo `id`. Provato: `mark_failed` su una voce `done` con 7 tentativi la porta a `abandoned` (8 tentativi), `result()` torna `None`, e `retry` la rimette `pending`: una creazione già fatta riparte. `abandon` su una voce sostituita dopo la lettura abbandona il payload nuovo (`rev` 2, `attempts` 0, `abandoned`).
Perché: è il rischio 5 del Review Focus dal lato dei fallimenti. Lo svuotatore lavora su una lista letta all'inizio (fino a 120 s prima); se un hook sostituisce la voce e il payload vecchio non passa più il filtro, `abandon` butta via il payload buono appena arrivato, e resta così fino a `board retry`. Per `mark_failed` il caso della sostituzione è accettabile (vedi sotto), ma l'assenza del controllo sullo stato lascia che una chiamata fuori posto disfi una voce chiusa: in una tabella che vive per sempre è una fragilità da togliere adesso, costa una condizione.
Come: in tutte e tre le `UPDATE` aggiungere `AND state = 'pending'` (su una voce non `pending`: nessuna modifica; `mark_failed` può dare `retry` senza scrivere o sollevare `ValueError`, da scegliere e provare); ad `abandon` un parametro opzionale `rev: int | None = None` che, se dato, abbandona solo quel `rev` e dice se l'ha fatto (compatibile con la firma di D2). Due test: `mark_failed`/`abandon` su `done` non cambiano niente; `abandon` con `rev` vecchio lascia `pending` il payload nuovo.
Risposta alla domanda del dispatch su `mark_failed` senza `rev`: accettabile, grazie allo scostamento 2. Il fallimento del payload vecchio arrivato dopo una sostituzione porta il nuovo a `attempts = 1` e gli dà 60 s di attesa (sovrascrive l'attesa tenuta); non può abbandonarlo. Senza l'azzeramento dello scostamento 2 lo avrebbe potuto abbandonare al primo 422. Un `rev` opzionale anche qui sarebbe più pulito, ma non è necessario.

### Minor

1. **Scostamento 1, escape della chiave (`ghqueue.py:196-209`): accettabile, da scrivere.** Stabile e senza collisioni sui valori; per i valori senza `|` né `%` la chiave è quella della decisione 12. Restano fuori dall'escape, senza danno oggi: `repo_key` (un nome di repo non contiene `|`); `None`, campo assente e `""` danno tutti `""`; `13` e `"13"` danno la stessa parte, `True` dà `True` (li deve fermare il filtro: nota per il Task 8); `issue` nullo e `issue = 0` danno la stessa chiave ma gruppi diversi. Manca un test con `%` nel valore. Da riportare in `decisions.md` 12 e in `interfacce.md` («la chiave si calcola solo con `item_key`, non si ricostruisce a mano»).
2. **Scostamento 2 (`ghqueue.py:234-237`): accettabile, con un angolo da dichiarare.** Azzerare `attempts` protegge il payload nuovo (vedi Important 2). Tenere `next_at` lascia però una voce con zero tentativi e nessuna classe in attesa fino a 24 ore (dopo sei `transient`): l'ultimo valore di un campo può uscire un giorno dopo. Da scrivere tra i costi della decisione 12, o da cambiare in «riparte subito»; in entrambi i casi una riga del controller.
3. **Scostamento 4, `summary["due"]` (`ghqueue.py:375`): accettabile, è il numero giusto per `kick`.** Una voce «scaduta» dietro una voce di testa ferma non partirebbe: contarla farebbe avviare uno svuotamento a vuoto ogni 30 s. Da scrivere nella decisione 21 («`due`: le voci che partirebbero adesso»). Costo: `summary` passa da `due()` e quindi legge i payload; un payload guasto fa sollevare `DbError` sia a `due` sia a `summary` (provato), cioè ferma tutti i gruppi e la fotografia. Basterebbe contare in `due` senza costruire i `QueueItem` (una funzione interna che dà gli `id`).
4. **Blocco guasto in `meta` (`ghqueue.py:349-356`).** Provato: JSON non leggibile o non oggetto → `DbError` (bene); `until` che non è una data → `ValueError`, `until` numerico → `TypeError`, cioè un traceback dalla fotografia invece di un errore con messaggio; un `reason` sconosciuto o assente → `blocked` con un `reason` fuori dall'elenco della decisione 21. Lo scrive solo `set_block`, quindi è difesa: convertire in `DbError`, o trattare il blocco illeggibile come assente.
5. **`_active_block` è privata ma serve al Task 9** (`kick` e `drain` devono sapere se un blocco è attivo, con la regola del `rate_limit` scaduto): renderla pubblica (`active_block(conn, *, now)`) evita che `ghdrain` la riscriva.
6. **`_enqueue` in sostituzione non aggiorna `work`** (`ghqueue.py:234-237`): l'evento `sync` porterà il lavoro della prima richiesta. Conta solo per le voci del gruppo del repo (`issue` nullo); una riga nella `UPDATE`.
7. **Test.** `QueueCase.put` (`tests/test_ghqueue.py:26`) riscrive a mano quali tipi sono `replace` invece di leggere `KINDS[kind].upsert`. Mancano: `mark_done` su una voce non `pending` (seconda chiusura → `False`); un `rate_limit` scaduto che resta in `meta` con i suoi `strikes` (decisione 14: oggi si asserisce solo che `summary` torna `on`); due voci nel gruppo del repo (`issue` nullo) con la prima ferma.
8. **`Kind.fields` è un `dict` modificabile dentro una dataclass congelata** (`outbound.py:42`): `KINDS["project"].fields["x"] = …` passa. `types.MappingProxyType` lo chiude; rifinitura.

## Valutazione

**Qualità del task:** Da correggere.
**Motivo:** schema, ordine dei gruppi, `rev` e attese sono corretti e ben provati, ma due punti della macchina a stati non reggono: una voce `replace` abbandonata si riapre da sola all'infinito con un produttore che ripete il valore, e `mark_failed`/`abandon` possono disfare una voce chiusa o abbandonare un payload appena sostituito. Sono due correzioni di poche righe, più le righe del controller sugli scostamenti.

## Per i Task 8 e 9

**Task 8 (`submit`, filtro)**
- La chiave si calcola sempre con `item_key`, sul payload **dopo** `normalize` (che non è idempotente): la stessa richiesta deve dare la stessa chiave e lo stesso JSON, altrimenti `kept` non scatta mai.
- `_enqueue` non valida niente: né `kind`, né che `key` e `upsert` siano quelli del tipo. Li passa `submit` da `KINDS[kind]`.
- Il tipo `int` di `check` deve rifiutare `bool` e le stringhe numeriche: `True` e `"13"` entrano nella chiave come `True` e `13`.
- `_enqueue` si unisce a una transazione già aperta (`db.tx`): `submit` può registrare l'evento `sync` nella stessa transazione.
- Un payload uguale si confronta sul JSON con `sort_keys`: l'ordine dei campi non conta, i tipi sì (`1` e `1.0` sono diversi).

**Task 9 (svuotatore, comandi `board`)**
- `due` dà **anche** le voci dietro una voce di testa scaduta: se la testa fallisce durante lo svuotamento, tocca a `drain` saltare il resto del gruppo (`repo_key`, `issue`), come dice la decisione 12.
- Passare a `mark_done` il `rev` del `QueueItem` letto, e trattare `False` come «sostituita, ripassa»: nessun evento `done`.
- La lista di `due` invecchia durante lo svuotamento: prima di `abandon` (nuovo controllo del filtro) rileggere la voce o usare il `rev` (Important 2).
- `mark_failed` non conosce il `rev`: dopo una sostituzione conta un tentativo sul payload nuovo. Il «primo `retry`» della decisione 18 non si riconosce da `attempts == 1` in modo affidabile, perché una sostituzione riazzera i tentativi.
- `mark_done` non tocca `attempts`: nel `sync` `done` sono i fallimenti precedenti, non il totale delle prove. Non controlla il contenuto di `result`: che siano solo numeri e id è compito delle operazioni.
- `mark_failed` e `abandon` sollevano `ValueError` per un `id` che non esiste; `retry` dà `0` (anche per una voce non abbandonata): il comando `board retry` distingue da sé.
- `due` e `summary` sollevano `DbError` per un payload guasto, `summary` anche `ValueError`/`TypeError` per un blocco guasto (Minor 3 e 4): `kick` «non solleva mai» deve catturarli.
- Per un `field_value` su una bozza, il `ref_key` è `item_key("draft", repo_key, issue, {"project": …})`: mai una stringa composta a mano, o un titolo con `|` o `%` dà un marcatore diverso.
- Il blocco attivo: oggi solo `summary(...)["state"] == "blocked"` (chiede lo stato del token) o `_active_block` privata (Minor 5). Un `rate_limit` scaduto resta in `meta`: per i `strikes` leggere `block()`, non il blocco attivo.
- Una voce `done` sostituita torna `pending` con il suo `id` vecchio: passa davanti alle voci più recenti del suo gruppo. `result(key)` dà `None` finché non è di nuovo `done`.
