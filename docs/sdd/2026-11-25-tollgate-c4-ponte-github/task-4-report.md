# Task 4, Step 5 — report dell'autore del rapporto

Scritto `docs/verifiche/2026-11-25-c4-sonda.md` (commit `f6960a1`, «tollgate C4a: sonda su GitHub vero, rapporto»), solo dalla bozza, dal ledger, da `sonda.md` e dalla forma di `2026-11-22-c2-prova-flusso.md`. Nessun altro file di `sonda-c4/` aperto, nessun `gh`, nessuna rete.

Sezioni: testa (data 28/11/2026, controller, `probe.py`, profilo `c4`, 45 + 16 chiamate, nessuna rifiutata), `Esito: riuscita con differenze`, il token usato (login di `gh` con `project` aggiunto; conseguenze per S4, S6, S21), tabella S1-S22 con atteso, visto in parole, esito, a chi serve; fatti diversi con le Ruling (S1, S4, S21, S22, S7/S9 per S15, S11/S12 con D22); fatti non visti; fermate con le risposte; pulizia; limiti. Gli id di nodo nei messaggi di S7 e S9 sono `<ID>` (nella bozza S7 aveva `<ID-PROGETTO>`).

## Controlli
1. `python3 -B -m unittest tests.test_docs`: 7 test, OK.
2. Nome del repo di prova (`C4_REPO` dopo la barra) e login (`OWNER`), letti da `ghguard.py` con `ast` e confrontati senza distinguere le maiuscole: 0 righe e 0 righe.
3. Forme di token: 0; `/home/`: 0; `MEGA`: 0.
4. `^| S[0-9]* |`: 22; `^Esito: riuscita con differenze$`: 1.
5. Riletto a mano.

## Dubbi
- S4: la bozza dice «diverso dall'atteso», il ledger lo chiama non osservabile (Ruling: «non è negativo ma non osservabile»). Nella tabella ho messo `non osservabile` e nella sezione delle differenze ho scritto che lo script l'aveva segnato diverso. Se si preferisce l'esito della bozza, si cambia una cella.
- S21 l'ho lasciato `diverso dall'atteso` (come la bozza e il ledger), spiegando che la parte «solo `project`» non è osservabile.
- S16 e S17 hanno l'esito `dato` della bozza anche se il visto coincide con l'atteso.

## Fix round 1

Commit nuovo «tollgate C4a: rapporto della sonda, correzioni del giro 1 di revisione», solo sul rapporto.
- Important: S15 «fermato a metà» (Project `-s15` creato e cancellato, lettura con l'id cancellato fatta, risposta non registrata) in tabella, «diversi», «non visti», «limiti» e pulizia; S2 e S3 «non eseguiti, nessuna chiamata»; S1 «creato, non registrato».
- Minori 1-10: fuori dalla guardia solo la creazione del repo, tra le chiamate a GitHub del controller; S4, il «basta: no» viene dal campo mancante; S22, corpo e autore falsi negli esiti; classe `transient` in S7 e S9; Ruling `REJECTED_GRAPHQL_TYPES` al Task 5, tolto «nessun task di C4a cambia»; S21 «diverso nel valore, non osservabile per il solo `project`»; dettaglio dei 17 fatti visti (8, 4, 3, 2); domanda di S13 intera, «in questa prova» e la nota del ledger; pulizia «per come è fatto lo script» e «riletto assente»; chiavi degli altri progetti ridotte a «non ha trovato una chiave adatta».
- Controlli: test_docs 7 OK; repo 0, login 0; token 0, `/home/` 0, `MEGA` 0; righe S 22; riga Esito 1.
