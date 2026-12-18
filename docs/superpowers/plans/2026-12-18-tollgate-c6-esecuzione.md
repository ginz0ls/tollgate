# Esecuzione del piano C6: istruzioni per l'agente

Esegui il piano `docs/superpowers/plans/2026-12-18-tollgate-c6-storia-prova-chiusura.md` (C6: storia, prova vera e chiusura di C) con la skill `superpowers:subagent-driven-development`.

C6 si esegue **in due parti**, per scelta dell'utente del 18/12/2026, ognuna con la sua sessione, il suo ramo e il suo merge:
- **C6a**, i Task 1-9: il codice;
- **C6b**, i Task 10-13: la prova vera e la chiusura di C. Comincia solo dopo il merge di C6a.

Una sessione esegue **una sola parte**: quella che lo script di verifica dà come non finita. I dettagli dei task (file, firme, test) stanno **solo nel piano**.

| | C6a | C6b |
|---|---|---|
| Task del piano | 1-9 | 10-13 |
| Quando comincia | ora: `main` ha C3 e il piano | dopo `Merge: OK dell'utente` di C6a e la sua chiusura |
| Ramo | `c6a-storia` | `c6b-prova` |
| Worktree | `.claude/worktrees/c6a` | `.claude/worktrees/c6b` |
| Registro copiato su `main` | `docs/sdd/2026-12-18-tollgate-c6a-storia/` | `docs/sdd/2026-12-18-tollgate-c6b-prova/` |
| Oggetto del merge | `tollgate C6a: recupero della storia, fette e gate (versione 0.5.0)` | prova riuscita: `tollgate C6b: prova vera riuscita e chiusura di C`; prova non riuscita: `tollgate C6b: prova vera non riuscita (rapporto e stato)` |
| Riga della memoria | `- C6a eseguito` | `- C6b eseguito` oppure `- C6b non riuscita` |
| Verifica di fine | `python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a` | `… --parte b` |

Documenti da tenere presenti:
- **Progetto di C** (l'autorità): sezioni 7, 8, 9 e 13, con le scelte del 18/12/2026. Le scelte marcate «utente» non si discutono.
- **Piano principale di C:** sezioni 1 (regole), 2 (riga C6), 3 (righe verso C6), 5, 7 (decisione 12) e 8 (le voci per C6).
- **Spec del nucleo:** oggi alla revisione 42. C6a scrive la 43 (Task 9), C6b la 44 (Task 13). Se un'altra fetta si unisce prima, vale la regola 3 del piano principale.
- **Registri modello:** `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/` (prova reale, chiusura, `cautele.md`) e `docs/sdd/2026-12-10-tollgate-c5-fette/` (`preflight-brief.md`, `final-review-brief.md`). Per la prova su GitHub vero anche `docs/verifiche/2026-11-30-c4b-sonda.md` e `spikes/c4/probe.py`.

## Dove lavorare

- **Ramo e worktree** della tabella, in un worktree isolato creato con `superpowers:using-git-worktrees` da `main`. Mai su `main` fino al merge.
  - La sessione si avvia dalla **radice del repo** (memoria `sessioni-nei-worktree`).
  - Il workspace SDD sta nel worktree: `<worktree>/.superpowers/sdd/<cartella>`, da qui `W`. Il ledger è `W/progress.md`, e sotto `.superpowers/sdd/` c'è **una sola** cartella.
- **Baseline:** prima del primo task, `tests/run` nel worktree, con la riga `Baseline: …` (dopo C3: 5498 test).
- **Spazio in `/tmp`:** `df -h /tmp` prima della prima corsa, prima della prova e prima delle corse finali; sotto 1 GB è la fermata `ambiente`.
- **Avvisi come errori:** `PYTHONWARNINGS=error::ResourceWarning tests/run`.
- **`.git/index.lock`:** la cartella è sincronizzata da MEGA, quindi si ritenta dopo qualche secondo. Mai cancellarlo.
- **I controlli su nome utente, host, login e token** si fanno con `/usr/bin/grep -ra` (con `-F` per le stringhe fisse), senza stampare i valori.
- **File nuovi in git prima della suite** (per esempio `bin/tollgate_core/history.py`, `spikes/c6/prova.py`, `tests/test_history.py`, `tests/test_c6_prova.py`): `tests/test_b1_scripts.py` copia il plugin dai soli file tracciati.
- **Il guardrail dei file segreti:** un comando che nomina la cartella del token o i suoi file viene negato dove tollgate è attivo. Si riformula («il file del token»), senza aggirarlo.

## Modelli (scelta dell'utente del 22/11/2026)

**Mai sonnet né haiku.** Indica sempre il modello a ogni lancio; il parametro `model` di `Agent` accetta `fable` o `opus`.

| Chi | Modello |
|---|---|
| Analista dello scan pre-flight, revisore di ogni task, ri-revisioni, revisione finale e sua ri-revisione | Fable |
| Chi scrive codice, test, script, documenti d'uso, spec e rapporti | opus |
| Lettura dei registri della prova per il rapporto (C6b), con il giudizio su cosa si è visto | Fable |

In C6b le sessioni `claude -p` dei lavori di prova girano con `--model opus` (`spikes/c6/prova.py`). Dentro, gli agenti di tollgate usano i modelli del loro frontmatter.

## La suite

Una corsa di `tests/run` dura **da 1 a 2,5 ore** con la macchina carica (5498 test, due interpreti). Le correzioni di un giro si raccolgono in una corsa sola.

- **Le «tre righe vincolanti» nel brief di ogni implementatore**, come in C3:
  1. `cd "<worktree>" && { PYTHONWARNINGS=error::ResourceWarning tests/run; echo "exit $?"; } > "W/suite-task-<N>.log" 2>&1`, con lo strumento Bash e `run_in_background`;
  2. subito dopo, in primo piano, `timeout 600 bash -c 'until grep -q "^exit " "W/suite-task-<N>.log"; do sleep 60; done'` con `timeout: 600000`, ripetuto finché non compare `exit` (o `Monitor` con la stessa condizione);
  3. con `exit 0` si committa; con un altro esito si leggono le ultime righe e si corregge.
- **Due test rossi da soli sotto carico:** `test_db_restore_interactive_eof_and_ctrl_c` e `test_linked_config_real_path_denied_by_whole_chain`. Se sono gli unici rossi, si rilancia il solo file. Se tornano verdi, la riga del ledger lo dice (`Nota: rosso sotto carico, verde da solo: <test>`); se restano rossi, è un rosso vero.
- **Una corsa interrotta si rilancia da capo.** Un implementatore fermo si riprende con `SendMessage`, mai con un secondo implementatore sullo stesso task.
- **Il controller sa se una suite è finita** guardando il file d'uscita (`grep -q '^exit '`), non i processi.
- **Lavori in parallelo:** una revisione in sola lettura insieme al task dopo, su file diversi, con una `Ruling:`; la revisione lavora su una copia `git archive`. Due implementatori insieme mai. **Mai in parallelo:** il Task 3 con il Task 4 (`history.py`); il Task 4 con il Task 5 (`boards.py`, `cli.py`); il Task 1 con il Task 7 (`tests/fakegh.py`).
- **Le corse finali:**
  - in C6a sono tre, **da 3 a 5 ore in tutto**, da dire all'utente all'inizio e da ricordare quando partono;
  - in C6b ce n'è **una**, se C6b non cambia codice, altrimenti tre (decisione 29). La riga `Codice cambiato in C6b: no` (oppure `sì — <cosa>`) si scrive prima delle corse finali.

## Scan pre-flight (solo C6a)

Prima del primo task un analista **Fable** scrive `W/preflight-scan.md`. Il brief è sul modello di `docs/sdd/2026-12-10-tollgate-c5-fette/preflight-brief.md`; l'analista è in sola lettura, prova solo su una copia `git archive` di `main`, senza rete e con una `HOME` temporanea. Contiene:
- la tabella dei campi **Interfaces** tra i task;
- la tabella dei test previsti contro il codice reale;
- i conflitti con il progetto, con la spec e con il codice, a partire da ogni riga dei «Fatti verificati».

**Punti da guardare apposta:**
- i punti della versione (Task 7): `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json`, `docs/uso/emergenze-e-aggiornamenti.md` e i test che la leggono, da scrivere in `carry.md`;
- i test che fissano `0.4.0`;
- `json_valid` e `json_array_length` (decisione 15) con il SQLite di `python3.11`, di `python3` e della CI;
- se una voce `draft` può esistere in un DB vero, cioè se un produttore o un test la crea (decisione 6);
- i chiamanti di `github.parent` e di `ghops.repo_counts`;
- il file di test che oggi prova il wrapper `hooks/run` (Task 6);
- `test_layers`: `history.py` in `tollgate_core` non importa `tollgate_flow`, e `prblock` e `prref` stanno in `tollgate_analysis`;
- i canarini (`COVERED_PRODUCERS`, `QUEUE_READERS`) contro la decisione 2;
- `spikes/gh-p4/ghguard.py` e i test delle classi `C4ProfileTest` e `WrapperTest`, come modello di `C6ProfileTest`.

Ogni conflitto diventa una `Ruling:` nel ledger e una voce in `carry.md`, prima dei task che ne dipendono. Poi la riga `Scan pre-flight: chiuso su main <sha> — …`.

**In C6b** lo scan si riduce a una riga: `Scan pre-flight: chiuso su main <sha> — controlli di C6b`, scritta dopo i controlli del Task 10 (presenze, stato vuoto, `prova.py controlla` verde) e **prima** della riga `Task 10: complete`, che fissa il punto di `main` da cui lo script cerca il merge.

## Ordine

**C6a:**
1. baseline e scan;
2. i Task 1, 2, 3, 4, uno dopo l'altro (implementatore opus, revisore Fable);
3. Task 5, Task 6, Task 7, Task 8, Task 9;
4. revisione finale e chiusura.

**C6b**, tutto dal controller salvo i rapporti (opus) e la loro lettura (Fable):
1. Task 10, poi la riga dello scan;
2. Task 11, con la fermata `github repo`;
3. Task 12, con le fermate `github lavori` e `domanda dal vivo`, poi la riga `Prova: <passo> — <esito>` per ogni passo, il rapporto (opus) e la fermata `github pulizia`;
4. Task 13, con la fermata `github storia tollgate` e i documenti della chiusura (opus);
5. revisione finale (Fable) del ramo e chiusura.

**Una correzione di codice trovata dalla prova** (C6b) si fa con un test che fallisce, poi la correzione (implementatore opus) e la revisione (Fable). Porta la versione a 0.5.1 con la sua `Ruling:`. Si ripete solo il passo interessato.

## Ruling nel ledger e `carry.md`

- **Le contraddizioni** si risolvono in quest'ordine: progetto, poi spec, poi codice reale per i nomi. Si scrive `Ruling: <cosa> — <perché> — <costo se sbagliata>` e si va avanti; **ogni** `Ruling:` ha il costo.
- **Una ruling si rovescia** solo con una `Ruling:` nuova che la nomina e porta la prova.
- **I minori** vanno nel ledger come `Task N: minor (deferred): …`, e il triage lo fa la revisione finale.
- **Dopo il rapporto del merge** le decisioni sono righe `Nota:`, mai `Ruling:`.
- **Cosa non si tocca:** le skill, i frammenti e le pagine dei profili approvati (`base`, `ai`, `infra`, `backend`, `frontend`, `database`, `security`, `ci`); `templates/tollgate.toml`; `.github/workflows/ci.yml` del repo di tollgate.

## Righe del ledger che il brief corto cerca

Le righe si scrivono in `W/progress.md` con queste parole esatte, all'inizio della riga. Il separatore è ` — ` (lo script accetta anche ` – ` e ` - `).

**Comuni alle due parti**
1. `Scan pre-flight: chiuso su main <sha> — …`, una volta, **prima** della prima riga `Task N: complete`.
2. `Task N: complete (…)` per ogni task della parte.
3. `Fermata aperta: <caso>` e `Fermata chiusa: <caso> — <risposta>`, con i soli casi di «Quando fermarsi e chiedere», scritti uguali nelle due righe.
4. `Revisione finale (Fable): <verdetto>, <n> critical, <n> important, <n> minor`, poi `Revisione finale chiusa: 0 critical, 0 important aperti`.
5. `Suite finale corsa <K>: verde su python3.11 e python3 (<numero> test)`, per K = 1, 2, 3 in C6a; in C6b K = 1, più 2 e 3 se `Codice cambiato in C6b: sì`.
6. `Rapporto del merge: consegnato`.
7. `Presenze prima del merge: <esito di board token status>; <esito di board telegram status>`, **prima** di `Fermata aperta: merge`.
8. `Merge: OK dell'utente` oppure `Merge: no dell'utente`; vale l'ultima.
9. `CI di main: verde su <sha completo>`, oppure `CI di main: rossa su <sha> — <motivo>`.
10. `Chiusura di C6a: consegnata` (C6a) oppure `Chiusura di C6b: consegnata` (C6b), e subito dopo `Fermata aperta: worktree`.
11. `Subagenti: nessuno in corso`, preceduta, se ne hai fermati, da `Nota: fermati <nomi>`.
12. `Fermata chiusa: worktree — <rimuovi worktree e ramo | rimuovi solo il worktree | tieni tutto>`.

**Solo C6b**
13. `Presenze: <esito di board token status>; <esito di board telegram status>` nel Task 10, prima dello scan.
14. `Stato vero: vuoto` nel Task 10 (decisione 25), oppure la fermata `stato non vuoto`.
15. `Prova: <passo> — <esito>` per ogni passo del Task 12: `controlla`, `prepara`, `repo`, `gate`, `piccolo`, `medio`, `giu`, `su`, `grande 1`, `grande 2`, `grande 3`, `madre`, `chiudi-issue`, `domanda dal vivo`, `storia`, `registra`, `rapporto`, `pulisci`.
16. `Esito della prova: riuscita`, `Esito della prova: riuscita (composita)` oppure `Esito della prova: non riuscita: <motivo>`, uguale alla riga `Esito:` del rapporto in `docs/verifiche/`.
17. `Storia di tollgate: <n> lavori in coda, seconda corsa 0 nuove`, oppure `Storia di tollgate: rinviata dall'utente`.
18. `Codice cambiato in C6b: no`, oppure `Codice cambiato in C6b: sì — <cosa>`.

Righe utili che lo script non cerca: `Baseline: …`, `Task N: avviato …`, `Task N: minor (deferred): …`, `Nota: …`, `Ruling: …`.

## Regole di cautela

Vanno copiate **nel brief di ogni subagente, al lancio**. Si parte da `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/cautele.md`, copiato per intero in `W/cautele.md`, con i percorsi della parte al posto di quelli di C3 (worktree, ramo, `W`, le tre righe della suite). Poi si aggiungono le «Aggiunte di C6» qui sotto, che vincono dove le parti sopra dicono cose diverse. Le eccezioni del controller **non vanno mai a un subagente**.

### Aggiunte di C6

- Il worktree, il ramo e il prefisso dei commit sono quelli della parte (`tollgate C6a:` o `tollgate C6b:`).
- **Nessun commit senza la suite** in C6a. In C6b un commit di soli documenti o evidenze chiede `python3 -B -m unittest tests.test_docs` verde, il controllo dei valori vietati con `/usr/bin/grep -raF` e la lettura a mano.
- **Mai toccare lo stato vero di tollgate** (`~/.local/state/tollgate`), nemmeno in lettura: i test usano `tests.helpers.TempState` e una `HOME` temporanea.
- **Mai toccare il file del token delle bacheche, né i file della chiave del bot e della chat**, né la loro cartella `~/.config/tollgate/`, nemmeno per sapere se ci sono. Mai `~/.config/gh/`, mai un `.env`.
- **Mai leggere, stampare, copiare o scrivere il valore di un token o di una chiave.** Una stringa con la forma di un token si costruisce a pezzi.
- **Nessun `gh` vero, nessuna rete, nessun Telegram vero, nessun `claude` vero.** `spikes/c6/prova.py` ai subagenti solo con `controlla` e nei test, mai con `C6_REAL=1`.
- **I programmi vietati** sono quelli di C3: in più nessun `gh` diverso da `tests/fakegh.py` nei test.
- **Gli hook e il gate** si toccano solo come dice il piano (Task 6 e Task 7).
- Il repo è pubblico: nei file `REPO-DI-PROVA` per il repo di prova e `OWNER` per il login. Niente nome utente, host, login, id o token.
- Mai sonnet né haiku. I subagenti non lanciano subagenti.

### Eccezioni per il controller, una per una

**In tutte e due le parti**

1. **Push di `main` e CI.**
   - Push solo dopo il merge con l'OK dell'utente: `URL="https://github.com/$(git config user.name)/tollgate.git"`, poi `P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py gitcheck -- push "$URL" main` uscito con 0, poi `git push "$URL" main`. Mai forzato.
   - La CI di `main` dura **circa 40 minuti**. Si legge dalla guardia, ogni minuto e mezzo, a blocchi sotto i 10 minuti, **mai con `gh run watch`** (in C3 ha fatto scattare il limite di richieste):
     ```bash
     R="$(git config user.name)/tollgate"
     A=(run list --workflow ci --limit 5 --json databaseId,headSha,status,conclusion --repo "$R")
     P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py check -- "${A[@]}" && gh "${A[@]}"
     A=(run view <numero> --json status,conclusion --repo "$R")
     timeout 540 bash -c 'for i in 1 2 3 4 5 6; do P4_PROFILE=p5 python3 -B spikes/gh-p4/ghguard.py check -- "$@" && gh "$@"; sleep 90; done' _ "${A[@]}"
     ```
   - `gh run rerun <numero> --failed` una volta sola, per un guasto dell'infrastruttura.
   - Si ritentano solo le letture dopo un 500 a corpo vuoto (memoria `github-500-transitorio`).
   - Il login serve solo dentro i comandi, mai `gh api user`.
2. **Memoria e trascrizioni:** la lettura dei file di memoria che il brief della sessione elenca. **Solo dopo il merge:** la riga della memoria e lo spostamento delle trascrizioni del worktree con `mv -n`.
3. **Subagenti rimasti:** `TaskStop` dei soli subagenti di questa sessione.
4. **Controlli di sola presenza:** dalla radice, con il codice di `main`, `python3 -B bin/tollgate board token status` e `python3 -B bin/tollgate board telegram status`. Mai `board token check|set|remove`, mai `board telegram set|chat|remove`.

**Solo C6b**

5. **GitHub vero per la prova**, sul solo repo `OWNER/tollgate-prova-c6-<parola>` (nei file `REPO-DI-PROVA`), creato dal controller:
   - solo con `spikes/c6/prova.py` e `C6_REAL=1`, `C6_DIR` e `C6_REPO`;
   - i modi di rete sono quelli del Task 8 del piano: `repo`, `gate`, `issue`, `lavoro`, `merge`, `giu`, `su`, `stato`, `sync`, `align`, `chiudi-issue`, `riapri-issue`, `madre`, `storia`, `storia-tollgate`, `registra`, `rapporto`, `pulisci`;
   - il `gh` della guardia in testa al `PATH` (lo mette `prova.py`): profilo `c6` per le chiamate del controller, profilo `c6-flusso` per tollgate, gli hook, lo svuotatore, `claude -p` e la sessione interattiva dell'utente (decisione 23);
   - i push e i clone verso quel repo con `P4_PROFILE=c6 … gitcheck`;
   - **ogni gruppo di contatti comincia dopo la sua fermata:** `github repo` (modi `repo` e `gate`), `github lavori` (modi `issue`, `lavoro`, `merge`, `giu`, `su`, `stato`, `sync`, `align`, `chiudi-issue`, `riapri-issue`, `madre`, `storia`, `registra`, `rapporto`), `github storia tollgate` (modo `storia-tollgate`), `github pulizia` (modo `pulisci`, solo con zero voci in attesa per il repo di prova);
   - oltre 110 USD equivalenti di quota spesi nella prova (somma dei `result` dei passi), fermata `prova` (decisione 31);
   - un rifiuto della guardia non si aggira: è la fermata `scelta`.
6. **`claude -p` vero**, solo da `prova.py lavoro`, con `--plugin-dir` sulla copia in `C6_DIR/plugin`. Prima: nell'ambiente non ci sono `ANTHROPIC_API_KEY`, `GH_TOKEN`, `GITHUB_TOKEN`, `CLAUDE_CODE_SUBAGENT_MODEL` e `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` (si controlla solo se sono impostate), altrimenti fermata `ambiente`. Alla domanda dell'audit a lenti (uscita 3) si conferma, per la scelta dell'utente del 18/12/2026 (riga `Nota:`). Più di tre tentativi di un passo: fermata `prova`. Un passo ripetuto rende l'esito «composito».
7. **Lo stato vero di tollgate** (scelta dell'utente del 18/12/2026). Con il codice del ramo `c6b-prova`, solo questi comandi:
   - `tollgate snapshot` (senza opzioni);
   - `tollgate events --after-seq <n>`;
   - `tollgate board status`, `board sync`, `board align`, `board history`;
   - `tollgate board slices rebuild` solo se la prova lo richiede, con la fermata `scelta`.

   Mai una lettura diretta dei file dello stato, mai `sqlite3` sul DB vero. L'unica eccezione è la guardia, che legge i file `--input` sotto `<stato>/tmp` (decisione 23) senza registrarli.
8. **La storia di tollgate:** dopo la fermata `github storia tollgate`, solo con `prova.py storia-tollgate` (decisione 32): anteprima di `board history --slug OWNER/tollgate` dalla radice del repo, poi `--apply`, poi `board sync` fino a «0 in attesa», con il `gh` del profilo `c6`. L'anteprima va nel ledger solo dopo l'anonimizzazione.
9. **I passi dell'utente:** il controller gli dà le righe esatte da scrivere (percorsi compresi, che non vanno nei file del repo) e non le esegue al posto suo.

**Non sono eccezioni:** cancellare repo o issue; cambiare la visibilità di un repo; scrivere su un repo diverso da quello di prova (salvo il push di `main`); creare un Project a mano; Telegram vero (lo manda tollgate da sé, se l'utente l'ha attivato); leggere il valore di un token.

## Quando fermarsi e chiedere

L'elenco è chiuso; i nomi tra parentesi sono i casi del ledger.

**C6a e C6b**
- **L'ambiente** (`ambiente`): `/tmp` sotto 1 GB, oppure una variabile di credenziali o di modello prima della prova.
- **Un'operazione fuori dal perimetro** (`perimetro`), oppure la CI di `main` rossa per un difetto vero dopo il merge.
- **Un piano rotto** (`piano rotto`): un task che non si fa come è scritto senza cambiare una decisione, oppure un test esistente rosso che il piano non nomina.
- **Una scelta** (`scelta`) che spetta all'utente; anche un rifiuto della guardia (C6b) o la madre senza `repository_url` (Task 12, passo 6).
- **Il merge** (`merge`): «Posso unire su `main`?», dopo la riga `Presenze prima del merge: …`.
- **Il worktree** (`worktree`): le tre risposte di C3, parola per parola.

**Solo C6b, prima di ogni contatto con GitHub vero e nei casi della prova**
- **Il token** (`token`): `board token status` non dà «presente», oppure la coda apre un blocco `auth`. L'utente rinnova il token con i passi di `bacheche.md`; il controller non lo tocca.
- **Lo stato non vuoto** (`stato non vuoto`): lo stato vero ha già lavori. Le strade: andare avanti comunque, con i lavori vecchi accanto a quelli di prova; oppure fermarsi.
- **Il repo** (`github repo`): «Sto per creare su GitHub un repo privato nuovo e vuoto, `tollgate-prova-c6-…`, e metterci i file di tollgate. È gratis. Posso?»
- **I lavori** (`github lavori`): «Faccio girare i lavori di prova con Claude sul repo di prova (uno piccolo, uno medio, uno grande a tre fette e uno piccolo per la tua domanda), con la caduta finta di GitHub, l'issue chiusa a mano e il recupero della storia. Costa quota dell'abbonamento, da 55 a 85 dollari equivalenti, nessun addebito; se arrivo a 110 mi fermo e ti chiedo. Dura alcune ore. A metà ti chiederò 5 minuti per una prova a mano. Posso?»
- **La domanda dal vivo** (`domanda dal vivo`): i passi dell'utente del Task 12, scritti uno per uno; la fermata si chiude con «fatto».
- **La prova** (`prova`): più di tre tentativi di un passo (un passo ucciso dal tetto di tempo conta come tentativo), oppure oltre 110 USD equivalenti spesi nella prova (decisione 31).
- **La prova non riuscita** (`prova non riuscita`): un passo non dà il risultato atteso per un difetto. Le strade: «correggi» (un test e una correzione, poi si ripete il passo; quota dell'abbonamento) oppure «chiudi senza» (si unisce il solo rapporto con lo stato «non riuscita», e C resta aperta). Consiglio: correggi.
- **Il repo sparito** (`repo sparito`) (decisione 28).
- **La storia di tollgate** (`github storia tollgate`): «Ora porto sulla bacheca del progetto tollgate i lavori già fatti (circa 25 schede, nessuna issue nuova sul repo pubblico). È gratis. Posso?» Con il no: `Storia di tollgate: rinviata dall'utente`.
- **La pulizia** (`github pulizia`): «Cancello la bacheca del repo di prova e la sua scheda sulla bacheca principale. Il repo resta: se vuoi, lo cancelli tu dal sito. Gratis. Posso?»

**Come si ferma:**
1. la riga `Fermata aperta: <caso>`;
2. un messaggio che comincia con `Fermata: <caso>` e **una domanda diretta** con `AskUserQuestion`;
3. con un sì, un no o una scelta, la riga `Fermata chiusa: <caso> — <risposta>`; se l'utente risponde con una domanda, la fermata resta aperta.

**Come chiedere all'utente** (memorie `feedback-spiegazioni-semplici` e `feedback-domande`):
- l'utente non è del mestiere;
- prima 2-4 frasi senza gergo, poi le strade con il costo esplicito (gratis, quota dell'abbonamento, spesa vera), poi il consiglio;
- ogni passo da fare va scritto uno per uno;
- `si` vale come `sì`.

## Chiusura

Con `R` = il registro della parte (tabella in testa).

1. **Revisione finale** del ramo, con **Fable**, in sola lettura, scritta in `W/final-review.md`, con il brief sul modello di C5. Gli si passano:
   - decisioni, Review Focus, Copertura;
   - le righe `minor (deferred)` per il triage;
   - le `Ruling:`;
   - le cautele;
   - in C6b il rapporto della prova.

   Deve cercare in particolare:
   - in C6a: doppioni del recupero; dati inventati; scritture fuori da `submit`; i profili `c6` e `c6-flusso` più larghi della decisione 23; un comando del flusso che `c6-flusso` rifiuta; un modo di `prova.py` che parte senza `C6_REAL=1`; un valore di token letto;
   - in C6b: un passo della prova senza misura; un'affermazione del rapporto senza evidenza; valori vietati nelle evidenze.

   La tabella di triage ha l'esito nell'ultima cella: `da correggere`, `nessuna azione` o `rinviato`.
2. **Correzioni:** prima un test rosso, poi la correzione, poi la ri-revisione Fable, finché non resta niente. Poi la riga `Revisione finale chiusa: …`.
3. **Suite finale** (vedi «La suite»).
4. **La fermata `merge`.** Il rapporto si salva in `W/rapporto-merge.md` e va all'utente con questi titoli esatti:
   - `## Commit e test`;
   - in C6a `## Cosa fa il recupero della storia` e `## Il gate nuovo in ogni repo`, con la versione `0.5.0` e `init --update`;
   - in C6b `## La prova vera`, con l'esito, il costo, cosa ha visto l'utente e la pulizia, e `## Cosa resta di C`;
   - `## Decisioni prese durante il lavoro`, un elemento `- ` per ogni `Ruling:` prima del rapporto;
   - `## Rilievi minori rinviati`, un elemento per ogni riga di triage `rinviato`, oppure «Nessuno.»;
   - `## Cosa cambia nei progetti`;
   - per ultima, la riga «Posso unire su `main`?».

   Poi `Rapporto del merge: consegnato`, i due controlli di presenza, `Presenze prima del merge: …` e `Fermata aperta: merge`. Con l'OK c'è un solo merge, `git merge --no-ff <ramo>`, con l'oggetto della tabella; mai in avanti veloce né `--squash`.
5. **Dopo il merge**, in quest'ordine:
   1. push di `main` (eccezione 1) e `git ls-remote` uguale a `git rev-parse main`;
   2. la CI verde sul commit del merge, a blocchi (eccezione 1), poi `CI di main: verde su <sha>`;
   3. lo stato nel piano principale:
      - nella riga che comincia con `| **C6` della sezione 2, `C6a unita su \`main\` il <data> (\`<sha>\`)` oppure `C6b unita su \`main\` il <data> (\`<sha>\`)`, aggiunta senza togliere il testo di C6a; con la prova non riuscita, `C6b unita (prova non riuscita) su \`main\` il <data> (\`<sha>\`)`;
      - lo stato in testa;
      - i minori rinviati nella sezione 8.

      Commit `tollgate C6a: stato dopo il merge (piano principale)` (o `C6b`), senza push;
   4. memoria: una riga che comincia con `- C6a eseguito`, `- C6b eseguito` o `- C6b non riuscita`;
   5. trascrizioni;
   6. il rapporto all'utente, che comincia con «Chiusura di C6a», oppure «Chiusura di C6b», con i passi per l'utente del Task 13. Poi `Chiusura di C6a: consegnata` (o `C6b`) e `Fermata aperta: worktree`;
   7. **la copia del registro in `R`**, senza `.diff`, log della suite e copie di `C6_DIR`. Il `README.md` del registro ha nella testata la frase «unito su `main` …» con lo SHA e la data, perché il recupero della storia riconosce un registro solo così (decisione 3b). Poi, in quest'ordine:
      - `python3 -B evals/scrub.py anonymize "R" "$(id -un)" "$(hostname)"`;
      - con una sostituzione Python che non stampa niente, il login (da `git config user.name`) diventa `OWNER`, il nome del repo di prova diventa `REPO-DI-PROVA` e le forme di chiave diventano `[chiave di prova]`;
      - il controllo: `/usr/bin/grep -rlaiF -e "$(git config user.name)" -e "$(id -un)" -e "$(hostname)" -e "tollgate-prova-c6-" "R"` dà 0 file, e la ricerca delle forme di token dà 0 file.

      Lo stesso vale per `docs/verifiche/` in C6b, prima del commit del rapporto. Commit `tollgate C6a: registro dell'esecuzione` (o `C6b`);
   8. **un solo push** per i commit dei passi 3 e 7;
   9. di nuovo la CI verde sull'ultimo commit, poi `ListAgents`, `TaskStop` e `Subagenti: nessuno in corso`;
   10. la domanda sul worktree, per ultima (come C3, passo 5.10), con la copia finale del ledger in `R/progress.md`, il commit `tollgate C6a: registro, ultime righe del ledger` (o `C6b`), il push e la CI.
6. **Verifica di fine.** Nell'ultimo messaggio, dalla radice: `python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a` (o `b`), senza `--senza-rete`, con l'uscita incollata.

## Lezioni da C2, C3 e C5

- **Ogni atto dell'utente nella prova è previsto e scritto** (lezione della deroga di C3): in C6b sono le risposte alle fermate, la sessione interattiva del passo 7 (lavoro `domanda`) e lo sguardo alle bacheche. Gli atti di tollgate che la prova richiede (`approve spec`, `approve plan`, la conferma dell'audit a lenti, il merge delle PR di prova) li fa il controller per la scelta dell'utente del 18/12/2026 («modo automatico»), e li scrive nel rapporto.
- Prima del merge si lanciano `board token status` e `board telegram status`, con la riga delle presenze.
- La suite dura da 1 a 2,5 ore; tre corse da 3 a 5 ore. I file nuovi vanno in git prima.
- La CI di `main` dura circa 40 minuti: `gh run view` ogni 90 secondi, mai `gh run watch`.
- Il registro su `main` si anonimizza, con in più il login, il nome del repo di prova e le forme di chiave.
- Lo script cerca il merge **dopo lo scan** (`git log --first-parent <sha dello scan>..main`).
