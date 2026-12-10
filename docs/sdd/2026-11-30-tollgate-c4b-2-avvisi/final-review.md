# Revisione finale di C4b-2 (ramo `c4b-avvisi`, `698b4b2..8623932`)

Revisore: Fable, sola lettura. Data: 9/12/2026.

## 1. Verdetto e conteggi

**Pronto per il merge dopo le correzioni dei minori segnati «da correggere»** (sotto, sezioni 2 e 3), poi le tre corse finali della suite.

Rilievi nuovi di questa revisione: **0 critical, 0 important, 6 minor**.

Come ho verificato:

- Lettura intera di `telegram.py`, `ghqueue.py`, `boards.py`, `ghdrain.py`, di `board_cli.py` dalla riga 150, dei diff di `runner.py`, `ghops.py`, `outbound.py`, `hooks/run`, delle pagine d'uso, della skill di setup, del piano principale, del progetto di C e delle righe aggiunte alla spec (rev 40).
- Test mirati su una copia `git archive HEAD`, con `HOME` temporanea e `PYTHONWARNINGS=error::ResourceWarning`: `tests.test_notifier`, `tests.test_telegram`, `tests.test_ghdrain.NotifierProcessTest`, `tests.test_outbound_canaries`, `tests.test_wrapper`: 106 test, tutti verdi, nessun processo rimasto vivo. La suite completa non l'ho lanciata (regola del brief).
- Sonde in-process nella copia (script in `sonda-finale/`): O1, lavoro ceduto, filtro dell'avviso, Q1, comandi nello stesso messaggio.
- Controlli puliti: nessun cambiamento in `bin/tollgate_gate/`, `skills/rules-*`, `templates/`, `docs/profili/`, `agents/`, `spikes/`; di `skills/` cambia solo `skills/setup/SKILL.md`; nessun nome utente, host, `OWNER`, forma di chiave Telegram o di token GitHub nelle righe aggiunte; `api.telegram.org` solo in `telegram.py`, documenti e test; nel piano principale c'è «C4b-1 unita su», non c'è ancora «C4b-2 unita su» (giusto prima del merge).

Non verificato: il comportamento su GitHub e Telegram veri (vietato qui, è di C6); F3 è per lettura, senza sonda.

## 2. Rilievi

### I tre punti chiesti dall'incarico

**Q1 del Task 16 (minore 69): difetto da correggere, non un costo. Non serve chiedere all'utente.**
Sonda: dopo un veto (uscita 2, colonna `Aspetta te`), un `UserPromptSubmit` con `<task-notification>` riporta la colonna a `In corso` e `effect_wait` a falso. È un subagente in background che finisce: nessuno ha detto sì. La scelta dell'utente del 7/12/2026 («un'attesa la chiude solo un hook del coordinatore, non un hook di un subagente né il suo ritorno») copre già il caso: la notifica di fine di un subagente è il suo ritorno. Correggerlo applica quella scelta, non ne apre una nuova.
- Dove: `bin/tollgate_hooks/runner.py:232` (`_lead_seen`).
- Correzione: uscire anche per `hook_event == "UserPromptSubmit"`. A Python quell'evento arriva solo con `<task-notification>` (il wrapper ferma gli altri), e qualunque atto vero del coordinatore dopo scrive comunque `board_lead_seen:`.
- Test che deve prima fallire: in `tests/test_boards.py` (`HookTest`), veto, poi `UserPromptSubmit` con `<task-notification>`: la scheda resta in `Aspetta te` e `board_lead_seen:` non si scrive.
- Testi da allineare: spec `:294` e `:1689` (elencano `<task-notification>` tra ciò che chiude l'attesa), e la pagina d'uso se lo ripete.

**N1 del Task 14 (minore 60): da correggere.**
Un lavoro non rivendicato qui, con `Macchina` uguale all'id di questa macchina, cede a se stesso: niente scheda né avvisi, con il messaggio «un altro computer» che è falso. È raro (bacheche spente all'avvio, DB ripristinato) ma silenzioso.
- Dove: `bin/tollgate_core/boards.py:547-548` (`request_align` mette `machine` solo se `_claimed`) con il confronto in `ghops.align`.
- Correzione: l'id di questa macchina sempre nel payload di `align`, usato solo per il confronto; la rivendicazione resta quella di `start`/`adopt`.
- Test che deve prima fallire: `align` di un lavoro non rivendicato con `Macchina` uguale al proprio id: nessuna `other_machine`.
- Testo: togliere dalla spec `:1709` la frase «un lavoro non rivendicato qui cede anche quando `Macchina` porta l'id di questa stessa macchina».

**O1 del Task 15 (minore 58): da correggere.**
Sonda: dopo la chiusura del lavoro e 30 giorni, `summary.notify` resta `{'pending': 0, 'abandoned': 1}`; la riga d'avvio «1 avviso Telegram non mandato» torna a ogni sessione; `board retry` senza id rimette 0 voci. L'utente non ha modo di toglierla.
- Dove: `bin/tollgate_core/ghqueue.py:541-550` (`summary`).
- Correzione consigliata (la più piccola): `notify.abandoned` conta solo le voci il cui lavoro è ancora aperto (`JOIN work_items`, `phase <> 'closed'`). Un avviso perso di un lavoro chiuso non serve più a nessuno. Le alternative (`board retry` anche per `telegram`; una scadenza per età) costano di più, e la prima va contro la decisione 24.
- Test che deve prima fallire: una `notify` `abandoned` di un lavoro chiuso non entra in `summary.notify.abandoned` né nella riga d'avvio.
- Testi: risolvere la frase «da decidere nella revisione finale» (piano principale `:231`) e dire in pagina quando la riga sparisce.

**S1 del Task 16 (minore 70): da correggere, prima delle tre corse finali.**
`settle(seconds=20)` (`tests/test_ghdrain.py:2070`) e `wait_for(..., 20)` (`:2132`) sono attese massime: allargarle a 60 s (una costante sola) non costa niente quando tutto va bene. Insieme, il minore 9 (`test_hook_does_not_wait_for_drain`, `sleep_s=7` a `:1829`: 28 s sui 40 dell'attesa): basta `sleep_s=3`.

### Rilievi nuovi

**F1 (minor). La pagina d'uso dice una cosa falsa sul filtro dell'avviso.**
- Dove: `docs/uso/bacheche.md:229`: «un repo il cui nome contiene come parola il tuo nome utente o il nome del computer non riceve avvisi (dopo tre rifiuti l'avviso conta tra quelli non mandati)».
- Cosa: sonda con `Forbidden(user='mario', host='pcmario')`: `outbound.check_text(boardview.notify_text(...))` dà `[]` per `prova/mario`, `prova/mario-app`, `mario/flow` e `prova/pcmario`. `_string_codes` esenta proprietario e repo dei link `https://github.com/...`, quindi l'avviso parte, con il nome nel link.
- Perché conta: la pagina promette una protezione che non c'è. Il comportamento è coerente con la scelta dell'utente del 30/11/2026 (il nome del repo arriva a Telegram dentro il link), quindi va corretto il testo, non il codice.
- Correzione: riscrivere la frase («il nome dell'account e del repo passano sempre, dentro il link»); un test in `tests/test_outbound.py` che fissi il fatto; controllare che la spec 12.2 non ripeta la frase (nel grep non l'ho trovata).

**F2 (minor). Una `notify` già in coda di un lavoro ceduto parte lo stesso.**
- Dove: `bin/tollgate_core/boards.py:707-734` (`notify_skip` non guarda `ceded`).
- Cosa: sonda: lavoro in attesa, `notify` in coda, poi il lavoro risulta ceduto (`other_machine`); il giro del notificatore dà `sent=1`. `wait_signals` (`:634`) non ne mette di nuove, ma quella già in coda non si ferma.
- Perché conta: la decisione 25 dice che un lavoro ceduto non riceve né campi né `assignee` né `notify`. La finestra è di 2 minuti, l'effetto è un messaggio in più all'utente.
- Correzione: in `notify_skip`, `ended` se `ceded(conn, item.work)`. Test che deve prima fallire: accanto a `test_yielded_work_gets_nothing` (`tests/test_boards.py:1490`), con la `notify` messa prima della cessione.

**F3 (minor, per lettura, senza sonda). Lo stesso per un repo di un altro account.**
- Dove: `notify_skip`, come sopra; `ghdrain.py:353-361` chiude solo la voce in testa e segna il repo.
- Cosa: alla prima attesa in un repo di altri, `field_value`, `assignee` e `notify` entrano in coda insieme; lo svuotatore segna il repo come `foreign`, ma la `notify` (canale `telegram`) resta `pending` e dopo 2 minuti parte con il link a un repo di altri. Dopo, `refresh` è spento e non ne arrivano più: l'utente riceve un avviso solo, la prima volta.
- Perché conta: la decisione 18 («un repo di un altro account non riceve niente») parla delle scritture su GitHub; l'avviso non scrive sul repo, ma il comportamento è incoerente (uno sì, poi mai più).
- Correzione: in `notify_skip`, `ended` se `item.repo_key in ghqueue.foreign(conn)`; un test in `ForeignTest`. Se il controller preferisce non toccarlo ora: scriverlo come limite e rinviare a C6.

**F4 (minor). Un altro comando nello stesso messaggio chiude subito l'attesa del veto.**
- Dove: `runner._lead_seen`, `boards._effect_veto` (`boards.py:268-288`).
- Cosa: sonda: veto su `ssh a`, e 50 ms dopo il `PostToolUse` di un altro `Bash` partito nello stesso messaggio del coordinatore: colonna `In corso`. Claude lancia spesso più strumenti insieme; in quel caso la scheda non resta in `Aspetta te` e l'avviso Telegram non parte, anche se serve il sì dell'utente.
- Perché conta: è il verso opposto del limite già detto all'utente l'1/12/2026 (lì l'avviso «può partire lo stesso»; qui non parte). Nessuna scrittura sbagliata, solo un avviso mancato.
- Correzione: non c'è una correzione semplice e sicura (gli hook paralleli non hanno un ordine certo). Scriverlo come costo nella pagina (`bacheche.md:201`) e nella spec 12.2, dirlo nel rapporto del merge, e guardarlo nella prova reale di C6. Non è una scelta nuova per l'utente: è un costo da dichiarare.

**F5 (minor). `kick_notifier` non parte se l'unica voce `telegram` è illeggibile.**
- Dove: `bin/tollgate_core/ghdrain.py:784-813` con `ghqueue.next_notify`, che salta le voci illeggibili.
- Cosa: una voce `notify` con il payload rotto resta `pending` per sempre e conta in `summary.notify.pending`; nessuno la chiude.
- Perché conta: poco; serve un DB già guasto. La segno perché nessuna revisione di task la nomina.
- Correzione: rinviare a C6 insieme ai minori 32, 35 e 39 del notificatore.

**F6 (minor). `[board] enabled = false` dopo l'inizio di un'attesa non ferma la `notify` già in coda.**
- Dove: `notify_skip`, come F2.
- Cosa: è coerente con la decisione 19 (un lavoro già aperto legge la configurazione dalla sua base), quindi non è un difetto; ma la pagina non lo dice per l'avviso.
- Correzione: una frase in pagina, o nessuna azione. A scelta del controller.

### Rilievi che chiedono una scelta dell'utente

Nessuno. Q1, N1 e O1 applicano scelte già fatte (7/12/2026 per Q1; decisioni 25 e 24 per gli altri) e hanno una correzione piccola e gratuita. F4 è un costo da dire all'utente nel rapporto del merge, non una scelta.

## 3. Triage dei 73 minori del ledger

| # | Task | Rilievo | Motivo | Esito |
|---|------|---------|--------|-------|
| 1 | 9 | M1 un tipo che elenca sé stesso in `HOLD_WHILE_PENDING` resta fermo | La tabella oggi è vuota; il test lo fissa; conta quando C5 aggiunge tipi | rinviato |
| 2 | 9 | M2 eccezione in `AFTER_DONE` annulla la chiusura | Chiuso nel Task 10: test a `tests/test_ghdrain.py:1417` | nessuna azione |
| 3 | 9 | M3 nessuna guardia contro catene di `AFTER_DONE` | Chiuso nel Task 10: test a `tests/test_ghdrain.py:1438` | nessuna azione |
| 4 | 9 | M4 «una scheda ferma non trattiene l'avviso» non asserito | Chiuso nel Task 13: `test_next_notify` (`tests/test_notifier.py:449`) | nessuna azione |
| 5 | 9 | M5 commento di `episode` cita la decisione 21 | Solo un numero in due commenti; nessun effetto | nessuna azione |
| 6 | 9 | M6 espressione poco leggibile in `_due_rows` | Stile; il comportamento è coperto dai test | nessuna azione |
| 7 | 9 | M7 `summary` scrive i canali a mano | Conta solo con un terzo canale | rinviato |
| 8 | 10 | M1 `_lead_seen` importa `boards` prima del token (19 ms) | Tocca il percorso di ogni hook di controllo: va misurato, non ora | rinviato |
| 9 | 10 | M2 `test_hook_does_not_wait_for_drain` stretto sotto carico | Stessa famiglia di S1; `sleep_s=3` prima delle tre corse | da correggere |
| 10 | 10 | M3 una riga `board_lead_seen:` per sessione mai cancellata | Crescita lenta di `meta`; pulizia con le altre in C6 | rinviato |
| 11 | 10 | M4 due letture, non una, all'inizio di un'attesa | La spec rev 40 dice già «due letture» | nessuna azione |
| 12 | 10 | M5 igiene dei test (`TUID`, duplicati) | Nessun effetto sulla copertura | nessuna azione |
| 13 | 10 | M6 tipo di ritorno di `wait_signals`, lettura doppia | Stile e una `SELECT` in più | nessuna azione |
| 14 | 11 | M1 `check_chat` accettava id negativi | Chiuso nel Task 12 (`[0-9]{1,20}`, test a `tests/test_boardtoken.py:487`) | nessuna azione |
| 15 | 11 | M2 `set` accettava chiavi più corte della redazione | Chiuso nel Task 12 (`check_bot_key`) | nessuna azione |
| 16 | 11 | M3 un messaggio del token cambiato | Nessun test né pagina lo cita; il testo nuovo è giusto | nessuna azione |
| 17 | 11 | M4 `telegram_status` «attivi» senza token | Chiuso nel Task 13 | nessuna azione |
| 18 | 11 | M5 percorso d'errore di `telegram_remove` senza test | `test_telegram_remove_both` copre rifiuti e conferma; il ramo di `OSError` è di due righe e non l'ho visto coperto | nessuna azione |
| 19 | 11 | M6 asserzioni che stamperebbero un valore finto | Valori finti, costruiti nel test | nessuna azione |
| 20 | 11 | M7 `CliWiringTest.run_main` su un'altra classe | Funziona; stile | nessuna azione |
| 21 | 11 | M8 `if=<nome del file>` non negato | Limite ereditato dal token, già scritto nella spec | nessuna azione |
| 22 | 10 | M7 docstring di `_repo_card` «una volta per svuotamento» | Docstring non più esatto; va con il prossimo tocco a `ghops` (C5) | rinviato |
| 23 | 10 | M8 aiuto `waiting` duplicato nei test | Stile | nessuna azione |
| 24 | 12 | M1 U+202E letterale nel sorgente di un test | Un carattere invisibile che inverte il testo confonde chi legge il diff; basta `‮` (`tests/test_board_cli.py:801`) | da correggere |
| 25 | 12 | M2 `_shown` non toglie i surrogati | Chiunque può scrivere al bot: un messaggio con un surrogato fa finire `board telegram chat` con un traceback; aggiungere `Cs` a `board_cli.py:215`, con test | da correggere |
| 26 | 12 | M3 `UnicodeEncodeError` fuori dal contratto | Chiuso nel Task 13 | nessuna azione |
| 27 | 12 | M4 asserzioni che stampano l'URL con la chiave finta | `tests/test_telegram.py:156` già riscritta; chiave finta | nessuna azione |
| 28 | 12 | M5 errori di `getUpdates` senza rimedio | I testi giusti si scrivono dopo aver visto gli errori veri, in C6 | rinviato |
| 29 | 12 | M6 `getUpdates` dà al più 100 aggiornamenti | Limite da scrivere con il 28, dopo la prova reale | rinviato |
| 30 | 12 | M7 nessun caso sulla variabile del finto fuori dal modo di test | `tests/test_telegram.py:381` prova l'opener vero fuori dal modo di test | nessuna azione |
| 31 | 12 | M8 docstring «`ghdrain` importa il modulo» | Vero dal Task 13 | nessuna azione |
| 32 | 13 | M1 N7 riprova il lucchetto una volta sola | L'avviso aspetta il prossimo hook; costo scritto | rinviato |
| 33 | 13 | M2 `notify_wait_cmd` registra senza i segreti | La chiave si redige comunque per forma; passare i segreti vorrebbe dire leggerli in più punti | nessuna azione |
| 34 | 13 | M5 asserzione condizionata | Il caso è coperto dagli altri test del notificatore | nessuna azione |
| 35 | 13 | M6 nessuna scadenza complessiva dell'invio | Serve un server che risponde a gocce; da guardare in C6 | rinviato |
| 36 | 13 | M7 lo svuotatore con `rev=` senza test suo | `test_replaced_during_call_not_stopped` e `test_mark_failed_rev` coprono i due lati | nessuna azione |
| 37 | 13 | M8 `_lock_free` in sola lettura (NFS) | Lo stato è in una cartella locale; NFS è fuori dal perimetro | nessuna azione |
| 38 | 13 | M9 ordine TDD del Task 13 | Storia del processo; i test ci sono e sono verdi | nessuna azione |
| 39 | 13 | M10 timbro nel futuro tiene fermo K1 | Serve l'orologio tornato indietro; con F5 in C6 | rinviato |
| 40 | 13 | N1 un avviso in più a ogni riavvio con il DB guasto | Costo scritto in spec e pagina («un avviso in più»), fissato da `tests/test_docs.py` | nessuna azione |
| 41 | 13 | N2 guasto breve del DB fa perdere l'avviso | Costo scritto («puoi perdere l'avviso») | nessuna azione |
| 42 | 13 | N3 `assertIn(..., self.errors_log())` | Il registro di quel test contiene solo «DbError: guasto del DB», nessuna chiave | nessuna azione |
| 43 | 14 | M1 `claim_board` prende solo quattro tipi d'errore | Un errore inatteso ferma `start` dopo la creazione; da allargare in C5 con un test | rinviato |
| 44 | 14 | M2 `held` conta anche un `align` fallito di suo | Messaggio impreciso; un giro solo sui testi di `board align` | rinviato |
| 45 | 14 | M3 «(1 lavori)», niente senza lavori aperti | Come il 44 | rinviato |
| 46 | 14 | M4 «da guardare» senza rimedio | Come il 44; la pagina dà già i rimedi per codice | rinviato |
| 47 | 14 | M5 `BoardItems` riletto per ogni lavoro | Costo di rete da misurare su GitHub vero (C6) | rinviato |
| 48 | 14 | M6 `apply_align` di un lavoro chiuso lascia la voce | Voce morta in `meta`; pulizia con il 10 | rinviato |
| 49 | 14 | M7 `_forget_work` apre due transazioni | Prestazioni; da misurare | rinviato |
| 50 | 14 | M8 igiene dei test | Nessun effetto sulla copertura | nessuna azione |
| 51 | 14 | M9 `claim` con bacheche spente non toglie dai ceduti | Chiuso con I1 del Task 14 | nessuna azione |
| 52 | 15 | M2 confronto col sorgente più debole di un'esecuzione | Il test lega comunque pagina e codice | nessuna azione |
| 53 | 15 | M3 codici come letterali nel test | Un codice nuovo farebbe fallire altri test | nessuna azione |
| 54 | 15 | M6 manca il rimedio per «non sicuri» | L'utente resta senza sapere cosa fare; una frase in `bacheche.md:240` e nel passo 6 | da correggere |
| 55 | 15 | M8 frase su `set`/`remove`, manca `notify-wait` | Frase incompleta sui comandi che aprono il DB (`bacheche.md:476`) | da correggere |
| 56 | 15 | M9 «va solo il testo dell'avviso» | Falso per difetto: vanno anche il messaggio di prova e la lettura di `board telegram chat` (`bacheche.md:494`) | da correggere |
| 57 | 15 | M11 nomi dei due file non scritti | Quello del token c'è; due nomi in una frase | da correggere |
| 58 | 15 | O1 avviso abbandonato di un lavoro chiuso per sempre nel conto | Confermato dalla sonda; vedi sezione 2 | da correggere |
| 59 | 15 | O2 «per 1 lavori» | Con 44 e 45 | rinviato |
| 60 | 14 | N1 lavoro non rivendicato cede a se stesso | Silenzioso e con messaggio falso; vedi sezione 2 | da correggere |
| 61 | 14 | N2 `status_moved` vera scartata senza traccia | Serve una coincidenza di tre cose; da guardare con la prova a due computer (C6) | rinviato |
| 62 | 14 | N3 la voce dei ceduti resta per sempre | Portato nel Task 16 e scritto nella spec (`:1709`) | nessuna azione |
| 63 | 14 | N4 riga di 162 caratteri | Stile (`ghops.py:785`) | nessuna azione |
| 64 | 15 | N1 due aghi passano anche senza la correzione | Gli altri aghi del giro fissano le frasi | nessuna azione |
| 65 | 15 | N2 «una domanda» fa tornare la scheda | Falso: la domanda apre un'attesa sua (`bacheche.md:147`) | da correggere |
| 66 | 15 | N3 quale bacheca doppia cancellare | Azione irreversibile: va detta dritta (`bacheche.md:291`) | da correggere |
| 67 | 15 | N4 «con le bacheche accese» | Condizione sbagliata in `bacheche.md:266` | da correggere |
| 68 | 16 | P1 forma di `board_refused:` nel piano di C4b | Il piano è storia; spec e docstring sono giusti | nessuna azione |
| 69 | 16 | Q1 `<task-notification>` chiude l'attesa | Difetto contro la scelta del 7/12/2026; vedi sezione 2 | da correggere |
| 70 | 16 | S1 `settle` a 20 s | Già fallito una volta; vedi sezione 2 | da correggere |
| 71 | 16 | R1 «lo avvia solo K1» | Falso: lo riavvia anche il notificatore (N7); una frase della spec (`:1698`) | da correggere |
| 72 | 16 | R2 «mai le letture» | Falso per le letture che nominano la cartella o i file del token; spec `:294` e `:1689` | da correggere |
| 73 | 16 | R3 «revocarla con @BotFather» | Incoerente con `bacheche.md:218` e la spec (`bacheche.md:256`) | da correggere |

Totali: 17 da correggere, 37 nessuna azione, 19 rinviato.

## 4. Ruling del controller

Non ne contesto nessuna. D1, D1 bis e la ruling rovesciata del Task 15 (una risposta solo in chat non chiude l'attesa) sono coerenti con il codice e con `tests/test_wrapper.py`. Due note, non contestazioni:

- La nota del 9/12/2026 del progetto di C (`:113`) e la spec elencano tra gli hook che chiudono l'attesa anche il `UserPromptSubmit` con `<task-notification>`: con la correzione di Q1 quelle frasi cambiano.
- Il minore 62 («portato nel Task 16») è chiuso solo come testo: la voce `other_machine` di un lavoro ceduto e poi chiuso resta in `meta`. Va bene così per ora; la pulizia è rinviata con il 10 e il 48.

## 5. Osservazioni positive

- `telegram.py` solleva `TelegramError` a testo fisso fuori dagli `except`: né l'URL né la chiave possono uscire in un messaggio o in un traceback concatenato.
- I segreti stanno in file separati con lo stesso `SecretSpec` del token: una sola implementazione dei controlli di sicurezza del file.
- I due canali della coda sono separati davvero: `retry` senza id tocca solo `github`, i conti di `summary` non si mescolano.
- Il «prima» dell'assegnazione si legge e si salva prima di scrivere: un utente già assegnato da sé resta assegnato.
- Tutti i test che toccano Telegram nel processo stanno sotto `no_network()`; i test con processi veri fermano per gruppo dal PID del lucchetto, mai per nome.
- I costi accettati sono scritti nella pagina d'uso e fissati da aghi in `tests/test_docs.py`.
