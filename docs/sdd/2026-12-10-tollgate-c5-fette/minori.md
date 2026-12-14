 1. Task 2: minor (deferred): scope.py:63-64 il ramo advance di register_plan è codice morto (tutti i chiamanti passano advance=False).
 2. Task 2: minor (deferred): start.py:81 la nota «bacheca non aggiornata» non dice il tipo dell'eccezione (un KeyError esce come «'scheda'»).
 3. Task 2: minor (deferred): il test di claim_board copre solo il lavoro nuovo, non la ripresa né adopt.
 4. Task 2: minor (deferred): gli elenchi dei rifiuti della conferma non hanno un quasi-sì (s, sii, yes).
 5. Task 2: minor (deferred): nessun test per advance falso né per set_phase che rifiuta dopo il commit.
 6. Task 1: minor (deferred): specdoc.py:12 _H2 `^## (.+?)\s*$` è quadratico su una riga ## con molti spazi (16.000 spazi 1,2 s), preesistente; stessa correzione di I1 (`^## (.+)$` più rstrip) — per la revisione finale.
 7. Task 1: minor (deferred): la voce `0002.` è un errore di numerazione mentre la dipendenza `(dopo 0002)` vale 2 — al più da dire nei documenti del Task 12.
 8. Task 3: minor (deferred): tests/helpers.py:122 _CLOSING_REF conta solo `#N`: «Closes #7» più «Closes o/r#8» o un URL non solleva.
 9. Task 3: minor (deferred): tests/helpers.py:123 _FENCE accetta un recinto con qualunque rientro (quattro spazi non è un recinto in Markdown).
10. Task 3: minor (deferred): un solo riferimento che non è una riga `Closes` («Fixes #8», «closes #7» a metà riga) dà None in silenzio in merge_pr_closing, mentre GitHub chiuderebbe.
11. Task 4: minor (deferred): ghops.py:951 nessun test per la difesa n = 0 di close_parent.
12. Task 4: minor (deferred): tests/test_ghops.py:754-768 parent_close non è in test_malformed_payloads_are_rejected (ordine di D4 non fissato per il tipo nuovo).
13. Task 4: minor (deferred): ghops.py:13-15 e :334-335 due docstring con una riga spezzata.
14. Task 4: minor (deferred): tests/test_outbound_canaries.py:622 `sent =[` senza spazio.
15. Task 4: minor (deferred): tests/test_ghops.py:1405-1407 tre righe vuote invece di due.
16. Task 5: minor (deferred): slicing.py:510-513 record_plan_from_github accetta n oltre 3 cifre, che la lettura poi rifiuta (piano guasto per sempre); nel Task 10 il chiamante rifiuta n > specdoc.MAX_SLICES (carry).
17. Task 5: minor (deferred): slicing.py:453-475 pending_cards con un piano guasto solleva alla fine e perde le schede dei piani buoni finché il guasto resta; il docstring «si danno al giro dopo» non regge.
18. Task 6: minor (deferred): boards.py:882-885 e :896-897 un piano guasto scrive due righe in board-errors.log a ogni hook, senza tetto (da unire al minor rinviato del Task 5 su pending_cards).
19. Task 6: minor (deferred): la scheda di S1 parte solo in un giro con eventi nuovi (_work_card sta in _round): piccolo ritardo, coerente con la decisione 19.
20. Task 6: minor (deferred), fuori dal task, per la revisione finale: titoli con `$(…)` e con U+202E passano il filtro ed entrano nel payload della voce issue (solo nel file --input, nessuna shell); materia di outbound e del Task 5.
21. Task 6: minor (deferred): «nessuna sotto-issue nuova da creare» esce per ogni queued == 0, anche con fette nuove finite in failed (ripiego rifiutato): PlanResult non porta failed.
22. Task 6: minor (deferred): i due casi not_mother di test_approve_message_has_no_titles_outside_fence non asseriscono il testo del ramo.
23. Task 6: minor (deferred): il caso «spento» di test_approve_message_has_no_titles_outside_fence non è spento (il token del sotto-test precedente resta): l'esito off non è provato da quel test.
24. Task 7: minor (deferred): una slice_of: guasta di un lavoro unito scrive una riga in board-errors.log a ogni hook (per limiti.md, Task 12).
25. Task 7: minor (deferred): una slice_of: illeggibile di un lavoro chiuso senza merge ora fa fallire advance con DbError a ogni hook (prima no); va in limiti.md al Task 12 con «di un lavoro chiuso» (in carry).
26. Task 8: minor (deferred): M1 openpr.py:281-283 l'avviso di ripiego parla della fetta 1 anche per una fetta k>1 con slice_of: illeggibile.
27. Task 8: minor (deferred): M2 test_openpr.py:1041,1067 l'avviso del gate «solo per la fetta 1 pronta» non è provato (togliendo `and target.k == 1` nessun test fallisce).
28. Task 8: minor (deferred): M3 openpr.py:276 advance protetto da SIDE_EFFECT_ERRORS mentre gli altri due chiamanti usano Exception.
29. Task 8: minor (deferred): M4 (processo) l'implementatore ha lanciato un `git stash list` di sola lettura, contro la lettera delle cautele.
30. Task 9: minor (deferred): M1 la madre si confronta solo per numero (decisione 10): una sotto-issue con madre #N in un altro repo dello stesso proprietario passerebbe; da decidere con C6 (repository_url in github.parent).
31. Task 9: minor (deferred): M2 prref.closes_issue guarda solo la prima riga Closes: «Closes #12» e poi «Closes #7» è verde e al merge chiude anche l'altra issue; limite di prima di C5, per la revisione finale o limiti.md (in carry, Task 12).
32. Task 9: minor (deferred): M3-M5 rifiniture: regola scritta due volte (slice_ok e famiglia issue), caso fetta k>1 nella guardia, nota sul test della versione (dettagli in task-9-review.md).
33. Task 10: minor (deferred): M4 children non chiede il marcatore tollgate:issue mentre close_parent sì; per limiti.md (Task 12, in carry).
34. Task 10: minor (deferred): M6 con un doppione la regola «vince il numero più basso» va scritta nella pagina d'uso o in limiti.md (Task 12, in carry).
35. Task 10: minor (deferred): M8 n del piano ricostruito si ricava rileggendo il corpo (adopt.py:445).
36. Task 10: minor (deferred): N1 con GitError/OSError da git.text_at della spec una fetta riconosciuta perde la madre (adopt.py:444, :463-466); basta prendere i due errori attorno a text_at e passare None a spec_deps. Da correggere nell'ondata finale (economico).
37. Task 10: minor (deferred): N2 il ramo «chiave slice_of non scritta» (adopt.py:468-469) non ha un test.
38. Task 10: minor (deferred): N3 il docstring di _slices dice «negli avvisi solo numeri», ma l'avviso di :464 porta il testo dell'eccezione (percorso della spec); restringere la frase.
39. Task 10: minor (deferred): fuori ambito, con sotto-issue, foreign vero e un errore di record_plan_from_github il ramo except scrive slice_of: a madre nulla su una madre (adopt.py:455-458); oggi non raggiungibile salvo errore SQLite; per C6.
40. Task 10: minor (deferred): fuori ambito, SubIssue.author resta nel repr (gh.py:71) contro il docstring; gh.Issue mostra titolo e corpo nel repr.
41. Task 11: minor (deferred): M1 un slice_of:/slice_plan: annidato a fondo dà RecursionError in snapshot.build e boards._values (come già gh_block prima di C5); correzione proposta: except (ValueError, RecursionError) in db.load_json — per l'ondata finale o limiti.md.
42. Task 11: minor (deferred): M2 due casi limite non asseriti nel test del meta guasto (slice_of: guasto con slice_plan: valido; JSON con testo al posto di un numero); provati corretti.
43. Task 11: minor (deferred): M3 il test usa boards._values privata; accettabile.
44. Task 12: minor (deferred): N1 limiti.md:134 la fetta avviata senza --spec è nell'elenco «la madre resta aperta» senza la condizione «se è l'ultima a essere unita» (la riga :135 e la spec :125 ce l'hanno).
45. Task 12: minor (deferred): N2 spec :2344 «non legge la madre; il gate lo legge con evaluate.declared_slice»: il «lo» sembra contraddire «non legge»; solo forma.
