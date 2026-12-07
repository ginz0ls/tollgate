# Le bacheche su GitHub

tollgate può scrivere su GitHub per tenere aggiornate due bacheche dei lavori (due Project di GitHub): una per tutti i tuoi repo e una per ogni repo. Questa pagina spiega le due bacheche, il token, la coda delle scritte, i comandi `board`, cosa esce dalla macchina e cosa no, e che cosa protegge il file del token.

Con il token nel suo file, tollgate mette già le scritte in coda da solo: alla fine degli hook di un repo attivo calcola le schede dallo stato locale e le manda a GitHub. Come sono fatte le bacheche, quando si aggiornano e quanto costano è in [Le due bacheche](#le-due-bacheche).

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

`<programma> board token remove` chiede conferma (scrivi `sì`) e cancella il file. Come `set`, funziona solo da un terminale vero. Il controllo guarda solo che l'ingresso sia un terminale: un terminale finto creato da un comando del modello lo passa, e allora il modello può sostituire o cancellare il token, mai leggerlo (nessuno dei due comandi lo stampa). Senza token tollgate funziona come prima, senza bacheche.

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
- `Aspettano te`: le issue aperte del repo assegnate al login del `gh` dell'agente. Conta le issue, non le cose: un lavoro con tre domande vale 1. Per ora, fino a C4b-2 tollgate non assegna: il numero conta solo le assegnazioni fatte da te.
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
- `Da fare`: tollgate non la usa. È per le schede che metti tu.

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
- `Ultima attività`: l'ultimo evento del lavoro, in ora UTC.

Sulla scheda ci sono solo questi valori: niente commenti, niente storia.

### La vista «Board»

tollgate non crea viste. Un Project nuovo si apre come tabella: per vedere le colonne, cambia il layout della vista in **Board**. È un clic per bacheca, da fare una volta.

### La riparazione da sé

Se manca un campo di tollgate (per esempio l'hai cancellato), tollgate lo ricrea alla scritta dopo. Se manca la colonna che serve a una scheda, la rimette.

Quando crea la bacheca del repo, e dopo ogni fallimento di una voce, tollgate la ricollega al repo e rimette a posto le colonne. Rinomina le colonne di GitHub `Todo`, `In Progress` e `Done` in `Da fare`, `In corso` e `Fatto`, tenendo il loro colore, aggiunge `In revisione` e `Aspetta te`, e rimette le colonne tue dopo le sue cinque. Delle sue cinque riscrive le loro descrizioni: una descrizione che hai cambiato a mano si perde alla riparazione. Le tue le riscrive com'erano, con lo stesso nome, colore e descrizione: nessuna scheda perde il valore. Siccome questo succede dopo ogni fallimento, una colonna tua messa in mezzo alle sue prima o poi torna in fondo. Un collegamento al repo tolto a mano torna alla prossima riparazione.

Un caso raro: se due computer creano insieme la stessa bacheca, possono cancellarsi a vicenda le colonne nuove, e le schede che erano in `Aspetta te` restano senza colonna, senza errori, fino al loro prossimo cambio.

### Quando si aggiornano

Alla fine degli hook che seguono un'azione in un repo attivo (e di quelli che aprono una domanda, fermano un comando con effetti o ne eseguono uno che hai approvato), con o senza un lavoro e con tollgate acceso, tollgate guarda se dall'ultimo giro c'è un evento nuovo. Se c'è, ricalcola dallo stato locale le schede di quel repo e mette in coda solo i campi cambiati. Il giro non usa la rete e non cambia l'esito dell'hook: un suo errore finisce in `board-errors.log`. Poi lo svuotamento manda la coda a GitHub: al più ogni 30 secondi, ma subito quando cambia una colonna o la `Fase` della scheda del repo.

Un comando che lanci tu dal terminale non fa girare hook: dopo un comando dal terminale la scheda si aggiorna al primo hook in quel repo. `board sync` da solo svuota la coda ma non ricalcola le schede.

Due campi della scheda del lavoro, `Token (migliaia)` e `Ultima attività`, partono da soli al più ogni 10 minuti, oppure subito insieme a un altro campo cambiato. Lo stesso vale per `Ultima attività` della scheda del repo, se la `Fase` non cambia. Questi campi possono quindi restare indietro fino al prossimo evento nel repo dopo i 10 minuti: se il lavoro si ferma, mostrano il valore di prima.

Quando un lavoro si chiude, la sua scheda va in `Fatto`, con la `Fase` `chiuso` e la `PR`. I lavori chiusi prima che le bacheche girassero in quel repo non entrano.

### Quanto costano

Ogni campo cambiato è una voce della coda e una scrittura su GitHub. La prima voce di una scheda in uno svuotamento aggiunge anche l'issue alla bacheca (GitHub non la aggiunge due volte). Le letture che servono (la bacheca, i campi, l'issue, il tuo account) si fanno una volta per svuotamento. Tra due scritture passa almeno un secondo. Un cambio di colonna di solito sono due o tre scritture: `Status`, `A chi tocca` e a volte `Fase`.

La scheda del repo, ogni volta che parte, legge da GitHub le issue e i controlli del repo e le schede delle due bacheche (tutte le pagine), poi scrive solo i campi cambiati.

La prima volta costa di più. Una bacheca del repo nuova, con il collegamento, le colonne, i dieci campi e la prima scheda, fa circa 25 scritture. La bacheca principale nuova, con i sei campi e la prima scheda, una quindicina.

Una lettura prende al più 30 valori per scheda: bastano ai campi di tollgate e a quelli di GitHub. Se aggiungi molti campi tuoi, alcuni valori possono restare fuori dalla lettura: oltre ai campi tuoi, anche `Taglia` o `Ultima attività` della bacheca del repo, e allora `Fette` sulla bacheca principale può dire `—` o guardare un altro lavoro.

### Quando la scheda resta indietro

- Fino a C4b-2, la prossima parte delle bacheche, due computer con lo stesso lavoro aperto si scrivono sopra la stessa scheda: vince l'ultimo che svuota la coda.
- Una PR chiusa senza merge resta «`#n aperta`» finché il lavoro non riparte o non si chiude.
- Dopo un merge fatto dal sito di GitHub la scheda resta in `Aspetta te` con «`#n aperta`» finché non gira `sync` di quel lavoro (o `start`, `open-pr`, `finish check`). Il rimedio è lanciare `/tollgate:sync`.
- Una domanda chiusa con Esc tiene la scheda in `Aspetta te` finché il lavoro non riceve un atto o una sessione nuova, o non si chiude.
- Quando un comando con effetti fuori dalla macchina viene fermato in attesa del tuo sì, la scheda va in `Aspetta te` finché l'agente non fa altro o tu non approvi. Se dopo il veto l'agente fa solo letture, o tu rispondi in chat senza approvare e lui si ferma, la scheda resta in `Aspetta te` fino al suo prossimo comando o atto. La scheda torna indietro quando il comando che chiude l'attesa è finito, non quando parte. Un limite, fino a C4b-2: se il comando fermato l'ha lanciato un subagente (un agente che Claude fa lavorare per sé), o se un subagente sta ancora lavorando, la scheda torna in `In corso` appena quel subagente fa qualcos'altro o finisce, anche se serve ancora il tuo sì.
- Con due versioni di tollgate che usano la stessa cartella di stato (per esempio un aggiornamento a metà), lo svuotamento fatto dalla versione più vecchia non manda le voci di un tipo che non conosce, e con loro si fermano anche le voci dopo dello stesso lavoro: partono quando svuota la versione nuova. Una versione di tollgate più vecchia di queste bacheche invece le abbandona: le rimette in attesa `board retry`.

### Doppioni

Due computer che lavorano insieme possono creare due volte la stessa cosa.

- Due Project `tollgate`: tollgate usa quello col numero più basso, e `board status` dice `bacheche: <n> Project «tollgate» in più (doppioni, da cancellare a mano: tollgate usa quello col numero più basso)`.
- Due schede dello stesso repo sulla bacheca principale: tollgate scrive sulla prima nell'ordine di GitHub, e `board status` dice `bacheche: <repo>: <n> schede del repo in più sulla bacheca «tollgate» (doppioni, da cancellare a mano)`.
- Due bacheche dello stesso repo: tollgate usa quella col numero più basso. Oggi `board status` non lo dice.

I doppioni si cancellano a mano, su GitHub. In queste righe `<repo>` è il repo nella forma `github.com/<proprietario>/<nome>`.

### Scritte rifiutate dal filtro

Nei campi tollgate scrive solo valori da elenchi chiusi, numeri, date e `#<n>`. L'unico testo che può fermare il filtro è il nome del repo, che sta nel titolo della scheda del repo e nel titolo della bacheca del repo. Un repo il cui nome contiene come parola il tuo nome utente o il nome della macchina (per esempio `mario-sito` se il tuo nome utente è `mario`) resta fuori da tutte e due le bacheche: il filtro rifiuta le sue scritte (vedi [cosa il filtro ferma anche quando è innocuo](#cosa-il-filtro-ferma-anche-quando-è-innocuo)).

tollgate ricorda una scritta rifiutata e non la ripropone finché la parte rifiutata resta uguale: ci riprova quando cambia quella parte (non basta che cambi un altro campo della stessa scritta) o quando cambiano il nome utente, il nome della macchina o la cartella personale. `board status` le conta per repo: `bacheche: <repo>: <n> scritte rifiutate dal filtro (<codici>)`, con i codici del filtro (per il nome utente `user`, per il nome della macchina `host`).

### Repo di altri account

tollgate scrive solo per i repo del tuo account: il proprietario del repo deve essere il login del `gh` dell'agente. Per un repo di un altro account, anche di un'organizzazione, le voci si chiudono senza mandare niente e il repo viene segnato: da lì tollgate non calcola più le sue schede. Queste voci non contano tra le abbandonate. `board status` lo dice così: `bacheche: <repo>: repo di un altro account, niente scritte: se adesso è tuo <programma> board retry`. Se il repo passa al tuo account, `board retry` toglie il segno e rimette in attesa le sue voci.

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

Se ci sono due cose, stanno nella stessa riga, separate da una virgola, con il rimedio della coda ferma: `tollgate: bacheche: 2 scritte abbandonate, coda ferma: token rifiutato: <programma> board token set`.

`coda ferma: token non sicuro` all'avvio e `coda spenta: token delle bacheche non sicuro` in `board status` sono la stessa cosa: il file del token non è protetto come deve, e la coda non parte finché non lo sistemi.

Un limite di frequenza non si mostra, perché passa da solo. Un token assente non si mostra, perché è la scelta di chi non usa le bacheche. La riga c'è anche in una sessione che non è legata a un lavoro, e sta dentro il limite di 10 righe dell'avvio: se c'è, il checkpoint mostra una riga in meno.

## I comandi `board`

Li lanci tu dal terminale. Sono comandi del coordinatore (la sessione principale di Claude, quella con cui parli): un subagente non li lancia.

### `board status`

Stampa quattro righe, più le righe delle bacheche se ce ne sono, ed esce sempre con 0. La prima è una di queste:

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

### `board retry`

`<programma> board retry` rimette in attesa tutte le voci abbandonate, e toglie il segno ai repo di altri account rimettendo in attesa le loro voci chiuse senza invio; `board retry --id N` solo la voce `N`. Stampa `bacheche: 1 voce rimessa in attesa` o `bacheche: <n> voci rimesse in attesa` ed esce con 0. Con un `--id` che non è abbandonato né chiuso per un repo di altri, o che non esiste: `bacheche: la voce N non è abbandonata né chiusa per un repo di altri, o non esiste`, ed esce con 1.

### `board drain`

È lo svuotamento che parte da solo dopo gli hook. Non è un comando per te. Non stampa niente; esce con 0, oppure con 1 dopo un errore inatteso, che scrive nel registro degli errori. Con un token presente ma non leggibile non manda niente, scrive nel registro la riga `<ora> ValueError: token delle bacheche non leggibile: rifallo con board token set` (ogni riga del registro comincia con l'ora) ed esce con 0.

### Il modello e la rete

Il modello lavora spesso in una sandbox (un ambiente chiuso in cui girano i suoi comandi), senza rete. Se lancia `board sync` lì, la chiamata non arriva a GitHub ma la voce non perde nessun tentativo. Se invece lancia `board drain`, la prima voce perde un tentativo: il guasto di rete chiude lo svuotamento lì, e la voce aspetterà la sua attesa. Le altre voci non si toccano.

### Quali comandi toccano lo stato locale

`board status`, `board retry`, e `board sync` e `board drain` quando il token c'è ed è leggibile, creano il database di tollgate se manca e lo portano alla versione nuova. I comandi `board token …` non lo creano e non lo migrano: `set` e `remove` toccano solo il blocco «token rifiutato», e solo se il database c'è già. `board sync` e `board drain` senza un token leggibile non creano e non migrano il database (`board drain` crea solo la cartella di stato e il suo lucchetto).

### I file nella cartella di stato

- `board-drain.lock`: il lucchetto che impedisce due svuotamenti insieme. Contiene il numero del processo solo mentre lo svuotamento gira; dopo un arresto brusco resta il numero vecchio, e non conta.
- `board-drain.stamp`: l'ora dell'ultimo avvio da un hook (per l'intervallo di 30 secondi).
- `board-errors.log`: una riga per ogni errore inatteso dello svuotamento, e del giro che alla fine degli hook calcola le schede. Ogni riga ha l'ora, il tipo dell'errore e il messaggio ripulito: mai il valore del token, niente caratteri di controllo, al più 500 caratteri. Il file è 0600 e non si svuota da solo: cresce finché non lo cancelli. Un errore normale di GitHub (un rifiuto, un limite) non finisce qui: resta nella coda come classe dell'errore.
- `tmp/`: i file temporanei delle chiamate, 0700, cancellati dopo ogni chiamata.

### Quanto dura uno svuotamento

Lo svuotamento dopo un hook ha un tempo di 120 secondi, `board sync` di 10 minuti; ogni chiamata a GitHub ha al più 20 secondi. Una voce nuova non comincia se non resta abbastanza tempo. Ma una voce che fa molte chiamate di seguito può sforare il tempo, di solito di qualche decina di secondi.

## Cosa esce dalla macchina e cosa no

Su GitHub va solo ciò che il codice di tollgate mette nella coda: titoli, corpi brevi, numeri, date, valori dei campi di una bacheca. Prima di entrare in coda, e di nuovo prima di ogni chiamata, ogni testo passa da un filtro. Una voce che il filtro ferma non esce. tollgate lo scrive nel registro degli eventi (evento `sync`, esito `skipped`, motivo `forbidden`) con il nome del campo e un codice, mai con il testo.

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

La protezione del file del token non è una cassaforte. Ferma il modello quando nomina il file o la sua cartella. Non ferma chi cerca un'altra strada.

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

- [Comandi](comandi.md): `/tollgate:setup` e i comandi del token.
- [Leggere lo stato da un gestionale](gestionale.md): il campo `queue` della fotografia e l'evento `sync`.
