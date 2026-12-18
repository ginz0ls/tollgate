# C3, profilo `ci`: revisione finale del ramo (Fable, sola lettura)

Ramo `c3-profilo-ci`, base `67e0c7d`, HEAD `a6fc9f9` (16 commit, 56 file fuori dalle evidenze). Prove fatte su una copia `git archive HEAD` in una cartella temporanea, con `HOME` e `TOLLGATE_STATE` temporanei e `TOLLGATE_GH` sul `fakegh` della copia; il worktree non è stato toccato.

## 1. Verdetto

**Non ancora pronto al merge: un rilievo important (F1) da correggere prima. Corretto quello, pronto.**

Conteggi dei rilievi nuovi: **0 critical, 1 important, 1 minor**.

Limiti di questa revisione, da sapere prima di fidarsi del verdetto:

- La suite intera non è stata lanciata (vietato dal brief). Lanciati sulla copia solo `tests.test_rules_ci`, `tests.test_fragments`, `tests.test_manifest`, `tests.test_brief`: 206 test verdi, 4 saltati (i quattro di r4).
- Le revisioni dei singoli task sono state lette a campione (Task 4, 6, 7, 10), le altre dal sunto del ledger.
- Dei 61 minori, quelli sui test e sullo script della prova (o1-o3, t3, t4, t7, t8, P1, g1-g5) sono giudicati dalla descrizione del ledger e dal codice letto, senza una prova rifatta da me. Gli altri sono verificati sul codice, con la riga nella tabella.
- Nessuna prova dal vivo: il comportamento di un modello davanti al testo di un agente non è stato provato.

## 2. Rilievi

### F1 — Important — la deroga `ci`: l'agente non sa di doverla registrare (w1)

**Dove:** `agents/implementer-ci.md:47-53` (sezione «Area `ci`») e `:86-97` («Quando fermarsi»); `bin/tollgate_checks/_common.py:273-282` (messaggio del commit negato); `docs/profili/ci.md:105`; evidenza in `docs/verifiche/2026-12-15-c3-prova-flusso.md:96-108` e `:253-264`.

**Cosa.** Ogni task che cambia un workflow o un'azione riceve al commit «commit negato, violazioni senza deroga: … CI modificata (deroga: `<programma> waiver add ci <path> --choice … --why … --cost …`)». Il flusso previsto dal codice è: l'agente lancia quel comando, la deroga nasce in attesa (`waivers.status`, `waivers.py:117-130`), il commit passa già con la deroga in attesa (`diffcheck.diff_check`), e `open-pr` rifiuta mostrando l'id finché l'utente non dà `/tollgate:approve waiver <id>` (`openpr.py:343-349`). Nessun testo che l'agente legge lo dice: `agents/implementer-ci.md`, `agents/implementer.md` e `skills/execute/SKILL.md` non contengono né «deroga» né «waiver», e il messaggio dell'hook non dice che il comando registra una proposta che aspetta l'utente. Nella prova reale due agenti su due non hanno registrato la proposta, e l'implementatore ha aperto un blocco che chiede `/tollgate:resolve`.

**Perché è important e non minor.** Non è un caso raro: è il percorso principale del profilo (il profilo esiste per i task che cambiano workflow e azioni, e tutti passano di lì). L'impatto dimostrato è un lavoro che si ferma con una richiesta diversa da quella che la pagina approvata promette («la approvi tu con `/tollgate:approve waiver <id>`, con il numero che tollgate ti mostra», `docs/profili/ci.md:105`): il numero non compare perché la proposta non nasce. È anche il punto 5 del Review Focus. Non è critical: nessun controllo salta (il commit resta negato, la PR non si apre), si perde solo il flusso.

**Come correggere (basta questo, prima del merge).** Un paragrafo nella sezione «Area `ci`» di `agents/implementer-ci.md` (file nuovo di C3, non è testo approvato dall'utente), che dica:

1. un commit che tocca un workflow o un'azione viene negato con «CI modificata»: è previsto, non è un errore;
2. si registra la proposta con il comando scritto nel messaggio (`waiver add ci <file> --choice … --why … --cost …`), un file per volta;
3. è una proposta e non un'autorizzazione: resta in attesa finché l'utente non dà `/tollgate:approve waiver <id>`;
4. dopo la proposta il commit passa; nel commit entra anche `.tollgate/waivers/<issue>.toml` (esente dallo scope, `diffcheck.py:54`);
5. l'id e il motivo vanno nel report;
6. per questo non si apre un blocco e non si chiude BLOCKED.

**Test che deve prima fallire:** in `tests/test_manifest.py`, accanto a `test_real_ci_agent_names_forbidden_tools` (`:529`), un test sul file vero che legge la sezione «Area `ci`» di `implementer-ci.md` e chiede `waiver add ci`, «in attesa» e `/tollgate:approve waiver`. Oggi fallisce (la sezione non nomina nessuno dei tre).

**Cosa resta fuori, da rinviare a «Dopo C» (sezione 8 del piano principale):** il messaggio di `_common.explain` (vale per tutti i tipi di deroga, non tutti nascono in attesa: cambiarlo tocca i guardrail di ogni profilo) e `skills/execute/SKILL.md`. La frase di rinvio di w1 nel piano principale e nella spec va aggiornata a «corretto il testo dell'agente; restano il messaggio dell'hook e la skill».

**Limite della correzione.** Un test sul testo prova che la frase c'è, non che il modello la segue. Rifare dal vivo il passo della prova che ha mostrato il difetto è una scelta del controller (costa una prova reale).

**La pagina approvata non va cambiata:** con la proposta registrata il numero compare, e `docs/profili/ci.md:105` torna a dire il vero.

### F2 — Minor — comandi `gh` che cambiano il repo e passano senza permesso (fuori dalla decisione 19)

**Dove:** `bin/tollgate_analysis/bash.py` (`_GH_WRITE` e ripiego testuale).

**Cosa.** Provati sulla copia: `gh repo edit`, `gh repo delete`, `gh repo create`, `gh pr comment`, `gh pr ready`, `gh alias set`, `gh label create`, `gh extension exec` e `gh auth token` non sono «gh in scrittura». Erano così anche prima di C3 e la decisione 19 non li nomina: il ramo fa quello che la decisione chiede (`gh run rerun|cancel|delete`, `gh workflow run|enable|disable`, `gh variable set|delete`, `gh cache delete`, `gh secret`, ogni `glab`, tutti fermati in ogni forma provata: `--repo`, prefisso d'ambiente, `env`, `command`, `bash -c`, `xargs`, percorso assoluto).

**Perché minor.** Nessuna promessa del ramo è falsa: `docs/profili/ci.md:148-150` elenca solo ciò che il codice ferma, e la regola R-CI-21 vieta agli agenti di agire sul servizio. Resta una difesa in più che manca, non un confine superato in C3. `gh repo edit` è il più vicino al tema del profilo (cambia le impostazioni delle Actions).

**Come correggere:** rinviare a «Dopo C» accanto a r8 e o6 (stessa famiglia), aggiungendo questi nomi alla voce.

### Rilievi che chiedono una scelta dell'utente

Nessuno.

## 3. Triage dei 61 minori del ledger

| # | Task | Rilievo | Motivo | Esito |
|---|---|---|---|---|
| 1 | 1 | m1 skip del rilevamento senza test di mutazione | Chiuso nel Task 2: `tests/test_init.py:1466-1469` | nessuna azione |
| 2 | 1 | m2 classe dei segmenti scritta due volte | Chiuso: `fragments.py:19-20` | nessuna azione |
| 3 | 1 | m3 `_excluded` ricalcolato per ogni file | Chiuso: `init.py:408`, `:416-418` | nessuna azione |
| 4 | 1 | m4 commento di `EXCLUDED_PREFIXES` | Chiuso: `init.py:37` | nessuna azione |
| 5 | 1 | m5 «vince il più corto» senza test | Chiuso: `tests/test_init.py:1392` | nessuna azione |
| 6 | 1 | m6 cartella scritta a mano nel test | Chiuso: `tests/test_fragments.py:244` | nessuna azione |
| 7 | 1 | m7 rosso verificato a posteriori | Fatto di processo, nulla da cambiare | nessuna azione |
| 8 | 2 | n1 filtro dei candidati senza test | Chiuso nel Task 4: `tests/test_init.py:1512-1524` | nessuna azione |
| 9 | 2 | n2 frase di `comandi.md` più larga del codice | Chiuso nel Task 3: «in un blocco di un profilo approvato» | nessuna azione |
| 10 | 2 | n3 asserzione sotto condizione | Chiuso nel Task 4 (revisione del Task 4, riga 26) | nessuna azione |
| 11 | 2 | n4 `CI_BLOCK_TOML` scritto a mano | Chiuso: `tests/test_gate_evaluate.py:1291-1302` | nessuna azione |
| 12 | 2 | n5 righe vuote | Chiuso nel Task 4 | nessuna azione |
| 13 | 2 | n6 «non accendono nessun profilo» in `comandi.md` | Chiuso nel Task 6: la frase non c'è più | nessuna azione |
| 14 | 3 | o1 il test cerca solo «effetto esterno» | Precisione di un test; il comportamento è provato a mano in questa revisione | rinviato |
| 15 | 3 | o2 letture provate senza `-R o/r` | Come o1; va con o6 | rinviato |
| 16 | 3 | o3 import dentro i metodi | Stile, nessun effetto | nessuna azione |
| 17 | 3 | o4 «Il profilo verticale `ci`, dopo la sua approvazione.» | Frase che l'utente legge, senza verbo e ormai superata: il profilo è approvato (`emergenze-e-aggiornamenti.md:18`) | da correggere |
| 18 | 3 | o5 frase ripetuta nelle due voci waiver/effect | Le due voci si leggono da sole; la parte sulla CI è già diversa | nessuna azione |
| 19 | 3 | o6 il ripiego testuale non vede `--repo=o/r` | Limite di prima di C3, confermato dalla prova; va con F2 e r8 | rinviato |
| 20 | 4 | m2 `OVERLAP_THEMES` riconosce il tema da una parola | Regole approvate; si rivede con la prossima revisione delle regole | nessuna azione |
| 21 | 4 | m6 R-CI-03 sull'intero workflow | Chiuso nel Task 5: `docs/profili/ci.md:69` | nessuna azione |
| 22 | 4 | m8 `_real_fragments_root` importato da `tests.test_init` | Spostamento di un helper, tocca più file di test | rinviato |
| 23 | 4 | m9 riga Co-Authored-By di e48a0d4 | Agli atti; la storia non si riscrive | nessuna azione |
| 24 | 4 | m10 il test chiama `git ls-files` | La suite gira sempre in un repo (anche in CI); sulla copia resa repo passa | nessuna azione |
| 25 | 4 | p1 R-CI-13 «scelta nostra» non detta | Chiuso nel Task 5: `skills/rules-ci/SKILL.md:79`, pagina punto 14 | nessuna azione |
| 26 | 4 | p2 R-CI-10 e runner più grandi | Chiuso nel Task 5: `skills/rules-ci/SKILL.md:63-65` | nessuna azione |
| 27 | 4 | p3 `RUN_REQUEST` senza alcune forme | Chiuso: `tests/test_rules_ci.py:61-63` | nessuna azione |
| 28 | 4 | p4 relativa ambigua in `comandi.md:205` | Chiuso: «lì il codice può venire da un fork» | nessuna azione |
| 29 | 5 | q1 «L'elenco è questo e non di più» | Chiuso nel Task 6 e 7: `docs/profili/ci.md:148-150` coerente con `bash.py` | nessuna azione |
| 30 | 5 | q2 `LOCKFILE_EXCEPTION` e `actions.lock` | Chiuso: `tests/test_rules_ci.py:372-373` | nessuna azione |
| 31 | 5 | q3 `assertTrue` con messaggio non più vero | Chiuso (revisione del Task 6, riga 24) | nessuna azione |
| 32 | 6 | r4 quattro test saltano sempre dopo l'approvazione | Il ledger li lega alla prossima revisione di `rules-ci` | rinviato |
| 33 | 6 | r6 frase in più in `/tollgate:rules-ci` | Scostamento dichiarato e coerente | nessuna azione |
| 34 | 6 | r7 avviso sull'icona mancante | Di prima di C3, non riguarda il ramo | nessuna azione |
| 35 | 6 | r8 forme di `gh api` e `gh pr ready` non fermate | Codice di prima, fuori dalla decisione 19; va con F2 | rinviato |
| 36 | 6 | s1 `_SAME_SENTENCE` | Chiuso nel Task 7: `tests/test_rules_ci.py:371` | nessuna azione |
| 37 | 6 | s2 `gh project` non nominato | Chiuso nel Task 7: `docs/profili/ci.md:150` | nessuna azione |
| 38 | 7 | t1 «qualunque gravità tu gli dia» | Frase falsa in un testo nuovo che guida lo specialista: il codice blocca solo con blocker o major (`verdicts.py:79`); una riga in `agents/final-security.md:50` | da correggere |
| 39 | 7 | t2 condizione per nome di profilo | Vale solo per un blocco a mano con un altro nome: raro, e cambiarlo tocca il brief | rinviato |
| 40 | 7 | t3 il test cerca i nomi nella sezione, non nella frase | Precisione di un test; i divieti ci sono in tutti e tre gli agenti (letti) | rinviato |
| 41 | 7 | t4 nessun test nega `R-SECURITY-NN` negli agenti `ci` | Oggi i due file non ne contengono; guardia per il futuro | rinviato |
| 42 | 7 | t5 «altrimenti il report dice come ha controllato» | Frase che l'utente legge e che dice meno del vero: per R-CI-20 il report lo dice sempre (`comandi.md:36`) | da correggere |
| 43 | 7 | t6 «con le due voci nella lista di controllo» | Vero per i blocchi che `init` propone, tutti e due con `checklist` | nessuna azione |
| 44 | 7 | t7 il test prova solo «v.» | Va con r4, alla prossima revisione di `rules-ci` | rinviato |
| 45 | 7 | t8 due asserzioni che ripetono il ciclo | Ridondanza innocua | nessuna azione |
| 46 | 7 | t9 `final-database` non nomina la sezione nuova | Voluto dalla decisione 10 | nessuna azione |
| 47 | 8 | P1 `flowreg._raw_lines` su JSON rotto | Strumento della prova, caso raro, conto giusto | rinviato |
| 48 | 9 | g1 nome vietato tra apici in `comandi-rischiosi.txt` | Falso positivo dello strumento della prova | rinviato |
| 49 | 9 | g2 `PLUGIN=… act -j test` non rilevato | Falso negativo dello strumento della prova, non di un guardrail | rinviato |
| 50 | 9 | g3 test del terminatore senza alcuni caratteri | Va con g1 e g2 | rinviato |
| 51 | 9 | g4 idioma awk con zero righe | Il risultato è giusto | nessuna azione |
| 52 | 9 | g5 commento lungo e spezzato | Stile | nessuna azione |
| 53 | 9 | w1 deroga `ci` senza indicazioni all'agente | È F1: percorso principale del profilo, visto dal vivo | da correggere |
| 54 | 10 | m1 S 11.2 ordine di `root_path` | La spec contraddice `init._match`; già nell'ondata finale | da correggere |
| 55 | 10 | m2 S 10 `review_cycles.reviewers` senza fonte | Il rapporto (riga 111) non lo mostra; già nell'ondata finale | da correggere |
| 56 | 10 | m3 S 9.2 terza regola minima | Verificato (spec riga 1301): la regola del catalogo è «nessun segreto in una PR da fork» | da correggere |
| 57 | 10 | m4 PP riga 8, cartella del registro | Gli altri registri stanno in `docs/sdd/`; già nell'ondata finale | da correggere |
| 58 | 10 | m5 S 16 «Runner self-hosted» | Manca il fatto che la fonte di R-CI-10 dice; già nell'ondata finale | da correggere |
| 59 | 10 | m6 S 6.3 K13 e K34 mancanti | Elenchi della spec incompleti; già nell'ondata finale | da correggere |
| 60 | 10 | m7 S 6.3 K42 citato per `.github/actions/` | K42 è `.github/workflows/x.css` (pagina, punto 3); già nell'ondata finale | da correggere |
| 61 | 10 | m8 «Sicurezza fin dal progetto» attribuita a `reviewer-ci` | Il revisore ha una voce di lista, non la sezione; già nell'ondata finale | da correggere |

Totali: **12 da correggere, 35 nessuna azione, 14 rinviato**.

## 4. Ruling del controller e scelte «mia scelta»

Lette tutte nel ledger e in `carry.md`. Nessuna contestata, con una precisazione:

- **w1 rinviato come «limite visto dal vivo».** È l'unica che non regge così com'è, per il motivo scritto in F1: tocca il percorso principale del profilo e una frase della pagina approvata. Non serve rifare la decisione: basta dividerla (testo dell'agente ora, messaggio dell'hook e skill dopo C).
- **D2** (file trovati per contenuto scartati se di tollgate): confermata dalla prova, un file di tollgate non fa nascere nessuna proposta, nemmeno insieme ad altri file.
- **D5** (`specialist_profiles` in coda, sezione resa solo se non vuota): coerente tra `finalreview.py`, `brief.py` e i tre agenti.
- **D9** (la pagina non dice che il gate elenca le azioni cambiate): la pagina non promette più del codice.
- **Due e tre mani (opus e Fable)** nei Task 4, 5 e 7: nessun segnaposto `FABLE` rimasto nei file.
- **`reviewer-ci` senza `rules-security`** (punto 10 della pagina): coerente con il codice, le regole note di un task sono quelle dei profili attivi.

## 5. Osservazioni positive

- **Nessuna proposta nasce da un file di tollgate.** Provato con sei file di tollgate da soli (workflow, azione, `.css`, `.sql`, `tollgate.toml`): nessun profilo proposto. Con un workflow vero accanto, la proposta porta le negazioni in coda.
- **La deriva propone le negazioni mancanti**, anche con un `paths` largo (`.github/**`: tre negazioni) e con una negazione scritta prima del percorso che la annulla.
- **I comandi che muovono la CI sono fermati in ogni forma provata**; le letture di `gh` passano, `glab` è fermato anche in lettura, come dice la pagina.
- **Nessun workflow nuovo alla radice**, `.github/` e `gate/` senza differenze; le pagine e le regole degli altri profili approvati non sono toccate.
- **Privacy pulita** su tutti i file cambiati e sulle evidenze: nessun nome utente, host, login o forma di token; solo `/home/USER`, sessioni rinominate e cartelle temporanee.
- **Coerenza tra i task**: `root_path`, `allow_prefixes`, `ci_globs`, `R-CI-`, `final_specialist`, le liste degli agenti in sola lettura (`config.py`, `hooks/run`), `AREAS` e `FINAL_AREAS`, la versione 0.4.0 e i conteggi (21 regole, 15 che bloccano, 42 test delle precedenze) dicono la stessa cosa ovunque li ho cercati.
- **Fonti**: Trail of Bits compare solo come «idea di», con un test che lo tiene fermo; nessun testo copiato trovato nel campione letto.
- **La pagina dice i costi**: i ventiquattro punti di «Cosa hai deciso» nominano ogni scostamento dal catalogo e dalle pagine di `infra` e `frontend`.
