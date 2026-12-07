"""La documentazione d'uso resta allineata al codice e alla spec (decisione 19 di P5)."""
import re
import unittest

from tests.helpers import ROOT
from tollgate_core import board_cli, events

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
                       "la prima volta", "fino a C4b-2 tollgate non assegna: il numero conta solo le assegnazioni "
                       "fatte da te", "si scrivono sopra la stessa scheda", "fino al prossimo evento",
                       "aperti prima sono chiusi",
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

    def test_boards_page_effect_wait_subagent(self):
        """F1 della revisione finale (scelta dell'utente del 07/12/2026): la riga del veto degli effetti in «Quando la
        scheda resta indietro» dice che un subagente chiude l'attesa anche se serve ancora il sì dell'utente."""
        text = (USO / "bacheche.md").read_text(encoding="utf-8")
        rows = [line for line in section(text, "### Quando la scheda resta indietro")
                if line.startswith("- ") and "fermato in attesa del tuo sì" in line]
        self.assertEqual(len(rows), 1)
        self.assertIn("subagente", rows[0])

    def test_boards_page_part1_only(self):
        """C4b-1: le pagine d'uso non parlano della parte 2 (avvisi su Telegram, allineamento, campo `Macchina`),
        salvo le frasi «fino a C4b-2 …» della pagina delle bacheche. Il Task 15 toglie questo test."""
        for path in (USO / "bacheche.md", USO / "comandi.md", USO / "gestionale.md"):
            text = path.read_text(encoding="utf-8")
            for needle in ("telegram", "board align", "notify-wait", "board notify"):
                with self.subTest(file=path.name, needle=needle):
                    self.assertNotIn(needle, text.casefold())
            with self.subTest(file=path.name, needle="Macchina"):
                self.assertNotIn("Macchina", text)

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

    def test_spec_event_types_match_registry(self):
        """L'elenco «Tipi:» di 18.4 nomina esattamente i tipi di `events.EVENT_TYPES`."""
        line = next(l for l in SPEC.read_text(encoding="utf-8").splitlines()
                    if l.startswith("**Tipi:**"))
        self.assertEqual(set(re.findall(r"`([a-z_]+)`", line)), set(events.EVENT_TYPES))


if __name__ == "__main__":
    unittest.main()
