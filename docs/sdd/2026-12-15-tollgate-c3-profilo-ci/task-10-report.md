# Task 10: rapporto (opus, c3-task10)

Base: `2212a7f`. File toccati: solo i quattro del brief.

- S = `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`
- CAT = `docs/superpowers/specs/2026-10-08-tollgate-profili-verticali.md`
- PJ = `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`
- PP = `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`

Fonti usate: il piano di C3 (decisioni 1-19, tabella K, «Fatti verificati»), il ledger `progress.md` e `carry.md` (ruling e minori), il codice del ramo (`git diff 67e0c7d..HEAD`: `fragments.py`, `init.py`, `config.py`, `bash.py`, `brief.py`, `finalreview.py`, `hooks/run`, `templates/profiles/ci.toml`, gli agenti, `skills/rules-ci/SKILL.md`), i test (`tests/test_init.py` `CiPrecedenceTest`, P36, S25, S44; `tests/test_finalreview.py`; `tests/test_brief.py`), `docs/profili/ci.md`, `docs/profili/verifiche/ci-fonti.md` e il rapporto della prova `docs/verifiche/2026-12-15-c3-prova-flusso.md`.

## Step 1: revisione 42 della spec (S)

| Punto del brief | Dove | Fonte |
|---|---|---|
| Testa: revisione 42 nella forma della 41 | riga 4, «Revisione: **42**: C3 … Revisione 41: C5 …» | piano C3; prova; ledger (approvazione 16/12) |
| 6.3: agenti `-ci` | 6.3, voce «Derivazione degli agenti per area» (rev 42), voce nuova «Gli agenti di `ci`» prima di «`security` attivo con un file…»; la frase «C3 dovrà fare lo stesso» nella voce di `security` resa al passato | decisioni 10, 11, 12; `agents/implementer-ci.md`, `reviewer-ci.md`, `final-security.md`; `tests/test_manifest.py` |
| 6.3: tabella K1-K42 | 6.3, sezione nuova «Precedenze del profilo `ci`» dopo il paragrafo N4/N9 della tabella S; tabella copiata riga per riga dal piano (42 righe), intestazione nella forma P/Q/S con la colonna «Attivi (dove il test li controlla)»; paragrafo «Righe già scritte che cambiano» | decisione 5; `CiPrecedenceTest` (42 test `test_real_precedence_k*`) |
| 6.3: righe P36, S25, S44 cambiate | le tre righe delle tabelle P e S, con «rev 42» | diff di `tests/test_init.py` (commento «C3, decisione 5») |
| 6.3/11.2: file di tollgate mai proposti, negazioni | 11.2, voce nuova «I file di tollgate non sono mai proposti» | decisione 4; ruling D2; `init._match`, `_tollgate_negations`, `_drift` |
| 7.1: `reviewer-ci` di sola lettura | `READONLY_TYPES` di 7.1 | `hooks/run` |
| 7.3: `reviewer-ci` | paragrafo «Revisori per area», frase «Rev 42 (C3, decisione 11)» | decisione 11; frontmatter di `reviewer-ci.md` |
| 8.2: `ci_globs` | voce «CI modificata» (dalla rev 42 workflow e azioni) | decisione 8; `config.DEFAULTS`; ruling D6 |
| 8.2/11.4: «riga 1461» | esempio di `tollgate.toml` in 11.4: `ci_globs` con `.github/actions/**`; in più `readonly_agents` con `tollgate:reviewer-ci`, come `config.DEFAULTS` | ruling D6; `config.py:78-84` |
| 8.3: deroga `ci` sulle azioni | voce «`test`, `ci`, `threshold`», con il limite del messaggio visto dal vivo | decisione 8; prova, «La deroga `ci` dal vivo» |
| 8.5: comandi della decisione 19 | voce «`gh` in scrittura» e paragrafo nuovo «Rev 42 (C3, decisione 19)» prima di «Non è un effetto esterno», con i limiti o6 e r8 e la versione 0.4.0 | decisioni 19 e 13; `bash.py`; ledger o6, r8 |
| 8.7: `dod` vuoto | paragrafo nuovo «Rev 42 (C3, decisione 9)» prima di «Precisazioni di P3c», con l'esempio di actionlint e `uncounted` | decisione 9; `docs/profili/ci.md` |
| 9.2: `ci` e guard | paragrafo nuovo «`ci` e guard: chi fa cosa» dopo «Come lavora `guard`» | decisioni 7 e 17 |
| 10: `final-security` con `rules-ci`, riga dei profili, voci «`<profilo>`: testo» | paragrafo nuovo «`final-security` per `ci`», che sostituisce la frase «Per C3 … lo decide C3» | decisione 10; ruling D5; `brief.py`, `finalreview.py`; prova (token 73.632 e 112.417); ledger t1, t2 |
| 11.2: `root_path`, `allow_prefixes` | 11.2, voci nuove «Forma `root_path`» e «`[detect] allow_prefixes`» sotto «Percorsi concreti»; «Agente che manca» con la frase della rev 42 | decisioni 2, 3; carry m5; `test_real_ci_proposes_final_specialist` |
| 11.4: frammento `ci`, forme, `allow_prefixes` | 11.4: elenco dei frammenti, quinta forma, chiave `[detect] allow_prefixes`, paragrafo nuovo «Il frammento di `ci`» prima di «`[detect] exclude`» | `fragments.py`; `ci.toml`; `rules-ci`; `ci-fonti.md` (55 righe, 54 ok, 1 no) |
| 16: fatti con la data | blocco nuovo «Verificato in C3, il 15-17/12/2026» in fondo alla sezione 16 (dopo i blocchi di C4b-2), con «Non sono fatti (rev 42)»; «Ancora da verificare dopo … C2 e C3» | piano, «Fatti verificati»; ruling dello Step 0 (R1-R6); `ci-fonti.md`; prova |
| Versione 0.4.0 | testa, riga 42, paragrafo della rev 42 in 8.5. La spec non citava la versione altrove (solo «0.3.0» nella storia della rev 41) | decisione 13; `VERSION` |
| Riga 42 della sezione 20 | dopo la riga 41, nella forma della 37 (decisioni, ruling, sezioni) | piano; ledger |

## Step 2: catalogo (CAT)

| Punto | Dove | Fonte |
|---|---|---|
| Stato in testa | riga 3: «C3 ha costruito `ci` sul ramo `c3-profilo-ci` (… in attesa del merge)» | ruling del controller |
| Elenco degli aggiornamenti | riga 4: «aggiornamenti di C3 alla revisione 42» | — |
| Sezione 2, testo | «cinque forme» (con `root_path`); «`.github/workflows/` e `.github/actions/` non accendono nessun profilo tranne `ci`», più la frase sui file di tollgate e le negazioni; una frase su `ci` senza marcatori dopo quella di `security` | decisioni 2, 3, 4, 6 |
| Sezione 2, riga `ci` | pattern veri con `.github/actions/**`, la riga dell'8/10 citata | `ci.toml` |
| 2.1, riga `ci` | `reviewer-ci` senza `rules-security` (decisione 11), lo specialista con `rules-ci`, il divieto di programmi | decisioni 10, 11 |
| 2.2 | `reviewer-ci` tra i revisori con `WebFetch`; conto degli agenti 23 (7 generici, 14 di area, 2 specialisti) | `ls agents/` del ramo |
| 2.3, riga `ci` | `dod` vuoto con l'esempio di actionlint | decisione 9 |
| 4, riga `rules-ci` | fonti con licenze e date; le regole minime mappate (R-CI-03, 04, 13); `pull_request_target` con checkout resta a guard | decisioni 7, 17; `rules-ci` |
| 4, nota sul prefisso | aggiunto `R-CI-` | — |
| 5, nota 1 | frase «C3:» su guard e `ci`, deroga sulle azioni | decisione 7, 8 |
| 6 | paragrafo «C3 (revisione 42)» prima di quello di C2 | — |

## Step 3: progetto di C (PJ) e piano principale (PP)

| Punto | Dove | Fonte |
|---|---|---|
| Stato in testa del progetto | PJ riga 3: frase «**C3 eseguita** … in attesa del merge» in coda; «C3, C4b, C5 e C6 non ancora cominciate» diventa «… a quella data» | ruling del controller |
| Nota a C3 costruita | PJ sezione 11, sotto il punto `ci`: «Nota del 17/12/2026, a C3 costruita» | decisioni 1, 10, 11 |
| Revisioni in testa al piano | PP riga 4: «42 dopo C3» | — |
| Stato in testa del piano | PP riga 8: data 17/12, frase «**C3 eseguita** … in attesa del merge», prossimo passo, suite del ramo (5497 al Task 9) | ledger |
| Riga C3 della sezione 2 | PP, colonna «Finita quando»: «**Stato:** eseguita sul ramo … in attesa…», consegnati, prova, revisione del piano | ledger; prova |
| Riga «C2 → C3» della sezione 3 | PP: riscritta con i nomi reali («Deciso da C3») | decisioni 10, 11; `test_manifest.py` |
| Rischio «C2 e C3 costano» (sezione 6) | PP: «Il dato di C3» | prova |
| Sezione 8, voce 3 | le tre frasi superate (`infra.md:45`, `infra.md:106` punto 5, `frontend.md:146` punto 13) | decisione 17; piano, «Fatti verificati» |
| Sezione 8, voce 6 | `ci` costruito con C3 | decisione 17 |
| Sezione 8, voce 9 | il dato di C3 | prova (righe 232-233) |
| Sezione 8, rinvii di C2 | «Da C2 (decisione 17)»: chiusa da C3 per `ci`; «`final-security` e la regola dell'area del file»: chiusa per `ci`, aperta per le altre aree; «la riga `Sicurezza:` senza una raccolta»: chiusa da C3 | decisioni 10, 15, 17 |
| Sezione 8, nuove voci | «Da C3 (decisione 17), restano aperti»; «Da C3, limiti visti dal vivo nella prova reale»; «Da C3, minori rinviati dalle revisioni dei task» (o1-o6, m2, m8, m9, m10, r4, r6, r7, r8, t1-t9, P1, g1-g5) | decisione 17; prova; ledger |

## Test

Prima della suite: `python3 -B -m unittest tests.test_docs tests.test_manifest`, 93 test, OK.

Suite (W/suite-task-10.log), due corse in sequenza dal worktree, sul testo poi committato:

- corsa 1, `PYTHONWARNINGS=error::ResourceWarning tests/run`: Python 3.11.16 «Ran 5497 tests in 6189.880s», OK (skipped=20); Python 3.13.5 «Ran 5497 tests in 6734.863s», OK (skipped=18); `exit 0`;
- corsa 2, `tests/run`: Python 3.11.16 «Ran 5497 tests in 8026.549s», OK (skipped=20); Python 3.13.5 «Ran 5497 tests in 7812.389s», OK (skipped=18); `exit 0`.

Nessun rosso, nemmeno i due noti per il carico; nessun «unclosed database» nel log. Il conto (5497) è quello del Task 9: il Task 10 tocca solo documenti.

Commit: `a6fc9f9` «tollgate C3: spec rev 42, catalogo, progetto e piano principale» (i quattro file e basta; fatto dopo la corsa 1 verde, la corsa 2 è finita dopo, sullo stesso testo). Grep di nome utente, host e `/home/<utente>` sui quattro file: 0 righe.

## Dubbi

1. **Lo stato in testa al progetto di C è vecchio** (si ferma a C4b-1 non unita, senza C4b-2 né C5). Non l'ho riscritto: ho aggiunto la frase su C3, ho reso storica la frase contraddittoria «C3, C4b, C5 e C6 non ancora cominciate» («a quella data») e ho rimandato al piano principale per lo stato delle altre fette. Se il controller vuole il paragrafo allineato, è un ritocco del commit dopo il merge.
2. **Registro di C3 nel piano principale**: ho scritto `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/` «nel worktree», perché è lì oggi; C2 e C5 hanno il registro in `docs/sdd/`. Se al merge si sposta, il commit dopo il merge corregge il percorso.
3. **Minori senza voce nella sezione 8**: m7 (Task 1, «nessuna azione») e n6 (Task 2, «nessuna azione qui») non li ho portati; m6 del Task 4 risulta chiuso (la pagina, riga 69, dice che R-CI-03 vale su tutto il workflow); p1-p4, q1-q3, s1-s2 e n1-n5, m1-m6 del Task 1 sono stati chiusi nei task dopo, secondo il ledger.
4. **Sezione 16, la riga della prova**: ho scritto «il titolo di `rules-ci` è nelle trascrizioni degli agenti» dal ledger e dal rapporto (6 trascrizioni), senza ricontare.
5. **La frase «Il merge su `main` lo scrive un commit dopo il merge»** chiude la riga 42 della sezione 20, come da ruling: al merge il commit su `main` può toglierla o sostituirla con la data e lo SHA.
