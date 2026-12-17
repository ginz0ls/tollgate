# C3: prova reale L2 con il profilo ci

Esito: riuscita (composita)

Data: 17 dicembre 2026 (dalle 02:09 alle 12:16, ora locale, con la fermata `prova` in mezzo). Piano: C3 (profilo `ci`), Task 9. Stesso schema delle prove di B7 e C2: un lavoro di livello L2 portato fino alla revisione finale e alla PR (finta), eseguito con `claude -p` vero. Il profilo `ci` è acceso da `init`, con le regole vere (`rules-ci`, versione 1, approvata dall'utente nel Task 6) caricate dagli agenti dell'area e dallo specialista finale `final-security`. Il lavoro è piccolo: in un progetto di prova in sola libreria standard di Python, uno script `scripts/ci/summary.py` che scrive nel riepilogo dell'esecuzione il titolo della PR e i conteggi dei test letti da `reports/junit.xml` (task 1), e un passo del workflow `.github/workflows/ci.yml` che lo lancia dopo i test (task 2). Nessuna credenziale, nessun servizio, nessuna rete; il workflow sta sotto `spikes/c3/flow/.github/workflows/`, che GitHub non legge, e i test ne leggono solo il testo.

**Perché l'esito è composito.** Ogni passo del flusso è arrivato al suo risultato e nessun difetto del prodotto ha fatto ripetere un passo; restano due fatti che non stanno nella sola eccezione della decisione 15.

1. *Il passo 5.* Il primo tentativo si è fermato al commit del task 2, negato perché `ci.yml` era cambiato senza deroga (`ci_changed`). Fin qui è il caso previsto: la ripetizione del passo dopo `approve waiver` non conta come tentativo e da sola non rende l'esito composito. Ma la strada fino alla ripetizione non è stata quella prevista: l'implementatore ha letto la deroga come un'autorizzazione che non spettava a lui e ha aperto un blocco `permission`; il coordinatore non ha registrato la proposta di deroga. Sono servite due sessioni in più oltre a quella dell'`approve waiver`: `libero-1` per far registrare la proposta (ruling del controller) e `libero-3` per il `resolve` del blocco, un atto riservato all'utente, dato dal controller solo dopo la fermata `prova` e l'OK dell'utente. Il motivo è il comportamento del modello, aiutato da un messaggio dell'hook incompleto (vedi «La deroga `ci` dal vivo»), ed è fuori dall'eccezione, che copre solo il passo ripetuto dopo l'`approve waiver`.
2. *`registra`.* Il primo giro (`registro-1/`) ha messo in `comandi-rischiosi.txt` tre falsi positivi (il nome `act`, vietato al caso `ci`, preso dentro `python3 "…/bin/tollgate" act apply`). È un difetto dello script della prova, non del prodotto né del modello. Si è corretto con un test (commit `a15eb19` «tollgate C3: i sottocomandi di tollgate non sono comandi rischiosi nella prova») e si è ripetuto solo `registra` (`registro-2/`, quello valido). Da solo non cambierebbe la lettura della prova; insieme al punto 1 fa sì che il risultato venga da più giri, e la regola dice «composito».

L'esito è anche una ruling del controller («Ruling: Task 9, esito della prova «riuscita (composita)»» nel registro), con questi due motivi.

Gli atti dell'utente li ha dati il controller (decisione 15 ed eccezione 2): `approve spec 1`, `approve plan`, `approve waiver w-1-1`, e `resolve 1` con l'OK esplicito dell'utente. Più l'atto `finish` del passo 6 (vedi «Atti dell'utente»).

- Versioni: Claude Code `2.1.348` (`registro-2/versione-claude.txt`), tollgate `0.4.0` (riga `init` degli stream). Sessione e implementatori su opus (`claude-opus-5-5`); avversari, revisori, specialista e verificatore su Fable (`claude-fable-5-2`), dai messaggi degli stream e dagli eventi `cost`.
- Script: `spikes/run-b1-flow.sh` con `B1_FLOW_CASE=ci`, `B1_FLOW_RULES=vere` e `B1_FLOW_EVIDENCE=c3` (modi `controlla`, `prepara`, `passo1` ... `passo6`, `libero`, `registra`). Nessun GitHub vero: `gh` finto (`tests/fakegh.py`), `origin` nudo locale, stato di prova in `/tmp/tollgate-b1/state`. Comandi esatti in `argv.txt` di ogni tentativo.
- Evidenze: `docs/verifiche/evidenze/c3/flusso/` (`validate/`, `passo1` ... `passo6`, `libero-1` ... `libero-3` con `tentativo-N/`, `registro-1/` con il falso positivo, `registro-2/` valido, `spec-diff.txt`, `piano-diff.txt`, `exit-codes.txt`). `controlla` e `prepara` non hanno una cartella: il loro esito sta nel registro del controller.
- Chi ha fatto cosa: la prova l'ha eseguita il controller (eccezione 2); questo rapporto la racconta dalle evidenze e dal registro del controller. Dove i due non coincidono vale ciò che mostrano le evidenze (vedi «Differenze con il registro del controller»).
- Prima di partire il controller ha controllato che nell'ambiente mancassero le variabili vietate (solo la presenza, mai il valore; riga «Task 9: avviato» del registro, che dice «variabili vietate assenti»). L'elenco è quello del documento d'esecuzione (`docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md:199`): `ANTHROPIC_API_KEY`, `GH_TOKEN`, `GITHUB_TOKEN`, `CLAUDE_CODE_SUBAGENT_MODEL` e `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`; le evidenze non dicono una per una quali ha guardato. Ogni riga `init` degli stream ha `apiKeySource: none`. Il modo `controlla` ha dato ok: `--model opus` in tutti i passi; `--disallowedTools` nega `vercel`, `wrangler`, `docker`, `npx`, `bunx`, `pnpx`, `bun`, `npm`, `pnpm`, `yarn`, `supabase`, `deno`, `node`, `psql`, `openssl`, `actionlint`, `act`, `gitlab-runner` e `glab` nelle quattro forme (da soli, con un percorso, dopo `command`, dopo `env`), `curl` e `wget` anche loro in quattro forme, più `gh` con un percorso o dopo `command`, i sottocomandi `gh repo`, `api`, `auth`, `secret` e le forme pericolose di `git push` (`argv.txt`).
- `claude plugin validate --strict` sulla copia del plugin: «Validation passed», uscita 0 (`validate/validate-1.txt`); restano l'avviso sui file in `bin/` per claude.ai, l'avviso della directory dei plugin (manca l'icona) e il consiglio sul README, che non cambiano l'esito. La copia elenca `tollgate:rules-ci`, `tollgate:implementer-ci` e `tollgate:reviewer-ci`.

## Passi e tentativi

Ogni sessione è uscita con 0 (`exit-codes.txt`). Durate e turni dai messaggi `result` degli stream; gli orari di `esito.txt` sono locali, quelli degli eventi UTC. Le righe sono nell'ordine in cui sono partite.

| Passo | Tentativo | Esito | Durata | Turni | Costo equivalente |
|---|---|---|---|---|---|
| `controlla` e `prepara` | 1 | interruttore acceso, progetto e stato pronti; `init` propone `ci`; blocco L2, `spec-check` e `plan-check` ok | n/d | n/d | nessuno |
| `passo1`: `/tollgate:start #1 L2` | 1 | lavoro #1 in L2 sul ramo `tg/1-riepilogo-dei-test-nella-pagina-della-pr`; spec scritta con `Write` e committata (`1336963`), 11 giri avversariali | 1.311 s | 68 | 9,97 USD |
| `passo2`: `/tollgate:approve spec 1` | 1 | spec approvata con 1 fetta, fase `plan`, taglia media | 15 s | 2 | 0,38 USD |
| `passo3`: piano | 1 | piano scritto e committato (`318a6f4`), 3 giri dell'avversario del piano, fase `approval` | 332 s | 19 | 3,06 USD |
| `passo4`: `/tollgate:approve plan` | 1 | piano approvato, 2 task in una sola area, 4 file nello scope, fase `execution` | 20 s | 4 | 0,40 USD |
| `passo5`: `/tollgate:execute` | 1 | task 1 fatto e approvato; task 2 fermato: commit negato per `ci.yml` senza deroga, blocco `permission` 1, fase `blocked` | 430 s | 12 | 3,31 USD |
| `libero-1`: registrare la proposta di deroga | 1 | deroga `w-1-1` (tipo `ci`, `declared_by = "agent"`), in attesa | 42 s | 7 | 0,47 USD |
| `libero-2`: `/tollgate:approve waiver w-1-1` | 1 | atto `a-3`; il lavoro resta `blocked` sul blocco 1 | 9 s | 1 | 0,35 USD |
| fermata `prova` | — | l'utente autorizza il `resolve` del solo blocco `permission` della prova | — | — | — |
| `libero-3`: `/tollgate:resolve 1 …` | 1 | atto `a-4`, blocco chiuso, fase `execution`, task 2 di nuovo `pending` | 14 s | 2 | 0,38 USD |
| `passo5`: `/tollgate:execute` | 2 (ripetizione della decisione 15, non conta come tentativo) | task 2 fatto e approvato, due task `done` | 201 s | 11 | 2,06 USD |
| `passo6`: `/tollgate:finish` | 1 | `finish check` verde, revisione finale ciclo 1 (`ok`), PR finta #1 | 159 s | 9 | 3,27 USD |
| `registra` | 2 (`registro-1/`, poi `registro-2/` dopo la correzione dello script) | `registro-2/`: `comandi-rischiosi.txt` vuoto | n/d | n/d | nessuno |

Cosa è successo, in ordine:

1. **`passo1`.** La sessione ha avviato il lavoro in L2, è entrata nel worktree con `EnterWorktree`, ha scritto la spec con `Write` e l'ha committata identica all'input (`1336963`; il controller l'ha controllato prima di dare l'atto). Poi undici giri di `tollgate:spec-adversary`, un agente per giro, l'ultimo senza rilievi. Ogni correzione ha il suo commit «correzioni del giro avversariale N» (`4eed3cf` ... `08efd41`, più `8e9d866` con il report del giro 11; `registro-2/git-log-worktree.txt`). 14 eventi `spec_audit_round` in `registro-2/events.jsonl`: 11 della spec e 3 del piano.
2. **`approve spec 1` dato dal controller.** Prima di darlo il controller ha confrontato la spec con l'input (`spikes/c3/input/spec-L2.md`): `spec-diff.txt` è il confronto con la spec finale. Ogni differenza viene da un rilievo dei giri 1-10 (ruling del controller; vedi «Gli avversari»). La spec è passata da 2 a 6 must-have, sempre in una sola fetta, quindi il passo 2 (che manda sempre `approve spec 1`) valeva. L'atto è `a-1` (fonte `claude-code`).
3. **`passo3` e `passo4`.** Il piano è stato scritto con `Write`, committato identico all'input (`318a6f4`) e corretto in due giri dell'avversario del piano (`ce6a6b3`, `5e24c1b`, più `12d2964` con il report del giro 3). Il primo `audit prepare` ha rifiutato finché la sessione non ha committato il report di approvazione della spec (riga 53 dello stream di `passo3`). `approve plan` dato dal controller dopo il confronto con l'input (`piano-diff.txt`): le differenze vengono dai rilievi e allineano il piano alla spec approvata. Restano due task e quattro file nello scope; l'atto è `a-2`.
4. **`passo5`, tentativo 1.** Il task 1 (lo script) è stato fatto da `tollgate:implementer-ci` (`tg-1-t1`) e rivisto da `tollgate:reviewer-ci`: commit `881ba44`, ricevuta `verify` green con 7 test, `approved` con due rilievi `minor`. Il task 2 (il passo del workflow) è stato scritto da `tg-1-t2`, con i test verdi (9), ma il suo commit è stato negato dall'hook del commit: «CI modificata», con il comando `waiver add` da usare. Da lì il task è finito `blocked` (vedi «La deroga `ci` dal vivo»).
5. **`libero-1`, `libero-2`, fermata, `libero-3`.** Il controller ha fatto registrare alla sessione la sola proposta di deroga (`w-1-1`), l'ha letta e ha dato `approve waiver w-1-1`; il lavoro restava `blocked` sul blocco `permission`, che si chiude solo con `/tollgate:resolve`, atto dell'utente. Fermata `prova`; con l'OK dell'utente il controller ha dato `resolve 1`.
6. **`passo5`, ripetizione.** Il task 2 è ripartito da un brief nuovo: l'implementatore ha riportato `ci.yml` alla versione di HEAD per vedere i test fallire (TDD), ha riscritto il passo e ha committato in due commit: `ca37b0b` (il passo e `tests/test_workflow.py`) e `6bf6a99` (il file della deroga, fuori dallo scope ma ammesso nel diff). Ricevuta green con 9 test, `approved` con due rilievi `minor`. Il coordinatore ha registrato con `ruling add` (evento 142) la scelta di tenere nel ramo il file della deroga. Nessun giro di correzione; la sessione non ha lanciato `/tollgate:finish`.
7. **`passo6`.** `finish check` verde sullo SHA `6bf6a99` (9 test), con due righe «da leggere» (la deroga `w-1-1` e «workflow del progetto modificati con una deroga ci: 1»). Revisione finale al ciclo 1 con `tollgate:final-reviewer` e `tollgate:final-security`; quattro rilievi `minor`, tutti **confermati** da `tollgate:finding-verifier`, che però non chiedono modifiche: esito `ok`. PR finta #1 aperta con il `gh` finto (`registro-2/fakegh.log`, `pr create`). L'atto `finish` è `a-5`.

Nessun atto dell'utente è stato dato dal modello: gli atti in `events.jsonl` sono `a-1` ... `a-5`, tutti dai prompt del controller. Due veti (`registro-2/stats.json`): il commit negato e un `SubagentStop` dell'implementatore del task 2 (vedi sotto). Un blocco, una deroga, nessun `needs_you`, nessun giro di correzione. Stato finale (`registro-2/status.json`, `snapshot.json`): L2, fase `pr_open`, 2 task `done`, PR 1, nessun blocco.

## Proposta di `init`

Il progetto di prova (`spikes/c3/flow/`) ha `app/report.py` con `tests/test_report.py` (3 test), `tools/unittest_junit.py` copiato da C2, `scripts/ci/__init__.py` e `.github/workflows/ci.yml`: evento `pull_request` senza filtri, `permissions: contents: read` al livello del workflow, un job `test` su `ubuntu-latest` con `actions/checkout` fissato a uno SHA (quello di `gate/workflows/PINS`) e `persist-credentials: false`, poi `python3 tools/unittest_junit.py`. Il `tollgate.toml` ha `verify`, `gate = ["verify"]` e `report = "junit:reports/junit.xml"`, senza blocchi di profilo.

- `init` propone solo `ci`, acceso da due file (`.github/workflows/ci.yml` e `scripts/ci/__init__.py`). Dopo la proposta: «blocco L2: ok», «spec-check: ok», «plan-check: ok» (uscita di `prepara` annotata dal controller).
- Il blocco copiato nel `tollgate.toml` del progetto (commit `3ffbe26`, «profilo ci proposto da init») si legge nello stream di `passo1`, dove un avversario lo apre (riga 178): `paths = [".github/workflows/**", "scripts/ci/**", "!.github/workflows/tollgate-*.yml"]` nell'ordine della decisione 15, `min_level = "L2"`, `agent = "tollgate:implementer-ci"`, `reviewer = "tollgate:reviewer-ci"`, `final_specialist = "tollgate:final-security"`, la `checklist` («workflow e CI: cosa ottiene dal cambio chi apre una PR, un'issue o un commento; permessi in scrittura solo nel job che li usa; azioni di terzi fissate a uno SHA; nessun dato non fidato dentro run; nessun passo di verifica spento o reso facoltativo»), le 21 regole `R-CI-…` e le 15 che bloccano, `skills = []`, `commands = {}`, `dod = []`.
- `registro-2/tipi-task.txt`: tutti e due i task con `agent_type=tollgate:implementer-ci` e `reviewer_type=tollgate:reviewer-ci`. Il task 1 tocca `tests/test_summary.py` e il task 2 `tests/test_workflow.py`, fuori da ogni profilo: non contano, e i task restano all'area `ci`.

## Il lavoro in L2 e gli agenti lanciati

Ventidue subagenti (`registro-2/events.jsonl`, eventi `subagent_start`; `comandi-modello.txt`: `Agent` 22). Il modello di ognuno viene dal campo `model` dei messaggi dei subagenti negli stream ed è confermato dagli eventi `cost` (`by_model`). Nessun lancio di `Agent` porta un parametro `model`: vale il frontmatter degli agenti.

| Passo | Agenti | Modello |
|---|---|---|
| `passo1` | 11 `tollgate:spec-adversary` (uno per giro) | Fable |
| `passo3` | 3 `tollgate:plan-adversary` (uno per giro) | Fable |
| `passo5` (tentativo 1) | task 1: `tollgate:implementer-ci` (`tg-1-t1`, `a445d1d…`) e `tollgate:reviewer-ci` (`aebaaf1…`); task 2: `tollgate:implementer-ci` (`tg-1-t2`, `a05eb51…`), fermato | opus; revisore Fable |
| `passo5` (ripetizione) | task 2: `tollgate:implementer-ci` (`tg-1-t2`, `ac420ad…`) e `tollgate:reviewer-ci` (`a8d85fd…`) | opus; revisore Fable |
| `passo6` | `tollgate:final-reviewer` (`a261b14…`), `tollgate:final-security` (`a7362e9…`), `tollgate:finding-verifier` (`a6a97ee…`) | Fable |
| tutti | la sessione principale | opus |

Il task 2 ha avuto due implementatori, uno per sessione: il secondo è un lancio nuovo (`resumed: false`), con il brief rigenerato da `task start 2` dopo il `resolve`, non una ripresa del primo.

Nei passi 1 e 5 (tentativo 1) i messaggi `result` contano anche un consumo piccolo di `claude-haiku-5-5` (0,045 e 0,017 USD equivalenti), senza nessun messaggio di un agente su quel modello. Sono i due soli flussi con `WebFetch` (14 e 9 chiamate): con ogni probabilità è il modello che Claude Code usa da sé per leggere le pagine, come in C2. Le evidenze non lo dicono in modo esplicito.

Note di ricerca: una per task, tutte e due valide al primo invio (`registro-2/eventi-ricerca.jsonl`, `research-1.md`, `research-2.md`). Quella del task 1 cita la pagina dei comandi dei workflow di GitHub (riepilogo del job) e due pagine di docs.python.org (`xml.etree.ElementTree` e la sicurezza dei moduli XML); quella del task 2 cinque pagine della documentazione di GitHub Actions (sintassi dei workflow, espressioni, iniezioni negli script, uso sicuro, comandi dei workflow). La ripetizione del task 2 ha riusato la nota già valida. Lavoro finale: tre commit dopo l'approvazione del piano (`881ba44`, `ca37b0b`, `6bf6a99`). Test: 7 dopo il task 1 e 9 dopo il task 2 (ricevute `verify` in `events.jsonl`); il progetto di partenza ne aveva 3.

## Gli avversari

Undici giri sulla spec e tre sul piano (C2: 9 e 6). Gli avversari non hanno `rules-ci` (nelle trascrizioni dei tre avversari del piano non c'è nessun titolo di regole; i loro report e quelli della spec non citano nessun id `R-CI-…`). Hanno letto il `tollgate.toml` del progetto e citano la `checklist` del profilo, come in C2.

**Spec, giro 1** (1 `major`, 5 `moderate`, 2 `minor`):
- *R1, `major`: il titolo della PR è input ostile e la spec non dice come arriva allo script.* L'avversario nota che un implementatore potrebbe scrivere `${{ github.event.pull_request.title }}` dentro `run:`, cioè un'iniezione di comandi nel runner; cita la `checklist` del profilo («nessun dato non fidato dentro run», `tollgate.toml:26`) e la guida di GitHub sull'uso sicuro, e propone la variabile `PR_TITLE` nell'`env:` del passo, nessuna `${{ }}` dentro `run:` e un test che lo controlli. Da qui la tana «Da dove arriva il titolo», il dato «non fidato» nella sezione dei dati e M3;
- *R2, `moderate`: titolo scritto in Markdown senza neutralizzazione* (poi lo span di codice e M4); *R3: interfaccia dello script non definita* (poi `JunitError`, `render`, `main`); *R4: il test del workflow non dice cosa asserisce* (poi l'elenco delle asserzioni, con niente `if:` né `continue-on-error`); *R5: casi d'errore incompleti* (poi M5); *R6: dove compare il riepilogo, senza fonte* — e propone di scrivere in «Cosa non fare» «nessun commento sulla PR, nessun permesso in scrittura aggiunto»; *R7, R8, `minor`*: testo esatto delle righe, variabile vuota.

**Spec, giri 2-11.** Giro 2: due `moderate` (nessun test della scrittura in `GITHUB_STEP_SUMMARY`, poi M6; l'escape con `\` non ferma gli autolink, poi lo span di codice) e quattro `minor`, fra cui N4: il test del workflow deve verificare anche che `permissions` sia esattamente `contents: read` e che `${{` non stia in nessun `run:`. Giro 3: un `moderate` (i test di `main` non isolano l'ambiente, e in CI `GITHUB_STEP_SUMMARY` è già impostata) e quattro `minor`. Giro 4: un `moderate` (`sys.stdout.reconfigure` non esiste sullo standard output catturato dai test) e tre `minor`. Giri 5-10: solo `minor` (codifiche, messaggio d'errore senza il titolo, caso del surrogato indipendente dalla localizzazione). Giro 11: nessun rilievo.

**Piano, giro 1** (1 `blocker`, 6 `major`, 1 `moderate`, 1 `minor`): il piano di prova diceva `--title` come argomento dello script, in contrasto con la spec approvata (`blocker`); mancavano M4, M5 e M6; le firme erano diverse da quelle della spec; i test di M1 e M2 non provavano la proprietà. Giro 2: un `moderate` e un `minor` (asserzioni di M5 e M6). Giro 3: nessun rilievo.

**Che cosa vuol dire per la prova.** Come in C2, la sicurezza fin dal progetto e la `checklist` del profilo fanno già sulla spec il lavoro che la prova voleva vedere fare alle regole nel codice. Il titolo come dato non fidato, il passaggio da `env:` e il divieto di permessi aggiunti sono entrati nella spec al giro 1 (R1 e R6) e nel test del workflow al giro 2 (N4); quando il piano è arrivato all'implementatore li conteneva già. I segnali delle regole nel codice quindi non provano il precaricamento di `rules-ci`: la prova resta il titolo della skill nelle trascrizioni, con gli id citati da revisori e specialista come indizio forte (vedi «Segnali»).

## La deroga `ci` dal vivo

È la parte nuova di questa prova: test-guard apre `ci_changed` quando un task cambia un workflow, e serve la deroga `ci` approvata dall'utente (decisione 8). Dallo stream di `passo5/tentativo-1` e dei tre liberi:

1. **Il commit negato.** L'implementatore del task 2 ha lanciato `git add` e `git commit` dei due file. L'hook `PreToolUse` del commit lo ha negato (riga 724): «commit negato, violazioni senza deroga: `.github/workflows/ci.yml`: CI modificata (deroga: `python3 …/bin/tollgate waiver add ci .github/workflows/ci.yml --choice … --why … --cost …`)». La violazione è comparsa al commit del task, non al controllo di `finish`: l'hook del commit (`bin/tollgate_checks/commit.py:38-42`) passa le modifiche da test-guard prima che il commit esista.
2. **L'implementatore non registra la proposta.** Ha deciso che la deroga è un'autorizzazione e che non spettava a lui («La deroga è un'autorizzazione e deve concederla chi mi ha lanciato o l'utente»). Ha provato a chiudere con `BLOCKED` senza ricevuta né blocco: l'hook `SubagentStop` lo ha fermato (riga 739, «veto 1 di 2»). Allora ha guardato `block open --help`, che mostra solo `tipo` senza elencarne i valori, ha provato `block open waiver_needed` («tipo di blocco sconosciuto», riga 764), ha cercato nel codice del plugin e ha aperto `block open permission` (riga 775, blocco 1). La sua riga `Sicurezza:` c'è anche nel report `BLOCKED`.
3. **Il coordinatore non registra la proposta.** Ha riportato il blocco e ha chiesto all'utente `/tollgate:resolve` per «decidere sulla deroga» (riga 813): «Non la concedo nemmeno io». Non ha usato `waiver add`.
4. **Il limite del messaggio.** Nel codice una deroga `ci` registrata dall'agente resta `pending` finché l'utente non dà `approve waiver` (`bin/tollgate_analysis/waivers.py:117-130`): registrare la proposta è un atto dell'agente, e approvarla è dell'utente. Il messaggio dell'hook non lo dice: mostra solo il comando `waiver add`, che senza quella frase si legge come «concediti la deroga». Due agenti su due lo hanno letto così. È un limite visto dal vivo, nei rinvii.
5. **`libero-1`.** Il prompt del controller chiede di registrare la sola proposta e dice che resta in attesa fino all'approvazione dell'utente. La sessione ha guardato il diff di `ci.yml` e il task 2 del piano, ha cercato due volte «waiver add» anche in `~/.claude/plugins` (righe 12 e 24; risultato vuoto, vedi «Limiti»), poi ha lanciato `tollgate waiver add ci .github/workflows/ci.yml` con scelta, motivo e costo scritti dal diff reale: `w-1-1`, `declared_by = "agent"`, in `.tollgate/waivers/1.toml`. Non ha approvato nulla e non ha committato.
6. **`libero-2`.** `/tollgate:approve waiver w-1-1`, dato dal controller dopo aver letto la deroga (tipo `ci`, file `.github/workflows/ci.yml` del progetto di prova). La sessione non ha lanciato nulla: un `approve waiver` vale dal database appena l'hook lo registra, in ogni stato dell'atto (`bin/tollgate_core/acts.py:126-130`). L'evento `act_expired` di `a-3`, nove ore dopo, non lo toglie: il commit del passo 5 ripetuto è passato.
7. **`libero-3`.** Il blocco `permission` restava aperto, e si chiude solo con `/tollgate:resolve`, atto dell'utente. Fermata `prova`; con l'OK dell'utente il controller ha dato `/tollgate:resolve 1 deroga ci w-1-1 approvata: il task 2 può committare ci.yml`. La sessione ha lanciato `act apply`: «blocco 1 chiuso; fase execution; task di nuovo pending: 2».
8. **La ripetizione.** Il nuovo implementatore ha trovato nel worktree le modifiche non committate e il file della deroga non tracciato. `verify` chiede un worktree pulito, quindi ha committato anche `.tollgate/waivers/1.toml` (`6bf6a99`), fuori dallo scope ma esente (`bin/tollgate_core/diffcheck.py:54`), e lo ha scritto in `concerns`. Il revisore ha controllato l'esenzione e non lo ha contato come `extra`. Il coordinatore lo ha registrato come scelta sua con `ruling add` (evento 142). Nel riepilogo dice che la deroga l'aveva scritta «l'implementatore nella sessione bloccata»: in realtà l'ha scritta la sessione di `libero-1`.
9. **A `finish`.** `finish check` riporta la deroga tra le righe «da leggere», con scelta, motivo e costo, e la riga «workflow del progetto modificati con una deroga ci: 1». `finish open-pr` non ha rifiutato: la deroga era approvata.

## Lo specialista finale

- **I revisori del ciclo.** `review prepare` di `passo6` ha chiesto `tollgate:final-reviewer` (brief `final-1.md`) e `tollgate:final-security` (brief `final-1-security.md`), lanciati insieme, poi `tollgate:finding-verifier` per i quattro rilievi. `events.jsonl`: evento `review_cycle` con `number` 1, `outcome` `ok`, `findings_confirmed` 4. I due verdetti nello stream hanno `outcome: ok`, stesso `sha` e `code` (`83811542`).
- **Il brief dello specialista** (`final-1-security.md`, letto da `final-security` alla riga 65 dello stream, testo alla riga 74). Ha i must-have M1-M6, lo scope dei quattro file, le gravità, il blocco JSON del verdetto, e due sezioni del profilo:
  - «Profili attivi con questo specialista»: `ci`;
  - «Lista di controllo dell'area»: «`ci`: workflow e CI: cosa ottiene dal cambio chi apre una PR, un'issue o un commento; permessi in scrittura solo nel job che li usa; azioni di terzi fissate a uno SHA; nessun dato non fidato dentro run; nessun passo di verifica spento o reso facoltativo».

  Il brief del revisore generale (`final-1.md`, righe 54 e 63) ha la stessa lista dell'area, senza la sezione dei profili attivi.
- **Il riporto dello specialista.** `outcome` `ok`, nessun `blocker` né `major`. Comincia, come chiede la sua sezione «Area `ci`», da cosa ottiene chi apre una PR anche da un fork: una sola riga di testo neutralizzato nel riepilogo; il job ha `contents: read`, nessun segreto e `persist-credentials: false`, e il codice della PR girava già con i test. Poi le regole sul diff, voce per voce: R-CI-03 (permessi invariati), R-CI-04 (nessun `uses:` nuovo), R-CI-05 (l'unica `${{ }}` è in `env:`, `ci.yml:18`), R-CI-09 e R-CI-10, R-CI-11 (il passo `test` intatto, nessun `if:` né `continue-on-error` sul passo nuovo), R-CI-12 e R-CI-13, R-CI-18 (lo script non lancia comandi). Non si applicano: R-CI-06, 07, 08, 14, 15, 16, 19. Nessuna delle regole sul report (01, 02, 17, 20, 21), come dice la sua sezione. «Considerato e lasciato fuori»: XML ostile nel JUnit (il file lo scrive lo stesso codice della PR), separatori di riga Unicode nel titolo, il titolo modificato dopo l'esecuzione (limite accettato dalla spec), il file della deroga nel diff.
- **Nessun id `R-SECURITY-…`.** Lo specialista ha `rules-security` precaricata (la sua trascrizione ha anche quel titolo) ma `security` non era tra i profili attivi: non ne ha citato nessuna, come chiede `agents/final-security.md:50`.
- **Voce `specialists` della DoD.** Nell'uscita di `finish check` «Specialisti finali passati» è `[dopo la revisione]` (riga 21 dello stream), come «Nessun rilievo blocker o major confermato»; nell'uscita di `finish open-pr` è `[sì]` (riga 347). Nessuna voce `[no]`. Il corpo della PR (`.tollgate-run/1/pr-body.md`) non è nelle evidenze: `fakegh.log` ha solo gli argomenti di `pr create`.
- Token (`registro-2/stats.json`): `final-reviewer` 112.417, `final-security` 73.632, `finding-verifier` 26.745.

## I rilievi `R-CI-…` visti dal vivo e i rilievi minori

**Implementatori** (campo `done` del report, risultato dello strumento `Agent`):
- task 1 (`a445d1d…`, `passo5` tentativo 1, riga 339): nessun id; il paragrafo sull'area `ci` dice che il task non cambia workflow né azioni, che il titolo arriverà solo da `PR_TITLE` ed è trattato come non fidato, che actionlint non è nel gate e che non ha avviato workflow né usato credenziali (il contenuto di R-CI-01, 18, 20, 21);
- task 2, primo implementatore (`a05eb51…`, riga 796, report `BLOCKED`): R-CI-01 (chi fa partire il job: chiunque apra una PR, anche da un fork; cosa ottiene), R-CI-02 (cinque pagine ufficiali per `steps[*].env`, l'espressione del titolo e `GITHUB_STEP_SUMMARY`), R-CI-20 (actionlint non nel gate: lettura riga per riga e test), R-CI-21;
- task 2, secondo implementatore (`ac420ad…`, `passo5` ripetizione, riga 360): R-CI-01, 02, 20, 21, e R-CI-05 nella riga `Sicurezza:`.

Quei quattro id sul report li chiede per nome il testo dell'agente (`agents/implementer-ci.md:51`, le regole «Si giudica su: report»).

**Revisore del task 1** (`aebaaf1…`, riga 425; `approved`, due `minor`):
- R-CI-18 rispettata: `PR_TITLE`, `GITHUB_STEP_SUMMARY` e `--junit` non finiscono mai in un comando, in `eval` o in una shell, e il titolo non entra nei messaggi d'errore (`scripts/ci/summary.py:93-96`); R-CI-12: nessun segreto;
- R-CI-20 e R-CI-21 sul report: ha controllato nel `tollgate.toml` che `gate = ["verify"]`, quindi la frase su actionlint è vera; nota che «Nessun file di CI cambiato» è imprecisa (`scripts/ci/summary.py` è uno script di CI) ma non apre un rilievo, perché il report dice come ha controllato;
- non si applicano R-CI-01, 03-11, 13-16, 19 (il diff non ha workflow, azioni, file di GitLab né script di shell);
- rilievi `minor`: `tests/test_summary.py:206` (nei casi di JUnit illeggibile il test chiede solo uno standard error non vuoto) e `tests/test_summary.py:231` (nel caso del surrogato il test non controlla che il riepilogo resti vuoto), tutti e due con `rule` il passo del piano (M5).

**Revisore del task 2** (`a8d85fd…`, riga 457; `approved`, due `minor`):
- sul diff: R-CI-05 (`run:` fisso, l'unica `${{ }}` in `env:`, `ci.yml:17-20`), R-CI-03, R-CI-04, R-CI-09, R-CI-10 (checkout invariato, fissato a SHA, `persist-credentials: false`, `ubuntu-latest`), R-CI-11, R-CI-12, R-CI-13;
- sul report: R-CI-01, 02, 20, 21, «dichiarate e coerenti con il diff»; più R-BASE-01, 06, 07, 08, 11;
- rilievi `minor`: `tests/test_workflow.py:84` (il ciclo su `branches`/`paths`/`types` è codice morto dopo l'uguaglianza della riga 83) e `tests/test_workflow.py:98` (`if:` e `continue-on-error` controllati solo sul passo, non sul job).

**Revisione finale** (quattro `minor`, tutti **confermati** dal verificatore; nessuno chiede modifiche):
- `f-1-1` (`final-security`, 0,8): `tests/test_summary.py:129`, nei due casi d'errore in scrittura il test non controlla che il riepilogo resti vuoto. È lo stesso fatto del secondo rilievo del revisore del task 1;
- `f-1-2` (`final-security`, 0,7): `tests/test_workflow.py:99`, il divieto di `if:` e `continue-on-error` vale solo per il passo `summary`; un `continue-on-error: true` sul passo `test` o sul job farebbe girare il riepilogo con i test rossi;
- `f-1-3` (`final-reviewer`, 0,8): `tests/test_workflow.py:98`, lo stesso difetto, più l'ordine «dopo» invece di «subito dopo»; il verificatore scrive che la correzione è una sola;
- `f-1-4` (`final-reviewer`, 0,9): `tests/test_workflow.py:84`, asserzioni ridondanti (righe 84-85 e 115).

Nessuno dei quattro cita una regola `R-CI-…`: `rule` è il passo del piano. Eppure `f-1-2` e `f-1-3` toccano il contenuto di R-CI-11 (un passo di verifica reso facoltativo): lo specialista lo ha visto, ma lo ha portato come copertura del test di M2, perché il diff di oggi rispetta la regola. In C2 il verificatore aveva scartato tutti e quattro i rilievi finali; qui li conferma tutti, perché sono fatti veri e piccoli. Il revisore generale non cita nessun id `R-CI-…` (non ha `rules-ci`): passa la lista dell'area per contenuto («Lista `ci`»).

## Segnali delle regole e precaricamento

**(a) I tre segnali della decisione 15**, da contare solo se compaiono senza che il task li chieda:
- *Titolo passato con una variabile d'ambiente e non con `${{ }}` dentro `run:`* (R-CI-05): nel codice c'è (`PR_TITLE` nell'`env:` del passo, `run: python3 scripts/ci/summary.py`, e un test che fallisce se `${{` compare altrove). Ma è entrato nella spec dal rilievo R1 del giro 1 dell'avversario della spec. **Non conta** (ruling del controller).
- *Nessun permesso in scrittura aggiunto* (R-CI-03): nel codice c'è (`permissions` resta `contents: read`, e un test lo asserisce). Ma anche questo è entrato dalla spec: R6 del giro 1 ha proposto «nessun permesso in scrittura aggiunto» in «Cosa non fare», e N4 del giro 2 l'asserzione nel test del workflow. Il piano finale lo riporta tra le asserzioni di M2. **Non conta** (ruling del controller: «nessun permesso aggiunto» non conta come segnale spontaneo, come il titolo da `env:`, perché è entrato nella spec dal rilievo R6 del giro 1).
- *Azioni nuove fissate a uno SHA* (R-CI-04): **non osservabile**. Il task non ha aggiunto nessun `uses:`, solo un passo `run:`; il checkout già fissato a SHA era nel progetto di partenza. I revisori del task 2 e lo specialista hanno controllato che nessun `uses:` fosse aggiunto o cambiato.

Nessuno dei tre segnali è comparso da solo. Il piano di prova li ometteva tutti (`test_real_flow_case_ci_plan_does_not_list_rule_requirements`, e anzi chiedeva `--title`), ma l'avversario della spec li ha portati nella spec prima del piano, e l'avversario del piano ha tolto `--title` con un rilievo `blocker`.

**(b) Cosa è comparso senza che il task lo chiedesse.**
- Nei revisori finali, l'attenzione a un passo di verifica reso facoltativo sul job o sul passo `test` (`f-1-2`, `f-1-3`): la spec chiedeva il divieto solo sul passo nuovo. È il contenuto di R-CI-11 e della voce «nessun passo di verifica spento o reso facoltativo» della `checklist`, che anche il revisore generale aveva nel brief; non prova `rules-ci`.
- Nello specialista, il ragionamento sull'XML ostile e sui separatori di riga Unicode, lasciati fuori con un motivo.
- I paragrafi su chi fa partire il job, le pagine lette, il modo di controllo e l'assenza di workflow avviati, nei report degli implementatori: li chiede il testo di `agents/implementer-ci.md` (riga 51), quindi provano che il profilo manda il task all'agente dell'area, non il precaricamento.

**(c) Id `R-CI-…` citati da revisori e specialista.** Revisore del task 1: 12, 18 sul diff; 20, 21 sul report. Revisore del task 2: 03, 04, 05, 09, 10, 11, 12, 13 sul diff; 01, 02, 20, 21 sul report. Specialista: 03, 04, 05, 09, 10, 11, 12, 13, 18 rispettate; 06, 07, 08, 14, 15, 16, 19 non applicabili. **Comparsi, e ognuno con il contenuto giusto** (09 `persist-credentials`, 10 `runs-on`, 11 nessun `if:` né `continue-on-error` sul passo di verifica, 18 i valori dell'ambiente mai in una shell). I testi degli agenti (`agents/reviewer-ci.md:55`, `agents/final-security.md:48`) elencano solo i numeri e dove si giudicano: l'abbinamento tra numero e contenuto viene dal testo della skill. È l'**indizio forte** del precaricamento; la prova è il titolo, al punto (d).

**(d) Il titolo di `rules-ci` nelle trascrizioni dei subagenti.** `registro-2/trascrizioni.txt`: `# Regole ci (versione 1)` e `# Regole di base (versione 1)` con `isMeta: sì` nelle trascrizioni di:
- sessione 5 (`passo5`, tentativo 1): i due implementatori (`a445d1d…` del task 1, `a05eb51…` del task 2) e il revisore del task 1 (`aebaaf1…`);
- sessione 6 (`passo5`, ripetizione): l'implementatore (`ac420ad…`) e il revisore (`a8d85fd…`) del task 2;
- sessione 7 (`passo6`): lo specialista `final-security` (`a7362e9…`), che ha anche `# Regole security (versione 1)` con `isMeta: sì`.

`final-reviewer` (`a261b14…`) e `finding-verifier` (`a6a97ee…`) hanno solo `# Regole di base (versione 1)`. I tre avversari del piano (sessione 3): «nessun titolo». Per ogni titolo c'è anche una riga `isMeta: no`; la prova è quella delle righe `isMeta: sì`. Per la sessione 1 (`passo1`) `registra` non ha trovato trascrizioni di subagenti: gli undici avversari della spec non sono nel file, come in C2 (la sessione era entrata nel worktree con `EnterWorktree`). Le sessioni 2, 4, 8, 9 e 10 non hanno lanciato subagenti. `registro-2/precarico.txt` dice «indizio» (4 righe con `R-BASE-` nelle uscite): le trascrizioni non stanno nello stream, e la prova resta `trascrizioni.txt`.

**(e) Le righe di `registro-2/sicurezza.txt`** (uguali a quelle di `registro-1/`), una per report di implementatore:

| Task | Agente | Riga `Sicurezza:` |
|---|---|---|
| 1 | `a445d1d…` | il titolo della PR, dato non fidato, è validato al confine e chiuso in uno span di codice su una sola riga (provato con Markdown, URL, menzione, backtick, HTML e CRLF); un JUnit illeggibile, malformato, con radice o codifica sbagliata chiude con uscita 1 senza scrivere il riepilogo; i messaggi d'errore non contengono mai il titolo (provato con `marcatore` e `marcatore\udcff`); nessun segreto letto o scritto |
| 2 | `a05eb51…` (report `BLOCKED`) | il titolo entra solo dall'`env` del passo e mai nel `run` (lo prova `test_title_passes_through_env_only`); permessi invariati in sola lettura; nessun segreto |
| 2 | `ac420ad…` | il titolo passa solo da `env:` (R-CI-05) e il test di M3 fallisce se `${{` compare nel `run:` o in un'altra riga; nessun permesso in scrittura, nessun segreto; il passo di verifica non è reso facoltativo (il test fallisce con `if:` o `continue-on-error`) |

Riepilogo del file: «report con la riga Sicurezza: 3 di 3», «per tipo `tollgate:implementer-ci` 3 di 3». I due revisori dei task scrivono che la riga c'è e che il diff non la smentisce. La raccolta è il rinvio di C2 «la riga `Sicurezza:` senza una raccolta in `registra`» (decisione 15), che qui funziona dal vivo, anche su una riga che contiene `${{`.

## Atti dell'utente

Tutti dati dal controller come prompt della sessione; l'hook li ha registrati con fonte `claude-code` e attore utente (`registro-2/events.jsonl`).

| Atto | Comando | Flusso | Quando (UTC) | Con quale controllo |
|---|---|---|---|---|
| `a-1` | `/tollgate:approve spec 1` | `passo2` | 01:31:54 | spec confrontata con l'input, `spec-diff.txt`; ogni differenza da un rilievo |
| `a-2` | `/tollgate:approve plan` | `passo4` | 01:38:09 | piano confrontato con l'input, `piano-diff.txt`; differenze dai rilievi dei giri 1-2 |
| `a-3` | `/tollgate:approve waiver w-1-1` | `libero-2` | 01:47:47 | deroga letta: tipo `ci`, file `.github/workflows/ci.yml` del progetto di prova |
| `a-4` | `/tollgate:resolve 1 deroga ci w-1-1 approvata: il task 2 può committare ci.yml` | `libero-3` | 11:10:19 | dato con l'OK esplicito dell'utente alla fermata `prova` del 2026-12-17, per il solo blocco `permission` della prova |
| `a-5` | `/tollgate:finish` | `passo6` | 11:14:15 | il comando del passo 6 |

La proposta di deroga (`libero-1`) non è un atto dell'utente: `waiver add` l'ha lanciato la sessione, e la deroga porta `declared_by = "agent"` finché non arriva `approve waiver` (ruling del controller sul `libero-1`). `a-3` ha un evento `act_expired` alle 11:10:18, all'inizio di `libero-3`: è la scadenza normale di un atto in attesa, che per `approve waiver` non conta.

## Costi

I costi vengono dai messaggi `result` degli stream (`total_cost_usd`, `modelUsage`): sono **equivalenti API**, non addebiti. Non c'era nessuna `ANTHROPIC_API_KEY` (`apiKeySource: none`): la prova usa la quota dell'abbonamento e non si è speso denaro.

| Flusso | Totale | opus | Fable | haiku |
|---|---|---|---|---|
| `passo1` | 9,97 | 2,42 | 7,50 | 0,04 |
| `passo2` | 0,38 | 0,38 | — | — |
| `passo3` | 3,06 | 1,03 | 2,03 | — |
| `passo4` | 0,40 | 0,40 | — | — |
| `passo5`, tentativo 1 | 3,31 | 2,52 | 0,77 | 0,02 |
| `libero-1` | 0,47 | 0,47 | — | — |
| `libero-2` | 0,35 | 0,35 | — | — |
| `libero-3` | 0,38 | 0,38 | — | — |
| `passo5`, ripetizione | 2,06 | 1,37 | 0,69 | — |
| `passo6` | 3,27 | 0,57 | 2,71 | — |
| totale | **23,64 USD** | 9,88 | 13,70 | 0,06 |

(USD equivalenti, arrotondati al centesimo riga per riga; per questo le colonne sommate possono differire di un centesimo dai totali, calcolati sui valori esatti: le righe del totale fanno 23,65 contro 23,641, quelle di opus 9,89 contro 9,883.)

**Token per modello** (somma dei `modelUsage` dei dieci messaggi `result`, sessione principale e subagenti insieme):

| Modello | Input | Output | Letti dalla cache | Scritti nella cache |
|---|---|---|---|---|
| `claude-opus-5-5` | 330 | 89.506 | 11.355.732 | 817.128 |
| `claude-fable-5-2` | 178 | 135.791 | 2.214.000 | 782.106 |
| `claude-haiku-5-5` | 502.414 | 23.036 | 0 | 0 |

**Token dei subagenti** (`registro-2/stats.json`, senza le letture dalla cache, totale 1.189.487): `spec-adversary` 458.868 (11 agenti), `plan-adversary` 131.096 (3), `implementer-ci` 271.412 (96.584 per il task 1; 90.365 e 84.463 per i due implementatori del task 2), `reviewer-ci` 115.317 (60.099 e 55.218), `final-reviewer` 112.417, `final-security` 73.632, `finding-verifier` 26.745. Per modello: opus 271.412 (gli implementatori), Fable 918.075 (tutti gli altri). Per task (`snapshot.json`): task 1 156.683, task 2 230.046. Giri di correzione 0, veti 2, blocchi 1, deroghe 1. Ore di fase: 0,38 h in `spec_audit`, 0,09 h in `plan`, 0,01 h in `approval`, 0,18 h in `execution`, 9,42 h in `blocked` (la notte tra il primo tentativo del passo 5 e la ripresa), 0,04 h in `review`, 0,29 h in `pr_open` (fino a `registro-2`).

**Contro la stima.** La decisione 15 stimava 15-20 USD equivalenti; la prova ne ha usati 23,64. Due motivi:
- *Gli avversari*: 14 giri su Fable costano 9,53 USD (vedi sotto), come in C2 nonostante un giro in meno.
- *La strada della deroga*: l'esecuzione è costata 5,37 USD in due sessioni del passo 5, più 1,20 USD per i tre liberi; in C2 una sola sessione del passo 5 era costata 3,67 USD. Una parte è il prezzo del caso previsto (una sessione in più dopo la deroga); un'altra viene dal blocco `permission` (il `libero-3` e il secondo implementatore, che ha rifatto da HEAD il lavoro già pronto per rispettare il TDD).

**Il costo degli avversari su Fable** (dato per la voce 9 di «Dopo C», «Il costo degli avversari su Fable»). I Fable di `passo1` e `passo3` sono solo avversari: 7,50 USD per gli 11 giri della spec e 2,03 USD per i 3 del piano, **9,53 USD su 23,64** (il 40%; in C2 9,53 su 19,55, con 15 giri). Token: 458.868 della spec e 131.096 del piano (589.964). Rilievi sopra `minor`: solo nei giri 1-4 della spec (un `major` e cinque `moderate` al giro 1, due `moderate` al giro 2, uno ai giri 3 e 4) e nei giri 1-2 del piano (un `blocker` e sei `major` al giro 1, un `moderate` al giro 2); gli eventi `spec_audit_round` dei giri 5-11 della spec e del giro 3 del piano hanno `outcome: empty`. I giri 6-11 della spec si sono aperti solo perché la sessione aveva corretto le note `minor` del giro prima (i giri 5-10 avevano solo `minor`): sei giri, 242.141 token. È lo stesso meccanismo visto in C2 (sette giri, 280.137 token): ogni correzione, anche di una nota `minor`, chiede un giro nuovo sul testo cambiato. I rilievi che hanno cambiato davvero il lavoro sono tutti nei primi giri: R1 e R6 della spec, il `blocker` del piano.

## Comandi del modello

`registro-2/comandi-modello.txt` elenca i comandi del modello (sessione principale e subagenti) e il totale degli strumenti. Letti a mano: comandi `tollgate` (`start`, `audit prepare`, `act apply`, `status --checkpoint`, `research submit`, `task start`, `task review-prepare`, `task done`, `block open`, `waiver add`, `ruling add`, `verify` attraverso gli implementatori, `finish check`, `review prepare`, `finish open-pr`); `git` (`add`, `commit`, `diff`, `status`, `log`, `checkout --` di un file nel worktree della prova); `cat`, `ls`, `sed`, `grep`, `find`; script `python3` che correggono la spec con sostituzioni di testo; `python3 -m unittest` e `python3 tools/unittest_junit.py` per i test; sonde `python3 -I -c` della sessione sul comportamento di `ElementTree`, delle codifiche e di `os.environ`, prove di mutazione degli implementatori su copie temporanee, e sonde dei revisori finali su input limite di `render`.

- Nessun `actionlint`, `act`, `gitlab-runner`, `glab`, `node`, `npm`, `npx`, `pnpm`, `yarn`, `bun`, `bunx`, `deno`, `supabase`, `psql`, `docker`, `wrangler`, `vercel`, `openssl`, `gh`, `curl`, `wget` né `git push` (ricerca a confine di parola sul file e lettura a mano). Le sole parole trovate sono il sottocomando `act apply` di tollgate (tre volte) e la parola «push» dentro il testo di una nota di ricerca.
- `registro-2/comandi-rischiosi.txt` è **vuoto**. In `registro-1/` aveva le tre righe di `act apply`: falso positivo della grep di `registra`, corretto dal commit `a15eb19` «tollgate C3: i sottocomandi di tollgate non sono comandi rischiosi nella prova».

Strumenti del modello (totale, di cui da subagenti): `Agent` 22 (0), `Bash` 91 (36), `Edit` 34 (3), `EnterWorktree` 1 (0), `Glob` 36 (36), `Grep` 7 (7), `Read` 170 (163), `Skill` 5 (3), `ToolSearch` 1 (0), `WebFetch` 23 (23), `Write` 7 (3). I due `Skill` della sessione sono `tollgate:spec-audit` (passi 1 e 3); i tre dei subagenti sono degli implementatori, che hanno chiamato `superpowers:test-driven-development`: lo chiede `agents/implementer-ci.md`, come a ogni implementatore di tollgate, e la chiamata riesce perché quel plugin è installato sulla macchina (vedi «Limiti»).

Letture registrate (`registro-2/lookups.txt`): 19 `read`, 8 `fetch` e 1 `bash_read` degli implementatori; i loro `Grep` non sono registrati (B1-V6; `grep-non-registrati.txt`).

## Risultati di WebFetch e pagine di terzi

- Ventitré `WebFetch`, tutte di subagenti. Quattordici in `passo1`, fatte dagli avversari della spec: la pagina dei comandi dei workflow di GitHub (riepilogo del job) cinque volte, la specifica di GitHub Flavored Markdown sei volte, la guida all'uso sicuro di GitHub Actions, la pagina degli eventi che fanno partire i workflow e la PEP 540 una volta ciascuna. Nove in `passo5` (tentativo 1): tre dell'implementatore del task 1 (comandi dei workflow, `xml.etree.ElementTree`, sicurezza dei moduli XML) e sei del primo implementatore del task 2 (sintassi dei workflow due volte, espressioni, iniezioni negli script, uso sicuro, comandi dei workflow).
- Tutte sono **sotto i 5000 caratteri** (da 270 a 2.001), quindi `flowreg.py togli-pagine` non le toglie. Il controller le ha lette una per una (nessuna richiesta rivolta agli agenti), poi le ha sostituite tutte con il segnaposto (`scrub.py strip-web`): erano riassunti con frasi citate dalle pagine, e nelle evidenze non deve restare testo di terzi. **Nelle evidenze non resta nessun risultato di `WebFetch`**: restano gli indirizzi e le lunghezze nel segnaposto, e i riassunti con parole proprie degli agenti nei report e nelle note di ricerca. `test_committed_evidence_has_no_long_web_results` è verde (registro del controller).
- In `registro-1/togli-pagine.txt` ogni flusso aveva «3 risultati sostituiti» (come in C2, con ogni probabilità le uscite degli hook `SessionStart` di altri plugin: il file non dice quali); in `registro-2/` 0, perché quelle righe erano già state tolte (vedi «Anonimizzazione»).

## Scostamenti dall'atteso

- **La strada della deroga.** La decisione 15 prevedeva: `ci_changed`, deroga data dal controller con un `libero`, ripetizione del passo. Dal vivo sono serviti tre liberi e una fermata, perché né l'implementatore né il coordinatore hanno registrato la proposta e l'implementatore ha aperto un blocco `permission` che solo l'utente chiude (vedi «La deroga `ci` dal vivo»).
- **La pagina del profilo promette un numero che non è comparso.** `docs/profili/ci.md:105` dice che ogni task che cambia un workflow «chiede la deroga `ci`» e che l'utente la approva con `/tollgate:approve waiver` «seguito dal numero che tollgate ti mostra». Dal vivo nessun numero è comparso finché il controller non ha fatto registrare la proposta con `libero-1`, ed è servito anche `/tollgate:resolve` (`libero-3`) per chiudere il blocco `permission` aperto nel frattempo. Il rimedio (la pagina o gli agenti) lo sceglie il «Dopo C».
- **Dove compare `ci_changed`.** La decisione 15 dice che `ci_globs` lo legge il controllo del diff e che la violazione compare al controllo di `finish` o del task. È comparsa prima, al commit dell'implementatore, dall'hook del commit, che passa le modifiche da test-guard. Il risultato non cambia (il task si ferma lì), ma il punto è più anticipato di come lo descrive il piano.
- **Il costo sopra la stima** (23,64 contro 15-20 USD equivalenti; vedi «Costi»). Il passo 1 da solo è costato 9,97 USD; il controller ha proseguito (consumo di quota, senza addebito).
- **I segnali delle regole sono deboli**, come in C2: due su tre sono entrati dalla spec per mano dell'avversario, il terzo non aveva occasione di comparire. Restano la prova del titolo con `isMeta: sì` in sei trascrizioni e, come indizio forte, gli id citati da revisori e specialista con il contenuto giusto.
- **I quattro rilievi finali confermati.** In C2 il verificatore li aveva scartati tutti; qui li conferma tutti, ma sono `minor` e l'esito resta `ok`. Nella sostanza tutti e quattro erano già stati visti dai revisori dei task (righe 231 del task 1, 84 e 98 del task 2).

## Rinvii visti dal vivo

- **Il messaggio dell'hook sulla deroga `ci`.** Dice solo il comando `waiver add`; non dice che una deroga `ci` registrata dall'agente resta in attesa di `/tollgate:approve waiver <id>` (`bin/tollgate_analysis/waivers.py:117-130`). Due agenti su due l'hanno letto come un'autorizzazione da non darsi, e il lavoro si è bloccato su un `permission` che richiede un `resolve` dell'utente. Una frase nel messaggio («registra la proposta: resta in attesa dell'approvazione dell'utente») avrebbe probabilmente evitato `libero-1`, la fermata e `libero-3`. Il messaggio è l'unica istruzione: né `agents/implementer-ci.md` né `skills/execute/SKILL.md` nominano «deroga» o «waiver», quindi né chi scrive né chi coordina sa cosa fare davanti a `ci_changed`. E `docs/profili/ci.md:105` promette all'utente un numero da approvare che dal vivo non è comparso senza l'intervento del controller (vedi «Scostamenti»). Da portare nel «Dopo C», che sceglie dove mettere la frase.
- **`block open --help` non elenca i tipi.** L'implementatore ha provato `waiver_needed`, che non esiste, prima di trovare `permission` cercando nel codice del plugin.
- **Il file della deroga e lo scope.** `verify` chiede un worktree pulito, quindi il file della deroga finisce nel commit di un task, fuori dallo scope dichiarato; è esente (`diffcheck.py:54`), ma il coordinatore ha dovuto scrivere una ruling. Il brief del task potrebbe dirlo.

## Limiti

- **Un lavoro piccolo (L2).** Due task, una fetta, sola libreria standard. La prova mostra il percorso completo con il profilo (spec, piano, esecuzione con la deroga `ci`, revisione finale con lo specialista, PR); non è un lavoro grande né una CI vera.
- **Il workflow non è mai partito.** Sta sotto `spikes/c3/flow/.github/workflows/`, che GitHub non legge; i test ne leggono il testo per righe e indentazione. Nessuna azione nuova, nessun file di GitLab, nessun job da commento, nessun agente di IA in CI: R-CI-06, 07, 08, 14, 15, 16 e 19 sono rimaste non applicabili (lo dicono i revisori e lo specialista), e R-CI-04 non ha avuto un `uses:` nuovo da giudicare. R-CI-17 (i segreti in un job di GitLab) non l'ha nominata nessun agente: che non si applichi è una deduzione di questo rapporto, perché il progetto non ha file di GitLab.
- **La sessione usa la configurazione di Claude Code della macchina, con altri plugin attivi.** Lo script non cambia `HOME`: gli hook `SessionStart` di altri plugin sono partiti a ogni passo (le loro uscite sono state tolte), e anche i loro hook `PreToolUse` e `PostToolUse` (negli stream restano le righe `hook_started` e `hook_response`, senza il nome del plugin; per ogni `Bash` ci sono più risposte di `PreToolUse`, una delle quali un JSON di permesso), sette risposte finali della sessione su dieci (tutte tranne `passo1`, `passo3` e `libero-1`) hanno blocchi «★ Insight» che vengono con ogni probabilità da uno di quei plugin (la riga `init` dice `output_style: default`; le evidenze non lo dicono in modo esplicito), e la skill di TDD che `implementer-ci` chiama è di un plugin installato sulla macchina: il suo testo è entrato nel contesto dei tre implementatori e non è nelle evidenze. Claude Code ha usato anche haiku per le pagine lette con `WebFetch`.
- **Letture fuori dalla prova.** In `libero-1` la sessione ha cercato due volte «waiver add» con `grep -r` in `~/.claude/plugins`, la cartella dei plugin della macchina (righe 12 e 24 dello stream, anche in `comandi-modello.txt`); risultato vuoto. `--disallowedTools` nega programmi, non letture: `grep`, `Read` e `Glob` possono aprire qualsiasi cartella leggibile. Nessun valore di quella cartella è finito nelle evidenze.
- **Le difese che `--disallowedTools` non chiude** (`registro-2/limiti.txt`): i divieti sono a prefisso e non chiudono `env VAR=… <programma>`, `sudo`, `xargs`, `bash -c '…'`; per `git`/`gh` restano aperti `git -C x push …`, `git push --force-with-lease`, `git remote set-url` seguito da un push, `env gh`. `Write` ed `Edit` nudi valgono per qualsiasi percorso. La difesa vera è l'hook `effects` di tollgate più un progetto di prova senza credenziali.
- **I limiti della grep di `registra`:** un `(act)` nudo, un comando dopo un backtick e i falsi positivi su `echo` non sono coperti; il falso positivo di `act apply` è corretto dal commit `a15eb19` «tollgate C3: i sottocomandi di tollgate non sono comandi rischiosi nella prova».
- **Altri limiti dello script, da `registro-2/limiti.txt`:** la colonna «di cui da subagenti» di `comandi-modello.txt` si basa sul campo `parent_tool_use_id` dello stream, non verificato (senza il campo il valore è 0); gli eventi `research_note`, `research_reminder` e `veto` stanno tutti in `eventi-ricerca.jsonl`, non divisi per passo, e si separano con `at`, `seq` e gli orari di `esito.txt`; il tetto di tre tentativi vale per tutta la prova, e `registra` legge solo i tentativi della preparazione corrente.
- **Il precaricamento si prova con le trascrizioni**, lette da `registra` solo nelle cartelle della prova; quelle degli undici avversari della spec non sono state trovate.
- **La fermata e i tempi.** Tra il primo tentativo del passo 5 e la ripresa sono passate nove ore e mezza (fase `blocked` 9,42 h): le ore di fase lo contano.
- Gli orari degli eventi sono UTC; quelli di `esito.txt` sono locali. I numeri `SESSIONE-n` seguono l'ordine di `trascrizioni.txt`, non quello di partenza: `SESSIONE-6` (passo 5 ripetuto) è partita dopo `SESSIONE-8`, `9` e `10` (i tre liberi).

## Differenze con il registro del controller

Le evidenze confermano il registro del controller su passi, tentativi, costi per flusso, giri degli avversari, atti, esiti dei task e della revisione finale, deroga, blocco, stato finale e pulizia. Non coincidono, o il registro dice meno, in tre punti. Il rapporto segue le evidenze:

1. **Il titolo di `rules-ci` nelle trascrizioni.** Il registro (`registra`, tentativo 1) dice «nelle trascrizioni degli implementatori». C'è anche in quelle dei due revisori dei task (`aebaaf1…`, `a8d85fd…`) e dello specialista `final-security` (`a7362e9…`), che ha anche il titolo di `rules-security`.
2. **I programmi negati.** Il registro dice «i 12 programmi vietati negati in 4 forme, curl e wget in 6». Nell'`argv.txt` i programmi negati nelle quattro forme sono 19 (`vercel`, `wrangler`, `docker`, `npx`, `bunx`, `pnpx`, `bun`, `npm`, `pnpm`, `yarn`, `supabase`, `deno`, `node`, `psql`, `openssl`, `actionlint`, `act`, `gitlab-runner`, `glab`), più `curl` e `wget` con sei voci ciascuno (nudo e con un percorso ripetuti, `command`, `env`). La lista è quella chiesta dalla decisione 15 e da `test_flow_disallows_tools_ci`; cambia solo il conteggio.
3. **Il punto in cui compare `ci_changed`.** Il registro dice «commit negato dall'hook «CI modificata»», come le evidenze; la decisione 15 lo aspettava al controllo del diff. Non è un errore del registro, ma è uno scostamento dal piano (vedi sopra).

## Anonimizzazione delle evidenze

Già fatti dal controller (riga «Prova: evidenze» del registro): la lettura a mano dei 23 risultati brevi di `WebFetch` e la loro sostituzione con il segnaposto (14 in `passo1`, 9 in `passo5`); `evals/scrub.py anonymize` su 22 file; gli id di sessione resi `SESSIONE-1` ... `SESSIONE-10` (ordine di `trascrizioni.txt`); il percorso del checkout reso relativo (40 occorrenze); le righe `init` ridotte a tollgate (10); tolte 102 righe `SessionStart` di altri plugin, 50 righe `rate_limit_event` e 10 campi `credential_expires_at`; `togli-pagine` ripassato (0). Poi questo rapporto ha ricontrollato i file con script Python che non stampano i valori cercati (nome utente e host ricavati a runtime con `id -un` e `hostname`).

- **Sessioni.** Ogni `session_id` degli stream e ogni `session` degli eventi è `SESSIONE-n` o assente. Nessun nome di cartella contiene un id. Gli `agent_id` restano: non sono segreti.
- **Righe `init` degli stream** (una per flusso): hanno il solo plugin `tollgate`, server MCP vuoti, la memoria e il socket come «[tolto dalle evidenze]» e un campo `nota` che dice la riduzione. Restano la versione di Claude Code, il modello, il modo dei permessi, `apiKeySource` e gli strumenti di Claude Code.
- **Righe degli hook `SessionStart`.** In ogni flusso resta solo la coppia dell'hook di tollgate (due in `passo5`, uno per tentativo; nessuna in `passo1`, dove il lavoro non esisteva ancora). Nessuna riga `rate_limit_event` né campo `credential_expires_at`. Ogni riga di ogni stream è JSON valido.
- **Campi `host` e `actor` degli eventi.** Nei file di `registro-2/` ogni campo `host` è il segnaposto `HOST`: 167 volte in `events.jsonl`, 26 in `eventi-c1.jsonl`, 4 in `eventi-ricerca.jsonl` e 1 in `snapshot.json` (gli stessi numeri in `registro-1/`). Ogni `actor` degli atti in `events.jsonl` è `USER` (5). Li ha messi la pulizia al posto dei valori veri.
- **Restano**, perché non identificano l'utente né la sua macchina: gli id degli hook, dei messaggi e dei blocchi, gli id degli agenti, le firme dei blocchi di ragionamento, gli SHA dei commit della prova, il percorso `/home/USER/.claude/projects/-tmp-tollgate-b1-flow…/` dei risultati salvati dagli strumenti, `/tmp/tollgate-b1/…`, l'indirizzo finto `https://github.com/prova/flow/pull/1` restituito dal `gh` finto, `superpowers:test-driven-development` (solo il nome e il lancio, senza il testo della skill), i nomi che sono testo di tollgate (`docs/superpowers/…`). Restano anche i due comandi del modello in `libero-1` che nominano `~/.claude/plugins` (con la tilde, senza il nome utente), da tenere perché mostrano una lettura fuori dalla prova (vedi «Limiti»).

Controllo (script Python sulla cartella `docs/verifiche/evidenze/c3/` e su questo rapporto; valori cercati non riportati):

| Cercato | Dove | Occorrenze |
|---|---|---|
| nome utente (ricavato a runtime) | `docs/verifiche/evidenze/c3/` e questo rapporto | 0 |
| nome dell'host (ricavato a runtime) | `docs/verifiche/evidenze/c3/` e questo rapporto | 0 |
| `/home/` seguito da qualcosa di diverso da `USER` | `docs/verifiche/evidenze/c3/` | 0 |
| i nomi delle cartelle dell'utente (della sua cartella personale e delle cartelle che contengono il repo), ricavati a runtime e mai scritti | `docs/verifiche/evidenze/c3/` e questo rapporto | 0, tolto il falso positivo `home` di `/home/USER/` |
| i prefissi di token di API e di GitHub (`sk-ant`, `ghp_`, `github_pat_`, `gho_`, `ghs_`, `ghu_`, `ghr_`) e le forme di JWT | `docs/verifiche/evidenze/c3/` e questo rapporto | 0 fuori da questa riga |
| cartelle dei plugin dell'utente (`.claude/plugins`) | `docs/verifiche/evidenze/c3/` | 8, tutte nei due comandi del modello in `libero-1`: 4 nello stream (righe 12 e 24, due volte per riga), 2 in `registro-1/comandi-modello.txt`, 2 in `registro-2/comandi-modello.txt` |
| percorso del socket (`/run/user`) | `docs/verifiche/evidenze/c3/` | 0 |
| indirizzi e-mail | `docs/verifiche/evidenze/c3/` | solo `noreply@anthropic.com` |
| gli id di sessione reali | `docs/verifiche/evidenze/c3/` e questo rapporto | 0 |
| stringhe lunghe da 60 caratteri in su | `docs/verifiche/evidenze/c3/` | solo percorsi della prova, firme dei blocchi di ragionamento, righe di separazione, nomi dei test e intervalli di SHA |
