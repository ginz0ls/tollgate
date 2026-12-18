# tollgate C6 — Storia, prova vera e chiusura di C: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** portare sulle bacheche i lavori già fatti con un comando ripetibile che non inventa niente (C6a), poi provare C dal vivo su un repo di prova privato e chiudere C (C6b).

**Architecture:** C6 è in **due parti**, scelta dell'utente del 18/12/2026, con due sessioni, due rami e due merge. **C6a** (Task 1-9): il comando `tollgate board history` legge il repo (registri in `docs/sdd/`, commit di unione, PR unite con il blocco di tollgate). Riconosce i lavori passati con regole scritte e mette in coda le schede con i produttori che già esistono (`boards`). Nella stessa parte si chiudono le voci della sezione 8 del piano principale che aspettano C6, ed entrano il profilo `c6` della guardia e lo script della prova. **C6b** (Task 10-13): il controller crea il repo di prova e fa girare tre lavori veri (piccolo, medio, grande con tre fette e l'audit a lenti), una caduta simulata di GitHub, un'issue chiusa a mano, una domanda dal vivo con l'utente e il recupero della storia. Poi recupera la storia di tollgate stesso e chiude C.

**Tech Stack:** Python ≥ 3.11 con la sola libreria standard; `unittest`; `tests/fakegh.py` come `gh` dei test; `gh` e `claude` veri solo in C6b, dal controller e dalla guardia.

**Spec:** progetto di C `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md` (sezioni 9 e 13, scelte del 18/12/2026), piano principale `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` (riga C6, sezioni 3, 5, 7.12 e 8), spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (revisione 42; C6a scrive la 43, C6b la 44).

---

## Fatti verificati

Ogni fatto qui sotto è stato letto su `main` a `48d74f2` (dopo `feb5c3d` solo documenti) oppure in una pagina ufficiale letta con WebFetch il 18/12/2026. Un nome del piano vale solo se il codice lo conferma: vale la regola 1 del piano principale.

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
| Ogni valore di un campo (`ghops.set_field`) legge Project e campo (in cache per giro) e scrive un valore; la prima volta crea Project e campi. Lo svuotatore lascia 1 s tra due scritture e ha 120 s staccato, 600 s con `board sync` | `bin/tollgate_core/ghops.py:390, 538-590`; `bin/tollgate_core/ghdrain.py:47-52` |
| `ghqueries` non ha import (entra anche nella copia del gate): solo documenti, rotte e la tabella `CLIENT`, dove ogni rotta REST è del client `agent`. Le chiamate e la paginazione stanno in `ghops` (`_rest`, `_rest_pages`); l'errore delle chiamate è `ghops.CallFailed` | `bin/tollgate_core/ghqueries.py:1-14, 212-240`; `bin/tollgate_core/ghops.py:74, 242-284` |
| Le voci senza issue di un repo stanno in un gruppo solo (`group_of`): una voce ferma ferma le altre del gruppo | `bin/tollgate_core/ghqueue.py:128-130` |
| `boards._card` ritrova le voci `field_value` dalla loro chiave (`peek(item_key(...))`), e `has_card`/`_card_keys` poggiano sulle stesse chiavi; `tests/test_ghqueue.py:49-55` fissa la forma della chiave | `bin/tollgate_core/boards.py:384-386, 767-773` |
| Il progetto vuole sulla bacheca di progetto solo i lavori medi e grandi: un lavoro nato piccolo non entra (scelta dell'utente, progetto 4.2) | `docs/uso/bacheche.md:82` |
| `cli.py` è la radice di composizione: è l'unico modulo di `tollgate_core` che può importare `tollgate_flow` | `tests/test_layers.py:9-16, 82` |
| `config.DEFAULTS["board"]` = `{"enabled": True, "project_board": True}` | `bin/tollgate_core/config.py:99` |
| `tollgate snapshot` non ha opzioni e mostra solo i lavori aperti; `tollgate events --after-seq N` dà gli eventi in JSONL | `bin/tollgate_core/cli.py:85-87` |
| Al primo giro `boards._round` salta i lavori chiusi: «sono del recupero (C6)» | `bin/tollgate_core/boards.py:835-836` |
| La fotografia mostra solo i lavori aperti | `bin/tollgate_core/snapshot.py:109` |
| `EVENT_TYPES` ha 39 tipi. Un tipo nuovo chiede anche la riga `**Tipi:**` della spec 18.4 (`test_spec_event_types_match_registry`) | `bin/tollgate_core/events.py:16-24` |

### Fette, gate, hook

| Fatto | Fonte |
|---|---|
| `slicing.advance` decodifica ogni piano del repo tre volte per hook (F3); il piano guasto lascia due righe di log a ogni hook | `bin/tollgate_core/slicing.py:333-337, 363-373, 521-527`; `bin/tollgate_core/boards.py:883-884, 897-898` |
| `slicing.record_plan_from_github(conn, work_row, *, n, issues, deps, spec)` dà `ValueError` se c'è già un piano locale | `bin/tollgate_core/slicing.py:573` |
| `adopt` scrive `slice_of:` con la madre nulla di proposito per un'approvazione d'altri (tre rami, fissati da `test_adopt_foreign_approval_records_null_slice_of`); il ramo `except` la scrive anche quando le sotto-issue erano già state trovate (il lavoro è una madre) | `bin/tollgate_flow/adopt.py:432-433, 462, 468-476`; `tests/test_adopt.py:756` |
| `record_plan_from_github` ha un solo chiamante, `adopt`; le letture delle fette da GitHub stanno in `tollgate_flow.slicegh` | `bin/tollgate_flow/adopt.py:462` |
| `ghops.close_parent` chiude la madre solo con almeno `n` fette di tollgate trovate su GitHub e nessuna aperta (contate dalle sotto-issue con il marcatore e l'autore dell'agente) | `bin/tollgate_core/ghops.py:921-960` |
| `board align` guarda solo i lavori aperti; il gate dà rosso `issue_invalid` se l'issue del lavoro non è aperta | `bin/tollgate_core/board_cli.py:469-470`; `bin/tollgate_gate/evaluate.py:715-716` |
| Il flusso chiama `gh auth status`, `gh pr list`, `gh pr view --json`, `gh pr create` e `gh api` senza `--include`, con `--paginate`, `--jq` e `--method PATCH` | `bin/tollgate_flow/gh.py:35-170`; `bin/tollgate_flow/start.py:276-277` |
| Un lavoro passa a `closed` (evento `merge_detected`) solo in `prstate.detect`, chiamato da `start` in ripresa, `sync`, `open-pr` e `finish check`; nessun hook lo fa. La ripresa di un lavoro unito risponde «lavoro #N chiuso: la PR è stata unita» | `bin/tollgate_flow/prstate.py:34-49`; `bin/tollgate_flow/start.py:163-171` |
| Un L1 non ha la fase `approval`: `approve plan` vale solo per L2. `start --spec` vuole la spec già sul ramo predefinito con la sua approvazione (fette 2..n); la fetta 1 parte con `/tollgate:start #N L2` e la spec scritta nel worktree | `bin/tollgate_core/phases.py:13-17`; `bin/tollgate_flow/l2acts.py:40-51, 284`; `bin/tollgate_flow/start.py:371-392`; `spikes/run-b1-flow.sh:270-280` |
| Un lavoro è medio con almeno 4 task nel piano | `bin/tollgate_analysis/worksize.py:15` |
| Il passo di C3 con 11 giri avversariali è durato 1.311 s, con il tetto di 2.400 s | `docs/verifiche/2026-12-15-c3-prova-flusso.md:30`; `spikes/run-b1-flow.sh:97` |
| La CI fa il checkout senza `fetch-depth`: un clone di un solo commit | `.github/workflows/ci.yml:22-25` |
| Il flusso chiama `gh api repos/{owner}/{repo}/…` e `gh pr …` senza `--repo`: il wrapper della guardia legge `origin`, lo confronta con i repo ammessi, espande i segnaposto e aggiunge `--repo`; oggi fa `execv` | `bin/tollgate_flow/gh.py:51-170`; `spikes/gh-p4/ghwrap.py:25-44, 57-73` |
| `set_field` su una bozza della bacheca di progetto crea i campi e le colonne solo se riceve `repo`, e con `repo` fa `_own_repo` e `_heal` (`RepoCounts`, `LinkRepo`) | `bin/tollgate_core/ghops.py:557-578, 640-668` |
| Un rifiuto della guardia esce senza stato HTTP: lo svuotatore lo legge come rete assente | `bin/tollgate_core/ghcli.py:337-359` |
| `board-errors.log` lo scrive `ghdrain.log_error`; `ghops.Clients` con il token delle bacheche lo costruisce oggi solo lo svuotatore | `bin/tollgate_core/ghdrain.py:54, 106-115, 200, 274` |
| `boards.has_card` è vero per ogni lavoro medio o grande, anche senza voci; le voci della scheda di S1 stanno nel gruppo della madre | `bin/tollgate_core/boards.py:412-421, 773-780` |
| `outbound.check` vuole `ghqueue.forbidden_now()` | `bin/tollgate_core/ghqueue.py:178` |
| `stops.decide` registra `stop_asked` anche fuori da un lavoro (`work` nullo); attese, assegnazione e avviso sono per lavoro | `bin/tollgate_checks/stops.py:55-61`; `bin/tollgate_core/boards.py:291-306` |
| `start._slice_of` chiama `git.text_at` senza `try` | `bin/tollgate_flow/start.py:395-429` |
| `github.parent(state, cwd, slug, n) -> int \| None`: un 404 dà `None`; senza `number` intero è un `GhError`. `evaluate.slice_child` confronta la madre solo per numero | `bin/tollgate_gate/github.py:164-175`; `bin/tollgate_gate/evaluate.py:59-68, 750-755` |
| `_asks_user` e `json_str` prendono la **prima** occorrenza di `"tool_name"` nel testo | `bin/tollgate_hooks/runner.py:32-33, 202-206`; `hooks/run:30-46` |
| `kick_notifier` non parte se l'unica voce `telegram` è illeggibile (F5) | `bin/tollgate_core/ghdrain.py:784-813` (F5 alle righe 797-799) |
| `fakegh._new_options` accetta qualunque colore | `tests/fakegh.py:627-640` |
| `ghops.repo_counts` non ha chiamanti; `_repo_id` ha già la cache | `bin/tollgate_core/ghops.py:315, 640` |
| Nessun file di `bin/` usa oggi `json_extract` o `json_valid` | ricerca su `bin/` e `tests/` |
| La versione sta in `bin/tollgate_core/__init__.py` (`VERSION`); il repo non ha una copia del gate né `VERSION`/`FINGERPRINT` (li genera `install.py` nei repo dell'utente); `gate/` ha `workflows/` e `PINS`; `test_version_in_docs_matches` legge anche `docs/uso/emergenze-e-aggiornamenti.md` | `tests/test_manifest.py:97-98`; `bin/tollgate_gate/install.py:2, 98`; `tests/test_docs.py:513-520` |
| L'unico chiamante di `github.parent` è `verdict` | `bin/tollgate_gate/verdict.py:151` |
| `hooks/run` legge `tool_name` alle righe 49, 63 e 82, e con la stessa `json_str` anche `cwd`, `session_id`, `agent_id`, `file_path` | `hooks/run:49-182` |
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
| Nella testata del `README.md` (righe 1-6) ci sono lo SHA dopo «unito su `main`» (P4 e B3-bis senza SHA lì), la data in parole («3 novembre 2026», «1° novembre 2026») e il modo («fast-forward», «in un solo commit», «commit di merge», per P2 «con il merge»). La data manca per P2, P3a, P3b, P3c e P4. La riga dello squash nel corpo del commit può andare a capo (`72ed64c`) | `docs/sdd/*/README.md:1-6`; `git show -s --format=%b 72ed64c` |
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
- **Nessun test parla con GitHub vero:** il `gh` dei test è `tests/fakegh.py`. GitHub vero solo in C6b, solo da `spikes/c6/prova.py` e dalle sessioni che lancia, sempre dalla guardia: profilo `c6` per il controller, `c6-flusso` per tollgate, gli hook, lo svuotatore, `claude -p` e la sessione dell'utente. L'unica eccezione sono i comandi `git` del flusso verso il solo `origin` del clone del repo di prova (`git fetch origin`, `ls-remote`, il `push` del ramo in `finish open-pr`, anche con `lease`: `openpr.py:4, 196`, `gitw.py:141-145`), che passano dal `git` di sistema (specifica della prova). La caduta finta ferma `gh`, non `git`.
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
2. **Il modulo `tollgate_core/history.py` riconosce i lavori ma non scrive in coda.** Le scritture passano da `boards` (produttore già coperto): la funzione nuova `submit_history_draft` per le bozze e la già esistente `submit_card` per le schede delle issue. Anche il controllo a secco dell'anteprima sta in `boards` (`boards.history_check`, che usa `outbound.normalize`, `outbound.check` e `ghqueue.forbidden_now()`). Così `history.py` non importa `ghqueue`, non entra in `COVERED_PRODUCERS` né nei `QUEUE_READERS`, e i canarini guardano il payload nuovo in `boards`. I `ghops.Clients` per `merged_prs` e per il Viewer li costruisce `cli.py` e li passa a `history.run` (parametro `clients`), con una funzione nuova di `ghdrain`, `board_clients(state) -> ghops.Clients | None` (la stessa costruzione di `ghdrain.py:200, 274`, `None` senza token), così il token si legge in un solo modulo. Il comando `board history` sta in `cli.py`, radice di composizione, non in `board_cli.py` (che è tra i `QUEUE_READERS`). *Costo:* `boards.py` cresce di circa 40 righe.
3. **Tre fonti, e una sola crea il lavoro:**
   - **(a) le PR unite con il blocco** (repo che usano tollgate): chiave = repo più issue (`slice.issue` per una fetta);
   - **(b) le cartelle di `docs/sdd/`** con `README.md`, `progress.md` e la riga 1 `# SDD ledger — plan: <percorso>` di un piano presente nel repo, e «unito su `main`» nella testata: chiave = il nome della cartella;
   - **(c) i commit di unione** a due genitori sul primo genitore del ramo predefinito, con l'oggetto esatto `^merge ([a-z0-9][a-z0-9.-]*): (.+)$`, che nessuna cartella di (b) cita con lo stesso SHA: chiave = lo SHA.

   Piani principali, `docs/verifiche/` e commit di tipo squash o avanti veloce **non creano lavori: riempiono campi**. Una cartella di (b) il cui piano coincide con il `plan` del blocco di una PR di (a) non crea una seconda scheda: vince (a). **Perché:** i lavori nascono da una sola fonte, e i doppioni tra fonti non possono esistere; la fonte (c) serve per P0 e P1, che non hanno cartella. *Costo se sbagliata:* un lavoro con una forma diversa non si recupera, e l'anteprima lo mostra come assente.
4. **Le issue chiuse senza una PR con il blocco non si recuperano** (inventario 7.2): sarebbero issue chiuse a mano, doppioni, `wontfix`. *Costo:* un lavoro fatto con tollgate di cui la PR ha perso il blocco resta fuori; l'anteprima ne dà il conto («PR unite senza blocco: N»).
5. **Il lavoro con l'issue (fonte a) ha la scheda dell'issue** sulla bacheca di progetto, con `submit_card(..., work_issue=issue, target_issue=issue, work=None)`; per una fetta `work_issue` è la madre e `target_issue` la sotto-issue, come fa il flusso (`boards.py:412-421`), così le voci di S1 coincidono con quelle che il lavoro vivo avrebbe messo. Il recupero salta un'issue che ha un lavoro **aperto** in `work_items` (la scheda la tiene `refresh`) o che ha già la voce `Status` in coda: lo dice una funzione nuova, `boards.history_card_queued(conn, repo_key, work_issue, target_issue) -> bool`, con `ghqueue.peek` sulla chiave di quella voce (non `has_card`, che è vero per ogni lavoro medio anche senza voci). Un lavoro tracciato e chiuso senza voci, il caso che `boards._round` lascia «al recupero (C6)», la riceve. La madre non ha scheda propria. *Costo:* nessuno visibile; i tre casi hanno un test.
6. **Il lavoro senza issue (fonti b e c) ha una bozza, e il valore su bozza ha un tipo suo.** `draft` prende la chiave `("project", "slot")` con `slot` (tipo `title`) obbligatorio. Il valore di un campo su una bozza è un tipo nuovo, `draft_value` (`project`, `slot`, `field`, `value`; chiave `("project", "slot", "field")`; `replace`), così la chiave di `field_value` sulle issue resta **byte per byte** quella di oggi (un test lo fissa). `field_value` con `target = "draft"` non ha produttori e resta com'è. Lo svuotatore calcola il `ref_key` di un `draft_value` con `item_key("draft", repo_key, issue, {"project": …, "slot": …})`, e `ghops._run_draft_value` lo esegue con `set_field(..., target="draft", ref=ref_key, repo=<repo della voce>)`: con `repo` la bacheca di progetto riceve i campi di `WORK_FIELDS` e le colonne (`ghops.py:557-578`). Lo slot è `h:<nome della cartella>` oppure `c:<sha a 12 cifre>`. **Perché:** con issue 0 due bozze avrebbero la stessa chiave; `draft` non ha produttori e `tests/test_ghqueue.py`, `tests/test_ghops.py` e i `CLEAN` dei canarini, che lo usano senza `slot`, cambiano nel Task 1. *Costo:* un tipo in più nella coda.
7. **I campi di una scheda recuperata sono pochi:**
   - `Status` = «Fatto» e `Fase` = «chiuso»;
   - `PR` = `#n unita` (fonte a);
   - `Livello`, dal blocco (fonte a);
   - `Taglia`, solo quando la decisione 30 la ricava;
   - `Ultima attività` = la data dell'unione: `AAAA-MM-GG HH:MM` UTC da `merged_at` o dal commit di unione, `AAAA-MM-GG` dalla sola data in parole della testata.

   Gli altri campi non si mandano. `Token (migliaia)` resta vuoto anche quando c'è `subagents.tokens`, perché sono i token dei soli subagenti, non il totale. Il corpo della bozza è composto solo da campi riconosciuti, mai da righe copiate: registro (percorso), piano (percorso), unione (SHA, data, modo), task completati (un numero), esito della prova come elenco chiuso (`riuscita`, `riuscita (composita)`, `non riuscita`), solo se il registro cita il rapporto. Mai un costo, mai una riga `Ruling:` o altro testo libero dei documenti (progetto 7). *Costo:* le schede recuperate dicono meno di quelle vive; è voluto («non inventa»).
8. **Le date:**
   - un commit a due genitori o uno squash dichiarato dà la data del commit, e il giorno si confronta con la testata **nel fuso scritto nel commit** (`%cI`), non in UTC: B4 (`a1098ea`) è dell'8 novembre in UTC e del 9 nell'ora del commit, e la testata dice 9; il campo `Ultima attività` resta in UTC (decisione 7);
   - per un avanti veloce vale solo la data della testata;
   - se la testata e il commit danno due giorni diversi, la data resta vuota e l'anteprima lo scrive;
   - una data mancante resta vuota (P2-P4).

   Le espressioni si leggono dopo aver ridotto ogni sequenza di spazi e a capo a uno spazio (la riga dello squash può andare a capo). *Costo:* alcune schede senza data.
9. **Un solo evento per corsa, `history_run`, senza lavoro.** I dati sono `repo`, `apply`, i conti per fonte e `queued`/`kept`/`skipped`/`off`; mai un valore preso dai documenti. È questo l'evento «recuperato» del progetto 9 e della riga C1→C6. **Perché:** gli eventi per lavoro vorrebbero righe in `work_items`, e il progetto lo vieta. *Costo:* `tollgate events` non mostra un evento per ogni lavoro passato; le schede invece ci sono.
10. **Il repo senza `origin`** (il caso del repo locale di tollgate): `board history --slug OWNER/NOME` vale solo quando `origin` manca, e allora il `repo_key` è `github.com/<owner>/<nome>` in minuscolo (`ghqueue.submit` salta ogni `repo_key` che non è di github.com, `ghqueue.py:215-216`); con `origin` presente lo slug deve coincidere, altrimenti il comando rifiuta prima di ogni lettura di rete. Senza `tollgate.toml` sul ramo predefinito (o senza `origin`) la configurazione è `config.DEFAULTS` (`board.enabled` vero). Prima di mettere in coda, `history.run` confronta il proprietario dello slug con il viewer del client `board` (una lettura) e rifiuta se diverso: `_run_draft` non passa da `_own_repo`, e una bozza nascerebbe prima del rifiuto del `field_value`. *Costo:* un'opzione e una lettura in più.
11. **Il costo in richieste:**
    - le letture delle PR sono al più 3 pagine da 100 (`HISTORY_PR_PAGES = 3`), in linea, con il client `board` (il token delle bacheche ha `repo`: la decisione mette la rotta nuova di `CLIENT` sul client `board`, perché il recupero è una funzione delle bacheche). Oltre le 3 pagine l'anteprima scrive «PR più vecchie non lette»;
    - le scritture vanno in coda: una bozza e 3-4 valori per lavoro;
    - per tollgate stesso sono circa 25 lavori, quindi circa 100-125 voci, smaltite da `board sync` in più giri, sotto gli 80 al minuto grazie a 1 s tra due scritture;
    - una seconda corsa ha lo stesso payload e dà `kept`: zero chiamate;
    - tutte le bozze di un repo stanno in un gruppo solo della coda (issue nulla): una voce in attesa ferma le altre fino al suo tentativo dopo, e una voce rifiutata si abbandona al terzo tentativo e poi libera il gruppo.

    *Costo se la stima è bassa:* più giri di `board sync`.
12. **I titoli:**
    - fonte (a): `#<issue> <titolo della PR>`;
    - fonte (b): il nome della cartella senza la data (`tollgate-c4b-1-bacheche`);
    - fonte (c): `<ramo>` dell'oggetto.

    In più, il filtro `outbound` toglie da ogni campo `title` i caratteri di controllo della direzione (U+202A-U+202E e U+2066-U+2069). Chiude la voce di C5 sui titoli con U+202E, in un punto solo e per tutti i tipi. `$(…)` resta: non c'è nessuna shell. *Costo:* un titolo con quei caratteri cambia.
13. **Il gate confronta anche il repo della madre.** `github.parent` restituisce `ParentRef(number, repo)`, dove `repo` è `owner/nome` letto da `repository_url` (`…/repos/<owner>/<nome>`), oppure `None` se il campo manca. `evaluate.slice_child` dà rosso `slice_not_child` se il repo è noto e diverso da quello della PR. Senza il campo resta il confronto per numero, con un avviso nel verdetto. Il campo è obbligatorio nello schema ufficiale; la prova di C6b lo vede dal vivo (Task 12, passo «madre»). *Costo se sbagliata:* con un campo diverso dal vero il gate torna al solo numero, e la prova lo dice.
14. **Versione 0.5.0 in C6a**, perché cambiano il gate (decisione 13), la CLI (`board history`) e due tipi della coda. Nei repo con tollgate il gate nuovo arriva solo dopo `/tollgate:init --update` e l'unione della PR `tollgate-config/0.5.0`. C6b non cambia la versione, salvo una correzione di codice trovata dalla prova (allora 0.5.1, con la sua Ruling). *Costo:* un aggiornamento del gate per l'utente.
15. **F3 senza `json_extract` fragile.** `slicing.open_plans(conn, repo_key, *, want: str) -> list[PlanRow]`, con `PlanRow(work: int, issue: int, key: str, value: dict | None)` (anche le righe `slice_of:` per `want="closed"`), legge i piani con un filtro in SQL che salta solo le righe JSON valide e chiuse: `CASE WHEN json_valid(value) THEN <condizione> ELSE 1 END`, così una riga guasta arriva al decodificatore: `open_plans` la restituisce con `value` `None` (con `work` e `issue`, così `boards.log_error_once` sa di quale lavoro è), senza fermare gli altri piani, e ogni lettore la salta come oggi salta un `DbError`. Un `rebuild` riuscito toglie `slice_plan_bad:<work>` nella stessa transazione. Le condizioni, una per lettore: `advance` salta i piani con `complete` vero **e** `close_sent` vero; `pending_cards` salta in più solo se nessuna fetta `k ≥ 2` di `linked` manca da `cards` (con `json_each`; la fetta 1 sta in `linked` ma mai in `cards`, `slicing.py:509, 529-531`), così una scheda non segnata perché la coda era spenta si riprova; i test usano piani della forma vera, con la fetta 1 in `linked`; `_closed_slices` salta quelli con `close_sent` vero. Lo scan pre-flight misura `sqlite3.sqlite_version` su `python3.11`, su `python3` e nella CI (le funzioni JSON sono nel SQLite dalla 3.38); se una versione non le ha, una `Ruling:` sostituisce il filtro SQL con un controllo di testo su `value` prima di `json.loads`. **`repo_counts` non ha chiamanti:** la voce della cache di `RepoCounts` si chiude senza codice, con il motivo nel piano principale. Test: 200 piani chiusi più uno guasto, e `advance` ne decodifica uno solo. *Costo:* una query da mantenere.
16. **Il piano delle fette guasto:**
    - `board-errors.log` ha un tetto di 256 KiB, poi ruota in `board-errors.log.1`, uno solo: il tetto sta in `ghdrain.log_error`, l'unica funzione che scrive il file, e `boards` la usa;
    - lo stesso guasto dello stesso piano si scrive una volta al giorno (`meta` `slice_plan_bad:<work>` con la data);
    - il rimedio per l'utente è `tollgate board slices rebuild <issue madre>`, collegato in `cli.py` (radice di composizione) a una funzione nuova `tollgate_flow.slicegh.rebuild(state, conn, cwd, work_row) -> RebuildResult`: legge le sotto-issue della madre da GitHub (le letture di `slicegh`), e **solo se la lettura riesce** chiede `sì`, sostituisce in una transazione `slice_plan:` e `slice_of:` con il piano ricostruito (`record_plan_from_github`, con il permesso di sostituire un piano guasto) e scrive l'evento nuovo `slice_plan_rebuilt` (`parent`, `n`). Se la lettura non riesce il piano guasto resta e il comando lo dice: non c'è mai un momento senza piano, quindi la PR della fetta 1 non chiude la madre.

    La riga di `board status` sul guasto indica il comando. *Costo:* un sottocomando e un tipo d'evento in più (riga `**Tipi:**` della spec 18.4).
17. **La fetta vecchia dopo una nuova approvazione:**
    - `slicing.advance` legge `n` dal piano corrente della madre, quando c'è sulla macchina, non da `slice_of:` della fetta, e riscrive `slice_of:` con `n` nuova sotto il lucchetto;
    - la voce `parent_close` porta `n` del piano corrente; senza il piano della madre su questa macchina porta `n` di `slice_of:`, e la protezione resta quella di `ghops.close_parent`: la madre si chiude solo con almeno `n` fette di tollgate trovate su GitHub e nessuna aperta. Il rischio che resta (le sotto-issue nuove non ancora create quando la fetta vecchia si unisce, senza piano locale) va scritto in `limiti.md`.

    Test: piano da 2 rifatto a 3, fetta 1 vecchia avviata prima, madre non chiusa con 2 fette su 3. *Costo:* nessuno visibile.
18. **`adopt`, `start` e `advance`:**
    - nel ramo `except` di `adopt`, se le sotto-issue erano già state trovate (il lavoro è una madre) non si scrive `slice_of:`; negli altri casi resta com'è, compresi i tre rami dell'approvazione d'altri;
    - `start._slice_of` prende `GitError` e `OSError` di `git.text_at` come `adopt`;
    - `advance` rilegge la riga sotto il lucchetto prima di saltarla;
    - il test `test_adopt_github_error_without_foreign_approval_records_nothing` cambia nome in `test_adopt_github_error_records_slice_of_with_parent`.

    *Costo:* nessuno.
19. **`_asks_user` e `json_str` non dipendono dall'ordine delle chiavi:**
    - `_asks_user` legge il JSON con `json.loads` e guarda `tool_name` di primo livello; se il testo non si legge, ripiega sulla regex di oggi;
    - in `hooks/run` una funzione nuova `json_top_str`, un `awk` che segue la profondità delle graffe e salta le stringhe, legge le chiavi di primo livello; la usano le tre letture di `tool_name` (righe 49, 63, 82) e quelle di `cwd`, `session_id` e `agent_id`; `json_str` resta per `file_path`, che sta dentro `tool_input`, e per `agent_type`, `path`, `command_name` e `command_args` (`hooks/run:69, 85, 116, 119`);
    - `json_top_str` distingue «chiave assente» (stdout vuoto, uscita 0: per `agent_id` è il caso normale del coordinatore) da «testo illeggibile» (uscita 2); solo nel secondo caso il wrapper ripiega su `json_str`, così un `AskUserQuestion` non si nega mai e un `agent_id` annidato non si scambia per quello del subagente.

    Test con `tool_input` prima di `tool_name`, con una chiave `"tool_name"` dentro `tool_input` e con un testo rotto. *Costo:* una funzione `awk` in più nel wrapper.
20. **F5, M6 e M10 del notificatore:** in `kick_notifier` una voce `telegram` illeggibile non impedisce la partenza: il notificatore la abbandona (`mark_failed`, come lo svuotatore fa con le voci `github` di `broken`) e manda le altre. M6: l'invio ha una scadenza complessiva (`NOTIFY_TIMES.horizon`), non solo quella di ogni chiamata. M10: un timbro `--stamp` nel futuro non tiene fermo il notificatore (si tratta come l'ora attuale). **F4 resta un limite scritto**, perché non c'è una correzione semplice con gli hook in parallelo (piano principale, sezione 8); C6b lo osserva dal vivo solo se capita. *Costo:* nessuno; se M6 o M10 nel codice sono diversi da come li riassume il piano principale, lo scan lo scrive come `Ruling:`.
21. **I documenti di `bacheche.md`:** M2 (`board notify-wait` va nel gruppo «quando il token c'è») e «una domanda» allineata a «Quando la scheda resta indietro». Nella stessa pagina entra la sezione nuova «Recuperare la storia». *Costo:* nessuno.
22. **`fakegh` ha l'elenco chiuso degli otto colori** (F7): un colore fuori elenco dà l'errore GraphQL che GitHub dà a un valore d'enum sbagliato. La prova di C6b vede dal vivo che le colonne nascono senza errori. *Costo se l'elenco è sbagliato:* un test rosso su un colore vero, visto subito.
23. **Due profili della guardia (C6a, Task 8): `c6` per il controller e `c6-flusso` per `claude -p`, gli hook e lo svuotatore.**
    - Il repo di prova ha nome `tollgate-prova-c6-<parola>`, con `<parola>` in `[a-z0-9-]{1,20}`, e lo dà la variabile `C6_REPO`; il proprietario viene da `git config user.name`.
    - **Su quale repo va un comando.** Per i comandi con i segnaposto `{owner}`/`{repo}` o senza `--repo` (quelli di `tollgate_flow/gh.py`) il wrapper legge `origin` della cartella corrente, vuole `OWNER/<C6_REPO>`, espande e aggiunge `--repo`, poi controlla, come il profilo `flow`; da una cartella con un altro `origin` il comando è rifiutato. Per `gh api` con un percorso esplicito (le chiamate di `ghcli`, che partono dalla cartella di stato) il controllo è sul percorso.
    - **`c6-flusso`** ammette un elenco chiuso ricavato dal codice: ogni chiamata di `tollgate_flow/gh.py` (`auth status`, `pr list`, `pr view --json`, `pr create`, `issue view`, `api` con `--paginate`, `--jq`, `--method PATCH` e senza `--include`), di `ghcli` (`api --include`, `--hostname github.com`) e di `init`; le rotte REST e i documenti GraphQL sono quelli delle costanti di `tollgate_core.ghqueries`, sul solo repo di prova e sui soli Project registrati. Non ammette `pr merge`, `issue close`, `repo create`, né alcuna cancellazione. La regola di `state_reason` (`completed`, `not_planned`) vale anche qui, perché `parent_close` parte dallo svuotatore.
    - **`c6`** ammette in più: `repo create OWNER/<C6_REPO> --private` una volta; `repo view`; `pr merge --merge`; `issue close` e `issue reopen` (la regola di `state_reason` ammette `completed` e `not_planned`, memoria C5); `run view` e `run list`; i due documenti di cancellazione propri della prova in `spikes/c6/queries.py` (`deleteProjectV2`, `deleteProjectV2Item`), solo su id registrati; `GET repos/OWNER/<C6_REPO>/issues/<n>/parent` (modo `madre`); la creazione delle issue dei lavori sul repo di prova con il corpo dai file di `input/` (modo `issue`); per la storia di tollgate (decisione 32) le letture `GET repos/OWNER/tollgate/pulls`, il Viewer dei due client, `RepoCounts` e `LinkRepo` su `OWNER/tollgate` e i documenti dei Project sul solo `tollgate · tollgate`; `gitcheck` per il push e il clone del repo di prova e per il push di `main` del progetto, come `p5`.
    - **I Project registrati:** il wrapper legge le risposte dei documenti che elencano o creano Project e registra in `C6_DIR/creati.json` gli id dei Project con titolo `tollgate`, `<C6_REPO> · tollgate` o `tollgate · tollgate`, e gli id delle voci che crea in quei Project. Una mutazione con un `projectId`, un `itemId` o un `draftIssueId` non registrato viene rifiutata. Le cancellazioni valgono solo per il Project del repo di prova e per la voce del repo di prova sulla bacheca `tollgate`.
    - **I corpi delle chiamate:** `ghops` passa il corpo di ogni chiamata GraphQL e di ogni scrittura REST in un file `--input` sotto `<stato>/tmp` (`ghcli.py:413-423`). Il wrapper accetta `--input` solo sotto quella cartella (il percorso viene da `paths.resolve_state()`, mai scritto nei file), legge solo quei file e non li registra: è l'unica lettura nello stato vero, come `P4_TMP` del profilo `c4`.
    - **Gli id delle bozze:** il wrapper registra anche l'id del contenuto della bozza (`projectItem.content.id`, il `draftIssueId` di `upsert_draft`, `ghops.py:496-511`), non solo l'id della voce, così un `UpdateDraft` su una bozza della storia passa.
    - **Il wrapper non fa più `execv`:** lancia il `gh` vero con `subprocess`, ne legge l'uscita per registrare gli id e la ripete tale e quale; `creati.json` si scrive sotto un lucchetto (`fcntl.flock`), perché lo usano più processi insieme. Ogni rifiuto scrive una riga `RIFIUTATO` nel registro della guardia: lo svuotatore lo legge come rete assente, quindi `prova.py` conta le righe `RIFIUTATO` dopo ogni passo, e più di zero è la fermata `scelta`.
    - Il wrapper non toglie `GH_TOKEN`: è il modo in cui `ghcli` passa il token delle bacheche, come nel profilo `c4`. Rifiuta con `GH_DEBUG` impostata e gli endpoint dei segreti.

    Test: ogni comando che `fakegh` registra in un lavoro L1 intero, in un lavoro L2 a tre fette e in uno svuotamento passa da `c6-flusso`; ogni comando che `fakegh` registra nei modi del controller (`repo`, `gate`, `issue`, `merge`, `stato`, `sync`, `align`, `chiudi-issue`, `riapri-issue`, `madre`, una corsa intera di `storia` e di `storia-tollgate`, `registra`, `pulisci`) passa da `c6`; un comando con i segnaposto da una cartella con un altro `origin` è rifiutato; i rifiutati della decisione sono rifiutati. *Costo se troppo stretto:* la prova si ferma a un rifiuto della guardia, e il controller lo chiede all'utente (fermata `scelta`).
24. **«GitHub giù» dal vivo:** il wrapper `gh` della prova guarda un file interruttore, `C6_DIR/giu`. Se il file c'è, esce con 1, senza stdout, con lo stderr di `fakegh` `network_down`. È la forma «rete assente», che non apre blocchi. La caduta si accende **a lavoro già avviato**: dopo il passo `piano` del lavoro medio e prima del passo `esegui`, e si spegne dopo `esegui` (almeno 2 minuti). Durante la caduta `prova.py stato` deve mostrare voci in attesa; dopo, `prova.py sync` deve dare zero abbandonate. *Costo:* nessuno su GitHub.
25. **Lo stato vero** (scelta dell'utente del 18/12/2026). Prima del primo contatto il controller controlla che lo stato non abbia lavori né eventi, senza aprire il token né i file dello stato: `tollgate snapshot` senza lavori e `tollgate events --after-seq 0` senza righe; altrimenti si ferma con `stato non vuoto`. La cartella della prova (`C6_DIR`) sta fuori dal repo, dallo stato e dalle cartelle del token e di `gh`. *Costo:* dopo la prova lo stato vero contiene i lavori di prova; è voluto, e la chiusura lo dice all'utente.
26. **Il plugin nella prova:** le sessioni `claude -p` e la sessione interattiva dell'utente usano `--plugin-dir` su una copia del ramo `c6b-prova` in `C6_DIR/plugin`, come le prove di C2 e C3. Superpowers resta quello installato. L'installazione vera di tollgate (marketplace locale) è un passo dell'utente alla chiusura (Task 13). *Costo:* nessuno.
27. **La pulizia** (Task 12):
    - prima di cancellare, `prova.py stato` deve dare zero voci in attesa per il repo di prova: lo svuotamento è di tutta la macchina, e una voce rimasta ricreerebbe il Project al primo `board sync` dopo (`find_or_create_project`);
    - il controller cancella solo ciò che `creati.json` registra: il Project `REPO-DI-PROVA · tollgate` (`deleteProjectV2`) e la voce del repo di prova sulla bacheca principale `tollgate` (`deleteProjectV2Item`), che resta perché è la bacheca vera dell'utente;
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
30. **I lavori piccoli restano fuori dalla bacheca anche nel recupero** (scelta dell'utente, progetto 4.2). Dalla fonte (a): un blocco con `level` `L0` è piccolo; con `L1` il recupero conta i task del piano (`plan` del blocco, letto con `git show <sha del merge>:<plan>` se il file c'è) con le soglie di `worksize` sui task, e senza il piano un L1 conta come piccolo; `L2` è medio o grande. Fonti (b) e (c), i lavori di tollgate, sono tutti fuori da questa regola: non hanno blocco né livello, e la scelta dell'utente del 18/12/2026 li vuole sulla bacheca. L'anteprima dà il conto dei piccoli saltati. *Costo se sbagliata:* un L1 medio per le aree (non per i task) resta fuori; meglio fuori che dentro, come dice la scelta.
31. **Il costo della prova ha un tetto.** I conti: un L2 a una fetta è costato 19,55 e 23,64 USD; il lavoro grande sono tre fette L2, con l'audit a lenti sulla prima (da 16 a 30 cicli di `spec-auditor` su Fable, stimati da 10 a 25 USD) e le fette 2 e 3 dalla fase `plan` (circa 10-15 USD ciascuna); più un L0, un L1 e il lavoro della domanda (circa 3-5 USD). Totale stimato da 55 a 85 USD equivalenti. **Oltre 110 USD equivalenti** il controller si ferma con la fermata `prova` e chiede. I tempi: un passo ha il tetto di 45 minuti, salvo `audit-lenti` che ha 120 minuti (16-30 cicli di `spec-auditor`, a circa due minuti a giro come in C3). Un passo ucciso dal tetto conta come un tentativo; la ripresa rilancia `/tollgate:spec-audit`, e quanti giri riprende lo dice lo scan di C6b leggendo `bin/tollgate_flow/audit.py` (una `Ruling:`). *Costo:* nessun addebito; il tetto evita che un giro storto consumi la quota senza che l'utente lo sappia.
32. **La storia di tollgate passa dalla guardia**: un modo `storia-tollgate` di `prova.py`, che lancia `board history --slug OWNER/tollgate` (anteprima, poi `--apply`) con il `gh` del profilo `c6`, che per quel modo ammette le letture delle PR di `OWNER/tollgate` e il solo Project `tollgate · tollgate`; poi `board sync` lanciato da `C6_DIR` (lo svuotamento non dipende dalla cartella). *Costo:* nessuno.
33. **Il lavoro della domanda dal vivo.** Attese, assegnazione e avviso sono per lavoro: per vederli serve un lavoro aperto. Il controller avvia un quarto lavoro piccolo (`domanda`, L0) con `prova.py lavoro domanda start`; l'utente apre una sessione interattiva nel worktree di quel lavoro, con il `gh` della guardia (`c6-flusso`) in testa al `PATH`, fa la domanda e risponde dopo 3 minuti; poi il controller abbandona il lavoro con `prova.py lavoro domanda abbandona` (`/tollgate:abandon`). Per la voce di C1 (ordine delle chiavi), la copia del plugin in `C6_DIR/plugin` ha un hook in più, solo nella copia, che scrive in `C6_DIR/chiavi-hook.log` l'ordine delle chiavi di primo livello dell'ingresso di `PreToolUse` per `AskUserQuestion`, senza valori. *Costo:* un lavoro piccolo in più nel repo di prova, abbandonato.

---

## Review Focus

1. **Una seconda corsa di `board history --apply` non crea niente:** zero voci `queued`, tutte `kept`, e nessuna bozza nuova nel `fakegh`. Test nel Task 4.
2. **Una cartella di `docs/sdd/` copiata prima del merge**, con la testata che non dice «unito», non diventa un lavoro (P2 su `main` aveva una riga «merge su main NON eseguito» nel ledger). Test nel Task 3.
3. **Un titolo o un corpo con un percorso di casa, un token o un link non di GitHub** non esce. L'anteprima lo dice senza mettere in coda (usa `outbound.normalize` e `outbound.check`); con `--apply` la voce va `skipped` una volta sola, grazie alla memoria dei rifiuti di `boards`. Test nel Task 4, con il canarino nel Task 1.
4. **Un repo con `origin` diverso da `--slug`** rifiuta prima di ogni lettura di rete. Test nel Task 4.
5. **Un'interruzione di GitHub durante la lettura delle PR** (fonte a): il comando esce con un messaggio, senza mettere in coda una lista a metà. Test nel Task 4, con `network_down` dopo la prima pagina.

---

## Mappa dei file

| File | Cosa cambia | Task |
|---|---|---|
| `bin/tollgate_analysis/outbound.py` | `draft` con `slot`; tipo `draft_value`; caratteri di direzione tolti dai `title` | 1 |
| `bin/tollgate_core/ghdrain.py`, `bin/tollgate_core/ghops.py` | `board_clients` (Task 4), `ERRORS_CAP` in `log_error` (Task 5); `ref_key` di `draft_value`, `_run_draft_value`; F5, M6, M10 in `kick_notifier` e nel notificatore | 1, 6 |
| `tests/fakegh.py` | colori chiusi (F7); PR chiuse con `merged_at` e corpo; `…/parent` con `repository_url` | 1, 2, 7 |
| `bin/tollgate_core/ghqueries.py`, `bin/tollgate_core/ghops.py` | rotta `pulls_closed` e riga di `CLIENT` (client `board`); `MergedPr`, `merged_prs` | 2 |
| `bin/tollgate_core/history.py` (nuovo) | riconoscimento dei lavori passati e `run` | 3, 4 |
| `bin/tollgate_core/boards.py` | `submit_history_draft`, `history_values`, `history_check`, `history_card_queued`; `log_error_once` | 4, 5 |
| `tests/test_ghqueries.py` (nuovo) | `test_ghqueries_has_no_imports` | 2 |
| `bin/tollgate_gate/model.py` | `closes_parent_repo` | 7 |
| `docs/uso/limiti.md` | fetta vecchia senza piano locale (Task 5), confronto della madre (Task 7) | 5, 7 |
| `bin/tollgate_core/cli.py` | `board history`, `board slices rebuild` | 4, 5 |
| `bin/tollgate_core/board_cli.py` | la riga del piano guasto in `board status` | 5 |
| `bin/tollgate_core/events.py`, spec 18.4 | tipi `history_run`, `slice_plan_rebuilt` | 4, 5 |
| `bin/tollgate_core/slicing.py` | F3, piano guasto, fetta vecchia, `advance` sotto il lucchetto, sostituzione di un piano guasto | 5 |
| `bin/tollgate_flow/slicegh.py`, `bin/tollgate_flow/adopt.py`, `bin/tollgate_flow/start.py` | `rebuild`; ramo `except`; `GitError` | 5 |
| `bin/tollgate_hooks/runner.py`, `hooks/run` | `tool_name` di primo livello | 6 |
| `bin/tollgate_gate/github.py`, `bin/tollgate_gate/evaluate.py`, `bin/tollgate_gate/verdict.py` | `ParentRef` e il confronto del repo | 7 |
| `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json`, `docs/uso/emergenze-e-aggiornamenti.md`, `tests/test_manifest.py`, `tests/test_docs.py` | 0.5.0 | 7 |
| `spikes/gh-p4/ghguard.py`, `spikes/gh-p4/ghwrap.py`, `spikes/c6/` (nuovo: `prova.py`, `queries.py`, `flow/`, `input/`, `sdd-di-prova/`), `tests/test_c6_prova.py` (nuovo) | profili `c6` e `c6-flusso`, script e materiali della prova | 8 |
| `docs/uso/bacheche.md`, `gestionale.md`, `limiti.md`, `installazione.md`, spec del nucleo (rev 43), progetto di C, piano principale | documenti | 6, 9 |
| `docs/verifiche/<data>-c6-prova-vera.md` (nuovo), spec rev 44, progetto di C, piano principale, `README.md` | prova e chiusura | 10-13 |

---

## Task — Parte C6a (ramo `c6a-storia`)

### Task 1: le chiavi delle bozze, il valore su bozza, i titoli puliti, i colori chiusi

**Files:** Modify `bin/tollgate_analysis/outbound.py:64-99`, `bin/tollgate_core/ghdrain.py:345-349`, `bin/tollgate_core/ghops.py` (`_run_draft_value` e la sua riga in `OPS`), `tests/fakegh.py:627-640`; Test `tests/test_outbound.py`, `tests/test_ghqueue.py`, `tests/test_ghops.py`, `tests/test_ghdrain.py`, `tests/test_fakegh.py`, `tests/test_outbound_canaries.py` (anche i `CLEAN`).

**Interfaces:**
- Produces: `KINDS["draft"]` con i campi `project`, `title`, `body`, `slot` e la chiave `("project", "slot")`; `KINDS["draft_value"]` con `project`, `slot`, `field`, `value`, chiave `("project", "slot", "field")`, `replace`; `outbound.BIDI_CONTROLS: frozenset[str]`, tolti da `normalize` in ogni campo `title` e `titles`.

- [ ] Test (rossi prima):
  - `test_draft_key_has_slot`;
  - `test_field_value_issue_key_unchanged`: la chiave di un `field_value` su issue è byte per byte quella di oggi;
  - `test_draft_value_key`;
  - `test_title_bidi_controls_removed`: `"a\u202eb"` diventa `"ab"`, anche nei `titles`;
  - `test_ref_key_of_draft_value` in `test_ghdrain`;
  - `test_draft_value_runs_set_field_on_draft` in `test_ghops`, su `fakegh`;
  - `test_new_option_color_closed_list` in `test_fakegh`: `ORANGE` passa, `TEAL` dà l'errore d'enum.
- [ ] Il canarino del filtro aggiunge una bozza e un `draft_value` costruiti dal codice vero di `boards` (Task 4): fino al Task 4 il caso resta `skipTest("Task 4")`.
- [ ] Implementare, eseguire i file di test del task (verde) e committare: `tollgate C6a: bozze con slot, valore su bozza, titoli senza controlli di direzione, colori chiusi`.

**Cosa può andare storto e quale test lo impedisce:** due bozze che si sovrascrivono (`test_draft_key_has_slot`); le schede vive che perdono le loro voci perché la chiave cambia (`test_field_value_issue_key_unchanged`); un valore sulla bozza sbagliata (`test_ref_key_of_draft_value`).

### Task 2: leggere le PR unite

**Files:** Create `tests/test_ghqueries.py`; Modify `bin/tollgate_core/ghqueries.py` (rotta `REST["pulls_closed"]` = `repos/{owner}/{name}/pulls?state=closed&per_page=100&page={page}` e la sua riga in `CLIENT` con il client `board`), `bin/tollgate_core/ghops.py`, `tests/fakegh.py`; Test `tests/test_ghops.py`.

**Interfaces:**
- Produces: `ghops.MergedPr(number: int, title: str, body: str, head_ref: str, merged_at: str, merge_commit_sha: str | None)` (frozen dataclass) e `ghops.merged_prs(cl, owner: str, name: str, *, pages: int = HISTORY_PR_PAGES) -> tuple[list[MergedPr], bool]`: le PR con `merged_at` non nullo e `True` se le pagine sono finite prima di leggere tutto. Usa `_rest_pages`, si ferma alla prima pagina con meno di 100 righe; `HISTORY_PR_PAGES = 3`. Un errore è `ghops.CallFailed`.

- [ ] Test: `test_merged_prs_keeps_only_merged`; `test_merged_prs_stops_on_short_page` (una chiamata per 40 PR); `test_merged_prs_page_cap` (350 PR chiuse: 3 chiamate e `True`); `test_merged_prs_network_down_raises`; `test_merged_prs_keeps_merge_commit_sha`; e il test nuovo `test_ghqueries_has_no_imports` in `tests/test_ghqueries.py` (da creare: legge il file con `ast` e non trova `import` né `from … import`).
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: lettura delle PR unite`.

**Cosa può andare storto e quale test lo impedisce:** una lettura senza fine su un repo con migliaia di PR (`test_merged_prs_page_cap`); un import in `ghqueries` che rompe la copia del gate (il test degli import di `ghqueries`).

### Task 3: riconoscere i lavori passati

**Files:** Create `bin/tollgate_core/history.py`, `tests/test_history.py`.

**Interfaces:**
- Produces:
  - `history.PastWork(key: str, source: str, title: str, issue: int | None, level: str | None, plan: str | None, merged_sha: str | None, merged_at: str | None, mode: str | None, tasks_done: int | None, proof: str | None, notes: tuple[str, ...])` (frozen), con `source` in `("pr", "sdd", "commit")`;
  - `history.from_sdd(repo: Path, branch: str) -> list[PastWork]`;
  - `history.from_commits(repo: Path, branch: str, cited: set[str]) -> list[PastWork]`;
  - `history.from_prs(repo: Path, prs: list[MergedPr]) -> tuple[list[PastWork], int, int]`, che dà i lavori (medi e grandi, decisione 30), il numero di PR unite senza blocco valido e il numero di lavori piccoli saltati;
  - `history.merge_sources(prs, sdd, commits) -> list[PastWork]` (decisione 3);
  - `history.default_branch(repo: Path) -> str`: `origin/HEAD`, poi `main`, poi `master`.

  Mai rete: le PR arrivano già lette.
- [ ] Test, su repo git finti creati nel test con `git init`, commit veri e cartelle `docs/sdd/` scritte dal test:
  - `test_sdd_merge_commit`: SHA, data del commit, modo `merge`;
  - `test_sdd_squash`: corpo «Unione in un solo commit»;
  - `test_sdd_fast_forward_date_from_readme`: «il 6 novembre 2026» dà `2026-11-06`;
  - `test_sdd_first_of_month`: «1° novembre 2026»;
  - `test_sdd_conflicting_dates_left_empty`, con la nota;
  - `test_sdd_mode_con_il_merge`: «con il merge» (P2) vale come `merge`;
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
  - `test_pr_small_skipped`: L0 saltato, L1 con piano di 2 task saltato, L1 con piano di 5 task dentro, L1 senza piano saltato, L2 dentro;
  - `test_squash_line_wrapped`: la riga dello squash che va a capo si legge;
  - `test_pr_block_issue_mismatch_skipped`;
  - `test_pr_wins_over_sdd_same_plan`;
  - `test_tasks_done_from_ledger`: le righe `Task N: complete`;
  - `test_proof_outcome_only_if_cited`: `Esito:` letto solo da un rapporto citato nel README, come riga intera nelle prime 5 righe;
  - `test_no_cost_ever`: nessun campo di `PastWork` porta un costo.
- [ ] Prova sulla storia vera, senza scrivere niente: `test_history_on_this_repo` lancia `from_sdd` e `from_commits` sul repo stesso (se `.git` c'è; altrimenti `skipTest`). Verifica: 22 lavori da `docs/sdd/`, P0 e P1 da `commit`, nessun doppione di chiave, e una data per B3-bis uguale a `2026-11-06`. La cartella di C6a nascerà dopo il merge e non cambia il conto, perché il test conta le cartelle con la testata «unito»; il numero esatto si legge, non si fissa: `assertGreaterEqual(n, 22)`. Il test si salta (`skipTest`) anche con un clone superficiale (`git rev-parse --is-shallow-repository` dà `true`) o quando il commit di unione di P0 (`750a3bb`) non c'è: la CI fa il checkout di un solo commit (`.github/workflows/ci.yml:22-25`), e `ci.yml` non si tocca.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: riconoscimento dei lavori passati`.

**Cosa può andare storto e quale test lo impedisce:** un commit di piano preso per unione (`test_commit_subject_exact`); una data sbagliata per un avanti veloce (`test_sdd_fast_forward_date_from_readme`); un lavoro in corso preso per storia (`test_sdd_not_merged_skipped`).

### Task 4: il comando `board history`

**Files:** Modify `bin/tollgate_core/boards.py`, `bin/tollgate_core/ghdrain.py` (`board_clients`), `bin/tollgate_core/cli.py:98-123, 303-343`, `bin/tollgate_core/events.py:16-24`, spec del nucleo 18.4 (riga `**Tipi:**`), `tests/test_outbound_canaries.py`; Modify `bin/tollgate_core/history.py` (funzione `run`); Test `tests/test_history.py`, `tests/test_cli.py` (o il file che oggi prova i sottocomandi `board`: lo scan lo dice).

**Interfaces:**
- Consumes: Task 1-3.
- Produces:
  - `boards.submit_history_draft(conn, state, cfg, repo_key: str, slot: str, title: str, body: str, values: dict[str, dict], *, now) -> list[SubmitResult]`: una voce `draft`, poi un `draft_value` per campo, con la memoria dei rifiuti (`_Refused`) come `_card`;
  - `boards.history_values(work: PastWork) -> dict[str, dict]` (decisione 7);
  - `boards.history_check(title: str, body: str, values: dict[str, dict]) -> list[str]`: i problemi che il filtro troverebbe, senza mettere in coda (decisione 2);
  - `boards.history_card_queued(conn, repo_key: str, work_issue: int, target_issue: int) -> bool` (decisione 5);
  - `ghdrain.board_clients(state) -> ghops.Clients | None` (decisione 2);
  - `history.run(conn, state, cfg, repo: Path, clients: ghops.Clients, *, slug: str | None, apply: bool, now) -> HistoryReport(works: list[PastWork], counts: dict[str, int], outcomes: Counter, refused: list[str], truncated: bool)`;
  - il tipo d'evento `history_run`;
  - `tollgate board history [--apply] [--slug OWNER/NOME]` in `cli.py`.

  Uscita 0, oppure 1 con un rifiuto (slug, account diverso, token assente, lettura non riuscita). Righe: `storia: N lavori riconosciuti (pr: a, sdd: b, commit: c)`, una riga per lavoro `- <titolo> [<fonte>]: <unione o «unione non trovata»>`, poi le note, `PR unite senza blocco: N`, `lavori piccoli saltati: N`, e `PR più vecchie non lette` se serve. Nell'anteprima, per ogni lavoro che il filtro rifiuterebbe, `rifiutato dal filtro: <campo>` (da `outbound.normalize` e `outbound.check`, senza mettere in coda). Con `--apply` anche `in coda: q, già in coda: k, saltate: s`.
- [ ] Test:
  - `test_history_preview_writes_nothing`: nessuna riga in `gh_queue` e un evento `history_run` con `apply` falso;
  - `test_history_apply_queues_drafts_and_cards`;
  - `test_history_second_apply_all_kept` (Review Focus 1), con lo svuotamento su `fakegh` e il conto delle bozze uguale;
  - `test_history_skips_open_work_and_existing_card`, `test_history_closed_tracked_without_card_recovered`, `test_history_slice_card_in_mother_group` (decisione 5);
  - `test_history_draft_value_creates_fields_with_repo`: su `fakegh` la bozza riceve «Fatto» su una bacheca nuova (decisione 6);
  - `test_history_slug_only_without_origin` (Review Focus 4);
  - `test_history_refuses_other_account`;
  - `test_history_defaults_without_toml`;
  - `test_history_off_without_token`: messaggio e uscita 1, niente rete;
  - `test_history_forbidden_payload_skipped` (Review Focus 3), con un `README.md` e un `progress.md` di prova che contengono una riga `Ruling:` e un percorso di casa: niente di quel testo arriva nel payload;
  - `test_history_pr_read_fails_no_partial_queue` (Review Focus 5);
  - `test_history_event_has_no_document_values`;
  - `test_board_history_cli_lines`.
- [ ] Canarini: il caso di `boards.submit_history_draft` parte da `canary_state()` (togliere lo `skipTest` del Task 1).
- [ ] Spec 18.4: `history_run` nella riga `**Tipi:**` e nel testo dell'evento.
- [ ] Implementare, eseguire i test del task con `tests.test_outbound_canaries` e `tests.test_docs`, e committare: `tollgate C6a: comando board history`.

**Cosa può andare storto e quale test lo impedisce:** doppioni a ogni corsa (`test_history_second_apply_all_kept`); scritture con dati privati o righe dei registri (canarino e `test_history_forbidden_payload_skipped`); bozze nel Project di un altro account (`test_history_refuses_other_account`); scritture con la coda spenta (`test_history_off_without_token`).

### Task 5: le fette (F3, piano guasto, fetta vecchia, `adopt`, `start`, `advance`)

**Files:** Modify `bin/tollgate_core/slicing.py`, `bin/tollgate_core/boards.py:875-906`, `bin/tollgate_core/ghdrain.py:54, 106-115`, `bin/tollgate_core/board_cli.py`, `bin/tollgate_core/cli.py`, `bin/tollgate_core/events.py`, spec 18.4, `bin/tollgate_flow/slicegh.py`, `bin/tollgate_flow/adopt.py:470-476`, `bin/tollgate_flow/start.py:395-429`, `docs/uso/limiti.md`; Test `tests/test_slicing.py`, `tests/test_boards.py`, `tests/test_adopt.py`, `tests/test_start.py`, `tests/test_slicegh.py`, il file dei sottocomandi `board`.

**Interfaces:**
- Produces:
  - `slicing.open_plans(conn, repo_key, *, want: str) -> list[PlanRow]` con `want` in `("advance", "pending", "closed")` e `PlanRow(work, issue, key, value)` (decisione 15), `value` `None` se guasto;
  - `ghdrain.ERRORS_CAP = 256 * 1024`, applicato in `ghdrain.log_error`; `boards.log_error_once(state, conn, work: int, error, now)`, che chiama `ghdrain.log_error`;
  - `tollgate_flow.slicegh.rebuild(state, conn, cwd, work_row) -> RebuildResult(ok: bool, n: int | None, message: str)`;
  - `slicing.record_plan_from_github(..., replace_broken: bool = False)`;
  - il tipo d'evento `slice_plan_rebuilt`;
  - `tollgate board slices rebuild <issue>` (conferma `sì`/`si`, come `CONFIRM`).
- [ ] Test:
  - `test_open_plans_skips_closed_in_sql` (200 piani chiusi più uno guasto: una sola decodifica, e il guasto arriva come `None`);
  - `test_pending_cards_retries_unmarked`: un piano `complete` e `close_sent` con una fetta `linked` fuori da `cards` è ancora letto;
  - `test_broken_plan_logged_once_a_day`;
  - `test_board_errors_log_rotates_at_cap`;
  - `test_slices_rebuild_needs_confirm`;
  - `test_slices_rebuild_from_github` (`fakegh`);
  - `test_slices_rebuild_read_fails_keeps_plan`: senza rete il piano resta, e la PR della fetta 1 non chiude la madre;
  - `test_old_slice_takes_new_n`, `test_parent_not_closed_with_old_n` (decisione 17);
  - `test_adopt_except_mother_no_slice_of`, `test_adopt_except_not_mother_unchanged` (decisione 18);
  - `test_start_slice_of_git_error`;
  - `test_advance_rereads_under_lock`;
  - la rinomina del test di `adopt` (decisione 18).
- [ ] `board status` mostra `piano delle fette guasto per #<n>: tollgate board slices rebuild <n>` quando c'è `slice_plan_bad:`.
- [ ] Piano principale, sezione 8: la voce della cache di `RepoCounts` chiusa con «`repo_counts` non ha chiamanti» (decisione 15).
- [ ] Implementare, eseguire i test dei file toccati e committare: `tollgate C6a: fette, costo per hook, piano guasto e fetta vecchia`.

**Cosa può andare storto e quale test lo impedisce:** una madre chiusa troppo presto (`test_parent_not_closed_with_old_n`, `test_slices_rebuild_read_fails_keeps_plan`); un piano guasto che ferma gli altri (`test_open_plans_skips_closed_in_sql`); un log che cresce senza fine (`test_board_errors_log_rotates_at_cap`); un `rebuild` senza conferma (`test_slices_rebuild_needs_confirm`).

### Task 6: hook e notificatore (C1 verso C6, F5, M6, M10, documenti di `bacheche.md`)

**Files:** Modify `bin/tollgate_hooks/runner.py:32-33, 202-206`, `hooks/run:30-182`, `bin/tollgate_core/ghdrain.py:784-813`, il notificatore (`bin/tollgate_core/ghdrain.py`: `notify_loop` alla riga 706, `_notify_started_recently` alla 751), `docs/uso/bacheche.md`; Test `tests/test_runner.py`, `tests/test_wrapper.py`, `tests/test_ghdrain.py`, `tests/test_notifier.py`, `tests/test_docs.py`.

**Interfaces:** `runner._asks_user(stdin_text: str) -> bool` con la stessa firma; nel wrapper `json_top_str <chiave>`; `ghdrain.kick_notifier` con la stessa firma.

- [ ] Test:
  - `test_asks_user_tool_input_first`, `test_asks_user_nested_tool_name_ignored`, `test_asks_user_unreadable_falls_back`;
  - in `test_wrapper`, gli stessi tre casi attraverso `hooks/run`, con un `AskUserQuestion` che non si nega mai, anche con l'hook che fallisce; e `cwd`, `session_id`, `agent_id` letti al primo livello; un `agent_id` solo dentro `tool_input` non vale come subagente (chiave assente, nessun ripiego);
  - `test_kick_notifier_unreadable_telegram_item_abandoned`;
  - `test_notifier_overall_deadline` (M6), `test_notify_future_stamp_not_blocking` (M10);
  - in `test_docs`, aghi sulla sezione «Recuperare la storia» e su M2.
- [ ] `bacheche.md`: M2, l'allineamento di «una domanda», la sezione «Recuperare la storia» (anteprima, `--apply`, cosa porta, cosa non porta: costi, issue chiuse a mano, lavori piccoli; il comando che si ripete; `board slices rebuild`).
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: tool_name di primo livello, notificatore, pagina delle bacheche`.

**Cosa può andare storto e quale test lo impedisce:** una domanda negata per un errore del nuovo `awk` (i casi del wrapper, con il ripiego su `json_str`); un hook che legge la cartella sbagliata (`cwd` al primo livello); un notificatore fermo per sempre (`test_notify_future_stamp_not_blocking`).

### Task 7: il repo della madre nel gate e la versione 0.5.0

**Files:** Modify `bin/tollgate_gate/github.py:164-175`, `bin/tollgate_gate/verdict.py:151` (l'unico chiamante), `bin/tollgate_gate/evaluate.py:59-68, 104-113, 745-760` (anche `slice_ok` confronta il repo), `bin/tollgate_gate/model.py:83` (dove vive `closes_parent`), `tests/fakegh.py` (risposta di `…/parent` con `repository_url`), `bin/tollgate_core/__init__.py` (`VERSION`), `.claude-plugin/plugin.json`, `docs/uso/emergenze-e-aggiornamenti.md`, `docs/uso/limiti.md`, `tests/test_manifest.py:94-108`, `tests/test_docs.py:513-520`; Test `tests/test_gate_github.py`, `tests/test_gate_evaluate.py`, `tests/test_manifest.py`.

**Interfaces:** `github.ParentRef(number: int, repo: str | None)`; `github.parent(state, cwd, slug, n) -> ParentRef | None`; `verdict` passa a `evaluate` `closes_parent` e `closes_parent_repo`.

- [ ] Test: `test_parent_reads_repository_url`; `test_parent_without_repository_url_repo_none`; `test_slice_child_other_repo_red`; `test_slice_child_unknown_repo_warns` (l'avviso compare nel verdetto); `test_version_is_0_5_0` al posto di `test_version_is_0_4_0`; `test_version_in_docs_matches` con `0.5.0`.
- [ ] `limiti.md`: «il gate confronta la madre per numero» diventa «per numero e repo; senza `repository_url`, solo per numero, con un avviso».
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: repo della madre nel gate, versione 0.5.0`.

**Cosa può andare storto e quale test lo impedisce:** il gate che torna al solo numero in silenzio (`test_slice_child_unknown_repo_warns`); una madre di un altro repo accettata (`test_slice_child_other_repo_red`); una versione non allineata tra codice e pagine (`test_version_in_docs_matches`).

### Task 8: i profili della guardia, lo script e i materiali della prova

**Files:** Modify `spikes/gh-p4/ghguard.py` (`c6` e `c6-flusso` in `PROFILES`, `_violation_c6`, `gitcheck` per `c6`), `spikes/gh-p4/ghwrap.py` (registrazione degli id; `origin` letto solo per i comandi con i segnaposto o senza `--repo`, mentre per `gh api` con percorso esplicito il controllo è sul percorso: decisione 23; `--input` solo sotto `<stato>/tmp`); Create `spikes/c6/prova.py`, `spikes/c6/queries.py`, `spikes/c6/flow/`, `spikes/c6/input/`, `spikes/c6/sdd-di-prova/`, `tests/test_c6_prova.py`; Modify `tests/test_p4_ghguard.py` (classe `C6ProfileTest`).

**Il repo e i lavori della prova** (materiali in `spikes/c6/`, sul modello di `spikes/c3/`):
- `flow/`: il progetto di prova, un piccolo pacchetto Python con `tests/` e `tests/run`, senza file sotto i percorsi dei profili verticali, più `tollgate.toml` con `[commands]` compilato;
- `input/issue-piccolo.md` (L0: correggere un messaggio d'errore), `input/issue-medio.md` con `input/piano-medio.md` (L1, piano di 4 task, così il lavoro è medio: `worksize.py:15`), `input/issue-grande.md` con `input/spec-grande.md` (L2, `## Fette previste` con tre fette) e un piano per fetta, `input/issue-domanda.md` (L0, per la domanda dal vivo);
- `sdd-di-prova/2026-12-01-prova-storia/` con `README.md` («unito su `main` il 1° dicembre 2026 …»), `progress.md` (riga 1 `# SDD ledger — plan: …` e due `Task N: complete`) e il piano citato: la fonte (b) vista dal vivo;
- i passi di ogni lavoro, ognuno una chiamata `claude -p` con il suo prompt o un atto del controller, come i passi di `run-b1-flow.sh`; la spec e i piani si scrivono con Write dal testo dei file di `input/`, tra i marcatori, come in B7:
  - piccolo: `start` (`/tollgate:start #<n>`), `esegui`, `pr` (`/tollgate:finish`); domanda: `start`, poi `abbandona` (`/tollgate:abandon`);
  - medio (L1, senza la fase `approval`): `start` (`/tollgate:start #<n> L1`: senza il livello nasce L0, `start.py:535`), `piano` (Write di `input/piano-medio.md`), `esegui`, `pr`;
  - grande, fetta 1 (L2): `spec` (`/tollgate:start #<n> L2` e Write di `input/spec-grande.md`, poi commit), `audit-avversari` (i giri della spec fino alla domanda dell'audit a lenti), `audit-lenti` (la conferma, scelta dell'utente del 18/12/2026, e i cicli fino a `approve spec`), `approva-spec` (`/tollgate:approve spec 3`), `piano`, `approva` (`/tollgate:approve plan`), `esegui`, `pr`; fette 2 e 3: `start` (`/tollgate:start #<m> --spec <percorso>`), `piano`, `approva`, `esegui`, `pr`;
  - **dopo ogni `merge`**, il passo `chiuso`: `/tollgate:start #<n>` (la ripresa vede la PR unita e chiude il lavoro con `merge_detected`, `start.py:163-171`), poi `sync`. Senza questo passo il lavoro resta `pr_open`: la scheda non va in «Fatto» e la madre non si chiude (`_close_parent` guarda solo i lavori chiusi);
- gli strumenti negati al modello sono quelli di `run-b1-flow.sh` più `gh pr merge`, `gh issue close` e `gh repo`; ogni chiamata ha un tetto di 45 minuti, `audit-lenti` 120 (decisione 31); dopo ogni passo `prova.py` conta le righe `RIFIUTATO` del registro della guardia (decisione 23).

**Interfaces:** `python3 -B spikes/c6/prova.py <modo>`, con i modi:
- `controlla [cartella]`: a secco su `fakegh`, tutti i passi;
- `prepara`: `C6_DIR`, i due `gh` della guardia (`C6_DIR/bin/gh` con `c6-flusso` e `C6_DIR/bin-controller/gh` con `c6`), la copia del plugin con l'hook delle chiavi (decisione 33);
- `repo`: crea il repo di prova, lo clona, ci mette il contenuto di `flow/` alla radice e copia `sdd-di-prova/2026-12-01-prova-storia/` in `docs/sdd/` del repo di prova, con il piano citato al percorso della riga 1 di `progress.md`;
- `gate`: `init --propose`, copia dei file, commit e push;
- `issue <nome>`: crea l'issue di un lavoro dal suo file;
- `lavoro <nome> <passo>`: un passo di un lavoro;
- `merge <pr>`: `gh pr merge --merge` dopo il verdetto verde, letto dal commento del gate;
- `giu`, `su`; `stato` (`board status`); `sync` (`board sync` dal clone del repo di prova, perché le fette avanzano solo dalla cartella del repo, `board_cli.py:357-370`); `align` (`board align` dalla cartella del lavoro); tutti e tre con il `gh` del controller, ed entrano in `test_controller_commands_pass_c6`;
- `chiudi-issue <n>`, `riapri-issue <n>`;
- `madre <n>`: legge `…/parent` e salva la risposta senza intestazioni;
- `storia`: `board history`, poi `--apply`, poi `sync`, due volte;
- `storia-tollgate` (decisione 32);
- `registra`: comandi della guardia, eventi, coda, schede lette in sola lettura, costi dai `result`, `chiavi-hook.log`;
- `pulisci`; `rapporto`.

Variabili: `C6_DIR`, `C6_REPO`, `C6_REAL=1` (senza, nessun modo di rete parte). `creati.json` si riempie da due parti: lo script per ciò che crea (repo, issue, PR) e il wrapper per i Project e le voci (decisione 23).

- [ ] Test:
  - `C6ProfileTest`: ammessi e rifiutati per ogni voce della decisione 23; tra i rifiutati un repo diverso, un nome fuori forma, `repo delete`, `pr merge` con `c6-flusso`, un documento che non è una costante, un `projectId` non registrato, `GH_DEBUG`, gli endpoint dei segreti, `--force`;
  - `test_flow_commands_pass_c6_flusso`: ogni comando che `fakegh` registra in un L1 intero, in un L2 a tre fette e in uno svuotamento passa;
  - `test_controller_commands_pass_c6` (decisione 23); `test_placeholder_other_origin_refused`;
  - `test_controlla_runs_real_start_steps`: `controlla` lancia i passi `start`, `spec` e `chiuso` veri del flusso su `fakegh` (prompt e atti, senza modello), e ognuno dà l'esito atteso;
  - `test_wrapper_registers_ids_under_lock`; `test_refused_line_stops_with_scelta`;
  - in `test_c6_prova`: `test_controlla_runs_on_fakegh`; `test_giu_wrapper_exits_1_no_stdout`; `test_giu_is_network_absent_class` (da `ghcli.classify`); `test_refuses_without_real_flag`; `test_refuses_c6_dir_inside_repo_or_state`; `test_pulisci_only_created`; `test_pulisci_refuses_with_pending_items`; `test_registra_masks_login_and_repo`; `test_no_token_value_read` (un percorso finto che fallisce se letto); `test_keys_hook_writes_keys_only`.
- [ ] Implementare, eseguire i test e committare: `tollgate C6a: profili della guardia, script e materiali della prova`.

**Cosa può andare storto e quale test lo impedisce:** una scrittura su un repo dell'utente diverso da quello di prova o sulla sua bacheca vera oltre la voce del repo di prova (`C6ProfileTest`); il modello che unisce una PR (`pr merge` rifiutato in `c6-flusso`); una pulizia che cancella cose non create (`test_pulisci_only_created`); il «giù» che apre un blocco `auth` (`test_giu_is_network_absent_class`); la prova ferma al primo `start` per un comando non previsto (`test_flow_commands_pass_c6_flusso`).

### Task 9: documenti di C6a

**Files:** spec del nucleo (revisione 43: `board history`, `history_run`, `slice_plan_rebuilt`, `draft` con `slot` e `draft_value`, `ParentRef`, `board slices rebuild`, tetto del log); `docs/uso/gestionale.md`; `docs/uso/limiti.md`; `docs/uso/installazione.md`; progetto di C (sezione 9 con la forma scelta); piano principale (voci della sezione 8 chiuse con «**Chiusa da C6a**»); `tests/test_docs.py`.

- [ ] `gestionale.md` controllata e completata: ogni tipo di `EVENT_TYPES` e ogni campo della fotografia è nominato nella pagina, o rimandato a un punto preciso della spec 18.4. Il test `test_gestionale_names_every_event_type` lo tiene.
- [ ] `installazione.md`: il marketplace locale, con i passi da scrivere dentro una sessione di Claude Code con `!` (`! claude plugin marketplace add "<cartella del repo>"`, `! claude plugin install tollgate@sainapse`) e da terminale senza `!`. Il costo va scritto: con il marketplace locale il plugin installato è la cartella di sviluppo, quindi un ramo aperto lì cambia tollgate in tutti i progetti. E `claude plugin uninstall tollgate@sainapse` per toglierlo.
- [ ] Aghi in `tests/test_docs.py` per le frasi nuove; eseguire `python3 -B -m unittest tests.test_docs`; committare: `tollgate C6a: spec rev 43 e pagine d'uso`.

**Cosa può andare storto e quale test lo impedisce:** una pagina che promette ciò che il codice non fa (gli aghi legano le frasi ai nomi del codice); il contratto del gestionale incompleto (`test_gestionale_names_every_event_type`).

---

## Task — Parte C6b (ramo `c6b-prova`, dopo il merge di C6a)

C6b non scrive codice del plugin, salvo una correzione trovata dalla prova, con la sua Ruling (decisione 14). I passi sono del controller della sessione; l'utente fa solo ciò che è scritto in «Cosa fa l'utente». Ogni contatto con GitHub vero passa da `spikes/c6/prova.py` con `C6_REAL=1`, e prima c'è una fermata con `AskUserQuestion`.

### Task 10: preparazione senza rete

- [ ] Prima di tutto:
  - `bin/tollgate board token status` e `board telegram status`, con la riga `Presenze: <esito del primo>; <esito del secondo>` nel ledger;
  - con il token assente, fermata `token`;
  - lo stato vuoto (decisione 25: `tollgate snapshot` senza lavori, `tollgate events --after-seq 0` senza righe), con la riga `Stato vero: vuoto`, altrimenti fermata `stato non vuoto`.
- [ ] `prova.py controlla` (a secco) verde, riga `Prova: controlla — <esito>`. `prova.py prepara`, con `C6_DIR` fuori dal repo, riga `Prova: prepara — <esito>`.
- [ ] La riga `Scan pre-flight: chiuso su main <sha> — controlli di C6b`.

**Cosa può andare storto:** una prova che parte con il token assente o con uno stato già usato (le due fermate); un `C6_DIR` dentro il repo (`prova.py` rifiuta).

### Task 11: repo di prova e gate

- [ ] **Fermata `github repo`**. La domanda all'utente: «Sto per creare su GitHub un repo privato nuovo e vuoto, con il nome `tollgate-prova-c6-…`, e metterci i file di tollgate. È gratis. Posso?»
- [ ] `prova.py repo`, poi `prova.py gate`. Il repo è privato con GitHub Free, quindi la modalità è `detect`, ed è un fatto da scrivere nel rapporto.
- [ ] Controllo: il workflow `tollgate-base` è verde (`gh run list` dalla guardia, ogni 90 secondi, mai `gh run watch`). Se GitHub ferma le Actions per quota, la prova va avanti senza gate e il rapporto lo dice (progetto, scelta del 18/12/2026); in quel caso la misura del `GET …/parent` con il `GITHUB_TOKEN` manca, e il rapporto lo scrive.

- [ ] Le righe `Prova: repo — <esito>` e `Prova: gate — <esito>`.

**Cosa può andare storto:** un repo creato pubblico (la guardia ammette solo `--private`); un gate non partito (il controllo di `tollgate-base`).

### Task 12: la prova vera

Passi, nell'ordine. Ogni chiamata è un modo di `prova.py`. Le righe `Prova: <nome> — <esito>` hanno i nomi esatti che lo script di verifica cerca: `piccolo` (passo 2), `medio`, `giu`, `su`, `chiudi-issue` (passo 3), `grande 1`, `grande 2`, `grande 3` (passo 5), `madre` (passo 6), `domanda dal vivo` (passo 7), `storia` (passo 8), `registra`, `rapporto` (passo 9), `pulisci` (passo 10); con `controlla`, `prepara` (Task 10), `repo` e `gate` (Task 11) sono i 18 passi.
1. **Fermata `github lavori`.** La domanda dice il costo (da 55 a 85 USD equivalenti di quota, nessun addebito, tetto 110: decisione 31) e la durata (alcune ore).
2. **Lavoro piccolo**: `issue piccolo`, poi `lavoro piccolo start`, `esegui`, `pr`, poi `merge` e `lavoro piccolo chiuso`. Si misura: nessuna scheda (lavoro piccolo), il verdetto, il costo.
3. **Lavoro medio, con la caduta e l'issue chiusa a mano**: `issue medio`; `lavoro medio start`; `lavoro medio piano`; `giu`; `lavoro medio esegui` (la sessione lavora con GitHub giù); durante la caduta `stato` deve dare voci in attesa e zero abbandonate; `su`; `sync` deve dare zero abbandonate. Poi, a lavoro ancora aperto: `chiudi-issue <n>`; `align` deve mostrare `issue_closed`; `riapri-issue <n>`; poi `lavoro medio pr`, `merge` e `lavoro medio chiuso`. Si misura: la sessione non si è fermata, nessuna voce persa, la scheda arriva in «Fatto» dopo il merge.
4. **Il merge delle PR di prova** lo fa il controller con `merge` dopo il verdetto verde del gate. Con un verdetto rosso: fermata `prova non riuscita`.
5. **Lavoro grande con tre fette**: `issue grande`; i passi della fetta 1 (con la conferma dell'audit a lenti nel prompt del passo `audit-lenti`, scritta nel ledger come `Nota:`); `merge` e `chiuso` della fetta 1; i passi delle fette 2 e 3, con i loro `merge` e `chiuso`. Si misura: le sotto-issue e i legami (`registra` salva le righe di `sub_issues_list` lette), il verdetto verde della PR di ogni fetta (quello della fetta 1 prova anche il `GET …/parent`, perché solo lì il ramo `tg/<N>-*` chiude una sotto-issue diversa: `evaluate.py:59-68`), che prova `GET …/parent` con il `GITHUB_TOKEN` (riga C5→C6), la madre chiusa con `parent_close` dopo l'ultima fetta e non prima, le schede, il costo per fetta.
6. **Madre**: `madre <sotto-issue>` salva la risposta di `…/parent` letta con il `gh` del controller. Il rapporto dice se `repository_url` c'è (decisione 13). Senza il campo: fermata `scelta` (correggere ora con 0.5.1, oppure rinviare a «Dopo C»).
7. **Fermata `domanda dal vivo`** (decisione 33): prima `issue domanda` e `lavoro domanda start`; poi i passi dell'utente (sotto); poi `lavoro domanda abbandona`. Si misura: `stop_asked` e `stop_answered` per quel lavoro, la forma di `tool_response` nel registro, l'ordine delle chiavi in `chiavi-hook.log`, l'issue assegnata durante l'attesa, l'avviso Telegram se Telegram è attivo.
8. **Storia**: `storia`. Fonte (a): le PR dei lavori uniti sono riconosciute e saltate, perché hanno già la scheda (o sono piccole): il rapporto dice quante e perché. Fonte (b): la cartella di `sdd-di-prova/` dà una bozza. La seconda corsa deve dare 0 voci nuove.
9. `registra`, poi `rapporto`, che scrive `docs/verifiche/<data>-c6-prova-vera.md` con:
   - nelle prime 5 righe la riga `Esito: riuscita`, oppure `Esito: riuscita (composita)` o `Esito: non riuscita: <motivo>`;
   - una tabella con passo, cosa si è visto, misura e costo.
10. **Fermata `github pulizia`**, poi `pulisci` (decisione 27).

**Cosa può andare storto:** un passo che costa più del previsto (il tetto della decisione 31); una scrittura fuori dal repo di prova (la guardia); una cancellazione di cose non create (`pulisci` legge solo `creati.json`).

**Cosa fa l'utente, e quando** (il piano lo dice in parole semplici):
- **All'inizio:** risponde alle fermate (sì o no).
- **Al passo 7:**
  1. apre un terminale nuovo;
  2. entra nella cartella che il controller gli indica, con `cd <percorso>` (la cartella del lavoro `domanda`);
  3. scrive la riga esatta che il controller gli dà, `PATH="<C6_DIR>/bin:$PATH" claude --plugin-dir <C6_DIR>/plugin` con i percorsi già scritti: così tollgate e i suoi hook, in quella sessione, passano dalla guardia;
  3a. se Claude Code chiede se fidarsi della cartella, risponde sì;
  4. incolla la frase che il controller gli dà («Chiedimi con una domanda a scelta quale colore preferisci per il titolo del README, poi fermati»);
  5. quando Claude mostra la domanda, **aspetta 3 minuti senza rispondere**, così parte l'avviso Telegram, se attivo;
  6. poi sceglie una risposta qualsiasi, scrive `/exit` e torna nella sessione del controller a dire «fatto».

  Dura circa 5 minuti.
- **Dopo il passo 8:** apre nel browser la pagina dei suoi Project su GitHub, guarda la bacheca `REPO-DI-PROVA · tollgate` e dice al controller cosa vede (quante schede in «Fatto»). Se non trova la pagina, il controller lo guida.

### Task 13: storia di tollgate e chiusura di C

- [ ] **Fermata `github storia tollgate`**. La domanda: «Ora porto sulla bacheca del progetto tollgate i lavori già fatti (circa 25 schede, nessuna issue nuova sul repo pubblico). È gratis. Posso?» Con il sì: `prova.py storia-tollgate` (decisione 32): anteprima nel ledger (anonimizzata), `--apply`, `sync` fino a «0 in attesa», seconda corsa con 0 voci nuove; riga `Storia di tollgate: <n> lavori in coda, seconda corsa 0 nuove`. Con il no: `Storia di tollgate: rinviata dall'utente`.
- [ ] Documenti della chiusura:
  - spec del nucleo alla revisione 44 con lo stato finale;
  - progetto di C, sezione 13, con lo stato;
  - piano principale: la sezione 5 spuntata, la riga C6 con lo stato e la sezione 8 «Dopo C» come elenco unico di ciò che resta;
  - `README.md` del repo con l'installazione da marketplace locale;
  - limiti dal vivo in `limiti.md`.
- [ ] **I passi per l'utente dopo il merge** (nel rapporto «Chiusura di C6b»), da scrivere dentro una sessione di Claude Code aperta nella cartella del repo di tollgate:
  1. `! claude plugin marketplace add "<cartella del repo>"`;
  2. `! claude plugin install tollgate@sainapse`, con il costo detto (la cartella di sviluppo diventa il plugin di tutti i progetti);
  3. in ogni repo con tollgate, `/tollgate:init --update` e l'unione della PR `tollgate-config/0.5.0`;
  4. se vuole, cancellare dal sito il repo di prova (il controller gli dà i passi).

**Cosa può andare storto:** la storia di tollgate con un dato privato (l'anteprima anonimizzata e il filtro); documenti di chiusura che dicono C chiusa con la prova non riuscita (la variante B dello script).

---

## Specifica della prova vera

| Cosa | Come |
|---|---|
| Chi | Il controller della sessione d'esecuzione di C6b fa tutto, salvo i passi «Cosa fa l'utente» del Task 12 |
| Dove | Un repo privato nuovo dell'utente, `OWNER/REPO-DI-PROVA` (nome reale `tollgate-prova-c6-<parola>`), creato dal controller; il clone e la copia del plugin in `C6_DIR`, fuori dal repo |
| Comandi verso GitHub vero | Solo da `spikes/c6/prova.py` (i modi del Task 8), con il `gh` della guardia in testa al `PATH`: profilo `c6` per il controller, `c6-flusso` per `claude -p`, hook e svuotatore, e per la sessione interattiva dell'utente (passo 7, con la riga che il controller gli dà); il push di `main` del progetto con `gitcheck` del profilo `p5` |
| Stato di tollgate | Quello vero, vuoto all'inizio (decisione 25) |
| GitHub giù | Il file interruttore (decisione 24), solo nel passo 3 |
| Storia di tollgate | `prova.py storia-tollgate` (decisione 32), dopo la sua fermata |
| `git` del flusso | `git fetch origin`, `ls-remote` e il `push` del ramo (`finish open-pr`, anche con `lease`) vanno verso `origin` (il repo di prova) con il `git` di sistema, fuori dalla guardia `gh`: è l'unica eccezione, e il clone del repo di prova ha solo quell'`origin`. La caduta finta ferma `gh`, non `git` |
| Cosa si misura | Per ogni passo: comandi della guardia (ammessi e rifiutati), eventi, voci della coda per esito, schede lette, costo in USD equivalenti dai `result`, durata, minuti di Actions (`run_duration_ms`) |
| Pulizia | Decisione 27 |
| Costo | Quota dell'abbonamento: da 55 a 85 USD equivalenti per la prova intera, con l'audit a lenti (scelta dell'utente del 18/12/2026; conti nella decisione 31); stima incerta; oltre 110 il controller si ferma e chiede. GitHub: gratis (Actions nella quota del piano Free) |
| Cosa vuol dire «riuscita» | Tutti i passi 2-8 con il risultato atteso; «composita» se un passo si è ripetuto dopo un guasto passeggero di GitHub (500) o della macchina, scritto nel rapporto |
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
| Riga C6, issue chiusa a mano | Task 12 passo 3 |
| Riga C6, recupero della storia | Task 12 passo 8, Task 13 |
| Riga C6, fermata con `AskUserQuestion` vista dagli hook | Task 12 passo 7, decisione 33 |
| Riga C6, rapporto in `docs/verifiche/` | Task 12 passo 9 |
| Riga C6, spec, progetto e piano con lo stato finale | Task 9, Task 13 |
| Sezione 3, C1→C6 (eventi recuperati) | Decisione 9, Task 4 |
| Sezione 3, righe «Eventi» e «Fotografia» verso C6 | Task 9 (`gestionale.md`), Task 12 passo 9 (`registra`) |
| Sezione 3, C4b/C5→C6 (stesse funzioni, `submit`, chiave, marcatori) | Decisioni 2, 5, 6; Task 1, 4 |
| Sezione 3, C5→C6 (`GET …/parent` dal vivo con il `GITHUB_TOKEN`, repo della madre) | Decisione 13, Task 7, Task 12 passi 5 (verdetto verde) e 6 (forma della risposta) |
| Sezione 8, `_asks_user`/`json_str` e ordine delle chiavi (per C6) | Decisione 19, Task 6; dal vivo decisione 33, Task 12 passo 7 (`chiavi-hook.log`) |
| Sezione 8, `fakegh` e i colori (F7, a C6) | Decisione 22, Task 1 |
| Sezione 8, cache di `RepoCounts` (rinviata a C6) | Decisione 15: chiusa senza codice, `repo_counts` non ha chiamanti; Task 5 la scrive nel piano principale |
| Sezione 8, F4 (da guardare in C6) | Decisione 20: resta un limite scritto; nessun task. Motivo: nessuna correzione semplice con gli hook in parallelo; va in «Dopo C» se la prova lo vede |
| Sezione 8, F5 (a C6), con M6 e M10 del notificatore | Decisione 20, Task 6 |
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
| Brief, `gestionale.md` controllata e completata | Task 9 (`test_gestionale_names_every_event_type`) |
| Progetto 4.2, lavori piccoli fuori dalla bacheca | Decisione 30, Task 3 |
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
| 1 | 18/12/2026 | 0 | 15 | 16 | Non pronto | Tipo nuovo `draft_value` (la chiave di `field_value` sulle issue non cambia); PR lette in `ghops` con il client `board`; filtro SQL con `json_valid` e un guasto che non ferma gli altri; `board slices rebuild` in `tollgate_flow` senza un momento senza piano; ramo `except` di `adopt` solo per le madri; file del Task 7 corretti; due profili della guardia con l'elenco chiuso dal codice e gli id dei Project registrati; materiali e passi dei lavori della prova; issue chiusa a mano a lavoro aperto; domanda dal vivo in un lavoro aperto e dalla guardia; storia di tollgate da `prova.py`; lavori chiusi senza scheda recuperati; M6 e M10; `gestionale.md` completata; lavori piccoli fuori (decisione 30); i minori |
| 2 | 18/12/2026 | 0 | 6 | 15 | Non pronto | Passo `chiuso` dopo ogni merge (la ripresa chiude il lavoro); passi veri di L1 (senza `approva`) e della fetta 1 (`/tollgate:start #N L2`, `--spec` solo per le fette 2-3); `audit-lenti` con tetto di 120 minuti; `test_history_on_this_repo` saltato in un clone superficiale; il wrapper legge `origin` per i comandi con i segnaposto; `c6` ammette ciò che storia, `madre` e `issue` chiamano davvero, con un test su `fakegh`; `_run_draft_value` passa `repo`; i minori (`history_card_queued`, `history_check`, `board_clients`, `merge_commit_sha`, fuso del commit, `PlanRow`, tetto del log in `ghdrain`, `json_top_str` con l'assente distinto dall'illeggibile, piano del medio da 4 task, nomi delle righe `Prova:`, eccezione del push, wrapper senza `execv`) |
| 3 | 18/12/2026 | 0 | 0 | 17 | Pronto | Nessun rilievo bloccante. I 17 minori sono applicati dopo il giro: `origin` e `--input` del wrapper, `clients` in `history.run`, `json_each` per `pending_cards`, piano guasto come `None` con il lavoro, `/tollgate:start #N L1` per il medio, `docs/sdd/` nel repo di prova, `sync` dal clone, `GET …/parent` dalla fetta 1, id del contenuto delle bozze, `git` del flusso, la fiducia della cartella, il notificatore in `ghdrain`, `slice_ok` e `model.py`, il `repo_key` con `--slug`, Mappa e Copertura, forma |
