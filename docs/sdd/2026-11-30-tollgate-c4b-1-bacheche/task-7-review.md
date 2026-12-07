# Revisione del Task 7 (C4b-1): pagine d'uso delle due bacheche

Commit rivisto: `e78c32f` (pacchetto `review-t7-9934b49..e78c32f.diff`). Revisore: Fable, in sola lettura.
Il codice l'ho letto da una copia `git archive e78c32f` in una cartella temporanea mia, cancellata alla fine. Nessun test lanciato: nessun dubbio lo chiedeva.

## Aderenza

### Requisiti del brief

- ✅ `bacheche.md:5` riscritta («mette già le scritte in coda da solo»); la promessa «lo verificherà C4b» (`:359`) sostituita con elenchi chiusi, numeri, ore, `#<n>` e il nome del test.
- ✅ Le due bacheche: titoli, colonne, campi, lavori piccoli senza scheda, `[board] project_board`, vista «Board», riparazione da sé, Project con quel titolo adottato.
- ✅ Quando si aggiornano e quanto costano.
- ✅ `Aspettano te` con la frase esatta «fino a C4b-2 tollgate non assegna: il numero conta solo le assegnazioni fatte da te» (`:74`).
- ✅ Doppioni, scritte rifiutate, repo di altri account.
- ✅ «La prima volta» e «Spegnere» con «ramo predefinito», «lavori già aperti», «board token remove» (ma vedi I1).
- ✅ I limiti «fino a C4b-2»: due computer, campi morbidi e soglia di 10 minuti, PR chiusa senza merge, merge dal sito con rimedio `/tollgate:sync`, Esc, veto degli effetti, configurazione del lavoro che fa scattare l'aggiornamento, due versioni (decisione 11).
- ✅ Niente avvisi, Telegram, campo macchina, allineamento. I soli rimandi alla parte 2 sono le due frasi «fino a C4b-2» (`:74`, `:142`).
- ✅ Test: tutte le parole dello Step 1 sono in `test_boards_page`; `test_boards_page_part1_only` c'è; `gestionale.md` nomina `repo_card`.

### Decisioni del controller (carry)

- ✅ T5-M1: riparazione dopo ogni fallimento di una voce, colonne dell'utente in fondo (`:116`). Codice: `ghops._heal` con `last_error is not None`.
- ✅ T5: colonne dell'utente dopo le cinque, riscritte com'erano; prima bozza nell'ordine di GitHub (`:154`). Codice: `_wanted_columns` (`ours + free`), `update_repo_card` (`cards[0]`).
- ✅ Minori del Task 1: «tollgate lo usa solo per le bacheche» (`:11`); `test_no_page_promises_project_only` con le due forme in più.
- ✅ D13: dopo un comando dal terminale, primo hook; `board sync` non ricalcola (`:124`).
- ✅ D14: nome del repo che contiene come parola nome utente o macchina (`:161`). Codice: `outbound._string_codes`, confronto `(?<![^\W_])nome(?![^\W_])`; l'esempio `mario-sito` scatta davvero (`NAME_MIN = 3`).
- ✅ D17: prima prova con l'uso (`:175`) e 30 valori per scheda (`:138`). Codice: `ghqueries` `fieldValues(first: 30)`.
- ✅ Parole di `board status` e `board retry` uguali al codice (controllo sotto).

### Controlli sul codice, frase per frase

| Frase della pagina | Controllo | Esito |
|---|---|---|
| Le quattro righe delle bacheche di `board status` (`:265-268`) e il loro ordine | `board_cli._rejected_line`, `status` (`:293-304`), `_duplicate_lines` | ✅ uguali, singolare compreso |
| Messaggi di `board retry` (`:289`) | `board_cli.retry` (`:238-242`) | ✅ uguali |
| `--id` riapre solo quella voce | `ghqueue.reopen_foreign(ident=…)`: il segno resta | ✅ |
| Colonne e regole | `boardview.column`, `turn.USER_PHASES` | ✅ |
| Etichette di `Fase`, `A chi tocca`, `Taglia`, `Revisione`, `PR`, `CI` | `boardview.PHASE_LABELS`, `TURN_LABELS`, `worksize.LABELS`, `review_label`, `pr_label`, `_CI_LABELS` | ✅ |
| Dieci campi della scheda del lavoro, sei della scheda del repo | `boardview.WORK_FIELDS`, `MAIN_FIELDS` | ✅ |
| `Fase` della scheda del repo: issue più bassa, `—` senza lavori | `boards._repo_card` (`ORDER BY issue`), `ghops.update_repo_card` (`phase or NONE_LABEL`) | ✅ |
| `Fette`: lavoro grande aperto con l'`Ultima attività` più recente, `—` senza | `ghops._slices` | ✅ |
| `Aspettano te`, `Issue chiuse` senza PR, `CI` del ramo predefinito | `ghqueries` `RepoCard` | ✅ |
| Lavoro sceso a piccolo tiene la scheda | `boards._has_card` | ✅ |
| Aggiornamento alla fine degli hook, senza rete, errori in `board-errors.log`, esito invariato | `runner.py:378-389` | ✅ (semplificato, vedi M2) |
| Via subito per `Status` e `Fase` della scheda del repo | `boards._card`, `_repo_card` (`progress.signals`), `ghdrain.kick(urgent=…)` | ✅ |
| Campi morbidi e scheda del repo, 10 minuti | `SOFT_MIN_S`, `REPO_CARD_MIN_S` = 600 | ✅ |
| Chiusi prima del primo giro non entrano | `boards.refresh` (`seen is None`) | ✅ |
| Un secondo tra le scritture; letture una volta per svuotamento; `AddItem` una volta | `ghops.WRITE_GAP_S = 1.0`, `Clients.cache`, `add_item` | ✅ |
| «circa 25» e «una quindicina» | conto mio: 1 Project + 1 collegamento + 1 colonne + 10 campi + 1 `AddItem` + 11 valori = 25; 1 + 6 + 1 bozza + 6 = 14 | ✅ |
| Doppioni: numero più basso; bacheca del repo doppia non segnalata | `ghops.find_project`, `boards.duplicates` | ✅ |
| Rifiuti ricordati, riprovati al cambio; codici `user` e `host` | `boards._Refused`, `outbound.CODES` | ✅ |
| Repo di altri: login del `gh` dell'agente, voci chiuse senza invio, repo segnato, `board retry` | `ghops._own_repo`, `ghdrain._one` (`:313-320`), `ghqueue.reopen_foreign` | ✅ |
| `enabled` e `project_board` vogliono un booleano | `config._type_ok` | ✅ |
| Configurazione dalla base del lavoro, o dal ramo predefinito remoto | `runner.py:292-296`, `git.default_ref` (`origin/…`) | ✅ |
| Voci già in coda partono lo stesso; senza token niente | `ghqueue.submit`, `ghdrain.kick` | ✅ |
| Costi della decisione 4 (solo letture; risposta in chat senza approvare; il comando finito, non partito) | `boards._effect_veto`, `runner.py:378`; parole del piano | ✅ |
| `gestionale.md`: `field_value`, `repo_card`, `reason` `foreign` | `ghdrain._one` (`reason="foreign"`) | ✅ |

### Non verificabile dal codice

- ⚠️ «le trovi nella scheda **Projects** del tuo profilo» e «cambia il layout della vista in **Board**» (`:65`, `:110`): interfaccia di GitHub.
- ⚠️ «bastano ai campi di tollgate e a quelli di GitHub» (`:138`): dipende da quanti valori incorporati GitHub restituisce.
- ⚠️ La suite: non rilanciata. Il report dice 4976 test verdi con i due interpreti, log `suite-task-7.log`.

### Dipendenza dal giro di correzione del Task 6

Nessuna. La pagina scrive `ultima scritta: <ora>` senza dire quali voci conta, e la riga dei Project doppi compare come una riga sola. Se quel giro cambia il **testo** di una riga, vanno riallineati `:265-268`, `:153-154`, `:167` e le parole cercate da `test_boards_page`.

## Punti di forza

- I messaggi di `board status` e `board retry` sono copiati alla lettera dal codice.
- I costi sono scritti come costi, con numeri che tornano sul codice.
- I limiti scomodi ci sono tutti: due macchine, due versioni, il caso raro delle colonne cancellate, la bacheca del repo doppia che nessuno segnala.
- Nessun percorso della macchina, login, nome del repo di prova o testo di terzi. Gli esempi sono inventati.
- `test_boards_page_part1_only` copre anche `comandi.md` e `gestionale.md`.

## Rilievi

### Critical

Nessuno.

### Important

**I1. La ricetta per «tenere spento qualche repo» promette più del vero se in quel repo c'è un lavoro già aperto** (`docs/uso/bacheche.md:177`, `docs/uso/comandi.md:219`).

- Cosa dice: «Se vuoi tenere spento qualche repo, decidilo prima di aggiornare il plugin: metti la riga […] uniscila sul ramo predefinito e mandala a GitHub, poi aggiorna.» E in `comandi.md`: «Si spengono con […] `[board] enabled = false` sul ramo predefinito di un repo».
- Cosa fa il codice: un hook di una sessione legata a un lavoro aperto legge la configurazione dalla base di quel lavoro (`runner.py:292-294`), dove `enabled` vale ancora `true`. `boards.refresh` allora gira per **tutto** il repo: mette in coda la scheda del repo e le schede dei lavori, e lo svuotamento crea i Project e collega la bacheca al repo.
- Perché conta: è il caso più comune al primo aggiornamento, ed è il primo contatto con GitHub vero (decisione 16). Chi segue la ricetta per tenere fuori un repo si trova lo stesso le bacheche create. Il limite è scritto nella sezione dopo (`:191`), ma la ricetta non lo richiama e `comandi.md` non lo dice.
- Come correggere:
  - in `:177` aggiungere una frase: se in quel repo c'è un lavoro già aperto la riga non basta, perché quel lavoro legge la configurazione di prima; per tenerlo spento del tutto, chiudi prima quei lavori oppure togli il token finché non sono chiusi;
  - in `comandi.md:219` aggiungere «inviato a GitHub, solo per i lavori che partono dopo»;
  - una parola cercata dal test per la frase nuova.

### Minor

- **M1. Valori letti da GitHub fermi senza attività locale** (`bacheche.md:78`, `:126`). `Issue chiuse`, `Aspettano te`, `CI` e `Fette` si rileggono solo quando la scheda del repo parte: dopo un evento locale e al più ogni 10 minuti (`boards._repo_card`). La pagina nomina come campo che resta indietro solo `Ultima attività`. Aggiungere: una CI diventata rossa su GitHub si vede alla prossima partenza della scheda.
- **M2. «Alla fine di ogni hook»** (`:122`, `comandi.md:219`). Il giro non gira per gli hook di controllo senza veto degli effetti (`runner.py:378`), né con tollgate spento con `/tollgate:off`. Semplificazione accettabile; basta «alla fine degli hook che seguono un'azione».
- **M3. La sezione «La coda» non è allineata** (`:210`). Dice ancora «al più una volta ogni 30 secondi» senza l'eccezione scritta in `:122` (subito per una colonna o la `Fase`).
- **M4. `board-errors.log`** (`:307`) è ancora descritto come «errore inatteso dello svuotamento»: ora ci finiscono anche gli errori del giro delle schede (`runner.py:386-388`).
- **M5. Il titolo è in minuscolo** (`:82`, `:65`). Il nome del repo nei due titoli viene dal `repo_key`, sempre minuscolo (`boards._project_title`). Un Project dell'utente intitolato `Mio-Sito · tollgate` non viene adottato: ne nasce un altro. Dirlo in una riga.
- **M6. `Fase` della scheda del repo** (`:73`, `:75`). Anche `Fase`, non solo `Ultima attività`, si scrive solo se l'attività locale non è più vecchia di quella sulla scheda (`ghops.update_repo_card`, `:756-757`).
- **M7. Descrizioni delle cinque colonne** (`:116`). tollgate tiene il colore ma riscrive la descrizione delle sue cinque colonne (`_wanted_columns`): una descrizione cambiata a mano si perde alla riparazione.
- **M8. «finché l'agente non fa altro o tu non rispondi»** (`:146`) e la frase dopo («tu rispondi in chat senza approvare […] resta»). Sono le parole del piano, ma lette di seguito si contraddicono: «o tu non approvi» è più chiaro.
- **M9. `approve size`** (`:82`) non è spiegato in nessuna pagina d'uso con quel nome: per chi non è del mestiere serve mezza frase («se cambi tu la taglia»).
- **M10. Test.** La parola `Board` è debole (meglio `vista «Board»`). Le righe di `board status` sono scritte a mano nel test: se `board_cli` cambia un messaggio la pagina resta indietro senza un rosso. Si può confrontare la pagina con l'uscita di `board_cli._duplicate_lines` e `_rejected_line`.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** La pagina dice il vero quasi ovunque e i messaggi sono quelli del codice. La ricetta per tenere spento un repo (I1) però non funziona con un lavoro già aperto, proprio al primo contatto con GitHub vero: va corretta con una frase, in `bacheche.md` e in `comandi.md`.
