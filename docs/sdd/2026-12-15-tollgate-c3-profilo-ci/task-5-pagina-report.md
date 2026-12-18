# Task 5, passo 2: il testo (skill corretta, pagina per l'utente, rapporto delle fonti)

Chi scrive: Fable, il 16/12/2026, nel worktree `c3` (ramo `c3-profilo-ci`), senza commit. `F/` sta per `fonti/ci/` nell'area di lavoro.

## File scritti

- `skills/rules-ci/SKILL.md`: quattro correzioni (sotto). Resta a 129 righe, 21 regole, 15 `[blocca]`; `approved` non c'è.
- `docs/profili/ci.md`: nuovo, 255 righe.
- `docs/profili/verifiche/ci-fonti.md`: nuovo, 191 righe (55 righe in «Regole e fonti»: 54 `ok`, 1 `no`).
- `W/task-5-proposte.md`: copia della sezione «Da decidere tu».
- `W/task-5-pagina-report.md`: questo file.

Nessun altro file toccato. `tests/`, `templates/profiles/ci.toml` e `docs/uso/comandi.md` risultano modificati nel worktree, ma da chi ha scritto i test, non da me.

## Correzioni alla skill

### 1. R-CI-04: tolta l'eccezione del lockfile (riga `no` della verifica)

- Testo, frase vecchia: «Un'azione che il lockfile `.github/workflows/actions.lock` del progetto registra vale come fissata; la chiamata a un workflow riusabile (`uses:` sul job) no.»
- Testo, frase nuova: «Lo SHA serve anche in un progetto che usa il lockfile delle azioni.»
- `Fonte:`, voce tolta: quella su `https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles` (sezioni «How does the lockfile work?» e «How do lockfiles compare with SHA pinning?»).
- `Fonte:`, voce aggiunta (la chiedeva il riepilogo della verifica): `https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax`, sezione «`jobs.<job_id>.steps[*].uses`», per le forme di un riferimento, anche quelle locali. Regge su `F/github/workflow-syntax.md`, righe 27 e 28.
- `Fonte:`, coda nuova: chiedere lo SHA anche dove c'è il lockfile è dichiarato scelta nostra.
- Perché questa strada e non la condizione dell'adesione: `F/github/lockfile.md` dice che il fissaggio vale per un workflow che aderisce, ma non dice come si vede l'adesione nel file. Una condizione che chi rivede non può controllare sul diff non regge in una regola che blocca. La scelta va all'utente: punto 12 di «Da decidere tu».

### 2. R-CI-10: le etichette dei runner (rilievo p2 della ri-revisione del Task 4)

- Testo vecchio (la parte cambiata): «`runs-on` nomina solo etichette di runner ospitati da GitHub (come `ubuntu-latest`): non `self-hosted`, non un'altra etichetta, e un `group:` solo se un commento accanto dice che è di runner ospitati da GitHub.»
- Testo nuovo: «`runs-on` nomina solo etichette standard dei runner ospitati da GitHub (come `ubuntu-latest`): mai `self-hosted`; un'altra etichetta (per esempio quella di un runner più grande di GitHub) o un `group:` solo se un commento accanto dice che è di runner ospitati da GitHub. Un'espressione in `runs-on` (per esempio un valore della matrice) si giudica sui valori scritti nel file.»
- `Fonte:`: la voce della sintassi dei workflow nomina ora anche la sezione «`jobs.<job_id>.runs-on`» (`F/github/workflow-syntax.md`, riga 46; 47 e 48 per le altre due sezioni). Voce nuova: `ci-cd-and-automation` di agent-skills 0.6.9 (MIT), sezioni «GitHub Actions Configuration» e «CI Optimization» (`F/agent-skills/ci-cd-and-automation/SKILL.md`, righe 72 e 326). Coda: il commento accanto e il giudizio di un'espressione sono dichiarati scelta nostra.

### 3. R-CI-13: la `Fonte:` dice quale sezione regge che cosa (rilievo p1)

- Testo della regola: invariato.
- `Fonte:`, voce vecchia sulla pagina di `pull_request_target`: nominava due sezioni e chiudeva con «i due fatti valgono per ogni evento con segreti, come `issue_comment`», che nessuna delle due sezioni dice.
- Voce nuova: tre sezioni, ognuna con il suo fatto: «Risks of `pull_request_target`» (lo stesso rischio vale per gli altri eventi con segreti, come `issue_comment`), «Deciding whether to use `pull_request_target`» (installare dipendenze o lanciare una build esegue il codice di chi attacca), «Hardening a `pull_request_target` workflow» (solo i segreti necessari). Regge su `F/github/pull-request-target.md`, righe 13, 14 e 18.
- Coda nuova: contare tra quegli eventi l'avvio a mano, e vietare ogni segreto invece dei soli non necessari, sono dichiarati scelta nostra. Punto 14 di «Da decidere tu».

### 4. «Dove informarsi»: i comandi delle skill di terzi non si eseguono

- Vecchia: «…si consultano e non si copiano.»
- Nuova: «…si consultano e non si copiano, e i comandi che propongono non si eseguono.»
- Viene dalla nota finale della verifica (le schede `F/terzi/*.md` dicono che quelle skill sono scritte come ordini a un agente).

## «Da decidere tu»: 24 punti

1. `.github/actions/**` entra nel profilo (cambia il punto 5 di `infra`, «Hai deciso di tenere così»).
2. `.gitlab-ci.yml` proposto anche annidato (K9, K41).
3. Tutto ciò che sta in `.github/workflows/` va a `ci` (K17, K32, K40, K42).
4. `pull_request_target` con checkout resta a guard (decisione 17).
5. I file di CI che restano fuori (altri servizi, `ci/`, script fuori da `scripts/ci/`).
6. Cartelle e file di altre aree dentro `scripts/ci/` (K12, K13, K15, K25, K28, K30, K31, K34, K35).
7. Un `.sql` sotto `scripts/ci/` resta a `ci` (K14).
8. Un `.css` sotto `.github/actions/` passa da `frontend` a `ci` (P36, punto 13 di `frontend`).
9. La deroga non copre `scripts/ci/**` né `.gitlab-ci.yml`.
10. `reviewer-ci` non carica `rules-security`.
11. `dod` vuoto.
12. R-CI-04: lo SHA anche con il lockfile.
13. R-CI-10: le etichette dei runner e il commento.
14. R-CI-13: l'avvio a mano e nessun segreto.
15-22. Una domanda per ogni regola che si sovrappone: R-CI-05, 07, 12, 13, 16, 17, 18, 21. Per la 13 e la 17 la domanda non è «tenerla o toglierla» ma se lasciarle nella tabella, con «difetto diverso».
23. Quante bloccano (15 su 21).
24. I temi «scelta nostra», con i tre fatti senza copia (`container:` e `services:`, `when: manual`, `set -o pipefail`).

Ogni punto ha costo e proposta. Nessuna proposta cambia la skill o il frammento: se l'utente scrive «approvate», resta tutto com'è.

## Scelte di scrittura da sapere

- La tabella delle regole ha cinque colonne, con «Si giudica su», come la pagina di `security`.
- D9 rispettata: la pagina non dice che il gate elenca le azioni cambiate.
- La pagina ha anche una sezione «Regole tolte dalla verifica», come il modello.
- Il rapporto ha due sezioni oltre le quattro chieste: «Sovrapposizioni» (8 `ok`, 3 `no`, con la spiegazione) e «Guard e programmi vietati» (11 `ok`).
- Nel rapporto i nomi delle copie sono relativi alla cartella delle copie, senza percorsi della macchina.

## Dubbi

1. **R-CI-04.** Ho tolto l'eccezione invece di aggiungere la condizione. Costa a chi usa il lockfile e scrive i tag; è al punto 12. Se il controller preferisce la condizione, serve rileggere la pagina di GitHub (rete: non è compito mio).
2. **R-CI-10, la voce nuova.** `ubuntu-latest` e i runner più grandi di GitHub stanno solo nella copia di `ci-cd-and-automation` (righe 72 e 326), non nelle schede di GitHub. La voce regge l'esempio, non la parola «standard»: quella l'ho lasciata coperta dalla sezione di `runs-on` e dalla scelta nostra. Il rapporto lo dice tra i fatti senza copia.
3. **Seconda passata.** Le righe del rapporto per le voci cambiate (R-CI-04 la seconda, R-CI-10 la prima e la terza, R-CI-13 la prima) le ho scritte io sulle copie: non le ha viste il verificatore. Il rapporto dice che aspettano la seconda passata; quella frase va aggiornata dal controller dopo il passo 3.
4. **I commenti di `ci.toml`.** La verifica aveva trovato due commenti che citavano la pagina sbagliata. Nel worktree il frammento è già corretto (non da me) e cita le pagine giuste: il rapporto lo dice al passato. Se quella modifica al frammento non entrasse, la frase del rapporto va girata.
5. **Pagine di `infra` e di `frontend`.** I punti 1 e 8 contraddicono due frasi approvate («punto 5» e «punto 13»). Non le ho toccate, come da brief; la pagina di `ci` dice che restano scritte così finché non vengono riviste.
6. **Fatti della pagina presi dalle decisioni, non provati da me.** Che `init --update` proponga la negazione mancante in un blocco scritto a mano (decisione 4), e che un `ci_globs` già scritto dall'utente resti il suo (decisione 8). Verificati da me nel codice: i comandi di `gh` e `glab` che chiedono il permesso (`bin/tollgate_analysis/bash.py`), i due `ci_globs` predefiniti (`bin/tollgate_core/config.py`), i sei rifiuti di guard (`bin/tollgate_analysis/workflows.py`), la lista di controllo e le chiavi del frammento.
7. **Istruzioni nelle fonti.** Nessuna eseguita. Le copie di `ci-cd-and-automation`, delle due skill di terzi e della pagina di actionlint contengono comandi e testi rivolti a un agente: letti come dati, e il rapporto lo scrive.
8. Nessun test chiede una cosa sbagliata, per quanto ho visto.

## Esito dei test

Comando, lanciato nel worktree:

```
python3 -B -m unittest tests.test_rules_ci tests.test_docs
```

Ultime righe:

```
----------------------------------------------------------------------
Ran 57 tests in 0.215s

OK
```

Dentro ci sono i 21 test di `RulesCiTest` (verdi anche dopo le correzioni alla skill) e i 17 di `RulesCiPageTest`. La suite intera non l'ho lanciata, come da brief.

Controlli a mano con `/usr/bin/grep -ra`, senza stampare valori: nella pagina, nel rapporto e nelle proposte nessun `/home/`, nessun nome utente o host; «Trail of Bits» nella pagina e nel rapporto è sempre preceduto da «idea di».

## Giro 2 (dopo la seconda passata del verificatore, `W/task-5-fonti-2.md`)

Una rettifica al giro 1: avevo scritto che il testo di R-CI-13 era «invariato». Era invariato nel mio passo, ma rispetto alla prima verifica (commit `e48a0d4`) era già cambiato nel giro di correzione della bozza, ed era uscita la voce di GitLab. Il rapporto ripeteva il mio errore; ora è corretto.

Skill:
- R-CI-13, voce sulla pagina degli eventi. Vecchia: «con `pull_request` da un fork i segreti non arrivano e il token è in sola lettura». Nuova: «con `pull_request` da un fork, per impostazione predefinita, i segreti non arrivano e il token è in sola lettura». Regge su `F/github/eventi.md`, riga 10, con il limite detto da `F/github/impostazioni-actions-repository.md`, riga 29. Il testo della regola resta com'è (decisione del controller). 129 righe.

Rapporto `ci-fonti.md` (i cinque `no` della parte c):
- riga di R-CI-13 sugli eventi: porta la voce corretta, con la nota che è il comportamento predefinito; resta `ok` perché la voce ora lo dice. La riga `no` della seconda passata non è in tabella (il test ammette la sola riga `no` di R-CI-04): la storia sta nel paragrafo «Seconda passata»;
- tolto «il testo non cambia»: l'elenco dice che cosa è cambiato in R-CI-13;
- «Regole tolte dalla verifica»: due voci uscite, con quella di GitLab di R-CI-13 e ciò che la regola ha smesso di guardare;
- tabella di guard: tolto «vale anche per GitLab»;
- la frase sulle righe in attesa è sostituita dal paragrafo «Seconda passata» (14 righe, 13 `ok`, 1 `no`, poi corretta).

Pagina `ci.md` (i tre `no` della parte d, più il facoltativo):
- «actionlint è un analizzatore statico dei file dei workflow», senza nulla sulla rete;
- punto 23: la 9 ha il suo motivo (fermerebbe quasi ogni workflow di test; la pagina la dà come possibilità), la buona pratica resta solo alla 16;
- «Regole tolte dalla verifica»: la 13 ora guarda solo GitHub e solo gli eventi diversi da `pull_request`;
- punto 14: aggiunto il costo (repository privato con le opzioni accese: nessuna regola; GitLab: solo la 17, che non blocca) e la proposta lo nomina;
- «Cosa fa già guard», ultima voce: anche le altre forme di YAML che guard non sa leggere, e la tabulazione «nel rientro».

`W/task-5-proposte.md` rifatto (cambiano i punti 14 e 23). I punti restano 24.

Dubbi del giro 2:
- La voce corretta di R-CI-13 e le frasi nuove della pagina non le ha rilette il verificatore.
- Il motivo della 9 al punto 23 («fermerebbe quasi ogni workflow di test») viene dal riepilogo del verificatore, che lo attribuisce alla skill; nella `Fonte:` di R-CI-09 c'è solo «non bloccare … scelta nostra», quindi nella pagina è un motivo nostro, non di una fonte.

Test, stesso comando (`python3 -B -m unittest tests.test_rules_ci tests.test_docs`), ultime righe:

```
Ran 57 tests in 0.213s

OK
```

## Giro 3 (revisione, `W/task-5-review.md`)

Fatti, senza commit: I1, m1, m2, m3, m8, m9, m10, m11. I minori m4, m5, m6, m7 e m12 sono sui test, non miei.

- **I1** (`docs/profili/ci.md`, «I comandi che muovono la CI chiedono il permesso»). Tolto l'universale: ora «tollgate ferma, e ti chiede il permesso, i comandi di `gh` e di `glab` fatti per far partire o cambiare la CI con le tue credenziali», poi l'elenco di prima. Aggiunto un paragrafo: l'elenco è quello e non di più; un commento su una PR o su un'issue (`gh pr comment`) e il push con cui il lavoro arriva su GitHub possono far partire un workflow senza chiedere il permesso, e lì valgono le regole 6 e 13. Controllato su `bin/tollgate_analysis/bash.py:1303-1310`: `_GH_WRITE` non ha `("pr", "comment")`, `("issue", "comment")`, `reopen`, `ready` né `label`. Del push ho scritto solo che avvia i workflow, non se un `git push` dell'agente è fermato o no: non l'ho provato.
- **m1**: «non guarda quali altri permessi ha ogni job».
- **m2**: «P36 è il caso del punto 13 della pagina di `frontend`».
- **m3**, skill R-CI-10. Vecchia: «…si giudica sui valori scritti nel file.» Nuova: «…si giudica sui valori scritti nel file; se i valori non stanno nel file, vale come un'altra etichetta.» Sta sotto la scelta nostra già dichiarata nella `Fonte:` (il giudizio di un'espressione), che non cambia. Riga 10 della pagina allineata. La skill resta a 129 righe.
- **m8**: nel rapporto le due righe della spec del nucleo sono ora «righe 1138-1139» (controllato sul file della spec).
- **m9**: tre voci nuove nell'elenco delle parole: «Lockfile delle azioni», «Prompt», «Frammento».
- **m10**: «ogni modifica a un workflow o a un'azione»; «le quattro cartelle» è diventato «i percorsi del profilo» e «i quattro percorsi del profilo».
- **m11**: la frase su actionlint dice ora che è un analizzatore statico dei file dei workflow e che può lanciare altri programmi di controllo installati sul computer; niente sulla rete.

«Da decidere tu» è cambiata solo nell'introduzione (m2): `W/task-5-proposte.md` rifatto. Il punto 14 non è stato toccato e ha ancora «repository privato» e «regola 17»; i punti restano 24.

Dubbi: le tre avvertenze della revisione (la frase sugli agenti della riga «Gli agenti», K34, la data della prima passata) non le ho toccate: la prima dipende dal Task 7. La frase di m11 («può lanciare altri programmi») poggia sulla scheda di actionlint come la riporta il verificatore, non su una mia rilettura della pagina.

Test: `python3 -B -m unittest tests.test_rules_ci tests.test_docs`, ultime righe:

```
Ran 57 tests in 0.165s

OK
```

## q1 (ri-revisione, punto N1)

`docs/profili/ci.md:148`. Tolta la frase «L'elenco è questo e non di più. Altri modi di far partire la CI non chiedono il permesso», falsa nel verso opposto. Ora il paragrafo dice: quelli sopra sono i comandi della CI; tollgate ferma anche altri comandi di `gh` che scrivono su GitHub (quelli di `gh secret` e di `gh release`, quelli che creano, cambiano, chiudono o uniscono una PR o un'issue, le chiamate di `gh api` che non sono una lettura); ma non tutto ciò che fa partire la CI chiede il permesso (un commento, il push del lavoro), e lì valgono le regole 6 e 13.

Controllato su `bin/tollgate_analysis/bash.py`: `_GH_WRITE` (righe 1303-1309), `_GH_WRITE_ANY = {"release", "secret", "project"}` (riga 1310), `_gh_write` (righe 1365-1386) per `gh api`. `gh project` è fermato ma la pagina non lo nomina (la frase dice «come»). `gh pr review` l'ho fatto rientrare in «cambiano». «Da decidere tu» non è cambiata; nessun commit.

Test: `python3 -B -m unittest tests.test_rules_ci tests.test_docs` → `Ran 58 tests in 0.201s`, `OK`.

## Task 6, giro 1 (`W/task-6-review.md`)

Solo frasi, senza toccare le regole né «Cosa hai deciso»; nessun commit.

- **I1** (`docs/profili/ci.md`, «Come arriva nei progetti»). Tolte «Dopo la tua approvazione delle regole la stessa PR porta…» e «Finché non approvi, `init` non propone il profilo». Ora: «Ora che le regole sono approvate, la stessa PR porta anche la proposta del blocco `ci`, se il progetto ha file di CI.»
- **I2** (frase q1). Al posto di «quelli che creano, cambiano, chiudono o uniscono una PR o un'issue, e le chiamate di `gh api` che non sono una lettura»: i comandi per nome (`gh pr create`, `edit`, `review`, `close`, `merge`; `gh issue create`, `edit`, `close`) e, per `gh api`, «le chiamate in cui riconosce una scrittura: un metodo diverso da GET, dei campi o un file di dati». Aggiunta una frase che dice il limite: un comando di `gh` fuori dall'elenco, o una `gh api` in una forma che tollgate non riconosce, passa senza chiedere. Controllato su `bin/tollgate_analysis/bash.py:1303-1310` (`_GH_WRITE`, `_GH_WRITE_ANY`) e `:1365-1386` (`-X`/`--method` diverso da GET, `-f`/`-F`/`--field`/`--raw-field`, `--input`).
- **m1**. Le regole 6 e 13 sono ora dette solo per i workflow che partono da un commento; per quelli che partono dal push la pagina rimanda alle altre regole (permessi, azioni richiamate, segreti).
- **m2** (`docs/profili/verifiche/ci-fonti.md:115`): «tra i punti che l'utente ha deciso».

Dubbi:
- «dei campi» è un po' più largo del codice per `gh api graphql`: lì i campi contano solo se contengono una `mutation`. La frase sul limite lo copre senza entrare nel dettaglio.
- Non toccata, perché non chiesta: `docs/profili/ci.md:103`, «Arrivano nello stesso ramo di questa pagina, dopo la tua approvazione, e da quel momento ci sono» (gli agenti). È ancora al futuro finché il Task 7 non li scrive; dopo va girata al presente.
- Le due forme di `gh api` che sfuggono (campo attaccato all'opzione, `mutation` in un file) restano un rinvio sul codice, non mio.

Test: `python3 -B -m unittest tests.test_rules_ci tests.test_docs` → `Ran 64 tests in 0.235s`, `OK (skipped=4)`.
