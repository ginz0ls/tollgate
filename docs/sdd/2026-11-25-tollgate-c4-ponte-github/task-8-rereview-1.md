# Task 8: ri-revisione del giro di correzione 1

Ri-revisore: Fable. Pacchetto `review-4601a71..cbbbf65.diff` (commit cbbbf65), letto una volta per intero, con `task-8-review.md`, `task-8-fix-1.md` e «Fix round 1» di `task-8-report.md`.
Sonde e test mirati: su una copia `git archive cbbbf65` in una cartella temporanea mia (`/tmp/tollgate-rev-…`, repo a sé, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`), cancellata alla fine. `Forbidden` con valori finti (`/home/finto-u`, `scatola-finta`, `finto-u`). Nessun test nel worktree vivo, nessuna suite, nessuna rete, nessun `gh`.
Test mirati sulla copia: `tests.test_outbound tests.test_outbound_canaries tests.test_ghqueue tests.test_analysis_isolation tests.test_layers` → 69 test, OK (Python 3.13); i due file del task anche su 3.11, OK. Suite non rilanciata: vale l'evidenza del report e di `suite-task-8-fix-1.log` (4798 test, OK, `exit 0`).
Il report nomina i test che coprono ogni modifica e mostra RED e GREEN; ciò che afferma corrisponde al diff, con le eccezioni scritte sotto («Danni nuovi», N3 e N6).

### Verdetti sui rilievi

**I1. Il test sull'AST non vede alias del modulo, `_enqueue`, involucri in `ghqueue.py`** — INDIRIZZATO.
`tests/test_outbound_canaries.py:36-38` (i due elenchi, vuoti), `:137-149` (`imports_queue`), `:152-190` (`queue_writes`), `:193-204` (`queue_internal_calls`), `:264-314` (il test). Rifatte le sei forme della tabella della revisione: tutte viste sia come importazione sia come scrittura (`as queue`, `from . import ghqueue as gq`, `import tollgate_core.ghqueue as gq`, `q = ghqueue`, `from .ghqueue import _enqueue`, `ghqueue._enqueue`). Involucro dentro `ghqueue.py`: visto (`{"submit": {"board"}}`), come un alias al livello del modulo (`put = submit`) e una seconda chiamata a `_enqueue`. Sul file vero l'esito è `{"_enqueue": {"submit"}}` (`:313-314`; `bin/tollgate_core/ghqueue.py:161` è l'unica chiamata). L'uguaglianza tra importatori e unione degli elenchi (`:306`) fa fallire anche una voce vecchia. Restano forme non viste, fuori dalla tabella: vedi N1.

**I2. Un link di terzi senza schema passa: `//host/x`** — INDIRIZZATO.
`bin/tollgate_analysis/outbound.py:79` (`_SCHEMELESS`), `:192`. Rifatte: `[x](//evil.example/x)`, `<a href=//evil.example/x>x</a>`, `//evil.example/x`, `https&#58;//evil.example/x` → `url`; anche `![i](//…)`, `[x]: //…`, `https&colon;//…`. «// nota», «a // b», «e//o», «//» → passano. Casi in `tests/test_outbound.py:172-174` e `:233`. Restano forme sorelle che passano: vedi N2.

**m1. Virgolette tipografiche, punteggiatura dopo un link ammesso, radici senza maiuscole, `\\server\share`** — INDIRIZZATO.
`outbound.py:76` (`_WORD` con `«»“”‘’`), `:82` e `:193` (`_LINK_TAIL`), `:87` (`(?i:…)` e `\\\\`). Rifatte: `«/tmp/x»`, `“/tmp/x”`, `‘~/x’`, `/TMP/x`, `/users/x`, `\\server\share` → `abs_path`; `«https://github.com/o/r/issues/3»`, lo stesso link seguito da `!`, `.`, `,`, `)`, `).` → passa; `https://example.com/x.` resta `url`. Test: `tests/test_outbound.py:175-177`, `:234-236`.

**m2. Solo lo spazio invisibile di `defuse` si toglieva** — INDIRIZZATO.
`outbound.py:112-116`. Rifatte: BOM e word joiner davanti a `/tmp/x` → `abs_path`; ZWNJ dentro il nome utente → `user`; trattino morbido dentro l'host → `host`; ZWNJ dentro una forma di token → `token`; due emoji con ZWJ → passano. Test: `:178-180`, `:236`. Un effetto collaterale: N4.

**m3. Nessun tetto alla lunghezza grezza** — INDIRIZZATO.
`outbound.py:119-121`, usato a `:125`, `:143`, `:159`. Rifatte: 2000 + 2000 invisibili passa, 2000 + 2001 e 2000 + 100.000 → `type`; `title` 256 + 257 → `type`; `titles` e `value.option` coperti da `_title_ok`. 2000 `@` dopo `normalize` (4000 grezzi) passano: il tetto non rompe `defuse`. Test: `tests/test_outbound.py:123-131`.

**m4. `submit` non controllava `issue` e `work`** — INDIRIZZATO.
`bin/tollgate_core/ghqueue.py:128-129`, `:143-147`, prima del controllo «spento». Test `test_submit_checks_arguments` (`tests/test_outbound_canaries.py:373-381`): otto valori sbagliati → `ValueError`; `None`/`None` e `issue=0` entrano. Nota: nessun caso prova «anche da spento» (si vede dall'ordine del codice).

**m5. Un nome utente con un separatore dentro non si riconosceva** — INDIRIZZATO.
`outbound.py:188-206`: i nomi si cercano nel testo intero, con spazi al posto di proprietario e repo dei link ammessi. Rifatte con un nome finto con l'apostrofo: riconosciuto in una frase, tra parentesi, accanto a un link ammesso; dentro una parola più lunga no. Test: `tests/test_outbound.py:212-216`. Una piccola regressione: N5.

**m6. Esenzione più larga dei nomi di GitHub** — INDIRIZZATO.
`outbound.py:86`. Rifatte: `https://github.com/finto-u.scatola-finta:22` → `host` e `user`; `https://github.com/#finto-u`, `…/finto-u:22`, `…/~finto-u`, `…//finto-u` → `user`; il nome nel percorso, nella query o nel frammento dopo proprietario e repo → `user`. Il link ammesso con il nome come proprietario (anche con `.`, `)`, `»` in coda) passa. Test: `:181-183`.

**m7. Test che mancavano** — INDIRIZZATO.
`session` asserito su ogni evento (`tests/test_outbound_canaries.py:244`, `:255-256`); `value` con `option` (`:58`, soglia 17 × 5); `test_submit_joins_open_transaction` (`:383-397`: rollback toglie riga ed evento, commit li tiene); `\r\n` → `control` con il commento (`tests/test_outbound.py:210-211`).

### Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Minori:

- **N1 (Minor). La guardia non guarda i moduli che arrivano a `ghqueue` senza importarlo** (`tests/test_outbound_canaries.py:298-299`: `queue_writes` gira solo sugli importatori). Provato: `import tollgate_core` poi `tollgate_core.ghqueue.submit(1)`; `from . import ghdrain` poi `ghdrain.ghqueue.submit(1)` (passando da un lettore legittimo); `__import__("tollgate_core", fromlist=["ghqueue"]).ghqueue.submit(1)` → `imports_queue` falso, quindi modulo ignorato, anche se `queue_writes` sullo stesso sorgente dà `{"submit"}`. Nessun modulo di `bin/` oggi usa `import tollgate_core` intero, quindi non è la convenzione del codebase: per questo Minor. Correzione di una riga: far girare `queue_writes` su ogni modulo di `bin/` e far fallire un non importatore con un uso (oggi in `bin/` non c'è nessun `getattr(…, "submit")` che darebbe un falso allarme).
  Forme dinamiche, chieste dal dispatch:
  - `importlib.import_module("tollgate_core.ghqueue")`, `import_module(".ghqueue", __package__)`, `__import__("tollgate_core.ghqueue")`, `sys.modules["tollgate_core.ghqueue"]`: il modulo è visto come importatore (la stringa con il punto), quindi deve stare in un elenco. Ma l'uso di `submit` sull'oggetto restituito non si vede: se il modulo è tra i lettori, passa.
  - Stringa costruita a pezzi (`"tollgate_core." + "ghqueue"`): non vista.
  - `getattr(mod, "submit")` con la costante: visto. Con il nome in una variabile, `vars(mod)["submit"]`, `mod.__dict__["submit"]`: non visti.
  - Dentro un lettore non si vedono nemmeno: assegnazione a tupla, `:=`, il modulo passato come argomento, il modulo messo in un attributo (`self.q = ghqueue`).
  Va dichiarato (report e, al Task 11, decisione 19): la guardia ferma la distrazione, non chi la vuole aggirare; un lettore non deve passare il modulo `ghqueue` ad altri né prenderlo in modo dinamico.
- **N2 (Minor). Restano forme sorelle di I2 che passano, e il limite scritto nel report non le dice** (`outbound.py:79`, `:192`; report, «Passa un link senza `://`, senza `//` iniziale e senza `www.`»). Provato, nessun problema per: `[x](///evil.example/x)`, `[x](/\evil.example/x)`, `[x](\/\/evil.example/x)`, `https:&#47;&#47;evil.example/x`, `&#47;&#47;evil.example/x`, `_//evil.example/x`, `-//evil.example/x`. Le prime due un browser le legge come `//host` (barre in più e `\` valgono come `/`), la terza e le due con l'entità diventano `//…` o `https://…` dopo il Markdown. Che GitHub le renda come link non l'ho potuto provare (niente rete): «da verificare», senza gravità oltre Minor. Serve intenzione, e il testo di terzi non entra in un payload (guardia di I1). Scelta: o chiuderle (una parola che, tolti i `\`, comincia con due o più `/` o `\` e poi una lettera o una cifra; `&#47`, `&#x2f`, `&sol` come `url`), o scriverle tra i limiti. In ogni caso correggere la frase del report.
- **N3 (Minor). Falsi rifiuti nuovi non scritti nell'elenco del report.**
  - `//` attaccato a una lettera o a una cifra, che non è un link: `//TODO sistemare`, `TODO //fix`, `//nolint`, `x = a //2` → `url` (`outbound.py:79`). Un commento di codice senza lo spazio.
  - Due barre rovesce seguite da una lettera o una cifra: `\\n`, `regex \\d+` → `abs_path` (`outbound.py:87`). `\n` con una barra sola passa.
  - Una rotta con una radice di sistema con la maiuscola: `/Root cause`, `/Home`, `/Run` → `abs_path` (il report dice «in qualunque maiuscola», ma solo con esempi in minuscolo).
  Sono voluti dalla regola e non rendono il filtro inutilizzabile (vedi sotto), ma un produttore di C4b che mette codice in un corpo li incontra: vanno nell'elenco dei falsi rifiuti (li ho messi in «Per il Task 10»).
- **N4 (Minor). Togliere i `Cf` unisce due parole anche quando il carattere si vede** (`outbound.py:116`). Provato: `ab` + U+0600 + `finto-u` → nessun `user` (prima di questo giro quel carattere era un confine di parola, quindi `user`). Alcuni `Cf` hanno un segno visibile (U+0600-U+0605, U+06DD, U+070F). Serve intenzione; da dichiarare, oppure togliere solo i `Cf` senza larghezza.
- **N5 (Minor). Un nome utente con uno spazio dentro non si riconosce più se nel testo lo spazio è doppio o è un a capo** (`outbound.py:203-205`). Provato con il nome finto `mario rossi`: «di Mario Rossi» → `user`; `mario  rossi` (due spazi) e `mario` + a capo + `rossi` → niente. Prima le parole si riunivano con uno spazio solo, quindi scattava. Un nome utente con uno spazio è raro su Linux e macOS. Correzione: nel confronto far valere ogni spazio del nome come `\s+`.
- **N6 (Minor). Limiti dichiarati senza un test.** `_/tmp/x_`, `~~/tmp/x~~`, `-/tmp/x`, `a→/tmp/x`, `/c/Users/altro/x`, `mailto:x`, `example.com/x` (solo `github.com/o/r` e `casa:/tmp/a` hanno un caso in `test_links_and_routes_pass`). Li ho provati: passano tutti, come dice il report. Un caso per ognuno fissa il limite.

Controllati e senza danno:
- Testi normali, tutti passano: «Rivedi «la bozza» entro domani», `3/4`, `29/11/2026`, `e/o`, `sì/no`, `km/h`, `24/7`, `n/a`, `TCP/IP`, «// nota», `/api/v1/users`, `/api/v1/users/42`, `/login`, `/docs/uso`, `src/x.py`, `./run.sh`, `../docs/a.md`, `~5 minuti`, `ore 10:30`, `16:9`, `#12`, `@nome`, `“citazione” ‘interna’`, `l’utente`, `/* c */`, emoji con ZWJ, lettere accentate.
- Link ammessi con punteggiatura: `.`, `,`, `!`, `)`, `).`, `?`, `:`, `;`, tra «», tra `**`, due link separati da virgola, `…/compare/a...b`, `…/issues?q=is:open`, `…/wiki/Foo_(bar)` → passano.
- Nessuna regola nuova fa passare ciò che prima era rifiutato, tranne N4 e N5. L'esenzione ora è più stretta; i separatori nuovi non spezzano home, token, host o utente (si cercano nel testo intero).
- La guardia non fallisce per un modulo legittimo: oggi nessun modulo di `bin/` importa `ghqueue` (lo nominano solo `outbound.py` e `ghops.py`, in testi che non finiscono con `.ghqueue`). Fallisce «per prudenza» in tre casi da sapere (vedi «Per il Task 9»).
- `_length_ok` con `defuse`: il rapporto massimo è 2 (`@` → `@` più uno spazio invisibile), quindi `normalize` non può far rifiutare un testo valido.

### Osservazioni fuori ambito

- `bin/tollgate` (lo script d'ingresso, Python senza estensione) non è tra i file che la guardia legge (`BIN.rglob("*.py")`, già così prima di questo giro). Oggi importa solo `tollgate_core.cli` e `tollgate_gate.cli`.
- Falsi rifiuti che c'erano già e non sono nell'elenco: un link ammesso tra `_…_` (`_https://github.com/o/r_`) o seguito da `…`, o con `@` nel percorso (`…/a@2x.png`) → `url`; `a:/b` e `C:\` (una lettera e `:/` o `:\`) → `abs_path`.
- U+2028 e U+2029 (separatori di riga, non `Cc`) passano in un `title`: non toccato dal giro.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Sei minori nuovi (N1-N6). N1 e N5 si chiudono con una riga ciascuno; N2, N3, N4 e N6 si possono chiudere dichiarandoli nel report e nella pagina d'uso. Decide il controller se farli ora o metterli nel ledger.

## Per il Task 9

Vale tutto «Per il Task 9» di `task-8-review.md`, con questi aggiornamenti:

- **Gli elenchi della guardia.** Ogni modulo di `bin/` che importa `ghqueue` (`ghdrain`, `board_cli`, `snapshot`, `session`, …) va aggiunto a `QUEUE_READERS` in `tests/test_outbound_canaries.py:37`, con il percorso relativo a `bin/` (`tollgate_core/ghdrain.py`). Senza, `test_submit_callers_are_covered` fallisce. Anche una voce di troppo lo fa fallire.
- **Cosa non può fare un lettore.** Nominare `submit` o `_enqueue` sul modulo, in nessuna forma; importare `submit`, `_enqueue` o `*` da `ghqueue`. La guardia fallisce «per prudenza» anche con: un `getattr(qualunque_cosa, "submit")` nel modulo; una stringa che finisce con `.ghqueue` (anche un messaggio o una docstring che termina così) in un modulo non in elenco; dentro `ghqueue.py`, qualunque `.submit` o nome `submit`/`_enqueue` fuori da `submit` (anche `pool.submit(…)`).
- **Cosa la guardia non vede** (da non fare, e da coprire con `test_only_submit_and_drain_write`): un modulo che arriva alla coda senza importarla (`tollgate_core.ghqueue.submit`, `ghdrain.ghqueue.submit`); il modulo `ghqueue` passato come argomento, messo in un attributo o preso con `importlib`; una `INSERT INTO gh_queue` scritta a mano, in `ghqueue.py` o altrove. Il test del Task 9 sulle scritture della tabella è la seconda difesa: guardi il testo SQL, non i nomi.
- **`submit` solleva `ValueError` anche per i suoi argomenti**, da spento compreso: tipo sconosciuto, `issue` che non è `None` o un intero ≥ 0 (un booleano no), `work` che non è `None` o un intero > 0. Il caso «`work` inesistente con un payload rifiutato» resta (lo solleva `record_event`). Un hook che chiama `submit` non deve fallire per questo.
- **`submit` dentro una transazione aperta** è ora provato: riga ed evento seguono la transazione del chiamante (rollback li toglie tutti e due).
- **Secondo controllo in `ghdrain`:** sempre `check` senza `normalize`. `check` ora toglie tutti i caratteri di formato (`Cf`) prima di confrontare e rifiuta un testo più lungo del doppio del massimo in caratteri grezzi: una voce entrata in coda con il codice di prima di questo giro e più di 4000 caratteri grezzi verrebbe abbandonata con `type` (non può esistere su una macchina vera: C4a non è ancora uscito).
- **Per i produttori (C4b, C5):** prima di `submit` normalizzare gli a capo (`\r\n` → `\n`); non mettere in un corpo codice con `//parola`, `\\lettera`, percorsi `/tmp/…`, `~nome`: è rifiutato. Un link ammesso può avere dopo `.`, `,`, `!`, `)`, ma non `…` né `_`.

## Per il Task 10

Per la pagina d'uso, in parole semplici. Quando un testo non esce, tollgate lo scrive nel registro (evento `sync`, esito `skipped`, motivo `forbidden`) con il nome del campo e un codice, mai con il testo.

**Cosa il filtro ferma di proposito, anche quando è innocuo (falsi rifiuti voluti)**

- Il nome di questo computer e il tuo nome utente, scritti come parola, anche se sono parole comuni («dev», «box»), con qualunque maiuscola. Dentro una parola più lunga («developer») non contano. Nomi più corti di tre lettere non si cercano.
- La cartella personale, dovunque compaia nel testo.
- Ogni link che non è `https://github.com/…`: anche `www.…`, `//sito/…`, `http://…`, `https://www.github.com/…`, `HTTPS://…` in maiuscolo, `https://github.com` senza la barra finale. Un link di GitHub può avere subito dopo `.`, `,`, `!` o `)`; con `…`, con `_` attaccato o con `@` dentro è fermato.
- `//` attaccato a una lettera o a una cifra, anche se è un commento di codice (`//TODO`). Con lo spazio («// nota») passa.
- Le rotte e i percorsi che cominciano con una cartella di sistema, con qualunque maiuscola: `/home`, `/users/…`, `/tmp`, `/var`, `/etc`, `/usr`, `/opt`, `/mnt`, `/media/…`, `/srv`, `/private/…`, `/volumes`, `/run/…`, `/proc`, `/dev/null`, `/root`, `/nix`, `/snap`. `/api/v1/users` e `/login` passano.
- Una tilde seguita da una lettera o da `/` (`~circa`, `~/x`). `~5` passa.
- Una lettera seguita da `:/` o `:\` (`C:\`, `a:/b`), e due barre rovesce seguite da una lettera o una cifra (`\\server`, `\\n`). `\n` con una barra sola passa.
- Tutto ciò che ha la forma di un token di GitHub.
- I caratteri di controllo. Un a capo di Windows (`\r\n`) conta come tale: tollgate deve scrivere gli a capo semplici.
- Un titolo su più righe, un titolo oltre 256 caratteri, un testo oltre 2000, un elenco oltre 50 voci; e un testo con più del doppio del massimo contando anche i caratteri invisibili.

**Cosa il filtro NON ferma (limiti dichiarati)**

- Un percorso assoluto fuori dalla cartella personale e dalle cartelle di sistema (`/data/lavoro/x`).
- Un percorso attaccato a un segno che non separa le parole: `casa:/tmp/x`, `_/tmp/x_`, `~~/tmp/x~~`, `-/tmp/x`, `a→/tmp/x`, `/c/Users/altro/x`. La cartella personale, il nome utente e il nome del computer si riconoscono lo stesso, perché si cercano in tutto il testo.
- Un indirizzo senza `://`, senza `//` all'inizio e senza `www.`: `mailto:x`, `example.com/x`. E alcune scritture insolite di un link (tre barre, barra rovescia, barre scritte come entità HTML): da verificare se GitHub le rende come link (N2).
- La cartella personale si confronta come testo: se è un collegamento a un'altra cartella, il percorso vero non si riconosce (il nome utente dentro, sì).
- Se il sistema non sa dire la cartella personale o il nome utente, quella regola si spegne senza avvisare.
- I caratteri invisibili di formato non sono fermati: si ignorano nel confronto e restano nel testo che esce. Un carattere di questo tipo che invece si vede può nascondere un nome attaccato a un'altra parola (N4).
- Un nome utente con uno spazio dentro si riconosce solo se nel testo è scritto con lo stesso spazio (N5).
- Il contenuto di note di ricerca, veti, rilievi e decisioni non si riconosce come tale: resta fuori perché nessuna parte di tollgate lo mette in ciò che va su GitHub, e un test controlla che ogni parte che usa la coda sia in un elenco. Quel test ferma la distrazione, non un aggiramento voluto (N1).
- Una chiave non prevista con un nome semplice compare nel registro (le chiavi le scrive il codice, non l'utente).
- I valori dei campi di una bacheca (`value.text`, `value.option`) non hanno le menzioni spente: lo verifica C4b.
