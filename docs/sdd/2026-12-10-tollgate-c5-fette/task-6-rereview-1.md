# Task 6: ri-revisione del giro 1 di correzione (commit `af4bfbc`, pacchetto `review-ac7b08c..af4bfbc.diff`)

Ri-revisore: Fable. Sola lettura. La suite non è stata rilanciata. Un solo controllo fuori dal diff, per un dubbio preciso (il test dei titoli arriva davvero ai rami `not_mother` e al rifiuto della forma?), su una copia `git archive af4bfbc` resa repo in `/tmp/tollgate-rev-…` con `GIT_CONFIG_GLOBAL=/dev/null` e `python3 -B`, cancellata alla fine:

- `tests.test_l2acts.ApproveSpecSlicesTest`: `Ran 10 tests`, `OK`.
- Una copia del test dei titoli con la stampa dei messaggi (solo nella cartella temporanea) ha mostrato i sei messaggi prodotti: vedi M4 e le osservazioni fuori ambito.

Il report nomina i test che coprono ogni modifica e ne mostra l'uscita (RED `failures=4` in `task-6-fix1-red.log`, GREEN 235 test sui due interpreti in `task-6-fix1-green.log`). Le affermazioni del report corrispondono al diff: cambiano solo `bin/tollgate_flow/l2acts.py` e `tests/test_l2acts.py`; `slicing.py` non è toccato; M3 e M5 non sono toccati.

### Verdetti sui rilievi

**I1. La riga della fetta tolta senza numero mandava l'utente «sotto l'issue #N», dove l'issue non comparirà mai.** INDIRIZZATO.
- `bin/tollgate_flow/l2acts.py:168-170`: il testo è, alla lettera, quello deciso dal controller: «fetta k tolta: la sua sotto-issue non è ancora su GitHub; tollgate la creerà lo stesso, non collegata a #N: la trovi fra le issue aperte del repo e la chiudi tu se non serve».
- La voce non si toglie dalla coda e `slicing.py` resta com'è (il diff non lo tocca).
- L'attesa è aggiornata in `tests/test_l2acts.py:541-542` (`test_reapprove_down_to_one_slice_lists_removed`), con il testo intero. Il RED mostra il test rosso sul testo vecchio.
- Nel repo non resta nessuna copia del testo vecchio («se compare sotto l'issue»).

**M1. La riga del ripiego diceva un titolo con l'n di adesso, che su GitHub può non esserci, e nessun test la guardava.** INDIRIZZATO.
- `bin/tollgate_flow/l2acts.py:202-203`: «fetta k: titolo di ripiego, senza il titolo della spec», senza n, con un commento di una riga che dice il perché.
- Asserzione in `tests/test_l2acts.py:600`, nel caso «in coda», sulla parte fuori dal recinto. Nella sonda la riga esce davvero per la fetta 1 (il titolo con il percorso di casa).

**M2. «sotto-issue delle fette in coda: 0» a una nuova approvazione che non aggiunge fette.** INDIRIZZATO.
- `bin/tollgate_flow/l2acts.py:196-198`: con `result.queued` a 0 la riga comincia con «nessuna sotto-issue nuova da creare»; il resto resta uguale, come chiesto.
- Test nuovo `test_reapprove_without_new_slices_says_nothing_new` (`tests/test_l2acts.py:523-533`, da 3 a 3 fette): la frase nuova, niente «in coda», niente «tolta», il comando nel recinto, tre voci in coda. Aggiornata anche l'attesa del passo da 4 a 2 fette (`:518-519`).

**M4. Il test dei titoli non copriva `not_mother` né il rifiuto della forma.** INDIRIZZATO.
- `tests/test_l2acts.py:578-606`: due casi in più (`fetta, madre nulla` e `fetta, madre nota`, con `slicing.record_slice_of`) e il sotto-test `forma rifiutata` (`(dopo 3)` sulla fetta 2).
- Verificato con la sonda che i rami sono quelli giusti, perché il test non lo asserisce: madre nulla dà «questo lavoro è partito come fetta: tollgate non crea sotto-issue» più la proposta, con titoli e percorso solo nel recinto; madre nota dà «questo lavoro è la fetta 2 di #5…» senza recinto; il rifiuto dà «fetta 2: una dipendenza non è fra 1 e 1: correggi `## Fette previste` e rilancia … audit prepare», senza titoli né percorso della spec.

### Danni nuovi nel diff della correzione

Nessun Critical, nessun Important.

- **Minor. «nessuna sotto-issue nuova da creare» esce per ogni `queued == 0`, non solo per «nessuna fetta nuova»** (`bin/tollgate_flow/l2acts.py:196-197`). `plan_slices` dà `queued` 0 anche quando le fette nuove ci sono ma nessuna voce è entrata: il ripiego rifiutato anche lui (la fetta va in `failed`, `slicing.py:319-321`). In quel caso, raro, la frase dice il contrario del vero; prima diceva «in coda: 0», che era goffo ma esatto. Il messaggio non ha modo di distinguere i due casi perché `PlanResult` non porta `failed`: è materia di una rifinitura, non di questo giro.
- **Minor. I due casi `not_mother` del test non asseriscono il testo del ramo** (`tests/test_l2acts.py:578-597`): se un domani l'esito non fosse più `not_mother` il test resterebbe verde (controlla solo l'assenza dei titoli fuori dal recinto). Oggi i rami sono quelli giusti (sonda), e i testi sono già fissati da `test_approve_on_spec_started_work_plans_nothing`.

### Osservazioni fuori ambito

- **Il caso «spento» di `test_approve_message_has_no_titles_outside_fence` non è spento** (`tests/test_l2acts.py:578`, `:584`; già così in `ac7b08c`, non introdotto dalla correzione). `ready(token=False)` non mette il token ma non toglie quello messo dal sotto-test precedente: nella sonda il caso «spento» produce il messaggio «sotto-issue delle fette in coda: 3», identico a «in coda». L'esito `off` quindi non è provato da questo test. La copertura del Review Focus 3 regge lo stesso, perché il testo di `off` è la sola proposta (`_issue_proposal`), la stessa che esce nei casi «errore del produttore» e «fetta, madre nulla», dove titoli e percorso stanno nel recinto. Minor, da sistemare quando si ritocca il test (un test a parte senza token, o il caso «spento» per primo).
- La correzione non è passata dalla suite completa: il report mostra solo i cinque moduli mirati sui due interpreti. Le cautele dicono «prima di ogni commit `tests/run`»; decide il controller se la suite di fine task copre anche questo commit. Nel repo non c'è nessun altro file che citi i testi cambiati (cercato nella copia), quindi il rischio è basso.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
