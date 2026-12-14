# C5, il piano a fette: rapporto prima del merge

## Commit e test

Il ramo `c5-fette` ha 21 commit sopra `main`: i 12 task del piano, i loro giri di correzione e le due correzioni della revisione finale. L'ultima delle tre corse finali della prova completa di tollgate ha passato 5333 test, verdi con Python 3.11 e con Python 3.13, tutte e tre sullo stesso commit. La revisione finale (Fable) e la sua ri-revisione si sono chiuse senza problemi gravi aperti.

## Cosa fa il piano a fette

Quando approvi una spec con più fette (`/tollgate:approve spec 3`, per esempio) e le bacheche sono accese, tollgate crea da solo su GitHub una sotto-issue per ogni fetta, appesa all'issue del lavoro (la «madre»). Il lavoro già aperto su quell'issue è la fetta 1. Scrive anche le dipendenze tra le fette, così su GitHub si vede chi aspetta chi.

Una dipendenza si scrive nella spec, in fondo alla riga della fetta, tra parentesi, nella forma `(dopo 2)` o `(dopo 1, 3)`:

```markdown
## Fette previste

1. Il modello dei dati
2. Le pagine di consultazione
3. L'esportazione (dopo 2)
```

Qui la fetta 3 aspetta la 2. Se nessuna riga ha la parentesi, ogni fetta aspetta la precedente; appena una riga ha `(dopo …)`, le righe senza parentesi aspettano solo la fetta 1 (qui la fetta 2).

La PR della prima fetta chiude la sua sotto-issue, non la madre. La madre la chiude tollgate quando vede il merge di una fetta e trova tutte le sotto-issue chiuse.

Per lavorare su una fetta successiva si usa `/tollgate:start #<issue> --spec <spec>`. Se la fetta aspetta un'altra fetta non ancora unita, `start` rifiuta e dice quale: «la fetta 3 dipende dalla fetta 2 (#…), non ancora unita: avviala dopo il merge della fetta 2».

Con le bacheche spente non cambia niente rispetto a prima: `approve spec` propone il testo delle issue delle fette e le crei tu, e `start` avvisa che le dipendenze non sono controllate.

## Il gate nuovo in ogni repo

Il plugin passa alla versione `0.3.0`, perché il gate (il controllo automatico su ogni PR) ora accetta la PR della prima fetta che chiude la sua sotto-issue. Dopo l'aggiornamento del plugin, in ogni repo con tollgate va lanciato una volta `/tollgate:init --update`: prepara una PR con il gate nuovo, che va unita con i controlli verdi.

Se non lo fai, tutto funziona come prima tranne una cosa: la PR della prima fetta di un lavoro grande resta rossa. tollgate te lo ricorda all'avvio e prima di aprire quella PR.

## La prima volta su GitHub vero

Tre cose nuove non sono mai state provate su GitHub vero, solo sul GitHub finto dei test:

1. il gate che chiede a GitHub di chi è figlia una sotto-issue;
2. tollgate che chiude la madre;
3. una PR che con `Closes` chiude una sotto-issue.

Se una di queste non va come previsto, la scrittura resta ferma nella coda verso GitHub, senza toccare né perdere i suoi dati, e la vedi con `/tollgate:board status`. Le prove dal vivo sono il lavoro di C6.

## Decisioni prese durante il lavoro

- La conferma accetta anche «si» senza accento, oltre a «sì», con o senza maiuscole. Se sbagliata: una risposta in più accettata in tre comandi da terminale, niente fuori dal computer.
- Una fetta della spec che ha solo la parentesi `(dopo …)` e nessun titolo è un errore. Se sbagliata: una spec scritta così va corretta a mano.
- Gli errori nascosti in una risposta «tutto bene» di GitHub si leggono solo per un tipo di chiamata (GraphQL), l'unico che li usa. Se sbagliata: nessun effetto visibile.
- Prima di ogni scrittura nuova verso GitHub tollgate controlla che il repo sia tuo; per le bacheche vale la bacheca del repo o quella principale. Se sbagliata: una scrittura verso una bacheca non di tollgate resterebbe possibile, ma oggi nessuno la manda.
- `/tollgate:board sync` forza solo il primo dei tre giri della coda. Se sbagliata: una sotto-issue può partire al primo hook invece che subito.
- Un test nuovo va nel file dei comandi delle bacheche, e la cartella si finge senza cambiare cartella davvero. Se sbagliata: un test verde sul computer e rosso sulla CI, o il contrario.
- Una sola funzione dice se la coda verso GitHub è accesa, e la usano tutti. Se sbagliata: due copie della stessa regola che col tempo divergono.
- Per la versione 0.3.0 cambiano solo i test che parlano della versione corrente, non quelli di storia. Se sbagliata: una riga di storia riscritta o un test dei documenti che non controlla niente.
- Il gate tratta con sospetto i dati della fetta scritti nella PR: se sono storti la PR è rossa, mai un crash. Se sbagliata: il gate si fermerebbe con un errore invece di dare rosso.
- `/tollgate:adopt` non fa letture in più su GitHub, e un problema nel riconoscere le fette diventa un avviso. Se sbagliata: una lettura in più, o un'adozione riuscita data per fallita.
- Le schede delle fette già partite non tornano in «Da fare» sulla bacheca. Se sbagliata: per un po' una scheda in «Da fare» per una fetta già in corso.
- Un errore delle fette dentro un hook si scrive nel registro degli errori, senza bloccare il tempo massimo dell'hook. Se sbagliata: un hook che supera il suo tempo.
- Un aiuto dei test sta in un file comune ai test. Se sbagliata: due aiuti uguali in due file.
- Alcuni numeri di riga sbagliati citati nel piano li ha corretti l'ultimo task. Se sbagliata: nessun costo.
- Con un repo che non è tuo tollgate non mette sotto-issue in coda e torna al testo da copiare. Se sbagliata: nessun costo nuovo, è il comportamento di prima.
- L'autore della riga di una fetta si confronta con il proprietario del repo senza badare alle maiuscole. Se sbagliata: una fetta vera vista come non riconosciuta, con un avviso.
- Sei fatti presi dalle pagine ufficiali di GitHub non sono stati ricontrollati, perché in C5 non si usa la rete; la prova dal vivo è di C6. Se sbagliata: nessun costo nuovo.
- La revisione del Task 1 è girata mentre l'implementatore del Task 2 lavorava su altri file. Se sbagliata: una correzione del Task 1 da mettere sopra il Task 2.
- Tre piccoli rilievi del Task 1 sono entrati nello stesso giro di correzione; dopo «dopo» si accettano spazi liberi. Se sbagliata: con più spazi la parentesi diventa annotazione invece di restare nel titolo.
- Il giro di correzione del Task 1 è partito solo dopo la fine del Task 2, mai due implementatori insieme. Se sbagliata: solo attesa.
- Una correzione del Task 2 è passata dai soli test mirati, e la prova completa del Task 3 l'ha coperta prima del commit successivo. Se sbagliata: un guasto scoperto un task dopo.
- I sette piccoli rilievi del Task 3, tutti sui test, sono stati corretti subito, perché i task dopo li usano. Se sbagliata: un'ora di attesa in più.
- I cinque piccoli rilievi del Task 4 sono stati lasciati alla revisione finale. Se sbagliata: corretti più tardi.
- Nel giro di correzione del Task 5 sono entrati anche i piccoli rilievi; il lucchetto preso a ogni hook con una fetta fallita è accettato e scritto nei limiti. Se sbagliata: brevi attese in più con più sessioni aperte.
- Il giro di correzione del Task 5 l'ha coperto la prova completa del Task 6. Se sbagliata: un guasto scoperto un task dopo.
- Quando una fetta viene tolta da una spec già approvata, il messaggio dice dove trovare la sua issue, che resta su GitHub. Se sbagliata: un'issue aperta in più da chiudere a mano.
- Nel giro di correzione del Task 6 sono entrati tre piccoli rilievi di testo e di test. Se sbagliata: nessun costo oltre al giro.
- Il giro di correzione del Task 6 l'ha coperto la prova completa del Task 7. Se sbagliata: un guasto scoperto un task dopo.
- Nel giro di correzione del Task 7 sono entrati due piccoli rilievi sui test. Se sbagliata: qualche riga di test in più.
- Una fetta abbandonata resta tra quelle da guardare e costa una lettura veloce a ogni hook. Se sbagliata: un costo trascurabile a ogni hook.
- Il giro di correzione del Task 7 l'ha coperto la prova completa del Task 8. Se sbagliata: un guasto scoperto un task dopo.
- Due piccoli rilievi del Task 8 sono stati corretti nell'ondata finale invece che subito, per non avere due implementatori insieme. Se sbagliata: due rilievi in attesa fino alla fine.
- Nel giro di correzione del Task 10 sono entrati sei piccoli rilievi negli stessi file. Se sbagliata: qualche riga in più da rivedere.
- Il giro di correzione del Task 10 è partito solo dopo il report del Task 11. Se sbagliata: qualche minuto di attesa.
- Dopo il Task 11 i passi sono andati uno per volta: correzione del Task 10, la sua ri-revisione, poi la revisione dell'11. Se sbagliata: un po' di tempo in più.
- Il giro di correzione del Task 10 l'ha coperto la prova completa del Task 12. Se sbagliata: un guasto scoperto un task dopo.
- Nel giro di correzione del Task 12 sono entrate tutte le otto frasi da correggere nelle pagine d'uso. Se sbagliata: qualche riga di testo in più.
- Il giro di correzione del Task 12, solo testo, l'hanno coperto le tre prove finali. Se sbagliata: un guasto scoperto alle prove finali.
- Nell'ondata dopo la revisione finale sono entrati i 17 piccoli rilievi da correggere e quattro rilievi nuovi; il quinto (il costo di ogni hook che cresce con il numero di lavori grandi) va a C6. Se sbagliata: hook un po' più lenti nei repo con centinaia di lavori grandi, fino a C6.
- Un caso raro, la madre chiusa troppo presto dopo una nuova approvazione con più fette, è scritto nei limiti con il rinvio a C6. Se sbagliata: una frase da togliere.
- Un piano delle fette guastato a mano continua a scrivere nel registro degli errori a ogni hook: resta rinviato a C6, la descrizione nel codice è stata corretta. Se sbagliata: nessun costo nuovo.
- L'ultima correzione, solo testo, la coprono le tre prove finali fatte proprio su quel commit. Se sbagliata: nessun costo, una prova rossa avrebbe fermato il merge.
- Tre piccoli rilievi della ri-revisione finale (il nome di un test, un avviso in più in un caso raro, un errore di lettura non preso in `start`) vanno nel piano di C6. Se sbagliata: un nome di test fuorviante e un avviso in più fino a C6.

## Rilievi minori rinviati

- Un piano delle fette guastato a mano scrive due righe nel registro degli errori a ogni hook, senza tetto: manca un rimedio per te, che è materia del recupero di C6.
- Titoli di fette con caratteri strani (come `$(…)` o i caratteri che invertono la direzione del testo) passano il filtro: nessuna shell li esegue, e ripulirli vale per tutte le scritture, da decidere in un punto solo.
- Il gate confronta la madre solo per numero: è scritto nei limiti, e la forma vera della risposta di GitHub la vede la prova dal vivo di C6.
- In un caso raggiungibile solo con un errore del database, `adopt` può scrivere una fetta senza madre: C6 tocca quel punto da un secondo lato e lo rivede lì.

## Cosa cambia nei progetti

Dopo l'aggiornamento del plugin:

1. Con le bacheche accese, approvando una spec con più fette tollgate crea da solo le sotto-issue e le dipendenze su GitHub, e alla fine chiude la madre. Prima le dovevi creare a mano.
2. Nella spec, una fetta che aspetta un'altra si scrive con `(dopo 2)` in fondo alla riga, e `start --spec` rifiuta di partire finché la fetta 2 non è unita.
3. In ogni repo con tollgate va lanciato una volta `/tollgate:init --update` e va unita la PR che prepara.
4. Le pagine d'uso (`docs/uso/bacheche.md`, `comandi.md`, `limiti.md`, `gestionale.md`, `emergenze-e-aggiornamenti.md`) spiegano le fette, i loro limiti e l'aggiornamento.

Posso unire su `main`?
