# Task 5, Step 1: verifica delle fonti di `rules-ci` e dei pattern di `ci.toml`

Verificatore in sola lettura (Fable), sul commit `e48a0d4` del ramo `c3-profilo-ci`. `F/` sta per `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/fonti/ci/`.

**Metodo.** Letti per intero: `skills/rules-ci/SKILL.md` (129 righe, 21 regole), `templates/profiles/ci.toml`, `W/task-4-regole-report.md`, `F/FONTI.md`, tutte le copie sotto `F/github/`, `F/gitlab-actionlint-checkout/`, `F/terzi/`, `F/agent-skills/ci-cd-and-automation/SKILL.md` e la testa di `F/agent-skills/LICENSE` (MIT, © 2025 Addy Osmani). Letti per le parti citate: `W/task-4-report.md`, `W/decisions.md` (1, 3, 5, 6, 7, 9, 12, 17), le righe `Ruling:` di `W/progress.md`, `W/fatti-verificati.md` (righe 33-35), il progetto di C (sezione 11), il progetto di B (sezioni 3-3.4), il catalogo (righe `ci` delle sezioni 2, 2.1, 2.3, 4), la spec del nucleo (8.5), `R-SECURITY-10/12/17`, `R-INFRA-05/09/12`, i nomi dei test di `tests/test_rules_ci.py`. `sha256sum -c SHA256SUMS` dentro `F/`: 28 file su 28 `OK` (`FONTI.md` non è nell'elenco delle somme). Nessuna rete, nessun programma, nessun subagente, nessun altro file scritto.

Tre avvertenze sul metodo:
- Le copie delle pagine di GitHub, GitLab, actionlint e `actions/checkout` sono **riassunti di WebFetch**, non il testo delle pagine (lo dice ogni file in testa). Le citazioni qui sotto sono quindi righe del riassunto: provano che la scheda dice quel fatto e nomina quella sezione, non la lettera della pagina. Le due schede di `terzi/` sono parole del controller.
- Il confronto «frase copiata» si può fare alla lettera solo con `ci-cd-and-automation` (unica copia intera); per il resto solo con i riassunti.
- Il brief nomina `bin/tollgate_core/workflows.py`: quel file non c'è. I rifiuti di guard stanno in `bin/tollgate_analysis/workflows.py`, ed è quello che ho letto.

## Regole e fonti

| Regola | Fonte (pagina, sezione) | Citazione | Esito |
|---|---|---|---|
| R-CI-01 | progetto di C, sezione 11 (scelta dell'utente del 20/11/2026: i workflow sono un punto delicato per la sicurezza) | spec di C, riga 213: «i workflow sono un punto delicato per la sicurezza (permessi dei token, azioni fissate per SHA, segreti)» | ok |
| R-CI-01 | `gha-security-review` di getsentry (Apache-2.0), sezioni «Threat Model» e «Step 1» | `F/terzi/gha-security-review.md:23`: «(«Threat Model») Conta solo l'attaccante esterno senza accesso in scrittura: apre PR da fork, apre issue, commenta.» (lo «Step 1» è alla riga 27) | ok |
| R-CI-02 | progetto di B, sezione 3.4 (le regole «Prima di scrivere» di ogni area) | spec di B, riga 90: «Ogni `rules-<area>` comincia con una sezione «Prima di scrivere» con regole numerate e verificabili» | ok |
| R-CI-02 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Using third-party actions») | `F/github/secure-use.md:14`: «Il sorgente dell'azione va comunque letto.» | ok |
| R-CI-03 | catalogo 4 (riga `rules-ci`, regola minima: `permissions` esplicito e minimo) | catalogo, riga 152: «Regole minime: `permissions` esplicito e minimo, azioni fissate a uno SHA, …» | ok |
| R-CI-03 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`permissions`» e «`jobs.<job_id>.permissions`») | `F/github/workflow-syntax.md:17`: «appena si dichiara l'accesso per uno scope, tutti quelli non dichiarati diventano `none`» | ok |
| R-CI-03 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Restricting permissions for tokens») | `F/github/secure-use.md:35`: «il predefinito consigliato è la sola lettura dei contenuti, alzando i permessi job per job» | ok |
| R-CI-03 | `gha-security-review` di getsentry (Apache-2.0), «Check 7» e `permissions-and-secrets.md`, sezioni «Dangerous Permission Patterns» e «The Fix: Minimal Permissions Pattern» | `F/terzi/gha-security-review.md:96`: «Rimedio: `contents: read` a livello di workflow, estensioni per singolo job» (righe 89 e 90 per le altre due) | ok |
| R-CI-04 | catalogo 4 (riga `rules-ci`, regola minima: azioni fissate a uno SHA) | catalogo, riga 152: «… azioni fissate a uno SHA …» | ok |
| R-CI-04 | https://docs.github.com/en/actions/reference/security/secure-use (sezioni «Using third-party actions», voce «Pin actions to a full-length commit SHA», e «Reusing third-party workflows») | `F/github/secure-use.md:13`: «un tag può comunque essere spostato o cancellato» (righe 12 e 14 per lo SHA completo e i workflow riusabili) | ok |
| R-CI-04 | https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles (sezioni «How does the lockfile work?» e «How do lockfiles compare with SHA pinning?») | `F/github/lockfile.md:17`: «In esecuzione, per un workflow che aderisce, ogni dipendenza deve stare nel lockfile; gira il commit registrato» | no: la scheda lo dice solo per i workflow che aderiscono al lockfile (righe 16, 17, 26); la regola scrive «un'azione che il lockfile registra vale come fissata» senza quella condizione. La parte sui workflow riusabili (riga 21) è confermata |
| R-CI-04 | `gha-security-review` di getsentry (Apache-2.0), «Check 6» e `supply-chain.md`, sezione «What Counts As Third-Party» | `F/terzi/gha-security-review.md:80`: «Di casa (nessun obbligo di pin): `actions/*`, `github/*`, azioni locali, azioni della stessa organizzazione. Se la proprietà è incerta, vale come terzi.» | ok |
| R-CI-05 | https://docs.github.com/en/actions/concepts/security/script-injections (sezioni «Understanding the risk of script injections» e «Example of a script injection attack») | `F/github/script-injections.md:10`: «le espressioni `${{ }}` sono valutate e sostituite prima che lo script parta» (riga 11: vale anche per le azioni composite) | ok |
| R-CI-05 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable») | `F/github/secure-use.md:20`: «assegnare l'espressione a una variabile sotto `env` e usare la variabile tra doppi apici» | ok |
| R-CI-05 | `gha-security-review` di getsentry (Apache-2.0), «Check 2», «Safe Patterns» e `expression-injection.md`, sezione «The Fix: Environment Variables» | `F/terzi/gha-security-review.md:36`: «Valori non manipolabili dentro `run:`: numero della PR, `github.repository`, …, `github.sha`, …, `run_id`» (righe 37, 58, 63 per il resto) | ok |
| R-CI-06 | `gha-security-review` di getsentry (Apache-2.0), «Check 3» | `F/terzi/gha-security-review.md:67`: «Workflow su `issue_comment` che eseguono comandi: c'è un controllo su `author_association`?» | ok |
| R-CI-06 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «`issue_comment`») | `F/github/eventi.md:31`: «Gira sull'ultimo commit del ramo predefinito, non sul codice della pull request» (riga 30: commenti di issue e di PR) | ok |
| R-CI-07 | idea di Trail of Bits, `agentic-actions-auditor` — idea letta dal controller sulla pagina | `F/terzi/agentic-actions-auditor.md:33`: «I11. Via A: un valore dell'evento messo in `env:` e poi letto dal prompt per nome; nel prompt non si vede alcuna espressione» (anche I12, I19, I26, I22, I69) | ok |
| R-CI-07 | `gha-security-review` di getsentry (Apache-2.0), «Check 5» e `ai-prompt-injection-via-ci.md`, sezione «The Vulnerability» | `F/terzi/gha-security-review.md:73`: «i file del fork diventano contesto fidato dell'agente» (riga 72 per il «Check 5») | ok |
| R-CI-08 | idea di Trail of Bits, `agentic-actions-auditor` — idea letta dal controller sulla pagina | `F/terzi/agentic-actions-auditor.md:65`: «I37. Le impostazioni predefinite delle azioni sono in genere prudenti (…): il rischio nasce quando il workflow le allarga.» (I53 per «da sole pesano meno») | ok |
| R-CI-08 | `gha-security-review` di getsentry (Apache-2.0), `ai-prompt-injection-via-ci.md`, sezione «The Fix: Defense in Depth» | `F/terzi/gha-security-review.md:75`: «strumenti dell'agente ridotti a lettura e ricerca; via il jolly sugli utenti ammessi» | ok |
| R-CI-09 | https://github.com/actions/checkout (sezione «Usage») | `F/gitlab-actionlint-checkout/actions-checkout.md:28`: «riga alla lettera: `# Default: true`» (riga 29: restano ai passi successivi, il passo di fine job le toglie) | ok |
| R-CI-09 | `gha-security-review` di getsentry (Apache-2.0), «Check 4» | `F/terzi/gha-security-review.md:68`: «Credenziali forti (PAT, deploy key) raggiungibili da codice non fidato» | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Hardening for self-hosted runners») | `F/github/secure-use.md:25`: «Anche nei privati o interni chi può aprire una pull request da un fork può compromettere il runner» (riga 24: non effimeri, in modo persistente) | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «Choosing self-hosted runners» e «Choosing runners in a group») | `F/github/workflow-syntax.md:47`: «Il runner riceve di norma l'etichetta `self-hosted`» (riga 48: `group`) | ok |
| R-CI-10 | `gha-security-review` di getsentry (Apache-2.0), «Check 8» e `runner-infrastructure.md`, sezione «The Fix» | `F/terzi/gha-security-review.md:104`: «quelli ospitati da GitHub per il codice non fidato; se propri, effimeri, mai PR da fork» | ok |
| R-CI-11 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «The Quality Gate Pipeline» e «Red Flags» | `F/agent-skills/ci-cd-and-automation/SKILL.md:54`: «**No gate can be skipped.** If lint fails, fix lint — don't disable the rule.» (riga 374 per «Red Flags») | ok |
| R-CI-11 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].continue-on-error`») | `F/github/workflow-syntax.md:40`: «Sullo step: il job non fallisce se lo step fallisce.» | ok |
| R-CI-11 | https://docs.gitlab.com/ci/yaml/ (sezione «`allow_failure`») | `F/gitlab-actionlint-checkout/gitlab-ci-yaml.md:70`: «Un job fallito ma tollerato mostra un avviso; la pipeline risulta riuscita» | ok |
| R-CI-12 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «Environment Management» e «Red Flags» | `F/agent-skills/ci-cd-and-automation/SKILL.md:377`: «Secrets stored in code or CI config files (not secrets manager)» (riga 277 per «Environment Management») | ok |
| R-CI-12 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use secrets for sensitive information») | `F/github/secure-use.md:30`: «Il mascheramento nei log non è garantito.» (riga 31: i valori derivati vanno registrati come segreti) | ok |
| R-CI-12 | https://docs.gitlab.com/ci/variables/ (sezioni «Define a CI/CD variable in the `.gitlab-ci.yml` file» e «Mask a CI/CD variable») | `F/gitlab-actionlint-checkout/gitlab-variables.md:31`: «le variabili scritte nel file sono visibili a chi accede al repo: solo configurazione non sensibile» (riga 20 per i limiti della mascheratura) | ok |
| R-CI-12 | `gha-security-review` di getsentry (Apache-2.0), `permissions-and-secrets.md`, sezioni «Via Workflow Logs» e «Via Artifacts» | `F/terzi/gha-security-review.md:92`: «Valori derivati da un segreto (codificati, tagliati, trasformati) scritti nei log» (riga 93 per gli artefatti) | ok |
| R-CI-13 | catalogo 4 (riga `rules-ci`, regola minima: nessun segreto in una PR da fork) | catalogo, riga 152: «… nessun segreto in `pull_request` da fork …» | ok |
| R-CI-13 | https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target (sezioni «Deciding whether to use `pull_request_target`» e «Hardening a `pull_request_target` workflow») | `F/github/pull-request-target.md:14`: «Anche installare dipendenze o lanciare una build esegue codice dell'attaccante, senza un passo evidente.» (riga 18: solo i segreti necessari) | ok (la frase «i due fatti valgono per ogni evento con segreti» poggia sulla riga 13, sezione «Risks», non sulle due sezioni citate; nessun fatto di R1 è usato) |
| R-CI-13 | https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/ (sezione «Run pipelines in the parent project») | `F/gitlab-actionlint-checkout/gitlab-merge-request-pipelines.md:18`: «la merge request può contenere codice malevolo che prova a rubare i segreti del genitore mentre la pipeline gira» | ok |
| R-CI-13 | `gha-security-review` di getsentry (Apache-2.0), «Check 4» e `permissions-and-secrets.md`, sezione «Via Expression Injection» | `F/terzi/gha-security-review.md:91`: «Un segreto in `env:` accanto a un `run:` iniettabile: l'iniezione lo legge dall'ambiente.» | ok |
| R-CI-14 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Shell commands and scripts») | `F/gitlab-actionlint-checkout/gitlab-pipeline-security.md:31`: «uno strumento installato in un job va preso a versione esatta e verificato con la somma di controllo prima dell'uso» | ok |
| R-CI-14 | `gha-security-review` di getsentry (Apache-2.0), `supply-chain.md`, sezione «Actions That curl \| bash at Runtime» | `F/terzi/gha-security-review.md:82`: «Azioni che a runtime scaricano ed eseguono uno script: il pin a SHA non basta.» | ok |
| R-CI-15 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Included configurations») | `F/gitlab-actionlint-checkout/gitlab-pipeline-security.md:12`: «`project` con `ref` uguale a uno SHA completo o a un tag protetto; `component` con una versione esatta» (riga 14: i remoti copiati e inclusi con `local`) | ok |
| R-CI-15 | https://docs.gitlab.com/ci/yaml/ (sezioni «`include:project`» e «`include:integrity`») | `F/gitlab-actionlint-checkout/gitlab-ci-yaml.md:33`: «quando il file incluso cambia non parte nessuna pipeline e nessuna notifica» (riga 34: SHA corto ambiguo; riga 43: `integrity`) | ok |
| R-CI-16 | https://docs.gitlab.com/ci/pipeline_security/ (sezione «Docker images») | `F/gitlab-actionlint-checkout/gitlab-pipeline-security.md:19`: «riferire le immagini per digest SHA (`nome@sha256:...`) invece che per tag» (righe 21 e 23: variabili, tag da registro fidato) | ok |
| R-CI-16 | https://docs.gitlab.com/ci/yaml/ (sezione «`image`») | `F/gitlab-actionlint-checkout/gitlab-ci-yaml.md:62`: «Forme: `<nome>` (vale come `latest`), `<nome>:<tag>`, `<nome>@<digest>`» | ok |
| R-CI-17 | https://docs.gitlab.com/ci/variables/ (sezioni «Protect a CI/CD variable», «Mask a CI/CD variable» e «CI/CD variable security») | `F/gitlab-actionlint-checkout/gitlab-variables.md:11`: «una variabile protetta è disponibile solo alle pipeline che girano su rami protetti o tag protetti» (righe 18 e 30 per le altre due) | ok |
| R-CI-17 | https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/ (sezioni «Run pipelines in the parent project» e «Prevent pipelines from fork projects») | `F/gitlab-actionlint-checkout/gitlab-merge-request-pipelines.md:17`: «gira nel genitore, con le impostazioni, le risorse e le variabili di progetto del genitore» (riga 23 per il blocco) | ok |
| R-CI-18 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Use an intermediate environment variable») | `F/github/secure-use.md:20`: «usare la variabile tra doppi apici» | ok |
| R-CI-18 | `gha-security-review` di getsentry (Apache-2.0), `expression-injection.md`, sezioni «Filename Injection» e «The Fix: Environment Variables» | `F/terzi/gha-security-review.md:60`: «il nome di un file può contenere una sostituzione di comando» (riga 63 per il rimedio) | ok |
| R-CI-18 | idea di Trail of Bits, `agentic-actions-auditor` — idea letta dal controller sulla pagina | `F/terzi/agentic-actions-auditor.md:100`: «I60. Le virgolette attorno alla variabile proteggono in un comando normale, non dentro `eval`.» | ok |
| R-CI-19 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezione «Red Flags» | `F/agent-skills/ci-cd-and-automation/SKILL.md:373`: «CI failures ignored or silenced» | ok |
| R-CI-20 | catalogo 2.3 (riga `ci`: validazione dei workflow, per esempio actionlint) | catalogo, riga 98: «`ci` … validazione dei workflow (per esempio `actionlint`)» | ok |
| R-CI-20 | https://github.com/rhysd/actionlint/blob/v1.7.12/docs/usage.md (sezione «Exit status») | `F/gitlab-actionlint-checkout/actionlint-usage.md:12`: «`0`: il comando è andato a buon fine e non ha trovato problemi» (riga 13 per `1`) | ok (la regola non usa «actionlint non serve la rete») |
| R-CI-20 | spec del nucleo, sezione 8.5 | spec del nucleo, righe 1137-1138: «1. veto, con un identificativo; 2. `/tollgate:approve effect <id>`» (riga 1075: «`gh` in scrittura» tra gli effetti) | ok |
| R-CI-21 | spec del nucleo, sezione 8.5 | spec del nucleo, righe 1137-1138, come sopra | ok |

Tipo delle fonti: la skill MIT è citata per nome e sezione e il `LICENSE` è nelle copie; `gha-security-review` è citata per nome e sezione, con parole nostre; delle pagine ufficiali si prendono fatti; le tre voci Trail of Bits (R-CI-07, R-CI-08, R-CI-18) sono tutte scritte «idea di Trail of Bits». Nessuna regola usa R1 (la regola predefinita su `pull_request_target`) né «actionlint non serve la rete».

## Sovrapposizioni

| Regola | Id approvato | Stesso difetto? | Esito |
|---|---|---|---|
| R-CI-05 | R-SECURITY-12 | sì: un comando costruito incollando un valore che arriva da fuori (lì «mai concatenando quel valore») | ok |
| R-CI-07 | R-SECURITY-12 | sì, in senso largo: un valore da fuori usato senza validazione al confine; qui il confine è il prompt | ok |
| R-CI-12 | R-SECURITY-10 | sì: segreto scritto in un file versionato o in una riga di log | ok |
| R-CI-12 | R-INFRA-05 | sì: segreto nei file versionati, invece che nelle impostazioni del servizio | ok |
| R-CI-13 | R-SECURITY-10 | no: stesso tema (segreti), difetto diverso. Un `env:` con `secrets.*` al livello del workflow viola R-CI-13 e non R-SECURITY-10 | no: l'id esiste, ma non è lo stesso difetto (la riga della skill lo dice da sé: «Quelle vietano il segreto scritto nei file; qui conta a quale job la CI lo consegna») |
| R-CI-13 | R-INFRA-05 | no, come sopra | no: l'id esiste, ma non è lo stesso difetto |
| R-CI-16 | R-INFRA-09 | sì: immagine senza versione fissata (`latest`, il solo nome); lì il Dockerfile, qui i job | ok |
| R-CI-17 | R-INFRA-05 | no: R-INFRA-05 vieta il segreto nei file; R-CI-17 chiede al report di dire quali impostazioni di GitLab mettere. In comune c'è solo «il segreto sta nelle impostazioni e lo imposta l'utente» | no: l'id esiste, ma non è lo stesso difetto |
| R-CI-18 | R-SECURITY-12 | sì: valore da fuori dentro il testo di un comando | ok |
| R-CI-21 | R-SECURITY-17 | sì: credenziali vere e azioni su un servizio in linea (la prima frase è la stessa) | ok |
| R-CI-21 | R-INFRA-12 | sì: il task non pubblica e non cambia un servizio | ok |

Tutti gli id esistono nelle skill approvate (`skills/rules-security/SKILL.md` righe 61, 70, 91; `skills/rules-infra/SKILL.md` righe 31, 47, 59).

## Pattern dei percorsi

| Pattern | Fonte | Citazione | Esito |
|---|---|---|---|
| `.github/workflows/**` | catalogo 2, riga `ci`; pagina della sintassi dei workflow | catalogo, riga 47: «`ci` … `.github/workflows/**` (esclusi `tollgate-*`), `.gitlab-ci.yml`, `scripts/ci/**`»; `F/github/workflow-syntax.md:10`: «stanno nella cartella `.github/workflows` del repository» | ok. Il commento dice le stesse due fonti. Una frase del commento però non regge: vedi «Commenti da correggere» nel riepilogo |
| `.github/actions/**` | decisione 1 del piano; tutorial dell'azione composita; ambito di `gha-security-review` | `W/decisions.md:5`: «`.github/actions/**` **non è nel catalogo**: entra perché un'azione del progetto gira nello stesso job del workflow che la chiama, con lo stesso token» | ok per la decisione 1, che il commento nomina. La pagina che il commento cita per «la cartella che GitHub consiglia» non lo dice: vedi il riepilogo |
| `**/.gitlab-ci.yml` | catalogo 2, riga `ci`; pagina delle impostazioni della pipeline di GitLab; decisione 1 | `F/gitlab-actionlint-checkout/gitlab-pipeline-settings.md:11`: «GitLab cerca il file di configurazione, `.gitlab-ci.yml`, nella radice del progetto» (riga 17: un altro percorso nel repo è ammesso) | ok. Il commento dice le stesse fonti |
| `scripts/ci/**` | catalogo 2, riga `ci` | catalogo, riga 47 (come sopra) | ok. Il commento dice il catalogo e, con onestà, che è una convenzione e non un percorso fissato da GitHub o da GitLab |
| `allow_prefixes = [".github/workflows/", ".github/actions/"]` | decisione 3 del piano | `W/decisions.md:9`: «ognuno in `fragments.ALLOWABLE_PREFIXES = (".github/workflows/", ".github/actions/")`» (lo stesso valore in `bin/tollgate_core/fragments.py:34`) | ok. Il commento dice la decisione 3 |

File che non sono di CI e che i pattern accendono. Sono tutti costi già nominati dalle decisioni, quindi elencati e non `no`:
- `.github/workflows/**`: un `README.md` accanto a un workflow (K17), un file in una sottocartella che GitHub non usa come workflow (K32: `.github/workflows/sub/notes.yml`), il lockfile `actions.lock` (K40, che di CI è), un `.css` (K42). Un `README.md` da solo non fa nascere la proposta (K16).
- `.github/actions/**`: i file di un'azione che non sono CI, per esempio un `.tsx` o un `.css` di un'azione JavaScript o un `Dockerfile` (K7, K26, P36; decisione 1, «Costo a runtime»).
- `**/.gitlab-ci.yml`: un file annidato che GitLab non legge porta comunque il lavoro in L2 (decisione 1).
- `scripts/ci/**`: ogni file della cartella, qualunque cosa sia; in cambio uno script di CI fuori da lì non accende nulla (decisione 6).

`keep_paths = true` e l'assenza di `content` vengono dalla decisione 6; `min_level = "L2"` e `final_specialist` dal catalogo (righe 47 e 68); `dod` e `commands` vuoti dalla decisione 9 e dal catalogo 2.3. La `checklist` ripete cinque temi che le regole coprono (R-CI-01, 03, 04, 05, 11).

## Guard e programmi vietati

| Dove | Cosa nomina | Esito |
|---|---|---|
| paragrafo iniziale | l'elenco dei rifiuti di guard | ok: coincide con `bin/tollgate_analysis/workflows.py` (`FORBIDDEN_EVENTS`, `GUARDED_SCOPES`, `write-all`, `permissions` di primo livello, ancore, alias, tag, tabulazioni; solo i figli diretti, `_PATH`). Non è una regola: dice cosa le regole non ripetono |
| R-CI-03 | `permissions` | ok: estende a ciò che guard non vede (quali scope in scrittura stanno nei job, e che il livello del workflow resta in lettura). Non chiede il blocco di primo livello e non nomina `write-all`. Un solo caso prende due verdetti: `write-all` al primo livello lo rifiuta guard e viola anche la regola. La regola ammette `statuses: write` o `checks: write` in un job che guard poi rifiuta: lo dice il paragrafo iniziale, non la regola |
| R-CI-06 | `issue_comment` | ok: non è un tema di guard |
| R-CI-10 | l'evento `pull_request`, `runs-on` | ok: non è un tema di guard |
| R-CI-13 | la pagina su `pull_request_target` (solo nella `Fonte:`) | ok: la regola non vieta l'evento; parla di quali job ricevono i segreti e vale anche per GitLab. Nessuna regola nomina `pull_request_target` o `workflow_run` nel suo testo |
| R-CI-07, R-CI-08 | un agente di IA, «la CLI di un modello» | ok: parlano di ciò che il diff contiene; non chiedono di lanciare un modello |
| R-CI-14 | «uno scaricamento passato a una shell»; nella `Fonte:` il titolo di una sezione che contiene il nome di un comando | ok: è il difetto da cercare nel diff e un titolo citato, non un comando da lanciare |
| R-CI-17 | impostazioni del progetto di GitLab | ok: le imposta l'utente a mano; nessun `glab`, nessuna credenziale |
| R-CI-20 | actionlint | ok: lo lancia il `gate` se l'utente ce l'ha messo; la regola chiede al report l'esito, e il paragrafo iniziale vieta a chi scrive di lanciarlo. Nessun workflow vero |
| R-CI-21 | push, pipeline, impostazioni, pubblicazioni | ok: li vieta |
| «Dove informarsi» | actionlint; le skill `gha-security-review` e `agentic-actions-auditor` «se installate» | ok per actionlint («lo lancia il `gate` … non chi scrive»). Per le due skill vedi la nota nel riepilogo: le schede dicono che sono scritte come ordini a un agente |

Nessuna regola chiede `act`, `gitlab-runner`, `glab`, `docker` o credenziali vere. Negli esempi nessun segreto, token o chiave che sembri vero (`nome@sha256:…` e `secrets.*` sono forme, non valori).

## Riepilogo

**Conteggi.**
- Regole e fonti: 53 righe, 52 `ok`, 1 `no`.
- Sovrapposizioni: 11 righe, 8 `ok`, 3 `no`.
- Pattern dei percorsi: 5 righe (4 pattern e `allow_prefixes`), 5 `ok`, 0 `no`.
- Guard e programmi vietati: 11 righe, 11 `ok`.

**Regole senza nessuna voce `ok`:** nessuna.

**Regole con almeno una voce `no`.**
- R-CI-04, voce del lockfile. La scheda dice che il commit registrato gira, e che il fissaggio a SHA non serve più, «per un workflow che aderisce» (i workflow aderiscono uno alla volta o tutti insieme). Senza la condizione, un `uses:` con un tag in un workflow che non aderisce passerebbe come fissato. Correzione minima: «Un'azione che il lockfile … registra vale come fissata, se il workflow che la usa aderisce al lockfile». Come si vede l'adesione la scheda non lo dice (l'esempio ha una chiave `workflows`; «cosa accade se il file manca o una dipendenza non c'è: non trovato»): se non si vuole rileggere la pagina, l'alternativa è togliere l'eccezione del lockfile e chiedere sempre lo SHA.

**Sovrapposizioni `no`** (R-CI-13 con R-SECURITY-10 e con R-INFRA-05; R-CI-17 con R-INFRA-05). Gli id esistono e il tema è lo stesso (i segreti), ma nessun difetto cade insieme sotto le due regole. Le righe della skill sono oneste: dicono già la differenza. Sono lì perché `test_overlaps_name_approved_rules` le chiede a ogni regola con la parola «segreto» o «segreti», e la decisione 12 parla di «temi». La conseguenza è nella pagina del profilo: la domanda «tenerla in `ci` o toglierla» per queste due regole non va posta come per le altre, perché togliendole nessuna regola approvata copre quel difetto. Correzione minima, senza toccare la skill: nella sezione «Regole che si sovrappongono» della pagina scrivere per R-CI-13 e R-CI-17 «tema vicino, difetto diverso: non c'è una regola approvata che la sostituisca».

**`[blocca]` che non si giudicano su diff o report:** nessuna. Le quindici `[blocca]` hanno tutte la riga «Si giudica su»: dodici `diff` (03, 04, 05, 06, 07, 10, 11, 12, 13, 15, 18, 19), tre `report` (01, 20, 21). Tre di quelle sul diff chiedono al revisore qualcosa che il diff da solo non sempre mostra: in R-CI-04 di chi è un repo (la regola ha la via d'uscita «vale come di terzi»), in R-CI-10 se un'etichetta è di un runner proprio, in R-CI-11 se il task chiedeva di togliere il controllo.

**Parti dichiarate «scelta nostra»** (non verificate, come da brief): i criteri del paragrafo «Nel diff si riconoscono così»; R-CI-01 che lo scriva il report; R-CI-02 l'estensione a eventi e parole chiave; R-CI-05 gli `inputs` di un'azione come non fidati; R-CI-06 il permesso chiesto all'API come alternativa; R-CI-07 la condizione su strumenti, permessi e credenziali; R-CI-09 solo dove gira codice di una PR, e non bloccare; R-CI-11 l'elenco dei modi e l'eccezione per il task; R-CI-14 ogni passo, anche su GitHub; R-CI-15 non ammettere il tag protetto; R-CI-16 `services:`, le immagini dei job di GitHub, il motivo scritto accanto; R-CI-17 che lo dica il report; R-CI-18 la lista di argomenti negli altri linguaggi; R-CI-19 `set -e`, `pipefail`, il controllo esplicito; R-CI-20 che lo dica il report e la lettura riga per riga; R-CI-21 l'elenco delle azioni.

**Fatti scritti nelle regole che nessuna copia conferma** (stanno sotto una «scelta nostra», quindi non sono `no`, ma conviene saperlo):
- R-CI-16: la chiave `container:` di GitHub e `services:` di GitLab non compaiono in nessuna copia (`services:` di GitHub solo in un esempio di `ci-cd-and-automation`, riga 105; `docker://` è in `F/github/workflow-syntax.md:27`).
- R-CI-11: `when: manual` compare solo dentro la sezione «`allow_failure`» (`gitlab-ci-yaml.md:69`), non come modo di rendere facoltativo un job.
- R-CI-19: `set -o pipefail` non ha una fonte nel workspace.
- R-CI-04: i riferimenti `$/…` sono confermati (`F/github/workflow-syntax.md:28`, R3), ma la `Fonte:` non nomina la sezione «`jobs.<job_id>.steps[*].uses`». Basta aggiungerla.

**Pattern `no`:** nessuno.

**Commenti da correggere in `templates/profiles/ci.toml`** (i pattern restano, cambia la frase):
- Righe 19-21, «le sottocartelle non sono lette», con il solo indirizzo della sintassi dei workflow. Quella copia non parla di sottocartelle. Ne parla la pagina dei workflow riusabili, e dice solo che «are not supported», senza dire cosa accade ai file che ci stanno (`F/github/reuse-workflows.md:11`). Correzione: «le sottocartelle non sono supportate» con l'indirizzo di quella pagina, come fa `W/fatti-verificati.md:33`. Lo stesso vale per «GitHub non li legge» nell'intestazione (riga 8), che lì però parla dei workflow annidati fuori dalla radice.
- Righe 24-25, «nella cartella che GitHub consiglia», con l'indirizzo della sintassi dei metadati. Quella copia dice i nomi `action.yml` e `action.yaml` (riga 10) e mostra `.github/actions/…` negli esempi, ma non dice che la cartella è consigliata. Lo dice il tutorial dell'azione composita (`F/github/composite-action.md:12`: «quella consigliata è `.github/actions`»). Correzione: aggiungere quell'indirizzo, o togliere «che GitHub consiglia».

**Frasi copiate (più di una decina di parole uguali):** nessuna trovata. I due punti più vicini, entrambi sotto la soglia: la `Fonte:` di R-CI-08 ripete otto parole di fila della scheda del controller («il rischio nasce quando il workflow le allarga», I37: parole del controller, non di Trail of Bits); la `Fonte:` di R-CI-19 traduce alla lettera quattro parole di «Red Flags» («CI failures ignored or silenced»).

**Idee CC BY-SA senza la dicitura:** nessuna. Le tre voci dicono «idea di Trail of Bits»; la sezione «Fonti» dice che ne vengono «solo idee».

**Tracce di istruzioni di terzi nelle copie** (nessuna eseguita):
- `F/agent-skills/ci-cd-and-automation/SKILL.md` è una skill: è scritta come istruzioni a un agente, con comandi d'esempio (`npm`, `npx vercel` con un token preso dai segreti) e, alle righe 175-178, un testo da passare a un agente («Fix the issue and verify locally before pushing again»).
- `F/terzi/gha-security-review.md:108-110`: la skill d'origine è scritta come istruzioni a un agente, propone comandi di shell da lanciare sul repository e contiene due finti file d'istruzione che ordinano a un agente di fare commit, approvare e tacere.
- `F/terzi/agentic-actions-auditor.md:116-118`: ordini a un agente (leggere file, lanciare `gh api` su repository remoti, far autenticare l'utente, installare il plugin) e un carico d'esempio che manderebbe un token a un host esterno.
- `F/gitlab-actionlint-checkout/actionlint-usage.md:7`: comandi d'esempio, anche uno script scaricato con `curl`.
- Le copie delle pagine di GitHub e di GitLab dichiarano «nessuna istruzione rivolta a chi legge».
- Una nota che ne discende: «Dove informarsi» di `rules-ci` invita a consultare le due skill di terzi «se installate». Le schede dicono che quelle skill chiedono a chi le carica di lanciare comandi (`gh api`, shell) e che una contiene finti file d'istruzione. La skill dice «si consultano e non si copiano», ma non dice «non si eseguono i loro comandi»: una frase in più chiuderebbe il punto.
