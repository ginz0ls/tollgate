# Revisione del Task 14 (C4b-2): la macchina che possiede un lavoro e l'allineamento

Commit `7939c65` (BASE `58eab17`). Pacchetto letto una volta: `review-58eab17..7939c65.diff`. Righe citate: quelle dei file nel commit (`git show 7939c65:<file>`).

**Verdetti.** Aderenza ai requisiti: ✅ (con due ⚠️). Qualità: **Da correggere** (0 Critical, 3 Important, 9 Minor).

## Aderenza (✅ / ❌ con riferimenti; ⚠️ non verificabile)

- ✅ **I 23 test dello Step 1 ci sono tutti**, con i nomi del brief, più quelli delle decisioni del controller: `test_unclaimed_work_has_no_machine` (D3), `test_align_canaries` e `CLEAN["align"]` (D4), `test_align_dispatch` (D12).
- ✅ **Interfacce**: `MACHINE_KEY`, `REPORTED_KEY`, `machine_id`, `claim`, `request_align`, `apply_align`, `reported`, `ghops.align`, `OPS["align"]` (`board`, `safe`, `("board", "agent")`, `_own_repo` prima di ogni lettura, `ghops.py:780-816`), `DIFFERENCE_CODES`, `board_cli.align(state, cwd, *, out, err)`, `HOLD_WHILE_PENDING["align"] = ("field_value",)`.
- ✅ **Decisione 25**: id da `secrets.token_hex(4)` in `meta`, mai dall'host; `Macchina` in coda a `WORK_FIELDS`; `claim` da `start` (`_create`, `_resume`) e `adopt`; i ceduti non ricevono niente (`_round`, `wait_signals`); `board status` stampa `questa macchina: <id>`; `board align` non rivendica.
- ✅ **Decisione 26**: tipo `align` (sostituzione, chiave `issue`); «rifallo anche se è uguale» (`kept` → `reopen(include_abandoned=True)`) in `request_align`, `claim` e `apply_align`; solo codici nel risultato, nell'evento `sync` e in `board_reported`; `reported()` solo lavori aperti; il messaggio del lucchetto e l'uscita 1.
- ✅ **Decisioni del controller**: riga di sessione sola con «`<n>` differenze da guardare» (`session.py:79-82`); D3; D4; D8 (`board align` chiama `wait_signals` senza i facoltativi, `board_cli.py:440`); D12 (`cli.py`, ramo `align` accanto a `telegram`).
- ✅ **Sicurezza**: `ghops.align` non scrive mai (verificato in `test_align_codes` con `writes() == []`); `flow/gh._run_checked` redige lo stderr (unico punto del file che lo usa: controllato con `git show … | grep stderr`).
- ✅ **Dati personali**: nel pacchetto zero occorrenze del nome utente, del nome host (lungo e corto) e di `/home/` (contate con `/usr/bin/grep -c`, senza stampare). Gli id dei test sono finti (`0a1b2c3d`, `ffff0000`, `abababab`).
- ✅ **Nessuna scrittura fuori dalla coda**: `claim`, `request_align` e `board align` passano da `_submit`/`submit_card`; il filtro `outbound` ha il tipo nuovo `machine` (otto cifre esadecimali minuscole), con i casi cattivi in `BAD["machine"]`.
- ✅ **Evidenze**: `suite-task-14.log` chiude con `exit 0`, 5132 test su entrambi gli interpreti, nessun avviso né traceback; `task-14-green.log` 45 test OK.

**Gli scostamenti 1-8 del report**

1. `board_line` dentro `queue_line`: ✅ accettabile, è la ruling della riga sola. Resta da aggiornare la riga «Interfaces» (Task 16): `session.board_line` non esiste.
2. Messaggio di `align` con il lucchetto preso: ✅ è quello della decisione 26; `sync` resta com'era (uscita 0).
3. `board_claimed`: ✅ serve a D3. Vedi però Important 1: chi non è in quell'elenco non cede mai.
4. `tick` per lavoro: ✅ equivalente nell'effetto (con `kept` si riapre comunque) e più preciso.
5. `board align` mette in coda anche la scheda: ✅ motivato (senza, la colonna del payload e quella in coda divergono). Costo: per O2 le scritture di questa macchina partono **prima** della lettura di `Macchina`, quindi una macchina che sta per cedere scrive ancora una volta i campi cambiati (costo già scritto nella decisione 25).
6. Uscite di `board align`: ✅ con i Minor 2 e 3.
7. Righe di `board status` e id creato da `status`: ✅ la decisione 25 chiede di stamparlo, quindi va creato; `--json` non lo crea e resta uguale a `summary` (testato).
8. Riga `Claude-Session` dopo `Co-Authored-By`: accettata dal controller. Nota sola: mette un link di sessione nella storia di un repo pubblico.

**⚠️ non verificabile dal diff**

- Su GitHub vero: che `node_id` dell'issue via REST coincida con `content.id` di `BoardItems`, e che una scheda archiviata a mano non compaia come `card_missing` senza poter essere riaggiunta. È materia della prima prova vera (C6, decisione 16).
- `board align` può mettere in coda una `notify` (da `wait_signals`) ma non avvia il notificatore: parte al primo hook. Non ho controllato se è voluto.

## Punti di forza

- `ghops.align` è piccola, senza scritture, con il controllo dell'account per primo e l'issue riletta ogni volta (non dalla cache). Il risultato è costruito dall'elenco chiuso, e `apply_align` rifiltra: due barriere contro il testo di GitHub nello stato.
- `_edit_meta` rilegge dentro la transazione: due processi non si cancellano le voci. `machine_id` fa lo stesso.
- I test d'ordine (`card_then_align`) guardano solo `SetField`/`BoardItems` della bacheca di progetto: non passano per caso grazie alla scheda del repo.
- `test_adopt_on_fresh_machine_takes_over` usa il comando `adopt` vero e `board sync`; `test_yielded_work_gets_nothing` ha il controllo positivo.
- Refactoring sobrio: `_token_ready`, `_drained`, `_telegram_line`, `board_on` tolgono duplicazioni senza cambiare il comportamento. Nessun residuo di `_ceded`/`_has_card` (controllato con `git grep`).

## Rilievi

Ho verificato i tre Important con una prova mirata su una copia `git archive 7939c65` in `/tmp/tollgate-rev-…` (HOME, TMPDIR e stato temporanei, `fakegh`, nessuna rete; cartella cancellata). Rischi nominati: «due macchine si scrivono sopra», «differenze a vuoto».

### Critical

Nessuno.

### Important

**1. Un lavoro non rivendicato non cede mai, e `board align` sovrascrive la scheda dell'altra macchina.** `bin/tollgate_core/ghops.py:814`, fissato dal test `tests/test_ghops.py:1321`.
- Cosa: `other_machine` si guarda solo se il payload porta `machine`, cioè solo per un lavoro in `board_claimed`. Per un lavoro non rivendicato una `Macchina` piena sulla scheda viene ignorata.
- Prova: lavoro non rivendicato su A; sulla scheda `Macchina = ffff0000` e colonna «In revisione» (B l'ha adottato e va avanti); `request_align` + svuotamento su A → `[{"code": "status_moved", "action": "fixed"}]`, `board_reported` vuoto, colonna su GitHub tornata «In corso», `Macchina` ancora `ffff0000`.
- Perché conta: è il caso per cui la decisione 25 esiste («se l'allineamento trova `Macchina` di un'altra, questa cede»). Non rivendicati sono i lavori aperti prima dell'aggiornamento (D3) **e** ogni lavoro avviato con le bacheche spente: `claim` esce a `boards.py:552` prima di segnare `board_claimed`, quindi chi mette il token dopo `start` resta senza protezione finché non rilancia `start`.
- Come correggere: in `ghops.align` dare `other_machine` quando `Macchina` è piena e diversa da `payload.get("machine")` (anche con `machine` assente); D3 resta vera («`Macchina` vuota non è una differenza»). Rovesciare il caso di `test_align_codes` e aggiungere il test «non rivendicato + `Macchina` di un'altra → ceduto, nessuna `field_value` riaperta».

**2. La cessione si dimentica alla chiusura prima che il giro sia chiuso: la scheda finale `Fatto` può finire sul lavoro dell'altra macchina.** `bin/tollgate_core/boards.py:804` (`_forget_work`), con `boards.py:829-835`. In parte imposto dal piano (la decisione 12 chiede di pulire la voce in `board_reported`).
- Cosa: per un lavoro ceduto e chiuso `_round` non mette niente e subito toglie `other_machine`. Se lo stesso lavoro chiuso viene riguardato, non è più ceduto e riceve la scheda finale.
- Quando viene riguardato: (a) `refresh` rifà il giro con lo stesso `seen` se nasce un evento durante il primo (`boards.py:832-834`; `last_event_seq` è di tutto il DB); (b) due hook dello stesso repo insieme (caso normale per la decisione 12): il secondo ha letto `board_seen` prima che il primo lo scrivesse; (c) un'eccezione dopo `_forget_work` («un giro interrotto si rifà»).
- Prova: lavoro ceduto, chiuso, un giro, `board_seen` rimesso al valore di prima (giro «non finito»), un altro giro → 11 `field_value` in coda per l'issue (prima: nessuna).
- Perché conta: abbandonare su A il lavoro adottato su B è proprio ciò che fa l'utente dopo un'adozione; con più sessioni attive il caso (a) o (b) basta. B non riscrive i campi finché non cambiano: la scheda resta «Fatto / chiuso» su un lavoro vivo.
- Come correggere: alla chiusura non togliere `other_machine` (toglierlo solo con `claim`); `reported()` filtra già i lavori aperti, quindi la riga di sessione e `board status` non cambiano. In alternativa pulire solo dopo la scrittura di `board_seen`, ma il caso (b) resta. Test: quello della prova qui sopra.

**3. Una `status_moved` a vuoto quando la colonna cambia tra la richiesta e l'invio.** `bin/tollgate_core/boards.py:532` (la colonna si calcola alla richiesta) e `boards.py:574-590` (`apply_align` la sistema senza ricontrollare). Il report lo dà come «costo»; non abbassa la gravità.
- Cosa: `refresh` sostituisce la `field_value` di `Status` ma non la voce `align`, che resta con la colonna vecchia. Lo svuotatore scrive la colonna nuova, poi l'allineamento la confronta con la vecchia.
- Prova: `claim` (payload «In corso»), poi una domanda (scheda «Aspetta te»), poi lo svuotamento → evento `sync` con `status_moved`, `fixed`; 30 `SetField` nel registro: le voci della scheda riaperte e riscritte per niente (non ho misurato il numero senza la differenza falsa).
- Perché conta: una differenza falsa registrata come fatto nell'evento `sync` (che C6 mostrerà: «`differences` di `sync`»), e 11 scritture in più per lavoro. La finestra è stretta con la coda che scorre, larga con la coda ferma (rete, blocco, limite): al via ogni `align` messo da `start` è vecchio.
- Come correggere (una delle due): in `_card`, quando una voce `Status` entra in coda (`queued`/`replaced`) e c'è una voce `align` del lavoro in attesa, rimetterla con `request_align`; oppure in `apply_align` scartare `status_moved` se la colonna calcolata adesso è diversa da `item.payload["status"]`. Test: la prova qui sopra, con `differences == []` e nessuna riapertura.

### Minor

1. `bin/tollgate_flow/start.py:79`: `claim_board` prende solo quattro tipi d'errore. Un'eccezione inattesa di `boards.claim` interrompe `start`/`adopt` dopo che il lavoro è creato, senza «registrazione incompleta». `refresh` nell'hook le prende tutte: qui conviene `Exception`.
2. `bin/tollgate_core/board_cli.py:464-480`: `held` conta ogni `align` rimasto `pending`, anche quello fallito di suo (rete) o rimasto fuori budget; il messaggio dice sempre «una scrittura della scheda è ferma». Distinguere o dire «allineamento non fatto».
3. `bin/tollgate_core/board_cli.py:473`: «(1 lavori)»; senza lavori aperti il comando non dice niente sull'allineamento. («non fatto per 1 lavori» invece è il testo del piano.)
4. `bin/tollgate_core/board_cli.py:604-606`: le righe «da guardare» di `board status` non dicono il rimedio. `issue_closed` resta in `board_reported` (e nella riga di sessione) finché non gira un altro allineamento: aggiungere `board align` alla riga, o scriverlo nella pagina (Task 15).
5. `bin/tollgate_core/ghops.py:805`: `BoardItems` si rilegge intero per ogni lavoro (giusto non metterlo in cache, ma con N lavori sono N letture di tutta la bacheca in un `board align`). Costo da scrivere nella spec.
6. `bin/tollgate_core/boards.py:588-589`: `apply_align` per un lavoro chiuso nel frattempo lascia la voce in `board_reported` per sempre (nessuno la toglie più) e può dare una `status_moved` falsa («Fatto» contro la colonna del payload). Piccolo, come `board_claimed` che il report già nomina.
7. `bin/tollgate_core/boards.py:483-486`: `_forget_work` apre due transazioni di scrittura per ogni lavoro chiuso del giro anche quando non c'è niente da togliere (nell'hook). Leggere prima, scrivere solo se serve.
8. `tests/test_boards.py:1403`: `assertNotIn("macchina", first)` non può fallire (otto cifre esadecimali). `tests/test_board_cli.py:953`: `self.case = self` è un residuo. `test_readopt_with_existing_align_row` usa `claim`, non `adopt`: va bene per O2, il nome promette di più.
9. `bin/tollgate_core/boards.py:552`: `claim` con le bacheche spente non toglie nemmeno il lavoro dai ceduti. Si chiude con la correzione dell'Important 1; se resta così va scritto nella pagina.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** requisiti, test e confini di sicurezza ci sono tutti e nessun dato personale esce. Ma in tre casi dimostrati due macchine si scrivono sopra o nasce una differenza falsa: un lavoro non rivendicato non cede, la cessione si perde alla chiusura, la colonna vecchia nel payload. Le tre correzioni sono piccole e locali.
