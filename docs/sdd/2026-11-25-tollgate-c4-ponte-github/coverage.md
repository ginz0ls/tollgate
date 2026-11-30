## Copertura

**Progetto 4, 7, 8 e riga C4 del piano principale → task o rinvio.**

| Punto | C4a | Rinvio e motivo |
|---|---|---|
| 4.1 Project dell'account con una scheda per repo | operazioni `project`, `draft` (6) | C4b: la scheda e il suo contenuto dipendono da S1 e da `scope repo` |
| 4.1 fette unite su fette totali; issue chiuse su issue totali | `repo_counts` (6) | C4b (calcolo da GitHub, progetto 8); le fette sono di C5 |
| 4.1 fase, cose che aspettano l'utente, ultima attività, CI | `field_value` (6) | C4b (S17 per la CI) |
| 4.2 Project per repo con lavori medi e grandi, issue madre e sotto-issue | `item`, `sub_issue` (6) | C4b (bacheca), C5 (sotto-issue delle fette) |
| 4.2 colonne per stato | `field` (6) | C4b: dipendono da S1 e S2 |
| 4.2 eventi mostrabili come campi o commenti | `field_value`, `comment` (6); filtro (8) | C4b: quali eventi; il filtro è già sul percorso |
| 4.2 bacheca di progetto accesa o spenta in `tollgate.toml` | `[board] enabled` (2) | C4b: la chiave della bacheca di progetto |
| 4.3 a chi tocca (tre valori) | `field_value` (6) | C4b, con `turn.waiting_on` di C1 |
| 4.3 ruoli: tollgate non gestisce permessi | nessun codice di permessi (Global Constraints) | |
| 4.3 avvisi con l'assegnazione, e ritorno a com'era | `assignee` (6, 7) | C4b: dove si ricorda chi era assegnato; S13 |
| 4.4 solo il codice, mai il modello | 9 (svuotatore); decisione 4 (`board` del coordinatore); Global Constraints | |
| 4.4 aggiornamenti dagli eventi | `submit` (8) | C4b: i produttori |
| 4.4 quando: comandi, hook, avvio di sessione, comando esplicito | `kick` alla fine di ogni hook e `board sync` (9); i comandi del modello passano dal `PostToolUse` di Bash | un comando lanciato nel terminale dell'utente aspetta il primo hook (decisione 17) |
| 4.4 nessun workflow di Actions; token solo sulla macchina | decisioni 3, 7; Global Constraints | |
| 4.4 solo l'account personale | `viewer` e `find_or_create_project` (6) | |
| 4.4 token separato, permessi minimi, configurato da `/tollgate:setup`, mai letto né stampato | 1, 2; decisioni 2-5, 7, 10 | |
| 7 Va su GitHub (titoli come dato, stato, fase, livello, taglia, a chi tocca, numeri, link, CI, costo, attese, esito dei cicli) | tipi di `KINDS` (7); link di github.com ammessi dal filtro (8) | C4b: i campi concreti |
| 7 Non va mai: note di ricerca, comandi negati e veti, rilievi, ruling, percorsi, nome utente, host, token, pagine di terzi | 8 (`check` strutturale, canarini strutturali, `test_submit_callers_are_covered`), 9 (canarini fino alla chiamata, filtro unica strada), 1 (`redact`) | C4b e C5: ogni produttore aggiunge il suo caso dei canarini; in C4a i testi interni restano fuori perché nessun codice li mette in un payload (decisione 19) |
| 7 Stessa regola per privati e pubblici | 8 (nessun interruttore per repo) | |
| 7 `host` della busta non va su GitHub | 8 (`host`) | |
| 8 Coda: non aspettare mai, tentativi, attesa crescente | 7, 9; decisioni 13, 17 | |
| 8 Idempotenza | 6, 7; decisioni 12, 15 | |
| 8 Più computer: lavori per (`repo_key`, `issue`) | chiave (7) | |
| 8 La macchina che possiede un lavoro | | C4b: si scrive dopo la sonda, sulle schede reali |
| 8 Campi del repo calcolati da GitHub | `repo_counts` (6) | C4b |
| 8 Lavoro sconosciuto = di un'altra macchina | | C4b (allineamento) |
| 8 Allineamento e controllo all'avvio | | C4b |
| 8 Spento | 2, 8, 10; decisione 6 | |
| Piano principale C4: token e `/tollgate:setup` | 2 | |
| Piano principale C4: coda (tentativi, attesa, idempotenza, `sync`) | 7, 9 | |
| Piano principale C4: macchina, bacheca principale, bacheca di progetto, avvisi, allineamento | 6 (operazioni) | C4b |
| Piano principale C4: test di ciò che va su GitHub | 8, 9 | |
| Piano principale C4: campo `queue` della fotografia | 10 | |
| Piano principale C4: `[board]` per spegnere tutto | 2 | C4b: le altre chiavi |
| Piano principale C4, finita quando: `fakegh` esteso ai Projects, sonda, revisione finale | 3, 5; 4; istruzioni d'esecuzione | |

**Punti aperti del brief di scrittura → decisione o task.**

| Punto aperto | Dove si chiude |
|---|---|
| Il token: nome, dove, come lo configura il setup, come si capisce che manca; fermata `scope repo` | decisioni 2-6; Task 2; «La sonda» |
| La sonda: preparazione, fatti, quando, chi, pulizia, rapporto | decisioni 24, 25; «La sonda»; Task 3, 4 |
| La coda: migrazione 8, voce, attese, abbandono, `sync`, API per C5 con i titoli come dato | decisioni 11-14, 18; Task 7, 8; «Interfacce» |
| Le scritture non idempotenti | decisione 15; «Le scritture verso GitHub»; Task 6 |
| Quando si svuota, durata in un hook, due processi | decisione 17; Task 9 |
| La macchina che possiede un lavoro | C4b: dipende dalle schede reali (S1) |
| La scheda del repo calcolata da GitHub, chiamate, limiti | C4b; C4a dà `repo_counts` e i fatti S16 |
| I nomi: colonne, campi, comandi, `[board]`, `queue` | comandi e `queue`: decisioni 4, 21; `[board] enabled`: decisione 6; colonne e campi: C4b |
| Gli eventi mostrabili | C4b; il filtro è già nel percorso (decisione 19) |
| L'allineamento | C4b |
| Gli avvisi | operazioni (Task 6); il resto C4b (S13) |
| `fakegh` esteso | Task 3, 5 |
| Il rinvio F6 di C1 | decisione 20; Task 8 |
| Sicurezza fin dal progetto | decisione 28; «Cosa può andare storto» in ogni task; Review Focus |
| C4 troppo grande | decisione 1 (utente) |
| Quale revisione della spec | decisione 26 |
| Quali rinvii chiude C4 | decisione 27; qui sotto |

**Rinvii della sezione 8 del piano principale.** C4a chiude «Da C1 (rilievo F6), per C4» e «Da C2, `[review] models` non validato» (tocca `config`, decisione 27). Restano: «Da C1, riga 6» (di C5, tocca `plan` e la taglia); «Da C1, riga 18» (di C6, prova dal vivo); le voci 1-9 di «Dopo C» (non sono di C4); i rinvii di C2 sulle regole e le pagine approvate (C4a non tocca i profili), sulla riga `Sicurezza:` in `registra` (prima della prova di C6), sui test di `rules-database` e `rules-frontend` che stampano il valore (C4a non tocca quei file), su `implementer-security` senza `node` (progetto JavaScript vero).

