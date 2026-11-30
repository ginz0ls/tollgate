## Modelli (scelta dell'utente del 22/11/2026)

**Mai sonnet né haiku, per nessun subagente.** Indica sempre il modello a ogni lancio. Il parametro `model` di `Agent` accetta solo un alias (`fable`, `opus`).

| Chi | Modello |
|---|---|
| Analista dello scan pre-flight | Fable |
| Chi scrive codice e test: Task 1, 2, 3, 5, 6, 7, 8, 9, 10; i documenti del Task 11 | opus |
| Chi scrive il rapporto della sonda (Task 4, Step 5) dalla bozza di `probe.py rapporto` e dal ledger, mai da `esiti.json` | opus |
| Giri di correzione su codice, test, documenti d'uso, spec, progetto e piano principale, anche dopo la revisione finale | opus |
| Revisore di ogni task, ri-revisioni mirate, revisione del rapporto della sonda | Fable |
| Revisione finale dell'intero ramo e sua ri-revisione | Fable |
| La sonda su GitHub vero (Task 4, Step 1-4) | nessun subagente: solo il controller |

C4a non lancia `claude -p` né eval: nessun modello gira fuori dai subagenti della sessione.

