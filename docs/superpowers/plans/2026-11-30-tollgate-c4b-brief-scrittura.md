# Brief per la sessione che scrive il piano di C4b (bacheche, avvisi, allineamento)

## Prompt per /goal

```text
Leggi per intero docs/superpowers/plans/2026-11-30-tollgate-c4b-brief-scrittura.md e seguilo: scrivi il piano di C4b (bacheche, avvisi, allineamento) e i documenti per eseguirlo, senza eseguirlo. Per prima cosa chiedimi le due scelte d'apertura del brief (quando rifare la sonda, come avvisarmi). Solo documenti su main, un commit per passo, push dalla guardia. Revisione del piano su Fable a giri finché un giro dice «pronto» con 0 critical e 0 important; chi scrive o corregge su opus, mai sonnet né haiku. Il valore di un token non si legge né si stampa mai. Le scelte vere chiedile a me con AskUserQuestion, in parole semplici, con il costo e un consiglio. Hai finito quando valgono i punti della sezione «Finito quando» del brief, controllati sui file: nell'ultimo messaggio lancia i controlli di quella sezione dalla radice del repo e mostrane l'uscita.
```

Leggi questo file per intero prima di fare qualsiasi altra cosa. Questa sessione **scrive** il piano di C4b e i documenti per eseguirlo, e **non lo esegue**. La sessione si avvia dalla radice del repo.

## Le due scelte d'apertura

Si chiedono all'utente per prime, con `AskUserQuestion`, in parole semplici, perché cambiano il piano. Le risposte si scrivono con la data nel progetto di C (sezione 4.3 per gli avvisi) e nel piano principale (sezione 7).

1. **Quando rifare la sonda.** In C4a quattro passi sono rimasti a metà (S1, S2, S3, S15) e due non si sono potuti vedere (S4 e S21), e il piano principale dice che C4b li rifà per primi.
   - **Adesso, prima di scrivere il piano (consigliato).** Il piano nasce da fatti visti e non da ipotesi (regola 1 del piano principale). Gratis; all'utente costa circa dieci minuti per fare dal sito una chiave piccola (token classico con il solo `project`) e metterla con `board token set`. La fa solo il controller di questa sessione, dalla guardia, con le regole della sezione «La sonda, se si fa adesso».
   - **Come primo task dell'esecuzione.** Questa sessione resta di soli documenti; il piano ha rami «se la sonda dice A / se dice B» e una fermata dopo la sonda. Gratis, ma il piano è più lungo e può cambiare a metà esecuzione.
2. **Come avvisarlo.** La sonda di C4a ha visto che chi si assegna un'issue da solo, con il proprio account, non riceve nessuna notifica (S13), e gli assegnati di una bozza nemmeno: gli avvisi «con l'assegnazione» (progetto 4.3, scelta dell'utente) non avvisano finché tollgate agisce con l'account dell'utente. Prima di chiedere, verifica sulle pagine ufficiali di GitHub (`WebFetch`) quali strade notificano davvero, poi porta all'utente due o tre strade con il costo di ognuna (per esempio: tenere l'assegnazione solo come segnale visibile sulla bacheca, senza notifica; una menzione in un commento, se la pagina ufficiale dice che notifica anche l'autore; un secondo account o una GitHub App, che costano una configurazione in più e un altro token) e un consiglio. Niente sistema di notifiche nuovo senza il suo sì.

## Cosa scrivere

Quattro file e uno script, con la data del giorno in cui li scrivi nel nome (qui sotto `<data>`), sul modello di quelli di C4a (`docs/superpowers/plans/2026-11-25-tollgate-c4-ponte-github.md`, `-esecuzione.md`, `-brief-sessione.md`, `-brief-goal.md`, `-verifica-fine.py`):

1. **Il piano di C4b**, `docs/superpowers/plans/<data>-tollgate-c4b-bacheche.md`, con `superpowers:writing-plans`. Contiene:
   - «Fatti verificati», con la fonte di ogni fatto (codice di `main` con file e riga, rapporto della sonda con il numero del fatto, oppure pagina ufficiale di GitHub letta con `WebFetch`);
   - «Global Constraints»;
   - «Decisioni di questo piano», ognuna con il costo se sbagliata;
   - le interfacce che C4b consegna a C5 e a C6 (piano principale, sezione 3, righe «C4b → C5, C6» e «C4b, C5 → C6»), con i nomi veri;
   - «Review Focus», «Mappa dei file», «Copertura»: ogni punto del progetto 4 e 8, ogni voce della riga C4b del piano principale e **ogni voce di «Da C4a, per C4b»** (piano principale, sezione 8) ha un task, oppure un rinvio con il motivo;
   - i task, con firme e test, non con il codice;
   - la tabella «Revisione del piano» in fondo.
2. **Le istruzioni d'esecuzione**, `<data>-tollgate-c4b-esecuzione.md`: ramo `c4b-bacheche`, worktree `.claude/worktrees/c4b`, sessione avviata dalla radice del repo; scan pre-flight; ordine e modelli; regole di cautela con le sole eccezioni del controller, una per una; quando fermarsi e chiedere; chiusura (gli stessi dieci passi di C4a, con le lezioni qui sotto).
3. **Il brief della sessione d'esecuzione**, `<data>-tollgate-c4b-brief-sessione.md`, con «Il lavoro è finito quando».
4. **Il brief corto per l'obiettivo**, `<data>-tollgate-c4b-brief-goal.md`. In testa ha la sezione `## Prompt per /goal`, con il testo esatto da incollare dopo `/goal`. Poi «Finito quando» scritto a situazioni, con le righe esatte del ledger.
5. **Lo script di verifica**, `<data>-tollgate-c4b-verifica-fine.py`, sul modello di `2026-11-25-tollgate-c4-verifica-fine.py`: controlla ogni condizione di «Finito quando» sui file, stampa la situazione e l'esito di ognuna, esce con 0 quando il lavoro è finito o «finito per ora». Va provato a secco su tutte le situazioni previste, e il brief-goal dice quante.

Solo documenti: nessun codice del plugin, nessun `claude -p`, nessun eval. Verso GitHub vero solo il push di `main` dalla guardia e, se l'utente sceglie «adesso», la sonda. Rete per il resto solo per leggere con `WebFetch` le pagine ufficiali. Lavora su `main`, con un commit per ogni passo e per ogni giro di revisione.

## La sonda, se si fa adesso

Valgono le regole della sonda di C4a (`2026-11-25-tollgate-c4-esecuzione.md`, sezione della sonda, e `docs/sdd/2026-11-25-tollgate-c4-ponte-github/sonda.md`): rileggile prima.

- **Solo il controller**, mai un subagente; solo con `spikes/c4/probe.py` (`controlla` a secco su `fakegh`, poi `esegui`, poi `pulisci`) e solo attraverso la guardia, profilo `c4`. Nessun altro `gh` verso GitHub.
- **Lo script va guardato prima.** È stato corretto dopo la sonda di C4a (S1: un campo assente è un errore a HTTP 200) ma la correzione ha girato solo su `fakegh`. Se per rifare i soli passi mancanti (S1-S4, S15, S21) serve cambiare lo script o il profilo `c4`, non è più una sessione di soli documenti: fermati e chiedilo all'utente, oppure rifai la corsa intera se basta.
- **Il token.** L'utente fa dal sito un token classico con il solo scope `project` e lo mette lui con `board token set`; i passi vanno scritti per chi non è del mestiere, uno per volta. Il controller usa solo `board token status` e `board token check`. Il valore non si legge, non si stampa, non si copia. Oggi nel file c'è il login di `gh` con cinque scope (scelta dell'utente del 28/11/2026): sostituirlo è una scelta sua, e la domanda dice che cosa cambia.
- **Se il solo `project` non basta** (S4), è la fermata `scope repo` già scritta nel piano di C4a: domanda diretta all'utente, in parole semplici.
- **Il repo di prova** è quello di C4a, già creato. Dopo `pulisci` restano solo issue e PR chiuse.
- **Il rapporto** va in `docs/verifiche/<data>-c4b-sonda.md`, senza login, nome del repo di prova, id, percorsi sotto `/home/` né forme di token. I file dei creati e le uscite non entrano mai in git.

## Da leggere, in quest'ordine

1. **La memoria del progetto**: `plugin-workflow-decisioni.md` (voci di C, la riga «- C4a eseguito»), `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `feedback-modelli-fable-opus.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.
2. **Il piano principale di C** `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`: sezione 1 (regole 1-6), riga C4b della sezione 2, sezione 3 (ciò che C4a dà a C4b e ciò che C4b dà a C5 e C6), sezioni 4 e 6, sezione 7 (decisioni 3, 5 e 7), e nella sezione 8 **tutto «Da C4a, per C4b»** e i 16 minori rinviati dal triage di C4a.
3. **Il rapporto della sonda di C4a** `docs/verifiche/2026-11-25-c4-sonda.md`, per intero.
4. **Il progetto di C** `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`: sezioni 4 e 8 per intero (sono l'autorità per C4b, con la nota del 29/11/2026 in 4.3), la 7 (cosa va su GitHub e cosa no), la 3 (le taglie decidono quali lavori vanno sulla bacheca di progetto), le 5 e 9 per sapere cosa useranno C5 e C6. Le scelte marcate «utente» non si discutono.
5. **La spec del nucleo** `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, alla revisione 38: la 12.2 (coda, filtro, operazioni) e le parti su GitHub, sullo stato locale, su `tollgate.toml` e su `/tollgate:setup`. La revisione che C4b scriverà è la 39, salvo che C3 arrivi prima (regola 3).
6. **Il registro di C4a** `docs/sdd/2026-11-25-tollgate-c4-ponte-github/`: `README.md`, `progress.md` (le 60 `Ruling:` e le righe `Sonda:`), `final-review.md` (il triage), `rapporto-merge.md`, `cautele.md`, `interfacce.md`, `scritture.md`.
7. **Il codice reale di `main`**, da cui partono i nomi (regola 1: valgono quelli del codice): `ghcli`, `boardtoken`, `board_cli`, `ghqueries`, `ghops` (`OPS`, i marcatori, `find_or_create_project`, `find_or_create_field`), la migrazione 8 e `ghqueue` (`submit`, `item_key`, `BLOCK_REASONS`), `outbound` (`KINDS`, i canarini, `COVERED_PRODUCERS`, `QUEUE_READERS`), `ghdrain` (`kick`, lo svuotamento staccato), il campo `queue` della fotografia, `tests/fakegh.py`, `tests/test_layers.py`, `docs/uso/bacheche.md`, il profilo `c4` in `spikes/gh-p4/ghguard.py`.
8. **Le pagine ufficiali di GitHub**, con `WebFetch`, per ogni fatto che il piano usa e che la sonda non ha visto: le notifiche (chi le riceve per un'assegnazione, una menzione, un commento proprio), i campi e le viste dei Projects, le automazioni incorporate dei Projects, i limiti di frequenza. Dalle pagine si prendono fatti con parole nostre, mai testo intero.

## Scelte dell'utente, da non riaprire

- **Due bacheche.** La principale è un GitHub Project dell'account dell'utente con una scheda per repo e le due percentuali (fette unite su fette totali; issue chiuse su issue totali). Quella di progetto è un Project per repo, con i lavori medi e grandi (progetto 4.1 e 4.2).
- **Solo il codice di tollgate aggiorna GitHub, mai il modello**: aggiornare la bacheca non consuma token.
- **«Va bene indietro».** La bacheca si aggiorna quando tollgate gira sulla macchina dell'utente. Nessun workflow di GitHub Actions per le bacheche.
- **Solo l'account personale.** I repo delle organizzazioni restano fuori da C.
- **Niente di delicato su GitHub**: la lista «non va mai» del progetto 7 è vincolante, e ogni produttore nuovo entra in `COVERED_PRODUCERS` con il suo caso dei canarini.
- **Più computer, anche insieme**, sullo stesso repo. **Ruoli**: tollgate non gestisce permessi.
- **Modelli (22/11/2026)**: chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku. Vale per questa sessione, per la sessione d'esecuzione e per ciò che il piano scrive sui subagenti.
- **Le prove dal vivo** l'utente le fa tutte alla fine, con C6. C4b fa solo la sonda.
- **Il valore di un token non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né i file `.env` di altri progetti.
- Il repo `ginz0ls/tollgate` è pubblico: niente nomi di progetti privati, nome utente, host, login, id o token nei file.
- I profili e le regole approvati non si toccano.

## Punti aperti da decidere nel piano

- **Ogni voce di «Da C4a, per C4b»** (piano principale, sezione 8): i fatti non visti, il token largo, S22 e il doppione possibile, gli avvisi, lo svuotatore che abbandona i tipi che non conosce, due computer e due bacheche con lo stesso titolo, `KINDS` che non si copia, un motivo di blocco nuovo, `kick` che legge il token nel processo dell'hook. Per ognuna: un task, oppure un rinvio a C5 o C6 con il motivo.
- **La macchina che possiede un lavoro.** Come si riconosce una macchina senza mandare `host` su GitHub, dove si scrive chi possiede il lavoro, come un'altra macchina lo adotta.
- **La bacheca principale.** La scheda del repo calcolata da GitHub e non dallo stato di una sola macchina: la forma dei due conteggi, la fase, le cose che aspettano l'utente, l'ultima attività, la CI; quante chiamate costa e come restare sotto i limiti di frequenza.
- **La bacheca di progetto.** Colonne, campi, quali lavori ci vanno (medi e grandi), quali eventi diventano campi e quali commenti brevi, con il controllo della lista «non va mai» su ognuno.
- **Gli avvisi**, secondo la risposta dell'utente: come si avvisa e come tutto «torna com'era» quando l'attesa finisce (dove si ricorda com'era prima).
- **L'allineamento.** Il comando, il controllo all'avvio di un lavoro (che non blocca se GitHub non risponde), quali differenze tollgate sistema da sé e registra, quali segnala e non tocca.
- **I nomi**: colonne, campi, comandi, le chiavi di `[board]` in `tollgate.toml` che servono solo alle bacheche, con i valori predefiniti.
- **`fakegh` esteso** a ciò che le bacheche usano in più. Nessun test parla con GitHub vero.
- **Sicurezza fin dal progetto.** Per ogni task: cosa può andare storto (un dato delicato in un campo o in un commento, un titolo non fidato in una riga di comando, il valore del token in un log) e quale test lo impedisce.
- **Se C4b è troppo grande e va divisa** (per esempio: prima le due bacheche, poi avvisi e allineamento). Se la scelta cambia il numero di sessioni o di merge, è una domanda per l'utente, con il costo di ciascuna strada.

## Lezioni di C4a da mettere nel piano e nelle istruzioni

- **L'utente non è del mestiere.** Ogni cosa che deve preparare va scritta passo per passo, un passo per volta, con che cosa cliccare. Quando una fermata gli chiede qualcosa che non sa fare, il controller lo guida o lo fa lui, entro le regole; non ripete la domanda.
- **La fermata `ambiente` è nata perché il token non c'era** quando l'utente aveva detto «pronte»: il controller controlla la presenza (`board token status`) **prima** di chiedere se è pronto, e la domanda dice già cosa manca.
- **Un passo della sonda che dipende da un altro** va scritto in modo che un errore del primo non faccia perdere gli altri: i passi indipendenti si provano comunque.
- **La CI di `main` dura circa mezz'ora** (due versioni di Python): le attese nella chiusura si scrivono così, a blocchi sotto i dieci minuti.
- **`.git/index.lock`** compare per qualche secondo (la cartella è sincronizzata da MEGA): si ritenta, non si cancella mai.
- **Il registro copiato su `main`** si anonimizza con `evals/scrub.py anonymize` e in più si mascherano il login e il nome del repo di prova, che lo script non conosce; il login si prende da `git config user.name`, **mai** con una chiamata a GitHub.
- **I subagenti restano elencati** fino alla fine: la chiusura li ferma tutti, e lo script di verifica lo controlla.
- **Le righe del ledger** hanno parole esatte e lo script le cerca così: le istruzioni le danno una per una, e dopo il rapporto del merge le decisioni sono righe `Nota:`.
- **Tre corse finali della suite** costano circa cinque ore in tutto: il brief lo dice all'utente prima.

## Come lavorare

- **Domande all'utente.** Si chiedono le scelte vere (compromessi, costi), con `AskUserQuestion`, in parole semplici, con il costo esplicito (gratis, consumo dell'abbonamento o spesa vera) e un consiglio. Le risposte si scrivono nel progetto di C, nella sezione che toccano, con la data. Miglioramenti utili, compatibili e a basso costo si fanno senza chiedere. Il resto si decide con una `Ruling:` scritta nel piano.
- **Revisione del piano.** La fa **Fable** a contesto pulito, in sola lettura, a giri, finché un giro dice «pronto» con 0 critical e 0 important. I minor si correggono. La tabella dei giri va in fondo al piano. Le regole di cautela vanno nel brief di ogni subagente, al lancio.
- **Commit e push.**
  - Bastano `python3 -B -m unittest tests.test_docs` verde e `git status` pulito (salvo il file non tracciato dell'utente `docs/trascrizione edo aws workflow.md`, che non si tocca), perché si toccano solo documenti.
  - Il push si fa solo verso `https://github.com/ginz0ls/tollgate.git`, dopo `P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py gitcheck -- push https://github.com/ginz0ls/tollgate.git main` uscito con 0. Il repo locale non ha un remoto. Mai push forzato, `reset --hard`, `--no-verify`, amend, `git stash`.
- **Controlli su nome utente, host, login e token.** In questa shell `grep` è una funzione che salta i binari e i file ignorati: usa `/usr/bin/grep -ra`, senza stampare i valori.
- **Lingua.** Testi in italiano con gli accenti giusti, identificatori in inglese. Risposte all'utente brevi e semplici.

## Stato al momento di questo brief (30/11/2026)

- **`main`** contiene il nucleo, B, C1, C2 e C4a. Il merge di C4a è `1f3b075` (`git merge --no-ff`), il registro è in `docs/sdd/2026-11-25-tollgate-c4-ponte-github/`, la spec del nucleo è alla revisione 38. Tutto è inviato a GitHub e la CI di `main` è verde.
- **Suite:** 4859 test verdi tre volte di fila su Python 3.11 e 3.13 con `PYTHONWARNINGS=error::ResourceWarning`.
- **La sonda di C4a** è «riuscita con differenze»: restano da vedere S1, S2, S3, S15, e con il solo `project` S4 e S21.
- **Il token delle bacheche** oggi è il login di `gh` con lo scope `project` aggiunto (cinque scope).
- **C3** (profilo `ci`) non è iniziata e non ha un piano: è indipendente da C4b.
- **Sulla macchina:** `gh` 2.46.0 (`gh pr edit` rotto: memoria `github-500-transitorio`), Superpowers 7.0.0. Nessun worktree aperto, il ramo `c4-ponte-github` è stato cancellato dopo il merge.

## Finito quando

Ogni punto si controlla leggendo un file. Alla fine lancia i controlli dalla radice del repo e mostrane l'uscita nell'ultimo messaggio.

- I quattro file del piano di C4b e lo script di verifica sono su `main`, committati e inviati a GitHub: `git ls-tree -r --name-only main docs/superpowers/plans/` li mostra, `git status --short` mostra solo il file non tracciato dell'utente, e `git ls-remote https://github.com/ginz0ls/tollgate.git main` dà lo stesso SHA di `git rev-parse main`.
- L'ultima riga della tabella «Revisione del piano» del piano di C4b dice «Pronto», 0 critical, 0 important.
- Il brief-goal di C4b ha la sezione `## Prompt per /goal`, e lo script di verifica, lanciato a secco, dà l'esito atteso su ogni situazione prevista.
- `python3 -B -m unittest tests.test_docs` è verde.
- Le due risposte d'apertura sono scritte con la data nel progetto di C e nel piano principale.
- Se la sonda si è fatta adesso: `docs/verifiche/<data>-c4b-sonda.md` è su `main` con la riga `Esito:`, e `/usr/bin/grep -raF` di login, nome del repo di prova e forme di token su quel file dà 0 righe.
- Il piano principale di C ha, nella riga C4b della sezione 2 o nello stato in testa, il nome del file del piano di C4b.
- `plugin-workflow-decisioni.md` nella memoria ha una riga che comincia con «- Piano C4b scritto».
- L'utente ha ricevuto, in italiano semplice:
  - cosa fa C4b;
  - le scelte chieste e le risposte;
  - cosa dovrà preparare lui prima dell'esecuzione, passo per passo;
  - quanto costerà eseguirla e quante sessioni servono;
  - dove la sessione d'esecuzione si fermerà a chiedere;
  - il testo per `/goal`, copiato dalla sezione `## Prompt per /goal` del brief-goal di C4b.
