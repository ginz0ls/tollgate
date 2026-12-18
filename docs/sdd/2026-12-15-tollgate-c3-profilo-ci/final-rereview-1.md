# C3, ri-revisione 1 dell'ondata di correzioni della revisione finale (Fable, sola lettura)

Ramo `c3-profilo-ci`, ondata `a6fc9f9..fac9f1b` (1 commit, 7 file, 28 righe aggiunte e 17 tolte). Letti: `rereview-rules.md`, `cautele.md` per intero, `final-review.md`, la sezione Minor di `task-10-review.md`, `fix-finale-report.md`, `fix-finale-red.log`, il diff dell'ondata, le righe `Ruling:` di `progress.md`.

Prove fatte: `tests.test_manifest tests.test_docs tests.test_finalreview` su una copia `git archive HEAD` in una cartella temporanea propria (`/tmp/tollgate-rev-…`, poi rimossa), con `HOME` temporanea: 126 test verdi con `python3.11` e con `python3`. La suite intera non è stata rilanciata (già verde, `suite-fix-finale.log`: 5498 test su 3.11 e 3.13, `exit 0`). Nessuna prova dal vivo con un modello. Il worktree non è stato toccato.

## Verdetti sui rilievi

**F1 = w1 (riga 53): la deroga `ci` non detta all'implementatore.** INDIRIZZATO.
- `agents/implementer-ci.md:55`, paragrafo «**La deroga `ci`.**» in fondo alla sezione «Area `ci`», con tutti e sei i punti chiesti dalla revisione (commit negato previsto; proposta con il comando del messaggio, un file per volta; proposta e non autorizzazione, in attesa di `/tollgate:approve waiver <id>`; il commit passa e porta anche `.tollgate/waivers/<issue>.toml`; id e motivo nel campo `done`; nessun blocco e nessun BLOCKED).
- Ogni fatto verificato sul codice: testo «CI modificata» (`bin/tollgate_analysis/testguard.py:224`); forma del comando nel messaggio (`bin/tollgate_checks/_common.py:274-282`); `ci_globs` = workflow e azioni (`bin/tollgate_core/config.py:62`); la deroga `ci` nasce `pending` (`bin/tollgate_analysis/waivers.py:117-130`); una deroga in attesa scioglie la violazione al commit (`waivers.py:146-152`, usata da `bin/tollgate_checks/commit.py:38-42`); `waiver add` stampa l'id (`bin/tollgate_core/cli.py:574-578`) ed è pensato per l'agente dal worktree (docstring di `bin/tollgate_core/waiver_cli.py:1`); il file delle deroghe è esente dallo scope (`bin/tollgate_core/diffcheck.py:54`); `open-pr` rifiuta con «in attesa: serve /tollgate:approve waiver <id>» (`bin/tollgate_flow/openpr.py:341-349`).
- Test: `tests/test_manifest.py:541`, `test_real_ci_agent_registers_ci_waiver`, sul file vero, con le tre stringhe chieste dalla revisione. Il rosso è agli atti (`fix-finale-red.log`: `'waiver add ci' not found`, `FAILED (failures=1)`, `exit 1`) e il messaggio del fallimento stampa solo il testo dell'agente, nessun dato dell'ambiente.
- Non toccati, come da ruling: `docs/profili/ci.md`, `skills/rules-ci/SKILL.md`, `bin/tollgate_checks/_common.py`, `skills/execute/SKILL.md` (assenti dal diff).
- Frasi di rinvio di w1 aggiornate nella spec (`docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:1049`) e nel piano principale (`docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md:262`): dicono «corretto il testo dell'agente; restano il messaggio dell'hook e la skill execute», come chiedeva F1.
- Limite che resta, già dichiarato dalla revisione e accettato dalla ruling di `progress.md:202`: il test prova che la frase c'è, non che il modello la segue.

**o4 (riga 17): «Il profilo verticale `ci`, dopo la sua approvazione.»** INDIRIZZATO. `docs/uso/emergenze-e-aggiornamenti.md:18` ha ora un verbo e dice lo stato vero («C'è il profilo verticale `ci`, già approvato: `init` lo propone quando…»); i quattro casi coincidono con `docs/profili/ci.md:51-54`.

**t1 (riga 38): «qualunque gravità tu gli dia».** INDIRIZZATO. `agents/final-security.md:50`: «conta come una regola `[blocca]`: con `blocker` o `major` ferma il lavoro, con `moderate` o `minor` resta una nota». Coerente con `bin/tollgate_analysis/verdicts.py:14`, `:79`, `:91-101` e con `bin/tollgate_core/reviews.py:259-266`. La frase vecchia non compare più in `agents/`, `skills/`, `docs/uso/`, `docs/profili/`.

**t5 (riga 42): «altrimenti il report dice come ha controllato».** INDIRIZZATO. `docs/uso/comandi.md:36`: «e in ogni caso il report dice come ha controllato i workflow (con l'esito di actionlint, se è nel `gate`, altrimenti con la lettura riga per riga)», come R-CI-20 e come `agents/implementer-ci.md:51`.

**m1 (riga 54): S 11.2, ordine di `root_path`.** INDIRIZZATO. Spec `:1438`: «In `init._match` si prova per prima, davanti a `folder` e `root_folder`; l'ordine di `parse_pattern` è in 11.4». Coincide con `bin/tollgate_flow/init.py:233-237`.

**m2 (riga 55): S 10, `review_cycles.reviewers` senza fonte.** INDIRIZZATO. Spec `:1402`: «`review prepare` ha chiesto i due revisori». L'occorrenza rimasta a `:1400` è la frase di C2, fuori dal rilievo.

**m3 (riga 56): S 9.2, terza regola minima.** INDIRIZZATO. Spec `:1301`: «nessun segreto in `pull_request` da fork».

**m4 (riga 57): PP riga 8, cartella del registro.** INDIRIZZATO. Piano principale `:8`: «registro in `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/`». La cartella non esiste ancora nel ramo: nasce con la copia del registro dopo il merge (ruling di `progress.md:182`), e gli altri registri stanno già in `docs/sdd/`. Nessun test dei documenti lo contesta (126 verdi).

**m5 (riga 58): S 16, «Runner self-hosted».** INDIRIZZATO. Spec `:2364`: aggiunto «anche in un repo privato o interno chi apre una PR da un fork può comprometterlo in modo che dura», fedele a `docs/profili/verifiche/ci-fonti.md:51`.

**m6 (riga 59): S 6.3, K13 e K34 mancanti.** INDIRIZZATO. K13 nel riassunto della tabella (spec `:709`), K34 nella voce degli agenti (spec `:527`). Coerenti con le righe della tabella (`:725` K13 va ad `ai`, `:746` K34 va a `frontend`).

**m7 (riga 60): S 6.3, K42 citato per `.github/actions/`.** INDIRIZZATO. Spec `:756`: «un file sotto `.github/workflows/` o `.github/actions/` che non è CI va agli agenti di `ci` (K7, K26, K42)»; K7 e K26 sono sotto `actions/`, K42 sotto `workflows/` (`:719`, `:738`, `:754`).

**m8 (riga 61): «Sicurezza fin dal progetto» attribuita a `reviewer-ci`.** INDIRIZZATO. Spec `:527` e piano principale `:50`: «la sezione … (l'implementatore) o la voce della lista di controllo (il revisore)», come `agents/implementer-ci.md:65` e `agents/reviewer-ci.md:48`.

### I tre ritocchi oltre il brief

Tutti e tre accettabili: senza, il commit avrebbe lasciato nei documenti frasi rese false dalle correzioni stesse.

1. **o4, t1, t5 segnati «corretto nella revisione finale» nella sezione 8** (piano principale `:266`, `:269`). Giusto nel merito. Resta una piccola tensione con la ruling di `progress.md:182` («la sezione 8 porta solo i rinvii aperti»): vedi N3.
2. **Voce «Il file della deroga fuori dallo scope»** (piano principale `:264`). Giusto: «nessuna regola dice chi deve committarlo» era diventata falsa per la deroga `ci`; la frase nuova limita bene la portata («per gli altri implementatori resta aperto»).
3. **Frase dei limiti della sezione 10 con «qualunque gravità»** (spec `:1402`). Giusto: dice che la frase è corretta e riporta il comportamento vero. Sta ancora sotto «Limiti rinviati», ma si legge senza equivoci.

## Danni nuovi nel diff della correzione

Nessuno Critical, nessuno Important. Tre Minor, nessuno blocca il merge.

- **N1 (Minor) — `agents/implementer-ci.md:55`: «Per ogni file che il messaggio elenca».** Il messaggio del commit negato elenca tutte le violazioni senza deroga, non solo `ci_changed` (`_common.explain`, `bin/tollgate_checks/_common.py:280-282`): in un messaggio misto ci sono anche righe con `waiver add test …` o `waiver add scope …`. Letta alla lettera, la frase invita a registrare con «il comando che il messaggio stesso ti mostra» anche quelle. Il rischio è basso (il paragrafo si intitola «La deroga `ci`», il comando scritto è `waiver add ci`, e una deroga `test` resta comunque in attesa dell'utente), ma la frase è più larga del necessario. Correzione: «Per ogni file che il messaggio segna «CI modificata»…». Si può fare con il messaggio dell'hook, nella fetta già rinviata.
- **N2 (Minor) — `tests/test_manifest.py:541-548`: il test non tiene ferme le due frasi che hanno fatto il danno dal vivo.** Chiede `waiver add ci`, «in attesa» e `/tollgate:approve waiver`, cioè esattamente ciò che la revisione ha prescritto. Ma il difetto visto nella prova era il blocco `permission` aperto e il BLOCKED: una modifica futura che togliesse «non apri un blocco e non chiudi con BLOCKED», o il commit del file delle deroghe, passerebbe verde. Correzione a basso costo: aggiungere alle stringhe cercate «non apri un blocco» e `.tollgate/waivers/`. Va con t3 e t4 (stessa famiglia, già rinviati).
- **N3 (Minor) — piano principale `:266` e `:269`: tre voci chiuse in un elenco di rinvii aperti.** Le voci o4, t1 e t5 restano nell'elenco «minori rinviati» con la nota «corretto nella revisione finale». Non è falso, ma la sezione 8 dovrebbe portare solo i rinvii aperti (`progress.md:182`). Il commit «stato dopo il merge», che riscrive comunque la sezione con F2 e i 14 rinviati, può toglierle.

## Osservazioni fuori ambito

- Il rapporto della prova (`docs/verifiche/2026-12-15-c3-prova-flusso.md`, «Rinvii visti dal vivo») dice ancora, al presente, che né l'agente né la skill nominano la deroga. È un'evidenza datata e non va riscritta; il piano principale e la spec dicono ora lo stato vero.
- Il commit ha la riga `Co-Authored-By: Claude Opus 5.5`, coerente con chi ha corretto; l'oggetto comincia con `tollgate C3:`. Nel diff 0 righe con il nome utente e 0 con l'host.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

12 rilievi su 12 indirizzati (F1 = w1, o4, t1, t5, m1-m8). Tre Minor nuovi (N1, N2, N3), tutti rinviabili: N1 con il messaggio dell'hook, N2 con t3 e t4, N3 nel commit dopo il merge. Pronto al merge.
