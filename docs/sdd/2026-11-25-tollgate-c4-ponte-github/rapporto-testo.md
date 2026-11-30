# C4a, fondamenta del ponte con GitHub: rapporto prima del merge

Il lavoro è finito e controllato. Qui trovi, in parole semplici, cosa è stato fatto, cosa è successo nella prova su GitHub, cosa ho deciso al posto tuo e cosa cambia per te. In fondo c'è la domanda: senza il tuo sì non unisco niente. Non c'è stata nessuna spesa in denaro: solo quota dell'abbonamento, e GitHub è gratis per un repo privato e le bacheche di un account personale.

## Commit e test

- Il ramo `c4-ponte-github` ha **{COMMITS} commit**: uno per ciascuno degli 11 pezzi del lavoro, più quelli delle correzioni chieste dalle revisioni.
- L'ultima corsa dei test: **{TESTS} test, tutti verdi**, su Python 3.11 e su Python 3.13 (erano 4520 prima di cominciare). La corsa completa è stata ripetuta tre volte di fila sullo stesso commit, sempre verde.
- Ogni pezzo è stato rivisto da un revisore separato (Fable), e alla fine tutto il ramo insieme. La revisione finale ha trovato un difetto importante (un possibile doppione di un'issue dopo un errore di GitHub), che è stato corretto e ricontrollato. Alla chiusura: 0 difetti critici e 0 importanti aperti.

## La sonda

- **Esito: riuscita con differenze.** La prova su GitHub vero è stata fatta il 28 novembre 2026 sul repo privato di prova, con 61 chiamate in tutto, nessuna fuori dal perimetro previsto. Il rapporto è in `docs/verifiche/2026-11-25-c4-sonda.md`.
- **Cosa ha funzionato come previsto:** creare una bacheca di prova e trovarla subito; aggiungere un'issue alla bacheca (ripetere l'aggiunta non crea doppioni); le schede di solo testo; le sotto-issue e le dipendenze tra issue (disponibili sul tuo account; ripetere dà un errore chiaro, senza danni); assegnare un'issue.
- **Cosa è andato diversamente, e cosa ha cambiato:**
  - Un'issue appena creata non compare subito nell'elenco delle issue. Conseguenza: in un caso raro (GitHub risponde con un errore dopo aver creato un'issue) potrebbe nascerne una seconda. Ho messo un'attesa di 60 secondi prima di riprovare, che copre il caso in pratica; il limite è scritto nella pagina d'uso.
  - Quando un campo di una bacheca non esiste, GitHub risponde con un errore invece che con «vuoto». Lo script della prova non se lo aspettava e si è fermato su quattro verifiche (lo stato predefinito delle bacheche e tre che dipendevano da quella). Ho corretto il codice e lo script; quelle quattro verifiche servono alla parte successiva (C4b) e si rifanno lì.
  - Due verifiche non hanno potuto dare una risposta per via della chiave usata (vedi sotto): «basta il solo permesso `project`?» resta una domanda aperta per C4b.
- **Le fermate e le tue risposte:** alla domanda se eri pronto per la prova hai risposto «Sì, pronte». La chiave non c'era ancora, quindi mi sono fermato; su tua richiesta ho cercato una chiave adatta negli altri progetti (non c'era) e ho creato io il repo di prova. Poi hai scelto di aggiungere il permesso `project` al collegamento GitHub che il computer ha già, e la prova è partita.
- **La notifica:** alla domanda «ti è arrivata una notifica per l'issue assegnata a te?» hai risposto «No, niente». È un dato importante per C4b: GitHub non ti avvisa delle cose che fai tu stesso, e tollgate lavora con il tuo account. Gli avvisi pensati come «tollgate ti assegna la scheda» andranno fatti in un altro modo.
- **Cosa è rimasto sul repo di prova:** tre issue e una richiesta di unione, tutte chiuse, e il file di presentazione. Le due bacheche di prova sono state cancellate. Il repo resta: serve a C4b e alla prova finale; lo cancelli tu alla fine.

## Il token delle bacheche

- **Dove sta:** in un file nella tua cartella personale, fuori dai progetti, che solo il tuo utente del computer può leggere.
- **Come si mette:** con il comando `board token set`, lanciato in un terminale tuo (non in chat): chiede la chiave senza mostrarla. Questa volta, per tua scelta, nel file c'è il collegamento GitHub che il computer usa già, con il permesso `project` aggiunto.
- **Come si controlla:** `board token status` dice se c'è e se il file è sicuro; `board token check` chiede a GitHub quali permessi ha la chiave. Oggi avvisa che ne ha più del necessario (cinque invece di uno): è atteso, per la scelta fatta.
- **Come si toglie:** `board token remove`, che chiede conferma.
- **Che cosa ferma la protezione:** dove tollgate è attivo, ferma il modello quando prova a leggere quel file o la sua cartella chiamandoli per nome (con gli strumenti di lettura o con un comando).
- **Che cosa non ferma:** le letture che non nominano il file (per esempio una ricerca in tutta la cartella personale), un programma scritto e lanciato dal modello, e gli altri casi elencati uno per uno nella pagina `docs/uso/bacheche.md`. **Non è una cassaforte.**
- **Le difese vere** sono due: i permessi del file (gli altri utenti del computer non lo leggono) e una chiave che può fare poco. La seconda oggi non vale, perché la chiave in uso può fare anche altro (leggere e scrivere i tuoi repo). Il rischio in più è piccolo, perché quel collegamento era già sul computer; se vuoi la chiave piccola fatta apposta (solo `project`), la pagina d'uso ha i passi, e conviene farla con C4b.
- Quando GitHub rinnova il collegamento, il file resta vecchio: all'avvio di una sessione leggerai «coda ferma: token rifiutato», e basterà rifare `board token set`.

## Decisioni prese durante il lavoro

Durante il lavoro ho preso {NRULING} decisioni al posto tuo, tutte scritte nel registro con il motivo e con quanto costano se sono sbagliate. Le più importanti per te, in breve: il repo di prova l'ho creato io su tua richiesta; la chiave delle bacheche è il collegamento GitHub del computer (tua scelta); la prova non è stata rilanciata dopo il difetto dello script (le verifiche perse si rifanno in C4b); la protezione del file della chiave dichiara i suoi limiti invece di promettere più di ciò che fa; dopo un errore di GitHub su una creazione si aspetta un minuto prima di riprovare; il filtro di ciò che va su GitHub è più severo di quanto previsto dal piano. L'elenco completo, nell'ordine in cui le ho prese (è scritto in linguaggio tecnico, perché è la copia fedele del registro):

{DECISIONI}

## Rilievi minori rinviati

Le revisioni hanno lasciato 70 osservazioni minori. La revisione finale le ha passate una per una: 6 sono state corrette subito, 48 non chiedono niente, {NRINV} sono rinviate, quasi tutte a C4b, e finiscono nell'elenco dei rinvii del piano principale:

{RINVIATI}

## Cosa cambia nei progetti

- **Senza la chiave delle bacheche tollgate funziona come oggi.** Niente di nuovo da fare, niente che cambia.
- **Con la chiave:** le scritture verso GitHub passano da una coda che non fa mai aspettare il lavoro. Se GitHub non risponde, la scrittura resta in coda e riparte più tardi da sola; dopo molti tentativi falliti viene messa da parte e te lo si dice. Per ora la coda è vuota: le bacheche vere arrivano con C4b.
- **All'avvio di una sessione** compare una riga sulle bacheche solo quando serve una tua mossa: scritture messe da parte, chiave rifiutata o scaduta, collegamento GitHub non valido, file della chiave non sicuro. Con il comando da lanciare.
- **La fotografia per il gestionale** ha un campo nuovo, `queue`, con lo stato della coda; la storia degli eventi ha un tipo nuovo, `sync`.
- **`/tollgate:setup`** ha un passo in più: controlla se la chiave c'è e, se manca, spiega come farla. Non blocca niente.
- **Comandi nuovi**, tutti sotto `board`: `board token set`, `status`, `check`, `remove` per la chiave; `board status` per vedere la coda; `board sync` per mandare subito ciò che aspetta; `board retry` per rimettere in coda ciò che era stato messo da parte. La pagina `docs/uso/bacheche.md` li spiega.
- **Nei progetti che usano già tollgate**, la prima volta dopo questo aggiornamento il controllo automatico su GitHub (il gate) chiederà di essere aggiornato: è atteso, perché sono arrivati file nuovi.
- **Un avviso nuovo** se in `tollgate.toml`, alla voce `[review] models`, c'è scritto un nome di modello che non è tra quelli brevi previsti (`fable`, `opus`, `sonnet`, `haiku`). È solo un avviso.
- **Su GitHub non va mai niente di delicato:** un filtro ferma percorsi del computer, nome utente, nome del computer, chiavi e link di altri siti prima che entrino in coda. È severo e ferma anche qualche testo innocuo: la pagina d'uso dice quali.

Posso unire su `main`?
