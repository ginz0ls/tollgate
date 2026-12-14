# Task 5: il produttore delle fette — revisione

Commit `94f31f9` su `cbe2bd0`, ramo `c5-fette`. File: `bin/tollgate_core/slicing.py` (nuovo), `tests/test_slicing.py` (nuovo), `tests/test_outbound_canaries.py`.

Controlli fuori dal diff, uno per rischio:
- `ghqueue.submit`, `peek`, `result`, `foreign`, `item_key` (`ghqueue.py:113-230`, `:419-468`): per verificare che `queue_on` sia la condizione di `submit` e che la chiave del collegamento calcolata da `pr_target` sia quella di `submit`.
- `db.tx` (`db.py:233-246`): per capire cosa succede all'atomicità quando il chiamante ha già una transazione aperta.
- `boards.board_on` (`boards.py:520-523`): per il dubbio 4.
- `outbound.normalize`, `_length_ok`, `KINDS` (`outbound.py:77-79`, `:151-157`, `:294-308`): per il taglio del titolo a 256.
- `specdoc.slice_entries` e `slice_deps`: per la forma delle voci in ingresso.

Sonde mirate su una copia `git archive 94f31f9` in `/tmp/tollgate-rev-…` (cancellata), con `python3 -B`, dieci casi che nessun test esistente copre. Gli esiti sono citati nei rilievi come P1…P9. La suite non è stata rilanciata.

## Aderenza

- ✅ `PLAN_PREFIX`, `OF_PREFIX`, schema della decisione 4 con tutte le chiavi (`slicing.py:25-32`, `:134-143`); chiavi di `deps` e `issues` come testo in `meta` (carry).
- ✅ `PlanResult` e `plan_slices`: ordine `off` → `off` con meno di due voci e nessun piano → `not_mother` (`:253-259`, decisione 16); una transazione sola (`:278-301`, decisione 21); titolo `<titolo> (fetta k/n)` tagliato a 256, corpo fisso, `slot` `fetta k`, `issue` = N, `work` = madre (decisione 5 e tabella delle scritture); ripiego e `fallback`; unione con il piano scritto, `removed`, n = `max(1, len(entries))` (decisione 14).
- ✅ D15: `off` sul repo `foreign`, caso in `test_plan_off_without_token` (`test_slicing.py:167-170`).
- ✅ D7: `queue_on(conn, state, cfg, repo_key)` (`:68-72`), firma con `conn` dichiarata nel report, usata da `plan_slices`, `advance`, `pr_target`; `test_queue_on_matches_submit` la lega a `submit` (`off`, `skipped` senza problemi, `queued`).
- ✅ `advance` (`:325-373`): solo piani non `complete`, `issues`, `failed`, `linked`, `blocked`, `complete`; catena `blocked_by` senza la fetta 1 (decisione 6); con la coda spenta 0 e niente segnato; `meta` riscritta solo se cambia; nessun passo di chiusura (Task 7).
- ✅ `SliceTarget` e `pr_target` (`:376-414`): lo spento e il `foreign` vincono sulle voci `pending`; `pending` solo con la voce `issue` della fetta 1 o la `sub_issue` (N, S1) `pending`; `fallback` negli altri casi; «S1 pronta» compreso il piano ricostruito; `None` fuori dalle fette e con madre nulla.
- ✅ `pending_cards` con D11 (`:417-437`), `mark_cards`, `record_slice_of`, `record_plan_from_github` (decisione 18, campo per campo), `first_issue`, `slice_info` (decisione 15).
- ✅ Sicurezza: il titolo sta solo nel campo `title` del payload; corpo, `slot`, `meta`, eventi e messaggi d'errore portano solo testo fisso, numeri e nomi di chiave. `test_slicing_canaries` ha il controllo positivo e la mutazione riportata (8 errori) lo conferma. Nessun import di `ghops`, `ghcli`, `boards` (test AST).
- ✅ `COVERED_PRODUCERS` prende `tollgate_core/slicing.py`.
- ✅ Tutti i test nominati dal brief ci sono. I «cinque `fallback`» di `test_pr_target_states` sono distribuiti su quattro test (`:421-456`), tutti presenti.
- ✅ Evidenze: `suite-task-5.log` ha 5219 test verdi sui due interpreti, `exit 0`, nessun avviso né «unclosed»; i log rosso, verde e della mutazione corrispondono al report.
- ✅ Commit: oggetto `tollgate C5:`, riga `Co-Authored-By` (opus), tre file, nessun `__pycache__`.
- ❌ «Chi legge soltanto non solleva mai» e «chi scrive dà `DbError` con il nome della chiave» (decisione 4, brief): non vale per una classe di valori illeggibili. Vedi Important 1.
- ⚠️ Non verificabile da questo diff: che `boards.refresh`, `open-pr` e `approve spec` catturino gli errori di `advance`, `pending_cards` e `plan_slices` (Task 6 e 8). Vedi «Da portare avanti».

### I quattro dubbi dell'implementatore, giudicati come requisiti

1. **`SliceTarget.issue` = issue della riga `Closes`** (S1 solo con la fetta 1 `ready`, N per `pending` e `fallback`). **Conforme.** Il brief vuole i `None` solo per un piano illeggibile; in `fallback` con la fetta 1 in `failed` S1 non esiste, quindi l'unico valore non nullo possibile è N. La decisione 7 dice che in quei casi la PR scrive `Closes #N`: il campo coincide. Attenzione per il Task 8: con `state` diverso da `ready` vale `issue == parent`, quindi il campo `slice` del blocco JSON va scritto solo con `ready`, mai copiando il bersaglio così com'è.
2. **`pr_target` sempre `ready` per un lavoro fetta con la madre nota, anche con la coda spenta.** **Conforme.** Il brief lo dice alla lettera («per k > 1 sempre `ready` se `slice_of:` conosce la madre»). «Lo spento vale subito» della decisione 7 riguarda la riga `Closes` della fetta 1, che passa da S1 a N. Per k > 1 la riga è `Closes #Sk` in ogni caso, cioè l'issue del lavoro, come il nucleo: lo spento non ha niente da cambiare. Resta il campo `slice` nel blocco, che il gate guarda solo quando l'issue chiusa è diversa da quella del ramo (decisione 10), quindi è innocuo. Il test lo fissa (`test_slicing.py:461`).
3. **`plan_slices` non rimanda a `submit` le fette già note** (`:281`). **Conforme, e meglio della lettura letterale.** Sulla coda l'effetto è lo stesso di una `submit` `keep` (`kept`, niente cambia, in qualunque stato della voce). In più evita tre difetti che la `submit` ripetuta avrebbe: un titolo cambiato nella spec e ora rifiutato registrerebbe un `sync` rifiutato a ogni approvazione (contro la decisione 5); la k entrerebbe in `fallback` anche se su GitHub ha il titolo vero; su una madre ricostruita da `adopt` (nessuna voce, numeri da GitHub) si metterebbero in coda doppioni delle fette note (contro la decisione 14). La condizione di spento resta coperta da `queue_on` in testa. `test_title_fallback_when_rejected` e `test_record_plan_from_github` lo fissano.
4. **`queue_on` ripete `boards.board_on`.** È un rischio vero ma piccolo: vedi Important 2.

## Punti di forza

- Il confine del testo non fidato è stretto e provato: una sola funzione costruisce il payload (`_issue_payload`), il corpo si controlla con una regex a tutto campo, e la mutazione dimostra che il test scatta.
- La separazione fra chi scrive (`_load_plan`, errore con il nome della chiave) e chi legge (`_read_plan`, `_read_of`) è netta e ha un test per ogni funzione.
- `advance` scrive `meta` solo se il piano codificato cambia, e i due test con `set_trace_callback` lo provano sulle istruzioni SQL vere, con il controllo positivo.
- `_plans` unisce `work_items` e `meta`: un piano guasto di un altro repo non ferma questo (`test_advance_only_plans_of_the_repo`).
- La scelta di saltare le fette note in `plan_slices` (dubbio 3) chiude tre casi che il piano non aveva visto.
- Il report dichiara gli scostamenti uno per uno, compreso il caso senza test.

## Rilievi

### Critical

Nessuno.

### Important

**1. Un valore illeggibile con cifre non ASCII, o lunghissime, fa sollevare `ValueError` anche a chi legge soltanto** — `slicing.py:92-95`, `:121-125`, `:168-171`, `:196-199`.
`_int_map` e il ciclo di `blocked` convalidano con `str.isdigit()` e poi chiamano `int()`. `isdigit()` è vero anche per cifre che `int()` rifiuta (per esempio l'esponente `²`), e per una stringa di più di 4300 cifre, che `int()` rifiuta da Python 3.11. In quei casi esce un `ValueError` e non un `DbError`. `_read_plan` e `_read_of` catturano solo `DbError`.
Sonda P1: con `issues` = `{"²": 5}` sollevano `ValueError` `pr_target`, `slice_info`, `first_issue` e `advance`. Sonda P1b: lo stesso con una coppia di `blocked` da 5000 cifre.
Perché conta: la decisione 4 e il brief promettono che `pr_target` dà `fallback` e `slice_info` dà `None` con `meta` illeggibile, per non rompere `open-pr`, la fotografia e il giro delle schede; e che chi scrive dà un `DbError` con il nome della chiave, non un traceback. Il caso è raro (serve un valore scritto a mano o da una versione futura), ma la promessa esiste proprio per i casi rari.
Come correggere: convalidare le chiavi con una forma stretta (`k.isascii() and k.isdecimal() and len(k) <= 3`, come fa `specdoc.py:92` per i numeri delle voci) in `_int_map` e nelle coppie di `blocked`; in più, per sicurezza, catturare `(DbError, ValueError)` in `_read_plan` e `_read_of`. Un caso in più in `test_bad_meta_is_db_error_for_writers` e in `test_pr_target_fallback_on_unreadable_meta`.

**2. `queue_on` è la copia letterale di `boards.board_on` (imposto dal piano, D7)** — `slicing.py:68-72` e `boards.py:520-523`.
Le due funzioni hanno le stesse quattro condizioni, parola per parola, e nessun test le lega fra loro. Il rischio è che una cambi senza l'altra: `advance` gira in `boards.refresh` dopo `board_on`, mentre `plan_slices`, `pr_target`, e dal Task 10 `start` e `adopt`, decidono con `queue_on`. Se un domani `board_on` prende una condizione in più, le fette continuano a pianificare e a leggere GitHub dove le bacheche sono spente, o il contrario.
La funzione in `slicing` serve davvero: `start` e `adopt` non possono importare `ghqueue`, e `slicing` non può importare `boards`. Quindi la direzione giusta è una sola: `boards.board_on` chiama `slicing.queue_on`. È una riga, e `boards` può importare `slicing` (lo prevedono i vincoli degli strati; nessun ciclo: `slicing` importa solo `boardtoken`, `ghqueue`, `db`, `outbound`, `specdoc`).
Come correggere, a scelta del controller:
- adesso, senza toccare `boards.py`: un test in `tests/test_slicing.py` che confronta `boards.board_on` e `slicing.queue_on` sugli stessi casi di `test_queue_on_matches_submit` più il repo `foreign`, come si è già fatto per legare `queue_on` a `submit`;
- oppure nel Task 6, che tocca già `boards.refresh` e importa `slicing`: `board_on` diventa `return slicing.queue_on(conn, state, cfg, repo_key)`. In questo caso va scritto in `carry.md`.
La prima strada basta a chiudere il rilievo in questo task; la seconda toglie la copia.

### Minor

**3. Un piano illeggibile ferma tutti gli altri piani dello stesso repo** — `slicing.py:334-335`, `:422-423`.
`advance` e `pending_cards` decodificano i piani in ordine di lavoro e si fermano al primo guasto. Sonda P8: con il piano del lavoro più vecchio guasto, quello del lavoro successivo non viene mai collegato, a ogni chiamata. È coerente con «chi scrive dà `DbError`», ma l'effetto va oltre il piano guasto. Miglioria: continuare con gli altri piani e sollevare alla fine.

**4. «Annulla tutto» vale solo se la transazione la apre `plan_slices`** — `slicing.py:250-251`, `:277-303`.
`db.tx` si unisce a una transazione già aperta senza punto di ripristino. Sonda P2: con il chiamante dentro un `db.tx`, la terza `submit` che solleva lascia due voci in coda se il chiamante cattura l'errore. Sonda P3: nello stesso caso una `submit` che dà `off` a metà ciclo lascia una voce e nessun piano, mentre la funzione risponde `off`. Il secondo caso richiede il token tolto fra due `submit` della stessa chiamata, quindi è teorico. Miglioria: dirlo nel docstring («il chiamante non deve avere una transazione aperta, oppure deve annullarla lui»), o rifiutare con `conn.in_transaction`.

**5. Ripiego rifiutato: nessun test, e `PlanResult.fallback` elenca fette che non hanno nessuna voce** — `slicing.py:289-298`, `:304`.
Lo dichiara il report (scostamento 7). Sonda P4: con il ripiego rifiutato il risultato è `queued` con 0 voci e `fallback` = (1, 2), ma in coda non c'è niente; le k sono in `failed`. Il Task 6 rischia di scrivere «titolo di ripiego» per fette che non esistono. Miglioria: togliere da `PlanResult.fallback` le k in `failed`, e un test.

**6. `record_slice_of` accetta la madre nota con `n` nullo** — `slicing.py:202-211`, `:390`.
Sonda P9: `pr_target` dà `SliceTarget(7, 3, 2, None, "ready")`, contro «i `None` solo per un piano illeggibile». La decisione 11 riconosce la fetta dalla riga `fetta k/n`, quindi con la madre nota `n` c'è sempre. Miglioria: `_check_of` chiede `n` quando la madre è nota.

**7. `advance` prende il lucchetto di scrittura per ogni piano non `complete`, anche senza niente da fare** — `slicing.py:348`.
Lo segnala il report. Un piano con una k in `failed` non diventa mai `complete`, quindi il `BEGIN IMMEDIATE` si ripete a ogni hook senza limite di tempo. Non scrive niente e costa poco, ma con più sessioni aperte aggiunge attese sul lucchetto. Si può accettare e scrivere in `limiti.md`, oppure aprire la transazione solo quando c'è una voce da mettere o un piano da riscrivere.

**8. `record_plan_from_github` sovrascrive un piano già presente** — `slicing.py:480`.
Perde `fallback`, `close_sent` e `cards` del piano locale. Il Task 10 deve chiamarla solo quando il piano non c'è; in alternativa la funzione lo rifiuta.

## Da portare avanti (per il controller, non rilievi di questo task)

- **Task 6:** `boards.refresh` deve catturare gli errori di `advance` e di `pending_cards` (un `DbError` per un piano guasto non deve rompere l'hook); `approve spec` chiama `plan_slices` fuori da ogni transazione aperta (rilievo 4).
- **Task 6 o adesso:** `board_on` che chiama `queue_on` (rilievo 2).
- **Task 8:** il campo `slice` del blocco solo con `state` `ready`; con `fallback` illeggibile `issue` è `None` e la riga `Closes` usa l'issue del lavoro.
- **Task 10:** `record_plan_from_github` solo senza piano locale (rilievo 8); `record_slice_of` con `n` quando la madre è nota (rilievo 6).

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il modulo rispetta il brief, le decisioni 4-8, 14-16, 18, 19, 21 e D7, D11, D15, con test solidi e il confine dei titoli provato; i tre dubbi sul comportamento (1, 2, 3) sono conformi. Restano due correzioni piccole: la promessa «chi legge non solleva mai» non regge per le chiavi con cifre non ASCII o lunghissime (due righe e due casi di test), e la copia di `board_on` va almeno legata con un test.

Conteggio: 0 Critical, 2 Important (uno «imposto dal piano»), 6 Minor.
