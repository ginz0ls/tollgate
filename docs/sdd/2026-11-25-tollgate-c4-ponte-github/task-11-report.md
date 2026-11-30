# Task 11: report — spec rev 38, progetto di C, piano principale

Implementatore opus. Ramo `c4-ponte-github`, partito da `402f3f5`. Commit: `4d722af` «tollgate C4a: spec rev 38, progetto di C e piano principale». Solo documenti: nessun codice, nessun test toccato.

## File cambiati

- `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (rev 38)
- `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`
- `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`
- `docs/uso/limiti.md` — **toccato perché la rev 38 aggiunge una voce in 1.2** (`test_limits_match_spec_1_2`): sezione nuova «Le bacheche» con la voce «La protezione del file del token delle bacheche ferma solo le letture che lo nominano», con un link a `bacheche.md#il-file-del-token-che-cosa-ferma-la-protezione-e-che-cosa-no`. La revisione del Task 10 (in parallelo, sola lettura sul suo commit) non tocca questo file.

## Spec del nucleo, revisione 38: sezione per sezione

| Sezione | Cosa ho scritto | Da dove (decisione, ruling, fatto) | Codice che lo conferma |
|---|---|---|---|
| Riga 4 | «Revisione: **38**: …» in testa, poi «Revisione 37: …» com'era | decisione 26 | — |
| 0, «sessione viva» | `Read` e `Grep` hanno ora un matcher `PreToolUse`, uscita rapida senza Python salvo un percorso che nomina il token; `Grep` resta fuori da `PostToolUse` | decisione 10 (c), D7 | `hooks/hooks.json:6-7`; `hooks/run:80-101`; `runner.py:272` (`sessions.touch` solo se Python arriva lì) |
| 0, «file protetti» | più la cartella del token | decisione 10 (a) | `context.py:90-92` (`boardtoken.token_dir_forms()`) |
| 1.2 | limite nuovo in C4a: la protezione ferma solo le letture che nominano il file; le difese vere | decisione 10, D5, scelta utente 25/11 («non è una cassaforte»), scelta utente 28/11 (login di `gh`) | `token_file.py:1-10`, `:75-81`; pagina `docs/uso/bacheche.md` |
| 3 | paragrafo «Il ponte con GitHub negli strati»: otto file nuovi, chi importa cosa, rete solo in `board token check`/`sync`/`drain`, `_kick` importa dentro la funzione, `FINGERPRINT` | decisione 23 | `ghqueries.py` (nessun import), `ghops.py:29`, `runner.py:209-216`, `outbound.py:12-15` |
| 3.1 | due righe nuove (`board token …`; `board sync|drain|retry|status`), `queue` nella riga di `snapshot`, le due variabili di test con le regole di `token_path`, `board` in `_COORDINATOR_ONLY` | decisioni 4, 14, 17, 21, 32; D10, D15, D16, D18, D24; m4 del Task 2 (nome fisso) | `board_cli.py:72-250`; `cli.py:98-111`, `:291-313`; `paths.py:15-16`; `boardtoken.py:56-73`; `cli_calls.py:19-20`; `snapshot.py:100-111`; `ghqueue.py:338-360` |
| 3.2 | «Gli hook non usano mai la rete» resta e prende la frase su `kick` (l'hook può avviare lo svuotatore che usa la rete); `pre_read` nell'elenco chiuso degli eventi d'ingresso, in `CONTROL_EVENTS` | D13, decisione 17, decisione 10 | `runner.py:376-379`; `cli.py:386`; `model.py:7-12`; `adapter.py:10-11` |
| 7.1 | `pre_read` tra gli hook di controllo; paragrafo «Uscita rapida di `PreToolUse` per `Read` e `Grep`»: posizione (prima di `OFF` e della ricerca del repo), compressione, ramo `[ -L "$HOME/.config" ]`, misure dello scan (40 ms carico 8, 30 ms prima, 75 ms dopo la ricerca, 410 ms con Python), costo per chi ha `~/.config` collegato | D7 (con la misura di `preflight-scan.md`, sezione 0.3), ruling I2 parte `Grep` | `hooks/run:75-101` (uscita rapida), `:156-167` (`OFF` dopo) |
| 7.2 | `SessionStart`: la riga delle bacheche (testo, rimedi, quando non c'è, `compose` con un lavoro, iniezione a sé senza, blocco illeggibile); riga nuova `PreToolUse` `Read`, `Grep` → `pre_read`, `token_file`, `_TARGET_KINDS` senza `pre_read` | decisione 22, D1, D6 | `session.py:19-24`, `:42-63`, `:66-87`; `runner.py:35` |
| 7.4 | riga nuova della tabella; paragrafo «Il file del token delle bacheche»: scritture (tre forme, niente `resolve()`), `Read`/`Grep`, Bash (`_SPLIT`, `_expand`, `TOKEN_MENTION`), `TEMP_PREFIX`; «Che cosa ferma e che cosa no» con «dove tollgate è attivo», correzione del giro 2 del piano, costo | decisione 10, D5, D6, D15, D19, I2 del Task 2 | `token_file.py:23-28`, `:37-64`; `boardtoken.py:25-28`, `:42-49` |
| 11.2 | la frase «Il token per C lo definirà C» non si cancella: si dice che fino alla rev 37 c'era e che ora lo definisce C4a; paragrafo «Il token delle bacheche» (forma, percorso, client, `status`, `read` rigoroso, `Secret`, ambiente del figlio, `redact`); paragrafo «Il login di `gh` come token» (scelta utente 28/11/2026, costi) | decisioni 2, 3, 7; m1 del Task 2; D14; ruling del token della sonda | `boardtoken.py:38-49`, `:104-168`; `ghcli.py:53-60`, `:81-97`, `:134-148` |
| 11.3 | paragrafo «Token delle bacheche»: il passo 5 com'è nella skill | decisione 5, D18 | `skills/setup/SKILL.md:21-28`; `tests/test_manifest.py:601` |
| 11.4 | `[board] enabled = true` nel blocco TOML; paragrafi `[board] enabled` (con le voci già in coda che partono, `off` per ogni tipo, motivi della fotografia) e «Avviso sui valori di `[review] models`» (testo esatto dell'avviso) | decisioni 6, 27 | `config.py:19`, `:99`, `:244-251`, `:291`; `ghqueue.py:148-149`; `tests/test_config.py:92-124` |
| 12.2 | righe `gh_queue` e `meta` (`gh_block`) nella tabella; «Migrazione 8»; «La coda verso GitHub» in nove punti: ingresso, chiave e sostituzione, ordine, tentativi e abbandono, blocco, svuotamento, avvio staccato, operazioni, classi d'errore, filtro (con i canarini), file nella cartella di stato | decisioni 8, 11-20; D2, D3, D8, D9, D11, D16, D17, D22, D23; ruling I1/I2 del Task 7, sostituzione, scostamenti 1 e 4 del Task 7, payload illeggibile, I1 del Task 8, scostamenti del Task 8, S22 sotto `force` e I1 del Task 9, `field_value` con `AddItem`, I-1 del Task 6 | `db.py:207-225`; `ghqueue.py:34-40`, `:69-111`, `:132-176`, `:216-328`; `ghdrain.py:31-41`, `:99-107`, `:133-276`, `:287-337`; `ghops.py:31`, `:426-458`, `:474-490`, `:603-614`; `ghcli.py:66-70`, `:332-355`; `outbound.py:29-89`, `:172-300`; `tests/test_outbound_canaries.py:37-41` |
| 16 | blocco «Verificato in C4a, il 25-28/11/2026» (pagine con indirizzo e data, scan pre-flight, sonda: visti, dati per C4b, diversi dall'atteso) e «Non visto in C4a, per C4b» | carry «Dalla sonda»; rapporto della sonda; `fatti-verificati.md`; `preflight-scan.md` | `ghops.py:37` (`_FIELD_ABSENT`, S1); `ghcli.py:68-69` (S15, S4); `ghdrain.py:99-107` (S22); `tests/fakegh.py:77` (`list_lag`) |
| 18.4 | `data` di `sync`, quando si registra (anche il primo `retry` per `rate_limit` e `auth`), `abandoned` senza classe, `skipped` con `item` nullo da `submit`, lavoro mancante | decisione 18; m4 del Task 9 (scostamento 5); ruling «payload illeggibile» | `ghqueue.py:154-159`; `ghdrain.py:76-83`, `:164-169`, `:213-230`, `:252-276`; `events.py:23` |
| 20 | riga `| 38 |` in fondo | decisione 26 | — |

La riga `**Tipi:**` di 18.4 era già del Task 7 e non l'ho toccata.

### Ruling del ledger → sezione

| Ruling | Sezione della rev 38 (o dove, se non nella spec) |
|---|---|
| D1 | 7.2 (`SessionStart`) |
| D2 | 12.2 (tentativi e abbandono: `abandon`, `count=False`) |
| D3 | 12.2 (avvio staccato: `os._exit(127)`) |
| D4 | non nella spec: riguarda gli script di test e la sonda (`sys.dont_write_bytecode`) |
| D5 | 1.2, 7.4 |
| D6 | 7.2, 7.4 |
| D7 | 7.1 (con la misura dello scan) |
| D8 | 12.2 (classi d'errore: intestazioni in minuscolo) |
| D9 | 12.2 (migrazione 8: `test_latest_version_is_8`) |
| D10 | 3.1 (`snapshot`) |
| D11 | 12.2 (operazioni) |
| D12 | non nella spec: test del profilo della guardia |
| D13 | 3.2; progetto di C 4.4 (nota datata) |
| D14 | 11.2 |
| D15 | 3.1 (variabili di test), 7.4 |
| D16 | 3.1, 12.2 (migrazione 8) |
| D17 | 12.2 (filtro) |
| D18 | 3.1, 11.3 |
| D19 | 7.4 |
| D20 | non nella spec: costante `ghguard.OWNER` dei test |
| D21 | non nella spec: pulizia dei processi nei test |
| D22 | 12.2 (classi d'errore), 16 |
| D23 | 12.2 (ingresso) |
| D24 | 3.1 (comandi del coordinatore) |
| paralleli, revisori su copia `git archive` | non nella spec (metodo della sessione) |
| `redact` (Task 1, confine a sinistra nel Task 5) | 11.2 (forma del token, 16 caratteri) |
| I2 del Task 2 (terza forma) | 7.4 |
| minori del Task 2 (m1 lettura rigorosa, m4 nome fisso) | 11.2, 3.1 |
| I2 parte `Grep` (ramo `[ -L ]`) | 7.1 |
| minori del Task 3 | non nella spec (script della sonda) |
| repo di prova creato dal controller | non nella spec (rapporto della sonda) |
| token della sonda = login di `gh` | 11.2; progetto di C 4.4; piano principale 8 e decisione 3 |
| S1 | 16, 12.2 (via `ghops`) |
| S15 | 12.2 (classi), 16 |
| S4 e S21 | 12.2 (classi), 16; piano principale decisione 3 |
| S22 | 12.2 (operazioni, svuotamento), 16 |
| D22 chiusa | 12.2, 16 |
| parallelo ri-revisione rapporto / Task 5 | non nella spec |
| Task 5 tocca `probe.py` | 16 («corretto nel Task 5») |
| I-1 del Task 5 (chiave per operazione di `fakegh`) | non nella spec (`fakegh`) |
| minori del Task 5 | non nella spec |
| I-1 del Task 6 (stato della risposta; stato nullo solo per `transient`) | 12.2 (svuotamento) |
| `field_value` con `AddItem` | 12.2 (operazioni) |
| minori del Task 6 | 12.2 (operazioni: payload malformato `rejected`) per quanto tocca la spec |
| S22 sotto `force` (Task 9) e I1 del Task 9 | 12.2 (svuotamento), 3.1 (`board sync`) |
| parallelo revisione Task 7 / Task 6 | non nella spec |
| I1 del Task 7 (`kept` in qualunque stato) | 12.2 (chiave e sostituzione) |
| I2 del Task 7 (solo su `pending`, `ignored`, `rev` di `abandon`) | 12.2 (tentativi e abbandono) |
| sostituzione che azzera e riparte | 12.2 |
| scostamenti 1 e 4 del Task 7 (escape, `due`) | 12.2, 3.1 (`snapshot`) |
| minori del Task 7 (m8 `Kind.fields` non modificabile) | 12.2 |
| payload illeggibile (`broken`) | 12.2, 18.4 |
| I1 del Task 8 (guardia per importazione) | 12.2 (filtro, canarini); progetto di C 7 |
| scostamenti del Task 8 | 12.2 (filtro) |
| minori del Task 9 (m7, m8 parole e riga di `board sync`) | 3.1 |

### Decisioni 1-32 nella rev 38

1 → 20 (riga 38) e progetto di C; 2, 3 → 11.2; 4 → 3.1; 5 → 11.3; 6 → 11.4; 7 → 11.2; 8 → 12.2 (classi); 9 → 12.2 (operazioni: `--input`, `ghqueries`); 10 → 0, 1.2, 7.1, 7.2, 7.4; 11 → 12.2; 12-17 → 12.2; 17 anche 3.2; 18 → 18.4; 19 → 12.2 (filtro); 20 → 12.2 (ingresso); 21 → 3.1; 22 → 7.2; 23 → 3; 24, 25 → 16 (sonda); 26 → riga 4 e 20; 27 → 11.4 e piano principale 8; 28-31 → riga 38 (sono di metodo, non cambiano il comportamento); 32 → 3.1.

## Progetto di C

- **Testa (Avanzamento):** C4a eseguita il 29/11/2026, in attesa del merge, con cosa consegna; sonda riuscita con differenze; spec alla rev 38; «C3-C6 non ancora cominciate» diventa «C3, C4b, C5 e C6 non ancora cominciate».
- **4.3, avvisi (utente):** nota datata da S13 per C4b, dicendo di chi è la spiegazione (il controller; minore rinviato del Task 4 sul rapporto, riga 78) e che C4b deve scegliere un altro modo e portarlo all'utente. La frase dell'utente non è riscritta.
- **4.4, «Quando» (utente):** nota datata D13: un comando dal terminale dell'utente aspetta il primo hook o `board sync`; perché la CLI non avvia lo svuotatore. Codice: `cli.py:384-386`, `runner.py:376-379`.
- **4.4, token:** «La forma costruita in C4a»; «Nota sui permessi minimi» (D13: solo `project`, il resto dal `gh` dell'agente); «Scelta dell'utente del 28/11/2026» (login di `gh` con i costi). La frase onesta sul blocco del file c'era già.
- **7:** «Il filtro costruito in C4a» e «Il testo interno e i canarini» (con `COVERED_PRODUCERS` vuoto e `QUEUE_READERS`).
- **8:** «Spento» ha una «Correzione del 29/11/2026, mia scelta, a C4a costruita» (decisione 6: voci già in coda che partono, `off` per ogni tipo, motivi della fotografia; la riga «Spento» non è marcata utente); «La coda costruita in C4a» con i valori della decisione 13 (60 s … 24 h, 8, 3, circa 2 giorni e 8 ore), i tre blocchi, i tempi, le strategie, S22 e i due computer.
- Le scelte del 25/11/2026 (C4 in due parti, token in un file protetto) erano già scritte con la data in 4.4 e 12: non le ho riscritte.

## Piano principale

- **Testa:** «revisione 35 (36 dopo C1, 37 dopo C2, 38 dopo C4a)»; «Stato (29 novembre 2026)» con C4a eseguita, in attesa del merge (data e commit del merge li scrive il controller).
- **Sezione 2, C4a:** «sonda riuscita, con il rapporto (riuscita con differenze, 28/11/2026)»; Stato «eseguita, in attesa del merge» con i nomi del codice.
- **Sezione 2, C4b:** «Richiede» C4a unita e il rapporto; la «Consegna» comincia dalla sonda rifatta con una chiave piccola (solo `project`) per S1-S4, S15, S21 e dalla scelta di come avvisare l'utente; Stato «piano da scrivere dopo il merge di C4a».
- **Sezione 3:** righe «C4a → C4b, C5» (da `interfacce.md`, verificata sul codice: firme di `submit`, `SubmitResult`, `Kind`, `OPS`, `Op`, `repo_counts`, `viewer`, `drain`, `DrainResult`, `result`, più `KINDS` non copiabile con `deepcopy` e `BLOCK_REASONS`), «C4b → C5, C6», «C4b, C5 → C6».
- **Sezione 7, decisione 3:** nota datata: la sonda non ha potuto dire se basta il solo `project`.
- **Sezione 8:** chiusi «Da C1 (rilievo F6), per C4» e «Da C2, `[review] models` non validato», con il codice che li chiude; punto nuovo «Da C4a, per C4b» con: i fatti non visti (più i casi provati solo su `fakegh` e il corpo delle bozze normalizzato), il token largo, S22 e il doppione possibile (anche oltre 100 issue), gli avvisi, lo svuotatore che abbandona i tipi che non conosce, due computer e due bacheche, `KINDS` e `deepcopy`, un motivo di blocco nuovo (`ghqueue.BLOCK_REASONS`, che `ghqueue.block` controlla), un campo senza le opzioni chieste. In testa al punto: i minori della revisione finale li aggiunge il controller.

## Test

- **RED** (la voce nuova in 1.2 senza la voce in `limiti.md`, ripristinando `limiti.md` per la prova e poi riapplicando la modifica con `git apply`): `python3 -B -m unittest tests.test_docs` →
  `AssertionError: Items in the first set but not the second: 'la protezione del file del token delle bacheche ferma solo le letture che lo nominano' : voci della spec assenti da limiti.md` — `FAILED (failures=1)`.
- **GREEN:** `python3 -B -m unittest tests.test_docs` → `Ran 8 tests … OK`.
- Controllo delle colonne delle righe di tabella aggiunte (script nello scratchpad): tre `|` non voluti corretti (in C4a della sezione 2, nella riga «C4a → C4b, C5», nella riga 38).
- Privacy sul diff (solo conteggi, nessun valore stampato): nome utente, host (lungo e corto), login, `/home/`, `MEGA`, nome del repo di prova, forme di token: 0 righe.
- Suite: vedi «Suite» in fondo.

## Ciò che non ho potuto confermare sul codice

- Le misure di latenza (40, 30, 75, 410 ms) vengono dallo scan pre-flight (`preflight-scan.md`, sezione 0.3), non rimisurate (minore rinviato del Task 2).
- Che il nipote sopravviva a `hooks/run` viene dallo scan pre-flight a secco; dal vivo è scritto «da verificare» (16).
- I fatti delle pagine web vengono da `fatti-verificati.md` (25/11/2026): le pagine non le ho riaperte (nessuna rete).
- I fatti della sonda vengono dal rapporto e dal ledger: non ho letto gli esiti grezzi (cautela).

## Scostamenti

- **`docs/uso/limiti.md` toccato** (previsto dal brief se la 1.2 prende una voce).
- **La tabella «Le scritture verso GitHub» e le decisioni 12, 16, 19, 21 del piano di C4a** (voci del carry dei Task 6, 7, 8: riallineare `set_field`, `field_value` che aggiunge l'issue, scostamenti del filtro, `due`) stanno nel piano di C4a, che non è tra i file di questo task: non l'ho toccato. Gli stessi fatti sono nella spec rev 38, 12.2 (firma reale di `set_field`, `AddItem`, filtro, `due`) e nelle interfacce del piano principale. Se il controller vuole anche il piano di C4a riallineato, è un file in più.
- Nel piano principale il motivo di blocco nuovo va scritto in `ghqueue.BLOCK_REASONS` (la tupla che `ghqueue.block` controlla, `ghqueue.py:38`, `:288-289`), non «in `ghqueue.block`» come diceva il brief: è lo stesso punto, detto con il nome che si cambia.
- La frase «Il token per C lo definirà C» di 11.2 non è cancellata in silenzio: la riga dice che c'era fino alla rev 37.

## Autorevisione

- Ogni nome, valore e riga stampata scritti li ho controllati sul codice del ramo (riferimenti sopra). Due correzioni fatte in autorevisione: `classify` dà `rate_limit` per `errors` con `remaining` 0 solo sotto 400 (non «un 200»); `_held_by_first_wait` ha il trattino basso.
- Nessuna frase marcata «utente» riscritta: solo note datate (4.3, 4.4) e una correzione «mia scelta» (8, «Spento»).
- Repo pubblico: nessun nome utente, host, login nuovo, id, token, percorso vero; il nome del repo di prova non compare nei tre documenti.

## Dubbi

- La riga 4 e la riga 38 sono lunghe come le precedenti; se il controller preferisce una riga 38 più corta, i dettagli stanno già nelle sezioni.
- 1.2: la voce nuova è un limite «di C4a»; l'ho messa sotto un'intestazione «Limite nuovo in C4a (rev 38)», come B3-bis. Se il controller preferisce non toccare `limiti.md`, la voce si sposta da 1.2 a 7.4 (dove il contenuto c'è già) e `limiti.md` torna com'era.

## Suite

`cd <worktree> && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > W/suite-task-11.log 2>&1`, una corsa:
- Python 3.11.16: `Ran 4851 tests in 5479.285s` — `OK (skipped=16)`
- Python 3.13.5: `Ran 4851 tests in 5627.666s` — `OK (skipped=14)`
- `exit 0`; nessun «unclosed» nel log.

## Fix round 1

Rilievi di `task-11-review.md`, tutti corretti (S = spec, P = piano principale; il progetto di C non ha avuto bisogno di modifiche):
- **I1** (S 7.4): tolta dal punto «Comandi Bash» la frase sui resti; nel punto «Letture con `Read` e `Grep`» la frase del revisore: il wrapper riconosce `board-token` come testo, `token_file` nega perché il file sta nella cartella; in Bash il nome di un resto da solo non corrisponde a `TOKEN_MENTION` (`token_file.py:24`), e con la cartella di configurazione collegata un comando che nomina la cartella reale e un resto passa.
- **I2** (P 8, «Da C4a, per C4b»): voce «`kick` legge il token nel processo dell'hook» (`ghdrain.py:301`).
- m1: S2 e S3 senza chiamate, S15 fermato a metà (riga 4, 16, riga 38 di S; P 8). m2: costo con `~/.config` collegato = percorsi con `/tollgate` (anche `tollgate.toml`), dove tollgate è attivo (`hooks/run:97`). m3: «quando il wrapper la fa arrivare a Python». m4: `read` = ciò che `set` rifiuta più i non stampabili (`boardtoken.py:149-166`). m5: «chiamato/chiamate solo da `ghdrain`» (S 12.2, P 3). m6: «l'utente o il coordinatore» (S 3.1). m7: nessun confine a sinistra, `Secret` vuoto `ValueError` (`ghcli.py:57-60`, `:85-87`), regola di `retry_after_s` (`ghcli.py:357-369`). m8: la sostituzione aggiorna `work` (`ghqueue.py:108-110`), campo di un altro tipo `rejected` (`ghops.py:343-345`), `MAX_PAGES = 100` oltre `transient` (`ghops.py:35`, `:212`, `:225`). m9: fonti di `Query.viewer` e delle bozze in S 16 (da `fatti-verificati.md`). m10: `board status` e `board sync` escono con un errore (`cli.py:398` dentro il `try` di `:393`, `:611-613`), lo svuotatore lo scrive in `board-errors.log`. m11: voce «Dal checkout di sviluppo solo `board token …` non tocca lo stato» (P 8). m12: tolto il doppio «(7.4)» (S 0).

Test: `python3 -B -m unittest tests.test_docs` → `Ran 8 tests … OK`; colonne delle tabelle aggiunte ricontrollate. Suite, una corsa con le correzioni del Task 10 già nel worktree (`W/suite-task-10-11-fix-1.log`): Python 3.11.16 `Ran 4856 tests … OK (skipped=16)`, Python 3.13.5 `Ran 4856 tests … OK (skipped=14)`, `exit 0`, nessun «unclosed».

Commit: `fca7f9f` (solo gli 11 file del Task 10) «tollgate C4a: pagina d'uso delle bacheche, limiti detti com'è nel codice e correzioni del giro 1 di revisione»; `58612c8` (spec e piano principale) «tollgate C4a: spec rev 38, progetto di C e piano principale, correzioni del giro 1 di revisione». `git status --short` vuoto.
