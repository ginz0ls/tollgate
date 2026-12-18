# tollgate C6 — Storia, prova vera e chiusura di C: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** portare sulle bacheche i lavori già fatti con un comando ripetibile che non inventa niente (C6a), poi provare C dal vivo su un repo di prova privato e chiudere C (C6b).

**Architecture:** C6 è in **due parti**, scelta dell'utente del 18/12/2026, con due sessioni, due rami e due merge. **C6a** (Task 1-9): il comando `tollgate board history` legge il repo (registri in `docs/sdd/`, commit di unione, PR unite con il blocco di tollgate). Riconosce i lavori passati con regole scritte e mette in coda le schede con i produttori che già esistono (`boards`). Nella stessa parte si chiudono le voci della sezione 8 del piano principale che aspettano C6, ed entrano il profilo `c6` della guardia e lo script della prova. **C6b** (Task 10-13): il controller crea il repo di prova e fa girare tre lavori veri (piccolo, medio, grande con tre fette e l'audit a lenti), una caduta simulata di GitHub, un'issue chiusa a mano, una domanda dal vivo con l'utente e il recupero della storia. Poi recupera la storia di tollgate stesso e chiude C.

**Tech Stack:** Python ≥ 3.11 con la sola libreria standard; `unittest`; `tests/fakegh.py` come `gh` dei test; `gh` e `claude` veri solo in C6b, dal controller e dalla guardia.

**Spec:** progetto di C `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md` (sezioni 9 e 13, scelte del 18/12/2026), piano principale `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` (riga C6, sezioni 3, 5, 7.12 e 8), spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (revisione 42; C6a scrive la 43, C6b la 44).

---

## Fatti verificati

Ogni fatto qui sotto è stato letto su `main` a `feb5c3d` oppure in una pagina ufficiale letta con WebFetch il 18/12/2026. Un nome del piano vale solo se il codice lo conferma: vale la regola 1 del piano principale.

### Coda, filtro e schede

| Fatto | Fonte |
|---|---|
| `ghqueue.submit(conn, state, cfg, kind, repo_key, issue, payload, *, work, now, session=None, not_before=None) -> SubmitResult(outcome, key, problems)` è l'unico ingresso della coda. Senza token presente, o con `board.enabled` falso, dà `off` | `bin/tollgate_core/ghqueue.py:196-235` |
| `item_key` = `kind\|repo_key\|<issue o 0>\|` seguito dai valori dei `key_fields`; un campo assente vale `""` | `bin/tollgate_core/ghqueue.py:113-119` |
| `_enqueue`: con lo stesso payload, in qualunque stato, dà `kept` e non scrive niente; con `keep` dà sempre `kept` | `bin/tollgate_core/ghqueue.py:148-175` |
| Tipo `draft`: campi `project`, `title`, `body`; chiave `("project",)`; `replace`. Nessun produttore lo usa | `bin/tollgate_analysis/outbound.py:69` |
| `field_value`: chiave `("project", "target", "issue", "field")`; `target` è `issue` oppure `draft`; `issue` serve solo con `issue` | `bin/tollgate_analysis/outbound.py:71-73, 98` |
| Per un valore su una bozza lo svuotatore calcola `ref_key = item_key("draft", repo_key, issue, {"project": …})`. Due bozze dello stesso repo con issue 0 avrebbero quindi la stessa chiave | `bin/tollgate_core/ghdrain.py:345-349` |
| `ghops.upsert_draft` cerca la bozza dal marcatore `<!-- tollgate:draft:<16 hex> -->` e adotta solo una bozza il cui `creator.login` è il viewer del client `board` | `bin/tollgate_core/ghops.py:139-145, 496-500` |
| `ghops.set_field` aggiunge l'issue al Project se manca (`AddItem` è idempotente). Crea Project e campo se mancano. Il controllo dell'account `_own_repo` vale per la bacheca del repo e per la principale con `target` `issue` | `bin/tollgate_core/ghops.py:538-580` |
| `boards.submit_card(conn, state, cfg, repo_key, work_issue, target_issue, values, *, work, now, progress=None, session=None)` mette in coda una voce `field_value` per campo. Accetta `work=None` | `bin/tollgate_core/boards.py:435-447` |
| `boardview.project_title(repo)` = `<repo> · tollgate`; `COLUMNS` va da «Da fare» a «Fatto»; `WORK_FIELDS` ha 11 campi; `NONE_LABEL` = `—`; `pr_label(n, "closed", "merged")` = `#n unita` | `bin/tollgate_analysis/boardview.py:21-60, 182-189` |
| `COVERED_PRODUCERS = ("tollgate_core/boards.py", "tollgate_core/slicing.py")`. Un modulo che importa `ghqueue` deve stare in uno dei due elenchi. `board_cli.py` è tra i `QUEUE_READERS` e non può chiamare `submit` | `tests/test_outbound_canaries.py:39-46, 343-358` |
| Una scheda intera costa circa 26 chiamate a GitHub, 12 delle quali scritture. Lo svuotatore lascia 1 s tra due scritture e ha 120 s staccato, 600 s con `board sync` | `fatti-codice-recupero.md` (scratchpad della scrittura), `bin/tollgate_core/ghdrain.py:47-52` |
| Al primo giro `boards._round` salta i lavori chiusi: «sono del recupero (C6)» | `bin/tollgate_core/boards.py:835-836` |
| La fotografia mostra solo i lavori aperti | `bin/tollgate_core/snapshot.py:109` |
| `EVENT_TYPES` ha 39 tipi. Un tipo nuovo chiede anche la riga `**Tipi:**` della spec 18.4 (`test_spec_event_types_match_registry`) | `bin/tollgate_core/events.py:16-24` |

### Fette, gate, hook

| Fatto | Fonte |
|---|---|
| `slicing.advance` decodifica ogni piano del repo tre volte per hook (F3); il piano guasto lascia due righe di log a ogni hook | `bin/tollgate_core/slicing.py:333-337, 363-373, 521-527`; `bin/tollgate_core/boards.py:883-884, 897-898` |
| `slicing.record_plan_from_github(conn, work_row, *, n, issues, deps, spec)` dà `ValueError` se c'è già un piano locale | `bin/tollgate_core/slicing.py:573` |
| Il ramo `except` di `adopt` scrive `slice_of:` con la madre nulla | `bin/tollgate_flow/adopt.py:470-476` |
| `start._slice_of` chiama `git.text_at` senza `try` | `bin/tollgate_flow/start.py:395-429` |
| `github.parent(state, cwd, slug, n) -> int \| None`: un 404 dà `None`; senza `number` intero è un `GhError`. `evaluate.slice_child` confronta la madre solo per numero | `bin/tollgate_gate/github.py:164-175`; `bin/tollgate_gate/evaluate.py:59-68, 750-755` |
| `_asks_user` e `json_str` prendono la **prima** occorrenza di `"tool_name"` nel testo | `bin/tollgate_hooks/runner.py:32-33, 202-206`; `hooks/run:30-46` |
| `kick_notifier` non parte se l'unica voce `telegram` è illeggibile (F5) | `bin/tollgate_core/ghdrain.py:784-813` (F5 alle righe 797-799) |
| `fakegh._new_options` accetta qualunque colore | `tests/fakegh.py:627-640` |
| `ghops.repo_counts` non ha chiamanti; `_repo_id` ha già la cache | `bin/tollgate_core/ghops.py:315, 640` |
| `bacheche.md` mette `board notify-wait` tra i comandi che creano il DB senza condizione (M2) | `docs/uso/bacheche.md:578-580` |
| Versione 0.4.0, con i test `test_version_is_0_4_0` e `test_version_in_docs_matches` | `.claude-plugin/plugin.json`; `tests/test_manifest.py:94-108`; `tests/test_docs.py:513-520` |

### Stato, token, guardia, prova

| Fatto | Fonte |
|---|---|
| In modo di test il token si legge solo da `TOLLGATE_BOARD_TOKEN_FILE`, e mai dal percorso vero o da sotto la sua cartella. Telegram vero non risponde mai | `bin/tollgate_core/boardtoken.py:124-141`; `bin/tollgate_core/telegram.py:147-153` |
| Fuori dal modo di test `gh` è il primo del `PATH`; lo svuotatore staccato eredita l'ambiente | `bin/tollgate_core/ghcli.py:134-136, 139-151`; `bin/tollgate_core/ghdrain.py:438-489` |
| L'id della macchina sta nel DB: un altro stato appare come un altro computer | `bin/tollgate_core/boards.py:460-475, 561-584` |
| Classi d'errore: un'uscita 1 di `gh` senza stato HTTP è «rete assente», ferma lo svuotamento e non apre blocchi. Un'uscita 4, un 401 o un 403/429 aprono invece un blocco `auth` o `rate_limit` | `bin/tollgate_core/ghcli.py:337-359, 392-395`; `bin/tollgate_core/ghdrain.py:362-418` |
| Con GitHub giù `start` di un lavoro nuovo rifiuta | `bin/tollgate_flow/start.py:486-512` |
| La guardia ha i profili `script`, `flow`, `p5`, `c4`; i repo sono nel codice; `gitcheck` vale solo per `p5`; `make-wrapper` toglie `GH_TOKEN` | `spikes/gh-p4/ghguard.py:43-62, 372-390, 961-1006`; `spikes/gh-p4/ghwrap.py:54-95` |
| La sonda C4 mette un `gh` della guardia in testa al `PATH`, registra ciò che crea in `creati.json` e pulisce solo quello | `spikes/c4/probe.py:158-169, 857-946, 1061-1150` |
| Un lavoro «grande» è per forza L2 con `approve spec <n>`, n > 1, e con più fette fa l'audit a lenti (da 16 a `spec_audit_cycles` = 30 cicli) dopo una conferma con uscita 3 | `bin/tollgate_core/phases.py:13-17`; `bin/tollgate_flow/l2acts.py:120-133`; `bin/tollgate_core/config.py:74`; `skills/spec-audit/SKILL.md:29` |
| «Medio» = L1 con almeno 4 task o 2 aree, oppure un L2 a una fetta. «Piccolo» = L0, oppure L1 sotto quelle soglie. Un lavoro piccolo non ha scheda | `bin/tollgate_analysis/worksize.py:15-16, 45-57`; `docs/uso/bacheche.md:82, 271` |
| Le fette 2 e 3 partono con `/tollgate:start #M --spec <percorso>` dopo il merge della fetta prima. La madre si chiude con `parent_close` | `bin/tollgate_flow/l2acts.py:207-243` |
| Costi visti: L1 0,93 USD (sonnet); L2 a una fetta 19,55 USD (C2) e 23,64 USD (C3), con gli avversari a 9,53 USD | `docs/verifiche/2026-12-15-c3-prova-flusso.md`; piano principale, sezione 8, voce 9 |
| Il repo è «attivo» solo con `tollgate.toml` sul predefinito di `origin`; `start` rifiuta senza i file del gate | `hooks/run:170-199`; `bin/tollgate_flow/start.py:266-287` |
| `AskUserQuestion` non c'è con `claude -p`; nessuna prova ha mai prodotto `stop_asked`/`stop_answered` | `docs/verifiche/2026-11-20-c1-prova-flusso.md:60` |
| `scrub.py anonymize <cartella> <utente> <host>` non anonimizza i login né i nomi dei repo | `evals/scrub.py:227-252`; `docs/verifiche/2026-12-15-c3-prova-flusso.md:299-310` |

### La storia del repo di tollgate (inventario su `main`)

| Fatto | Fonte |
|---|---|
| 24 lavori uniti: 8 con un commit a due genitori (P0, P1, P2, C4a, C4b-1, C4b-2, C5, C3), 8 in avanti veloce (P3a, P3b, P3c, P4, P5, B1, B2, B3-bis), 8 in un solo commit (B3, B4-B8, C1, C2) | `git log --first-parent main` |
| Gli oggetti dei merge sono `merge <ramo>: …` (P0-P2) oppure `tollgate <sigla>: …`. Il prefisso `tollgate <sigla>:` lo portano anche centinaia di commit di piano | stesso comando |
| Gli squash hanno nel corpo la riga `Unione in un solo commit … del ramo <ramo> (<n> commit, <a>..<b>)` | `git show -s --format=%b 72ed64c` e gli altri sette |
| `docs/sdd/` ha 22 cartelle, tutte con `README.md`, `progress.md` e `final-review.md`. La riga 1 di `progress.md` è `# SDD ledger — plan: <percorso>`. P0 e P1 non hanno cartella | `ls docs/sdd/*/` |
| Nella testata del `README.md` (righe 1-6) ci sono lo SHA dopo «unito su `main`», la data in parole («3 novembre 2026», «1° novembre 2026») e il modo («fast-forward», «in un solo commit», «commit di merge»). La data manca per P2, P3a, P3b, P3c e P4 | `docs/sdd/*/README.md:1-6` |
| Nessun registro scrive il costo del lavoro | `docs/sdd/*/` |
| C4b-1 e C4b-2 rimandano allo stesso piano; `c4` è C4a; `b3bis` è B3-bis | `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/progress.md:1` e seguenti |
| In un repo che usa tollgate la PR di un lavoro ha il ramo `tg/<N>-<slug>`, la riga `Closes #<n>` e, per ultimo, il blocco `<!-- tollgate {…} -->` con `issue`, `level`, `slice`, `acts[].at`, `subagents.tokens` | `bin/tollgate_analysis/naming.py:7-24`; `prbody.py:53-77`; `prblock.py:11-59`; `prref.py:6-43` |
| Il blocco si legge con `prblock.parse(body)`, che prende l'ultimo blocco; il numero si legge con `prref.closes_issue` e `prref.issue_from_branch` | `bin/tollgate_analysis/prblock.py:45-59`; `bin/tollgate_analysis/prref.py` |

### Pagine ufficiali (WebFetch, 18/12/2026)

| Fatto | Pagina |
|---|---|
| L'elenco delle PR ha `merged_at` (null se non unita), non un booleano `merged`; massimo 100 per pagina | https://docs.github.com/en/rest/pulls/pulls |
| `GET /repos/{owner}/{repo}/issues/{issue_number}/parent`: nello schema la risposta ha `repository_url` obbligatorio. La pagina non mostra un esempio con i valori | https://docs.github.com/en/rest/issues/sub-issues |
| L'enum `ProjectV2SingleSelectFieldOptionColor` ha otto valori: `BLUE`, `GRAY`, `GREEN`, `ORANGE`, `PINK`, `PURPLE`, `RED`, `YELLOW` | https://docs.github.com/en/graphql/reference/projects |
| `deleteIssue` esiste solo in GraphQL, per il proprietario. Per `deleteProjectV2` lo scope non è scritto: si verifica dal vivo | https://docs.github.com/en/issues/tracking-your-work-with-issues/administering-issues/deleting-an-issue; https://docs.github.com/en/graphql/reference/projects |
| `gh repo delete` vuole lo scope `delete_repo` | https://cli.github.com/manual/gh_repo_delete |
| Limiti secondari: 80 richieste di creazione al minuto, 500 all'ora | https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api |
| Il `GITHUB_TOKEN` non accede ai Project | https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions |
| GitHub Free dà una quota mensile di minuti di Actions per i repo privati; senza metodo di pagamento le Actions si fermano a quota finita, e non c'è nessun addebito | https://docs.github.com/en/billing/concepts/product-billing/github-actions |
| Con un marketplace locale (`claude plugin marketplace add <percorso>`, poi `claude plugin install tollgate@sainapse`) il plugin si carica sul posto. `marketplace remove` disinstalla anche i suoi plugin; `claude plugin uninstall <plugin>@<marketplace>` toglie il solo plugin | https://code.claude.com/docs/en/plugin-marketplaces; https://code.claude.com/docs/en/plugins/cli-reference |
| `--plugin-dir` vale anche in una sessione interattiva | https://code.claude.com/docs/en/plugins/loading |
| `AskUserQuestion` non si offre con `-p` senza un permission host | https://code.claude.com/docs/en/headless |

---

## Global Constraints

- Python ≥ 3.11 con la sola libreria standard. I test usano `unittest` e girano su `python3.11` e `python3` con `PYTHONWARNINGS=error::ResourceWarning`.
- **Nessun test parla con GitHub vero:** il `gh` dei test è `tests/fakegh.py`. GitHub vero solo in C6b, solo dal controller e solo dalla guardia con il profilo `c6`.
- **Il valore di un token, della chiave del bot o della chat non si legge, non si stampa e non si scrive mai.** I controlli si fanno solo con `board token status` e `board telegram status`. Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun `.env`.
- **Niente di delicato su GitHub, nemmeno dal recupero:** ogni scrittura passa da `ghqueue.submit` e dal filtro `outbound`. Il recupero non crea issue né commenti, e non chiude niente.
- **Il recupero non inventa:** un dato che non trova resta vuoto (il campo non si manda, oppure vale `—`). Una data in conflitto tra due fonti resta vuota e il comando lo scrive.
- **Il recupero non riscrive lo stato locale dei lavori passati** (progetto 9): nessuna riga in `work_items`, nessun evento con `work`.
- Testi in italiano con gli accenti giusti; identificatori in inglese. Nei file del repo pubblico il repo di prova si scrive `REPO-DI-PROVA` e il login `OWNER`. Niente nome utente, host, login, id o token.
- Versione del plugin **0.5.0** dopo C6a (decisione 14).
- I profili e le regole approvati non si toccano.
- Git: mai push forzato, `reset --hard`, `--no-verify`, amend o `git stash`. Ogni commit ha `Co-Authored-By` e un oggetto che comincia con `tollgate C6a:` o `tollgate C6b:`.

## Modelli per ogni lavoro

| Lavoro | Modello |
|---|---|
| Implementatori e correzioni (tutti i task di codice e di documenti) | opus |
| Revisori dei task, scan pre-flight, revisione finale e ri-revisione | Fable |
| Rapporto della prova e lettura dei registri (giudizio) | Fable |
| `claude -p` dei lavori di prova (sessione) | opus, come `MODEL` di `spikes/run-b1-flow.sh`; gli avversari e i revisori di tollgate restano quelli dei loro agenti |

Mai sonnet né haiku (scelta dell'utente del 22/11/2026).

---

## Decisioni di questo piano

Ogni decisione ha il costo se si rivela sbagliata.

1. **Il recupero è un comando di `tollgate`: `board history`.** Senza opzioni mostra solo l'anteprima, cioè quali lavori ha riconosciuto, da quale fonte e cosa manca. Con `--apply` mette in coda. **Perché:** il recupero scrive su un Project vero e l'utente deve vedere prima cosa succederà. *Costo se sbagliata:* un passo in più per l'utente.
2. **Il modulo `tollgate_core/history.py` riconosce i lavori ma non scrive in coda.** Le scritture passano da due funzioni nuove di `boards` (produttore già coperto): `submit_history_draft` e il già esistente `submit_card`. Così `history.py` non importa `ghqueue`, non entra in `COVERED_PRODUCERS`, e i canarini guardano il payload nuovo in `boards`. *Costo:* `boards.py` cresce di circa 40 righe.
3. **Tre fonti, e una sola crea il lavoro:**
   - **(a) le PR unite con il blocco** (repo che usano tollgate): chiave = repo più issue (`slice.issue` per una fetta);
   - **(b) le cartelle di `docs/sdd/`** con `README.md`, `progress.md` e la riga 1 `# SDD ledger — plan: <percorso>` di un piano presente nel repo, e «unito su `main`» nella testata: chiave = il nome della cartella;
   - **(c) i commit di unione** a due genitori sul primo genitore del ramo predefinito, con l'oggetto esatto `^merge ([a-z0-9][a-z0-9.-]*): (.+)$`, che nessuna cartella di (b) cita con lo stesso SHA: chiave = lo SHA.

   Piani principali, `docs/verifiche/` e commit di tipo squash o avanti veloce **non creano lavori: riempiono campi**. Una cartella di (b) il cui piano coincide con il `plan` del blocco di una PR di (a) non crea una seconda scheda: vince (a). **Perché:** i lavori nascono da una sola fonte, e i doppioni tra fonti non possono esistere; la fonte (c) serve per P0 e P1, che non hanno cartella. *Costo se sbagliata:* un lavoro con una forma diversa non si recupera, e l'anteprima lo mostra come assente.
4. **Le issue chiuse senza una PR con il blocco non si recuperano** (inventario 7.2): sarebbero issue chiuse a mano, doppioni, `wontfix`. *Costo:* un lavoro fatto con tollgate di cui la PR ha perso il blocco resta fuori; l'anteprima ne dà il conto («PR unite senza blocco: N»).
5. **Il lavoro con l'issue (fonte a) ha la scheda dell'issue** sulla bacheca di progetto, con `submit_card(..., work_issue=issue, target_issue=issue, work=None)`. Se l'issue ha una riga in `work_items` dello stato locale, il recupero la salta: è un lavoro tracciato e la sua scheda la tiene `refresh`. Per una fetta la scheda è quella della sotto-issue, e la madre non ha scheda propria. *Costo:* un lavoro tracciato ma con la scheda persa non si recupera da qui; ci pensa `board align`.
6. **Il lavoro senza issue (fonti b e c) ha una bozza**. Cambia la chiave: `draft` prende la chiave `("project", "slot")` con `slot` (tipo `title`) obbligatorio, e `field_value` prende `slot` facoltativo, obbligatorio con `target = "draft"` e messo nella chiave. Lo svuotatore calcola `ref_key` con lo `slot`. Lo slot è `h:<chiave del lavoro>`: il nome della cartella, oppure `c:<sha a 12 cifre>`. **Perché:** con issue 0 due bozze avrebbero la stessa chiave. `draft` non ha produttori, quindi non ci sono voci vecchie da migrare: lo prova un test che legge `gh_queue` cercando `kind = 'draft'`, e senza righe la regola vale. *Costo:* il formato di due tipi cambia in un punto che oggi non usa nessuno.
7. **I campi di una scheda recuperata sono pochi:**
   - `Status` = «Fatto» e `Fase` = «chiuso»;
   - `PR` = `#n unita` (fonte a);
   - `Livello`, dal blocco (fonte a);
   - `Ultima attività` = la data dell'unione: `AAAA-MM-GG HH:MM` UTC da `merged_at` o dal commit di unione, `AAAA-MM-GG` dalla sola data in parole della testata.

   Gli altri campi non si mandano. `Token (migliaia)` resta vuoto anche quando c'è `subagents.tokens`, perché sono i token dei soli subagenti, non il totale. Corpo della bozza: registro, piano, unione (SHA, data, modo), task completati, esito della prova se il registro cita il rapporto. Mai un costo. *Costo:* le schede recuperate dicono meno di quelle vive; è voluto («non inventa»).
8. **Le date:**
   - un commit a due genitori o uno squash dichiarato dà la data del commit;
   - per un avanti veloce vale solo la data della testata;
   - se la testata e il commit danno due giorni diversi, la data resta vuota e l'anteprima lo scrive (P2);
   - una data mancante resta vuota (P3a-P4).

   *Costo:* alcune schede senza data.
9. **Un solo evento per corsa, `history_run`, senza lavoro.** I dati sono `repo`, `apply`, i conti per fonte e `queued`/`kept`/`skipped`/`off`; mai un valore preso dai documenti. È questo l'evento «recuperato» del progetto 9 e della riga C1→C6. **Perché:** gli eventi per lavoro vorrebbero righe in `work_items`, e il progetto lo vieta. *Costo:* `tollgate events` non mostra un evento per ogni lavoro passato; le schede invece ci sono.
10. **Il repo senza `origin`** (il caso del repo locale di tollgate): `board history --slug OWNER/NOME` vale solo quando `origin` manca; con `origin` presente lo slug deve coincidere, altrimenti il comando rifiuta. Il `repo_key` si costruisce come in `active`. *Costo:* un'opzione in più.
11. **Il costo in richieste:**
    - le letture delle PR sono al più 3 pagine da 100 (`HISTORY_PR_PAGES = 3`), in linea, con il client `board`;
    - le scritture vanno in coda: circa 5-6 voci per lavoro;
    - per tollgate stesso sono circa 25 lavori, quindi circa 150 voci e alcune centinaia di chiamate, smaltite da `board sync` in più giri, sotto gli 80 al minuto grazie a 1 s tra due scritture;
    - una seconda corsa ha lo stesso payload e dà `kept`: zero chiamate.

    *Costo se la stima è bassa:* più giri di `board sync`.
12. **I titoli:**
    - fonte (a): `#<issue> <titolo della PR>`;
    - fonte (b): il nome della cartella senza la data (`tollgate-c4b-1-bacheche`);
    - fonte (c): `<ramo>` dell'oggetto.

    In più, il filtro `outbound` toglie da ogni campo `title` i caratteri di controllo della direzione (U+202A-U+202E e U+2066-U+2069). Chiude la voce di C5 sui titoli con U+202E, in un punto solo e per tutti i tipi. `$(…)` resta: non c'è nessuna shell. *Costo:* un titolo con quei caratteri cambia.
13. **Il gate confronta anche il repo della madre.** `github.parent` restituisce `ParentRef(number, repo)`, dove `repo` è `owner/nome` letto da `repository_url` (`…/repos/<owner>/<nome>`), oppure `None` se il campo manca. `evaluate.slice_child` dà rosso `slice_not_child` se il repo è noto e diverso da quello della PR. Senza il campo resta il confronto per numero, con un avviso nel verdetto. Il campo è obbligatorio nello schema ufficiale; la prova di C6b lo vede dal vivo (Task 12, passo «madre»). *Costo se sbagliata:* con un campo diverso dal vero il gate torna al solo numero, e la prova lo dice.
14. **Versione 0.5.0 in C6a**, perché cambiano il gate (decisione 13), la CLI (`board history`) e due tipi della coda. Nei repo con tollgate il gate nuovo arriva solo dopo `/tollgate:init --update` e l'unione della PR `tollgate-config/0.5.0`. C6b non cambia la versione, salvo una correzione di codice trovata dalla prova (allora 0.5.1, con la sua Ruling). *Costo:* un aggiornamento del gate per l'utente.
15. **F3 e la cache di `RepoCounts`:**
    - `slicing` legge i piani con un `SELECT` che esclude in SQL i piani completi con `close_sent` vero (`slice_plan:` in `meta` con il JSON: il filtro si fa con `json_extract`, presente in SQLite di Python 3.11);
    - `repo_counts` usa la stessa cache per giro di `_repo_id`.

    Test: 200 piani chiusi, e `advance` ne decodifica 0. *Costo:* una query in più da mantenere.
16. **Il piano delle fette guasto:**
    - `board-errors.log` ha un tetto di 256 KiB, poi ruota in `board-errors.log.1`, uno solo;
    - lo stesso guasto dello stesso piano si scrive una volta al giorno (`meta` `slice_plan_bad:<work>` con la data);
    - il rimedio per l'utente è `tollgate board slices forget <issue madre>`, che chiede `sì`, toglie `slice_plan:` e `slice_of:` di quella madre e lo scrive in un evento `sync`. Al giro dopo `adopt` o `board sync` lo ricostruiscono da GitHub con `record_plan_from_github`.

    La riga di `board status` sul guasto indica il comando. *Costo:* un sottocomando in più.
17. **La fetta vecchia dopo una nuova approvazione:**
    - `slicing.advance` legge `n` dal piano corrente della madre, non da `slice_of:` della fetta;
    - `parent_close` parte solo con tutte le `n` sotto-issue del piano corrente chiuse;
    - quando `n` cambia, `slice_of:` della fetta si riscrive con `n` nuova, sotto il lucchetto.

    Test: piano da 2 rifatto a 3, fetta 1 vecchia avviata prima, madre non chiusa con 2 fette su 3. *Costo:* nessuno visibile.
18. **`adopt`, `start` e `advance`:**
    - il ramo `except` di `adopt` non scrive più `slice_of:` con la madre nulla, ma apre lo stesso rifiuto che dà senza fette;
    - `start._slice_of` prende `GitError` e `OSError` di `git.text_at` come `adopt`;
    - `advance` rilegge la riga sotto il lucchetto prima di saltarla;
    - il test `test_adopt_github_error_without_foreign_approval_records_nothing` cambia nome in `test_adopt_github_error_records_slice_of_with_parent`.

    *Costo:* nessuno.
19. **`_asks_user` e `json_str` non dipendono dall'ordine delle chiavi:**
    - `_asks_user` legge il JSON con `json.loads` e guarda `tool_name` di primo livello; se il testo non si legge, ripiega sulla regex di oggi;
    - in `hooks/run`, `json_str tool_name` guarda solo la chiave di primo livello. Un `awk` che segue la profondità delle graffe e salta le stringhe è sufficiente: la funzione si chiama `json_top_str` e `json_str` resta per le altre chiavi.

    Test con `tool_input` prima di `tool_name` e con una chiave `"tool_name"` dentro `tool_input`. *Costo:* una funzione `awk` in più nel wrapper.
20. **F5:** in `kick_notifier`, una voce `telegram` illeggibile non impedisce la partenza. Il notificatore la abbandona (`mark_failed`, come lo svuotatore fa con le voci `github` di `broken`) e manda le altre. **F4 resta un limite scritto**, perché non c'è una correzione semplice con gli hook in parallelo (piano principale, sezione 8); C6b lo osserva dal vivo solo se capita, senza un passo apposta. *Costo:* nessuno.
21. **I documenti di `bacheche.md`:** M2 (`board notify-wait` va nel gruppo «quando il token c'è») e «una domanda» allineata a «Quando la scheda resta indietro». Nella stessa pagina entra la sezione nuova «Recuperare la storia».
22. **`fakegh` ha l'elenco chiuso degli otto colori** (F7): un colore fuori elenco dà l'errore GraphQL che GitHub dà a un valore d'enum sbagliato. La prova di C6b vede dal vivo che le colonne nascono senza errori.
23. **Il profilo `c6` della guardia e lo script della prova (C6a, Task 8):**
    - il repo di prova ha nome `tollgate-prova-c6-<parola>`, con `<parola>` in `[a-z0-9-]{1,20}`, e lo dà la variabile `C6_REPO`; la guardia lo confronta con l'elenco dei creati;
    - il proprietario viene da `git config user.name`.

    Il profilo ammette solo:
    - `gh repo create OWNER/<C6_REPO> --private` una volta, se il repo non c'è;
    - `gh repo view` di quel repo;
    - `gh api --include` verso quel repo o verso i Project del viewer, con i documenti GraphQL identici alle costanti di `tollgate_core.ghops` e `ghqueries` e le rotte REST del flusso (issue, PR, sotto-issue, `…/parent`, Actions in lettura);
    - `gh pr merge --merge` e `gh issue close` su quel repo (la regola di `state_reason` ammette `completed` e `not_planned`, memoria C5);
    - `gh run view` e `gh run list` di quel repo;
    - `git push` e `git clone` verso quel repo e il push di `main` del progetto (`gitcheck`, come `p5`).

    Il wrapper non toglie `GH_TOKEN`: è il modo in cui `ghcli` passa il token delle bacheche, come nel profilo `c4`. *Costo se troppo stretto:* la prova si ferma a un rifiuto della guardia, e il controller lo chiede all'utente (fermata `scelta`).
24. **«GitHub giù» dal vivo:** il wrapper `gh` della prova guarda un file interruttore, `<cartella della prova>/giu`. Se il file c'è, esce con 1, senza stdout, con lo stderr di `fakegh` `network_down`. È la forma «rete assente», che non apre blocchi. La caduta si accende **a lavoro già avviato** (dopo `start`, prima di `finish open-pr`) e dura almeno 2 minuti. Poi `board status` deve mostrare voci in attesa. Si spegne, e `board sync` deve dare zero abbandonate. *Costo:* nessuno su GitHub.
25. **Lo stato vero** (scelta dell'utente del 18/12/2026). Prima del primo contatto il controller controlla che `~/.local/state/tollgate` non abbia lavori, senza aprire il token: lo fa con `tollgate snapshot --json` e `board status`, e si ferma con `stato non vuoto` se ne trova. La cartella della prova (`C6_DIR`) sta fuori dal repo, dallo stato e dalle cartelle del token e di `gh`. *Costo:* dopo la prova lo stato vero contiene i lavori di prova; è voluto, e la chiusura lo dice all'utente.
26. **Il plugin nella prova:** le sessioni `claude -p` e la sessione interattiva dell'utente usano `--plugin-dir` su una copia del ramo `c6b-prova` in `C6_DIR/plugin`, come le prove di C2 e C3. Superpowers resta quello installato. L'installazione vera di tollgate (marketplace locale) è un passo dell'utente alla chiusura (Task 13). *Costo:* nessuno.
27. **La pulizia** (Task 12):
    - il controller cancella solo ciò che `creati.json` registra: il Project `REPO-DI-PROVA · tollgate` (`deleteProjectV2`) e la scheda del repo di prova sulla bacheca principale `tollgate`, che resta perché è la bacheca vera dell'utente;
    - se `deleteProjectV2` viene rifiutato, lo scrive e lo lascia all'utente con i passi sul sito;
    - il repo di prova resta; lo cancella l'utente dal sito, se vuole, perché il token non ha `delete_repo`;
    - le issue restano nel repo.

    *Costo:* un repo privato in più nell'account, finché l'utente non lo cancella.
28. **Se il repo non c'è più o il token è scaduto:**
    - prima di ogni passo il controller lancia `board token status` e `gh repo view` dalla guardia;
    - un rifiuto del token apre un blocco `auth` della coda, e la prova si ferma con `token`; i passi per rinnovarlo li dà la pagina `bacheche.md` («Rinnovare il token»);
    - se il repo è sparito, la fermata è `repo sparito`, e la prova riparte dal Task 11 con un repo nuovo (un altro `C6_REPO`) solo con il sì dell'utente.

    *Costo:* tempo.
29. **La suite in C6b:**
    - se C6b non cambia codice, basta una corsa intera della suite più `tests.test_docs` a ogni commit;
    - con una correzione di codice servono tre corse finali, da 3 a 5 ore di macchina, da dire all'utente prima.

    *Costo:* nessuno se il codice non cambia.

## Review Focus

1. **Una seconda corsa di `board history --apply` non crea niente:** zero voci `queued`, tutte `kept`, e nessuna bozza nuova nel `fakegh`. Test nel Task 4.
2. **Una cartella di `docs/sdd/` copiata prima del merge**, con la testata che non dice «unito», non diventa un lavoro (P2 su `main` aveva una riga «merge su main NON eseguito» nel ledger). Test nel Task 3.
3. **Un titolo o un corpo con un percorso di casa, un token o un link non di GitHub** non esce. La voce va `skipped` con i problemi, e l'anteprima lo dice. Test nel Task 4, con il canarino nel Task 1.
4. **Un repo con `origin` diverso da `--slug`** rifiuta prima di ogni lettura di rete. Test nel Task 4.
5. **Un'interruzione di GitHub durante la lettura delle PR** (fonte a): il comando esce con un messaggio, senza mettere in coda una lista a metà. Test nel Task 4, con `network_down` dopo la prima pagina.

---

## Mappa dei file

| File | Cosa cambia | Task |
|---|---|---|
| `bin/tollgate_analysis/outbound.py` | chiavi di `draft` e `field_value` con `slot`; i caratteri di direzione tolti dai `title` | 1 |
| `bin/tollgate_core/ghdrain.py` | `ref_key` con lo slot; F5 in `kick_notifier` | 1, 6 |
| `tests/fakegh.py` | colori chiusi (F7); PR in elenco con `merged_at` e corpo; `…/parent` con `repository_url` | 1, 2, 7 |
| `bin/tollgate_core/ghqueries.py` | `merged_prs` | 2 |
| `bin/tollgate_core/history.py` (nuovo) | riconoscimento dei lavori passati | 3, 4 |
| `bin/tollgate_core/boards.py` | `submit_history_draft`, `submit_history_card`; tetto di `board-errors.log` | 4, 5 |
| `bin/tollgate_core/cli.py`, `bin/tollgate_core/board_cli.py` | `board history`, `board slices forget` | 4, 5 |
| `bin/tollgate_core/events.py`, spec 18.4 | tipo `history_run` | 4 |
| `bin/tollgate_core/slicing.py`, `bin/tollgate_core/ghops.py` | F3, cache, piano guasto, fetta vecchia, `advance` sotto il lucchetto | 5 |
| `bin/tollgate_flow/adopt.py`, `bin/tollgate_flow/start.py` | ramo `except`, `GitError` | 5 |
| `bin/tollgate_hooks/runner.py`, `hooks/run` | `tool_name` di primo livello | 6 |
| `bin/tollgate_gate/github.py`, `bin/tollgate_gate/evaluate.py`, `gate/` (copia e `VERSION`/`FINGERPRINT`) | `ParentRef` e il confronto del repo | 7 |
| `.claude-plugin/plugin.json`, `tests/test_manifest.py`, `tests/test_docs.py` | 0.5.0 | 7 |
| `spikes/gh-p4/ghguard.py`, `spikes/gh-p4/ghwrap.py`, `spikes/c6/prova.py` (nuovo), `tests/test_c6_prova.py` (nuovo) | profilo `c6`, script della prova | 8 |
| `docs/uso/bacheche.md`, `gestionale.md`, `limiti.md`, `installazione.md`, spec del nucleo (rev 43), progetto di C, piano principale | documenti | 9 |
| `docs/verifiche/2026-12-…-c6-prova-vera.md` (nuovo), spec rev 44, progetto di C, piano principale, `README.md` | prova e chiusura | 10-13 |

---

## Task — Parte C6a (ramo `c6a-storia`)

### Task 1: le chiavi delle bozze, i titoli puliti, i colori chiusi

**Files:** Modify `bin/tollgate_analysis/outbound.py:64-99`, `bin/tollgate_core/ghdrain.py:345-349`, `tests/fakegh.py:627-640`; Test `tests/test_outbound.py`, `tests/test_ghdrain.py`, `tests/test_fakegh.py`, `tests/test_outbound_canaries.py`.

**Interfaces:**
- Produces: `KINDS["draft"]` con i campi `project`, `title`, `body`, `slot` e la chiave `("project", "slot")`; `KINDS["field_value"]` con `slot` facoltativo, la chiave `("project", "target", "issue", "slot", "field")` e `_REQUIRED_WHEN["field_value"]` con `("target", "draft", "slot")`; `outbound.BIDI_CONTROLS: frozenset[str]`, tolti da `normalize` in ogni campo `title`.

- [ ] Test (rossi prima):
  - `test_draft_key_has_slot`: due `draft` con slot diversi danno chiavi diverse;
  - `test_field_value_draft_requires_slot`;
  - `test_field_value_draft_key_has_slot`;
  - `test_title_bidi_controls_removed`: `"a‮b"` diventa `"ab"`, anche nei `titles` di `field.options`;
  - `test_ref_key_uses_slot` in `test_ghdrain`;
  - `test_new_option_color_closed_list` in `test_fakegh`: `ORANGE` passa, `TEAL` dà l'errore d'enum;
  - `test_no_legacy_draft_rows`: lo schema non ha voci `draft` da migrare. La migrazione non serve, e il test lo fissa con un DB nuovo e con quello di `tests/fixtures`, se c'è.
- [ ] Il canarino del filtro (`test_outbound_canaries`) aggiunge una bozza e un `field_value` su bozza costruiti dal codice vero di `boards` (Task 4). Fino al Task 4 resta come caso marcato `skipTest("Task 4")`, che il Task 4 toglie.
- [ ] Implementare, eseguire `python3 -B -m unittest tests.test_outbound tests.test_ghdrain tests.test_fakegh` (verde) e committare: `tollgate C6a: chiavi delle bozze con slot, titoli senza controlli di direzione, colori chiusi in fakegh`.

**Cosa può andare storto e quale test lo impedisce:** due bozze che si sovrascrivono (`test_draft_key_has_slot`); un valore su bozza che finisce sulla scheda sbagliata (`test_ref_key_uses_slot`).

### Task 2: leggere le PR unite

**Files:** Modify `bin/tollgate_core/ghqueries.py`, `tests/fakegh.py`; Test `tests/test_ghqueries.py`.

**Interfaces:**
- Produces: `ghqueries.MergedPr(number: int, title: str, body: str, head_ref: str, merged_at: str)` (frozen dataclass) e `ghqueries.merged_prs(cl, owner: str, name: str, *, pages: int = HISTORY_PR_PAGES) -> list[MergedPr]`, che usa `GET repos/{o}/{r}/pulls?state=closed&per_page=100&page=<k>`, tiene solo le PR con `merged_at` non nullo e si ferma alla prima pagina con meno di 100 righe; `HISTORY_PR_PAGES = 3`. Un errore dà `ghcli.CallFailed` com'è.

- [ ] Test:
  - `test_merged_prs_keeps_only_merged`;
  - `test_merged_prs_stops_on_short_page`: una chiamata per 40 PR;
  - `test_merged_prs_page_cap`: 350 PR chiuse danno 3 chiamate;
  - `test_merged_prs_network_down_raises`.
- [ ] `fakegh` serve `pulls?state=closed` con `merged_at`, `body`, `head.ref` e la paginazione.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: lettura delle PR unite`.

### Task 3: riconoscere i lavori passati

**Files:** Create `bin/tollgate_core/history.py`; Test `tests/test_history.py`.

**Interfaces:**
- Produces:
  - `history.PastWork(key: str, source: str, title: str, issue: int | None, level: str | None, plan: str | None, merged_sha: str | None, merged_at: str | None, mode: str | None, tasks_done: int | None, proof: str | None, notes: tuple[str, ...])` (frozen), con `source` in `("pr", "sdd", "commit")`;
  - `history.from_sdd(repo: Path, branch: str) -> list[PastWork]`;
  - `history.from_commits(repo: Path, branch: str, cited: set[str]) -> list[PastWork]`;
  - `history.from_prs(prs: list[MergedPr]) -> tuple[list[PastWork], int]`, che dà i lavori e il numero di PR unite senza blocco valido;
  - `history.merge_sources(prs, sdd, commits) -> list[PastWork]` (decisione 3);
  - `history.default_branch(repo: Path) -> str`: `origin/HEAD`, poi `main`, poi `master`.

  Mai rete: le PR arrivano già lette.
- [ ] Test, su repo git finti creati nel test con `git init`, commit veri e cartelle `docs/sdd/` scritte dal test:
  - `test_sdd_merge_commit`: SHA, data del commit, modo `merge`;
  - `test_sdd_squash`: corpo «Unione in un solo commit»;
  - `test_sdd_fast_forward_date_from_readme`: «il 6 novembre 2026» dà `2026-11-06`;
  - `test_sdd_first_of_month`: «1° novembre 2026»;
  - `test_sdd_conflicting_dates_left_empty`, con la nota;
  - `test_sdd_missing_date_left_empty`;
  - `test_sdd_not_merged_skipped` (Review Focus 2);
  - `test_sdd_plan_missing_skipped`;
  - `test_sdd_sha_not_on_branch_ignored`: lo SHA `<a>..<b>` del ramo dopo uno squash non vale;
  - `test_two_folders_same_plan_two_works` (C4b);
  - `test_commit_source_only_uncited` (P0, P1 sì; P2 no, perché citato dalla sua cartella);
  - `test_commit_subject_exact`: `Merge branch x` e `tollgate C5: …` non sono fonte (c);
  - `test_pr_source_block_and_closes`;
  - `test_pr_source_slice_uses_child`;
  - `test_pr_without_block_counted`;
  - `test_pr_block_issue_mismatch_skipped`;
  - `test_pr_wins_over_sdd_same_plan`;
  - `test_tasks_done_from_ledger`: le righe `Task N: complete`;
  - `test_proof_outcome_only_if_cited`: `Esito:` letto solo da un rapporto citato nel README, come riga intera nelle prime 5 righe;
  - `test_no_cost_ever`: nessun campo di `PastWork` porta un costo.
- [ ] Prova sulla storia vera, senza scrivere niente: `test_history_on_this_repo` lancia `from_sdd` e `from_commits` sul repo stesso (se `.git` c'è; altrimenti `skipTest`). Verifica: 22 lavori da `docs/sdd/`, P0 e P1 da `commit`, nessun doppione di chiave, e una data per B3-bis uguale a `2026-11-06`. La cartella di C6a nascerà dopo il merge e non cambia il conto, perché il test conta le cartelle con la testata «unito»; il numero esatto si legge, non si fissa: `assertGreaterEqual(n, 22)`.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: riconoscimento dei lavori passati`.

**Cosa può andare storto e quale test lo impedisce:** un commit di piano preso per unione (`test_commit_subject_exact`); una data sbagliata per un avanti veloce (`test_sdd_fast_forward_date_from_readme`); un lavoro in corso preso per storia (`test_sdd_not_merged_skipped`).

### Task 4: il comando `board history`

**Files:** Modify `bin/tollgate_core/boards.py`, `bin/tollgate_core/cli.py:98-123, 303-343`, `bin/tollgate_core/events.py:16-24`, spec del nucleo 18.4 (riga `**Tipi:**`), `tests/test_outbound_canaries.py`; Create in `history.py` la funzione `run`; Test `tests/test_history.py`, `tests/test_board_cli.py`.

**Interfaces:**
- Consumes: Task 1-3.
- Produces:
  - `boards.submit_history_draft(conn, state, cfg, repo_key: str, slot: str, title: str, body: str, values: dict[str, dict], *, now) -> list[SubmitResult]`: una voce `draft`, poi un `field_value` con `target = "draft"` e `slot` per ogni campo;
  - `boards.history_values(work: PastWork) -> dict[str, dict]` (decisione 7);
  - `history.run(conn, state, cfg, repo: Path, *, slug: str | None, apply: bool, now) -> HistoryReport(works: list[PastWork], counts: dict[str, int], outcomes: Counter, refused: list[str])`;
  - il tipo d'evento `history_run`;
  - `tollgate board history [--apply] [--slug OWNER/NOME]`.

  Uscita: 0, oppure 1 con un rifiuto (slug, token assente, lettura non riuscita). Righe: `storia: N lavori riconosciuti (pr: a, sdd: b, commit: c)`, una riga per lavoro `- <titolo> [<fonte>]: <unione o «unione non trovata»>`, poi le note, `PR unite senza blocco: N`. Con `--apply` anche `in coda: q, già in coda: k, saltate: s`.
- [ ] Test:
  - `test_history_preview_writes_nothing`: nessuna riga in `gh_queue` e un evento `history_run` con `apply` falso;
  - `test_history_apply_queues_drafts_and_cards`;
  - `test_history_second_apply_all_kept` (Review Focus 1), con lo svuotamento su `fakegh` e il conto delle bozze uguale;
  - `test_history_skips_tracked_issue` (decisione 5);
  - `test_history_slug_only_without_origin` (Review Focus 4);
  - `test_history_off_without_token`: messaggio e uscita 1, niente rete;
  - `test_history_forbidden_payload_skipped` (Review Focus 3);
  - `test_history_pr_read_fails_no_partial_queue` (Review Focus 5);
  - `test_history_event_has_no_document_values`;
  - `test_board_history_cli_lines`.
- [ ] Canarini: il caso di `boards.submit_history_draft` parte da `canary_state()` (togliere lo `skipTest` del Task 1).
- [ ] Spec 18.4: `history_run` nella riga `**Tipi:**` e nel testo dell'evento (un paragrafo).
- [ ] Implementare, eseguire `python3 -B -m unittest tests.test_history tests.test_board_cli tests.test_outbound_canaries tests.test_docs` e committare: `tollgate C6a: comando board history`.

**Cosa può andare storto e quale test lo impedisce:** doppioni a ogni corsa (`test_history_second_apply_all_kept`); scritture con dati privati (canarino e `test_history_forbidden_payload_skipped`); scritture con la coda spenta (`test_history_off_without_token`).

### Task 5: le fette (F3, piano guasto, fetta vecchia, `adopt`, `start`, `advance`)

**Files:** Modify `bin/tollgate_core/slicing.py`, `bin/tollgate_core/ghops.py:315, 640`, `bin/tollgate_core/boards.py:875-906`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_flow/adopt.py:470-476`, `bin/tollgate_flow/start.py:395-429`; Test `tests/test_slicing.py`, `tests/test_boards.py`, `tests/test_adopt.py`, `tests/test_start.py`, `tests/test_board_cli.py`.

**Interfaces:**
- Produces:
  - `slicing.open_plans(conn, repo_key) -> list[tuple[int, dict]]`, che sostituisce la lettura di tutti i piani (decisione 15);
  - `boards.ERRORS_CAP = 256 * 1024`;
  - `boards.log_error_once(state, conn, work: int, error, now)`;
  - `slicing.forget(conn, parent_work: int, *, now) -> bool`;
  - `tollgate board slices forget <issue>` (conferma `sì`/`si`, come `CONFIRM`);
  - `ghops.repo_counts` con la cache per giro.
- [ ] Test:
  - `test_advance_skips_closed_plans_in_sql` (200 piani, 0 decodifiche, contate con un `mock` su `load_json`);
  - `test_repo_counts_cached_per_round`;
  - `test_broken_plan_logged_once_a_day`;
  - `test_board_errors_log_rotates_at_cap`;
  - `test_slices_forget_needs_confirm`;
  - `test_slices_forget_then_rebuilt_from_github`, con `record_plan_from_github` e `fakegh`;
  - `test_old_slice_takes_new_n`, `test_parent_not_closed_with_old_n` (decisione 17);
  - `test_adopt_except_no_null_parent`;
  - `test_start_slice_of_git_error`;
  - `test_advance_rereads_under_lock`;
  - la rinomina del test di `adopt` (decisione 18).
- [ ] `board status` mostra `piano delle fette guasto per #<n>: tollgate board slices forget <n>` quando c'è `slice_plan_bad:`.
- [ ] Implementare, eseguire i test dei file toccati e committare: `tollgate C6a: fette, costo per hook, piano guasto e fetta vecchia`.

**Cosa può andare storto e quale test lo impedisce:** una madre chiusa troppo presto (`test_parent_not_closed_with_old_n`); un log che cresce senza fine (`test_board_errors_log_rotates_at_cap`); un `forget` senza conferma (`test_slices_forget_needs_confirm`).

### Task 6: hook e notificatore (C1 verso C6, F5, documenti di `bacheche.md`)

**Files:** Modify `bin/tollgate_hooks/runner.py:32-33, 202-206`, `hooks/run:30-51`, `bin/tollgate_core/ghdrain.py:784-813`, `docs/uso/bacheche.md`; Test `tests/test_runner.py`, `tests/test_hooks_run.py` (o il file che oggi prova il wrapper), `tests/test_ghdrain.py`, `tests/test_docs.py`.

**Interfaces:** `runner._asks_user(stdin_text: str) -> bool` con la stessa firma; nel wrapper `json_top_str <chiave>`; `ghdrain.kick_notifier` con la stessa firma.

- [ ] Test:
  - `test_asks_user_tool_input_first`;
  - `test_asks_user_nested_tool_name_ignored`;
  - `test_asks_user_unreadable_falls_back`;
  - nel wrapper, gli stessi tre casi con un `AskUserQuestion` che non si nega mai, anche con l'hook che fallisce;
  - `test_kick_notifier_unreadable_telegram_item_abandoned`;
  - in `test_docs`, aghi sulla sezione «Recuperare la storia» e su M2.
- [ ] `bacheche.md`: M2, l'allineamento di «una domanda» e la sezione «Recuperare la storia», con l'anteprima, `--apply`, cosa porta, cosa non porta (costi, issue chiuse a mano), il comando che si ripete e `board slices forget`.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: tool_name di primo livello, notificatore con voce illeggibile, pagina delle bacheche`.

### Task 7: il repo della madre nel gate e la versione 0.5.0

**Files:** Modify `bin/tollgate_gate/github.py:164-175`, `bin/tollgate_gate/evaluate.py:59-68, 745-760`, `tests/fakegh.py` (risposta di `…/parent` con `repository_url`), `.claude-plugin/plugin.json`, `tests/test_manifest.py:94-108`, `tests/test_docs.py:513-520`, la copia del gate e `VERSION`/`FINGERPRINT`, rigenerati con lo stesso comando dei task che li hanno cambiati prima (lo scan pre-flight lo trova e lo scrive in `carry.md`), `docs/uso/limiti.md`; Test `tests/test_gate_github.py`, `tests/test_evaluate.py`, `tests/test_manifest.py`.

**Interfaces:** `github.ParentRef(number: int, repo: str | None)`; `github.parent(state, cwd, slug, n) -> ParentRef | None`; il chiamante in `verdict` passa `closes_parent` e `closes_parent_repo`.

- [ ] Test:
  - `test_parent_reads_repository_url`;
  - `test_parent_without_repository_url_repo_none`;
  - `test_slice_child_other_repo_red`;
  - `test_slice_child_unknown_repo_warns`;
  - `test_version_is_0_5_0`, al posto di `test_version_is_0_4_0`.
- [ ] `limiti.md`: «il gate confronta la madre per numero» diventa «per numero e repo; senza `repository_url`, solo per numero».
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: repo della madre nel gate, versione 0.5.0`.

### Task 8: il profilo `c6` della guardia e lo script della prova

**Files:** Modify `spikes/gh-p4/ghguard.py` (aggiungere `c6` a `PROFILES`, `_violation_c6`, `gitcheck` per `c6`), `spikes/gh-p4/ghwrap.py`; Create `spikes/c6/prova.py`, `tests/test_c6_prova.py`; Modify `tests/test_p4_ghguard.py` (classe `C6ProfileTest`).

**Interfaces:** `python3 -B spikes/c6/prova.py <modo>`, con i modi:
- `controlla [cartella]`: a secco su `fakegh`;
- `prepara`: `C6_DIR`, il wrapper, la copia del plugin;
- `repo`: crea il repo di prova e lo clona;
- `gate`: `init --propose`, copia dei file, push;
- `lavoro <piccolo|medio|grande> [k]`: lancia `claude -p` con i prompt fissi della prova, come `run-b1-flow.sh`;
- `giu` e `su`: il file interruttore;
- `chiudi-issue <n>`;
- `madre <n>`: legge `…/parent` e salva la risposta senza intestazioni;
- `storia`: `board history`, poi `--apply`, poi `board sync`, due volte;
- `registra`: comandi, eventi, stato della coda, schede lette in sola lettura, costi dai `result` di `claude -p`;
- `pulisci`;
- `rapporto`.

Variabili: `C6_DIR`, `C6_REPO`, `C6_REAL=1` (senza, nessun modo di rete parte).

- [ ] Test:
  - `C6ProfileTest`: ammessi e rifiutati per ogni voce della decisione 23. Tra i rifiutati: un repo diverso, `repo create` di un nome fuori forma, `repo delete`, `gh api` con un documento che non è una costante, `GH_DEBUG` impostata, gli endpoint dei segreti, `--force`;
  - in `test_c6_prova`:
    - `test_controlla_runs_on_fakegh`;
    - `test_giu_wrapper_exits_1_no_stdout`;
    - `test_giu_is_network_absent_class`, che passa da `ghcli.classify`;
    - `test_refuses_without_real_flag`;
    - `test_refuses_c6_dir_inside_repo_or_state`;
    - `test_pulisci_only_created`;
    - `test_registra_masks_login_and_repo`;
    - `test_no_token_value_read`: lo script non apre mai il file del token, provato con un percorso finto che fallisce se letto.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: profilo c6 della guardia e script della prova`.

**Cosa può andare storto e quale test lo impedisce:** una scrittura su un repo dell'utente diverso da quello di prova (`C6ProfileTest`); una pulizia che cancella cose non create (`test_pulisci_only_created`); il «giù» che apre un blocco `auth` (`test_giu_is_network_absent_class`).

### Task 9: documenti di C6a

**Files:** spec del nucleo (revisione 43: `board history`, `history_run`, chiavi con `slot`, `ParentRef`, `board slices forget`, tetto del log), `docs/uso/gestionale.md` (`history_run`), `docs/uso/limiti.md`, `docs/uso/installazione.md` (marketplace locale: `claude plugin marketplace add <cartella del repo>`, `claude plugin install tollgate@sainapse`, `claude plugin uninstall tollgate@sainapse`), progetto di C (sezione 9 con la forma scelta), piano principale (voci della sezione 8 chiuse con «**Chiusa da C6a**»).

- [ ] Aghi in `tests/test_docs.py` per le frasi nuove; eseguire `python3 -B -m unittest tests.test_docs`; committare: `tollgate C6a: spec rev 43 e pagine d'uso`.

---

## Task — Parte C6b (ramo `c6b-prova`, dopo il merge di C6a)

C6b non scrive codice del plugin, salvo una correzione trovata dalla prova, con la sua Ruling (decisione 14). I passi sono del controller della sessione; l'utente fa solo ciò che è scritto in «Cosa fa l'utente». Ogni contatto con GitHub vero passa da `spikes/c6/prova.py` con `C6_REAL=1`, e prima c'è una fermata con `AskUserQuestion`.

### Task 10: preparazione senza rete

- [ ] Prima di tutto:
  - `bin/tollgate board token status` e `board telegram status`, con la riga `Presenze: token <presente|assente>, telegram <presente|assente>` nel ledger;
  - con il token assente, fermata `token`;
  - lo stato vuoto (decisione 25), altrimenti fermata `stato non vuoto`.
- [ ] `prova.py controlla` (a secco) verde. `prova.py prepara`, con `C6_DIR` fuori dal repo.
- [ ] Commit del ledger.

### Task 11: repo di prova e gate

- [ ] **Fermata `github repo`**. La domanda all'utente: «Sto per creare su GitHub un repo privato nuovo e vuoto, con il nome `tollgate-prova-c6-…`, e metterci i file di tollgate. È gratis. Posso?»
- [ ] `prova.py repo`, poi `prova.py gate`. Il repo è privato con GitHub Free, quindi la modalità è `detect`, ed è un fatto da scrivere nel rapporto.
- [ ] Controllo: il workflow `tollgate-base` è verde (`gh run list` dalla guardia, ogni 90 secondi, mai `gh run watch`). Se GitHub ferma le Actions per quota, la prova va avanti senza gate e il rapporto lo dice (progetto, scelta del 18/12/2026).

### Task 12: la prova vera

Passi, nell'ordine:
1. **Fermata `github lavori`.** La domanda dice il costo (da 55 a 85 USD equivalenti di quota, nessun addebito) e la durata (alcune ore).
2. **Lavoro piccolo**: `prova.py lavoro piccolo`. Si misura che l'issue è assegnata durante le attese, che non c'è nessuna scheda, e il costo.
3. **Lavoro medio**: `prova.py lavoro medio`. Dopo `start` e prima di `finish open-pr`, `prova.py giu` per almeno 2 minuti. Poi `board status` deve dare voci in attesa e zero abbandonate; `prova.py su`; poi `board sync` deve dare zero abbandonate. Si misura che la sessione non si è fermata e che la scheda arriva in «Fatto» dopo il merge.
4. **Il merge delle PR di prova** lo fa il controller (`gh pr merge --merge`) dopo il verdetto verde del gate. Se il verdetto è rosso: fermata `prova non riuscita`.
5. **Lavoro grande con tre fette**: `prova.py lavoro grande 1`. Alla domanda dell'audit a lenti (uscita 3) il controller risponde sì: è la scelta dell'utente del 18/12/2026, scritta nel ledger come `Nota:`. Poi `approve spec 3`, poi il merge della fetta 1; `prova.py lavoro grande 2` e `3`. Si misura: le sotto-issue, i legami, la madre chiusa con `parent_close` dopo l'ultima fetta e non prima, le schede.
6. **Madre**: `prova.py madre <sotto-issue>` salva la risposta di `…/parent`. Il rapporto dice se `repository_url` c'è (decisione 13). Senza il campo: fermata `scelta` (correggere ora con 0.5.1, oppure rinviare a «Dopo C»).
7. **Issue chiusa a mano**: il controller chiude l'issue del lavoro medio prima del merge (`prova.py chiudi-issue`). Poi `board align` deve mostrare `issue_closed`.
8. **Fermata `domanda dal vivo`** (l'utente; vedi sotto). Si misura: gli eventi `stop_asked` e `stop_answered`, la forma di `tool_response` salvata nel registro, la scheda in «Aspetta te» e l'avviso Telegram, se Telegram è attivo.
9. **Storia**: `prova.py storia`. La prima corsa mette in coda le schede dei lavori uniti dal repo di prova; i lavori tracciati sono saltati, quindi sul repo di prova il conto atteso è 0 schede nuove da (a) per i lavori tracciati. Per avere un caso vero, prima della corsa il controller copia nel clone una cartella di `docs/sdd/` finta, presa dai banchi del Task 3, e la spinge. La seconda corsa deve dare 0 voci nuove.
10. `prova.py registra`, poi `prova.py rapporto`, che scrive `docs/verifiche/2026-12-…-c6-prova-vera.md` con:
    - in testa la riga `Esito: riuscita`, oppure `Esito: riuscita (composita)` o `Esito: non riuscita: <motivo>`;
    - una tabella con passo, cosa si è visto, misura e costo.
11. **Fermata `github pulizia`**, poi `prova.py pulisci` (decisione 27).

**Cosa fa l'utente, e quando** (il piano lo dice in parole semplici):
- **All'inizio:** risponde alle fermate (sì o no).
- **Al passo 8:**
  1. apre un terminale nuovo;
  2. entra nella cartella che il controller gli indica, con `cd <percorso>` (il clone del repo di prova);
  3. scrive la riga esatta che il controller gli dà, `claude --plugin-dir <percorso della copia>`;
  4. incolla la frase che il controller gli dà («Chiedimi con una domanda a scelta quale colore preferisci per il titolo del README, poi fermati»);
  5. quando Claude mostra la domanda, **aspetta 3 minuti senza rispondere**, così parte l'avviso Telegram, se attivo;
  6. poi sceglie una risposta qualsiasi, scrive `/exit` e torna nella sessione del controller a dire «fatto».

  Dura circa 5 minuti.
- **Dopo il passo 9:** apre nel browser la pagina dei suoi Project su GitHub, guarda la bacheca `REPO-DI-PROVA · tollgate` e dice al controller cosa vede (quante schede in «Fatto»). Se non trova la pagina, il controller lo guida.

### Task 13: storia di tollgate e chiusura di C

- [ ] **Fermata `github storia tollgate`**. La domanda: «Ora porto sulla bacheca del progetto tollgate i lavori già fatti (circa 25 schede, nessuna issue nuova sul repo pubblico). È gratis. Posso?» Con il sì: `bin/tollgate board history --slug OWNER/tollgate`, l'anteprima nel ledger (anonimizzata), poi `--apply`, poi `board sync` fino a «0 in attesa», poi una seconda corsa con 0 voci nuove.
- [ ] Documenti della chiusura:
  - spec del nucleo alla revisione 44 con lo stato finale;
  - progetto di C, sezione 13, con lo stato;
  - piano principale: la sezione 5 spuntata, la riga C6 con lo stato e la sezione 8 «Dopo C» come elenco unico di ciò che resta;
  - `README.md` del repo con l'installazione da marketplace locale;
  - limiti dal vivo in `limiti.md`.
- [ ] **I passi per l'utente dopo il merge** (nel rapporto «Chiusura di C6b»):
  1. nel terminale, dalla cartella del repo di tollgate, scrivere `! claude plugin marketplace add "<cartella del repo>"`;
  2. poi `! claude plugin install tollgate@sainapse`;
  3. in ogni repo con tollgate, `/tollgate:init --update` e l'unione della PR `tollgate-config/0.5.0`;
  4. se vuole, cancellare dal sito il repo di prova.

---

## Specifica della prova vera

| Cosa | Come |
|---|---|
| Chi | Il controller della sessione d'esecuzione di C6b fa tutto, salvo i passi «Cosa fa l'utente» del Task 12 |
| Dove | Un repo privato nuovo dell'utente, `OWNER/REPO-DI-PROVA` (nome reale `tollgate-prova-c6-<parola>`), creato dal controller; il clone e la copia del plugin in `C6_DIR`, fuori dal repo |
| Comandi verso GitHub vero | Solo da `spikes/c6/prova.py` (modi `repo`, `gate`, `lavoro`, `chiudi-issue`, `madre`, `storia`, `registra`, `pulisci`), con il `gh` della guardia profilo `c6` in testa al `PATH`, e il push di `main` del progetto con `gitcheck` del profilo `p5`. `claude -p` e gli hook usano lo stesso `PATH` |
| Stato di tollgate | Quello vero, vuoto all'inizio (decisione 25) |
| GitHub giù | Il file interruttore (decisione 24), solo nel passo 3 |
| Cosa si misura | Per ogni passo: comandi della guardia (ammessi e rifiutati), eventi, voci della coda per esito, schede lette, costo in USD equivalenti dai `result`, durata, minuti di Actions (`run_duration_ms`) |
| Pulizia | Decisione 27 |
| Costo | Quota dell'abbonamento: da 55 a 85 USD equivalenti per la prova intera, con l'audit a lenti (scelta dell'utente del 18/12/2026); stima incerta. GitHub: gratis (Actions nella quota del piano Free) |
| Cosa vuol dire «riuscita» | Tutti i passi 2-9 con il risultato atteso; «composita» se un passo si è ripetuto dopo un guasto passeggero di GitHub (500) o della macchina, scritto nel rapporto |
| Repo sparito, token scaduto | Decisione 28 |

---

## Copertura

| Voce | Dove |
|---|---|
| Riga C6, comando di recupero (commit di unione, `docs/sdd/`, piani principali, `docs/verifiche/`, PR chiuse) | Task 2-4; i piani principali e `docs/verifiche/` riempiono campi (decisione 3) |
| Riga C6, issue chiuse | Decisione 4: non si recuperano senza una PR con il blocco; motivo scritto |
| Riga C6, ripetibile e senza inventare | Task 4 (`test_history_second_apply_all_kept`), decisioni 7-8 |
| Riga C6, prova vera: lavoro piccolo, medio, grande con tre fette | Task 12, passi 2, 3, 5 |
| Riga C6, GitHub giù simulato | Task 8 (`giu`), Task 12 passo 3 |
| Riga C6, issue chiusa a mano | Task 12 passo 7 |
| Riga C6, recupero della storia | Task 12 passo 9, Task 13 |
| Riga C6, fermata con `AskUserQuestion` vista dagli hook | Task 12 passo 8 |
| Riga C6, rapporto in `docs/verifiche/` | Task 12 passo 10 |
| Riga C6, spec, progetto e piano con lo stato finale | Task 9, Task 13 |
| Sezione 3, C1→C6 (eventi recuperati) | Decisione 9, Task 4 |
| Sezione 3, C4b/C5→C6 (stesse funzioni, `submit`, chiave, marcatori) | Decisioni 2, 5, 6; Task 1, 4 |
| Sezione 3, C5→C6 (`GET …/parent` dal vivo, repo della madre) | Decisione 13, Task 7, Task 12 passo 6 |
| Sezione 8, `_asks_user`/`json_str` e ordine delle chiavi (per C6) | Decisione 19, Task 6, Task 12 passo 8 |
| Sezione 8, `fakegh` e i colori (F7, a C6) | Decisione 22, Task 1 |
| Sezione 8, cache di `RepoCounts` (rinviata a C6) | Decisione 15, Task 5 |
| Sezione 8, F4 (da guardare in C6) | Decisione 20: resta un limite scritto; nessun task. Motivo: nessuna correzione semplice con gli hook in parallelo; va in «Dopo C» se la prova lo vede |
| Sezione 8, F5 (a C6) | Decisione 20, Task 6 |
| Sezione 8, M2 di `bacheche.md` (C6) | Decisione 21, Task 6 |
| Sezione 8, «una domanda» in `bacheche.md` | Decisione 21, Task 6. Il test di Q1, che parte da un veto nato in un subagente, va in «Dopo C»: non è una voce «a C6» |
| Sezione 8, F3 (a C6) | Decisione 15, Task 5 |
| Sezione 8, piano delle fette guasto (materia del recupero di C6) | Decisione 16, Task 5 |
| Sezione 8, titoli con `$(…)` e U+202E | Decisione 12, Task 1 |
| Sezione 8, madre confrontata per numero (C6 dal vivo) | Decisione 13, Task 7, Task 12 passo 6 |
| Sezione 8, ramo `except` di `adopt` (C6) | Decisione 18, Task 5 |
| Sezione 8, fetta vecchia dopo una nuova approvazione (correzione a C6) | Decisione 17, Task 5 |
| Sezione 8, minori della ri-revisione di C5 (al prossimo tocco, C6) | Decisione 18, Task 5 |
| Sezione 8, regola della guardia per `state_reason` (memoria C5) | Decisione 23, Task 8 |
| Sezione 8, la forma di `sub_issues_list` dal vivo (registro C5, Task 4) | Task 12, passo 5 (`registra` salva le righe lette) |
| Sezione 8, voce 9 (costo degli avversari) | Task 12, misura del costo; il dato va nel rapporto |
| Installazione del plugin | Task 9 (pagina), Task 13 (passi per l'utente) |
| Sezione 5 «Quando C è finito» | Task 13 |

---

## Verifica delle fonti

I «Fatti verificati» li hanno letti tre agenti in sola lettura su Fable il 18/12/2026, con file e riga e le pagine ufficiali: codice del recupero, fatti della prova, inventario della storia. Lo scan pre-flight di C6a li rilegge sul codice al momento dell'esecuzione: un nome che non torna diventa una `Ruling:`.

---

## Revisione del piano

| Giro | Data | Critical | Important | Minor | Esito | Cosa è cambiato |
|---|---|---|---|---|---|---|
