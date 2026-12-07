# Task 8 (parte 1): revisione 39 della spec, progetto di C, piano principale — revisione

Revisore: Fable. Pacchetto: `review-t8-bb7592f..f9f5af9.diff` (un commit, `f9f5af9`, tre file di documenti, 78 righe aggiunte e 28 tolte). Sola lettura.

Come ho letto: le righe della spec sono lunghissime, quindi ho letto le sole parti cambiate con un confronto parola per parola (`git diff --word-diff`, in sola lettura) e ho confrontato ogni nome con il codice di `f9f5af9` (`boards.py` e `boardview.py` interi, `ghdrain.py` e `ghqueue.py` interi, `board_cli.py` intero, le parti delle bacheche di `ghops.py`, `runner.py`, `config.py`, `ghqueries.py`, `ghcli.py`, `outbound.py`).

## Aderenza

**Step 1, spec rev 39**

- ✅ Intestazione e riga 39 della sezione 20 (`:4`, `:2439`), con le decisioni 1-19 e O3, R, K2.
- ✅ 1.2 (`:122`) e 7.4 (`:882`): una difesa sola, i permessi; `project` e `repo`; «accesso pieno a tutti i repo»; il passato detto come passato. Il titolo in grassetto di 1.2 non cambia.
- ✅ 3.1 (`:266-267`, ruling D4): coincide con `board_cli.py`. `REQUIRED_SCOPES = ("project", "repo")`, `bastano project e repo`, `manca lo scope <s>` unito con « e », il messaggio d'uscita 1 di `retry` alla lettera, le tre righe nuove di `status`, `--json` senza righe nuove, `ultima scritta` senza le voci chiuse senza invio (`ghqueue.summary`).
- ✅ 3.2 (`:293`): coincide con `runner.py:374-388` e `:405-410`. `refresh` dopo `adapter.render`, per `not control`, per `denial and rule == "effects"`, per `executed`; `_board_repo_key`; `(Exception, _Timeout)` in `board-errors.log`; `urgent=progress.signals > 0`; `post_lookup` esce prima. `pre_question` non è in `CONTROL_EVENTS`, quindi «compreso il `PreToolUse` di `AskUserQuestion`» è vero.
- ✅ 11.2 (`:1355`, `:1357`), 11.3 (`:1387`), 11.4 (`:1512`, `:1543`): `project_board` in `config.DEFAULTS` (`config.py:99`), `test_project_board_key` esiste, `templates/tollgate.toml` non ha `[board]`; «come si spegne» coincide con le decisioni 12 e 19 e con il giro 1 del Task 7.
- ✅ 12.2 (`:1668-1688`): ogni nome chiesto dal brief c'è e coincide con il codice.
  - `peek` e `Peek(payload, state, updated_at, result)`; F4 (`CASE WHEN error_class = 'transient'`), F5 (`Op.clients`, `_BLOCK_CLIENT`), F6.
  - Tipi sconosciuti in `_due_rows` e fuori da `broken`.
  - I giri: `_Run.passes`, `DRAINED`, `STALLED`, `CLOSED`, `FAILED`, `HELD`, `REPLACED`; R una volta sola, solo dopo `DRAINED`.
  - `kick(conn, state, *, now, urgent=False)`; `Op(run, client, repeat, uses=None)`; `set_field(..., repo=None, last_error=None)`; `Target.last_error`.
  - `REJECTED_GRAPHQL_TYPES` con `VALIDATION`; il costo «circa 6 minuti» torna con `MAX_REJECTED = 3` e le attese di 60 e 300 s.
  - Tipo `stamp`; `repo_card` (`main`, `repo`, `phase`, `last`, `tick`; chiave `main`, `replace`; `("board", "agent")`).
  - `board_seen:` = `{"seq", "effect_wait"}`, `board_card_at:` = `{"at", "phase"}`, `board_refused:` = `{<chiave>: {"fp", "fields", "codes"}}` (forma della decisione del controller), `board_foreign:` in `ghqueue`.
  - `ForeignRepo` (`rejected`, senza stato), `FOREIGN_RESULT`, `set_foreign`, `foreign`, `reopen_foreign`.
  - La riparazione da sé con T5-M1 e T5-M4; `>=` di T5-I1; `effective_turn`, `shown_turn`, `WaitItem`, `wait_episode`, `boards.wait_items`.
- ✅ 16 (`:2233-2246`): i fatti coincidono con `docs/verifiche/2026-11-30-c4b-sonda.md` e con `fatti-verificati.md` (due giri, S8 non provato, S18 e S19, `AUTH_GRAPHQL_TYPES` provvisorio, i limiti GraphQL, i tre «non sono fatti»). I quattro URL sono tutti in `fatti-verificati.md`: nessuno inventato.
- ✅ 18.4 (`:2356`): `skipped` con `reason` `foreign`, senza `problems`, come `ghdrain.py:319`; «C4b-2 aggiungerà `differences`».

**Step 2, progetto di C**

- ✅ Solo aggiunte: 14 righe nuove più la riga 3 allungata. Nessuna frase «utente» toccata.
- ✅ Le cinque correzioni, ognuna con il motivo: D16c e D16e in 4.1 (`:89-90`); D16a, D16b, D16e in 4.2 (`:99-101`); D16d in 8 (`:178`). D13 in 4.4 (`:119`), con `board align` detto «della parte 2».

**Step 3, piano principale**

- ✅ Stato (`:8`), riga C4b (`:31`), sezione 3 (`:52`), note alle decisioni 3 e 8 (`:131`, `:136`, ruling D4), sezione 8 (`:191`, `:209-218`).
- ✅ «C4b-1 unita su» non compare: 0 occorrenze nel file intero a `f9f5af9`.
- ✅ Le firme della sezione 3 coincidono con il codice (`refresh`, `wait_items`, `card_values`, `submit_card`, `RefreshResult(works, submitted, off, signals)`, `snapshot.work_summary` e `answered_ids` pubblici).
- ✅ I minori rinviati coincidono con le voci «minor (deferred)» non portate altrove di `progress.md`.

**Step 4 e 5**

- ✅ `tests.test_docs` rilanciato da me su una copia `git archive f9f5af9` resa repo, in `/tmp/tollgate-rev-*` poi cancellata: `Ran 10 tests … OK`.
- ✅ `suite-task-8.log`: `Ran 4981 tests … OK` due volte, `exit 0`, nessun «unclosed» né `Warning`.
- ✅ Un commit con l'oggetto giusto e la riga `Co-Authored-By` di opus.

**Altri controlli**

- ✅ Parte 2: nessun nome presentato come fatto. `board align`, `mark_failed(..., rev=)`, `differences`, gli avvisi e l'assegnazione sono sempre «della parte 2». `wait_episode` e `submit_card` esistono già nel codice e sono detti «per la parte 2».
- ✅ Riservatezza, sulle righe aggiunte del diff: 0 occorrenze del nome utente della macchina, dell'host e del login di git; nessun id di nodo; nessun valore di token (le due righe che il conteggio delle forme trova citano solo i prefissi, testo di prima).
- ⚠️ Il nome del repo di prova non lo conosco e non l'ho cercato; dei link a `github.com` aggiunti c'è solo il segnaposto `<proprietario>/<repo>`.

## I tre dubbi dell'implementatore

1. **Il paragrafo in più nella sezione 3 (`:237`).** Va bene: è esatto (`outbound.py:26` e `ghops.py:37` importano `boardview`; `runner.py:380` importa `boards` dentro la funzione) e segue ciò che la rev 38 aveva fatto per i moduli di C4a. È elencato nell'intestazione e nella riga 39.
2. **La riga «Piccolo» di 3.1 detta superata (progetto `:98`).** Nel merito è giusta: coincide con la decisione 9 e con `boards._has_card`, e la nota fa prevalere la scelta «utente» di 4.2. È però una sesta correzione, fuori dalle cinque D16a-e approvate dal controller: vedi il minore 1.
3. **Dove ha seguito il codice e non la decisione.** Giusto, per la regola dei nomi: l'impronta con `fields` è la decisione del controller dal Task 6; `_heal` ripara dopo ogni `last_error` non nullo (T5-M1); `_slices` filtra su `Taglia` = grande.

## Punti di forza

- Non ho trovato una sola frase nuova che contraddica il codice del ramo, su una dozzina di file confrontati.
- I costi sono scritti accanto alle regole (D6, D13, la riparazione, i documenti mai visti da GitHub vero), e ciò che non è un fatto è detto «non sono fatti».
- Le sostituzioni fatte con uno script che si ferma se il testo non compare esattamente una volta: nessuna riga di tabella rotta.
- Nel progetto di C il passato resta leggibile: ogni frase superata resta com'è, con la nota datata sotto.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. **`docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md:98`.** La nota dice che la riga «Piccolo» della tabella di 3.1 «non vale». 3.1 è «mia scelta, approvata dall'utente come strada», e questa correzione non è tra le D16a-e. Inoltre la riga si può leggere anche in modo compatibile con il codice: «se esiste» vale per un lavoro piccolo che ha già la scheda, che infatti la tiene. Correzione: una riga `Ruling:` del controller (per esempio D16f) che la conferma, e una forma più morbida, tipo «vale solo per un lavoro che ha già la scheda: prevale la scelta dell'utente di 4.2».
2. **`docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1357`**, ultima frase di 11.2: «la sonda di C4b l'ha rifatta con una chiave piccola (16)». I fatti S1-S22 sono stati visti nel secondo giro, con `project` e `repo`; con la chiave piccola la sonda si è fermata a S6. Meglio: «prima con una chiave con il solo `project`, poi con `project` e `repo`».
3. **Spec `:2241`** (riga «Pagine ufficiali» della sezione 16). La frase sulle automazioni incorporate non ha accanto la sua pagina, che in `fatti-verificati.md` c'è (la pagina delle automazioni incorporate). Quella sulle notifiche viene da «pagine lette dal controller», senza indirizzo: basta dirlo.
4. **Spec `:2439`** (riga 39). D18 sta tra le «ruling che cambiano la spec», ma dice che `mark_failed` resta com'è e non cambia nessuna sezione. Va tolta, o spostata accanto ai minori del piano principale, dove c'è già.
5. **Spec `:1685`**: «Prima di tutto il controllo dell'account». `update_repo_card` controlla prima la forma del payload (`rejected` senza chiamata) e poi l'account; nessuna chiamata parte prima del controllo, quindi il senso regge. Rifinitura.
6. **Progetto `:119`**: «Le schede si calcolano alla fine degli hook» non dice che gli hook di controllo sono esclusi, salvo veto o esecuzione di un effetto. La spec 3.2 lo dice per esteso: basta un rimando.
7. **Fuori dal task, per la revisione finale del ramo.** La docstring di `boards.refused` (`bin/tollgate_core/boards.py`) dice ancora `{"fp", "codes"}`; la forma vera, che la spec scrive giusta, è `{"fp", "fields", "codes"}`.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** la revisione 39, le note del progetto e il piano principale coincidono con il codice del ramo in ogni nome, forma di `meta`, comando e messaggio che ho confrontato; `tests.test_docs` è verde sulla copia del commit. Restano sette minori di formulazione, di cui solo il primo chiede una decisione del controller.
