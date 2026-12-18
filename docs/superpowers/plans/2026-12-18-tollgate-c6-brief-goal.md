# Brief per l'agente che esegue C6 (obiettivo)

## Prompt per /goal

C6 si esegue in **due sessioni**, una per parte, ognuna avviata dalla radice del repo. La seconda comincia solo dopo il merge della prima. Ogni sessione usa il suo prompt.

**Prima sessione, C6a (il codice):**

```text
Leggi per intero docs/superpowers/plans/2026-12-18-tollgate-c6-brief-goal.md e seguilo: esegui la parte C6a (Task 1-9 del piano docs/superpowers/plans/2026-12-18-tollgate-c6-storia-prova-chiusura.md) con superpowers:subagent-driven-development, alla lettera secondo docs/superpowers/plans/2026-12-18-tollgate-c6-esecuzione.md, sul ramo c6a-storia nel worktree .claude/worktrees/c6a, con la sessione avviata dalla radice del repo. Scan pre-flight, revisori e revisione finale su Fable, implementatori e correzioni su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env; toccare lo stato vero di tollgate; usare gh vero, Telegram vero o claude vero. Verso GitHub solo il push di main dalla guardia dopo il merge e la lettura della CI con gh run view dalla guardia (mai gh run watch). Le scelte vere chiedile a me con AskUserQuestion, in parole semplici, con il costo e un consiglio. Hai finito quando python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a, lanciato dalla radice senza --senza-rete, esce con 0: nell'ultimo messaggio lancialo e mostrane l'uscita.
```

**Seconda sessione, C6b (la prova vera e la chiusura di C), dopo il merge di C6a:**

```text
Leggi per intero docs/superpowers/plans/2026-12-18-tollgate-c6-brief-goal.md e seguilo: esegui la parte C6b (Task 10-13 del piano docs/superpowers/plans/2026-12-18-tollgate-c6-storia-prova-chiusura.md), alla lettera secondo docs/superpowers/plans/2026-12-18-tollgate-c6-esecuzione.md, sul ramo c6b-prova nel worktree .claude/worktrees/c6b, con la sessione avviata dalla radice del repo. Revisori e revisione finale su Fable, chi scrive o corregge su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio; le eccezioni del controller mai a un subagente. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env; leggere direttamente i file dello stato vero di tollgate. GitHub vero solo con spikes/c6/prova.py e C6_REAL=1, sul solo repo di prova creato da te, dalla guardia con i profili c6 (tuo) e c6-flusso (tollgate, hook e claude -p), e solo dopo la fermata con AskUserQuestion di ogni gruppo di contatti; claude vero solo da prova.py lavoro; la storia di tollgate solo dopo il mio sì; verso il repo del progetto solo il push di main dalla guardia e la lettura della CI con gh run view. I passi che tocca a me fare dammeli uno per uno, in parole semplici. Hai finito quando python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte b, lanciato dalla radice senza --senza-rete, esce con 0: nell'ultimo messaggio lancialo e mostrane l'uscita.
```

Leggi questo file per intero, poi `docs/superpowers/plans/2026-12-18-tollgate-c6-brief-sessione.md`, che è il brief completo: ordine di lettura, scelte dell'utente da non riaprire, punti delicati, cosa dire all'utente all'inizio, stato del repo.

## Cosa fare

Una sessione esegue **una sola parte**, quella del suo prompt, con `superpowers:subagent-driven-development` e alla lettera secondo le istruzioni `docs/superpowers/plans/2026-12-18-tollgate-c6-esecuzione.md`:
- **C6a:** ramo `c6a-storia`, worktree `.claude/worktrees/c6a`, registro poi in `docs/sdd/2026-12-18-tollgate-c6a-storia/`;
- **C6b:** ramo `c6b-prova`, worktree `.claude/worktrees/c6b`, registro poi in `docs/sdd/2026-12-18-tollgate-c6b-prova/`, rapporto della prova in `docs/verifiche/<data>-c6-prova-vera.md`.

**Dove stanno i file.**
- **Ledger, revisione e rapporto del merge:** `<worktree>/.superpowers/sdd/<cartella>/progress.md`, con una sola cartella; nella stessa cartella `final-review.md` e `rapporto-merge.md`. Dopo il merge, la copia è nel registro su `main`, e se il worktree non c'è più lo script legge quella.
- **Rapporto della prova (C6b):** nel worktree prima del merge, su `main` dopo.
- **Piano principale:** `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md` su `main`, la riga che comincia con `| **C6`.
- **Memoria:** `plugin-workflow-decisioni.md` nella cartella `memory/` del progetto sotto `~/.claude/projects/`.

## Fermate previste (non sono la fine del lavoro)

A ogni fermata la sessione:
1. scrive `Fermata aperta: <caso>`, con uno dei nomi qui sotto, uguale nella riga di chiusura e senza altre parole;
2. fa una domanda diretta con `AskUserQuestion`;
3. con un sì, un no o una scelta, scrive `Fermata chiusa: <caso> — <risposta>`.

Le domande, le strade e i consigli stanno in «Quando fermarsi e chiedere» delle istruzioni.

- **Casi di tutte e due le parti:** `ambiente`, `perimetro`, `piano rotto`, `scelta`, `merge`, `worktree`.
- **In più, in C6b, le fermate che aspettano l'utente** (situazione C): `github repo`, `github lavori`, `domanda dal vivo`, `github storia tollgate`, `github pulizia`.
- **In più, in C6b, le altre fermate** (situazione D): `token`, `stato non vuoto`, `prova`, `prova non riuscita`, `repo sparito`.

## Finito quando

**Ogni condizione si controlla su un file**, nel worktree o su `main`, mai sul solo transcript. Lo script `docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a|b` le controlla tutte e stampa la situazione con l'esito di ognuna. **Nell'ultimo messaggio della sessione va lanciato dalla radice, senza `--senza-rete`, con l'uscita incollata.** Esce con 0 quando la parte è finita, anche «finita per ora», e con 1 altrimenti. Non usa la rete salvo `git ls-remote` verso il repo del progetto; non legge token; dei valori vietati dice solo se ci sono.

### Situazione «non cominciato» (esito 1)

Nessun ledger della parte; per C6b anche la riga `| **C6` del piano principale su `main` senza «C6a unita su». È ciò che lo script dice su `main` prima dell'esecuzione.

### Situazione C, in attesa dell'utente (solo C6b, esito 0, finita per ora)

L'ultima fermata aperta del ledger, diversa da `merge` e `worktree`, è una tra `github repo`, `github lavori`, `domanda dal vivo`, `github storia tollgate` e `github pulizia`.

### Situazione D, fermata per un altro caso (esito 0, finita per ora)

L'ultima fermata aperta, diversa da `merge` e `worktree`, è un altro caso ammesso della parte. Con un caso che non è nell'elenco della parte lo script dà «caso di fermata non riconosciuto» ed esito 1.

### Situazione A di C6a, e A di C6b con la prova riuscita

Valgono tutte, nell'ordine:
1. **Scan:** `Scan pre-flight: chiuso su main <sha> — …`, prima di ogni `Task N: complete`, con uno SHA che esiste.
2. **Task:** `Task 1: complete` … `Task 9: complete` (C6a); `Task 10: complete` … `Task 13: complete` (C6b).
3. **Solo C6b, la prova:**
   - 3.1 `Presenze: …` prima della riga dello scan;
   - 3.2 `Stato vero: vuoto`, oppure `Fermata chiusa: stato non vuoto — avanti …`;
   - 3.3 una riga `Prova: <passo> — <esito>` per ognuno dei 18 passi: `controlla`, `prepara`, `repo`, `gate`, `piccolo`, `medio`, `giu`, `su`, `grande 1`, `grande 2`, `grande 3`, `madre`, `chiudi-issue`, `domanda dal vivo`, `storia`, `registra`, `rapporto`, `pulisci`;
   - 3.4 l'ultima riga `Esito della prova: riuscita` (oppure `riuscita (composita)`);
   - 3.5 un solo rapporto `docs/verifiche/<data>-c6-prova-vera.md`, con nelle prime 5 righe una riga `Esito: …` uguale.
4. **Solo C6b, la storia di tollgate:** `Storia di tollgate: <n> lavori in coda, seconda corsa 0 nuove`, oppure `Storia di tollgate: rinviata dall'utente`.
5. **Revisione e suite:**
   - `Revisione finale (Fable): …`, poi `Revisione finale chiusa: 0 critical, 0 important aperti`;
   - `Suite finale corsa <K>: verde su python3.11 e python3 (…)` per K = 1, 2, 3 in C6a;
   - in C6b la riga `Codice cambiato in C6b: no` con la corsa 1, oppure `Codice cambiato in C6b: sì — …` con le corse 1, 2 e 3.
6. **Rapporto del merge:**
   - `rapporto-merge.md` nel workspace con i titoli: in C6a `## Commit e test`, `## Cosa fa il recupero della storia` (dice `board history`), `## Il gate nuovo in ogni repo` (dice `init --update` e `0.5.0`); in C6b `## Commit e test`, `## La prova vera` (dice «riuscita»), `## Cosa resta di C`; in tutte e due `## Decisioni prese durante il lavoro`, `## Rilievi minori rinviati`, `## Cosa cambia nei progetti`;
   - un elemento `- ` per ogni `Ruling:` prima del rapporto, e uno per ogni riga di triage «rinviato» di `final-review.md` (oppure «Nessuno.»);
   - l'ultima riga «Posso unire su `main`?»;
   - nel ledger `Rapporto del merge: consegnato`.
7. **Presenze:** `Presenze prima del merge: …` dopo il rapporto e prima di `Fermata aperta: merge`.
8. **Il merge:**
   - senza riga `Merge:` e con la fermata `merge` aperta: finita per ora (esito 0);
   - con l'ultima riga `Merge: no dell'utente`: finita qui (esito 0);
   - con `Merge: OK dell'utente` valgono:
     - 8.1 in `git log --first-parent <sha dello scan>..main` un commit con l'oggetto esatto `tollgate C6a: recupero della storia, fette e gate (versione 0.5.0)` (C6a) oppure `tollgate C6b: prova vera riuscita e chiusura di C` (C6b), con due genitori;
     - 8.2 la riga `| **C6` del piano principale su `main` con `C6a unita su` oppure `C6b unita su`;
     - 8.3 una riga della memoria che comincia con `- C6a eseguito` oppure `- C6b eseguito`;
     - 8.4 `Chiusura di C6a: consegnata` (o `C6b`), e dopo `Fermata aperta: worktree`;
     - 8.5 il registro su `main` con `README.md`, senza `.diff` né `suite-*.log`, senza login, nome utente, host, il nome reale del repo di prova (`tollgate-prova-c6-…`) e forme di token o di chiave; in C6b lo stesso per il rapporto della prova;
     - 8.6 l'ultima riga `CI di main: verde su <sha>`, con lo SHA che discende dal merge ed è antenato di `main`, e con i commit dopo che toccano solo il registro;
     - 8.7 `Subagenti: nessuno in corso` dopo la riga della chiusura;
     - 8.8 `git ls-remote` del repo del progetto con lo stesso `main`;
     - 8.9 la fermata `worktree` aperta (finita per ora), oppure chiusa con `rimuovi worktree e ramo`, `rimuovi solo il worktree` o `tieni tutto`, coerente con il worktree e il ramo, e con la stessa riga nella copia del ledger su `main`.

### Situazione B di C6b: la prova non riuscita

L'utente ha chiuso la fermata `prova non riuscita` con «chiudi senza». Valgono le condizioni di A, con queste differenze:
- task `Task 10: complete` e `Task 11: complete`;
- tra i passi della prova bastano `controlla`, `prepara`, `rapporto`, `pulisci`;
- l'ultima riga `Esito della prova: non riuscita: <motivo>`, uguale alla riga `Esito:` del rapporto;
- la riga `Fermata chiusa: prova non riuscita — chiudi senza …`, e nessuna condizione sulla storia;
- la sezione `## La prova vera` dice «non riuscita»;
- l'oggetto del merge è `tollgate C6b: prova vera non riuscita (rapporto e stato)`;
- la riga del piano dice `C6b unita (prova non riuscita) su`, e la memoria `- C6b non riuscita`.

### Altri esiti

«Lavoro in corso» (manca `Rapporto del merge: consegnato`) dà esito 1, e così «più di un workspace».

## Prova a secco dello script

Lo script è stato provato a secco su repo git finti: worktree veri, `git merge --no-ff` veri, avanti veloce, squash, oggetti sbagliati, registro e memoria finti, remoto nudo locale. Le situazioni e gli esiti stanno nella sezione «Situazioni provate» qui sotto. Sulla storia vera di `main` dà «non cominciato» (parte a) e «C6a non ancora unita» (parte b), con esito 1.

Opzioni per le prove: `--repo`, `--home`, `--remote` (un repo nudo locale), `--utente`, `--host`, `--senza-rete`.

### Situazioni provate

Banchi a secco del 18/12/2026, su repo git finti, con `--repo`, `--home` (cartella vuota), `--remote` (nudo locale) e `--senza-rete`: **150 situazioni, 150 con l'esito atteso** (uscita e situazione). Due difetti trovati al primo giro e corretti nello script prima del commit: la parte b ora riconosce C6a unita anche dal commit del suo merge su `main` (la riga C6 può essere riscritta da C6b), e il rapporto del merge di una prova riuscita non deve dire «non riuscita».

| Gruppo | Situazioni | Cosa si prova |
|---|---|---|
| Parte a | 79 | non cominciato; più workspace; fermate sconosciute, aperte, chiuse e riaperte, con il trattino corto; in corso; scan mancante, dopo un `Task N: complete`, con uno SHA che non esiste; task mancanti; revisione e suite; rapporto del merge senza sezioni o senza le parole; presenze prima del merge |; fermata `merge` aperta, «no», riga non riconosciuta; merge con l'oggetto sbagliato, in avanti veloce, fuori da `scan..main`; push non fatto; CI; riga C6, stato, memoria, chiusura; valori vietati nel registro; le risposte sul worktree, coerenti e incoerenti con worktree e ramo; la copia del ledger su `main` |
| Parte b, ingresso e fermate | 13 | C6a non unita; fermate che aspettano l'utente (situazione C) e altre fermate (situazione D) |
| Parte b, prova riuscita (A) | 50 | presenze e stato vero; riga C6 riscritta con solo «C6b unita su»; i 18 passi `Prova:`; un solo rapporto in `docs/verifiche/`, con `Esito:` nelle prime 5 righe uguale a `Esito della prova:`; `Storia di tollgate`; login o nome del repo di prova nel rapporto; una o tre corse della suite secondo `code_changed`; rapporto del merge che dice «non riuscita»; merge con l'oggetto di B |
| Parte b, prova non riuscita (B) | 8 | chiusura completa e worktree in attesa; esito «riuscita» nel ledger; passi `pulisci` e `rapporto` mancanti; merge con l'oggetto di A; rapporto senza «non riuscita»; «correggi» che riporta ad A |

Sulla storia vera di `main` (sola lettura): `--parte a --senza-rete` dà «nessuna: lavoro non cominciato», `--parte b --senza-rete` dà «nessuna: C6a non ancora unita su main (C6b non comincia)», tutte e due con uscita 1.
