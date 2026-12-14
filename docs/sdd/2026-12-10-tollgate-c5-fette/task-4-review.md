# Task 4: revisione (commit `cbe2bd0`, dopo `cc657e2`)

Revisore: Fable. Letti: cautele, regole del revisore, brief con D3 e D4, report, log RED, pacchetto del diff, vincoli
globali, decisioni (8, 9, 20), scritture, fatti verificati, interfacce, review focus. Nessun test rilanciato: nessun
dubbio è rimasto senza risposta dopo la lettura del codice.

## Aderenza

- ✅ **`outbound.KINDS["parent_close"]`** (`bin/tollgate_analysis/outbound.py:98-100`): tre campi `int`, tutti
  obbligatori, chiave `("issue", "child")`, `keep`, canale `github`. `test_parent_close_kind` fissa chiave, `keep`,
  `required`, il rifiuto di un testo per ognuno dei tre campi e che `n` non entra nella chiave.
- ✅ **`ghqueries.REST["issue_close"]`** (`ghqueries.py:227-228`): `PATCH` su `…/issues/{number}`, client `agent` dalla
  regola generale di `CLIENT` (controllata nel file). Tolta la sola riga di `PROBE_REST` (`spikes/c4/queries.py`);
  `PROBE_CLIENT` si costruisce da `PROBE_REST`, quindi non resta una voce orfana, e il controllo dei nomi in comune
  non scatta. Sonda, guardia e `tests/test_c4_probe.py` non toccati.
- ✅ **`ghops.close_parent`** (`ghops.py:921-955`): firma e risultato dell'interfaccia; ordine dei controlli quello
  del brief (madre chiusa, `not_child`, `child` aperta, conteggio); la madre letta con `issue_get` senza cache; tutte
  le pagine con `_rest_pages`; marcatore per prefisso (`_ISSUE_MARK`, `ghops.py:145`) e autore il login dell'agente.
- ✅ **`transient` con stato mai nullo** (`ghops.py:950`): lo stato è quello della pagina che elenca la `child`.
  Rischio controllato: una risposta riuscita con stato nullo. Controllo: `ghcli.classify` dà `None` solo con
  `status is not None and status < 400`, e `_rest` solleva per ogni altra classe; quindi `answer.status` è sempre un
  numero. Lo svuotatore (`ghdrain.py:364`) non lo legge come rete assente.
- ✅ **`OPS["parent_close"] = Op(_run_parent_close, "agent", "read_first")`** (`ghops.py:1080`), con `TABLE` e
  `_all_payloads` aggiornati: `issue_close` passa da `test_ops_use_declared_client` e `test_ops_use_only_ghqueries`.
- ✅ **D4**: `_own_repo` dopo `_args` in `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_parent_close`
  (`ghops.py:1027-1045`); `_run_field_value` invariato; in `set_field` la condizione è «bacheca del repo oppure
  principale con `target == "issue"`» (`ghops.py:560`), dopo `_check_value`. `test_slice_ops_refuse_foreign_repo`
  prova le quattro operazioni e `field_value` sulle due bacheche (`ForeignRepo`, stato nullo, solo `Viewer`) e che un
  Project qualunque passi fino a `SetField`.
- ✅ **D3** (`ghcli.py:403`): `errors` solo con `argv[-1] == "graphql"`. Rischio controllato: un chiamante che mette
  `graphql` non in fondo perderebbe gli errori a HTTP 200. Controllo: `ghcli.graphql` lo passa per ultimo e
  `_call_with_input` infila `--input` prima dell'ultimo argomento; in `bin/` nessun altro chiamante di `call`; la
  sonda (`spikes/c4/probe.py:321`) lo mette in fondo. L'unico lettore di `Reply.errors` in `bin/` è `ghops.py:413`,
  su GraphQL. Il test copre GET 200, PATCH 201, `call` diretto e GraphQL che resta `transient`.
- ✅ **Docstring e commenti**: `align` (docstring e commento) dicono che il payload porta sempre l'id della macchina
  e che una `Macchina` vuota non è una differenza. Controllato su `boards.request_align`: `payload["machine"]` è
  sempre scritto. `_repo_card` dice «una volta per giro di cache del client»; controllato che `set_assignee` toglie
  la voce dopo una scrittura.
- ✅ **`HOLD_WHILE_PENDING`** invariato, commento aggiornato (`ghqueue.py:59-62`); `_hold_problems()` al livello del
  modulo, il tipo di prova aggiunto con `hold` (che registra `addCleanup`) fa scattare la guardia.
- ✅ **Canarini**: `CLEAN["parent_close"]` con la madre 4 chiusa, voce `done` con `already` verificato da
  `ghqueue.result`; `close_parent` in `GHOPS_WRITES`.
- ✅ **Evidenze**: `task-4-red.log` ha `Ran 212`, `FAILED (failures=6, errors=15)`, con le cause attese
  (`KeyError: 'parent_close'`, `ForeignRepo not raised`, `errors` REST). `suite-task-4.log`: 5181 test verdi con
  3.11 e 3.13, `exit 0`, nessun «unclosed» né avviso.
- ✅ **Strati e scritture**: `ghops` senza DB, `ghqueries` senza import; il risultato porta solo codici e numeri;
  nessun titolo né testo di GitHub esce; nessun dato della lista «non va mai» nei file.
- ⚠️ **Forma delle righe di `sub_issues_list` su GitHub vero.** `close_parent` legge `body`, `user.login` e `state`
  dalle righe della lista; il prodotto finora leggeva solo `id`. La pagina ufficiale dice che sono issue complete, ma
  le sonde non l'hanno visto. Se un campo mancasse, `found` resterebbe 0 e la madre non si chiuderebbe mai (errore dal
  lato sicuro). Lo prova C6, come già previsto per la chiusura della madre.
- ⚠️ **Regola della guardia per `issue_close`**: accetta solo `state`, `close_parent` manda anche `state_reason`.
  Già scritto in `interfacce.md` come lavoro di C6; qui non si tocca, giusto così.

## I quattro dubbi dell'implementatore

1. **`found >= max(n, 1)` e `already` a zero**: accettati. Il primo è più stretto del piano e va dal lato sicuro
   (con `n` = 0 e nessuna fetta di tollgate la madre non si chiude); il produttore manda sempre `n` ≥ 2. Il secondo
   rispetta la decisione 8 («se N è già chiusa, niente») e risparmia una lettura; i canarini lo fissano. Manca solo
   un test per `n` = 0 (Minor 1).
2. **Commento di `align` in `outbound.py`**: accettato. Il file è fra quelli del task, il fatto è lo stesso del
   docstring di `ghops.align` e la frase nuova è vera (controllata su `request_align`).
3. **Riga corta nel docstring**: Minor 3, non blocca.
4. **Login dell'autore confrontato in modo esatto**: corretto così, non è in conflitto con D16. `_own_repo` e
   `recognize` confrontano senza maiuscole perché un lato è il proprietario preso dall'indirizzo del repo, scritto
   dall'utente. Qui i due lati (`viewer.login` e `user.login` della riga) vengono entrambi da GitHub, nella forma
   canonica, come in `create_issue` e `comment`. Se mai differissero, l'effetto sarebbe una madre non chiusa, mai una
   chiusa troppo presto.

## Punti di forza

- La chiusura pende sempre dal lato sicuro: una fetta tolta e ancora aperta trattiene la madre (`still_open` conta
  tutte le fette di tollgate, anche oltre `n`), una riga senza `state` vale aperta, un marcatore scritto da altri non
  conta.
- `test_close_parent_ignores_foreign_and_unmarked` prova i due versi: le estranee non contano per arrivare a `n` e,
  se aperte, non trattengono la madre.
- `test_close_parent_closes_when_all_closed` controlla il corpo del `PATCH`, il percorso, il client e che la
  ripetizione non scriva una seconda volta.
- I due test in più (`reads_the_mother_every_time`, `reads_all_pages`) coprono proprio i due punti dello Step 3 che il
  brief lasciava senza test.
- Il report è onesto sugli scostamenti e sulle scelte proprie.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor
1. `bin/tollgate_core/ghops.py:951` — la difesa `max(n, 1)` è un comportamento in più rispetto al piano e non ha un
   test. Aggiungere a `test_close_parent_waits_for_all_n` un caso con `n` = 0 e una sola sotto-issue chiusa senza
   marcatore (`incomplete`, nessun `PATCH`).
2. `tests/test_ghops.py:754-768` — `parent_close` non è fra i casi di `test_malformed_payloads_are_rejected`: per il
   tipo nuovo l'ordine di D4 (`_args` prima di `_own_repo`, nessuna chiamata) non è fissato da un test, mentre per
   `issue`, `sub_issue` e `blocked_by` sì. Basta un caso `("parent_close", {"issue": 7, "child": 8})`.
3. `bin/tollgate_core/ghops.py:13-15` e `:334-335` — due docstring con una riga spezzata a metà dopo la modifica
   (modulo e `_repo_card`). Solo impaginazione.
4. `tests/test_outbound_canaries.py:622` — `sent =[json.loads(…` ha perso lo spazio dopo `=`: una riga toccata senza
   motivo.
5. `tests/test_ghops.py:1405-1407` — tre righe vuote prima di `class ParentCloseTest` invece di due.

I cinque si sistemano con un commit qualunque di un task successivo; nessuno chiede un giro a sé.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutti i requisiti del brief e le decisioni D3 e D4 sono implementati e provati, la chiusura della madre
sbaglia solo dal lato sicuro e le evidenze RED e della suite corrispondono al report. Restano cinque rilievi minori
di copertura e di forma.
