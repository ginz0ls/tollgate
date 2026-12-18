# Regole del profilo ci di tollgate

Questa pagina è per te: dice quali sono le regole per i file che fanno girare i controlli automatici di un progetto (la CI: i workflow di GitHub Actions, le azioni scritte nel progetto, i file `.gitlab-ci.yml`, gli script sotto `scripts/ci/`), cosa cambia nei tuoi progetti e cosa hai deciso su ventiquattro punti dubbi. Le regole sono approvate e il profilo si può accendere.

Approvata dall'utente il 2026-12-16.

## Cosa sono

Sono ventuno regole in più rispetto a quelle di base. Quindici di queste bloccano il lavoro se non sono rispettate. Dicono, per esempio, di dare a ogni job solo i permessi che usa, di richiamare il codice di altri con un riferimento che non può cambiare, di non mettere mai il titolo di una PR dentro uno script, di non spegnere un test per far passare la CI e di non consegnare un segreto a codice che arriva da fuori.

Il motivo è uno solo: un file di CI decide quale codice parte, per conto di chi, con quali permessi e con quali segreti. Un errore lì non rompe una pagina: può dare le chiavi del repo a uno sconosciuto.

Qualche parola, la prima volta che serve:

- **CI**: i controlli automatici che partono da soli a ogni cambio del codice (test, build, pubblicazione). Su GitHub si chiama GitHub Actions; su GitLab, pipeline.
- **Workflow**: un file che descrive cosa fare e quando. Su GitHub sta in `.github/workflows/` e finisce in `.yml` o `.yaml`.
- **Job**: un pezzo di un workflow che gira su una macchina sua. Un workflow ha uno o più job, e ogni job ha i suoi passi.
- **Passo**: una riga di lavoro dentro un job: un comando (`run:`) o un'azione (`uses:`).
- **Azione**: un pezzo di lavoro già pronto che un job richiama con `uses:`. Può essere scritta da altri (su GitHub) o nel progetto, in una cartella sotto `.github/actions/`.
- **Evento**: ciò che fa partire un workflow: una PR, un commento, un orario, un avvio a mano.
- **PR**: una pull request, cioè la richiesta di unire un cambio al repo.
- **Fork**: la copia di un repo fatta da un'altra persona. Chi non può scrivere nel tuo repo propone i suoi cambi con una PR da un fork: il codice di quella PR è scritto da un estraneo.
- **Permessi del token**: a ogni job GitHub dà un token, un biglietto con cui il job può agire sul repo. Il blocco `permissions` dice cosa quel biglietto può fare: solo leggere, oppure anche scrivere (unire codice, pubblicare, commentare).
- **Segreto**: una chiave, un token o una password che il servizio conserva e consegna al job. Chi lo conosce può farsi passare per te.
- **SHA**: il codice di 40 caratteri che identifica un commit preciso. Un tag (per esempio `v4`) si può spostare su altro codice; uno SHA no.
- **Runner**: la macchina su cui gira un job. Quelli ospitati da GitHub nascono puliti a ogni job; uno `self-hosted` è una macchina tua, che resta accesa tra un job e l'altro.
- **Dato non fidato**: un testo che può scrivere chi non ha la scrittura sul repo: il titolo, il corpo e i commenti di una PR o di un'issue, il nome di un ramo, il messaggio di un commit, il codice stesso di una PR.
- **guard**: il controllo di tollgate sui workflow, che gira su GitHub quando apri una PR. Rifiuta da sé alcune forme pericolose, senza bisogno di regole (vedi «Cosa fa già guard»).
- **Gate**: l'insieme dei controlli di tollgate su una PR, su GitHub. Nel `tollgate.toml` la lista `gate` dice quali comandi del progetto lancia.
- **Deroga**: il tuo permesso scritto per una cosa che tollgate di norma ferma. Qui serve per cambiare la CI: la dai tu, una volta per cambio.
- **Profilo**: un gruppo di regole, di agenti e di file che tollgate usa per un tipo di lavoro (qui la CI; gli altri sono `ai`, `infra`, `backend`, `frontend`, `database`, `security`).
- **Agente**: un aiutante di tollgate con un compito solo. Uno scrive (l'implementatore), uno rivede (il revisore).
- **Specialista finale**: un revisore in più che guarda il lavoro intero alla fine, e solo per un tipo di rischio. Per la CI è lo stesso della sicurezza, `final-security`.
- **Livello L2**: i lavori grandi. Chiedono una specifica (spec) e un piano che tu approvi prima di scrivere. Un lavoro L1 è medio, L0 è piccolo.
- **Percorso esatto**: il nome completo di un solo file, scritto nel `tollgate.toml`. Vince su ogni cartella.
- **`tollgate.toml`**: il file di impostazioni di tollgate nella radice del progetto.
- **Lockfile delle azioni**: un file che GitHub offre per fissare ogni azione a un commit preciso, per i workflow che lo adottano. Sta in `.github/workflows/`.
- **Prompt**: il testo di istruzioni che si dà a un agente di IA.
- **Frammento**: il blocco di impostazioni di un profilo, quello che `init` ti propone di copiare nel `tollgate.toml`.
- **`dod`**: la lista dei controlli che devono essere verdi a fine lavoro.
- **Attivo**: un profilo è attivo in un lavoro quando il lavoro tocca un suo file, anche se quel file lo scrive l'agente di un altro profilo. Il lavoro prende il livello del profilo, le sue regole si possono citare in revisione e a fine lavoro parte il suo specialista.

Le regole valgono per chi scrive e per chi rivede. Chi rivede guarda due cose. Il «diff» è l'elenco delle righe cambiate. Il «report» è il resoconto che l'agente scrive alla fine. Per ogni regola chi rivede risponde sì o no. La colonna «Si giudica su» dice su quale delle due guarda.

## Quando si accende

Il profilo non si accende da solo. Si accende solo in un progetto dove il comando `/tollgate:init` lo propone e tu copi il blocco proposto nel `tollgate.toml` del progetto. `init` lo propone solo dopo che le regole sono approvate. Un progetto nuovo riceve la proposta con `/tollgate:init --propose`; uno che ha già tollgate con `/tollgate:init --update`.

`init` lo propone in quattro casi, e guarda solo dove sta il file, non cosa contiene.

1. Se c'è un file sotto `.github/workflows/`, alla radice del progetto.
2. Se c'è un file sotto `.github/actions/`, alla radice del progetto.
3. Se c'è un file che si chiama `.gitlab-ci.yml`, a qualunque profondità. Entra con il suo percorso esatto.
4. Se c'è un file sotto `scripts/ci/`, alla radice del progetto.

Cosa non lo accende, e perché:

- I file di tollgate stesso (i suoi workflow `tollgate-*.yml` e le sue azioni `tollgate-*`): non fanno mai nascere la proposta e non sono mai tuoi da cambiare.
- I workflow in una sottocartella del progetto, come `apps/web/.github/workflows/`: GitHub vuole i workflow in `.github/workflows/` alla radice.
- I documenti da soli: un `README.md` senza nessun workflow accanto non accende niente.
- Gli altri file di `.github/` (per esempio `dependabot.yml` o `CODEOWNERS`), una cartella `ci/` alla radice, i file di altri servizi di CI e uno script di CI che sta fuori da `scripts/ci/` (punto 5 di «Cosa hai deciso»).

## Le regole

| N. | In parole semplici | Blocca? | Si giudica su | Da dove viene |
|---|---|---|---|---|
| 1 (R-CI-01) | Se il lavoro cambia un workflow, un'azione o un file di GitLab, il report dice, per ogni job o azione toccati: chi può farli partire (chiunque apra una PR, un'issue o un commento, anche da un fork; solo chi può scrivere nel repo; un orario), quali permessi di scrittura e quali credenziali hanno in mano, e cosa ci guadagna chi li fa partire da fuori. Se da fuori non parte nulla, lo dice. | sì | il report | Una tua scelta del 20 novembre (progetto di C, sezione 11) e la skill `gha-security-review` (Apache-2.0). Che lo scriva il report è una scelta nostra. |
| 2 (R-CI-02) | La prima volta che il progetto usa un'azione o un workflow riusabile di altri, un evento o una parola chiave della CI, il report ha l'indirizzo della pagina ufficiale letta. Se la pagina non c'è, lo dice. | no | il report | Il progetto di B (sezione 3.4) e la pagina di GitHub sull'uso sicuro delle azioni. Estenderlo a eventi e parole chiave è una scelta nostra. |
| 3 (R-CI-03) | Vale su tutto il workflow aggiunto o cambiato, non solo sulle righe toccate: i permessi di scrittura del token stanno nel job che li usa, uno per volta, e non in cima al workflow, che resta in sola lettura o vuoto. Il permesso `id-token: write` compare solo nel job che si fa riconoscere da un servizio esterno. | sì | il diff | Il catalogo dei profili (sezione 4), due pagine di GitHub (la sintassi dei workflow e l'uso sicuro) e la skill `gha-security-review` (Apache-2.0). |
| 4 (R-CI-04) | Un'azione o un workflow riusabile di altri si richiama con lo SHA completo di 40 caratteri, non con un tag né con un ramo; la versione può stare in un commento accanto. Per le azioni di GitHub stessa (`actions/*`, `github/*`) e per quelle dello stesso proprietario del progetto basta un tag di versione. Se non è chiaro di chi è un repo, vale come di altri. I riferimenti a file dello stesso repo (`./…`) non sono questo caso. Lo SHA serve anche se il progetto usa il lockfile delle azioni. | sì | il diff | Il catalogo dei profili (sezione 4), due pagine di GitHub e la skill `gha-security-review` (Apache-2.0). Chiedere lo SHA anche con il lockfile è una scelta nostra (punto 12). |
| 5 (R-CI-05) | Dentro lo script di un passo (`run:`) non compare nessuna espressione `${{ }}` con un dato non fidato (il titolo di una PR, il corpo di un commento, il nome di un ramo) né, in un'azione, con un valore che l'azione riceve. Il valore passa da una variabile d'ambiente e lo script la usa tra virgolette doppie. Altrimenti chi scrive il titolo di una PR scrive un pezzo dello script. | sì | il diff | Due pagine di GitHub (l'iniezione negli script e l'uso sicuro) e la skill `gha-security-review` (Apache-2.0). Trattare come non fidati i valori che un'azione riceve è una scelta nostra. Ripete in parte una regola approvata: vedi «Regole che si sovrappongono». |
| 6 (R-CI-06) | Un job che parte da un commento, e che esegue un comando scelto dal commento o usa permessi di scrittura o credenziali, controlla chi ha scritto il commento prima di ogni passo che agisce: il suo ruolo nel repo, oppure il suo permesso chiesto a GitHub. | sì | il diff | La skill `gha-security-review` (Apache-2.0) e la pagina di GitHub sugli eventi. Il permesso chiesto a GitHub come alternativa è una scelta nostra. |
| 7 (R-CI-07) | Se un passo lancia un agente di IA che ha strumenti che agiscono, permessi di scrittura o credenziali, al suo prompt non arriva nessun dato non fidato, nemmeno i log o l'output del codice di una PR: né scritto nel prompt, né passato da una variabile d'ambiente, né da un file di prompt letto dal codice di una PR. La risposta dell'agente non diventa il comando di un passo successivo. | sì | il diff | Un'idea di Trail of Bits e la skill `gha-security-review` (Apache-2.0). La condizione su strumenti, permessi e credenziali è una scelta nostra. Ripete in parte una regola approvata. |
| 8 (R-CI-08) | Se il lavoro configura un agente di IA in un job, non ne allarga le protezioni di partenza: niente «tutti» tra chi può avviarlo, niente shell senza limiti tra i suoi strumenti, niente opzioni che spengono le conferme, niente conversazione completa nei log. Il token che riceve ha solo i permessi che gli servono. | no | il diff | Un'idea di Trail of Bits e la skill `gha-security-review` (Apache-2.0). |
| 9 (R-CI-09) | Se un job, dopo aver scaricato il codice con `actions/checkout`, esegue codice di una PR (i suoi test, la sua build, le dipendenze che installa) e nessun passo successivo ha bisogno delle credenziali di git, il checkout ha `persist-credentials: false`. Così quelle credenziali non restano a portata del codice della PR. | no | il diff | La pagina di `actions/checkout` e la skill `gha-security-review` (Apache-2.0). Chiederlo solo dove gira codice di una PR, e non bloccare, sono una scelta nostra. |
| 10 (R-CI-10) | Un job che può partire da una PR di un fork gira solo su runner ospitati da GitHub con un'etichetta standard (come `ubuntu-latest`): mai `self-hosted`. Un'altra etichetta (per esempio quella di un runner più grande di GitHub) o un gruppo di runner sono ammessi solo se un commento accanto dice che sono runner ospitati da GitHub. Se l'etichetta viene da un'espressione, contano i valori scritti nel file; se nel file non ci sono, vale come un'altra etichetta. | sì | il diff | Due pagine di GitHub, la skill `gha-security-review` (Apache-2.0) e la skill `ci-cd-and-automation` (MIT). Il commento accanto e il modo di giudicare un'espressione sono una scelta nostra (punto 13). |
| 11 (R-CI-11) | Un job o un passo di verifica (test, lint, tipi, build, audit, scansione) non si spegne e non diventa facoltativo: niente `continue-on-error: true`, niente `\|\| true`, niente condizione che non si avvera mai; in GitLab niente `allow_failure: true` e niente `when: manual` aggiunti. Non si toglie senza metterne un altro che faccia lo stesso controllo, salvo che il task lo chieda. | sì | il diff | La skill `ci-cd-and-automation` (MIT), la pagina di GitHub sulla sintassi e quella di GitLab. L'elenco dei modi e l'eccezione per il task sono una scelta nostra. |
| 12 (R-CI-12) | Nessun segreto scritto in chiaro in un file di CI: si legge dai segreti del servizio. Nessun comando stampa un segreto o un valore che ne deriva, e nessun file che lo contiene finisce in un artefatto (i file che un job salva a fine corsa). | sì | il diff | La skill `ci-cd-and-automation` (MIT), le pagine di GitHub e di GitLab sui segreti e la skill `gha-security-review` (Apache-2.0). Ripete regole approvate. |
| 13 (R-CI-13) | I segreti arrivano solo al job che li usa, non a tutto il workflow. Un job che scarica il codice di una PR con un evento diverso da `pull_request` (un commento, un avvio a mano con il numero della PR) non legge nessun segreto, tranne il token del job, e non ha permessi di scrittura: lì il codice può venire da un fork e i segreti ci sono. | sì | il diff | Il catalogo dei profili (sezione 4), due pagine di GitHub e la skill `gha-security-review` (Apache-2.0). L'avvio a mano e il divieto di ogni segreto sono una scelta nostra (punto 14). |
| 14 (R-CI-14) | Un passo che scarica ed esegue un programma o uno script lo prende a una versione esatta e ne controlla la somma di controllo (un'impronta del file) prima di eseguirlo. | no | il diff | La pagina di GitLab sulla sicurezza delle pipeline e la skill `gha-security-review` (Apache-2.0). Applicarlo a ogni passo, anche su GitHub, è una scelta nostra. |
| 15 (R-CI-15) | In un file di GitLab ciò che si include da fuori è fissato: da un altro progetto con uno SHA completo; da un indirizzo con l'impronta del file, oppure il file è copiato nel repo; un componente con una versione esatta. | sì | il diff | Due pagine di GitLab. Non ammettere il tag protetto, che dal diff non si vede, è una scelta nostra. |
| 16 (R-CI-16) | L'immagine in cui gira un job è fissata per digest (`nome@sha256:…`, l'impronta dell'immagine); dove non si può, ha un tag preciso con il motivo scritto accanto. Mai `latest`, mai il solo nome, mai una variabile nel riferimento. | no | il diff | Due pagine di GitLab. Estenderla ai servizi e ai job di GitHub, e il motivo scritto accanto, sono una scelta nostra. Ripete in parte una regola approvata. |
| 17 (R-CI-17) | Se un job di GitLab legge una variabile con un segreto, il report ti dice cosa impostare a mano nel progetto, perché dal repo non si vede: la variabile protetta e mascherata, e le pipeline delle richieste che arrivano dai fork non lanciate nel tuo progetto, o lanciate solo dopo aver riletto le modifiche. | no | il report | Due pagine di GitLab. Che lo dica il report è una scelta nostra: sono impostazioni del progetto, non file. |
| 18 (R-CI-18) | In uno script di CI un valore che arriva dall'ambiente o dagli argomenti (il nome di un ramo, un titolo, il nome di un file) è trattato come non fidato: in shell si usa tra virgolette doppie, mai dentro `eval` e mai come testo di un comando; in un altro linguaggio il comando parte con una lista di argomenti. | sì | il diff | La pagina di GitHub sull'uso sicuro, la skill `gha-security-review` (Apache-2.0) e un'idea di Trail of Bits. La lista di argomenti negli altri linguaggi è una scelta nostra. Ripete in parte una regola approvata. |
| 19 (R-CI-19) | Uno script di shell della CI si ferma al primo comando che fallisce, con un codice d'errore: accende `set -e` (in bash anche `set -o pipefail`) oppure controlla l'esito di ogni comando di verifica. Niente `set +e` e niente `\|\| true` su un comando di verifica. | sì | il diff | La skill `ci-cd-and-automation` (MIT). I comandi nominati sono una scelta nostra. |
| 20 (R-CI-20) | Il report dice come ha controllato i file di CI cambiati: con actionlint, se l'hai messo nella lista `gate` del profilo (e allora ne riporta l'esito), altrimenti leggendo il workflow riga per riga. E dice che non ha fatto partire workflow veri né pipeline vere. | sì | il report | Il catalogo dei profili (sezione 2.3), la pagina di actionlint e la spec del nucleo (sezione 8.5). Che lo dica il report è una scelta nostra. |
| 21 (R-CI-21) | Il lavoro non usa credenziali vere e non agisce su un servizio in linea: nessun push fatto per provare un workflow, nessuna pipeline avviata, nessuna impostazione del repo cambiata, nessuna pubblicazione. | sì | il report | La spec del nucleo (sezione 8.5), come nelle altre aree. |

La colonna «Blocca?» dice quali regole sono le più serie. Se una di queste non è rispettata, chi rivede ferma il task. Le altre sei (2, 8, 9, 14, 16 e 17) sono segnalate ma non lo fermano. Un difetto viene segnalato una sola volta.

Le fonti sono state controllate una per una da un agente che può solo leggere. Il rapporto completo, con le citazioni, è in `docs/profili/verifiche/ci-fonti.md`. Quattro tipi di fonte. La skill `ci-cd-and-automation` (licenza MIT) e la skill `gha-security-review` (licenza Apache-2.0), da cui abbiamo preso i temi scrivendo le regole con parole nostre. Le pagine ufficiali di GitHub, di GitLab, di `actions/checkout` e di actionlint, da cui abbiamo preso i fatti. Un plugin con una licenza più stretta, da cui abbiamo preso solo l'idea, mai una frase: nelle regole compare come «idea di Trail of Bits». E le tue scelte, scritte nei progetti di B e di C e nel catalogo dei profili.

Un limite da sapere: delle pagine ufficiali abbiamo un riassunto fatto il 15 dicembre, non il testo. Il rapporto cita le righe di quei riassunti. Prova che il riassunto dice quel fatto e nomina quella sezione, non la lettera della pagina.

## Cosa cambia nei tuoi progetti

**Il lavoro sale a L2.** Il profilo ha `min_level = "L2"`: un cambio alla CI decide cosa gira con il token e con i segreti del repo, e il catalogo lo voleva così. Un lavoro avviato in L1 che tocca un file del profilo sale a L2 al primo ricalcolo e torna a chiedere spec e piano approvati. Costo: anche un ritocco piccolo a un workflow, o a un file qualunque dentro i percorsi del profilo, porta tutto il lavoro in L2. Consiglio: un lavoro che tocca la CI avvialo direttamente in L2. Il profilo resta attivo anche quando il file va all'agente di un altro profilo, e il lavoro sale a L2 lo stesso.

**Il gate della PR lo controlla.** Ferma un lavoro dichiarato sotto L2 che tocca file del profilo, con l'esito `level_below_minimum`.

**Revisione finale.** Lo specialista finale lavora nei lavori L2: con il profilo attivo la revisione finale ha un revisore in più, `final-security`, lo stesso del profilo `security`. Guarda l'intero diff con questa lista di controllo: cosa ottiene dal cambio chi apre una PR, un'issue o un commento; permessi di scrittura solo nel job che li usa; azioni di altri fissate a uno SHA; nessun dato non fidato dentro `run:`; nessun passo di verifica spento o reso facoltativo. Parte con `/tollgate:finish`. Costo: un agente in più a ogni revisione finale di un lavoro che tocca la CI. Se in un progetto è acceso anche `security`, lo specialista è uno solo e guarda tutte e due le cose.

**Gli agenti.** Il profilo ha un implementatore, `implementer-ci`, e un revisore, `reviewer-ci`; lo specialista è `final-security`, che riceve una parte nuova per la CI. Sono arrivati nello stesso ramo di questa pagina, dopo la tua approvazione, e ora ci sono. Chi scrive usa opus e chi rivede usa Fable, come hai scelto il 22 novembre per tutti gli agenti. Nessuno dei tre fa partire un workflow vero, lancia actionlint o parla con un servizio con le tue credenziali.

**La deroga per la CI.** tollgate tratta ogni modifica a un workflow o a un'azione come una cosa che devi vedere tu. Ogni task che cambia un workflow o un'azione scritta nel progetto apre una segnalazione e chiede la deroga `ci`: la approvi con `/tollgate:approve waiver` seguito dal numero che tollgate ti mostra, e finché non lo fai la PR non si apre. Per i workflow era già così. Per le azioni è nuovo: lo hai scelto il 15 dicembre. Costo: un'approvazione in più a ogni task che tocca un workflow o un'azione, quindi a quasi ogni lavoro di questo profilo. L'elenco delle cartelle sta nell'impostazione `ci_globs` del `tollgate.toml`; se in un progetto l'hai già scritta tu, resta il tuo valore e le azioni le aggiungi a mano. I file `.gitlab-ci.yml` e gli script sotto `scripts/ci/` non chiedono la deroga (punto 9 di «Cosa hai deciso»).

**Un file riconosciuto anche da un altro profilo.** Uno script sotto `scripts/ci/` che `backend` o `ai` riconoscono dalle librerie che usa va ai loro agenti, ma `ci` resta attivo: il lavoro è L2 e a fine lavoro parte lo specialista. Nel frammento è la chiave `keep_paths`.

**Quando un file va agli agenti di un'altra area.** Ogni task ha un solo agente che scrive e uno solo che rivede, quelli dell'area che vince, e ognuno ha caricate solo le regole della sua area. Se uno script di CI va agli agenti di `backend` con `ci` attivo, chi rivede il task può citare una regola di CI ma non le ha davanti; a fine lavoro le controlla `final-security`, e solo quelle che si giudicano sul diff. Le cinque sul report (1, 2, 17, 20 e 21) per quel task non le ha davanti nessuno. Vale anche al contrario: un file di un'altra area che va agli agenti di `ci` non ha davanti le regole della sua area (punti 6, 7 e 8 di «Cosa hai deciso»).

### Cosa fa già guard

Su GitHub guard guarda i workflow del progetto cambiati in una PR e ne rifiuta alcuni da sé, senza regole e senza che un agente possa discuterlo. Vale solo per i file `.yml` e `.yaml` che stanno direttamente in `.github/workflows/`. Le ventuno regole non ripetono questi rifiuti: coprono il resto. Quindi guard non guarda le azioni, `.gitlab-ci.yml` né `scripts/ci/`, e dentro un workflow non guarda quali altri permessi ha ogni job, le azioni richiamate, gli script dei passi né i segreti: lì lavorano le regole e chi rivede.

guard rifiuta un workflow:

- senza il blocco `permissions` di primo livello, cioè in cima al file;
- con `write-all`, che dà al token tutti i permessi di scrittura;
- con `statuses` o `checks` in scrittura, i due permessi con cui un job potrebbe dichiarare verde un controllo;
- con l'evento `pull_request_target`, che fa girare il workflow con i segreti del repo anche per una PR di un fork;
- con l'evento `workflow_run`, che fa partire un workflow con i segreti dopo un altro;
- con ancore, alias, tag o tabulazioni nel rientro, e con le altre forme del formato YAML che guard non sa leggere con certezza: renderebbero il controllo aggirabile.

### `dod` e comandi restano vuoti

Il catalogo proponeva come controllo di fine lavoro la validazione dei workflow, per esempio con actionlint, un programma che controlla la sintassi dei workflow di GitHub. Non c'è su tutti i computer, e un comando scritto da `init` fallirebbe dove manca. Per questo il `dod` parte vuoto. Senza un'aggiunta tua nessun controllo automatico dei workflow gira: restano guard su GitHub e i revisori. Se hai actionlint installato, lo scrivi tu nel `tollgate.toml`, così:

```
[profiles.ci]
commands = { actionlint = "actionlint" }
dod = ["actionlint"]
```

Tre cose da sapere prima di farlo.

1. actionlint esce con 0 se non trova problemi e con 1 se ne trova. Non produce un report dei test: per tollgate un comando così, anche quando esce con 0, non conta verde. Conta verde solo se nel `tollgate.toml`, nella parte `[project]`, metti `allow_no_tests` a `true`, oppure se approvi con `/tollgate:approve` seguito da `unverified-tests`.
2. I comandi di `dod` li lancia tollgate stesso a fine lavoro, senza chiedere e senza nessun controllo sugli effetti. Un comando lì dentro non deve usare credenziali vere né parlare con un servizio in linea. actionlint è un analizzatore statico dei file dei workflow, e può lanciare altri programmi di controllo installati sul computer: prima di metterlo lì, guarda cosa lancia sul tuo.
3. Se vuoi il controllo anche durante ogni task, metti lo stesso nome nella lista `gate` del profilo. Attenzione: quella lista gira anche su GitHub, nel workflow `tollgate-run`, dove actionlint va prima installato con il comando `setup` del profilo. Se non vuoi occupartene, lascialo solo nel `dod`.

Gli agenti del profilo non lanciano actionlint di loro iniziativa: lo lancia tollgate, se ce l'hai messo. La regola 20 chiede al report di dire quale delle due strade ha seguito.

### I file di tollgate restano fuori

`init` non propone mai un file di tollgate in un profilo: né i suoi workflow, né le sue azioni. Il blocco che ti propone per `ci` finisce con due righe che li escludono, `!.github/workflows/tollgate-*.yml` e `!.github/actions/tollgate-*/**`. Se scrivi il blocco a mano, o lo ritocchi, tieni quelle due righe. Se mancano in un blocco scritto a mano, `/tollgate:init --update` ti propone di aggiungerle. Costo se le togli: i file di tollgate contano come file di `ci`, e i comandi che hai messo nella lista `gate` del profilo girerebbero anche sulla PR che aggiorna tollgate.

### I comandi che muovono la CI chiedono il permesso

Chi lavora sui file della CI è a un passo dal farla partire davvero. Per questo tollgate ferma, e ti chiede il permesso, i comandi di `gh` e di `glab` fatti per far partire o cambiare la CI con le tue credenziali. Per GitHub: `gh run rerun`, `gh run cancel`, `gh run delete`, `gh workflow enable`, `gh workflow disable`, `gh variable set`, `gh variable delete`, `gh cache delete`, oltre a `gh workflow run` che lo chiedeva già. Per GitLab: ogni comando di `glab`, il programma a riga di comando di GitLab, anche una semplice lettura. Il permesso lo dai con `/tollgate:approve effect` seguito dal numero che tollgate ti mostra. Costo: anche un comando innocuo di `glab` si ferma e aspetta te.

Questi sono i comandi della CI. tollgate ferma anche altri comandi di `gh` che scrivono su GitHub, come quelli di `gh secret`, di `gh release` e di `gh project`, `gh pr create`, `edit`, `review`, `close` e `merge`, `gh issue create`, `edit` e `close`, e le chiamate di `gh api` in cui riconosce una scrittura: un metodo diverso da GET, dei campi o un file di dati. Non è una rete senza buchi: un comando di `gh` fuori da questo elenco, o una chiamata di `gh api` scritta in una forma che tollgate non riconosce, passa senza chiedere. Ma non tutto ciò che fa partire la CI chiede il permesso: un commento su una PR o su un'issue (per esempio con `gh pr comment`) può avviare un workflow che parte dai commenti, e il push con cui il lavoro arriva su GitHub avvia i workflow che partono a ogni cambio. Lì non c'è un blocco. Per i workflow che partono da un commento valgono le regole 6 e 13, che chiedono di controllare chi commenta e di non consegnare segreti al codice di una PR. Per quelli che partono dal push valgono le altre regole su ciò che un workflow può fare: i permessi, le azioni richiamate, i segreti.

### Come arriva nei progetti

Questa parte porta tollgate alla versione 0.4.0, perché cambia il gate e il programma installato nei progetti. In ogni progetto che ha già tollgate lancia `/tollgate:init --update`: apre una PR con il gate nuovo. Ora che le regole sono approvate, la stessa PR porta anche la proposta del blocco `ci`, se il progetto ha file di CI.

## Regole che si sovrappongono

Otto regole di `ci` toccano temi di regole che hai già approvato per `security` e per `infra`. Il motivo: un file di CI va agli agenti di `ci`, che hanno caricate solo queste regole. Senza la ripetizione un workflow non avrebbe davanti nessuna regola sui segreti o sui dati che arrivano da fuori. Se in un lavoro sono attive due aree, il difetto si segnala una volta sola, con la regola dell'area del file.

Due regole, la 13 e la 17, sono un caso a parte: hanno lo stesso tema di una regola approvata (i segreti), ma guardano un errore che quella non vede. Toglierle lascerebbe scoperto quell'errore. Nella tabella sono le righe con «difetto diverso».

| Regola di ci | Regola approvata | Cosa cambia |
|---|---|---|
| R-CI-05 | R-SECURITY-12 | Quella di `security` chiede di controllare ogni valore che arriva da fuori e di non incollarlo in un comando. Questa vale dentro lo script di un passo, dove l'espressione viene sostituita nel testo prima che la shell parta. |
| R-CI-07 | R-SECURITY-12 | Stesso principio. Qui il valore finisce nel prompt di un agente di IA, dove nessun controllo lo può validare: non ci deve arrivare. |
| R-CI-12 | R-SECURITY-10 | Quella di `security` vieta i segreti nel codice, nei file versionati e nei log. Questa vale per i file di CI e aggiunge i log e gli artefatti dei job. |
| R-CI-12 | R-INFRA-05 | Quella di `infra` riguarda i file di configurazione dei servizi e di Docker. Questa riguarda i file di CI. |
| R-CI-13 | R-SECURITY-10 | Stesso tema, difetto diverso. Quella vieta il segreto scritto nei file; questa guarda a quale job la CI lo consegna. Nessuna regola approvata la sostituisce. |
| R-CI-13 | R-INFRA-05 | Stesso tema, difetto diverso, come nella riga sopra. |
| R-CI-16 | R-INFRA-09 | Quella di `infra` vale per l'immagine di partenza di un Dockerfile. Questa vale per le immagini in cui girano i job. |
| R-CI-17 | R-INFRA-05 | Stesso tema, difetto diverso. Quella vieta il segreto nei file; questa chiede al report di dirti quali impostazioni di GitLab mettere a mano. Nessuna regola approvata la sostituisce. |
| R-CI-18 | R-SECURITY-12 | Stessa richiesta: un valore da fuori non diventa il testo di un comando. Qui il valore arriva dall'ambiente di un job e non da una richiesta. |
| R-CI-21 | R-SECURITY-17 | Stessa richiesta: niente credenziali vere, niente servizi in linea. Qui il servizio è quello che ospita il repo e la sua CI. |
| R-CI-21 | R-INFRA-12 | Quella di `infra` dice che il task non pubblica e non cambia un servizio. Questa lo dice per le pubblicazioni e le impostazioni che passano dalla CI. |

## Cosa hai deciso

Su ventiquattro punti la fonte non diceva proprio quello che la regola chiede, o la scelta era tua, o la proposta aveva un costo che dovevi conoscere. Hai approvato la proposta in tutti e ventiquattro, il 16 dicembre: resta quella scritta sotto, e i numeri delle regole non cambiano più. I codici come K7 sono i casi provati uno per uno sul codice di `init`; P36 è il caso del punto 13 della pagina di `frontend`.

1. **La cartella `.github/actions/**` entra nel profilo.** Il catalogo dei profili che hai approvato dava a `ci` i workflow, `.gitlab-ci.yml` e `scripts/ci/`; le azioni scritte nel progetto non c'erano. Le abbiamo aggiunte perché un'azione gira nello stesso job del workflow che la chiama, con lo stesso token: senza, un'azione che riceve il titolo di una PR non avrebbe le regole dei workflow. Questo cambia una tua scelta. Nella pagina di `infra`, al punto 5 di «Cosa hai deciso», c'è scritto che `.github/workflows/` e `.github/actions/` non accendono nessun profilo: «Hai deciso di tenere così». Per i workflow il cambio era già nel catalogo e nel progetto di C; per le azioni la proposta era questa. Costo: tutto ciò che sta in quella cartella va agli agenti di `ci` e porta il lavoro in L2, anche un `Dockerfile` (K7), un file `.tsx` (K26) o un `.css` (P36, punto 8) di un'azione; lo stesso vale per un file che non è un workflow dentro `.github/workflows/` (K42, punto 3). La frase della pagina di `infra` resta scritta com'è finché quella pagina non viene rivista.
   Proposta: aggiungerla. Se preferisci la scelta di prima, togli `.github/actions/**` dal blocco prima di copiarlo: le azioni tornano senza profilo.
   Hai approvato la proposta.

2. **Un `.gitlab-ci.yml` è proposto anche se sta in una sottocartella.** GitLab legge il file alla radice del progetto, oppure un altro percorso scelto nelle impostazioni del progetto, che dal repo non si vedono. Per questo `init` propone ogni `.gitlab-ci.yml` che trova, con il suo percorso esatto: `services/api/.gitlab-ci.yml` (K9), oppure `infra/.gitlab-ci.yml`, dove vince sulla cartella di `infra` (K41). Costo: un file annidato che GitLab non legge porta comunque il lavoro in L2. Per GitHub è diverso: i workflow annidati restano fuori.
   Proposta: lasciare così. Il percorso lo vedi nella PR di `init` e lo togli se non è una pipeline vera.
   Hai approvato la proposta.

3. **Tutto ciò che sta in `.github/workflows/` va a `ci`.** La cartella porta con sé ogni file: un `README.md` accanto a un workflow (K17), un file in una sottocartella che GitHub non usa come workflow (K32), il lockfile delle azioni (K40), un `.css` (K42). Costo: un ritocco a uno di quei file è un lavoro L2 e chiede la deroga, come un cambio a un workflow.
   Proposta: lasciare così. È una cartella che GitHub riserva ai workflow, e un file lì dentro che non lo è resta un caso raro.
   Hai approvato la proposta.

4. **`pull_request_target` con il checkout del codice della PR resta a guard.** Il catalogo metteva tra le regole minime di `ci` anche questa: «nessun `pull_request_target` con checkout del codice della PR». Su GitHub guard rifiuta già ogni workflow con `pull_request_target`, con o senza checkout; un'azione non ha eventi, e GitLab non ha quell'evento. Per questo nessuna delle ventuno regole la ripete: sarebbero due verdetti sullo stesso errore. Costo: quella regola minima non compare tra le regole di `ci`, e su GitHub l'evento resta vietato anche dove una regola lo ammetterebbe con prudenza.
   Proposta: lasciarla a guard.
   Hai approvato la proposta.

5. **I file di CI che restano fuori.** Non accendono il profilo: una cartella `ci/` alla radice; `.circleci/`, `Jenkinsfile`, `azure-pipelines.yml` e `bitbucket-pipelines.yml`; i file che un `.gitlab-ci.yml` include da altre cartelle; gli altri file di `.github/`; un `action.yml` alla radice di un repo che è esso stesso un'azione; i workflow in una sottocartella del progetto; uno script di CI fuori da `scripts/ci/`, perché il profilo si riconosce dal percorso e non dal contenuto. Costo: quei file restano al profilo della loro cartella o all'agente generico, senza queste regole e senza L2.
   Proposta: lasciarli fuori per ora. Chi ne ha li aggiunge a mano a `[profiles.ci] paths` nel `tollgate.toml`, e si riprendono alla prossima revisione delle regole.
   Hai approvato la proposta.

6. **Cartelle e file di altre aree dentro `scripts/ci/`.** Dentro `scripts/ci/` vince il percorso più lungo o il percorso esatto di un altro profilo. Una cartella `routes/` va a `backend` (K12), una cartella `security/` e un file `middleware.ts` vanno a `security` (K15, K25), un `Dockerfile` va a `infra` (K28), una cartella `agents/` va ad `ai` (K30), una cartella `components/` va a `frontend` (K34); un file che `ai` o `backend` riconoscono dalle librerie va a loro (K13, K31). In questi casi `ci` resta attivo. Al contrario un file riconosciuto solo dall'estensione, come `scripts/ci/x.tsx`, resta a `ci` (K35). Costo: quegli script di CI li scrive e li rivede l'agente di un'altra area, senza queste regole caricate; le guarda a fine lavoro lo specialista, e solo quelle sul diff.
   Proposta: lasciare così.
   Hai approvato la proposta.

7. **Un file `.sql` sotto `scripts/ci/` resta a `ci`.** Per esempio `scripts/ci/seed.sql` (K14): la cartella vince sull'estensione, e `database` resta attivo. Costo: le regole di `database` per quel task non le ha caricate né chi scrive né chi rivede; le guarda a fine lavoro il suo specialista, `final-database`, e solo quelle sul diff.
   Proposta: lasciare così. Chi tiene lì delle migrazioni vere le sposta in una cartella di `database`.
   Hai approvato la proposta.

8. **Un file `.css` sotto `.github/actions/` passa da `frontend` a `ci`.** Nella pagina di `frontend`, al punto 13 di «Cosa hai deciso», c'è scritto che un task su un file `.css` di un'azione di GitHub va a `frontend`. Con il blocco di `ci` nel `tollgate.toml` quel file va a `ci` (P36), perché una cartella vince sull'estensione; `frontend` resta attivo. Costo: quel file segue le regole della CI e non quelle dell'interfaccia, il lavoro è L2, e la frase della pagina di `frontend` resta scritta com'è finché quella pagina non viene rivista.
   Proposta: lasciare così; segue dal punto 1.
   Hai approvato la proposta.

9. **La deroga non copre `scripts/ci/**` né `.gitlab-ci.yml`.** La deroga `ci` scatta per i workflow e per le azioni, cioè per le cartelle scritte in `ci_globs`. Non scatta per `.gitlab-ci.yml` e per `scripts/ci/**`: il gate di tollgate gira su GitHub, e `scripts/ci/` è un'abitudine di alcuni progetti, non un percorso fissato da un servizio. Costo: un cambio a quei file non ti chiede un permesso in più; ha comunque L2, le regole e lo specialista.
   Proposta: lasciare così. Chi li vuole sotto deroga li aggiunge a `ci_globs` nel `tollgate.toml`.
   Hai approvato la proposta.

10. **`reviewer-ci` non carica `rules-security`.** Il catalogo metteva le regole di `security` tra quelle del revisore di `ci`. Non le carica per tre motivi. Con il solo `ci` acceso quelle regole non sono tra le regole del lavoro, e un rilievo che le cita fermerebbe il task senza che si possa discuterlo. Due di quelle regole chiedono al report cose che chi scrive la CI non ha davanti. E i temi di sicurezza dei workflow stanno già in queste regole. Costo: chi rivede un task di CI non vede una regola di `security` che `ci` non ripete; la vede `final-security` a fine lavoro, se nel progetto è acceso anche `security`.
    Proposta: lasciare così.
    Hai approvato la proposta.

11. **`dod` vuoto.** Il catalogo proponeva la validazione dei workflow con actionlint come controllo di fine lavoro. Il profilo parte senza. Costo: nessun controllo automatico dei workflow finché non lo aggiungi tu (l'esempio sta in «Cosa cambia nei tuoi progetti»).
    Proposta: lasciarlo vuoto, come negli altri profili.
    Hai approvato la proposta.

12. **R-CI-04 chiede lo SHA anche dove c'è il lockfile delle azioni.** GitHub offre un file, il lockfile delle azioni, che fissa ogni azione a un commit per i workflow che lo adottano, e dice che per loro lo SHA scritto nel workflow non serve più. La prima bozza ammetteva questa eccezione. La verifica delle fonti l'ha fermata: vale solo per i workflow che adottano il lockfile, e le pagine lette non dicono come si vede quali lo adottano. Costo: in un progetto che usa il lockfile e scrive i tag, la regola ferma il task.
    Proposta: chiedere sempre lo SHA, che è giusto in ogni caso. Se usi il lockfile dimmelo: si rilegge la pagina di GitHub e si aggiunge l'eccezione con la sua condizione.
    Hai approvato la proposta.

13. **R-CI-10: le etichette dei runner.** La regola ammette senza domande solo le etichette standard dei runner di GitHub. Per ogni altra etichetta, anche quella di un runner più grande di GitHub, e per un gruppo di runner chiede un commento accanto che dica che sono runner ospitati da GitHub. Le fonti dicono di non usare runner propri per il codice di un fork; il commento è una scelta nostra, perché dal file non si vede di chi è un runner. Costo: un job corretto su un runner più grande, senza il commento, ferma il task; e il commento vale sulla parola di chi lo scrive.
    Proposta: tenerla così.
    Hai approvato la proposta.

14. **R-CI-13: l'avvio a mano e nessun segreto.** La regola vieta ogni segreto a un job che scarica il codice di una PR con un evento diverso da `pull_request`. Due cose vanno oltre le fonti. La prima: tra quegli eventi contiamo anche l'avvio a mano con il numero della PR, che le pagine lette non nominano e che può far partire solo chi può scrivere nel repo. La seconda: le pagine chiedono di dare «solo i segreti necessari», la regola non ne ammette nessuno. Costo: un job che lanci tu a mano per provare una PR con un segreto, o un comando da commento che controlla chi scrive e poi usa un segreto sul codice della PR, fermano il task. C'è anche un costo dall'altra parte, per quello che la regola non guarda. Un job che parte con l'evento `pull_request` resta fuori, perché per impostazione predefinita GitHub a una PR di un fork non dà né i segreti né un token in scrittura. In un repository privato però ci sono opzioni che glieli mandano: se le accendi, quel job non è coperto da nessuna regola, e dal diff quelle opzioni non si vedono. E la regola vale solo per GitHub: per una richiesta che arriva da un fork su GitLab resta solo la regola 17, che non blocca.
    Proposta: tenerla così, e in un repository privato lasciare spente le opzioni che mandano segreti o token in scrittura ai fork. Se la vuoi più larga, la prima cosa da togliere è l'avvio a mano; se la vuoi estesa a `pull_request` e a GitLab, dimmelo.
    Hai approvato la proposta.

15. **R-CI-05 ripete in parte R-SECURITY-12.** Tutte e due vietano di incollare in un comando un valore che arriva da fuori. Costo: in un lavoro con `ci` e `security` attivi ci sono due regole sullo stesso errore; viene segnalato una volta sola.
    Proposta: tenerla. Con il solo `ci` acceso nessuno ha caricate le regole di `security`, e questa è la regola che ferma l'errore più comune dei workflow.
    Hai approvato la proposta.

16. **R-CI-07 ripete in parte R-SECURITY-12.** Stesso principio, applicato al prompt di un agente di IA. Costo: come il punto 15.
    Proposta: tenerla.
    Hai approvato la proposta.

17. **R-CI-12 ripete R-SECURITY-10 e R-INFRA-05.** Sono le regole sui segreti scritti nei file. Costo: come il punto 15.
    Proposta: tenerla; senza, un workflow non avrebbe nessuna regola sui segreti in chiaro.
    Hai approvato la proposta.

18. **R-CI-13 ha lo stesso tema di R-SECURITY-10 e di R-INFRA-05, non lo stesso errore.** Quelle vietano il segreto scritto nei file. Questa guarda a quale job la CI consegna un segreto conservato bene: un errore che quelle due non vedono. Qui la domanda non è «tenerla o toglierla»: toglierla lascerebbe l'errore scoperto. La domanda è solo se lasciarla nella tabella delle sovrapposizioni. Costo: due righe di tabella che possono far pensare a un doppione che non c'è.
    Proposta: tenerla nella tabella, con la dicitura «difetto diverso».
    Hai approvato la proposta.

19. **R-CI-16 ripete in parte R-INFRA-09.** Tutte e due chiedono immagini con la versione fissata: quella per i Dockerfile, questa per i job. Costo: come il punto 15.
    Proposta: tenerla.
    Hai approvato la proposta.

20. **R-CI-17 ha lo stesso tema di R-INFRA-05, non lo stesso errore.** Quella vieta il segreto nei file. Questa chiede al report di dirti quali impostazioni di GitLab mettere a mano. Come al punto 18, toglierla lascerebbe scoperta quella richiesta. Costo: una riga di tabella che può far pensare a un doppione.
    Proposta: tenerla nella tabella, con la dicitura «difetto diverso».
    Hai approvato la proposta.

21. **R-CI-18 ripete in parte R-SECURITY-12.** Stessa richiesta, per gli script sotto `scripts/ci/`. Costo: come il punto 15.
    Proposta: tenerla.
    Hai approvato la proposta.

22. **R-CI-21 ripete R-SECURITY-17 e R-INFRA-12.** Tutte vietano di agire su un servizio vero. Costo: come il punto 15.
    Proposta: tenerla, come in ogni area.
    Hai approvato la proposta.

23. **Quante bloccano.** Sono ventuno regole, di cui quindici bloccano. Le sei che non bloccano sono la 2 (ha l'appoggio più debole nelle fonti), la 8 (da sola pesa meno di una via d'ingresso), la 9 (se bloccasse fermerebbe quasi ogni workflow di test, e la pagina di `actions/checkout` la dà come possibilità, non come raccomandazione), la 16 (un consiglio di prudenza, che la pagina di GitLab dà come buona pratica), la 14 (uno scaricamento senza controllo è un rischio, ma spesso non c'è un'impronta da confrontare) e la 17 (riguarda impostazioni che dal repo non si vedono). Costo: più regole bloccano, più task si fermano per una correzione.
    Proposta: tenere questa divisione. Puoi spostare ogni regola dicendomi il numero.
    Hai approvato la proposta.

24. **I temi «scelta nostra».** Quasi ogni regola ha una parte che va oltre le fonti, scritta da noi perché si possa rispettare e giudicare: R-CI-01 (lo scrive il report), R-CI-02 (estesa a eventi e parole chiave), R-CI-04 (lo SHA anche con il lockfile, punto 12), R-CI-05 (i valori che un'azione riceve contano come non fidati), R-CI-06 (il permesso chiesto a GitHub come alternativa), R-CI-07 (vale solo se l'agente ha strumenti, permessi o credenziali), R-CI-09 (solo dove gira codice di una PR, e non blocca), R-CI-10 (il commento accanto, punto 13), R-CI-11 (l'elenco dei modi di spegnere un controllo, tra cui `when: manual` di GitLab, e l'eccezione per il task), R-CI-13 (punto 14), R-CI-14 (ogni passo, anche su GitHub), R-CI-15 (il tag protetto non basta), R-CI-16 (estesa a `container:` e `services:` e alle immagini dei job di GitHub, con il motivo scritto accanto), R-CI-17 (lo dice il report), R-CI-18 (la lista di argomenti negli altri linguaggi), R-CI-19 (`set -e`, pipefail e il controllo esplicito), R-CI-20 (lo dice il report; la lettura riga per riga dove actionlint non c'è), R-CI-21 (l'elenco delle azioni vietate). Tre fatti scritti nelle regole non hanno una riga nelle pagine lette: le chiavi `container:` e `services:` della regola 16, `when: manual` della regola 11 e `set -o pipefail` della regola 19. Sono nostri anche i criteri con cui chi rivede riconosce nel diff un workflow, un'azione, uno script di CI e un dato non fidato. Costo: qualche riga in più nel report, qualche eccezione da ricordare e tre fatti sulla nostra parola.
    Proposta: tenerle tutte.
    Hai approvato la proposta.

## Regole tolte dalla verifica

Nessuna regola è uscita: ciascuna ha almeno una fonte che regge, e i numeri restano. Una sola voce di fonte non reggeva. La regola 4 faceva valere come fissata ogni azione scritta nel lockfile delle azioni, mentre la pagina di GitHub lo dice solo per i workflow che lo adottano. L'eccezione è uscita dalla regola, e la voce con lei (punto 12). Dopo la verifica sono cambiate altre due regole, senza cambiare numero. La 10 è stata precisata (le etichette dei runner). La 13 è stata ristretta: ora guarda solo GitHub, e solo i job che scaricano il codice di una PR con un evento diverso da `pull_request`. Prima valeva anche per una richiesta da un fork su GitLab e per l'evento `pull_request`; con il cambio è uscita dalle sue fonti la pagina di GitLab sulle richieste dai fork. Cosa resta scoperto è scritto al punto 14. Nessuno dei quattro percorsi del profilo è uscito.
