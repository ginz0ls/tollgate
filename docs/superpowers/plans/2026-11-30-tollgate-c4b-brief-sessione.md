# Brief per la sessione che esegue C4b (parte 1 o parte 2)

Questa sessione parte con il contesto pulito. Qui c'è quello che serve per eseguire **una** delle due parti di C4b senza riscoprire niente. Leggi questo file per intero prima di fare qualsiasi altra cosa.

## Quale parte esegui

C4b si esegue **in due parti**, con due sessioni d'esecuzione e due merge (scelta dell'utente del 30/11/2026):
- **Parte 1, «C4b-1: le bacheche»**: Task 1-8 del piano, ramo `c4b-bacheche`, worktree `.claude/worktrees/c4b`.
- **Parte 2, «C4b-2: avvisi, Telegram e allineamento»**: Task 9-16, ramo `c4b-avvisi`, worktree `.claude/worktrees/c4b2`. **Solo dopo che la parte 1 è unita su `main`.**

**Come si capisce:** lo dice lo script di verifica, dalla radice del repo. `python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 2` dice «lavoro non cominciato (la parte 1 non è ancora unita su main)» finché su `main` non c'è un commit di merge (due genitori) con l'oggetto che comincia con `tollgate C4b-1:`, e «… (la chiusura della parte 1 non è finita)» finché mancano lo stato nel piano principale, il registro o la riga della memoria: in tutti e due i casi si esegue (o si chiude) la parte 1. La parte 2 comincia quando lo script con `2` dice «lavoro non cominciato» senza altro: fa fede lui (passo 0 della parte 2 in «Ordine» delle istruzioni, con cosa fare nei due casi che bloccano). Lo script con `1` è solo un'informazione: dopo la chiusura della parte 1 può dire «non finito» sulle condizioni 6.6 o 6.8 per commit arrivati dopo su `main`, e non è un blocco. La parte 2 va lanciata dallo stesso computer della parte 1 (la riga della memoria sta lì). Il prompt per `/goal` nomina già la parte: se il prompt e lo script non vanno d'accordo, chiedilo all'utente prima di cominciare.

## Cosa fare

Esegui la parte del piano `docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md` con `superpowers:subagent-driven-development`, seguendo **alla lettera** `docs/superpowers/plans/2026-11-30-tollgate-c4b-esecuzione.md`, con la sessione avviata dalla radice del repo. I task, con file, firme e test, stanno **nel piano** (sezioni «Parte 1» e «Parte 2»): leggili lì.

- **Parte 1:** token con `project` e `repo` e `VALIDATION`; la coda per le bacheche (tipi sconosciuti tenuti, `peek`, i rinvii F4, F5, F6, i giri dello svuotatore, il ricontrollo e il via senza timbro: O3, R, K2); le regole pure (`boardview`); i documenti nuovi e `fakegh`; le operazioni (colonne con gli `id`, riparazione da sé, scheda del repo); il produttore delle schede (per tutto il ciclo di vita di un lavoro, compreso il veto degli effetti come attesa); le pagine d'uso; la spec rev 39.
- **Parte 2:** scan pre-flight con il confronto del piano con `main` dopo la parte 1; riaperture, attese e canali della coda (O1, O2, `reopen`); l'assegnazione e il ritorno a com'era; la chiave del bot e la chat in file protetti; il client Telegram; l'avviso dopo 2 minuti; la macchina che possiede un lavoro e l'allineamento; le pagine d'uso e il passo 6 di setup; la spec rev 40.

## Il lavoro è finito quando

### Parte 1
- tutti i Task 1-8 sono `complete` nel ledger, ognuno con la revisione pulita, e lo scan pre-flight è chiuso prima del Task 1;
- la revisione finale (Fable) è chiusa, con i rilievi `critical` e `important` corretti e ri-revisionati;
- la suite è verde tre volte su `python3.11` e `python3`, con `PYTHONWARNINGS=error::ResourceWarning`;
- il rapporto prima del merge è salvato in `W/rapporto-merge.md` e consegnato all'utente nella forma del punto 4 di «Chiusura» delle istruzioni (con le sezioni della parte 1);
- **dopo il merge** (solo con l'OK dell'utente) tutti i passi del punto 5 di «Chiusura» sono fatti, uno per uno: push, CI verde, stato nel piano principale («C4b-1 unita su»), riga `- C4b-1 eseguito` nella memoria, trascrizioni, rapporto «Chiusura di C4b-1», copia del registro in `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/` anonimizzata e con login e nome del repo di prova mascherati, un solo push dei documenti, di nuovo la CI verde sull'ultimo commit, subagenti fermati, domanda diretta sul worktree e copia finale del ledger;
- oppure il lavoro è «finito per ora» in una delle situazioni del brief corto (una fermata aperta, il merge o il worktree in attesa della risposta), o l'utente ha detto no al merge;
- nell'ultimo messaggio hai lanciato `python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 1` e ne hai incollato l'uscita.

### Parte 2
- la parte 1 è unita su `main` (lo script lo controlla);
- lo scan pre-flight è chiuso prima del Task 9, su un `main` che contiene il merge della parte 1, con ogni differenza tra il piano e il codice scritta come `Ruling:`;
- tutti i Task 9-16 sono `complete` nel ledger, ognuno con la revisione pulita;
- revisione finale, tre corse verdi e rapporto del merge come nella parte 1 (con le sezioni della parte 2);
- **dopo il merge** gli stessi passi della parte 1, con «C4b-2 unita su», `- C4b-2 eseguito`, «Chiusura di C4b-2» (con i passi di Telegram per l'utente, dopo i controlli di presenza) e il registro in `docs/sdd/2026-11-30-tollgate-c4b-2-avvisi/`;
- oppure «finito per ora» come nella parte 1;
- nell'ultimo messaggio hai lanciato `python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 2` e ne hai incollato l'uscita.

**Il merge su `main` non si fa senza l'OK dell'utente.** Con l'OK è uno solo per parte: `git merge --no-ff` con l'oggetto della tabella «Le due parti» del piano (mai in avanti veloce né `--squash`).

**Le condizioni esatte stanno nel brief corto** `docs/superpowers/plans/2026-11-30-tollgate-c4b-brief-goal.md`, sezione «Finito quando», e lo script di verifica le controlla tutte **sui file**. Ogni fermata si scrive nel ledger (`Fermata aperta: <caso>`, poi `Fermata chiusa: <caso> — <risposta>`) e si accompagna a una **domanda diretta** con `AskUserQuestion`.

## Cosa dire all'utente all'inizio

Nel primo messaggio, in parole semplici e in poche righe:
- **quale parte** stai per eseguire e cosa consegna (le bacheche; oppure avvisi, Telegram e allineamento);
- **il costo**: nessuna spesa in denaro. Niente `claude -p`, niente eval, niente GitHub vero oltre all'invio di `main` dopo l'unione, niente Telegram vero: solo **quota dell'abbonamento**, per i subagenti (opus chi scrive, Fable chi controlla);
- **la durata** stimata dal piano (sezione «Costo e tempi»): parte 1 circa 20-30 subagenti, 10-14 corse della suite, **2-3 giorni di calendario**; parte 2 circa 25-35 subagenti, 12-16 corse, **3-4 giorni**. Una corsa della suite dura 1,5-2,5 ore;
- **le tre corse finali** della suite, alla fine, costano **circa cinque ore** in tutto: il lavoro sembra fermo, ma sta provando tutto tre volte;
- **dove ci si fermerà a chiedere**: prima dell'unione su `main` (`merge`) e alla fine per la copia di lavoro (`worktree`), sempre; e solo se serve per il disco temporaneo pieno (`ambiente`), per una scelta che tocca una sua decisione (`scelta`), per una prova rossa dopo l'unione (`perimetro`) o per un piano che non si può eseguire (`piano rotto`);
- **cosa deve preparare**: per l'esecuzione niente (il token con `project` e `repo` è già nel file; Telegram non serve alla sessione); lo dici dopo aver lanciato `board token status` (eccezione 4 delle istruzioni), così sai già se il token c'è. **Nella parte 1 c'è però una cosa da fare subito**, con le parole del piano («Cosa prepara l'utente», «Subito, prima della parte 1»): aprire lui il file `.env` della cartella di questo repo e **togliere adesso la riga della chiave del bot di Telegram**, lasciando le altre (la sessione quel file non lo apre mai); più avanti, dopo la parte 2, il modo più sicuro è un bot nuovo solo per tollgate (passo 1 dei passi di Telegram del piano). Poi: dopo l'unione della parte 1, **prima** di aggiornare il plugin, decide quali repo tenere spenti (decisione 19 del piano) e, se nel suo account c'è già un Project chiamato «tollgate», se rinominarlo (altrimenti diventa la bacheca principale); dopo l'unione della parte 2 gli avvisi su Telegram, facoltativi, si accendono con i cinque passi che gli darai uno per uno.

## Da leggere, in quest'ordine

1. `docs/superpowers/plans/2026-11-30-tollgate-c4b-esecuzione.md`: le istruzioni.
2. Il piano di C4b, per intero: «Le due parti» (con lo scan della parte 2), «Fatti verificati» (con «Non sono fatti»), «Global Constraints», «Decisioni di questo piano» (sotto «Parte 1» e «Parte 2»: oggi 1-19 e 20-31), «Interfacce», «Le scritture verso GitHub e verso Telegram», «Review Focus», «Mappa dei file», i task della tua parte, «Copertura», «Cosa prepara l'utente», «Fermate previste», «Costo e tempi», «Revisione del piano».
3. Il progetto di C, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`: sezioni 4 e 8 per intero; poi 3, 7, 5 e 9.
4. Il piano principale di C, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`: sezioni 1, 2 (riga C4b), 3, 7 e 8 («Da C4a, per C4b» e i minori rinviati).
5. La spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md` (revisione 38, o 39 per la parte 2): 1.2, 3.1, 3.2, 7.4, 11.2, 11.3, 11.4, 12.2, 16, 18.4.
6. I rapporti delle sonde: `docs/verifiche/2026-11-25-c4-sonda.md` e `docs/verifiche/2026-11-30-c4b-sonda.md` (i fatti «C4a S<n>» e «C4b S<n>» del piano).
7. Il registro di C4a `docs/sdd/2026-11-25-tollgate-c4-ponte-github/`: `README.md`, `progress.md`, `cautele.md`, `carry.md`, `preflight-brief.md`, `implementer-rules.md`, `reviewer-rules.md`, `rereview-rules.md`, `mkbrief.sh`, `final-review-brief.md`, `final-review.md`, `rapporto-merge.md`. **Per la parte 2** anche il registro della parte 1, `docs/sdd/2026-11-30-tollgate-c4b-1-bacheche/`.
8. Il codice che il piano cita nei «Fatti verificati» (con file e riga) e nella «Mappa dei file» della tua parte. Per la parte 2 il codice è quello di `main` dopo la parte 1: i nomi del piano valgono solo se il codice li conferma (regola 1).
9. La memoria del progetto: `plugin-workflow-decisioni.md` (voci di C, le righe «- C4a eseguito», «- Piano C4b scritto» e, per la parte 2, «- C4b-1 eseguito»), `feedback-modelli-fable-opus.md`, `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.

## Come abbiamo lavorato (non cambiarlo)

- **Il progetto di C è l'autorità, poi la spec, poi il piano; per i nomi vale il codice reale.** I conflitti si decidono con una `Ruling: <cosa> — <perché> — <costo se sbagliata>` e si va avanti.
- **Scan pre-flight prima del primo task di ogni parte**, con le ruling e `carry.md` aggiornati prima di lanciare i task che ne dipendono. Nella parte 2 lo scan confronta il piano con il codice di `main` dopo la parte 1 e prova a secco il notificatore `board notify-wait` (secondo avvio che trova `board-notify.lock` preso).
- **Brief e report su file.** Il dispatch contiene il percorso del brief, **tutte** le voci di `carry.md` che nominano il task, le regole di cautela e le tre righe sulla suite. Mai la storia della sessione. Ogni subagente di sola lettura scrive la sua uscita su un file del workspace.
- **Regole di cautela nel brief di ogni subagente, al lancio.** Le eccezioni del controller non vanno mai a un subagente.
- **Modelli:** chi cerca i difetti su Fable, chi scrive o corregge su opus, **mai sonnet né haiku** (scelta dell'utente del 22/11/2026, detta con forza: non riproporla e non chiederla di nuovo).
- **Minori nel ledger** come `Task N: minor (deferred): …`; il triage lo fa la revisione finale.
- **Commit dopo ogni task** con `Co-Authored-By`, oggetto che comincia con `tollgate C4b-1:` o `tollgate C4b-2:`. Mai amend, mai `--no-verify`, mai `__pycache__`. I file nuovi in git prima della suite.
- **Correzioni raccolte, una corsa sola**: una corsa della suite costa 1,5-2,5 ore.
- **Lingua e tono.** Testi in italiano, identificatori in inglese. Risposte all'utente brevi e in parole semplici: cosa è successo, cosa costa (gratis, consumo dell'abbonamento o spesa vera), cosa consigli. Niente gergo nelle domande. **L'utente non è del mestiere:** quello che deve fare glielo dici passo per passo, e se non sa fare una cosa lo guidi o la fai tu entro le regole, senza ripetere la domanda.
- **Non chiedere all'utente scelte tra miglioramenti utili, compatibili e a basso costo: falli.** Chiedi solo per compromessi veri o per i casi delle istruzioni.

## Scelte dell'utente, da non riaprire

- **Due bacheche.** La principale è un GitHub Project dell'account dell'utente con una scheda per repo e le due percentuali (fette unite su fette totali; issue chiuse su issue totali). Quella di progetto è un Project per repo, con i lavori medi e grandi (progetto 4.1 e 4.2).
- **Solo il codice di tollgate aggiorna GitHub e Telegram, mai il modello**: aggiornare la bacheca o mandare un avviso non consuma token.
- **«Va bene indietro».** La bacheca si aggiorna quando tollgate gira sulla macchina dell'utente. Nessun workflow di GitHub Actions.
- **Solo l'account personale.** I repo delle organizzazioni restano fuori da C.
- **Niente di delicato su GitHub né su Telegram**: la lista «non va mai» del progetto 7 è vincolante, e ogni produttore nuovo entra in `COVERED_PRODUCERS` con il suo caso dei canarini.
- **Più computer, anche insieme**, sullo stesso repo. **Ruoli**: tollgate non gestisce permessi.
- **Le prove dal vivo** l'utente le fa tutte alla fine, con C6. **La sonda di C4b è già fatta**: non si rifà.
- **C4b in due parti (30/11/2026):** due sessioni, due merge, tre corse finali per parte. Costo accettato.
- **Token delle bacheche con `project` e `repo` (30/11/2026):** chi prende il file ha accesso pieno a tutti i repo dell'utente; la difesa vera resta una sola, i permessi del file (non è una cassaforte).
- **Avvisi (30/11/2026):** il segnale sulla bacheca (assegnazione, colonna `Aspetta te`) più una notifica **Telegram** mandata dal codice di tollgate, **solo se l'attesa dura da circa 2 minuti**, con una frase fissa e il link all'issue (mai titoli né testi).
- **Modelli (22/11/2026)**: chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku.
- **Il valore di un token o di una chiave non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun `.env`, nemmeno quello nella radice di questo repo.
- Il repo è pubblico: niente nomi di progetti privati, nome utente, host, login, id, chat id o token nei file.
- I profili e le regole approvati non si toccano.
- **Scelte dell'utente dell'1/12/2026** (le conferme stanno nel piano):
  - le bacheche si accendono da sole dopo l'aggiornamento del plugin (decisione 16);
  - un comando fermato in attesa della sua approvazione conta come attesa, con l'avviso nella parte 2 (decisione 4);
  - «Aspettano te» conta tutte le issue aperte assegnate all'utente, anche quelle assegnate a mano (decisione 6);
  - rispondere da Telegram non entra in C4b: è un'idea per dopo C (piano principale, sezione 8).

## Punti delicati di C4b

- **Il primo contatto vero è l'uso dell'utente** (decisione 16). I cinque documenti nuovi della parte 1 non sono mai stati visti da GitHub vero: sono copiati da quelli della sonda dove c'è, e il rapporto prima del merge lo dice. Dopo l'aggiornamento del plugin le bacheche partono da sole.
- **Un hook non si rompe mai per le bacheche** (decisione 12): `boards.refresh` gira dopo che l'esito del hook è calcolato, e ogni sua eccezione va in `board-errors.log`. Quando e dove gira (hook che non decidono, `PreToolUse` di `AskUserQuestion`, hook di controllo che registrano un veto degli effetti, repo senza lavoro legato) lo dice la tabella della decisione 12: leggila lì.
- **Un comando fermato da un veto degli effetti è un'attesa** (decisioni 4, 12 e 20 del piano): dalla riga del veto al primo passo successivo la scheda è in «Aspetta te» e, nella parte 2, partono l'assegnazione e l'avviso dopo 2 minuti. I due costi dichiarati (dopo il veto solo letture; risposta solo in chat senza approvare: l'attesa resta e l'avviso può partire lo stesso) si dicono all'utente con le parole del piano, nel rapporto prima del merge e nella fermata `merge` della parte 2.
- **Già nella parte 1 nascono i giri dello svuotatore, il ricontrollo e il via senza timbro** (regole O3, R e K2 della decisione 22, Task 2 e 6): servono perché «Aspetta te» compaia anche quando la domanda segue di pochi secondi un altro hook.
- **Tipi sconosciuti tenuti** (decisione 11): il plugin C4a installato abbandona ancora una voce di un tipo nuovo. Per questo la sessione **non svuota mai la coda vera** e non lancia comandi `board` che parlano con GitHub.
- **La chiave del bot sta nell'URL di Telegram** (parte 2): mai un URL di Telegram in un errore, in un log, in un'eccezione concatenata. Nei test Telegram risponde solo dal finto a file o da un `opener` del test, sotto `no_network()`.
- **Il notificatore** (parte 2, decisione 23 del piano): l'avviso Telegram lo manda solo `board notify-wait`, un processo suo avviato da `kick`, con il lucchetto suo (`board-notify.lock`) e il timbro `board-notify.stamp`, separato dallo svuotatore verso GitHub. Nei test è un processo vero con i tempi accorciati da `TOLLGATE_NOTIFY_TIMES`: si ferma per PID, nessuno zombie, nessun `ResourceWarning`, nessun doppio invio. Le regole (N1-N7, K1) e i tempi stanno nel piano: non copiarli, leggili lì.
- **`fakegh` e il finto Telegram sono l'unica verità dei test.** Un finto più gentile del vero fa passare un difetto: il revisore lo cerca.
- **I canarini.** `tests/test_outbound_canaries.py` è la prova che niente della lista «non va mai» arriva alla coda, a `gh` o a Telegram; `boards.py` entra in `COVERED_PRODUCERS` con il suo caso.

## Cosa deve preparare l'utente

I passi esatti stanno nel piano, sezione «Cosa prepara l'utente»: si copiano da lì, uno per volta.
- **Subito, prima della parte 1:** togliere lui la riga della chiave del bot di Telegram dal file `.env` della cartella di questo repo (lasciando le altre righe). Glielo dici nel primo messaggio della parte 1, come cosa da fare adesso; la sessione quel file non lo apre mai, nemmeno per controllare.
- **Per l'esecuzione di ciascuna parte: niente.** Il token con `project` e `repo` è già nel file; Telegram non serve alla sessione. Prima di dirlo il controller lancia `board token status` (eccezione 4 delle istruzioni) e, se il token manca o non è sicuro, lo dice nel primo messaggio con i passi di `/tollgate:setup`, uno per uno.
- **Dopo il merge della parte 1, prima di aggiornare il plugin:** decidere quali repo tenere spenti. Per un repo solo, la riga `[board]` e sotto `enabled = false` nel suo `tollgate.toml`, **unita sul ramo predefinito e inviata a GitHub**: vale per i lavori che cominciano dopo, non per quelli già aperti. Per spegnere tutto subito, nel suo terminale `python3 <percorso del plugin>/bin/tollgate board token remove`. Se nel suo account c'è già un Project chiamato «tollgate», diventa la bacheca principale: se non lo vuole, lo rinomina prima. Poi aggiornare il plugin: le bacheche partono da sole. Come passare la vista a «Board» sta nel rapporto di chiusura.
- **Dopo il merge della parte 2 e l'aggiornamento del plugin**, se vuole gli avvisi su Telegram: i **cinque** passi del piano, parola per parola (il primo è un bot nuovo con `/newbot`, e `/deletebot` per il vecchio se non serve ad altro, oppure la revoca della chiave con il controllo che sia cambiata: così quella rimasta nel `.env` e nella cartella sincronizzata non vale più; al passo 4 `board telegram chat` mostra il nome della chat e chiede `sì`), dati uno per volta nel rapporto di chiusura, dopo che il controller ha guardato `board token status` e `board telegram status`. **Mai incollare la chiave nella chat di Claude.**

## Stato al momento di questo brief (30/11/2026)

- **`main`** contiene il nucleo, B, C1, C2 e C4a (merge `1f3b075`, registro in `docs/sdd/2026-11-25-tollgate-c4-ponte-github/`), il piano di C4b (revisione chiusa: «Pronto» al giro 9, 0 critical, 0 important) con i suoi documenti d'esecuzione e il rapporto della sonda di C4b (`Esito: riuscita con differenze`). La spec del nucleo è alla revisione 38. Tutto è inviato a GitHub e la CI di `main` è verde.
- **Suite:** 4859 test verdi tre volte di fila su Python 3.11 e 3.13 con `PYTHONWARNINGS=error::ResourceWarning`.
- **Il token delle bacheche** nel file è un token classico fatto dal sito, con gli scope `project` e `repo`, **scadenza 90 giorni**; non è più il login di `gh` (rapporto della sonda di C4b, `docs/verifiche/2026-11-30-c4b-sonda.md`). Alla scadenza va rifatto dal sito e rimesso con `board token set`: il rapporto prima del merge della parte 1 lo dice all'utente.
- **C3** (profilo `ci`) non è iniziata e non ha un piano: è indipendente da C4b (regola 3 del piano principale per il numero della revisione della spec).
- **Sulla macchina:** `gh` 2.46.0 (`gh pr edit` rotto: memoria `github-500-transitorio`), Superpowers 7.0.0. Nessun worktree aperto.
- **Il repo locale non ha un remoto configurato**: il push di `main` si fa verso il repo pubblico del progetto, con l'indirizzo costruito da `git config user.name` e dopo `spikes/gh-p4/ghguard.py gitcheck` con `P4_PROFILE=p5` (eccezione 1 delle istruzioni).

## Costo e tempi

Stime del piano (sezione «Costo e tempi»), larghe.
- **Nessuna spesa in denaro.** Niente `claude -p`, niente eval, niente GitHub vero oltre al push, niente Telegram vero.
- **Consumo dell'abbonamento:** parte 1 circa 20-30 subagenti; parte 2 circa 25-35 (implementatori e correzioni su opus; scan, revisori e revisione finale su Fable). Può essere di più se la revisione finale chiede due giri di correzione.
- **Tempo:** parte 1 circa 10-14 corse della suite, **2-3 giorni di calendario**; parte 2 circa 12-16 corse, **3-4 giorni**; in ognuna le tre corse finali costano circa cinque ore. Più le fermate `merge` e `worktree` di ogni parte.
