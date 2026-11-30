# Task 8: revisione (filtro di ciò che esce, `submit`, `repo_slug`, `broken`)

Revisore: Fable. Pacchetto `review-293e133..4601a71.diff` (commit 4601a71), letto una volta per intero.
Sonde: su una copia `git archive 4601a71` in una cartella temporanea mia (repo a sé, `HOME` e `TOLLGATE_STATE` temporanei, `python3 -B`), cancellata alla fine. `Forbidden` con valori finti (`/home/finto-u`, `scatola-finta`, `finto-u`). Nessun test nel worktree vivo, nessuna suite, nessuna rete.

Controlli fuori dal diff, ognuno per un rischio preciso:
- `prbody.defuse` (`bin/tollgate_analysis/prbody.py:23-27`): rischio che `defuse` inserisca qualcosa che spezza un valore delicato prima di `check`. Aggiunge solo lo spazio invisibile, che `check` toglie: nessun problema.
- `events.record_event` e `db.tx` (`events.py:28-46`, `db.py:233-246`): rischio di una riga e di un evento incoerenti. `submit` scrive o un evento o una riga, mai tutti e due; ognuno nella sua transazione, e si unisce a una aperta (provato: dopo `ROLLBACK` esterno la riga non c'è).
- `ghcli.py:412-413` (`json.dump` con `ensure_ascii` predefinito): rischio che un surrogato isolato, che il filtro lascia passare, rompa la scrittura del file `--input`. Non la rompe.
- Alias dei moduli in `bin/`: rischio che il test sull'AST non veda un chiamante. L'alias è una convenzione del codebase (vedi Important 1).

## Aderenza

- ✅ Firme e costanti del brief: `NAME_MIN = 3`, `SYSTEM_ROOTS` (le 18 radici), `Forbidden`, `Problem`, `normalize`, `check`, `repo_slug`, `forbidden_now`, `submit`, `SubmitResult`, `broken` (`outbound.py:45-48, 88-102, 223-281`; `ghqueue.py:59-66, 114-165`).
- ✅ Decisione 19, tipi: `int` ≥ 0 senza `bool` né testo numerico, `title` una riga ≤ 256, `titles` ≤ 50, `text` ≤ 2000, `date` ISO e vera, `enum`, `value` con una sola chiave tra le quattro; lunghezze senza gli spazi invisibili (`outbound.py:110-152`). Provato: `"13"`, `True`, `1.5`, `NaN`, dizionario con chiave delicata, lista con un dizionario dentro → `type`.
- ✅ Decisione 19, regole sulle stringhe: `url`, `abs_path`, `home`, `host`, `user`, `token`, `control` (`outbound.py:164-188`). Provato con valori finti: maiuscole, home con e senza barra, home dentro una parola più lunga, `file:/home/…`, utente tra parentesi, in un indirizzo, in un percorso relativo, `utente@host`, FQDN, spazi non ASCII come separatori (NBSP, spazio ideografico), URL con credenziali, con porta, `github.com.evil…`, `github.com@evil…`, schema in maiuscolo, link Markdown e immagine con schema, tabella, blocco di codice: tutti rifiutati.
- ✅ Valori annidati: l'unico tipo che ammette un dizionario è `value`, con una sola chiave tra quattro; ogni altra struttura è `type`. Una chiave delicata di un dizionario non può quindi passare. Chiave `host` a ogni profondità (`outbound.py:202-207, 259-262`).
- ✅ Controller, D-1 di Task 6: `title` non testo, `issue`/`parent`/`child`/`blocking` non interi ≥ 0, `options` non lista di testi → `type`, un test per ognuno (`tests/test_outbound.py:84-92, 105-122`).
- ✅ D23: `off` → `skipped` del remoto → filtro (`ghqueue.py:137-148`); `test_submit_off` prova che spento vince sul remoto locale e sul filtro, senza eventi (`tests/test_outbound_canaries.py:227-254`).
- ✅ D17 (`ghqueue.py:121-124`, `test_forbidden_now_without_user`).
- ✅ Decisione 18: evento `sync` con `problems` di soli `{"field", "code"}`, a ogni chiamata rifiutata (provato: due rifiuti uguali, due eventi), `work` e `session` passati (provato con `session="sess-1"`).
- ✅ Decisione 20: `repo_slug` e `skipped` senza evento né riga (`test_local_remote_skipped`, che prova anche il percorso del worktree con il canarino).
- ✅ Decisione 6: `off` per ogni tipo senza token, con token non sicuro, con `enabled = false`, senza la variabile.
- ✅ `normalize` una volta sola; il payload in coda è quello normalizzato; la chiave è `item_key` sul normalizzato (`ghqueue.py:141, 149-150`; `test_submit_normalizes_once`).
- ✅ `broken`: solo `SELECT`, `(id, rev)` delle `pending` illeggibili, vuoto compreso; provato anche su `ReadDb` (`ghqueue.py:154-165`, `tests/test_ghqueue.py:398-410`).
- ✅ `KINDS` non copiato (`ghqueue.py:134`).
- ✅ Strati: `outbound` importa solo `.prbody`; `ghqueue` aggiunge `boardtoken`, `events`, `outbound`. `tests.test_analysis_isolation` e `tests.test_layers` verdi sulla copia (30 test con i due file del task).
- ✅ Repo pubblico: nei cinque file 0 occorrenze del nome utente e dell'host veri e 0 forme di token (contate con `/usr/bin/grep -caiF`, senza stampare valori). I canarini sono finti, i token costruiti a pezzi, i messaggi delle asserzioni sono testi fissi.
- ✅ Fixture dei canarini con le funzioni vere (`phases.create_work`, `lookups.set_note`, `lookups.record`, `events.record_event`, `reviews.add_report`, `ruling_cmd.add`) e `forbidden_now()` di produzione con le tre funzioni sostituite; `test_fixture_holds_every_canary` è un buon controllo positivo.
- ❌ «Il test dei canarini deve poter FALLIRE quando C4b o C5 aggiungono un produttore»: fallisce solo per alcune forme di chiamata (Important 1).
- ❌ «Un link di terzi che arriva alla coda»: `[x](//host/x)` e `<a href=//host/x>` passano (Important 2).
- ⚠️ Il canarino del «comando negato» (CANARINO-5) sta nella stessa stringa del motivo del veto (`tests/test_outbound_canaries.py:108-110`), non in un campo suo. Se il veto vero non ha un campo per il comando va bene così; non l'ho verificato su `runner.py`.
- ⚠️ `value.text` e `value.option` non passano da `defuse` (`outbound.py:232-235`): è la lettera della decisione 19 (`title`, `titles`, `text`). Se un campo di testo di un Project rendesse le menzioni, `@nome` uscirebbe vivo. Non verificabile senza GitHub: lo veda C4b.
- ⚠️ Suite completa non rilanciata (regola del ruolo): vale l'evidenza del report (4796 test verdi su 3.11 e 3.13).

### Scostamenti dichiarati

| N. | Cosa | Giudizio |
|---|---|---|
| 1 | `canary_state(test)` riceve il `TestCase` | Accettabile |
| 2 | Separatori in più `{}|*` | Accettabile, da scrivere nella decisione 19 (Task 11). Nessun falso rifiuto trovato |
| 3 | `www.` come `url` | Accettabile, da dichiarare: GitHub ne fa un link |
| 4 | Nome corto della macchina | Accettabile |
| 5 | `Path.home()` che solleva → home vuota | Accettabile, stessa logica di D17; da dichiarare (la regola `home` si spegne in silenzio) |
| 6 | `check` toglie gli spazi invisibili da ogni stringa | Giusto, e necessario: senza, `defuse` spezzerebbe una home o un utente con `@`. Ha un effetto collaterale (Minor 3) |
| 7 | Tipo sconosciuto → `ValueError` prima di `off` | Accettabile, da scrivere in `interfacce.md`: `submit` solleva anche da spento |
| 8 | Campo `?` per un nome non dichiarato delicato | Accettabile. Resta un caso (Minor 8) |
| 9 | Test di `broken` in `tests/test_ghqueue.py` | Accettabile |

## Punti di forza

- La difesa vera è la severità dei tipi: nessuna struttura libera entra, quindi le regole sulle stringhe lavorano su un insieme chiuso di posti.
- `home` e `token` si cercano in tutto il testo, non per parola: reggono a virgolette, parentesi, Markdown, HTML, `file:/…`.
- `url` cerca lo schema dentro la parola (`search`) e ammette github.com solo con `fullmatch`: credenziali, porta, suffisso e `@` non passano.
- `Problem` non ha un campo per il valore: l'evento non può portarlo per costruzione.
- Il test sull'AST prova il suo rivelatore su forme positive e una negativa prima di usarlo.
- La tabella «regola → test» del report corrisponde al diff.

## Rilievi

### Critical

Nessuno. Home, nome utente, host e token non sono usciti in nessuna sonda non deliberata.

### Important

**1. Il test sull'AST non vede un produttore che usa un alias del modulo, `_enqueue`, o un involucro dentro `ghqueue.py`** (`tests/test_outbound_canaries.py:128-143, 201-217`).
Provato sul rivelatore `submit_callers`:

| Forma | Vista |
|---|---|
| `from tollgate_core import ghqueue as queue` poi `queue.submit(…)` | no |
| `from . import ghqueue as gq` poi `gq.submit(…)` | no |
| `import tollgate_core.ghqueue as gq` poi `gq.submit(…)` | no |
| `q = ghqueue` poi `q.submit(…)` | no |
| `from .ghqueue import _enqueue` oppure `ghqueue._enqueue(…)` | no |
| una funzione nuova in `ghqueue.py` che chiama `submit`, usata da fuori (`ghqueue.submit_board(…)`) | no (il file è escluso, e si guarda solo il nome `submit`) |

Perché conta: l'alias è una convenzione di questo codebase (`profiles as prof`, `brief as briefs`, `run as gate_run`, `plan as planmod`). Il testo di note, veti, rilievi e ruling resta fuori da GitHub solo perché nessun produttore lo mette in un payload, e questo test è l'unica guardia: così com'è, C4b o C5 possono aggiungere un produttore senza che il test fallisca. `_enqueue` chiamato da fuori salta anche il filtro.
Come correggere: nel rivelatore raccogliere i nomi locali legati al modulo (`Import` e `ImportFrom` con `asname`, più un'assegnazione semplice `x = ghqueue`) e segnalare `.submit` e `._enqueue` su quei nomi; segnalare `from …ghqueue import _enqueue`; in alternativa più semplice, segnalare ogni modulo di `bin/` che importa `ghqueue` e non è in un elenco esplicito di «lettori» (oggi nessuno lo importa). Per `ghqueue.py`: un'asserzione che `_enqueue` sia chiamata solo dentro `submit` e che `submit` non sia chiamata da nessun'altra funzione del file. Aggiungere le forme della tabella ai casi di prova del rivelatore.

**2. Un link di terzi senza schema passa: `//host/x`** (`outbound.py:76, 176-180`).
Provato: `[x](//evil.example/x)`, `<a href=//evil.example/x>x</a>` e `//evil.example/x` → nessun problema. In un link Markdown o in un `href` un indirizzo che comincia con `//` prende lo schema della pagina, quindi su GitHub è un link cliccabile verso un altro sito. La stessa via copre lo schema scritto come entità (`https&#58;//…`: il `;` spezza la parola e resta `//…`). Il report lo mette tra i limiti dichiarati, ma la decisione 19 dichiara solo i limiti dei percorsi, e il link di terzi è uno dei casi nominati dal «Review Focus» 2. Che GitHub renda davvero il link non l'ho potuto provare (niente rete): la correzione costa poco in ogni caso.
Come correggere: una parola che comincia con `//` seguito da una lettera o una cifra è `url` (stessa logica dello scostamento 3 per `www.`). «// commento» con lo spazio continua a passare. Un caso in `test_forbidden_strings` per ognuna delle tre forme e uno in `test_links_and_routes_pass` per «// nota».

### Minor

1. **Virgolette tipografiche e segni di Markdown non separano le parole** (`outbound.py:75`). Passano `«/tmp/x»`, `“/tmp/x”`, `‘~/x’`, `_/tmp/x_`, `~~/tmp/x~~`, `-/tmp/x`, `a→/tmp/x`. Questo progetto scrive in italiano con «» (anche il veto della fixture). Esce solo un percorso fuori dalla home (la home, l'utente e l'host si rifiutano comunque), come nel limite già accettato `casa:/tmp/x`. All'opposto, un link ammesso si rifiuta per sbaglio: `«https://github.com/o/r/issues/3»` e `…/issues/3!` → `url`. Aggiungere `«»“”‘’` ai separatori chiude tutti e due i casi. Altre forme che passano, da dichiarare: `/users/x` e `/TMP/x` (le radici distinguono le maiuscole), `\\server\share`, `/c/Users/altro/x`.
2. **Solo lo spazio invisibile di `defuse` si toglie prima del confronto** (`outbound.py:105-107`). Un altro carattere di formato spezza le regole: un BOM o un word joiner davanti a `/tmp/x` → nessun `abs_path`; uno ZWNJ dentro il nome utente o dentro una forma di token → nessun `user`, nessun `token`. Serve intenzione, tranne il BOM di un testo letto da file. Togliere per il confronto tutti i caratteri di categoria `Cf` (non rifiutarli: lo ZWJ serve alle emoji).
3. **Gli spazi invisibili non contano nella lunghezza, senza tetto** (`outbound.py:111, 129, 145`). Provato: un `text` di 2000 caratteri più 100.000 spazi invisibili passa. `defuse` ne aggiunge al più uno per carattere: basta rifiutare anche quando la lunghezza grezza supera il doppio del massimo.
4. **`submit` non controlla i suoi argomenti `issue` e `work`** (`ghqueue.py:128-151`). Provato: `issue=True` entra con la chiave `…|True|…` e la colonna `1`; `-1`, `1.5` e `"12"` entrano. Un `work` inesistente entra in coda con un payload pulito e solleva `ValueError` con uno rifiutato (da `record_event`). Sono errori del produttore: meglio un `ValueError` subito, come per il tipo sconosciuto.
5. **Un nome utente che contiene un separatore non si riconosce** (`outbound.py:174-187`). Provato con un nome con l'apostrofo: nessun `user` (il testo si ricompone dalle parole con uno spazio). Un nome con uno spazio invece si riconosce. Cercare i nomi nel testo intero, togliendo solo proprietario e repo dei link ammessi.
6. **L'esenzione di proprietario e repo è più larga dei nomi di GitHub** (`outbound.py:79`). Provato: `https://github.com/finto-u.scatola-finta:22` e `https://github.com/#finto-u` passano con utente e host in chiaro. Restringere a `[A-Za-z0-9-]{1,39}` per il proprietario e `[A-Za-z0-9._-]+` per il repo.
7. **Copertura dei test.** `session` diverso da `None` non è mai asserito sull'evento (`test_structural_canaries_refused` passa sempre `None`); `submit` dentro una transazione aperta non è provato; `STRING_TYPES` prova `value` solo con `text`, non con `option` (`tests/test_outbound_canaries.py:52-53`); nessun caso per un `text` con `\r\n`.
8. **Un nome non dichiarato a forma di identificatore finisce nell'evento** (`outbound.py:210-214`). Provato: la chiave `canarino_3` compare in `problems`. Le chiavi le scrive il codice del produttore, quindi il rischio è basso; se un produttore costruisse le chiavi da un testo, uscirebbe. Il brief chiede `Problem("x", "field")`: lasciare, ma scriverlo in `interfacce.md` («le chiavi di un payload sono costanti del codice»).
9. **Documenti da riallineare (Task 11):** gli scostamenti 2, 3, 4, 5, 7 nella decisione 19 e in `interfacce.md`; i falsi rifiuti voluti dalla regola, da nominare nella pagina d'uso: `~circa` (tilde più lettera), le rotte `/home`, `/media/…`, `/private/…`, `/dev/null`, e un `text` con `\r\n` (`control`: il produttore normalizzi gli a capo).

## Per il Task 9

- `check(kind, payload, forbidden_now())` sul payload letto dalla coda, **senza** `normalize`: il payload in coda è già normalizzato e `check` dà lo stesso esito prima e dopo (toglie gli spazi invisibili da sé). Una seconda `normalize` cambierebbe il payload e la chiave.
- `check` e `normalize` sollevano `ValueError` per un tipo sconosciuto (una voce di un tipo tolto da `KINDS`): lo svuotatore lo catturi e abbandoni la voce, non muoia.
- `check` vuole un dizionario: per il resto dà `Problem("payload", "type")`. Le voci con il JSON illeggibile non arrivano a `check`: le dà `broken(conn)` come `(id, rev)`, e si abbandonano con `abandon(conn, id, now=…, rev=rev)`, registrando il `sync` solo con `True`. `'{}'` non è «guasto»: lo ferma `check` con `missing`.
- La forma dell'evento da riusare per l'abbandono del secondo controllo: `{"item", "kind", "outcome", "attempts", "error_class", "reason": "forbidden", "problems": [{"field", "code"}]}`, tutte le chiavi presenti; in `submit` `item` è `None`, nello svuotatore è l'`id` della voce.
- `forbidden_now()` legge la macchina a ogni chiamata e non solleva per utente o home mancanti (valore vuoto, regola spenta); `socket.gethostname()` non è protetto.
- `submit` non chiama `kick` e non apre transazioni lunghe: una scrittura sola (una riga o un evento), che si unisce a una transazione aperta del chiamante.
- `submit` può sollevare `ValueError` (tipo sconosciuto, anche da spento; `work` inesistente su un payload rifiutato): un hook che lo chiama non deve fallire per questo.
- `test_only_submit_and_drain_write` del Task 9 dovrebbe coprire anche `_enqueue` chiamata da fuori e gli alias del modulo (Important 1), se non lo fa già il Task 8 corretto.
- `kept` non dice lo stato della voce (anche abbandonata): vale quanto scritto in `task-7-rereview-1.md`.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il filtro regge bene su home, utente, host, token e link con schema, e `submit` rispetta D23 e le decisioni 6, 18 e 20; ma la guardia sui produttori non vede le forme di chiamata più comuni in questo codebase (alias del modulo, `_enqueue`), e un link di terzi che comincia con `//` passa. Due correzioni piccole, con i loro test.
