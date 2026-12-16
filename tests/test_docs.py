"""La documentazione d'uso resta allineata al codice e alla spec (decisione 19 di P5)."""
import re
import unittest
from unittest import mock

from tests.helpers import ROOT
from tollgate_analysis import boardview
from tollgate_checks import session
from tollgate_core import VERSION, board_cli, boardtoken, db, events, paths

SPEC = ROOT / "docs" / "superpowers" / "specs" / "2026-10-08-tollgate-nucleo-design.md"
USO = ROOT / "docs" / "uso"
DOCS = [ROOT / "README.md", *sorted(USO.glob("*.md"))]
FRONTMATTER_KEY = re.compile(r'^(?P<key>[a-z-]+):\s*(?P<value>.*)$')
BOLD_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\*\*(?P<title>.+?)\*\*")
LINK = re.compile(r"\[[^\]]*\]\((?P<target>[^)\s]+)\)")


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    out = {}
    if lines and lines[0] == "---":
        for line in lines[1:]:
            if line == "---":
                break
            m = FRONTMATTER_KEY.match(line)
            if m:
                out[m["key"]] = m["value"].strip().strip('"')
    return out


def section(text, heading_prefix):
    """Le righe dal titolo che comincia per `heading_prefix` al titolo successivo (di qualunque livello)."""
    lines, out, inside = text.splitlines(), [], False
    for line in lines:
        if line.startswith("#"):
            if inside:
                break
            inside = line.startswith(heading_prefix)
            continue
        if inside:
            out.append(line)
    return out


def normalize(title):
    """Confronto dei titoli dei limiti: senza backtick, spazi compressi, senza punteggiatura finale
    (. ; :), senza distinzione di maiuscole (le voci di 17 cominciano con la minuscola)."""
    title = title.replace("`", "")
    title = re.sub(r"\s+", " ", title).strip().rstrip(".;:").strip()
    return title.casefold()


def spec_limit_titles():
    """Le voci in grassetto di tutti gli elenchi di 1.2 (dalla rev 26 comprendono anche le due voci di 17)."""
    text = SPEC.read_text(encoding="utf-8")
    titles = set()
    for line in section(text, "### 1.2"):
        m = BOLD_ITEM.match(line)
        if m:
            titles.add(normalize(m["title"]))
    return titles


def heading_slugs(path):
    """Gli ancoraggi che GitHub dà ai titoli: minuscole, senza punteggiatura, spazi in trattini."""
    slugs = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if m:
            slug = re.sub(r"[^\w\s-]", "", m[1].replace("`", "").lower())
            slugs.add(re.sub(r"\s", "-", slug))
    return slugs


class DocsTest(unittest.TestCase):
    def test_docs_exist(self):
        names = {"installazione", "comandi", "modalita", "limiti", "emergenze-e-aggiornamenti", "eval-e-ci",
                 "gestionale", "bacheche"}
        self.assertEqual({p.stem for p in USO.glob("*.md")}, names)
        self.assertTrue((ROOT / "README.md").is_file())

    def test_every_skill_documented(self):
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertTrue(skills)
        for path in skills:
            name, meta = path.parent.name, frontmatter(path)
            with self.subTest(skill=name):
                heading = f"### `/tollgate:{name}`"
                self.assertIn(heading, comandi)
                body = "\n".join(section(comandi[comandi.index(heading):], "### `/tollgate:"))
                hint = meta.get("argument-hint")
                if hint:
                    self.assertIn(f"`{hint}`", body, "argument-hint mancante o diverso")
                else:
                    self.assertNotIn("Argomenti:", body, "la skill non ha argument-hint")
                if meta.get("disable-model-invocation") == "true":
                    self.assertIn("solo l'utente", body.casefold())
                else:
                    self.assertNotIn("solo l'utente", body.casefold(),
                                     "la skill può essere lanciata dal modello")

    def test_init_section_names_five_pattern_forms(self):
        # C3, decisione 2: la forma `root_path` (una cartella alla radice con più livelli).
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        heading = "### `/tollgate:init`"
        flat = " ".join(" ".join(section(comandi[comandi.index(heading):], heading)).split())
        for needle in ("cinque forme", "una cartella alla radice con più livelli (`.github/workflows/`)",
                       "per la cartella alla radice con più livelli scrive la cartella trovata nel repo",
                       "per il nome di un file il percorso esatto", "per l'estensione il pattern stesso"):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)
        for gone in ("quattro forme", "per le prime due", "per la terza", "per l'ultima"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, flat)

    def test_init_section_names_tollgate_negations(self):
        # C3, decisione 4: i file di tollgate non fanno nascere una proposta e le negazioni restano.
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        heading = "### `/tollgate:init`"
        flat = " ".join(" ".join(section(comandi[comandi.index(heading):], heading)).split())
        for needle in ("`init` non propone mai un profilo a partire da un file di tollgate e "
                       "aggiunge ai blocchi proposti le negazioni dei file di tollgate",
                       "da tenere anche in un blocco scritto a mano",
                       "`!.github/workflows/tollgate-*.yml`"):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)

    def test_init_section_says_only_ci_takes_workflows(self):
        # C3, Task 6: con `rules-ci` approvata i file di `.github/workflows/` e `.github/actions/`
        # accendono solo `ci` (decisione 3), e `keep_paths` lo dichiarano `security` e `ci`.
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        heading = "### `/tollgate:init`"
        flat = " ".join(" ".join(section(comandi[comandi.index(heading):], heading)).split())
        for needle in ("I file in `.github/workflows/` e `.github/actions/` accendono solo `ci`, che li "
                       "ammette; gli altri profili no", "lo fanno `security` e `ci`"):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)
        for gone in ("non accendono nessun profilo", "lo fa solo `security`"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, flat)

    def test_limits_match_spec_1_2(self):
        in_spec = spec_limit_titles()
        self.assertGreater(len(in_spec), 20, "la lettura della spec non trova le voci di 1.2")
        limiti = (USO / "limiti.md").read_text(encoding="utf-8")
        in_doc = {normalize(line[4:]) for line in limiti.splitlines() if line.startswith("### ")}
        self.assertEqual(in_doc - in_spec, set(), "voci di limiti.md che la spec non ha")
        self.assertEqual(in_spec - in_doc, set(), "voci della spec assenti da limiti.md")

    def test_no_local_paths(self):
        for path in DOCS:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("/home/", text)
                self.assertNotIn("/Users/", text)
                self.assertNotIn("MEGA", text)

    def test_relative_links_exist(self):
        checked = 0
        for path in DOCS:
            for m in LINK.finditer(path.read_text(encoding="utf-8")):
                target = m["target"]
                if re.match(r"[a-z]+:", target):
                    continue
                checked += 1
                name, _, anchor = target.partition("#")
                linked = path.parent / name if name else path
                with self.subTest(file=path.name, link=target):
                    self.assertTrue(linked.exists())
                    if anchor and linked.suffix == ".md":
                        self.assertIn(anchor, heading_slugs(linked))
        self.assertGreater(checked, 5)

    def test_boards_page(self):
        """La pagina delle bacheche (C4a, decisione 22): token, coda, comandi, cosa esce, e in chiaro che cosa
        ferma la protezione del file del token e che cosa no (decisione 10), con le difese vere."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for needle in ("board token set", "board token status", "board token check", "board token remove",
                       "board status", "board sync", "board retry", "board drain", "[board] enabled",
                       "non va mai", "0600", "`project`", "token rifiutato", "gh non autenticato", "token non sicuro",
                       "da riprovare", "non leggibile", "board-errors.log", "60 secondi",
                       "un tentativo", "nessun tentativo", "dove tollgate è attivo", "repo attivo",
                       "sessione legata", "non è una cassaforte", "gh auth login", "scope in più",
                       # S22 e un limite del filtro (m15); m6 e m7
                       "issue doppia", "/data/lavoro/x", "Tokens (classic)", "Generate new token (classic)",
                       "Non chiedere mai a Claude",
                       # C4b, decisione 2: `project` e `repo`, e la conseguenza scritta in chiaro
                       "gli scope `project` e `repo`", "accesso pieno a tutti i tuoi repo",
                       "bastano project e repo"):
            with self.subTest(needle=needle):
                self.assertTrue(needle in flat, needle)
        # Le stesse vie dei limiti provati in `tests/test_check_token_file.py` (`test_declared_limits_pass`).
        for way in ("../..", "toll*", "git/../tollgate", "BOARD-TOKEN", "collegamento", "/proc/", "PATH",
                    "python3 -c", "MCP", "cartella reale", "cartella vera", "OFF", "offuscato",
                    # I1: con la cartella di configurazione collegata, Bash passa sempre e il resto dipende
                    # dal testo del percorso
                    "da Bash passa sempre", "se il percorso del collegamento non contiene `/tollgate`"):
            with self.subTest(way=way):
                self.assertTrue(way in flat, way)
        # Le radici rifiutate dal filtro per nome, senza scrivere un percorso della macchina.
        for root in ("`home`", "`Users`", "`tmp`", "`var`", "`etc`", "`Volumes`"):
            with self.subTest(root=root):
                self.assertTrue(root in flat, root)
        gestionale = (USO / "gestionale.md").read_text(encoding="utf-8")
        for needle in ("`queue`", "`sync`", "bacheche.md"):
            with self.subTest(gestionale=needle):
                self.assertIn(needle, gestionale)
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        self.assertIn("bacheche.md", comandi)
        self.assertIn("nessuno crea né migra il DB", comandi)
        self.assertNotIn("Ogni scrittura sul file", text)
        for code in ("`symlink`", "`not_file`", "`owner`", "`mode`", "`dir`", "`dir_mode`"):
            with self.subTest(code=code):
                self.assertTrue(code in flat, code)
        # C4b-1 (Task 7): le due bacheche, quando si aggiornano, la prima volta e come spegnere (decisioni 16 e 19),
        # i limiti scritti (decisioni 4, 6, 11, 12) e le parole che `board status` e `board retry` stampano.
        for needle in ("[board] project_board", "Aspetta te", "Aspettano te", "· tollgate", "vista «Board»",
                       "rifiutate dal filtro", "ramo predefinito", "lavori già aperti", "board token remove",
                       "la prima volta", "fino al prossimo evento", "aperti prima sono chiusi",
                       # le colonne e i campi, con i nomi del codice
                       "Da fare", "In corso", "In revisione", "Fatto", "A chi tocca", "Token (migliaia)",
                       "Issue chiuse", "Fette", "Ultima attività", "`CI`",
                       # carry del Task 7: riparazione, doppioni, terminale, repo col nome utente, prima prova
                       "dopo le sue cinque", "la prima nell'ordine di GitHub", "al primo hook",
                       "non ricalcola le schede", "contiene come parola", "30 valori",
                       "tollgate lo usa solo per le bacheche",
                       # le righe di `board status` e `board retry` (`bin/tollgate_core/board_cli.py`)
                       "repo di un altro account, niente scritte: se adesso è tuo",
                       "non è abbandonata né chiusa per un repo di altri, o non esiste",
                       # giro 1 (I1): con un lavoro già aperto la riga di `tollgate.toml` non basta
                       "la riga non basta", "chiudi prima quei lavori",
                       # giro 1 (M1, M5, M7): valori letti da GitHub, titolo minuscolo, descrizioni riscritte
                       "alla prossima partenza della scheda del repo", "in minuscolo",
                       "riscrive le loro descrizioni",
                       # revisione finale, minore 34: la chiusura di un lavoro e l'effetto approvato eseguito
                       "e non si chiude un lavoro", "ne eseguono uno che hai approvato"):
            with self.subTest(c4b=needle):
                self.assertTrue(needle in flat, needle)
        for old in ("Per ora c'è solo la base", "lo verificherà C4b", "Il token serve solo per le bacheche",
                    "Stampa quattro righe ed esce", "non è abbandonata o non esiste"):
            with self.subTest(old=old):
                self.assertNotIn(old, flat)
        self.assertIn("`repo_card`", gestionale)
        self.assertIn("`foreign`", gestionale)
        self.assertIn("project_board", comandi)
        self.assertIn("solo per i lavori che partono dopo", comandi)
        # Le righe di `board status` com'è il codice (giro 1, M10): il conto al posto di `<n>`, il repo `<repo>`.
        lines = [board_cli._rejected_line("<repo>", {"a": {"codes": ["<codici>"]}, "b": {}}),
                 *board_cli._duplicate_lines({"<repo>": (2, 2)})]
        self.assertEqual(len(lines), 3)
        for line in lines:
            shown = re.sub(r"(?<=: )2 |(?<=bacheche: )2 ", "<n> ", line)
            with self.subTest(status_line=shown):
                self.assertIn(f"`{shown}`", text)
        # Le forme al singolare, com'è il codice (revisione finale, minori 33 e 34).
        singular = [(board_cli._rejected_line("<repo>", {"a": {}}), "1 scritta rifiutata dal filtro"),
                    (board_cli._duplicate_lines({"<repo>": (0, 1)})[0], "1 scheda del repo in più")]
        for line, short in singular:
            with self.subTest(singular=short):
                self.assertIn(f": {short} ", line)
                self.assertIn(f"(una sola: `{short}`)", text)

    def test_boards_page_part2(self):
        """C4b-2 (Task 15): gli avvisi (assegnazione, 2 minuti, notificatore), Telegram, più computer e
        l'allineamento, con i costi detti; via le frasi «fino a C4b-2 …» della parte 1."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for needle in ("board align", "board telegram set", "board telegram chat", "board telegram status",
                       "board telegram remove", "2 minuti", "questa macchina", "torna com'era", "avviso doppio",
                       "api.telegram.org", "rispondi solo in chat",
                       # gli avvisi: storia dell'issue, notificatore, scadenza, Esc, bacheca senza Telegram
                       "storia dell'issue", "board notify-wait", "nei prossimi 10 minuti", "entro 30 minuti",
                       "chiusa con Esc", "anche senza Telegram", "solo letture",
                       # i costi del giro di correzione del Task 13 (N1, N2)
                       "un avviso in più", "puoi perdere l'avviso",
                       # Telegram: facoltativo, chiave mai in chat, link col nome del repo, niente token, blocchi
                       "facoltativ", "Non incollare mai la chiave nella chat di Claude", "@BotFather",
                       "nome del repo", "senza il token delle bacheche", "blocchi di GitHub",
                       "non è una cassaforte", "un altro programma", "con un proxy",
                       # più computer, `Macchina` (D3: undici campi e i lavori aperti prima) e l'allineamento
                       "`Macchina`", "undici campi", "aperto prima dell'aggiornamento", "quel computer cede",
                       # giro 1 (M4, M5, M10): come si fa cedere il vecchio computer, cosa fare delle differenze,
                       # quando la riga sparisce, «nessuna differenza» e le bacheche spente per un repo di altri
                       "lancia lì `<programma> board align`", "anche se non l'aveva mai avviato",
                       "con le bacheche spente", "riapri l'issue", "chiudi il lavoro",
                       "alla chiusura del lavoro", "almeno un allineamento è riuscito", "repo di un altro account",
                       "`card_missing`", "`status_moved`", "`board_missing`", "`issue_closed`",
                       "`other_machine`", "`duplicate_board`", "sistemata", "da guardare",
                       # D1 bis: il veto di un subagente
                       "finché il coordinatore non riprende", "di norma alla fine del subagente",
                       # giro 1 (I1): la risposta solo in chat non chiude l'attesa (il wrapper non avvia Python)
                       "può partire lo stesso", "da sola non chiude l'attesa",
                       "Se il comando fermato l'ha lanciato un subagente"):
            with self.subTest(needle=needle):
                self.assertTrue(needle in flat, needle)
        for old in ("fino a C4b-2 tollgate non assegna", "si scrivono sopra la stessa scheda", "i dieci campi",
                    "Fino a C4b-2", "fino a C4b-2", "Stampa quattro righe, più"):
            with self.subTest(old=old):
                self.assertNotIn(old, flat)
        # giro 1 (I1, M7): il senso sbagliato della risposta in chat e il soggetto rovesciato del subagente
        self.assertFalse("la tua risposta chiude l'attesa" in flat, "la risposta in chat non chiude l'attesa")
        self.assertFalse("Se il comando l'ha fermato un subagente" in flat, "il subagente lancia il comando")
        gestionale = (USO / "gestionale.md").read_text(encoding="utf-8")
        for needle in ("`differences`", "`notify`", "`ended`", "`stale`", "`no_telegram`", "`assignee`",
                       "`align`", "`fixed`", "`reported`"):
            with self.subTest(gestionale=needle):
                self.assertIn(needle, gestionale)
        comandi = (USO / "comandi.md").read_text(encoding="utf-8")
        for needle in ("board align", "board telegram", "board telegram status"):
            with self.subTest(comandi=needle):
                self.assertIn(needle, comandi)
        self.assertNotIn("l'unico comando che lancia", comandi)

    def test_boards_page_lines_match_code(self):
        """Le righe nuove stampate dal codice (`board telegram status`, `board status`, `board align`, la riga
        d'avvio, il testo dell'avviso) stanno nella pagina come le scrive il codice, con `<programma>` al posto
        del programma (come fa `test_boards_page` per le righe dei rifiuti e dei doppioni)."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        program = paths.program_command(db.BIN_PATH)
        # `board telegram status` (e la riga di `board status`): ogni ramo di `_telegram_line`, con `lstat` finto.
        cases = [("present", "present", "present", None),
                 ("absent", "present", "present", None),
                 ("present", "absent", "present", None),
                 ("present", "present", "absent", None),
                 ("present", "present", "unsafe", None),
                 ("unsafe", "present", "present", "<motivo>")]
        for key, chat, token, reason in cases:
            def fake(state, spec=boardtoken.BOARD, _v={boardtoken.TG_BOT.name: (key, reason),
                                                       boardtoken.TG_CHAT.name: (chat, None),
                                                       boardtoken.BOARD.name: (token, None)}):
                return _v[spec.name]
            with mock.patch.object(boardtoken, "status", fake):
                line = board_cli._telegram_line(None).replace(program, "<programma>")
            with self.subTest(telegram=line):
                self.assertIn(f"`{line}`", text)
        self.assertIn(f"`{board_cli.TELEGRAM_ON}`", text)
        self.assertIn(board_cli.CHAT_TEST_TEXT, text)
        # Il testo dell'avviso (decisione 29), per i due motivi.
        for reason in boardview.NOTIFY_LABELS:
            line = boardview.notify_text("<proprietario>", "<repo>", "<n>", reason)
            with self.subTest(notify=reason):
                self.assertIn(f"`{line}`", text)
        # La riga d'avvio delle bacheche con gli avvisi e le differenze (`session.queue_line`).
        base = {"abandoned": 0, "state": "on", "reason": None}
        for summary, reported in (({**base, "notify": {"abandoned": 2}}, {}),
                                  ({**base, "notify": {"abandoned": 1}}, {}),
                                  ({**base, "notify": {}}, {7: ["issue_closed", "other_machine"]}),
                                  ({**base, "notify": {}}, {7: ["issue_closed"]}),
                                  ({**base, "notify": {"abandoned": 2}}, {7: ["issue_closed", "other_machine"]})):
            line = session.queue_line(summary, "<programma>", reported)
            shown = re.sub(r"(?<=: )2 |(?<=, )2 ", "<n> ", line)
            with self.subTest(session_line=shown):
                self.assertIn(f"`{shown}`", text)
        # `board status` e `board align`: le righe scritte nel codice, con i segnaposto della pagina.
        source = (ROOT / "bin" / "tollgate_core" / "board_cli.py").read_text(encoding="utf-8")
        for code, page in (
                ('f"questa macchina: {machine}"', "questa macchina: <id>"),
                ('f"avvisi Telegram non mandati: {failed}: {_board_command(\'telegram status\')}"',
                 "avvisi Telegram non mandati: <n>: <programma> board telegram status"),
                ('f"bacheche: #{issue}: {code}, da guardare"', "bacheche: #<n>: <codice>, da guardare"),
                ('what = "sistemata" if d.get("action") == "fixed" else "da guardare"',
                 "bacheche: #<n>: <codice>, sistemata"),
                ('f"bacheche: allineamento: nessuna differenza ({aligned} lavori)"',
                 "bacheche: allineamento: nessuna differenza (<n> lavori)"),
                ('"bacheche: svuotamento già in corso: le differenze arrivano con quello; rilancia "',
                 "bacheche: svuotamento già in corso: le differenze arrivano con quello; rilancia "
                 "<programma> board align fra poco"),
                ('f"bacheche: allineamento non fatto per {held} lavori: una scrittura della scheda è "',
                 "bacheche: allineamento non fatto per <n> lavori: una scrittura della scheda è ferma "
                 "(<programma> board status)")):
            with self.subTest(code=page):
                self.assertIn(code, source)
                self.assertIn(f"`{page}`", text)

    def test_boards_page_effect_wait_subagent(self):
        """D1 (scelta dell'utente del 07/12/2026, rovesciata dal Task 15): la riga del veto degli effetti in «Quando la
        scheda resta indietro» dice che con un comando fermato da un subagente l'attesa resta finché il coordinatore
        non riprende; un hook del subagente non la chiude più."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        rows = [line for line in section(text, "### Quando la scheda resta indietro")
                if line.startswith("- ") and "fermato in attesa del tuo sì" in line]
        self.assertEqual(len(rows), 1)
        row = " ".join(rows[0].split())
        for needle in ("subagente", "finché il coordinatore non riprende", "di norma alla fine del subagente",
                       "non la chiude", "rispondi solo in chat", "da sola non chiude l'attesa"):
            with self.subTest(needle=needle):
                self.assertIn(needle, row)
        for old in ("appena quel subagente fa qualcos'altro", "Un limite, fino a C4b-2"):
            with self.subTest(old=old):
                self.assertNotIn(old, row)

    def test_boards_page_final_review(self):
        """Revisione finale di C4b-2: le frasi della pagina d'uso, del passo 6 di `/tollgate:setup` e della spec dopo
        le correzioni (Q1, N1, O1, F1, F4, F6 e i minori di testo 54-57, 65-67, 71-73)."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for needle in (
                # F1: il nome dell'account e del repo escono sempre, dentro il link
                "passano sempre, dentro il link",
                # F4: un altro comando nello stesso messaggio chiude subito l'attesa del veto
                "nello stesso messaggio", "l'avviso non parte",
                # F6: `enabled = false` dopo l'inizio di un'attesa
                "non ferma l'avviso già in coda",
                # Q1: la fine di un subagente in background non chiude l'attesa
                "subagente in background",
                # O1: quando sparisce la riga degli avvisi non mandati
                "alla chiusura del suo lavoro",
                # 54: il rimedio per «non sicuri»
                "rifai i passi 2-5, che riscrivono i file",
                # 56: a Telegram vanno anche il messaggio di prova e la lettura di `board telegram chat`
                "anche il messaggio di prova",
                # 57: i nomi dei due file, come quello del token
                f"`~/.config/tollgate/{boardtoken.TG_BOT.name}`", f"`~/.config/tollgate/{boardtoken.TG_CHAT.name}`",
                # 65: una domanda chiude l'attesa del veto ma ne apre una sua
                "ne apre una sua",
                # 66: quale bacheca doppia cancellare
                "cancella quella col numero più alto",
                # 67: la condizione per un lavoro avviato con le bacheche spente
                "con le bacheche accese",
                # 73: come a `Non incollare mai la chiave`: un bot nuovo o la chiave revocata
                "creare un bot nuovo, o revocare la chiave, con @BotFather"):
            with self.subTest(needle=needle):
                self.assertTrue(needle in flat, needle)
        for old in ("non riceve avvisi (dopo tre rifiuti", "il rimedio se la chiave esce è revocarla con @BotFather",
                    "va solo il testo dell'avviso"):
            with self.subTest(old=old):
                self.assertFalse(old in flat, old)
        # 55: chi apre il DB; `set` e `remove` del token, non quelli di Telegram.
        local = " ".join(" ".join(section(text, "### Quali comandi toccano lo stato locale")).split())
        for needle in ("`board notify-wait`", "`board token set` e `board token remove` toccano solo il blocco"):
            with self.subTest(local=needle):
                self.assertTrue(needle in local, needle)
        self.assertFalse(": `set` e `remove` toccano" in local, "set e remove senza il nome del comando")
        # 54: il passo 6 di `/tollgate:setup` dà il rimedio per «non sicuri».
        setup = " ".join((ROOT / "skills" / "setup" / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertTrue("con `symlink` o `mode` `board telegram remove`" in setup, "rimedio del passo 6")
        spec = " ".join(SPEC.read_text(encoding="utf-8").split())
        for needle in ("lo avviano K1 e, al tetto di vita, il notificatore stesso",   # 71
                       "nello stesso messaggio",                                       # F4
                       "passano sempre, dentro il link"):                              # F1
            with self.subTest(spec=needle):
                self.assertTrue(needle in spec, needle)
        for old in ("il suo `align` non ha `machine`",                                 # N1
                    "un `UserPromptSubmit` con `<task-notification>` (un subagente in background che finisce)",  # Q1
                    "non riceve avvisi (dopo `MAX_REJECTED`",                          # F1
                    "da decidere nella revisione finale)",                             # O1
                    "lo avvia solo K1"):                                               # 71
            with self.subTest(spec_old=old):
                self.assertFalse(old in spec, old)

    def test_no_page_promises_project_only(self):
        """C4b, decisione 2: il token vuole `project` e `repo`. Nessuna pagina d'uso, né il passo del token di
        `/tollgate:setup`, né i messaggi di `board_cli` e del filtro del file del token promettono ancora la
        difesa del solo `project`; fa eccezione la nota datata del 30/11/2026 di `bacheche.md`, che racconta
        il passato."""
        forbidden = ("solo scope", "il solo `project`", "il solo project", "**solo** `project`", "basta project",
                     "solo `project`", "solo lo scope")
        note = "Nota del 30/11/2026"
        files = [*sorted(USO.glob("*.md")), ROOT / "skills" / "setup" / "SKILL.md",
                 ROOT / "bin" / "tollgate_core" / "board_cli.py", ROOT / "bin" / "tollgate_checks" / "token_file.py"]
        notes = 0
        for path in files:
            text = path.read_text(encoding="utf-8")
            for number, line in enumerate(text.splitlines(), 1):
                if path.name == "bacheche.md" and line.startswith(note):
                    notes += 1
                    continue
                flat = " ".join(line.split())
                for phrase in forbidden:
                    with self.subTest(file=path.name, line=number, phrase=phrase):
                        self.assertNotIn(phrase, flat)
        self.assertEqual(notes, 1, "la nota datata di bacheche.md")

    def test_update_pins_documented(self):
        text = (USO / "emergenze-e-aggiornamenti.md").read_text(encoding="utf-8")
        self.assertIn("gate/workflows/PINS", text)
        self.assertIn("init --update", text)
        self.assertTrue((ROOT / "gate" / "workflows" / "PINS").is_file())

    def test_slices_page_mentions_dependency_form(self):
        """C5, decisioni 2 e 19: le pagine delle bacheche e dei comandi dicono la forma `(dopo …)`, la regola mista e
        la numerazione 1..n; `Da fare` non è più una colonna che tollgate non usa (ci vanno le fette)."""
        for name in ("bacheche.md", "comandi.md"):
            flat = " ".join((USO / name).read_text(encoding="utf-8").split())
            for needle in ("(dopo ", "dipendono solo dalla fetta 1", "numerate da 1 a n"):
                with self.subTest(page=name, needle=needle):
                    self.assertTrue(needle in flat, needle)
        boards = " ".join((USO / "bacheche.md").read_text(encoding="utf-8").split())
        self.assertFalse("`Da fare`: tollgate non la usa" in boards, "le schede delle fette vanno in Da fare")

    def test_spec_adversary_knows_dependency_form(self):
        """C5, decisione 2: l'avversario della spec conosce la forma `(dopo …)`, la regola mista e la numerazione
        obbligatoria, che `approve spec` rifiuta se sbagliate."""
        flat = " ".join((ROOT / "agents" / "spec-adversary.md").read_text(encoding="utf-8").split())
        for needle in ("(dopo ", "dipendono solo dalla fetta 1", "dalla precedente", "numerate da 1 a n",
                       "approve spec"):
            with self.subTest(needle=needle):
                self.assertTrue(needle in flat, needle)

    def test_spec_slice_field_for_every_ready_target(self):
        """C5, decisione 7 (giro 1 della revisione del Task 12, I1): il campo `slice` del blocco vale per ogni
        bersaglio `ready`, quindi anche nella PR di una fetta k > 1 con la madre nota, non solo nella fetta 1."""
        text = SPEC.read_text(encoding="utf-8")
        block = " ".join(" ".join(section(text, "### 18.1")).split())
        self.assertNotIn("solo nella PR della fetta 1", block)
        self.assertIn("una fetta k > 1 con la madre nota (`issue` Sk", block)
        closing = " ".join(" ".join(section(text, "### 6.4")).split())
        self.assertNotIn("`ready` scrive `Closes #S1`", closing)

    def test_version_in_docs_matches(self):
        """C5 e C3, decisione 13, e D8: la frase di `emergenze-e-aggiornamenti.md` sulla versione corrente dice quella
        del plugin. Le righe «Dalla 0.2.0» di `limiti.md` sono storia e non si guardano."""
        text = " ".join((USO / "emergenze-e-aggiornamenti.md").read_text(encoding="utf-8").split())
        found = re.findall(r"La versione corrente del plugin è la `(\d+\.\d+\.\d+)`", text)
        self.assertEqual(found, [VERSION])
        self.assertEqual(VERSION, "0.4.0")
        self.assertIn("tollgate-config/0.4.0", text)

    def test_spec_event_types_match_registry(self):
        """L'elenco «Tipi:» di 18.4 nomina esattamente i tipi di `events.EVENT_TYPES`."""
        line = next(l for l in SPEC.read_text(encoding="utf-8").splitlines()
                    if l.startswith("**Tipi:**"))
        self.assertEqual(set(re.findall(r"`([a-z_]+)`", line)), set(events.EVENT_TYPES))


if __name__ == "__main__":
    unittest.main()
