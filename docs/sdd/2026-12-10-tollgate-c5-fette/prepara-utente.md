## Cosa prepara l'utente

**Prima dell'esecuzione: niente.** Il token delle bacheche è già nel file da C4a.

**Dopo il merge e l'aggiornamento del plugin**, una volta per ogni repo con tollgate: in quel repo lancia `/tollgate:init --update`. Tollgate prepara un ramo `tollgate-config/0.3.0` con il gate nuovo; apri la PR, aspetta che i controlli siano verdi e uniscila. Finché un repo non è aggiornato, `/tollgate:start` lo ricorda; la PR della prima fetta di un lavoro grande in quel repo sarebbe rossa.

**Per scrivere una spec con più fette:** nella sezione `## Fette previste` scrivi le fette numerate da 1, una per riga. Se una fetta deve aspettare altre fette, aggiungi in fondo alla riga `(dopo 2)` o `(dopo 1, 3)`. Senza nessuna parentesi ogni fetta aspetta la precedente. **Attenzione:** appena scrivi una parentesi `(dopo …)` in una riga, le righe senza parentesi aspettano solo la fetta 1; se vuoi una catena, scrivi la parentesi su tutte. Le fette vanno numerate 1, 2, 3… in ordine (non `1.` ripetuto).
