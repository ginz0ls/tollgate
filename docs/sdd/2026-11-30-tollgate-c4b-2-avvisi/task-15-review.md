# Task 15 (parte 2): revisione — pagine d'uso degli avvisi e passo 6 di setup

Revisore: Fable (rev-t15). Commit `f877c93`, BASE `7939c65`. Sola lettura: letto il pacchetto del diff una volta; il codice a `f877c93` da una copia `git archive` in `/tmp/tollgate-rev-*` (cancellata alla fine). Nessun test nel worktree vivo, suite non rilanciata.

**Verdetti: aderenza ❌ (un requisito del brief rovesciato, e il brief aveva ragione) · qualità: Da correggere.**
Rilievi: 0 Critical, 1 Important, 11 Minor.

## Controlli mirati fatti (rischio → controllo)

| Rischio | Controllo | Esito |
|---|---|---|
| Scostamento 1: la risposta in chat chiude davvero l'attesa? | `hooks/run:18-25`, `hooks/hooks.json`, `runner.py:227-239` e `:277-311`, `boards.py:262-288`, `tests/test_wrapper.py:211-221`; una prova sul wrapper della copia con un `python3` finto, `HOME` e stato temporanei | **No**: vedi I1 |
| Le letture non chiudono l'attesa | `hooks/run:62-73` (PostToolUse di Read/Grep/WebFetch/WebSearch senza `agent_id` esce), `:82-104` (PreToolUse di Read/Grep esce), `runner.py:277-280` (`post_lookup` esce prima di `_lead_seen`) | vero |
| Tempi e uscite del notificatore | `boards.py:70,84` (`NOTIFY_STALE_S`, `NOTIFY_TIMES`), `ghdrain.py:58-68,528-748,784-813`, `ghqueue.py:51-53,326-348` | la pagina dice il vero (60 s, 5 min, il terzo oltre i 30 min; tre rifiuti; `errors`; `life`; nessun blocco di GitHub) |
| Righe di `board telegram status`, `board status`, `board align`, riga d'avvio | `board_cli.py:281-303,405-470,556-606`, `session.py:68-95` | coincidono con la pagina |
| `claim` da `start` (ripresa compresa) e `adopt`; quando un computer cede | `start.py:73-78,251,524`, `adopt.py:400`, `boards.py:519-592`, `ghops.py:780-816` | vero, con il limite del Minor 4 |
| `sync`: `differences`, `ended`/`stale`/`no_telegram`, `queue.notify` | `ghdrain.py:371,634-640`, `ghqueue.py:526-558` | vero |
| Dati vietati nei sei file (repo pubblico) | `/usr/bin/grep -c` di nome utente, host, login, forma di chiave del bot, forma di token, numeri da chat, solo i conteggi | tutti 0 |
| Passo 6: comandi oltre gli ammessi | lettura di `skills/setup/SKILL.md:28-35` e della regex di `tests/test_manifest.py:621-623` | solo `board token status`, `board token set`, `board telegram status` con `<programma>` |
| Evidenze | `task-15-red.log` (69 fallimenti, exit 1), `task-15-green.log` (81 test OK con i due interpreti), `suite-task-15.log` (5133 test, OK, exit 0, nessun «unclosed», nessun avviso) | in ordine |

## Aderenza

- ✅ `bacheche.md`: tolte le due frasi «fino a C4b-2 …»; assegnazione, colonna, conteggio `Aspettano te`, «torna com'era», i due eventi nella storia dell'issue, i 2 minuti, il notificatore e i 10 minuti, i 30 minuti, Esc, il segnale subito anche senza Telegram; Telegram facoltativo, comandi, testo del messaggio, nome del repo nel link, avviso doppio, nessun avviso senza token, blocchi di GitHub, «non è una cassaforte», bot di un altro programma; più computer; allineamento.
- ✅ Decisioni del controller: costi N1 e N2 del Task 13 (`:198-199`); `board notify-wait` non da lanciare a mano (`:187`, `:460-462`); la riga degli avvisi all'avvio (`:355`); `board telegram status` con il token mancante (`:238`); D1 bis (`:147`, `:201`); D1 rovesciata con il costo nuovo (`:147`) e `test_boards_page_effect_wait_subagent`; D3 (`:106`, `:135`, `:266`); D14 (`gestionale.md:57-59`); il passo 6 non scrive `<programma> board telegram set` né `chat`.
- ✅ `comandi.md`, `gestionale.md`, `skills/setup/SKILL.md` (frase finale alla lettera), `test_boards_page_part1_only` tolto, test di setup rinominato.
- ❌ **Il contenuto in grassetto del brief** («se … rispondi solo in chat senza approvare, o se dopo lo stop Claude fa solo letture, l'avviso può partire lo stesso») è scritto al contrario per la risposta in chat: vedi I1.
- ⚠️ `claude plugin validate --strict .` «nessun avviso nuovo rispetto a main»: affermato nel report, non verificabile dal diff e non rilanciato.
- ⚠️ I fatti di Telegram su cui poggia `:220` e `:248` (gli aggiornamenti non confermati restano al più 24 ore; `getUpdates` senza `offset` non li conferma) non sono verificabili senza rete: vedi «I due dubbi».

## Punti di forza

- Le pagine seguono il codice con precisione nei punti difficili: le attese dei ritentativi (il terzo tentativo non promesso), i quattro motivi d'uscita del notificatore, `board retry` senza `--id` che non tocca gli avvisi, Telegram acceso a metà attesa, `project_board = false` che lascia assegnazione e avvisi, i lavori piccoli.
- I costi chiesti ci sono tutti e sono detti in parole semplici, uno per riga.
- Nessun esempio porta la chiave in chat o in un argomento: `set` chiede e non mostra, e il divieto è ripetuto in pagina, in `comandi.md` e nel passo 6.
- `test_boards_page_lines_match_code` chiama davvero `_telegram_line` (tutti i rami), `notify_text` e `session.queue_line`: una riga cambiata nel codice rompe il test.
- Nessun dato vietato nei file; nessun file fuori dai Files del brief.

## Rilievi

### Critical

Nessuno.

### Important

**I1. Una risposta solo in chat NON chiude l'attesa: la pagina dice il contrario (scostamento 1 respinto).**
`docs/uso/bacheche.md:147` («Se invece rispondi solo in chat senza approvare, la tua risposta chiude l'attesa: la scheda torna in `In corso`…») e `:201` («…la tua risposta chiude l'attesa: l'avviso non parte… e l'issue non è più assegnata»).

- Perché è falso. Nell'uso vero gli hook passano tutti da `hooks/run`. Per `UserPromptSubmit` il wrapper esce **prima di Python** se il prompt non contiene `<task-notification>` (`hooks/run:18-25`). Senza Python `runner._lead_seen` non gira, `board_lead_seen:` non si scrive e `boards._effect_veto` non vede niente di nuovo: la scheda resta in `Aspetta te`, l'issue resta assegnata e l'avviso parte dopo 2 minuti. Non c'è un hook `Stop` (`hooks/hooks.json`), quindi nemmeno la risposta a solo testo di Claude scrive qualcosa.
- La prova dell'implementatore chiamava `run_hook` direttamente (sottoclasse di `HookTest`): salta il wrapper. Il suo report cita il wrapper per le letture ma non per `UserPromptSubmit`. Il test che c'è già lo dice: `tests/test_wrapper.py:211-215` (`test_user_prompt_submit_without_notification_never_starts_python`), contro `:217-221` con la notifica. Ho ripetuto il primo caso sul wrapper della copia con un `python3` finto: uscita 0, Python mai partito.
- Quindi il brief aveva ragione, e anche la vecchia riga della parte 1 («o tu rispondi in chat senza approvare e lui si ferma, la scheda resta in `Aspetta te` fino al suo prossimo comando o atto») era vera ed è stata tolta.
- Danno per l'utente: la pagina promette che dopo la risposta in chat non arriva l'avviso e l'issue torna libera; invece il telefono suona e l'issue resta assegnata.
- Come correggere:
  - `:147` e `:201`: tornare al senso del brief. La risposta in chat da sola non chiude l'attesa; la chiude il primo comando o atto di Claude dopo (un comando Bash, una modifica, un subagente, una domanda), oppure il tuo sì. Se dopo la risposta Claude scrive solo testo o fa solo letture, l'attesa resta e l'avviso può partire lo stesso.
  - `tests/test_docs.py:233`: l'ago `rispondi solo in chat` passa con tutti e due i sensi. Aggiungere un ago che fissi quello vero (per esempio «può partire lo stesso») e un `assertNotIn` di «la tua risposta chiude l'attesa».
  - **Per il controller:** la ruling in `carry.md:72` (per la spec 12.2, Task 16) è costruita sulla stessa prova e va rovesciata prima del Task 16, altrimenti il falso entra nella spec. Se invece si vuole che la risposta in chat chiuda l'attesa, va cambiato il codice (il wrapper), non la pagina.

### Minor

1. **`tests/test_docs.py:244`, ago `"cede"`**: è dentro «succede» (`bacheche.md:218`, «Se succede, crea…»), quindi passa anche senza la frase del cedere. Usare «quel computer cede».
2. **`tests/test_docs.py:309-321` (scostamento 2, accettabile con due limiti)**: il confronto col sorgente è più debole di un'esecuzione ma rileva una riga cambiata. Limiti: la coppia `:312` lega un frammento (`what = "sistemata" if …`) a una riga di pagina di cui non prova la forma (`bacheche: #<n>: <codice>, …` sta in un'altra riga del sorgente, non controllata); delle righe `:316` e `:319` si controlla solo la prima metà (le code «fra poco» e «ferma (… board status)» no). `board status` gira senza rete: le sue tre righe si potevano eseguire con uno stato temporaneo.
3. **`tests/test_docs.py:245-246` e `:253-254`**: i sei codici e `fixed`/`reported` sono letterali, non presi da `boardview.DIFFERENCE_CODES` e `FIXED_DIFFERENCES`: un codice nuovo, o uno che passa da «sistemata» a «da guardare», non rompe il test.
4. **`bacheche.md:264` e `:270`: non dice come si fa cedere un computer.** All'avvio o all'adozione il controllo parte dopo che la scheda è stata riscritta con il proprio `Macchina` (`boards.claim`, O2), quindi lì `other_machine` non esce. Un computer cede solo quando su **quel** computer gira `board align`. Aggiungere: «per far smettere il vecchio computer, lancia lì `board align`».
5. **`bacheche.md:283-285` e `:356`**: per le differenze «da guardare» manca cosa deve fare l'utente (per `issue_closed`: riaprire l'issue o chiudere il lavoro) e che la riga sparisce solo dopo un altro `board align` o alla chiusura del lavoro: il rimedio stampato è `board status`, che le elenca soltanto.
6. **`bacheche.md:240` e `skills/setup/SKILL.md:28`**: per `avvisi Telegram: non sicuri (<motivo>)` non c'è il rimedio (per il token il passo 5 lo dà motivo per motivo).
7. **`bacheche.md:201`**: «Se il comando l'ha fermato un subagente» dice il contrario di ciò che intende; come a `:147`: «Se il comando fermato l'ha lanciato un subagente».
8. **`bacheche.md:470`**: dopo l'aggiunta di `board telegram …`, «`set` e `remove` toccano solo il blocco «token rifiutato»» si legge anche per Telegram, i cui `set` e `remove` non toccano il database. Manca `board notify-wait`, che lo apre come `board drain`.
9. **`bacheche.md:488`**: «va solo il testo dell'avviso» lascia fuori il messaggio di prova `tollgate: avvisi attivi` e la lettura dei messaggi di `board telegram chat`.
10. **`bacheche.md:356`, `:436`, `:442`**: manca il singolare `1 differenza da guardare` (il codice lo stampa, `session.py:86-87`; il test lo salta); «nessuna differenza» esce solo se almeno un allineamento è riuscito (senza lavori aperti non esce niente); «bacheche spente per questo repo» esce anche per un repo di un altro account, non solo con `enabled = false` (`boards.board_on`).
11. **Scostamento 3 (accettato)**: i nomi dei due file non sono scritti, mentre `:13` scrive per intero quello del token. La guardia nega i comandi che li nominano, non il testo di una pagina: scriverli aiuterebbe chi vuole controllare i permessi a mano. Non è richiesto dal brief.

## Gli scostamenti e i due dubbi del report

- **Scostamento 1: respinto** (I1).
- **Scostamento 2: accettato**, con i limiti del Minor 2.
- **Scostamento 3: accettato** (Minor 11).
- **Dubbio 1, lo stesso bot su due computer (`:220`)**: la frase regge sul codice. `board telegram chat` fa un solo `getUpdates` e non tiene una lettura aperta, quindi due computer non si disturbano; il passo 3 fa comunque scrivere un messaggio nuovo; gli invii non hanno limiti di macchina. Resta ⚠️ il fatto di Telegram (tenuta al più 24 ore) non verificato.
- **Dubbio 2, `getUpdates` senza `offset`**: non è un difetto della pagina. Conseguenze, per il controller: il messaggio di un estraneo resta visibile a `chat` finché Telegram lo tiene, e per tutto quel tempo `chat` rifiuta (la pagina manda a un bot nuovo: coerente); se in quelle ore il bot riceve molti messaggi, `getUpdates` dà i più vecchi e «ultimo messaggio» può non essere l'ultimo (⚠️ non verificato).

## Osservazioni per il controller (codice, fuori dal Task 15)

- **Un avviso abbandonato di un lavoro chiuso non esce più dal conto.** `ghqueue.summary` conta ogni voce `notify` `abandoned` (`ghqueue.py:542-548`); la voce si sostituisce solo con un'attesa nuova dello stesso lavoro; `board retry` senza `--id` non la tocca, e nessun comando mostra il suo `id`. Dopo tre rifiuti (bot bloccato, o un repo il cui nome contiene il nome utente: lì succede a ogni attesa), la riga `1 avviso Telegram non mandato: … board telegram status` torna a ogni avvio di sessione, e il rimedio indicato risponde `attivi`. La pagina non dice come farla sparire perché oggi un modo per l'utente non c'è.
- `board_cli.py:468`: «per 1 lavori».
- La ruling di `carry.md:72`, da rovesciare (I1).

## Valutazione

**Qualità del task:** Da correggere.
**Motivo:** le pagine sono accurate quasi ovunque e i costi ci sono, ma in due punti promettono il contrario di ciò che accade (una risposta in chat non chiude l'attesa: l'avviso parte e l'issue resta assegnata), e il test non fissa il senso giusto. Corretto I1 (due frasi e un ago), il task è approvabile; i Minor si possono chiudere nello stesso giro.
