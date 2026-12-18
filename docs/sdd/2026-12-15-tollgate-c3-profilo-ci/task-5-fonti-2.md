# Task 5, Step 1: seconda passata della verifica delle fonti

Verificatore in sola lettura (Fable). `F/` sta per `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/fonti/ci/`.

**Metodo.** Letti: `git diff e48a0d4` di `skills/rules-ci/SKILL.md` e di `templates/profiles/ci.toml` (sola lettura, come indicato dal controller), per intero `docs/profili/verifiche/ci-fonti.md` e `docs/profili/ci.md`, di nuovo le righe delle copie citate, `bin/tollgate_analysis/workflows.py` (funzione `problems`), le righe di `bin/tollgate_gate/guard.py` che la chiamano, le righe K della decisione 5 citate dalla pagina, le due frasi delle pagine approvate di `infra` e `frontend` che la pagina cita, `_GH_WRITE` e `glab` in `bin/tollgate_analysis/bash.py`, `ci_globs` in `bin/tollgate_core/config.py`. Le copie non sono cambiate dalla prima passata (somme già controllate allora). Nessuna rete, nessun programma, nessun subagente, nessun altro file scritto. Vale l'avvertenza della prima passata: le copie delle pagine ufficiali sono riassunti, le citazioni provano la scheda.

## (a) Regole cambiate: ogni voce della `Fonte:`

| Regola | Fonte (pagina, sezione) | Citazione | Esito |
|---|---|---|---|
| R-CI-04 | catalogo 4 (riga `rules-ci`, regola minima: azioni fissate a uno SHA) | catalogo, riga 152: «azioni fissate a uno SHA» | ok |
| R-CI-04 | https://docs.github.com/en/actions/reference/security/secure-use (sezioni «Using third-party actions», voce «Pin actions to a full-length commit SHA», e «Reusing third-party workflows») | `F/github/secure-use.md:13`: «un tag può comunque essere spostato o cancellato» | ok |
| R-CI-04 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezione «`jobs.<job_id>.steps[*].uses`»: le forme di un riferimento, anche quelle locali `./…` e `$/…`) | `F/github/workflow-syntax.md:27`: «`$/path/to/action` (stesso repository, al commit in esecuzione); `./path/to/dir` (azione locale)» | ok |
| R-CI-04 | `gha-security-review` di getsentry (Apache-2.0), «Check 6» e `supply-chain.md`, sezione «What Counts As Third-Party» | `F/terzi/gha-security-review.md:80`: «Di casa (nessun obbligo di pin): `actions/*`, `github/*`, azioni locali, azioni della stessa organizzazione.» | ok |
| R-CI-07 | idea di Trail of Bits, `agentic-actions-auditor` — idea letta dal controller sulla pagina | `F/terzi/agentic-actions-auditor.md:38`: «I16. … l'agente legge dal disco file scritti dall'estraneo mentre ha i segreti.» (I26 per il file di prompt; I11, I19, I69 come nella prima passata) | ok (il testo nuovo «un file di prompt letto dal codice estratto di una PR» è retto da I16 e I26) |
| R-CI-07 | `gha-security-review` di getsentry (Apache-2.0), «Check 5» e `ai-prompt-injection-via-ci.md`, sezione «The Vulnerability» | `F/terzi/gha-security-review.md:73`: «i file del fork diventano contesto fidato dell'agente» | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/security/secure-use (sezione «Hardening for self-hosted runners») | `F/github/secure-use.md:25`: «Anche nei privati o interni chi può aprire una pull request da un fork può compromettere il runner» | ok |
| R-CI-10 | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax (sezioni «`jobs.<job_id>.runs-on`», «Choosing self-hosted runners» e «Choosing runners in a group») | `F/github/workflow-syntax.md:46`: «Forme: stringa, variabile, lista di stringhe o variabili, oppure mappa con `group` e/o `labels`.» (righe 47 e 48 per le altre due) | ok |
| R-CI-10 | `gha-security-review` di getsentry (Apache-2.0), «Check 8» e `runner-infrastructure.md`, sezione «The Fix» | `F/terzi/gha-security-review.md:104`: «quelli ospitati da GitHub per il codice non fidato; se propri, effimeri, mai PR da fork» | ok |
| R-CI-10 | `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «GitHub Actions Configuration» e «CI Optimization» | `F/agent-skills/ci-cd-and-automation/SKILL.md:326`: «GitHub-hosted larger runners or self-hosted for CPU-heavy builds» (riga 72: `runs-on: ubuntu-latest`) | ok (la fonte usa l'etichetta e nomina i runner più grandi; quali etichette siano «standard» nessuna copia lo dice, e la regola non lo attribuisce a una fonte) |
| R-CI-13 | catalogo 4 (riga `rules-ci`, regola minima: nessun segreto in una PR da fork) | catalogo, riga 152: «nessun segreto in `pull_request` da fork» | ok (ma vedi la riga sotto: la regola ora esclude proprio l'evento `pull_request`) |
| R-CI-13 | https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target (sezioni «Risks of `pull_request_target`», «Deciding whether to use `pull_request_target`» e «Hardening a `pull_request_target` workflow») | `F/github/pull-request-target.md:13`: «Lo stesso vale per gli altri eventi con segreti, come `issue_comment` e `workflow_run`» (righe 14 e 18 per le altre due) | ok |
| R-CI-13 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (sezione «Workflows in forked repositories»: con `pull_request` da un fork i segreti non arrivano e il token è in sola lettura, per questo la regola guarda gli altri eventi) | `F/github/eventi.md:10`: «Il token è in sola lettura e i segreti non arrivano al runner, tranne `GITHUB_TOKEN`.» | no: la sezione lo dice, ma altre due copie dicono che è solo il predefinito. `F/github/impostazioni-actions-repository.md:29`: nei repository privati ci sono «opzioni separate … per mandare token in scrittura, per mandare i segreti»; `F/github/workflow-syntax.md:19` nomina l'opzione «Send write tokens to workflows from pull requests». La voce lo scrive senza condizione, e su questo la regola smette di guardare `pull_request` |
| R-CI-13 | `gha-security-review` di getsentry (Apache-2.0), «Check 4» e `permissions-and-secrets.md`, sezione «Via Expression Injection» | `F/terzi/gha-security-review.md:91`: «Un segreto in `env:` accanto a un `run:` iniettabile: l'iniezione lo legge dall'ambiente.» | ok |

Controlli in più sulle tre regole: restano `[blocca]` giudicate sul diff; le sovrapposizioni di R-CI-07 e R-CI-13 non cambiano esito (R-CI-13: stesso tema, difetto diverso); nessuna ripete un rifiuto di guard (R-CI-13 nomina `pull_request`, che non è un tema di guard, e il blocco `permissions` del job, che guard non guarda); nessuna chiede un programma vietato; nessuna frase copiata; nessun segreto negli esempi. Le parti nuove dichiarate «scelta nostra» (R-CI-04 lo SHA anche con il lockfile; R-CI-10 il commento accanto e le espressioni; R-CI-13 l'avvio a mano e il divieto di ogni segreto) non si verificano. La frase di «Dove informarsi» sui comandi delle due skill di terzi chiude la nota della prima passata.

Due cose che R-CI-13 ha perso con il testo nuovo, da sapere:
- GitLab. Il testo di prima valeva anche per una merge request da fork; quello nuovo parla solo di `secrets.*` e di `permissions`, cioè di GitHub, e la voce sulla pagina delle merge request di GitLab è uscita dalla `Fonte:`. Per GitLab resta solo R-CI-17, che è sul report e non blocca.
- Il caso della riga `no`. In un repository privato con le due opzioni accese, un job su `pull_request` da fork riceve segreti e token in scrittura, e nessuna regola lo guarda più (quella di prima lo guardava). Dal diff quelle opzioni non si vedono.

## (b) Commenti nuovi di `templates/profiles/ci.toml`

| Commento | Fonte | Citazione | Esito |
|---|---|---|---|
| intestazione: «GitHub vuole i workflow in `.github/workflows` alla radice del repository» | pagina della sintassi dei workflow | `F/github/workflow-syntax.md:10`: «stanno nella cartella `.github/workflows` del repository» | ok |
| `.github/workflows/**`: estensioni, con l'indirizzo della sintassi dei workflow; «le sottocartelle di `workflows` non sono supportate», con l'indirizzo dei workflow riusabili | le due pagine nominate | `F/github/reuse-workflows.md:11`: «Le sottocartelle di `workflows` «are not supported»» (indirizzo uguale a quello della riga 3 della copia) | ok |
| `.github/actions/**`: `action.yml` o `action.yaml`, con l'indirizzo della sintassi dei metadati; «nella cartella che GitHub consiglia», con l'indirizzo del tutorial dell'azione composita | le due pagine nominate; decisione 1 | `F/github/composite-action.md:12`: «quella consigliata è `.github/actions`» (`F/github/metadata-syntax.md:10` per i due nomi del file) | ok |

I pattern e `allow_prefixes` non sono cambiati: restano i cinque `ok` della prima passata.

## (c) `docs/profili/verifiche/ci-fonti.md` contro la verifica

| Punto | Cosa dice | Esito |
|---|---|---|
| tabella «Regole e fonti», righe non cambiate | le stesse voci, citazioni ed esiti della prima passata | ok |
| righe nuove o cambiate (R-CI-04 sintassi dei workflow; R-CI-10 sintassi dei workflow e `ci-cd-and-automation`; R-CI-13 pagina di `pull_request_target`) | citazioni che ho ritrovato sulle copie | ok |
| riga di R-CI-13 sulla pagina degli eventi | esito `ok` | no: per la tabella (a) è `no` (vale solo come predefinito) |
| riga 19, «R-CI-13: il testo non cambia» | — | no: il testo è cambiato (la seconda frase è nuova: evento diverso da `pull_request`, nessun passo legge `secrets.*`, niente scope in scrittura; GitLab non c'è più) |
| elenco dei cambi (righe 15-19) e «Regole tolte dalla verifica» («Una voce è uscita») | nominano solo la voce del lockfile | no: è uscita anche la voce di R-CI-13 sulla pagina delle merge request di GitLab (alla prima passata era `ok`), ed è entrata quella sugli eventi. I conti tornano (55 righe: 54 voci di oggi e la riga storica), ma l'uscita non è detta |
| riga 21, quali righe aspettano la seconda passata | «R-CI-04 la seconda voce `ok`, R-CI-10 la prima e la terza, R-CI-13 la prima» | no: le righe cambiate sono R-CI-04 la quarta (sintassi dei workflow), R-CI-10 la seconda e la quarta, R-CI-13 la seconda e la terza. La frase va comunque riscritta: ora la seconda passata c'è |
| «Sovrapposizioni» | 8 `ok`, 3 `no`, con la conseguenza per la pagina | ok |
| «Pattern dei percorsi» e la nota sui due commenti corretti | 5 `ok`; le due pagine giuste | ok (K9 e K41 per `.gitlab-ci.yml` annidato esistono nella decisione 5) |
| «Guard e programmi vietati», riga di R-CI-13 | «vale anche per GitLab» | no: con il testo nuovo la regola parla solo di GitHub |
| «Guard e programmi vietati», le altre righe | come la prima passata, più la frase nuova di «Dove informarsi» | ok |
| «Parti dichiarate scelta nostra» | aggiornata con R-CI-04, R-CI-10, R-CI-13 | ok |
| fatti che nessuna copia conferma | tolta la voce su `$/…` (ora ha la sua `Fonte:`), aggiunta quella su `ubuntu-latest` | ok |
| frasi copiate, idee CC BY-SA, tracce di istruzioni | come la prima passata | ok |
| citazioni più lunghe di una riga | nessuna: ogni citazione è una riga della copia o meno (tre righe ne portano due brevi di due righe diverse: R-CI-10 `ci-cd-and-automation`, R-CI-20, R-CI-21) | ok |
| nomi utente, percorsi assoluti | nessuno | ok |

## (d) `docs/profili/ci.md`: fatti attribuiti a una fonte o a guard

| Dove | Fatto | Riscontro | Esito |
|---|---|---|---|
| «Cosa fa già guard», ambito | solo i `.yml` e `.yaml` direttamente in `.github/workflows/`, cambiati in una PR; non le azioni, GitLab, `scripts/ci/` | `bin/tollgate_analysis/workflows.py:11` (`_PATH`); `bin/tollgate_gate/guard.py:58` (salta i file tolti e quelli che non sono workflow) | ok |
| «Cosa fa già guard», i sei rifiuti | `permissions` di primo livello, `write-all`, `statuses`/`checks` in scrittura, `pull_request_target`, `workflow_run`, ancore, alias, tag, tabulazioni | `workflows.py`, funzione `problems` (righe 194-235) | ok. L'elenco è vero ma non completo: guard rifiuta anche un file con byte non UTF-8, la chiave di fusione `<<:`, la chiave complessa `?` e una collezione a flusso su più righe; e la tabulazione conta solo nel rientro. Sono della stessa famiglia dell'ultima voce |
| «Cosa fa già guard», le spiegazioni degli eventi | `pull_request_target` gira con i segreti anche per una PR di un fork; `workflow_run` parte con i segreti dopo un altro | `F/github/pull-request-target.md:11`; `F/github/eventi.md:24` | ok |
| «`dod` e comandi restano vuoti», punto 1 | actionlint esce con 0 o con 1 | `F/gitlab-actionlint-checkout/actionlint-usage.md:12-13` | ok |
| «`dod` e comandi restano vuoti», punto 2 | «actionlint legge solo i file» | `actionlint-usage.md:25`: «actionlint non usa la rete quando controlla» resta **non provato**; riga 30: lancia processi esterni (shellcheck, pyflakes) | no: è il fatto che la ruling ha tolto («actionlint non serve la rete» non si scrive). La copia regge solo «è un analizzatore statico dei file di workflow» (`actionlint-readme.md:11`) |
| tabella delle regole, colonna «Da dove viene» | le fonti di ogni regola, per tipo | coincide con le `Fonte:` di oggi, comprese R-CI-04, R-CI-10, R-CI-13 | ok |
| tabella delle regole, riga 3 | «Vale su tutto il workflow aggiunto o cambiato, non solo sulle righe toccate» | la skill non lo scrive: dice «Se il diff aggiunge o cambia un workflow di GitHub o un suo job» | ok come lettura, ma è la pagina a dirlo, non la regola |
| punto 4 | il catalogo aveva la regola minima su `pull_request_target`; guard rifiuta l'evento con o senza checkout | catalogo, riga 152; `workflows.py:7` | ok («GitLab non ha quell'evento» viene dalla decisione 17, non da una copia) |
| punto 12 | per i workflow che adottano il lockfile lo SHA nel workflow non serve più; le pagine lette non dicono come si vede chi lo adotta | `F/github/lockfile.md:26` e riga 16 | ok |
| punto 13 | le fonti dicono di non usare runner propri per il codice di un fork | `F/terzi/gha-security-review.md:104`; `F/github/secure-use.md:25` | ok |
| punto 14 | le pagine chiedono «solo i segreti necessari»; l'avvio a mano lo fa partire solo chi può scrivere | `F/github/pull-request-target.md:18`; `F/terzi/gha-security-review.md:41` | ok. Manca il costo della riga `no` di (a): nei repository privati con le opzioni accese `pull_request` da fork ha segreti, e la regola non lo guarda |
| punto 23 | la 9 e la 16 sono consigli che «una fonte dà come buona pratica» | per la 16 sì (`gitlab-pipeline-security.md:19`); per la 9 no: `actions-checkout.md:31`, «La pagina lo presenta come possibilità, non come raccomandazione esplicita» | no, per la sola regola 9 |
| «Regole tolte dalla verifica» | la 13 «precisata» nelle sezioni citate e nelle parti nostre, «senza cambiare tema» | il testo della 13 è cambiato e non copre più GitLab né l'evento `pull_request` | no: la pagina non dice che cosa la 13 ha smesso di guardare |
| glossario e «Quando si accende» | runner ospitati puliti a ogni job, `self-hosted` che resta; il tag si sposta; GitHub vuole i workflow alla radice | `F/github/secure-use.md:24`, riga 13; `F/github/workflow-syntax.md:10` | ok |
| punti 1 e 8 | le frasi citate dalle pagine di `infra` (punto 5) e di `frontend` (punto 13) | `docs/profili/infra.md:106`; `docs/profili/frontend.md:146` | ok |
| punti 2, 3, 6, 7 | i casi K citati | decisione 5: K9, K12-K15, K17, K25, K28, K30, K31, K32, K34, K35, K40, K41, K42 esistono e dicono quel profilo | ok |
| «I comandi che muovono la CI», «La deroga» | i comandi di `gh` e `glab`; `ci_globs` | `bin/tollgate_analysis/bash.py:1307-1309` e riga 1015; `bin/tollgate_core/config.py:62` | ok |
| «Regole che si sovrappongono» | la 13 e la 17 «difetto diverso», le altre come nella verifica | coincide con la tabella delle sovrapposizioni | ok |
| frasi copiate da una fonte | — | nessuna: le sole parole tra virgolette prese da una copia sono «solo i segreti necessari» (parole della scheda) | ok |
| nomi utente, percorsi assoluti, segreti | — | nessuno | ok |

## Riepilogo

- (a) 14 righe: 13 `ok`, 1 `no`.
- (b) 3 righe: 3 `ok`.
- (c) 15 righe: 10 `ok`, 5 `no`.
- (d) 20 righe: 17 `ok`, 3 `no`.

Correzioni minime.
- R-CI-13, voce sugli eventi: scrivere «per impostazione predefinita» nella `Fonte:`. Poi una di due: riportare nella regola anche `pull_request` da fork per i job che ricevono segreti o scrittura (il testo di prima lo copriva), oppure lasciare la regola e scrivere il costo nel punto 14 della pagina (repository privati con le opzioni che mandano segreti o token in scrittura ai fork: non coperto; GitLab: resta solo la regola 17, che non blocca).
- `ci-fonti.md`: esito `no` sulla riga degli eventi di R-CI-13; togliere «il testo non cambia»; dire che la voce di GitLab è uscita da R-CI-13; togliere «vale anche per GitLab» dalla tabella di guard; riscrivere la riga 21.
- `ci.md`: al posto di «actionlint legge solo i file», «actionlint è un analizzatore statico dei file dei workflow»; nel punto 23 togliere la regola 9 dalla frase sulla buona pratica (per la 9 il motivo scritto dalla skill è un altro: bloccherebbe quasi ogni workflow di test); in «Regole tolte dalla verifica» dire che la 13 ora guarda solo GitHub e solo gli eventi diversi da `pull_request`.
- Facoltativo: in «Cosa fa già guard» aggiungere che l'ultima voce comprende anche altre forme di YAML che guard non sa leggere.
