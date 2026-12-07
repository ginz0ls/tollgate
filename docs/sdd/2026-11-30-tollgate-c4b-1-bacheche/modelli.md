## Modelli (scelta dell'utente del 22/11/2026)

**Mai sonnet né haiku, per nessun subagente.** Indica sempre il modello a ogni lancio. Il parametro `model` di `Agent` accetta solo un alias (`fable`, `opus`).

| Chi | Modello |
|---|---|
| Analista dello scan pre-flight | Fable |
| Chi scrive codice, test e documenti: Task 1-8 (parte 1) | opus |
| Giri di correzione su codice, test, documenti d'uso, spec, progetto e piano principale, anche dopo la revisione finale | opus |
| Revisore di ogni task e ri-revisioni mirate | Fable |
| Revisione finale dell'intero ramo e sua ri-revisione | Fable |

C4b non lancia `claude -p` né eval, e non fa sonde: nessun modello gira fuori dai subagenti della sessione.
