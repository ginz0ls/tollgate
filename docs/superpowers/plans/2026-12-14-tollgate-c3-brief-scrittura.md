# Brief per la sessione che scrive il piano di C3 (profilo `ci`)

## Prompt per /goal

```text
Leggi per intero docs/superpowers/plans/2026-12-14-tollgate-c3-brief-scrittura.md e seguilo: scrivi il piano di C3 (il profilo ci) e i documenti per eseguirlo, senza eseguirlo. Solo documenti su main, un commit per passo, push dalla guardia. Verifica delle fonti e revisione del piano su Fable a giri finché un giro dice «pronto» con 0 critical e 0 important; chi scrive o corregge su opus, mai sonnet né haiku; le regole di cautela nel brief di ogni subagente al lancio. Mai: leggere o stampare il valore di un token, della chiave del bot o della chat; aprire ~/.config/tollgate/, ~/.config/gh/ o un file .env; usare gh vero o Telegram vero (rete solo per leggere con WebFetch le pagine ufficiali e le licenze delle fonti). Le scelte vere chiedile a me con AskUserQuestion, in parole semplici, con il costo e un consiglio. Hai finito quando valgono i punti della sezione «Finito quando» del brief, controllati sui file: nell'ultimo messaggio lancia i controlli di quella sezione dalla radice del repo e mostrane l'uscita.
```

Leggi questo file per intero prima di fare qualsiasi altra cosa. Questa sessione **scrive** il piano di C3 e i documenti per eseguirlo, e **non lo esegue**. La sessione si avvia dalla radice del repo.

## Cosa fa C3, in breve

Il piano principale di C (riga C3 della sezione 2), il progetto di C (sezione 11, voce «`ci`») e il catalogo dei profili (righe `ci` e `rules-ci`) dicono che C3 costruisce il profilo **`ci`**, come C2 ha costruito `security`:

- si accende sui workflow del progetto: `.github/workflows/**` esclusi i `tollgate-*`, che sono del gate; poi `.gitlab-ci.yml` e `scripts/ci/**`;
- porta il lavoro a **L2**;
- ha un implementatore e un revisore di area (`implementer-ci` su opus, `reviewer-ci` su Fable);
- alla revisione finale usa lo stesso specialista di `security`, `final-security`;
- le regole `rules-ci` nascono da fonti verificate, con la licenza, e si scrivono con parole nostre. Le regole minime del catalogo sono:
  - `permissions` esplicito e minimo;
  - le azioni fissate a uno SHA;
  - nessun segreto in `pull_request` da fork;
  - nessun `pull_request_target` con il checkout del codice della PR;
- **l'utente approva le regole** prima che il profilo si proponga. Il codice si può unire anche prima, con il profilo spento (piano principale, regola 4);
- c'è una prova reale con `claude -p`, come in C2.

C6 comincia solo con C2 e C3 «unite o rinviate dall'utente» (riga C6 del piano principale).

## Cosa scrivere

Quattro file e uno script, con la data del giorno in cui li scrivi nel nome (qui sotto `<data>`). Il modello per la forma dei documenti d'esecuzione è C5 (`docs/superpowers/plans/2026-12-10-tollgate-c5-esecuzione.md`, `-brief-sessione.md`, `-brief-goal.md`, `-verifica-fine.py`). Il modello per il contenuto di un profilo è C2 (`docs/superpowers/plans/2026-11-22-tollgate-c2-profilo-security.md` e gli altri suoi documenti).

1. **Il piano di C3**, `docs/superpowers/plans/<data>-tollgate-c3-profilo-ci.md`, scritto con `superpowers:writing-plans`. Contiene:
   - «Fatti verificati», con la fonte di ogni fatto: il codice di `main` con file e riga, oppure una pagina ufficiale letta con `WebFetch`;
   - «Global Constraints»;
   - «Decisioni di questo piano», ognuna con il costo se sbagliata;
   - la tabella delle precedenze con gli altri sette profili (`base`, `ai`, `infra`, `backend`, `frontend`, `database`, `security`), provata con una sonda sui frammenti veri, a ogni giro di revisione;
   - «Review Focus», «Mappa dei file», «Copertura». Ogni voce della riga C3 del piano principale, ogni riga «C2 → C3» della sezione 3 e **ogni voce della sezione 8 che nomina C3 o `ci`** ha un task, oppure un rinvio con il motivo;
   - i task, con firme e test, non con il codice;
   - la tabella «Revisione del piano» in fondo.
2. **Le istruzioni d'esecuzione**, `<data>-tollgate-c3-esecuzione.md`, con:
   - ramo `c3-profilo-ci`, worktree `.claude/worktrees/c3`, sessione avviata dalla radice del repo;
   - lo scan pre-flight;
   - ordine e modelli;
   - le regole di cautela, con le sole eccezioni del controller, una per una;
   - quando fermarsi e chiedere, compresa la fermata per l'approvazione delle regole;
   - la chiusura: gli stessi passi di C5, con le lezioni qui sotto.
3. **Il brief della sessione d'esecuzione**, `<data>-tollgate-c3-brief-sessione.md`, con «Il lavoro è finito quando».
4. **Il brief corto per l'obiettivo**, `<data>-tollgate-c3-brief-goal.md`:
   - in testa ha la sezione `## Prompt per /goal`, con il testo esatto da incollare dopo `/goal`;
   - poi «Finito quando», scritto a situazioni come quello di C2, con le righe esatte del ledger:
     - regole approvate;
     - regole rinviate;
     - in attesa dell'utente;
     - fermata per un altro caso.
5. **Lo script di verifica**, `<data>-tollgate-c3-verifica-fine.py`, sul modello di `2026-12-10-tollgate-c5-verifica-fine.py`:
   - controlla ogni condizione di «Finito quando» sui file;
   - stampa la situazione e l'esito di ognuna;
   - esce con 0 quando il lavoro è finito o «finito per ora»;
   - va provato a secco su tutte le situazioni previste, e il brief-goal dice quante;
   - **il merge si cerca dopo lo scan pre-flight**: con `git log --first-parent <sha dello scan>..main`, come nello script di C5 corretto (`63ec15e`), mai tra tutti i commit «tollgate C3:» di `main`, perché i commit della pianificazione hanno lo stesso prefisso.

Solo documenti: nessun codice del plugin, nessun `claude -p`, nessun eval. Verso GitHub vero solo il push di `main` dalla guardia. La rete serve solo per leggere con `WebFetch` le pagine ufficiali e le licenze delle fonti. Lavora su `main`, con un commit per ogni passo e per ogni giro di revisione.

## Da leggere, in quest'ordine

1. **La memoria del progetto**:
   - `plugin-workflow-decisioni.md`: voci di C, le righe «- C2 eseguito» e «- C5 eseguito»;
   - `feedback-domande.md`, `feedback-spiegazioni-semplici.md`, `feedback-modelli-fable-opus.md`, `sessioni-nei-worktree.md`, `github-500-transitorio.md`.
2. **Il progetto di C** `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`:
   - sezione 11 per intero: è l'autorità per C3, comprese le scelte dell'utente del 22/11/2026 scrivendo C2 (modelli, sicurezza fin dal progetto in ogni lavoro);
   - sezioni 2, 12 e 14.

   Le scelte marcate «utente» non si discutono. Quelle marcate «mia scelta» si correggono solo con un motivo scritto nel piano.
3. **Il piano principale di C** `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`:
   - sezione 1, regole 1-6, soprattutto la 3 (numero della revisione della spec) e la 4 (approvazione);
   - righe C3 e C6 della sezione 2;
   - sezione 3, la riga «C2 → C3» per intero: dice cosa decide C3 (come `final-security` riceve `rules-ci`, le skill di `reviewer-ci`, `AREAS` e `FINAL_AREAS` nei test, il paragrafo `R-CI-` da scrivere uguale in quattro agenti);
   - sezioni 4, 6 e 7;
   - sezione 8: ogni voce che nomina C3 o `ci`, le voci 3 e 6 di «Dopo C», i rinviati di C2 (la frase superata in `docs/profili/security.md` e `docs/profili/database.md`, da proporre all'utente alla prossima revisione delle pagine).
4. **Il catalogo** `docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md`:
   - le righe `ci` delle sezioni 2, 2.1 e 2.3 (il `dod` propone la validazione dei workflow, per esempio `actionlint`);
   - la riga `rules-ci` della sezione 4;
   - la nota 1 della sezione finale: i workflow del progetto non sono più protetti, sono il profilo `ci`.
5. **Il progetto di B** `docs/superpowers/specs/2026-10-27-tollgate-b-profili-design.md`: come si costruisce un profilo (sezioni 3.4, 4, 5, 11-14).
6. **La spec del nucleo** `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, alla revisione 41. La revisione che C3 scriverà è la 42.
   - 6.3 (precedenza per segmenti letterali), 7.1, 7.3, 8.5, 8.7, 11.2, 16, 18.4, 20;
   - la riga «file di tollgate» della sezione 0 e le sezioni 9.1-9.2: i workflow `tollgate-*` sono del gate, e `guard` controlla i workflow aggiunti o modificati da una PR. Il piano dice come il profilo `ci` e `guard` stanno insieme senza doppioni e senza buchi;
   - le parti sulla revisione finale L2 e sugli specialisti finali (`final_specialist`, `dod.specialists`).
7. **Il profilo modello**, C2 (`security`), che condivide con `ci` lo specialista finale:
   - `skills/rules-security/SKILL.md`, `templates/profiles/security.toml`, `docs/profili/security.md`, `docs/profili/verifiche/security-fonti.md`;
   - `agents/implementer-security.md`, `agents/reviewer-security.md`, `agents/final-security.md`;
   - `tests/test_rules_security.py`, la classe delle precedenze di `security` in `tests/test_init.py`, `tests/test_manifest.py` (`AREAS`, `FINAL_AREAS`, `test_area_agents_derive_from_generic`, `test_agent_models_by_role`);
   - il caso `security` di `spikes/run-b1-flow.sh` e il rapporto `docs/verifiche/2026-11-22-c2-prova-flusso.md`;
   - il registro `docs/sdd/2026-11-22-tollgate-c2-profilo-security/`.
8. **Il registro di C5** `docs/sdd/2026-12-10-tollgate-c5-fette/` (`README.md`, `progress.md`, `rapporto-merge.md`): il metodo più recente e le sue lezioni.
9. **Il codice reale di `main`**, da cui partono i nomi (regola 1: valgono quelli del codice):
   - la proposta dei profili: `bin/tollgate_flow/init.py` (`profile_blocks`, `EXCLUDED_PREFIXES`, che oggi esclude `.github/workflows/` e `.github/actions/` per tutti, `DOC_EXTENSIONS`, `SOURCE_EXTENSIONS`);
   - la scelta a runtime: `bin/tollgate_analysis/profiles.py` (`vertical_for`);
   - i subagenti di sola lettura: `bin/tollgate_core/config.py` (`review.readonly_agents`, `is_readonly`);
   - `guard` e i file di tollgate (sezione 9.2 della spec), per sapere dove passa il confine con il gate;
   - `templates/profiles/infra.toml`, che dice già che `.github/workflows/` resta fuori.
10. **Le fonti delle regole**, elencate nel catalogo:
    - `ci-cd-and-automation` di agent-skills (MIT): è installata sulla macchina, la copia la fa il controller;
    - `gha-security-review` di getsentry (Apache-2.0, «da leggere»): la licenza e il testo si verificano sulla pagina ufficiale con `WebFetch`, prima di usarla;
    - `agentic-actions-auditor` di Trail of Bits (CC-BY-SA): solo idee, con parole nostre, mai testo;
    - le pagine ufficiali di GitHub Actions e di GitLab CI per ogni fatto che una regola usa (permessi del token, eventi `pull_request` e `pull_request_target`, segreti con i fork, fissaggio per SHA), e la pagina ufficiale di `actionlint` se il `dod` la usa.

## Scelte dell'utente, da non riaprire

- **`ci` è una fetta a sé** (C3), dopo C2, costruita come `security`: Fable dove serve giudizio (verifica delle fonti, scrittura delle regole, revisione del piano, revisione finale) e la stessa approvazione dell'utente (progetto di C, sezione 11).
- **Il profilo è quello del catalogo**: i percorsi, il livello minimo L2 e lo specialista finale `final-security`.
- **Le regole nascono come in B2-B7 e in C2**:
  - una bozza con la fonte di ogni regola;
  - la verifica delle fonti da parte di un agente di sola lettura;
  - una pagina in parole semplici;
  - l'approvazione dell'utente.

  Senza approvazione il profilo non si propone.
- **I profili approvati** (`base`, `ai`, `infra`, `backend`, `frontend`, `database`, `security`) **non si toccano**. Dove una regola di `ci` si sovrappone a una già approvata (per esempio i segreti di `security`), la pagina del profilo lo dice e l'utente decide all'approvazione.
- **Modelli (22/11/2026).** Chi cerca i difetti usa Fable, chi scrive o corregge usa opus, mai sonnet né haiku. Vale per questa sessione, per la sessione d'esecuzione e per gli agenti di `ci`: `reviewer-ci` su `fable`, `implementer-ci` su `opus`. La frase del brief di C2 sugli implementatori sonnet è superata.
- **Sicurezza fin dal progetto in ogni lavoro** (22/11/2026): avversari, implementatori e revisori di `ci` hanno la stessa sezione degli agenti generici.
- **Le prove dal vivo** l'utente le fa tutte alla fine, con C6. La prova reale corta di C3 con `claude -p`, come quella di C2, resta e la fa il controller.
- **Il valore di un token, della chiave del bot o della chat non si legge, non si stampa e non si scrive mai.** Non si aprono `~/.config/tollgate/`, `~/.config/gh/` né alcun file `.env`.
- **Il repo `ginz0ls/tollgate` è pubblico**: dalle pagine e dalle skill si prendono fatti con parole nostre, mai testo intero. Niente nomi di progetti privati, nome utente, host, login, id o token nei file.
- **Non si tocca** `docs/trascrizione edo aws workflow.md` (dell'utente).

## Punti aperti da decidere nel piano

- **I percorsi contro il gate e contro gli altri profili.** Per ognuno decidi la forma e il costo, provati con la sonda su `init.profile_blocks` e `profiles.vertical_for` con i frammenti veri. Scrivi separati i costi di proposta e quelli di runtime: `exclude` ed `EXCLUDED_PREFIXES` decidono solo la proposta.
  - `.github/workflows/**`: oggi `EXCLUDED_PREFIXES` lo esclude per tutti. Serve un'eccezione per il solo `ci` (riga C3 del piano principale), e i `tollgate-*` restano fuori.
  - `.github/actions/**` (azioni composite del progetto): il catalogo non lo nomina. Decidi se entra, con il costo, tenendo fuori `.github/actions/tollgate-*/**`.
  - `.gitlab-ci.yml` e i file che include, contro `infra` e contro i documenti.
  - `scripts/ci/**` contro `backend` e i file trovati per contenuto (regola di I-1).
- **`ci` e `guard`.** `guard` controlla già i workflow che una PR aggiunge o modifica (spec 9.2). Decidi cosa fa il profilo in più (regole al revisore, specialista finale) e come la pagina lo spiega all'utente senza promettere ciò che `guard` non fa.
- **`final-security` e `rules-ci`.** La riga «C2 → C3» lascia a C3 la scelta: una sezione in più nello specialista, un secondo agente, oppure la skill nel frammento. Decidi con il costo, il tetto di 3 skill per agente e i test di deriva (`test_area_agents_derive_from_generic`, il paragrafo `R-CI-` scritto uguale in `final-reviewer`, `finding-verifier`, `final-database` e `final-security`).
- **Le skill di `reviewer-ci`.** Il catalogo mette `rules-ci` e `rules-security`. Da B3 le precaricano gli agenti dal frontmatter: decidi la lista, nel tetto di 3 con `rules-base`.
- **Il `dod`.** Il catalogo propone la validazione dei workflow (per esempio `actionlint`). Decidi come diventa un `dod` che dipende dal progetto, sapendo che i comandi del `dod` girano senza veto (spec 8.7) e che `actionlint` può non essere installato.
- **Il rilevamento per contenuto**: se serve, con quali marcatori e con quale pagina ufficiale ciascuno. Probabilmente non serve, perché i workflow si riconoscono dal percorso: scrivilo con il motivo.
- **Le sovrapposizioni con le regole approvate** (segreti, input non fidato, permessi): come le dice la pagina, e cosa chiede all'utente all'approvazione.
- **La versione del plugin.** C5 ha portato `0.3.0`. Decidi se C3 la cambia, e cosa vuol dire per `/tollgate:init --update` nei repo dell'utente.
- **La prova reale.** Serve un lavoro L2 su un workflow, verificabile senza rete e senza GitHub vero. Lo script è `spikes/run-b1-flow.sh`, con un caso nuovo come `security` in C2. Decidi fino a dove arriva (anche la revisione finale con `final-security`) e quanto costa sull'abbonamento: il dato di C2 è 19,55 USD equivalenti, quasi metà nei giri degli avversari su Fable (piano principale, «Dopo C», voce 9).
- **Quali rinvii chiude C3**, tra quelli della sezione 8 del piano principale di C. Gli altri restano aperti, con il motivo.
- **Sicurezza fin dal progetto.** Per ogni task: cosa può andare storto e quale test lo impedisce. Per esempio un workflow di prova che, per errore, finisce acceso nel repo di tollgate, o un percorso che fa uscire un `tollgate-*` dal gate.
- **Se C3 è abbastanza piccola o va divisa**, e dove la sessione d'esecuzione si ferma per l'approvazione delle regole. Se la scelta cambia il numero di sessioni o di merge, è una domanda per l'utente, con il costo di ciascuna strada.

## Lezioni di C2 e C5 da mettere nel piano e nelle istruzioni

- **L'utente non è del mestiere.** Ogni cosa che deve fare (approvare le regole, rispondere alle fermate) va scritta passo per passo. Le domande sono in parole semplici, con il costo e un consiglio.
- **L'approvazione delle regole** (C2): la sessione d'esecuzione mostra la pagina del profilo, chiede con `AskUserQuestion` e scrive la risposta in una riga del ledger con parole esatte. Lo script la cerca così.
- **Prima della domanda di merge** il controller lancia `board token status` e `board telegram status`, scrive la riga delle presenze nel ledger e la mette nella domanda.
- **La suite.**
  - Una corsa dura da 40 minuti a 1,5 ore sotto carico, con due interpreti; in C5 le corse finali sono andate da 2459 a 4545 secondi.
  - Tre corse finali costano qualche ora: il brief lo dice all'utente prima.
  - I file nuovi vanno aggiunti a git prima della suite: `tests/test_b1_scripts.py` copia il plugin dai soli file tracciati.
- **Una corsa interrotta** si rilancia da capo: l'implementatore si riprende con `SendMessage` e il suo id.
- **I comportamenti degli hook si provano attraverso il wrapper** `hooks/run`, non solo con `run_hook`.
- **La CI di `main` dura circa mezz'ora**: le attese si scrivono a blocchi sotto i dieci minuti. La CI annulla la corsa precedente a ogni push sullo stesso ramo: dopo il merge, i commit di documenti si inviano insieme o a CI finita.
- **`.git/index.lock`** compare per qualche secondo (cartella sincronizzata da MEGA): si ritenta, non si cancella mai.
- **Il registro copiato su `main`** si anonimizza con `evals/scrub.py anonymize`. In più si mascherano il login (da `git config user.name`, mai da GitHub), il nome del repo di prova e le forme di chiave.
- **Le righe del ledger** hanno parole esatte e lo script le cerca così. Dopo il rapporto del merge le decisioni sono righe `Nota:`.
- **Lo script di verifica** si prova a secco anche sulla storia vera di `main`, non solo su repo finti: in C5 il punto 7.1 ha preso per merge un commit della pianificazione, e solo la prova sulla storia vera l'avrebbe scoperto.

## Come lavorare

- **Domande all'utente.** Si chiedono solo le scelte vere (compromessi, costi), con `AskUserQuestion`, in parole semplici, con il costo esplicito (gratis, consumo dell'abbonamento o spesa vera) e un consiglio. Le risposte si scrivono con la data nel progetto di C, sezione 11. I miglioramenti utili, compatibili e a basso costo si fanno senza chiedere. Il resto si decide con una `Ruling:` scritta nel piano.
- **Verifica delle fonti e revisione del piano.**
  - Le fa **Fable** a contesto pulito, in sola lettura, a giri, finché un giro dice «pronto» con 0 critical e 0 important.
  - I minor si correggono.
  - La tabella dei giri va in fondo al piano.
  - Le regole di cautela vanno nel brief di ogni subagente, al lancio.
- **Commit e push.**
  - Bastano `python3 -B -m unittest tests.test_docs` verde e `git status` pulito, salvo il file non tracciato dell'utente, perché si toccano solo documenti.
  - Il push si fa solo con `URL="https://github.com/$(git config user.name)/tollgate.git"`, dopo `P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py gitcheck -- push "$URL" main` uscito con 0. Il repo locale non ha un remoto.
  - Mai push forzato, `reset --hard`, `--no-verify`, amend, `git stash`.
- **Controlli su nome utente, host, login e token.** In questa shell `grep` è una funzione che salta i binari e i file ignorati: usa `/usr/bin/grep -ra`, senza stampare i valori.
- **Lingua.** Testi in italiano con gli accenti giusti, identificatori in inglese. Risposte all'utente brevi e semplici.

## Stato al momento di questo brief (14/12/2026)

- **`main`** contiene il nucleo, B, C1, C2, C4a, C4b e C5.
  - Il merge di C5 è `e1906e7` (`git merge --no-ff`), con il registro in `docs/sdd/2026-12-10-tollgate-c5-fette/`.
  - La spec del nucleo è alla revisione 41. Il plugin è alla versione `0.3.0`.
  - Tutto è inviato a GitHub e la CI di `main` è verde.
- **Suite:** 5333 test verdi tre volte di fila su Python 3.11 e 3.13, con `PYTHONWARNINGS=error::ResourceWarning`.
- **Token e Telegram:** il token delle bacheche c'è; gli avvisi Telegram sono attivi.
- **C3** (profilo `ci`) non è iniziata: nessun file di `rules-ci`, `ci.toml`, `docs/profili/ci.md` né degli agenti `implementer-ci` e `reviewer-ci`. **C6** non è iniziata.
- **Sulla macchina:**
  - `gh` 2.46.0 (`gh pr edit` rotto: memoria `github-500-transitorio`), Superpowers 7.0.2;
  - nessun worktree aperto: il ramo `c5-fette` è cancellato dopo il merge;
  - il plugin tollgate non è installato nella cache dei plugin: i comandi si lanciano da `bin/tollgate` del repo.

## Finito quando

Ogni punto si controlla leggendo un file. Alla fine lancia i controlli dalla radice del repo e mostrane l'uscita nell'ultimo messaggio.

- **I file sono su `main` e su GitHub.** I quattro file del piano di C3 e lo script di verifica sono committati e inviati:
  - `git ls-tree -r --name-only main docs/superpowers/plans/` li mostra;
  - `git status --short` mostra solo il file non tracciato dell'utente;
  - `git ls-remote "https://github.com/$(git config user.name)/tollgate.git" main` dà lo stesso SHA di `git rev-parse main`.
- **Le fonti sono verificate.** Il piano ha, per ogni fonte, la licenza letta sulla pagina ufficiale con la data, e la verifica di Fable è nella tabella «Revisione del piano» o in una tabella a sé.
- **La revisione è chiusa.** L'ultima riga della tabella «Revisione del piano» del piano di C3 dice «Pronto», 0 critical, 0 important.
- **Il brief-goal e lo script sono pronti.** Il brief-goal di C3 ha la sezione `## Prompt per /goal`, e lo script di verifica, lanciato a secco, dà l'esito atteso su ogni situazione prevista e sulla storia vera di `main` («non cominciato»).
- **I test dei documenti passano:** `python3 -B -m unittest tests.test_docs` è verde.
- **Le scelte sono scritte.** Le risposte dell'utente, se ce ne sono state, sono scritte con la data nel progetto di C (sezione 11) e nel piano principale.
- **Il piano principale lo nomina.** Il piano principale di C ha, nella riga C3 della sezione 2 o nello stato in testa, il nome del file del piano di C3.
- **La memoria lo registra.** `plugin-workflow-decisioni.md` nella memoria ha una riga che comincia con «- Piano C3 scritto».
- **L'utente ha ricevuto, in italiano semplice:**
  - cosa fa C3;
  - le scelte chieste e le risposte;
  - quando dovrà approvare le regole, e cosa vedrà;
  - quanto costerà eseguirla e quante sessioni servono;
  - dove la sessione d'esecuzione si fermerà a chiedere;
  - il testo per `/goal`, copiato dalla sezione `## Prompt per /goal` del brief-goal di C3.
