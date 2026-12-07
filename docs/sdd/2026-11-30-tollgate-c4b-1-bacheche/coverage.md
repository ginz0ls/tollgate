<!-- copiato da docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md, righe 508-592 -->

## Copertura

**Progetto, sezioni 3.1, 4 e 8.**

| Punto | Task (parte) | Rinvio e motivo |
|---|---|---|
| 3.1 piccolo: solo la scheda del repo | 6 (1) | |
| 3.1 medio: «i task del piano come voci della scheda» | 6 (1): solo il conteggio | titoli dei task fuori dalla sezione 7 |
| 3.1 grande | 6 (1) | sotto-issue: C5 |
| 4.1 una scheda per repo, issue chiuse, fase, ultima attività, CI | 5, 6 (1) | |
| 4.1 fette unite su fette totali | 5 (1) | `—` fino a C5 |
| 4.1 quante cose aspettano l'utente | 5 (1), 10 (2) | conta le issue (decisione 6); nella parte 1 solo le assegnazioni a mano; l'agente fermo su un veto degli effetti conta come attesa (decisione 4, `shown_turn`), con il costo scritto |
| 4.2 Project per repo con lavori medi e grandi | 5, 6 (1) | |
| 4.2 colonne per stato | 3, 5 (1) | |
| 4.2 eventi mostrabili (anche PR aperta e unita) | 3, 6 (1): campi | nessun commento |
| 4.2 accesa o spenta | 6, 7 (1) | come si spegne: decisione 19 |
| 4.3 a chi tocca | 6 (1) | |
| 4.3 ruoli | nessun codice | |
| 4.3 avvisi e ritorno a com'era (utente 30/11/2026) | 10-13 (2) | |
| 4.4 solo il codice; dagli eventi; quando | 6 (1), 14 (2) | |
| 4.4 nessun workflow di Actions | Global Constraints | |
| 4.4 solo l'account personale | 5, 6 (1) (decisione 18) | |
| 4.4 token, permessi, setup | 1, 7 (1), 15 (2) | |
| 8 coda e idempotenza | C4a; 2, 5 (1), 9 (2) | |
| 8 la macchina che possiede un lavoro | 14 (2) | |
| 8 campi del repo calcolati da GitHub | 5 (1) | |
| 8 lavoro sconosciuto | 14 (2) | |
| 8 allineamento | 14 (2) | fette create a mano: C5 |
| 8 spento | C4a; 6, 7 (1); 13 (2) | |

**Riga C4b del piano principale.**

| Voce | Dove |
|---|---|
| Sonda e `scope repo` | fatta il 30/11/2026; decisione 2, Task 1 (1) |
| Come avvisare | decisioni 20-29; Task 10-13 (2) |
| La macchina che possiede ogni lavoro | decisione 25; Task 14 (2) |
| Bacheca principale | decisione 6; Task 3-6 (1) |
| Bacheca di progetto | decisioni 4, 5, 9; Task 3-6 (1) |
| Campi o commenti | decisione 9 (1) |
| Avvisi e ritorno a com'era | decisioni 20, 21; Task 10 (2) |
| Allineamento e controllo all'avvio | decisione 26; Task 14 (2) |
| Nomi | Task 3 (1) |
| Chiavi di `[board]` | decisione 17; Task 6 (1) |
| Canarini estesi | Task 6 (1), Task 13 (2) |
| Finita quando | Task 1-16; una revisione finale per parte |

**«Da C4a, per C4b».**

| Voce | Dove o rinvio |
|---|---|
| I fatti non visti | S1, S2, S3, S15, S21 visti nella sonda di C4b; S4 (parte dell'agente) non osservabile: `AUTH_GRAPHQL_TYPES` provvisorio; S18 non si provoca (la parte 2 ne tiene conto nella decisione 21); S19 non osservabile: nessuna azione; `issue_get`, `assignees_remove` (parte 2), `comments_list`, `comment_create` (C5): solo `fakegh` fino a C6 |
| I cinque documenti nuovi | decisione 16, Task 4 (1); prima prova vera all'uso e con C6; lo dice il rapporto prima del merge della parte 1 |
| Il token largo | chiuso, Task 1 (1) |
| S22 e il doppione | C5 |
| Gli avvisi | parte 2 |
| Tipi sconosciuti | Task 2 (1) |
| Due bacheche con lo stesso titolo | Task 5 (1); bacheca di progetto anche Task 14 (2) |
| `KINDS` non si copia | rispettato |
| Motivo di blocco nuovo | nessuno |
| `kick` legge il token | decisione 14 (1) |
| Dal checkout di sviluppo | vale anche per `board telegram set|status|remove` (2) |
| Campo senza opzioni | Task 5 (1) |
| F4, F5, F6 | Task 2 (1) |

**I 16 minori rinviati dal triage di C4a.**

| Riga | Dove o rinvio |
|---|---|
| 1 `flow/gh.py:28` | Task 14 (2) |
| 5 `Reply.errors` da un corpo REST | nessuna REST nuova: nota per C5 |
| 15 `expansion_json` | «Dopo C» |
| 28, 30, 31, 32 script della sonda | a chi la rilancia (C6) |
| 38 `fakegh` più gentile | Task 4 (1); commenti: C5 |
| 39 campo senza opzioni | Task 5 (1) |
| 40 corpo della bozza | Task 5 (1) |
| 41 più di 100 issue; commenti | C5 |
| 45 `Kind` e `deepcopy` | rispettato |
| 53 forme sorelle di `//host` | C6 |
| 57 `bin/tollgate`; limiti senza test | `bin/tollgate`: Task 2 (1); i limiti dichiarati della guardia restano scritti nella spec 12.2 (un test proverebbe solo che il limite esiste) |
| 59 tipi sconosciuti | Task 2 (1) |
| 65 più punti | decisioni 11, 14; `log_error`: Task 13 (2); gli altri cosmetici |

**Idee per dopo.** Rispondere da Telegram (approvare o rispondere a tollgate dal telefono): dopo C (scelta dell'utente dell'1/12/2026); i punti da decidere allora sono nel piano principale di C, sezione 8, «Dopo C».
