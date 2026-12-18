# Brief per la sessione che scrive il piano di C6 (storia, prova vera e chiusura di C)

## Prompt per /goal

```text
Leggi per intero docs/superpowers/plans/2026-12-18-tollgate-c6-brief-scrittura.md e seguilo: scrivi il piano di C6 (recupero della storia, prova vera su GitHub e chiusura di C) e i documenti per eseguirlo, senza eseguirlo. Solo documenti su main, un commit per passo, push dalla guardia. Revisione del piano su Fable a giri finché un giro dice «pronto» con 0 critical e 0 important; chi scrive o corregge su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env; usare gh vero o Telegram vero (la rete solo per leggere con WebFetch le pagine ufficiali di GitHub e di Claude Code che il piano cita); creare repo, issue o Project. Le scelte vere chiedile a me con AskUserQuestion, in parole semplici, con il costo e un consiglio. Hai finito quando valgono i punti della sezione «Finito quando» del brief, controllati sui file: nell'ultimo messaggio lancia i controlli di quella sezione dalla radice del repo e mostrane l'uscita.
```

Leggi questo file per intero prima di fare qualsiasi altra cosa. Questa sessione **scrive** il piano di C6 e i documenti per eseguirlo, e **non lo esegue**. La sessione si avvia dalla radice del repo.

## Cosa fa C6, in breve

C6 è l'ultima fetta di C. La riga C6 della sezione 2 del piano principale di C e il progetto di C (sezioni 9, 10 e 13) le danno tre compiti.

- **Il recupero della storia** (progetto, sezione 9). È un comando che porta sulle bacheche i lavori già fatti, partendo da ciò che il repo contiene: commit di unione, registri in `docs/sdd/`, piani principali, rapporti in `docs/verifiche/`, issue e PR chiuse. Per tollgate stesso vuol dire P1-P5, B1-B8 e le fette di C. Il comando:
  - si lancia a mano, una volta per repo, e si può ripetere senza creare doppioni;
  - non inventa: un costo o una data che manca resta vuoto;
  - non riscrive lo stato locale dei lavori passati. Crea le schede e, se serve, eventi marcati come «recuperati»: la forma la decide chi costruisce.
- **La prova vera sul repo di prova privato dell'utente** (progetto, sezione 13; piano principale, decisione 5). Deve coprire:
  - un lavoro piccolo, uno medio e uno grande con tre fette;
  - una caduta simulata di GitHub, durante la quale il lavoro non si ferma (coda);
  - un'issue chiusa a mano, che l'allineamento deve segnalare;
  - il recupero della storia, senza doppioni;
  - una fermata con `AskUserQuestion` vista dagli hook.

  Il rapporto va in `docs/verifiche/`. È l'**unica** prova con GitHub vero di tutta C; le sonde di C4a e C4b servivano solo per i fatti del token.
- **La chiusura di C** (piano principale, sezione 5 «Quando C è finito»):
  - `tollgate events` e `tollgate snapshot` documentati in `docs/uso/gestionale.md`, che esiste già: va controllato e completato;
  - lo stato finale nella spec del nucleo, nel progetto di C e nel piano principale;
  - il blocco «Dopo C» (sezione 8) ridotto a un elenco unico di ciò che resta.

## Cosa scrivere

Quattro file e uno script, con la data del giorno in cui li scrivi nel nome (qui sotto `<data>`). Il modello per la forma è C3: `docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md`, `-brief-sessione.md`, `-brief-goal.md` e `-verifica-fine.py`, la versione più recente e corretta.

1. **Il piano di C6**, `docs/superpowers/plans/<data>-tollgate-c6-storia-prova-chiusura.md`, scritto con `superpowers:writing-plans`. Contiene:
   - «Fatti verificati», ognuno con la sua fonte: il codice di `main` con file e riga, oppure una pagina ufficiale letta con `WebFetch`;
   - «Global Constraints»;
   - «Decisioni di questo piano», ognuna con il costo se sbagliata;
   - «Review Focus», «Mappa dei file», «Copertura»: ogni voce della riga C6, ogni riga della sezione 3 che ha C6 come destinatario (C1 → C6, C4b/C5 → C6, C5 → C6) e **ogni voce della sezione 8 che dice «C6», «a C6» o «per C6»** ha un task, oppure un rinvio a «Dopo C» con il motivo;
   - i task, con firme e test, senza il codice;
   - la **specifica della prova vera**: passi, chi fa cosa, quali comandi vanno a GitHub vero e dalla guardia con quale profilo, cosa si misura, come si pulisce, il costo;
   - la tabella «Revisione del piano» in fondo.
2. **Le istruzioni d'esecuzione**, `<data>-tollgate-c6-esecuzione.md`, con:
   - ramo e worktree;
   - lo scan pre-flight, l'ordine e i modelli;
   - le regole di cautela, con le sole eccezioni del controller, una per una. Qui le eccezioni per GitHub vero sono più larghe che in C3, quindi vanno scritte con precisione: quali comandi, su quale repo, con quale profilo della guardia;
   - quando fermarsi e chiedere, compresa una fermata prima di ogni contatto con GitHub vero;
   - la chiusura.
3. **Il brief della sessione d'esecuzione**, `<data>-tollgate-c6-brief-sessione.md`, con «Il lavoro è finito quando».
4. **Il brief corto per l'obiettivo**, `<data>-tollgate-c6-brief-goal.md`, con in testa `## Prompt per /goal` e poi «Finito quando», diviso per situazione e con le righe esatte del ledger. Le situazioni sono almeno queste:
   - prova riuscita e merge;
   - prova non riuscita;
   - in attesa dell'utente;
   - fermata per un altro caso.
5. **Lo script di verifica**, `<data>-tollgate-c6-verifica-fine.py`, sul modello di quello di C3:
   - controlla ogni punto di «Finito quando» sui file;
   - esce con 0 quando il lavoro è finito o «finito per ora»;
   - si prova a secco su tutte le situazioni previste e sulla **storia vera di `main`**, dove deve dire «non cominciato»;
   - il merge si cerca con `git log --first-parent <sha dello scan>..main`, come negli script di C5 e C3.

Solo documenti: nessun codice del plugin, nessun `claude -p`, nessun eval, nessuna chiamata a GitHub vero tranne il push di `main` dalla guardia.

## Da leggere, in quest'ordine

1. **La memoria del progetto**:
   - `plugin-workflow-decisioni.md`: le voci di C e le righe «- C3 eseguito», «- C5 eseguito», «- C4a eseguito», «- C4b-2 eseguito», e quella su Telegram;
   - `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `feedback-modelli-fable-opus.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.
2. **Il progetto di C**, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`, per intero. È l'autorità per C6. Le scelte marcate «utente» non si discutono; quelle marcate «mia scelta» si correggono solo con un motivo scritto.
3. **Il piano principale di C**, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`:
   - sezioni 1 e 2 (riga C6), 3 (le righe verso C6), 4, 5, 6 e 7;
   - la **sezione 8 per intero**: è piena di voci «a C6» lasciate dalle fette prima (C1, C4b-1, C4b-2, C5, C3), da raccogliere una per una.
4. **La spec del nucleo**, `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, alla revisione 42 (quella che C6 scriverà è la 43). Le sezioni da leggere:
   - 1.2 (limiti);
   - 5 e 6 (fette e schede);
   - 9.1-9.2 (file di tollgate e `guard`);
   - 12 (coda, bacheche, allineamento, Telegram);
   - 18 (eventi, fotografia);
   - 20 (versioni).
5. **Le sonde e le prove già fatte**:
   - `docs/verifiche/2026-11-25-c4-sonda.md` e `docs/verifiche/2026-11-30-c4b-sonda.md`: come si è usato GitHub vero, la guardia `spikes/gh-p4/ghguard.py` con i suoi profili, la pulizia, il token;
   - `docs/verifiche/2026-12-15-c3-prova-flusso.md` e lo script `spikes/run-b1-flow.sh`: come gira una prova con `claude` vero, il costo e i limiti visti (la deroga `ci`, i `libero`).
6. **I registri** di C5 e C3 (`docs/sdd/2026-12-10-tollgate-c5-fette/` e `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/`, con `README.md`, `progress.md` e `rapporto-merge.md`): il metodo più recente e le sue lezioni.
7. **Il codice reale di `main`**, da cui partono i nomi (regola 1 del piano principale):
   - coda e bacheche: `bin/tollgate_core/ghqueue.py`, `ghops.py`, `outbound.py`, `boards.py`;
   - fette: `slicing.py`; adozione: `adopt`;
   - allineamento: `board align`;
   - eventi e fotografia: `events.py`, `snapshot.py`;
   - il wrapper degli hook, `hooks/run`, e `runner.py` (`_asks_user`, per la fermata vista dagli hook);
   - `tests/fakegh.py`.
8. **Le pagine d'uso**: `docs/uso/gestionale.md`, `bacheche.md`, `limiti.md`, `installazione.md`, `emergenze-e-aggiornamenti.md`.

## Scelte già fatte, da non riaprire

- **Niente GitHub vero nei test** (regola 5 del piano principale): il `gh` dei test è `tests/fakegh.py`. GitHub vero si usa solo nella prova di C6, sul repo di prova privato dell'utente, e solo dal controller della sessione d'esecuzione, mai da un subagente.
- **Niente di delicato su GitHub** (progetto, sezione 7): il test che controlla ogni scrittura verso GitHub vale anche per il recupero della storia.
- **Il token delle bacheche** sta nel file protetto, come scelto il 25/11/2026. Non si legge, non si stampa e non si scrive mai il suo valore, né quello della chiave del bot o della chat. Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun file `.env`; i controlli si fanno solo con `board token status` e `board telegram status`.
- **Modelli (22/11/2026).** Chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku.
- **Le prove dal vivo le fa l'utente alla fine, con C6.** Il piano deve dire con precisione cosa fa l'utente, passo per passo, in parole semplici: l'utente non è del mestiere.
- **I profili e le regole approvati non si toccano.**
- **Il repo `ginz0ls/tollgate` è pubblico.** Nei file non vanno nomi di progetti privati, nome utente, host, login, id o token. Il repo di prova si scrive `REPO-DI-PROVA` e il login `OWNER`.
- **Non si tocca** `docs/trascrizione edo aws workflow.md`, che è dell'utente.

## Punti aperti da decidere nel piano

- **Il recupero della storia.**
  - Da quali fonti legge, in che ordine, e come riconosce un lavoro passato senza inventarlo.
  - Quale chiave rende la ripetizione senza doppioni (si appoggia a `ghqueue.item_key` e ai marcatori di `ghops`, riga C4b/C5 → C6).
  - Che forma hanno gli eventi «recuperati», o se non servono.
  - Cosa fa con i lavori di tollgate stesso, che hanno registri ma non issue.
  - Quanto costa in richieste a GitHub su un repo con molta storia.
- **La prova vera.**
  - Come gira: con `claude` vero sul repo di prova, come le prove di B e C, o con l'utente alla tastiera, o tutte e due. Quanto costa sull'abbonamento: le prove di C2 e C3 sono costate 19,55 e 23,64 USD equivalenti, e C6 ha tre lavori.
  - Quali comandi vanno a GitHub vero e da quale guardia.
  - Come si simula la caduta di GitHub senza toccare la rete del computer.
  - Come si pulisce il repo di prova alla fine.
  - Cosa succede se il repo di prova non c'è più o il token è scaduto.
- **L'installazione del plugin.** Oggi tollgate non è installato nella cache dei plugin di Claude Code: i comandi si lanciano da `bin/tollgate` del repo. Per la prova vera, e per l'uso nei progetti dell'utente dopo C, decidi se e come installarlo, con i passi per l'utente.
- **Le voci «a C6» della sezione 8.** Per ognuna decidi se C6 la chiude o se passa a «Dopo C», con il motivo. Fra queste:
  - `_asks_user` e `json_str` dipendono dall'ordine delle chiavi;
  - `fakegh` accetta qualunque colore;
  - la cache di `RepoCounts`;
  - `kick_notifier` con la voce `telegram` illeggibile;
  - il costo degli hook con molti piani a fette (F3);
  - il piano delle fette guasto;
  - la madre confrontata solo per numero;
  - il ramo `except` di `adopt`;
  - la fetta vecchia dopo una nuova approvazione.
- **Se C6 va divisa**, ad esempio C6a (codice del recupero e voci della sezione 8) e C6b (prova vera e chiusura). Se cambia il numero di sessioni o di merge, è una domanda per l'utente, con il costo di ciascuna strada.
- **La versione del plugin.** C3 ha portato `0.4.0`. Decidi se C6 la cambia e cosa vuol dire per `/tollgate:init --update`.
- **Sicurezza fin dal progetto.** Per ogni task: cosa può andare storto e quale test lo impedisce. Ad esempio il recupero che scrive su un repo che non è dell'utente, un dato delicato che finisce in una scheda, la prova che tocca il repo sbagliato.

## Lezioni di C2, C3 e C5 da mettere nel piano e nelle istruzioni

- **L'utente non è del mestiere.** Ogni cosa che deve fare si scrive passo per passo, e le domande sono semplici, con il costo e un consiglio.
- **Prima della domanda di merge** il controller lancia `board token status` e `board telegram status` e scrive la riga delle presenze nel ledger.
- **La suite.**
  - Ha 5498 test; una corsa dura da 1 a 2,5 ore sotto carico, con due interpreti.
  - Tre corse finali costano da 3 a 5 ore: il brief lo dice all'utente prima.
  - I file nuovi vanno aggiunti a git prima della suite.
  - Due test (`test_db_restore_interactive_eof_and_ctrl_c` e `test_linked_config_real_path_denied_by_whole_chain`) diventano rossi da soli sotto carico: si ripetono da soli, e se tornano verdi non fermano un giro.
- **La CI di `main` dura circa 40 minuti.** Le attese si fanno a blocchi sotto i dieci minuti, con `gh run view` dalla guardia ogni minuto e mezzo e non con `gh run watch`, che ha fatto scattare il limite di richieste di GitHub in C3. Dopo il merge, i commit di documenti si inviano insieme.
- **`.git/index.lock`** compare per qualche secondo, perché la cartella è sincronizzata da MEGA: si ritenta, non si cancella mai.
- **Il registro copiato su `main`** si anonimizza con `evals/scrub.py anonymize`. In più si mascherano il login (da `git config user.name`), il nome del repo di prova e le forme di chiave.
- **Le righe del ledger** hanno parole esatte, perché lo script le cerca così. Dopo il rapporto del merge le decisioni si scrivono come righe `Nota:`.
- **Il caso della deroga in C3.** Un agente che trova un blocco che non sa superare può aprire un blocco `permission` e fermarsi. Nella prova vera di C6 ogni passo che chiede un atto dell'utente va previsto e scritto.

## Come lavorare

- **Domande all'utente.** Si chiedono solo le scelte vere, con `AskUserQuestion`, in parole semplici, con il costo esplicito e un consiglio. Le risposte si scrivono con la data nel progetto di C e nel piano principale. Il resto si decide con una `Ruling:` nel piano.
- **Revisione del piano.** La fa **Fable** a contesto pulito, in sola lettura, a giri, finché un giro dice «pronto» con 0 critical e 0 important. I minor si correggono. Le regole di cautela vanno nel brief di ogni subagente, al lancio.
- **Commit e push.**
  - Per un commit bastano `python3 -B -m unittest tests.test_docs` verde e `git status` pulito, salvo il file dell'utente.
  - Push solo con `URL="https://github.com/$(git config user.name)/tollgate.git"`, dopo `P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py gitcheck -- push "$URL" main` uscito con 0.
  - Mai push forzato, `reset --hard`, `--no-verify`, amend o `git stash`.
- **Controlli su nome utente, host, login e token:** usa `/usr/bin/grep -ra`, senza stampare i valori.
- **Lingua.** Testi in italiano con gli accenti giusti, identificatori in inglese.

## Stato al momento di questo brief (18/12/2026)

- **`main`** contiene il nucleo, B e C1-C5.
  - C3 è unita con il merge `4afacf7`, con il registro in `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/`.
  - La spec del nucleo è alla revisione 42 e il plugin alla versione `0.4.0`.
  - La CI di `main` è verde.
  - Questo brief è committato su `main` ma non ancora inviato: lo invia il primo push della sessione.
- **Suite:** 5498 test verdi tre volte su Python 3.11 e 3.13.
- **Token e Telegram:** il token delle bacheche c'è e gli avvisi Telegram sono attivi.
- **C6 non è iniziata.**
- **Sulla macchina:**
  - nessun worktree aperto;
  - `gh` 2.46.0;
  - Superpowers 7.0.2;
  - il plugin tollgate non è installato nella cache dei plugin;
  - nessun progetto dell'utente usa tollgate.

## Finito quando

Ogni punto si controlla leggendo un file. Alla fine lancia i controlli dalla radice del repo e mostrane l'uscita nell'ultimo messaggio.

- **I file sono su `main` e su GitHub.** I quattro file del piano di C6 e lo script di verifica sono committati e inviati:
  - `git ls-tree -r --name-only main docs/superpowers/plans/` li mostra;
  - `git status --short` mostra solo il file non tracciato dell'utente;
  - `git ls-remote "https://github.com/$(git config user.name)/tollgate.git" main` dà lo stesso SHA di `git rev-parse main`.
- **La revisione è chiusa.** L'ultima riga della tabella «Revisione del piano» del piano di C6 dice «Pronto», 0 critical, 0 important.
- **Il brief-goal e lo script sono pronti.** Il brief-goal di C6 ha la sezione `## Prompt per /goal`. Lo script, lanciato a secco, dà l'esito atteso su ogni situazione prevista e sulla storia vera di `main`.
- **I test dei documenti passano:** `python3 -B -m unittest tests.test_docs` è verde.
- **Le scelte sono scritte.** Le risposte dell'utente sono scritte con la data nel progetto di C e nel piano principale.
- **Il piano principale lo nomina.** La riga C6 della sezione 2, o lo stato in testa, ha il nome del file del piano di C6.
- **La memoria lo registra.** `plugin-workflow-decisioni.md` ha una riga che comincia con «- Piano C6 scritto».
- **L'utente ha ricevuto, in italiano semplice:**
  - cosa fa C6;
  - le scelte chieste e le risposte;
  - cosa dovrà fare lui nella prova vera, e quando;
  - quanto costerà e quante sessioni servono;
  - dove la sessione d'esecuzione si fermerà a chiedere;
  - il testo per `/goal`, copiato dal brief-goal di C6.
