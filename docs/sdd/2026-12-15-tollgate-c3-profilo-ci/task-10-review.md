# Task 10: revisione (Fable, sola lettura)

Diff rivisto: `2212a7f..a6fc9f9` (un commit, quattro documenti, 146 righe aggiunte e 41 tolte). Letto per intero, riga per riga sulle aggiunte e parola per parola sulle righe lunghe cambiate.

Sigle: S = `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, CAT = `docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md`, PJ = `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`, PP = `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`.

## Controlli fatti fuori dal diff (rischio: «una spec o un catalogo che promettono più del codice»)

| Affermazione dei documenti | Controllata su | Esito |
|---|---|---|
| Frammento di `ci`: 4 `paths` in quell'ordine, `min_level = "L2"`, `skills`, `reviewer_skills`, `commands`, `dod` vuoti, agenti, `final_specialist`, testo della `checklist`, `allow_prefixes`, `keep_paths`, nessun `content` (S 11.4, S 10, CAT 2) | `templates/profiles/ci.toml` | coincide, `checklist` alla lettera |
| 21 regole, 15 `[blocca]` (01, 03-07, 10-13, 15, 18-21); sul report 01, 02, 17, 20, 21; le otto sovrapposizioni di S 6.3 | `skills/rules-ci/SKILL.md` (conteggio con uno script) | coincide |
| Agenti: modelli, `tools`, `skills`, elenco dei programmi vietati, regole sul diff dello specialista (`R-CI-03`-`16`, `18`, `19`), frasi di condizione delle due sezioni | `agents/implementer-ci.md:53`, `agents/reviewer-ci.md`, `agents/final-security.md:36-50` | coincide |
| 23 agenti: 7 generici, 14 di area, 2 specialisti (CAT 2.2) | `ls agents/` | coincide |
| Forma `root_path`, `_PLAIN_SEGMENT`, `ALLOWABLE_PREFIXES`, ordine di `parse_pattern`, messaggio dell'errore (S 11.4) | `bin/tollgate_core/fragments.py:19-52`, `:105-125` | coincide |
| `_excluded`, `_match`, `_tollgate_negations`, `_drift` con «aggiungi in coda a paths», filtro comune di `profile_blocks` (S 11.2) | `bin/tollgate_flow/init.py:214-287`, `:352-380`, `:405-410` | coincide, salvo m1 |
| Coppie nuove di `_GH_WRITE`, `_TEXT_EFFECTS`, `("glab",)` in `_DEFAULT_EFFECTS` (S 8.5, CAT 6) | diff di `bin/tollgate_analysis/bash.py` | coincide |
| `ci_globs`, `readonly_agents`, `READONLY_TYPES`, versione `0.4.0` (S 7.1, 8.2, 11.4) | `bin/tollgate_core/config.py`, `hooks/run`, `bin/tollgate_core/__init__.py`, `.claude-plugin/plugin.json` | coincide |
| `FinalBrief.specialist_profiles`, titolo della sezione, blocco recintato, voci «`<profilo>`: testo» anche per `final-reviewer` (S 10) | `bin/tollgate_analysis/brief.py:27-28`, `:301`, `:331-332`; `bin/tollgate_flow/finalreview.py:205-219` | coincide |
| Tabella K1-K42 (S 6.3) | confronto riga per riga con la tabella del piano di C3 (42 su 42 identiche); a campione K2, K7, K8, K9, K41, K42 contro `tests/test_init.py:2635-2828`; 42 metodi `test_real_precedence_k*` in `CiPrecedenceTest` | coincide |
| P36, S25, S44 cambiate; albero «file spinti dalla CLI»; `test_existing_workflow_violations_listed` | `tests/test_init.py:1758-1766`, `:2292-2301`, `:2397-2402`, `:411-433`, `:1335` | coincide |
| I 13 nomi di test citati in S 10, 11.2, 11.4, 6.3 | `grep` di `def <nome>` in `tests/` | esistono tutti |
| Numeri della prova: esito, 23,64, opus 9,88, Fable 13,70, haiku 0,06, 9,53 in 14 giri (7,50 + 2,03), 40%, 589.964 e 242.141 token, 73.632 contro 112.417, versioni, 3 su 3, percorsi della proposta | `docs/verifiche/2026-12-15-c3-prova-flusso.md:3`, `:16`, `:60`, `:121`, `:174-180`, `:204-216`, `:232` | coincide, salvo m2 |
| Fatti della sezione 16 e date | `docs/profili/verifiche/ci-fonti.md` (55 righe, 54 `ok`, 1 `no`; pagine lette il 15/12/2026, rapporto del 16/12/2026), tabella «Fatti verificati» del piano di C3, ruling dello Step 0 (`progress.md:10`) | coincide, salvo m5 |
| I 17 indirizzi nuovi della sezione 16 | piano di C3, skill, frammento, rapporto delle fonti | tutti già presenti nel repo, nessuno inventato |
| Riferimenti a riga della sezione 8 di PP (`infra.md:45`, `:106`, `frontend.md:146`, `ci.md:105`, `comandi.md:36`, `:43`, `:71-72`, `emergenze-e-aggiornamenti.md:18`) | i file | puntano alla frase giusta |
| Minori rinviati dei task (o1-o6, m2, m8-m10, r4, r6-r8, t1-t9, P1, g1-g5) e rinvii della decisione 17 | `progress.md:28-173`, `decisions.md:84` | completi; m7 e n6 fuori per ruling (`progress.md:182`) |
| Nomi utente, host, percorsi personali, forme di token nelle righe aggiunte | `grep` sul diff | 0 righe |
| `python3 -B -m unittest tests.test_docs tests.test_manifest` | lanciato (sola lettura, documenti) | 93 test, OK |
| Suite | `suite-task-10.log` | 4 corse «Ran 5497 tests», OK, due `exit 0`, nessun «unclosed database» |

## Aderenza

- ✅ **Step 1, spec rev 42.** Tutti i punti del brief ci sono: 6.3 (agenti `-ci`, tabella K, P36, S25, S44), 7.1, 7.3, 8.2, 8.3, 8.5, 8.7, 9.2, 10, 11.2, 11.4, 16, versione, riga 42 della sezione 20.
- ✅ **Ruling D6.** `ci_globs` cambiato nell'esempio della 11.4 e la voce «CI modificata» della 8.2 dice workflow e azioni.
- ✅ **Step 2, catalogo.** Riga `ci` della 2 con i pattern veri e la riga dell'8/10 citata; 2.1 senza `rules-security` per il revisore; 2.2 con 23 agenti; 2.3 con il `dod` vuoto e l'esempio; riga 4 con licenze, date e la regola su `pull_request_target` lasciata a guard; nota 1 della 5.
- ✅ **Step 3, progetto e piano principale.** Stato in testa, riga C3, riga «C2 → C3» con i nomi reali, sezione 8 con rinvii chiusi e aperti, le tre frasi superate nella voce 3, i minori dei task.
- ✅ **Ruling `progress.md:177-178`.** «Eseguita sul ramo, in attesa del merge» ovunque (PP riga 8 e riga C3, PJ riga 3, CAT riga 3, S riga 42); nessun «unita su main»; la sezione 8 dice che i minori della revisione finale arrivano con il commit dopo il merge.
- ✅ **Step 4.** Suite verde, commit con il titolo chiesto e la riga `Co-Authored-By`, solo i quattro file.
- ✅ **Niente in più.** Le aggiunte fuori dall'elenco del brief (CAT 2.2, CAT 6, nota in PJ 11, rischio in PP 6, `readonly_agents` nell'esempio della 11.4) tengono allineati i documenti al codice.
- ⚠️ **Non verificabile dal repo:** «sonda sui sette frammenti veri il 15/12/2026 (42 casi su 42)» (S 6.3) ha come sola fonte la tabella della revisione del piano; i 42 test verdi la coprono.

## Punti di forza

- Nessuna promessa oltre il codice nei punti delicati: la 9.2 e la nota 1 del catalogo dicono cosa fa guard senza allargarlo; la 8.3 e la sezione 8 riportano il limite del messaggio della deroga visto dal vivo, compresa la frase di `docs/profili/ci.md:105` che la prova ha smentito; la 8.5 elenca i comandi di `gh` che ancora passano.
- La tabella K è identica a quella del piano, con i test nominati uno per uno.
- La sezione 16 separa i fatti confermati dai due che non lo sono (il blocco predefinito di `pull_request_target`, actionlint senza rete) e porta «per impostazione predefinita» sul comportamento dei fork.
- I costi sono scritti accanto a ogni scelta (L2 per un cambio piccolo, `rules-ci` nel contesto con il solo `security`, `glab` in lettura che chiede il permesso).

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

- **m1. S:1438 (11.2, «Forma `root_path`»): l'ordine di prova è quello di `parse_pattern`, non quello con cui un file accende il profilo.** La frase «Si prova dopo `folder` e `root_folder`, prima di `name` ed `ext`» sta nella voce che spiega come un file dà la cartella, ma `init._match` prova `root_path` per prima (`bin/tollgate_flow/init.py:234-238`; il docstring alle righe 221-222 dice «prima `root_path`, il più corto»). Con un frammento che avesse `**/auth/**` e `scripts/ci/**`, il file `scripts/ci/auth/x.py` darebbe `scripts/ci/**` per il codice e `scripts/ci/auth/**` per la frase. Oggi nessun frammento mescola le due forme, quindi nessun effetto; la 11.4 (S:1654) dice già bene l'ordine di `parse_pattern`. Correzione: «in `_match` si prova per prima, davanti a `folder` e `root_folder`; l'ordine di `parse_pattern` è in 11.4».
- **m2. S:1402 (10): «`review_cycles.reviewers` i due revisori» non ha una fonte nella prova di C3.** La forma viene dalla frase di C2 (S:1400). Il rapporto dice solo che `review prepare` ha chiesto `tollgate:final-reviewer` e `tollgate:final-security` (`docs/verifiche/2026-12-15-c3-prova-flusso.md:111`); in `registro-2/stats.json` `review_cycles` è il numero 1 e nelle evidenze non c'è un campo `reviewers`. Correzione: «`review prepare` ha chiesto i due revisori».
- **m3. S:1301 (9.2): la terza regola minima ha il nome sbagliato.** Il testo dice che sono regole le minime «permessi minimi», «azioni fissate a uno SHA» e «nessun segreto in chiaro». Il catalogo dice «nessun segreto in `pull_request` da fork» e la lega a R-CI-13 (CAT, riga `rules-ci` della 4, cambiata in questo stesso commit; `tests/test_rules_ci.py:66-70`); «in chiaro» è R-CI-12, che non è una regola minima. Correzione: «nessun segreto in `pull_request` da fork».
- **m4. PP:8: percorso del registro di C3.** «registro in `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/` nel worktree» va sostituito con `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/`. È il dubbio 2 dell'implementatore, già deciso dal controller (`progress.md:182`): lo segno perché entri nel giro di correzione.
- **m5. S:2364 (16, riga «Runner self-hosted»): il fatto è più stretto di quello che regge R-CI-10.** La riga dice «quasi mai con i repo pubblici»; il rapporto delle fonti, per la stessa sezione della stessa pagina, riporta che anche in un repo privato chi apre una PR da un fork può compromettere il runner in modo che dura (`docs/profili/verifiche/ci-fonti.md`, seconda voce di R-CI-10), e la regola non distingue pubblici e privati. Non c'è contraddizione, manca mezza frase. Correzione: aggiungere «anche in un repo privato o interno chi apre una PR da un fork può comprometterlo».
- **m6. S:709 e S:527 (6.3): i due elenchi di casi K non sono completi l'uno rispetto all'altro.** Il riassunto della tabella, per `scripts/ci/**` che perde contro una cartella più profonda o un percorso esatto, cita K12, K15, K25, K28, K30, K31, K34 e salta K13 (`ai` con il percorso esatto). La voce degli agenti, per «`ci` attivo con un file che va agli agenti di un'altra area», cita K12, K13, K15, K25, K28, K30, K31 e salta K34 (`frontend`). Correzione: K13 nel primo elenco, K34 nel secondo.
- **m7. S:756 (6.3, «Righe già scritte che cambiano»): K42 citato per un file sotto `.github/actions/`.** «Un file sotto `.github/actions/` che non è CI va agli agenti di `ci` (K7, K26, K42)»: K42 è `.github/workflows/x.css`. La frase viene così dalla decisione 1 del piano. Correzione: «sotto `.github/workflows/` o `.github/actions/`».
- **m8. S:527 (6.3) e PP:50: «la sezione «Sicurezza fin dal progetto»» attribuita anche a `reviewer-ci`.** `agents/implementer-ci.md:63` ha la sezione; `agents/reviewer-ci.md:48` ha una voce della lista di controllo, come il revisore generico. Rifinitura di parola: «la sezione (l'implementatore) o la voce (il revisore)».

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** ogni voce dei quattro documenti regge al confronto con il codice del ramo, con il rapporto della prova e con il rapporto delle fonti; i numeri e le date coincidono e le ruling del controller sono rispettate. Restano otto minori di parola: m1, m2 e m3 sono frasi della spec che dicono una cosa diversa dal codice o dalle evidenze senza effetto pratico oggi, e conviene chiuderle nel giro di correzione insieme a m4, già deciso.
