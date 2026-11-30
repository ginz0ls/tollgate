# Task 4, Step 5 — revisione del rapporto della sonda

Oggetto: `docs/verifiche/2026-11-25-c4-sonda.md` al commit `f6960a1` (104 righe, un solo file). Fonti lette: `reviewer-rules.md`, `task-4-rapporto-brief.md`, `sonda-c4/rapporto-bozza.md`, `task-4-ledger.md`, `sonda.md`, `task-4-report.md`. Niente altro dentro `sonda-c4/`.

Controlli miei (solo conteggi, valori mai stampati): login, nome del repo di prova (intero e dopo la barra) e prefisso dei Project, letti dalle costanti di `spikes/gh-p4/ghguard.py`, senza distinguere le maiuscole: 0, 0, 0, 0. Forme di token 0; `/home/` 0; `MEGA` 0; percorso del workspace 0; id di nodo 0; numeri di issue o PR 0; URL 0; nome utente e host della macchina 0. `^| S[0-9]* |` 22; `^Esito: riuscita con differenze$` 1. `python3 -B -m unittest tests.test_docs` su una copia `git archive f6960a1` resa repo in `/tmp/tollgate-rev-…` (poi cancellata): 7 test, OK.

Rischio guardato fuori dal rapporto, uno solo: «S15 non eseguito» accanto a «il Project `-s15` già cancellato dalla sonda». Controllo mirato: `spikes/c4/probe.py`, funzioni `s15`, `s1`, `s4` (righe 473-492, 712-733).

## Aderenza

- ✅ Titolo, data (28/11/2026), chi (controller, `probe.py`, profilo `c4`), su cosa, 45 + 16 chiamate, nessuna rifiutata: righe 5-9, come ledger 13-15.
- ✅ Riga `Esito: riuscita con differenze` da sola (riga 3).
- ✅ Token detto in chiaro (righe 12-23): login di `gh` con `project` aggiunto, scelta dell'utente, cinque scope, conseguenze per S4, S6, S21, come ledger 10-12.
- ✅ Tabella: 22 righe `| S<n> |`, S8 con l'esito fisso. «Atteso» e «A chi serve» confrontati riga per riga con `sonda.md`: uguali tutti e 22.
- ✅ «Visto» confrontato con la bozza: S5, S6, S9, S10, S11, S12, S13, S14, S16, S17, S18, S19, S20, S21 fedeli; i messaggi di S11 e S12 copiati alla lettera; l'id tra apici di S7 e S9 è `<ID>`.
- ✅ Nessun fatto in errore dato per visto: S1, S2, S3, S15 sono `errore`; S4 `non osservabile`; S21 e S22 `diverso dall'atteso`.
- ✅ Ruling riassunte (righe 56-61) confrontate con ledger 23-27: task e correzione corrispondono (Task 5 `probe.py` e `fakegh`, Task 6 `find_or_create_field`; `list_lag` al Task 5 e test al Task 6; `NOT_FOUND` in `REJECTED_GRAPHQL_TYPES`; D22 chiusa), con il «costo se sbagliata».
- ✅ Fermate e risposte (righe 73-79): «Sì, pronte», `ambiente` con le due Ruling e le Note, «Lancio il comando gh», notifica «No, niente»; nessuna fermata `scope repo`, `sotto-issue`, `fatto diverso`.
- ✅ Pulizia e ciò che resta (righe 83-93): come bozza 34-40 e ledger 15; tre issue e una PR chiuse, README, il repo resta.
- ✅ Limiti: i quattro della bozza più quelli del ledger (token, forma vista una volta, ramo non rileggibile).
- ✅ Regole del testo: tutti i conteggi a zero (sopra); parole semplici, identificatori in inglese.
- ❌ «S15 non eseguito»: vedi Important 1.
- ⚠️ Non verificabile dalle fonti ammesse: «3 issue aperte sia in GraphQL sia in REST» (riga 46) è la lettura delle chiavi `open_count` e `open_issues_rest`; il codice (`probe.py:702-707`) la conferma.

## Punti di forza

- La sezione sul token è onesta e utile: dice cosa la sonda non può dimostrare (S6 riuscito «ma con un token che ha anche `repo`») invece di lasciare un «come atteso» nudo.
- S4 riclassificato con trasparenza: il rapporto dice che lo script l'aveva segnato diverso e che il registro lo dà non osservabile.
- Ogni Ruling ha task, correzione e costo: chi scrive il piano di C4b trova subito cosa rifare (S1, S2, S3, il `type` di un input non valido, il solo `project`).
- Il «visto» è in parole, senza JSON grezzo, e tiene i dettagli che contano (HTTP 200, `type`, percorso dell'errore).

## Rilievi

### Critical

Nessuno.

### Important

1. **Righe 45, 56, 65, 98 (e 5, 85): «S15 non eseguito» contraddice il rapporto stesso e ciò che lo script fa.** Il rapporto dice che la sonda ha creato il Project `<repo di prova>-s15` (riga 5) e che era «già cancellato dalla sonda» (riga 85), ma dice anche che S15 «non è stato eseguito» perché dipendeva da S1. `probe.py:712-719` mostra l'ordine: S15 crea il Project, lo cancella, fa la lettura `FieldByName` con l'id cancellato, e **solo dopo** si ferma per `status` mancante. Quindi S15 ha fatto tre chiamate sull'account vero (una creazione e una cancellazione di Project) e la risposta per l'id inesistente è stata ottenuta ma non registrata. Perché conta: è un rapporto di ciò che è successo su GitHub vero, e chi scrive C4b legge due cose incompatibili; in più «non eseguito» nasconde scritture fatte. La parola viene dal ledger (riga 17: «S2, S3 e S15 non eseguiti»), quindi l'autore non poteva saperlo dalle fonti ammesse: serve una riga di rettifica del controller nel ledger. Correzione: in S15 e nelle sezioni «diversi», «non visti» e «limiti» scrivere «S15 fermato a metà: ha creato e cancellato il Project `<repo di prova>-s15` e ha fatto la lettura con l'id cancellato, poi si è fermato perché mancava il campo `Status` di S1; la risposta non è stata registrata, il fatto non è visto». S2 e S3 restano «non eseguiti» (chiedono `status` alla prima riga). Stessa precisione, minore, per S1 (riga 31): il Project è stato creato e `Status` letto (`probe.py:478-479`), ma il passo è caduto prima di registrarli: «non registrate» è più esatto di «non lette».

### Minor

1. **Riga 7**: «Fuori dalla guardia c'è solo la creazione del repo di prova». Fuori dalla guardia ci sono anche il `gh auth refresh` dell'utente, la copia del login nel file del token e la ricerca nei file degli altri progetti (ledger 9-11, dette poi alla riga 76-77). Scrivere «delle chiamate a GitHub del controller, fuori dalla guardia c'è solo…» e rimandare alla fermata `ambiente` per il resto.
2. **Righe 34 e 57 (S4)**: il `false` dello script non viene dal token: `probe.py:727-733` lo calcola dai passi «crea, campo, aggiunta», e «campo» manca perché S1 è caduto. Dirlo in mezza riga, così nessuno legge «il solo `project` non basta».
3. **Riga 52 (S22)**: «(quindi corpo e autore non confrontati)» è una deduzione; la bozza dà solo `false` per tutti e tre. Scrivere «corpo e autore risultano falsi negli esiti, perché l'issue non era in lista».
4. **Righe 37 e 39 (S7, S9)**: manca la classe che la bozza riporta (`transient`). È il motivo della Ruling su `REJECTED_GRAPHQL_TYPES`: oggi `NOT_FOUND` è classificato `transient`, il Task 5 lo sposta.
5. **Riga 60**: la Ruling su `REJECTED_GRAPHQL_TYPES` non nomina il task che cambia (il brief lo chiede; `sonda.md` riga S15: il Task 5 allinea `classify` e `fakegh`). **Riga 58**: «nessun task di C4a cambia» non è nel ledger: toglierlo o farlo confermare.
6. **Tabella e riga 66 (S21)**: nella tabella è `diverso dall'atteso`, nei «non visti» è «non osservabile». Va bene (bozza e ledger dicono «diverso»), ma una frase alla riga 58 che lega le due cose aiuta: «diverso nel valore letto; non osservabile per la domanda sul solo `project`».
7. **Riga 9**: «17 fatti visti» comprende 3 non osservabili e 2 diversi. Aggiungere il dettaglio: 8 come atteso, 4 dati, 3 non osservabili, 2 diversi.
8. **Riga 78**: la domanda è tra «» ma è accorciata rispetto a `sonda.md` (manca «(sito, email o telefono)»); e «non manda un avviso» è una regola tratta da una sola prova: «in questa prova non è arrivato nessun avviso».
9. **Righe 83 e 85**: «Ha toccato solo ciò che era nel file dei creati» è il progetto dello script (`sonda.md`), non un fatto visto; «cancellato» per il primo Project è dedotto, la bozza dice «assente». Scrivere «per come è fatto lo script» e «riletto assente».
10. **Riga 76**: il dettaglio sulle chiavi trovate negli altri progetti dell'utente (quante e di che tipo) non è chiesto dal brief e finisce in un repo pubblico. Basta «non ha trovato una chiave adatta».

## Valutazione

**Qualità del task:** Da correggere

**Motivo:** Il rapporto è fedele alle fonti ammesse, completo e pulito (tutti i controlli del testo a zero, `tests.test_docs` verde), ma dice «S15 non eseguito» mentre il passo ha creato e cancellato un Project sull'account vero, e si contraddice con le righe 5 e 85. La correzione è piccola (quattro frasi), ma chiede prima una riga di rettifica del controller nel ledger.
