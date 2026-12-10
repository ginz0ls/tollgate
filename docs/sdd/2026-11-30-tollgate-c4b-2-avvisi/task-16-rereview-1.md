# Task 16: ri-revisione del giro di correzione 1

Commit `8623932`, FIX_BASE `097fc06`. Ri-revisore in sola lettura. Solo documenti: due file, 7 righe cambiate (spec del nucleo `:122`, `:237`, `:267`, `:294`, `:1689`, `:1698`; progetto di C `:113`). Il piano principale non è nel diff.

Come ho lavorato: ho letto il pacchetto una volta, con un confronto a parole delle sette righe. Ogni frase toccata l'ho confrontata con il codice a `8623932` (il worktree è a quel commit, pulito; solo letture). Nessun test eseguito: nessun dubbio chiedeva una prova, il codice letto basta. Nessun `gh`, nessuna rete, nessun file segreto aperto, suite non rilanciata.

Il report: il «Fix round 1» nomina i test (`tests.test_docs`, `tests.test_manifest`, OK prima e dopo) e mostra l'uscita delle due corse della suite. La prima corsa ha un fallimento (`tests.test_ghdrain.NotifierProcessTest.test_signal_after_finished_drainer`, Python 3.13, macchina carica); la seconda è `OK` su 3.11 e 3.13, `exit 0`. Il commit non tocca `bin/` né `tests/` (verificato: due file di `docs/`), quindi il fallimento non viene dalla correzione. Le affermazioni del report sulle righe cambiate corrispondono al diff.

### Verdetti sui rilievi

**I1. `board status --json` non sceglie l'id della macchina (spec `:267`).** INDIRIZZATO. Ora: «(`boards.machine_id`, che lo sceglie e lo salva in `meta` se manca; con `--json` non lo chiama)». Codice: `bin/tollgate_core/board_cli.py:566-569`, `boards.machine_id(conn)` sta dentro `if not as_json:`. Corretti anche il dubbio e la riga dei controlli del report (`task-16-report.md:104`, `:140`).

**M1. «comando nascosto `board notify-wait`» (spec `:1698`).** INDIRIZZATO. «nascosto» non c'è più; «ha una riga in `board --help`» e «nascosta è solo l'opzione `--stamp`» sono veri (`bin/tollgate_core/cli.py:117-119`). La parte «lo avvia solo K1» è un'imprecisione nuova: vedi N1 sotto.

**M2. Gli hook del coordinatore che chiudono l'attesa senza il sì non sono nominati (spec `:1689`, `:294`).** INDIRIZZATO. Verificati uno per uno:
- `UserPromptSubmit` con `<task-notification>`: chiude. `hooks/run:20-25` lo lascia passare, `hooks/hooks.json` lo registra senza matcher, `adapter.py:16-17` dà `prompt_submit`, `runner.py:309-311` chiama `_lead_seen`, che scarta solo `agent_id` e `SubagentStop` (`runner.py:232`).
- `SessionStart` della stessa sessione: chiude. Nessuna uscita nel wrapper, `adapter.py:16` dà `session_start`, stesso percorso; `_effect_veto` legge `board_lead_seen:` della sessione del veto (`boards.py:284-286`).
- `UserPromptExpansion`: chiude, salvo `/tollgate:off` e `/tollgate:on`, che il wrapper chiude da sé (`hooks/run:115-155`, due `exit 0`).
- `PreToolUse` di `mcp__*`: chiude. Il matcher lo prende (`hooks.json`, `mcp__.*`), l'uscita rapida del wrapper vale solo per `Read|Grep` (`hooks/run:83-84`), `adapter.py:36-37` dà `pre_mcp`.
- `PostToolUse` di `mcp__*` del coordinatore: non chiude. `hooks/run:65-68` esce senza `agent_id` (e anche in Python `post_lookup` esce prima di `_lead_seen`, `runner.py:277-280`).
- `UserPromptSubmit` senza `<task-notification>`: non chiude (`hooks/run:23`).
- `Glob` e la lista delle cose da fare: non chiudono, non sono in nessun matcher di `hooks/hooks.json`.
- «vale per il testo, non per un comando con la barra»: vero, per quanto sopra.
Resta un'imprecisione nuova sulle letture nella frase di 3.2: vedi N2 sotto.

**M3. «o un `session_start`» senza «legato al lavoro» (spec `:1689`).** INDIRIZZATO. Ora «o un `session_start` legato al lavoro»; `boards.py:281-283`, `WHERE work = ?`.

**M4. Progetto di C `:113`: «o il suo ritorno» e «a ogni prompt dell'utente».** INDIRIZZATO. Ora «non la chiudono più un hook di un subagente né il suo `SubagentStop` (il `PostToolUse` di `Agent` del coordinatore, subito dopo, sì)»: `runner.py:232` scarta `SubagentStop`; `Agent` è nel matcher del `PostToolUse` e il wrapper non lo fa uscire. E «a ogni prompt dell'utente senza `<task-notification>`»: `hooks/run:20-25`. La contraddizione con «di norma alla fine del subagente» non c'è più.

**M5. Spec `:122`: «il rimedio è revocarla».** INDIRIZZATO. Ora «creare un bot nuovo, o revocare la chiave, con @BotFather (11.3, 16)». Allineato a 11.3 (`:1392`, «si crea un bot nuovo, o si revoca la chiave con @BotFather») e a `docs/uso/bacheche.md:218`; non promette più ciò che la sezione 16 mette tra i non fatti (`:2278`).

**M6. Spec `:237`: `ghcli` mancava dagli import di `telegram`.** INDIRIZZATO. L'elenco ora è `boardtoken`, `ghcli`, `ghops`, `paths`, `boardview`, `outbound`: quello di `bin/tollgate_core/telegram.py:26-29`.

### Danni nuovi nel diff della correzione

**N1 (Minor). Spec `:1698`: «lo avvia solo K1».** Non è del tutto vero: il notificatore avvia anche un suo successore, senza `--stamp`, al tetto di vita (`bin/tollgate_core/ghdrain.py:735-737`, `spawn([... "board", "notify-wait"])`). Lo dice la spec stessa otto righe sotto, in N7 (`:1706`, «avvia un successore (`_spawn`)»). Correzione: «lo avviano solo K1 e, al tetto di vita, il notificatore stesso (N7)».

**N2 (Minor). Spec `:294`: «mai … le letture, che il wrapper fa uscire prima».** «mai» è troppo forte. Un `Read` o un `Grep` del coordinatore con un percorso che nomina la cartella o i file del token (`.config/tollgate`, `board-token`, `tollgate-telegram-`) non esce dal wrapper (`hooks/run:96-97`): arriva a Python come `pre_read` (`adapter.py:11`) e in un repo attivo `_lead_seen` scrive `board_lead_seen:` (`runner.py:305-311`), quindi chiude l'attesa. Verificato con la lettura del codice, non con una prova. Correzione: «né le letture, che il wrapper fa uscire prima, salvo un `Read` o un `Grep` che nomina i file del token (7.4)». La stessa parentesi nomina `UserPromptExpansion` senza l'eccezione di `/tollgate:off` e `/tollgate:on`: non è falso («anche un»), e 12.2 la dice.

Nessun altro danno: nessuna contraddizione nuova con `docs/uso/bacheche.md` (`:147`, `:195-201`, `:218`: la pagina dice meno, non il contrario); nelle righe aggiunte nessun nome utente, host, login, percorso personale, chat id, token o chiave (cercato: 0); la riga `| **C4b` del piano principale non è toccata e ha ancora «C4b-1 unita su» (1) e non «C4b-2 unita su» (0 nel piano e nelle due spec).

### Osservazioni fuori ambito

- Spec `:1689`, frase non toccata dal giro: «non la chiudono le letture con `Read`, `Grep`, `WebFetch` o `WebSearch`, che il wrapper fa uscire prima di Python quando sono del coordinatore» ha la stessa eccezione di N2 (un `Read` o `Grep` che nomina i file del token arriva a Python). Se si corregge N2 conviene la stessa precisazione qui.
- `docs/uso/bacheche.md:256` dice ancora solo «il rimedio se la chiave esce è revocarla con @BotFather», mentre `:218` e ora la spec `:122` dicono prima «un bot nuovo». Pagina non toccata dal Task 16.
- Per la revisione finale, già segnalato dal revisore e dal report: la fine di un subagente in background (`UserPromptSubmit` con `<task-notification>`) chiude un'attesa che aspetta ancora il sì. Ora la spec lo scrive come fatto; resta da decidere se è un costo o un difetto. Lo stesso vale per `test_signal_after_finished_drainer`, che soffre il carico della macchina.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Due danni nuovi Minor (N1, N2), tutti e due precisazioni di una frase: non bloccano il task.
