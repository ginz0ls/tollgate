# Brief per la sessione che scrive il piano di C5 (piano a fette)

## Prompt per /goal

```text
Leggi per intero docs/superpowers/plans/2026-12-10-tollgate-c5-brief-scrittura.md e seguilo: scrivi il piano di C5 (il piano a fette lo crea tollgate) e i documenti per eseguirlo, senza eseguirlo. Solo documenti su main, un commit per passo, push dalla guardia. Revisione del piano su Fable a giri finché un giro dice «pronto» con 0 critical e 0 important; chi scrive o corregge su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env; usare gh vero o Telegram vero (rete solo per leggere con WebFetch le pagine ufficiali di GitHub). Le scelte vere chiedile a me con AskUserQuestion, in parole semplici, con il costo e un consiglio. Hai finito quando valgono i punti della sezione «Finito quando» del brief, controllati sui file: nell'ultimo messaggio lancia i controlli di quella sezione dalla radice del repo e mostrane l'uscita.
```

Leggi questo file per intero prima di fare qualsiasi altra cosa. Questa sessione **scrive** il piano di C5 e i documenti per eseguirlo, e **non lo esegue**. La sessione si avvia dalla radice del repo.

## Cosa fa C5, in breve

Il piano principale di C (riga C5 della sezione 2) e il progetto di C (sezione 5) dicono che il piano a fette di un lavoro grande lo crea tollgate:

- le fette e le loro dipendenze si leggono dalla sezione `## Fette previste` della spec approvata, nella forma `3. Titolo (dopo 1, 2)`;
- dopo `approve spec <n>` con n > 1, tollgate crea su GitHub le sotto-issue 1..n con le dipendenze, attraverso la coda di C4a;
- l'issue madre resta aperta fino all'ultima fetta e la chiude tollgate;
- `prbody` scrive `Closes #<sotto-issue>` per un lavoro grande, e il gate legge il blocco JSON;
- `start --spec` rifiuta una fetta con una dipendenza non unita e dice quale;
- la fotografia ha il campo `depends_on` delle fette (`slices` c'è da C1).

## Cosa scrivere

Quattro file e uno script, con la data del giorno in cui li scrivi nel nome (qui sotto `<data>`), sul modello di quelli di C4b (`docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md`, `-esecuzione.md`, `-brief-sessione.md`, `-brief-goal.md`, `-verifica-fine.py`):

1. **Il piano di C5**, `docs/superpowers/plans/<data>-tollgate-c5-piano-a-fette.md`, con `superpowers:writing-plans`. Contiene:
   - «Fatti verificati», con la fonte di ogni fatto: il codice di `main` con file e riga, il rapporto di una sonda con il numero del fatto, oppure una pagina ufficiale di GitHub letta con `WebFetch`;
   - «Global Constraints»;
   - «Decisioni di questo piano», ognuna con il costo se sbagliata;
   - le interfacce che C5 consegna a C6 (piano principale, sezione 3, righe «C4b, C5 → C6»), con i nomi veri;
   - «Review Focus», «Mappa dei file», «Copertura». Ogni punto del progetto 5, ogni voce della riga C5 del piano principale e **ogni voce della sezione 8 che nomina C5** ha un task, oppure un rinvio con il motivo. Fra le voci della sezione 8:
     - `plan` in due transazioni (da C1);
     - `HOLD_WHILE_PENDING` con un tipo che elenca sé stesso;
     - `field_value` senza `_own_repo`;
     - la cache di `RepoCounts`;
     - `claim_board` e i tipi d'errore;
     - la docstring di `ghops.align`;
     - `Reply.errors` da un corpo REST;
   - i task, con firme e test, non con il codice;
   - la tabella «Revisione del piano» in fondo.
2. **Le istruzioni d'esecuzione**, `<data>-tollgate-c5-esecuzione.md`, con:
   - ramo `c5-fette`, worktree `.claude/worktrees/c5`, sessione avviata dalla radice del repo;
   - lo scan pre-flight;
   - ordine e modelli;
   - le regole di cautela, con le sole eccezioni del controller, una per una;
   - quando fermarsi e chiedere;
   - la chiusura: gli stessi passi di C4b, con le lezioni qui sotto.
3. **Il brief della sessione d'esecuzione**, `<data>-tollgate-c5-brief-sessione.md`, con «Il lavoro è finito quando».
4. **Il brief corto per l'obiettivo**, `<data>-tollgate-c5-brief-goal.md`:
   - in testa ha la sezione `## Prompt per /goal`, con il testo esatto da incollare dopo `/goal`;
   - poi «Finito quando», scritto a situazioni, con le righe esatte del ledger.
5. **Lo script di verifica**, `<data>-tollgate-c5-verifica-fine.py`, sul modello di `2026-11-30-tollgate-c4b-verifica-fine.py`:
   - controlla ogni condizione di «Finito quando» sui file;
   - stampa la situazione e l'esito di ognuna;
   - esce con 0 quando il lavoro è finito o «finito per ora»;
   - va provato a secco su tutte le situazioni previste, e il brief-goal dice quante.

Solo documenti: nessun codice del plugin, nessun `claude -p`, nessun eval. Verso GitHub vero solo il push di `main` dalla guardia. La rete serve solo per leggere con `WebFetch` le pagine ufficiali. Lavora su `main`, con un commit per ogni passo e per ogni giro di revisione.

## Una sonda serve? Prima guarda i fatti già visti

Le sotto-issue e le dipendenze sono già state viste su GitHub vero in due sonde. Disponibili sull'account personale: la prima volta rispondono 201, il `POST` ripetuto risponde 422.

- S11 e S12 di `docs/verifiche/2026-11-25-c4-sonda.md`;
- S11 e S12 di `docs/verifiche/2026-11-30-c4b-sonda.md`.

Se il piano ha bisogno di un fatto che né le sonde né le pagine ufficiali danno, è una scelta dell'utente, da chiedere con `AskUserQuestion`. Alcuni esempi:

- se `Closes #<sotto-issue>` in una PR unita chiude la sotto-issue;
- se GitHub chiude da sé l'issue madre;
- l'ordine dei limiti di frequenza su molte sotto-issue.

Le due strade da proporre:

- **una sonda piccola fatta adesso dal controller**, con le regole delle sonde di C4 e C4b: script e guardia, profilo `c4`, il token messo dall'utente, rapporto in `docs/verifiche/` senza login né id. Gratis, circa dieci minuti dell'utente;
- **un ramo «se la sonda dice A / se dice B»** nel piano, con la prova nella prima prova vera di C6.

Consiglia la strada che lascia il piano senza ipotesi. Senza un sì esplicito non si fa nessuna sonda.

## Da leggere, in quest'ordine

1. **La memoria del progetto**:
   - `plugin-workflow-decisioni.md`: voci di C, le righe «- C4b-1 eseguito», «- C4b-2 eseguito» e «Telegram attivato»;
   - `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `feedback-modelli-fable-opus.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.
2. **Il piano principale di C** `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`:
   - sezione 1, regole 1-6;
   - riga C5 della sezione 2;
   - sezione 3: ciò che C1, C4a e C4b danno a C5 e ciò che C5 dà a C6;
   - sezioni 4 e 6;
   - sezione 7;
   - nella sezione 8, **ogni voce che nomina C5**, e le voci «Da C4b-2».
3. **Il progetto di C** `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`:
   - la sezione 5 per intero: è l'autorità per C5;
   - la 3: la taglia grande;
   - la 7: cosa va su GitHub e cosa no;
   - la 10: contratto per il gestionale;
   - la 4, per le bacheche che mostrano le fette;
   - la 9, per sapere cosa userà C6.

   Le scelte marcate «utente» non si discutono.
4. **La spec del nucleo** `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, alla revisione 40:
   - la sezione 5, «Spec con più fette» e `approve spec`;
   - la 12.2: coda, filtro, operazioni, canali;
   - le parti su `prbody`, sul gate e su `start --spec`.

   La revisione che C5 scriverà è la 41, salvo che C3 arrivi prima (regola 3).
5. **I registri di C4b**, da cui vengono le regole d'esecuzione e le lezioni:
   - `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/`;
   - `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`: `README.md`, `progress.md` (le `Ruling:`), `final-review.md` (il triage), `rapporto-merge.md`, `cautele.md`.
6. **Il codice reale di `main`**, da cui partono i nomi (regola 1: valgono quelli del codice):
   - `approve spec` e la lettura di `## Fette previste`, `work_items.slices`, `worksize`;
   - `prbody` e il gate che legge il blocco JSON;
   - `start --spec`, `snapshot`;
   - `outbound.KINDS`, `COVERED_PRODUCERS` e i canarini;
   - `ghqueue` (`submit`, `item_key`, `HOLD_WHILE_PENDING`, i canali);
   - `ghops.OPS` e i marcatori;
   - `ghdrain`, `boards`, `boardview`;
   - `tests/fakegh.py` (sotto-issue e dipendenze), `tests/test_layers.py`;
   - `docs/uso/bacheche.md`.
7. **Le pagine ufficiali di GitHub**, con `WebFetch`, per ogni fatto che il piano usa e che le sonde non hanno visto:
   - sotto-issue e dipendenze;
   - le parole chiave che chiudono le issue da una PR;
   - i limiti di frequenza.

   Dalle pagine si prendono fatti, scritti con parole nostre, mai testo intero.

## Scelte dell'utente, da non riaprire

- **Il piano a fette lo crea tollgate** (progetto 5), leggendo solo la spec approvata: è l'unico testo che l'utente ha approvato con un atto.
- **Solo il codice di tollgate aggiorna GitHub, mai il modello**, e tutto passa dalla coda di C4a: niente che blocchi il lavoro se GitHub non risponde.
- **Solo l'account personale**: i repo delle organizzazioni e di altri account restano fuori.
- **Niente di delicato su GitHub.** La lista «non va mai» del progetto 7 è vincolante: ogni produttore nuovo entra in `COVERED_PRODUCERS` con il suo caso dei canarini, e ogni tipo nuovo va in `outbound.KINDS` senza copiarlo.
- **Più computer, anche insieme**: valgono la macchina che possiede un lavoro e la cessione di C4b-2.
- **Modelli (22/11/2026).** Chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku. Vale per questa sessione, per la sessione d'esecuzione e per ciò che il piano scrive sui subagenti.
- **Le prove dal vivo** l'utente le fa tutte alla fine, con C6.
- **Il valore di un token, della chiave del bot o della chat non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun file `.env`.
- **Il repo `ginz0ls/tollgate` è pubblico**: niente nomi di progetti privati, nome utente, host, login, id, chat id o token nei file.
- **I profili e le regole approvati non si toccano.** Nemmeno `docs/trascrizione edo aws workflow.md` (dell'utente).

## Punti aperti da decidere nel piano

- **La forma delle dipendenze** in `## Fette previste`: cosa si accetta, cosa si rifiuta e con quale messaggio (cicli, numeri che non esistono, dipendenze da una fetta dopo).
- **Quando si creano le sotto-issue.**
  - Una volta sola dopo `approve spec <n>`.
  - Cosa succede se la spec cambia dopo, con le fette aggiunte o tolte.
  - Come si evitano i doppioni, con `item_key`, i marcatori e S22.
- **L'issue madre**: chi la chiude e quando, e cosa succede se l'utente la chiude a mano.
- **`prbody` e il gate**: `Closes #<sotto-issue>` per la fetta giusta, e il blocco JSON.
- **`start --spec`**: dove legge lo stato «unita» di una dipendenza (locale, GitHub o tutti e due) e cosa fa se GitHub non risponde.
- **Le bacheche**: come si vedono le fette. `Fette` è oggi `—` fino a C5, nella scheda del repo e nella scheda del lavoro grande.
- **`fakegh` esteso** a ciò che C5 usa in più. Nessun test parla con GitHub vero.
- **Sicurezza fin dal progetto.** Per ogni task: cosa può andare storto e quale test lo impedisce. Per esempio un titolo di fetta non fidato in un corpo o in una riga di comando, o un dato della lista «non va mai» in una sotto-issue.
- **Se C5 è troppo grande e va divisa.** Se la scelta cambia il numero di sessioni o di merge, è una domanda per l'utente, con il costo di ciascuna strada.

## Lezioni di C4b da mettere nel piano e nelle istruzioni

- **L'utente non è del mestiere.** Ogni cosa che deve preparare va scritta passo per passo. Le domande sono in parole semplici, con il costo e un consiglio.
- **Prima della domanda di merge** il controller lancia i controlli di presenza (`board token status`, `board telegram status`) e la domanda dice già cosa c'è. In C4b-2 questo passo è stato saltato: le istruzioni lo mettono come riga del ledger, così lo script lo controlla.
- **Le conferme `sì`.** In C4b-2 l'utente ha scritto `si` senza accento ed è stato «annullato». Se C5 aggiunge o tocca una conferma, valuta di accettare anche `si`, oppure lascia la correzione a una fetta che tocca `board_cli`.
- **La suite.**
  - Una corsa dura 1,5-3 ore sotto carico.
  - Tre corse finali costano circa cinque ore in tutto: il brief lo dice all'utente prima.
  - I test a tempo con processi veri vogliono margini larghi (in C4b-2, `WAIT_S = 60`).
- **Una corsa interrotta** (pausa per compattare, riavvio della sessione) si rilancia da capo: l'implementatore si riprende con `SendMessage` e il suo id.
- **Una ruling si rovescia** se una revisione la smentisce sul codice vero. In C4b-2 la prova passava da `run_hook` e saltava il wrapper `hooks/run`. Le istruzioni chiedono di provare i comportamenti degli hook **attraverso il wrapper**.
- **La CI di `main` dura circa mezz'ora**: le attese si scrivono a blocchi sotto i dieci minuti.
- **`.git/index.lock`** compare per qualche secondo (cartella sincronizzata da MEGA): si ritenta, non si cancella mai.
- **Il registro copiato su `main`** si anonimizza con `evals/scrub.py anonymize`. In più si mascherano il login (da `git config user.name`, mai da GitHub), il nome del repo di prova e le forme di chiave.
- **Le righe del ledger** hanno parole esatte e lo script le cerca così. Dopo il rapporto del merge le decisioni sono righe `Nota:`.

## Come lavorare

- **Domande all'utente.** Si chiedono solo le scelte vere (compromessi, costi), con `AskUserQuestion`, in parole semplici, con il costo esplicito (gratis, consumo dell'abbonamento o spesa vera) e un consiglio. Le risposte si scrivono con la data nel progetto di C, nella sezione che toccano. I miglioramenti utili, compatibili e a basso costo si fanno senza chiedere. Il resto si decide con una `Ruling:` scritta nel piano.
- **Revisione del piano.**
  - La fa **Fable** a contesto pulito, in sola lettura, a giri, finché un giro dice «pronto» con 0 critical e 0 important.
  - I minor si correggono.
  - La tabella dei giri va in fondo al piano.
  - Le regole di cautela vanno nel brief di ogni subagente, al lancio.
- **Commit e push.**
  - Bastano `python3 -B -m unittest tests.test_docs` verde e `git status` pulito, salvo il file non tracciato dell'utente, perché si toccano solo documenti.
  - Il push si fa solo con `URL="https://github.com/$(git config user.name)/tollgate.git"`, dopo `P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py gitcheck -- push "$URL" main` uscito con 0. Il repo locale non ha un remoto.
  - Mai push forzato, `reset --hard`, `--no-verify`, amend, `git stash`.
- **Controlli su nome utente, host, login e token.** In questa shell `grep` è una funzione che salta i binari e i file ignorati: usa `/usr/bin/grep -ra`, senza stampare i valori.
- **Lingua.** Testi in italiano con gli accenti giusti, identificatori in inglese. Risposte all'utente brevi e semplici.

## Stato al momento di questo brief (10/12/2026)

- **`main`** contiene il nucleo, B, C1, C2, C4a e C4b (tutte e due le parti).
  - Il merge di C4b-2 è `7e8d416` (`git merge --no-ff`), con il registro in `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`.
  - La spec del nucleo è alla revisione 40.
  - Tutto è inviato a GitHub e la CI di `main` è verde.
- **Suite:** 5144 test verdi tre volte di fila su Python 3.11 e 3.13, con `PYTHONWARNINGS=error::ResourceWarning`.
- **Token e Telegram:** il token delle bacheche c'è; gli avvisi Telegram sono attivi dal 10/12/2026.
- **C3** (profilo `ci`) non è iniziata e non ha un piano: è indipendente da C5.
- **Sulla macchina:**
  - `gh` 2.46.0 (`gh pr edit` rotto: memoria `github-500-transitorio`), Superpowers 7.0.2;
  - nessun worktree aperto: i rami `c4b-bacheche` e `c4b-avvisi` sono cancellati dopo i merge;
  - il plugin tollgate non è installato nella cache dei plugin: i comandi si lanciano da `bin/tollgate` del repo.

## Finito quando

Ogni punto si controlla leggendo un file. Alla fine lancia i controlli dalla radice del repo e mostrane l'uscita nell'ultimo messaggio.

- **I file sono su `main` e su GitHub.** I quattro file del piano di C5 e lo script di verifica sono committati e inviati:
  - `git ls-tree -r --name-only main docs/superpowers/plans/` li mostra;
  - `git status --short` mostra solo il file non tracciato dell'utente;
  - `git ls-remote "https://github.com/$(git config user.name)/tollgate.git" main` dà lo stesso SHA di `git rev-parse main`.
- **La revisione è chiusa.** L'ultima riga della tabella «Revisione del piano» del piano di C5 dice «Pronto», 0 critical, 0 important.
- **Il brief-goal e lo script sono pronti.** Il brief-goal di C5 ha la sezione `## Prompt per /goal`, e lo script di verifica, lanciato a secco, dà l'esito atteso su ogni situazione prevista.
- **I test dei documenti passano:** `python3 -B -m unittest tests.test_docs` è verde.
- **Le scelte sono scritte.** Le risposte dell'utente, se ce ne sono state, sono scritte con la data nel progetto di C e nel piano principale.
- **La sonda, se si è fatta** (solo con il sì dell'utente):
  - il rapporto è su `main` in `docs/verifiche/<data>-c5-sonda.md`, con la riga `Esito:`;
  - `/usr/bin/grep -raF` di login, nome del repo di prova e forme di token su quel file dà 0 righe.
- **Il piano principale lo nomina.** Il piano principale di C ha, nella riga C5 della sezione 2 o nello stato in testa, il nome del file del piano di C5.
- **La memoria lo registra.** `plugin-workflow-decisioni.md` nella memoria ha una riga che comincia con «- Piano C5 scritto».
- **L'utente ha ricevuto, in italiano semplice:**
  - cosa fa C5;
  - le scelte chieste e le risposte;
  - cosa dovrà preparare lui prima dell'esecuzione, passo per passo;
  - quanto costerà eseguirla e quante sessioni servono;
  - dove la sessione d'esecuzione si fermerà a chiedere;
  - il testo per `/goal`, copiato dalla sezione `## Prompt per /goal` del brief-goal di C5.
