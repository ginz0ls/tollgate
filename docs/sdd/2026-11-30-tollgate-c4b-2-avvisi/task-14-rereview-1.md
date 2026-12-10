# Ri-revisione del giro di correzione 1 del Task 14 (C4b-2)

Commit `a6b13f0` (FIX_BASE `f877c93`). Pacchetto letto una volta: `review-f877c93..a6b13f0.diff`. Righe citate: quelle dei file nel commit (`git show a6b13f0:<file>`).

Prove rifatte su una copia `git archive a6b13f0` in `/tmp/tollgate-rev-…` (repo con `git init` e `GIT_CONFIG_GLOBAL=/dev/null`, `HOME` e stato temporanei, `fakegh`, nessuna rete; copia, `HOME` e script di prova cancellati alla fine, nessun processo rimasto). Eseguiti: i quattro test della correzione (verdi) e sette prove mie, 11 test in tutto, `OK`. La suite non è stata rilanciata.

Il report nomina i test e ne dà i log: `task-14-fix-1-red.log` (4 fallimenti, `exit 1`), `task-14-fix-1-green.log` (444 test, `OK`), `suite-task-14-fix-1.log` (5136 test su entrambi gli interpreti, `exit 0`). Ciò che afferma sul codice torna con il diff.

### Verdetti sui rilievi

**[I1: un lavoro non rivendicato non cede mai, e `board align` sovrascrive la scheda dell'altra macchina]** — INDIRIZZATO.
- `bin/tollgate_core/ghops.py:816`: `other_machine` quando `Macchina` è piena e diversa da `payload.get("machine")`, anche senza `machine` nel payload.
- Prova della revisione rifatta (`tests/test_boards.py:1566`, verde sulla copia): lavoro non rivendicato, scheda con `Macchina = ffff0000` e «In revisione» → `status_moved` e `other_machine` tutte e due `reported`, nessuna voce riaperta, lavoro ceduto, scheda su GitHub invariata.
- D3 regge: non rivendicato con `Macchina` assente o vuota → nessuna differenza, non ceduto (prova mia P3; `tests/test_ghops.py:1323`).
- Dopo il proprio `claim` e due allineamenti il lavoro non cede (prova P2).
- Ceduto e poi `claim`: la cessione si toglie, `Macchina` torna a questa, nessuna differenza (prova P4).

**[I2: la cessione si dimentica alla chiusura prima che il giro sia chiuso]** — INDIRIZZATO.
- `bin/tollgate_core/boards.py:483-500`: alla chiusura `_forget_work` tiene `other_machine` come unico codice della voce; lo toglie solo `claim`.
- Prova della revisione rifatta (`tests/test_boards.py:1593`, verde): ceduto, chiuso, un giro, `board_seen` rimesso indietro, un altro giro → nessuna `field_value` in attesa, lavoro ancora ceduto, `reported() == {}`.
- La pulizia per un lavoro non ceduto resta vera (prova P7): chiuso con `issue_closed` e `duplicate_board` segnalate → voce di `board_reported` tolta, `board_claimed` tolto, scheda finale «Fatto» in coda.
- Chi legge `board_reported` fuori da `boards.py` passa da `reported()` o `ceded()` (`session.py:101`, `board_cli.py:435`, `:572`): la voce del lavoro chiuso non compare nella riga di sessione né in `board status`.

**[I3: `status_moved` a vuoto quando la colonna cambia tra la richiesta e l'invio]** — INDIRIZZATO.
- `bin/tollgate_core/boards.py:588-598` (`_column_changed`) e `:611-614`: `apply_align` scarta `status_moved` se la colonna calcolata adesso è diversa da quella del payload.
- Prova della revisione rifatta (`tests/test_boards.py:1616`, verde): `claim`, domanda, svuotamento → `differences == []`, nessuna riapertura, scheda «Aspetta te».
- Una differenza vera non si perde (prova P5): colonna spostata a mano su GitHub, colonna locale ferma → `status_moved` `fixed`, scheda tornata «In corso».
- Spostata a mano e colonna locale cambiata dopo la richiesta (prova P6): differenze `[]`, ma la scheda arriva giusta («Aspetta te») perché la `field_value` nuova parte prima dell'allineamento.

### Danni nuovi nel diff della correzione

Nessun Critical, nessun Important.

**Minor 1. Un lavoro può cedere a se stesso.** `bin/tollgate_core/ghops.py:816`, con `bin/tollgate_core/boards.py:547-548` (il payload porta `machine` solo per un lavoro rivendicato).
- Cosa: per un lavoro non rivendicato, una `Macchina` uguale all'id di questa macchina conta come «di un'altra».
- Prova P1: lavoro 1 rivendicato qui (`Macchina` = questa), chiuso; lavoro 2 sulla stessa issue non rivendicato; allineamento → `[{"code": "other_machine", "action": "reported"}]`, `ceded()` vero, `Macchina` sulla scheda uguale all'id di questa macchina.
- Quando succede: la scheda porta già l'id di questa macchina e il lavoro aperto non è rivendicato. Cioè un lavoro nuovo sulla stessa issue di uno chiuso, avviato con le bacheche spente (o con l'errore di `claim` preso come avviso, `start.py:73-81`); oppure un ripristino del DB a prima del `claim`.
- Effetto: niente scheda, niente `assignee`, niente avvisi per quel lavoro, e `board status` dice «altra macchina», finché l'utente non rilancia `start` o `adopt`. Prima della correzione questo caso non cedeva.
- Perché Minor: serve la combinazione di due condizioni rare, si vede nello stato e si ripara con un comando.
- Come correggere: mandare l'id di questa macchina nel payload di `align` sempre, per il confronto (D3 riguarda il campo scritto sulla scheda, non la lettura); un lavoro non rivendicato cede solo a un id diverso dal proprio.

**Minor 2. `status_moved` vera scartata senza traccia, in un caso stretto.** `bin/tollgate_core/boards.py:611-614`.
- Serve tutto insieme: colonna spostata a mano, colonna locale cambiata dopo la richiesta, e la `field_value` nuova di `Status` non arrivata (abbandonata o rifiutata dal filtro). Prima la riapertura la sistemava; ora resta fino al prossimo `board align`, che nessuno lancia da solo. Non provato (ragionato sul codice).
- L'evento `sync` non dice che un codice è stato scartato.

**Minor 3. La lettera della decisione 26 non è più vera per i ceduti.** `bin/tollgate_core/boards.py:483-500`.
- «`refresh` toglie la voce di un lavoro che si chiude»: per un lavoro ceduto la voce resta come `["other_machine"]`, per sempre (una per lavoro ceduto e chiuso). Il report lo dichiara. Va scritto nella spec (Task 16).

**Minor 4. Riga di 162 caratteri nella docstring.** `bin/tollgate_core/ghops.py:785`. È l'unica oltre 120 in `ghops.py` e `boards.py`.

### Osservazioni fuori ambito

- `docs/uso/bacheche.md:266` e `:270` (Task 15): «due computer con quel lavoro si scrivono sopra la scheda come prima» non è più del tutto vero dopo I1. Il report lo segnala; non verificato da me (pagine in correzione nel worktree, non lette).
- Il Minor 6 della revisione (voce in `board_reported` di un lavoro chiuso dopo l'allineamento) resta, come dice il report. I Minor 1-5 e 8 della revisione non erano in questo giro.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Quattro Minor nuovi; il primo (un lavoro che cede a se stesso) ha una correzione di poche righe e conviene farla prima della spec.
