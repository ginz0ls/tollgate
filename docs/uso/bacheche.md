# Le bacheche su GitHub

tollgate può scrivere su GitHub per tenere aggiornata una bacheca dei lavori (un Project di GitHub). Questa pagina spiega le fondamenta: il token, la coda delle scritte, i comandi `board`, cosa esce dalla macchina e cosa no, e che cosa protegge il file del token.

Per ora c'è solo la base. Nessuna parte di tollgate mette ancora scritte nella coda: le bacheche vere, le schede e gli avvisi arrivano con le fette successive (C4b e C5). I comandi e i controlli descritti qui funzionano già.

Nei comandi, `<programma>` è il programma del plugin: `python3` seguito dal percorso di `bin/tollgate`, tra virgolette se contiene spazi. I messaggi di tollgate scrivono già il percorso giusto per te.

## Il token delle bacheche

Le bacheche di un account personale si toccano solo con un token classico di GitHub (**Tokens (classic)**). Serve un token con gli scope `project` e `repo` (uno scope è un permesso del token: `project` vuol dire «può toccare le bacheche», `repo` «può toccare i repo») e una scadenza. Senza `repo` GitHub non mette sulla bacheca le issue di un repo privato e non collega la bacheca al repo. La conseguenza: chi prende il file del token prende l'accesso pieno a tutti i tuoi repo, non solo alle bacheche. La difesa vera è una sola, i permessi del file (vedi sotto). I token a grana fine (`github_pat_…`) non vanno bene: GitHub non dà loro le bacheche di un utente. Il token serve solo per le bacheche. Issue, commenti e assegnazioni passano dal `gh` che l'agente usa già.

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

## Accendere e spegnere: `[board] enabled`

Nel `tollgate.toml` di un repo:

```toml
[board]
enabled = true
```

`true` è il valore predefinito. Senza token la coda è comunque spenta, quindi non serve cambiare niente se le bacheche non ti interessano. Con `enabled = false` tollgate non mette in coda niente per quel repo. Le voci già in coda partono lo stesso. Per fermare tutto, su tutti i repo, c'è `board token remove`.

## La coda

tollgate non scrive mai su GitHub mentre lavori. Ogni scritta va prima in una coda, nel database locale della macchina. Poi un processo a parte la svuota.

Lo svuotamento parte da solo alla fine di ogni hook (i controlli che Claude Code fa girare prima e dopo ogni azione) di un repo attivo, al più una volta ogni 30 secondi. Parte solo se il token c'è ed è leggibile, se almeno una voce è pronta e se la coda non è ferma. Un comando che lanci tu dal terminale non lo avvia: parte al primo hook dopo, oppure con `board sync`. Con tollgate spento (`/tollgate:off`) gli hook non avviano lo svuotamento: le voci restano in coda e le manda `board sync`.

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

Stampa quattro righe ed esce sempre con 0. La prima è una di queste:

- `bacheche: coda attiva`
- `bacheche: coda spenta: token delle bacheche assente`
- `bacheche: coda spenta: token delle bacheche non sicuro: <programma> board token status`
- `bacheche: coda ferma: token rifiutato: <programma> board token set`
- `bacheche: coda ferma: gh non autenticato: gh auth login`
- `bacheche: limite di frequenza di GitHub, coda ferma fino a <ora>`

Poi:

- `voci in attesa: <n> (da mandare adesso: <m>)` con la coda attiva, oppure solo `voci in attesa: <n>` con la coda ferma o spenta;
- `voci abbandonate: <k>`, e se sono più di zero `: per rimetterle in attesa <programma> board retry`;
- `ultima scritta: <ora>` oppure `ultima scritta: nessuna`.

Con `--json` stampa gli stessi dati in JSON, gli stessi del campo `queue` della fotografia ([gestionale](gestionale.md)).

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

`<programma> board retry` rimette in attesa tutte le voci abbandonate; `board retry --id N` solo la voce `N`. Stampa `bacheche: 1 voce rimessa in attesa` o `bacheche: <n> voci rimesse in attesa` ed esce con 0. Con un `--id` che non è abbandonato, o che non esiste: `bacheche: la voce N non è abbandonata o non esiste`, ed esce con 1.

### `board drain`

È lo svuotamento che parte da solo dopo gli hook. Non è un comando per te. Non stampa niente; esce con 0, oppure con 1 dopo un errore inatteso, che scrive nel registro degli errori. Con un token presente ma non leggibile non manda niente, scrive nel registro la riga `<ora> ValueError: token delle bacheche non leggibile: rifallo con board token set` (ogni riga del registro comincia con l'ora) ed esce con 0.

### Il modello e la rete

Il modello lavora spesso in una sandbox (un ambiente chiuso in cui girano i suoi comandi), senza rete. Se lancia `board sync` lì, la chiamata non arriva a GitHub ma la voce non perde nessun tentativo. Se invece lancia `board drain`, la prima voce perde un tentativo: il guasto di rete chiude lo svuotamento lì, e la voce aspetterà la sua attesa. Le altre voci non si toccano.

### Quali comandi toccano lo stato locale

`board status`, `board retry`, e `board sync` e `board drain` quando il token c'è ed è leggibile, creano il database di tollgate se manca e lo portano alla versione nuova. I comandi `board token …` non lo creano e non lo migrano: `set` e `remove` toccano solo il blocco «token rifiutato», e solo se il database c'è già. `board sync` e `board drain` senza un token leggibile non creano e non migrano il database (`board drain` crea solo la cartella di stato e il suo lucchetto).

### I file nella cartella di stato

- `board-drain.lock`: il lucchetto che impedisce due svuotamenti insieme. Contiene il numero del processo solo mentre lo svuotamento gira; dopo un arresto brusco resta il numero vecchio, e non conta.
- `board-drain.stamp`: l'ora dell'ultimo avvio da un hook (per l'intervallo di 30 secondi).
- `board-errors.log`: una riga per ogni errore inatteso dello svuotamento. Ogni riga ha l'ora, il tipo dell'errore e il messaggio ripulito: mai il valore del token, niente caratteri di controllo, al più 500 caratteri. Il file è 0600 e non si svuota da solo: cresce finché non lo cancelli. Un errore normale di GitHub (un rifiuto, un limite) non finisce qui: resta nella coda come classe dell'errore.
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
- i valori dei campi di una bacheca non hanno le menzioni (`@nome`) spente come i titoli e i corpi: lo verificherà C4b.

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
