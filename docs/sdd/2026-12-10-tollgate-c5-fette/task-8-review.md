# Task 8: revisione (commit 843b378 su de158f6)

Revisore: Fable. Codice letto dal pacchetto `review-de158f6..843b378.diff` e, per i rischi nominati sotto, da una copia `git archive 843b378` in `/tmp/tollgate-rev-*` (cancellata). Nessun test lanciato: ogni dubbio si è chiuso leggendo il codice e i log esistenti. I numeri di riga sono quelli dei file al commit 843b378.

## Aderenza

- ✅ `prblock.FIELDS` prende `slice` in fondo, `DEFAULTS["slice"] = None`, `build` non fa più `list()` su `None` (`_default`, `bin/tollgate_analysis/prblock.py`). `SCHEMA_VERSION` resta 1. `prblock` non importa niente di nuovo (strati rispettati).
- ✅ `prbody.render(..., closes=None)`: prima riga `Closes #<closes>` se dato, altrimenti `Closes #<issue>`; il resto del corpo è identico (lo prova `test_render_closes_other_issue`).
- ✅ Ordine di `_open`: `slicing.advance` per `work["repo_key"]`, poi `slicing.pr_target` (`openpr.py:267-279`), chiamati a `openpr.py:210`, prima di `if problems:`.
- ✅ `pending`: rifiuto con il messaggio della decisione 7, confrontato parola per parola (`openpr.py:211-214`).
- ✅ `fallback`: `Closes` dell'issue del lavoro e avviso «sotto-issue della fetta 1 non disponibile: la PR chiude l'issue #N» (`openpr.py:281-283`), anche nella sezione «Avvisi» del corpo.
- ✅ Errore di `advance`: avviso «fette non aggiornate: …», non rifiuto (`openpr.py:274-277`).
- ✅ `ready` per la fetta 1: `prereq.gate_status` su `origin/<predefinito>`, lo stesso riferimento di `start`, e l'avviso di `start` se la versione è diversa (`openpr.py:284-291`). Il `fetch` di `open-pr` è già avvenuto, quindi il riferimento è fresco.
- ✅ `facts` scrive `slice` solo con `ready`, altrimenti `None` (`openpr.py:527-528`).
- ✅ Carry, Task 5: `closes=target.issue` solo con `ready`; con `fallback` illeggibile (`issue` `None`) la riga usa l'issue del lavoro.
- ✅ Carry D7: la coda spenta la decide `pr_target` con `slicing.queue_on`; `open-pr` non duplica la condizione.
- ✅ Carry D13: i merge del test end-to-end usano `merge_pr_closing` di `tests/helpers.py`.
- ✅ Carry Task 3: la madre dei test sta in `open_issues` di `fakegh` (`SliceCase.slice_lab`).
- ✅ Test end-to-end chiesto nel lancio: `SliceOpenPrMergeTest` (`tests/test_sync.py:691`). Parte dalla PR vera di `open-pr`, controlla riga `Closes #S1` e `slice`, unisce con `merge_pr_closing`, passa da `sync` e `board sync`, e la madre finisce `closed`/`completed` con le voci `parent_close` `incomplete` poi `closed`. `GIT_ALLOW_PROTOCOL=file` è nel `setUp`.
- ✅ I 14 test dell'elenco del brief ci sono tutti, con i nomi chiesti. Due in più, pertinenti alla decisione 7.
- ✅ Sicurezza del task: `slice` contiene solo interi che vengono dal piano validato; nessun titolo di fetta nel corpo (lo asserisce `test_open_pr_slice_one_closes_sub_issue`); gli avvisi nuovi portano solo numeri e il testo di `DbError` (il nome della chiave di `meta`), e nel corpo passano dal recinto di `prbody._section`.
- ✅ Evidenze: `task-8-red.log` (38 test, 8 fallimenti e 11 errori per i motivi attesi), `task-8-red-mutation.log` (3 fallimenti con `closes` e `slice` azzerati), `task-8-green.log` (242 test, OK), `suite-task-8.log` (5270 test su 3.11 e 3.13, `exit 0`, nessun «unclosed» né `ResourceWarning`).
- ⚠️ Non verificabile dal diff: che il gate vecchio tolleri davvero il campo `slice` (decisione 13) e che il gate nuovo accetti `Closes #S1`. È materia del Task 9.

### Scostamenti dichiarati, giudicati

- `facts(..., target=_AUTO)`: accettato. Serve perché blocco e riga `Closes` vengano dallo stesso calcolo, fatto dopo `advance`. `finish check` non lo passa e ricalcola senza `advance`, come vuole il brief.
- `github_row` spostata in `tests/test_openpr.py`: accettato, corpo identico.

### Rischi controllati fuori dal diff

| Rischio | Controllo | Esito |
|---|---|---|
| `pr_target` o `advance` sollevano un'eccezione che `open-pr` non prende | `slicing.pr_target`, `ghqueue.peek`, `boardtoken.status`, `open_pr` | `peek` e `status` non sollevano. Un `DbError` residuo (per esempio dall'elenco dei repo di altri account) lo prende `open_pr` e diventa un rifiuto leggibile. |
| `gate_status` solleva `GitError` fuori da un `try` | `git.show`, `git.exists_at`, `_check_ref` | Solleva solo per un riferimento che comincia con `-`; `origin/…` non può. |
| Un altro lettore locale della riga `Closes` si rompe con `#S1` | `grep` di `prref` e `Closes` in `bin/` | La leggono solo il gate (Task 9) e `prref`. `closing.py` usa il ramo. Nessun lettore locale. |
| `SliceOpenPrMergeTest.setUp` salta un `setUp` della base | `OpenCase` in `tests/test_openpr.py` | `OpenCase` non ha `setUp`. |
| Importare `SliceCase` in `test_sync` fa girare due volte dei test | classi di `tests/test_openpr.py` | `SliceCase` e `OpenCase` non hanno metodi `test_`. |
| `fakegh` più gentile di GitHub sulla chiusura con `Closes` | `merge_pr_closing` (carry D13) | Chiude solo l'issue della prima riga `Closes` e solo se la base è il ramo predefinito. La madre la chiude `parent_close`, non il merge: lo prova il motivo `closed` dell'ultima voce. |

## I tre dubbi dell'implementatore

1. **Avviso di ripiego con `slice_of:` illeggibile su una fetta k > 1.** La riga `Closes` e il blocco sono giusti. Il testo dell'avviso è impreciso: vedi il rilievo M1. Non blocca il task.
2. **`advance` gira anche se la PR è poi rifiutata.** È conforme. La decisione 6 lo vuole «in `open-pr` prima di decidere la riga `Closes`», e il secondo caso di `test_open_pr_refuses_while_s1_pending` ne ha bisogno: è l'`advance` di un `open-pr` rifiutato a mettere in coda il collegamento. Scrive le stesse voci idempotenti di un hook. Nessun rilievo.
3. **File `VERSION` assente sul predefinito: avviso, non rifiuto.** È conforme. Il brief chiede solo il confronto di versione e l'avviso di `start`. Un gate mancante non riguarda le fette, e rifiutare qui cambierebbe l'esito di `open-pr` fuori dal task. «sconosciuta» è più chiaro del `None` che stamperebbe `start`. Nessun rilievo.

## Il test end-to-end in `tests/test_sync.py`

Scelta giusta. Il test arriva a `sync` e `board sync` e sta accanto a `SliceMergeTest`, di cui è il completamento. `test_sync` importava già da `test_openpr`; il verso opposto sarebbe circolare. Riusa `SliceCase` senza duplicare la preparazione.

## Punti di forza

- Blocco e riga `Closes` vengono da un solo `SliceTarget`: non possono divergere.
- `_default` chiude anche un difetto latente: gli elenchi di `DEFAULTS` non si condividono fra due blocchi, e il test lo prova.
- Il test del `pending` copre entrambe le voci (l'`issue` e la `sub_issue`) e prova che l'`advance` gira dentro `open-pr`.
- Il test end-to-end unisce la fetta 2 per prima: è il merge della PR vera a chiudere la madre, e la madre resta aperta nel mezzo.
- Il RED di mutazione ripetuto dopo la riscrittura del test di `finish check` è onesto e documentato.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

- **M1. `bin/tollgate_flow/openpr.py:281-283`: l'avviso di ripiego parla della fetta 1 anche quando il lavoro non è la madre.** Con `slice_of:` illeggibile `pr_target` dà `fallback` con i `None`, e l'avviso dice «sotto-issue della fetta 1 non disponibile». In quel caso `advance` non rilegge la chiave (guarda solo i lavori chiusi), quindi non esce nemmeno l'avviso «fette non aggiornate» che nomina la chiave guasta. L'esito è giusto, il messaggio no. Correzione senza toccare `pr_target`: con `target.k is None` un testo a parte, per esempio «dati delle fette illeggibili: la PR chiude l'issue #N». Caso raro (`meta` corrotto): si può fare qui o lasciare al Task 12 con una riga in `limiti.md`.
- **M2. `tests/test_openpr.py:1067` e `:1041`: «l'avviso del gate solo per la fetta 1 pronta» non è provato.** Il docstring di `test_open_pr_later_slice_names_its_mother` lo dichiara, ma il test non lo asserisce, e nel laboratorio il gate è alla versione del plugin: togliendo `and target.k == 1` da `openpr.py:284` nessun test fallisce. Lo stesso vale per `assert_fallback`, che controlla l'assenza di `init --update` con un gate già aggiornato. Correzione: nel test della fetta k > 1 e in un caso di ripiego mettere il `VERSION` vecchio su `origin/main`, come fa `test_open_pr_warns_old_gate_for_slice_pr`, e asserire che l'avviso manca.
- **M3. `bin/tollgate_flow/openpr.py:276`: `advance` è protetto da `SIDE_EFFECT_ERRORS`, gli altri due chiamanti da `Exception`** (`board_cli._advance`, `boards._slices`). Un `ValueError` di `ghqueue.submit` (errore del produttore) in `open-pr` sarebbe una traccia invece di un avviso. È la convenzione del modulo e i guasti previsti (`DbError`, `sqlite3.Error`) sono coperti: da allineare solo se si vuole la stessa tolleranza ovunque.
- **M4. Processo, non codice.** Il report dichiara un `git stash list`. Le cautele dicono «mai `git stash`»; il comando è di sola lettura e non ha avuto effetti, ma la regola non fa eccezioni: da non ripetere.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutti i requisiti del brief, le decisioni del controller e il test end-to-end chiesto nel lancio sono implementati e provati; i tre dubbi sono conformi o di sola forma. Restano quattro rilievi Minor, nessuno che renda il task inaffidabile.
