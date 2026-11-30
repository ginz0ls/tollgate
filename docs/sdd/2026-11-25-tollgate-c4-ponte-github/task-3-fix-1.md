# Task 3 — giro di correzione 1

La revisione (`task-3-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Prima della sonda vera», con le prove a secco) non ha rilievi Critical; ha tre **Important** su `spikes/c4/probe.py` e sedici minori. La sonda su GitHub vero gira **una volta sola**: per questo il controller chiede di correggere in questo giro anche i minori che toccano la riuscita o il perimetro della corsa vera. Per ognuno **prima un test che fallisce**, poi la correzione.

## Important (da correggere)

**I1. L'arresto sull'account si salta quando S20 fallisce prima del confronto** (`probe.py:399-409`, `:327`, `:752-771`). Verifica l'agente **per primo e da solo** (`Viewer` dell'agente, confronto con `ghguard.OWNER`: `ProbeStop` se diverso o se la chiamata non riesce); poi il token delle bacheche (`ProbeStop` se la sua `Viewer` non riesce o è di un altro account). Nessuna scrittura (`Ctx.rest`/`Ctx.gql` con una mutazione o un metodo non GET) parte finché i due login non sono verificati. Togli il ripiego su `OWNER` di `:327`. Test: `Viewer` a 401 (o limite di frequenza) → 0 creazioni nei dati di `fakegh`; agente di un altro account → `ProbeStop`, 0 creazioni.

**I2. Un'eccezione inattesa chiude `esegui` (e `pulisci`) a metà** (`probe.py:765-771`, `:797-802`, `:308`, `:337`). Nel ciclo dei passi e in `attempt` un `except Exception as e` che scrive `errore` con `type(e).__name__` e il messaggio passato da `_clean` (mai il traceback negli esiti) e va avanti; `KeyboardInterrupt` resta fuori; `GhError` di `ghcli.run` (S14, S15) trattato allo stesso modo. Test: una risposta di forma sbagliata (201 senza `number`) → uscita 1, tutti i fatti negli esiti, `pulisci` riuscito.

**I3. Dopo un `pulisci` incompleto, `esegui` archivia il file dei creati** (`probe.py:1102-1104`, `:1117-1129`). Rifiuta finché `pulizia.status` non è `riuscita`, con un messaggio che dice di rilanciare `pulisci`. Insieme: `pulisci` è **ripetibile**: un legame, un ramo o un Project già tolto (404, 422 «già tolto», `NOT_FOUND`) conta come tolto, oppure si rilegge; un secondo `pulisci` dopo uno interrotto o incompleto, a cose pulite, dà `riuscita`. Test: pulizia incompleta seguita da `esegui` (rifiuto); secondo `pulisci` dopo il primo (riuscita).

## Minori da correggere nello stesso giro (decisione del controller)

- m1. `ghguard`: `C4DeleteProject` solo su un id di `projects[].id` non già `deleted`.
- m2. `ghguard`: chiavi JSON duplicate nel file `--input` e in `creati.json` → negato (`object_pairs_hook`).
- m3, m4. `ghguard`: un file dei creati di forma sbagliata (`ids`, `projects`, `issues`, `pulls`, `logins` non liste, o elementi del tipo sbagliato) → negato con un motivo leggibile e la riga `RIFIUTATO` nel registro, mai un traceback.
- m5. `ghguard`: `PATCH` di issue e PR solo con `state` uguale a `closed`; `pulls/<n>` solo con un numero registrato tra le PR.
- m6. `ghwrap`: con `c4` non lancia `git remote get-url` (`repo_slug`).
- m7. `probe.pulisci`: il proprietario è sempre `ghguard.OWNER`.
- m8, m9. La bozza: i segnaposto si mettono **prima** del taglio a 300 caratteri, e i numeri registrati si sostituiscono solo dentro i valori visti (`seen`), non nelle colonne «Atteso» né nel testo fisso; il test fa partire le issue di `fakegh` da 1 (come un repo nuovo) e controlla che «uscita 1» resti.
- m10. `C4Checks` non deve far cadere S1, S2, S3, S15, S16, S17 se la supposizione su `@include` è sbagliata: due documenti distinti (uno per il repo con il `gh` dell'agente, uno per il Project con il token delle bacheche), ognuno con le sole variabili che usa, e per `status` il ripiego su `FieldByName` (già chiamato in S1). Aggiorna `PROBE_GRAPHQL`, `C4_DOCUMENTS`, `PROBE_CLIENT`, la guardia e i test di conseguenza (i nomi dei documenti della sola sonda possono crescere: dillo nel report).
- m12. A un limite di frequenza (`error_class == "rate_limit"`) la sonda **si ferma** (`ProbeStop`, con i passi rimasti `non eseguito` e il messaggio «Lancia comunque pulisci»): le istruzioni dicono che non si insiste; `retry_after_s` va negli esiti.
- m13. Tra i limiti della bozza: una creazione andata in timeout può essere stata applicata senza essere registrata (per issue e PR `pulisci` non la vede).
- m14. `comandi.log` nasce 0600; `_check_dir` rifiuta anche una cartella sotto la cartella di configurazione dell'utente (del token o di `gh`), con `Path.home` sostituita nei test.
- m15. I test che mancano: l'arresto con un altro account; la guardia con un file dei creati malformato; un percorso di `C4_PROBE_DIR` con spazi (quello vero li ha).

Non in questo giro (restano nel ledger): m11 (`ghcli._split_response` privata, accettabile in uno spike), m16 (dimensioni di `fakegh`, da valutare nel Task 5), e l'elenco «dove `fakegh` è più gentile di GitHub» (va ai Task 5, 6, 9).

## Come

- Stesse regole di `implementer-rules.md` e delle cautele del brief: NESSUN `gh` vero, nessuna rete, di `probe.py` solo `controlla` e i rifiuti senza `C4_PROBE_REAL=1`; mai il file vero del token né la sua cartella né le credenziali di `gh`; nessun valore di token stampato; nessun login come letterale (`ghguard.OWNER`); mai amend.
- Test mirati (RED poi GREEN): `python3 -B -m unittest tests.test_p4_ghguard tests.test_c4_probe tests.test_board_cli` e `python3 -B spikes/c4/probe.py controlla` (uscita 0, incollata nel report).
- Poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-3-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: sonda e guardia c4, correzioni del giro 1 di revisione (arresto sull'account, eccezioni, pulizia ripetibile)», con la riga `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- In fondo a `task-3-report.md` aggiungi «Fix round 1» (per ogni punto: cosa, test, comando, output RED e GREEN) e aggiorna «Come usa lo script il controller» se qualcosa cambia (messaggi, uscite, file).
- Rispondi poi solo con: Status, commit, una riga sui test, dubbi.
