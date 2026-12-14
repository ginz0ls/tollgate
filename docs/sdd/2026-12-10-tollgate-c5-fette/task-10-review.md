# Task 10: revisione (commit `6369a56`, dopo `31b032f`)

Revisore: Fable. Codice letto dal pacchetto `review-31b032f..6369a56.diff` e, per i rischi nominati sotto, con `git show 6369a56:<file>`. Nessun test lanciato e nessuna copia temporanea creata: ogni dubbio si è chiuso leggendo il codice. I numeri di riga sono quelli dei file al commit `6369a56`.

## Aderenza

- ✅ **`gh.SubIssue` e `gh.sub_issues`** (`bin/tollgate_flow/gh.py:65-95`). Gli argomenti sono quelli del brief alla lettera, e `tests/test_gh.py` `test_sub_issues_paginated` li fissa. Un errore di `gh` o una riga senza numero intero è `GhError`. Il messaggio porta solo il numero della madre.
- ✅ **`slicegh.Recognition`, `recognize`, `children`** (`bin/tollgate_flow/slicegh.py`). I cinque stati ci sono. Con `no_line` e `not_owner` non si legge niente; negli altri casi c'è una sola lettura delle sotto-issue della madre. `GhError` risale al chiamante.
- ✅ **Confine di sicurezza.** La riga conta solo con `author_association == "OWNER"` (`slicegh.py:79`). M deve stare fra le sotto-issue della madre con autore il proprietario (`slicegh.py:51-53`, `:84`). Nei messaggi nuovi di `start` e `adopt` entrano solo numeri interi e testi fissi. Il filtro `--jq` non chiede il titolo, quindi nessun titolo di GitHub entra nel processo.
- ✅ **D16.** `_ours` confronta senza maiuscole da tutte e due le parti; il caso «maiuscole» è in `test_recognize_statuses`.
- ✅ **D7.** `start` e `adopt` chiamano `recognize` solo con `slicing.queue_on` vero (`start.py:403-405`, `adopt.py:427-430`). `queue_on` copre token, `[board] enabled`, repo non di github.com e repo segnato come di un altro account.
- ✅ **`start --spec`** (`start.py:395-443`, `:504-512`, `:587-588`). I rifiuti sono quelli della decisione 11, con i suoi testi: `not_listed`, fetta 1, dipendenza j > 1 aperta, GitHub che non risponde. Gli avvisi: `no_line`, `not_owner`, `no_children`, spec non leggibile, sotto-issue della dipendenza assente. `slice_of:` si scrive sempre con `--spec`, a madre nulla se la fetta non è riconosciuta.
- ✅ **D10.** `adopt` prende sul posto i quattro tipi d'errore (`adopt.py:455-456`) e l'esito resta `OK`. `test_adopt_off_reads_nothing` conta le letture: (2, 0) senza token e con la coda spenta, (3, 1) con la coda accesa.
- ✅ **Carry del Task 5.** `record_plan_from_github` si chiama solo senza piano locale (`adopt.py:440-442`). `record_slice_of` con la madre nota riceve sempre `n`. Il caso `slice_entries == []` è trattato in modo esplicito in `slicegh.py:101` e in `adopt.py:468`.
- ✅ **Carry del Task 2.** `claim_board` non è toccata e nessuna eccezione di `boards.claim` cambia.
- ✅ **Test dello Step 1.** Ci sono tutti e 22, con i nomi del brief. I log RED e GREEN corrispondono al report. La suite è verde: 5315 test su `python3.11` e su `python3`, `exit 0`, nessuna riga con «unclosed» o «Warning».
- ✅ **Commit.** L'oggetto comincia con `tollgate C5:` e la riga `Co-Authored-By` è quella di opus. Gli strati sono rispettati: `slicegh` importa solo `specdoc` e `gh`.
- ❌ **`adopt` con un errore di GitHub e un'approvazione d'altri** non scrive `slice_of:` a madre nulla. È il rilievo I1.
- ⚠️ **GitHub vero.** La forma della risposta di `…/sub_issues` (`state` minuscolo, `user.login`, `body`) e il comportamento di `--paginate --jq` senza sotto-issue non si verificano senza rete. `fakegh` non valuta il filtro. La stessa rotta è già usata da `ghops` e provata dalla sonda di C4; la prova dal vivo resta a C6.

## I dubbi dell'implementatore, giudicati come requisiti

1. **`deps = (1,)` con la spec non leggibile: accettato.** La decisione 2 dice che la fetta 1 è sempre una dipendenza delle altre. La decisione 4 scrive in `deps` «la fetta 1 compresa per k > 1». Con `()` la fotografia direbbe che una fetta riconosciuta non dipende da niente, ed è falso.
2. **`record_slice_of` dentro `_create`: accettato.** La decisione 11 chiede la scrittura «dopo la creazione», e il passo gira dopo che il lavoro esiste. Stare prima di `claim_board` è un vantaggio: la bacheca vede già la fetta. Un errore di SQLite diventa «registrazione incompleta: fetta», come le altre registrazioni. `_Steps.run` non prende `ValueError`, ma i valori vengono da `slice_line` e da `slice_deps`, già convalidati, quindi `_check_of` non può sollevarlo.
3. **Nessun `slice_of:` con un errore di GitHub: respinto.** Vedi I1.
4. **Doppione sulla stessa k, vince il numero più basso: accettato.** La sotto-issue creata da tollgate nasce prima di un doppione collegato a mano. Il testo di rifiuto della decisione 11 prevede già il caso («se è un doppione di una fetta già collegata, chiudila»). Resta la nota M6.
5. **Il tetto coincide: verificato.** `specdoc.MAX_SLICES` vale 100 (`specdoc.py:11`). `slice_line` accetta solo `1 ≤ k ≤ n ≤ MAX_SLICES` con al più tre cifre (`slicegh.py:20`, `:46`). La lettura del piano accetta chiavi di al più tre cifre e ≥ 1 (`slicing._slice_number`), quindi tutto ciò che `slice_line` lascia passare si rilegge. `n` è il massimo di valori già entro il tetto, e ogni k è ≤ il suo n ≤ quel massimo. Un secondo controllo in `adopt` non serve.

## Punti di forza

- `slice_line` è stretto dove serve: riga intera, cifre ASCII, limiti controllati prima di ogni uso. I test coprono `²`, gli zeri in più, gli spazi e la riga dentro una frase.
- Le letture sono contate nei test, sia in `recognize` (0 o 1 per stato) sia in `adopt` e `start`.
- `test_adopt_rebuilds_plan_of_mother` confronta il piano ricostruito campo per campo, con una fetta mai creata, una sotto-issue d'altri e un corpo con il vecchio n.
- Le dipendenze aperte vengono rifiutate tutte insieme: l'utente le vede in un solo giro.
- I messaggi di `SliceFormatError` che finiscono negli avvisi citano solo numeri (controllato in `specdoc.py:63-103`).

## Rilievi

### Critical

Nessuno.

### Important

**I1. `adopt` con un errore di GitHub e un'approvazione d'altri non scrive `slice_of:`** (`bin/tollgate_flow/adopt.py:424-456`; fissato da `tests/test_adopt.py:663-670`).

- **Cosa succede.** Se la terza lettura dell'issue, `recognize` o `children` solleva `GhError`, il ramo `except` aggiunge solo l'avviso. Con `foreign` vero il lavoro resta senza chiave.
- **Perché è un difetto.** Un'approvazione della spec di un'altra issue prova che il lavoro è partito con `--spec`. La decisione 16 dice che è la presenza di `slice_of:` a impedire che quel lavoro pianifichi altre fette. La decisione 4 dice che `mother` e `k` sono nulli «quando GitHub non ha permesso di riconoscere la fetta», e un errore di GitHub è proprio questo caso. Il brief chiede `slice_of:` a madre nulla con `spec_header` non nullo, `spec_own` falso e nessuna fetta riconosciuta.
- **Conseguenza.** Senza la chiave, una nuova `approve spec` su quel lavoro con una spec a più voci passa da `slicing.plan_slices` (`slicing.py:281-282` rende `not_mother` solo se la chiave c'è). Il lavoro diventa una madre e tollgate crea sotto-issue sotto l'issue della fetta. Con la coda spenta lo stesso lavoro prende la chiave nulla: il caso dell'errore è l'unico scoperto.
- **L'argomento «non si sa se la fetta c'è» non regge.** La chiave nulla dice esattamente «non riconosciuta». In nessuno dei due casi c'è un secondo tentativo, quindi la madre resta ignota comunque; la chiave nulla in più protegge.
- **Come correggere.** Nel ramo `except`, se `foreign` è vero e nessuna chiave è stata scritta, chiamare `record_slice_of` a madre nulla dentro un suo `try` per `sqlite3.Error`, `db.DbError` e `ValueError`, tenendo l'avviso. Nel test, la prima parte di `test_adopt_github_error_is_a_warning` deve attendersi la chiave nulla; serve anche un caso senza approvazione d'altri, dove la chiave resta assente.

### Minor

- **M1. `_slices` non prende `git.GitError` né `OSError`** (`adopt.py:434`, `:463`, `:455`). `git.text_at` solleva `GitError` se `git show` va in timeout. L'eccezione arriva a `adopt.py:88` e diventa un rifiuto a lavoro già creato, cioè quello che D10 vuole evitare. D10 elenca quattro tipi e l'implementatore li ha seguiti alla lettera, ma dice anche «come `claim_board`», che prende `Exception`. Basta aggiungere `git.GitError` e `OSError` alla tupla.
- **M2. `planned` legge `meta` con SQL diretto** (`adopt.py:440-441`). È un dettaglio interno di `slicing`, e `record_plan_from_github` rifiuta già da sé un piano esistente con `ValueError`. Il ramo non ha un test e, per un lavoro appena creato, non è raggiungibile. Si può togliere e lasciare l'avviso del `ValueError`, oppure aggiungere a `slicing` una funzione pubblica e un test.
- **M3. `Recognition("not_owner", mother, k, n)` porta numeri scritti da chi non è il proprietario** (`slicegh.py:80`). Oggi nessun chiamante li usa: `start` stampa solo `#{issue}`. `recognize` però è un'interfaccia per C6 (`interfacce.md`): conviene renderli nulli come per `no_line`, o scrivere nel docstring che con `not_owner` non sono fidati.
- **M4. `children` non chiede il marcatore `tollgate:issue`** (`slicegh.py:56-68`). `ghops.close_parent` conta le fette con il marcatore e l'autore; `interfacce.md` dice che le sotto-issue di tollgate si riconoscono da marcatore e riga. Un'issue del proprietario scritta a mano con la riga conta come fetta per le dipendenze e per il piano ricostruito, ma non per la chiusura della madre. La decisione 11 cita solo riga e autore, quindi non è un requisito mancante. Va deciso se allineare i due criteri o scriverlo in `limiti.md` (Task 12).
- **M5. Copertura di `start` con la coda spenta.** `test_start_spec_off_skips_dependency_check` (`tests/test_start.py:910`) prova solo «senza token». Mancano `[board] enabled = false` con il token e il repo non di github.com, che i Global Constraints nominano. `adopt` prova i primi due.
- **M6. Con un doppione il rifiuto dice «GitHub non la elenca»** anche quando M è elencata ma perde contro un numero più basso (`slicegh.py:66`, `:84`). Il testo della decisione 11 copre il caso con la frase sul doppione. La regola «vince il numero più basso» va scritta nella pagina d'uso o in `limiti.md` (Task 12).
- **M7. `adopt` non avvisa per `not_owner` e `not_listed`** (`adopt.py:438-454`). Il piano non lo chiede. Chi adotta una fetta con il collegamento abbandonato non riceve nessuna riga che lo dica, mentre `start --spec` rifiuta con le istruzioni. Una riga d'avviso con soli numeri costerebbe poco.
- **M8. `n` del piano ricostruito si ricava rileggendo il corpo** (`adopt.py:445`). `slice_line(sub.body)[1]` regge solo perché `children` ha già filtrato le righe valide. Se `children` rendesse anche n, il legame sarebbe esplicito.
- **M9. `SubIssue` e `Recognition` mostrano il corpo nel `repr`** (`gh.py:65-72`, `slicegh.py:23-35`). Il docstring dice che corpo e autore non si stampano. `field(repr=False)` sul corpo lo renderebbe vero anche per un log o un'asserzione futura.

## Rischi controllati fuori dal diff

| Rischio | Controllo | Esito |
|---|---|---|
| Un `GhError` porta nel messaggio il testo della risposta (corpi delle sotto-issue) | `ghcli.py`: `decode_json_values`, `run_json_lines`, `_failed` | I messaggi sono fissi o lo stderr redatto di `gh`; lo stdout non entra mai |
| `SliceFormatError` cita il testo della spec | `specdoc.py:63-103` | Solo numeri |
| `repo_slug(key)[0]` su `None` | `slicing.queue_on` | Con `queue_on` vero `repo_slug` non è nullo |
| `_Steps.run` lascia passare un'eccezione dopo la creazione del lavoro | `start.py:61-73`, `slicing._check_of` | Solo `ValueError`, non raggiungibile con valori convalidati |
| Il tetto di `slice_line` diverso da quello della lettura del piano | `specdoc.MAX_SLICES`, `slicing._slice_number`, `_decode_plan` | Coincide: 100 sta dentro le tre cifre della lettura |
| `fakegh` più gentile di GitHub sulla lista delle sotto-issue | `tests/fakegh.py:1488-1511` | 404 per una madre assente, prima pagina senza `--paginate`, filtro confrontato alla lettera; non cambia in questo commit |
| Senza `slice_of:` una nuova approvazione pianifica | `slicing.plan_slices`, `slicing.py:276-282` | Confermato: è la base di I1 |

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** Il riconoscimento da GitHub, i rifiuti di `start --spec` e il confine di sicurezza sono corretti e ben provati. Resta un caso in cui `adopt` lascia senza `slice_of:` un lavoro partito con `--spec` (errore di GitHub con un'approvazione d'altri), contro le decisioni 4 e 16; la correzione è di poche righe più un test.
