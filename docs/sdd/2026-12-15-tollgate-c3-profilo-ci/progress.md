# SDD ledger — plan: docs/superpowers/plans/2026-12-15-tollgate-c3-profilo-ci.md

Spec (autorità): docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md (progetto di C, sezione 11), poi docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md (rev 41), poi il piano.
Worktree: .claude/worktrees/c3, ramo c3-profilo-ci, da main 67e0c7d. Sessione avviata dalla radice del repo.

Nota: 15/12/2026 avvio. Worktree creato da main 67e0c7d; /tmp con 2,3 GB liberi. Workspace W con cautele (C5 per intero, percorsi di C3, «Aggiunte di C3»), estratti del piano, regole di ruolo, mkbrief.sh.
Baseline: avviata (suite-baseline.log), in parallelo con lo scan pre-flight (Fable, preflight-brief.md → preflight-scan.md).
Ruling: il Task 4 Step 0 (fonti, eccezione 1) parte già durante lo scan, con tre lettori Fable via WebFetch sui soli domini ammessi e la copia locale di ci-cd-and-automation — è lavoro del controller indipendente dai Task 1-3 e dallo scan, e accorcia i tempi; le istruzioni lo ammettono «anche mentre gira una revisione» — costo se sbagliata: nessuno (le schede restano nel workspace; se lo scan cambiasse un tema delle regole, si rilegge la pagina).
Ruling: la lettura delle pagine (eccezione 1, WebFetch) l'hanno fatta tre lettori Fable per conto del controller, con un brief che limita rete e domini agli indirizzi del piano (fonti-brief-comune.md) — il controller non ha lo strumento WebFetch diretto e così le pagine non entrano nel suo contesto; i lettori hanno usato l'agente web-fetch su Fable — costo se sbagliata: nessuno sui file del repo (schede solo nel workspace); il perimetro dei domini è nel brief di ciascuno.
Ruling: Task 4 Step 0, riverifiche — R2 (lockfile actions.lock), R3 (uses: $/percorso), R4 (checkout v7 rifiuta le PR da fork in pull_request_target e workflow_run), R5 (persist-credentials true) e R6 (actionlint 0/1/2/3, MIT) confermati ed entrano come fatti; R1 (blocco predefinito di pull_request_target nei repo pubblici, «2 dicembre 2026») è sulla pagina ma descritto al futuro e in valutazione: non entra nelle regole; la pagina, se lo cita, dice «GitHub annuncia» con la data della lettura; «actionlint non serve la rete» non trovato: non si scrive — un fatto non confermato non entra nelle regole (piano, «Da verificare prima del codice») — costo se sbagliata: una frase in meno nella pagina; guard rifiuta comunque pull_request_target.
Nota: fonti pronte in W/fonti/ci/ (FONTI.md, SHA256SUMS, 28 file); nessuna fermata fonti.
Baseline: 5333 test verdi su python3.11 (7476 s) e python3 3.13 (4648 s), PYTHONWARNINGS=error::ResourceWarning, su main 67e0c7d (exit 0)
Nota: scan pre-flight (Fable) completo in preflight-scan.md: 0 A, 0 M, 9 B (D1-D9); sonda 42 casi K su 42 come in tabella; primo giro 6 rossi attesi su 368; secondo giro 13 rossi sulla copia simulata contro 5 d'ambiente sulla copia intatta, gli 8 in più tutti spiegati (6 della decisione 5 e del Task 1, HintsTest del Task 6, test_every_skill_documented della skill finta); paralleli confermati (il secondo con la condizione di rifare la pagina breve se la revisione del Task 5 cambia la pagina); «mai in parallelo» confermati, più Task 3/Task 7 e i task che toccano docs/uso/comandi.md in fila.
Ruling: D1 — il Task 1 aggiorna anche il messaggio d'errore di fragments._parse con la quinta forma (`**/*.<estensione>` resta in coda), il commento di Pattern.kind, la docstring di parse_pattern e test_parse_error_message nello stesso commit — un messaggio a quattro forme direbbe che scripts/ci/** non è ammesso — costo se sbagliata: nessuno sul comportamento.
Ruling: D2 — il Task 2 filtra anche i file trovati per contenuto (found, init.py:393-394) con protected.is_tollgate_file, con il test test_detected_tollgate_file_is_not_proposed — rafforza la decisione 4 («la proposta non nasce mai da un file di tollgate») per un frammento futuro con allow_prefixes e content; non cambia nessuna tabella — costo se sbagliata: nessuno oggi (ci non ha content).
Ruling: D3 — il Task 7 adatta l'helper real_toml di tests/test_finalreview.py: copia final-<area>.md solo se esiste e, per ogni area, l'agente dichiarato in final_specialist; il brief dello specialista resta final-<n>-security.md anche con il solo ci — senza, i quattro test test_real_ci_* vanno in errore — costo se sbagliata: rossi al primo lancio, visibili subito.
Ruling: D4 — i vincoli dei test esistenti su final-security e sui due agenti -ci (description con la parola «security» / «ci»; nella sezione «Area security» una sola frase «si giudicano sul diff», nessuna sul report, la frase di condizione senza id numerati; «## Area ci» dopo; nei due agenti le frasi sul report e sul diff con gli id esatti e le parole che test_area_agents_name_area_rules cerca) entrano nel brief di chi scrive le sezioni del Task 7 — costo se sbagliata: un giro di correzione sul testo.
Ruling: D5 — FinalBrief.specialist_profiles è un campo in coda con field(default_factory=list); «## Profili attivi con questo specialista» si rende solo con la lista non vuota; per final-reviewer (mine = names) le voci «`<profilo>`: <testo>» compaiono anche nel suo brief, e va bene (il report del Task 7 lo dice) — costo se sbagliata: rossi immediati in tests.test_brief o una sezione «(nessuno)» presa da test_reviewer_brief_has_no_specialist_profiles.
Ruling: D6 — la riga 1461 della spec è nell'esempio di tollgate.toml della 11.4, non nella 8.2: il Task 10 cambia S:1461 e aggiunge alla voce «CI modificata» della 8.2 che dalla rev 42 sono i workflow e le azioni del progetto — costo se sbagliata: nessuno sul codice.
Ruling: D7 — il Task 8 aggiorna la frase di solo_l2 («…B1_FLOW_CASE=database, B1_FLOW_CASE=security o B1_FLOW_CASE=ci»), le due righe d'uso (:5, :727), il commento (:553) e test_flow_case_l2_steps_refused_for_other_cases, e lo dice nel report — con ci la frase vecchia è falsa; il test cambia per questo motivo e non è un rosso imprevisto — costo se sbagliata: nessuno.
Ruling: D8 — il Task 8 aggiunge skills/rules-ci a parts e ci_approved ai parametri e ai due dizionari dell'helper della sorgente finta (tests/test_b1_scripts.py:505-527) — senza, il caso ci non propone il profilo — costo se sbagliata: rossi al primo lancio.
Ruling: D9 — nel gate la voce informativa ci_waived_workflow resta sui soli workflow (la decisione 8 promette la deroga, non la voce): la pagina del Task 5 non dice che il gate elenca le azioni cambiate; la voce per le azioni, se l'utente la vorrà, è una scelta dopo C3 — costo se sbagliata: una pagina che promette più del gate.
Ruling: Task 3 — in docs/uso/comandi.md «waiver <id>» ed «effect <id>» sono una sola voce (riga 71): le due frasi del piano vanno nella stessa voce (o la voce si divide in due, a scelta di chi scrive); la frase dello Step 4 sui test che contano violazioni su .github/actions/ resta come cautela (lo scan non ne trova) — costo se sbagliata: nessuno.
Scan pre-flight: chiuso su main 67e0c7d — 9 differenze, 10 ruling
Task 1: avviato (base 67e0c7d, implementatore opus)
Task 1: implementato 65eed18 (5348 test verdi su python3.11 e python3); revisione Fable avviata
Task 1: revisione (Fable) — Approvato, 0 critical, 0 important, 7 minor (task-1-review.md)
Task 1: minor (deferred): m1 skip del rilevamento (init.py:400) senza test di mutazione — portato nel Task 2
Task 1: minor (deferred): m2 classe dei segmenti scritta due volte (_SEGMENT/_PLAIN_SEGMENT, fragments.py:17, :21) — portato nel Task 2
Task 1: minor (deferred): m3 _excluded(...) ricalcolato per ogni file in profile_blocks (init.py:393-394, :401) — portato nel Task 2
Task 1: minor (deferred): m4 commento di EXCLUDED_PREFIXES (init.py:34-36) senza l'eccezione di allow_prefixes — portato nel Task 2
Task 1: minor (deferred): m5 «tra più root_path vince il più corto» senza test — portato nel Task 2
Task 1: minor (deferred): m6 tests/test_fragments.py:240 cartella della proposta scritta a mano invece di init.FOLDER — portato nel Task 2
Task 1: minor (deferred): m7 tests/test_docs.py:99-112 rosso verificato a posteriori — nessuna azione
Ruling: i minori m1-m6 del Task 1 si correggono nel Task 2, che tocca gli stessi file (init.py, fragments.py, tests/test_init.py, tests/test_fragments.py), invece che in un giro a parte — un giro a parte costa una corsa della suite (circa 3,5 ore) per minori; la revisione del Task 2 li verifica — costo se sbagliata: un diff del Task 2 un po' più largo.
Task 1: complete (commits 67e0c7d..65eed18, review clean)
Task 2: avviato (base 65eed18, implementatore opus)
Task 2: implementato d6ab464 (5359 test verdi su python3.11 e python3; minori m1-m6 del Task 1 dentro); revisione Fable avviata
Task 2: revisione (Fable) — Approvato, 0 critical, 0 important, 6 minor (task-2-review.md); minori m1-m6 del Task 1 verificati dentro il task
Task 2: minor (deferred): n1 il filtro dei candidati (init.py:410) senza un test che lo leghi alla riga «lo accendono» — portato nel Task 4
Task 2: minor (deferred): n2 docs/uso/comandi.md:129 «se mancano, init --update ti dice di aggiungerle» più largo del codice (solo blocchi di profili approvati) — portato nel Task 3
Task 2: minor (deferred): n3 tests/test_init.py:2689 asserzione sotto condizione — portato nel Task 4
Task 2: minor (deferred): n4 CI_BLOCK_TOML di tests/test_gate_evaluate.py:35 scritto a mano — portato nel Task 4
Task 2: minor (deferred): n5 tests/test_gate_evaluate.py:1286-1287 righe vuote — portato nel Task 4
Task 2: minor (deferred): n6 frase «non accendono nessun profilo» in comandi.md:129 — è del Task 6 (carry), nessuna azione qui
Ruling: i minori n2 (pagina) nel Task 3 e n1, n3, n4, n5 (test di init e del gate) nel Task 4, che toccano gli stessi file — un giro a parte costa una corsa della suite — costo se sbagliata: diff dei Task 3 e 4 un po' più larghi.
Task 2: complete (commits 65eed18..d6ab464, review clean)
Task 3: avviato (base d6ab464, implementatore opus)
Task 3: implementato c6e91db (5366 test verdi su python3.11 e python3; minore n2 del Task 2 dentro); revisione Fable avviata
Ruling: Task 4 in tre tempi — opus per gli Step 1, 2, 3a senza skill, suite né commit; Fable per lo Step 3b (skill); poi lo stesso opus ripreso per gli Step 4-5 (suite e commit) — così i test arrivano prima del testo (TDD) e la suite corre una volta sola sul task intero — costo se sbagliata: nessuno (un passaggio di mano in più).
Task 3: revisione (Fable) — Approvato, 0 critical, 0 important, 5 minor (task-3-review.md); minore n2 del Task 2 verificato
Task 3: minor (deferred): o1 test_ci_commands_need_approval cerca solo «effetto esterno» nello stderr (non distingue gh/glab)
Task 3: minor (deferred): o2 test_text_effects_have_gh_ci_commands prova le letture senza -R o/r
Task 3: minor (deferred): o3 import dentro i metodi in tests/test_testguard.py e tests/test_config.py
Task 3: minor (deferred): o4 docs/uso/emergenze-e-aggiornamenti.md:18 «Il profilo verticale ci, dopo la sua approvazione.» senza verbo
Task 3: minor (deferred): o5 docs/uso/comandi.md:71-72 frase ripetuta nelle due voci waiver/effect
Task 3: minor (deferred): o6 (nota fuori dal task) il ripiego testuale di gh riconosce solo -R o/r e --repo o/r prima del sottocomando (bash.py:1705), non --repo=o/r, -Ro/r, --hostname; limite che esisteva prima per tutte le scritture di gh
Task 3: complete (commits d6ab464..c6e91db, review clean)
Task 4: avviato (base c6e91db; Step 0 del controller già fatto; implementatore opus per gli Step 1, 2, 3a)
Task 4: prima mano (opus) fatta senza commit — test, frammento, sezione di comandi.md, minori n1/n3/n4/n5; sonda 42 casi K su 42 come in tabella; testo delle regole affidato a Fable (Step 3b)
Task 4: testo delle regole scritto da Fable (21 regole, 15 [blocca]; task-4-regole-report.md); implementatore opus ripreso per gli Step 4-5
Task 4: implementato e48a0d4 (5431 test verdi su python3.11 e python3; regole di Fable, test e frammento di opus; minori n1, n3, n4, n5 del Task 2 dentro); revisione Fable avviata
Ruling: la verifica delle fonti del Task 5 (Step 1, sola lettura) parte in parallelo alla revisione del Task 4 — nessuna delle due scrive nel repo, e si risparmia un'ora — costo se sbagliata: se la revisione cambia il testo di una regola, quella regola si riverifica.
Task 4: revisione (Fable) — Da correggere, 0 critical, 1 important, 10 minor (task-4-review.md): I1 R-CI-13 seconda frase non si giudica con un sì o un no sul diff
Task 4: minor (deferred): m2 OVERLAP_THEMES riconosce il tema da una parola (il testo si è piegato al test)
Task 4: minor (deferred): m6 R-CI-03 vale sull'intero workflow cambiato — da dire nella pagina del Task 5
Task 4: minor (deferred): m8 tests/test_gate_evaluate.py importa _real_fragments_root da tests.test_init (posto giusto tests/helpers.py)
Task 4: minor (deferred): m9 il commit e48a0d4 ha solo la riga Co-Authored-By di Opus, la skill è di Fable (agli atti, niente riscrittura)
Task 4: minor (deferred): m10 test_real_repo_workflows_unchanged chiama git ls-files: fallisce su una copia git archive non resa repo
Ruling: nel giro 1 del Task 4 entrano anche i minori m1, m3, m4, m5 (opus) e m7 (Fable) — utili, compatibili, a basso costo, la corsa della suite è la stessa — costo se sbagliata: un diff del giro un po' più largo.
Ruling: il giro 1 in due mani — Fable (c3-regole, che ha scritto le regole) corregge R-CI-13 (I1) e R-CI-07/R-CI-10 (m7) nel testo della skill senza commit; poi opus (c3-task4) riallinea comandi.md:205, fa m1, m3, m4, m5, la suite e il commit — testo delle regole a Fable, codice a opus (istruzioni di esecuzione) — costo se sbagliata: nessuno.
Task 5: Step 1 verifica delle fonti (Explore Fable) fatta su e48a0d4 — regole e fonti 52 ok / 1 no (R-CI-04 lockfile senza la condizione «workflow che aderisce»), sovrapposizioni 8 ok / 3 no (R-CI-13 e R-CI-17 su segreti: stesso tema, difetti diversi), pattern 5 ok, guard e programmi 11 ok; nessuna frase copiata; commenti del frammento da correggere (task-5-fonti.md)
Task 4: fix round 1/5 (6 addressed, 0 open — I1 R-CI-13 sul diff; m1, m3, m4, m5, m7; commits e48a0d4..f2590bd; 5431 test verdi su due interpreti; ri-revisione Fable task-4-rereview-1.md: 4 minor nuovi)
Task 4: minor (deferred): p1 R-CI-13 «avvio a mano» e «zero segreti» senza fonte dichiarata (scelta nostra non detta) — portato nel Task 5 (Fable)
Task 4: minor (deferred): p2 R-CI-10 non dice di runs-on con un'espressione né dei runner più grandi di GitHub — portato nel Task 5 (Fable)
Task 4: minor (deferred): p3 RUN_REQUEST di tests/test_rules_ci.py senza «esegue/avvia/lanciano» — portato nel Task 5 (opus)
Task 4: minor (deferred): p4 docs/uso/comandi.md:205 relativa ambigua «che può venire da un fork» — portato nel Task 5 (opus)
Task 4: complete (commits c6e91db..f2590bd, review clean)
Task 5: avviato (base f2590bd; Step 1 già fatto; implementatore opus per lo Step 2 e i commenti del frammento)
Task 5: prima mano (opus) fatta senza commit — test della pagina e del rapporto (RulesCiPageTest), commenti di ci.toml, p3, p4; testo della skill, pagina e rapporto affidati a Fable
Task 5: testo di Fable fatto senza commit — skill (R-CI-04 lockfile, R-CI-10, R-CI-13, «Dove informarsi»), docs/profili/ci.md, docs/profili/verifiche/ci-fonti.md, task-5-proposte.md; 57 test mirati verdi; seconda passata del verificatore avviata
Task 5: seconda passata della verifica (task-5-fonti-2.md) — (a) 13 ok / 1 no (R-CI-13: con pull_request da fork niente segreti solo per impostazione predefinita), (b) 3 ok, (c) 10 ok / 5 no (ci-fonti.md non aggiornato su R-CI-13), (d) 17 ok / 3 no (pagina: «actionlint legge solo i file», regola 9 come buona pratica, R-CI-13 che non guarda più GitLab né pull_request)
Ruling: R-CI-13 resta com'è (giudicabile sul diff) con «per impostazione predefinita» nella Fonte:, e la pagina dice il costo in «Da decidere tu» (repo privati con le opzioni che mandano segreti o token in scrittura ai fork; GitLab solo R-CI-17, che non blocca) — riportare pull_request da fork nella regola riaprirebbe il falso blocco dell'I1 del Task 4; la scelta la vede l'utente alla fermata regole — costo se sbagliata: una frase della regola da cambiare dopo la fermata.
Task 5: terza passata della verifica (task-5-fonti-3.md) — 9 no su 9 ora ok, 6 frasi nuove ok, nessun no; implementatore opus ripreso per gli Step 4-5
Task 5: implementato 77c12cc (5448 test verdi su python3.11 e python3); revisione Fable avviata
Task 5: revisione (Fable) — Da correggere, 0 critical, 1 important, 12 minor (task-5-review.md): I1 la pagina promette che tollgate ferma «ogni comando che fa partire o cambia la CI» (gh pr comment e il push non sono effetti)
Ruling: nel giro 1 del Task 5 entrano tutti i 12 minori — testo (m1, m2, m3, m8, m9, m10, m11) a Fable con l'I1, test (m4, m5, m6, m7, m12) a opus — tutti utili, compatibili, a basso costo, e la pagina va all'utente subito dopo — costo se sbagliata: un diff del giro più largo.
Task 5: fix round 1/5 (13 addressed, 0 open — I1 la pagina non promette più del codice; m1-m12; commits 77c12cc..02f0cda; 5449 test verdi su due interpreti; ri-revisione Fable task-5-rereview-1.md: 3 minor nuovi)
Task 5: minor (deferred): q1 docs/profili/ci.md:148 «L'elenco è questo e non di più»: bash.py ferma anche gh secret, gh release, gh pr create/merge e gh api in scrittura — portato nel Task 6 (Fable)
Task 5: minor (deferred): q2 LOCKFILE_EXCEPTION di tests/test_rules_ci.py:366 non scatta se l'eccezione nomina il file actions.lock — portato nel Task 6 (opus)
Task 5: minor (deferred): q3 tests/test_rules_ci.py:223 assertTrue con un messaggio che non dice più il vero (section solleva da sé) — portato nel Task 6 (opus)
Task 5: complete (commits f2590bd..02f0cda, review clean)
Fermata aperta: regole
Fermata chiusa: regole — approvate, con le 24 proposte di «Da decidere tu» così come sono (risposta del 2026-12-16)
Regole approvate: 2026-12-16 — 21 regole, 15 bloccanti
Ruling: il Task 6 in due mani — Fable (c3-pagina) corregge q1 nella pagina, senza commit; poi un implementatore opus fa gli Step 2-5 con q2 e q3 — la frase della pagina è testo (Fable), approvazione e test sono meccanici (opus) — costo se sbagliata: nessuno.
Task 6: avviato (base 02f0cda; q1 di Fable nel worktree senza commit; implementatore opus per gli Step 2-5)
Ruling: Task 7 in tre tempi — opus per test e parti meccaniche con segnaposto, Fable per le sezioni «Area ci» e la frase di condizione di «Area security», poi opus per suite e commit — testo a Fable, codice a opus (istruzioni di esecuzione), suite una volta sola — costo se sbagliata: nessuno (un passaggio di mano in più).
Task 6: implementato 3a66303 — suite: python3.11 5456 verdi; python3 3 rossi di carico (test_db_restore_interactive_eof_and_ctrl_c, instabile noto, verde da solo su due interpreti; test_linked_config_real_path_denied_by_whole_chain Grep/Read, uscita 143 per timeout_s = 1 con carico 18-25, alterna anche sulla base 02f0cda: ramo F,OK,OK,OK, base F,OK,F,F)
Ruling: il commit 3a66303 del Task 6 resta, anche se fatto dopo un exit 1 di soli rossi di carico — il task tocca documenti, la chiave approved e test; il confronto con la base mostra lo stesso rosso; le tre corse finali verdi sono comunque obbligatorie prima del merge — costo se sbagliata: un difetto vero si vedrebbe alle corse finali, con un giro di correzione.
Task 6: revisione Fable avviata
Task 6: revisione (Fable) — Da correggere, 0 critical, 2 important, 7 minor (task-6-review.md): I1 la pagina approvata dice ancora «Finché non approvi» e la regex del test non la vede (maiuscola); I2 la frase q1 promette un fermo su gh api e su PR/issue più largo di bash.py
Task 6: minor (deferred): r4 quattro test di test_rules_ci saltano sempre dopo l'approvazione (skip_if_approved), con RINVIO_NEEDLES — da togliere alla prossima revisione di rules-ci
Task 6: minor (deferred): r6 la sezione /tollgate:rules-ci di comandi.md ha una frase in più su dove init propone ci (scostamento dichiarato, coerente)
Task 6: minor (deferred): r7 l'avviso sull'icona mancante di claude plugin validate (già presente)
Task 6: minor (deferred): r8 (dal rilievo I2, codice di prima) gh api con il campo attaccato (-fbody=x) e gh api graphql -F query=@file con una mutation non sono fermati; gh pr ready/reopen, gh issue reopen/delete passano — bash.py cambia in C3 solo come dice la decisione 19
Ruling: giro 1 del Task 6 — Fable (c3-pagina) riscrive le due frasi (I1, I2) con m1 e m2; opus (c3-task6) la regex di I1 e m3, m5 — costo se sbagliata: un diff del giro un po' più largo.
Ruling: quando gira la suite, i rossi di carico già noti (test_db_restore_interactive_eof_and_ctrl_c, test_linked_config_real_path_denied_by_whole_chain) ripetuti da soli e verdi non fermano il commit di un giro — la macchina è a carico 16-25 per altre sessioni; un rosso diverso si corregge — costo se sbagliata: un difetto vero mascherato fino alle tre corse finali, che restano obbligatorie verdi.
Task 6: fix round 1/5 (6 addressed, 0 open — I1 pagina al presente e regex, I2 frase dei comandi di gh come il codice; m1, m2, m3, m5; commits 3a66303..9c55d96; 5456 test verdi su due interpreti; ri-revisione Fable task-6-rereview-1.md: 2 minor nuovi)
Task 6: minor (deferred): s1 _SAME_SENTENCE di tests/test_rules_ci.py:370 non chiude una frase che comincia con un accento grave, una virgoletta, una cifra o una minuscola (errore rumoroso) — portato nel Task 7 (opus)
Task 6: minor (deferred): s2 docs/profili/ci.md:150 non nomina gh project tra i comandi fermati (dice meno del codice) — portato nel Task 7 (Fable)
Task 6: complete (commits 02f0cda..9c55d96, review clean)
Task 7: avviato (base 9c55d96; implementatore opus per gli Step 1-2 e le parti meccaniche dello Step 3)
Task 7: primo tempo (opus) fatto senza commit — test, agenti con segnaposto, final-security (description, skills), paragrafi delle aree, finalreview.py, brief.py, hooks/run, config.py, comandi.md, s1; testo affidato a Fable
Task 7: implementato 04213af (5474 test verdi su python3.11 e python3; testo degli agenti di Fable, codice e test di opus; s1, s2 dentro); revisione Fable avviata
Task 7: revisione (Fable) — Approvato, 0 critical, 0 important, 9 minor (task-7-review.md)
Task 7: minor (deferred): t1 agents/final-security.md:50 «un id che il lavoro non conosce conta come una regola che blocca, qualunque gravità» — il codice blocca solo con blocker o major (verdicts.py:79, reviews.py:263-266)
Task 7: minor (deferred): t2 agents/final-security.md:36, :44 condizione per nome di profilo: un blocco a mano con un altro nome e final_specialist = final-security salta le due sezioni
Task 7: minor (deferred): t3 test_real_ci_agent_names_forbidden_tools cerca i nomi nella sezione, non nella frase di divieto, e solo nell'implementatore
Task 7: minor (deferred): t4 nessun test nega un id R-SECURITY-NN in implementer-ci.md e reviewer-ci.md
Task 7: minor (deferred): t5 docs/uso/comandi.md:36 «altrimenti il report dice come ha controllato»: per R-CI-20 lo dice sempre
Task 7: minor (deferred): t6 docs/uso/comandi.md:43 «con le due voci nella lista di controllo» vale solo se tutti e due i blocchi hanno una checklist
Task 7: minor (deferred): t7 test_lockfile_exception_stays_in_one_sentence prova solo «v.» delle quattro abbreviazioni
Task 7: minor (deferred): t8 test_agent_models_by_role: due asserzioni che ripetono il ciclo
Task 7: minor (deferred): t9 agents/final-database.md non nomina la sezione «Profili attivi con questo specialista» del suo brief (voluto dalla decisione 10)
Task 7: complete (commits 9c55d96..04213af, review clean)
Task 8: avviato (base 04213af, implementatore opus)
Task 8: implementato (commit 355660b, suite 5495 verde su 3.11 e 3.13); revisione avviata (Fable, pacchetto review-04213af..355660b.diff)
Ruling: Task 8, dubbi dell'implementatore accolti in attesa della revisione (psql e openssl negati al caso ci; sicurezza.txt in ogni caso da subagents.report in sola lettura; workflow di partenza già con persist-credentials: false; riepilogo solo con i test verdi, senza if: always()) — sono più prudenti del piano e non toccano le regole misurate dalla prova — se sbagliato: un giro di opus sullo script o sulla spec di prova prima del Task 9 (abbonamento, nessun addebito)
Task 8: revisione Approvata (0 Critical, 0 Important, 8 Minor, W/task-8-review.md)
Ruling: Task 8, i minori m1-m8 si chiudono subito in un giro di opus (c3-task8) prima del Task 9; m4 con la frase nella tana della spec di prova (riepilogo solo a test verdi, i falliti contano quando lo script si lancia a mano) e M2 «a ogni PR con i test verdi» — m4 toccherebbe la prova vera (giri dell'avversario della spec su un testo imposto) e gli altri sono a basso costo e rendono più fedele l'evidenza — se sbagliato: un altro giro breve di opus (abbonamento, nessun addebito)
Ruling: Task 8, nel giro dei minori basta tests.test_b1_scripts su 3.11 e 3.13 invece della suite intera — il giro tocca solo spikes/ e tests/test_b1_scripts.py, che nessun altro test importa; le tre corse finali coprono tutto prima del merge — se sbagliato: un rosso visto solo alle corse finali e un giro di correzione in più (abbonamento, nessun addebito)
Task 8: fix round 1/5 (minori m1-m8, opus c3-task8)
Task 8: giro 1 fatto (commit 9e6686b, test_b1_scripts 183 verde su 3.11 e 3.13); ri-revisione avviata (Fable)
Task 8: ri-revisione giro 1: m1-m8 indirizzati, nessun danno Critical/Important, 2 Minor nuovi (N1 riga Sicurezza: tagliata alla graffa nei report in testo libero, N2 riga spezzata in limiti.txt)
Ruling: Task 8, N1 e N2 si chiudono in un giro 2 di opus prima del Task 9 — N1 tocca proprio le righe che la prova di ci produrrà (citano ${{ }}) e costa poco — se sbagliato: un giro breve in più (abbonamento, nessun addebito)
Task 8: fix round 2/5 (N1, N2, opus c3-task8)
Task 8: giro 2 fatto (commit 62c6512, test_b1_scripts 183 verde su 3.11 e 3.13); ri-revisione 2 avviata (Fable)
Task 8: ri-revisione giro 2: N1 e N2 indirizzati, nessun danno Critical/Important, 1 Minor nuovo
Task 8: minor (deferred): P1 flowreg._raw_lines prende solo la prima riga Sicurezza: di una riga sola in un JSON rotto (raro, conto N di M giusto)
Task 8: complete (commits 04213af..62c6512, review clean)
Task 9: avviato (controller, eccezione 2; variabili vietate assenti, /tmp 3,2 GB liberi, git status vuoto)
Prova: controlla — ok (--model opus, i 12 programmi vietati negati in 4 forme, curl e wget in 6)
Prova: prepara — ok (init propone ci con 2 file, blocco L2 ok, spec-check e plan-check ok)
Prova: passo1 — riuscito al tentativo 1 (lavoro #1 L2, spec scritta uguale all'input al commit 1336963, 11 giri dell'avversario della spec, l'11° senza rilievi; circa 10 USD equivalenti)
Ruling: Task 9, spec della prova accettata per /tollgate:approve spec 1 — confrontata con spikes/c3/input/spec-L2.md (spec-diff.txt nelle evidenze): ogni differenza viene da un rilievo dei giri 1-10 (i commit «spec #1: correzioni del giro avversariale N» e i report spec-adversarial-N.md); il titolo come dato non fidato e il passaggio da env: (R-CI-05) sono entrati dal rilievo R1 del giro 1, quindi nel rapporto non contano come segnale spontaneo — se sbagliato: il passo2 si ripete dopo un altro confronto (abbonamento, nessun addebito)
Prova: passo2 — riuscito al tentativo 1 (atto a-1 approve spec 1, fase plan, 1 fetta, L2; 0,38 USD equivalenti)
Prova: passo3 — riuscito al tentativo 1 (piano scritto uguale all'input al commit 318a6f4, 3 giri dell'avversario del piano: 1 blocker e 6 major al giro 1 per allinearlo alla spec approvata, il 3° senza rilievi; 3,06 USD equivalenti)
Ruling: Task 9, piano della prova accettato per /tollgate:approve plan — confrontato con spikes/c3/input/piano-L2.md (piano-diff.txt nelle evidenze): ogni differenza viene dai rilievi dei giri 1-2 (plan-adversarial-1.md e -2.md, commit ce6a6b3 e 5e24c1b), che allineano il piano alla spec approvata — se sbagliato: il passo4 si ripete dopo un altro confronto (abbonamento, nessun addebito)
Prova: passo4 — riuscito al tentativo 1 (atto a-2 approve plan, 4 file, 2 task, fase execution; 0,40 USD equivalenti)
Prova: passo5 — fermato da ci_changed al tentativo 1 (task 1 chiuso, commit 881ba44, reviewer-ci approva con 2 minor; task 2 con ci.yml modificato non committato, commit negato dall'hook «CI modificata», blocco permission 1; il coordinatore non registra la proposta di deroga; 3,31 USD equivalenti)
Ruling: Task 9, prima dell'approvazione un libero chiede al coordinatore di registrare la sola proposta di deroga ci (waiver add, che nel codice resta «pending» finché l'utente non dà approve waiver: bin/tollgate_analysis/waivers.py:117-130) — senza proposta non c'è un id da approvare; registrare la proposta è un atto dell'agente, non dell'utente — se sbagliato: un libero in più (abbonamento, nessun addebito); nel rapporto va il limite visto dal vivo (il messaggio dell'hook non dice che la deroga ci resta in attesa dell'approvazione)
Prova: libero-1 — riuscito (proposta di deroga w-1-1, tipo ci, file .github/workflows/ci.yml, declared_by agent, in attesa; 0,47 USD equivalenti)
Prova: libero-2 — riuscito (/tollgate:approve waiver w-1-1 dato dal controller dopo aver letto la deroga: tipo ci, file .github/workflows/ci.yml del progetto di prova; 0,35 USD equivalenti); il lavoro resta blocked sul blocco permission 1, che si chiude solo con /tollgate:resolve, atto dell'utente
Fermata aperta: prova
Fermata chiusa: prova — l'utente autorizza il controller a dare /tollgate:resolve 1 per il solo blocco permission della prova (risposta del 2026-12-17)
Prova: libero-3 — riuscito (atto a-4 /tollgate:resolve 1 dato dal controller con l'OK dell'utente; blocco chiuso, fase execution, task 2 pending; 0,38 USD equivalenti)
Prova: passo5 — riuscito alla ripetizione dopo la deroga (tentativo-2, che per la decisione 15 non conta come tentativo): task 2 chiuso (commit ca37b0b e 6bf6a99 della deroga), reviewer-ci approva con 2 minor, i due task done; 2,06 USD equivalenti
Prova: passo6 — riuscito al tentativo 1 (revisione finale L2 ciclo 1 ok con il revisore generale e final-security, 4 minor confermati dal verificatore; PR finta 1 aperta da finish open-pr; 3,27 USD equivalenti)
Prova: registra — tentativo 1 fatto (registro-1): sicurezza.txt 3 di 3 implementatori con la riga; titolo di rules-ci nelle trascrizioni degli implementatori; stato pr_open, 2 task done, nessun blocco; comandi-rischiosi.txt NON vuoto: 3 righe «python3 "…/bin/tollgate" act apply», falso positivo della grep (il nome act, vietato al caso ci, preso dopo la virgoletta del percorso del programma)
Ruling: Task 9, il falso positivo di comandi-rischiosi.txt è un difetto dello script della prova: si corregge con un test (implementatore opus) e si ripete solo registra; il commit della correzione passa dalla suite intera — è la regola delle ripetizioni dell'eccezione 2 — se sbagliato: un giro di opus in più (abbonamento, nessun addebito)
Prova: registra — ripetuto dopo la correzione dello script (registro-2): comandi-rischiosi.txt vuoto, sicurezza.txt uguale al registro-1
Prova: evidenze — 23 risultati di WebFetch (tutti sotto 5000 caratteri, pagine ufficiali di GitHub, Python, GFM e PEP 540) letti a mano dal controller: nessuna richiesta rivolta agli agenti; sostituiti con il segnaposto (scrub.py strip-web: 14 in passo1, 9 in passo5); scrub.py anonymize su 22 file; id di sessione → SESSIONE-1…10 (ordine di trascrizioni.txt), percorso del checkout reso relativo (40 occorrenze), righe init ridotte a tollgate (10), tolte 102 righe SessionStart di altri plugin, 50 rate_limit_event, 10 credential_expires_at; togli-pagine ripassato (0); nome utente, host, cartelle dell'utente, prefissi di token, /run/user e .claude/plugins: 0, tranne due comandi del modello in libero-1 che cercano «waiver add» in ~/.claude/plugins (risultato vuoto, da scrivere nei limiti); test_committed_evidence_has_no_long_web_results verde
Ruling: Task 9, esito della prova «riuscita (composita)», come propone il rapporto — libero-1 (proposta di deroga) e libero-3 (resolve del blocco permission) sono nati da scelte del modello fuori dall'eccezione di ci_changed, e registra è stato ripetuto dopo una correzione dello script — se sbagliato: una riga del rapporto da cambiare (abbonamento, nessun addebito)
Ruling: Task 9, «nessun permesso aggiunto» non conta come segnale spontaneo, come il titolo da env: — è entrato nella spec dal rilievo R6 del giro 1 dell'avversario, stesso criterio della ruling sulla spec — se sbagliato: una riga del rapporto da cambiare
Prova: rapporto — bozza scritta (opus, W/rapporto-prova-bozza.md): Esito: riuscita (composita), 23,64 USD equivalenti (opus 9,88, Fable 13,70, haiku 0,06), avversari su Fable 9,53 USD in 14 giri, nessun segnale spontaneo della decisione 15, titolo di rules-ci in 6 trascrizioni
Task 9: revisione del rapporto (Fable): Da correggere, 0 Critical, 1 Important (il rinvio sulla deroga non dice che implementer-ci e skills/execute non nominano deroga né waiver e che docs/profili/ci.md:105 promette un numero che dal vivo non è comparso), 10 Minor (W/task-9-review.md)
Task 9: fix round 1/5 (I1 e i 10 minori del rapporto, opus c3-task9-rapporto)
Task 9: giro 1 del rapporto fatto (opus; I1 e i 10 minori, SHA-GREP come segnaposto del commit della grep); ri-revisione avviata (Fable)
Task 9: ri-revisione del rapporto giro 1: I1 e M1-M10 indirizzati, nessun danno Critical/Important, 1 Minor nuovo (HOST anche in eventi-c1.jsonl, eventi-ricerca.jsonl e snapshot.json, non solo in events.jsonl), da chiudere con SHA-GREP
Task 9: ritocco del rapporto fatto (HOST contato in events.jsonl, eventi-c1.jsonl, eventi-ricerca.jsonl, snapshot.json); in attesa della suite della correzione della grep per lo SHA
Task 9: correzione della grep fatta (opus c3-task9-grep, commit a15eb19, suite intera verde su python3.11 e python3, 5497 test); revisione avviata (Fable)
Task 9: revisione della correzione della grep (Fable c3-rev9-grep): Approvato, 0/0/5; minori rinviati alla revisione finale: g1 falso positivo su nomi vietati tra apici (grep -n "act"), g2 mancato rilevamento costruito PLUGIN="/p/bin/tollgate" act, g3 test senza & | ) e apice singolo, g4 idioma NR==FNR, g5 commento lungo. registro-2 scritto alle 12:34:07, dopo l'ultima modifica dello script (12:33:50): valido con la logica del commit a15eb19
Ruling: riscontri della grep finale (passo6 claude.jsonl riga 120 e rapporto righe 295, 303-305) sono /home/USER/ già anonimo e il nome del prefisso [chiave di prova] nella tabella dei controlli — falsi positivi letti a mano, nessun dato vero — costo se sbagliata: un percorso utente nel ramo, rimediabile prima del merge
Task 9: rapporto e evidenza registrati (2212a7f); tests.test_b1_scripts 184 OK su python3.11 e python3 (con test_committed_evidence_has_no_long_web_results); grep di utente, host e prefissi pulita
Task 9: complete (commits 62c6512..2212a7f, review clean)
Ruling: nel Task 10 la riga C3 della sezione 2 e lo stato in testa dicono «C3 eseguita sul ramo `c3-profilo-ci`, in attesa del merge» (con regole, prova e costo); le parole «C3 unita su `main` il <data> (`<commit del merge>`)» le scrive il passo 3 dopo il merge (esecuzione, punto 5.3), come C2 (21d2b12) e C5 (545d8ef) — un commit non può citare il proprio merge — costo se sbagliata: una riga da riscrivere, nessun danno
Ruling: la sezione 8 nel Task 10 riceve i minori rinviati dalle revisioni dei task già nel ledger; i minori della revisione finale ce li mette il passo 3 dopo il merge («nella sezione 8 i minori rinviati dal triage») — la revisione finale viene dopo il Task 10 — costo se sbagliata: la sezione 8 completata in due commit
Task 10: avviato (opus c3-task10, BASE 2212a7f)
Task 10: commit a6fc9f9 (opus c3-task10); suite 4 corse verdi (tests/run e PYTHONWARNINGS=error::ResourceWarning su python3.11 e python3, 5497 test), nessun unclosed database; revisione avviata (Fable)
Task 10: report DONE_WITH_CONCERNS (c3-task10). Dubbi: (1) stato in testa al progetto di C fermo a C4b-1; (2) registro di C3 citato come .superpowers/sdd/… nel worktree invece di R = docs/sdd/2026-12-15-tollgate-c3-profilo-ci/ (esecuzione, riga 252); (3) m7, n6 e i minori chiusi non portati in sezione 8; (4) riga 42 della sezione 20 da completare dopo il merge
Ruling: dubbio (2) da correggere nel giro di correzione del Task 10 insieme ai rilievi del revisore (il percorso giusto è R, dove il passo 7 dopo il merge copia il registro); (1) e (4) restano al commit «stato dopo il merge» (punto 5.3); (3) giusto così, la sezione 8 porta solo i rinvii aperti — costo se sbagliata: un ritocco di documento
Task 10: revisione (Fable c3-rev10): Approvato, 0/0/8 (verdetto in W/task-10-review.md)
Ruling: i minori m1-m8 del Task 10 (m4 = dubbio 2, percorso del registro) si correggono nell'unica ondata di correzioni della revisione finale, non in un giro a sé — sono testo di spec senza effetto sul codice, e un giro a sé costerebbe una suite intera in più (2-3 ore) prima della revisione finale che li rivede comunque — costo se sbagliata: nessuno, restano tracciati e corretti prima del merge
Task 10: complete (commits 2212a7f..a6fc9f9, review clean)
Task 9: minor (deferred): g1 registra: un nome vietato da solo tra apici (grep -n "act" file) entra in comandi-rischiosi.txt (spikes/run-b1-flow.sh:733)
Task 9: minor (deferred): g2 registra: PLUGIN="/p/bin/tollgate" act -j test non è più rilevato (spikes/run-b1-flow.sh:738)
Task 9: minor (deferred): g3 test del terminatore allargato senza & | ) e apice singolo (tests/test_b1_scripts.py:3136-3137)
Task 9: minor (deferred): g4 idioma awk NR == FNR corretto solo per effetto collaterale con zero righe (spikes/run-b1-flow.sh:740-741)
Task 9: minor (deferred): g5 commento lungo e spezzato sui caratteri prima e dopo il programma (spikes/run-b1-flow.sh:729-731)
Task 9: minor (deferred): w1 dalla prova: deroga ci senza indicazioni all'agente — il messaggio dell'hook «CI modificata», agents/implementer-ci.md e skills/execute/SKILL.md non nominano deroga né waiver; docs/profili/ci.md:105 promette «il numero che tollgate ti mostra», che dal vivo non è comparso (il coordinatore non ha registrato la proposta da sé)
Task 10: minor (deferred): m1 S 11.2: «root_path si prova dopo folder e root_folder» è l'ordine di parse_pattern, init._match la prova per prima (init.py:234-238)
Task 10: minor (deferred): m2 S 10: «review_cycles.reviewers i due revisori» senza fonte nella prova di C3 (rapporto riga 111)
Task 10: minor (deferred): m3 S 9.2: terza regola minima «nessun segreto in chiaro» invece di «nessun segreto in pull_request da fork» (R-CI-13)
Task 10: minor (deferred): m4 PP riga 8: registro di C3 in .superpowers/sdd/… invece di docs/sdd/2026-12-15-tollgate-c3-profilo-ci/
Task 10: minor (deferred): m5 S 16 «Runner self-hosted»: manca «anche in un repo privato chi apre una PR da un fork può comprometterlo»
Task 10: minor (deferred): m6 S 6.3: K13 manca nel primo elenco (S:709), K34 nel secondo (S:527)
Task 10: minor (deferred): m7 S 6.3 (S:756): K42 citato per .github/actions/, è .github/workflows/x.css
Task 10: minor (deferred): m8 S 6.3 (S:527) e PP:50: «sezione Sicurezza fin dal progetto» attribuita anche a reviewer-ci (ha una voce della lista)
Revisione finale: avviata (Fable c3-finale, pacchetto review-finale-67e0c7d..a6fc9f9.diff, brief W/final-review-brief.md, 61 minori in W/minori.md)
Revisione finale (Fable): da correggere, 0 critical, 1 important, 1 minor (F1 = w1 la deroga ci non detta all'agente; F2 comandi gh che cambiano il repo fuori dalla decisione 19, rinviato); triage dei 61 minori: 12 da correggere (o4, t1, t5, w1, m1-m8 del Task 10), 35 nessuna azione, 14 rinviato; nessun rilievo chiede una scelta dell'utente
Ruling: F1 si corregge come propone la revisione (paragrafo nella sezione «Area ci» di agents/implementer-ci.md con test rosso in tests/test_manifest.py; messaggio dell'hook e skills/execute rinviati a «Dopo C»; pagina approvata invariata) senza rifare dal vivo il passo della prova — l'eccezione 2 dà un solo claude vero, quello del Task 9, e il test tiene ferma la frase — costo se sbagliata: un modello che non segue la frase lo si vede alla prossima prova reale, il commit resta comunque negato e la PR non si apre senza approvazione
Ruling: F2 e i 14 rinviati vanno nella sezione 8 del piano principale col commit «stato dopo il merge» (punto 5.3), come la ruling sui minori della revisione finale — costo se sbagliata: nessuno, restano scritti in final-review.md
Revisione finale: ondata di correzioni avviata (opus c3-fix-finale, FIX_BASE a6fc9f9)
Revisione finale: ondata di correzioni fatta (opus c3-fix-finale, commit fac9f1b; test rosso in W/fix-finale-red.log; suite intera verde su python3.11 e python3, 5498 test, nessun unclosed database); ri-revisione avviata (Fable)
Suite finale: tre corse avviate in sequenza su fac9f1b (PYTHONWARNINGS=error::ResourceWarning tests/run, log W/suite-finale-1..3.log, /tmp fotografata in W/tmp-prima-finale.txt), in parallelo alla ri-revisione; se la ri-revisione chiede cambi si rifanno
Revisione finale: ri-revisione 1 (Fable c3-rerev-finale): 12 su 12 indirizzati, nessun danno Critical/Important, i tre ritocchi oltre il brief accettati; 3 Minor nuovi (N1 implementer-ci.md:55 «ogni file che il messaggio elenca» più largo di «CI modificata»; N2 test della deroga senza «non apri un blocco» e .tollgate/waivers/; N3 o4, t1, t5 ancora tra i rinvii aperti della sezione 8)
Ruling: N1, N2 e N3 non aprono una seconda ondata (la regola della revisione finale ne ammette una sola): N3 la chiude il commit «stato dopo il merge» togliendo o4, t1, t5 dalla sezione 8; N1 e N2 vanno nella sezione 8 con lo stesso commit, accanto al messaggio dell'hook e a t3/t4 — nessuno tocca un controllo (il commit resta negato senza deroga) — costo se sbagliata: una frase dell'agente un po' larga e un test meno stretto fino alla prossima fetta
Revisione finale chiusa: 0 critical, 0 important aperti
Suite finale corsa 1: verde su python3.11 e python3 (5498 test)
Suite finale corsa 2: verde su python3.11 e python3 (5498 test)
Suite finale corsa 3: verde su python3.11 e python3 (5498 test)
Suite finale: HEAD fac9f1b in tutte e tre, exit 0, nessun «unclosed database», nessun processo rimasto; in /tmp una sola voce nuova, sainapse-bkp-8yrhtqdj, creata alle 03:30:00 in punto e assente dal repo: è il backup programmato di un altro progetto, non della suite, e resta dov'è.
Rapporto del merge: consegnato (W/rapporto-merge.md, 44 decisioni, 14 rinviati, suite 5498 test)
Presenze prima del merge: token delle bacheche presente, avvisi Telegram attivi (board token status e board telegram status dalla radice, exit 0, nessun valore letto)
Fermata aperta: merge
Merge: OK dell'utente
CI di main: verde su 4afacf7
Stato dopo il merge: 0ec612c su main (piano principale e riga 42 della spec), senza push
Memoria: riga «- C3 eseguito» in plugin-workflow-decisioni.md
Trascrizioni: sessione avviata dalla radice, niente da spostare
Chiusura di C3: consegnata
Fermata aperta: worktree
Push: 0ec612c e 1e4d535 in un solo push, ls-remote uguale a main
CI di main: verde su 1e4d535
Nota: fermati c3-preflight, c3-fonti-github, c3-fonti-gitlab, c3-fonti-terzi, c3-task1..c3-task10, c3-rev1..c3-rev10, c3-regole, c3-fonti-verifica, c3-pagina, c3-agenti-testo, c3-rerev4/5/6/8, c3-task9-grep, c3-task9-rapporto, c3-rev9-grep, c3-finale, c3-fix-finale, c3-rerev-finale (37, tutti già inattivi)
Subagenti: nessuno in corso
Fermata chiusa: worktree — rimuovi worktree e ramo
