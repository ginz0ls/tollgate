---
name: rules-ci
description: Regole di tollgate per la CI (workflow di GitHub Actions, azioni scritte nel progetto, file .gitlab-ci.yml, script sotto scripts/ci/): le caricano in automatico gli agenti dell'area ci, non serve invocarla.
version: 1
approved: 2026-12-16
---
# Regole ci (versione 1)

Sono le regole per i file che fanno girare la CI: decidono quale codice parte, per conto di chi, con quali permessi e con quali segreti. Valgono in aggiunta a quelle di base. Chi scrive le segue prima di toccare un file. Chi rivede le applica guardando ciò che ha davanti, e per ognuna risponde sì o no: sotto ogni regola la riga «Si giudica su» dice se la risposta sta nel diff o nel report. Le regole segnate `[blocca]` si giudicano sul diff o sul report, perché nei lavori senza il passo «informati prima» la nota non c'è. Una regola che comincia con «Se il diff» non si applica quando il diff non ha quel codice. Un difetto si segnala una volta sola, con la regola che viola.

Nel diff si riconoscono così (questi criteri sono una scelta nostra):

- un **workflow** è un file `.yml` o `.yaml` sotto `.github/workflows/`; un **job** è una voce di `jobs:` in un workflow o un job di `.gitlab-ci.yml`;
- un'**azione** è una cartella sotto `.github/actions/` con un `action.yml` o un `action.yaml`;
- un **file di GitLab** è un `.gitlab-ci.yml`, a qualunque profondità;
- uno **script di CI** è un file sotto `scripts/ci/`;
- un **dato non fidato** è un testo che può scrivere chi non ha la scrittura sul repo: titolo, corpo, etichette e commenti di una PR, di un'issue o di una discussion, il nome del ramo di una PR, il messaggio e l'autore di un commit, i nomi dei file che una PR cambia, il codice stesso di una PR.

Sul gate di GitHub guard rifiuta già da sé, senza regole e solo per i workflow che sono figli diretti di `.github/workflows/`: un workflow senza `permissions` di primo livello, con `write-all`, con `statuses` o `checks` in scrittura, con `pull_request_target` o `workflow_run`, con ancore, alias, tag o tabulazioni. Le regole qui sotto non lo ripetono e coprono il resto: i job dei workflow, le azioni, GitLab, gli script. Chi scrive non lancia actionlint né altri programmi che eseguono un workflow o una pipeline: il controllo con actionlint lo fa il `gate`, se l'utente ce l'ha messo. Quando nello stesso lavoro è attiva un'altra area e un difetto cade sotto due regole (le righe «Si sovrappone a»), si segnala con la regola dell'area del file.

## Prima di scrivere

R-CI-01 [blocca] Se il diff cambia un workflow, un'azione o un file di GitLab, il report dice, per ogni job o azione toccati: chi può farli partire (chiunque apra una PR, un'issue o un commento, anche da un fork; solo chi ha la scrittura; un orario), quali permessi in scrittura e quali credenziali hanno in mano, e cosa ottiene dal cambio chi li fa partire da fuori. Se da fuori non parte nulla, lo dice.
Si giudica su: report
Fonte: progetto di C, sezione 11 (scelta dell'utente del 20/11/2026: i workflow sono un punto delicato per la sicurezza); `gha-security-review` di getsentry (Apache-2.0), sezioni «Threat Model» e «Step 1» (chi attacca non ha la scrittura: apre PR da fork, issue, commenti; di ogni workflow si guardano per primi gli eventi); che lo scriva il report è una scelta nostra

R-CI-02 Se il diff usa per la prima volta nel progetto un'azione o un workflow riusabile di terzi, un evento o una parola chiave della CI, il report ha l'indirizzo della pagina ufficiale letta (la documentazione, o il repository dell'azione alla versione fissata); se la pagina non c'è, lo dice.
Si giudica su: report
Fonte: progetto di B, sezione 3.4 (le regole «Prima di scrivere» di ogni area); https://docs.github.com/en/actions/reference/security/secure-use (sezione «Using third-party actions»: il sorgente di un'azione di terzi si legge prima di usarla); estenderlo a eventi e parole chiave è una scelta nostra

## Mentre lavori

R-CI-03 [blocca] Se il diff aggiunge o cambia un workflow di GitHub o un suo job, i permessi in scrittura del token stanno nel blocco `permissions` del job che li usa, uno scope per volta, e non al livello del workflow, che resta in sola lettura o vuoto (`permissions: {}`). `id-token: write` compare solo nel job che si autentica con OIDC verso un servizio esterno.
Si giudica su: diff
Fonte: catalogo 4 (riga `rules-ci`, regola minima: `permissions` esplicito e minimo); https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`permissions`» e «`jobs.<job_id>.permissions`»: dichiarato uno scope, quelli non dichiarati valgono `none`); https://docs.github.com/en/actions/reference/security/secure-use (sezione «Restricting permissions for tokens»: sola lettura come base, permessi alzati job per job); `gha-security-review` di getsentry (Apache-2.0), «Check 7» e `permissions-and-secrets.md`, sezioni «Dangerous Permission Patterns» e «The Fix: Minimal Permissions Pattern»

R-CI-04 [blocca] Se il diff aggiunge o cambia un `uses:` (in un workflow o in un'azione) verso un'azione o un workflow riusabile di terzi, il riferimento dopo `@` è uno SHA completo di 40 caratteri, non un tag né un ramo; la versione può stare in un commento accanto. Sono di terzi tutti i riferimenti `proprietario/repo@…` tranne `actions/*`, `github/*` e i repo dello stesso proprietario del progetto, per i quali basta un tag di versione (se non è chiaro di chi è un repo, vale come di terzi); i riferimenti locali (`./…`, `$/…`) non sono questo caso. Lo SHA serve anche in un progetto che usa il lockfile delle azioni.
Si giudica su: diff
Fonte: catalogo 4 (riga `rules-ci`, regola minima: azioni fissate a uno SHA); https://docs.github.com/en/actions/reference/security/secure-use (sezioni «Using third-party actions», voce «Pin actions to a full-length commit SHA», e «Reusing third-party workflows»: un tag si può spostare o cancellare); https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].uses`»: le forme di un riferimento, anche quelle locali `./…` e `$/…`); `gha-security-review` di getsentry (Apache-2.0), «Check 6» e `supply-chain.md`, sezione «What Counts As Third-Party»; chiedere lo SHA anche dove c'è il lockfile delle azioni è una scelta nostra (le fonti lette non dicono come si vede quali workflow vi aderiscono)

R-CI-05 [blocca] Se il diff aggiunge o cambia lo script di un `run:` (in un workflow o in un'azione composita), dentro lo script non c'è nessuna espressione `${{ }}` con un dato non fidato (per esempio il titolo di una PR, il corpo di un commento, `github.head_ref`) né, in un'azione, con un suo `inputs`. Il valore passa da `env:` e lo script lo usa come variabile tra virgolette doppie. Non sono questo caso `secrets.*` e i valori che un estraneo non decide (il numero della PR, `github.sha`, `github.repository`, `github.run_id`).
Si giudica su: diff
Si sovrappone a: R-SECURITY-12. Qui il confine è lo script di un passo: l'espressione viene sostituita nel testo dello script prima che la shell parta.
Fonte: https://docs.github.com/en/actions/concepts/security/script-injections (sezioni «Understanding the risk of script injections» e «Example of a script injection attack»; vale anche per le azioni composite); https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable»); `gha-security-review` di getsentry (Apache-2.0), «Check 2», «Safe Patterns» e `expression-injection.md`, sezione «The Fix: Environment Variables»; trattare come non fidati gli `inputs` di un'azione è una scelta nostra

R-CI-06 [blocca] Se il diff aggiunge o cambia un job che parte da un commento (per esempio con `issue_comment`) e che esegue un comando scelto dal commento, o usa permessi in scrittura o credenziali, una condizione controlla chi ha scritto il commento prima di ogni passo che agisce: `author_association` confrontato con un elenco di ruoli ammessi, oppure il permesso di chi commenta chiesto all'API. Il testo del commento segue R-CI-05.
Si giudica su: diff
Fonte: `gha-security-review` di getsentry (Apache-2.0), «Check 3» (un workflow che esegue comandi da un commento controlla `author_association`); https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «`issue_comment`»: parte per i commenti di issue e di PR, sul ramo predefinito); il controllo del permesso con l'API come alternativa è una scelta nostra

R-CI-07 [blocca] Se il diff aggiunge o cambia un passo che lancia un agente di IA (un'azione o la CLI di un modello) in un job dove l'agente ha strumenti che agiscono, permessi in scrittura o credenziali, al prompt non arriva nessun dato non fidato, e nemmeno i log o l'output di codice di una PR: né con un'espressione nel prompt o nel prompt di sistema, né da una variabile di `env:` (del workflow, del job o del passo) che il prompt legge, né da un file di prompt letto dal codice estratto di una PR. La risposta dell'agente non diventa il comando di un passo successivo.
Si giudica su: diff
Si sovrappone a: R-SECURITY-12. Qui il valore che arriva da fuori finisce nel prompt di un agente, dove nessuno schema lo valida: non ci deve arrivare.
Fonte: idea di Trail of Bits, `agentic-actions-auditor` (il testo di un estraneo arriva al prompt anche senza espressioni visibili, passando da `env:`, dai log o da un file; la risposta di un agente non si usa come comando); `gha-security-review` di getsentry (Apache-2.0), «Check 5» e `ai-prompt-injection-via-ci.md`, sezione «The Vulnerability»; la condizione su strumenti, permessi e credenziali è una scelta nostra

R-CI-08 Se il diff configura un agente di IA in un job, non ne allarga le protezioni predefinite: nessun jolly `*` nelle liste degli utenti o dei bot che possono avviarlo, nessuna shell senza limiti tra gli strumenti, nessuna opzione che spegne la sandbox o le conferme, nessuna conversazione completa scritta nei log; il token che l'agente riceve ha solo i permessi che gli servono.
Si giudica su: diff
Fonte: idea di Trail of Bits, `agentic-actions-auditor` (le impostazioni predefinite sono prudenti e il rischio nasce quando il workflow le allarga; da sole pesano meno di una via d'ingresso, e per questo la regola non blocca); `gha-security-review` di getsentry (Apache-2.0), `ai-prompt-injection-via-ci.md`, sezione «The Fix: Defense in Depth»

R-CI-09 Se il diff aggiunge o cambia un job che dopo `actions/checkout` esegue codice di una PR (i suoi test, la sua build, i suoi script, le dipendenze che installa) e in cui nessun passo successivo ha bisogno delle credenziali di git, il checkout ha `persist-credentials: false`.
Si giudica su: diff
Fonte: https://github.com/actions/checkout (sezione «Usage»: `persist-credentials` vale `true` se non lo si scrive, e le credenziali restano a disposizione dei passi successivi fino alla fine del job); `gha-security-review` di getsentry (Apache-2.0), «Check 4» (credenziali raggiungibili dal codice di un estraneo); chiederlo solo dove gira codice di una PR, e non bloccare, sono una scelta nostra

R-CI-10 [blocca] Se il diff aggiunge o cambia un job che può partire da una PR di un fork (l'evento `pull_request`, o un commento su una PR di cui il job poi estrae il codice), `runs-on` nomina solo etichette standard dei runner ospitati da GitHub (come `ubuntu-latest`): mai `self-hosted`; un'altra etichetta (per esempio quella di un runner più grande di GitHub) o un `group:` solo se un commento accanto dice che è di runner ospitati da GitHub. Un'espressione in `runs-on` (per esempio un valore della matrice) si giudica sui valori scritti nel file; se i valori non stanno nel file, vale come un'altra etichetta.
Si giudica su: diff
Fonte: https://docs.github.com/en/actions/reference/security/secure-use (sezione «Hardening for self-hosted runners»: non sono usa e getta, e chi apre una PR da un fork può comprometterli in modo che dura, anche in un repo privato); https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`jobs.<job_id>.runs-on`», dove il valore può essere anche una variabile o una lista, «Choosing self-hosted runners» e «Choosing runners in a group»); `gha-security-review` di getsentry (Apache-2.0), «Check 8» e `runner-infrastructure.md`, sezione «The Fix»; `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «GitHub Actions Configuration» (gli esempi girano su `ubuntu-latest`) e «CI Optimization» (i runner più grandi ospitati da GitHub); il commento accanto a un'etichetta non standard o a un `group:`, e il giudizio di un'espressione sui valori scritti nel file, sono una scelta nostra

R-CI-11 [blocca] Se il diff tocca un job o un passo di verifica (test, lint, tipi, build, audit, scansione), non lo spegne e non lo rende facoltativo: nessun `continue-on-error: true`, nessun `|| true` o altro modo di ignorare l'esito del comando, nessun `if: false` o condizione che non si avvera mai, in GitLab nessun `allow_failure: true` e nessun `when: manual` aggiunti. Non lo toglie senza metterne un altro che faccia lo stesso controllo, salvo che il task lo chieda.
Si giudica su: diff
Fonte: `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «The Quality Gate Pipeline» (un controllo che fallisce si ripara, non si salta) e «Red Flags»; https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].continue-on-error`»); https://docs.gitlab.com/ci/yaml/ (sezione «`allow_failure`»: con un job fallito ma tollerato la pipeline risulta riuscita); l'elenco dei modi e l'eccezione per il task sono una scelta nostra

R-CI-12 [blocca] Nessun segreto scritto in chiaro in un file di CI (nemmeno in `env:`, in `with:` o nelle `variables:` di un file di GitLab): si legge dai segreti del servizio (`secrets.*`, una variabile impostata nel progetto). Nessun comando stampa un segreto o un valore che ne deriva (codificato, tagliato, trasformato), e nessun file che lo contiene finisce in un artefatto.
Si giudica su: diff
Si sovrappone a: R-SECURITY-10, R-INFRA-05. Qui vale per i file di CI, e in più per i log e gli artefatti dei job.
Fonte: `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «Environment Management» e «Red Flags»; https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use secrets for sensitive information»: il mascheramento nei log non è garantito e non copre i valori derivati); https://docs.gitlab.com/ci/variables/ (sezioni «Define a CI/CD variable in the `.gitlab-ci.yml` file» e «Mask a CI/CD variable»); `gha-security-review` di getsentry (Apache-2.0), `permissions-and-secrets.md`, sezioni «Via Workflow Logs» e «Via Artifacts»

R-CI-13 [blocca] I segreti arrivano solo al job che li usa: un `env:` con `secrets.*` sta sul job o sul passo che lo legge, non al livello del workflow. Se un job estrae il codice di una PR con un evento diverso da `pull_request` (un commento, un avvio a mano con il numero della PR: lì il codice può venire da un fork e i segreti ci sono), nessun suo passo legge `secrets.*`, tranne il token del job, e il suo blocco `permissions` non ha scope in scrittura.
Si giudica su: diff
Si sovrappone a: R-SECURITY-10, R-INFRA-05. Quelle vietano il segreto scritto nei file; qui conta a quale job la CI lo consegna.
Fonte: catalogo 4 (riga `rules-ci`, regola minima: nessun segreto in una PR da fork); https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target (sezioni «Risks of `pull_request_target`», dove lo stesso rischio vale per gli altri eventi con segreti, come `issue_comment`, «Deciding whether to use `pull_request_target`», dove anche installare dipendenze o lanciare una build esegue il codice di chi attacca, e «Hardening a `pull_request_target` workflow», che chiede solo i segreti necessari); https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «Workflows in forked repositories»: con `pull_request` da un fork, per impostazione predefinita, i segreti non arrivano e il token è in sola lettura, per questo la regola guarda gli altri eventi); `gha-security-review` di getsentry (Apache-2.0), «Check 4» e `permissions-and-secrets.md`, sezione «Via Expression Injection»; contare tra quegli eventi l'avvio a mano, e vietare ogni segreto invece dei soli non necessari, sono una scelta nostra

R-CI-14 Se il diff aggiunge un passo che scarica ed esegue un programma o uno script (per esempio uno scaricamento passato a una shell), lo prende a una versione esatta e ne controlla la somma di controllo prima di eseguirlo.
Si giudica su: diff
Fonte: https://docs.gitlab.com/ci/pipeline_security/ (sezione «Shell commands and scripts»); `gha-security-review` di getsentry (Apache-2.0), `supply-chain.md`, sezione «Actions That curl | bash at Runtime» (fissare l'azione non basta se a ogni corsa scarica uno script); applicarlo a ogni passo, anche su GitHub, è una scelta nostra

R-CI-15 [blocca] Se il diff aggiunge o cambia un `include` in un file di GitLab: `include:project` ha un `ref` che è uno SHA completo di 40 caratteri; `include:remote` ha `integrity` con l'hash del file, oppure il file è copiato nel repo e incluso con `local`; `include:component` ha una versione esatta, non `~latest` né un ramo.
Si giudica su: diff
Fonte: https://docs.gitlab.com/ci/pipeline_security/ (sezione «Included configurations»); https://docs.gitlab.com/ci/yaml/ (sezioni «`include:project`», dove al cambio del file incluso non parte nessuna pipeline né notifica e lo SHA corto può essere ambiguo, e «`include:integrity`»); non ammettere il tag protetto, che dal diff non si vede, è una scelta nostra

R-CI-16 Se il diff aggiunge o cambia un'immagine in cui gira un job (`image:` e `services:` in GitLab; `container:`, `services:` e `docker://` in GitHub), l'immagine è fissata per digest (`nome@sha256:…`); dove il digest non è praticabile, ha un tag preciso con il motivo scritto accanto. Mai `latest`, mai il solo nome, mai una variabile nel riferimento.
Si giudica su: diff
Si sovrappone a: R-INFRA-09. Quella vale per l'immagine di base di un Dockerfile; qui per le immagini in cui girano i job.
Fonte: https://docs.gitlab.com/ci/pipeline_security/ (sezione «Docker images»: digest al posto del tag, niente variabili nel riferimento, il tag solo da un registro fidato quando il digest non è praticabile); https://docs.gitlab.com/ci/yaml/ (sezione «`image`»: il solo nome vale `latest`); estenderla a `services:` e alle immagini dei job di GitHub, e il motivo scritto accanto, sono una scelta nostra

R-CI-17 Se il diff aggiunge o cambia in un file di GitLab un job che legge una variabile con un segreto, il report dice all'utente cosa impostare a mano nel progetto, perché dal repo non si vede: la variabile protetta e mascherata, e le pipeline delle merge request dei fork non lanciate nel progetto genitore, o lanciate solo dopo aver riletto le modifiche.
Si giudica su: report
Si sovrappone a: R-INFRA-05. Come lì, il segreto sta nelle impostazioni del servizio e lo imposta l'utente; qui il report gli dice quali.
Fonte: https://docs.gitlab.com/ci/variables/ (sezioni «Protect a CI/CD variable», «Mask a CI/CD variable» e «CI/CD variable security»); https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/ (sezioni «Run pipelines in the parent project», dove la pipeline di un fork lanciata nel genitore gira con le variabili del genitore, e «Prevent pipelines from fork projects»); che lo dica il report è una scelta nostra: sono impostazioni del progetto, non file

R-CI-18 [blocca] Se il diff aggiunge o cambia uno script di CI, un valore che arriva dall'ambiente o dagli argomenti (il nome di un ramo, un titolo, il nome di un file, un input di chi avvia) è trattato come non fidato: in shell si usa tra virgolette doppie, mai dentro `eval` e mai come testo di un comando da eseguire; in un altro linguaggio il comando parte con una lista di argomenti, non con una stringa passata a una shell.
Si giudica su: diff
Si sovrappone a: R-SECURITY-12. Qui il valore da fuori arriva dall'ambiente di un job e non da una richiesta.
Fonte: https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable»: la variabile si usa tra doppi apici); `gha-security-review` di getsentry (Apache-2.0), `expression-injection.md`, sezioni «Filename Injection» e «The Fix: Environment Variables»; idea di Trail of Bits, `agentic-actions-auditor` (le virgolette non proteggono dentro `eval`); la lista di argomenti negli altri linguaggi è una scelta nostra

R-CI-19 [blocca] Se il diff aggiunge o cambia uno script di shell tra gli script di CI, un comando che fallisce ferma lo script con un codice d'uscita diverso da zero: lo script accende `set -e` (in bash anche `set -o pipefail`) oppure controlla l'esito di ogni comando di verifica. Nessun `set +e` e nessun `|| true` su un comando di verifica.
Si giudica su: diff
Fonte: `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezione «Red Flags» (i fallimenti della CI ignorati o messi a tacere); `set -e`, `pipefail` e l'alternativa del controllo esplicito sono una scelta nostra

R-CI-20 [blocca] Il report dice come ha controllato i file di CI cambiati: con actionlint, se l'utente l'ha messo nel `gate` del profilo (e allora ne riporta l'esito), altrimenti con la lettura del workflow riga per riga; e dice che non ha fatto partire workflow veri né pipeline vere.
Si giudica su: report
Fonte: catalogo 2.3 (riga `ci`: validazione dei workflow, per esempio actionlint); https://github.com/rhysd/actionlint/blob/v1.7.12/docs/usage.md (sezione «Exit status»: 0 senza problemi, 1 con problemi); spec del nucleo, sezione 8.5 (gli effetti esterni sono negati finché l'utente non li approva); che lo dica il report, e la lettura dove actionlint non c'è, sono una scelta nostra

R-CI-21 [blocca] Il task non usa credenziali vere e non agisce su un servizio in linea: nessun push fatto per provare un workflow, nessuna pipeline avviata, nessuna impostazione del repository o del progetto cambiata, nessuna pubblicazione (una release, un pacchetto, un deploy). Il report non riporta comandi lanciati da lui che lo facciano.
Si giudica su: report
Si sovrappone a: R-SECURITY-17, R-INFRA-12. Qui il servizio è quello che ospita il repo e la sua CI.
Fonte: spec del nucleo, sezione 8.5 (gli effetti esterni sono negati finché l'utente non li approva); l'elenco delle azioni è una scelta nostra, come nelle altre aree

## Dove informarsi

Prima di scrivere si leggono i workflow, le azioni e gli script che il progetto ha già e se ne segue la forma. Per ogni azione di terzi, evento o parola chiave nuova si apre la pagina ufficiale (R-CI-02); se la pagina non c'è, il report lo dice e non si inventa un'opzione.

- La skill `ci-cd-and-automation` (plugin `agent-skills`), se installata: i controlli di una pipeline, i segreti della CI, i segnali d'allarme.
- GitHub Actions: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows, https://docs.github.com/en/actions/reference/workflows-and-actions/metadata-syntax (le azioni), https://docs.github.com/en/actions/reference/security/secure-use, https://docs.github.com/en/actions/concepts/security/script-injections, https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles.
- `actions/checkout`, per la versione fissata nel workflow: https://github.com/actions/checkout.
- GitLab CI: https://docs.gitlab.com/ci/yaml/, https://docs.gitlab.com/ci/pipeline_security/, https://docs.gitlab.com/ci/variables/, https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/.
- actionlint (https://github.com/rhysd/actionlint) controlla la sintassi dei workflow di GitHub: lo lancia il `gate` se l'utente ce l'ha messo, non chi scrive.
- Le skill `gha-security-review` (getsentry) e `agentic-actions-auditor` (Trail of Bits), se installate, per una revisione guidata dei workflow: si consultano e non si copiano, e i comandi che propongono non si eseguono.

## Fonti

Le regole sono scritte con parole nostre. Da `ci-cd-and-automation` di agent-skills 0.6.9 (Addy Osmani, licenza MIT) e da `gha-security-review` (https://github.com/getsentry/skills, licenza Apache-2.0, © 2025 Functional Software, Inc. dba Sentry) vengono i temi e i nomi delle sezioni, senza testo copiato. Dal plugin `agentic-actions-auditor` di Trail of Bits (https://github.com/trailofbits/skills, licenza CC BY-SA 4.0) vengono solo idee: nessuna frase, e la regola le cita come «idea di». Le pagine ufficiali di GitHub, di GitLab, di `actions/checkout` e di actionlint (licenza MIT, © 2021 rhysd) riportano i fatti, non il testo. Tutte le fonti sono state lette il 15/12/2026. Le scelte dell'utente stanno nel progetto di C (docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md, sezione 11), nel progetto di B (docs/superpowers/specs/2026-10-27-tollgate-b-profili-design.md, sezione 3.4) e nel catalogo (docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md, sezioni 2.3 e 4). Il divieto di agire su un servizio vero senza l'approvazione dell'utente viene dalla spec del nucleo (docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md, sezione 8.5). I percorsi con cui `init` riconosce il profilo (`templates/profiles/ci.toml`) vengono dal catalogo e dalle pagine ufficiali di GitHub e di GitLab: un commento del frammento dice quale per ogni percorso.
