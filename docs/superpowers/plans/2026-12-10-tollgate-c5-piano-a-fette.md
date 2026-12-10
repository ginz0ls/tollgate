# tollgate C5: il piano a fette

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dopo `approve spec <n>` con più fette, tollgate crea da sé le sotto-issue 1..n sotto l'issue madre e scrive le dipendenze tra loro (progetto 5). Lo fa attraverso la coda di C4a. Tiene aperta la madre fino all'ultima fetta e poi la chiude. Per un lavoro grande scrive la PR della fetta 1 con `Closes #<sotto-issue 1>`, e il gate la accetta. `start --spec` rifiuta una fetta con una dipendenza non unita e dice quale. La fotografia mostra a quali fette dipende ogni lavoro.

**Architecture:** Un **produttore** nuovo, `tollgate_core/slicing.py`, è l'unico modulo che mette in coda le scritture delle fette: le issue, i collegamenti madre-figlia, le dipendenze, la chiusura della madre. Ad `approve spec` scrive in `meta` il piano a fette del lavoro e mette in coda le n issue. Le altre scritture le aggiunge `slicing.advance` quando i numeri creati sono noti: alla fine degli hook (dentro `boards.refresh`), in `board sync` e in `open-pr`. Sempre `advance`, dallo stato locale, mette in coda la chiusura della madre dopo il merge di una fetta; l'operazione nuova `parent_close` la fa solo se tutte le n fette sono chiuse. Le schede delle fette sulla bacheca di progetto le mette `boards`. La forma delle dipendenze, `k. Titolo (dopo a, b)`, la leggono le funzioni pure di `tollgate_analysis/specdoc.py`. Il gate accetta `Closes #S` su un ramo `tg/N` solo quando il blocco JSON dichiara la fetta e GitHub dice che S è figlia di N. `start --spec` e `adopt` riconoscono la fetta da GitHub (`tollgate_flow/slicegh.py`), così funzionano da qualunque computer. Nessuna migrazione: la memoria sta in `meta`.

**Tech Stack:** Python ≥ 3.11, solo libreria standard; `unittest` con `tests/run` (python3.11 e python3); `tests/fakegh.py` come `gh`. Nessuna chiamata a GitHub vero: le prove dal vivo le fa l'utente con C6.

**Spec:** il progetto di C `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`, sezione 5 (l'autorità), poi 3.1, 4.2, 7, 8, 10, 12, 13 e 14; il piano principale di C `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` (regole, riga C5 della sezione 2, sezione 3, sezione 8 per C5); la spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, revisione 40 (sezioni 5, 6.1, 9.2, 12.2, 18.1); i piani di C4a e C4b; i rapporti delle sonde `docs/verifiche/2026-11-25-c4-sonda.md` e `docs/verifiche/2026-11-30-c4b-sonda.md`. La revisione 41 della spec la scrive il Task 12, salvo che C3 si unisca prima (regola 3 del piano principale).

**Stato:** in revisione, giro 3 (tabella «Revisione del piano» in fondo).

## Una sola fetta di lavoro

C5 si esegue in una sola sessione, con un ramo e un merge: 12 task, come C4a. La dimensione non chiede di dividere. Nessuna scelta dell'utente lo cambia.

| | |
|---|---|
| Task | 1-12 |
| Ramo e worktree | `c5-fette`, `.claude/worktrees/c5` |
| Richiede | `main` con C4b-2 (`7e8d416`) e questo piano |
| Registro | `docs/sdd/2026-12-10-tollgate-c5-fette/` |
| Riga della memoria a fine lavoro | comincia con `- C5 eseguito` |
| Test di partenza | 5144 (suite di `main` dopo C4b-2; si ricontrolla con la prima corsa) |
| Oggetto del merge (`git merge --no-ff`) | `tollgate C5: il piano a fette (sotto-issue, dipendenze, madre chiusa da tollgate)` |
| Versione | `0.3.0` (il gate cambia: ogni repo si aggiorna con `/tollgate:init --update`) |

## Fatti verificati (10 dicembre 2026: codice di `main` a `e59b310`; pagine ufficiali lette il 10/12/2026)

| Fatto | Fonte | Conseguenza qui |
|---|---|---|
| La sezione delle fette si chiama `Fette previste`; una voce è `^\d+\.\s+(\S.*?)\s*$`; il numero della voce non si controlla | `bin/tollgate_analysis/specdoc.py:8`, `:11`, `:30-40` | Task 1: il numero diventa obbligatorio (1..n in ordine) solo per chi usa le dipendenze o per `approve spec` |
| `approve spec` confronta `specdoc.slices` con il numero dato, scrive `spec-approval.md`, aggiorna `slices` e la taglia in una transazione, poi `set_phase(plan)` fuori; con più fette propone le issue 2..n come testo (`_issue_proposal`) | `bin/tollgate_flow/l2acts.py:136-149`, `:152-190` | Task 6: dopo `set_phase` chiama il produttore; il testo resta quando la coda è spenta |
| `plan` registra il piano (`scope.register_plan`, che apre la sua transazione e poi `set_phase`) e poi decide la taglia (`sizes.decide`) senza una transazione comune; il rimedio è già in `l2acts.approve_plan` e in `adopt._register_plan` | `bin/tollgate_hooks/apply.py:47-57`, `bin/tollgate_core/scope.py:43-64`, `bin/tollgate_flow/l2acts.py:243-265`, `bin/tollgate_flow/adopt.py:458-465`; piano principale sezione 8 (riga 160) | Task 2 |
| Il runner dell'hook cattura solo `TransitionError`, `TaskTransitionError`, `ActError`, `ValueError` attorno ad `apply` | `bin/tollgate_hooks/runner.py:380-387` | Task 2: il test simula un `sqlite3.OperationalError` tra le due chiamate |
| `claim_board` prende solo `sqlite3.Error`, `db.DbError`, `ValueError`, `OSError` | `bin/tollgate_flow/start.py:73-80`; `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/minori.md:45` | Task 2 |
| `board_cli.CONFIRM = ("sì",)`; `cli._restore` accetta già `s`, `si`, `sì`, `y`, `yes` | `bin/tollgate_core/board_cli.py:36`, `:150`, `:220`, `:310`; `bin/tollgate_core/cli.py:287-293` | Task 2: `si` senza accento (lezione di C4b) |
| I tipi `issue` (`title`, `body`, `slot`; chiave `slot`), `sub_issue` (`parent`, `child`), `blocked_by` (`issue`, `blocking`) esistono, tutti `keep` | `bin/tollgate_analysis/outbound.py:77-79` | Task 4 aggiunge solo `parent_close` |
| `ghops.OPS`: `issue` = `check_first`, `sub_issue` e `blocked_by` = `read_first`; `create_issue` cerca il marcatore tra le ultime 100 e poi crea; le tre non chiamano `_own_repo`, `_run_assignee` sì | `bin/tollgate_core/ghops.py:867-907`, `:968-986`, `:1010-1023` | Task 4: `_own_repo` anche in queste tre e in `field_value` |
| `ghqueue.result(conn, key)` dà `{"number", "id", "node_id"}` solo per una voce `done`; non ha chiamanti | `bin/tollgate_core/ghqueue.py:462-465` | Task 5 è il primo chiamante |
| `HOLD_WHILE_PENDING = {"align": ("field_value",)}`; la condizione `waiting[group][k] > (k == row["kind"])` | `bin/tollgate_core/ghqueue.py:61`, `:270` | Task 4: test di guardia; C5 non aggiunge voci (decisione 9) |
| `AFTER_DONE` riapre solo chiavi esistenti `done` | `bin/tollgate_core/ghdrain.py:85` | non basta per le fette (le chiavi non esistono ancora): decisione 6 |
| `ghcli.call` prende `data.get("errors")` da qualunque corpo, anche REST | `bin/tollgate_core/ghcli.py:402`; piano principale sezione 8 (riga 203) | Task 4: solo GraphQL |
| I percorsi REST stanno in `ghqueries.REST`; manca un `PATCH` dell'issue | `bin/tollgate_core/ghqueries.py:215-228` | Task 4 aggiunge `issue_update` |
| `boards.refresh` esce subito se le bacheche sono spente e poi se non c'è un evento nuovo | `bin/tollgate_core/boards.py:853-860` | Task 6: `advance` tra le due uscite |
| `prbody._render` scrive sempre `Closes #<issue>`; `prblock.FIELDS` ha 29 campi, `DEFAULTS` per i campi nuovi; `openpr._open` chiama `facts`, `prblock.build`, `prbody.render(issue=work["issue"])`; `facts` lo usa anche `finishcheck` | `bin/tollgate_analysis/prbody.py:54-63`, `bin/tollgate_analysis/prblock.py:10-36`, `bin/tollgate_flow/openpr.py:212-225`, `:400`, `bin/tollgate_flow/finishcheck.py:210` | Task 8 |
| Il gate sul ramo `tg/<N>` vuole il blocco con `issue` N, «Closes #N» e l'issue N aperta; `waiver_issue` perde le deroghe se «Closes» non è N; l'issue la legge `github.issue` con `GET repos/{slug}/issues/{n}` | `bin/tollgate_gate/evaluate.py:68-94`, `:671-711`; `bin/tollgate_gate/verdict.py:146`; `bin/tollgate_gate/github.py:149-161` | Task 9 |
| Il workflow del gate ha `issues: read` | `gate/workflows/tollgate-verdict.yml:8-13` | Task 9 non cambia i permessi |
| Il gate è copiato in ogni repo in `.github/tollgate/bin/` con `VERSION` e `FINGERPRINT`; `start` avvisa quando la versione installata è diversa; `init --update` propone il ramo `tollgate-config/<VERSION>`; la versione è `0.2.0` | `bin/tollgate_gate/install.py:83-101`, `bin/tollgate_flow/start.py:280-282`, `bin/tollgate_flow/init.py:668`, `bin/tollgate_core/__init__.py:3`, `.claude-plugin/plugin.json:3` | Task 9: `0.3.0` (decisione 13) |
| `start --spec` legge la spec e l'approvazione dal ramo predefinito (`_slice`), legge l'issue con `gh.issue` e rifiuta senza rete | `bin/tollgate_flow/start.py:367-388`, `:391-469` | Task 10 |
| Il merge si rileva solo sul lavoro corrente, in `prstate.detect` (chiamato da `start` in ripresa, `finish check`, `open-pr`, `sync`) | `bin/tollgate_flow/prstate.py:34-52` | Task 7: `detect` non cambia; la chiusura della madre parte dall'evento `merge_detected` che registra |
| La fotografia: `work_summary` ha `slices`; `tests/test_snapshot.py` confronta `KEYS` esatto; `v` = 1 | `bin/tollgate_core/snapshot.py:80-101`; `tests/test_snapshot.py:18-20` | Task 11 |
| Canarini: `COVERED_PRODUCERS = ("tollgate_core/boards.py",)`; `test_submit_callers_are_covered` controlla sull'AST chi chiama `submit`; `GHOPS_WRITES` contiene già `create_issue`, `link_sub_issue`, `add_blocked_by` | `tests/test_outbound_canaries.py:42-49`, `:313-362` | Task 5 |
| `fakegh` ha sotto-issue (422 se ripetuta o con una madre), dipendenze `blocked_by`, PATCH di stato e `subIssuesSummary`; non ha `GET …/parent` | `tests/fakegh.py:951-964`, `:1159-1254`, `:1298-1307` | Task 3 |
| S11, S12: il primo POST di una sotto-issue e di una dipendenza dà 201, il ripetuto 422 («Issue may not contain duplicate sub-issues», «Target issue has already been taken»); la voce compare nell'elenco | sonda `docs/verifiche/2026-11-25-c4-sonda.md:41-42`, `docs/verifiche/2026-11-30-c4b-sonda.md:39-40` | `read_first` resta |
| S22: un'issue appena creata può non comparire subito tra le ultime 100 | sonda `docs/verifiche/2026-11-25-c4-sonda.md:52`, `:59` | decisione 12 |
| Mai visti su GitHub vero: il corpo del 201 di una sotto-issue, la chiusura automatica della madre, `Closes` su una sotto-issue, `GET …/parent` con il `GITHUB_TOKEN` | sonde di C4a e C4b | il piano non ne dipende (decisioni 7, 8, 10); la prova la fa C6 |
| Sotto-issue: `GET …/issues/{n}/parent` (200, 301, 404, 410; risposta un'issue con `number`), `GET …/sub_issues` (paginata, al più 100 per pagina), `POST …/sub_issues` (`sub_issue_id`); stesso proprietario | pagina ufficiale `docs.github.com/en/rest/issues/sub-issues` | Task 3, 9 |
| Al più 100 sotto-issue per madre, 8 livelli | pagina ufficiale `docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues` | Task 1: al più 100 fette |
| `GET …/issues/{n}`, `GET …/issues/{n}/parent` e `GET …/sub_issues` vogliono il permesso «Issues» in lettura, anche per i token d'installazione (IAT) | pagina ufficiale `docs.github.com/en/rest/authentication/permissions-required-for-github-apps` (sezione «Issues», letta da un estratto del lettore web, non riga per riga) | il `GITHUB_TOKEN` del gate (un token d'installazione con `issues: read`) legge la madre; se GitHub dicesse altro, il gate dà rosso (decisione 10) e C6 lo vede |
| `blocked_by`: GET, POST (`issue_id`), DELETE; `blocking` solo GET | pagina ufficiale `docs.github.com/en/rest/issues/issue-dependencies` | C5 scrive solo `blocked_by` |
| PATCH di un'issue con `state` e `state_reason` (`completed`, `not_planned`, …) | pagina ufficiale `docs.github.com/en/rest/issues/issues` | Task 4, `issue_update` |
| Le parole chiave (`close`, `closes`, `fix`, `resolves`, …) chiudono un'issue dello stesso repo quando la PR si unisce nel ramo predefinito; con un altro ramo sono ignorate; fino a 10 issue per PR | pagina ufficiale `docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue` | decisione 7 |
| Limiti secondari: creazione di contenuti 80 al minuto e 500 all'ora; una scrittura vale 5 punti; scritture in serie, almeno 1 s tra l'una e l'altra | pagine ufficiali `docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api` e `…/best-practices-for-using-the-rest-api`; `ghops.WRITE_GAP_S = 1.0` (`bin/tollgate_core/ghops.py:41`) | ≤ 60 scritture al minuto; con 100 fette circa 200-300 scritture: la coda le diluisce, `rate_limit` già gestito |

## Global Constraints

- Solo libreria standard in `bin/` e nei test; Python ≥ 3.11. Ogni task chiude con `tests/run` verde (`python3.11` e `python3`); verifica finale: `PYTHONWARNINGS=error::ResourceWarning tests/run`, nessun «unclosed database». I file nuovi si aggiungono a git prima della suite. Nessun `__pycache__` (`-B`).
- **Strati** (`tests/test_layers.py`): `specdoc` e `prblock`, `prbody`, `outbound` non importano niente fuori da `tollgate_analysis`; `slicing` sta in `tollgate_core` e non importa gli strati sopra né `boards` (è `boards` che chiama `slicing`); `ghops` resta senza DB, `ghqueries` senza import, `ghcli` senza stato; il gate importa del nucleo solo i moduli di `GATE_CORE_ALLOWED`.
- **Solo il codice di tollgate scrive su GitHub, tutto attraverso `ghqueue.submit`** (scelta dell'utente). `slicing` va in `COVERED_PRODUCERS` con il suo caso dei canarini; i tipi nuovi vanno in `outbound.KINDS` direttamente, senza copiarlo (un `Kind` non si copia con `deepcopy`).
- **Titoli non fidati** (progetto 5): il titolo di una fetta è dato del payload, passa da `outbound.normalize` e `check`, va nel file `--input`, mai in un argomento, mai in un comando proposto, mai interpolato in un testo che il modello esegue.
- **Niente GitHub vero** nei test, nei subagenti, negli script e nella sessione d'esecuzione (salvo il push di `main` dalla guardia `p5`). La sessione non svuota mai la coda dello stato vero.
- **Il valore di un token non si legge, non si stampa e non si scrive mai.** Nei test il token vale `PROVA-123`. Nessun test legge `~/.config/tollgate/`.
- **Senza token o con `[board] enabled = false`** C5 resta al nucleo: `approve spec` propone le issue come testo, `prbody` scrive `Closes #<issue>`, `start --spec` non legge GitHub per le fette e non controlla le dipendenze (lo dice con la nota «bacheche spente: dipendenze non controllate»), ma scrive lo stesso `slice_of:` a madre nulla (decisione 16). Un repo che non è di github.com: lo stesso.
- **Cosa non cambia:** i profili e le regole approvati; `templates/tollgate.toml`; la busta degli eventi (`v` 1) e la fotografia (`v` 1, due campi nuovi per lavoro); lo schema del DB (migrazione 8); i permessi del workflow del gate; `prblock.SCHEMA_VERSION` (1).
- Il repo è pubblico: niente nome utente della macchina, host, login, id, nome del repo di prova, token. Identificatori in inglese, testi in italiano.
- **Merge e commit.** Un merge, `git merge --no-ff`, con l'oggetto della tabella in testa; i commit dei task stanno sul ramo `c5-fette` e cominciano con `tollgate C5:`.
- Modelli (utente, 22/11/2026): revisori, ri-revisioni, scan pre-flight e revisione finale su Fable (`claude-fable-5-2`); implementatori e correzioni su opus; mai sonnet né haiku.

## Decisioni di questo piano

Ogni decisione ha il costo se sbagliata. Le scelte dell'utente non si discutono. Il Task 12 le riporta nella revisione 41 e nel progetto di C.

1. **La madre è l'issue da cui è partito il lavoro (N), come dice il progetto 5.** La fetta 1 è il lavoro corrente, sul ramo `tg/N`, e la sua PR chiude la sotto-issue S1. Scartata: una madre nuova creata da tollgate con N come fetta 1. Contraddice il progetto, e `Fette` della bacheca principale legge il `subIssuesSummary` dell'issue del lavoro grande (`ghops._slices`, `:708-728`). Costo se sbagliata: il gate va cambiato (decisione 10), e un repo che non si aggiorna dà rosso sulla PR della fetta 1 finché non lancia `init --update`.
2. **La forma delle dipendenze** (il progetto 12 la lascia a chi costruisce). Una voce è `k. Titolo` oppure `k. Titolo (dopo a, b)`, con la parentesi in fondo alla riga. **Una parentesi finale è un'annotazione solo se comincia con `dopo` (maiuscole o no) seguito da una cifra**, per esempio `(dopo 2)` o `( Dopo 1,3 )`; ogni altra parentesi resta nel titolo, anche `(dopo il rilascio)` e `(REST)`. Un'annotazione deve essere valida: numeri separati da virgole, spazi liberi, ognuno tra 1 e k-1, senza ripetizioni; altrimenti si rifiuta. Solo numeri minori di k: niente cicli, niente dipendenze da sé né in avanti. **La regola che vale:** se nessuna voce ha un'annotazione, ogni fetta k > 1 dipende dalla k-1 (progetto 5: «una spec senza dipendenze vale ogni fetta dopo la precedente»); se almeno una ce l'ha, le voci senza annotazione dipendono solo dalla fetta 1. La fetta 1 è sempre una dipendenza di tutte, anche quando non è scritta: le fette dalla 2 partono dopo il merge della fetta 1. **Si rifiutano**, con il motivo: un numero di voce che non è 1..n in ordine, un'annotazione non valida, più di 100 fette (limite di GitHub). Costo se sbagliata: una spec già approvata prima di C5 con la numerazione sbagliata non si legge più per le dipendenze; `start --spec` lo dice e va avanti senza controllo (decisione 11).
3. **Il rifiuto arriva ad `approve spec`**, prima di scrivere l'approvazione. `audit prepare` non cambia. La numerazione 1..n in ordine si controlla **anche con le bacheche spente**: la numerazione pigra del Markdown (`1.`, `1.`, `1.`, oggi accettata da `specdoc.py:11`) è rifiutata con il motivo. Costo: chi sbaglia la forma lo scopre all'approvazione, corregge la spec e rifà il giro dell'audit (il blob cambia); una spec scritta con la numerazione pigra va rinumerata.
4. **Il piano a fette sta in `meta`, senza migrazione.** Una migrazione 9 darebbe `DbTooNew` a un plugin vecchio sullo stesso stato. Le chiavi sono due; le fette si identificano **per numero**.
   - `slice_plan:<work_id>`, il lavoro madre, un oggetto JSON con:
     - `v` (1), `repo_key`, `mother` (N), `spec` (percorso), `n`;
     - `deps`: `{"<k>": [j, …]}`, le dipendenze che valgono per la decisione 2 (la fetta 1 compresa per k > 1);
     - `fallback`: le k il cui titolo il filtro ha rifiutato (si rimandano subito con il ripiego);
     - `issues`: `{"<k>": S}`, i numeri creati;
     - `failed`: le k la cui voce `issue` è finita senza numero (`abandoned`, `skipped` o un risultato senza `number`, come `foreign`); non si rimandano, ma finché il piano non è `complete` `advance` ne rilegge la voce: se è tornata `done` con `number` (dopo `board retry`), la k passa in `issues`;
     - `linked`: le k con la voce `sub_issue` (N, Sk) in coda o fatta;
     - `blocked`: le coppie `"k:j"` con la voce `blocked_by` in coda o fatta;
     - `cards`: le k la cui scheda sulla bacheca di progetto è già in coda o non va messa (decisione 19);
     - `close_sent`: vero quando la `parent_close` della fetta 1 (child S1) è in coda (decisione 8);
     - `complete`: vero quando ogni k è in `issues` o in `failed` e tutte le `linked` e `blocked` possibili sono in coda. Riguarda **solo** creazione e collegamenti: un piano `complete` `advance` non lo rilegge più per quelle; la chiusura della madre è un passo a parte (decisione 8).
   - `slice_of:<work_id>`, un lavoro partito con `--spec` o adottato come fetta: `{"v": 1, "mother", "k", "n", "deps", "close_sent"}`; `mother` e `k` sono `null` quando GitHub non ha permesso di riconoscere la fetta (decisione 11). Basta la sua presenza perché il lavoro non pianifichi altre fette (decisione 16).
   - Lettura: chi scrive (`slicing`) dà un `db.DbError` con il nome della chiave se il valore è illeggibile; chi legge soltanto (`pr_target`, `slice_info`) dà `None` e non rompe né `open-pr` né la fotografia né il giro delle schede.
   Costo: i dati non hanno colonne né vincoli; li scrive solo `slicing`.
5. **Una sotto-issue per ogni fetta da 1 a n** (progetto 5), creata con il tipo `issue`. `issue` di `submit` è N (il lavoro madre); la chiave è `slot` = `fetta <k>`, quindi la stessa fetta non si crea due volte nemmeno dopo una nuova approvazione. Titolo: `<titolo della fetta> (fetta k/n)`, accorciato a 256 caratteri tagliando il titolo della fetta. Se il filtro lo rifiuta (`skipped` con `problems`), si rimanda subito con il titolo `Fetta k di n` e la k entra in `fallback`; una nuova approvazione usa direttamente il ripiego per quelle k, così il filtro non registra un altro `sync` rifiutato. Corpo, testo fisso: `Fetta k di n del lavoro #N.` più la riga `tollgate: fetta k/n di #N` (il marcatore lo aggiunge `create_issue`). Il titolo della spec non entra mai nel corpo. Un `skipped` **senza** `problems` è il repo che non è di github.com: niente piano. Costo: il titolo di ripiego non dice di cosa parla la fetta; si legge nella spec.
6. **Le scritture dopo le issue le mette in coda `slicing.advance`**, che legge le voci del piano con `ghqueue.result` e `ghqueue.peek`. Appena noto Sk: `sub_issue` (`parent` N, `child` Sk). Appena noti Sk e Sj per una dipendenza «k dopo j» con j > 1: `blocked_by` (`issue` Sk, `blocking` Sj); la fetta 1 implicita non si scrive, c'è già l'ordine del merge. Per una spec senza annotazioni si scrive la catena k dopo k-1 (k ≥ 3). Tutte con `issue` = N e `work` = il lavoro madre. `advance` mette in coda anche la chiusura della madre (decisione 8); le schede delle fette le mette `boards` (decisione 19). Gira: in `boards.refresh` dopo `board_on` e prima dell'uscita «nessun evento nuovo»; in `board sync` per il repo della cartella corrente: `advance`, poi uno svuotamento sempre, poi di nuovo `advance` e uno svuotamento finché l'`advance` dopo lo svuotamento mette in coda qualcosa, al più tre svuotamenti; in `open-pr` prima di decidere la riga `Closes`. Non tocca la rete; scrive `meta` solo quando qualcosa cambia. Scartato: `AFTER_DONE`, che riapre solo voci esistenti. Costo: tra la creazione di un'issue e il collegamento passa almeno un hook o un comando.
7. **La PR della fetta 1 scrive `Closes #S1`**, e il blocco JSON prende il campo `slice` = `{"issue": S1, "parent": N, "k": 1, "n": n}`. Per una fetta k > 1 il ramo è `tg/Sk` e la PR scrive `Closes #Sk` come il nucleo, con `slice` = `{"issue": Sk, "parent": N, "k": k, "n": n}` quando `slice_of:` conosce la madre. Fuori dalle fette `slice` vale `null`. **`open-pr` aspetta solo ciò che sta ancora arrivando.** Prima si guardano la coda spenta adesso e il repo segnato come di un altro account: vincono sulle voci `pending` (dopo `board token remove` le voci restano `pending`, e la PR deve poter partire). Poi rifiuta la PR della fetta 1 solo se la voce `issue` della fetta 1, o la `sub_issue` (N, S1), è ancora `pending` (in coda o in riprova), con il messaggio «la sotto-issue della fetta 1 non è ancora su GitHub: lancia /tollgate:board sync e riprova; se GitHub non risponde, `board token remove` spegne la coda e la PR chiuderà l'issue #N». In **ogni** altro caso senza S1 pronta scrive `Closes #N` come il nucleo e lo dice tra gli avvisi della PR: coda spenta adesso (token assente o non sicuro, `[board] enabled = false`), repo segnato come di un altro account (`ghqueue.foreign`), fetta 1 in `failed`, voce `sub_issue` `abandoned` (sotto-issue non disponibili per l'account), piano locale illeggibile. Un errore di `advance` dentro `open-pr` (per esempio `meta` illeggibile) è un avviso, non un rifiuto. Costo: in quei casi la fetta 1 chiude la madre al merge, come oggi; se S1 era già stata creata resta aperta, da chiudere a mano (`limiti.md`).
8. **La madre la chiude tollgate**, con il tipo nuovo `parent_close` (`issue` N, `child` la sotto-issue della fetta unita, `n`; chiave `issue` e `child`, `keep`; `submit` con `issue` = l'issue del lavoro unito e `work` = quel lavoro). **La mette in coda `advance`, dallo stato locale, con un passo a parte per ogni lavoro:** per ogni lavoro del repo in fase `closed` con un evento `merge_detected`, con `slice_plan:` (child S1, se nota) o con `slice_of:` che conosce la madre (child l'issue del lavoro), e con `close_sent` falso nella **sua** chiave, `submit` della voce e poi `close_sent` vero. Il segno sta nella chiave del lavoro, così funziona anche per una fetta senza il piano della madre su quella macchina, e con le fette unite in qualunque ordine: ogni merge mette la sua voce, e l'ultima che trova tutte le figlie chiuse chiude la madre. Questo passo guarda anche i piani `complete` e i lavori senza piano; legge solo i lavori chiusi con una chiave di fetta e `close_sent` falso. `prstate.detect` non cambia: rileva il merge come oggi, e il primo hook o comando dopo mette in coda la voce. L'operazione: se N è già chiusa, niente; se `child` è ancora aperta, guasto `transient` (GitHub chiude l'issue di `Closes` qualche istante dopo il merge) e riprova con l'attesa della coda; poi conta le sotto-issue di N con il marcatore `tollgate:issue` e autore il login dell'agente; se sono almeno n e tutte chiuse, `PATCH` con `state` `closed` e `state_reason` `completed`, altrimenti `incomplete` e niente. Se GitHub chiudesse la madre da sé (non visto), l'operazione non fa niente. Costo: se l'ultima fetta unita non è l'ultima a chiudersi (una fetta tolta o chiusa a mano dopo), la madre resta aperta e si chiude a mano (`limiti.md`); se il merge dell'ultima fetta non lo rileva nessun comando di tollgate, la madre resta aperta finché un comando lo rileva (rimedio: `/tollgate:sync` dal worktree della fetta). Un doppione nato da S22 non è collegato e non conta.
9. **`HOLD_WHILE_PENDING` resta senza voci di C5.** Le scritture che dipendono da un numero partono solo quando il numero c'è (decisione 6), quindi non servono attese nella coda. Il test di guardia (riga 235 della sezione 8) impedisce un tipo che elenca sé stesso. Costo: nessuno nuovo.
10. **Il gate accetta `Closes #S` su `tg/N` (S ≠ N) solo se tre cose valgono.** Il blocco ha `slice.issue` = S e `slice.parent` = N. L'issue S esiste, è aperta e non è una PR. `GET repos/{slug}/issues/{S}/parent` dà `number` = N. Altrimenti è rosso, con le voci nuove `slice_mismatch` («il blocco della PR non dichiara la sotto-issue #S della fetta di #N») o `slice_not_child` («GitHub non dice che #S è una sotto-issue di #N»; anche 404). Etichette, livello minimo e deroghe restano quelli dell'issue N (`issue_no` dal ramo); la madre N deve essere aperta come oggi. `waiver_issue` accetta questo caso. Costo se `GET …/parent` non funzionasse con il `GITHUB_TOKEN`: la PR della fetta 1 è rossa e va unita a mano; lo dice la voce, e C6 lo prova.
11. **La fetta si riconosce da GitHub, non dallo stato locale**, così funziona da qualunque computer. Una funzione di `tollgate_flow` legge l'issue M (`gh.issue`): se il corpo ha la riga `tollgate: fetta k/n di #N` e `author_association` è `OWNER`, legge `gh.sub_issues(N)` e conferma che M c'è, con autore il proprietario del repo. La madre **non** si ricava dalla cartella dell'approvazione, che dopo una nuova approvazione da una fetta successiva è quella della fetta. La usano `start --spec` e `adopt` (decisione 18). L'esito ha uno stato fra cinque: `slice` (riconosciuta), `no_line` (il corpo non ha la riga), `not_owner` (la riga c'è ma `author_association` non è `OWNER`), `no_children` (N non ha sotto-issue di tollgate), `not_listed` (N ne ha, ma M non è fra loro). **Con la coda spenta** (stessa condizione di `submit`: token non `present` o `[board] enabled` falso) non si legge niente: `start --spec` va avanti con la nota «bacheche spente: dipendenze non controllate» e scrive `slice_of:` a madre nulla; `adopt` scrive `slice_of:` a madre nulla solo se l'approvazione non è della stessa issue (`spec_own` falso, `adopt.py:49`).
    - **`start --spec #M`**: le dipendenze si leggono dalla spec del ramo predefinito (decisione 2); una dipendenza j è unita se la sotto-issue della fetta j è chiusa. **Rifiuto**: una dipendenza j > 1 con la sotto-issue aperta («la fetta k dipende dalla fetta j (#Sj), non ancora unita: avviala dopo il merge della fetta j»); M è la fetta 1 («la fetta 1 è il lavoro #N: riprendilo con /tollgate:start #N»); `not_listed` («#M dice di essere la fetta k di #N, ma GitHub non la elenca fra le sue sotto-issue: lancia /tollgate:board retry e poi /tollgate:board sync dalla cartella del repo, oppure collegala a mano su GitHub sotto l'issue #N; poi riprova»: succede anche quando la voce `sub_issue` di tollgate è stata abbandonata); GitHub non risponde. **Avviso e avanti**: `no_line` (issue creata a mano, spec approvata prima di C5); `not_owner` («#M porta la riga delle fette ma non l'ha scritta il proprietario del repo: dipendenze non controllate»); `no_children`; la spec non si legge per le dipendenze; la sotto-issue di una dipendenza j > 1 non esiste (per j = 1 vale la regola del nucleo: la spec è sul ramo predefinito, già controllata da `_slice`). Dopo la creazione scrive **sempre** `slice_of:`, con `mother` e `k` nulli se la fetta non si è riconosciuta.
    - Costo: una sotto-issue chiusa a mano conta come unita; una fetta creata a mano non ha il controllo delle dipendenze.
12. **S22 e le fette**: niente codice in più oltre il marcatore e l'attesa di 60 s di C4a. Un doppione nato dalla lista in ritardo non è collegato a N (il collegamento usa solo il numero del risultato della voce), quindi non conta per la madre e non entra nelle dipendenze; resta un'issue in più, visibile, da chiudere a mano. Costo: raro, visibile, senza effetti sul flusso. La pagina d'uso lo dice.
13. **Versione `0.3.0`.** Il gate installato cambia, e `start` avvisa quando la versione del repo è diversa da quella del plugin. Senza il cambio di versione un repo con il gate vecchio darebbe `closes_mismatch` sulla fetta 1 senza nessun avviso. Anche `open-pr` avvisa, prima di aprire la PR di una fetta 1 con `Closes #S1`, se il gate del ramo predefinito non è alla versione del plugin (stessa lettura di `prereq.gate_status`). Il gate vecchio tollera il campo `slice` (`prblock.parse` non controlla i campi). Costo: dopo l'aggiornamento del plugin, ogni repo con tollgate va aggiornato con `/tollgate:init --update` (una PR `tollgate-config/0.3.0` da unire).
14. **La spec cambiata dopo l'approvazione.** Una nuova `approve spec` sul lavoro madre unisce il piano per numero di fetta: le k già note tengono la loro sotto-issue (anche se il titolo nella spec è cambiato: la voce `issue` è `keep`, il titolo su GitHub resta quello vecchio); le k nuove si creano; le k oltre il nuovo n sono «tolte», restano su GitHub e il messaggio le elenca («fetta k tolta: la sotto-issue #Sk resta aperta, chiudila tu se non serve»); le dipendenze nuove si aggiungono, quelle tolte restano. Costo: titoli vecchi su GitHub dopo una rinumerazione; una dipendenza tolta resta su GitHub finché l'utente non la toglie a mano; una fetta tolta e ancora aperta tiene aperta la madre.
15. **La fotografia** prende due campi per lavoro: `slice_of` e `depends_on`. Per il lavoro madre `slice_of` = `{"mother": N, "k": 1, "n": n, "plan": {"<k>": [j, …]}}`, con le dipendenze di tutte le fette, anche di quelle non ancora partite; per un lavoro fetta `{"mother", "k", "n"}` (con `null` se non riconosciuta); altrimenti `null`. `depends_on` è l'elenco ordinato dei numeri di fetta da cui il lavoro dipende (decisione 2), `[]` per la fetta 1 e fuori dalle fette. `v` resta 1. Costo: nessuno; `gestionale.md` li documenta.
16. **Un lavoro partito con `--spec` non pianifica altre fette.** `approve spec` su un lavoro con `slice_of:` (anche con `mother` nullo) non chiama il produttore e lo dice. Costo: se una fetta successiva riapprova la spec con più fette (`start.py:444-447`), nessuno crea le sotto-issue nuove e la madre si chiude al vecchio n; il messaggio lo dice («le fette nuove vanno pianificate dalla madre #N con una nuova approvazione») e `limiti.md` lo riporta.
17. **`plan` in una transazione** (sezione 8, riga 160): `register_plan(advance=False)` e `sizes.decide` dentro un `db.tx`, `set_phase` fuori, come `approve_plan`. Costo: l'ordine cambia in un punto delicato; il test con l'errore di SQLite tra le due chiamate lo fissa.
18. **Più computer: `adopt` riconosce le fette** con la funzione della decisione 11. Se l'issue adottata è una sotto-issue di tollgate, scrive `slice_of:`. Se ha sotto-issue di tollgate, scrive un `slice_plan:` ricostruito da GitHub, campo per campo: `n` = il massimo delle righe `tollgate: fetta k/n di #N` (dopo una nuova approvazione le issue vecchie tengono il corpo vecchio); `issues` = le k riconosciute; `failed` = le k da 1 a n non riconosciute; `linked` = le k riconosciute; `deps` dalla spec del lavoro se adottata, altrimenti vuote; `blocked` = tutte le coppie di `deps` (non si riscrivono); `cards` = le k riconosciute (le schede le scrive la macchina che possiede ogni fetta, progetto 8); `fallback` vuoto; `close_sent` falso; `complete` vero. Con la coda spenta, niente (decisione 11). Costo: le dipendenze già su GitHub restano e quelle mancanti non si aggiungono; una fetta mai creata resta in `failed`.
19. **Le fette sulla bacheca di progetto** (progetto 4.2): appena una Sk è collegata, `boards.refresh` ne mette la scheda nella bacheca del repo, con `Status` = `Da fare`, attraverso `boards.submit_card` (gruppo del lavoro madre, `target_issue` Sk); quando la fetta parte come lavoro, la sua scheda è la stessa (stessa issue) e prende i valori del lavoro. Le schede le mette `boards`, che resta l'unico produttore delle schede; `slicing.pending_cards` dice quali mancano. Solo con `[board] project_board` acceso. Costo: una voce `field_value` per fetta in più.
20. **I ritocchi rinviati a C5** si fanno tutti, perché costano poco: `_own_repo` in `field_value`, `issue`, `sub_issue` e `blocked_by` (riga 198); `Reply.errors` solo per GraphQL (riga 203); `claim_board` con qualunque `Exception` (riga 230, M1); i docstring di `ghops.align` e `_repo_card` (riga 239 e riga 22 del triage di C4b-2); `CONFIRM` con `si`. **Rinviata a C6** la cache di `RepoCounts` (riga 199), perché C5 non chiama `repo_counts`.
21. **`approve spec` non fallisce per il produttore.** `plan_slices` mette le n voci e scrive `slice_plan:` in un solo `db.tx` (`submit` si unisce alla transazione aperta): o tutto o niente. Gira dopo `set_phase`; un suo errore diventa una riga d'avviso con la proposta a testo del nucleo, e l'approvazione resta valida. Costo: con un errore, le sotto-issue vanno create a mano come oggi.

## Interfacce

| Da | A | Cosa |
|---|---|---|
| C5 | C6 | **Fette.** `tollgate_core.slicing` (`plan_slices`, `advance`, `pr_target`, `pending_cards`, `mark_cards`, `record_slice_of`, `record_plan_from_github`, `slice_info`); in `meta` `slice_plan:<work_id>` e `slice_of:<work_id>` con lo schema della decisione 4; i tipi `issue`, `sub_issue`, `blocked_by`, `parent_close` con le chiavi di `ghqueue.item_key` e l'`issue` di `submit` della tabella «Le scritture verso GitHub (C5)»; il marcatore `tollgate:issue` e la riga `tollgate: fetta k/n di #N` nel corpo, che riconoscono le sotto-issue di tollgate; `tollgate_flow.slicegh.recognize` (decisione 11); il campo `slice` del blocco JSON; le voci del gate `slice_mismatch` e `slice_not_child`; i campi `slice_of` e `depends_on` della fotografia. |
| C4b, C5 | C6 | **Recupero.** C6 crea le schede dei lavori passati con le stesse funzioni di C4b e usa `ghqueue.submit` con gli stessi tipi: la chiave d'idempotenza (`ghqueue.item_key`) e i marcatori (`ghops.marker`, adottati solo se l'autore è il `viewer` del client) impediscono i doppioni; lo stato locale dei lavori passati non si riscrive (progetto 9). Per le fette di un lavoro passato C6 riconosce le sotto-issue già create dal marcatore e dalla riga `tollgate: fetta k/n di #N` (`slicegh.recognize`, `slicing.record_plan_from_github`), senza crearle di nuovo. |

## Le scritture verso GitHub (C5)

Unico produttore nuovo `tollgate_core/slicing.py` (`COVERED_PRODUCERS`); le schede delle fette le mette `boards` (già coperto). Ogni payload passa da `submit` e di nuovo da `check` prima dell'invio. Client `agent` per tutte.

| `kind` | Contenuto | `issue` e `work` di `submit` | Chiave, ripetizione | Operazione | «Non va mai» e canarini |
|---|---|---|---|---|---|
| `issue` (C4a) | `title` (titolo della fetta, `title`), `body` (testo fisso), `slot` = `fetta <k>` | N, lavoro madre | (`slot`), `keep` | `create_issue`, con `_own_repo` | il titolo passa dal filtro; ripiego `Fetta k di n`; `test_slicing_canaries` |
| `sub_issue` (C4a) | `parent` N, `child` Sk | N, lavoro madre | (`parent`, `child`), `keep` | `link_sub_issue`, con `_own_repo` | solo numeri |
| `blocked_by` (C4a) | `issue` Sk, `blocking` Sj | N, lavoro madre | (`issue`, `blocking`), `keep` | `add_blocked_by`, con `_own_repo` | solo numeri |
| `parent_close` (nuovo) | `issue` N, `child`, `n` | issue del lavoro unito, quel lavoro | (`issue`, `child`), `keep` | `close_parent`, `read_first` | solo numeri; risultato solo `closed`, `reason`, conteggi |
| `field_value` (C4b) | `Status` = `Da fare` sulla scheda di Sk nella bacheca di progetto (la scheda si crea come in C4b, da `set_field`) | N, lavoro madre (da `boards.submit_card`) | come C4b | come C4b | come C4b |

## Review Focus

1. **La madre chiusa troppo presto o mai.** Una fetta unita mentre un'altra manca, è ancora da collegare o è stata tolta; la sotto-issue unita che GitHub non ha ancora chiuso; un doppione; il merge rilevato quando la coda era spenta. Test: Task 4 `test_close_parent_waits_for_all_n`, `test_close_parent_child_still_open_is_transient`, `test_close_parent_ignores_foreign_and_unmarked`, `test_close_parent_already_closed_noop`; Task 7 `test_merge_of_last_slice_queues_parent_close`, `test_parent_close_queued_after_queue_was_off`, `test_merge_of_slice_without_s1_queues_nothing`.
2. **La PR della fetta 1 bloccata, rossa o che chiude la madre.** S1 non ancora creata o collegata, coda spenta dopo l'approvazione, repo di un altro account, sotto-issue non disponibili, gate vecchio, blocco falso. Test: Task 8 `test_open_pr_refuses_while_s1_pending`, `test_open_pr_falls_back_when_queue_off_now`, `test_open_pr_falls_back_on_foreign_repo`, `test_open_pr_falls_back_on_failed_issue`, `test_open_pr_falls_back_on_abandoned_link`; Task 9 `test_slice_pr_green_when_child_of_branch_issue`, `test_slice_pr_red_when_not_child`, `test_slice_pr_red_when_block_lies`, `test_slice_pr_keeps_branch_issue_waivers`.
3. **Titoli non fidati.** Un titolo con un percorso di casa, un token o testo da comando; un titolo che il filtro rifiuta. Test: Task 5 `test_slicing_canaries`, `test_title_fallback_when_rejected`, `test_title_truncated_to_256`; Task 6 `test_approve_message_has_no_titles_outside_fence`.
4. **Una fetta su un altro computer, senza rete o che non è una fetta.** Test: Task 10 `test_start_spec_refuses_open_dependency`, `test_start_spec_accepts_closed_dependencies`, `test_start_spec_works_without_local_plan`, `test_start_spec_finds_mother_after_reapproval_by_later_slice`, `test_start_spec_refuses_issue_not_a_slice`, `test_start_spec_warns_without_sub_issues`, `test_start_spec_refuses_when_github_fails`, `test_adopt_records_slice_of`, `test_adopt_rebuilds_plan_of_mother`.
5. **La spec cambiata, la numerazione sbagliata, l'approvazione ripetuta, un errore del produttore.** Test: Task 1 `test_slice_entries_rejects`, `test_natural_language_dopo_stays_in_title`; Task 6 `test_reapprove_keeps_issues_adds_new_lists_removed`, `test_approve_refuses_bad_dependencies`, `test_approve_on_spec_started_work_plans_nothing`, `test_approve_survives_planner_error`.

## Mappa dei file

| File | Task | Responsabilità |
|---|---|---|
| `bin/tollgate_analysis/specdoc.py`; `tests/test_specdoc.py` | 1 | forma delle dipendenze, regola che vale |
| `bin/tollgate_hooks/apply.py`, `bin/tollgate_flow/start.py` (`claim_board`), `bin/tollgate_core/board_cli.py` (`CONFIRM`); `tests/test_check_post_edit.py` (prova `apply._plan`), `tests/test_start.py`, `tests/test_board_cli.py` | 2 | ritocchi rinviati fuori da `ghops` |
| `tests/fakegh.py`; `tests/test_fakegh.py` | 3 | `GET …/parent`, `parent_issue_url`, PATCH dell'issue con `state_reason`, chiusura con `Closes` |
| `bin/tollgate_analysis/outbound.py`, `bin/tollgate_core/ghqueries.py`, `bin/tollgate_core/ghops.py`, `bin/tollgate_core/ghcli.py`, `bin/tollgate_core/ghqueue.py` (commento); `tests/test_outbound.py`, `tests/test_ghops.py`, `tests/test_ghcli.py`, `tests/test_ghqueue.py` | 4 | `parent_close`, `issue_update`, `_own_repo`, `Reply.errors`, docstring, guardia di `HOLD_WHILE_PENDING` |
| `bin/tollgate_core/slicing.py` (nuovo); `tests/test_slicing.py` (nuovo), `tests/test_outbound_canaries.py` | 5 | il produttore |
| `bin/tollgate_flow/l2acts.py`, `bin/tollgate_core/boards.py`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py` (`board sync` con la cartella); `tests/test_l2acts.py`, `tests/test_boards.py`, `tests/test_board_cli.py`, `tests/test_cli.py` | 6 | aggancio ad `approve spec`, `refresh` (con le schede delle fette), `board sync` |
| `bin/tollgate_core/slicing.py` (`advance`, la chiusura); `tests/test_slicing.py`, `tests/test_sync.py` | 7 | chiusura della madre dallo stato locale |
| `bin/tollgate_analysis/prblock.py`, `bin/tollgate_analysis/prbody.py`, `bin/tollgate_flow/openpr.py`; `tests/test_prblock.py`, `tests/test_prbody.py`, `tests/test_openpr.py`, `tests/test_finishcheck.py` | 8 | `Closes #S1`, il campo `slice`, l'avviso sulla versione del gate |
| `bin/tollgate_gate/github.py`, `bin/tollgate_gate/model.py`, `bin/tollgate_gate/verdict.py`, `bin/tollgate_gate/evaluate.py`, `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json`; `tests/test_gate_evaluate.py`, `tests/test_gate_github.py`, `tests/test_criteria_p4.py` (prova `verdict`), i test che fissano la versione corrente | 9 | il gate e la versione `0.3.0` |
| `bin/tollgate_flow/gh.py`, `bin/tollgate_flow/slicegh.py` (nuovo), `bin/tollgate_flow/start.py`, `bin/tollgate_flow/adopt.py`; `tests/test_start.py`, `tests/test_gh.py`, `tests/test_slicegh.py` (nuovo), `tests/test_adopt.py` | 10 | la fetta riconosciuta da GitHub, `start --spec`, `adopt` |
| `bin/tollgate_core/snapshot.py`; `tests/test_snapshot.py` | 11 | `slice_of` e `depends_on` |
| `docs/uso/bacheche.md`, `docs/uso/comandi.md`, `docs/uso/gestionale.md`, `docs/uso/limiti.md`, `docs/uso/emergenze-e-aggiornamenti.md`, `skills/approve/SKILL.md`, `skills/start/SKILL.md`, `agents/spec-adversary.md`, `evals/_kit/` (solo se il caso `e3-start-spec` dipende da un testo che cambia), la spec del nucleo (rev 41), il progetto di C, il piano principale; `tests/test_docs.py` | 12 | pagine d'uso, testi per il modello, revisione 41 |

Un test nuovo va nel file della mappa; se un nome nuovo coincide con uno esistente, l'implementatore lo dice nel rapporto e sceglie un nome diverso.

---

### Task 1: La forma delle dipendenze

**Files:** Modify `bin/tollgate_analysis/specdoc.py`. Test `tests/test_specdoc.py`.

**Interfaces:** Produces `specdoc.SliceEntry(k: int, title: str, after: tuple[int, ...] | None)` (dataclass congelata; `after` `None` senza annotazione); `specdoc.SliceFormatError(ValueError)` con il messaggio in italiano; `specdoc.slice_entries(text: str) -> list[SliceEntry]` (solleva `SliceFormatError`); `specdoc.slice_deps(entries: list[SliceEntry]) -> dict[int, tuple[int, ...]]` (la regola della decisione 2, per ogni k da 1 a n; la fetta 1 vale `()`; per k > 1 l'elenco ordinato comprende sempre 1); `specdoc.MAX_SLICES = 100`. `slice_titles` e `slices` non cambiano comportamento (i chiamanti di `audit`, `post_edit`, `adopt` restano uguali).

**Sicurezza:** una riga enorme o con molte parentesi non rallenta il parser (regex senza ripetizioni annidate); il titolo resta testo, mai interpretato.

- [ ] **Step 1: test che falliscono.** `test_slice_entries_plain` (tre voci senza annotazione: titoli interi, `after` `None`); `test_slice_entries_with_after` (`3. Titolo (dopo 1, 2)` → titolo `Titolo`, `after` `(1, 2)`; `(Dopo 2)` e `( dopo 1,2 )` uguali); `test_parenthesis_not_after_stays_in_title` (`2. API (REST)` → titolo `API (REST)`); `test_natural_language_dopo_stays_in_title` (`3. Pulizia (dopo il rilascio)` → titolo intero, `after` `None`); `test_slice_entries_rejects` (una riga per caso, con `assertRaisesRegex` sul motivo: numerazione `1, 3`; `2. X (dopo 2)`; `2. X (dopo 3)`; `3. X (dopo 1, 1)`; `2. X (dopo 0)`; `3. X (dopo 1, x)`; `3. X (dopo 1,)`; 101 voci); `test_slice_deps_chain_without_annotations` (n = 4 → `{1: (), 2: (1,), 3: (1, 2), 4: (1, 3)}`); `test_slice_deps_with_annotations` (`1. A`, `2. B`, `3. C (dopo 2)`, `4. D` → `{1: (), 2: (1,), 3: (1, 2), 4: (1,)}`); i test esistenti di `slice_titles` e `slices` restano verdi senza modifiche.
- [ ] **Step 2:** FAIL. **Step 3:** le firme; un'annotazione è una parentesi in fondo alla riga che comincia con `dopo` e uno spazio facoltativo seguito da una cifra (regex senza maiuscole); il contenuto si convalida dopo. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: la forma delle dipendenze tra le fette».

### Task 2: Ritocchi rinviati fuori da `ghops`

**Files:** Modify `bin/tollgate_hooks/apply.py` (`_plan`), `bin/tollgate_flow/start.py` (`claim_board`), `bin/tollgate_core/board_cli.py` (`CONFIRM`). Test `tests/test_check_post_edit.py`, `tests/test_start.py`, `tests/test_board_cli.py`.

**Interfaces:** Produces `board_cli.CONFIRM = ("sì", "si")`. `_plan` con `scope.register_plan(..., advance=False)` e `sizes.decide` in un `db.tx`, poi `phases.set_phase` fuori se `d["advance"]`, come `l2acts.approve_plan` (`:243-265`). `claim_board` cattura `Exception` (una nota, mai un'interruzione).

- [ ] **Step 1: test che falliscono.** `test_plan_registration_and_size_are_atomic` (`sizes.decide` sostituito per sollevare `sqlite3.OperationalError`: dopo l'eccezione nessun piano registrato e la fase non è cambiata); `test_plan_sets_phase_after_commit` (con `advance` vero la fase passa dopo la transazione, e l'evento della taglia c'è); `test_claim_board_unexpected_error_is_a_note` (`boards.claim` sostituito per sollevare `KeyError`: `start` finisce `OK`, il lavoro è creato e la nota dice «bacheca non aggiornata»); `test_confirm_accepts_si_without_accent` (`token remove`, `telegram chat`, `telegram remove` con `si`).
- [ ] **Step 2:** FAIL. **Step 3:** le modifiche. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: plan in una transazione, claim_board senza interruzioni, conferma con si».

### Task 3: `fakegh` per le fette

**Files:** Modify `tests/fakegh.py`. Test `tests/test_fakegh.py`.

**Interfaces:** Produces in `fakegh`: `GET repos/{o}/{r}/issues/{n}/parent` (200 con l'issue madre, `number` compreso; 404 senza madre: supposizione, la pagina dà solo un 404 generico); `parent_issue_url` nella risposta di `GET …/issues/{n}` (URL della madre o `null`, come lo schema della pagina ufficiale); `author_association` nella risposta di un'issue (`OWNER` per l'autore proprietario del repo, `NONE` per un altro); `PATCH …/issues/{n}` che accetta `state_reason` e lo conserva; un aiuto di test `merge_pr_closing(number)` che, al merge di una PR nel ramo predefinito, chiude le issue della prima riga «Closes #k» del corpo, come dice la pagina ufficiale sulle parole chiave. Tutto registrato nel log dei comandi come le altre rotte.

- [ ] **Step 1: test che falliscono.** `test_parent_of_sub_issue`, `test_parent_of_plain_issue_is_404`, `test_issue_has_parent_issue_url`, `test_issue_author_association`, `test_patch_state_reason`, `test_merge_closes_issue_of_closes_line` (e non la chiude se la PR va in un ramo che non è il predefinito).
- [ ] **Step 2:** FAIL. **Step 3:** le rotte. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: fakegh con la madre di una sotto-issue e la chiusura al merge».

### Task 4: L'operazione `parent_close` e i ritocchi di `ghops`

**Files:** Modify `bin/tollgate_analysis/outbound.py`, `bin/tollgate_core/ghqueries.py`, `bin/tollgate_core/ghops.py`, `bin/tollgate_core/ghcli.py`, `bin/tollgate_core/ghqueue.py` (solo il commento di `HOLD_WHILE_PENDING`). Test `tests/test_outbound.py`, `tests/test_ghops.py`, `tests/test_ghcli.py`, `tests/test_ghqueue.py`.

**Interfaces:** Produces `outbound.KINDS["parent_close"] = Kind({"issue": "int", "child": "int", "n": "int"}, required tutti, key_fields ("issue", "child"), upsert "keep")`; `ghqueries.REST["issue_update"] = ("PATCH", _REPO + "/issues/{number}")` (client `agent`); `ghops.close_parent(cl: Clients, repo: tuple[str, str], parent: int, child: int, n: int) -> dict` (`{"closed": bool, "reason": str, "found": int, "open": int}`, `reason` tra `already`, `closed`, `incomplete`, `not_child`), `ghops.OPS["parent_close"] = Op(_run_parent_close, "agent", "read_first")`; `_own_repo` all'inizio di `_run_issue`, `_run_sub_issue`, `_run_blocked_by`, `_run_field_value`, `_run_parent_close`; `ghcli.call` prende `errors` solo da una chiamata GraphQL; il docstring di `ghops.align` e il suo commento dicono che un lavoro non rivendicato ha `machine` vuota, non assente; il docstring di `_repo_card` dice «una volta per giro di cache del client», come il codice. `ghqueue.HOLD_WHILE_PENDING` non cambia, il commento dice che C5 non aggiunge voci (decisione 9).

**Sicurezza:** un repo di un altro account (`test_slice_ops_refuse_foreign_repo`); una madre chiusa prima del tempo (Review Focus 1).

- [ ] **Step 1: test che falliscono.** `test_parent_close_kind` (chiave, `keep`, `check` rifiuta un testo al posto di un numero); `test_close_parent_waits_for_all_n` (tre sotto-issue di tollgate, due chiuse: `incomplete`, nessun PATCH; con `n` = 4 e tre chiuse: `incomplete`); `test_close_parent_closes_when_all_closed` (PATCH con `state` `closed` e `state_reason` `completed`, una volta sola nel log di `fakegh`); `test_close_parent_child_still_open_is_transient` (`CallFailed` con classe `transient`); `test_close_parent_ignores_foreign_and_unmarked` (una sotto-issue senza marcatore o con un altro autore non conta); `test_close_parent_already_closed_noop` (`already`, nessun PATCH); `test_close_parent_child_not_listed` (`not_child`); `test_slice_ops_refuse_foreign_repo` (`issue`, `sub_issue`, `blocked_by`, `field_value` e `parent_close` su un repo di un altro proprietario: `ForeignRepo`, nessuna lettura dell'issue); `test_rest_errors_key_is_not_a_failure` (una risposta REST 2xx con la chiave `errors` non è `transient`; GraphQL con `errors` lo resta); `test_hold_while_pending_no_kind_lists_itself` (per ogni chiave k di `HOLD_WHILE_PENDING`, k non è nel suo elenco; un tipo di prova che si elenca, aggiunto e tolto con `addCleanup`, fa fallire l'asserzione di guardia scritta come funzione `_hold_problems()` del test).
- [ ] **Step 2:** FAIL. **Step 3:** le firme; `close_parent` legge l'issue madre (`issue_get`, senza cache), poi tutte le pagine di `sub_issues_list`; il marcatore si riconosce con il prefisso `<!-- tollgate:issue:` e l'autore con `viewer(cl, "agent").login`. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: chiusura della madre, controllo dell'account sulle issue, errors solo da GraphQL».

### Task 5: Il produttore delle fette

**Files:** Create `bin/tollgate_core/slicing.py`. Test `tests/test_slicing.py` (nuovo), `tests/test_outbound_canaries.py`.

**Interfaces:**
- Consumes: `specdoc.SliceEntry`, `slice_deps` (Task 1); `ghqueue.submit`, `ghqueue.result`, `ghqueue.peek`, `ghqueue.foreign`, `boardtoken.status`; `outbound.KINDS["parent_close"]` (Task 4).
- Produces:
  - `PLAN_PREFIX = "slice_plan:"`, `OF_PREFIX = "slice_of:"`; lo schema della decisione 4;
  - `PlanResult(outcome: str, queued: int, removed: tuple[tuple[int, int | None], ...], fallback: tuple[int, ...])`, con `outcome` tra `off`, `queued`, `not_mother`;
  - `plan_slices(conn, state, cfg, work_row, *, spec_path: str, entries: list[SliceEntry], now, session=None) -> PlanResult`. `not_mother` se c'è `slice_of:` per il lavoro. Altrimenti, in un `db.tx` (decisione 21): per ogni k la voce `issue` (decisione 5) e la scrittura di `slice_plan:`. Se la prima `submit` dà `off`, o `skipped` senza `problems`, niente in `meta` e `off`. Unisce con un piano già scritto (decisione 14): `removed` = le k oltre il nuovo n, con il numero se noto;
  - `advance(conn, state, cfg, repo_key: str, *, now, session=None) -> int`: le voci messe in coda (decisioni 6 e 8), solo per i piani non `complete`; aggiorna `issues`, `failed`, `linked`, `blocked`, `complete`; poi il passo della chiusura (decisione 8) e `close_sent`;
  - `SliceTarget(issue: int | None, parent: int, k: int, n: int, state: str)`, con `state` tra `ready`, `pending`, `fallback`;
  - `pr_target(conn, state, cfg, work_row) -> SliceTarget | None` (decisione 7: prima la coda spenta e il repo `foreign` (`fallback`), poi `pending` solo con la voce `issue` della fetta 1 o la `sub_issue` (N, S1) `pending`; `fallback` in tutti gli altri casi senza S1 pronta, anche con `meta` illeggibile; per k > 1 sempre `ready` se `slice_of:` conosce la madre; `None` solo fuori dalle fette);
  - `pending_cards(conn, repo_key: str) -> list[tuple[int, int, int]]` (lavoro madre, N, Sk per le Sk collegate senza scheda) e `mark_cards(conn, work_id: int, ks: list[int]) -> None` (chiave `cards` del piano);
  - `record_slice_of(conn, work_id: int, *, mother: int | None, k: int | None, n: int | None, deps: tuple[int, ...]) -> None`;
  - `record_plan_from_github(conn, work_row, *, n: int, issues: dict[int, int], deps: dict[int, tuple[int, ...]] | None, spec: str | None) -> None` (decisione 18);
  - `slice_info(conn, work_row) -> dict | None` (`{"slice_of", "depends_on"}` della decisione 15; `None` fuori dalle fette e con `meta` illeggibile).

**Sicurezza:** titoli non fidati (Review Focus 3); nessuna chiamata di rete (`slicing` non importa `ghops`, `ghcli` né `boards`).

- [ ] **Step 1: test che falliscono.** `test_plan_queues_one_issue_per_slice` (n = 3: tre voci `issue` del lavoro madre, `slot` `fetta 1`..`fetta 3`, titolo `A (fetta 1/3)`, corpo con `tollgate: fetta 1/3 di #N`); `test_plan_off_without_token` (`off`, `meta` vuota); `test_plan_slices_is_atomic` (la terza `submit` solleva: nessuna voce e nessun `slice_plan:`); `test_title_fallback_when_rejected` (un titolo con un percorso di casa: la voce in coda ha `Fetta 2 di 3`, il titolo vero non è in nessuna riga di `gh_queue` né negli eventi, la k è in `fallback`, una nuova approvazione non registra un altro `sync` rifiutato); `test_title_truncated_to_256`; `test_advance_links_and_blocks` (dopo `done` finte delle tre `issue` con numeri 11, 12, 13: `sub_issue` (N, 11), (N, 12), (N, 13); con la catena `blocked_by` (13, 12) e nessun `blocked_by` verso 11); `test_advance_waits_for_numbers` (solo la fetta 1 `done`: un `sub_issue`, nessun `blocked_by`); `test_advance_marks_failed_without_number` (voce `done` con `FOREIGN_RESULT`, voce `abandoned`: la k va in `failed`, nessun `sub_issue`, nessuna riprova); `test_advance_is_quiet_when_nothing_changes` (seconda chiamata: 0 voci, `meta` non riscritta); `test_complete_plan_not_reread` (un piano `complete`: nessuna lettura di `gh_queue` per lui); `test_reapprove_merge` (n da 4 a 3: `removed` = `((4, S4),)`, nessuna voce nuova; n da 3 a 4: una voce nuova per la fetta 4 sola); `test_pr_target_states` (`pending`, `ready`, i cinque `fallback` della decisione 7 compreso `meta` illeggibile, lo spento che vince su voci `pending`, fetta k > 1, nessuna chiave → `None`); `test_failed_slice_recovers_after_retry`; `test_pending_cards`; `test_record_plan_from_github` (ogni campo della decisione 18, `n` massimo fra righe diverse); `test_bad_meta_is_db_error_for_writers`; `test_slicing_canaries` in `tests/test_outbound_canaries.py` (`COVERED_PRODUCERS` prende `tollgate_core/slicing.py`; titoli con i canarini del file: niente fuori dal campo `title` difeso; corpo con soli testo fisso e numeri).
- [ ] **Step 2:** FAIL. **Step 3:** le firme. **Step 4:** PASS; `tests/run` verde (compreso `test_submit_callers_are_covered`).
- [ ] **Step 5: commit** «tollgate C5: il produttore delle fette».

### Task 6: `approve spec`, `refresh` e `board sync` chiamano il produttore

**Files:** Modify `bin/tollgate_flow/l2acts.py` (`approve_spec`), `bin/tollgate_core/boards.py` (`refresh`, le schede delle fette), `bin/tollgate_core/board_cli.py` (`sync`), `bin/tollgate_core/cli.py` (passa la cartella a `board sync`). Test `tests/test_l2acts.py`, `tests/test_boards.py`, `tests/test_board_cli.py`, `tests/test_cli.py`.

**Interfaces:** Consumes `slicing.plan_slices`, `slicing.advance`, `slicing.pending_cards`, `slicing.mark_cards` (Task 5), `specdoc.slice_entries` (Task 1).
- `approve_spec` legge le voci con `slice_entries` **prima** di scrivere l'approvazione; un `SliceFormatError` è un `Refused` con il motivo e la riga «correggi `## Fette previste` e rilancia `audit prepare`». Dopo `set_phase`, con più fette, chiama `plan_slices`; un'eccezione diventa la riga «sotto-issue non messe in coda: <motivo>» più il testo di `_issue_proposal` (decisione 21). Con `off` resta il testo di `_issue_proposal` di oggi. Con `queued` il testo dice: «sotto-issue delle fette in coda: n (le crea tollgate su GitHub; `/tollgate:board status` per vederle). Dopo il merge di questa fetta avvia ogni altra fetta con il comando qui sotto, al posto di #<numero> la sua sotto-issue (i numeri li trovi sotto l'issue #N)», seguito dal comando `/tollgate:start #<numero> --spec "<path>"` **dentro il recinto marcato come dato** (come oggi), più le righe `removed`. Con `not_mother`: «fette già pianificate dalla madre: questo lavoro è una fetta».
- `boards.refresh` chiama `slicing.advance` dopo `board_on` e prima dell'uscita «nessun evento nuovo», e poi, con `[board] project_board` acceso, per ogni riga di `pending_cards` `submit_card(..., work_issue=N, target_issue=Sk, values={Status: Da fare})` e `mark_cards` (decisione 19). Un'eccezione di questo passo va in `board-errors.log` come le altre e non ferma il giro.
- `board_cli.sync(state, cwd, *, out, err) -> int`: con un repo nella cartella corrente (`_align_repo`), `advance`, poi `ghdrain.drain(..., force=True)` sempre, poi di nuovo `advance` e uno svuotamento finché l'`advance` dopo lo svuotamento mette in coda qualcosa, al più tre svuotamenti; fuori da un repo solo lo svuotamento, come oggi, con la riga «fuori da un repo: fette non controllate». `cli.py` passa la cartella.

**Sicurezza:** titoli e percorso della spec solo dentro il recinto del messaggio (Review Focus 3); un errore del produttore o di `advance` non rompe `approve spec` né l'hook.

- [ ] **Step 1: test che falliscono.** `test_approve_three_slices_queues_issues` (con token di prova: tre voci `issue`, il messaggio senza la proposta a testo); `test_three_slices_propose_issues_and_start_spec` (il test esistente, senza token, resta uguale); `test_approve_refuses_bad_dependencies` (nessun `spec-approval.md` scritto, fase invariata); `test_approve_on_spec_started_work_plans_nothing` (lavoro con `slice_of:` a madre nulla); `test_reapprove_keeps_issues_adds_new_lists_removed`; `test_approve_survives_planner_error` (`plan_slices` solleva: atto riuscito, fase `plan`, avviso e proposta a testo); `test_approve_message_has_no_titles_outside_fence` (titoli e percorso della spec solo dentro il recinto); `test_refresh_advances_without_new_events` (nessun evento nuovo, una `issue` diventata `done`: la `sub_issue` va in coda); `test_refresh_advance_error_is_logged`; `test_refresh_queues_slice_cards` (con `project_board`: `Status` `Da fare` per Sk; senza: niente); `test_board_sync_creates_and_links_in_one_run` (con `fakegh`: dopo un solo `board sync` S1..S3 create e collegate); `test_board_sync_outside_repo`; `test_adopted_mother_does_not_queue_slice_cards`.
- [ ] **Step 2:** FAIL. **Step 3:** le modifiche. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: approve spec crea le sotto-issue attraverso la coda».

### Task 7: La madre chiusa da tollgate

**Files:** Modify `bin/tollgate_core/slicing.py` (`advance`). Test `tests/test_slicing.py`, `tests/test_sync.py` (dal comando vero `sync`).

**Interfaces:** `advance` mette in coda `parent_close` dalla decisione 8: per ogni lavoro del repo con `slice_plan:` (child = S1 se nota) o `slice_of:` con la madre nota (child = l'issue del lavoro), in fase `closed` con un evento `merge_detected`, una sola volta per lavoro (`close_sent` nella sua chiave), anche con il piano della madre `complete` o assente su quella macchina. `prstate.detect` non cambia.

**Sicurezza:** la madre mai chiusa prima che tutte le n fette lo siano (Review Focus 1); un lavoro abbandonato non mette voci.

- [ ] **Step 1: test che falliscono.** `test_merge_of_last_slice_queues_parent_close` (lavoro con `slice_of:` k = 3 chiuso con `merge_detected`: voce `parent_close` (N, Sk, 3) con `issue` = Sk); `test_merge_of_mother_queues_parent_close` (fetta 1 con S1 noto); `test_merge_of_slice_without_s1_queues_nothing`; `test_abandoned_slice_queues_nothing` (chiuso senza `merge_detected`); `test_parent_close_queued_after_queue_was_off` (merge rilevato con la coda spenta, poi il token torna: al primo `advance` la voce c'è); `test_parent_close_after_second_merge_closes` (dal comando `sync` con `fakegh`, poi `board sync`: due fette unite in ordine, la madre si chiude solo dopo la seconda); `test_parallel_slices_merged_out_of_order_close_mother` (`3. C (dopo 1)`, merge in ordine 1, 3, 2: la madre si chiude dopo la 2); `test_parent_close_for_slice_without_local_plan_queued_once` (solo `slice_of:`, due `advance`: una voce).
- [ ] **Step 2:** FAIL. **Step 3:** la modifica. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: la madre si chiude dopo il merge dell'ultima fetta».

### Task 8: La PR della fetta: `Closes #S1` e il campo `slice`

**Files:** Modify `bin/tollgate_analysis/prblock.py`, `bin/tollgate_analysis/prbody.py`, `bin/tollgate_flow/openpr.py` (`facts`, `_open`). Test `tests/test_prblock.py`, `tests/test_prbody.py`, `tests/test_openpr.py`, `tests/test_finishcheck.py`.

**Interfaces:** `prblock.FIELDS` prende `slice` in fondo; `DEFAULTS["slice"] = None`; `build` copia i valori di `DEFAULTS` senza `list()` su `None`. `prbody.render(..., closes: int | None = None)`: la prima riga è `Closes #<closes>` se dato, altrimenti `Closes #<issue>`. `openpr._open`, in quest'ordine: `slicing.advance` per il repo del lavoro; `slicing.pr_target`; con `pending` rifiuta con il messaggio della decisione 7; con `fallback` scrive `Closes #N` e l'avviso «sotto-issue della fetta 1 non disponibile: la PR chiude l'issue #N»; un errore di `advance` è un avviso; con `ready` per la fetta 1 controlla la versione del gate del ramo predefinito (`prereq.gate_status`) e, se diversa da `VERSION`, aggiunge l'avviso di `start` («lancia /tollgate:init --update»). `openpr.facts` scrive `slice` con `ready`, altrimenti `None`.

- [ ] **Step 1: test che falliscono.** `test_fields_order_with_slice` (il test d'ordine esistente prende `slice` in fondo); `test_slice_defaults_to_null`; `test_render_closes_other_issue`; `test_open_pr_slice_one_closes_sub_issue` (corpo `Closes #S1`, blocco con `slice`); `test_open_pr_refuses_while_s1_pending`; `test_open_pr_falls_back_when_queue_off_now` (token tolto dopo l'approvazione); `test_open_pr_falls_back_on_foreign_repo`; `test_open_pr_falls_back_on_failed_issue`; `test_open_pr_falls_back_on_abandoned_link`; `test_open_pr_off_closes_mother` (mai pianificato: `Closes #N`, `slice` `null`); `test_open_pr_warns_old_gate_for_slice_pr`; `test_open_pr_advance_error_is_a_warning`; `test_finish_check_block_has_slice`.

**Sicurezza (Task 8):** il blocco JSON prende solo numeri in `slice`; nessun titolo nel corpo della PR oltre quelli di oggi.
- [ ] **Step 2:** FAIL. **Step 3:** le modifiche. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: la PR della fetta 1 chiude la sua sotto-issue».

### Task 9: Il gate legge la madre, versione 0.3.0

**Files:** Modify `bin/tollgate_gate/github.py`, `bin/tollgate_gate/model.py`, `bin/tollgate_gate/verdict.py`, `bin/tollgate_gate/evaluate.py` (`issue`, `waiver_issue`), `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json`. Test `tests/test_gate_evaluate.py`, `tests/test_gate_github.py`, `tests/test_criteria_p4.py` (`verdict`), i test che fissano la versione corrente (`tests/test_b1_scripts.py`, `tests/test_p5_scripts.py`, `tests/test_gate_evaluate.py`: cambia solo dove `0.2.0` è la versione corrente, non dove è storia).

**Interfaces:** `github.parent(state, cwd, slug: str, n: int) -> int | None` (`GET repos/{slug}/issues/{n}/parent`; 404 → `None`; altro stato → `GhError`). `model.GateInputs` prende `closes_issue: IssueFacts | None = None` e `closes_parent: int | None = None`. `verdict` li legge solo su un ramo `tg/N` con «Closes #S», S ≠ N, e il blocco con `slice`. `evaluate.issue`: la regola della decisione 10, voci rosse `slice_mismatch` e `slice_not_child` nella famiglia `issue`, con i testi della decisione 10; `closes_mismatch` resta per una PR senza `slice`. `evaluate.Context.waiver_issue` accetta `closes` = `slice.issue` quando la regola vale. `VERSION = "0.3.0"` e `plugin.json` `0.3.0`.

**Sicurezza:** un blocco che mente (`test_slice_pr_red_when_block_lies`); l'issue di un altro lavoro (`test_slice_pr_red_when_not_child`); un'issue chiusa o una PR al posto della sotto-issue.

- [ ] **Step 1: test che falliscono.** `test_slice_pr_green_when_child_of_branch_issue`; `test_slice_pr_red_when_not_child` (`closes_parent` diverso o `None`); `test_slice_pr_red_when_block_lies` (`slice.issue` ≠ «Closes», `slice.parent` ≠ N); `test_slice_pr_red_when_child_closed_or_pr`; `test_slice_pr_keeps_branch_issue_waivers` (deroghe e livello minimo dall'issue N); `test_tg_branch_with_other_closed_issue_is_red_and_no_waivers` (il test esistente resta uguale: senza `slice` è rosso); `test_github_parent_404_is_none`; `test_verdict_reads_parent_only_for_slice_pr` (nel log di `fakegh` nessun `…/parent` per una PR normale); `test_version_is_0_3_0`.
- [ ] **Step 2:** FAIL. **Step 3:** le modifiche. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: il gate accetta la sotto-issue della fetta 1, versione 0.3.0».

### Task 10: La fetta riconosciuta da GitHub: `start --spec` e `adopt`

**Files:** Modify `bin/tollgate_flow/gh.py`, `bin/tollgate_flow/start.py` (`start`), `bin/tollgate_flow/adopt.py`; Create `bin/tollgate_flow/slicegh.py`. Test `tests/test_gh.py`, `tests/test_slicegh.py` (nuovo), `tests/test_start.py` (`StartSpecTest`), `tests/test_adopt.py`.

**Interfaces:**
- `gh.SubIssue(number: int, state: str, body: str, author: str | None)`; `gh.sub_issues(state, cwd, n: int) -> list[SubIssue]` (`gh api repos/{slug}/issues/{n}/sub_issues --paginate`; un errore è `GhError`). `gh.Issue` legge già `author_association`.
- `slicegh.Recognition(status: str, mother: int | None, k: int | None, n: int | None, siblings: dict[int, gh.SubIssue])`, `status` fra `slice`, `no_line`, `not_owner`, `no_children`, `not_listed`; `slicegh.recognize(state, main, issue: gh.Issue, owner: str) -> Recognition` (decisione 11; `GhError` se GitHub non risponde); `slicegh.children(state, main, n: int, owner: str) -> dict[int, gh.SubIssue]` (le sotto-issue di tollgate di N, per numero di fetta).
- In `start`, dopo `gh.issue` e solo con `--spec`: con la coda spenta niente letture e la nota; altrimenti `recognize`, le regole della decisione 11 (rifiuti con `_refuse`, avvisi tra le note), e dopo `_create` `slicing.record_slice_of` (sempre).
- In `adopt`, dopo `gh.issue` e con la coda accesa: `recognize`; con `slice`, `record_slice_of`; altrimenti, se `children` della sua issue non è vuoto, `slicing.record_plan_from_github` (decisione 18). Con `spec_own` falso e nessuna fetta riconosciuta, `slice_of:` a madre nulla. Un errore di GitHub qui è un avviso: l'adozione non cambia esito.

**Sicurezza:** la riga del corpo conta solo con l'autore proprietario del repo (un'issue scritta da altri non si spaccia per fetta); nessun titolo letto da GitHub finisce in un comando.

- [ ] **Step 1: test che falliscono.** `test_recognize_slice`, `test_recognize_statuses` (uno per ciascuno dei cinque stati); `test_start_spec_refuses_open_dependency` (il messaggio nomina la fetta j e #Sj); `test_start_spec_accepts_closed_dependencies`; `test_start_spec_works_without_local_plan`; `test_start_spec_finds_mother_after_reapproval_by_later_slice` (approvazione corrente in `reviews/<S2>/`: la madre resta N); `test_start_spec_refuses_slice_one`; `test_start_spec_refuses_issue_not_a_slice`; `test_start_spec_warns_without_sub_issues` (avviso, lavoro creato, `slice_of:` con madre nulla); `test_start_spec_missing_dependency_issue` (S2 mai creata, fetta 3 dopo 2: avviso e avanti); `test_start_spec_warns_on_unreadable_spec`; `test_start_spec_refuses_when_github_fails`; `test_start_spec_slice_with_abandoned_link` (`not_listed`: rifiuto con il testo della decisione 11); `test_start_spec_not_owner_warns`; `test_start_spec_off_skips_dependency_check` (nessuna lettura nel log di `fakegh`, nota, `slice_of:` a madre nulla); `test_adopt_off_reads_nothing`; `test_adopt_foreign_approval_records_null_slice_of`; `test_start_spec_records_slice_of`; `test_adopt_records_slice_of`; `test_adopt_rebuilds_plan_of_mother`; `test_adopt_github_error_is_a_warning`.
- [ ] **Step 2:** FAIL. **Step 3:** le modifiche. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: start --spec rifiuta una fetta con una dipendenza non unita, adopt riconosce le fette».

### Task 11: La fotografia con le dipendenze

**Files:** Modify `bin/tollgate_core/snapshot.py` (`work_summary`). Test `tests/test_snapshot.py`.

**Interfaces:** `work_summary` prende `slice_of` e `depends_on` da `slicing.slice_info` (decisione 15; `None` dà `slice_of` `null` e `depends_on` `[]`). `KEYS` di `tests/test_snapshot.py` prende i due nomi. `boards.py:318` usa `work_summary` e non cambia.

- [ ] **Step 1: test che falliscono.** `test_snapshot_shape` (con i due campi); `test_snapshot_slice_fields` (madre con `plan`, fetta k > 1, fetta non riconosciuta, lavoro senza fette); `test_snapshot_bad_slice_meta_does_not_break`; `test_snapshot_version_unchanged`.
- [ ] **Step 2:** FAIL. **Step 3:** la modifica. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: la fotografia dice da quali fette dipende un lavoro».

### Task 12: Pagine d'uso, testi per il modello, revisione 41

**Files:** Modify `docs/uso/bacheche.md` (sotto-issue, dipendenze, schede delle fette in `Da fare` alla riga `:90`, madre chiusa, S22), `docs/uso/comandi.md` (`start --spec` con le dipendenze, la fetta 1 e la coda spenta; la regola mista e la numerazione 1..n in `approve spec`, `approve spec` con le sotto-issue, `board sync` con le fette), `docs/uso/gestionale.md` (`:71`, i due campi; la fotografia mostra solo i lavori aperti, quindi `plan` della madre sparisce dopo il suo merge), `docs/uso/limiti.md` (madre aperta se nessun comando vede il merge o se una fetta si chiude dopo l'ultimo merge; madre chiusa a mano: la PR della fetta 1 è rossa per `issue_invalid`; dipendenze tolte che restano; titoli vecchi dopo una rinumerazione; sotto-issue chiusa a mano che conta come unita; fette create a mano senza controllo delle dipendenze; S1 aperta dopo il ripiego a `Closes #N`; fette nuove da una riapprovazione fatta da una fetta; una k in `failed` rimessa in coda dopo che il piano è completo non si collega da sola; `GET …/parent` non provato con il `GITHUB_TOKEN`), `docs/uso/emergenze-e-aggiornamenti.md` (0.3.0 e `init --update`), `skills/approve/SKILL.md` e `skills/start/SKILL.md` (i testi nuovi), `agents/spec-adversary.md` (la forma `(dopo …)` con la regola mista della decisione 2 e la numerazione obbligatoria), `evals/_kit/` solo se il caso `e3-start-spec` dipende da un testo che cambia, la spec del nucleo (revisione 41: sezioni 5, 6.1, 9.2, 10, 12.2, 18.1, la riga della versione), il progetto di C (note datate in 4.2, 5, 8 e 12 sulla forma delle dipendenze e sulle decisioni 1, 7, 8, 10, 11, 19), il piano principale (stato in testa, riga C5, sezione 3, voci della sezione 8 chiuse). Test `tests/test_docs.py`.

- [ ] **Step 1: test che falliscono** in `tests/test_docs.py`: `test_slices_page_mentions_dependency_form` (`bacheche.md` e `comandi.md` hanno `(dopo `); `test_spec_adversary_knows_dependency_form`; `test_version_in_docs_matches` (la versione delle pagine d'uso che la citano come corrente è `0.3.0`).
- [ ] **Step 2:** FAIL. **Step 3:** i testi. **Step 4:** PASS; `tests/run` verde.
- [ ] **Step 5: commit** «tollgate C5: pagine d'uso, testi per il modello, revisione 41 della spec».

---

## Copertura

**Progetto, sezione 5.**

| Punto | Task | Rinvio e motivo |
|---|---|---|
| Le fette si leggono da `## Fette previste`, con le dipendenze | 1 | |
| Si crea dopo `approve spec` di un lavoro grande | 6 | |
| La madre è l'issue da cui è partito il lavoro, aperta fino al merge dell'ultima fetta | 7, 4 (decisioni 1, 8) | |
| Una sotto-issue per ogni fetta da 1 a n | 5, 6 | |
| La PR della fetta 1 chiude la sua sotto-issue, non la madre; chi costruisce controlla il gate e il blocco JSON | 8, 9 | |
| La madre la chiude tollgate quando tutte le sotto-issue sono chiuse | 4, 7 | |
| Autorizzazione: il sì della taglia grande, una per tutte le fette | 6 (nessun `approve effect` in più) | |
| Titoli non fidati, come dato | 5 (canarini), 6 | |
| Le fette dalla 2 dopo il merge della fetta 1 | già nel nucleo (`_slice`: la spec deve stare sul ramo predefinito), 10 | |
| `start --spec` rifiuta una fetta con una dipendenza non unita e dice quale | 10 | |
| Due fette senza dipendenze aperte in parallelo | 10 (il controllo guarda solo le dipendenze) | |
| Una spec senza dipendenze: ogni fetta dopo la precedente | 1 | |

**Progetto, altre sezioni.**

| Punto | Task | Rinvio e motivo |
|---|---|---|
| 3.1 la riga «grande» | invariata | |
| 4.2 la bacheca di progetto mostra madre e sotto-issue | 6 (decisione 19); `Fette` della bacheca principale già da C4b | |
| 7 la lista «non va mai» | 5 (canarini), 4 | |
| 8 lo spento | 5, 6, 8, 10 | |
| 8 «le fette create a mano restano a C5» | 10 (decisione 11: avviso, nessun controllo delle dipendenze; nessuna sotto-issue creata per loro) | |
| 8 più computer | 10 (decisione 18: `adopt`; decisione 11: `start --spec` da GitHub) | |
| 10 fotografia con le dipendenze | 11 | |
| 12 la forma delle dipendenze a chi costruisce | 1 (decisione 2) | |
| 12 e piano principale (rischi): API delle sotto-issue non disponibili per l'account | 5, 8 (decisione 7: voce `sub_issue` `abandoned` → `Closes #N`), 10 (avviso) | |
| 13 test senza rete | tutti | la prova dal vivo è di C6 |
| 14 vincoli | Global Constraints | |

**Piano principale, riga C5.**

| Voce | Task |
|---|---|
| Dipendenze in `## Fette previste` (forma `3. Titolo (dopo 1, 2)`) | 1 |
| Dopo `approve spec <n>` con n > 1 le sotto-issue 1..n con le dipendenze, attraverso la coda | 5, 6 |
| La madre aperta fino all'ultima fetta e chiusa da tollgate | 4, 7 |
| `prbody` con `Closes #<sotto-issue>` e il gate che legge il blocco JSON | 8, 9 |
| `start --spec` che rifiuta una dipendenza non unita e dice quale | 10 |
| Il campo `depends_on` della fotografia | 11 (con `slice_of`, decisione 15) |
| Test senza rete; revisione finale chiusa | tutti; istruzioni d'esecuzione |

**Piano principale, sezione 8, voci per C5.**

| Voce | Task | Rinvio e motivo |
|---|---|---|
| `plan` in due transazioni (riga 160) | 2 | |
| S22 e il doppione (riga 178) | decisione 12, 12 (pagina) | nessun codice: il doppione non è collegato e non conta |
| `KINDS` non si copia con `deepcopy` (riga 182) | 4 (vincolo) | |
| `field_value` senza `_own_repo` (riga 198) | 4 | |
| Cache di `RepoCounts` (riga 199) | | **rinviata a C6**: C5 non chiama `repo_counts` |
| `Reply.errors` da un corpo REST (riga 203) | 4 | |
| `claim_board` e i tipi d'errore (riga 230, M1) | 2 | |
| `HOLD_WHILE_PENDING` con un tipo che elenca sé stesso (riga 235) | 4 | |
| Docstring di `ghops.align` (riga 239) e di `_repo_card` (triage di C4b-2, riga 22) | 4 | |

**Lezioni di C4b** (nelle istruzioni d'esecuzione): conferma `si` (Task 2); il resto sta in `2026-12-10-tollgate-c5-esecuzione.md`.

## Cosa prepara l'utente

**Prima dell'esecuzione: niente.** Il token delle bacheche è già nel file da C4a.

**Dopo il merge e l'aggiornamento del plugin**, una volta per ogni repo con tollgate: in quel repo lancia `/tollgate:init --update`. Tollgate prepara un ramo `tollgate-config/0.3.0` con il gate nuovo; apri la PR, aspetta che i controlli siano verdi e uniscila. Finché un repo non è aggiornato, `/tollgate:start` lo ricorda; la PR della prima fetta di un lavoro grande in quel repo sarebbe rossa.

**Per scrivere una spec con più fette:** nella sezione `## Fette previste` scrivi le fette numerate da 1, una per riga. Se una fetta deve aspettare altre fette, aggiungi in fondo alla riga `(dopo 2)` o `(dopo 1, 3)`. Senza nessuna parentesi ogni fetta aspetta la precedente. **Attenzione:** appena scrivi una parentesi `(dopo …)` in una riga, le righe senza parentesi aspettano solo la fetta 1; se vuoi una catena, scrivi la parentesi su tutte. Le fette vanno numerate 1, 2, 3… in ordine (non `1.` ripetuto).

## Fermate previste

Ogni fermata: `Fermata aperta: <caso>`, una domanda diretta con `AskUserQuestion` (2-4 frasi semplici, strade con il costo, consiglio), `Fermata chiusa: <caso> — <risposta>`. Le stesse sei di C4a e C4b: `ambiente`, `perimetro`, `piano rotto`, `scelta`, `merge`, `worktree`. I testi stanno in `2026-12-10-tollgate-c5-esecuzione.md`.

- **`merge`**: «Il piano a fette è pronto e controllato. Se unisco, quando aggiorni il plugin tollgate crea da sé le sotto-issue dei lavori grandi. Ogni repo va aggiornato una volta con `/tollgate:init --update`, altrimenti la PR della prima fetta di un lavoro grande lì è rossa. Le scritture nuove non sono ancora state provate su GitHub vero: se una non va, resta ferma in coda senza toccare i tuoi dati. (1) Sì, unisci: gratis. (2) Prima voglio vedere una cosa: gratis, il merge aspetta. (3) No: gratis, il lavoro resta sul ramo.» Consiglio: la 1.

## Costo e tempi

Nessuna spesa in denaro: tutto gira nell'abbonamento, come C4a e C4b. Una corsa della suite dura 1,5-3 ore; le tre corse finali circa 5 ore. Una sessione, 12 task (uno di documenti): circa 30-40 subagenti, circa 14-18 corse della suite comprese le tre finali, 3-4 giorni, più le fermate `merge` e `worktree`.

## Revisione del piano

| Giro | Revisore | Verdetto | Critical | Important | Minor | Cosa è cambiato |
|---|---|---|---|---|---|---|
| 1 | Fable | Non pronto | 1 | 11 | 11 | C1: `open-pr` aspetta solo le voci `pending`, ogni altro caso torna a `Closes #N` (decisione 7). I1: `board sync` con la cartella e il ciclo `advance` → svuotamento. I2: la chiusura della madre la mette in coda `advance` dallo stato locale, `prstate.detect` non cambia. I3: la fetta si riconosce da GitHub (`slicegh.recognize`). I4: `slice_of:` scritto sempre. I5: regola unica per `(dopo`. I6: schema di `slice_plan:`, identità per numero. I7: decisione 19, schede delle fette. I8: righe in Copertura. I9: decisione 18, `adopt`. I10, I11: decisioni 21 e 11. Minori M1-M11 tutti corretti (M2 decisione 15 e lettori che danno `None`; M3 `complete`; M4 `limiti.md`; M5 rifiuto della fetta 1; M6 avviso di `open-pr`; M7 recinto; M8 Mappa; M9 tabella; M10 ripiego in `fallback`; M11 decisione 5). |
| 2 | Fable | Non pronto | 0 | 4 | 11 | I-1: con la coda spenta `start --spec` e `adopt` non leggono GitHub (decisione 11, Global Constraints). I-2: `close_sent` nella chiave di ogni lavoro, `complete` solo per creazione e collegamenti, fette unite in qualunque ordine (decisioni 4 e 8, Task 7). I-3: `record_plan_from_github` campo per campo, `cards` nello schema (decisione 18). I-4: `slicegh.Recognition` con cinque stati e il testo del rifiuto `not_listed`. Minori m1-m11 corretti (precedenza dello spento in `pr_target`, schede solo da `boards`, rimandi, regola mista per l'utente, numerazione anche a coda spenta, costo della decisione 16, `failed` riletto, S1 dopo il ripiego, righe Sicurezza, ciclo di `board sync`, fotografia). |
