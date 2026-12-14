# Le bacheche su GitHub

tollgate può scrivere su GitHub per tenere aggiornate due bacheche dei lavori (due Project di GitHub): una per tutti i tuoi repo e una per ogni repo. Questa pagina spiega le due bacheche, il token, la coda delle scritte, le sotto-issue delle fette di un lavoro grande, gli avvisi quando un lavoro aspetta te (l'issue assegnata e, se vuoi, un messaggio su Telegram), il lavoro con più computer, i comandi `board`, cosa esce dalla macchina e cosa no, e che cosa protegge il file del token.

Con il token nel suo file, tollgate mette già le scritte in coda da solo: alla fine degli hook di un repo attivo calcola le schede dallo stato locale e le manda a GitHub. Come sono fatte le bacheche, quando si aggiornano e quanto costano è in [Le due bacheche](#le-due-bacheche); gli avvisi in [Gli avvisi](#gli-avvisi) e [Telegram](#telegram).

Nei comandi, `<programma>` è il programma del plugin: `python3` seguito dal percorso di `bin/tollgate`, tra virgolette se contiene spazi. I messaggi di tollgate scrivono già il percorso giusto per te.

## Il token delle bacheche

Le bacheche di un account personale si toccano solo con un token classico di GitHub (**Tokens (classic)**). Serve un token con gli scope `project` e `repo` (uno scope è un permesso del token: `project` vuol dire «può toccare le bacheche», `repo` «può toccare i repo») e una scadenza. Senza `repo` GitHub non mette sulla bacheca le issue di un repo privato e non collega la bacheca al repo. La conseguenza: chi prende il file del token prende l'accesso pieno a tutti i tuoi repo, non solo alle bacheche. La difesa vera è una sola, i permessi del file (vedi sotto). I token a grana fine (`github_pat_…`) non vanno bene: GitHub non dà loro le bacheche di un utente. tollgate lo usa solo per le bacheche. Issue, commenti e assegnazioni passano dal `gh` che l'agente usa già.

### Dove sta

In `~/.config/tollgate/board-token`, nella tua cartella personale. La cartella ha i permessi 0700 e il file 0600: solo il tuo utente li legge. Il percorso è fisso, e una variabile d'ambiente non lo sposta. Non sta nella cartella di stato di tollgate, perché di quella cartella a volte si fanno copie.

### Come si fa su GitHub

1. Su github.com apri la foto del profilo in alto a destra, poi **Settings**.
2. A sinistra, in fondo, **Developer settings**; poi **Personal access tokens** e **Tokens (classic)**.
3. **Generate new token**, poi **Generate new token (classic)**. Se GitHub chiede la password o il secondo fattore, è normale: conferma.
4. In **Note** scrivi un nome che riconosci, per esempio `tollgate bacheche`. In **Expiration** scegli una scadenza (per esempio 90 giorni).
5. Spunta `project` e `repo`. Non spuntare altro.
6. **Generate token**. GitHub lo mostra una volta sola: copialo e mettilo subito nel file, come sotto.

### Come si mette

Apri un terminale tuo, fuori da Claude Code, e lancia:

```
<programma> board token set
```

Il comando chiede il token senza mostrarlo mentre lo incolli. Funziona solo da un terminale vero: niente pipe (il valore passato da un altro comando con `|`), niente argomenti, così il token non resta nella cronologia della shell. Rifiuta un valore vuoto, con spazi, più lungo di 255 caratteri o a grana fine. Se il token non comincia con `ghp_` ti avvisa, ma lo salva.

Il token non va mai incollato nella chat di Claude Code. Se succede, revocalo su GitHub e fanne uno nuovo.

Nota del 30/11/2026: fino a questa data la pagina chiedeva un token con il solo scope `project` e lo contava tra le difese vere, perché chi lo prendeva toccava solo le bacheche. Una prova su GitHub ha mostrato che con il solo `project` le issue di un repo privato non entrano nella bacheca: da allora servono `project` e `repo`, e quella difesa non c'è più.

Per tua scelta il token può anche essere il login di `gh` del computer, con lo scope `project` aggiunto (`gh auth refresh -s project`). Funziona, ma quel login ha anche altri scope oltre a `project` e `repo` (di solito `workflow`, `gist`, `read:org`): chi prende il file prende tutto il tuo accesso a GitHub. `board token check` ti avvisa degli scope in più. E quando `gh` rinnova il suo login, il file resta con il valore vecchio: la coda dirà `token rifiutato` e il token va rimesso.

Anche in questo caso il valore arriva nel file solo con `board token set`, lanciato da te in un terminale tuo, incollandolo quando lo chiede. Non chiedere mai a Claude di copiarlo o di leggerlo, e non incollarlo nella chat.

### Come si controlla

- `<programma> board token status` stampa una riga: `token delle bacheche: presente`, `token delle bacheche: assente` oppure `token delle bacheche: non sicuro (<motivo>)`. Il motivo è un codice: `symlink` (un collegamento al posto del file), `not_file` (non è un file normale), `owner` (il file o la cartella sono di un altro utente), `mode` (permessi del file più larghi di 0600), `dir` (la cartella è un collegamento o non è una cartella), `dir_mode` (altri possono scrivere nella cartella). Esce con 0 solo se il token è presente. Guarda solo il file, non legge il contenuto e non usa la rete.
- `<programma> board token check` chiede a GitHub quali scope ha il token (una sola richiesta) e stampa `scope del token: …`. Se ci sono scope oltre a `project` e `repo` lo dice: `il token ha scope in più (<elenco>): bastano project e repo`. Se manca `project` o `repo` esce con 1 e dice quale manca.

### Come si toglie

`<programma> board token remove` chiede conferma (scrivi `sì` o `si`) e cancella il file. Come `set`, funziona solo da un terminale vero. Il controllo guarda solo che l'ingresso sia un terminale: un terminale finto creato da un comando del modello lo passa, e allora il modello può sostituire o cancellare il token, mai leggerlo (nessuno dei due comandi lo stampa). Senza token tollgate funziona come prima, senza bacheche.

### Quando scade

Il token ha una scadenza. Quando scade, GitHub lo rifiuta e la coda si ferma. All'avvio di una sessione, dove tollgate è attivo, tollgate lo dice a Claude, che te lo riferisce:

```
tollgate: bacheche: coda ferma: token rifiutato: <programma> board token set
```

Fai un token nuovo su GitHub, salvalo con `board token set` e poi lancia `<programma> board sync`, che riprova subito. `board token set` toglie anche il blocco «token rifiutato» e lo dice con `bacheche: coda di nuovo attiva`.

## Le due bacheche

Le bacheche sono Project del tuo account GitHub: le trovi nella scheda **Projects** del tuo profilo. tollgate le riconosce dal titolo, non da una prova di averle create lui: un Project tuo che ha già uno dei due titoli viene usato, e tollgate ci mette le sue colonne e i suoi campi. Il nome del repo nei titoli è sempre scritto in minuscolo (tollgate lo prende dall'indirizzo del repo, che tiene in minuscolo): un Project tuo intitolato `Mio-Sito · tollgate` non viene adottato, e tollgate ne crea un altro, `mio-sito · tollgate`.

### La bacheca principale: `tollgate`

Un Project intitolato `tollgate`, uno per account. Ha una scheda per ogni repo in cui tollgate lavora: una bozza con il nome del repo come titolo e il link `https://github.com/<proprietario>/<repo>` nel corpo. I campi:

- `Issue chiuse`: `<chiuse>/<totali> (<p>%)`, le issue del repo senza le PR.
- `Fette`: le sotto-issue chiuse sul totale, nella stessa forma, per l'issue del lavoro grande aperto con l'`Ultima attività` più recente sulla bacheca del repo; `—` senza un lavoro grande aperto o senza la bacheca del repo.
- `Fase`: la fase del lavoro aperto con il numero d'issue più basso, `—` senza lavori aperti. È una scelta fissa: con due lavori aperti la scheda non salta dall'uno all'altro, ma ne mostra uno solo. Come `Ultima attività`, si scrive solo se l'attività di questo computer non è più vecchia di quella sulla scheda.
- `Aspettano te`: le issue aperte del repo assegnate al login del `gh` dell'agente. Conta le issue, non le cose: un lavoro con tre domande vale 1. Conta sia le issue che tollgate assegna da sé mentre un lavoro aspetta te (vedi [Gli avvisi](#gli-avvisi)) sia quelle che hai assegnato tu.
- `Ultima attività`: `AAAA-MM-GG HH:MM`, in ora UTC: l'ultimo evento di un lavoro del repo, o l'ora dell'hook se il repo non ha ancora lavori. Si scrive solo se è più recente di quella sulla scheda: con due computer vince l'attività più recente.
- `CI`: `verde`, `rossa`, `in corso` o `nessuna`, lo stato dei controlli dell'ultimo commit del ramo predefinito.

`Issue chiuse`, `Aspettano te` e `CI` si leggono da GitHub quando la scheda parte, `Fette` dalla bacheca del repo; `Fase` e `Ultima attività` vengono dallo stato locale. La scheda del repo parte solo dopo un'attività locale nel repo, e al più ogni 10 minuti se non cambia la `Fase` e non si chiude un lavoro: una CI diventata rossa su GitHub, o un'issue chiusa dal sito, si vede alla prossima partenza della scheda del repo.

### La bacheca del repo: `<repo> · tollgate`

Un Project per repo, intitolato con il nome del repo seguito da `· tollgate` (per esempio `mio-sito · tollgate`) e collegato al repo. Le sue schede sono le issue vere dei lavori, ma solo dei lavori medi e grandi: i lavori piccoli non hanno scheda. Un lavoro che aveva già la scheda e scende a piccolo (se cambi tu la taglia, con `approve size`) la tiene fino a `Fatto`. Con `[board] project_board = false` questa bacheca non riceve niente (vedi [Accendere e spegnere](#accendere-e-spegnere)).

Le colonne sono le opzioni del campo `Status`:

- `Fatto`: il lavoro è chiuso, unito o abbandonato.
- `Aspetta te`: qualcosa aspetta te. L'approvazione del piano, una PR aperta da unire, una domanda senza risposta, un blocco aperto, un comando con effetti fuori dalla macchina fermato in attesa del tuo sì. Ogni blocco aperto conta, anche uno che non ti chiede niente.
- `In revisione`: il lavoro è in revisione.
- `In corso`: tutto il resto.
- `Da fare`: le schede delle fette di un lavoro grande non ancora partite (vedi [Le fette di un lavoro grande](#le-fette-di-un-lavoro-grande)), e le schede che metti tu.

Lo `Status` di una scheda lo scrive tollgate: se la sposti a mano, tollgate la rimette nella sua colonna al prossimo cambio.

I campi della scheda:

- `Fase`: `spec`, `piano`, `approvazione del piano`, `esecuzione`, `revisione`, `PR aperta`, `bloccato`, `chiuso`;
- `A chi tocca`: `te`, `agente` o `una tua decisione`;
- `Livello` e `Taglia` (`piccolo`, `medio`, `grande`);
- `Task`: `<fatti>/<totali>` dei task del piano, solo il numero (i titoli dei task non escono);
- `Revisione`: `ok`, `da correggere (<n> rilievi)`, `aspetta te`, oppure `—`;
- `Blocchi`: quanti blocchi sono aperti;
- `Token (migliaia)`: i token spesi dai subagenti, in migliaia;
- `PR`: `#<n> aperta`, `#<n> unita`, `#<n> chiusa` oppure `—`;
- `Ultima attività`: l'ultimo evento del lavoro, in ora UTC;
- `Macchina`: il computer che possiede il lavoro, scritto come un codice di otto caratteri scelto a caso (mai il nome del computer). Vedi [Più computer e l'allineamento](#più-computer-e-lallineamento).

Sulla scheda ci sono solo questi valori: niente commenti, niente storia.

### La vista «Board»

tollgate non crea viste. Un Project nuovo si apre come tabella: per vedere le colonne, cambia il layout della vista in **Board**. È un clic per bacheca, da fare una volta.

### La riparazione da sé

Se manca un campo di tollgate (per esempio l'hai cancellato), tollgate lo ricrea alla scritta dopo. Se manca la colonna che serve a una scheda, la rimette.

Quando crea la bacheca del repo, e dopo ogni fallimento di una voce, tollgate la ricollega al repo e rimette a posto le colonne. Rinomina le colonne di GitHub `Todo`, `In Progress` e `Done` in `Da fare`, `In corso` e `Fatto`, tenendo il loro colore, aggiunge `In revisione` e `Aspetta te`, e rimette le colonne tue dopo le sue cinque. Delle sue cinque riscrive le loro descrizioni: una descrizione che hai cambiato a mano si perde alla riparazione. Le tue le riscrive com'erano, con lo stesso nome, colore e descrizione: nessuna scheda perde il valore. Siccome questo succede dopo ogni fallimento, una colonna tua messa in mezzo alle sue prima o poi torna in fondo. Un collegamento al repo tolto a mano torna alla prossima riparazione.

Un caso raro: se due computer creano insieme la stessa bacheca, possono cancellarsi a vicenda le colonne nuove, e le schede che erano in `Aspetta te` restano senza colonna, senza errori, fino al loro prossimo cambio.

### Quando si aggiornano

Alla fine degli hook che seguono un'azione in un repo attivo (e di quelli che aprono una domanda, fermano un comando con effetti o ne eseguono uno che hai approvato), con o senza un lavoro e con tollgate acceso, tollgate guarda se dall'ultimo giro c'è un evento nuovo. Se c'è, ricalcola dallo stato locale le schede di quel repo e mette in coda solo i campi cambiati. Il giro non usa la rete e non cambia l'esito dell'hook: un suo errore finisce in `board-errors.log`. Poi lo svuotamento manda la coda a GitHub: al più ogni 30 secondi, ma subito quando cambia una colonna o la `Fase` della scheda del repo.

Prima di guardare gli eventi, lo stesso giro fa avanzare le fette dei lavori grandi del repo, anche quando non c'è un evento nuovo: un'issue creata da GitHub non è un evento di tollgate (vedi [Le fette di un lavoro grande](#le-fette-di-un-lavoro-grande)).

Un comando che lanci tu dal terminale non fa girare hook: dopo un comando dal terminale la scheda si aggiorna al primo hook in quel repo. `board sync` da solo svuota la coda ma non ricalcola le schede: lanciato dalla cartella di un repo, fa avanzare solo le fette dei suoi lavori grandi.

Due campi della scheda del lavoro, `Token (migliaia)` e `Ultima attività`, partono da soli al più ogni 10 minuti, oppure subito insieme a un altro campo cambiato. Lo stesso vale per `Ultima attività` della scheda del repo, se la `Fase` non cambia. Questi campi possono quindi restare indietro fino al prossimo evento nel repo dopo i 10 minuti: se il lavoro si ferma, mostrano il valore di prima.

Quando un lavoro si chiude, la sua scheda va in `Fatto`, con la `Fase` `chiuso` e la `PR`. I lavori chiusi prima che le bacheche girassero in quel repo non entrano.

### Quanto costano

Ogni campo cambiato è una voce della coda e una scrittura su GitHub. La prima voce di una scheda in uno svuotamento aggiunge anche l'issue alla bacheca (GitHub non la aggiunge due volte). Le letture che servono (la bacheca, i campi, l'issue, il tuo account) si fanno una volta per svuotamento. Tra due scritture passa almeno un secondo. Un cambio di colonna di solito sono due o tre scritture: `Status`, `A chi tocca` e a volte `Fase`.

La scheda del repo, ogni volta che parte, legge da GitHub le issue e i controlli del repo e le schede delle due bacheche (tutte le pagine), poi scrive solo i campi cambiati.

La prima volta costa di più. Una bacheca del repo nuova, con il collegamento, le colonne, gli undici campi e la prima scheda, fa circa 25 scritture. Un lavoro aperto prima dell'aggiornamento che porta `Macchina` ha quel campo vuoto finché non lo avvii o non lo adotti su un computer. La bacheca principale nuova, con i sei campi e la prima scheda, una quindicina.

Una lettura prende al più 30 valori per scheda: bastano ai campi di tollgate e a quelli di GitHub. Se aggiungi molti campi tuoi, alcuni valori possono restare fuori dalla lettura: oltre ai campi tuoi, anche `Taglia` o `Ultima attività` della bacheca del repo, e allora `Fette` sulla bacheca principale può dire `—` o guardare un altro lavoro.

### Quando la scheda resta indietro

- Con lo stesso lavoro aperto su due computer, la scheda la scrive il computer che lo possiede; finché un allineamento non fa cedere l'altro, possono scriverla tutti e due. Vedi [Più computer e l'allineamento](#più-computer-e-lallineamento).
- Una PR chiusa senza merge resta «`#n aperta`» finché il lavoro non riparte o non si chiude.
- Dopo un merge fatto dal sito di GitHub la scheda resta in `Aspetta te` con «`#n aperta`» finché non gira `sync` di quel lavoro (o `start`, `open-pr`, `finish check`). Il rimedio è lanciare `/tollgate:sync`.
- Una domanda chiusa con Esc tiene la scheda in `Aspetta te` finché il lavoro non riceve un atto o una sessione nuova, o non si chiude. Intanto l'issue resta assegnata, e con Telegram attivo l'avviso parte dopo 2 minuti anche se sei alla tastiera.
- Quando un comando con effetti fuori dalla macchina viene fermato in attesa del tuo sì, la scheda va in `Aspetta te` finché Claude non fa un altro comando o atto (un comando Bash, una modifica, un subagente) o tu non approvi; una domanda chiude l'attesa del comando ma ne apre una sua, e la scheda resta in `Aspetta te`. Se dopo il veto Claude scrive solo testo o fa solo letture, o tu rispondi solo in chat senza approvare e lui si ferma, la scheda resta in `Aspetta te` fino al suo prossimo comando o atto: la tua risposta da sola non chiude l'attesa, e le letture non contano. La scheda torna indietro quando il comando che chiude l'attesa è finito, non quando parte. Se il comando fermato l'ha lanciato un subagente (un agente che Claude fa lavorare per sé), l'attesa dura finché il coordinatore non riprende, di norma alla fine del subagente: quello che il subagente fa dopo il veto non la chiude, e nemmeno la notifica con cui un subagente in background dice di aver finito (serve il comando o atto dopo del coordinatore). Il costo: un subagente che dopo il veto cambia strada e va avanti lascia la scheda in `Aspetta te`, l'issue assegnata e l'avviso in partenza dopo 2 minuti, finché il coordinatore (la sessione principale, quella con cui parli) non fa di nuovo qualcosa.
- Con due versioni di tollgate che usano la stessa cartella di stato (per esempio un aggiornamento a metà), lo svuotamento fatto dalla versione più vecchia non manda le voci di un tipo che non conosce, e con loro si fermano anche le voci dopo dello stesso lavoro: partono quando svuota la versione nuova. Una versione di tollgate più vecchia di queste bacheche invece le abbandona: le rimette in attesa `board retry`.

### Doppioni

Due computer che lavorano insieme possono creare due volte la stessa cosa.

- Due Project `tollgate`: tollgate usa quello col numero più basso, e `board status` dice `bacheche: <n> Project «tollgate» in più (doppioni, da cancellare a mano: tollgate usa quello col numero più basso)`.
- Due schede dello stesso repo sulla bacheca principale: tollgate scrive sulla prima nell'ordine di GitHub, e `board status` dice `bacheche: <repo>: <n> schede del repo in più sulla bacheca «tollgate» (doppioni, da cancellare a mano)`.
- Due bacheche dello stesso repo: tollgate usa quella col numero più basso. Oggi `board status` non lo dice.

I doppioni si cancellano a mano, su GitHub. In queste righe `<repo>` è il repo nella forma `github.com/<proprietario>/<nome>`.

### Scritte rifiutate dal filtro

Nei campi tollgate scrive solo valori da elenchi chiusi, numeri, date e `#<n>`. Sulle bacheche l'unico testo che può fermare il filtro è il nome del repo, che sta nel titolo della scheda del repo e nel titolo della bacheca del repo. Un repo il cui nome contiene come parola il tuo nome utente o il nome della macchina (per esempio `mario-sito` se il tuo nome utente è `mario`) resta fuori da tutte e due le bacheche: il filtro rifiuta le sue scritte (vedi [cosa il filtro ferma anche quando è innocuo](#cosa-il-filtro-ferma-anche-quando-è-innocuo)). Fuori dalle bacheche passa dal filtro anche il titolo della sotto-issue di una fetta, che viene dalla spec: se il filtro lo rifiuta, la sotto-issue prende un titolo di ripiego (vedi [Cosa crea tollgate dopo l'approvazione](#cosa-crea-tollgate-dopo-lapprovazione)).

tollgate ricorda una scritta rifiutata e non la ripropone finché la parte rifiutata resta uguale: ci riprova quando cambia quella parte (non basta che cambi un altro campo della stessa scritta) o quando cambiano il nome utente, il nome della macchina o la cartella personale. `board status` le conta per repo: `bacheche: <repo>: <n> scritte rifiutate dal filtro (<codici>)`, con i codici del filtro (per il nome utente `user`, per il nome della macchina `host`).

### Repo di altri account

tollgate scrive solo per i repo del tuo account: il proprietario del repo deve essere il login del `gh` dell'agente. Per un repo di un altro account, anche di un'organizzazione, le voci si chiudono senza mandare niente e il repo viene segnato: da lì tollgate non calcola più le sue schede. Queste voci non contano tra le abbandonate. `board status` lo dice così: `bacheche: <repo>: repo di un altro account, niente scritte: se adesso è tuo <programma> board retry`. Se il repo passa al tuo account, `board retry` toglie il segno e rimette in attesa le sue voci.

## Le fette di un lavoro grande

Un lavoro L2 con più fette è grande (`/tollgate:approve spec <n>` con n maggiore di 1). Dalla versione 0.3.0, con le bacheche accese, tollgate crea da sé su GitHub una sotto-issue per ogni fetta, sotto l'issue del lavoro (la **madre**), scrive le dipendenze tra le fette e chiude la madre quando l'ultima fetta è unita. Con le bacheche spente tutto resta com'era: `approve spec` propone le issue delle fette come testo e le crei tu.

### Come si scrivono le fette nella spec

Le fette stanno nella sezione `## Fette previste` della spec, una per riga, numerate da 1 a n in ordine: `1.`, `2.`, `3.`. La numerazione pigra del Markdown (`1.` ripetuto su ogni riga) non va. Se una fetta deve aspettare altre fette, scrivilo in fondo alla sua riga, tra parentesi, dopo la parola `dopo`:

```markdown
## Fette previste
1. Lo schema dei dati
2. Le pagine di consultazione (dopo 1)
3. L'esportazione (dopo 1, 2)
4. Le notifiche
```

Le regole:

- Una parentesi in fondo alla riga è un'annotazione solo se comincia con `dopo` (maiuscole o no) seguito da un numero, per esempio `(dopo 2)` o `( Dopo 1,3 )`. Ogni altra parentesi resta nel titolo, anche `(dopo il rilascio)` o `(REST)`.
- Dentro l'annotazione vanno solo numeri di fette precedenti, separati da virgole, senza ripetizioni: la fetta 3 può dipendere dalla 1 e dalla 2, non dalla 3 né dalla 4. La fetta 1 non può averne.
- **Se nessuna riga ha un'annotazione, ogni fetta aspetta la precedente**: la 2 dopo la 1, la 3 dopo la 2, e così via.
- **Appena una riga ha un'annotazione, le righe senza annotazione dipendono solo dalla fetta 1.** Nell'esempio la fetta 4 parte appena la fetta 1 è unita, senza aspettare la 2 e la 3. Se vuoi una catena, scrivi la parentesi su tutte le righe.
- La fetta 1 viene sempre prima di tutte le altre, anche se non lo scrivi: le fette dalla 2 partono dopo il suo merge.
- Al più 100 fette: GitHub non collega più di 100 sotto-issue a un'issue.

`/tollgate:approve spec` controlla la forma prima di scrivere l'approvazione, anche con le bacheche spente, e rifiuta con il motivo una numerazione che non è 1..n in ordine, un'annotazione non valida, una riga senza titolo o più di 100 fette. Il rimedio: correggi `## Fette previste` e rilancia `audit prepare`. La spec cambia, quindi rifai il giro dell'audit.

### Cosa crea tollgate dopo l'approvazione

Con le bacheche accese per il repo (token presente, `[board] enabled`, repo di github.com del tuo account) `approve spec <n>` mette in coda una sotto-issue per ogni fetta, dalla 1 alla n, e lo dice con `sotto-issue delle fette in coda: <n>`. Le crea lo svuotamento, come ogni altra scritta.

- **Titolo:** `<titolo della fetta> (fetta k/n)`, accorciato a 256 caratteri tagliando il titolo della fetta. Se il filtro di ciò che esce rifiuta il titolo (vedi [Cosa esce dalla macchina e cosa no](#cosa-esce-dalla-macchina-e-cosa-no)), la sotto-issue prende il titolo `Fetta k di n` e `approve spec` lo dice con `fetta k: titolo di ripiego, senza il titolo della spec`.
- **Corpo:** un testo fisso con soli numeri, `Fetta k di n del lavoro #N.`, la riga `tollgate: fetta k/n di #N` e il marcatore nascosto di tollgate. Il titolo della spec non entra mai nel corpo. La riga serve a riconoscere la fetta da qualunque computer.

Quando GitHub ha dato il numero di una sotto-issue, tollgate la collega alla madre (le sotto-issue di GitHub) e scrive le dipendenze tra le fette («bloccata da», le dipendenze delle issue di GitHub). La dipendenza dalla fetta 1 non si scrive: la garantisce già l'ordine dei merge. Queste scritte le mette in coda tollgate alla fine degli hook del repo, con `board sync` lanciato dalla cartella del repo e con `finish open-pr`: tra la creazione di un'issue e il suo collegamento passa almeno un hook o un comando. `board sync` dalla cartella del repo fa tutto in un colpo: svuota, mette in coda i collegamenti appena i numeri ci sono e svuota di nuovo, al più tre volte.

Con le bacheche spente, con un repo che non è di github.com o di un altro account, `approve spec` non mette niente in coda e propone le issue come testo, come prima della 0.3.0. Se la messa in coda fallisce, `approve spec` lo dice con `sotto-issue non messe in coda: <motivo>`, dà la stessa proposta a testo e l'approvazione resta valida: le sotto-issue le crei tu.

### La fetta 1 e la sua PR

La fetta 1 è il lavoro su cui hai approvato la spec, sull'issue madre e sul ramo `tg/<N>-…`. La sua PR chiude la sotto-issue della fetta 1 (`Closes #<S1>`), non la madre, e il blocco JSON della PR dichiara la fetta con il campo `slice`. Il gate su GitHub accetta questa PR solo se il blocco dichiara proprio quella sotto-issue e quella madre, se la sotto-issue è un'issue aperta e se GitHub dice che è una sotto-issue della madre. Altrimenti è rosso: `slice_mismatch` se il blocco dichiara un'altra fetta, `closes_mismatch` se non ne dichiara nessuna (la regola di sempre: `Closes` deve chiudere l'issue del ramo), `slice_not_child` se GitHub non dà la sotto-issue figlia della madre, `issue_invalid` se la sotto-issue o la madre è chiusa. Etichette, livello minimo e deroghe restano quelli della madre.

Serve il gate della versione 0.3.0: dopo l'aggiornamento del plugin lancia `/tollgate:init --update` in ogni repo (vedi [emergenze e aggiornamenti](emergenze-e-aggiornamenti.md)). Se il gate del ramo predefinito è a un'altra versione, `finish open-pr` lo dice prima di aprire la PR: `il gate su origin/<ramo> è alla versione <v>, il plugin alla 0.3.0: lancia /tollgate:init --update`.

`finish open-pr` aspetta solo ciò che sta ancora arrivando. Se la sotto-issue della fetta 1, o il suo collegamento alla madre, è ancora in coda, rifiuta: ``la sotto-issue della fetta 1 non è ancora su GitHub: lancia /tollgate:board sync e riprova; se GitHub non risponde, `board token remove` spegne la coda e la PR chiuderà l'issue #<N>``. Negli altri casi senza la sotto-issue pronta la PR chiude la madre, come prima della 0.3.0, e tra gli avvisi della PR c'è `sotto-issue della fetta 1 non disponibile: la PR chiude l'issue #<N>`. Succede con le bacheche spente in quel momento, con un repo di un altro account, quando la sotto-issue della fetta 1 non è stata creata o il suo collegamento è stato abbandonato. Se i dati delle fette del lavoro sono illeggibili nel DB locale, l'avviso è invece `dati delle fette illeggibili nello stato locale: la PR chiude l'issue #<N>`, anche per una fetta dalla 2 in poi. Il bersaglio si ricalcola a ogni `open-pr`, anche in aggiornamento: se togli il token dopo aver aperto la PR, il suo aggiornamento passa a `Closes #<N>`.

### Le altre fette

Dopo il merge della fetta 1 avvii ogni altra fetta sulla sua sotto-issue, con il comando che `approve spec` ti ha dato: `/tollgate:start #<sotto-issue> --spec <percorso della spec>`. Il ramo è `tg/<sotto-issue>-…` e la PR chiude la sotto-issue, come un lavoro normale; quando `start` ha riconosciuto la fetta, il blocco JSON della PR la dichiara con il campo `slice`, che il gate qui non controlla. Con le bacheche accese, `start` riconosce la fetta da GitHub e non dallo stato del computer, quindi funziona anche su un altro computer: legge la riga `tollgate: fetta k/n di #N` dell'issue, controlla che l'abbia scritta il proprietario del repo e che GitHub elenchi l'issue tra le sotto-issue della madre. Poi controlla le dipendenze della fetta, lette dalla spec sul ramo predefinito: una dipendenza è unita quando la sua sotto-issue è chiusa.

`start` rifiuta, con il motivo:

- una dipendenza non ancora unita: `la fetta k dipende dalla fetta j (#<Sj>), non ancora unita: avviala dopo il merge della fetta j`;
- l'issue della fetta 1: `la fetta 1 è il lavoro #<N>: riprendilo con /tollgate:start #<N>`;
- un'issue che dice di essere una fetta ma che GitHub non elenca tra le sotto-issue della madre (per esempio un collegamento abbandonato, o un doppione): il messaggio dice di lanciare `/tollgate:board retry` e poi `/tollgate:board sync` dalla cartella del repo, oppure di collegarla a mano su GitHub sotto la madre, e di chiuderla se è un doppione;
- GitHub che non risponde.

`start` avvisa e va avanti senza controllare le dipendenze quando l'issue non ha la riga delle fette (un'issue creata a mano, o una spec approvata prima della 0.3.0), quando la riga non l'ha scritta il proprietario del repo, quando la madre non ha sotto-issue di tollgate, quando la spec non si legge per le dipendenze e quando manca la sotto-issue di una dipendenza. Con le bacheche spente non legge niente e lo dice: `bacheche spente: dipendenze non controllate`.

Un lavoro partito come fetta non crea altre sotto-issue. Se riapprovi la spec da una fetta, `approve spec` lo dice: `questo lavoro è la fetta k di #<N>: le fette nuove le pianifica la madre #<N> con una nuova approvazione`. Un lavoro partito come fetta che GitHub non ha riconosciuto dice `questo lavoro è partito come fetta: tollgate non crea sotto-issue`, con la proposta a testo.

### La madre chiusa da tollgate

La madre resta aperta finché tutte le fette non sono unite, e la chiude tollgate. Dopo il merge di una fetta, quando tollgate lo vede (con `/tollgate:start` in ripresa, `finish check`, `finish open-pr` o `/tollgate:sync` di quel lavoro), il primo hook del repo o `board sync` mette in coda la chiusura della madre. Lo svuotamento allora:

- non fa niente se la madre è già chiusa;
- se la sotto-issue della fetta unita è ancora aperta, riprova più tardi: GitHub chiude l'issue di `Closes` qualche istante dopo il merge;
- conta le sotto-issue della madre create da tollgate (con il suo marcatore e con il login del `gh` dell'agente come autore): se sono almeno n e sono tutte chiuse, chiude la madre come completata; altrimenti non fa niente, e la chiude il merge di una fetta che viene dopo.

Ogni fetta unita mette in coda la sua chiusura, in qualunque ordine le unisci: la chiude la prima che trova tutte le sotto-issue chiuse. I casi in cui la madre resta aperta e va chiusa a mano sono in [limiti](limiti.md#la-madre-di-un-lavoro-a-fette-può-restare-aperta).

### Una spec cambiata dopo l'approvazione

Una nuova `approve spec` sul lavoro madre unisce il piano per numero di fetta:

- le fette già create tengono la loro sotto-issue, anche se il loro titolo nella spec è cambiato: su GitHub resta il titolo vecchio;
- le fette nuove si creano;
- le fette oltre il nuovo n restano su GitHub e il messaggio le elenca: `fetta k tolta: la sotto-issue #<Sk> resta aperta, chiudila tu se non serve`. Finché resta aperta, la madre non si chiude. Se la sotto-issue di una fetta tolta è ancora in coda, tollgate la crea lo stesso ma non la collega alla madre: la trovi fra le issue aperte del repo e la chiudi tu;
- le dipendenze nuove si aggiungono; quelle tolte restano su GitHub finché non le togli tu.

### Le schede delle fette

Con la bacheca del repo accesa (`[board] project_board`), ogni sotto-issue dalla fetta 2 in poi, appena è collegata alla madre, riceve la sua scheda nella colonna `Da fare`. Quando avvii quella fetta, la scheda è la stessa (è la stessa issue) e prende i valori del lavoro. La fetta 1 non diventa mai un lavoro a sé: la sua scheda segue la colonna della madre, `Fatto` compreso. Sulla bacheca principale il campo `Fette` conta le sotto-issue chiuse sul totale.

Ogni fetta costa almeno due scritte (la sotto-issue e il collegamento), più una per ogni dipendenza e, con la bacheca del repo, quelle della sua scheda; la scheda della fetta 1 costa una scritta in più a ogni cambio di colonna della madre. Con 100 fette sono qualche centinaio di scritte: la coda le manda una alla volta, almeno un secondo l'una dall'altra.

### Doppioni e fette fatte a mano

- **L'issue doppia** (vedi [Un limite di GitHub: l'issue doppia](#un-limite-di-github-lissue-doppia)). Una sotto-issue creata due volte resta un'issue in più, visibile e non collegata alla madre: non conta per la chiusura della madre né per le dipendenze. Chiudila a mano.
- **Due sotto-issue per la stessa fetta**, per esempio un doppione collegato a mano alla madre: per le dipendenze vale quella col numero più basso, e `start` rifiuta l'altra come non elencata, dicendo di chiuderla se è un doppione.
- **Una sotto-issue scritta a mano** con la riga `tollgate: fetta k/n di #N`, dal proprietario del repo, conta per le dipendenze (scritta da un altro non conta), ma non per la chiusura della madre, che guarda solo le sotto-issue con il marcatore di tollgate.
- **Un'issue chiusa a mano** conta come unita: `start` lascia partire le fette che ne dipendono.

### Più computer

`/tollgate:adopt` riconosce le fette da GitHub come `start`: un'issue che è una fetta diventa un lavoro fetta; un'issue che ha sotto-issue di tollgate diventa un lavoro madre, con il piano ricostruito da GitHub (le fette riconosciute, le dipendenze dalla spec del lavoro se c'è). Le dipendenze già su GitHub restano e quelle mancanti non si aggiungono; una fetta che su GitHub non c'è non la crea nessuno da sé. Con le bacheche spente `adopt` non legge niente.

## Gli avvisi

Quando un lavoro aspetta te, tollgate te lo fa sapere in due modi: assegna a te l'issue del lavoro su GitHub e, se hai attivato Telegram, ti manda un messaggio dopo 2 minuti. Un lavoro aspetta te quando sulla bacheca andrebbe in `Aspetta te`: una domanda senza risposta, un blocco aperto, un comando fermato in attesa del tuo sì, il piano da approvare, una PR da unire. Vale anche per i lavori piccoli, che non hanno la scheda.

### L'issue assegnata

All'inizio di un'attesa tollgate assegna l'issue del lavoro al tuo login, quello del `gh` che usa l'agente. Quando l'attesa finisce, l'issue torna com'era: se prima non eri assegnato, tollgate ti toglie; se eri già assegnato da te, resti. Per saperlo, tollgate guarda gli assegnati prima di scrivere e se lo ricorda. Il segnale sulla bacheca parte subito, anche senza Telegram: l'assegnazione e la colonna della scheda non aspettano i 2 minuti (con la coda ferma aspettano che riparta).

Ogni cosa nuova che aspetta te è un'attesa nuova: una domanda dopo l'altra fa partire un avviso su Telegram per ciascuna, ognuno dopo i suoi 2 minuti, mentre l'issue resta assegnata. Il prezzo:

- ogni attesa che finisce con il turno di nuovo all'agente aggiunge alla storia dell'issue due eventi che vede chiunque vede il repo («assegnato» e «tolto»): decine, per un lavoro con molte domande;
- se durante un'attesa ti togli a mano e ti riassegni prima che finisca, alla fine tollgate ti toglie lo stesso;
- se l'assegnazione resta ferma dietro una scrittura della scheda fallita (le voci dello stesso lavoro partono in ordine), il segnale aspetta il nuovo tentativo di quella scrittura;
- una scrittura in più della scheda del repo per ogni assegnazione (il campo `Aspettano te`).

### L'avviso su Telegram dopo 2 minuti

Con Telegram attivo (vedi [Telegram](#telegram)), all'inizio di un'attesa tollgate prepara un messaggio e lo manda dopo 2 minuti, fra 2 minuti e 2 minuti e 5 secondi. Se nel frattempo l'attesa è finita (hai risposto, hai approvato, il lavoro si è chiuso), il messaggio non parte. Una cosa nuova in attesa prima della partenza fa ricominciare i 2 minuti.

Il messaggio lo manda un processo a parte, `board notify-wait`, che parte da solo alla fine di un hook: non è un comando da lanciare a mano. Resta acceso solo finché c'è un avviso in partenza nei prossimi 10 minuti; poi esce. Dopo un'ora lascia il posto a un altro processo, se c'è ancora un avviso in arrivo. Non usa i blocchi di GitHub: un token rifiutato, `gh` non autenticato o un limite di frequenza fermano la coda delle bacheche, non gli avvisi.

All'avvio della sessione, la riga delle bacheche dice anche gli avvisi che non sono partiti per un errore (vedi [Cosa dice l'avvio di sessione](#cosa-dice-lavvio-di-sessione)).

### Quando l'avviso non parte, o parte due volte

- **Computer spento o sospeso.** Un avviso che non è partito entro 30 minuti dalla sua ora non parte più: dopo, non serve.
- **Telegram non risponde.** L'avviso riprova con le attese della coda: dopo 60 secondi, poi dopo 5 minuti; il tentativo dopo cadrebbe oltre i 30 minuti, e allora non parte più. Se Telegram lo rifiuta tre volte (per esempio hai bloccato il bot), l'avviso è abbandonato e l'avvio di sessione lo dice.
- **Un avviso doppio, raro.** Se Telegram riceve il messaggio ma la risposta non arriva in tempo, il tentativo dopo lo rimanda: ti arrivano due messaggi uguali.
- **Il database di tollgate non si scrive.** Se dopo l'invio tollgate non riesce a segnarlo come mandato, ogni nuova partenza del processo degli avvisi può mandare un avviso in più, per al più 30 minuti.
- **Un guasto breve del database proprio all'ora dell'avviso.** Dopo qualche passo fallito di fila il processo degli avvisi si ferma, e riparte solo al primo hook dopo: se non torni al computer, puoi perdere l'avviso.
- **Una domanda chiusa con Esc** resta un'attesa finché il lavoro non riceve un atto o una sessione nuova: l'avviso parte anche se sei alla tastiera.
- **Un comando fermato in attesa del tuo sì.** Se rispondi solo in chat senza approvare, o se dopo lo stop Claude scrive solo testo o fa solo letture, l'attesa resta aperta: la tua risposta da sola non chiude l'attesa, l'issue resta assegnata e l'avviso può partire lo stesso dopo 2 minuti. L'attesa la chiude il primo comando o atto di Claude dopo (un comando Bash, una modifica, un subagente, una domanda), oppure il tuo sì. Se il comando fermato l'ha lanciato un subagente, l'attesa dura finché il coordinatore non riprende, di norma alla fine del subagente: l'avviso può partire anche se il subagente nel frattempo è andato avanti. La notifica di fine di un subagente in background non chiude l'attesa: la chiude il comando o atto dopo del coordinatore.
- **Un altro comando nello stesso messaggio.** Claude lancia spesso più comandi insieme. Se nello stesso messaggio, accanto al comando fermato, Claude ha lanciato anche un altro comando, la fine di quell'altro può chiudere subito l'attesa: la scheda non resta in `Aspetta te`, l'issue non resta assegnata e l'avviso non parte, anche se serve ancora il tuo sì. I comandi lanciati insieme non hanno un ordine certo, e tollgate non distingue quello lanciato prima del tuo sì da quello lanciato dopo.
- **Telegram acceso a metà di un'attesa.** L'avviso si prepara all'inizio dell'attesa: se attivi Telegram dopo, quell'attesa non ti avvisa; la prossima sì.

Nessun avviso, né assegnazione, senza il token delle bacheche, o in un repo con le bacheche spente (`[board] enabled = false`). Con `project_board = false` assegnazione e avvisi restano: si spegne solo la bacheca del repo. Un `[board] enabled = false` messo dopo l'inizio di un'attesa non ferma l'avviso già in coda: parte lo stesso, come le altre voci già in coda (vedi [Spegnere](#spegnere)).

## Telegram

Gli avvisi su Telegram sono facoltativi: senza, tollgate funziona come prima e l'issue assegnata resta il segnale. Servono un bot di Telegram tuo, la sua chiave e la chat in cui ti scrive. Fai un passo per volta.

### Come si attiva

1. Su Telegram apri la chat con @BotFather e crea un bot nuovo solo per tollgate con `/newbot`: ti chiede un nome e un nome utente, poi ti dà la chiave. Un bot che usa già un altro programma non va bene (vedi sotto).
2. In un **tuo terminale** (non nella chat di Claude), nella cartella di un tuo progetto con tollgate, lancia `<programma> board telegram set`. Incolla la chiave e premi Invio: non si vede mentre la incolli. Deve dire `chiave del bot salvata`.
3. Su Telegram manda al tuo bot un messaggio qualunque, per esempio «ciao», **subito prima** del passo 4.
4. Nel terminale lancia `<programma> board telegram chat`. Ti mostra il nome della chat e il tuo ultimo messaggio: se sono i tuoi scrivi `sì` (va bene anche `si`). Guarda subito il telefono: arriva `tollgate: avvisi attivi`. Se non arriva, lancia `<programma> board telegram remove` e ricomincia dal passo 2.
5. Lancia `<programma> board telegram status`: deve dire `avvisi Telegram: attivi`.

Non incollare mai la chiave nella chat di Claude. Se succede, crea con @BotFather un bot nuovo (o revoca la chiave del vecchio e fattene dare una nuova) e rifai i passi 2-5.

Su un altro computer rifai i passi 2-5: i file stanno su ogni computer, e il bot può essere lo stesso.

### Cosa contiene il messaggio

Una frase fissa e il link all'issue del lavoro:

- `tollgate: aspetta una tua decisione: https://github.com/<proprietario>/<repo>/issues/<n>` quando qualcosa aspetta una tua scelta (una domanda, un blocco, un comando da approvare);
- `tollgate: tocca a te: https://github.com/<proprietario>/<repo>/issues/<n>` quando il passo dopo è tuo (il piano da approvare, la PR da unire).

Il link contiene il nome del tuo account e il nome del repo, anche di un repo privato: li vede Telegram e chiunque legge quella chat. Il titolo dell'issue e il resto del lavoro non escono. Il testo passa dallo stesso filtro delle scritte verso GitHub, ma il nome dell'account e del repo passano sempre, dentro il link: anche un repo il cui nome contiene come parola il tuo nome utente o il nome del computer riceve gli avvisi, con quel nome nel link. Il resto del testo è fisso; se il filtro lo rifiuta tre volte, l'avviso conta tra quelli non mandati.

### Come si controlla e come si toglie

`<programma> board telegram status` stampa una riga ed esce con 0 solo se gli avvisi sono attivi:

- `avvisi Telegram: attivi`
- `avvisi Telegram: spenti (manca la chiave del bot)`
- `avvisi Telegram: spenti (manca la chat): <programma> board telegram chat`
- `avvisi Telegram: spenti (manca il token delle bacheche): <programma> board token set`
- `avvisi Telegram: spenti (token delle bacheche non sicuro): <programma> board token status`
- `avvisi Telegram: non sicuri (<motivo>)`, con gli stessi motivi del token (`symlink`, `mode`…)

Senza il token delle bacheche nessun avviso parte, anche con la chiave e la chat a posto: per questo la riga lo dice.

Con `non sicuri (<motivo>)` il file della chiave o quello della chat, o la loro cartella, hanno una forma o dei permessi sbagliati: con `symlink` o `mode` lancia `<programma> board telegram remove` e rifai i passi 2-5, che riscrivono i file come servono; con `not_file` (una cartella al posto del file), `owner`, `dir` o `dir_mode` sistema prima il percorso a mano (la cartella è quella del token: `board token status` dice se anche lei ha un problema). Il comando guarda solo i file, non li apre e non usa la rete.

`<programma> board telegram remove` chiede conferma (scrivi `sì` o `si`) e cancella la chiave e la chat. Gli avvisi già in coda non partono più.

### I casi rari

- **Il bot lo usa già un altro programma.** `board telegram chat` legge gli ultimi messaggi arrivati al bot. Se un altro programma li legge prima, o li riceve in un altro modo, tollgate non ne vede nessuno e dice sempre «scrivi un messaggio al tuo bot», oppure dice che la chat non si legge. Crea con @BotFather un bot nuovo solo per tollgate e ricomincia dal passo 2.
- **Al bot ha scritto qualcun altro.** `board telegram chat` lo rifiuta: «al bot ha scritto anche qualcun altro». Anche qui, un bot nuovo solo per tollgate.
- **Un proxy.** tollgate parla con Telegram solo in HTTPS, a `api.telegram.org`, senza proxy e senza seguire rinvii: con un proxy obbligatorio gli avvisi non partono.

### La chiave del bot e la chat: che cosa protegge la protezione

La chiave e la chat stanno in due file accanto al token delle bacheche, nella stessa cartella `~/.config/tollgate/`: la chiave in `~/.config/tollgate/tollgate-telegram-key`, la chat in `~/.config/tollgate/tollgate-telegram-chat`, con i permessi 0600. La chiave è nell'indirizzo di ogni chiamata a Telegram (è così che Telegram la vuole): tollgate non la scrive mai in un errore, in un registro o in un messaggio. Chi prende la chiave può mandare messaggi a nome del tuo bot e leggere quelli che riceve; con la chiave e la chat può scriverti a nome del bot.

La protezione è la stessa del token e non è una cassaforte: dove tollgate è attivo ferma il modello quando nomina i due file o la loro cartella, non chi cerca un'altra strada (l'elenco è in [Il file del token](#il-file-del-token-che-cosa-ferma-la-protezione-e-che-cosa-no)). La difesa vera sono i permessi 0600, e il rimedio se la chiave esce è creare un bot nuovo, o revocare la chiave, con @BotFather.

## Più computer e l'allineamento

### Chi possiede un lavoro

Ogni computer ha il suo stato di tollgate. Un lavoro lo possiede il computer che l'ha avviato o adottato per ultimo (`/tollgate:start` o `/tollgate:adopt`). Sulla scheda il campo `Macchina` dice quale, con un codice di otto caratteri scelto a caso da ogni computer; `board status` stampa il suo come `questa macchina: <id>`. Il nome del computer non esce mai.

Quando avvii o adotti un lavoro, tollgate rimette in coda la scheda intera con il tuo `Macchina` e poi controlla la bacheca (l'allineamento qui sotto): quel controllo parte dopo la scheda nuova, quindi lì trova il tuo codice. Se invece l'allineamento di un computer trova sulla scheda il codice di un altro, quel computer cede, anche se non l'aveva mai avviato o adottato: smette di scrivere la scheda, di assegnare l'issue e di mandare avvisi per quel lavoro, e lo segnala come `other_machine`. Il vecchio computer se ne accorge solo al suo prossimo allineamento: per farlo smettere subito, lancia lì `<programma> board align` dalla cartella del repo. Per riprendere il lavoro su un computer che ha ceduto, rilancia lì `/tollgate:start` per quel lavoro (o adottalo).

Un lavoro aperto prima dell'aggiornamento resta senza `Macchina` finché non lo avvii o non lo adotti; lo stesso vale per un lavoro avviato con le bacheche spente. Due computer con quel lavoro si scrivono sopra la scheda come prima solo finché nessuno dei due l'ha avviato o adottato dopo l'aggiornamento e con le bacheche accese: quando uno lo fa, l'altro cede al suo prossimo allineamento. `Macchina` vuota non è una differenza.

Il prezzo:

- con lo stesso lavoro aperto davvero su due computer, i due si scrivono sopra la scheda finché sul computer che non lo possiede non lanci `board align`;
- se un computer assegna l'issue all'inizio di un'attesa e poi continui il lavoro sull'altro, il primo non la toglie più: l'issue resta assegnata finché non ti togli a mano;
- una differenza si vede al primo svuotamento dopo l'avvio, non prima.

### L'allineamento

L'allineamento confronta la bacheca con ciò che tollgate sa del lavoro. Legge l'issue, la bacheca del repo (senza crearla) e la scheda, e non scrive niente da sé: dice solo dei codici. Parte da solo quando avvii o adotti un lavoro, e con `board align` per tutti i lavori aperti del repo (vedi [`board align`](#board-align)). Rifà il controllo anche se dall'ultima volta non è cambiato niente sulla macchina: serve proprio quando è cambiato GitHub.

| Codice | Cosa vuol dire | Cosa fa tollgate |
|---|---|---|
| `card_missing` | la scheda del lavoro non c'è sulla bacheca del repo | sistemata: rimette la scheda |
| `status_moved` | la scheda è in un'altra colonna (spostata a mano) | sistemata: la rimette nella sua colonna |
| `board_missing` | la bacheca del repo non c'è (per esempio è stata cancellata) | sistemata: la ricrea con la scheda |
| `issue_closed` | l'issue è chiusa su GitHub ma il lavoro è aperto | da guardare: non tocca niente |
| `other_machine` | `Macchina` dice un altro computer | da guardare: questo computer cede, e non sistema niente |
| `duplicate_board` | ci sono due bacheche del repo | da guardare: la doppia si cancella a mano |

«Sistemata» vuol dire che rimette in coda tutte le scritture della scheda, anche quelle abbandonate, e le manda nello stesso svuotamento. Le differenze da guardare restano in `board status` (`bacheche: #<n>: <codice>, da guardare`) e nella riga d'avvio della sessione: `board status` le elenca soltanto. Sparisce una riga quando un altro allineamento (`board align`, o l'avvio o l'adozione del lavoro) non trova più quella differenza, oppure alla chiusura del lavoro. Cosa fare:

- `issue_closed`: se l'issue è stata chiusa per sbaglio, riapri l'issue su GitHub; se il lavoro è finito davvero, chiudi il lavoro con tollgate. Poi `board align`, se il lavoro resta aperto;
- `other_machine`: niente, se il lavoro ora lo fai sull'altro computer; se lo vuoi riprendere qui, rilancia `/tollgate:start` per quel lavoro (o adottalo), che toglie la differenza;
- `duplicate_board`: delle bacheche doppie del repo cancella quella col numero più alto (o quelle, se sono più di due), a mano su GitHub: tollgate usa quella col numero più basso. Poi `board align`.

`Macchina` vuota non è una differenza, e un lavoro che questo computer non conosce non si guarda.

## Accendere e spegnere

### La prima volta

Dopo l'aggiornamento del plugin, se il token è già nel suo file, le bacheche partono da sole: al primo hook in un repo attivo del tuo account, con o senza un lavoro aperto, tollgate mette in coda la scheda del repo, e lo svuotamento crea (o adotta) la bacheca principale. La bacheca del repo nasce con la prima scheda di un lavoro medio o grande. I lavori già aperti ricevono la scheda al primo hook; quelli già chiusi no.

I documenti con cui tollgate chiede a GitHub di toccare le bacheche sono nuovi: dove c'era, copiano un documento già visto da GitHub in una prova, ma insieme non sono mai stati provati su GitHub vero. Per questo la prima volta è anche la prima prova vera: il tuo uso. Se un documento è sbagliato, le voci restano da riprovare o vengono abbandonate, e `board status` lo mostra, finché una versione di tollgate non lo corregge. Le scritture che cambiano qualcosa che esiste già toccano solo i Project con i due titoli di tollgate.

Se vuoi tenere spento qualche repo, decidilo prima di aggiornare il plugin: metti la riga qui sotto nel `tollgate.toml` di quei repo, uniscila sul ramo predefinito e mandala a GitHub, poi aggiorna. Se in quel repo c'è un lavoro già aperto, la riga non basta: quel lavoro legge la configurazione dalla sua base, dove le bacheche sono ancora accese, e i suoi hook aggiornano tutto il repo (anche la scheda del repo e le schede degli altri lavori). Per tenerlo spento del tutto, chiudi prima quei lavori, oppure togli il token con `board token remove` finché non sono chiusi.

### Spegnere

Due interruttori:

- **Tutto, subito, sulla tua macchina**: `<programma> board token remove`, dal tuo terminale. Spegne le bacheche su tutti i repo. Le voci in coda restano ferme: senza token non parte niente.
- **Un repo solo**: nel `tollgate.toml` del repo

  ```toml
  [board]
  enabled = false
  ```

  unito sul ramo predefinito e mandato a GitHub. Vale per i lavori che partono dopo, non per i lavori già aperti: ognuno legge la configurazione dalla sua base. La configurazione che vale è quella del lavoro che fa scattare l'aggiornamento (senza un lavoro, quella del ramo predefinito), quindi `enabled = false` vale del tutto quando i lavori aperti prima sono chiusi. Le voci già in coda partono lo stesso.

Non c'è un interruttore locale per un repo solo: per spegnere un repo subito si spegne tutto con `board token remove`.

`enabled = true` è il valore predefinito. Senza token la coda è comunque spenta, quindi non serve cambiare niente se le bacheche non ti interessano.

La bacheca del repo ha un interruttore suo:

```toml
[board]
project_board = false
```

Con `false` le schede dei lavori non partono più; la scheda del repo sulla bacheca principale resta, e `Fette` guarda solo ciò che è rimasto sulla bacheca del repo (`—` se non c'è). Le schede già sulla bacheca del repo restano com'erano. Vale come `enabled`: dalla base del lavoro, e dal ramo predefinito per i lavori nuovi. Tutte e due le chiavi vogliono `true` o `false`: un altro valore è un errore di configurazione.

## La coda

tollgate non scrive mai su GitHub mentre lavori. Ogni scritta va prima in una coda, nel database locale della macchina. Poi un processo a parte la svuota.

Lo svuotamento parte da solo alla fine di ogni hook (i controlli che Claude Code fa girare prima e dopo ogni azione) di un repo attivo, al più una volta ogni 30 secondi; subito, senza aspettare i 30 secondi, quando cambia una colonna di una scheda o la `Fase` della scheda del repo. Parte solo se il token c'è ed è leggibile, se almeno una voce è pronta e se la coda non è ferma. Un comando che lanci tu dal terminale non lo avvia: parte al primo hook dopo, oppure con `board sync`. Con tollgate spento (`/tollgate:off`) gli hook non avviano lo svuotamento: le voci restano in coda e le manda `board sync`.

Le voci dello stesso lavoro partono in ordine. Se una fallisce, le altre del suo lavoro aspettano; gli altri lavori no.

### Quando una scritta fallisce

Una voce che fallisce aspetta e poi riprova. Le attese crescono: 60 secondi, 5 minuti, 30 minuti, 2 ore, 6 ore, poi 24 ore per ogni tentativo dopo. Dopo 8 tentativi falliti la voce è abbandonata. Se l'ultimo errore è un rifiuto di GitHub (la scritta non è valida), basta il terzo tentativo fallito. Con `<programma> board retry` le voci abbandonate tornano in attesa.

Tre casi fermano tutta la coda, senza contare tentativi:

- **Token rifiutato**: GitHub non accetta il token delle bacheche. Lo sbloccano `board token set`, `board token remove` e un `board sync` che riesce a mandare almeno una voce.
- **gh non autenticato**: il `gh` dell'agente non ha un login valido. Rifai il login con `gh auth login`, poi lancia `board sync`: solo un `board sync` che manda almeno una voce toglie questo blocco.
- **Limite di frequenza**: GitHub chiede di rallentare. La coda si ferma per un po' (al più un'ora) e riparte da sola.

Se `board sync` non ha nessuna voce da mandare, il blocco resta: lo toglie il primo `board sync` che ne manda una.

### Cosa dice l'avvio di sessione

All'avvio di una sessione, dove tollgate è attivo, tollgate dà a Claude una riga sulle bacheche solo quando serve una tua mossa; Claude te la riferisce:

- `tollgate: bacheche: 2 scritte abbandonate: <programma> board status`
- `tollgate: bacheche: coda ferma: token rifiutato: <programma> board token set`
- `tollgate: bacheche: coda ferma: gh non autenticato: gh auth login`
- `tollgate: bacheche: coda ferma: token non sicuro: <programma> board token status` (il comando ti dice il motivo)

- `tollgate: bacheche: 1 avviso Telegram non mandato: <programma> board telegram status` (con più avvisi: `tollgate: bacheche: <n> avvisi Telegram non mandati: <programma> board telegram status`): avvisi abbandonati dopo un errore vero, mai quelli saltati perché l'attesa era finita o erano passati i 30 minuti. Un avviso non mandato resta nel conto finché il suo lavoro è aperto, e sparisce alla chiusura del suo lavoro;
- `tollgate: bacheche: <n> differenze da guardare: <programma> board status` (una sola: `tollgate: bacheche: 1 differenza da guardare: <programma> board status`): le differenze dell'allineamento da guardare tu (vedi [L'allineamento](#lallineamento)), una per codice. Cosa fare per ciascuna è in [L'allineamento](#lallineamento): `board status` le elenca soltanto.

Se ci sono più cose, stanno nella stessa riga, separate da una virgola, con il rimedio della più grave (prima la coda ferma, poi gli avvisi, poi `board status`): `tollgate: bacheche: 2 scritte abbandonate, coda ferma: token rifiutato: <programma> board token set`, oppure `tollgate: bacheche: <n> avvisi Telegram non mandati, <n> differenze da guardare: <programma> board telegram status`.

`coda ferma: token non sicuro` all'avvio e `coda spenta: token delle bacheche non sicuro` in `board status` sono la stessa cosa: il file del token non è protetto come deve, e la coda non parte finché non lo sistemi.

Un limite di frequenza non si mostra, perché passa da solo. Un token assente non si mostra, perché è la scelta di chi non usa le bacheche. La riga c'è anche in una sessione che non è legata a un lavoro, e sta dentro il limite di 10 righe dell'avvio: se c'è, il checkpoint mostra una riga in meno.

## I comandi `board`

Li lanci tu dal terminale. Sono comandi del coordinatore (la sessione principale di Claude, quella con cui parli): un subagente non li lancia.

### `board status`

Stampa quattro righe sulla coda, poi le righe delle bacheche se ce ne sono, poi due righe sempre (il computer e gli avvisi), poi gli avvisi non mandati e le differenze da guardare se ce ne sono. Esce sempre con 0. La prima è una di queste:

- `bacheche: coda attiva`
- `bacheche: coda spenta: token delle bacheche assente`
- `bacheche: coda spenta: token delle bacheche non sicuro: <programma> board token status`
- `bacheche: coda ferma: token rifiutato: <programma> board token set`
- `bacheche: coda ferma: gh non autenticato: gh auth login`
- `bacheche: limite di frequenza di GitHub, coda ferma fino a <ora>`

Poi:

- `voci in attesa: <n> (da mandare adesso: <m>)` con la coda attiva, oppure solo `voci in attesa: <n>` con la coda ferma o spenta;
- `voci abbandonate: <k>`, e se sono più di zero `: per rimetterle in attesa <programma> board retry`;
- `ultima scritta: <ora>` oppure `ultima scritta: nessuna` (le voci chiuse senza invio per un repo di un altro account non contano).

Poi, se ci sono, le righe delle bacheche, spiegate in [Le due bacheche](#le-due-bacheche):

- `bacheche: <repo>: <n> scritte rifiutate dal filtro (<codici>)` (una sola: `1 scritta rifiutata dal filtro`);
- `bacheche: <repo>: repo di un altro account, niente scritte: se adesso è tuo <programma> board retry`;
- `bacheche: <n> Project «tollgate» in più (doppioni, da cancellare a mano: tollgate usa quello col numero più basso)`;
- `bacheche: <repo>: <n> schede del repo in più sulla bacheca «tollgate» (doppioni, da cancellare a mano)` (una sola: `1 scheda del repo in più`).

Poi sempre:

- `questa macchina: <id>`: il codice di questo computer, quello che scrive in `Macchina` (vedi [Più computer e l'allineamento](#più-computer-e-lallineamento));
- la riga di `board telegram status` (vedi [Come si controlla e come si toglie](#come-si-controlla-e-come-si-toglie)).

E, se ci sono:

- `avvisi Telegram non mandati: <n>: <programma> board telegram status`;
- `bacheche: #<n>: <codice>, da guardare`, una per ogni differenza da guardare di un lavoro aperto (il numero è quello dell'issue).

Le voci degli avvisi su Telegram non contano in `voci in attesa` e `voci abbandonate`, che sono solo le scritte verso GitHub.

Con `--json` stampa gli stessi dati della coda in JSON, senza queste righe, gli stessi del campo `queue` della fotografia ([gestionale](gestionale.md)).

`coda attiva` non vuol dire che il token funziona. `board status` guarda solo se il file c'è ed è protetto, non lo apre. Se il file c'è ma il contenuto non è un token valido (per esempio è vuoto), `board status` dice comunque `coda attiva`. Lo dicono `board sync`, con `token delle bacheche: non leggibile`, e `board token check`. Se le voci non partono, prova `board sync` o `board token check`.

### `board sync`

Manda subito le voci in coda, senza aspettare le attese. Usa la rete.

- Senza token, o con un token non sicuro, scrive `token delle bacheche: assente` o `token delle bacheche: non sicuro (<motivo>)` ed esce con 1, senza toccare lo stato.
- Con il token presente ma non leggibile scrive `token delle bacheche: non leggibile` ed esce con 1, senza toccare lo stato.
- Se un altro svuotamento è già in corso: `bacheche: svuotamento già in corso`, ed esce con 0.
- Altrimenti: `bacheche: <n> scritte, <m> da riprovare, <k> abbandonate, <p> in attesa`, ed esce con 0. Le voci «in attesa» comprendono anche quelle «da riprovare»: i due numeri non si sommano. Le abbandonate comprendono le voci fermate dal filtro (vedi sotto).
- Se alla fine la coda resta ferma, scrive in più la stessa riga di `board status` (`coda ferma: …` o `limite di frequenza …`) ed esce con 1.

`board sync` ignora le attese, con due eccezioni. Un limite di frequenza non ancora scaduto si rispetta. E una creazione fallita per un guasto passeggero di GitHub (un errore del server, un tempo scaduto) aspetta almeno 60 secondi prima del tentativo dopo: se vedi tre zeri e qualche voce in attesa subito dopo un errore del server, aspetta un minuto e rilancia.

Dopo `gh auth login` o `board token set`, `board sync` riprova subito.

Lanciato dalla cartella di un repo, `board sync` fa anche avanzare le fette dei lavori grandi di quel repo (vedi [Le fette di un lavoro grande](#le-fette-di-un-lavoro-grande)): mette in coda ciò che manca, svuota, e se dopo lo svuotamento ci sono numeri nuovi da collegare mette in coda anche quelli e svuota di nuovo, al più tre svuotamenti. La riga finale è una sola, con i conti sommati. Se le fette non avanzano per un errore, lo dice in più con `bacheche: fette non avanzate: <motivo>`. Fuori da un repo svuota soltanto, e dice perché su una riga a parte (per esempio `bacheche: la cartella corrente non è in un repo con il remote origin`).

### `board retry`

`<programma> board retry` rimette in attesa tutte le voci abbandonate, e toglie il segno ai repo di altri account rimettendo in attesa le loro voci chiuse senza invio; `board retry --id N` solo la voce `N`. Stampa `bacheche: 1 voce rimessa in attesa` o `bacheche: <n> voci rimesse in attesa` ed esce con 0. Con un `--id` che non è abbandonato né chiuso per un repo di altri, o che non esiste: `bacheche: la voce N non è abbandonata né chiusa per un repo di altri, o non esiste`, ed esce con 1.

Senza `--id` rimette in attesa solo le scritte verso GitHub, non gli avvisi su Telegram: un avviso non mandato non serve più dopo 30 minuti, e rimandarlo dopo direbbe una cosa vecchia. Con `--id` vale per qualunque voce.

### `board align`

`<programma> board align`, lanciato dalla cartella di un repo, allinea tutti i lavori aperti di quel repo (vedi [L'allineamento](#lallineamento)). Per ogni lavoro rimette in coda la scheda (per un lavoro grande anche quella della fetta 1) e il segnale d'attesa (non per un lavoro ceduto a un altro computer), poi l'allineamento, e svuota la coda come `board sync`: usa la rete e dura al più 10 minuti. Non prende i lavori per questo computer: `Macchina` la scrivono solo l'avvio e l'adozione.

Stampa la riga di `board sync` (`bacheche: <n> scritte, <m> da riprovare, <k> abbandonate, <p> in attesa`), poi una riga per ogni differenza trovata da questo comando:

- `bacheche: #<n>: <codice>, sistemata` per `card_missing`, `status_moved` e `board_missing`;
- `bacheche: #<n>: <codice>, da guardare` per `issue_closed`, `other_machine` e `duplicate_board`;
- `bacheche: allineamento: nessuna differenza (<n> lavori)` se non ne trova, ma solo se almeno un allineamento è riuscito in questo comando: senza lavori aperti, o se nessun allineamento è partito, questa riga non esce.

Esce con 0, oppure con 1 in questi casi:

- senza token, o con un token non sicuro o non leggibile: le stesse righe di `board sync`;
- la cartella non è in un repo con il remote `origin`, `origin` non ha un ramo predefinito, o la configurazione del repo non è valida;
- le bacheche sono spente per quel repo: `bacheche: <repo>: bacheche spente per questo repo (<programma> board status)`. Succede con `[board] enabled = false`, per un repo di un altro account e per un repo che non è su github.com;
- un altro svuotamento è già in corso: `bacheche: svuotamento già in corso: le differenze arrivano con quello; rilancia <programma> board align fra poco`;
- un allineamento resta fermo dietro una scrittura della scheda che non è partita (l'allineamento aspetta le scritture della scheda dello stesso lavoro): `bacheche: allineamento non fatto per <n> lavori: una scrittura della scheda è ferma (<programma> board status)`;
- la coda resta ferma: la stessa riga di `board status`.

### `board telegram set`, `chat`, `status`, `remove`

I comandi degli avvisi su Telegram, spiegati in [Telegram](#telegram). `set`, `chat` e `remove` funzionano solo da un terminale vero, come `board token set`: la chiave del bot non passa da una pipe, da un argomento né dalla chat. Nessuno dei quattro stampa la chiave o il numero della chat, e nessuno crea o migra il database di tollgate. Parla con Telegram solo `chat`.

- `board telegram set` chiede la chiave senza mostrarla. Rifiuta un valore vuoto, più lungo di 255 caratteri o che non ha la forma di una chiave di @BotFather (cifre, due punti, poi lettere, cifre, `_` o `-`). Stampa `chiave del bot salvata`.
- `board telegram chat` legge gli ultimi messaggi arrivati al bot e prende l'unica chat privata. Ti mostra, solo sul terminale, il nome della chat, il nome utente e l'ultimo messaggio (senza caratteri di controllo, al più 80 caratteri ciascuno), poi chiede `sì` (o `si`). Salva la chat senza stamparla, stampa `chat salvata` e manda il messaggio di prova `tollgate: avvisi attivi`. Se il messaggio di prova non parte lo dice ed esce con 1: la chat resta salvata, e per riprovare si rilancia `board telegram chat`.
- `board telegram status`: la riga dello stato degli avvisi, senza aprire i file.
- `board telegram remove` chiede `sì` (o `si`) e cancella la chiave e la chat.

### `board drain`

È lo svuotamento che parte da solo dopo gli hook. Non è un comando per te. Non stampa niente; esce con 0, oppure con 1 dopo un errore inatteso, che scrive nel registro degli errori. Con un token presente ma non leggibile non manda niente, scrive nel registro la riga `<ora> ValueError: token delle bacheche non leggibile: rifallo con board token set` (ogni riga del registro comincia con l'ora) ed esce con 0.

### `board notify-wait`

È il processo degli avvisi su Telegram (vedi [L'avviso su Telegram dopo 2 minuti](#lavviso-su-telegram-dopo-2-minuti)): lo avvia da solo la fine di un hook, quando c'è un avviso in partenza nei prossimi 10 minuti. Non è un comando per te. Non stampa niente; un errore inatteso va nel registro degli errori, ripulito come quelli dello svuotamento (mai la chiave, la chat o il token). Esce quando non ci sono più avvisi in arrivo, quando manca il token delle bacheche, dopo un'ora (lasciando il posto a un altro, se serve) o dopo qualche passo fallito di fila.

### Il modello e la rete

Il modello lavora spesso in una sandbox (un ambiente chiuso in cui girano i suoi comandi), senza rete. Se lancia `board sync` lì, la chiamata non arriva a GitHub ma la voce non perde nessun tentativo. Se invece lancia `board drain`, la prima voce perde un tentativo: il guasto di rete chiude lo svuotamento lì, e la voce aspetterà la sua attesa. Le altre voci non si toccano.

### Quali comandi toccano lo stato locale

`board status`, `board retry`, `board notify-wait` (che parte da solo), e `board sync`, `board align` e `board drain` quando il token c'è ed è leggibile, creano il database di tollgate se manca e lo portano alla versione nuova. I comandi `board token …` e `board telegram …` non lo creano e non lo migrano: `board token set` e `board token remove` toccano solo il blocco «token rifiutato», e solo se il database c'è già; i comandi `board telegram …` non lo aprono. `board sync` e `board drain` senza un token leggibile non creano e non migrano il database (`board drain` crea solo la cartella di stato e il suo lucchetto).

### I file nella cartella di stato

- `board-drain.lock`: il lucchetto che impedisce due svuotamenti insieme. Contiene il numero del processo solo mentre lo svuotamento gira; dopo un arresto brusco resta il numero vecchio, e non conta.
- `board-drain.stamp`: l'ora dell'ultimo avvio da un hook (per l'intervallo di 30 secondi).
- `board-notify.lock`, `board-notify.stamp` e `board-notify.exit`: il lucchetto del processo degli avvisi (uno solo per volta, con il suo numero di processo), l'ora del suo ultimo avvio e l'ora della sua ultima uscita. Servono a non avviarne due nello stesso momento.
- `board-errors.log`: una riga per ogni errore inatteso dello svuotamento, del processo degli avvisi e del giro che alla fine degli hook calcola le schede. Ogni riga ha l'ora, il tipo dell'errore e il messaggio ripulito: mai il valore del token, della chiave del bot o della chat, niente caratteri di controllo, al più 500 caratteri. Il file è 0600 e non si svuota da solo: cresce finché non lo cancelli. Un errore normale di GitHub (un rifiuto, un limite) non finisce qui: resta nella coda come classe dell'errore.
- `tmp/`: i file temporanei delle chiamate, 0700, cancellati dopo ogni chiamata.

### Quanto dura uno svuotamento

Lo svuotamento dopo un hook ha un tempo di 120 secondi, `board sync` di 10 minuti; ogni chiamata a GitHub ha al più 20 secondi. Una voce nuova non comincia se non resta abbastanza tempo. Ma una voce che fa molte chiamate di seguito può sforare il tempo, di solito di qualche decina di secondi.

## Cosa esce dalla macchina e cosa no

Su GitHub va solo ciò che il codice di tollgate mette nella coda: titoli, corpi brevi, numeri, date, valori dei campi di una bacheca. Un solo testo viene da un tuo file: il titolo di una fetta, preso da `## Fette previste` della spec, nel titolo della sua sotto-issue (vedi [Cosa crea tollgate dopo l'approvazione](#cosa-crea-tollgate-dopo-lapprovazione)); il corpo della sotto-issue ha solo numeri. Prima di entrare in coda, e di nuovo prima di ogni chiamata, ogni testo passa da un filtro. Una voce che il filtro ferma non esce. tollgate lo scrive nel registro degli eventi (evento `sync`, esito `skipped`, motivo `forbidden`) con il nome del campo e un codice, mai con il testo.

Con Telegram attivo, verso `api.telegram.org` va il testo dell'avviso: una frase fissa e il link all'issue, che contiene il nome del tuo account e del repo (vedi [Cosa contiene il messaggio](#cosa-contiene-il-messaggio)). Passa dallo stesso filtro prima di ogni invio. Vanno anche il messaggio di prova `tollgate: avvisi attivi` di `board telegram chat` e, con lo stesso comando, la richiesta che legge gli ultimi messaggi arrivati al bot (lì è Telegram che manda a te il nome della chat e l'ultimo messaggio, che restano sul terminale).

### La lista «non va mai»

Queste cose non vanno mai su GitHub:

- il testo delle note di ricerca, dei veti, dei rilievi dei revisori e delle decisioni (ruling);
- il testo delle pagine di terzi lette durante il lavoro;
- i percorsi della tua macchina e la tua cartella personale;
- il nome del computer e il tuo nome utente;
- token e chiavi;
- link che non siano `https://github.com/…`;
- il contenuto del file del token.

Il filtro ferma da solo percorsi, cartella personale, nome del computer, nome utente, token e link di altri siti. Il testo di note, veti, rilievi e ruling invece non si riconosce come tale: resta fuori perché nessuna parte di tollgate lo mette in una scritta, e un test controlla che ogni parte che usa la coda stia in un elenco e non chiami la scrittura. Quel test ferma una distrazione, non chi cambia il codice apposta.

### Cosa il filtro ferma anche quando è innocuo

Il filtro è severo di proposito. Ferma anche testi innocui:

- il nome di questo computer e il tuo nome utente scritti come parola, anche se sono parole comuni («dev», «box»), con qualunque maiuscola; dentro una parola più lunga («developer») non contano, e i nomi più corti di tre lettere non si cercano;
- la tua cartella personale, dovunque sia scritta;
- ogni link che non è `https://github.com/…`: anche `www.…`, `//sito/…`, `http://…`, `https://www.github.com/…`, lo schema in maiuscolo, `https://github.com` senza la barra finale; un link di GitHub può avere subito dopo un punto, una virgola, un punto esclamativo o una parentesi chiusa, ma con i tre puntini, con un trattino basso attaccato o con una chiocciola dentro è fermato;
- due barre attaccate a una lettera o a una cifra, anche in un commento di codice (`//TODO`); con lo spazio («// nota») passa;
- una barra seguita dal nome di una cartella di sistema, con qualunque maiuscola: `home`, `Users`, `root`, `tmp`, `var`, `etc`, `usr`, `opt`, `mnt`, `media`, `srv`, `private`, `Volumes`, `run`, `proc`, `dev`, `nix`, `snap`; una rotta come `/api/v1/users` o `/login` passa, perché comincia con un'altra parola;
- una tilde seguita da una lettera o da una barra (`~circa`); `~5` passa;
- una lettera seguita da due punti e da una barra o da una barra rovescia (`C:\`), e due barre rovesce seguite da una lettera o una cifra (`\\server`); una barra rovescia sola passa;
- tutto ciò che ha la forma di un token di GitHub;
- i caratteri di controllo, compreso l'a capo di Windows;
- un titolo su più righe o più lungo di 256 caratteri, un testo più lungo di 2000, un elenco di più di 50 voci;
- un testo più lungo del doppio del massimo contando anche i caratteri invisibili, anche se senza di loro starebbe nel massimo.

### Cosa il filtro lascia passare

Il filtro non vede tutto. Passano:

- un percorso assoluto che non comincia con la cartella personale né con una cartella di sistema (`/data/lavoro/x`);
- un percorso attaccato a un segno che non separa le parole: `casa:/tmp/x`, `_/tmp/x_`, `-/tmp/x`; la cartella personale, il nome utente e il nome del computer si riconoscono lo stesso, perché si cercano in tutto il testo;
- un indirizzo senza `://`, senza `//` all'inizio e senza `www.` (`mailto:x`, `example.com/x`), e alcune scritture insolite di un link, che GitHub forse non mostra come link;
- la cartella personale raggiunta da un collegamento: si confronta il testo, non la cartella vera (il nome utente dentro il percorso si riconosce lo stesso);
- se il sistema non sa dire la cartella personale o il nome utente, quel controllo si spegne senza avvisare;
- un nome utente con uno spazio dentro si riconosce solo se nel testo è scritto con lo stesso spazio;
- i caratteri invisibili di formato si ignorano nel confronto ma restano nel testo che esce; uno di questi caratteri che invece si vede può nascondere un nome attaccato a un'altra parola;
- una chiave non prevista, con un nome semplice, compare nel registro degli eventi (le chiavi le scrive il codice di tollgate, non tu);
- i valori dei campi di una bacheca non hanno le menzioni (`@nome`) spente come i titoli e i corpi; non serve, perché tollgate ci scrive solo valori da elenchi chiusi, numeri, ore `AAAA-MM-GG HH:MM` e `#<n>`, e lo prova un test (`test_card_values_only_safe_values`).

## Il file del token: che cosa ferma la protezione e che cosa no

La protezione del file del token non è una cassaforte. Ferma il modello quando nomina il file o la sua cartella. Non ferma chi cerca un'altra strada. Tutto ciò che segue vale allo stesso modo per i due file di Telegram (la chiave del bot e la chat), che stanno nella stessa cartella: la protezione li riconosce anche dal nome, in qualunque cartella.

### Dove tollgate è attivo

La protezione vale dove tollgate è attivo e non è spento con `OFF` (`/tollgate:off`). «Dove tollgate è attivo» vuol dire: la cartella corrente della sessione è dentro un repo attivo (un repo con `tollgate.toml` sul ramo predefinito), oppure è una sessione legata a un lavoro. Altrove non vale.

### Cosa ferma

- Un `Read` o un `Grep` sul file del token o dentro la sua cartella, scritti con `~`, per intero o relativi alla cartella corrente.
- Lo stesso quando `~/.config` è un collegamento a un'altra cartella e il percorso nominato è quello della cartella reale.
- Lo stesso quando la tua cartella personale è raggiunta da un collegamento.
- Un comando Bash in cui una parola nomina la cartella del token (`.config/tollgate`, anche dopo `~` o `$HOME`) o il nome del file (`board-token`), anche dentro una redirezione o un comando che tollgate non sa analizzare.
- Le scritture sul file o nella sua cartella fatte con `Edit`, `Write` e i comandi Bash che tollgate riconosce come scritture.

Il prezzo: anche un `git commit -m`, un `grep` o un `Read` innocui che nominano il file o la sua cartella sono negati. Si riformula: «il file del token delle bacheche».

### Cosa non ferma

Passano, perché non nominano il file né la sua cartella:

- un `Grep` o un `grep -r` da una cartella che contiene quella del token: la cartella personale, `~/.config`, la radice `/`, anche scritte `../..`; e un `Grep` senza percorso da una di quelle cartelle;
- un glob (un percorso con `*` al posto di una parte del nome), come `cat ~/.config/toll*/*`;
- un percorso che passa da un'altra cartella con `..`, come `grep -r x ~/.config/git/../tollgate`: da Bash passa sempre; lo stesso percorso in un `Grep` passa quando la cartella di configurazione è una cartella vera;
- un nome con le maiuscole cambiate su un disco che non le distingue, come `~/.Config/Tollgate/BOARD-TOKEN` su macOS;
- il nome relativo in due parole in Bash: `cd ~/.config && grep -r . tollgate`, `tar -C ~/.config -c tollgate`;
- un collegamento al file del token: da Bash passa sempre; con `Read` passa quando la cartella di configurazione è una cartella vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`;
- un collegamento alla cartella del token: da Bash (`cat <collegamento>/x`) passa sempre; con `Read` e `Grep` passa quando la cartella di configurazione è una cartella vera, e anche con la cartella collegata se il percorso del collegamento non contiene `/tollgate`;
- un collegamento alla cartella di configurazione seguito dal nome della cartella del token (`Grep <collegamento>/tollgate`), quando la cartella di configurazione è una cartella vera;
- con la cartella di configurazione collegata, un comando Bash che nomina la cartella reale senza il nome del file (`grep -r . <cartella reale>/tollgate`, `cat <cartella reale>/tollgate/*`): il controllo di Bash guarda solo il testo;
- un `Grep` senza percorso con la cartella corrente raggiunta da un collegamento alla cartella del token (con la cartella di configurazione collegata, solo se quel percorso non contiene `/tollgate`);
- un collegamento fatto in più passi;
- un comando offuscato, per esempio con le virgolette in mezzo ai nomi;
- un programma che il modello scrive e lancia, come un `python3 -c` che costruisce il percorso a pezzi;
- uno strumento MCP (uno strumento aggiunto a Claude da un programma esterno) che legge file, o uno strumento che esegue comandi senza passare dai controlli di tollgate;
- l'ambiente dello svuotatore letto da `/proc/<numero>/environ` mentre gira: lì il token c'è;
- un `PATH` cambiato prima di `board sync` o `board token check`, che fa partire un altro programma al posto di `gh`;
- una sessione non legata la cui cartella corrente non è in un repo attivo;
- un ambiente degli hook senza `HOME`: lì nessun controllo di tollgate parte.

### La difesa vera

Ce n'è una sola: i permessi 0600, che tengono fuori gli altri utenti della macchina, non i programmi che girano con il tuo utente (compreso il modello). Il token ha gli scope `project` e `repo`: chi lo prende ha l'accesso pieno a tutti i tuoi repo, non solo alle bacheche.

## Un limite di GitHub: l'issue doppia

Per creare un'issue tollgate guarda prima se c'è già, poi la crea. Ma GitHub a volte non mostra subito un'issue appena creata nella sua lista. Se GitHub risponde con un errore dopo aver creato l'issue, e la lista non la mostra ancora, il tentativo dopo (che arriva dopo almeno 60 secondi) può crearne una seconda. L'attesa copre quasi sempre il ritardo della lista, ma non sempre.

## Vedi anche

- [Comandi](comandi.md): `/tollgate:setup`, i comandi del token e quelli degli avvisi.
- [Leggere lo stato da un gestionale](gestionale.md): il campo `queue` della fotografia e l'evento `sync`.
