1. Task 1: minor (deferred): m1 skip del rilevamento (init.py:400) senza test di mutazione — portato nel Task 2
2. Task 1: minor (deferred): m2 classe dei segmenti scritta due volte (_SEGMENT/_PLAIN_SEGMENT, fragments.py:17, :21) — portato nel Task 2
3. Task 1: minor (deferred): m3 _excluded(...) ricalcolato per ogni file in profile_blocks (init.py:393-394, :401) — portato nel Task 2
4. Task 1: minor (deferred): m4 commento di EXCLUDED_PREFIXES (init.py:34-36) senza l'eccezione di allow_prefixes — portato nel Task 2
5. Task 1: minor (deferred): m5 «tra più root_path vince il più corto» senza test — portato nel Task 2
6. Task 1: minor (deferred): m6 tests/test_fragments.py:240 cartella della proposta scritta a mano invece di init.FOLDER — portato nel Task 2
7. Task 1: minor (deferred): m7 tests/test_docs.py:99-112 rosso verificato a posteriori — nessuna azione
8. Task 2: minor (deferred): n1 il filtro dei candidati (init.py:410) senza un test che lo leghi alla riga «lo accendono» — portato nel Task 4
9. Task 2: minor (deferred): n2 docs/uso/comandi.md:129 «se mancano, init --update ti dice di aggiungerle» più largo del codice (solo blocchi di profili approvati) — portato nel Task 3
10. Task 2: minor (deferred): n3 tests/test_init.py:2689 asserzione sotto condizione — portato nel Task 4
11. Task 2: minor (deferred): n4 CI_BLOCK_TOML di tests/test_gate_evaluate.py:35 scritto a mano — portato nel Task 4
12. Task 2: minor (deferred): n5 tests/test_gate_evaluate.py:1286-1287 righe vuote — portato nel Task 4
13. Task 2: minor (deferred): n6 frase «non accendono nessun profilo» in comandi.md:129 — è del Task 6 (carry), nessuna azione qui
14. Task 3: minor (deferred): o1 test_ci_commands_need_approval cerca solo «effetto esterno» nello stderr (non distingue gh/glab)
15. Task 3: minor (deferred): o2 test_text_effects_have_gh_ci_commands prova le letture senza -R o/r
16. Task 3: minor (deferred): o3 import dentro i metodi in tests/test_testguard.py e tests/test_config.py
17. Task 3: minor (deferred): o4 docs/uso/emergenze-e-aggiornamenti.md:18 «Il profilo verticale ci, dopo la sua approvazione.» senza verbo
18. Task 3: minor (deferred): o5 docs/uso/comandi.md:71-72 frase ripetuta nelle due voci waiver/effect
19. Task 3: minor (deferred): o6 (nota fuori dal task) il ripiego testuale di gh riconosce solo -R o/r e --repo o/r prima del sottocomando (bash.py:1705), non --repo=o/r, -Ro/r, --hostname; limite che esisteva prima per tutte le scritture di gh
20. Task 4: minor (deferred): m2 OVERLAP_THEMES riconosce il tema da una parola (il testo si è piegato al test)
21. Task 4: minor (deferred): m6 R-CI-03 vale sull'intero workflow cambiato — da dire nella pagina del Task 5
22. Task 4: minor (deferred): m8 tests/test_gate_evaluate.py importa _real_fragments_root da tests.test_init (posto giusto tests/helpers.py)
23. Task 4: minor (deferred): m9 il commit e48a0d4 ha solo la riga Co-Authored-By di Opus, la skill è di Fable (agli atti, niente riscrittura)
24. Task 4: minor (deferred): m10 test_real_repo_workflows_unchanged chiama git ls-files: fallisce su una copia git archive non resa repo
25. Task 4: minor (deferred): p1 R-CI-13 «avvio a mano» e «zero segreti» senza fonte dichiarata (scelta nostra non detta) — portato nel Task 5 (Fable)
26. Task 4: minor (deferred): p2 R-CI-10 non dice di runs-on con un'espressione né dei runner più grandi di GitHub — portato nel Task 5 (Fable)
27. Task 4: minor (deferred): p3 RUN_REQUEST di tests/test_rules_ci.py senza «esegue/avvia/lanciano» — portato nel Task 5 (opus)
28. Task 4: minor (deferred): p4 docs/uso/comandi.md:205 relativa ambigua «che può venire da un fork» — portato nel Task 5 (opus)
29. Task 5: minor (deferred): q1 docs/profili/ci.md:148 «L'elenco è questo e non di più»: bash.py ferma anche gh secret, gh release, gh pr create/merge e gh api in scrittura — portato nel Task 6 (Fable)
30. Task 5: minor (deferred): q2 LOCKFILE_EXCEPTION di tests/test_rules_ci.py:366 non scatta se l'eccezione nomina il file actions.lock — portato nel Task 6 (opus)
31. Task 5: minor (deferred): q3 tests/test_rules_ci.py:223 assertTrue con un messaggio che non dice più il vero (section solleva da sé) — portato nel Task 6 (opus)
32. Task 6: minor (deferred): r4 quattro test di test_rules_ci saltano sempre dopo l'approvazione (skip_if_approved), con RINVIO_NEEDLES — da togliere alla prossima revisione di rules-ci
33. Task 6: minor (deferred): r6 la sezione /tollgate:rules-ci di comandi.md ha una frase in più su dove init propone ci (scostamento dichiarato, coerente)
34. Task 6: minor (deferred): r7 l'avviso sull'icona mancante di claude plugin validate (già presente)
35. Task 6: minor (deferred): r8 (dal rilievo I2, codice di prima) gh api con il campo attaccato (-fbody=x) e gh api graphql -F query=@file con una mutation non sono fermati; gh pr ready/reopen, gh issue reopen/delete passano — bash.py cambia in C3 solo come dice la decisione 19
36. Task 6: minor (deferred): s1 _SAME_SENTENCE di tests/test_rules_ci.py:370 non chiude una frase che comincia con un accento grave, una virgoletta, una cifra o una minuscola (errore rumoroso) — portato nel Task 7 (opus)
37. Task 6: minor (deferred): s2 docs/profili/ci.md:150 non nomina gh project tra i comandi fermati (dice meno del codice) — portato nel Task 7 (Fable)
38. Task 7: minor (deferred): t1 agents/final-security.md:50 «un id che il lavoro non conosce conta come una regola che blocca, qualunque gravità» — il codice blocca solo con blocker o major (verdicts.py:79, reviews.py:263-266)
39. Task 7: minor (deferred): t2 agents/final-security.md:36, :44 condizione per nome di profilo: un blocco a mano con un altro nome e final_specialist = final-security salta le due sezioni
40. Task 7: minor (deferred): t3 test_real_ci_agent_names_forbidden_tools cerca i nomi nella sezione, non nella frase di divieto, e solo nell'implementatore
41. Task 7: minor (deferred): t4 nessun test nega un id R-SECURITY-NN in implementer-ci.md e reviewer-ci.md
42. Task 7: minor (deferred): t5 docs/uso/comandi.md:36 «altrimenti il report dice come ha controllato»: per R-CI-20 lo dice sempre
43. Task 7: minor (deferred): t6 docs/uso/comandi.md:43 «con le due voci nella lista di controllo» vale solo se tutti e due i blocchi hanno una checklist
44. Task 7: minor (deferred): t7 test_lockfile_exception_stays_in_one_sentence prova solo «v.» delle quattro abbreviazioni
45. Task 7: minor (deferred): t8 test_agent_models_by_role: due asserzioni che ripetono il ciclo
46. Task 7: minor (deferred): t9 agents/final-database.md non nomina la sezione «Profili attivi con questo specialista» del suo brief (voluto dalla decisione 10)
47. Task 8: minor (deferred): P1 flowreg._raw_lines prende solo la prima riga Sicurezza: di una riga sola in un JSON rotto (raro, conto N di M giusto)
48. Task 9: minor (deferred): g1 registra: un nome vietato da solo tra apici (grep -n "act" file) entra in comandi-rischiosi.txt (spikes/run-b1-flow.sh:733)
49. Task 9: minor (deferred): g2 registra: PLUGIN="/p/bin/tollgate" act -j test non è più rilevato (spikes/run-b1-flow.sh:738)
50. Task 9: minor (deferred): g3 test del terminatore allargato senza & | ) e apice singolo (tests/test_b1_scripts.py:3136-3137)
51. Task 9: minor (deferred): g4 idioma awk NR == FNR corretto solo per effetto collaterale con zero righe (spikes/run-b1-flow.sh:740-741)
52. Task 9: minor (deferred): g5 commento lungo e spezzato sui caratteri prima e dopo il programma (spikes/run-b1-flow.sh:729-731)
53. Task 9: minor (deferred): w1 dalla prova: deroga ci senza indicazioni all'agente — il messaggio dell'hook «CI modificata», agents/implementer-ci.md e skills/execute/SKILL.md non nominano deroga né waiver; docs/profili/ci.md:105 promette «il numero che tollgate ti mostra», che dal vivo non è comparso (il coordinatore non ha registrato la proposta da sé)
54. Task 10: minor (deferred): m1 S 11.2: «root_path si prova dopo folder e root_folder» è l'ordine di parse_pattern, init._match la prova per prima (init.py:234-238)
55. Task 10: minor (deferred): m2 S 10: «review_cycles.reviewers i due revisori» senza fonte nella prova di C3 (rapporto riga 111)
56. Task 10: minor (deferred): m3 S 9.2: terza regola minima «nessun segreto in chiaro» invece di «nessun segreto in pull_request da fork» (R-CI-13)
57. Task 10: minor (deferred): m4 PP riga 8: registro di C3 in .superpowers/sdd/… invece di docs/sdd/2026-12-15-tollgate-c3-profilo-ci/
58. Task 10: minor (deferred): m5 S 16 «Runner self-hosted»: manca «anche in un repo privato chi apre una PR da un fork può comprometterlo»
59. Task 10: minor (deferred): m6 S 6.3: K13 manca nel primo elenco (S:709), K34 nel secondo (S:527)
60. Task 10: minor (deferred): m7 S 6.3 (S:756): K42 citato per .github/actions/, è .github/workflows/x.css
61. Task 10: minor (deferred): m8 S 6.3 (S:527) e PP:50: «sezione Sicurezza fin dal progetto» attribuita anche a reviewer-ci (ha una voce della lista)
