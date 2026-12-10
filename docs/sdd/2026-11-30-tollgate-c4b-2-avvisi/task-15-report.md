# Task 15 (parte 2): pagine d'uso degli avvisi e passo 6 di setup — report

Implementatore: opus (impl-t15). BASE 7939c65, ramo `c4b-avvisi`.

## Cosa ho fatto

- `docs/uso/bacheche.md`
  - Introduzione: avvisi, Telegram, più computer.
  - `Aspettano te`: tolta «fino a C4b-2 tollgate non assegna…»; ora conta anche le issue assegnate da tollgate durante un'attesa.
  - Campi della scheda: `Macchina` (codice di otto caratteri casuale, mai il nome del computer). D3: «i dieci campi» → «gli undici campi», con il caso dei lavori aperti prima dell'aggiornamento (senza `Macchina` finché non avviati o adottati).
  - «Quando la scheda resta indietro»: tolta la riga «Fino a C4b-2 … si scrivono sopra la stessa scheda» (ora rimanda a «Più computer e l'allineamento»); la riga di Esc dice dell'issue assegnata e dell'avviso; la riga del veto degli effetti rovesciata (D1 e D1 bis): un comando fermato da un subagente tiene l'attesa finché il coordinatore non riprende, di norma alla fine del subagente; costo nuovo scritto.
  - Sezioni nuove: «Gli avvisi» (l'issue assegnata e il «torna com'era», i due eventi nella storia dell'issue, i 2 minuti, `board notify-wait` e i 10 minuti, l'ora di vita, i blocchi di GitHub che non fermano gli avvisi, i casi in cui l'avviso non parte o parte due volte, compresi i costi N1 e N2 del giro di correzione del Task 13, Esc, il comando da approvare, Telegram acceso a metà attesa, nessun avviso senza token o con `enabled = false`); «Telegram» (facoltativo, i cinque passi presi da «Cosa prepara l'utente», «Non incollare mai la chiave nella chat di Claude», il testo del messaggio, il nome del repo nel link, il filtro, `board telegram status` con tutte le righe del codice, `remove`, i casi rari: bot usato da un altro programma, altri che scrivono al bot, proxy e `api.telegram.org`; la protezione dei due file, che non è una cassaforte); «Più computer e l'allineamento» (chi possiede un lavoro, `questa macchina`, cedere, i lavori aperti prima dell'aggiornamento, i costi della decisione 25, la tabella dei sei codici con «sistemata» / «da guardare»).
  - Avvio di sessione: le righe con gli avvisi non mandati e le differenze, e l'ordine dei rimedi.
  - Comandi: `board status` (righe nuove: `questa macchina`, la riga di Telegram, avvisi non mandati, differenze; le voci di Telegram non contano in `voci in attesa`/`abbandonate`); `board retry` senza `--id` non tocca gli avvisi; `### board align` (uscite e codici d'uscita, dal codice); `### board telegram set, chat, status, remove`; `### board notify-wait`; i file `board-notify.lock|stamp|exit`; `board-errors.log` con il notificatore e la redazione di chiave e chat; quali comandi toccano il DB (`align` sì, `telegram` no); «Cosa esce dalla macchina» con Telegram; la protezione vale anche per i due file di Telegram.
- `docs/uso/gestionale.md`: `sync` con i tipi `assignee`, `align`, `notify`, i motivi `ended`, `stale`, `no_telegram` e `differences` (`{"code", "action"}`, `fixed`/`reported`); `queue.notify` (`pending`, `abandoned`), e che gli altri contatori sono solo del canale GitHub (D14).
- `docs/uso/comandi.md`: `/tollgate:setup` lancia due comandi (`board token status`, `board telegram status`) e rimanda alla sezione «Telegram»; i quattro comandi `board telegram …`; `board align` nell'elenco della CLI; una frase su assegnazione, avvisi, più computer e i due processi automatici.
- `skills/setup/SKILL.md`: passo 6 (`<programma> board telegram status`; con spenti o non sicuri, facoltativo, rimando a «Telegram» di `docs/uso/bacheche.md`, nessun altro comando eseguito; `board telegram set` e `chat` scritti senza `<programma>`; con il token mancante prima il passo 5; «Non incollare mai la chiave nella chat di Claude»); frase finale nuova alla lettera.
- `tests/test_docs.py`: tolto `test_boards_page_part1_only`; da `test_boards_page` tolti i due aghi della parte 1; nuovi `test_boards_page_part2` (aghi del brief e dei costi, frasi vecchie assenti, `gestionale.md` e `comandi.md`) e `test_boards_page_lines_match_code` (ogni ramo di `board_cli._telegram_line` con `boardtoken.status` finto, `TELEGRAM_ON`, `CHAT_TEST_TEXT`, `boardview.notify_text` per i due motivi, `session.queue_line` per avvisi e differenze, e le righe di `board status`/`board align` cercate sia nel sorgente di `board_cli.py` sia nella pagina); `test_boards_page_effect_wait_subagent` rovesciato (D1).
- `tests/test_manifest.py`: `test_setup_skill_runs_only_token_status` → `test_setup_skill_runs_only_status_commands` (ammette `board telegram status`, vuole il passo 6, la frase finale nuova e che la vecchia sia sparita).

## TDD

RED (`W/task-15-red.log`): `python3 -B -m unittest tests.test_docs tests.test_manifest` → `FAILED (failures=69)`, exit 1: tutti gli aghi nuovi, le righe del codice, il test rovesciato del subagente e il test di setup.

GREEN (`W/task-15-green.log`): gli stessi due moduli con `python3.11` e `python3` → `Ran 81 tests … OK`, exit 0 tutte e due.

`claude plugin validate --strict .`: esce con 1 come `main`; ho confrontato l'uscita con quella di una copia `git archive main` in una cartella temporanea: identica salvo i percorsi (un avviso `bin/`, `ICON_MISSING`, il consiglio sul README). Nessun avviso nuovo.

Suite: vedi in fondo.

## Scostamenti dal brief e perché

1. **«rispondi solo in chat … l'avviso può partire lo stesso» non è vero col codice di HEAD.** Con D1 un hook del coordinatore dopo il veto lo supera (`boards._effect_veto`, `board_lead_seen:` scritto da `runner._lead_seen` per ogni hook senza `agent_id` che non è `SubagentStop`). Il messaggio dell'utente in chat è un `UserPromptSubmit` del coordinatore: chiude l'attesa. L'ho verificato con una prova usa e getta nello scratchpad (sottoclasse di `tests.test_boards.HookTest`, poi cancellata): dopo un veto del coordinatore, un `UserPromptSubmit` porta la scheda a `In corso` e scrive `board_lead_seen` con la sua ora. Le letture invece non la chiudono: `PostToolUse` di Read/Grep/WebFetch è `post_lookup` ed esce prima di `_lead_seen` (`runner.py`, ramo `post_lookup`), e nella prova un `PreToolUse` di Read non ha cambiato l'ora; nell'uso vero il wrapper `hooks/run` esce senza Python per un Read che non nomina i file segreti. Quindi la pagina dice: con sole letture dopo lo stop l'attesa resta e l'avviso parte (come chiede il brief); se rispondi solo in chat senza approvare, la tua risposta chiude l'attesa: scheda in `In corso`, issue tolta, avviso che non parte (o già partito dopo 2 minuti), anche se il comando aspetta ancora il tuo sì. L'ago `rispondi solo in chat` c'è, con il contenuto vero. Anche la vecchia riga della parte 1 («o tu rispondi in chat senza approvare e lui si ferma, la scheda resta in `Aspetta te`») era diventata falsa con D1, ed è corretta. Da guardare per il Task 16 (spec 12.2).
2. Le righe nuove di `board status` e `board align` sono f-string dentro le funzioni: il test le confronta con il sorgente di `board_cli.py` (frammento esatto) e con la pagina (forma con i segnaposto), invece di eseguire `align` con GitHub finto. `_telegram_line`, `notify_text` e `session.queue_line` invece si chiamano davvero.
3. I nomi dei due file di Telegram non sono scritti per intero nelle pagine (la guardia nega Bash e `grep` che li nominano): la pagina dice «due file accanto al token, nella stessa cartella `~/.config/tollgate/`».

## Autorevisione

- Ogni fatto della pagina l'ho preso dal codice a HEAD: tempi (`NOTIFY_TIMES = (120, 5, 600, 3600)`, `NOTIFY_STALE_S`, `NOTIFY_MAX_FAILURES`), uscite del notificatore (`none`, `life`, `no_token`, `errors`), `kick_notifier` (senza blocchi di GitHub, solo con token, avvio anche dopo `telegram remove` per chiudere le voci scadute), `wait_signals` (avviso solo con Telegram attivo all'inizio dell'attesa, niente per un lavoro ceduto, anche per i lavori piccoli e con `project_board = false`), `notify_skip`, `_run_notify` (filtro → `rejected`, tre rifiuti → abbandono), `align` (codici d'uscita), `ghops.align` (codici), `boards.claim` (chiamato da `start`, ripresa compresa, e `adopt`).
- Le attese dei tentativi: con 60 s e 5 min il terzo tentativo cadrebbe oltre i 30 minuti, quindi la pagina non promette il terzo.
- Nessun nome utente, host, login, chat id, token o chiave; nessun testo di terzi.
- Nessun file fuori dai Files del brief; niente in `bin/`.

## Dubbi

- Lo scostamento 1 cambia il senso di una frase che il brief dava come contenuto: se il controller voleva che la risposta in chat **non** chiudesse l'attesa, è il codice (D1) a doverlo dire, non la pagina.
- «Su un altro computer … il bot può essere lo stesso»: `board telegram chat` chiama `getUpdates` senza `offset`, quindi non conferma gli aggiornamenti e un secondo computer vede ancora il messaggio; la tenuta degli aggiornamenti per 24 ore è un fatto di Telegram che non ho verificato in questa sessione (niente rete).

## Suite e commit

`cd <worktree> && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > W/suite-task-15.log 2>&1` (in background, poi il ciclo `until`):

- Python 3.11.16: `Ran 5133 tests in 2926.826s`, `OK (skipped=16)`
- Python 3.13.5: `Ran 5133 tests in 2950.664s`, `OK (skipped=14)`
- `exit 0`, nessun «unclosed».

Commit `f877c93` «tollgate C4b-2: pagine d'uso degli avvisi e di Telegram, passo 6 di setup». File: `docs/uso/bacheche.md`, `docs/uso/comandi.md`, `docs/uso/gestionale.md`, `skills/setup/SKILL.md`, `tests/test_docs.py`, `tests/test_manifest.py`.

## Fix round 1

Base a6b13f0 (con la correzione del Task 14). Toccati solo `docs/uso/bacheche.md` e `tests/test_docs.py`.

### Cosa è cambiato

- **I1** (scostamento 1 respinto): righe del veto in «Quando la scheda resta indietro» e in «Quando l'avviso non parte»: la risposta solo in chat da sola non chiude l'attesa (nell'uso vero `hooks/run` esce prima di Python per un `UserPromptSubmit` senza `<task-notification>`, quindi `board_lead_seen:` non si scrive; la mia prova chiamava `run_hook` e saltava il wrapper). L'attesa la chiude il primo comando o atto di Claude (Bash, modifica, subagente, domanda) o il sì dell'utente; con sole letture o solo testo resta e l'avviso può partire lo stesso. Rimesso il senso della riga della parte 1.
- **M1**: ago `cede` → `quel computer cede`.
- **M4** (sul codice a a6b13f0): un computer cede al suo prossimo allineamento anche senza aver mai avviato o adottato il lavoro; il controllo di `start`/`adopt` parte dopo la scheda nuova, quindi lì trova il proprio codice; per far smettere il vecchio computer, `<programma> board align` lanciato lì; due computer si scrivono sopra solo finché nessuno dei due ha avviato o adottato il lavoro dopo l'aggiornamento; vale anche per un lavoro avviato con le bacheche spente; `Macchina` vuota resta non una differenza.
- **M5**: cosa fare per `issue_closed` (riapri l'issue o chiudi il lavoro), `other_machine` e `duplicate_board`; la riga sparisce con un altro allineamento che non la trova più o alla chiusura del lavoro; `board status` le elenca soltanto.
- **M7**: «Se il comando fermato l'ha lanciato un subagente» anche nella riga degli avvisi.
- **M10**: forma singolare `1 differenza da guardare` (e un caso in più di `session.queue_line` nel test); «nessuna differenza» solo se almeno un allineamento è riuscito; la riga `bacheche spente per questo repo` scritta per intero, anche per un repo di un altro account o non su github.com (`boards.board_on`).

### Test

`tests/test_docs.py`: in `test_boards_page_part2` aghi nuovi (`può partire lo stesso`, `da sola non chiude l'attesa`, `Se il comando fermato l'ha lanciato un subagente`, `quel computer cede`, `lancia lì \`<programma> board align\``, `anche se non l'aveva mai avviato`, `riapri l'issue`, `chiudi il lavoro`, `alla chiusura del lavoro`, `almeno un allineamento è riuscito`, …) e due `assertFalse` a testo fisso («la tua risposta chiude l'attesa», «Se il comando l'ha fermato un subagente»); in `test_boards_page_lines_match_code` il caso di una sola differenza; in `test_boards_page_effect_wait_subagent` `rispondi solo in chat` e `da sola non chiude l'attesa` nella riga del veto.

- RED `W/task-15-fix-1-red.log`: `python3 -B -m unittest tests.test_docs tests.test_manifest` → `FAILED (failures=10)`, exit 1.
- GREEN `W/task-15-fix-1-green.log`: gli stessi con `python3.11` e `python3` → `Ran 81 tests … OK`, exit 0 tutte e due.
- Suite `W/suite-task-15-fix-1.log`: Python 3.11.16 `Ran 5136 tests` `OK (skipped=16)`; Python 3.13.5 `Ran 5136 tests` `OK (skipped=14)`; `exit 0`, nessun «unclosed».

Commit: vedi `git log` (oggetto «tollgate C4b-2: correzioni della revisione del Task 15 (risposta in chat, cessione, differenze da guardare)»).
