# Ri-revisione del giro di correzione della revisione finale di C4b-2 (`8623932..a7ca1ea`)

Revisore: Fable, sola lettura. Data: 9/12/2026.

Come ho verificato: lettura del diff `review-8623932..a7ca1ea.diff` (una volta, con un confronto parola per parola delle righe lunghe di spec e pagina), del report, dei log RED e GREEN e del log della suite; lettura del codice di `a7ca1ea` da una copia `git archive` in `/tmp/tollgate-rev-XXXXXX`, poi cancellata. Nessun test lanciato (nessun dubbio preciso lo chiedeva), nessun `gh`, nessuna rete, nessun comando `board`. La suite non l'ho rilanciata: `suite-final-fix-1.log` dice 5144 test OK su Python 3.11 e 3.13, `exit 0`.

I numeri di riga sono quelli dei file a `a7ca1ea`.

## Verdetti sui rilievi

**Q1 (minore 69): la notifica di fine di un subagente in background chiudeva l'attesa del veto.** INDIRIZZATO.
`bin/tollgate_hooks/runner.py:234`: `_lead_seen` esce per `hook_event in ("SubagentStop", "UserPromptSubmit")`. `hooks/run:20-22` conferma che a Python un `UserPromptSubmit` arriva solo con `<task-notification>`. Test `tests/test_boards.py:894` `test_task_notification_keeps_effect_wait`, rosso prima (`'In corso' != 'Aspetta te'`), con il controllo positivo (un `PostToolUse` del coordinatore dopo chiude). Testi allineati: spec `:294` e `:1689`, progetto di C `:113`, pagina `:147` e `:201`.

**N1 (minore 60): un lavoro non rivendicato cedeva a se stesso.** INDIRIZZATO.
`bin/tollgate_core/boards.py:548`: `payload["machine"] = machine_id(conn)` sempre. `ghops.align` (`ghops.py:816`) usa `machine` solo nel confronto e non scrive mai; `Macchina` sulla scheda resta legata a `_claimed` (`boards.py:344`). Test `tests/test_boards.py:1628` `test_unclaimed_work_does_not_yield_to_itself`, rosso prima (`other_machine`). Tolta dalla spec `:1709` la frase del difetto; `:1710` dice il vero.

**O1 (minore 58): un avviso abbandonato di un lavoro chiuso restava nel conto per sempre.** INDIRIZZATO.
`bin/tollgate_core/ghqueue.py:551-555`: `notify.abandoned` conta solo con `EXISTS` su `work_items` con `phase <> 'closed'`. Lo stesso conto alimenta la riga d'avvio (`tollgate_checks/session.py:82`) e `board status` (`board_cli.py:604`). Test `tests/test_notifier.py:554`, rosso prima, copre `summary` e la riga d'avvio. Piano principale `:231` risolto, spec `:1681` e pagina `:364` vere.

**S1 (minore 70) e minore 9: margini dei test a tempo.** INDIRIZZATO.
`tests/test_ghdrain.py:2017` `WAIT_S = 60`, usata da `settle` (`:2075`) e dai due `wait_for` (`:2136`, `:2152`); `sleep_s=3` a `:1830` (12 s di chiamate contro il limite di 8 s del hook: il test distingue ancora).

**F1: la pagina prometteva che un repo col nome utente non riceve avvisi.** INDIRIZZATO.
Pagina `:230` e spec `:1697` riscritte; `_string_codes` (`tollgate_analysis/outbound.py:240-243`) esenta proprietario e repo dei link. Test `tests/test_outbound.py:282`, verde anche prima come il brief prevede (fissa il fatto).

**F2: una `notify` già in coda di un lavoro ceduto partiva.** INDIRIZZATO.
`boards.py:715`: `ended` se `ceded(conn, row["id"])`. Test `tests/test_boards.py:1532`, rosso prima (`None != 'ended'`), con controllo positivo.

**F3: lo stesso per un repo di un altro account.** INDIRIZZATO.
`boards.py:716`: `ended` se `item.repo_key in ghqueue.foreign(conn)`. Test `test_foreign_repo_queued_notify_not_sent` in `tests/test_notifier.py`, rosso prima (`sent=1`).

**F4: un altro comando nello stesso messaggio chiude l'attesa (costo scritto, senza codice).** INDIRIZZATO.
Pagina `:202` (punto nuovo), spec `:1689`; codice invariato, come dice la ruling. Ago «nello stesso messaggio» in `tests/test_docs.py:355`, su pagina e spec.

**F6: `enabled = false` dopo l'inizio di un'attesa.** INDIRIZZATO.
Pagina `:205`; vero: il notificatore guarda solo `notify_skip`, mai la configurazione, e la sezione «Spegnere» (`:308`) dice la stessa cosa delle voci in coda.

**F5.** Fuori dal giro (ruling: rinviato a C6). Nessun verdetto.

**Minore 24: U+202E letterale.** INDIRIZZATO. `tests/test_board_cli.py:801` usa l'escape; nel file restano 0 U+202E letterali.

**Minore 25: `_shown` e i surrogati.** INDIRIZZATO. `board_cli.py:216` aggiunge `Cs`; test `tests/test_board_cli.py:851`, rosso prima.

**Minore 54: rimedio per «non sicuri».** INDIRIZZATO. Pagina `:245` e passo 6 di `skills/setup/SKILL.md:32`. Vero su `boardtoken`: `remove` cancella un collegamento senza seguirlo, `write` riscrive con `os.replace` a 0600, e rifiuta `dir`, `owner`, `dir_mode` della cartella.

**Minore 55: `set`/`remove` e `notify-wait`.** INDIRIZZATO. Pagina `:479`: «`board token set` e `board token remove`», «i comandi `board telegram …` non lo aprono» (vero: nessun `open_db` in `telegram_*`). Vedi però il danno nuovo M2.

**Minore 56: cosa va a Telegram.** INDIRIZZATO. Pagina `:497`; con Telegram parla solo `telegram chat` oltre al notificatore.

**Minore 57: nomi dei due file.** INDIRIZZATO. Pagina `:257`; l'ago li prende da `boardtoken.TG_BOT.name` e `TG_CHAT.name`.

**Minore 65: «una domanda».** INDIRIZZATO. Pagina `:147`.

**Minore 66: quale bacheca doppia cancellare.** INDIRIZZATO. Pagina `:294`; `find_project` usa `min` sul numero (`ghops.py:378`).

**Minore 67: «con le bacheche accese».** INDIRIZZATO. Pagina `:269`.

**Minore 71: «lo avvia solo K1».** INDIRIZZATO. Spec `:1698`; `notify_loop` avvia il successore al tetto di vita.

**Minore 72: «mai le letture».** INDIRIZZATO. Spec `:294` e `:1689`; `hooks/run:81-101` lascia passare `Read` e `Grep` che nominano la cartella o i file, e `_lead_seen` gira prima della decisione (`runner.py:313`).

**Minore 73: «revocarla con @BotFather».** INDIRIZZATO. Pagina `:259`.

### I tre scostamenti del report

- **F3 in `tests/test_notifier.py` invece che in `ForeignTest`.** Accettato: in `DrainCase` non c'è un lavoro e il test non sarebbe mai rosso; quello scritto usa il notificatore vero ed era rosso.
- **S1 esteso ai cinque `communicate(timeout=20)`.** Accettato: sono attese massime della stessa classe, allargarle non cambia cosa il test prova.
- **Minore 66, «(o quelle, se sono più di due)».** Accettato: è vero sul codice.

### Controlli chiesti dal dispatch

- La riga `| **C4b` del piano principale dice «C4b-1 unita su»; «C4b-2 unita su» compare 0 volte nel piano principale e 0 nelle righe aggiunte (resta, da prima, nei due piani di C4b come istruzione per il merge).
- Nelle 251 righe aggiunte: 0 occorrenze di nome utente, host, login; nessuna forma di chiave Telegram o di token GitHub; nessun numero di 6 o più cifre; nessun carattere invisibile. `/home/` compare una volta, nel valore finto `/home/casa-finta` del test.
- Frasi toccate di pagina e spec: vere sul codice, salvo M2 sotto.

## Danni nuovi nel diff della correzione

Nessun Critical, nessun Important. Tre Minor:

- **M1 (Minor). Docstring e commento di `ghops.align` rimasti indietro.** `bin/tollgate_core/ghops.py:784-785` e `:814` dicono ancora «con `machine` assente: un lavoro non rivendicato». Dopo N1 un lavoro non rivendicato manda `machine`. Il file non è nel diff; la spec `:1710` è già giusta. Basta ritoccare le due frasi al prossimo tocco di `ghops`.
- **M2 (Minor). `board notify-wait` messo tra i comandi che creano il DB senza condizione.** `docs/uso/bacheche.md:479`. Nel codice `_Notifier.run` (`ghdrain.py:564-565`) esce con `no_token` prima di ogni `open_db`: senza il token presente non crea e non migra niente, come `sync`, `align` e `drain`. La pagina dice più del codice. Effetto pratico nullo (lo avvia un hook che il DB l'ha già aperto). Correzione: spostarlo nel gruppo «quando il token c'è».
- **M3 (Minor). Un ago debole.** `tests/test_docs.py:355`: «l'avviso non parte» era già nella pagina prima della correzione (non è tra i sottocasi rossi del log RED). F4 resta fissato da «nello stesso messaggio».

## Osservazioni fuori ambito

- `docs/uso/bacheche.md:201` elenca ancora «una domanda» tra ciò che chiude l'attesa del comando fermato. È vero per l'attesa del veto, ma ora `:147` precisa che la domanda ne apre una sua: le due frasi si possono allineare in C6.
- Il test di Q1 parte da un veto nato in un subagente, non del coordinatore. Il ramo di codice è lo stesso.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Tre Minor nuovi (M1, M2, M3), nessuno blocca il merge. M2 è una frase sola e si può chiudere prima delle tre corse finali, a scelta del controller.
