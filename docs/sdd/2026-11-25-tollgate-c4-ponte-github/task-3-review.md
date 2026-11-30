# Task 3: revisione (commit `09a4405`, padre `04bfed9`)

Revisore in sola lettura. Letti: regole, brief, «La sonda», report, pacchetto di revisione per intero (una volta), decisioni 2, 9, 15, 16, 24, 25, fatti verificati, review focus 1 e 6, tabella delle scritture, righe dello scan su `fakegh`, guardia e stato della sonda. I numeri di riga sono quelli dei file al commit `09a4405`.

**Controlli fuori dal diff (un rischio ciascuno):**
- `bin/tollgate_core/ghcli.py` intero: con quale `PATH` e quale ambiente parte il `gh` (rischio: `_route` controlla un `gh` e `run` ne lancia un altro); se `call` ritenta (rischio: insistenza a un limite); quali eccezioni escono da `run`.
- `bin/tollgate_core/paths.py` (`test_env`, `State`) e `boardtoken.token_path`/`read`: che in modo reale `TOLLGATE_GH` non conti e che `controlla` non arrivi mai al file vero.
- `spikes/gh-p4/ghwrap.py` intero e `ghguard._under`, `ghguard.main`: cosa succede dopo la guardia, dove vale `lenient`, come si giudica un file `--input`.

**Prove a secco** (copia `git archive 09a4405` in `/tmp/tollgate-rev-…`, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`, nessun `gh` vero, nessuna rete, mai `C4_PROBE_REAL`; cartelle cancellate alla fine, worktree intatto):
- 110 chiamate a `ghguard.violation(..., profile="c4")` scritte da me per bucare la guardia (opzioni, corpi, percorsi, file dei creati malformato);
- `run_controlla` su `fakegh` in cinque situazioni: cartella con spazi e un apice nel percorso; `gh` dell'agente di un altro account; `Viewer` che fallisce con 401; una risposta 201 senza `number`; un limite di frequenza su ogni GraphQL;
- `_anonymize` con numeri d'issue piccoli.

Non ho rilanciato la suite: l'evidenza c'è (`suite-task-3.log`: 4640 test `OK` su 3.11.16 e 3.13.5, `exit 0`, nessun avviso).

## Aderenza

- ✅ `ghqueries.py` senza import; `GRAPHQL` (11), `REST` (12), `CLIENT` con `any` solo per `Viewer`, coerente con la decisione 2 (`rate_limit` = `board` per `token_check` e S21, come da carry). Ogni variabile `ID` finisce in `Id` (test `test_c4_id_variables_named_id`). I documenti sono plausibili rispetto ai fatti delle pagine (campi, input e payload di `createProjectV2`, `createProjectV2Field`, `addProjectV2ItemById`, `addProjectV2DraftIssue`, `updateProjectV2DraftIssue`, `updateProjectV2ItemFieldValue`; percorsi di sotto-issue, dipendenze, assegnatari).
- ✅ `board_cli.token_check` su `ghqueries.REST["rate_limit"]` con `ghcli.rest`; `argv` invariato.
- ✅ Profilo `c4`: ramo suo in `violation` (`ghguard.py:386-390`), non passa da `_check_endpoint`; forme ammesse e negate di «La sonda»; regola degli id; `CreateProject` con `ownerId` = Viewer e titolo col prefisso; file dei creati assente, vuoto, non JSON, lista o `null` → negato (verificato a secco).
- ✅ `ghwrap.main`: una condizione sul profilo (`ghwrap.py:61`), niente espansione, ambiente intatto fino a `execv`; gli altri profili invariati (D12: tabella più `graphql`, `rate_limit` e repo di prova negati in `script`, `flow`, `p5`).
- ✅ `probe.py`: quattro modi; tre controlli nell'ordine variabili, cartella, flag, prima di creare qualunque cosa; 21 passi più S8 fisso; `NOT_PROBED` esatto; chiamate solo per nome; niente `resolve_state` né `open_db`; D4 (`dont_write_bytecode`) in `probe.py`, `fakegh.py`, `ghguard._c4_queries`.
- ✅ `fakegh`: import di `spikes/c4/queries.py` solo dentro `_documents()` (ramo `graphql`); documento sconosciuto → uscita 1; `auth` e `inputs` nel registro senza il valore del token; D4 asserito nella copia.
- ✅ D20: 0 letterali nuovi del login nelle righe aggiunte del diff (`/usr/bin/grep -c`); test e profilo usano `ghguard.OWNER`.
- ✅ I 10 scostamenti dichiarati sono tutti nel senso della prudenza o necessari a `controlla`; li accetto (lo scostamento 8, `ghcli._split_response` privata, è un Minor qui sotto).
- ❌ **Arresto se il `gh` dell'agente non è il proprietario:** vale solo se la `Viewer` del token delle bacheche riesce prima (Important 1).
- ❌ **«`esegui` fa tutti i passi senza fermarsi e scrive gli esiti»:** un'eccezione diversa da `StepFailed`/`ProbeStop` chiude la corsa (Important 2).
- ⚠️ Non verificabile da qui: le «forme supposte» (campo `id` di `ProjectV2SingleSelectFieldOptionInput`; `@include(if: false)` che evita il controllo degli scope; uscita 1 di gh 2.46 con errori a HTTP 200). Le vede solo la sonda.
- ⚠️ `git check-ignore` di `W/sonda-c4` non rilanciato (lo scan pre-flight lo dà per verificato).

## Punti di forza

- **La guardia regge.** Nessuna delle forme che `ghcli` o la sonda possono produrre passa fuori perimetro: opzioni sconosciute, abbreviate, attaccate con `=`, ripetute (`-X`, `-H`, `-f`, `-F`, `--field`, `--raw-field`, `--jq`, `--paginate`, `--silent`, `--cache`, `--`), `--method GET` o minuscolo, `--input -`, relativo, con `..` o fuori da `P4_TMP`, due endpoint, `/` iniziale, `?` in più, `..`, codifica percentuale, a capo finale, `users/…`, `user`, `orgs/…`, la radice del repo, `collaborators`, `hooks`, `keys`, `pulls/<n>/merge`, `contents` senza `branch` (che andrebbe su `main`), `git/refs` con `PATCH`, `refs/tags/…`, corpi con chiavi in più (`labels`, `assignees`, `replace_parent`, `operationName`, `extensions`), `variables` nullo, `GH_DEBUG` anche vuota, `P4_TMP` assente: tutti negati.
- Lista chiusa in positivo: i percorsi REST si confrontano con `fullmatch` su espressioni generate dai modelli, il metodo è quello del modello, le scritture hanno una regola del corpo o sono negate (`ghguard.py:843-844`).
- La regola degli id copre anche le chiavi `id` annidate e le liste, e rifiuta i valori non stringa.
- Il token non entra in nessun file: `bin/gh` contiene solo percorsi; `esiti.json` passa da `redact`; S14 tiene solo booleani e scope, mai il testo di `gh auth status`; `comandi.log` ha solo gli argomenti. Verificato nella corsa a secco (cartella `tmp/` vuota alla fine, file 0600).
- `_route` prima di ogni chiamata (`probe.py:264-273`): il `gh` risolto dal `PATH` deve essere il wrapper; in modo reale `TOLLGATE_GH` non conta (`paths.test_env`), e `ghcli.run` usa lo stesso `PATH`.
- Registrazione prima della chiamata dopo, provata da `test_created_recorded_before_next_call` con un finto che fotografa il file a ogni chiamata; gli id di `FindProject` non si registrano mai.
- Nessun ciclo di ritentativi: `ghcli.call` fa una prova sola; `_find` e `ProjectItems` hanno un tetto di 20 pagine.
- `controlla` funziona anche con spazi e un apice nel percorso (il worktree vero ha spazi): 70 chiamate, 0 rifiuti.
- Il percorso `ProbeStop` funziona: con un altro account la sonda si ferma dopo 5 chiamate e non crea niente.

## Rilievi

### Critical

Nessuno. Non ho trovato una strada per cui la sonda scriva fuori dal repo di prova, tocchi o cancelli un Project che non ha creato, o metta il token in un file.

### Important

**1. L'arresto sull'account si salta quando S20 fallisce prima del confronto.** `spikes/c4/probe.py:399-409` (`s20`), `:327` (`Ctx.rest`), `:752-771` (`esegui`).
- Cosa: `s20` chiede prima la `Viewer` del token delle bacheche con `_ok`, poi quella dell'agente, e solo dopo confronta i login. Se la prima fallisce (token assente, scaduto, rifiutato, limite), esce `StepFailed`, non `ProbeStop`: la sonda continua. `Ctx.rest` usa `ghguard.OWNER` quando `owner` manca, quindi S22, S11 e S12 scrivono lo stesso con il `gh` dell'agente, mai verificato.
- Prova a secco: `Viewer` a 401 e `gh` dell'agente di un altro account → S20 `errore`, poi 3 issue e 2 legami creati nel repo di prova, S11 e S12 `visto (come atteso)`. Lo stesso con un limite di frequenza sui GraphQL, e con il token assente in modo reale (`main` stampa un avviso e prosegue, `:1105-1109`).
- Perché conta: è un arresto di sicurezza richiesto, e oggi dipende dall'esito di un'altra chiamata. Il danno resta dentro il repo di prova (la guardia lo confina), ma le scritture partono da un'identità non controllata.
- Come correggere: verificare l'agente per primo e da solo (`Viewer` dell'agente, confronto con `OWNER`, `ProbeStop` se diverso o se la chiamata non riesce); far diventare `ProbeStop` anche il fallimento di S20 nel suo insieme, oppure negare in `Ctx.rest`/`Ctx.gql` ogni scrittura finché `agent_login` non è verificato. Togliere il ripiego su `OWNER` in `:327`. Un test con `api_status` su `graphql` che asserisce 0 creazioni.

**2. Un'eccezione inattesa chiude `esegui` (e `pulisci`) a metà.** `spikes/c4/probe.py:765-771`, `:797-802`, `:308`, `:337`.
- Cosa: il ciclo dei passi cattura solo `StepFailed` e `ProbeStop`. I passi indicizzano le risposte senza difese (`["createProjectV2"]["projectV2"]`, `row["number"]`, `item["content"]["id"]`, …) e S14 e S15 chiamano `ghcli.run` direttamente, che solleva `GhError` a un timeout di `gh` (60 s). `attempt` in `pulisci` ha lo stesso limite.
- Prova a secco: `issue_create` che risponde 201 senza `number` → `KeyError`, traceback, corsa finita a S22 con 15 passi mai eseguiti e mai scritti negli esiti.
- Perché conta: su GitHub vero le forme sono «supposte» per dichiarazione dell'implementatore, la corsa è una sola (il rilancio è previsto solo per la strada 1 di `scope repo`), e un `pulisci` interrotto lascia oggetti aperti sull'account senza la voce `pulizia`. Va contro «`esegui` fa tutti i passi senza fermarsi».
- Come correggere: nel ciclo e in `attempt` un `except Exception as e` che scrive `errore` con `type(e).__name__` e il messaggio passato da `_clean` (mai il traceback negli esiti) e va avanti; `KeyboardInterrupt` resta fuori. Un test con una risposta di forma sbagliata che asserisce l'uscita 1, tutti i fatti negli esiti e `pulisci` riuscito.

**3. Dopo un `pulisci` incompleto, `esegui` archivia il file dei creati.** `spikes/c4/probe.py:1102-1104`, `:1117-1129`.
- Cosa: il rifiuto «lancia prima pulisci» guarda solo se la chiave `pulizia` esiste negli esiti, non se vale `riuscita`. Un `pulisci` finito `incompleta` (uscita 1) la scrive lo stesso; un `esegui` successivo sposta `creati.json` in `giro-<n>/`, e da lì nessun `pulisci` lo rilegge.
- Perché conta: ciò che è rimasto (un Project non cancellato, issue aperte, il ramo) esce dal registro. Il Project ricompare solo come «non registrato, lo cancella l'utente». È il controllo che doveva impedire di perdere traccia di un giro sporco.
- Come correggere: rifiutare finché `pulizia.status != "riuscita"`, con un messaggio che dice di rilanciare `pulisci`; test con una pulizia incompleta seguita da `esegui`.
- Legato: il verdetto di `pulisci` per legami e rami viene dall'esito della cancellazione, non da una rilettura (`:819`, `:826`), quindi un secondo `pulisci` dopo uno interrotto dà `rimasto` (404 o 422) anche se è tutto pulito, e con la correzione qui sopra bloccherebbe il rilancio. Va corretto insieme: 404/422 «già tolto» conta come tolto, o si rilegge.

### Minor

1. `ghguard.py:738-761`: `C4DeleteProject` accetta qualunque id registrato (Viewer, repo, `node_id` di un'issue, perfino l'`id` REST come testo), non solo quelli di `projects`. GitHub li rifiuterebbe perché non sono Project, ma per l'unica mutazione distruttiva conviene il confronto con `projects[].id` (meglio: non già `deleted`).
2. `ghguard.py:708`, `:650`: `json.load` accetta chiavi duplicate e tiene l'ultima; un corpo `{"query": X, "query": <ammesso>}` o `{"projectId": "vero", "projectId": "registrato"}` passa (verificato). `json.dump` della sonda non può produrlo e GitHub tiene con ogni probabilità l'ultima anch'esso, quindi è teorico; un `object_pairs_hook` che rifiuta i doppioni chiude la differenza tra lettori.
3. `ghguard.py:656`: `ids` come oggetto invece che lista registra le sue chiavi (verificato: `{"ids": {"X": 1}}` ammette `X`). Un file dei creati di forma sbagliata deve negare: pretendere `list` per `ids`, `projects`, `issues`, `pulls`, `logins`.
4. `ghguard.py:660`, `:665`: `issues` o `logins` come stringa → `TypeError` non catturato. Nega lo stesso (traceback, uscita 1, nessun `execv`), ma senza motivo leggibile né riga `RIFIUTATO` nel registro.
5. `ghguard.py:795-796`: `PATCH` di issue e PR controlla la chiave `state`, non il valore; e `pulls/<n>` accetta il numero di un'issue registrata. Innocuo nel repo di prova; stringere a `closed`.
6. `ghwrap.py:60`: con `c4` `repo_slug` lancia comunque `git remote get-url` a ogni chiamata (circa 70 processi), con `GH_TOKEN` nell'ambiente ereditato. È locale e non usa il token, ma «arriva solo al figlio» sarebbe più vero saltandolo per `c4`.
7. `probe.py:794`: `pulisci` prende il proprietario da `logins[0]`; con l'account sbagliato chiede `repos/<altro>/…` e la guardia rifiuta (visto a secco: 1 `RIFIUTATO`, pulizia `incompleta` senza niente da pulire). Usare sempre `ghguard.OWNER`.
8. `probe.py:877`: i numeri registrati si sostituiscono in tutta la bozza. In un repo nuovo le issue sono 1-4, quindi «uscita 1» e «sì; 1» della colonna Atteso diventano «uscita `<numero>`» (verificato), e così «bozza 2». La bozza resta sicura ma storpiata; il test non lo vede perché `fakegh` parte da 101. Sostituire solo dentro i valori di `seen`, o far partire `fakegh` da 1 nel test.
9. `probe.py:219`: il taglio a 300 caratteri avviene prima dei segnaposto; un id a cavallo del taglio lascia un prefisso nella bozza che il `grep -raF` degli id interi non trova. Anonimizzare prima di tagliare, o tagliare solo in `rapporto`.
10. `probe.py:352-365`, `:633-646`: S17 e S16 (letture del repo) vogliono `project` solo perché `C4Checks` dichiara `$projectId: ID!`; e S1 prende `status` solo da `C4Checks`. Se la supposizione su `@include` è sbagliata cadono S1, S2, S3, S15 (seconda metà), S16 e S17 per un solo documento. Un ripiego su `FieldByName` (già chiamato in S1) per `status`, o due documenti distinti, costa poco.
11. `probe.py:311`: uso di `ghcli._split_response`, funzione privata di `bin/` (scostamento 8). Accettabile in uno spike; una `Reply` con `returncode`, o un nome pubblico, toglie la dipendenza.
12. A un limite di frequenza la sonda non insiste in ciclo ma prosegue con i passi che restano (a secco: 21 chiamate dopo il primo `rate_limit`). Le pagine dicono di fermarsi fino a `retry-after`: un `ProbeStop` su `error_class == "rate_limit"` è più corretto. Improbabile con circa 70 chiamate.
13. Una creazione che va in timeout può essere stata applicata senza essere registrata; per i Project la conta `pulisci`, per issue e PR no. Da scrivere nei limiti della bozza.
14. `comandi.log` nasce 0664 (la cartella è 0700 e contiene solo argomenti). `_check_dir` non rifiuta una cartella sotto la cartella di configurazione dell'utente (del token o di `gh`).
15. Test mancanti per comportamenti di sicurezza che oggi funzionano: l'arresto `ProbeStop` con un altro account; la guardia con un file dei creati malformato (c'è solo «manca»); un percorso con spazi.
16. Dimensioni: `fakegh.py` +808 righe e `probe.py` 1133 righe (dichiarato). `fakegh` regge ancora come file unico, ma il motore di C4a è ormai un modulo a sé: da valutare nel Task 5.

**Dove `fakegh` è più gentile di GitHub (per i Task 5, 6, 9: non prenderlo per buono):**
- `tests/fakegh.py:1057-1076`: le REST non guardano il client. Una chiamata REST con il token delle bacheche (solo `project`) riesce, mentre su un repo privato GitHub darebbe 404: `test_ops_use_declared_client` (decisione 2) per le operazioni REST non può fallire su questo finto.
- `:560-574`: `AddItem` riesce sempre con il solo `project`, anche per un'issue di un repo privato: è proprio S6.
- `:771-797`: nessuna validazione dei tipi. Una variabile obbligatoria mancante o di tipo sbagliato (`title` nullo in `AddDraft`, `CreateProject`) viene eseguita; GitHub risponde con `errors` e senza `data`.
- `:501-510`: `FindProject` per sottostringa senza maiuscole, `hasNextPage` sempre falso (dichiarato, S5 e Task 5).
- `:861-866`: `issue_create` accetta un titolo vuoto; `issues_recent` ignora ordinamento e stato e restituisce in ordine d'inserimento.
- L'errore di input non valido non ha `type`, `INSUFFICIENT_SCOPES` ha un messaggio inventato (dichiarato; li allinea il Task 5).

## Valutazione

**Qualità del task:** Da correggere

**Motivo:** la guardia `c4` e la disciplina del registro reggono a ogni tentativo fatto a secco, e non c'è niente di Critical; ma tre comportamenti di `probe.py` che contano proprio nella corsa unica su GitHub vero sono fragili (arresto sull'account aggirabile, eccezioni non catturate, archivio dopo una pulizia incompleta). Sono correzioni piccole, da fare prima di `esegui`.

## Prima della sonda vera

**Se il controller decide di lanciare senza aspettare le correzioni**, il perimetro tiene comunque: tutto ciò che i tre Important possono causare resta nel repo di prova o nei Project col prefisso. In quel caso, a mano:
1. Prima di `esegui`, verificare (solo la presenza) che il token delle bacheche sia `presente` e che `gh auth status` mostri l'account proprietario: così l'Important 1 non scatta.
2. Guardare la prima riga dell'uscita: se S21 o S20 è `errore`, fermare la corsa (Ctrl-C) e lanciare `pulisci`. Con S20 in errore S22, S11 e S12 scrivono comunque.
3. Se `esegui` finisce con un traceback: non rilanciarlo; lanciare `pulisci`, poi decidere con una `Ruling`.
4. Mai rilanciare `esegui` dopo un `pulisci` che ha stampato `incompleta`: prima rilanciare `pulisci` o chiudere a mano.

**Rischi residui accettabili:**
- `FindProject` legge, senza scriverli da nessuna parte fuori da `esiti.json` (solo numeri degli orfani), i titoli di tutti i Project dell'utente che corrispondono alla ricerca: è una lettura prevista.
- L'utente riceve le notifiche di 3 issue, 1 PR e dell'assegnazione; issue e PR restano chiuse nel repo di prova, non cancellate.
- Le forme supposte possono far perdere fatti (Minor 10): se S1 fallisce su `C4Checks`, è un difetto dello script, non un fatto di GitHub.
- `rapporto-bozza.md` avrà numeri storpiati nella colonna Atteso (Minor 8): l'atteso si prende dal piano.

**Cosa guardare in `comandi.log` dopo `esegui` e dopo `pulisci`:**
- nessuna riga `RIFIUTATO` (una sola basta a dire che lo script ha chiesto qualcosa fuori perimetro: fermarsi e capire);
- ogni riga è `gh auth status`, `gh api … rate_limit`, `gh api … graphql` oppure `gh api … repos/<proprietario>/REPO-DI-PROVA/…`: nessun altro repo, nessun `users/`;
- tante righe quante le voci di `calls` in `esiti.json` (se sono meno, un `gh` è passato fuori dalla guardia);
- le righe con `--hostname github.com` sono quelle con il token delle bacheche: devono essere solo `rate_limit` e `graphql`, più nessuna REST su `repos/…`;
- dopo `pulisci`: `pulizia: riuscita` e `Project non registrati col prefisso: 0`; se non è 0, i numeri sono in `esiti.json` e li cancella l'utente.
