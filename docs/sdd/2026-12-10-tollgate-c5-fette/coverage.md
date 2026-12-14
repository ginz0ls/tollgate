## Copertura

**Progetto, sezione 5.**

| Punto | Task | Rinvio e motivo |
|---|---|---|
| Le fette si leggono da `## Fette previste`, con le dipendenze | 1 | |
| Si crea dopo `approve spec` di un lavoro grande | 6 | |
| La madre è l'issue da cui è partito il lavoro, aperta fino al merge dell'ultima fetta | 7, 4 (decisioni 1, 8) | |
| Una sotto-issue per ogni fetta da 1 a n | 5, 6 | |
| La PR della fetta 1 chiude la sua sotto-issue, non la madre; chi costruisce controlla il gate e il blocco JSON | 8, 9 | |
| La madre la chiude tollgate quando tutte le sotto-issue sono chiuse | 4, 7 | |
| Autorizzazione: il sì della taglia grande, una per tutte le fette | 6 (nessun `approve effect` in più) | |
| Titoli non fidati, come dato | 5 (canarini), 6 | |
| Le fette dalla 2 dopo il merge della fetta 1 | già nel nucleo (`_slice`: la spec deve stare sul ramo predefinito), 10 | |
| `start --spec` rifiuta una fetta con una dipendenza non unita e dice quale | 10 | |
| Due fette senza dipendenze aperte in parallelo | 10 (il controllo guarda solo le dipendenze) | |
| Una spec senza dipendenze: ogni fetta dopo la precedente | 1 | |

**Progetto, altre sezioni.**

| Punto | Task | Rinvio e motivo |
|---|---|---|
| 3.1 la riga «grande» | invariata | |
| 4.2 la bacheca di progetto mostra madre e sotto-issue | 6 (decisione 19); `Fette` della bacheca principale già da C4b | |
| 7 la lista «non va mai» | 5 (canarini), 4 | |
| 8 lo spento | 5, 6, 8, 10 | |
| 8 «le fette create a mano restano a C5» | 10 (decisione 11: avviso, nessun controllo delle dipendenze; nessuna sotto-issue creata per loro) | |
| 8 più computer | 10 (decisione 18: `adopt`; decisione 11: `start --spec` da GitHub) | |
| 10 fotografia con le dipendenze | 11 | |
| 12 la forma delle dipendenze a chi costruisce | 1 (decisione 2) | |
| 12 e piano principale (rischi): API delle sotto-issue non disponibili per l'account | 5, 8 (decisione 7: voce `sub_issue` `abandoned` → `Closes #N`), 10 (avviso) | |
| 13 test senza rete | tutti | la prova dal vivo è di C6 |
| 14 vincoli | Global Constraints | |

**Piano principale, riga C5.**

| Voce | Task |
|---|---|
| Dipendenze in `## Fette previste` (forma `3. Titolo (dopo 1, 2)`) | 1 |
| Dopo `approve spec <n>` con n > 1 le sotto-issue 1..n con le dipendenze, attraverso la coda | 5, 6 |
| La madre aperta fino all'ultima fetta e chiusa da tollgate | 4, 7 |
| `prbody` con `Closes #<sotto-issue>` e il gate che legge il blocco JSON | 8, 9 |
| `start --spec` che rifiuta una dipendenza non unita e dice quale | 10 |
| Il campo `depends_on` della fotografia | 11 (con `slice_of`, decisione 15) |
| Test senza rete; revisione finale chiusa | tutti; istruzioni d'esecuzione |

**Piano principale, sezione 8, voci per C5.**

| Voce | Task | Rinvio e motivo |
|---|---|---|
| `plan` in due transazioni (riga 160) | 2 | |
| S22 e il doppione (riga 178) | decisione 12, 12 (pagina) | nessun codice: il doppione non è collegato e non conta |
| `KINDS` non si copia con `deepcopy` (riga 182) | 4 (vincolo) | |
| `field_value` senza `_own_repo` (riga 198) | 4 | |
| Cache di `RepoCounts` (riga 199) | | **rinviata a C6**: C5 non chiama `repo_counts` |
| `Reply.errors` da un corpo REST (riga 203) | 4 | |
| `claim_board` e i tipi d'errore (riga 230, M1) | 2 | |
| `HOLD_WHILE_PENDING` con un tipo che elenca sé stesso (riga 235) | 4 | |
| Docstring di `ghops.align` (riga 239) e di `_repo_card` (triage di C4b-2, riga 22) | 4 | |

**Lezioni di C4b** (nelle istruzioni d'esecuzione): conferma `si` (Task 2); il resto sta in `2026-12-10-tollgate-c5-esecuzione.md`.
