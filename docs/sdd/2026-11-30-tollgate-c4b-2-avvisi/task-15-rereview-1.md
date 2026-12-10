# Task 15 (parte 2): ri-revisione del giro di correzione 1

Ri-revisore: Fable. Commit `0877119`, FIX_BASE `a6b13f0`. Sola lettura: letto il pacchetto del diff una volta; il codice a `0877119` da una copia `git archive` in `/tmp/tollgate-rev-*` (cancellata alla fine). Nessun test eseguito (nessun dubbio che lo chiedesse), suite non rilanciata, nessuna rete.

Evidenze del report controllate: `task-15-fix-1-red.log` (`FAILED (failures=10)`, tra cui il singolare e gli aghi nuovi), `task-15-fix-1-green.log` (81 test OK con `python3.11` e `python3`), `suite-task-15-fix-1.log` (5136 test, OK con i due interpreti, `exit 0`, nessun «unclosed»). Il diff tocca solo `docs/uso/bacheche.md` e `tests/test_docs.py`, come dice il report.

### Verdetti sui rilievi

**I1. Una risposta solo in chat non chiude l'attesa: la pagina diceva il contrario.** INDIRIZZATO.
- `docs/uso/bacheche.md:147`: «…o tu rispondi solo in chat senza approvare e lui si ferma, la scheda resta in `Aspetta te` fino al suo prossimo comando o atto: la tua risposta da sola non chiude l'attesa, e le letture non contano».
- `docs/uso/bacheche.md:201`: «l'attesa resta aperta: la tua risposta da sola non chiude l'attesa, l'issue resta assegnata e l'avviso può partire lo stesso dopo 2 minuti. L'attesa la chiude il primo comando o atto di Claude dopo (…), oppure il tuo sì».
- Vero sul codice a `0877119`: `hooks/run:18-25` esce prima di Python per un `UserPromptSubmit` senza `<task-notification>`; `hooks/hooks.json` non ha un hook `Stop` (il solo testo di Claude non scrive niente); `runner.py:227-239` e `:311` scrivono `board_lead_seen:` solo per un hook del coordinatore che arriva a Python; `boards.py:268-288` supera il veto solo con quell'ora o con un evento di `LEAD_EVENTS`; le letture escono dal wrapper (`hooks/run:62-73`, `:82-104`).
- Test: `tests/test_docs.py:253-254` (aghi «può partire lo stesso» e «da sola non chiude l'attesa», assenti a `a6b13f0`), `:261` (`assertFalse` di «la tua risposta chiude l'attesa»: la frase nuova «la tua risposta da sola non chiude l'attesa» non la contiene), `:341` (i due aghi nella riga del veto). L'ago non passa più con tutti e due i sensi.

**M1. Ago `cede` dentro «succede».** INDIRIZZATO. `tests/test_docs.py:244`: «quel computer cede» (una sola occorrenza in pagina, `bacheche.md:264`).

**M4. La pagina non diceva come si fa cedere un computer.** INDIRIZZATO.
- `bacheche.md:264`: il controllo dell'avvio o dell'adozione parte dopo la scheda nuova e trova il proprio codice (`boards.py:560-585`, `claim`); un computer cede quando il suo allineamento trova il codice di un altro «anche se non l'aveva mai avviato o adottato» (`ghops.py:812-817`: `other != payload.get("machine")`, con `machine` assente per un lavoro non rivendicato, la correzione del Task 14); «per farlo smettere subito, lancia lì `<programma> board align` dalla cartella del repo» (`board_cli.py:411-441`; l'allineamento parte solo da `board align`, `start` e `adopt`).
- `bacheche.md:266`: un lavoro avviato con le bacheche spente resta senza `Macchina` (`claim` esce prima di segnare la rivendicazione se `board_on` è falso, `boards.py:566-567`); «quando uno lo fa, l'altro cede al suo prossimo allineamento»: vero.
- `bacheche.md:270`: «finché sul computer che non lo possiede non lanci `board align`»: vero.
- Aghi: `tests/test_docs.py:247` («lancia lì `<programma> board align`», «anche se non l'aveva mai avviato»), nuovi rispetto a `a6b13f0`.

**M5. Mancava cosa fare delle differenze «da guardare» e quando la riga sparisce.** INDIRIZZATO.
- `bacheche.md:285`: `board status` le elenca soltanto; la riga sparisce quando un altro allineamento non trova più la differenza (`boards.apply_align`, `boards.py:617-618`) o alla chiusura del lavoro (`_forget_work` e `reported()`, che guarda solo i lavori aperti, `boards.py:483-517`).
- `bacheche.md:289-291`: `issue_closed` (riaprire o chiudere il lavoro, poi `board align`); `other_machine` (niente, oppure `start`/`adopt`, che toglie la differenza: `claim`, `boards.py:570-577`); `duplicate_board` (cancellare a mano la doppia; «numero più basso» vero, `ghops.find_project`, `min(... number)`).
- `bacheche.md:356`: il rimando a «L'allineamento» dalla riga d'avvio.

**M7. «Se il comando l'ha fermato un subagente».** INDIRIZZATO. `bacheche.md:201`: «Se il comando fermato l'ha lanciato un subagente»; `tests/test_docs.py:262` vieta la forma vecchia.

**M10. Singolare, «nessuna differenza», «bacheche spente».** INDIRIZZATO.
- `bacheche.md:356`: `tollgate: bacheche: 1 differenza da guardare: <programma> board status`, uguale a `session.py:86-87` e `:92`; il test la prende da `session.queue_line` (`tests/test_docs.py:313`).
- `bacheche.md:442`: la riga esce solo se almeno un allineamento è riuscito (`board_cli.py:472`, `if aligned and not found_lines`).
- `bacheche.md:448`: la riga scritta per intero coincide con `board_cli.py:428`; i tre casi coincidono con `boards.board_on` (`boards.py:520-523`: `enabled`, `repo_slug` nullo per un host diverso, repo in `ghqueue.foreign`).

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Tre Minor:

1. **Minor, `tests/test_docs.py:248-249`**: due aghi del giro passano anche senza la correzione. «con le bacheche spente» c'era già a `a6b13f0` (`bacheche.md:204`) e «repo di un altro account» c'era già quattro volte. Non fissano la frase nuova di `bacheche.md:266` né quella di `:448`. Gli altri aghi del giro sono nuovi e discriminano.
2. **Minor, `bacheche.md:147`**: nell'elenco di ciò che fa tornare la scheda c'è «una domanda». Una domanda del coordinatore chiude l'attesa del veto (`PreToolUse` di `AskUserQuestion` arriva a Python), ma apre un'attesa sua: la scheda resta in `Aspetta te`. Alla lettera la frase «la scheda va in `Aspetta te` finché Claude non fa … una domanda» per quel caso non è esatta. A `:201` (dove si parla dell'attesa e non della scheda) regge. L'elenco è quello suggerito dalla revisione.
3. **Minor, `bacheche.md:291`**: «cancella a mano su GitHub la bacheca del repo in più (tollgate usa quella col numero più basso)» lascia da dedurre quale cancellare. Cancellare è irreversibile: meglio dirlo dritto («cancella quella col numero più alto»). Non è falso.

Nessun dato vietato nelle righe aggiunte (nessun nome utente, host, login, chiave, token o numero di chat). Nessun costo tolto: il costo del subagente a `:147`, il prezzo a `:270` e le frasi su `Macchina` vuota e sui lavori che il computer non conosce (`:293`) restano.

### Osservazioni fuori ambito

- `bacheche.md:266`: «dopo l'aggiornamento» vale per il lavoro aperto prima dell'aggiornamento; per il lavoro «avviato con le bacheche spente» della stessa riga la condizione giusta sarebbe «con le bacheche accese». Sfumatura, non blocca.
- I Minor 2, 3, 6, 8, 9, 11 della revisione non erano nel giro e non sono stati toccati.
- Per il controller, come già detto nella revisione: la ruling di `carry.md:72` (spec 12.2, Task 16) va rovesciata nel senso di I1.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
