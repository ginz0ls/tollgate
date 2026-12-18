# Task 5: revisione (Fable, sola lettura)

Pacchetto: `review-f2590bd..77c12cc.diff` (un commit, `77c12cc`). Letti: regole del revisore, cautele, brief con le decisioni del controller, i due report, le tre passate del verificatore, i `Ruling:` del Task 5, vincoli globali, decisioni 1, 3, 5, 7, 9, 11, 12, 13, 16, 17, 19, review focus, le pagine approvate di `security`, `infra` (punto 5) e `frontend` (punto 13). La suite non è stata rilanciata; l'evidenza è `suite-task-5.log` (5448 test, `OK` sui due interpreti, `exit 0`, nessun «unclosed», nessun avviso).

Controlli fuori dal diff, uno per rischio nominato:

- pagina che promette più di guard: `bin/tollgate_analysis/workflows.py` (intero) e `bin/tollgate_gate/guard.py:40-64`;
- comandi che chiedono il permesso: `bin/tollgate_analysis/bash.py:984-1015`, `:1303-1310`, `:1365-1386`, `:1642`, `:1708-1711`;
- `ci_globs`: `bin/tollgate_core/config.py:62`; D9: `bin/tollgate_gate/evaluate.py:904-917`;
- nomi citati dalla pagina (`level_below_minimum`, `allow_no_tests`, `unverified-tests`, `keep_paths`, lista di controllo): `grep` nel codice e nel frammento;
- casi K e P36: tabella della decisione 5 e `tests/test_init.py` (K14, K34);
- citazioni del rapporto: a campione sulle copie di `W/fonti/ci/` (lette come dati) e sulle spec;
- regex D9 del test: provata su sette frasi con `python3 -B -I -c` (solo `re`, nessun codice del repo).

## Aderenza

- ✅ File del task: creati `docs/profili/ci.md` e `docs/profili/verifiche/ci-fonti.md`; cambiati `skills/rules-ci/SKILL.md`, `templates/profiles/ci.toml` (solo commenti), `tests/test_rules_ci.py`, `docs/uso/comandi.md` (p4). Nessun file approvato toccato, nessun workflow nuovo, `approved` assente.
- ✅ Step 2: i diciassette test dell'elenco ci sono tutti, con il rosso iniziale documentato (17 `FileNotFoundError`).
- ✅ Step 3, pagina: tabella delle regole (cinque colonne, come `security`: scostamento dichiarato e giustificato da `test_page_judged_on_matches_skill`), «Cosa cambia nei tuoi progetti», «Regole che si sovrappongono», «Da decidere tu», «Come rispondere» con il rinvio.
- ✅ «Da decidere tu» ha tutte le voci dello Step 3, ciascuna con costo e proposta: `.github/actions/**` con K7, K26, K42, P36 e il punto 5 di `infra` (1); `.gitlab-ci.yml` annidato, K9 e K41 (2); `pull_request_target` lasciata a guard (4); file di CI fuori e come aggiungerli (5); K12, K13, K15, K25, K28, K30, K31, K34, K35 (6); K14 (7); P36 e il punto 13 di `frontend` (8); deroga senza `scripts/ci/**` e `.gitlab-ci.yml` (9); `reviewer-ci` senza `rules-security` (10); `dod` vuoto (11); le otto regole sovrapposte una per una (15-22); i temi «scelta nostra» con i tre fatti senza copia (24). In più, giusti: 3 (K17, K32, K40), 12, 13, 14, 23.
- ✅ Costi delle scelte già fatte: R-CI-13 (punto 14, con il costo del `Ruling:` della riga 83 di `progress.md`: repository privati con le opzioni accese, GitLab con la sola regola 17); regole sovrapposte (15-22).
- ✅ Decisioni del controller: p1 (R-CI-13), p2 (R-CI-10), p3 (`RUN_REQUEST`), p4 (`comandi.md:205`); R-CI-13 e R-CI-17 «difetto diverso» nella tabella e nei punti 18 e 20 (la domanda non è «tenerla o toglierla»); m6 («tutto il workflow» nella riga 3); i tre fatti senza copia nel punto 24; D9 rispettata (la pagina parla della deroga sulle azioni, mai di un elenco del gate).
- ✅ Conteggi: 21 regole e 15 `[blocca]` nella skill; la pagina dice ventuno e quindici, le sei che non bloccano sono 2, 8, 9, 14, 16, 17, le cinque sul report 1, 2, 17, 20, 21, le sovrapposte otto (undici righe): tutto torna con la skill. Ventiquattro punti, come dice l'introduzione.
- ✅ «Cosa fa già guard» contro `workflows.py`: i sei rifiuti ci sono tutti nel codice, l'ambito (figli diretti `.yml`/`.yaml`, cambiati e non tolti, non i file di tollgate) coincide; la sesta voce nomina anche le altre forme di YAML che guard rifiuta. Nessuna promessa in più.
- ✅ Comandi di `gh` e `glab`: l'elenco della pagina è esattamente quello di `_GH_WRITE` (decisione 19) più `gh workflow run`; `glab` intero è in `_DEFAULT_EFFECTS`. La frase che lo introduce però promette di più: vedi I1.
- ✅ `ci_globs`: i due valori predefiniti e «se l'hai già scritta tu resta il tuo valore» (decisione 8).
- ✅ Correzioni alla skill, un sì o un no:
  - R-CI-04, eccezione del lockfile tolta: **sì**. È una delle due strade ammesse; la regola resta giudicabile sul diff, la `Fonte:` lo dichiara scelta nostra, il punto 12 porta il costo.
  - R-CI-10: **sì**, con il minore m3.
  - R-CI-13 (`Fonte:`): **sì**. Ogni sezione regge il suo fatto, «per impostazione predefinita» c'è, le due parti nostre sono dichiarate.
  - «Dove informarsi»: **sì**.
- ✅ Nessun testo copiato: la pagina non riporta citazioni; nel rapporto ogni citazione sta su una riga; le righe di Trail of Bits citano la scheda del controller, che dichiara di non avere testo della fonte; la dicitura «idea di» c'è ovunque. Campione delle citazioni riscontrato (`ci-cd-and-automation` righe 54, 72, 326, 373, 377; schede di `terzi`, `composite-action`, `reuse-workflows`, `actions-checkout`).
- ✅ Dati privati: nessun percorso della macchina, nome utente, host, login o token nel pacchetto.
- ✅ Indirizzi nuovi dei commenti di `ci.toml`: presi dalle copie, non inventati.
- ⚠️ «Nessuno dei tre [agenti] fa partire un workflow vero, lancia actionlint o parla con un servizio con le tue credenziali» (`docs/profili/ci.md:98`): gli agenti arrivano nel Task 7 e actionlint non è un comando fermato dal codice. La frase diventa vera solo se il Task 7 lo scrive negli agenti: da verificare lì.
- ⚠️ «In questi casi `ci` resta attivo» vale anche per K34, che la tabella della decisione 5 lascia in bianco e `test_real_precedence_k34` non asserisce. Per come lavora `active_profiles` è vero; non l'ho eseguito.
- ⚠️ La data della prima passata nel rapporto (16/12/2026) non si verifica dal diff.

## Punti di forza

- La pagina dice anche ciò che non conviene dire: le cinque regole sul report che nessuno ha davanti quando il file va a un'altra area, il costo di R-CI-13 dai due lati, il limite dei riassunti delle fonti, il commento di R-CI-10 che «vale sulla parola di chi lo scrive».
- Il rapporto tiene la storia delle tre passate senza falsare la tabella (la sola riga `no` è quella del lockfile; l'uscita della voce di GitLab è detta a parte).
- I test legano quasi tutto ciò che dichiarano: conteggi e colonne presi dalla skill, sovrapposizioni nei due versi, pattern nei due versi, sei voci di guard nell'ordine, punti contati e confrontati con il numero scritto, nessun valore privato stampato.
- La scelta su R-CI-04 è quella prudente: una condizione che chi rivede non può vedere nel diff non regge in una regola che blocca.

## Rilievi

### Critical

Nessuno.

### Important

**I1. La pagina promette che tollgate ferma «ogni comando che fa partire o cambia la CI».** `docs/profili/ci.md:143`. Il codice ferma un elenco preciso (`bin/tollgate_analysis/bash.py:1303-1310`, `:1365-1386`): `gh pr comment`, `gh issue comment`, `gh pr reopen`, `gh pr ready` e i comandi di `gh label` non sono effetti, e un commento fa partire un workflow su `issue_comment`, cioè proprio il caso di R-CI-06. Anche il push del flusso fa partire la CI. La frase è quindi falsa nel caso che il profilo teme di più, e sta nella pagina che l'utente approva. È il rischio scritto nel task («una pagina che promette più» del codice). L'elenco che segue è giusto: basta togliere l'universale. Correzione: «tollgate ferma, e ti chiede il permesso, i comandi di `gh` e di `glab` fatti per far partire o cambiare la CI con le tue credenziali», come già dice `docs/uso/comandi.md:72`, e una riga in più: un commento o un push possono comunque far partire un workflow, e lì valgono le regole 6 e 13. Nessun test da cambiare.

### Minor

- **m1.** `docs/profili/ci.md:108`: «dentro un workflow non guarda i permessi dei singoli job». Guard rifiuta `write-all` e `statuses`/`checks` in scrittura a qualunque livello, anche in un job (`workflows.py:13-15`, `:214-222`). La pagina promette meno, non di più, ma un utente si trova un rifiuto che la pagina esclude. Correzione: «non guarda quali altri permessi ha ogni job».
- **m2.** `docs/profili/ci.md:171`: «P36 è un caso già scritto nella pagina di `frontend`». Il codice P36 in `docs/profili/frontend.md` non compare; c'è il caso, al punto 13. Correzione: «P36 è il caso del punto 13 della pagina di `frontend`».
- **m3.** `skills/rules-ci/SKILL.md:62` (R-CI-10): «Un'espressione in `runs-on` si giudica sui valori scritti nel file» non dice cosa vale quando i valori nel file non ci sono (`${{ vars.X }}`, `${{ inputs.x }}`). In una regola che blocca due revisori possono rispondere diversamente. Correzione: «se i valori non stanno nel file, vale come un'altra etichetta».
- **m4.** `tests/test_rules_ci.py:660`: la regex di D9 non prende «elencano» né «elencato» (provato: «I controlli del gate elencano le azioni cambiate» passa), mentre il report dice di sì. Correzione: `\belenc\w*`.
- **m5.** `tests/test_rules_ci.py:505`: il rapporto è legato alla skill in un verso solo. Una riga `ok` di una voce che la skill non ha più resta verde (lo dice anche il dubbio 3 del report); `test_path_patterns_verified` invece controlla i due versi. Correzione: ogni riga `ok` ha una cella «Fonte» che è una voce di oggi di quella regola.
- **m6.** `tests/test_rules_ci.py:355`: il ramo «con la condizione dell'adesione» scatta solo se il testo di R-CI-04 contiene `actions.lock`. La regola oggi dice «il lockfile delle azioni»: un'eccezione rimessa con quelle parole non farebbe scattare il controllo. Correzione: cercare «lockfile» insieme a «vale come fissat».
- **m7.** `tests/test_rules_ci.py:390`: il costo di R-CI-13 chiesto dal `Ruling:` (repository privati, GitLab con la sola regola 17) e la frase «la domanda non è tenerla o toglierla» dei punti 18 e 20 non hanno un ago. Toglierli lascia la classe verde. Correzione: due aghi nel punto di R-CI-13 («repository privato», «regola 17»).
- **m8.** `docs/profili/verifiche/ci-fonti.md:80-81`: «spec del nucleo, righe 1137-1138». Le due frasi citate stanno alle righe 1138-1139.
- **m9.** Parole usate prima di essere spiegate, in una pagina per chi non è del mestiere: «lockfile delle azioni» (`docs/profili/ci.md:65`, `:179`; spiegato solo a `:206`), «frammento» (`:102`), «prompt» (riga della regola 7). Correzione: tre voci nell'elenco delle parole, o una parentesi alla prima comparsa.
- **m10.** `docs/profili/ci.md:100`: «tollgate tratta ogni modifica alla CI come una cosa che devi vedere tu», poi lo stesso paragrafo dice che `.gitlab-ci.yml` e `scripts/ci/` non chiedono la deroga. Correzione: «ogni modifica a un workflow o a un'azione». Nello stesso spirito, «le quattro cartelle» (`:92`, `:247`): una delle quattro è un file.
- **m11.** `docs/profili/ci.md:132`: «Un comando lì dentro non deve usare credenziali vere né parlare con un servizio in linea. actionlint è un analizzatore statico». L'accostamento fa leggere «quindi actionlint è a posto»; la seconda passata ricorda che lancia altri programmi (shellcheck, pyflakes) e che «non usa la rete» non è provato. Correzione: togliere la seconda frase da quel punto, o dire che può lanciare altri controllori installati.
- **m12.** `tests/test_rules_ci.py:459-467`: `section` e `page_section` ripetono la funzione `section` del modulo (`:101`), cambiando solo il file e l'asserzione. Una sola funzione con il percorso come argomento.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** il lavoro è solido e quasi tutto verificato sul codice, ma la frase «ogni comando che fa partire o cambia la CI» promette più di `bash.py` proprio sul caso dei commenti, nella pagina che l'utente approva. È una correzione di una frase; i minori si possono portare nello stesso giro o nel Task 6, che riscrive la pagina.
