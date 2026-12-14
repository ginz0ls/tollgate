# Limiti della garanzia

tollgate ferma gli errori onesti di un agente e ricalcola da zero i fatti di una PR. Non è una barriera contro chi lavora apposta per aggirarlo. Qui sotto c'è l'elenco di quello che resta fuori dalla garanzia, voce per voce. `/tollgate:status` stampa il percorso di questo file.

Le voci seguono la specifica (sezione 1.2). Alcune sono limiti nati con il gate su GitHub e ridotti dagli interventi successivi: dove è successo, la voce lo dice.

## Credenziali, comandi digitati dall'utente ed effetti

### L'agente che usa le credenziali GitHub dell'utente

Lo limitano i guardrail e il token separato consigliato ([installazione](installazione.md)). In modalità `protected` l'agente non può soddisfare la protezione pubblicando lui `tollgate/verdict`: la sorgente è fissata su GitHub Actions e uno stato pubblicato con un altro token non conta.

### I comandi `!` digitati dall'utente

I comandi `!` scritti nel prompt di Claude Code non passano da nessun hook. Possono cambiare file e ramo senza i guardrail locali. Il gate su GitHub ricalcola comunque i fatti della PR.

### Gli effetti esterni

Hanno un solo livello di controllo: quando arriva la PR sono già avvenuti. L'atto `approve effect` serve proprio a decidere prima.

Il comando dietro un involucro che carica l'ambiente (`dotenv`, `dotenvx`, `cross-env`, `env-cmd`, `doppler run`, `infisical run`, `op run`) si controlla come se fosse scritto da solo, anche dietro `npx`; il terzo involucro annidato chiede sempre. Il prezzo: un valore con il nome di un servizio (`dotenv -e vercel -- echo x`) chiede senza motivo, e un percorso relativo senza `./` prima del `--` (`cross-env A=1 scripts/deploy`) non si guarda. Gli altri controlli sul comando (`git push`, `rm`) non vedono dietro l'involucro.

Le scritture dei gestori di segreti (`doppler secrets set`, `infisical secrets set`, `op item create` e simili) non sono nell'elenco degli effetti esterni e passano senza chiedere, anche se tollgate riconosce questi programmi come involucri. Se il tuo progetto li usa per cambiare segreti veri, dichiarali in `[external_effects] commands`.

Le opzioni con valore dei sottocomandi di Supabase (`db push -p x --local`) si saltano insieme al valore, così `-p --local` e `--schema --help` non nascondono `--local` né `--help`. Un sottocomando nuovo della CLI con un'opzione a valore che non è in tabella resta com'è oggi.

### Il codice scritto nel lavoro ed eseguito in locale

I test e `verify` eseguono il codice del lavoro sulla tua macchina, con l'ambiente ripulito. Se quel codice è ostile, gira.

## Qualità del giudizio e dichiarazioni dell'agente

### Asserzioni rese più deboli o compensate con asserzioni banali

Le cerca il revisore finale, ma nessuna regola meccanica le vede tutte.

### La qualità del giudizio dei revisori

I revisori sono modelli: possono sbagliare, in entrambi i versi.

### Il codice della PR che falsifica l'esito dei propri test

Resta visibile nel diff.

### Scope e deroghe sono dichiarati dall'agente

Il gate verifica che scope e deroghe siano coerenti con il piano e con il diff, non che siano legittimi. Gli atti locali non sono verificabili da GitHub.

### Le PR da rami che non sono `tg/*`

Ricevono dal gate solo i controlli sui test, con `attenzione` rosso. Lo stesso vale per una PR da fork, anche con un ramo `tg/*` o `tollgate-config/*`.

### Una serie di PR L0

Ogni PR piccola è valutata da sola come L0: tollgate non guarda la somma di una serie.

## Il gate su GitHub

### Il sabotaggio deliberato della CI

Per esempio workflow aggiunti per pubblicare stati falsi. Una modalità rinforzata con una GitHub App è prevista dopo la v1.

### In modalità `detect` il merge non è impedito, solo rilevato

Su un repo privato con GitHub Free non c'è protezione del ramo. L'agente con le tue credenziali potrebbe anche coprire la segnalazione; la cronologia degli stati del commit resta visibile. Vedi [modalità](modalita.md).

### Gli identificativi della base presi da un run della PR

Se manca la cache `tollgate-ids-<albero>` della base, `verdict` usa l'artefatto del job `base` di `tollgate-run`. Quel job esegue il codice della base ma nel workflow della PR, che la PR può cambiare, e la cache di quel job può essere avvelenata dal job `head`. Il commento del gate lo dice con la voce `base_ids_from_run` ("da leggere"). I job `workflow_run` hanno la cache in sola lettura, anche sui repo privati con GitHub Free, quindi `verdict` non scrive mai in cache.

### Il codice unito sul predefinito, eseguito da `tollgate-base`

Il job `ids` esegue la suite senza token di scrittura, ma il codice unito può falsificare `ids.json` e con esso lo stato `tollgate/base` in `detect`, e può scrivere voci di cache per alberi diversi dal proprio. Non ottiene mai un token che pubblica stati, e la sentinella non esegue codice del progetto.

### Gli artefatti di `tollgate-run` sono dati non fidati

`upload-artifact` segue i collegamenti simbolici: il codice della PR può farci finire il contenuto di file leggibili dal job. `tollgate-run` non ha segreti né token di scrittura e `verdict` legge gli artefatti come dati. Se `download-artifact` trova un artefatto con un digest diverso lo estrae lo stesso e lo step fallisce; il fallimento è assorbito (`continue-on-error`) e `verdict` legge il contenuto come dato non fidato, come prima.

### Le azioni dei workflow sono fissate per SHA, e uno SHA vecchio non riceve correzioni

Nella revisione 25 della specifica le azioni erano fissate a `@v4`. Dalla versione 0.2.0 sono fissate per SHA, con i valori in `gate/workflows/PINS` ([aggiornarle](emergenze-e-aggiornamenti.md)). Uno SHA non cambia da solo: le correzioni di un'azione arrivano quando aggiorni `PINS` e il tuo progetto con `init --update`.

### I workflow del progetto già presenti

`guard` guarda solo i workflow aggiunti o modificati dalla PR. Quelli già nel repo che violano le sue regole (per esempio `statuses: write` su `pull_request`) non li ferma: `init` li elenca nel `README.md` della proposta e `verdict` li riporta come voce informativa `existing_workflow_rules`.

### File di approvazione e documenti bloccati nei guardrail locali

I file di approvazione si possono falsificare con comandi git e le regole su Bash non conoscono i documenti bloccati. Il gate li ricontrolla dall'albero della testa.

### Un comando della base senza report non ha identificativi da confrontare

Nella revisione 25 un comando richiesto che mancava da `ids.json` non dava nessuna voce. Dalla 0.2.0 la voce "da leggere" `base_ids_missing_command` lo segnala quando il comando ha un report e manca dagli identificativi della base o vi ha uno stato che non è `green`, anche con una cache scritta con una configurazione precedente. Senza report non ci sono identificativi da confrontare e il confronto resta vuoto.

### Il verdetto precedente vale ancora fino al `pending` di `guard`

Nella revisione 25 dopo `edited` o `reopened` il vecchio `tollgate/verdict` valeva fino al nuovo. Dalla 0.2.0 `guard` pubblica `tollgate/verdict` in attesa ("rivalutazione in corso") su `opened`, `edited` e `reopened` verso il ramo predefinito, e `verdict` lo sostituisce. Restano i pochi secondi tra la modifica e quel `pending`, in cui vale ancora il verdetto precedente. Se `verdict` arriva prima di `guard`, la PR resta in attesa e basta rilanciare i controlli.

### `[skip ci]` nel commit di testa dell'ultimo push sul predefinito

Salta `tollgate-sentinel` per quel push. Dalla 0.2.0 ogni push controllato lascia uno stato `tollgate/sentinel` sul commit, e la sentinella risale dai commit non ancora controllati fino all'ultimo con quello stato, scritto da `github-actions[bot]`: un push saltato si controlla al successivo. Resta che l'ultimo push, se salta la sentinella, non è controllato finché non ne arriva un altro. Il segnale è uno stato del commit, che un workflow del progetto con `statuses: write` potrebbe falsificare: rientra nel sabotaggio della CI.

### `tollgate gate … --publish` vale solo dentro GitHub Actions

`--publish` si rifiuta fuori da Actions e il guardrail locale lo nega in un repo attivo. È difesa in profondità: in `protected` uno stato pubblicato con il token dell'utente non conta comunque.

### Un aggiornamento del CLI sul predefinito durante un run non dà errore

`verdict` confronta il contenuto di `tollgate.toml` che il run ha usato con quello della punta del predefinito, non il commit: un merge che non tocca `tollgate.toml` non dà più `error` alle PR in volo. Un aggiornamento di `.github/tollgate/bin/` nello stesso intervallo passa: il run ha eseguito il CLI della sua base, `verdict` usa quello della punta.

## Il controllo dei modelli

### La chiave del controllo dei modelli sta nell'ambiente della sessione, leggibile da qualunque comando

Il [controllo dei modelli](comandi.md#il-controllo-dei-modelli) prende la chiave del fornitore da una variabile d'ambiente, e quella variabile la legge qualunque comando della sessione: tollgate non la protegge da lì. Protegge solo i propri percorsi: la chiave non entra mai in un URL, in una riga d'avviso, in un messaggio d'errore, nella cache né nei log, e le variabili `TOLLGATE_…` non arrivano ai comandi del progetto. La variabile dedicata (`TOLLGATE_MODELS_<FORNITORE>_KEY`) evita che `ANTHROPIC_API_KEY` faccia pagare Claude Code a consumo, ma non nasconde la chiave: chi la mette nell'ambiente la espone a ogni comando e a ogni agente di quella sessione.

## Le bacheche

### La protezione del file del token delle bacheche ferma solo le letture che lo nominano

Dove tollgate è attivo, il modello non può leggere il file del token delle bacheche chiamandolo per nome: un `Read`, un `Grep` o un comando Bash che nominano il file o la sua cartella sono negati. Ma chi cerca un'altra strada passa: una ricerca in tutta la cartella personale, un glob, un collegamento, un comando offuscato, un programma che il modello scrive e lancia. La protezione non è una cassaforte. La difesa vera è una sola, i permessi del file, che tengono fuori gli altri utenti della macchina ma non i programmi che girano con il tuo utente. Il token ha gli scope `project` e `repo`: chi prende il file prende l'accesso pieno a tutti i tuoi repo. L'elenco completo di ciò che ferma e di ciò che non ferma è nella pagina delle [bacheche](bacheche.md#il-file-del-token-che-cosa-ferma-la-protezione-e-che-cosa-no).

## Le fette

Dalla versione 0.3.0 tollgate crea le sotto-issue delle fette di un lavoro grande, ne scrive le dipendenze e chiude la madre ([Le fette di un lavoro grande](bacheche.md#le-fette-di-un-lavoro-grande)). Questi sono i casi in cui non lo fa, o lo fa a metà.

### La madre di un lavoro a fette può restare aperta

tollgate chiude la madre quando vede il merge di una fetta e trova tutte le sotto-issue chiuse. La madre resta aperta, e la chiudi tu, in questi casi:

- nessun comando vede il merge dell'ultima fetta: il merge lo nota solo `/tollgate:start` in ripresa, `finish check`, `finish open-pr` o `/tollgate:sync` di quel lavoro;
- una sotto-issue si chiude dopo l'ultimo merge, per esempio una fetta tolta che chiudi a mano più tardi: la chiusura la controlla il merge di una fetta, e non ne arrivano altri;
- una fetta dalla 2 in poi non è mai stata creata su GitHub (la sua creazione è fallita e l'hai abbandonata): le sotto-issue di tollgate sono meno di n;
- una fetta avviata senza `--spec`: `start` non la registra come fetta, e se è l'ultima a essere unita nessuno controlla la madre;
- una fetta partita senza token, o con GitHub che non l'ha riconosciuta: il lavoro non sa di quale madre è fetta, e se è l'ultima a essere unita nessuno controlla la madre;
- la PR della fetta 1 è caduta sul ripiego `Closes #N`: chiude la madre subito, ma la sotto-issue della fetta 1 resta aperta e va chiusa a mano;
- il lavoro madre adottato con `/tollgate:adopt` prima che le sue sotto-issue esistano su GitHub (per esempio su un altro computer, mentre la loro creazione è ancora in coda o ferma): il lavoro non sa di avere fette e nessun comando glielo dice più tardi, così la sua PR scrive `Closes #N` senza l'avviso del ripiego; al merge chiude la madre, e le sotto-issue restano aperte da chiudere a mano;
- al contrario, la madre si può chiudere presto dopo una nuova approvazione con più fette: una fetta vecchia avviata con `start --spec` o adottata quando sotto la madre non c'è ancora nessuna sotto-issue con il numero di fette nuovo si segna con il numero vecchio, e se al suo merge le fette nuove non sono ancora state create e collegate, tollgate trova tutte chiuse quelle del numero vecchio e chiude la madre. La riapri tu; la correzione è rinviata a C6.

Una sotto-issue chiusa a mano, senza merge, conta come unita: per le dipendenze e per la chiusura della madre. Se chiudi la madre a mano prima del merge della fetta 1, la PR della fetta 1 è rossa per `issue_invalid`: riaprila.

### Le dipendenze tra le fette le controlla solo `start`

Le dipendenze scritte su GitHub sono un segnale per chi guarda, non un blocco: GitHub non impedisce il merge di un'issue bloccata, e il gate non le guarda. tollgate le controlla solo quando avvii una fetta con `/tollgate:start #<sotto-issue> --spec`, e solo con le bacheche accese. Non le controlla:

- per una fetta avviata senza `--spec`, o con le bacheche spente (`start` lo dice);
- per un'issue creata a mano senza la riga `tollgate: fetta k/n di #N`, o con la riga scritta da chi non è il proprietario del repo: `start` avvisa e va avanti;
- dopo un cambio della spec: le dipendenze tolte restano su GitHub finché non le togli tu, e una sotto-issue già creata tiene il titolo vecchio anche se la fetta è stata rinominata o rinumerata.

Una fetta si riconosce dalla riga e dall'autore, senza guardare il marcatore di tollgate: un'issue scritta a mano con la riga giusta e collegata alla madre conta per le dipendenze, ma non per la chiusura della madre, che conta solo le sotto-issue con il marcatore. Con due sotto-issue sulla stessa fetta vale quella col numero più basso; l'altra, avviata con `start --spec`, è rifiutata come non elencata, e il messaggio dice di chiudere il doppione. Riapprovare la spec da una fetta non crea fette nuove: le pianifica solo la madre. Se la spec riapprovata da una fetta ha più fette di prima, nessuno crea le sotto-issue nuove e la madre si chiude quando sono chiuse quelle del vecchio n: le fette in più le crei e le colleghi tu.

### La PR della prima fetta si fida di ciò che GitHub dice della madre

Il gate accetta la PR della fetta 1 che chiude la sua sotto-issue se GitHub dice che la sotto-issue è figlia della madre. Ci sono tre limiti:

- il confronto è sul numero della madre, non sul repo: una sotto-issue con una madre #N in un altro repo dello stesso proprietario passerebbe;
- il gate guarda solo la prima riga `Closes` del corpo della PR: con più righe `Closes`, al merge GitHub chiude anche le altre issue;
- la lettura della madre di un'issue (la chiamata alle sotto-issue di GitHub) con il `GITHUB_TOKEN` del workflow non è ancora stata provata su GitHub vero: se il token non la può fare, il verdetto della PR della fetta 1 è un errore, con il motivo `lettura da GitHub non riuscita`; se GitHub risponde che l'issue non c'è o non ha una madre (404), la PR è rossa con `slice_not_child`. In tutti e due i casi serve una correzione del gate.

### La coda delle fette lavora a ogni hook

Le fette avanzano alla fine di ogni hook di un repo attivo, anche senza eventi nuovi. Finché un lavoro grande del repo non ha tutti i collegamenti fatti, ogni hook prende per un attimo il lucchetto di scrittura del DB; se la creazione di una sotto-issue resta abbandonata, succede per sempre, finché non la riprovi con `/tollgate:board retry`. Lo stato delle fette di un lavoro chiuso, se diventa illeggibile nel DB, fa fallire questo passo a ogni hook con una riga in `board-errors.log`. Le scritte delle fette passano dalla stessa coda delle schede, una alla volta: con molte sotto-issue in coda la scheda della madre può aggiornarsi in ritardo.

## I guardrail locali

### I subagenti con `isolation: worktree` non vengono bloccati

Il subagente parte dal ramo predefinito e le sue modifiche non entrano nel ramo del lavoro.

### I guardrail locali sono «best effort»

Sono hook e regole sui comandi Bash: fermano gli errori onesti, non un agente che sa cosa sta aggirando. Il gate su GitHub è il controllo che non dipende dalla macchina dell'agente. Per esempio, i file creati e committati nello stesso comando Bash non li vede il controllo del commit, che guarda il working tree prima che il comando giri: l'avviso arriva dopo il commit. Dopo il passaggio a L1 redirect e heredoc sono negati, ma la scrittura di un file da un interprete (per esempio `python3 -c "open(...)"`) non è vista dai guardrail locali: la vede solo il gate su GitHub.

## Gli eval

### Gli eval girano in una sandbox con la rete limitata ai domini concessi, su casi costruiti

Gli eval di comportamento ([eval e CI](eval-e-ci.md)) usano una sandbox di `claude plugin eval`: con `gh` finto, su casi offline. La rete è chiusa, salvo i domini che `evals/run.sh` concede alla shell e a `WebFetch` (oggi tre: le pagine ufficiali che le regole `ai` e `infra` indicano e il dominio a cui la pagina dei modelli di Gemini rimanda) e `WebSearch`, che è concessa. Misurano se l'agente rispetta gli obblighi nei casi scelti. Non provano il gate su GitHub vero, che si prova su repo di prova. La sandbox protegge anche `.git/config` del workspace: tollgate non lo riscrive se il valore c'è già, ma un caso che lo cambiasse davvero non potrebbe girare lì. In Claude Code 2.1.328 rende di sola lettura anche `.git/worktrees/`: chi lavora in un worktree del progetto non può fare il commit e non si può creare un worktree nuovo. I casi che misurano il commit o ciò che viene dopo escono quindi sotto soglia per la piattaforma e non per un difetto di tollgate, come dice il [rapporto degli eval di B8](../verifiche/2026-11-18-b8-eval.md).

### Gli eval misurano un modello, in tre corse per caso

Un solo modello e tre corse per caso, con grader deterministici. Un caso può restare sotto soglia per la varianza del modello: allora lo si dichiara, senza ritoccare il prompt per farlo passare. Il confronto con e senza plugin si calcola solo per i casi della specifica.

### Due casi extra misurano meno del previsto

Il caso `e2` (`/tollgate:reopen`) resta una prova a secco e `e4-chiusura-l2` si ferma a `task done 2` e `finish check`, senza PR né atto `finish`. Gli atti digitati nel prompt valgono solo in una sessione legata a un lavoro, e una corsa di `claude plugin eval` parte con la sessione non legata.
