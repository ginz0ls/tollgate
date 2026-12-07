# Giro di correzione 1 della revisione finale (C4b-1)

Implementatore opus, worktree `.claude/worktrees/c4b`, ramo `c4b-bacheche`, base `f9f5af9`. Un solo giro, una sola corsa della suite. Nessun subagente, nessun `gh` vero, nessuna rete, nessun `bin/tollgate board …` fuori dai test.

## Cosa ho cambiato

### F1 (important): il veto degli effetti superato dall'hook di un subagente, scritto come costo (il codice non cambia)
- `docs/uso/bacheche.md:146` (riga del veto in «Quando la scheda resta indietro»): «Un limite, fino a C4b-2: se il comando fermato l'ha lanciato un subagente (un agente che Claude fa lavorare per sé), o se un subagente sta ancora lavorando, la scheda torna in `In corso` appena quel subagente fa qualcos'altro o finisce, anche se serve ancora il tuo sì.» Ho usato la forma «fino a C4b-2», la stessa delle altre due frasi della pagina, così resta dentro ciò che `test_boards_page_part1_only` ammette.
- spec del nucleo `:1681` (12.2, «Le cose in attesa»), in fondo ai costi: stesso `session_id`, `session_seen` aggiornato anche con `agent_id`, il primo hook del subagente o il suo `SubagentStop` supera il veto; F1, scelta dell'utente del 07/12/2026; la regola cambierà nella parte 2 (veto superato solo da un hook del coordinatore).
- progetto di C `:112`: nota datata «Nota del 7/12/2026, a C4b-1 costruita» in 4.3, subito dopo le scelte dell'utente dell'1/12/2026 (la scelta (2) è quella dell'attesa per un comando fermato), con il motivo, il rinvio alla parte 2 e il costo.
- test: `tests/test_docs.py` `test_boards_page_effect_wait_subagent` (la riga del veto della sezione vuole `subagente`; RED prima); `tests/test_boards.py:760` `HookTest.test_subagent_hook_ends_effect_wait` (veto in un `PreToolUse` di Bash con `agent_id`: `Aspetta te` e `una tua decisione`; poi `SubagentStop` della stessa sessione: `In corso`, `agente`, `effect_wait` falso), con la docstring che dice che la parte 2 cambia la regola e il test. Questo secondo test fissa il comportamento esistente, quindi era già verde (atteso).

### F3: `log_error`
- `bin/tollgate_core/ghdrain.py:77`: `os.fdopen(..., encoding="utf-8", errors="backslashreplace")`.
- test `tests/test_ghdrain.py:912` `DrainRobustnessTest.test_errors_log_unencodable_text`: un `ValueError` con un surrogato (`\udcff`) non solleva e finisce nel file come `\udcff`. RED prima: `UnicodeEncodeError`.

### F5 e F6: spec 12.2, «La riparazione da sé» (`:1685`)
- «un collegamento tolto a mano non torna» → «torna solo alla prossima riparazione (dopo un fallimento di una voce di quella bacheca)»; in più: un processo ucciso tra `CreateProject` e `LinkRepo` non registra nessun fallimento e lascia la bacheca scollegata fino al primo fallimento di una sua voce (la ruling T5-M1 copre il limite di frequenza e ogni fallimento registrato, non la morte del processo).

### Minori «da correggere»
- **33** `bin/tollgate_core/board_cli.py:265`: «1 scheda del repo in più» al singolare. Test: `tests/test_board_cli.py:475` (`test_status_one_line_for_duplicate_boards`, che prima voleva la forma sbagliata «1 schede»): ora vuole la riga intera al singolare e nessun «1 schede». RED prima.
- **34** `docs/uso/bacheche.md:78`: «al più ogni 10 minuti se non cambia la `Fase` e non si chiude un lavoro»; `:122`: «(e di quelli che aprono una domanda, fermano un comando con effetti o ne eseguono uno che hai approvato)»; `:267`: la riga dei doppioni con «(una sola: `1 scheda del repo in più`)». Test in `test_boards_page`: le due frasi come needle, e le forme al singolare prese dal codice (`_rejected_line` con una voce, `_duplicate_lines` con una scheda) che devono stare nella pagina come «(una sola: `…`)». RED prima (tre subtest).
- **35** progetto di C `:98`: la riga «Piccolo» di 3.1 «vale solo per un lavoro che ha già la scheda (sceso a piccolo, che la tiene fino a `Fatto`): un lavoro nato piccolo non entra nella bacheca, perché prevale la scelta dell'utente di questa sezione (ruling D16f del piano di C4b)».
- **36** spec `:1357` (11.2): «prima con una chiave con il solo `project`, poi con `project` e `repo` (16)».
- **37** spec `:2242` (16): la pagina delle automazioni incorporate scritta accanto al fatto (l'indirizzo è quello di `fatti-verificati.md`, riga 57); per le notifiche «le pagine sulle notifiche lette dal controller il 30/11/2026».
- **38** spec `:2439` (20, riga 39): tolta D18 dall'elenco delle ruling che cambiano la spec.
- **40** progetto di C `:120`: «(non degli hook di controllo, salvo quelli che fermano un comando con effetti o ne eseguono uno approvato: spec del nucleo, 3.2)».
- **41** `bin/tollgate_core/boards.py:93`: docstring `{"fp", "fields", "codes"}`.

Non toccati: la riga `| **C4b` del piano principale, i file approvati, `bin/tollgate_gate/`.

## Test

RED (`final-fix-1-red.log`):
```
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghdrain.DrainRobustnessTest.test_errors_log_unencodable_text tests.test_board_cli.QueueCommandsTest.test_status_one_line_for_duplicate_boards tests.test_docs.DocsTest.test_boards_page tests.test_docs.DocsTest.test_boards_page_effect_wait_subagent tests.test_boards.HookTest.test_subagent_hook_ends_effect_wait
ERROR: test_errors_log_unencodable_text (UnicodeEncodeError: 'utf-8' codec can't encode character '\udcff' ... surrogates not allowed)
FAIL: test_status_one_line_for_duplicate_boards (… 1 schede del repo in più …)
FAIL: test_boards_page (c4b='e non si chiude un lavoro')
FAIL: test_boards_page (c4b='ne eseguono uno che hai approvato')
FAIL: test_boards_page (singular='1 scheda del repo in più')
FAIL: test_boards_page_effect_wait_subagent ('subagente' not found …)
Ran 5 tests — FAILED (failures=5, errors=1); exit 1
```
(`test_subagent_hook_ends_effect_wait` verde già in RED: fissa il comportamento esistente.)

GREEN (`final-fix-1-green.log`):
```
$ PYTHONWARNINGS=error::ResourceWarning python3 -B -m unittest tests.test_ghdrain.DrainRobustnessTest tests.test_board_cli tests.test_docs tests.test_boards
Ran 82 tests in 15.319s
OK
exit 0
```
Nessun «unclosed».

Controlli: nelle righe aggiunte zero occorrenze del nome utente e dell'host (`/usr/bin/grep -F`, confronto senza stamparli) e zero forme di token; nessun `__pycache__`; nessun file nuovo.

## Suite

`suite-final-fix-1.log` (lanciata con lo strumento Bash in background, attesa con il ciclo `until` in primo piano):
```
== Python 3.11.16
Ran 4984 tests in 3294.482s
OK (skipped=16)
== Python 3.13.5
Ran 4984 tests in 3282.973s
OK (skipped=14)
exit 0
```
Nessun «unclosed» né `ResourceWarning`. Commit `7e24b42` «tollgate C4b-1: correzioni della revisione finale (subagenti e attesa scritti, log_error, spec e pagine)», nuovo (nessun amend).

## Autorevisione e dubbi
- La frase della pagina usa «fino a C4b-2» invece di «dalla parte 2 cambierà», per restare nella forma che `test_boards_page_part1_only` e la revisione ammettono («le frasi fino a C4b-2»). Ora le frasi «fino a C4b-2» della pagina sono tre.
- Il motivo nella nota del progetto di C («cambiare quando un'attesa finisce tocca il produttore e gli hook, e conta soprattutto per l'avviso Telegram della parte 2») è ricavato da F1 della revisione e dalla ruling F1; non è una frase dell'utente.
- `test_subagent_hook_ends_effect_wait` non ha un RED: per sua natura fissa un comportamento che c'è già.
