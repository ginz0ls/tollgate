# Task 6 — giro di correzione 1

La revisione (`task-6-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Per il Task 9») ha un rilievo **Important** e otto minori. Per ognuno prima un test che fallisce, poi la correzione. Tocchi solo `bin/tollgate_core/ghops.py` e `tests/test_ghops.py`.

## Important (da correggere)

**I-1. `CallFailed` senza stato per fallimenti decisi dopo una risposta di GitHub** (`ghops.py:385`, `:390`, `:402`, `:525`, `:405`, `:411`, `:233`, `:245`, `:287`). Per le decisioni 12 e 14 lo stato nullo vuol dire «rete assente».
Decisione del controller (ruling): ogni fallimento deciso **dopo** una risposta di GitHub porta lo stato di quella risposta (campo assente, opzione assente, bozza assente: lo stato della lettura che lo ha stabilito, 200; «troppe pagine» e la forma inattesa di `FindProject`: quello dell'ultima risposta). I rifiuti decisi **senza nessuna chiamata** (valore non valido, manca `ref_key`, payload malformato) restano `rejected` con stato nullo: il Task 9 tratterà lo stato nullo come «rete assente» solo per la classe `transient`. Resta `auth` con stato nullo il token delle bacheche assente. Test: `status is not None` (200) per campo, opzione e bozza assenti; `rejected` con stato nullo per valore non valido e `ref_key` mancante.

## Minori da correggere nello stesso giro (decisione del controller: stesso file, stessa corsa)

- M-1. In `field_value` su un'issue: controlla valore, campo e opzione **prima** di `add_item`; tieni l'id dell'elemento in `cache` per `(project, issue)`. Test: con il campo assente nessuna scrittura parte e l'issue non entra nella bacheca; due `field_value` sulla stessa issue fanno un solo `AddItem`. (Che `field_value` aggiunga l'issue alla bacheca se manca resta, dichiarato: lo scrive il Task 11.)
- M-2. `hasNextPage` vero con `endCursor` nullo → subito forma inattesa (`transient`, con lo stato della risposta), non 100 chiamate; `_who(name, None)` non solleva per un nome `any`.
- M-3. Un campo il cui nome finisce con un punto è riconosciuto assente (confronta la coda del messaggio con `name` e con `name + "."`).
- M-5. `on` diverso da `"yes"`/`"no"`, un `target` sconosciuto, un payload senza una chiave richiesta → `CallFailed` `rejected` (stato nullo), mai `KeyError` né un'azione presa per difetto.
- M-6. Un'opzione che non è un dizionario non solleva `AttributeError`; il controllo di `ref_key` sta in un punto solo; `comment` e `create_issue` controllano il tipo di `id` e `node_id` della risposta (forma inattesa → `transient` con lo stato).
- M-7. Test che mancano: attesa `WRITE_GAP_S` tra operazioni diverse dello stesso `Clients`, anche dopo una scrittura fallita, e nessuna attesa sulle letture; 100 elementi esatti (seconda lettura vuota); `MAX_PAGES`; il ramo generico di un errore GraphQL con client `board`; l'agente che fallisce dentro `field_value` (`CallFailed.client == "agent"`); `test_titles_only_in_input_file` con un testo unico anche nel valore di `field_value` e nei nomi delle opzioni.
- M-4 (solo la parte piccola). Un campo esistente di un **tipo diverso** da quello chiesto → `rejected` (con lo stato della lettura); un campo dello stesso tipo senza le opzioni chieste resta adottato (le opzioni sono di C4b).

Non in questo giro (nel ledger): M-8 (corpo della bozza normalizzato: sonda di C4b).

## Come

Stesse regole di `implementer-rules.md` e delle cautele del brief (nessun `gh` vero, nessuna rete, mai il file vero del token, nessun valore stampato, mai amend). ATTENZIONE: HEAD è avanti rispetto al tuo commit (c'è il commit del Task 7: migrazione 8, `ghqueue`, `outbound`): non toccare quei file. Test mirati (`python3 -B -m unittest tests.test_ghops tests.test_outbound tests.test_layers`), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-6-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: operazioni verso GitHub, stato HTTP nei fallimenti e correzioni del giro 1 di revisione», con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Aggiungi «Fix round 1» in fondo a `task-6-report.md`. Rispondi solo con Status, commit, una riga sui test, dubbi.
