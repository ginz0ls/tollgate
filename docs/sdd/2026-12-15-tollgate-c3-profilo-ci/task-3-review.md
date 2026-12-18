# Task 3: revisione (commit `c6e91db`, base `d6ab464`)

Revisore in sola lettura. Letti: regole del ruolo, cautele, brief, report, pacchetto `review-d6ab464..c6e91db.diff`, vincoli globali, Review Focus 5, `carry.md`. Suite non rilanciata; nessun test eseguito (nessun dubbio che la lettura non chiudesse). Nessuna cartella temporanea creata in `/tmp`.

Controlli mirati fuori dal diff (tutti con `git show`/`git grep` su `c6e91db`, un rischio per controllo):

| Rischio | Controllo | Esito |
|---|---|---|
| Un `ci_globs` scritto nel modello `templates/tollgate.toml` renderebbe inutile il predefinito nuovo | `git grep ci_globs` fuori da test e piani | Solo `config.py:62`, `diffcheck.py:36`, `testguard.py:63`, `:223`: il modello non lo scrive, il predefinito vale |
| La frase «finché non lo fai, il gate di quel repo non chiede la deroga `ci` per le azioni» promette più del codice | chi chiama `guard_config` | Il gate passa da `diffcheck.py:112` con i `DEFAULTS` della sua copia della CLI: la frase è vera |
| Plugin 0.4.0 e gate 0.3.0: una deroga `ci` per un'azione che il gate vecchio non chiede potrebbe far rosso (deroga «orfana») | `git grep` di rifiuti per deroghe non usate in `tollgate_gate`, `diffcheck.py` | Nessun rifiuto di quel tipo: il flusso non si blocca |
| `("glab",)` in `_DEFAULT_EFFECTS` ha altri consumatori oltre a quelli dichiarati | usi di `_DEFAULT_EFFECTS` in `bash.py` | Tre: `effect_reason` (`:1614`), `launcher_candidates` (`:1153`, quindi anche `npx glab …`), `_TEXT_EFFECTS` (`:1700-1702`). Coerente con il report |
| Una skill o un agente di tollgate lancia un comando che ora chiede il permesso | `git grep` di `gh run rerun|cancel|delete`, `gh workflow enable|disable`, `gh variable`, `gh cache`, `glab` in `skills agents hooks templates gate bin` | Nessuna occorrenza fuori da `bash.py` e dalle due pagine: nessun flusso di tollgate cambia |
| Altre righe con la versione da aggiornare | `git grep '0\.3\.0'` fuori da piani ed evidenze | Restano solo le righe di storia elencate in `carry.md` e la frase nuova «Rispetto alla 0.3.0» |
| Una pagina d'uso contraddetta dalle coppie nuove | `docs/uso/limiti.md:17-25` (effetti esterni) | Nessuna frase diventa falsa |
| Avvisi nella suite | `grep` su `suite-task-3.log` | `Ran 5366` e `OK` due volte, nessuna riga `unclosed` o `Warning` |

### Aderenza

- ✅ `config.DEFAULTS["test_guard"]["ci_globs"] == [".github/workflows/**", ".github/actions/**"]` (`bin/tollgate_core/config.py:62`), alla lettera; `.gitlab-ci.yml` e `scripts/ci/**` non entrano (uguaglianza esatta in `tests/test_config.py`, `scripts/ci/x.sh` senza violazione in `tests/test_testguard.py`).
- ✅ Un `ci_globs` del progetto tiene il suo valore: `test_project_ci_globs_override_kept` passa dal percorso vero (`load_config_text` + `diffcheck.guard_config`).
- ✅ `tollgate_core.VERSION == "0.4.0"` (`bin/tollgate_core/__init__.py:3`) e `version` di `.claude-plugin/plugin.json` uguale; `test_version_is_0_4_0` con il commento «C3, decisione 13».
- ✅ `_GH_WRITE` (`bin/tollgate_analysis/bash.py:1303-1309`): le otto coppie del piano, nessuna in più, nessuna in meno.
- ✅ Alternativa di `gh` in `_TEXT_EFFECTS` (`bash.py:1705-1707`): `workflow\s+(?:run|enable|disable)`, `run\s+(?:rerun|cancel|delete)`, `variable\s+(?:set|delete)`, `cache\s+delete`: le stesse otto coppie.
- ✅ `_DEFAULT_EFFECTS` aggiunge `("glab",)` (`bash.py:1001-1002`).
- ✅ Le letture restano libere: `gh run list`, `gh run view 1`, `gh variable list`, `gh cache list`, `gh workflow view ci.yml` danno `None` in `effect_reason` (anche con `-R o/r`) e in `text_effect`.
- ✅ Il comportamento attraverso l'hook è provato con il laboratorio di `tests/test_check_effects.py` (`test_ci_commands_need_approval`): uscita 2 per `gh run rerun 1`, `gh workflow enable ci.yml`, `glab ci run`; uscita 0 per `gh run list`.
- ✅ `guard.py`, `workflows.py`, `profiles.py` e i workflow non sono nel diff (12 file, elenco nello stat). Nessuna operazione nuova in `apply._OPS`, nessun tipo nuovo in `events.EVENT_TYPES`. Nessun import nuovo tra gli strati.
- ✅ Decisione del controller n2: `docs/uso/comandi.md:129` dice «se mancano in un blocco di un profilo approvato, `init --update` ti dice di aggiungerle»; il resto del paragrafo è identico.
- ✅ Decisione del controller sulla voce 71: divisa in due voci (forma ammessa). La frase di `waiver <id>` è quella del piano alla lettera; `effect <id>` elenca i comandi del piano.
- ✅ `docs/uso/emergenze-e-aggiornamenti.md`: versione corrente `0.4.0`, i quattro punti del piano (proposte e negazioni con le righe di deriva, deroga sulle azioni, comandi della CI, profilo `ci` dopo la sua approvazione), `/tollgate:init --update` e `tollgate-config/0.4.0`.
- ✅ Le pagine non promettono più del codice: «ogni comando `glab` (anche una lettura come `glab ci list`)» è ciò che fa il prefisso di un solo elemento, ed è provato; «il gate di quel repo non chiede la deroga» verificato sopra; nessuna pagina dice che il gate elenca le azioni cambiate (D9 rispettata).
- ✅ Righe di storia con `0.3.0` non toccate (`carry.md`).
- ✅ Cautele: nei test solo testo dato a `effect_reason`, `text_effect` e all'hook del laboratorio; solo valore finto `PROVA-123`; nessun token, nessun nome utente o host nei file; nessun workflow nuovo; nessun file approvato toccato; oggetto del commit «tollgate C3: …».
- ✅ Scostamenti dichiarati: tutti e tre dentro il task. Citare `gh workflow run` e `gh run cancel|delete` nella voce `effect <id>` è più completo del testo del piano e resta vero (il primo era già un effetto, gli altri sono nelle coppie nuove).
- ⚠️ RED/GREEN: non rieseguiti. Il report dichiara 43 fallimenti prima e 330 verdi dopo, con il log in `task-3-red.log`; il test di tenuta verde già prima è dichiarato come tale, ed è corretto che lo sia.

### Punti di forza

- Modifica chirurgica: tre punti di `bash.py` e due valori, nient'altro. Le due liste di `gh` (argv e testo) portano le stesse coppie, e `test_text_effects_have_gh_ci_commands` usa le stesse costanti `GH_CI_WRITES`/`GH_CI_READS` di `test_gh_ci_commands_are_writes`: se una delle due liste perde una coppia, un test diventa rosso.
- `DefaultCiGlobsTest` passa dalla configurazione vera invece che da un `GuardConfig` scritto a mano: lega davvero il predefinito al comportamento di test-guard (Review Focus 5).
- La frase aggiunta alla pagina degli aggiornamenti («finché non lo fai, il gate di quel repo non chiede la deroga `ci` per le azioni») dice all'utente una conseguenza reale che il piano non chiedeva di scrivere, ed è esatta.
- Report preciso sugli scostamenti e sul limite D9.

### Rilievi

**Critical:** nessuno.

**Important:** nessuno.

**Minor:**

- m1. `tests/test_check_effects.py` (`test_ci_commands_need_approval`): l'asserzione sullo stderr cerca solo «effetto esterno», che compare per qualunque veto. Non distingue «gh in scrittura» da «effetto esterno: glab». Il motivo esatto è coperto in `tests/test_bash.py`, quindi basta così; volendo, `assertIn("gh in scrittura", …)` per i due `gh` e `assertIn("glab", …)` per il terzo.
- m2. `tests/test_bash.py` (`test_text_effects_have_gh_ci_commands`): le letture nel ripiego testuale si provano senza `-R o/r`, mentre le scritture con e senza. Una riga in più nel ciclo le pareggia.
- m3. `tests/test_testguard.py` (`DefaultCiGlobsTest.kinds_with`) e `tests/test_config.py` (`test_ci_globs_default_has_actions`): import dentro il metodo invece che in testa al file. In `test_testguard.py` ha una ragione (il file prova `tollgate_analysis` e questi sono i soli due import di `tollgate_core`), in `test_config.py` no (`load_config_text` è già importato in testa dallo stesso modulo). Rifinitura.
- m4. `docs/uso/emergenze-e-aggiornamenti.md:18`: «Il profilo verticale `ci`, dopo la sua approvazione.» è un frammento senza verbo in un elenco di frasi complete, e non dice di chi è l'approvazione. Il contenuto è imposto dal piano; la forma si può sistemare quando il Task 6 tocca la pagina (per esempio «Arriva il profilo verticale `ci`, proposto da `init` dopo la sua approvazione»).
- m5. `docs/uso/comandi.md:71-72`: la frase «Vale già dal momento in cui la digiti; la skill non lancia altro.» ora è ripetuta in due voci consecutive. Conseguenza della divisione ammessa; accettabile.

**Nota fuori dal task (nessuna gravità, per la revisione finale):** nel ripiego testuale l'alternativa di `gh` riconosce il flag globale solo nella forma `-R o/r` o `--repo o/r` (`bash.py:1705`); `--repo=o/r`, `-Ro/r` e `--hostname h` prima del sottocomando non corrispondono, mentre la via per argv li toglie (`_gh_args`, `bash.py:1347-1362`). Vale da prima per tutte le scritture di `gh` e riguarda solo le righe che `shlex` non legge; le coppie nuove ereditano lo stesso limite. Letto dal codice, non eseguito. Il piano limita il Task 3 ai tre punti, quindi non è da correggere qui.

### Valutazione

**Qualità del task:** Approvato.

**Motivo:** tutti i vincoli del piano e le decisioni del controller sono rispettati alla lettera, i test legano il predefinito e le due liste di `gh` al comportamento reale (anche attraverso l'hook), e le pagine dicono solo ciò che il codice fa. Restano cinque minori di rifinitura, nessuno che tocchi l'affidabilità.
