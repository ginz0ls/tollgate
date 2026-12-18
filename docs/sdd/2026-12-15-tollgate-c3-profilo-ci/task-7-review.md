# Task 7: revisione (Fable, sola lettura)

Pacchetto: `review-9c55d96..04213af.diff` (un commit, `04213af`). Letti: brief, i due report, vincoli globali, decisioni 10, 11, 12, review focus, `skills/rules-ci/SKILL.md`, le sezioni «Area `security`» di `implementer-security.md` e `reviewer-security.md`.

Controlli fuori dal diff, uno per rischio (tutti con `git show 04213af:…`, nessun test lanciato):

| Rischio | Controllo | Esito |
|---|---|---|
| La frase «un id che il lavoro non conosce conta come una regola che blocca, qualunque gravità tu gli dia» non corrisponde al codice | `bin/tollgate_analysis/verdicts.py:79`, `:91-101`; `bin/tollgate_core/reviews.py:171`, `:263-266` | Vera a metà: vedi m1 |
| La sezione «Profili attivi con questo specialista» e le regole note vengono da insiemi diversi di profili | `finalreview.py:116`, `:140` e `bin/tollgate_hooks/apply.py:105-121` | Stessa funzione (`violations.active_profile_names` sullo SHA del ciclo): coerenti |
| Un altro elenco di revisori o di agenti d'area resta senza `ci` | `git grep reviewer-security` e `implementer-security` fuori da test, `docs/sdd`, spike | Nessun elenco mancante (restano solo i file di `security`) |
| Gli agenti di `ci` chiedono al report cose diverse da R-CI-01, 02, 17, 20, 21 | testo delle cinque regole nella skill approvata | Coerenti, nessuna contraddizione con R-CI-20 e R-CI-21 |
| Gli id nominati nelle sezioni «Area `ci`» non sono quelli della skill | righe «Si giudica su:» della skill | 5 sul report (01, 02, 17, 20, 21), 16 sul diff: uguali nei tre agenti |
| Id numerati di altre aree negli agenti di `ci` | `grep` di `R-<AREA>-` nei due file | Nessuno |
| Evidenza della suite | `suite-task-7.log` | 5474 OK (skipped=20) e 5474 OK (skipped=18), `exit 0`, nessun avviso |
| Workflow nuovo alla radice | `git ls-tree 04213af .github/workflows` | Solo `ci.yml` |

## Aderenza

- ✅ **I due agenti derivano dai generici** come quelli di `security`: stessi `tools` (più `WebFetch` al revisore), `maxTurns: 60` all'implementatore, ogni paragrafo del generico, sezione «Sicurezza fin dal progetto», sezione «Area `ci`» nello stesso punto (prima di «Il lavoro» e prima di «Standard del revisore»). `description` con «area ci» e cosa copre (D4 a). `implementer-ci` su opus, `reviewer-ci` su fable.
- ✅ **Decisione 11**: `reviewer-ci` ha `skills: [rules-base, rules-ci]`, senza `rules-security`; nessun `R-SECURITY-NN` nei due file; un rischio fuori da `rules-ci` va con il passo del piano, «mai con l'id di una regola di un'altra area» (`agents/reviewer-ci.md:53`).
- ✅ **Elenchi in sola lettura nello stesso commit**: `hooks/run:61` e `bin/tollgate_core/config.py:81`.
- ✅ **Programmi vietati, workflow e credenziali**: l'implementatore nomina i tredici programmi della Global Constraints tra accenti gravi, vieta credenziali vere, workflow e pipeline veri «nemmeno sulla tua macchina», e i comandi di `gh` che muovono la CI (decisione 19); le prove passano da `<programma> verify`, actionlint solo se l'utente l'ha messo nel `gate` (decisione 9). Il revisore e lo specialista dicono lo stesso per sé.
- ✅ **`final-security`** (decisione 10): `skills: [rules-base, rules-security, rules-ci]`; `description` con `security` e «workflow»; frase di condizione in un capoverso suo in testa a «Area `security`», senza id numerati né «si giudicano sul …» (D4 b); «## Area `ci`» subito dopo, che chiude la sezione di prima (D4 c); nomina tutte e sole le sedici regole sul diff; `R-CI-…` solo con `ci` nella sezione del brief, `R-SECURITY-…` solo con `security`.
- ✅ **Paragrafo delle aree** identico in `final-reviewer.md`, `final-database.md`, `final-security.md`; `finding-verifier.md` con il suo elenco. Degli agenti esistenti non cambia altro.
- ✅ **D5**: `FinalBrief.specialist_profiles` in coda con `field(default_factory=list)` (`brief.py:302`); sezione resa solo con la lista non vuota, prima della lista di controllo, dentro `_bullets` (`brief.py:330-331`). `finalreview.py:211-220`: voci «`<profilo>`: <testo>», lista vuota per `final-reviewer`. Strati rispettati (nessun import nuovo).
- ✅ **D3**: `real_toml` copia `final-<area>.md` solo se esiste e l'agente dichiarato in `final_specialist`.
- ✅ **`verdicts` non cambia**; `test_security_rule_with_only_ci_active_is_blocking` fissa che un id di profilo spento resta bloccante.
- ✅ **Pagine approvate**: in `docs/profili/ci.md` cambiano solo la frase della riga 103 (al presente) e `gh project` alla riga 150 (s2; `_GH_WRITE_ANY` lo conferma, secondo il report di Fable).
- ✅ **s1**: `_SAME_SENTENCE` chiude a ogni punto seguito da spazio, con il test dei sei casi spezzati e dei quattro uniti.
- ✅ **Tre tempi** rispettati; commit con le due righe `Co-Authored-By`, nessun `__pycache__`.
- ⚠️ `claude plugin validate --strict .` con uscita 0: lo dice il report, non l'ho rilanciato.
- ⚠️ Che `tollgate:reviewer-ci` venga davvero trattato come sola lettura a runtime lo prova solo il confronto fra gli elenchi (`test_readonly_list_matches_config_and_agents`), come per le altre aree.

## Punti di forza

- Il segnale dei profili attivi e le regole note escono dalla stessa funzione sullo stesso SHA: lo specialista non può leggere «`security` attivo» dove `is_blocking` lo considera spento.
- `test_final_security_reviews_ci` chiede l'uguaglianza con le regole sul diff, letta dalla skill vera, non un elenco scritto a mano.
- `test_final_brief_renders_specialist_profiles` prova il recinto con un nome che contiene un finto «## Verdetto» e tre apici inversi.
- Lo scostamento sull'`assertIn` di `test_wrapper` è dichiarato nel report.
- Il testo di Fable tiene la forma delle sezioni di `security` frase per frase, e aggiunge solo ciò che `ci` chiede.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

- **m1. `agents/final-security.md:50`**: «Un id che il lavoro non conosce conta come una regola che blocca, qualunque gravità tu gli dia.» Il codice blocca solo con gravità `blocker` o `major` (`verdicts.py:79`; per la revisione finale `reviews.py:263-266`): un rilievo `minor` con un id sconosciuto non ferma nulla. La frase spinge nella direzione prudente, ma dice più del codice. Correzione: «conta come una regola `[blocca]`: con `blocker` o `major` ferma il lavoro».
- **m2. `agents/final-security.md:36` e `:44`**: la condizione va per nome di profilo (`security`, `ci`). Un blocco scritto a mano con un altro nome e `final_specialist = "tollgate:final-security"` fa saltare tutte e due le sezioni, mentre prima «Area `security`» valeva sempre. Imposto dalla decisione 10; da scrivere tra i costi nel Task 10 o nella pagina.
- **m3. `tests/test_manifest.py`, `test_real_ci_agent_names_forbidden_tools`**: cerca i nomi dei programmi nella sezione, non che stiano in una frase di divieto, e guarda solo l'implementatore. Il divieto di `reviewer-ci` (`agents/reviewer-ci.md:57`) e quello dello specialista non hanno un test.
- **m4. `tests/test_manifest.py`**: nessun test nega un id numerato di un'altra area (`R-SECURITY-NN`) in `implementer-ci.md` e `reviewer-ci.md`; il Review Focus 3 si regge sulla sola riga `skills`. Oggi il testo è pulito: basta un `assertNotRegex(r"R-(?!CI-)[A-Z]+-\d\d")` sui due file.
- **m5. `docs/uso/comandi.md:36`**: «le prove passano da `verify` … altrimenti il report dice come ha controllato i workflow». Per R-CI-20 il report lo dice sempre, anche con actionlint nel `gate`. Togliere «altrimenti».
- **m6. `docs/uso/comandi.md:43`**: «con le due voci nella lista di controllo» vale solo se tutti e due i blocchi hanno una `checklist` (un blocco ritoccato a mano può non averla: è il caso che la decisione 10 copre). Basta «con una voce per ogni profilo che ha una lista di controllo».
- **m7. `tests/test_rules_ci.py`, `test_lockfile_exception_stays_in_one_sentence`**: delle quattro abbreviazioni di `_ABBREVIATION_DOT` il test prova solo «v.»; «es.», «cfr.» ed «ecc.» restano senza un caso.
- **m8. `tests/test_manifest.py`, `test_agent_models_by_role`**: le due asserzioni aggiunte ripetono ciò che il ciclo su `reviewers` e `writers` controlla già. Innocue; si possono togliere.
- **m9. `agents/final-database.md`**: il suo brief ora ha la sezione «Profili attivi con questo specialista» (con `database`) e l'agente non la nomina. Voluto dalla decisione 10 (il file cambia solo nel paragrafo delle aree); la sezione si spiega da sola.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** requisiti, decisioni del controller (tre tempi, D3, D4, D5, s1, s2, riga 103) e decisioni 10 e 11 sono rispettati, e i controlli mirati fuori dal diff non hanno trovato scarti fra il testo degli agenti e il codice, salvo una frase più larga del codice (m1). Restano nove minori, nessuno che renda il task inaffidabile.
