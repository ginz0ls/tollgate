# Task 6: revisione (commit `ac7b08c`, pacchetto `review-7696c83..ac7b08c.diff`)

Revisore: Fable. Sola lettura. Controlli fuori dal diff, ognuno per un rischio nominato, su una copia `git archive ac7b08c` in `/tmp/tollgate-rev-…` (cancellata alla fine), con `python3 -B`:

| Rischio | Controllo | Esito |
|---|---|---|
| Un titolo della spec nel rifiuto di `approve spec` (fuori dal recinto) | lettura dei messaggi di `SliceFormatError` (`specdoc.py:63-104`) | solo numeri e testo fisso |
| Un titolo nel motivo di «sotto-issue non messe in coda» o di «fette non avanzate» | lettura delle eccezioni di `plan_slices`, `advance`, `ghqueue.submit`, `outbound.normalize` | testo fisso, nomi di chiave, numeri; il titolo non entra |
| `plan_slices` chiamata dentro una transazione nel percorso vero (darebbe sempre l'avviso) | lettura di `actapply.apply_act` (`:296-315`) e sonda: `conn.in_transaction` falso dopo l'atto | nessuna transazione aperta; i test passano da `apply_act` |
| `first_issue` che solleva nel giro delle schede o in `board align` | lettura di `slicing.first_issue` e `_read_plan` | non solleva per `meta` illeggibile |
| Il messaggio della fetta tolta con la voce ancora in coda (dubbio 3) | sonda: 3 fette, riapprovo a 2 con la voce della fetta 3 `pending`, la segno creata, `advance` | l'issue nasce, **non** viene collegata né entra nel piano (rilievo I1) |
| La riga del titolo di ripiego dopo una nuova approvazione | sonda: titolo rifiutato, riapprovo a 4 e a 2 | la riga dice un titolo che su GitHub non c'è (rilievo M1) |
| Rumore o avvisi nelle evidenze | `suite-task-6.log`, `task-6-green.log`, i tre log RED | suite `exit 0`, 5243 test sui due interpreti, nessun «unclosed» né avviso; RED coerenti con il report |

La suite non è stata rilanciata.

### Aderenza

**`approve_spec` (`bin/tollgate_flow/l2acts.py`)**
- ✅ `slice_entries` prima di scrivere l'approvazione; `SliceFormatError` → `Refused` con il motivo e «correggi `## Fette previste` e rilancia … audit prepare» (`l2acts.py:213-217`). Nessun `spec-approval.md`, fase invariata, con e senza token (`test_approve_refuses_bad_dependencies`).
- ✅ `plan_slices` chiamata **sempre**, dopo `set_phase`, fuori da ogni transazione (`l2acts.py:236`, carry).
- ✅ Eccezione → «sotto-issue non messe in coda: <motivo>» più la proposta solo con più di una fetta (decisione 21, `l2acts.py:188-189`); atto consumato, fase `plan`.
- ✅ `off` → il testo di oggi; con una fetta e il token il messaggio è identico a quello senza token.
- ✅ `queued` → il testo del brief alla lettera, il comando `start` dentro il recinto con `DATA_NOTE`, le righe `removed` con il testo della decisione 14.
- ✅ `not_mother` → i due testi della decisione 16; con la coda spenta vince `off`.
- ✅ Titoli e percorso della spec solo dentro i recinti nei tre esiti provati (`test_approve_message_has_no_titles_outside_fence`); verificato a mano anche per rifiuto e `not_mother`.
- ❌ La riga della fetta tolta **senza numero** dà un'indicazione falsa (rilievo I1).

**`boards` (`bin/tollgate_core/boards.py`)**
- ✅ `board_on` è `return slicing.queue_on(conn, state, cfg, repo_key)` (`boards.py:548-551`): una sola condizione, nessuna copia; `boardtoken` e `outbound` restano usati altrove nel modulo.
- ✅ `_slices` dopo `board_on` e prima dell'uscita «nessun evento nuovo» (`boards.py:918`); le voci contano in `RefreshResult.submitted` anche nell'uscita rapida.
- ✅ Con `project_board`: `submit_card(..., mother, Sk, {Status: Da fare}, work=lavoro madre)` e `mark_cards`; senza, niente. D11 rispettata: `refresh` non rifà il salto delle Sk con un lavoro locale.
- ✅ D12: solo `Exception`, `from . import ghdrain` nel ramo dell'errore, `ghdrain.log_error(state, e, (), now)`; `_Timeout` passa (test).
- ✅ Scheda di S1: una funzione sola (`_work_card`) per il giro e, attraverso `submit_work_card`, per `board align`; `Fatto` compreso; nessuna `Da fare` per S1; madre adottata senza schede per le k ≥ 2.

**`board sync` (`bin/tollgate_core/board_cli.py`, `cli.py`)**
- ✅ Firma `sync(state, cwd=None, *, out, err)`; `_align_repo` dopo `_token_ready`; senza `cwd` come prima.
- ✅ D5: `force` solo al primo svuotamento, al più tre, stop quando `advance` non mette niente, al primo `locked` (0) o blocco (1 con la riga); una riga sola con `done`, `retry`, `abandoned`, `skipped` sommati.
- ✅ Errore di `advance` → riga d'avviso, lo svuotamento va avanti.
- ✅ `cli.py` passa `Path.cwd()`.
- ✅ D6: `Path.cwd` fissato con `mock.patch.object` nel `setUp` di `QueueCommandsTest`, mai `os.chdir`; il test del cablaggio in `tests/test_board_cli.py`; attese di `err` aggiornate, quella del token assente invariata; `tests/test_cli.py` non toccato.

**Test del brief:** ✅ tutti presenti, più `test_sync_dispatch_passes_cwd`, `test_board_sync_loop_stops` e `test_slice_one_card_follows_mother_from_board_align`.

**I quattro dubbi, giudicati come requisiti**
1. **n = `PlanResult.queued`**: ✅ accettato. È la lettura fedele di «in coda»; il numero delle fette sarebbe falso a una nuova approvazione. Resta la rifinitura M2 per il caso 0.
2. **«<programma> audit prepare»**: ✅ accettato. È la convenzione di ogni rifiuto di `l2acts`, e `tap.assert_program_before_prepare` la impone.
3. **Fetta tolta con la voce `issue` ancora in coda**: il comportamento (la crea lo stesso) è del Task 5 e non è di questo task cambiarlo; ❌ **ma il messaggio non dice il vero**: rilievo I1.
4. **Gli `Status` delle schede delle fette e di S1 come segnale urgente**: ✅ accettato. È la regola di C4b (ogni `Status` messo in coda è un segnale); l'effetto è solo che `kick` salta il timbro, con il lucchetto che tiene uno svuotatore solo.

**Le tre aggiunte non chieste**
- `boards.submit_work_card`: ✅ giustificata. È la «funzione di `boards` usata sia dal giro sia da `board align`» che il brief chiede; `board_cli` non può chiamare `_work_card`.
- Il test di `board align`: ✅ giustificato. Lo step 1 dice «anche da `board align`».
- La riga del titolo di ripiego: ✅ utile e a basso costo (solo numeri, fuori dal recinto senza rischio), ma con il difetto M1 e senza un'asserzione.

**Scostamenti 3 e 5 del report** (niente riga «in coda» con una fetta sola e un piano già scritto; riepilogo più «già in corso» con il lucchetto dopo il primo svuotamento): ✅ ragionevoli, provati.

⚠️ Non verificabile dal diff: nessuno dei punti del brief.

### Punti di forza
- Il passo delle fette ha due `try` separati: un piano guasto in `advance` non ferma le schede dei piani buoni.
- `mark_cards` distingue bene i casi: segna anche dopo un rifiuto del filtro, non con la coda spenta.
- `test_board_sync_creates_and_links_in_one_run` passa da `fakegh` vero e controlla ciò che arriva su GitHub (titoli, `sub_issues`, `blocked_by`, `complete`), non le chiamate.
- `test_board_sync_loop_stops` copre i quattro modi di fermarsi e l'errore di `advance`.
- `test_approve_single_slice_with_token_queues_nothing` confronta il messaggio intero con quello senza token.
- Le evidenze RED sono oneste: i due test già verdi sono dichiarati come guardie.

### Rilievi

**Critical:** nessuno.

**Important**

- **I1. La riga «fetta k tolta … se compare sotto l'issue #N» manda l'utente nel posto sbagliato** (`bin/tollgate_flow/l2acts.py:172-173`; il test la fissa in `tests/test_l2acts.py`, `test_reapprove_down_to_one_slice_lists_removed`).
  - Cosa: una fetta tolta con la voce `issue` ancora in coda viene creata dallo svuotatore, ma `advance` guarda solo le k da 1 a n (`slicing.py:378-397`): la sua issue non viene mai collegata a #N e non entra nel piano. Provato: dopo la creazione `advance` dà 0, i collegamenti restano quelli delle fette 1 e 2, il piano è `complete`.
  - Perché conta: l'issue non comparirà mai «sotto l'issue #N». L'utente guarda lì, non la trova, e resta un'issue aperta in più che nessuno gli ha indicato. È un testo scritto in questo task, e il test ne fissa la forma sbagliata.
  - Come correggere: cambiare il testo, per esempio «fetta k tolta: la sua sotto-issue non è ancora su GitHub; tollgate la creerà lo stesso, non collegata a #N: la trovi fra le issue aperte del repo, chiudila tu se non serve», e aggiornare l'attesa del test. Per il controller: l'alternativa di togliere la voce dalla coda è del Task 5 (`plan_slices`) e va decisa a parte.

**Minor**

- **M1. La riga del ripiego dice un titolo che può non essere quello su GitHub** (`l2acts.py:205-206`). Usa l'n di adesso, ma la voce `issue` è `keep`: dopo una nuova approvazione da 3 a 4 fette il messaggio dice «Fetta 1 di 4» e su GitHub c'è «Fetta 1 di 3». La riga si ripete a ogni approvazione per le stesse k. Nessun test la asserisce (`test_approve_message_has_no_titles_outside_fence` la produce senza guardarla). Correzione: togliere l'n dal testo («ha un titolo di ripiego, senza il titolo della spec») e aggiungere un'asserzione.
- **M2. «sotto-issue delle fette in coda: 0 (le crea tollgate su GitHub…)»** (`l2acts.py:201-204`): a una nuova approvazione che non aggiunge fette la frase è goffa, e se le voci di prima sono ancora in coda è anche imprecisa. Rifinitura: con 0 voci nuove dire «nessuna sotto-issue nuova da creare» e tenere il resto.
- **M3. Un piano guasto scrive due righe in `board-errors.log` a ogni hook, senza tetto** (`boards.py:882-885`, `:896-897`: una da `advance`, una da `pending_cards`). Il caso è raro (`meta` lo scrive solo `slicing`), ma finché dura il file cresce a ogni hook. Da unire al rilievo già rinviato alla revisione finale sul piano guasto.
- **M4. `test_approve_message_has_no_titles_outside_fence` non copre `not_mother` né il rifiuto della forma.** Li ho verificati a mano (solo numeri); due casi in più chiuderebbero il Review Focus 3 per tutti gli esiti.
- **M5. La scheda di S1 parte solo in un giro con eventi nuovi** (`_work_card` sta in `_round`): se S1 diventa nota in un hook dall'uscita rapida, il suo `Status` aspetta il primo evento dopo. Ritardo piccolo, coerente con la decisione 19; basta saperlo.

**Osservazione fuori dal task, per il controller:** nella sonda i titoli `$(rm -rf ~) secondo` e `ghp terzo` con U+202E passano il filtro ed entrano nel payload della voce `issue` (solo quello con il percorso di casa va al ripiego). Vanno nel file `--input`, quindi senza rischio d'esecuzione; se un carattere di formato nel titolo di un'issue vada tenuto è materia di `outbound` e del Task 5, non di questo commit.

### Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il task rispetta brief, carry (D5, D6, D11, D12, `board_on` → `queue_on`) e Review Focus, con test che provano il comportamento vero; resta un solo Important, una riga del messaggio che dà un'indicazione falsa ed è fissata da un test (I1), che si corregge con una riga di testo e un'attesa. I cinque Minor sono rifiniture.
