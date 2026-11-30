# Task 8 — giro di correzione 1

La revisione (`task-8-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Per il Task 9», con le sonde) non ha rilievi Critical; ha due **Important** e nove minori. Per ognuno prima un test che fallisce, poi la correzione.

## Important (da correggere)

**I1. Il test sull'AST non vede un produttore che usa un alias del modulo, `_enqueue`, o un involucro dentro `ghqueue.py`** (`tests/test_outbound_canaries.py:128-143`, `:201-217`).
Decisione del controller (ruling): la forma più semplice e più severa. (a) Ogni modulo di `bin/` che **importa** `ghqueue` in qualunque forma (`import … ghqueue`, `from … import ghqueue`, con o senza `as`, `from …ghqueue import <qualunque nome>`) deve stare in uno di due elenchi espliciti del test: `COVERED_PRODUCERS` (chiama `submit`: ha il suo caso dei canarini) o `QUEUE_READERS` (non chiama mai `submit` né `_enqueue`: per ognuno il test verifica sull'AST che nessun nome legato al modulo, alias e assegnazioni semplici comprese, sia usato con `.submit` o `._enqueue`, e che non importi `submit` né `_enqueue` per nome). In C4a tutti e due gli elenchi sono vuoti (lo aggiorneranno i Task 9 e 10 con `ghdrain`, `board_cli`, `snapshot`, `session`, come lettori). (b) Dentro `ghqueue.py`: `_enqueue` è chiamata solo da `submit`, e `submit` non è chiamata da nessun'altra funzione del file. I casi di prova del rivelatore prendono tutte le forme della tabella della revisione (ognuna deve essere vista).

**I2. Un link di terzi senza schema passa: `//host/x`** (`outbound.py:76`, `:176-180`). Una parola che comincia con `//` seguito da una lettera o una cifra è `url`; «// commento» con lo spazio passa. Casi in `test_forbidden_strings` per `[x](//evil.example/x)`, `<a href=//evil.example/x>x</a>`, `//evil.example/x` e per lo schema scritto come entità (`https&#58;//evil.example/x`); un caso in `test_links_and_routes_pass` per «// nota».

## Minori da correggere nello stesso giro (decisione del controller: stessi file, stessa corsa)

- m1. `«»“”‘’` tra i separatori delle parole: `«/tmp/x»` e simili → `abs_path`; `«https://github.com/o/r/issues/3»` passa. Un link ammesso seguito da `!`, `.`, `,` o `)` passa (punteggiatura finale tolta prima del confronto). Le radici di sistema senza distinguere le maiuscole (`/TMP/x`, `/users/x`) → `abs_path`; `\\server\share` → `abs_path`.
- m2. Per il confronto si tolgono tutti i caratteri di categoria Unicode `Cf` (non si rifiutano: lo ZWJ serve alle emoji): un BOM davanti a un percorso, uno ZWNJ dentro il nome utente o dentro una forma di token non fanno più passare.
- m3. Tetto alla lunghezza grezza: un `title` o un `text` la cui lunghezza grezza supera il doppio del massimo è rifiutato (`type`), anche se senza gli spazi invisibili starebbe nel massimo.
- m4. `submit` controlla i suoi argomenti: `issue` è `None` o un intero ≥ 0 (un booleano no), `work` è `None` o un intero > 0: altrimenti `ValueError` subito, come per il tipo sconosciuto.
- m5. `host` e `user` si cercano nel testo intero (senza maiuscole, con i confini di parola), togliendo solo proprietario e repo dei link ammessi: un nome utente con un apostrofo o un altro separatore dentro si riconosce.
- m6. L'esenzione di proprietario e repo di un link ammesso vale solo per nomi di GitHub: proprietario `[A-Za-z0-9-]{1,39}`, repo `[A-Za-z0-9._-]+`; `https://github.com/nome:22` e `https://github.com/#nome` non esentano niente.
- m7. Test che mancano: `session` diverso da `None` asserito sull'evento; `submit` dentro una transazione già aperta (riga ed evento coerenti); `value` con `option` tra i tipi stringa dei canarini; un `text` con `\r\n` (resta `control`: dillo nel test con un commento, il produttore normalizza gli a capo).

Non in questo giro (nel ledger): m8 (una chiave non dichiarata a forma di identificatore finisce nell'evento: le chiavi sono costanti del codice, lo scrive il Task 11 nelle interfacce); m9 (documenti, Task 11 e Task 10).

## Come

Stesse regole di `implementer-rules.md` e delle cautele del brief (canarini e valori ostili finti; mai il vero nome utente, host o home in un file o in un messaggio d'asserzione; forme di token a pezzi; mai lo stato vero di tollgate né il file vero del token; mai amend). Test mirati (`python3 -B -m unittest tests.test_outbound tests.test_outbound_canaries tests.test_ghqueue tests.test_analysis_isolation tests.test_layers`), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-8-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: filtro, guardia dei produttori più severa e link senza schema (giro 1 di revisione)», con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Aggiungi «Fix round 1» in fondo a `task-8-report.md`, con l'elenco aggiornato dei limiti dichiarati del filtro e dei falsi rifiuti voluti (serve al Task 10 per la pagina d'uso). Rispondi solo con Status, commit, una riga sui test, dubbi.
