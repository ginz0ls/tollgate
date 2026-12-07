# Revisione del Task 1 (C4b-1): token con `project` e `repo`, `VALIDATION` come rifiuto

Revisore: Fable. Pacchetto `a4261b0..88c4f7e` (un commit, 13 file, +146 −37). Sola lettura; nessun test rilanciato (nessun dubbio che le esecuzioni riportate non coprano).

Controlli mirati fuori dal diff, tutti su `88c4f7e` con `git grep`/`git show` (nessun file del worktree toccato):
- rischio «un testo fuori dal diff promette ancora il solo `project`»: ricerca di «solo scope», «solo `project`», «basta project», «non i repo», «solo le bacheche» in `bin/`, `docs/uso/`, `skills/`, `README.md`, `hooks/`, `templates/`. Resta solo la nota datata (`docs/uso/bacheche.md:38`);
- rischio «`VALIDATION` cambia l'esito per un chiamante»: l'unico uso di `REJECTED_GRAPHQL_TYPES` è `ghcli.classify` (`bin/tollgate_core/ghcli.py:354`), che vuole **tutti** i `type` nella lista; limite e autorizzazione vengono prima. Nessun altro lettore in `bin/`, `tests/`, `spikes/`;
- rischio «`fakegh` più gentile di GitHub»: il messaggio e il `type` di `tests/fakegh.py:753-755` coincidono parola per parola con il rapporto della sonda (`docs/verifiche/2026-11-30-c4b-sonda.md:43`, `:66`);
- evidenza della suite: `suite-task-1.log` ha `Ran 4864 … OK (skipped=16)`, `Ran 4864 … OK (skipped=14)`, `exit 0`; nessuna riga con «warning» o «unclosed».

### Aderenza

- ✅ `board_cli.REQUIRED_SCOPES = ("project", "repo")` (`bin/tollgate_core/board_cli.py:21`).
- ✅ `token check`: esce 1 se ne manca uno e dice quale (`board_cli.py:131-135`); avvisa `il token ha scope in più (<elenco>): bastano project e repo` solo per gli altri ed esce 0 (`:127-129`). Testo alla lettera della decisione 2.
- ✅ Avviso di `set` e rifiuto `fine_grained` con «con gli scope project e repo» (`board_cli.py:29`, `:96`).
- ✅ `ghcli.REJECTED_GRAPHQL_TYPES = frozenset({"NOT_FOUND", "VALIDATION"})` (`ghcli.py:70`), commento con S15 e il costo della decisione 3.
- ✅ `tests/fakegh.py`: `VALIDATION` con `C4b S15` nel commento (`:753-755`).
- ✅ Testi riscritti, con la conseguenza («accesso pieno a tutti i repo», una sola difesa vera: i permessi del file): `token_file.py:9-11`, `skills/setup/SKILL.md:22`, `bacheche.md:11`, `:23`, `:40`, `:47`, `:264-266`, `comandi.md:133`, `:139`, `:142`, `limiti.md:121` (titolo invariato).
- ✅ «solo scope» resta solo nella nota datata (`bacheche.md:38`), e il test lo impone (una e una sola nota).
- ✅ D20: `test_check_prints_scopes` e l'asserzione di `test_ghcli.py:551` sono aggiornati, non affiancati. Anche il terzo test che cambiava esito (`test_check_passes_token_only_in_child_env`) è aggiornato nello stesso spirito: scostamento dichiarato e corretto.
- ✅ Test del brief presenti tutti e sette, con i valori chiesti: `test_check_requires_project_and_repo`, `test_messages_name_both_scopes`, `test_classify_validation_rejected`, `test_fakegh_validation_like_probe`, `test_setup_skill_runs_only_token_status`, `test_no_page_promises_project_only`, `test_boards_page`.
- ✅ Parte 1: nessuna riga aggiunta parla di avvisi, Telegram, macchina o allineamento. Spec, progetto di C e piano non toccati (Task 8).
- ✅ Nessun valore di token: nei test solo `PROVA-123` già esistente e la forma a grana fine costruita a pezzi (`"github" + "_pat_x"`); nessuna asserzione nuova stampa l'ambiente.
- ✅ Commit: oggetto `tollgate C4b-1: …`, riga `Co-Authored-By: Claude Opus 5.5`.
- ✅ Strati: nessun import nuovo; `ghcli` resta senza stato.
- ⚠️ RED non verificabile dal diff: lo riporta solo l'implementatore (26 fallimenti e 1 errore). L'elenco è coerente con i test cambiati.
- ⚠️ `fakegh` non chiede ancora `repo` al token per aggiungere l'issue di un repo privato o collegare la bacheca (S6, S10): il brief limita il Task 1 a `VALIDATION` e `file-map.md:10` assegna il resto di `fakegh` al Task 4. Fuori dal perimetro, lo segnalo perché non si perda.

### Punti di forza

- Il messaggio di `check` deriva da `REQUIRED_SCOPES` (`_SCOPES_TEXT`): costante e testo non possono divergere.
- `test_check_requires_project_and_repo` prova i due versi (manca l'uno, manca l'altro) con le asserzioni negative, e l'uscita esatta del caso `gist`.
- `test_classify_validation_rejected` copre le precedenze (misto con senza `type` → `transient`, con `INSUFFICIENT_SCOPES` → `auth`, limite esaurito → `rate_limit`): fissa che `VALIDATION` non scavalca le classi più forti.
- `test_fakegh_validation_like_probe` verifica anche la forma di gh come processo (uscita 1, intestazioni, JSON) e che niente sia stato scritto.
- `test_no_page_promises_project_only` va oltre il brief (copre `token_file.py` e «basta project») e conta la nota datata.
- La nota datata dice il perché del cambio in parole semplici, e il paragrafo sul login di `gh` è stato riscritto invece che lasciato a metà.

### Rilievi

**Critical:** nessuno.

**Important:** nessuno.

**Minor:**

1. `tests/fakegh.py:485` e `:914`: le docstring dicono ancora «S15 non registrato» e «S15 non visto», mentre la sonda di C4b l'ha visto (`2026-11-30-c4b-sonda.md:43`: forma dell'uscita di gh 2.46 e messaggio di `node(id:)` per un id cancellato, con il punto finale) e `:753` nello stesso file lo cita come visto. Il file ora si contraddice. L'implementatore l'ha segnalato tra i dubbi. Correzione: aggiornare le due docstring (e il messaggio supposto di `node(id:)`) nel Task 4, che tocca `fakegh` per la sonda.
2. `tests/test_docs.py:182`: l'elenco vietato non prende le varianti senza articolo o con un altro avverbio («con solo `project`», «soltanto `project`», «solo lo scope»). Oggi non ce ne sono (controllato con `git grep`), ma la guardia è più stretta di ciò che promette il nome. Correzione: aggiungere «solo `project`» e «solo lo scope» (la prima assorbe due delle voci attuali).
3. `docs/uso/bacheche.md:11`: «Il token serve solo per le bacheche» arriva due frasi dopo «accesso pieno a tutti i tuoi repo». Vuol dire «tollgate lo usa solo per le bacheche», ma si può leggere come «può toccare solo le bacheche». Correzione: «tollgate lo usa solo per le bacheche».
4. `bin/tollgate_core/board_cli.py:133`: con entrambi gli scope assenti il messaggio è «rifiuto: manca lo scope project e manca lo scope repo: rifai…». Corretto e coperto dal test, solo un po' pesante; «mancano gli scope project e repo» sarebbe più leggibile, ma cambierebbe la stringa «manca lo scope <s>» chiesta dal brief: da lasciare com'è salvo scelta del controller.

### Valutazione

**Qualità del task:** Approvato.

**Motivo:** le due costanti, i messaggi e tutti i testi sono come li chiedono le decisioni 2 e 3 e il brief; i test esistenti che cambiavano esito sono aggiornati (D20) e quelli nuovi asseriscono il comportamento vero; `fakegh` risponde come la sonda. Restano quattro minori, nessuno blocca il Task 2.
