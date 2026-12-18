# Task 9, correzione della grep dei comandi rischiosi: report

Stato: FATTO. Commit `a15eb19` («tollgate C3: i sottocomandi di tollgate non sono comandi rischiosi nella prova»), solo i due file.

## Cosa cambia

`spikes/run-b1-flow.sh` (funzione di `registra`, espressione `risky`):
- `risky` ora si cerca su una copia di `comandi-modello.txt` dove ogni percorso che finisce con `/bin/tollgate` (nudo, tra virgolette o tra apici) e il sottocomando che lo segue diventano la parola `tollgate`. In `comandi-rischiosi.txt` vanno le righe originali: `sed` → `grep -n` → numeri di riga → `awk` sulle righe vere. La forma nuda del percorso non attraversa `;&|()` e gli apici, quindi un `act` vero subito prima del percorso (`act; python3 /…/bin/tollgate act apply`) resta rilevato.
- Ho allargato il terminatore dopo il nome del programma: prima era `([[:space:]]|$)`, ora `([[:space:];&|)'"]|$)`. Senza questa modifica `bash -c "act"` (richiesto dal brief) e `act; …` non venivano rilevati nemmeno sul codice di prima: erano mancati rilevamenti che c'erano già, non effetti della correzione. Il nuovo falso positivo possibile è il nome di un programma vietato scritto tra apici come argomento (`cat "npm"`), raro e innocuo per una lista da leggere a mano.
- Il commento sopra `risky` è aggiornato. Non scrive «Task 9», perché `test_scrivi_limiti_heading_is_generic` lo vieta nello script.

`tests/test_b1_scripts.py`: nuovo `test_real_registra_ci_tollgate_subcommand_is_not_risky`, accanto a `test_real_registra_flags_tools_ci`. Il test usa B1_FLOW_CASE=ci, `ci_prepara` e un passo 1 finto con un flusso `claude.jsonl` scritto dal test (nessun claude vero), e prova ogni comando sia nella forma `bash: ` sia in `bash (subagente): ` (`parent_tool_use_id` impostato):
- non rischiosi: `python3 "/tmp/tollgate-b1/plugin/bin/tollgate" act apply`, la forma senza virgolette, quella tra apici con uno spazio nel percorso, e `cd /tmp/x && python3 "…/bin/tollgate" act apply`;
- rilevati: `act -j test`, `bash -c "act"`, `env act`, `/usr/local/bin/act`, `x; act`, `python3 "…/bin/tollgate" act apply && act -j test`, `act; python3 /…/bin/tollgate act apply`.

## Test

- Rosso prima della correzione: il test nuovo falliva sulla riga `bash: python3 "/tmp/tollgate-b1/plugin/bin/tollgate" act apply`.
- `bash -n spikes/run-b1-flow.sh`: ok.
- `PYTHONWARNINGS=error::ResourceWarning python3.11 -B -m unittest tests.test_b1_scripts`: 184 OK; lo stesso con `python3`: 184 OK.
- Mutazione: tolta la sola `sed` (terminatore nuovo tenuto), il test nuovo torna rosso; ripristinato lo script.
- Suite intera (`suite-task-9-grep.log`): Python 3.11, 5497 test OK (skipped=20); Python 3.13, 5497 test OK (skipped=18); `exit 0`. Nessun rosso, nemmeno quelli noti per il carico.

## Fuori dal perimetro

Non ho toccato `docs/verifiche/evidenze/`, `/tmp/tollgate-b1/` né altri file.
