# Ri-revisione del giro di correzione 1 della revisione finale (C4b-1)

Pacchetto: `review-finale-fix1-f9f5af9..7e24b42.diff` (un commit, `7e24b42`, 10 file, 70 righe aggiunte e 16 tolte). Ri-revisore Fable, in sola lettura. Il diff è stato letto una volta; le frasi nuove dei documenti sono state rilette nei file al commit (HEAD del worktree = `7e24b42`, albero pulito). Nessun test lanciato: non c'era un dubbio preciso che lo chiedesse, e i log (`final-fix-1-red.log`, `final-fix-1-green.log`, `suite-final-fix-1.log`) dicono ciò che dice il report. Nessun `gh`, nessuna rete, nessun subagente.

Fuori da questo giro per ruling: F2, F4, F7 (non verificati).

## Verdetti sui rilievi

**F1 (important): un hook di un subagente chiude l'attesa per un effetto; si scrive il costo, il codice non cambia.** INDIRIZZATO.
- Pagina: `docs/uso/bacheche.md:146`, nella riga del veto di «Quando la scheda resta indietro»: «Un limite, fino a C4b-2: se il comando fermato l'ha lanciato un subagente (un agente che Claude fa lavorare per sé), o se un subagente sta ancora lavorando, la scheda torna in `In corso` appena quel subagente fa qualcos'altro o finisce, anche se serve ancora il tuo sì.» Parole semplici, i due casi di F1 ci sono tutti e due.
- Spec 12.2, «Le cose in attesa» (`docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1681`), in fondo ai costi: stesso `session_id`, `session_seen` aggiornato anche con `agent_id`, scelta dell'utente del 07/12/2026, la regola cambia nella parte 2.
- Progetto di C (`docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md:112`): «Nota del 7/12/2026, a C4b-1 costruita», in 4.3 subito dopo le scelte dell'1/12/2026, con il motivo, il rinvio alla parte 2 e il costo.
- Test della parola: `tests/test_docs.py`, `test_boards_page_effect_wait_subagent` (una sola riga del veto nella sezione, e deve contenere `subagente`); rosso prima nel log RED.
- Test del comportamento: `tests/test_boards.py:760`, `HookTest.test_subagent_hook_ends_effect_wait`: `PreToolUse` di Bash con `agent_id` (esce 2, `Aspetta te`, `una tua decisione`), poi `SubagentStop` della stessa sessione (`In corso`, `agente`, `effect_wait` falso). La docstring dice che la parte 2 cambia la regola e il test. Verde già prima, com'è giusto per un test che fissa un comportamento esistente.
- Il codice del produttore e di `runner` non è nel diff: non è cambiato, come vuole la ruling.

**F3 (minor): `log_error` può sollevare.** INDIRIZZATO. `bin/tollgate_core/ghdrain.py:77`: `os.fdopen(fd, "a", encoding="utf-8", errors="backslashreplace")`. Test `tests/test_ghdrain.py:912`, `DrainRobustnessTest.test_errors_log_unencodable_text`: un `ValueError` con `\udcff` non solleva e la riga finisce con `percorso a\udcffb`. Nel log RED: `UnicodeEncodeError`.

**F5 (minor): processo morto tra `CreateProject` e `LinkRepo`.** INDIRIZZATO. Spec 12.2, «La riparazione da sé» (`:1685`), tra i costi: «un processo ucciso tra la creazione del Project e il collegamento (`CreateProject` e `LinkRepo`) non registra nessun fallimento e lascia la bacheca scollegata fino al primo fallimento di una sua voce (la ruling T5-M1 copre il limite di frequenza e ogni fallimento registrato, non la morte del processo)».

**F6 (minor): spec e pagina in disaccordo sul collegamento tolto a mano.** INDIRIZZATO. Spec `:1685`: «un collegamento tolto a mano torna solo alla prossima riparazione (dopo un fallimento di una voce di quella bacheca)», come `docs/uso/bacheche.md:116`.

**Minore 33: «1 schede del repo in più».** INDIRIZZATO. `bin/tollgate_core/board_cli.py:265-267`: `scheda` con un conto di 1, `schede` altrimenti. Test `tests/test_board_cli.py:475-478`: la riga intera al singolare e nessun «1 schede»; rosso prima.

**Minore 34: `bacheche.md:78` e `:122` incomplete; singolare controllato a mano.** INDIRIZZATO, tutti e tre i pezzi. `:78`: «al più ogni 10 minuti se non cambia la `Fase` e non si chiude un lavoro». `:122`: «(e di quelli che aprono una domanda, fermano un comando con effetti o ne eseguono uno che hai approvato)». Singolare: `tests/test_docs.py`, in `test_boards_page`, prende le due righe dal codice (`_rejected_line` con una voce, `_duplicate_lines` con una scheda) e le vuole nella pagina come «(una sola: `…`)»; la pagina le ha a `:263` e `:266`. Le due frasi nuove sono anche needle del test.

**Minore 35: nota del progetto `:98`, la riga «Piccolo» «non vale».** INDIRIZZATO. Progetto di C `:98`: «vale solo per un lavoro che ha già la scheda (sceso a piccolo, che la tiene fino a `Fatto`): un lavoro nato piccolo non entra nella bacheca, perché prevale la scelta dell'utente di questa sezione (ruling D16f del piano di C4b)». È la ruling D16f.

**Minore 36: spec 11.2 «rifatta con una chiave piccola».** INDIRIZZATO. Spec `:1357`: «l'ha rifatta prima con una chiave con il solo `project`, poi con `project` e `repo` (16)».

**Minore 37: spec 16, automazioni senza la loro pagina, notifiche.** INDIRIZZATO. Spec `:2242`: la pagina delle automazioni incorporate con il suo indirizzo (uguale, carattere per carattere, a quello di `fatti-verificati.md:57`) e «le pagine sulle notifiche lette dal controller il 30/11/2026».

**Minore 38: D18 tra le ruling che cambiano la spec.** INDIRIZZATO. Spec `:2439`: D18 non c'è più (zero occorrenze nella riga); D17 e D19 restano.

**Minore 40: progetto `:119` senza l'eccezione degli hook di controllo.** INDIRIZZATO. Progetto di C `:120` (la riga è scesa di una per la nota nuova): «(non degli hook di controllo, salvo quelli che fermano un comando con effetti o ne eseguono uno approvato: spec del nucleo, 3.2)». Coerente con `bacheche.md:122`.

**Minore 41: docstring di `boards.refused`.** INDIRIZZATO. `bin/tollgate_core/boards.py:93`: `{"fp", "fields", "codes"}`.

## Controlli chiesti in più

- **Riga `| **C4b` del piano principale:** il piano principale non è tra i file del diff; «C4b-1 unita su» ha zero occorrenze nel diff.
- **File approvati:** nessuno toccato. I dieci file del diff sono tre moduli di `bin/tollgate_core/`, la spec del nucleo, il progetto di C, `docs/uso/bacheche.md` e quattro file di test. Niente in `skills/`, `templates/`, `docs/profili/`, `agents/`, `spikes/`, `bin/tollgate_gate/`.
- **Nomi, login, id, repo di prova:** nelle 70 righe aggiunte zero occorrenze del nome utente, dell'host e del nome git (confronto senza stamparli), zero forme di token, zero id di nodo o numeri lunghi. L'unico repo nominato è `github.com/prova/due`, il repo finto che il test usava già; `a-prova` è l'`agent_id` finto del test nuovo. Gli indirizzi sono solo pagine di `docs.github.com`.
- **Nomi della parte 2 come già fatti:** no. La pagina d'uso dice «fino a C4b-2» (la forma che `test_boards_page_part1_only` ammette) e non nomina Telegram; la spec e il progetto di C parlano della parte 2 al futuro.
- **Report contro diff:** ogni file:riga del report corrisponde. I test sono nominati, RED e GREEN hanno comando e uscita; la suite è `exit 0` su Python 3.11 e 3.13 (4984 test), senza «unclosed» né `ResourceWarning` nel log.

## Danni nuovi nel diff della correzione

Nessuno Critical o Important. Tre Minor, tutti di testo:

- **Minor.** Spec `:1681` e progetto di C `:112`: «il primo hook di quel subagente» e «finisce con il primo hook della sessione» dicono un po' più del codice. Una lettura non supera il veto, perché il wrapper esce prima di Python e `session_seen` non cambia (lo fissa il test subito prima, `tests/test_boards.py:746-758`, e la stessa frase della spec lo dice poche parole prima: «l'attesa resta se dopo il veto il modello fa solo letture»). La pagina d'uso è giusta («appena quel subagente fa qualcos'altro o finisce»). La formula viene dalla revisione finale e dalla ruling, non è un'invenzione della correzione. Si sistema con «il primo hook di quel subagente che non è una lettura» quando la parte 2 riscrive la regola.
- **Minor.** Progetto di C `:98`: «sceso a piccolo … la tiene fino a `Fatto`» ora è detto due volte in due frasi di fila. Solo ripetizione, il senso è giusto.
- **Minor.** Spec `:2439`, riga 39 dello storico: l'elenco delle ruling che hanno cambiato la spec non nomina quelle del giro finale (F1, F5 e F6), che hanno cambiato 12.2. Le sezioni toccate sono già tutte elencate (11.2, 12.2, 16, 20). Il brief non lo chiedeva.

## Osservazioni fuori ambito

- `test_subagent_hook_ends_effect_wait` fissa l'esito (`In corso` dopo `SubagentStop`), non la strada: non distingue se il veto è superato da `session_seen` o da un evento del lavoro registrato da `SubagentStop`. Per ciò che la ruling chiede basta; la parte 2, che cambia la regola, dovrà guardare tutte e due le strade di `_effect_veto` (`boards.py:231-236`).

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Rilievi chiusi: F1, F3, F5, F6 e i minori 33, 34, 35, 36, 37, 38, 40, 41. Tre minori nuovi di testo, che non bloccano il merge.
