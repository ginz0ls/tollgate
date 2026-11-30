# Revisione finale del ramo `c4-ponte-github` (C4a)

Base `b8ff62a`, testa `58612c8`, 22 commit, 61 file. Revisore: Fable, sola lettura. Data: 29/11/2026.

## 1. Verdetto e conteggi

**Da correggere prima del merge: un solo rilievo important (F1), con una correzione di una riga e un test.** Il resto del ramo regge.

Rilievi nuovi: **0 critical, 1 important, 6 minor**.

Come ho lavorato:

- Letti per intero, al commit di testa: `ghcli.py`, `boardtoken.py`, `ghqueue.py`, `ghdrain.py`, `ghops.py`, `board_cli.py`, `outbound.py`, `token_file.py`, la parte nuova di `hooks/run`, `run_hook`, il diff di tutti i moduli già esistenti, la pagina `docs/uso/bacheche.md`, le righe aggiunte di spec rev 38, progetto di C, piano principale, `comandi.md`, `gestionale.md`, `limiti.md`, il rapporto della sonda. Di `fakegh.py`, `probe.py` e `ghguard.py` ho letto le parti che toccano i punti del brief (guasti, modi di stato, forme della sonda), non tutto: lì mi appoggio alle revisioni dei task.
- Test mirati su una copia `git archive HEAD` in `/tmp/tollgate-finale-…`, resa repo, con `HOME` e `TOLLGATE_STATE` temporanei e `TOLLGATE_GH` = il `fakegh` della copia, con `PYTHONWARNINGS=error::ResourceWarning`: 754 test verdi in due corse (267 + 487: `test_ghdrain`, `test_ghqueue`, `test_board_cli`, `test_boardtoken`, `test_outbound`, `test_outbound_canaries`, `test_ghcli`, `test_ghops`, `test_check_token_file`, `test_layers`, `test_analysis_isolation`, `test_docs`, `test_manifest`, `test_skill_contract`, `test_wrapper`, `test_c4_probe`, `test_p4_ghguard`, `test_fakegh`, `test_db`, `test_snapshot`, `test_check_session`, `test_config`, `test_hook_engine`, `test_check_cli_calls`). La suite completa non l'ho lanciata.
- Dopo i test: nessun processo rimasto dalla copia (controllo per PID su `/proc`), nessun `__pycache__` nella copia, la `HOME` temporanea vuota.
- Due sonde mie in `W/sonda-finale/` (`sonda1.py`, `sonda2.py`), solo su `fakegh`.

Controlli chiesti dal brief, con l'esito:

| Controllo | Esito |
|---|---|
| `git diff main..HEAD --stat` su `bin/tollgate_gate/`, `skills/rules-*`, `templates/profiles/`, `templates/tollgate.toml`, `docs/profili/`, `agents/` | vuoto |
| `skills/`: cambia solo `skills/setup/SKILL.md` | sì (passo 5) |
| `apply._OPS`, busta degli eventi (`v` 1), fotografia (`v` 1) | invariati (`applier` non è nel diff; `sync` è un tipo nuovo; `queue` è un campo nuovo) |
| Strati (`test_layers`, `test_analysis_isolation`) | verdi |
| `__pycache__` tracciati | 0 |
| Nome utente, host e home della macchina nei file (`/usr/bin/grep -raF`, confronto senza stampa) | 0 file |
| Login dell'account come letterale nelle righe aggiunte dal ramo | 0 righe (resta solo dov'era già prima del ramo) |
| Nome del repo di prova nel rapporto della sonda | 0 |
| Forme di token come letterale nelle righe aggiunte | 0 |
| Id di nodo nel rapporto della sonda | nessuno (solo `<ID>` e i segnaposto) |
| `git diff --check` | pulito |

## 2. Rilievi

### F1 (important) — Doppione dopo un 500 a corpo vuoto sotto `board sync`, quando subito dopo parte lo svuotamento normale

**Dove:** `bin/tollgate_core/ghdrain.py:221` (`if force and _held_by_first_wait(...)`), `:259` (`count`), `bin/tollgate_core/ghqueue.py:235-238` (`mark_failed(count=False)` non sposta `next_at`). Frasi che oggi non corrispondono: `docs/uso/bacheche.md:271` («il tentativo dopo (che arriva dopo almeno 60 secondi)»), piano principale `:174`, progetto di C `:166`, spec rev 38 `:1670` e `:2218` («coperto in pratica dalla prima attesa di 60 s»).

**Cosa:** sotto `force` un fallimento senza stato HTTP non conta il tentativo (decisione 14) e quindi `mark_failed(count=False)` scrive solo la classe: `next_at` resta nel passato. La prima attesa di 60 s per le creazioni `check_first` (ruling «S22 sotto `force`» e I1 del Task 9) vale solo dentro un altro svuotamento `force`. Lo svuotamento normale non la guarda: trova la voce scaduta e la rimanda subito.

Il 500 a corpo vuoto, nella forma che `fakegh` gli dà (`api_500_after`: scrittura applicata, `gh` esce 1 senza stdout), è proprio un fallimento senza stato HTTP. Lo stesso vale per un timeout dopo che GitHub ha applicato la scrittura.

**La sequenza è quella normale, non un caso raro:** quando il coordinatore lancia `board sync` con Bash, il `PostToolUse` di Bash chiama `kick` subito dopo. `sonda2.py` lo mostra: 2 secondi dopo il `board sync` fallito, `kick` avvia `board drain`.

**Prova** (`W/sonda-finale/sonda1.py`, su `fakegh` con `api_500_after` sulla creazione dell'issue e `list_lag`):

```
dopo sync:  DrainResult(done=0, retry=1, ...) {'state': 'pending', 'attempts': 0, 'cls': 'transient', 'next_at_passato': True} [101]
dopo drain: DrainResult(done=1, ...)          {'state': 'done', 'attempts': 0} [101, 102]
issue col marcatore: 2
confronto senza force (drain, poi drain 5 s dopo): issue col marcatore: 1
```

Due issue con lo stesso marcatore, a 5 secondi una dall'altra. Senza `force` il difetto non c'è: lì il fallimento conta e `next_at` va a +60 s.

**Perché conta:** è il punto 3 del Review Focus (doppioni dopo un 500 a corpo vuoto). La ruling su S22 voleva chiudere proprio questo caso e lo ha chiuso solo per `board sync` seguito da `board sync`. In C4a nessun produttore mette voci in coda, quindi oggi non nasce nessun doppione vero: il danno arriva con C5 (issue delle fette) e C4b (bozze, Project, campi), che ereditano questa strada. La pagina d'uso promette all'utente i 60 secondi.

**Limite della prova:** la forma del 500 a corpo vuoto è quella di `fakegh` (S18 non è mai stato visto dal vivo). Se `gh` vero con `--include` stampasse la riga di stato anche per un 500 a corpo vuoto, quel caso conterebbe il tentativo e resterebbe scoperto solo il timeout dopo la scrittura. Il difetto del codice c'è in tutti e due i casi.

**Come correggere:** in `ghdrain._one` togliere `force and` dalla condizione, così la prima attesa vale per ogni svuotamento. Senza `force` non cambia niente per i fallimenti contati (hanno già `next_at` ≥ ultimo fallimento + 60 s). Costo: nei 60 secondi `kick` può avviare uno o due svuotatori che non fanno niente. Con questa correzione le frasi dei documenti tornano vere e non vanno toccate.

**Test che deve prima fallire** (in `tests/test_ghdrain.py`, accanto a `test_force_respects_first_wait_for_check_first`): voce `issue` in coda; `api_500_after={"POST repos/prova/flow/issues": 1}` e `list_lag=True`; `drain(at, force=True)`; `clear_log()`; `drain(at + 5 s)` senza `force`; asserire che `calls()` è vuoto e che in `open_issues` c'è una sola issue col marcatore. Oggi: chiamate fatte e due issue.

### F2 (minor, da verificare dal vivo) — Le chiamate del client `agent` non fissano github.com

**Dove:** `bin/tollgate_core/ghcli.py:139-142` e `:380` (`TOKEN_ENV_DROP` e `--hostname github.com` solo con il token), usate da `ghops._rest` e `ghops._gql` per il client `agent`.

**Cosa:** `sonda2.py` mostra che una chiamata dell'agente parte senza `--hostname` e con `GH_HOST` e `GH_DEBUG` dell'ambiente intatti. Per il token delle bacheche il problema non c'è (lì l'host è fissato). Per l'agente, con `GH_HOST` impostato a un altro host (chi usa anche GitHub Enterprise), titolo e corpo di un'issue o di un commento di un repo `github.com/…` andrebbero a quell'host, con le credenziali di quell'host. `outbound.repo_slug` accetta solo github.com (decisione 20), ma la chiamata non lo impone.

**Cosa manca per dirlo certo:** non ho provato un `gh` vero (vietato). Che `gh api` senza `--hostname` segua `GH_HOST` viene dalla pagina di `gh` citata nella spec (sezione 16). Di solito l'esito sarebbe un 404, quindi `rejected` e abbandono in circa 6 minuti; il danno vero serve un repo con lo stesso nome sull'altro host.

**Come correggere:** far passare `--hostname github.com` anche alle chiamate dell'agente fatte da `ghops` (un parametro di `ghcli.rest` e `ghcli.graphql`, senza toccare `run` e l'ambiente del gate). Test: una voce `assignee` svuotata con `GH_HOST` impostato deve avere `--hostname github.com` nell'`argv` registrato da `fakegh`. Costa poco e conviene farlo insieme a F1; se si preferisce, va tra i rinvii per C4b, da chiudere prima del primo produttore.

### F3 (minor) — `comandi.md` dice le due difese senza la riserva sul login di `gh`

**Dove:** `docs/uso/comandi.md:142`: «le difese vere sono i permessi 0600 e il solo scope `project`».

**Cosa:** `bacheche.md:267`, `limiti.md` e la spec 1.2 dicono tutti che la seconda difesa vale solo con un token fatto apposta e non con il login di `gh` (scelta dell'utente del 28/11/2026). Qui la riserva manca, ed è proprio la situazione della macchina dell'utente.

**Come correggere:** aggiungere «(solo con un token fatto apposta, non con il login di `gh`)».

### F4 (minor) — La sostituzione di una bozza subito dopo un guasto salta la prima attesa

**Dove:** `bin/tollgate_core/ghqueue.py:108-110` (la sostituzione azzera `error_class` e mette `next_at` = ora) con `ghdrain._held_by_first_wait` (`:104`, guarda `error_class`).

**Cosa:** `draft` è l'unico tipo insieme `replace` e `check_first`. Dopo un 500 su `AddDraft`, un produttore che cambia il titolo fa ripartire la voce subito, senza i 60 secondi. Diventa un doppione solo se `ProjectItems` non mostra subito una bozza appena creata, cosa che la sonda non ha guardato (S22 riguarda la lista REST delle issue). Non dimostrato.

**Come correggere:** rinvio a C4b: la sonda di C4b guarda se una bozza appena creata compare subito in `ProjectItems`; se no, la sostituzione tiene l'attesa della voce fallita.

### F5 (minor) — Un successo qualunque toglie il blocco `auth`, anche se il token delle bacheche è ancora rifiutato

**Dove:** `bin/tollgate_core/ghdrain.py:247-248`.

**Cosa:** sotto `board sync` una voce dell'agente che riesce (un commento) toglie il blocco `auth` del token delle bacheche, e viceversa. È la lettera della decisione 14 («un `board sync` che riesce»), e si ripara da solo: la prima chiamata con il token rifiutato rimette il blocco. Nel frattempo `board status` e l'avvio di sessione dicono per un momento che la coda è attiva.

**Come correggere:** rinvio a C4b: togliere `auth` solo dopo una chiamata riuscita del client `board`, `auth_agent` solo dopo una del client `agent`.

### F6 (minor) — `submit` con un `work` che non esiste solleva solo quando il filtro rifiuta

**Dove:** `bin/tollgate_core/ghqueue.py:155-158` (`record_event` con `work`), contro `:98-101` (`_enqueue` salva `work` senza guardarlo).

**Cosa:** `record_event` solleva `ValueError` per un lavoro inesistente. Con un payload accettato `submit` mette in coda; con lo stesso `work` e un payload rifiutato solleva. Lo svuotatore questo caso lo tratta già (`ghdrain._sync`). In C4a nessuno chiama `submit`.

**Come correggere:** rinvio a C4b (nota nelle interfacce): `submit` registra lo `skipped` senza lavoro quando il lavoro non c'è più, come fa `_sync`.

### F7 (minor) — Con tollgate spento (`OFF`) la coda non si svuota dagli hook, e la pagina non lo dice

**Dove:** `bin/tollgate_hooks/runner.py:229` (uscita prima di aprire il DB, quindi niente `kick`); `docs/uso/bacheche.md:76`.

**Cosa:** la pagina elenca quando lo svuotamento parte (token leggibile, una voce pronta, coda non ferma) e non dice che con `/tollgate:off` gli hook non lo avviano. Resta `board sync`.

**Come correggere:** una frase nella pagina, insieme alle altre correzioni di testo.

### Rilievi che chiedono una scelta dell'utente

Nessuno.

Per il rapporto del merge, tre domande all'utente sono già aperte e già scritte nei documenti come rinvii a C4b; non sono rilievi miei e non fermano il merge:

- gli avvisi «con l'assegnazione» (progetto 4.3, scelta dell'utente) non avvisano finché tollgate agisce con l'account dell'utente (S13);
- il token largo (login di `gh` con cinque scope, scelta del 28/11/2026): l'utente può tornare al token piccolo con la sonda di C4b;
- la domanda `scope repo` (il solo `project` basta per le issue dei repo privati?), che la sonda non ha potuto vedere.

## 3. Tabella di triage dei `minor (deferred)`

| # | Task | Rilievo | Motivo | Esito |
|---|---|---|---|---|
| 1 | 1 | `flow/gh.py:28` porta uno stderr di `gh` non redatto | È fuori dalla mappa dei file di C4a e lì non passa il token delle bacheche: una riga con `ghcli.redact` in una fetta che tocca `tollgate_flow`. | rinviato |
| 2 | 1 | Confine a sinistra di `_TOKEN_SHAPE` | Corretto nel Task 5: la forma non ha più confine a sinistra (`ghcli.py:60`). | nessuna azione |
| 3 | 1 | `call` con una tupla | Corretto nel Task 5 (`args = list(args)`, `ghcli.py:377`). | nessuna azione |
| 4 | 1 | `errors` con `remaining` 0 senza guardare lo stato | Corretto nel Task 5 (`graphql_exhausted` vuole lo stato sotto 400). | nessuna azione |
| 5 | 1 | `Reply.errors` preso anche da un corpo REST | Nessuna REST di C4a risponde 2xx con la chiave `errors`, ma una nuova di C4b o C5 che lo facesse diventerebbe `transient`: nota per chi aggiunge chiamate REST. | rinviato |
| 6 | 1 | `Secret("")` | Corretto nel Task 5 (`ValueError` alla costruzione) e `boardtoken.read` non dà mai un valore vuoto. | nessuna azione |
| 7 | 1 | `os.chmod(tmpdir)` segue un link | `tmpdir` è `<stato>/tmp`, dentro la cartella di stato dell'utente: nessun confine superato. | nessuna azione |
| 8 | 1 | Uscita di `gh` non UTF-8 | Nello svuotatore l'eccezione fa fallire la voce come `transient` e va nel registro; nei comandi dà un errore leggibile della CLI. | nessuna azione |
| 9 | 1 | `--include` solo in forma lunga | I chiamanti sono solo `graphql` e `rest`, che usano la forma lunga. | nessuna azione |
| 10 | 1 | Manca il caso `retry-after` sopra 60 | Aggiunto nel Task 5 (`test_retry_after_min_60`, caso 120). | nessuna azione |
| 11 | 1 | Test di timeout senza asserire l'avvio del figlio | Qualità di un test, nessuna garanzia toccata. | nessuna azione |
| 12 | 1 | `time.time()` diretto in `_retry_after` | Il test ha una tolleranza e non è instabile nelle corse viste. | nessuna azione |
| 13 | 2 | `CONFIRM` accetta `si`; rifiuti su flussi diversi; un pseudo-terminale creato da Bash passa `isatty` | Il più severo dei tre: la pagina dice «solo da un terminale vero» e non dichiara che un pseudo-terminale creato dal modello può sostituire o cancellare il token (mai leggerlo): una riga in «Cosa non ferma»; `si` e i flussi restano come sono. | da correggere |
| 14 | 2 | Evidenze del rosso tagliate; costo dell'uscita rapida | Il costo è stato misurato nello scan e scritto nella spec 7.1. | nessuna azione |
| 15 | 2 | `expansion_json` con bash ≤ 4.2 | Codice di prima di C4a, fuori dal ramo: va in «Dopo C» con il difetto già corretto nell'uscita rapida come modello. | rinviato |
| 16 | 2 | Strumenti che eseguono comandi fuori dal matcher | Già dichiarato nella pagina (`bacheche.md:256`). | nessuna azione |
| 17 | 2 | Taglio della lettura in byte | I token di GitHub sono ASCII; un valore non ASCII risulta «non leggibile», mai troncato. | nessuna azione |
| 18 | 2 | `resolve()` su un ciclo di collegamenti | Caso patologico che esisteva già per `home.resolve()`. | nessuna azione |
| 19 | 2 | Limite mancante: cartella reale senza il nome del file | Scritto nel Task 10 (`bacheche.md:251`) con il caso in `test_declared_limits_pass`. | nessuna azione |
| 20 | 2 | Limiti validi «quando la cartella di configurazione è vera» | Scritto nel Task 10 (`bacheche.md:245-250`). | nessuna azione |
| 21 | 2 | Cartella temporanea dei test chiamata `tollgate wrapper …` | Qualità di un test; il ramo `[ -L ]` ha i suoi casi negativi. | nessuna azione |
| 22 | 2 | Commento di testa dell'uscita rapida | Il commento a `hooks/run:75-79` nomina ormai il ramo della cartella collegata. | nessuna azione |
| 23 | 3 | `probe.py` usa `ghcli._split_response` | Accettabile in uno spike, e un test lo tiene in piedi. | nessuna azione |
| 24 | 3 | Dimensioni di `fakegh.py` e `probe.py` | Nessun difetto; dividerli è un lavoro a sé, senza guadagno per C4a. | nessuna azione |
| 25 | 3 | `fakegh` più gentile di GitHub (Task 3) | Stretto nei Task 5, 6 e 9 (client delle REST, tipi delle variabili, titolo vuoto); ciò che resta è la riga 38. | nessuna azione |
| 26 | 3 | `comandi.log` non 0600; `giro-1/` vuota | `comandi.log` nasce 0600 (`probe.py:1077-1079`); la cartella vuota è cosmetica. | nessuna azione |
| 27 | 3 | `C4DeleteProject` con `projectId` lista dà `TypeError` | La guardia nega comunque. | nessuna azione |
| 28 | 3 | Rami «già tolto» decisi dal 422 senza rilettura | Lo script si riusa nella sonda di C4b: lì la pulizia deve rileggere, o resta il controllo a mano del controller. | rinviato |
| 29 | 3 | `esiti["rate_limit"]["fact"]` riscritto | Cosmetico negli esiti di uno spike. | nessuna azione |
| 30 | 3 | `Created` non controlla i tipi | Nella sonda di C4b un `id` nullo bloccherebbe il file dei creati fino a una correzione a mano: da chiudere prima di rilanciarla. | rinviato |
| 31 | 3 | `esiti.json` illeggibile dà un traceback | Stessa ragione della riga 30: lo script si riusa in C4b. | rinviato |
| 32 | 3 | `_project_checks` non passa da `_ok` | Tocca S2 e S3, i fatti che la sonda di C4b deve rifare: da correggere prima di quella sonda. | rinviato |
| 33 | 4 | Rapporto: «GitHub non notifica le azioni del proprio account» detta come fatto | Spec e progetto di C dicono già che è la spiegazione del controller; il rapporto (`:78`) la dà ancora come fatto: una frase, in un documento che l'utente legge. | da correggere |
| 34 | 4 | «basta: no» tra virgolette | Il rapporto spiega subito da dove viene quel valore. | nessuna azione |
| 35 | 5 | Precedenza delle chiavi dei guasti di `fakegh` | Nessun test dipende dal caso ambiguo; è una riga di docstring di un finto. | nessuna azione |
| 36 | 5 | Chiave di `api_flaky` passata a `POST graphql` | Nessun test la usava. | nessuna azione |
| 37 | 5 | Parte REST di `board_viewer` | Dettaglio di un finto, senza effetto sui test del prodotto. | nessuna azione |
| 38 | 5 | Dove `fakegh` resta più gentile | Sono i fatti che la sonda di C4b deve vedere (`AddItem` con il solo `project`, forme d'errore, ritardo delle liste dei commenti); in parte già nella sezione 8. | rinviato |
| 39 | 6 | Campo senza le opzioni chieste | Già nella sezione 8 del piano principale («Un campo senza le opzioni chieste»). | rinviato |
| 40 | 6 | Corpo di una bozza normalizzato da GitHub | Già nella sezione 8 (primo punto, in fondo). | rinviato |
| 41 | 6 | Più di 100 issue tra creazione e controllo; adozione dei commenti solo su `fakegh` | Già nella sezione 8 (S22 e primo punto). | rinviato |
| 42 | 6 | I `run` non controllano i tipi | Li ferma il filtro, due volte, e lo svuotatore prende ogni eccezione. | nessuna azione |
| 43 | 6 | Firma di `set_field` e docstring | La spec 12.2 ha la firma vera e il docstring del modulo nomina gli id in `cache`. | nessuna azione |
| 44 | 6 | `field_value` crea il Project prima; opzione non testo | La spec lo dichiara; un'opzione non testo la ferma il filtro (`_value_ok`). | nessuna azione |
| 45 | 7 | `Kind` non si copia con `deepcopy` | Già nella sezione 8 e nelle interfacce. | rinviato |
| 46 | 7 | Payload illeggibile ferma il gruppo | Chiuso nei Task 8 e 9 (`ghqueue.broken`, abbandono all'inizio dello svuotamento). | nessuna azione |
| 47 | 7 | Payload vuoto letto come `{}` | `broken` tratta il payload vuoto come illeggibile (`ghqueue.py:171-172`). | nessuna azione |
| 48 | 7 | `strikes` negativo | Il Task 9 usa `max(strikes, 1)` (`ghdrain.py:95`). | nessuna azione |
| 49 | 7 | Due valori rifiutati alternati | Il costo è scritto nella spec 12.2 («La chiave e la sostituzione»). | nessuna azione |
| 50 | 8 | Chiave non dichiarata nell'evento `sync` | Scritto nelle interfacce, nella spec e nella pagina (`bacheche.md:218`). | nessuna azione |
| 51 | 8 | Scostamenti del filtro e falsi rifiuti | Spec 12.2 e pagina d'uso li elencano. | nessuna azione |
| 52 | 8 | La guardia non vede chi arriva a `ghqueue` senza importarlo | Dichiarato in spec, progetto di C e pagina: ferma una distrazione, non chi la aggira. | nessuna azione |
| 53 | 8 | Forme sorelle di `//host` | Serve GitHub vero per sapere se diventano link: sonda di C4b; la pagina dice già «forse». | rinviato |
| 54 | 8 | Falsi rifiuti nuovi | Scritti nella pagina (`bacheche.md:198-201`). | nessuna azione |
| 55 | 8 | Caratteri `Cf` che si vedono | Scritto nella pagina (`bacheche.md:217`). | nessuna azione |
| 56 | 8 | Nome utente con uno spazio | Scritto nella pagina (`bacheche.md:216`). | nessuna azione |
| 57 | 8 | Limiti senza test; `bin/tollgate` fuori dalla guardia | Il più severo: il file d'ingresso senza estensione non è tra quelli che la guardia dei produttori legge; C4b, che aggiunge i primi produttori, lo mette nell'elenco. | rinviato |
| 58 | 9 | Il `retry` di un limite consuma il «primo `retry`» | Scritto nella spec 18.4 e in `gestionale.md`. | nessuna azione |
| 59 | 9 | Uno svuotatore abbandona i tipi che non conosce | Già nella sezione 8. | rinviato |
| 60 | 9 | `GHOPS_WRITES`, timbro prima di `_spawn`, avvio a vuoto col lucchetto preso | Costi piccoli e noti: un processo che esce subito ogni 30 s. | nessuna azione |
| 61 | 9 | Tre righe vuote in `tests/test_board_cli.py` | Cosmetico; `git diff --check` è pulito. | nessuna azione |
| 62 | 9 | Evento `sync` fallito durante un limite | Serve un guasto del DB in quel punto esatto, e l'effetto è un tentativo `transient`. | nessuna azione |
| 63 | 9 | «in attesa» comprende «da riprovare» | Scritto nella pagina (`bacheche.md:139`). | nessuna azione |
| 64 | 9 | Token presente ma non leggibile e `coda attiva` | Scritto nella pagina (`bacheche.md:130`). | nessuna azione |
| 65 | 9 | Più punti (`log_error`, `killpg`, `_OFF_LINES`, rifiuti sullo stdout, motivo di blocco sconosciuto, `kick` legge il token) | I due più severi (motivo di blocco sconosciuto, `kick` che legge il valore) sono già nella sezione 8 per C4b; gli altri sono cosmetici. | rinviato |
| 66 | 10 | «da Bash passa sempre» un po' largo | L'errore è dal lato sicuro: la pagina dichiara che passa una cosa che in realtà è negata. | nessuna azione |
| 67 | 10 | Riga del registro citata senza l'ora; «avvio di sessione» due volte | `bacheche.md:53` è una frase storta che l'utente legge; si sistema insieme a `:152`. | da correggere |
| 68 | 10 | `$HOME` tra le forme di un `Read` o `Grep` | La sezione «Cosa ferma» è il contratto della protezione: `$HOME` lì vale solo per Bash (`bacheche.md:231`). | da correggere |
| 69 | 11 | Piano principale `:179`: motivo di blocco sconosciuto | La frase dice che lo svuotatore staccato lo scrive nel registro, ma `kick` torna falso e lo svuotatore non parte: dagli hook la coda si ferma in silenzio. | da correggere |
| 70 | 11 | Piano principale `:181`: «non tocca lo stato» | `set` e `remove` tolgono il blocco da un DB che c'è già: «non crea né migra il DB». | da correggere |

Conteggio: **6 da correggere, 48 nessuna azione, 16 rinviato**. Le sei «da correggere» sono tutte frasi di documenti (`bacheche.md`, rapporto della sonda, piano principale): si fanno in un solo commit di testo, con F3 e F7.

## 4. Ruling del controller e scelte «mia scelta»

Contesto solo queste, con il motivo.

- **Ruling «S22 sotto `force`» e I1 del Task 9.** Giusta, ma incompleta: protegge `board sync` seguito da `board sync` e lascia scoperto `board sync` seguito dallo svuotamento normale, che è ciò che succede a ogni `board sync` lanciato dal coordinatore (F1). Va estesa: la prima attesa vale per ogni svuotamento.
- **Ruling «sostituzione su una voce `pending` riparte subito».** Resta buona per `field_value` e `assignee`. Per `draft`, che ricontrolla prima, scavalca la prima attesa (F4). Non la cambierei ora: prima serve il fatto dalla sonda di C4b.
- **Decisione 14, «un `board sync` che riesce toglie il blocco».** Alla lettera il successo di un client toglie il blocco dell'altro (F5). Costo piccolo e si ripara da solo: da precisare in C4b.

Confermo senza riserve, dopo averle guardate nel codice: D3 (`os._exit` in ogni ramo figlio), D13 (l'hook avvia lo svuotatore e non usa la rete), D15 e I2 del Task 2 (nessun `resolve()` né `lstat` sulla cartella del token), D16 (connessione che non migra per i comandi del token), D23 (precedenze di `submit` e `summary`), I1 del Task 6 (stato nullo = rete assente solo per `transient`), I1 e I2 del Task 7 (`kept` in ogni stato, scritture solo su `pending`), I1 del Task 8 (guardia per importazione), la scelta del 28/11/2026 sul token (dell'utente: non si discute) e la «mia scelta» della decisione 6 (spento per ogni tipo, anche quelli dell'agente).

**La scelta del 28/11/2026 sul token, coerenza e onestà.** Codice, pagina d'uso, spec, progetto di C, piano principale e rapporto della sonda dicono la stessa cosa: il login di `gh` funziona, ha cinque scope, la difesa del solo `project` non vale, `board token check` avvisa ed esce 0, il file invecchia quando `gh` rinnova il login, il token piccolo resta la forma consigliata. Unica riga senza la riserva: `comandi.md:142` (F3). `board token set` avvisa per un valore che non comincia con `ghp_` e lo salva lo stesso: coerente.

## 5. Osservazioni positive

- **Il token non esce.** `Secret` senza `repr`, il valore solo nell'ambiente del figlio, `--hostname github.com` e `GH_HOST`/`GH_DEBUG` tolti quando c'è il token, `redact` su ogni messaggio di `ghcli`, nella coda e negli eventi solo la classe dell'errore. Non ho trovato un percorso in cui il valore finisce in un messaggio, in un log, in un argomento o nel registro di `fakegh`.
- **Titoli e corpi mai in una riga di comando.** Ogni chiamata passa dal file `--input` 0600 in una cartella 0700, cancellato nel `finally`; nei percorsi REST entrano solo proprietario, repo e numeri già controllati.
- **Un solo ingresso e un filtro due volte.** `submit` è l'unica porta, il filtro gira prima della coda e di nuovo prima della chiamata, e la guardia per importazione tiene l'elenco dei moduli che toccano la coda.
- **Lo svuotamento è pulito.** Lucchetto con `flock`, nessuna transazione aperta durante una chiamata, `rev` che protegge le sostituzioni, il doppio `fork` senza `Popen` né zombie: dopo 754 test non è rimasto nessun processo.
- **La suite non tocca il token vero.** In modo di test il percorso viene solo dalla variabile, e il confronto con il percorso vero non fa nemmeno un `lstat` sulla cartella del token.
- **I limiti sono detti.** La pagina d'uso elenca con esempi ciò che la protezione del file ferma e ciò che non ferma, e ciò che il filtro lascia passare; la scelta sul token largo è scritta con il suo costo.
- **Ciò che non doveva cambiare non è cambiato**, e i documenti (spec rev 38, progetto di C, piano principale) corrispondono al codice salvo le frasi segnate sopra.
