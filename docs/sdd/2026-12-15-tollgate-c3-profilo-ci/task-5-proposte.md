# Task 5: le proposte portate all'utente (copia della sezione «Da decidere tu» di `docs/profili/ci.md`)

## Da decidere tu

Su ventiquattro punti la fonte non dice proprio quello che la regola chiede, o la scelta è tua, o la proposta ha un costo che devi conoscere. Ogni punto ha la sua proposta: se non dici altro, resta quella. I codici come K7 sono i casi provati uno per uno sul codice di `init`; P36 è il caso del punto 13 della pagina di `frontend`.

1. **La cartella `.github/actions/**` entra nel profilo.** Il catalogo dei profili che hai approvato dava a `ci` i workflow, `.gitlab-ci.yml` e `scripts/ci/`; le azioni scritte nel progetto non c'erano. Le abbiamo aggiunte perché un'azione gira nello stesso job del workflow che la chiama, con lo stesso token: senza, un'azione che riceve il titolo di una PR non avrebbe le regole dei workflow. Questo cambia una tua scelta. Nella pagina di `infra`, al punto 5 di «Cosa hai deciso», c'è scritto che `.github/workflows/` e `.github/actions/` non accendono nessun profilo: «Hai deciso di tenere così». Per i workflow il cambio era già nel catalogo e nel progetto di C; per le azioni lo proponiamo qui. Costo: tutto ciò che sta in quella cartella va agli agenti di `ci` e porta il lavoro in L2, anche un `Dockerfile` (K7), un file `.tsx` (K26) o un `.css` (P36, punto 8) di un'azione; lo stesso vale per un file che non è un workflow dentro `.github/workflows/` (K42, punto 3). La frase della pagina di `infra` resta scritta com'è finché quella pagina non viene rivista.
   Proposta: aggiungerla. Se preferisci la scelta di prima, togli `.github/actions/**` dal blocco prima di copiarlo: le azioni tornano senza profilo.

2. **Un `.gitlab-ci.yml` è proposto anche se sta in una sottocartella.** GitLab legge il file alla radice del progetto, oppure un altro percorso scelto nelle impostazioni del progetto, che dal repo non si vedono. Per questo `init` propone ogni `.gitlab-ci.yml` che trova, con il suo percorso esatto: `services/api/.gitlab-ci.yml` (K9), oppure `infra/.gitlab-ci.yml`, dove vince sulla cartella di `infra` (K41). Costo: un file annidato che GitLab non legge porta comunque il lavoro in L2. Per GitHub è diverso: i workflow annidati restano fuori.
   Proposta: lasciare così. Il percorso lo vedi nella PR di `init` e lo togli se non è una pipeline vera.

3. **Tutto ciò che sta in `.github/workflows/` va a `ci`.** La cartella porta con sé ogni file: un `README.md` accanto a un workflow (K17), un file in una sottocartella che GitHub non usa come workflow (K32), il lockfile delle azioni (K40), un `.css` (K42). Costo: un ritocco a uno di quei file è un lavoro L2 e chiede la deroga, come un cambio a un workflow.
   Proposta: lasciare così. È una cartella che GitHub riserva ai workflow, e un file lì dentro che non lo è resta un caso raro.

4. **`pull_request_target` con il checkout del codice della PR resta a guard.** Il catalogo metteva tra le regole minime di `ci` anche questa: «nessun `pull_request_target` con checkout del codice della PR». Su GitHub guard rifiuta già ogni workflow con `pull_request_target`, con o senza checkout; un'azione non ha eventi, e GitLab non ha quell'evento. Per questo nessuna delle ventuno regole la ripete: sarebbero due verdetti sullo stesso errore. Costo: quella regola minima non compare tra le regole di `ci`, e su GitHub l'evento resta vietato anche dove una regola lo ammetterebbe con prudenza.
   Proposta: lasciarla a guard.

5. **I file di CI che restano fuori.** Non accendono il profilo: una cartella `ci/` alla radice; `.circleci/`, `Jenkinsfile`, `azure-pipelines.yml` e `bitbucket-pipelines.yml`; i file che un `.gitlab-ci.yml` include da altre cartelle; gli altri file di `.github/`; un `action.yml` alla radice di un repo che è esso stesso un'azione; i workflow in una sottocartella del progetto; uno script di CI fuori da `scripts/ci/`, perché il profilo si riconosce dal percorso e non dal contenuto. Costo: quei file restano al profilo della loro cartella o all'agente generico, senza queste regole e senza L2.
   Proposta: lasciarli fuori per ora. Chi ne ha li aggiunge a mano a `[profiles.ci] paths` nel `tollgate.toml`, e si riprendono alla prossima revisione delle regole.

6. **Cartelle e file di altre aree dentro `scripts/ci/`.** Dentro `scripts/ci/` vince il percorso più lungo o il percorso esatto di un altro profilo. Una cartella `routes/` va a `backend` (K12), una cartella `security/` e un file `middleware.ts` vanno a `security` (K15, K25), un `Dockerfile` va a `infra` (K28), una cartella `agents/` va ad `ai` (K30), una cartella `components/` va a `frontend` (K34); un file che `ai` o `backend` riconoscono dalle librerie va a loro (K13, K31). In questi casi `ci` resta attivo. Al contrario un file riconosciuto solo dall'estensione, come `scripts/ci/x.tsx`, resta a `ci` (K35). Costo: quegli script di CI li scrive e li rivede l'agente di un'altra area, senza queste regole caricate; le guarda a fine lavoro lo specialista, e solo quelle sul diff.
   Proposta: lasciare così.

7. **Un file `.sql` sotto `scripts/ci/` resta a `ci`.** Per esempio `scripts/ci/seed.sql` (K14): la cartella vince sull'estensione, e `database` resta attivo. Costo: le regole di `database` per quel task non le ha caricate né chi scrive né chi rivede; le guarda a fine lavoro il suo specialista, `final-database`, e solo quelle sul diff.
   Proposta: lasciare così. Chi tiene lì delle migrazioni vere le sposta in una cartella di `database`.

8. **Un file `.css` sotto `.github/actions/` passa da `frontend` a `ci`.** Nella pagina di `frontend`, al punto 13 di «Cosa hai deciso», c'è scritto che un task su un file `.css` di un'azione di GitHub va a `frontend`. Con il blocco di `ci` nel `tollgate.toml` quel file va a `ci` (P36), perché una cartella vince sull'estensione; `frontend` resta attivo. Costo: quel file segue le regole della CI e non quelle dell'interfaccia, il lavoro è L2, e la frase della pagina di `frontend` resta scritta com'è finché quella pagina non viene rivista.
   Proposta: lasciare così; segue dal punto 1.

9. **La deroga non copre `scripts/ci/**` né `.gitlab-ci.yml`.** La deroga `ci` scatta per i workflow e per le azioni, cioè per le cartelle scritte in `ci_globs`. Non scatta per `.gitlab-ci.yml` e per `scripts/ci/**`: il gate di tollgate gira su GitHub, e `scripts/ci/` è un'abitudine di alcuni progetti, non un percorso fissato da un servizio. Costo: un cambio a quei file non ti chiede un permesso in più; ha comunque L2, le regole e lo specialista.
   Proposta: lasciare così. Chi li vuole sotto deroga li aggiunge a `ci_globs` nel `tollgate.toml`.

10. **`reviewer-ci` non carica `rules-security`.** Il catalogo metteva le regole di `security` tra quelle del revisore di `ci`. Non le carica per tre motivi. Con il solo `ci` acceso quelle regole non sono tra le regole del lavoro, e un rilievo che le cita fermerebbe il task senza che si possa discuterlo. Due di quelle regole chiedono al report cose che chi scrive la CI non ha davanti. E i temi di sicurezza dei workflow stanno già in queste regole. Costo: chi rivede un task di CI non vede una regola di `security` che `ci` non ripete; la vede `final-security` a fine lavoro, se nel progetto è acceso anche `security`.
    Proposta: lasciare così.

11. **`dod` vuoto.** Il catalogo proponeva la validazione dei workflow con actionlint come controllo di fine lavoro. Il profilo parte senza. Costo: nessun controllo automatico dei workflow finché non lo aggiungi tu (l'esempio sta in «Cosa cambia nei tuoi progetti»).
    Proposta: lasciarlo vuoto, come negli altri profili.

12. **R-CI-04 chiede lo SHA anche dove c'è il lockfile delle azioni.** GitHub offre un file, il lockfile delle azioni, che fissa ogni azione a un commit per i workflow che lo adottano, e dice che per loro lo SHA scritto nel workflow non serve più. La prima bozza ammetteva questa eccezione. La verifica delle fonti l'ha fermata: vale solo per i workflow che adottano il lockfile, e le pagine lette non dicono come si vede quali lo adottano. Costo: in un progetto che usa il lockfile e scrive i tag, la regola ferma il task.
    Proposta: chiedere sempre lo SHA, che è giusto in ogni caso. Se usi il lockfile dimmelo: si rilegge la pagina di GitHub e si aggiunge l'eccezione con la sua condizione.

13. **R-CI-10: le etichette dei runner.** La regola ammette senza domande solo le etichette standard dei runner di GitHub. Per ogni altra etichetta, anche quella di un runner più grande di GitHub, e per un gruppo di runner chiede un commento accanto che dica che sono runner ospitati da GitHub. Le fonti dicono di non usare runner propri per il codice di un fork; il commento è una scelta nostra, perché dal file non si vede di chi è un runner. Costo: un job corretto su un runner più grande, senza il commento, ferma il task; e il commento vale sulla parola di chi lo scrive.
    Proposta: tenerla così.

14. **R-CI-13: l'avvio a mano e nessun segreto.** La regola vieta ogni segreto a un job che scarica il codice di una PR con un evento diverso da `pull_request`. Due cose vanno oltre le fonti. La prima: tra quegli eventi contiamo anche l'avvio a mano con il numero della PR, che le pagine lette non nominano e che può far partire solo chi può scrivere nel repo. La seconda: le pagine chiedono di dare «solo i segreti necessari», la regola non ne ammette nessuno. Costo: un job che lanci tu a mano per provare una PR con un segreto, o un comando da commento che controlla chi scrive e poi usa un segreto sul codice della PR, fermano il task. C'è anche un costo dall'altra parte, per quello che la regola non guarda. Un job che parte con l'evento `pull_request` resta fuori, perché per impostazione predefinita GitHub a una PR di un fork non dà né i segreti né un token in scrittura. In un repository privato però ci sono opzioni che glieli mandano: se le accendi, quel job non è coperto da nessuna regola, e dal diff quelle opzioni non si vedono. E la regola vale solo per GitHub: per una richiesta che arriva da un fork su GitLab resta solo la regola 17, che non blocca.
    Proposta: tenerla così, e in un repository privato lasciare spente le opzioni che mandano segreti o token in scrittura ai fork. Se la vuoi più larga, la prima cosa da togliere è l'avvio a mano; se la vuoi estesa a `pull_request` e a GitLab, dimmelo.

15. **R-CI-05 ripete in parte R-SECURITY-12.** Tutte e due vietano di incollare in un comando un valore che arriva da fuori. Costo: in un lavoro con `ci` e `security` attivi ci sono due regole sullo stesso errore; viene segnalato una volta sola.
    Proposta: tenerla. Con il solo `ci` acceso nessuno ha caricate le regole di `security`, e questa è la regola che ferma l'errore più comune dei workflow.

16. **R-CI-07 ripete in parte R-SECURITY-12.** Stesso principio, applicato al prompt di un agente di IA. Costo: come il punto 15.
    Proposta: tenerla.

17. **R-CI-12 ripete R-SECURITY-10 e R-INFRA-05.** Sono le regole sui segreti scritti nei file. Costo: come il punto 15.
    Proposta: tenerla; senza, un workflow non avrebbe nessuna regola sui segreti in chiaro.

18. **R-CI-13 ha lo stesso tema di R-SECURITY-10 e di R-INFRA-05, non lo stesso errore.** Quelle vietano il segreto scritto nei file. Questa guarda a quale job la CI consegna un segreto conservato bene: un errore che quelle due non vedono. Qui la domanda non è «tenerla o toglierla»: toglierla lascerebbe l'errore scoperto. La domanda è solo se lasciarla nella tabella delle sovrapposizioni. Costo: due righe di tabella che possono far pensare a un doppione che non c'è.
    Proposta: tenerla nella tabella, con la dicitura «difetto diverso».

19. **R-CI-16 ripete in parte R-INFRA-09.** Tutte e due chiedono immagini con la versione fissata: quella per i Dockerfile, questa per i job. Costo: come il punto 15.
    Proposta: tenerla.

20. **R-CI-17 ha lo stesso tema di R-INFRA-05, non lo stesso errore.** Quella vieta il segreto nei file. Questa chiede al report di dirti quali impostazioni di GitLab mettere a mano. Come al punto 18, toglierla lascerebbe scoperta quella richiesta. Costo: una riga di tabella che può far pensare a un doppione.
    Proposta: tenerla nella tabella, con la dicitura «difetto diverso».

21. **R-CI-18 ripete in parte R-SECURITY-12.** Stessa richiesta, per gli script sotto `scripts/ci/`. Costo: come il punto 15.
    Proposta: tenerla.

22. **R-CI-21 ripete R-SECURITY-17 e R-INFRA-12.** Tutte vietano di agire su un servizio vero. Costo: come il punto 15.
    Proposta: tenerla, come in ogni area.

23. **Quante bloccano.** Sono ventuno regole, di cui quindici bloccano. Le sei che non bloccano sono la 2 (ha l'appoggio più debole nelle fonti), la 8 (da sola pesa meno di una via d'ingresso), la 9 (se bloccasse fermerebbe quasi ogni workflow di test, e la pagina di `actions/checkout` la dà come possibilità, non come raccomandazione), la 16 (un consiglio di prudenza, che la pagina di GitLab dà come buona pratica), la 14 (uno scaricamento senza controllo è un rischio, ma spesso non c'è un'impronta da confrontare) e la 17 (riguarda impostazioni che dal repo non si vedono). Costo: più regole bloccano, più task si fermano per una correzione.
    Proposta: tenere questa divisione. Puoi spostare ogni regola dicendomi il numero.

24. **I temi «scelta nostra».** Quasi ogni regola ha una parte che va oltre le fonti, scritta da noi perché si possa rispettare e giudicare: R-CI-01 (lo scrive il report), R-CI-02 (estesa a eventi e parole chiave), R-CI-04 (lo SHA anche con il lockfile, punto 12), R-CI-05 (i valori che un'azione riceve contano come non fidati), R-CI-06 (il permesso chiesto a GitHub come alternativa), R-CI-07 (vale solo se l'agente ha strumenti, permessi o credenziali), R-CI-09 (solo dove gira codice di una PR, e non blocca), R-CI-10 (il commento accanto, punto 13), R-CI-11 (l'elenco dei modi di spegnere un controllo, tra cui `when: manual` di GitLab, e l'eccezione per il task), R-CI-13 (punto 14), R-CI-14 (ogni passo, anche su GitHub), R-CI-15 (il tag protetto non basta), R-CI-16 (estesa a `container:` e `services:` e alle immagini dei job di GitHub, con il motivo scritto accanto), R-CI-17 (lo dice il report), R-CI-18 (la lista di argomenti negli altri linguaggi), R-CI-19 (`set -e`, pipefail e il controllo esplicito), R-CI-20 (lo dice il report; la lettura riga per riga dove actionlint non c'è), R-CI-21 (l'elenco delle azioni vietate). Tre fatti scritti nelle regole non hanno una riga nelle pagine lette: le chiavi `container:` e `services:` della regola 16, `when: manual` della regola 11 e `set -o pipefail` della regola 19. Sono nostri anche i criteri con cui chi rivede riconosce nel diff un workflow, un'azione, uno script di CI e un dato non fidato. Costo: qualche riga in più nel report, qualche eccezione da ricordare e tre fatti sulla nostra parola.
    Proposta: tenerle tutte.
