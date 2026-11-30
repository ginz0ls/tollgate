# Task 4, Step 5 — ri-revisione del giro di correzione 1 del rapporto della sonda

Oggetto: `docs/verifiche/2026-11-25-c4-sonda.md` al commit `86d02ec` su `f6960a1` (un solo file, 20 righe cambiate, 104 righe in tutto). Letto con `git show`, mai dal worktree vivo. Fonti: `rereview-rules.md`, `task-4-review.md`, `task-4-ledger.md` (con la rettifica alla riga 33 e la nota su S13 alla riga 34), `task-4-report.md` («Fix round 1»), il diff, `sonda-c4/rapporto-bozza.md`, `sonda.md`. Niente altro dentro `sonda-c4/`. Nessun test lanciato, nessuna rete, nessun `gh`.

Le righe citate sono quelle del rapporto a `86d02ec`.

## Verdetti sui rilievi

### Important

1. **«S15 non eseguito» contraddice il rapporto e ciò che lo script ha fatto** — INDIRIZZATO.
   - riga 45 (tabella): «fermato a metà: ha creato e cancellato il Project `<repo di prova>-s15` e ha fatto la lettura con l'id cancellato (tre chiamate), poi si è fermato perché mancava il campo `Status` di S1; la risposta non è stata registrata, il fatto non è visto». Corrisponde alla rettifica del ledger (riga 33), anche nel «tre chiamate».
   - riga 56 («diversi»): «S2 e S3 senza chiamate, S15 fermato a metà».
   - riga 65 («non visti»): stessa frase per intero.
   - riga 98 («limiti»): «S1, S2, S3 e S15 non sono stati visti: …» al posto di «non sono stati eseguiti».
   - riga 85 (pulizia): «già cancellato dalla sonda durante S15»: ora la riga 5 e la riga 85 vanno d'accordo con la tabella.
   - righe 32 e 33: S2 e S3 «non eseguito, nessuna chiamata» (come il ledger: «non hanno fatto chiamate»).
   - riga 31 (S1): «il Project è stato creato, ma visibilità e opzioni di `Status` non sono state registrate».
   - Conteggio: «S15 non eseguito» 0 righe; «non eseguit» resta solo alle righe 32 e 33 (S2, S3), come deve.

### Minor

1. **Riga 7, «fuori dalla guardia c'è solo la creazione del repo»** — INDIRIZZATO. Riga 7: «Delle chiamate a GitHub del controller, fuori dalla guardia c'è solo…», più il rimando alla fermata `ambiente` per il login aggiornato dall'utente e la copia nel file del token.
2. **S4: il `false` dello script non viene dal token** — INDIRIZZATO. Riga 34 (tabella) e riga 57 («diversi»): viene dai passi crea, campo, aggiunta, e il campo manca perché S1 è caduto.
3. **S22: «quindi corpo e autore non confrontati» è una deduzione** — INDIRIZZATO. Riga 52: «corpo e autore risultano falsi negli esiti, perché l'issue non era in lista» (i tre `false` della bozza, riga 30).
4. **S7 e S9: manca la classe `transient`** — INDIRIZZATO. Righe 37 e 39: «classe `transient`», come la bozza (righe 15 e 17).
5. **Ruling su `REJECTED_GRAPHQL_TYPES` senza il task; «nessun task di C4a cambia» non è nel ledger** — INDIRIZZATO. Riga 60: «il **Task 5** aggiunge `NOT_FOUND` a `REJECTED_GRAPHQL_TYPES` … e allinea `classify` e `fakegh`» (`sonda.md`, riga S15). Riga 58: la frase è tolta.
6. **S21: `diverso dall'atteso` in tabella, «non osservabile» nei «non visti»** — INDIRIZZATO. Riga 58: «È diverso nel valore letto, ma non osservabile per la domanda sul solo `project`».
7. **«17 fatti visti» senza dettaglio** — INDIRIZZATO. Riga 9: «8 come atteso, 4 dati, 3 non osservabili, 2 diversi dall'atteso». Ricontato sulla tabella: come atteso S5, S6, S9, S11, S12, S13, S14, S20 (8); dato S7, S10, S16, S17 (4); non osservabile S4, S18, S19 (3); diverso S21, S22 (2). Somma 17.
8. **Domanda di S13 accorciata; «non manda un avviso» è una regola da una sola prova** — INDIRIZZATO. Riga 78: la domanda è intera, con «(sito, email o telefono)», uguale a `sonda.md` (riga 49); «In questa prova non è arrivato nessun avviso». La regola generale che segue non viene più dalla prova ma dalla nota del ledger (riga 34): vedi il danno nuovo Minor 1.
9. **«Ha toccato solo…» e «cancellato» dedotti** — INDIRIZZATO. Riga 83: «Per come è fatto lo script, tocca solo ciò che è nel file dei creati». Riga 85: `<repo di prova> Prova` «riletto assente» (bozza, riga 35).
10. **Dettaglio delle chiavi trovate negli altri progetti** — INDIRIZZATO. Riga 76: «non ha trovato una chiave adatta»; quante e di che tipo non c'è più.

## Danni nuovi nel diff della correzione

Critical: nessuno. Important: nessuno.

Minor:

1. **Riga 78**: «GitHub non notifica a una persona le azioni fatte dal suo stesso account: con il token dell'utente l'assegnazione a sé stesso non avvisa» è scritto come un fatto, subito dopo «In questa prova non è arrivato nessun avviso». Non è un'invenzione: è la nota del controller nel ledger (riga 34), parola per parola. Ma la sonda non l'ha visto: ha visto un solo caso. Basta dire di chi è: «Spiegazione del controller, non vista dalla sonda: GitHub non notifica…».
2. **Righe 34 e 57**: «il «basta: no» degli esiti» tra virgolette sembra una citazione, ma negli esiti c'è una chiave con valore falso (bozza, riga 12), non quelle parole. Meglio «il «no» alla domanda "basta?" negli esiti». Solo forma.

Controlli del testo sul rapporto intero e sulle sole 20 righe aggiunte, con `/usr/bin/grep` e uno script che stampa solo conteggi (login e nome del repo letti con `ast` da `OWNER` e `C4_REPO` di `spikes/gh-p4/ghguard.py` allo stesso commit, senza distinguere le maiuscole, valori mai stampati):

| Cosa | Rapporto | Righe aggiunte |
|---|---|---|
| login | 0 | 0 |
| nome del repo di prova, intero | 0 | 0 |
| nome del repo di prova, dopo la barra | 0 | 0 |
| prefisso dei Project (`C4_PROJECT_PREFIX`) | 0 | 0 |
| nome utente e host della macchina | 0 | 0 |
| `/home/`, `MEGA`, `.superpowers`, `worktrees`, `sdd/` | 0 | 0 |
| URL (`http`) | 0 | 0 |
| forme di token | 0 | 0 |
| id di nodo | 0 | 0 |
| numeri di issue o PR, numeri lunghi | 0 | 0 |
| `^\| S<n> \|` | 22 | — |
| `^Esito: riuscita con differenze$` | 1 | — |

Il prefisso del ramo (`c4-probe-1`, riga 89) e il titolo dell'issue nella domanda di S13 (riga 78) compaiono una volta ciascuno: sono nella bozza e in `sonda.md`, non sono il nome del repo, e c'erano già (il ramo) o li ha chiesti la revisione (la domanda intera).

Nessuna contraddizione nuova: «4 in errore (S1, S2, S3, S15)» (riga 9) resta coerente con l'esito `errore` delle quattro righe; le 45 + 16 chiamate non sono toccate; «tre chiamate» di S15 viene dalla rettifica del ledger.

Il report («Fix round 1») dice il vero sul diff: un solo file, le sezioni elencate sono quelle cambiate, i conteggi dichiarati (repo 0, login 0, token 0, `/home/` 0, `MEGA` 0, righe S 22, riga Esito 1) sono quelli che trovo. `tests.test_docs` 7 OK è dichiarato senza l'output; non l'ho rilanciato (nessun dubbio preciso: la riga `Esito` e le 22 righe sono al loro posto).

## Osservazioni fuori ambito

- Riga 76: «il login di `gh` del computer aveva `repo`, `workflow`, `gist`, `read:org` ma non `project`» resta. Non era nel rilievo 10 (che chiedeva solo le chiavi degli altri progetti) e gli stessi scope sono già detti alla riga 14. Non blocca.
- Riga 85: tolto «cancellato», il rapporto non dice più chi ha cancellato `<repo di prova> Prova`. Lo dice `sonda.md` (lo cancella `pulisci`) e la riga 83 basta al lettore. Non blocca.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Restano due Minor nuovi (riga 78: dire che la regola sulle notifiche è la spiegazione del controller; righe 34 e 57: le virgolette di «basta: no»), a discrezione del controller.
