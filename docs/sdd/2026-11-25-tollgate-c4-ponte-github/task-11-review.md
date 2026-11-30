# Task 11: revisione — spec rev 38, progetto di C, piano principale, `docs/uso/limiti.md`

Revisore Fable, sola lettura. Oggetto: le modifiche non committate del worktree (`task-11-wip.diff`, quattro file). Metodo: ogni frase aggiunta letta a parole (vista a parole del diff, costruita nello scratchpad) e confrontata con il codice del ramo a `402f3f5`, con `decisions.md`, `rulings.md`, `interfacce.md`, `fatti-verificati.md`, `preflight-scan.md`, il rapporto della sonda e `docs/uso/bacheche.md`.

Abbreviazioni: **S** = `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`; **C** = `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`; **P** = `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`. I numeri di riga sono quelli dei file modificati nel worktree.

## Aderenza

- ✅ **Step 1, riga 4 e sezione 20.** S:4 comincia con «Revisione: **38**»; S:2413 è la riga `| 38 |`, con le colonne giuste (controllo delle `|` non protette su tutte le righe di tabella aggiunte nei quattro file: nessuna differenza dall'intestazione).
- ✅ **Glossario** (S:19, S:33), **1.2** (S:121-122), **3** (S:237), **3.1** (S:264, 266-267, 274, 278), **3.2** (S:293, 298), **7.1** (S:813, 820), **7.2** (S:830, 837), **7.4** (S:871, 877-882), **11.2** (S:1353-1357), **11.3** (S:1387), **11.4** (S:1510-1511, 1540, 1542), **12.2** (S:1617-1618, 1662-1675), **16** (S:2205-2220), **18.4** (S:2331): tutte toccate, e confrontate con il codice (vedi «Controlli sul codice»).
- ✅ **Step 2, progetto di C.** Testa (C:3), 4.3 (C:101), 4.4 (C:108, 112-114), 7 (C:151-152), 8 (C:165-166). **Nessuna frase marcata «utente» riscritta**: il diff ha una sola riga modificata (C:3, l'avanzamento) e sole aggiunte altrove; le note sono datate e stanno sotto la frase che precisano (C:100 → 101, C:107 → 108, C:110-111 → 112-114); la correzione di «Spento» è marcata «mia scelta» e C:164 non è una frase dell'utente.
- ✅ **Step 3, piano principale.** Testa (P:4, P:8), righe C4a e C4b della sezione 2 (P:30-31, con la sonda rifatta come primo passo di C4b), sezione 3 (P:51-53, firme verificate sul codice), nota datata alla decisione 3 (P:131), rinvii chiusi «Da C1 (rilievo F6)» (P:158) e «Da C2, `[review] models`» (P:165), punto nuovo «Da C4a, per C4b» (P:171-180).
- ❌ **Una voce del carry manca dal piano principale**: «`kick` legge il token nel processo dell'hook» (carry «Dal Task 9», terza voce di «Cosa C4a lascia pronto per C4b»). Vedi I2.
- ✅ **`docs/uso/limiti.md`** coerente con la 1.2: stesso titolo della voce, stesso contenuto, ancora della pagina delle bacheche esistente (`## Il file del token: che cosa ferma la protezione e che cosa no`). `tests.test_docs` lanciato su una copia (`git archive HEAD` in `/tmp/tollgate-rev-…`, i quattro file copiati sopra, `git init` più un commit con `GIT_CONFIG_GLOBAL=/dev/null`, `python3 -B`): `Ran 8 tests … OK`; cartella cancellata.
- ✅ **Repo pubblico.** Nelle righe aggiunte dei quattro file: 0 occorrenze del nome utente della macchina, dell'host (lungo e corto), del login dell'account (letto da `ghguard.OWNER` senza stamparlo), di `/home/`, del nome della cartella sincronizzata, del nome del repo di prova, di prefissi di id di nodo, di forme di token. Gli indirizzi web citati in S:2209-2214 sono tutti in `fatti-verificati.md` (nessun indirizzo inventato).
- ✅ **Le 32 decisioni** sono riportate come sono diventate (12: `kept` in qualunque stato; 14: `force` e la prima attesa solo dopo `transient`; 8: «sotto 400» invece di «200»; 17: token «presente e leggibile»; 19: guardia per importazione; 3 e 10: terza forma della cartella). Vedi i Minor per tre dettagli non riportati.
- ✅ **I fatti della sonda**: visti (S5, S6, S9, S11, S12, S13, S14, S20), dati (S7, S10, S16, S17), diversi (S1 come errore a HTTP 200, S21, S22), non visti (S1-S3, S15, S4 e S21 non osservabili, S8, S18, S19) corrispondono al rapporto; conteggi 45 e 16 giusti; «17 fatti visti» giusto (8 + 4 + 3 + 2). La scelta dell'utente del 28/11/2026 sul login di `gh` c'è in S:1357, C:114, P:131, P:173, con i costi (cinque scope, difesa del solo `project` persa, file vecchio al rinnovo).
- ⚠️ **Suite completa**: il report ha «(riempito dopo la corsa)» e `suite-task-11.log` non ha ancora la riga `exit`. L'evidenza della suite manca al momento della revisione (la corsa è in corso, come dice il dispatch).
- ⚠️ **Tabella «Le scritture verso GitHub» e decisioni 12, 16, 19, 21 del piano di C4a** (voci del carry dei Task 6, 7, 8): il piano di C4a non è tra i file del task e non è stato toccato (scostamento dichiarato nel report). Gli stessi fatti sono nella spec (S:1666, 1672, 1674, S:264) con la firma reale di `set_field`. Se il piano di C4a va riallineato è una scelta del controller.
- ⚠️ **Misure di 7.1 e fatti delle pagine**: vengono da `preflight-scan.md` (righe 40-46: 40,0 / 30,5 / 74,7 / 410-427 ms) e da `fatti-verificati.md`; i numeri scritti corrispondono a quelle fonti, non sono rimisurati (detto nel report).

### Ruling del ledger che toccano la spec: mancanti o riportate in parte

Tutte le ruling D1-D24, quelle della sonda e quelle dei giri di correzione che cambiano il comportamento hanno la loro frase nella rev 38 (controllata una per una sulla tabella del report). Riportate **solo in parte**:

1. **«scostamento di `redact` (Task 1)»**: in S:1355 c'è il minimo di 16 caratteri; mancano «nessun confine a sinistra» (`ghcli.py:57-60`), il rifiuto di un `Secret` vuoto (`ghcli.py:85-87`) e la regola di `retry_after_s` della decisione 8 (`ghcli.py:357-369`: `retry-after`, altrimenti il reset meno l'ora solo con `remaining` 0, altrimenti 60, mai sotto 60). Minor m7.
2. **«minori del Task 6», M-4**: un campo che c'è già con un altro tipo è `rejected` (`ghops.py:343-345`); S:1672 dice solo il caso «stesso tipo». Minor m8.
3. **«minori del Task 7», m6**: la sostituzione aggiorna anche `work` (`ghqueue.py:108-110`); S:1666 non lo dice. Minor m8.

Non nella spec, giustamente (test, sonda, metodo): D4, D12, D20, D21, i paralleli, i revisori su copia, i minori del Task 3 e del Task 5, I-1 del Task 5, il repo di prova creato dal controller.

## Controlli sul codice (nomi, valori, righe stampate)

Confermati, con il punto del codice:

- `RETRY_DELAYS_S`, `MAX_ATTEMPTS`, `MAX_REJECTED`, `BLOCK_KEY`, `BLOCK_REASONS` (`ghqueue.py:34-38`); attese sommate 203.760 s, «circa 2 giorni e 8 ore»; abbandono all'ottavo o al terzo `rejected` (`ghqueue.py:239-247`).
- `DRAIN_BUDGET_S`, `SYNC_BUDGET_S`, `CALL_TIMEOUT_S`, `KICK_INTERVAL_S`, 3600 s, i tre file della cartella di stato (`ghdrain.py:31-41`); `WRITE_GAP_S` (`ghops.py:31`).
- `TOKEN_ENV_DROP`, `REJECTED_STATUS`, `REJECTED_GRAPHQL_TYPES`, `AUTH_GRAPHQL_TYPES`, 16 caratteri (`ghcli.py:53-69`); `classify` (`ghcli.py:332-354`), compreso «sotto 400 con `errors` e `remaining` 0».
- Colonne di `gh_queue`, stati, classi, indice, nessun `CHECK` su `kind` (`db.py:210-221`).
- Macchina a stati: `kept` con il payload uguale in qualunque stato, sostituzione con `attempts` ed `error_class` azzerati e `next_at` = ora (`ghqueue.py:96-111`); scritture solo su `pending` e `ignored` (`:216-259`); `broken` (`:165-176`); `due` come voci che partirebbero adesso (`:179-198`, `:359`).
- Blocco e `force`: `ghdrain.py:170-173`; prima attesa solo per `check_first` con classe `transient` (`:99-107`, `:221`); rete assente = stato nullo con `transient` (`:239`); conteggio (`:256-259`); blocco dal client della chiamata fallita (`:266`); primo `retry` anche per `rate_limit` e `auth` (`:274-275`).
- `submit`: ordine e firma (`ghqueue.py:132-162`); chiave ed escape (`:69-82`).
- Forma di `queue` e di `summary_without_db` (`ghqueue.py:338-360`, `snapshot.py:100-111`).
- Righe stampate dai comandi: `board_cli.py:18-19`, `:55`, `:69`, `:127`, `:130`, `:186`, `:195-196`; uscite 0 e 1 come scritto; `sì` (`:27`, `:147`).
- Riga delle bacheche all'avvio: `session.py:19-23`, `:66-77`; `compose` e l'iniezione a sé (`:42-62`); blocco illeggibile (`:80-87`).
- Protezione del file: tre forme (`boardtoken.py:42-49`, `context.py:90-92`), `TOKEN_MENTION`, `_SPLIT`, `_expand`, `CHECK` (`token_file.py:23-44`), uscita rapida e ramo `[ -L ]` (`hooks/run:80-101`, prima di `OFF` a `:156`), `_TARGET_KINDS` senza `pre_read` (`runner.py:35`, `:267-268`), `pre_read` in `_PRE` e in `CONTROL_EVENTS` (`adapter.py:10-11`, `model.py:7-12`), matcher (`hooks/hooks.json:6-7`).
- `kick`: `runner.py:209-216`, `:373-379`, `cli.py:386`, `ghdrain.py:287-337`.
- Filtro: codici, tipi, parole, `url`, `abs_path`, `home`, nomi, `control`, chiave `host`, `Cf` e tetto al doppio (`outbound.py:28-35`, `:76-92`, `:112-121`, `:169-207`, `:259-291`); `KINDS` con `keep` e `replace` (`:55-70`); `MappingProxyType` (`:47-48`); canarini (`tests/test_outbound_canaries.py:40-42`).
- Operazioni: `OPS` con client e `repeat` (`ghops.py:603-614`), `marker` (`:100-102`), firma di `set_field` (`:428-429`), `AddItem` (`:454`), `_FIELD_ABSENT` (`:37`), `issues_recent` a una pagina (`ghqueries.py:127`, `ghops.py:481`).
- Configurazione: `board.enabled` (`config.py:99`), testo dell'avviso sugli alias (`config.py:244-251`), test citati esistenti (`tests/test_config.py:99`, `:107`; `tests/test_db.py:198`; `tests/test_manifest.py:601`; `tests/test_ghops.py:165`).
- Setup: passo 5 e frase finale (`skills/setup/SKILL.md:21-28`).
- `_COORDINATOR_ONLY` con `board` (`cli_calls.py:19-20`, `:129`); `TEST_ENVS` (`paths.py:15-16`).

## Punti di forza

- La rev 38 non promette più del codice sulla protezione del file: 1.2, 7.4 e `limiti.md` dicono «ferma solo le letture che lo nominano», elencano i limiti come la pagina d'uso e dicono che con il login di `gh` la difesa del solo `project` non c'è.
- Ogni correzione nata nei giri di revisione è scritta com'è nel codice e non com'era nel piano (decisioni 8, 12, 14, 17, 19), con il costo accanto.
- I fatti della sonda sono divisi in visti, dati, diversi e non visti, e la spiegazione su S13 è attribuita al controller e non spacciata per un fatto.
- Le note nel progetto di C sono datate e separate dalle frasi dell'utente; dove il costruito differisce dalla frase dell'utente (4.3 avvisi, 4.4 «quando», 4.4 permessi) la differenza è detta e rimandata all'utente.
- Tre valori corretti in autorevisione e nomi presi dal codice (`BLOCK_REASONS` invece di «`ghqueue.block`»).

## Rilievi

### Critical

Nessuno.

### Important

**I1. S:880 (7.4, punto «Comandi Bash»): la frase sui resti delle scritture interrotte promette più del codice.**
- Frase: «I resti delle scritture interrotte si chiamano `board-token.<…>` (`TEMP_PREFIX`, ruling D19), quindi anche loro sono nominati dal testo.»
- Fatto: sta nel punto del controllo Bash, subito dopo `TOKEN_MENTION`, ma `TOKEN_MENTION` finisce con `(?:^|/)board-token$` (`token_file.py:24`): il nome `board-token.<…>` **non** corrisponde. Provato sull'espressione: `board-token.Ab12` → falso; `<cartella reale>/tollgate/board-token.Ab12` → falso; `…/.config/tollgate/board-token.x` → vero, ma per i componenti della cartella. In Bash un resto è negato solo perché il comando nomina la cartella; con la cartella di configurazione collegata `cat <cartella reale>/tollgate/board-token.<…>` passa (e il resto contiene il token). La ruling D19 dice un'altra cosa: il nome è riconosciuto **dal wrapper**, che cerca `board-token` come testo (`hooks/run:96`), e da lì `token_file` nega il `Read` o il `Grep` perché il file sta nella cartella (`token_file.py:63-65`).
- Perché Important: è una garanzia di sicurezza scritta più larga del codice, nella sezione che dichiara proprio che cosa ferma e che cosa no.
- Frase giusta (da spostare nel punto «Letture con `Read` e `Grep`»): «I resti delle scritture interrotte si chiamano `board-token.<…>` (`TEMP_PREFIX`, ruling D19): il wrapper li riconosce dal testo `board-token` e `token_file` nega il `Read` o il `Grep` perché stanno nella cartella del token. In Bash il nome di un resto da solo non corrisponde a `TOKEN_MENTION`: il comando è negato quando nomina la cartella; con la cartella di configurazione collegata, un comando che nomina la cartella reale e un resto passa (è il limite già dichiarato sotto, che vale anche per i resti).»

**I2. P:171-180 («Da C4a, per C4b»): manca la voce «`kick` legge il token nel processo dell'hook».**
- Requisito: carry «Dal Task 9», le tre voci per «Cosa C4a lascia pronto per C4b»: lo svuotatore che abbandona i tipi che non conosce (c'è, P:176), il motivo di blocco nuovo (c'è, P:179), `kick` che legge il token nel processo dell'hook (**non c'è**: nel piano principale `kick` compare solo in P:30 e P:51, senza questo fatto).
- Fatto: `ghdrain.py:301` chiama `boardtoken.read(state)` dentro `kick`, quindi il valore del token entra nel processo di ogni hook che supera le altre condizioni. La spec lo dice (S:1671), il piano principale no, ed è lì che C4b lo cerca.
- Frase da aggiungere: «**`kick` legge il token nel processo dell'hook.** Per non avviare uno svuotatore che non farebbe niente, `ghdrain.kick` chiama `boardtoken.read` (solo per sapere che il valore è leggibile, non lo passa a nessuno): il valore entra per un momento nel processo dell'hook. C4b decide se basta un controllo che non tiene il valore.»

### Minor

- **m1. S:2220, S:4, S:2413, P:172: S2, S3 e S15 detti «persi» senza distinguere.** Il rapporto della sonda distingue: S1 si è fermato dopo aver creato il Project, S2 e S3 non hanno fatto nessuna chiamata, S15 si è fermato a metà (Project creato e cancellato, lettura con l'id cancellato, tre chiamate, risposta non registrata). In S:2220 aggiungere: «(S2 e S3 senza nessuna chiamata; S15 fermato a metà, dopo tre chiamate, senza registrare la risposta)».
- **m2. S:820 (7.1), ultima frase del costo.** «Chi ha `~/.config` collegato paga circa 400 ms a ogni `Read` e `Grep` sotto una cartella che si chiama `tollgate`»: il wrapper guarda il testo `*/tollgate*` (`hooks/run:97`), quindi vale per ogni percorso con un componente che **comincia** con `tollgate` (anche `tollgate.toml` e `tollgate-x/`), e Python parte solo dove il wrapper non esce ai passi dopo (repo attivo o sessione legata). Frase giusta: «…a ogni `Read` e `Grep` di un percorso che contiene `/tollgate` (anche `tollgate.toml`), dove tollgate è attivo».
- **m3. S:879 (7.4, «Letture con `Read` e `Grep`»).** La frase descrive il controllo da solo («in una delle `path_forms`», che comprendono la forma risolta): letta da sola fa pensare che un collegamento sia coperto. Aggiungere «quando il wrapper la fa arrivare a Python (7.1): un collegamento che non nomina il token non ci arriva (sotto)».
- **m4. S:1355 (11.2), parentesi di `read`.** «non dà mai un valore che `set` rifiuterebbe (vuoto, con spazi o caratteri di controllo, …)»: `check_value` non rifiuta un carattere di controllo che non è uno spazio (`boardtoken.py:155-166`); lo rifiuta solo `read`, con `isprintable()` (`:149`). Frase giusta: «non dà mai un valore che `set` rifiuterebbe (vuoto, con spazi, oltre 255 caratteri, a grana fine) né uno con caratteri non stampabili».
- **m5. S:1672 e P:51: «`ghops`, che chiama solo `ghdrain`» / «`ghops.OPS…`, che chiama solo `ghdrain`».** In italiano si legge anche al contrario (`ghops` chiama `ghdrain`), ed è falso: `ghops` importa solo `ghcli` e `ghqueries` (`ghops.py:29`). Scrivere «chiamato solo da `ghdrain`» / «chiamate solo da `ghdrain`» (com'è in `interfacce.md`).
- **m6. S:267, colonna «chi lo chiama».** «`sync`, `retry`, `status`: l'utente»: li lancia anche il coordinatore (`board` è negato solo ai subagenti, `cli_calls.py:19-20`; decisione 17 e pagina d'uso parlano di `board sync` lanciato dal modello). Scrivere «l'utente o il coordinatore».
- **m7. S:1355 e S:1673: tre dettagli della decisione 8 e della ruling «scostamento di `redact`» non riportati.** Nessun confine a sinistra nella forma dei token; `Secret` vuoto rifiutato con `ValueError`; come si calcola `retry_after_s` (il valore che entra nella formula del blocco di S:1669). Una frase ciascuno.
- **m8. S:1666 e S:1672: due minori dei giri non riportati.** La sostituzione aggiorna anche `work`; un campo esistente di un altro tipo è `rejected`. Inoltre «si leggono per intero» ha un tetto: `MAX_PAGES = 100` pagine, oltre è `transient` (`ghops.py:35`, `:212`, `:225`).
- **m9. S:2211, riga «API dei Projects».** «Gli assegnati di una scheda bozza non ricevono notifiche» sta in una riga che cita due pagine, ma il fatto viene da una terza pagina (in `fatti-verificati.md` ha la sua riga e la sua fonte); manca anche la pagina di `Query.viewer`. Aggiungere le due fonti o togliere la frase dalla riga.
- **m10. P:179.** «`board status` solleverebbe»: la CLI prende `DbError` e stampa `tollgate: …` con uscita 1 (`cli.py:611-613`); l'avvio di sessione non dà la riga (`session.py:83-86`). Scrivere «`board status` e `board sync` escono con un errore, e lo svuotatore staccato lo scrive in `board-errors.log`».
- **m11. P:171-180: una cautela di `interfacce.md` non riportata.** «Già noto e da usare in C4b»: dal checkout di sviluppo solo `board token …` non crea né migra il DB; `board sync`, `status`, `retry` e `drain` aprono lo stato con `db.open_db` e portano uno stato vero allo schema 8 (la spec lo dice in S:267; il piano principale no). Una voce in più sotto «Da C4a, per C4b».
- **m12. S:33 («file protetti»).** Il rimando «(7.4)» ora compare due volte di seguito nella stessa cella: toglierne uno.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** i documenti corrispondono al codice quasi ovunque (costanti, firme, righe stampate, macchina a stati, blocco, filtro, sonda verificati uno per uno), ma una frase di 7.4 dà alla protezione dei resti del token una copertura che il controllo Bash non ha, e manca dal piano principale una delle tre voci per C4b chieste dal carry. Sono due correzioni di una frase ciascuna, da fare prima del commit; i dodici Minor sono precisazioni.
