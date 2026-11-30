# Task 3: ri-revisione del giro di correzione 1 (commit `a525034`, padre `09a4405`)

Ri-revisore in sola lettura. Letti: regole, revisione precedente, istruzioni del giro, report («Fix round 1» e «Come usa lo script il controller»), diff della correzione per intero (una volta). I numeri di riga sono quelli dei file al commit `a525034`.

**Evidenza dei test nel report:** RED 137 test con 13 fallimenti e 6 errori (`task-3-fix-1-red.log`, verificato), GREEN 137 `OK`; suite 4654 test `OK` su 3.11.16 e 3.13.5, `exit 0` (`suite-task-3-fix-1.log`, verificato). Non ho rilanciato la suite.

**Prove a secco mie** (copia `git archive a525034` in `/tmp/tollgate-rev-…`, resa repo, `HOME` e `TOLLGATE_STATE` temporanei, `PATH` senza `gh` vero, `python3 -B`, mai `C4_PROBE_REAL`, nessuna rete; cartella cancellata alla fine, worktree intatto):
- `probe.py controlla` in una cartella con spazi: uscita 0, 21 fatti `visto`, pulizia `riuscita`, 74 righe in `comandi.log`, 0 `RIFIUTATO`, file 0600, nessun id nella bozza.
- 48 chiamate a `ghguard.violation(..., profile="c4")` sui documenti nuovi, su `C4DeleteProject`, sulle chiavi ripetute, sulle forme del file dei creati che la sonda scrive a ogni momento della corsa, sui `PATCH`.
- 5 scenari su `fakegh`: limite di frequenza su ogni GraphQL; `pulisci` senza token dopo un `esegui` riuscito, poi con il token, due volte; il `DELETE` del ramo che risponde 422 senza cancellare; il `DELETE` del sotto-issue che risponde 500; la sequenza del modo reale `_write_wrapper` poi `_check_previous` su una cartella nuova (senza rete, con `fakegh` dietro).

### Verdetti sui rilievi

**I1. L'arresto sull'account si salta quando S20 fallisce prima del confronto.** INDIRIZZATO.
- `spikes/c4/probe.py:437-449` (`_verify_accounts`): prima la `Viewer` dell'agente, da sola, confronto con `ghguard.OWNER` (`:441`), poi il token; i login si registrano solo dopo; `ctx.verified = True` in fondo (`:449`).
- `:424-434` (`_viewer_of`): ogni fallimento (chiamata, forma, token assente) è `ProbeStop`.
- `:292-294`, `:298`, `:310`, `:342`: mutazioni GraphQL (anche `gql_raw`) e REST non GET fermate finché `verified` è falso.
- `:343-346`: tolto il ripiego su `OWNER`; senza proprietario `StepFailed`.
- Prima di S20 girano solo S21 e S14, che leggono. Verificato a secco: limite su ogni GraphQL → S20 `errore`, tutto il resto `non eseguito`, 0 issue, 0 Project.
- Test: `tests/test_c4_probe.py:395`, `:406`.

**I2. Un'eccezione inattesa chiude `esegui` e `pulisci` a metà.** INDIRIZZATO.
- `probe.py:813-819`: `StepFailed`, poi `ProbeStop`, poi `except Exception` con `<Tipo>: <messaggio>`. L'ordine è giusto: `ProbeStop` non viene inghiottito (le tre classi derivano tutte da `Exception`, nessuna dall'altra, `:113-122`). `KeyboardInterrupt` resta fuori.
- `:843-850` (`attempt`): `ProbeStop` rilanciato, il resto annotato.
- Gli esiti passano da `_clean` in `_save_esiti`; nessun traceback.
- Test: `test_c4_probe.py:427`.

**I3. Dopo un `pulisci` incompleto, `esegui` archivia il file dei creati; `pulisci` non ripetibile.** INDIRIZZATO.
- `probe.py:1220-1232` (`_check_previous`): rifiuto se `pulizia` manca o non è `riuscita`.
- Legami riletti con la loro lista (`:862-877`), Project riletti (`:856-861`), rami con `_gone` (`:836-838`, `:884`), `FindProject` non riuscita → pulizia `incompleta` (`:916`).
- Verificato a secco: `pulisci` senza token → `incompleta`, `_check_previous` rifiuta; poi `pulisci` col token due volte → `riuscita`, `riuscita`; solo allora l'archivio.
- Test: `test_c4_probe.py:453`, `:467`.
- Resta un caso minore sui rami: vedi danno nuovo n3.

**m1. `C4DeleteProject` solo su `projects[].id` non `deleted`.** INDIRIZZATO. `spikes/gh-p4/ghguard.py:715`, `:810-811`; test `tests/test_p4_ghguard.py:1362`. Verificato: Viewer, repo, campo, Project già cancellato, id assente → negati. Con una lista esce un'eccezione invece del rifiuto: danno nuovo n2.

**m2. Chiavi JSON duplicate negate.** INDIRIZZATO. `ghguard.py:648-657`, usato in `:683` e in `_c4_body`; test `:1372`. Verificato anche con il doppione annidato in `options`.

**m3, m4. File dei creati malformato negato con motivo e riga `RIFIUTATO`.** INDIRIZZATO. `ghguard.py:675-717`; l'errore è un `ValueError` che `violation` trasforma in motivo (`:386-390`), quindi `ghwrap` scrive `RIFIUTATO` ed esce 126. Test `:1385`.

**m5. `PATCH` solo `state: closed`; `pulls/<n>` solo PR registrate.** INDIRIZZATO. `ghguard.py:840-843`, `:895-898`; test `:1411`. Verificato: riapertura, chiavi in più, `state` come lista, numeri scambiati → negati.

**m6. Niente `git remote` con `c4`.** INDIRIZZATO. `spikes/gh-p4/ghwrap.py:60-62`; `slug` non serve più dopo, con `c4`. Test `:1419`.

**m7. Proprietario fisso in `pulisci`.** INDIRIZZATO. `probe.py:909-910`.

**m8. Numeri sostituiti solo nei valori visti.** INDIRIZZATO. `probe.py:954-965`, `:973-986`; l'ultima passata sul testo intero è senza numeri. Test `:483`.

**m9. Segnaposto prima del taglio.** INDIRIZZATO. `probe.py:981-982`; `_clean` non taglia più (`:215-219`). Test `:500`.

**m10. `C4Checks` diviso in due documenti, ripiego su `FieldByName`.** INDIRIZZATO. `spikes/c4/queries.py:51-58`, `:88-89`, `:110-111`; `probe.py:370-389`, `:483`; guardia `ghguard.py:812`. `status_from` negli esiti dice da dove vengono le opzioni.

**m12. Arresto a un limite di frequenza.** INDIRIZZATO. `probe.py:286-290`; verificato a secco in `esegui` e in `pulisci`. Test `:416`. L'etichetta `fact` negli esiti è sbagliata: danno nuovo n4.

**m13. Limite nella bozza.** INDIRIZZATO. `probe.py:1035-1036`; presente nella bozza generata a secco.

**m14. `comandi.log` 0600; `_check_dir` rifiuta la cartella di configurazione.** NON INDIRIZZATO per la prima metà.
- `_check_dir`: fatto (`probe.py:1101-1108`, test `:598`); si risolvono solo la cartella personale e `~/.config`.
- `comandi.log`: in modo reale `esegui` chiama `_real_setup()`, che crea il registro 0600 (`:1061-1063`), e subito dopo `_check_previous` (`:1207`), che finisce sempre in `_archive` (`:1232`). `_archive` trova il registro appena creato e lo sposta in `giro-<n>/`. La guardia lo ricrea poi alla prima chiamata, con il modo predefinito.
- Verificato a secco su una cartella nuova: dopo `_check_previous` resta `giro-1/comandi.log` vuoto, e il registro nuovo nasce 0664.
- Il test non lo vede: `controlla` non passa da `_check_previous`.
- Peso: Minor, come il rilievo d'origine. La cartella è 0700 e il registro contiene solo argomenti. `pulisci` e `rapporto` lo riportano a 0600 al loro avvio.
- Correzione: chiamare `_check_previous` prima di `_write_wrapper`, oppure creare il registro dopo l'archivio; un test che passa da `main(["esegui"])`.

**m15. Test mancanti.** INDIRIZZATO. `test_c4_probe.py:406` (altro account), `test_p4_ghguard.py:1385` (creati malformato), cartelle con spazi in `ControllaTest`, `StopsAndRobustnessTest`, `RefusalTest`.

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Il perimetro non si è allargato:
- `C4ProjectChecks`: `projectId` passa dalla regola degli id (non registrato, lista con un estraneo, `id` annidato → negati).
- `C4RepoChecks`: `owner` e `name` obbligati al repo di prova (altro repo, altro proprietario, variabili assenti → negati); un `projectId` estraneo aggiunto → negato.
- Il vecchio `C4Checks` e ogni documento non identico → negati.
- Le forme del file dei creati che la sonda scrive (assente, dopo `add_login` con `viewer` nullo, dopo `set_viewer`, a fine corsa) sono tutte ammesse.

Minor:

- **n1.** `probe.py:1207`, `:1232`: al primo `esegui` vero nasce una `giro-1/` con un `comandi.log` vuoto. È la stessa causa di m14. Innocuo, ma il controller la troverà.
- **n2.** `ghguard.py:810`: `C4DeleteProject` con `projectId` lista dà `TypeError: unhashable type` invece di un rifiuto. Nega lo stesso (traceback, nessun `execv`), ma senza motivo né riga `RIFIUTATO`. La sonda non lo produce. Basta controllare che sia una stringa.
- **n3.** `probe.py:836-838`, `:884`: per i rami «già tolto» si decide dal codice, senza rilettura. Verificato a secco: un `DELETE` che risponde 422 lasciando il ramo dà `cancellato` e pulizia `riuscita`. Su GitHub il 422 è la risposta per un ramo che non c'è più, ma lo è anche per un ramo protetto. Legami e Project invece si rileggono e non hanno il difetto (il 500 sul sotto-issue dà `rimasto` e `incompleta`). Il danno possibile è un ramo `c4-probe-1` rimasto nel repo di prova con la pulizia data per riuscita.
- **n4.** `probe.py:820-821`: `esiti["rate_limit"]["fact"]` viene riscritto a ogni passo saltato e finisce a `S18` invece del passo del limite (visto a secco: limite a S20, `fact: S18`). Il passo giusto si legge comunque dall'errore di S20.
- **n5.** `probe.py:184-186`, `:200-202` con `ghguard.py:698-708`: `Created` non controlla i tipi prima di salvare, e la guardia ora nega tutto con un file di forma sbagliata. Se GitHub rispondesse a una creazione con `id`, `node_id` o `number` nulli, il file diventerebbe inutilizzabile: ogni chiamata dopo, `pulisci` compreso, sarebbe `RIFIUTATO` fino a una correzione a mano del file. È chiuso nel senso giusto e la forma è improbabile; un controllo dei tipi in `add_issue` e `add_project` lo evita.
- **n6.** `probe.py:1224-1225`: un `esiti.json` illeggibile fa uscire `_check_previous` con un traceback (uscita 1) invece del rifiuto con uscita 2. Non archivia niente.

### Osservazioni fuori ambito

- `probe.py:375-377`, `:571-577`: `_project_checks` non passa da `_ok`. Se `C4ProjectChecks` fallisce, S2 legge `None` tre volte e scrive `kept_with_ids: true` e `lost_without_ids: true` senza averlo visto. C'era già con `C4Checks`. Se S1 dice `status_from: FieldByName`, i valori di S2 e S3 non vanno presi per buoni.
- Un'issue creata la cui risposta non si riesce a registrare (il caso del test di I2) resta aperta nel repo di prova, e `pulisci` dice `riuscita` perché non la conosce. È il limite m13, ora scritto nella bozza.
- Il `bin/gh` della sonda lancia `python3` dal `PATH` (`probe.py:1053`): invariato.

### Verdetto

**Giro di correzione:** Rilievi ancora aperti: **m14** (Minor, solo la parte `comandi.log` 0600 in `esegui` vero). Nessun danno nuovo Critical o Important.

I tre Important e gli altri minori sono indirizzati. Ciò che resta aperto non tocca il perimetro né la riuscita della corsa: la guardia `c4` regge a ogni prova fatta. La sonda vera si può lanciare con i controlli a mano qui sotto; m14 e n1-n6 possono andare nel ledger o in un giro breve, a scelta del controller.

## Prima della sonda vera

**Prima di `esegui`:**
1. `GH_TOKEN`, `GITHUB_TOKEN`, `GH_DEBUG`, `GH_HOST` assenti (solo la presenza); `gh auth status` sull'account proprietario; token delle bacheche presente. Se uno dei due account non si verifica la sonda si ferma da sola a S20 senza scrivere niente.
2. `C4_PROBE_DIR` nuova o con l'ultimo giro ripulito. Se esiste `creati.json` e la pulizia non è `riuscita`, `esegui` rifiuta con uscita 2: è voluto.
3. Subito dopo l'avvio, se si vuole il registro privato: `chmod 600 <dir>/comandi.log` (m14). La `giro-1/` con un `comandi.log` vuoto è attesa (n1).

**Durante e dopo `esegui`:**
4. Le prime tre righe devono essere S21, S14, S20 `visto`. Con S20 `errore` il resto è `non eseguito` e non c'è niente da pulire.
5. «sonda fermata al passo …» con «limite di frequenza»: aspettare i secondi di `rate_limit.retry_after_s` in `esiti.json`, poi `pulisci`. Non rilanciare `esegui`.
6. Un passo `errore` con `KeyError` o `TypeError` è una forma di GitHub diversa dal supposto: la corsa va avanti. Annotare il passo. Se è S22 o S16, guardare a mano nel repo di prova se è rimasta un'issue, una PR o un ramo non registrati.
7. In S1 guardare `status_from`: se è `FieldByName`, la lettura `C4ProjectChecks` non è riuscita e i valori di S2 e S3 non valgono.

**`pulisci`:**
8. Lanciarlo sempre, anche dopo un arresto. Serve che entrambi gli account si verifichino: con il token scaduto o assente si ferma `incompleta` senza chiudere niente, nemmeno le issue.
9. Rilanciarlo finché stampa `pulizia: riuscita; Project non registrati col prefisso: 0`. Con `?` al posto del numero la ricerca non è riuscita: rilanciare.
10. Dopo `riuscita`, una volta sola a mano (n3 e m13): nel repo di prova nessun ramo `c4-probe-1`, nessuna issue o PR aperta col titolo `prova C4`; tra i Project dell'utente nessuno col prefisso `REPO-DI-PROVA`.

**In `comandi.log`, dopo `esegui` e dopo `pulisci`:**
- nessuna riga `RIFIUTATO`. Se ce n'è una, fermarsi e capire. Tante di fila, con «file dei creati» nell'errore dei passi, sono il caso n5: correggere `creati.json` a mano, poi `pulisci`.
- solo `gh auth status`, `gh api … rate_limit`, `gh api … graphql`, `gh api … repos/<proprietario>/REPO-DI-PROVA/…`; nessun altro repo, nessun `users/`;
- tante righe quante le voci di `calls` in `esiti.json` (sommando `giro-<n>/` se c'è stato un archivio vero);
- le righe con `--hostname github.com` sono solo `rate_limit` e `graphql`;
- le righe `--method DELETE` sono solo `issues/<n>/sub_issue`, `issues/<n>/dependencies/blocked_by/<id>` e `git/refs/heads/c4-probe-1`; le `PATCH` solo su `issues/<n>` e `pulls/<n>` registrati in `creati.json`;
- nessuna mutazione prima delle due `graphql` di S20: le prime righe sono `rate_limit`, `auth status`, due `graphql`.
