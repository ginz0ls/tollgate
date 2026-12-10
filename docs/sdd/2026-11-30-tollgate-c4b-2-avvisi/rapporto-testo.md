# C4b-2, avvisi, Telegram e allineamento: rapporto prima del merge

La parte 2 di C4b è finita e controllata. Qui trovi, in parole semplici, cosa è stato fatto, cosa cambia per te, cosa ho deciso al posto tuo e cosa resta per dopo. In fondo c'è la domanda: senza il tuo sì non unisco niente. Nessuna spesa in denaro: solo la quota dell'abbonamento. Telegram e GitHub sono gratis per questo uso.

## Commit e test

- Il ramo `c4b-avvisi` ha **{COMMITS} commit**: uno per ciascuno degli 8 pezzi del lavoro (Task 9-16), uno di correzione per i Task 10, 12, 13, 14, 15 e 16, e uno dopo la revisione finale.
- L'ultima corsa: **{TESTS} test, tutti verdi**, su Python 3.11 e su Python 3.13 (prima di cominciare erano 4984). La corsa completa è stata ripetuta tre volte di fila sullo stesso commit, sempre verde, con gli avvisi di risorse non chiuse trattati come errori.
- Ogni pezzo l'ha rivisto un revisore separato (Fable), e alla fine anche tutto il ramo insieme. Le revisioni dei pezzi hanno trovato difetti importanti in sei pezzi su otto; ognuno è stato corretto in un solo giro e ricontrollato. La revisione finale non ha trovato difetti critici né importanti, ma ha segnalato rifiniture e tre casi da correggere, tutti corretti. Alla chiusura restano aperti 0 difetti critici e 0 importanti.
- Niente è stato provato su Telegram vero né su GitHub vero: i test usano dei finti. Il primo uso vero sarà il tuo, con i passi qui sotto.

## Gli avvisi

- **L'assegnazione è il segnale.** Quando un lavoro aspetta te (una domanda, un blocco, un comando fermato in attesa del tuo sì, il piano da approvare, una PR da unire), tollgate assegna a te l'issue del lavoro su GitHub. Allo stesso tempo la scheda va nella colonna `Aspetta te` e il numero «Aspettano te» della bacheca principale sale. Succede subito, anche senza Telegram, e vale anche per i lavori piccoli, che non hanno la scheda.
- **Il ritorno a com'era.** Quando l'attesa finisce, l'issue torna com'era. Se prima non eri assegnato, tollgate ti toglie; se ti eri assegnato da te, resti.
- **Il prezzo.** Ogni attesa lascia nella storia dell'issue due eventi visibili a chi vede il repo («assegnato» e «tolto»): un lavoro con molte domande ne lascia decine.
- **L'avviso su Telegram dopo circa 2 minuti.** Se hai attivato Telegram, all'inizio di un'attesa tollgate prepara un messaggio e lo manda dopo 2 minuti, se l'attesa è ancora aperta. Se nel frattempo hai risposto o approvato, non parte. I 2 minuti servono a non disturbarti quando sei già alla tastiera. Ogni cosa nuova in attesa prima della partenza fa ricominciare i 2 minuti.
- **Il processo degli avvisi.** Il messaggio lo manda un processo a parte, che parte da solo e resta acceso solo finché c'è un avviso in arrivo entro 10 minuti; poi esce. Un avviso che non è partito entro 30 minuti dalla sua ora (computer spento o sospeso, Telegram giù a lungo) non parte più.
- **Una cosa da sapere.** Se Claude si ferma su un comando da approvare e tu rispondi solo in chat senza approvare, o se dopo lo stop Claude fa solo letture, l'avviso può partire lo stesso.
- **Altri costi, scritti nella pagina d'uso.**
  - Se nello stesso messaggio, accanto al comando fermato, Claude ha lanciato anche un altro comando, la fine di quell'altro può chiudere subito l'attesa. In quel caso la scheda non resta in `Aspetta te` e l'avviso non parte, anche se serve ancora il tuo sì. Una correzione semplice e sicura non c'è; si riguarda in C6.
  - Se il comando fermato l'ha lanciato un subagente, l'attesa dura finché il coordinatore non riprende, di norma quando il subagente finisce. Quando un subagente in background finisce, quell'evento da solo non chiude l'attesa: la chiude il primo comando del coordinatore dopo.
  - Una lettura con cui Claude nomina la cartella o i file della chiave arriva a tollgate e chiude l'attesa.
  - Per una lettura dei soli strumenti senza controlli di tollgate (`Glob` e simili), l'attesa resta aperta.
  - Se dopo l'invio tollgate non riesce a scrivere nel suo database che l'avviso è partito, ogni nuova partenza del processo degli avvisi può mandarne uno in più, per al più 30 minuti.
  - Un guasto breve del database proprio all'ora dell'avviso può farlo perdere, se non torni al computer.
  - Raramente, se Telegram riceve il messaggio ma la risposta non arriva in tempo, arrivano due messaggi uguali.

## Telegram: cosa prepari tu

Gli avvisi su Telegram sono facoltativi e restano spenti finché non fai questi passi, dopo l'unione e l'aggiornamento del plugin. Prima di chiederti «sei pronto?», chi ti guida controlla da sé `board token status` e `board telegram status` (solo se ci sono, senza leggerli) e ti dice cosa manca. I passi, dal piano, parola per parola:

1. Su Telegram apri la chat con @BotFather e crea un bot nuovo solo per tollgate con `/newbot` (ti chiede un nome e un nome utente, poi ti dà la chiave). Se il bot vecchio non ti serve ad altro, cancellalo con `/deletebot` (non si annulla). Se preferisci tenere il bot vecchio: cerca nell'elenco dei comandi di @BotFather (o nel menu di `/mybots`) quello che **revoca** la chiave e te ne dà una nuova, poi guarda che la nuova sia **diversa** dalla vecchia (bastano gli ultimi caratteri, senza copiarle da nessuna parte); se è uguale, non è stata revocata: non andare avanti e dillo a chi ti guida.
2. In un **tuo terminale** (non la chat di Claude), nella cartella di un tuo progetto con tollgate, lancia `python3 <percorso del plugin>/bin/tollgate board telegram set` (il percorso te lo dice `/tollgate:setup`). Incolla la chiave nuova e premi Invio; non si vede mentre la incolli. Deve dire `chiave del bot salvata`.
3. Su Telegram manda al tuo bot un messaggio qualunque, per esempio «ciao», **subito prima** del passo 4.
4. Nel terminale lancia `… board telegram chat`: ti mostra il nome della chat e il tuo ultimo messaggio; se sono i tuoi scrivi `sì`, altrimenti no. Guarda subito il telefono: arriva `tollgate: avvisi attivi`. Se non arriva, lancia `… board telegram remove` e ricomincia dal passo 2 (al bot ha scritto qualcun altro). Se dice sempre «scrivi un messaggio al tuo bot», il bot lo usa già un altro programma; se dice che al bot ha scritto qualcun altro: in tutti e due i casi crea con @BotFather un bot nuovo solo per tollgate e ricomincia dal passo 2.
5. Lancia `… board telegram status`: deve dire `avvisi Telegram: attivi`.

Un promemoria: la riga con la chiave del bot nel file `.env` della cartella di questo repo andava tolta già prima della parte 1. Quel file lo apri e lo controlli tu: la sessione non lo apre. Con un bot nuovo (passo 1), la chiave rimasta lì è di un bot che non esiste più.

Non incollare mai la chiave nella chat di Claude; se succede, rifai il passo 1 (un bot nuovo, o la revoca controllata) e poi i passi 2-5.

## La macchina e l'allineamento

- **`questa macchina`.** Ogni computer sceglie da solo un codice a caso di otto caratteri. `board status` lo stampa come `questa macchina: <codice>`, e sulla scheda di un lavoro il campo `Macchina` dice quale computer lo possiede. Il nome del computer non esce mai.
- **Chi possiede un lavoro.** Lo possiede il computer che l'ha avviato o adottato per ultimo (`/tollgate:start` o `/tollgate:adopt`). Se un altro computer trova sulla scheda il codice di un computer diverso dal suo, cede: smette di scrivere la scheda, di assegnare l'issue e di mandare avvisi per quel lavoro. Per riprendere il lavoro su quel computer, rilanci lì `/tollgate:start` (o lo adotti).
- **`board align`.** Lanciato dalla cartella di un repo, confronta la bacheca con ciò che tollgate sa dei lavori aperti di quel repo e svuota la coda. Parte da solo anche quando avvii o adotti un lavoro. Le differenze, in parole semplici:
  - `card_missing`, la scheda non c'è: tollgate la rimette;
  - `status_moved`, qualcuno ha spostato a mano la scheda in un'altra colonna: tollgate la rimette nella sua;
  - `board_missing`, la bacheca del repo non c'è (per esempio è stata cancellata): tollgate la ricrea;
  - `issue_closed`, l'issue è chiusa su GitHub ma il lavoro è aperto: tollgate non tocca niente, guardi tu;
  - `other_machine`, la scheda dice un altro computer: questo computer cede;
  - `duplicate_board`, ci sono due bacheche dello stesso repo: cancelli a mano quella col numero più alto.
- Le differenze da guardare compaiono in `board status` e nella riga d'avvio della sessione, finché un altro allineamento non le trova più o il lavoro si chiude.

## Decisioni prese durante il lavoro

Sono {NRULING} decisioni, nell'ordine in cui le ho prese. Nessuna cambia una tua scelta; per ognuna c'è il costo se fosse sbagliata.

{DECISIONI}

## Rilievi minori rinviati

Sono {NRINV} rifiniture, nessuna blocca l'unione; si riprendono in C6 o al prossimo tocco del file. Restano rinviati anche i tre minori della ri-revisione finale: una docstring, una frase della pagina che dice più del codice e un controllo dei test un po' debole.

{RINVIATI}

## Cosa cambia nei progetti

Dopo l'unione e l'aggiornamento del plugin:
- **gli avvisi partono da soli** dove le bacheche sono accese: l'issue assegnata a te quando un lavoro ti aspetta, senza che tu faccia niente. **Telegram resta spento** finché non fai i cinque passi qui sopra;
- **comandi nuovi:** `board telegram set`, `board telegram chat`, `board telegram status`, `board telegram remove` e `board align`. `board status` dice in più `questa macchina`, gli avvisi e le differenze da guardare. `board notify-wait` è il processo degli avvisi: parte da solo e non va lanciato a mano;
- **all'avvio della sessione**, la riga delle bacheche dice anche gli avvisi Telegram non mandati di un lavoro ancora aperto e le differenze da guardare, con il comando da lanciare;
- **le pagine d'uso** `docs/uso/bacheche.md` (sezioni nuove «Gli avvisi», «Telegram» e «Più computer e l'allineamento»), `comandi.md` e `gestionale.md` sono aggiornate, e anche il passo 6 di `/tollgate:setup`;
- nessun profilo e nessuna regola approvata cambiati, e il gate non chiede un aggiornamento. Di C resta C5 (le fette), in una sessione nuova dopo questa unione.

Posso unire su `main`?
