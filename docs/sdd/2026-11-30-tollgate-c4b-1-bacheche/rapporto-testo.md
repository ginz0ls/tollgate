# C4b-1, le bacheche: rapporto prima del merge

La parte 1 di C4b è finita e controllata. Qui trovi, in parole semplici, cosa è stato fatto, cosa vedrai su GitHub, cosa ho deciso al posto tuo e cosa cambia per te. In fondo c'è la domanda: senza il tuo sì non unisco niente. Non c'è stata nessuna spesa in denaro: solo quota dell'abbonamento. GitHub è gratis per i repo e per le bacheche (i «Projects») di un account personale.

## Commit e test

- Il ramo `c4b-bacheche` ha **{COMMITS} commit**: uno per ciascuno degli 8 pezzi del lavoro, più quelli delle correzioni chieste dalle revisioni (Task 4, 5, 6 e 7, e un giro dopo la revisione finale).
- L'ultima corsa dei test: **{TESTS} test, tutti verdi**, su Python 3.11 e su Python 3.13 (erano 4859 prima di cominciare). La corsa completa è stata ripetuta tre volte di fila sullo stesso commit, sempre verde, con gli avvisi trattati come errori.
- Ogni pezzo è stato rivisto da un revisore separato (Fable), e alla fine tutto il ramo insieme. La revisione finale ha trovato un difetto importante (il caso dei subagenti, qui sotto in «Le bacheche»), che hai deciso tu come trattare; il resto erano rifiniture, corrette e ricontrollate. Alla chiusura: 0 difetti critici e 0 importanti aperti.

## Le bacheche

Dopo l'unione e l'aggiornamento del plugin, nel tuo account GitHub compaiono due tipi di bacheca, che **aggiorna solo il codice di tollgate** (nessun modello le scrive, quindi non consumano token).

- **La bacheca principale**, che si chiama **«tollgate»**: una scheda per ogni repo dove usi tollgate. Mostra: `Issue chiuse` (chiuse su totali, con la percentuale), `Fette` (fette unite su fette totali; fino a C5 resta `—`), `Fase` (la fase del lavoro aperto), `Aspettano te` (quante issue aperte sono assegnate a te), `Ultima attività` (data e ora) e `CI` (`verde`, `rossa`, `in corso` o `nessuna`). Issue, assegnazioni e CI le legge da GitHub.
- **La bacheca di progetto**, una per repo, che si chiama **«<nome del repo> · tollgate»**: una scheda per ogni lavoro **medio o grande** (l'issue vera del lavoro). Le colonne sono `Da fare`, `In corso`, `In revisione`, `Aspetta te`, `Fatto`; i campi dicono fase, a chi tocca, livello, taglia, quanti task sono fatti, l'esito della revisione, i blocchi, i token usati, la PR e l'ultima attività. **Un lavoro piccolo non ha scheda** (conta solo nella scheda del repo).
- **Fino a C4b-2 tollgate non assegna**: il numero «Aspettano te» conta solo le issue che ti sei assegnato tu a mano.
- **Per vedere le colonne:** apri «<repo> · tollgate», in alto clicca sul nome della vista e scegli **Board** (una volta per bacheca).
- **Un comando fermato in attesa della tua approvazione** (un comando con effetti esterni che tollgate ferma finché non dici sì) mette la scheda in «Aspetta te» fino al passo successivo. I due costi detti dal piano: se dopo lo stop Claude fa solo letture, oppure se tu rispondi solo in chat senza approvare e Claude si ferma, la scheda resta in «Aspetta te» finché non succede altro.
- **Il limite dei subagenti** (tua scelta del 7 dicembre): se il comando fermato l'ha lanciato un subagente, o se un subagente sta ancora lavorando, la scheda torna «In corso» appena quel subagente fa qualcos'altro o finisce, anche se serve ancora il tuo sì. È scritto nella pagina d'uso e si corregge all'inizio della parte 2.
- **Quando si aggiornano:** alla fine degli hook di tollgate in quel repo, quando c'è qualcosa di nuovo. Dopo un comando che lanci tu dal terminale, la scheda si aggiorna al primo hook dopo in quel repo: `board sync` da solo manda ciò che è in coda ma non ricalcola le schede.
- **Un repo il cui nome contiene il tuo nome utente o il nome del computer** (come parola) ha le bacheche vuote: il filtro rifiuta le scritte, e `board status` lo dice.
- **Repo di altri account o di organizzazioni:** restano fuori, non si scrive niente.

## Il token delle bacheche

- **Il token ha gli scope `project` e `repo`** (tua scelta del 30 novembre). Conseguenza, detta chiara: **chi prende il file ha accesso pieno a tutti i tuoi repo**, non solo alle bacheche.
- **La difesa vera è una sola: i permessi del file** (solo il tuo utente del computer lo legge). La protezione di tollgate che ferma il modello quando nomina quel file aiuta, ma **non è una cassaforte**.
- **Adesso:** `board token status` dice «token delle bacheche: presente» (controllato senza leggerlo).
- **Scadenza:** il token è un token classico fatto dal sito con **scadenza 90 giorni** (rapporto della sonda di C4b). Quando scade, all'avvio di una sessione vedrai che la coda è ferma; lo rifai dal sito con gli stessi due scope e lo rimetti con `board token set`, in un tuo terminale (mai incollandolo nella chat di Claude).

## La prima volta su GitHub vero

- **Cinque istruzioni nuove verso GitHub non sono mai state provate su GitHub vero** (decisione 16): sono copiate da quelle che la sonda ha visto funzionare, dove c'erano, e ogni pezzo mai visto è segnato nel codice. Se una non va, quella scrittura resta ferma (la vedi in `board status`), senza toccare i tuoi dati: la prima prova vera è il tuo uso, e la prova dal vivo completa è con C6.
- **Dopo l'aggiornamento del plugin le bacheche partono da sole**, al primo hook di tollgate in un tuo repo, con o senza un lavoro aperto.
- **Prima decidi quali repo tenere spenti, poi aggiorni il plugin.** Per spegnere un repo solo: nel suo `tollgate.toml` una riga `[board]` e sotto `enabled = false`, **unita sul ramo predefinito e inviata a GitHub**. Vale per i lavori che cominciano dopo, non per quelli già aperti: **se in quel repo c'è un lavoro già aperto, la riga non basta**, perché quel lavoro legge la configurazione di prima. Per tenerlo spento del tutto, chiudi prima quei lavori oppure togli il token finché non sono chiusi.
- **Per spegnere tutto e subito**, in un tuo terminale: `python3 <percorso del plugin>/bin/tollgate board token remove` (il percorso del plugin te lo dice `/tollgate:setup`).
- **Se nel tuo account c'è già un Project che si chiama «tollgate»**, diventa la bacheca principale. Se non lo vuoi, rinominalo prima di aggiornare il plugin.
- **Cosa vedi la prima volta:** nel tuo account compare la bacheca «tollgate» con una scheda per repo; al primo lavoro medio o grande compare «<repo> · tollgate», collegata al repo, con le cinque colonne. Le prime scritture fanno più chiamate del solito (una scheda nuova si riempie in una decina di secondi).

## Decisioni prese durante il lavoro

Durante il lavoro ho preso {NRULING} decisioni al posto tuo, tutte scritte nel registro con il motivo e con quanto costano se sono sbagliate. Le più importanti per te, in breve: il caso dei subagenti scritto adesso e corretto nella parte 2 (tua scelta); la riga `enabled = false` che non spegne un lavoro già aperto, detta nella pagina; le bacheche riconosciute dal titolo; «Aspettano te» che conta le issue; la scheda del repo che non torna indietro con un'ora più vecchia; la riparazione del collegamento al repo dopo ogni errore. L'elenco completo, nell'ordine in cui le ho prese (è scritto in linguaggio tecnico, perché è la copia fedele del registro):

{DECISIONI}

## Rilievi minori rinviati

Rilievi piccoli che la revisione finale ha rimandato a una parte successiva ({NRINV}); vanno nella sezione 8 del piano principale di C:

{RINVIATI}

## Cosa cambia nei progetti

Dopo l'unione e l'aggiornamento del plugin:
- **le bacheche partono da sole** nei repo dove usi tollgate (vedi sopra come tenerne spenti alcuni);
- **comandi:** `board token check` vuole gli scope `project` e `repo` e dice quale manca; `board status` dice in più le scritte rifiutate dal filtro, i repo di altri account e le bacheche doppie; `board retry` rimette anche le voci di un repo che è tornato tuo;
- **una chiave nuova** nel `tollgate.toml`, facoltativa: `[board] project_board = false` spegne la sola bacheca di progetto di quel repo (la scheda nella bacheca principale resta);
- **le pagine d'uso** `docs/uso/bacheche.md`, `comandi.md`, `gestionale.md` e il passo 5 di `/tollgate:setup` sono aggiornati;
- nessuna sessione nuova da fare adesso, nessun profilo o regola approvata cambiati; il gate non cambia. La prossima è la parte 2 (avvisi, Telegram e allineamento), in una sessione nuova dopo questa unione.

Posso unire su `main`?
