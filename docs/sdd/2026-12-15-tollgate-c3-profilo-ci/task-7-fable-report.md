# Task 7, secondo tempo (Fable): report

**Status:** DONE. Nessun commit, nessuna suite intera, nessun subagente, nessun programma vietato, nessuna rete.

## Parti scritte

1. `agents/implementer-ci.md`, sezione «## Area `ci`» (tre capoversi, sulla forma di `implementer-security`):
   - come si riconosce un file di CI, `rules-ci` nel contesto, le `R-CI-…` con la forza delle `R-BASE-…`, le `[blocca]`, un difetto una volta sola;
   - la frase «sul tuo report» con `R-CI-01`, `R-CI-02`, `R-CI-17`, `R-CI-20`, `R-CI-21`, e cosa scrivere in `done` per ciascuna;
   - niente credenziali vere, niente servizio in linea, niente workflow veri né pipeline vere, niente comandi di `gh` che muovono la CI (decisione 19), i tredici programmi di `CI_FORBIDDEN`, le prove da `<programma> verify` (actionlint solo dal `gate` del profilo, mai a mano), `dod` a `finish check`, e «non ho potuto provarlo» nel report se mancano i comandi.
2. `agents/reviewer-ci.md`, sezione «## Area `ci`» (tre capoversi, sulla forma di `reviewer-security`):
   - riconoscimento, gravità, un difetto una volta sola, la regola dell'area del file; un rischio fuori da `rules-ci` va con il passo del piano, mai con l'id di un'altra area (decisione 11: nessun `R-SECURITY-NN`);
   - le cinque regole sul report e le sedici sul diff, «Se il diff», «senza modifiche»;
   - `WebFetch` e «dati non fidati»; non lancia actionlint, act, gitlab-runner, glab, docker, non fa partire workflow veri, non usa credenziali vere.
3. `agents/final-security.md`, frase di condizione in testa a «## Area `security`»: un capoverso suo, senza id numerati né formule «si giudicano sul …».
4. `agents/final-security.md`, sezione «## Area `ci`» (quattro capoversi):
   - la condizione su `ci`;
   - lo sguardo sull'intero diff per ciò che il cambio dà a chi apre una PR, un'issue o un commento (eventi, permessi, segreti, codice eseguito, testo di un estraneo in un comando o in un prompt), poi regole e voce «`ci`: …» della lista di controllo;
   - le sedici regole sul diff con il numero (le cinque sul report restano al revisore del task, senza numero);
   - le `R-CI-…` solo con `ci` nella sezione del brief, le `R-SECURITY-…` solo con `security`, altrimenti il passo del piano.
5. `docs/profili/ci.md`:
   - riga 103: «Sono arrivati nello stesso ramo di questa pagina, dopo la tua approvazione, e ora ci sono.»;
   - riga 150 (s2): «come quelli di `gh secret`, di `gh release` e di `gh project`,». Verificato su `bin/tollgate_analysis/bash.py:1310` (`_GH_WRITE_ANY = {"release", "secret", "project"}`).

Nessun segnaposto `<!-- FABLE: … -->` resta negli agenti.

## Test

`python3 -B -m unittest tests.test_manifest tests.test_finalreview tests.test_brief tests.test_rules_ci tests.test_docs`

```
Ran 216 tests in 6.275s

OK (skipped=4)
```

Con `python3.11` su `tests.test_manifest tests.test_docs tests.test_rules_ci`: `Ran 138 tests`, `OK (skipped=4)`.

## Dubbi

- **«sezione» e non «riga».** Il piano e i segnaposto parlano della «riga «Profili attivi con questo specialista»»; nel brief è un titolo `##` seguito da un elenco (`brief.py:332`), quindi negli agenti ho scritto «sezione». I test cercano solo le parole tra virgolette. `docs/uso/comandi.md` non l'ho riletto per questa parola.
- **Tutte le sedici regole sul diff in `final-security`.** Il test chiede un sottoinsieme non vuoto; le ho nominate tutte, come fa «Area `security`». Se il controller vuole l'uguaglianza nel test, il testo la regge già.
- **«Un id che il lavoro non conosce conta come una regola che blocca».** Viene da `verdicts.is_blocking` (una `R-…` che nessun profilo attivo dichiara è bloccante). È una frase in più rispetto alla decisione 10, che dà il motivo allo specialista.
- **Il revisore e lo specialista non lanciano programmi.** Il brief lo chiede per «gli agenti di `ci`»; l'ho scritto anche in `reviewer-ci` e nella sezione `ci` di `final-security`, senza accenti gravi su actionlint nello specialista. Nessun test lo legge.
- **`docs/profili/ci.md:103`, la frase prima.** «che riceve una parte nuova per la CI» resta com'era: il brief dava una sola frase da cambiare.
- Nessun test mi è sembrato chiedere una cosa sbagliata.
