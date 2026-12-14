# Task 7: la madre chiusa da tollgate — revisione

Commit `5635e11` (padre `af4bfbc`), pacchetto `review-af4bfbc..5635e11.diff`. Revisore: Fable.

Controlli fuori dal diff, uno per rischio, tutti su una copia `git archive 5635e11` in `/tmp/tollgate-rev-*` (cancellata), con `python3 -B`, stato `TempState`, nessuna rete:
- **Costo di `_merged` a ogni hook** (dubbio 1): piano della query e tempi con una storia finta.
- **S1 nota solo dopo il merge della fetta 1** (dubbio in fondo al report): un test mirato.
- **Rete nei test end-to-end**: lettura di `sync.py:162-183`, `gitw.py:21-45`, `flowkit.py:150-155`, `test_boards.py:1-6, 116-121`. Il ramo che arriva a `git fetch` non l'ho eseguito, per non toccare la rete.
- **Hook che si rompe**: `boards.py:875-883` (`_slices` registra l'errore di `advance` e va avanti), `board_cli.py:391-399`.
- **Altri produttori di `merge_detected`**: solo `prstate.py:44`, che scrive evento e fase `closed` insieme.

## Aderenza

Brief e decisione 8, punto per punto:
- ✅ **Passo a parte per ogni lavoro.** `slicing.py:405-409` gira dopo il ciclo dei piani e non guarda `complete`. Provato da `test_merge_of_mother_queues_parent_close` (piano `complete`).
- ✅ **`close_sent` nella chiave del lavoro.** `slicing.py:446-447` scrive `slice_plan:` o `slice_of:` del lavoro unito, nella stessa `tx` di `submit`, solo con voce accettata (`queued`, `kept`, `replaced`).
- ✅ **`issue` e `work` di `submit` = lavoro unito; payload (N, child, n); chiave (`issue`, `child`).** `slicing.py:441-443`; `test_merge_of_last_slice_queues_parent_close` confronta con `ghqueue.item_key`. Coerente con `scritture.md`.
- ✅ **Fette unite in qualunque ordine.** `test_parallel_slices_merged_out_of_order_close_mother` (1, 3, 2): `incomplete`, `incomplete`, `closed`.
- ✅ **Piani `complete` e lavori senza piano.** `test_merge_of_mother_queues_parent_close`, `test_parent_close_for_slice_without_local_plan_queued_once` (il secondo `advance` non scrive niente, controllato con `set_trace_callback`).
- ✅ **Merge rilevato con la coda spenta.** `test_parent_close_queued_after_queue_was_off`: token tolto e `[board] enabled = false`, niente voce e niente segno; al ritorno del token la voce c'è.
- ✅ **Lavoro abbandonato o chiuso senza merge: niente.** `test_abandoned_slice_queues_nothing`. **Senza S1 o con madre nulla: niente.** `test_merge_of_slice_without_s1_queues_nothing`.
- ✅ **`prstate.detect` non cambia.** Non è nel diff.
- ✅ **Review Focus 1** (madre mai chiusa presto): i due test end-to-end tengono la madre `open` finché manca una fetta.
- ✅ **Carry.** D13: `merge_pr_closing` da `tests/helpers.py`. D5: `forces == [True, False]` (`test_sync.py:609`). Madre in `open_issues` (`test_sync.py:581`).
- ✅ **Otto test del brief presenti**, RED e GREEN leggibili; suite `exit 0`, 5253 test sui due interpreti, nessun avviso nel log.
- ❌ **«Legge solo i lavori chiusi con una chiave di fetta e `close_sent` falso»** (decisione 8): vedi Important 1.
- ⚠️ Chiusura con il `Closes` vero di `open-pr`: non verificabile qui, arriva con il Task 8 (dubbio 2).

Dubbi dell'implementatore:
1. **`_merged` a ogni hook: fondato, e più pesante di come è descritto.** Vedi Important 1.
2. **`Closes #Sk` scritto a mano: accettabile.** Il soggetto del Task 7 è la chiusura della madre; la riga la sceglie il Task 8. Il Task 8 deve avere un suo test dal comando `open-pr` fino al merge (da portare in carry).
3. **`test_bad_slice_key_does_not_stop_parent_close`: giustificato, non «in più».** Il `try/except` di `slicing.py:406-409` e la frase nuova del docstring di `advance` sono comportamento introdotto da questo commit; senza il test nessuno lo fissa.

## Punti di forza

- `submit` e segno nella stessa transazione: una voce non accettata non lascia `close_sent` vero.
- Il conteggio di ritorno distingue `queued` da `kept`, così il ciclo di `board sync` non gira a vuoto.
- I test di guardia (abbandono, S1 mancante) sono dichiarati tali nel report, con il RED onesto (5 falliti, 2 già veri).
- I test end-to-end passano dai comandi veri (`sync.sync`, `board_cli.sync`) e controllano lo stato dell'issue nel finto GitHub, non solo la coda.
- Caso «S1 nota dopo il merge» verificato da me: la voce parte al primo `advance` dopo, con `close_sent` vero.

## Rilievi

### Critical
Nessuno.

### Important

**I1. `_merged` scorre gli eventi di ogni lavoro chiuso del repo, a ogni hook, anche senza fette** — `bin/tollgate_core/slicing.py:415-422` (chiamata da `:405`).
- **Cosa.** Il piano della query è: `SCAN w`, poi la sottoquery `EXISTS` sugli eventi (`events_work (work=?)`), e solo dopo la ricerca in `meta`. Quindi la sottoquery gira per **ogni lavoro chiuso del repo**, anche per quelli che non sono fette, e legge gli eventi del lavoro in ordine fino a trovare `merge_detected` (che è l'ultimo o quasi; per un lavoro abbandonato li legge tutti). Il tipo non è nell'indice.
- **Misura** (copia isolata, 20 giri):
  - nessun lavoro chiuso: `_merged` 0,00 ms;
  - 50 lavori chiusi con 300 eventi l'uno, **nessuna fetta**: 2,5 ms;
  - 300 lavori chiusi con 300 eventi l'uno, **nessuna fetta**: 15 ms;
  - 300 lavori, tutti fette con `close_sent` vero: 15,6 ms (`advance` 17,5 ms);
  - stessa lettura senza `EXISTS`, con la decodifica delle 300 chiavi: 1,8 ms.
- **Perché conta.** `advance` gira in `boards.refresh` a ogni hook con le bacheche accese. Il costo cresce con tutta la storia degli eventi del repo e lo paga anche chi non ha mai fatto un piano a fette. La decisione 8 dice che il passo «legge solo i lavori chiusi con una chiave di fetta e `close_sent` falso»: qui legge gli eventi di tutti i lavori chiusi. Il report descrive il costo come «una decodifica per ogni lavoro-fetta chiuso»: la decodifica è la parte piccola.
- **Come correggere.** Togliere `EXISTS` dalla query: prendere le chiavi di fetta dei lavori `closed` (due ricerche per chiave primaria a lavoro), decodificare, scartare `close_sent` vero e `child` nullo, e solo per i candidati rimasti chiedere se c'è `merge_detected` (una query per candidato, che a regime sono zero). Il filtro di `close_sent` può restare in Python. Aggiungere un test che conti le letture di `events` a regime (con `set_trace_callback`, come già fatto per le scritture): zero quando ogni `close_sent` è vero.

**I2. I test end-to-end mettono `origin` su github.com senza la guardia `GIT_ALLOW_PROTOCOL=file`, e chiamano `sync`, che fa `git fetch`** — `tests/test_sync.py:562-583` (`setUp`), `:637-648` (`merge`).
- **Cosa.** `setUp` copia il banco di `test_boards.github` (toglie `insteadOf`, `remote.origin.url = https://github.com/prova/flow.git`) ma non la guardia che `test_boards` mette accanto (`test_boards.py:119`, spiegata alle righe 3-6: lì «gli hook non fanno `fetch`»). Qui invece il test lancia `sync.sync`: se `detect` non vede il merge, `sync` prosegue fino a `gitw.fetch` (`sync.py:181`), cioè un `git fetch` vero verso github.com. `fl.env()` non ha la variabile e `gitw._run` passa `os.environ`.
- **Perché conta.** Nel verde, e nei RED registrati, il test si ferma prima del fetch: nessuna rete toccata. Ma basta una regressione in `detect`, in `merge_pr_closing` o nel finto `gh` perché la suite chiami GitHub proprio nella corsa che fallisce. La cautela «nessuna chiamata di rete» non ammette il caso. Lo giudico Important e non Critical perché il ramo è latente; non l'ho eseguito.
- **Come correggere.** In `setUp` aggiungere `GIT_ALLOW_PROTOCOL: "file"` al `mock.patch.dict` dell'ambiente (una riga). Meglio ancora, spostare il banco `github` (con la guardia) in `tests/helpers.py` e usarlo da `test_boards` e da qui: sparisce anche la copia in linea motivata dall'import circolare.

### Minor

- **M1. Manca il test di «S1 nota dopo il merge della fetta 1».** `tests/test_slicing.py:517-535` arriva solo a «S1 fallita, niente voce». Il caso positivo (S1 arriva dopo con `board retry`, la voce parte) funziona, l'ho provato, ma niente lo fissa. Tre righe in coda a `test_merge_of_slice_without_s1_queues_nothing`.
- **M2. Import di un nome privato da un altro file di test.** `tests/test_sync.py:322` (`from tests.test_ghops import _row as gh_issue`). Meglio un aiuto pubblico in `tests/helpers.py`.
- **M3. Una chiave `slice_of:` illeggibile di un lavoro unito dà una riga in `board-errors.log` a ogni hook, per sempre.** È lo stesso contratto dei piani (`boards.py:882-884`), ma prima di questo commit una `slice_of:` guasta non toccava `advance`. Da scrivere in `limiti.md` nel Task 12, non da cambiare qui.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** la logica della decisione 8 è giusta e ben provata (ordine qualunque, piani `complete`, lavori senza piano, coda spenta, una voce per lavoro). Restano due correzioni piccole: la lettura degli eventi a ogni hook, che cresce con la storia del repo anche senza fette (I1), e la guardia di rete che manca nel banco dei test end-to-end (I2).
