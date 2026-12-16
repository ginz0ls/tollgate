# Verifica delle fonti di `rules-ci` e dei pattern del profilo

Verificatore: agente di sola lettura (Fable), il 16/12/2026, sulla bozza di `skills/rules-ci/SKILL.md` e di `templates/profiles/ci.toml` al commit `e48a0d4`. Ha letto per intero le copie locali delle fonti (la copia di `ci-cd-and-automation` di agent-skills 0.6.9 con la licenza, le schede delle pagine di GitHub, di GitLab, di actionlint e di `actions/checkout`, le due schede delle skill di terzi; la somma di controllo di ogni file è corretta) e le sezioni citate del progetto di C (11), del progetto di B (3 e 3.4), del catalogo (2, 2.1, 2.3 e 4) e della spec del nucleo (8.5). Per ogni voce di ogni `Fonte:` e per ogni pattern ha cercato la riga che la regge. Non ha usato la rete, non ha lanciato programmi e non ha scritto nel repo. Le copie stanno fuori dal repo, nell'area di lavoro di C3: i nomi di file nelle citazioni (per esempio `github/secure-use.md`) sono relativi alla cartella delle copie.

Tre avvertenze sul metodo.

- Le copie delle pagine di GitHub, di GitLab, di actionlint e di `actions/checkout` sono riassunti fatti con WebFetch il 15/12/2026, non il testo delle pagine. Le citazioni qui sotto sono quindi righe del riassunto: provano che la scheda dice quel fatto e nomina quella sezione, non la lettera della pagina. Dove serve la lettera, la pagina va riletta.
- Le due schede delle skill di terzi (`terzi/gha-security-review.md` e `terzi/agentic-actions-auditor.md`) sono parole del controller, scritte il 15/12/2026 leggendo le pagine. Le voci «idea di Trail of Bits» vengono da un plugin con licenza CC BY-SA 4.0: nulla è stato copiato, e la riga cita la scheda del controller.
- Il confronto delle frasi copiate si può fare alla lettera solo con `ci-cd-and-automation`, l'unica copia intera; per il resto solo con i riassunti.

Come leggere le tabelle. Una riga per ogni voce di una `Fonte:`, scritta come sta nella skill. Le citazioni stanno su una riga e solo in questo file.

Esito della prima passata: 53 voci, 52 `ok` e 1 `no`. Ogni regola ha almeno una voce `ok`. La riga `no` è di R-CI-04: la voce diceva che il lockfile delle azioni fissa le azioni, senza la condizione che la scheda mette (vale per un workflow che aderisce al lockfile). La voce è uscita dalla skill insieme all'eccezione che reggeva; la riga `no` resta qui sotto come storia.

Dopo la prima passata sono cambiate tre regole (16/12/2026), e la tabella ha oggi 55 righe, 54 `ok` e 1 `no`:

- R-CI-04: tolta l'eccezione del lockfile e la sua voce; aggiunta la voce sulla sezione di `uses` della sintassi dei workflow, che il verificatore aveva chiesto di nominare; dichiarata scelta nostra la richiesta dello SHA anche dove c'è il lockfile.
- R-CI-10: precisato il testo (le etichette standard, il commento accanto alle altre, le espressioni in `runs-on`); la voce della sintassi dei workflow nomina anche la sezione di `runs-on`; aggiunta una voce su `ci-cd-and-automation`.
- R-CI-13: è cambiato il testo e sono cambiate le fonti. La seconda frase della regola è nuova: guarda il job che estrae il codice di una PR con un evento diverso da `pull_request`, e chiede che nessun passo legga `secrets.*` e che il job non abbia permessi in scrittura. Non parla più delle merge request di GitLab. Nella `Fonte:` la voce sulla pagina di `pull_request_target` dice ora quale sezione regge che cosa; è uscita la voce sulla pagina delle merge request di GitLab, che alla prima passata era `ok`; è entrata quella sulla pagina degli eventi; due parti sono dichiarate nostre.

Seconda passata (verificatore Fable, sola lettura, 16/12/2026, sulle modifiche fatte dopo il commit `e48a0d4`): ha riletto ogni voce delle regole cambiate, cioè le quattro di R-CI-04, le due di R-CI-07, le quattro di R-CI-10 e le quattro di R-CI-13, e i commenti nuovi del frammento. Esito: 14 righe, 13 `ok` e 1 `no`; i tre commenti `ok`. La riga `no` era la voce di R-CI-13 sulla pagina degli eventi: diceva senza condizione che con `pull_request` da un fork i segreti non arrivano e il token è in sola lettura, mentre due copie dicono che è solo il comportamento predefinito (`github/impostazioni-actions-repository.md`, riga 29; `github/workflow-syntax.md`, riga 19). La voce è stata corretta con le parole «per impostazione predefinita», come chiedeva il verificatore, e la riga della tabella porta la voce corretta. Il testo della regola resta com'è per decisione del controller: il costo sta nella pagina per l'utente, al punto 14 di «Cosa hai deciso».

## Regole e fonti

| Regola | Fonte (pagina, sezione) | Citazione | Esito |
|---|---|---|---|
| R-CI-01 | progetto di C, sezione 11 (scelta dell'utente del 20/11/2026: i workflow sono un punto delicato per la sicurezza) | progetto di C, riga 213: «i workflow sono un punto delicato per la sicurezza (permessi dei token, azioni fissate per SHA, segreti)» | ok |
| R-CI-01 | `gha-security-review` di getsentry (Apache-2.0), sezioni «Threat Model» e «Step 1» (chi attacca non ha la scrittura: apre PR da fork, issue, commenti; di ogni workflow si guardano per primi gli eventi) | scheda `terzi/gha-security-review.md`, riga 23: «Conta solo l'attaccante esterno senza accesso in scrittura: apre PR da fork, apre issue, commenta.» (riga 27 per lo «Step 1») | ok |
| R-CI-02 | progetto di B, sezione 3.4 (le regole «Prima di scrivere» di ogni area) | progetto di B, riga 90: ogni `rules-<area>` comincia con la sezione «Prima di scrivere», «con regole numerate e verificabili» | ok |
| R-CI-02 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Using third-party actions»: il sorgente di un'azione di terzi si legge prima di usarla) | `github/secure-use.md`, riga 14: «Il sorgente dell'azione va comunque letto.» | ok |
| R-CI-03 | catalogo 4 (riga `rules-ci`, regola minima: `permissions` esplicito e minimo) | catalogo, riga 152: «Regole minime: `permissions` esplicito e minimo, azioni fissate a uno SHA» | ok |
| R-CI-03 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`permissions`» e «`jobs.<job_id>.permissions`»: dichiarato uno scope, quelli non dichiarati valgono `none`) | `github/workflow-syntax.md`, riga 17: «appena si dichiara l'accesso per uno scope, tutti quelli non dichiarati diventano `none`» | ok |
| R-CI-03 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Restricting permissions for tokens»: sola lettura come base, permessi alzati job per job) | `github/secure-use.md`, riga 35: «il predefinito consigliato è la sola lettura dei contenuti, alzando i permessi job per job» | ok |
| R-CI-03 | `gha-security-review` di getsentry (Apache-2.0), «Check 7» e `permissions-and-secrets.md`, sezioni «Dangerous Permission Patterns» e «The Fix: Minimal Permissions Pattern» | scheda `terzi/gha-security-review.md`, riga 96: «Rimedio: `contents: read` a livello di workflow, estensioni per singolo job» (righe 89 e 90 per le altre due sezioni) | ok |
| R-CI-04 | catalogo 4 (riga `rules-ci`, regola minima: azioni fissate a uno SHA) | catalogo, riga 152: «azioni fissate a uno SHA» | ok |
| R-CI-04 | https://docs.github.com/en/actions/reference/security/secure-use (sezioni «Using third-party actions», voce «Pin actions to a full-length commit SHA», e «Reusing third-party workflows»: un tag si può spostare o cancellare) | `github/secure-use.md`, riga 13: «un tag può comunque essere spostato o cancellato» (righe 12 e 14 per lo SHA completo e per i workflow riusabili) | ok |
| R-CI-04 | https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles (sezioni «How does the lockfile work?» e «How do lockfiles compare with SHA pinning?»: il lockfile fissa le azioni, non le chiamate ai workflow riusabili) | `github/lockfile.md`, riga 17: «In esecuzione, per un workflow che aderisce, ogni dipendenza deve stare nel lockfile; gira il commit registrato» Nota del verificatore: la scheda lo dice solo per i workflow che aderiscono (righe 16, 17 e 26); la regola faceva valere come fissata ogni azione registrata, senza quella condizione. La voce è uscita dalla skill. | no |
| R-CI-04 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].uses`»: le forme di un riferimento, anche quelle locali `./…` e `$/…`) | `github/workflow-syntax.md`, riga 27: «`$/path/to/action` (stesso repository, al commit in esecuzione); `./path/to/dir` (azione locale)» Nota: voce aggiunta dopo la prima passata. | ok |
| R-CI-04 | `gha-security-review` di getsentry (Apache-2.0), «Check 6» e `supply-chain.md`, sezione «What Counts As Third-Party» | scheda `terzi/gha-security-review.md`, riga 80: «Di casa (nessun obbligo di pin): `actions/*`, `github/*`, azioni locali, azioni della stessa organizzazione. Se la proprietà è incerta, vale come terzi.» | ok |
| R-CI-05 | https://docs.github.com/en/actions/concepts/security/script-injections (sezioni «Understanding the risk of script injections» e «Example of a script injection attack»; vale anche per le azioni composite) | `github/script-injections.md`, riga 10: «le espressioni `${{ }}` sono valutate e sostituite prima che lo script parta» (riga 11: vale anche per le azioni composite) | ok |
| R-CI-05 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable») | `github/secure-use.md`, riga 20: «assegnare l'espressione a una variabile sotto `env` e usare la variabile tra doppi apici» | ok |
| R-CI-05 | `gha-security-review` di getsentry (Apache-2.0), «Check 2», «Safe Patterns» e `expression-injection.md`, sezione «The Fix: Environment Variables» | scheda `terzi/gha-security-review.md`, riga 36: «Valori non manipolabili dentro `run:`: numero della PR, `github.repository`, `github.repository_owner`, `github.sha`, `github.actor`, `run_id`, `run_number`.» (righe 37, 58 e 63 per il resto) | ok |
| R-CI-06 | `gha-security-review` di getsentry (Apache-2.0), «Check 3» (un workflow che esegue comandi da un commento controlla `author_association`) | scheda `terzi/gha-security-review.md`, riga 67: «Workflow su `issue_comment` che eseguono comandi: c'è un controllo su `author_association`?» | ok |
| R-CI-06 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «`issue_comment`»: parte per i commenti di issue e di PR, sul ramo predefinito) | `github/eventi.md`, riga 31: «Gira sull'ultimo commit del ramo predefinito, non sul codice della pull request» (riga 30: commenti di issue e di PR) | ok |
| R-CI-07 | idea di Trail of Bits, `agentic-actions-auditor` (il testo di un estraneo arriva al prompt anche senza espressioni visibili, passando da `env:`, dai log o da un file; la risposta di un agente non si usa come comando) | idea letta dal controller sulla pagina, scheda `terzi/agentic-actions-auditor.md`, riga 33 (I11): «un valore dell'evento messo in `env:` e poi letto dal prompt per nome» (anche I12, I19, I22, I26 e I69) | ok |
| R-CI-07 | `gha-security-review` di getsentry (Apache-2.0), «Check 5» e `ai-prompt-injection-via-ci.md`, sezione «The Vulnerability» | scheda `terzi/gha-security-review.md`, riga 73: «i file del fork diventano contesto fidato dell'agente» (riga 72 per il «Check 5») | ok |
| R-CI-08 | idea di Trail of Bits, `agentic-actions-auditor` (le impostazioni predefinite sono prudenti e il rischio nasce quando il workflow le allarga; da sole pesano meno di una via d'ingresso, e per questo la regola non blocca) | idea letta dal controller sulla pagina, scheda `terzi/agentic-actions-auditor.md`, riga 65 (I37): «il rischio nasce quando il workflow le allarga» (I53 per il peso minore) | ok |
| R-CI-08 | `gha-security-review` di getsentry (Apache-2.0), `ai-prompt-injection-via-ci.md`, sezione «The Fix: Defense in Depth» | scheda `terzi/gha-security-review.md`, riga 75: «strumenti dell'agente ridotti a lettura e ricerca; via il jolly sugli utenti ammessi» | ok |
| R-CI-09 | https://github.com/actions/checkout (sezione «Usage»: `persist-credentials` vale `true` se non lo si scrive, e le credenziali restano a disposizione dei passi successivi fino alla fine del job) | `gitlab-actionlint-checkout/actions-checkout.md`, riga 28: la scheda riporta alla lettera la riga «# Default: true» (riga 29: le credenziali restano ai passi successivi, il passo di fine job le toglie) | ok |
| R-CI-09 | `gha-security-review` di getsentry (Apache-2.0), «Check 4» (credenziali raggiungibili dal codice di un estraneo) | scheda `terzi/gha-security-review.md`, riga 68: «Credenziali forti (PAT, deploy key) raggiungibili da codice non fidato» | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Hardening for self-hosted runners»: non sono usa e getta, e chi apre una PR da un fork può comprometterli in modo che dura, anche in un repo privato) | `github/secure-use.md`, riga 25: «Anche nei privati o interni chi può aprire una pull request da un fork può compromettere il runner» (riga 24: non sono effimeri) | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`jobs.<job_id>.runs-on`», dove il valore può essere anche una variabile o una lista, «Choosing self-hosted runners» e «Choosing runners in a group») | `github/workflow-syntax.md`, riga 46: «Forme: stringa, variabile, lista di stringhe o variabili, oppure mappa con `group` e/o `labels`.» (riga 47: l'etichetta `self-hosted`; riga 48: i gruppi) Nota: sezione «`jobs.<job_id>.runs-on`» aggiunta dopo la prima passata. | ok |
| R-CI-10 | `gha-security-review` di getsentry (Apache-2.0), «Check 8» e `runner-infrastructure.md`, sezione «The Fix» | scheda `terzi/gha-security-review.md`, riga 104: «quelli ospitati da GitHub per il codice non fidato; se propri, effimeri, mai PR da fork» | ok |
| R-CI-10 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «GitHub Actions Configuration» (gli esempi girano su `ubuntu-latest`) e «CI Optimization» (i runner più grandi ospitati da GitHub) | `agent-skills/ci-cd-and-automation/SKILL.md`, riga 72: «runs-on: ubuntu-latest»; riga 326: «GitHub-hosted larger runners or self-hosted for CPU-heavy builds» Nota: voce aggiunta dopo la prima passata. La fonte usa quell'etichetta negli esempi e nomina i runner più grandi; non dice quali etichette sono standard. | ok |
| R-CI-11 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «The Quality Gate Pipeline» (un controllo che fallisce si ripara, non si salta) e «Red Flags» | `agent-skills/ci-cd-and-automation/SKILL.md`, riga 54: «**No gate can be skipped.** If lint fails, fix lint — don't disable the rule.» (riga 373 per «Red Flags») | ok |
| R-CI-11 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].continue-on-error`») | `github/workflow-syntax.md`, riga 40: «Sullo step: il job non fallisce se lo step fallisce.» | ok |
| R-CI-11 | https://docs.gitlab.com/ci/yaml/ (sezione «`allow_failure`»: con un job fallito ma tollerato la pipeline risulta riuscita) | `gitlab-actionlint-checkout/gitlab-ci-yaml.md`, riga 70: «Un job fallito ma tollerato mostra un avviso; la pipeline risulta riuscita» | ok |
| R-CI-12 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «Environment Management» e «Red Flags» | `agent-skills/ci-cd-and-automation/SKILL.md`, riga 377: «Secrets stored in code or CI config files (not secrets manager)» (riga 277 per «Environment Management») | ok |
| R-CI-12 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use secrets for sensitive information»: il mascheramento nei log non è garantito e non copre i valori derivati) | `github/secure-use.md`, riga 30: «Il mascheramento nei log non è garantito.» (riga 31: i valori derivati vanno registrati come segreti) | ok |
| R-CI-12 | https://docs.gitlab.com/ci/variables/ (sezioni «Define a CI/CD variable in the `.gitlab-ci.yml` file» e «Mask a CI/CD variable») | `gitlab-actionlint-checkout/gitlab-variables.md`, riga 31: «le variabili scritte nel file sono visibili a chi accede al repo: solo configurazione non sensibile» (riga 20 per i limiti della mascheratura) | ok |
| R-CI-12 | `gha-security-review` di getsentry (Apache-2.0), `permissions-and-secrets.md`, sezioni «Via Workflow Logs» e «Via Artifacts» | scheda `terzi/gha-security-review.md`, riga 92: «Valori derivati da un segreto (codificati, tagliati, trasformati) scritti nei log» (riga 93 per gli artefatti) | ok |
| R-CI-13 | catalogo 4 (riga `rules-ci`, regola minima: nessun segreto in una PR da fork) | catalogo, riga 152: «nessun segreto in `pull_request` da fork» | ok |
| R-CI-13 | https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target (sezioni «Risks of `pull_request_target`», dove lo stesso rischio vale per gli altri eventi con segreti, come `issue_comment`, «Deciding whether to use `pull_request_target`», dove anche installare dipendenze o lanciare una build esegue il codice di chi attacca, e «Hardening a `pull_request_target` workflow», che chiede solo i segreti necessari) | `github/pull-request-target.md`, riga 13: «Lo stesso vale per gli altri eventi con segreti, come `issue_comment` e `workflow_run`» (riga 14: installare dipendenze o lanciare una build; riga 18: solo i segreti necessari) Nota: la sezione «Risks of `pull_request_target`» è stata aggiunta alla voce dopo la prima passata. | ok |
| R-CI-13 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «Workflows in forked repositories»: con `pull_request` da un fork, per impostazione predefinita, i segreti non arrivano e il token è in sola lettura, per questo la regola guarda gli altri eventi) | `github/eventi.md`, riga 10: «Il token è in sola lettura e i segreti non arrivano al runner, tranne `GITHUB_TOKEN`.» Nota: voce entrata dopo la prima passata. È il comportamento predefinito: nei repository privati opzioni separate mandano ai fork i token in scrittura e i segreti (`github/impostazioni-actions-repository.md`, riga 29); la voce lo dice dopo la seconda passata. | ok |
| R-CI-13 | `gha-security-review` di getsentry (Apache-2.0), «Check 4» e `permissions-and-secrets.md`, sezione «Via Expression Injection» | scheda `terzi/gha-security-review.md`, riga 91: «Un segreto in `env:` accanto a un `run:` iniettabile: l'iniezione lo legge dall'ambiente.» | ok |
| R-CI-14 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Shell commands and scripts») | `gitlab-actionlint-checkout/gitlab-pipeline-security.md`, riga 31: «uno strumento installato in un job va preso a versione esatta e verificato con la somma di controllo prima dell'uso» | ok |
| R-CI-14 | `gha-security-review` di getsentry (Apache-2.0), `supply-chain.md`, sezione «Actions That curl \| bash at Runtime» (fissare l'azione non basta se a ogni corsa scarica uno script) | scheda `terzi/gha-security-review.md`, riga 82: «Azioni che a runtime scaricano ed eseguono uno script: il pin a SHA non basta.» | ok |
| R-CI-15 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Included configurations») | `gitlab-actionlint-checkout/gitlab-pipeline-security.md`, riga 12: «`project` con `ref` uguale a uno SHA completo o a un tag protetto; `component` con una versione esatta» (riga 14: i file remoti copiati e inclusi con `local`) | ok |
| R-CI-15 | https://docs.gitlab.com/ci/yaml/ (sezioni «`include:project`», dove al cambio del file incluso non parte nessuna pipeline né notifica e lo SHA corto può essere ambiguo, e «`include:integrity`») | `gitlab-actionlint-checkout/gitlab-ci-yaml.md`, riga 33: «quando il file incluso cambia non parte nessuna pipeline e nessuna notifica» (riga 34: lo SHA corto può essere ambiguo; riga 43: `integrity`) | ok |
| R-CI-16 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Docker images»: digest al posto del tag, niente variabili nel riferimento, il tag solo da un registro fidato quando il digest non è praticabile) | `gitlab-actionlint-checkout/gitlab-pipeline-security.md`, riga 19: «riferire le immagini per digest SHA (`nome@sha256:...`) invece che per tag» (righe 21 e 23: le variabili, il tag da un registro fidato) | ok |
| R-CI-16 | https://docs.gitlab.com/ci/yaml/ (sezione «`image`»: il solo nome vale `latest`) | `gitlab-actionlint-checkout/gitlab-ci-yaml.md`, riga 62: «Forme: `<nome>` (vale come `latest`), `<nome>:<tag>`, `<nome>@<digest>`» | ok |
| R-CI-17 | https://docs.gitlab.com/ci/variables/ (sezioni «Protect a CI/CD variable», «Mask a CI/CD variable» e «CI/CD variable security») | `gitlab-actionlint-checkout/gitlab-variables.md`, riga 11: «una variabile protetta è disponibile solo alle pipeline che girano su rami protetti o tag protetti» (righe 18 e 30 per le altre due sezioni) | ok |
| R-CI-17 | https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/ (sezioni «Run pipelines in the parent project», dove la pipeline di un fork lanciata nel genitore gira con le variabili del genitore, e «Prevent pipelines from fork projects») | `gitlab-actionlint-checkout/gitlab-merge-request-pipelines.md`, riga 17: «gira nel genitore, con le impostazioni, le risorse e le variabili di progetto del genitore» (riga 23 per il blocco delle pipeline dei fork) | ok |
| R-CI-18 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable»: la variabile si usa tra doppi apici) | `github/secure-use.md`, riga 20: «usare la variabile tra doppi apici» | ok |
| R-CI-18 | `gha-security-review` di getsentry (Apache-2.0), `expression-injection.md`, sezioni «Filename Injection» e «The Fix: Environment Variables» | scheda `terzi/gha-security-review.md`, riga 60: «il nome di un file può contenere una sostituzione di comando» (riga 63 per il rimedio) | ok |
| R-CI-18 | idea di Trail of Bits, `agentic-actions-auditor` (le virgolette non proteggono dentro `eval`) | idea letta dal controller sulla pagina, scheda `terzi/agentic-actions-auditor.md`, riga 100 (I60): «Le virgolette attorno alla variabile proteggono in un comando normale, non dentro `eval`.» | ok |
| R-CI-19 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezione «Red Flags» (i fallimenti della CI ignorati o messi a tacere) | `agent-skills/ci-cd-and-automation/SKILL.md`, riga 373: «CI failures ignored or silenced» | ok |
| R-CI-20 | catalogo 2.3 (riga `ci`: validazione dei workflow, per esempio actionlint) | catalogo, riga 98: «validazione dei workflow (per esempio `actionlint`)» | ok |
| R-CI-20 | https://github.com/rhysd/actionlint/blob/v1.7.12/docs/usage.md (sezione «Exit status»: 0 senza problemi, 1 con problemi) | `gitlab-actionlint-checkout/actionlint-usage.md`, riga 12: «`0`: il comando è andato a buon fine e non ha trovato problemi» (riga 13 per `1`) | ok |
| R-CI-20 | spec del nucleo, sezione 8.5 (gli effetti esterni sono negati finché l'utente non li approva) | spec del nucleo, righe 1138-1139: «1. veto, con un identificativo;» seguito da «2. `/tollgate:approve effect <id>`» (riga 1075: `gh` in scrittura tra gli effetti) | ok |
| R-CI-21 | spec del nucleo, sezione 8.5 (gli effetti esterni sono negati finché l'utente non li approva) | spec del nucleo, righe 1138-1139: «1. veto, con un identificativo;» seguito da «2. `/tollgate:approve effect <id>`» (riga 1075: `gh` in scrittura tra gli effetti) | ok |

## Sovrapposizioni

Le otto regole che toccano temi di regole già approvate (righe «Si sovrappone a:» della skill). Gli id esistono tutti nelle skill approvate (`skills/rules-security/SKILL.md`, righe 61, 70 e 91; `skills/rules-infra/SKILL.md`, righe 31, 47 e 59).

| Regola | Id approvato | Stesso difetto? | Esito |
|---|---|---|---|
| R-CI-05 | R-SECURITY-12 | sì: un comando costruito incollando un valore che arriva da fuori | ok |
| R-CI-07 | R-SECURITY-12 | sì, in senso largo: un valore da fuori usato senza un controllo al confine; qui il confine è il prompt | ok |
| R-CI-12 | R-SECURITY-10 | sì: un segreto scritto in un file versionato o in una riga di log | ok |
| R-CI-12 | R-INFRA-05 | sì: un segreto nei file versionati invece che nelle impostazioni del servizio | ok |
| R-CI-13 | R-SECURITY-10 | no: stesso tema (i segreti), difetto diverso. Un `env:` con `secrets.*` al livello del workflow viola R-CI-13 e non R-SECURITY-10 | no |
| R-CI-13 | R-INFRA-05 | no, come nella riga sopra | no |
| R-CI-16 | R-INFRA-09 | sì: un'immagine senza versione fissata; lì il Dockerfile, qui i job | ok |
| R-CI-17 | R-INFRA-05 | no: quella vieta il segreto nei file; R-CI-17 chiede al report di dire quali impostazioni di GitLab mettere | no |
| R-CI-18 | R-SECURITY-12 | sì: un valore da fuori dentro il testo di un comando | ok |
| R-CI-21 | R-SECURITY-17 | sì: credenziali vere e azioni su un servizio in linea | ok |
| R-CI-21 | R-INFRA-12 | sì: il task non pubblica e non cambia un servizio | ok |

Otto `ok` e tre `no`. Le tre righe `no` non tolgono nulla dalla skill: l'id esiste e il tema è lo stesso, ma nessun difetto cade insieme sotto le due regole, e la riga della skill lo dice già. La conseguenza è nella pagina per l'utente: per R-CI-13 e R-CI-17 la tabella delle sovrapposizioni dice «difetto diverso», e la domanda non è se toglierle, perché nessuna regola approvata le sostituisce.

## Pattern dei percorsi

| Pattern | Fonte | Citazione | Esito |
|---|---|---|---|
| `.github/workflows/**` | catalogo 2, riga `ci`; pagina della sintassi dei workflow di GitHub | catalogo, riga 47: la riga `ci` elenca `.github/workflows/**` (esclusi `tollgate-*`), `.gitlab-ci.yml` e `scripts/ci/**`; `github/workflow-syntax.md`, riga 10: «stanno nella cartella `.github/workflows` del repository»; `github/reuse-workflows.md`, riga 11: le sottocartelle non sono supportate | ok |
| `.github/actions/**` | decisione 1 del piano (`docs/superpowers/plans/2026-12-15-tollgate-c3-profilo-ci.md`); tutorial di GitHub sull'azione composita | decisione 1: la cartella non è nel catalogo ed entra perché un'azione del progetto gira nello stesso job del workflow che la chiama, con lo stesso token; `github/composite-action.md`, riga 12: «quella consigliata è `.github/actions`» | ok |
| `**/.gitlab-ci.yml` | catalogo 2, riga `ci`; pagina di GitLab sulle impostazioni della pipeline; decisione 1 del piano | `gitlab-actionlint-checkout/gitlab-pipeline-settings.md`, riga 11: «GitLab cerca il file di configurazione, `.gitlab-ci.yml`, nella radice del progetto» (riga 17: un altro percorso nel repo è ammesso) | ok |
| `scripts/ci/**` | catalogo 2, riga `ci` | catalogo, riga 47 (come nella prima riga). È una convenzione dei progetti, non un percorso fissato da GitHub o da GitLab: il commento del frammento lo dice | ok |
| `allow_prefixes = [".github/workflows/", ".github/actions/"]` | decisione 3 del piano | decisione 3: i due prefissi sono quelli di `ALLOWABLE_PREFIXES` in `bin/tollgate_core/fragments.py`, con lo stesso valore | ok |

Nessun pattern esce. `.github/actions/**` non è nel catalogo: averlo aggiunto è una scelta nostra, che la pagina per l'utente porta al punto 1 di «Cosa hai deciso».

File che non sono di CI e che i pattern accendono. Sono costi già scritti nelle decisioni del piano, quindi elencati e non `no`; la pagina per l'utente li porta tra i punti che l'utente ha deciso.

- `.github/workflows/**`: un `README.md` accanto a un workflow (K17), un file in una sottocartella che GitHub non usa come workflow (K32), il lockfile delle azioni (K40), un `.css` (K42). Un `README.md` da solo non fa nascere la proposta (K16).
- `.github/actions/**`: i file di un'azione che non sono CI, per esempio un `Dockerfile`, un `.tsx` o un `.css` (K7, K26, P36).
- `**/.gitlab-ci.yml`: un file annidato che GitLab non legge porta comunque il lavoro in L2 (K9, K41).
- `scripts/ci/**`: ogni file della cartella, qualunque cosa sia; in cambio uno script di CI che sta altrove non accende nulla.

Le altre chiavi del frammento: `keep_paths = true` e l'assenza del rilevamento per contenuto vengono dalla decisione 6 del piano; `min_level = "L2"` e lo specialista finale dal catalogo (sezioni 2 e 2.1); `dod` e `commands` vuoti dalla decisione 9 e dal catalogo 2.3. La lista di controllo dello specialista ripete cinque temi che le regole coprono (R-CI-01, 03, 04, 05 e 11).

Alla prima passata due commenti del frammento citavano la pagina sbagliata, senza toccare i pattern: «le sottocartelle non sono lette» con l'indirizzo della sintassi dei workflow (lo dice la pagina dei workflow riusabili, e dice solo che non sono supportate) e «la cartella che GitHub consiglia» con l'indirizzo della sintassi dei metadati (lo dice il tutorial dell'azione composita). I due commenti sono stati corretti dopo la prima passata e citano ora quelle due pagine, le stesse della tabella qui sopra.

## Guard e programmi vietati

Il controllo che nessuna regola ripeta un rifiuto di guard né chieda di lanciare un programma vietato. I rifiuti di guard stanno in `bin/tollgate_analysis/workflows.py`.

| Dove | Cosa nomina | Nota | Esito |
|---|---|---|---|
| paragrafo iniziale | l'elenco dei rifiuti di guard | coincide con il codice: `permissions` di primo livello, `write-all`, `statuses` e `checks` in scrittura, `pull_request_target`, `workflow_run`, ancore, alias, tag e tabulazioni; solo i figli diretti di `.github/workflows/`. Non è una regola: dice cosa le regole non ripetono | ok |
| R-CI-03 | `permissions` | estende a ciò che guard non vede (quali permessi di scrittura stanno nei job). Non chiede il blocco di primo livello e non nomina `write-all` | ok |
| R-CI-06 | `issue_comment` | non è un tema di guard | ok |
| R-CI-10 | l'evento `pull_request`, `runs-on` | non è un tema di guard | ok |
| R-CI-13 | la pagina su `pull_request_target`, solo nella `Fonte:` | la regola non vieta l'evento: dice quali job di GitHub ricevono i segreti; nomina `pull_request` e il blocco `permissions` del job, che guard non guarda. Nessuna regola nomina `pull_request_target` o `workflow_run` nel suo testo | ok |
| R-CI-07, R-CI-08 | un agente di IA in un job | parlano di ciò che il diff contiene; non chiedono di lanciare un modello | ok |
| R-CI-14 | uno scaricamento passato a una shell | è il difetto da cercare nel diff, non un comando da lanciare | ok |
| R-CI-17 | le impostazioni del progetto di GitLab | le imposta l'utente a mano; nessun `glab`, nessuna credenziale | ok |
| R-CI-20 | actionlint | lo lancia il `gate` se l'utente ce l'ha messo; la regola chiede al report l'esito, e il paragrafo iniziale vieta a chi scrive di lanciarlo | ok |
| R-CI-21 | push, pipeline, impostazioni, pubblicazioni | li vieta | ok |
| «Dove informarsi» | actionlint e le due skill di terzi | actionlint lo lancia il `gate`, non chi scrive. Le due skill si consultano; dopo la prima passata la skill dice anche che i comandi che propongono non si eseguono | ok |

Un solo caso prende due verdetti: `write-all` al primo livello lo rifiuta guard e viola anche R-CI-03. La regola ammette `statuses: write` o `checks: write` in un job che guard poi rifiuta: lo dice il paragrafo iniziale della skill. Nessuna regola chiede `act`, `gitlab-runner`, `glab`, `docker` o credenziali vere. Negli esempi non c'è nessun segreto, token o chiave che sembri vero: `nome@sha256:…` e `secrets.*` sono forme, non valori.

## Parti dichiarate «scelta nostra»

Non hanno una fonte e la skill lo dice nella `Fonte:` di ogni regola. Il verificatore non le ha verificate. Stanno nella pagina per l'utente, nella sezione «Cosa hai deciso» (punto 24, e i punti 12, 13 e 14 per le tre più pesanti):

- R-CI-01: che lo scriva il report.
- R-CI-02: l'estensione a eventi e parole chiave. Il progetto di B, sezione 3.4, non ha una riga per `ci`: è la regola con l'appoggio più debole.
- R-CI-04: chiedere lo SHA anche dove c'è il lockfile delle azioni.
- R-CI-05: trattare come non fidati gli `inputs` di un'azione.
- R-CI-06: il permesso chiesto all'API di GitHub come alternativa al ruolo.
- R-CI-07: la condizione su strumenti, permessi e credenziali.
- R-CI-09: chiederlo solo dove gira codice di una PR, e non bloccare.
- R-CI-10: il commento accanto a un'etichetta non standard o a un `group:`, e il giudizio di un'espressione sui valori scritti nel file.
- R-CI-11: l'elenco dei modi e l'eccezione per il task.
- R-CI-13: contare tra gli eventi l'avvio a mano, e vietare ogni segreto invece dei soli non necessari.
- R-CI-14: applicarla a ogni passo, anche su GitHub.
- R-CI-15: non ammettere il tag protetto, che dal diff non si vede.
- R-CI-16: l'estensione a `services:` e alle immagini dei job di GitHub, e il motivo scritto accanto.
- R-CI-17: che lo dica il report.
- R-CI-18: la lista di argomenti negli altri linguaggi.
- R-CI-19: `set -e`, `pipefail` e l'alternativa del controllo esplicito.
- R-CI-20: che lo dica il report, e la lettura riga per riga dove actionlint non c'è.
- R-CI-21: l'elenco delle azioni.
- L'introduzione della skill: i criteri per riconoscere nel diff un workflow, un'azione, uno script di CI e un dato non fidato.
- Il frammento: `.github/actions/**` aggiunto al catalogo, e `**/.gitlab-ci.yml` proposto a qualunque profondità.
- Le precedenze tra profili (la tabella della decisione 5 del piano): costi che la pagina porta in «Cosa hai deciso».

Fatti scritti nelle regole che nessuna copia conferma. Stanno sotto una «scelta nostra», quindi non sono `no`, ma conviene saperlo:

- R-CI-16: la chiave `container:` di GitHub e `services:` di GitLab non compaiono in nessuna copia (`services:` di GitHub solo in un esempio di `ci-cd-and-automation`, riga 105; la forma `docker://` è in `github/workflow-syntax.md`, riga 27).
- R-CI-11: `when: manual` compare solo dentro la sezione di `allow_failure` (`gitlab-actionlint-checkout/gitlab-ci-yaml.md`, riga 69), non come modo di rendere facoltativo un job.
- R-CI-19: `set -o pipefail` non ha una fonte tra le copie.
- R-CI-10: l'etichetta `ubuntu-latest` e i runner più grandi ospitati da GitHub compaiono solo nella copia di `ci-cd-and-automation` (righe 72 e 326), non nelle schede delle pagine di GitHub.

Tre regole che bloccano chiedono a chi rivede qualcosa che il diff da solo non sempre mostra: in R-CI-04 di chi è un repo (la regola ha la via d'uscita: vale come di terzi), in R-CI-10 se un'etichetta è di un runner proprio (da qui il commento accanto), in R-CI-11 se il task chiedeva di togliere il controllo.

## Regole tolte dalla verifica

Nessuna regola esce: ciascuna ha almeno una voce `ok`, e i numeri restano. Nessun pattern esce.

Due voci sono uscite. La prima è quella di R-CI-04 sul lockfile delle azioni (la riga `no` della tabella). Con lei è uscita dal testo della regola l'eccezione che reggeva: la regola chiede ora lo SHA anche dove c'è il lockfile, e lo dichiara scelta nostra. L'altra strada, tenere l'eccezione con la condizione dell'adesione, chiedeva di rileggere la pagina di GitHub, perché la scheda non dice come si vede quali workflow aderiscono; la pagina per l'utente la porta al punto 12 di «Cosa hai deciso». Il lockfile resta nominato in «Dove informarsi».

La seconda è la voce di R-CI-13 sulla pagina delle merge request di GitLab (sezione «Run pipelines in the parent project»). Alla prima passata era `ok`: non è uscita per un esito `no`, ma perché il testo nuovo della regola parla solo di GitHub. Al suo posto è entrata la voce sulla pagina degli eventi. Due cose che la regola ha smesso di guardare, da sapere: una merge request di GitLab da un fork, per cui resta solo R-CI-17, che è sul report e non blocca; e un job su `pull_request` in un repository privato dove le opzioni mandano ai fork segreti o token in scrittura, che nessuna regola guarda più. Quelle opzioni dal diff non si vedono.

Frasi copiate: il verificatore non ha trovato nella skill nessuna frase uguale a una fonte di terzi per più di una decina di parole, nemmeno tradotta. I due punti più vicini stanno sotto la soglia: la `Fonte:` di R-CI-08 ripete otto parole di fila della scheda del controller, che sono parole del controller; la `Fonte:` di R-CI-19 traduce quattro parole di «Red Flags».

Idee CC BY-SA senza la dicitura: nessuna. Le tre voci dicono «idea di Trail of Bits», e la sezione «Fonti» della skill dice che da lì vengono solo idee.

Tracce di istruzioni nelle copie. Alcune fonti sono scritte come ordini a un agente: la skill `ci-cd-and-automation` (comandi d'esempio e un testo da passare a un agente), le due skill di terzi descritte nelle schede (comandi di shell da lanciare sul repo, letture di repo remoti con `gh api`, finti file d'istruzione usati come esempi d'attacco), la pagina di actionlint (comandi d'esempio, anche uno script scaricato dalla rete). Sono state lette come dati: nessuno di quei comandi è stato eseguito, da chi ha raccolto le copie, dal verificatore o da chi ha scritto questa pagina.
