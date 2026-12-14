# Revisione finale del ramo `c5-fette` (4b42870..ec12c52)

Revisore: Fable, sola lettura. Letti: il diff dell'intero ramo (tutto il codice di `bin/`, `tests/fakegh.py`, `tests/helpers.py`, le pagine d'uso, le skill, l'agente, le parti aggiunte di spec, progetto e piano principale), le 21 decisioni, le ruling del ledger, `carry.md`, i rilievi important delle revisioni dei task. Prove solo su una copia `git archive HEAD` in `/tmp/tollgate-finale-*`, con `HOME` e `TOLLGATE_STATE` temporanei e `fakegh`; copia cancellata alla fine. Il worktree è intatto (HEAD ec12c52, `git status` vuoto).

## 1. Verdetto

**Pronto per il merge dopo l'ondata di correzioni dei minori.** Nessun rilievo blocca.

Rilievi nuovi miei: **0 critical, 0 important, 5 minor**.

Che cosa ho cercato apposta e non ho trovato:

- un titolo di fetta fuori dal campo `title` del payload o fuori dal recinto: i messaggi di `approve spec`, `start`, `adopt`, `slicegh`, `specdoc.SliceFormatError` portano solo numeri; nessun lettore stampa il payload della coda;
- un dato «non va mai» in una voce: `sub_issue`, `blocked_by`, `parent_close` hanno solo numeri, il corpo dell'issue è testo fisso;
- una scrittura prima del suo numero: `sub_issue`, `blocked_by`, schede e `parent_close` entrano in coda solo con il numero noto;
- la madre chiusa presto nel flusso normale: `close_parent` chiede la figlia chiusa, almeno n fette con marcatore e autore, tutte chiuse (i casi limite sono in F2 e nei limiti già scritti);
- la PR della fetta 1 rossa a torto o verde a torto: `slice_child`, `slice_ok` e la famiglia `issue` coincidono; le deroghe restano dell'issue del ramo; una fetta k > 1 non fa leggere la madre;
- un test che arriva alla rete o ai file veri: i tre banchi che mettono `origin` su github.com hanno `GIT_ALLOW_PROTOCOL=file`; nessun `os.chdir`, nessun processo staccato nuovo, nessuna asserzione che stampa l'ambiente;
- nomi, login, host, id o forme di token nelle righe aggiunte: zero (confronto senza stampa);
- file approvati toccati, migrazioni, permessi del workflow del gate: niente; i 19 commit cominciano con `tollgate C5:` e hanno il trailer.

Test mirati lanciati sulla copia, verdi con `python3.11` e `python3` (353 test, `PYTHONWARNINGS=error::ResourceWarning`): `test_slicing`, `test_slicegh`, `test_specdoc`, `test_prblock`, `test_prbody`, `test_gate_evaluate`, `test_gate_github`, `test_fakegh`.

## 2. Rilievi

### F1 — minor — il piano si riscrive da una lettura fatta fuori dal lucchetto

- **Dove:** `bin/tollgate_core/slicing.py:362-404` (`advance`: `_plans` legge, poi per ogni piano `with tx(conn)` e `_put` del piano calcolato dalla riga letta prima), `:437-453` (`_close_parent`, dalla riga di `_closed_slices`), `:504-522` (`pending_cards`). `mark_cards` (`:528-535`) e `record_slice_of` (`:546-550`) rileggono invece dentro `tx`.
- **Cosa:** il valore di `meta` si legge prima di `BEGIN IMMEDIATE` e si riscrive intero dopo. Se tra la lettura e il lucchetto un'altra connessione cambia la stessa chiave (una riapprovazione con `plan_slices`, un `mark_cards`), la scrittura la cancella.
- **Provato** sulla copia, con `_plans` che rende le righe lette prima della riapprovazione: piano a 2 fette con S1 e S2 appena create, riapprovazione a 4 fette («sotto-issue in coda: 2») mentre l'`advance` di un altro hook ha già letto. Dopo: `n` torna 2 e `complete` è vero; le issue delle fette 3 e 4 si creano ma non si collegano mai, e la madre si chiuderebbe con le sole S1 e S2.
- **Perché solo minor:** `advance` scrive solo se qualcosa cambia, quindi serve un hook di un'altra sessione dello stesso repo con un numero appena arrivato proprio mentre la riapprovazione tiene il lucchetto. Raro; ma l'esito è silenzioso e la correzione è di due righe.
- **Correzione:** dentro `with tx(conn)` rileggere la chiave (`_load_plan(conn, work)`; per `slice_of:` `_raw` più `_decode_of`) e calcolare su quella; in `pending_cards` segnare le `owned` con `mark_cards`. Test che deve prima fallire: `test_advance_does_not_overwrite_concurrent_reapproval` (dopo l'`advance` con le righe vecchie il piano ha `n` = 4 e, create le 4 issue, quattro voci `sub_issue`).

### F2 — minor — `start --spec` registra l'n della riga della fetta, `adopt` il massimo

- **Dove:** `bin/tollgate_flow/start.py:443` e `adopt.py:446` (`n=rec.n`), `slicegh.py:79-87` (`n` dalla riga di M); per il piano della madre `adopt.py:450-455` usa invece il massimo delle righe (decisione 18).
- **Cosa:** dopo una riapprovazione da 3 a 5 fette le sotto-issue vecchie tengono la riga `k/3`. Una fetta vecchia avviata con `--spec` scrive `slice_of.n` = 3, e al suo merge `parent_close` parte con `n` = 3. Provato sulla copia: con una sorella `4/5` elencata, `slice_of` della fetta 3 ha `n` = 3.
- **Perché:** se le fette 4 e 5 non sono ancora su GitHub (voci in coda, o creazione fallita) e le prime tre sono chiuse, `close_parent` trova 3 fette, tutte chiuse, almeno 3: chiude la madre. `limiti.md:133` dice il contrario per questo caso («una fetta dalla 2 in poi non è mai stata creata: la madre resta aperta»). Con le fette 4 e 5 già create e aperte non succede niente (non sono tutte chiuse).
- **Correzione:** `n` = il massimo fra la riga di M e le righe delle sorelle (`rec.siblings`, già lette), in `recognize` o nei due chiamanti. Test che deve prima fallire: `test_start_spec_records_max_n_of_siblings` (sorelle `1/3`, `2/3`, io `3/3`, una `4/5`: `slice_of.n` = 5), e lo stesso per `adopt`.

### F3 — minor — il costo a ogni hook cresce con il numero dei piani a fette del repo

- **Dove:** `slicing.py:362-369` (`advance` decodifica anche i piani `complete`), `:415-422` e `:437-444` (`_closed_slices` rende e decodifica tutte le chiavi di fetta dei lavori chiusi, anche con `close_sent` vero), `:504-509` (`pending_cards` decodifica di nuovo tutti i piani); chiamate da `boards.py:882` e `:888` prima dell'uscita «nessun evento nuovo».
- **Cosa:** la decisione 8 dice «legge solo i lavori chiusi con una chiave di fetta e `close_sent` falso»; il codice legge e convalida ogni piano del repo tre volte per hook, per sempre. Misurato sulla copia (piani a 8 fette, chiusi, completi, `close_sent` vero): 0 piani 0,2 ms; 50 piani 4,4 ms; 200 piani 16 ms per hook. Le istruzioni SQL restano 4.
- **Perché minor:** lineare e piccolo oggi; diventa visibile solo dopo centinaia di lavori grandi nello stesso repo.
- **Correzione:** filtrare in SQL (`json_extract(m.value, '$.complete') = 0` per i piani da far avanzare, `'$.close_sent' = 0` per i chiusi, `linked` diverso da `cards` solo sui piani dei lavori non ancora completi), oppure un `board_seen`-simile per i piani chiusi e completi. Può andare a C6 con la cache di `RepoCounts`. Test: un conteggio delle decodifiche con 30 piani chiusi e completi (misurate 60 per hook con 30 piani completi di lavori aperti; con i lavori chiusi si aggiunge il passo di `_closed_slices`; attese 0).

### F4 — minor — spec 6.4: l'avviso del gate vecchio vale solo per la fetta 1

- **Dove:** `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:776` («Con `ready` e la versione del gate sul predefinito diversa da quella del plugin, avvisa…») contro `bin/tollgate_flow/openpr.py:284` (`target.state == "ready" and target.k == 1`).
- **Cosa:** per una fetta k > 1 `ready` l'avviso non esce (giusto: la sua PR segue la regola di sempre); `bacheche.md` e `emergenze-e-aggiornamenti.md` lo dicono bene, la spec no.
- **Correzione:** «Con la fetta 1 `ready` e la versione del gate…». Va con il minore 27 del ledger (il test che fissa `k == 1`).

### F5 — minor — una madre senza piano locale apre la PR con `Closes #N` senza avviso, anche con le bacheche accese

- **Dove:** `slicing.py:472-474` (`pr_target` dà `None` senza `slice_plan:`), `adopt.py:449-460` (il piano si ricostruisce solo se le sotto-issue ci sono già al momento dell'adozione). Letto nel codice, non eseguito.
- **Cosa:** un lavoro madre adottato su un altro computer prima che lo svuotamento del primo abbia creato le sotto-issue (o mentre la loro creazione è ferma) non ha piano, e niente lo ricostruisce dopo (`advance`, `refresh`, `board align` non leggono le fette da GitHub). La sua PR scrive `Closes #N` e `slice` nullo, senza l'avviso del ripiego: al merge la madre si chiude e le sotto-issue restano aperte.
- **Perché minor:** finestra stretta (di solito le sotto-issue nascono in pochi secondi), e l'effetto è quello del ripiego già documentato; manca solo che l'utente lo sappia.
- **Correzione:** una riga in `limiti.md` («La madre … può restare aperta» o una voce nuova: un lavoro madre adottato prima che le sotto-issue esistano non sa di avere fette), e per C6 la ricostruzione del piano fuori da `adopt` (per esempio in `board align`). Nessun test: è documentazione.

### Rilievi che chiedono una scelta dell'utente

Nessuno.

## 3. Triage dei minori del ledger

| # | Task | Rilievo | Motivo | Esito |
|---|---|---|---|---|
| 1 | 2 | `scope.py:63-64`: il ramo `advance` di `register_plan` è codice morto | Vero (i tre chiamanti passano `advance=False`), ma toglierlo cambia una firma usata da tre moduli e dai loro test senza toccare nessuna garanzia. | nessuna azione |
| 2 | 2 | `start.py:81`: la nota «bacheca non aggiornata» non dice il tipo dell'eccezione | È una frase che l'utente legge e un `KeyError` esce come «'scheda'»; basta `type(e).__name__` davanti. | da correggere |
| 3 | 2 | Il test di `claim_board` copre solo il lavoro nuovo | La funzione è una sola e ripresa e `adopt` la chiamano allo stesso modo. | nessuna azione |
| 4 | 2 | Gli elenchi dei rifiuti della conferma non hanno un quasi-sì | La conferma protegge tre comandi che cancellano; tre voci in più (`s`, `sii`, `yes`) in un elenco già scritto fissano che `si` non abbia allargato altro. | da correggere |
| 5 | 2 | Nessun test per `advance` falso né per `set_phase` che rifiuta dopo il commit | `test_plan_sets_phase_after_commit` fissa l'ordine; il caso falso è il percorso senza la chiamata. | nessuna azione |
| 6 | 1 | `specdoc.py:12`: `_H2` quadratico su una riga `##` con molti spazi | Preesistente, ma la spec è testo non fidato letto anche dal gate; è la stessa correzione di I1 (`^## (.+)$` più `rstrip`) con un caso nel test dei tempi. | da correggere |
| 7 | 1 | La voce `0002.` è un errore mentre `(dopo 0002)` vale 2 | Incoerenza senza effetto: tutti e due i casi finiscono in un esito chiaro (rifiuto con il motivo, o dipendenza valida). | nessuna azione |
| 8 | 3 | `tests/helpers.py:122`: `_CLOSING_REF` conta solo `#N` | Aiuto di test; tollgate scrive solo `Closes #N` sulla prima riga. | nessuna azione |
| 9 | 3 | `tests/helpers.py:123`: `_FENCE` accetta un recinto con qualunque rientro | Aiuto di test; nessun corpo di PR di tollgate ha recinti rientrati. | nessuna azione |
| 10 | 3 | Un riferimento che non è una riga `Closes` dà `None` in silenzio in `merge_pr_closing` | Aiuto di test più severo del vero dal lato sicuro per i test delle fette (l'issue resta aperta e la chiusura della madre non parte). | nessuna azione |
| 11 | 4 | `ghops.py:951`: nessun test per la difesa n = 0 di `close_parent` | Tocca la garanzia «la madre non si chiude senza fette»: togliendo `max(n, 1)` nessun test fallisce; un caso di tre righe. | da correggere |
| 12 | 4 | `parent_close` non è in `test_malformed_payloads_are_rejected` | L'ordine di D4 (payload malformato rifiutato senza nessuna chiamata) non è fissato per il tipo nuovo; una riga nella tabella del test. | da correggere |
| 13 | 4 | `ghops.py:13-15` e `:334-335`: due docstring con una riga spezzata | Solo forma. | nessuna azione |
| 14 | 4 | `tests/test_outbound_canaries.py:622`: `sent =[` senza spazio | Solo forma. | nessuna azione |
| 15 | 4 | `tests/test_ghops.py:1405-1407`: tre righe vuote invece di due | Solo forma. | nessuna azione |
| 16 | 5 | `record_plan_from_github` accetta n oltre 3 cifre, che la lettura poi rifiuta | È nell'interfaccia verso C6, che la chiamerà da un secondo punto: un piano guasto per sempre fa fallire `advance` a ogni hook; basta rifiutare `n > specdoc.MAX_SLICES` con un caso nel test. | da correggere |
| 17 | 5 | `pending_cards` con un piano guasto perde le schede dei piani buoni; il docstring «si danno al giro dopo» non regge | Esito più severo dei due: il docstring falso si corregge ora (una riga); il comportamento va con il rimedio per un piano guasto (riga 18), in C6. | da correggere |
| 18 | 6 | `boards.py:882-885`, `:896-897`: un piano guasto scrive due righe in `board-errors.log` a ogni hook, senza tetto | Serve un piano guasto (DB toccato a mano); manca soprattutto un rimedio per l'utente, che è materia del recupero di C6 insieme al tetto del registro. | rinviato |
| 19 | 6 | La scheda di S1 parte solo in un giro con eventi nuovi | Piccolo ritardo, coerente con la decisione 19. | nessuna azione |
| 20 | 6 | Titoli con `$(…)` e con U+202E passano il filtro ed entrano nel payload della voce `issue` | Nessuna shell (solo il file `--input`); togliere i caratteri di direzione dal tipo `title` è un indurimento di `outbound` che vale per tutti i tipi, da decidere in un punto solo. | rinviato |
| 21 | 6 | «nessuna sotto-issue nuova da creare» anche con fette nuove finite in `failed` | Serve che il filtro rifiuti anche il ripiego `Fetta k di n`, testo fisso con soli numeri: in pratica non accade. | nessuna azione |
| 22 | 6 | I due casi `not_mother` di `test_approve_message_has_no_titles_outside_fence` non asseriscono il testo del ramo | Il test è la prova del Review Focus 3 e non dimostra di essere passato dal ramo che nomina; due asserzioni. | da correggere |
| 23 | 6 | Il caso «spento» dello stesso test non è spento | Come la riga 22: l'esito `off` non è provato da quel test; basta togliere il token nel sotto-test. | da correggere |
| 24 | 7 | Una `slice_of:` guasta di un lavoro unito scrive una riga in `board-errors.log` a ogni hook | Già in `limiti.md` («La coda delle fette lavora a ogni hook») e nella spec 1.2; il tetto va con la riga 18. | nessuna azione |
| 25 | 7 | Una `slice_of:` illeggibile di un lavoro chiuso senza merge fa fallire `advance` a ogni hook | Già in `limiti.md` e nella spec 1.2 con «unito o abbandonato». | nessuna azione |
| 26 | 8 | M1 `openpr.py:281-283`: l'avviso di ripiego parla della fetta 1 anche per una fetta k > 1 con `slice_of:` illeggibile | Frase che l'utente legge e che finisce nel corpo della PR; ruling del controller. | da correggere |
| 27 | 8 | M2 `test_openpr.py:1041,1067`: l'avviso del gate «solo per la fetta 1 pronta» non è provato | Togliendo `and target.k == 1` nessun test fallisce; va con F4; ruling del controller. | da correggere |
| 28 | 8 | M3 `openpr.py:276`: `advance` protetto da `SIDE_EFFECT_ERRORS` e non da `Exception` | Gli errori attesi (`sqlite3.Error`, `DbError`, `OSError`) ci sono; `open-pr` usa quell'elenco apposta per non nascondere i difetti. | nessuna azione |
| 29 | 8 | M4 (processo): un `git stash list` di sola lettura | Nessun effetto; la cautela è già nel brief. | nessuna azione |
| 30 | 9 | M1: la madre si confronta solo per numero | Scritto in `limiti.md` e nella spec 1.2; la forma vera della risposta di `…/parent` la vede la prova dal vivo di C6. | rinviato |
| 31 | 9 | M2: `prref.closes_issue` guarda solo la prima riga `Closes` | Limite di prima di C5, ora scritto in `limiti.md`; `prbody` scrive una riga sola. | nessuna azione |
| 32 | 9 | M3-M5: regola scritta due volte, caso fetta k > 1 nella guardia, nota sul test della versione | Esito più severo dei tre: M4, un sotto-caso con `slice` = (Sk, N diverso) che fissa «nessuna lettura della madre per una fetta k > 1»; M3 e M5 senza azione. | da correggere |
| 33 | 10 | M4: `children` non chiede il marcatore, `close_parent` sì | Scritto in `bacheche.md` («Doppioni e fette fatte a mano») e in `limiti.md`. | nessuna azione |
| 34 | 10 | M6: con un doppione vince il numero più basso | Scritto in `bacheche.md` e in `limiti.md`. | nessuna azione |
| 35 | 10 | M8: n del piano ricostruito si ricava rileggendo il corpo (`adopt.py:445`) | Solo una seconda `slice_line` su testo già in memoria. | nessuna azione |
| 36 | 10 | N1: con `GitError`/`OSError` da `git.text_at` una fetta riconosciuta perde la madre | Per un `git show` lento la fetta diventa «a madre nulla» e al suo merge nessuno controlla la madre; poche righe; ruling del controller. | da correggere |
| 37 | 10 | N2: il ramo «chiave slice_of non scritta» non ha un test | Si raggiunge solo con un errore di SQLite dentro un errore di GitHub. | nessuna azione |
| 38 | 10 | N3: il docstring di `_slices` dice «negli avvisi solo numeri», ma l'avviso porta il testo dell'eccezione | Frase falsa su una promessa di sicurezza, nelle stesse righe della 36: restringerla. | da correggere |
| 39 | 10 | Fuori ambito: il ramo `except` scrive `slice_of:` a madre nulla su una madre | Oggi raggiungibile solo con un errore di SQLite; C6 chiama `record_plan_from_github` da un secondo punto e lo rivede lì. | rinviato |
| 40 | 10 | Fuori ambito: `SubIssue.author` resta nel `repr`; `gh.Issue` mostra titolo e corpo | Il docstring ora dice solo «il corpo è fuori dal `repr`», e un login di GitHub ha solo lettere, cifre e trattini; `gh.Issue` è di prima di C5. | nessuna azione |
| 41 | 11 | M1: un `slice_of:`/`slice_plan:` annidato a fondo dà `RecursionError` | Riprovato sulla copia: `pr_target`, `slice_info`, `first_issue` e `work_summary` sollevano, contro la decisione 4 («chi legge soltanto non solleva mai»); `except (ValueError, RecursionError)` in `db.load_json` più un caso nei due test del meta guasto. | da correggere |
| 42 | 11 | M2: due casi limite non asseriti nel test del meta guasto | Provati corretti dal revisore del task. | nessuna azione |
| 43 | 11 | M3: il test usa `boards._values` privata | Accettabile. | nessuna azione |
| 44 | 12 | N1: `limiti.md:134` senza «se è l'ultima a essere unita» | Frase che l'utente legge; la riga sotto e la spec hanno la condizione. | da correggere |
| 45 | 12 | N2: spec `:2344`, «non legge la madre; il gate lo legge con `evaluate.declared_slice`» | Il «lo» sembra contraddire la frase prima; una parola («il campo lo legge…»). | da correggere |

Conteggio: **17 da correggere, 24 nessuna azione, 4 rinviato**.

## 4. Le ruling del controller e le scelte del piano

Non contesto nessuna ruling. Tre note:

- **Ruling del Task 7 (riga 104 del ledger), la fetta abbandonata resta candidata.** Regge: una lettura indicizzata per fetta abbandonata. Il costo che cresce davvero è un altro (F3: la decodifica di tutti i piani, tre volte per hook).
- **Ruling sui giri di correzione coperti dalla suite del task dopo** (Task 1, 5, 6, 7, 10, 12). Regge perché le tre suite finali girano dopo l'ondata; l'ondata tocca però `slicing.py`, `db.load_json`, `specdoc.py`, `start.py`, `adopt.py`, `openpr.py`: le tre suite vanno lanciate sul commit finale dell'ondata, non prima.
- **Decisione 11, l'n della fetta dalla riga di M.** Non è una scelta dell'utente e la decisione 18 fa diversamente per la madre (il massimo): F2 chiede di allinearle.

Il piano di C5 non ha scelte marcate «mia scelta».

## 5. Osservazioni positive

- Le garanzie difficili stanno dal lato sicuro: `close_parent` rilegge la madre ogni volta, vuole la figlia chiusa e conta solo marcatore più autore; il gate dà rosso per ogni forma del blocco che non sia quella giusta e non legge mai la madre guidato dal solo corpo della PR.
- Una sola condizione per «la coda è accesa» (`slicing.queue_on`), usata da `boards`, `plan_slices`, `advance`, `pr_target`, `start` e `adopt`: lo spento vale ovunque allo stesso modo.
- `plan_slices` è davvero «o tutto o niente», e rifiuta una transazione già aperta invece di unirsi in silenzio.
- La fetta si riconosce da GitHub con dati non fidati trattati come tali (riga a forma chiusa, autore confrontato, corpo fuori dal `repr`), e i messaggi portano solo numeri.
- `fakegh` dichiara ciò che è supposto e non visto (la rotta `…/parent`, `state_reason`), e i limiti che ne seguono sono scritti in `limiti.md` e nella spec 1.2 con il rinvio a C6.
- Pagine d'uso, spec rev 41, progetto e piano principale corrispondono al codice, salvo F4 e i minori 44 e 45.
