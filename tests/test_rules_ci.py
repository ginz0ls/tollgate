"""La skill `rules-ci` (C3, Task 4): le regole del profilo `ci`, ognuna con la sua fonte, e il
frammento `templates/profiles/ci.toml`; il rapporto delle fonti e la pagina per l'utente (Task 5);
l'approvazione dell'utente (Task 6). `rules()` è quella di `test_rules_ai`."""
import getpass
import re
import socket
import tomllib
import unittest
from pathlib import Path

from tests.helpers import ROOT, git
from tests.test_rules_ai import JUDGED, frontmatter, rules
from tests.test_rules_security import NUMBERS, as_number, choice_points, normal, voci
from tollgate_analysis import research
from tollgate_core import fragments

SKILL = ROOT / "skills" / "rules-ci" / "SKILL.md"
FRAGMENT = ROOT / "templates" / "profiles" / "ci.toml"
PAGE = ROOT / "docs" / "profili" / "ci.md"
SOURCES = ROOT / "docs" / "profili" / "verifiche" / "ci-fonti.md"
ID = re.compile(r"R-CI-\d{2}")
AREA = "ci"
# La forma delle `description` delle altre skill di area.
DESCRIPTION_END = "le caricano in automatico gli agenti dell'area ci, non serve invocarla."
RULE_LINE = re.compile(r"^R-CI-\d{2}( \[blocca\])? \S")
RULE_ID = re.compile(r"^(R-CI-\d{2})( \[blocca\])? \S")
ANY_ID = re.compile(r"R-[A-Z]+-\d{2}")
OVERLAP = "Si sovrappone a:"
# La data dell'OK dell'utente (Task 6, riga «Fermata chiusa: regole — approvate» del ledger).
APPROVED = "2026-12-16"
# Nomi utente generici (container, CI): sono parole comuni nel testo e non identificano nessuno.
GENERIC_NAMES = frozenset({"root", "user", "runner", "ubuntu", "dev", "test", "admin", "github"})

# Le fonti CC BY-SA 4.0 (Trail of Bits, `agentic-actions-auditor`): solo idee, scritte «idea di …»
# (catalogo 1, principio 7).
CC_BY_SA = re.compile(r"(?<!idea di )Trail of Bits")
# La decisione 12: le regole approvate che le regole di `ci` possono ripetere, e per ogni tema
# (cercato nella riga della regola) gli id di cui la riga «Si sovrappone a:» nomina almeno uno.
APPROVED_OVERLAPS = frozenset({"R-SECURITY-10", "R-SECURITY-12", "R-SECURITY-17", "R-INFRA-05",
                               "R-INFRA-09", "R-INFRA-12"})
OVERLAP_THEMES = {
    "segreti": (re.compile(r"\bsegret[oi]\b", re.I), {"R-SECURITY-10", "R-INFRA-05"}),
    "input non fidato": (re.compile(r"\bnon fidat[oaie]\b", re.I), {"R-SECURITY-12"}),
    "servizi in linea": (re.compile(r"\bin linea\b|\bcredenziali vere\b", re.I),
                         {"R-SECURITY-17"}),
    "immagini fissate": (re.compile(r"\bimmagin[ei]\b", re.I), {"R-INFRA-09"}),
    "pubblicazione": (re.compile(r"\bpubblicazion[ei]\b|\bpubblicare\b", re.I),
                      {"R-INFRA-12"}),
}
# La decisione 7: guard rifiuta da sé questi difetti dei workflow di GitHub; una regola che li
# nomina parla anche d'altro (GitLab, un'azione, un job).
GUARD_TERMS = re.compile(r"pull_request_target|workflow_run|write-all|primo livello")
NOT_ONLY_GUARD = re.compile(r"\b(GitLab|azione|azioni|job)\b")
# I programmi che gli agenti di `ci` non lanciano (Global Constraints): una regola non li chiede
# come riga di comando, e «Dove informarsi» non dà comandi.
FORBIDDEN = ("actionlint", "act", "gitlab-runner", "glab", "docker", "node", "npm", "npx", "pnpm",
             "yarn", "bun", "bunx", "deno")
COMMAND_SPAN = re.compile(r"`(" + "|".join(map(re.escape, FORBIDDEN)) + r") [^`]*`")
# Il nome nudo dopo un verbo che chiede di lanciarlo (anche in terza persona: le regole sono
# scritte così); «non lancia actionlint» è un divieto.
RUN_REQUEST = re.compile(r"(?<!\bnon )\b(lancia|lanciare|lanciano|esegui|eseguire|esegue|"
                         r"eseguono|avvia|avviare|fai partire)\s+`?("
                         + "|".join(map(re.escape, FORBIDDEN)) + r")\b", re.I)
# Le tre regole minime del catalogo 4 che restano a `rules-ci`, ognuna riconosciuta da parole che
# solo la sua riga ha insieme.
CATALOG_MINIMUMS = {
    "permessi espliciti e minimi": (r"\bpermessi\b", r"`permissions`", r"\bjob\b"),
    "azioni fissate a uno SHA": (r"\bSHA\b", r"`uses:`"),
    "nessun segreto in una PR da fork": (r"\bfork\b", r"\bsegreti\b"),
}

# Le decisioni 1, 3, 6, 9, 10 e il Task 4, Step 3a, alla lettera.
PATTERNS = [".github/workflows/**", ".github/actions/**", "**/.gitlab-ci.yml", "scripts/ci/**"]
ALLOW_PREFIXES = [".github/workflows/", ".github/actions/"]
CHECKLIST = ("workflow e CI: cosa ottiene dal cambio chi apre una PR, un'issue o un commento; "
             "permessi in scrittura solo nel job che li usa; azioni di terzi fissate a uno SHA; "
             "nessun dato non fidato dentro run; nessun passo di verifica spento o reso "
             "facoltativo")


def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def ci_rules() -> list[tuple[str, bool, str, str, str]]:
    return rules(skill_text(), AREA)


def overlaps(text: str) -> dict[str, set[str]]:
    """Per ogni regola con una riga «Si sovrappone a: …» (fra la regola e la successiva, o il
    titolo successivo), gli id che la riga nomina."""
    found: dict[str, set[str]] = {}
    current = None
    for line in text.split("\n"):
        if m := RULE_ID.match(line):
            current = m.group(1)
        elif line.startswith("#"):
            current = None
        elif current and line.startswith(OVERLAP):
            found[current] = set(ANY_ID.findall(line))
    return found


def section(path: Path, title: str) -> str:
    """Il testo della sezione `## <title>` o `### <title>` del file, fino al titolo successivo
    dello stesso livello o di uno più alto (un `## ` tiene dentro i suoi `### `). Senza la
    sezione il test fallisce con il suo nome."""
    text = path.read_text(encoding="utf-8")
    m = re.search(rf"^(#{{2,3}}) {re.escape(title)}\n", text, re.M)
    if m is None:
        raise AssertionError(f"manca la sezione «{title}» in {path.name}")
    body = text[m.end():]
    end = re.search(rf"^#{{2,{len(m.group(1))}}} ", body, re.M)
    return body[:end.start()] if end else body


def fragment() -> dict:
    return tomllib.loads(FRAGMENT.read_text(encoding="utf-8"))


class RulesCiTest(unittest.TestCase):
    def test_frontmatter(self):
        """Approvata dall'utente il 2026-12-16 (Task 6): `approved` dopo `version`, e gli agenti
        dell'area la caricano."""
        text = skill_text()
        fm = frontmatter(text)
        self.assertEqual(fm["name"], "rules-ci")
        self.assertTrue(fm["description"].startswith("Regole di tollgate per "))
        self.assertTrue(fm["description"].endswith(DESCRIPTION_END))
        self.assertEqual(fm["version"], "1")
        self.assertEqual(fm["approved"], APPROVED)
        self.assertEqual(list(fm), ["name", "description", "version", "approved"])
        self.assertTrue(research.enforced(text))

    def test_has_title(self):
        body = skill_text().split("\n---\n", 1)[1].lstrip("\n")
        self.assertEqual(body.split("\n", 1)[0], "# Regole ci (versione 1)")

    def test_first_section_is_prima_di_scrivere(self):
        titles = [l for l in skill_text().split("\n") if l.startswith("## ")]
        self.assertTrue(titles, "nessun titolo «## …»")
        self.assertEqual(titles[0], "## Prima di scrivere")
        for title in ("## Mentre lavori", "## Dove informarsi", "## Fonti"):
            self.assertIn(title, titles)

    def test_rule_ids_consecutive(self):
        ids = [l.split(" ")[0] for l in skill_text().split("\n") if l.startswith("R-CI-")]
        self.assertTrue(ids, "nessuna regola R-CI-NN")
        self.assertEqual(ids, [f"R-CI-{n:02d}" for n in range(1, len(ids) + 1)])
        self.assertEqual([r[0] for r in ci_rules()], ids)

    def test_area_rules_of_research_match_rules(self):
        parsed = ci_rules()
        self.assertTrue(parsed, "nessuna regola R-CI-NN")
        self.assertEqual(research.area_rules(skill_text(), AREA),
                         ({r[0] for r in parsed}, {r[0] for r in parsed if r[1]}))

    def test_every_rule_has_a_source(self):
        found = ci_rules()
        self.assertTrue(found, "nessuna regola R-CI-NN")
        for rid, _blocca, text, source, _judged in found:
            with self.subTest(rule=rid):
                self.assertTrue(text)
                self.assertTrue(source, "manca la riga «Fonte: …»")

    def test_every_rule_names_what_is_judged(self):
        found = ci_rules()
        self.assertTrue(found, "nessuna regola R-CI-NN")
        for rid, *_rest, judged in found:
            with self.subTest(rule=rid):
                self.assertTrue(JUDGED.match(f"Si giudica su: {judged}"),
                                "manca la riga «Si giudica su: diff|report|nota»")

    def test_has_report_and_diff_rules(self):
        """Gli agenti di `ci` (Task 7) nominano le regole sul report e quelle sul diff: ce n'è
        almeno una per parte. Tra quelle sul report, una `[blocca]` chiede come è stato
        controllato il workflow e che nessun workflow vero sia partito (Task 4, Step 3b)."""
        found = ci_rules()
        judged = {j for *_rest, j in found}
        self.assertIn("report", judged, "nessuna regola «Si giudica su: report»")
        self.assertIn("diff", judged, "nessuna regola «Si giudica su: diff»")
        how_checked = [rid for rid, blocca, text, _s, j in found
                       if blocca and j == "report" and "actionlint" in text
                       and re.search(r"\bworkflow ver[oi]\b", text)]
        self.assertTrue(how_checked, "manca la regola [blocca] sul report: come è stato "
                                     "controllato il workflow e nessun workflow vero partito")

    def test_blocking_rules_judged_on_diff_or_report(self):
        """Nei lavori senza passo la nota non c'è: una regola che blocca si giudica sul diff o
        sul report."""
        blocking = [r for r in ci_rules() if r[1]]
        self.assertTrue(blocking, "nessuna regola [blocca]")
        for rid, _blocca, _text, _source, judged in blocking:
            with self.subTest(rule=rid):
                self.assertIn(judged, ("diff", "report"))

    def test_blocca_lines_have_text(self):
        """Una riga `R-CI-NN [blocca]` senza testo sarebbe una regola nota ma non bloccante."""
        lines = [l for l in skill_text().split("\n") if l.startswith("R-CI-")]
        self.assertTrue(lines, "nessuna regola R-CI-NN")
        for line in lines:
            with self.subTest(line=line[:30]):
                self.assertRegex(line, RULE_LINE)
        self.assertEqual(len(lines), len(ci_rules()))

    def test_at_most_150_lines(self):
        self.assertLessEqual(len(skill_text().split("\n")), 150)

    def test_cc_by_sa_sources_are_ideas_only(self):
        """Da Trail of Bits (CC BY-SA 4.0) solo idee, citate «idea di Trail of Bits …»; il tema
        del testo non fidato nel prompt di un agente di IA (decisione 7) ne cita almeno una."""
        sources = [(rid, source) for rid, _b, _t, source, _j in ci_rules()]
        self.assertTrue(sources, "nessuna regola R-CI-NN")
        for rid, source in sources:
            with self.subTest(rule=rid):
                self.assertEqual(CC_BY_SA.findall(source), [],
                                 "una fonte Trail of Bits non scritta «idea di …»")
                if "agentic-actions-auditor" in source:
                    self.assertIn("idea di Trail of Bits", source)
        self.assertIn("idea di Trail of Bits", " ".join(source for _rid, source in sources))

    def test_where_to_look_names_skills(self):
        """`ci-cd-and-automation` si nomina «se installata»; nessun comando da lanciare."""
        informarsi = section(SKILL, "Dove informarsi")
        self.assertTrue(informarsi.strip(), "la sezione «## Dove informarsi» è vuota")
        lines = [l for l in informarsi.split("\n") if "ci-cd-and-automation" in l]
        self.assertTrue(lines, "«Dove informarsi» non nomina `ci-cd-and-automation`")
        for line in lines:
            with self.subTest(line=line[:40]):
                self.assertIn("se installata", line)
        self.assertNotIn("```", informarsi, "un blocco di codice in «Dove informarsi»")
        self.assertEqual(COMMAND_SPAN.findall(informarsi), [],
                         "una riga di comando in «Dove informarsi»")

    def test_no_rule_asks_to_run_forbidden_programs(self):
        """Gli agenti di `ci` non lanciano actionlint, act, gitlab-runner, glab, docker né i
        lanciatori di pacchetti (Global Constraints, decisione 9): nessuna riga di comando di
        quei programmi nella skill, né il loro nome dopo «lancia», «esegue», «avvia», «fai
        partire» e le altre forme di `RUN_REQUEST`."""
        self.assertEqual(COMMAND_SPAN.findall(skill_text()), [])
        self.assertEqual(RUN_REQUEST.findall(skill_text()), [])

    def test_overlaps_name_approved_rules(self):
        """Ogni regola su segreti, input non fidato, servizi in linea, immagini fissate o
        pubblicazione dice con quale regola approvata si sovrappone (decisione 12); ogni id
        nominato è uno di quella decisione ed esiste nella skill approvata dell'area."""
        text = skill_text()
        found = overlaps(text)
        named = set().union(*found.values()) if found else set()
        self.assertTrue(named, "nessuna riga «Si sovrappone a:»")
        self.assertLessEqual(named, APPROVED_OVERLAPS)
        for rid, _b, rule_text, _s, _j in ci_rules():
            for theme, (needle, ids) in OVERLAP_THEMES.items():
                if needle.search(rule_text):
                    with self.subTest(rule=rid, theme=theme):
                        self.assertTrue(found.get(rid, set()) & ids,
                                        f"manca «{OVERLAP}» con uno di {sorted(ids)}")
        for other in sorted(named):
            with self.subTest(other=other):
                area = other.split("-")[1].lower()
                approved = (ROOT / "skills" / f"rules-{area}" / "SKILL.md").read_text(
                    encoding="utf-8")
                self.assertTrue(research.enforced(approved))
                self.assertTrue(re.search(rf"^{other}( \[blocca\])? \S", approved, re.M),
                                "id non trovato nella skill approvata")

    def test_no_rule_restates_guard(self):
        """guard rifiuta da sé, sui workflow di GitHub, `pull_request_target`, `workflow_run`,
        `write-all` e la mancanza di `permissions` di primo livello (decisione 7): una regola che
        nomina questi termini parla anche di GitLab, di un'azione o di un job."""
        for rid, _b, rule_text, _s, _j in ci_rules():
            if GUARD_TERMS.search(rule_text):
                with self.subTest(rule=rid):
                    self.assertTrue(NOT_ONLY_GUARD.search(rule_text),
                                    "ripete un rifiuto di guard sui soli workflow di GitHub")

    def test_rules_cover_catalog_minimums(self):
        """Le tre regole minime del catalogo 4 che restano a `rules-ci`; la quarta
        (`pull_request_target` con checkout) resta a guard (decisione 17). Ognuna è una regola
        sola, `[blocca]` e giudicata sul diff."""
        found = ci_rules()
        self.assertTrue(found, "nessuna regola R-CI-NN")
        for minimum, needles in CATALOG_MINIMUMS.items():
            with self.subTest(minimum=minimum):
                hits = [(rid, blocca, judged) for rid, blocca, text, _s, judged in found
                        if all(re.search(n, text) for n in needles)]
                self.assertEqual(len(hits), 1, f"regole trovate: {[h[0] for h in hits]}")
                (_rid, blocca, judged), = hits
                self.assertTrue(blocca, "la regola minima non è [blocca]")
                self.assertEqual(judged, "diff")

    def test_fragment_matches_decisions(self):
        data = fragment()
        self.assertEqual(set(data), {"profile", "detect"})
        profile = data["profile"]
        self.assertEqual(profile["kind"], "vertical")
        self.assertEqual(profile["min_level"], "L2")
        self.assertEqual(profile["paths"], PATTERNS)
        self.assertEqual(profile["skills"], [])
        self.assertEqual(profile["reviewer_skills"], [])
        self.assertEqual(profile["commands"], {})
        self.assertEqual(profile["dod"], [])
        self.assertEqual(profile["agent"], "tollgate:implementer-ci")
        self.assertEqual(profile["reviewer"], "tollgate:reviewer-ci")
        self.assertEqual(profile["final_specialist"], "tollgate:final-security")
        self.assertEqual(profile["checklist"], CHECKLIST)
        for key in ("rules", "blocking_rules", "cross"):
            self.assertNotIn(key, profile)
        detect = data["detect"]
        self.assertEqual(set(detect), {"allow_prefixes", "keep_paths"})
        self.assertEqual(detect["allow_prefixes"], ALLOW_PREFIXES)
        self.assertIs(detect["keep_paths"], True)

    def test_fragment_loads_through_the_loader(self):
        (found,) = [f for f in fragments.load(ROOT) if f.area == AREA]
        self.assertEqual(found.source, FRAGMENT)
        self.assertEqual(found.skill_path, SKILL)
        self.assertEqual(found.detect, ())
        self.assertEqual(found.exclude, ())
        self.assertIs(found.keep_paths, True)
        self.assertEqual(found.allow_prefixes, tuple(ALLOW_PREFIXES))
        self.assertEqual(
            found.patterns,
            (fragments.Pattern("root_path", ".github/workflows"),
             fragments.Pattern("root_path", ".github/actions"),
             fragments.Pattern("name", ".gitlab-ci.yml"),
             fragments.Pattern("root_path", "scripts/ci")))

    def test_skill_has_no_private_data(self):
        """Né percorsi della home, né il nome utente o l'host di chi lancia il test (come parola
        intera, se lunghi almeno 4 caratteri e non generici), né forme di token o di chiave. Il
        valore non si stampa mai: le asserzioni guardano `is None`, non l'oggetto `Match`."""
        secrets = []
        try:
            secrets.append(getpass.getuser())
        except (OSError, KeyError):
            pass
        secrets.append(socket.gethostname())
        # Le forme dei token si scrivono a pezzi: nessun letterale con la forma di un token.
        tokens = re.compile("sk-" + "ant|gh" + "p_|github" + "_pat_|gh" + "s_|eyJ[A-Za-z0-9_-]{10,}"
                            "|-----" + "BEGIN")
        text = skill_text()
        self.assertFalse("/home/" in text, "un percorso della home compare nel testo")
        for secret in secrets:
            if len(secret) >= 4 and secret.lower() not in GENERIC_NAMES:
                self.assertTrue(re.search(rf"\b{re.escape(secret)}\b", text, re.I) is None,
                                "il nome utente o l'host compare nel testo")
        self.assertTrue(tokens.search(text) is None,
                        "una forma di token o di chiave compare nel testo")

    def test_real_repo_workflows_unchanged(self):
        """Nessun workflow nuovo alla radice del repo di tollgate (Review Focus 4): gli esempi
        stanno in stringhe dei test o sotto `spikes/c3/flow/`."""
        self.assertEqual(git(ROOT, "ls-files", ".github/workflows").split("\n"),
                         [".github/workflows/ci.yml"])


# Le sezioni del rapporto delle fonti (Interfaces del Task 5): `ci` non ha marcatori di contenuto.
REPORT_SECTIONS = ("Regole e fonti", "Pattern dei percorsi", "Parti dichiarate «scelta nostra»",
                   "Regole tolte dalla verifica")
# La voce con esito `no` alla prima verifica (Step 1, `task-5-fonti.md`): il lockfile di R-CI-04,
# che la regola faceva valere come fissaggio anche per un workflow che non aderisce al lockfile.
# Due correzioni ammesse (decisione del controller): la condizione «se il workflow … aderisce»
# nel testo della regola, con la voce di nuovo `ok`; oppure l'eccezione tolta, e la voce con lei.
REMOVED_SOURCE = ("R-CI-04", "workflow-dependency-lockfiles")
# Il ramo della condizione scatta quando la regola fa valere il lockfile come fissaggio, con
# qualunque nome (`actions.lock`, «il lockfile delle azioni»), nella stessa frase: la chiude un punto
# seguito da uno spazio, qualunque cosa venga dopo (minore s1 del Task 6); quello di `actions.lock`
# (senza spazio dopo) e quello di un'abbreviazione («v. sopra», «es.», «cfr.», «ecc.») no.
_ABBREVIATION_DOT = r"(?:(?<=\bv)|(?<=\bes)|(?<=\bcfr)|(?<=\becc))\."
_SAME_SENTENCE = rf"(?:[^.]|\.(?!\s)|{_ABBREVIATION_DOT})*?"
LOCKFILE_EXCEPTION = re.compile(rf"(?:lockfile|actions\.lock){_SAME_SENTENCE}vale come fissat"
                                rf"|vale come fissat{_SAME_SENTENCE}(?:lockfile|actions\.lock)")
LOCKFILE_CONDITION = re.compile(r"\baderisc[eo]\b")
# Un id di una regola approvata di un'altra area.
APPROVED_ID = re.compile(r"R-(?!CI-)[A-Z]+-\d{2}")
# Le celle «Fonte» del rapporto che non sono di terzi: il progetto, il catalogo, la spec, il piano.
OUR_SOURCES = ("progetto di", "catalogo", "spec del nucleo", "decisione")
# I termini che la pagina spiega in grassetto: gli otto del piano (Step 2) e quelli delle pagine
# approvate che la pagina usa.
TERMS = ("**Workflow**", "**Azione**", "**Job**", "**Permessi del token**", "**SHA**", "**Fork**",
         "**Deroga**", "**Specialista finale**", "**Profilo**", "**Livello L2**",
         "**Percorso esatto**", "**`dod`**")
# I casi della tabella delle precedenze (decisione 5) che «Da decidere tu» nomina (Step 3). Un
# intervallo come «K12-K15» vale per ogni caso che contiene.
CHOICE_CASES = ("K7", "K9", "K12", "K13", "K14", "K15", "K25", "K26", "K28", "K30", "K31", "K34",
                "K35", "K41", "K42", "P36")
# Gli altri punti di «Da decidere tu» (Step 3 e decisioni del controller), cercati punto per punto
# come in `test_rules_security`: un punto vale se il suo titolo in grassetto ha tutte le parole
# della seconda colonna e il punto intero tutte quelle della terza.
CHOICE_POINTS = (
    ("`.github/actions/**` aggiunto al catalogo (decisione 1)", ("`.github/actions/**`",),
     ("catalogo",)),
    ("`.gitlab-ci.yml` proposto anche annidato (K9, K41)", ("`.gitlab-ci.yml`",), ("annidat",)),
    ("la regola minima su `pull_request_target` lasciata a guard (decisione 17)",
     ("`pull_request_target`",), ("guard", "checkout")),
    ("i file di CI fuori della decisione 1 e come aggiungerli", (),
     ("`.circleci/`", "`Jenkinsfile`", "`bitbucket-pipelines.yml`", "`[profiles.ci] paths`")),
    ("un `.sql` sotto `scripts/ci/` resta a `ci` (K14)", (), ("K14", "`.sql`", "`scripts/ci/")),
    ("un `.css` sotto `.github/actions/` passa da `frontend` a `ci` (P36)", (),
     ("P36", "`.css`", "`frontend`", "punto 13")),
    ("`scripts/ci/**` e `.gitlab-ci.yml` fuori dalla deroga `ci` (decisione 8)", ("deroga",),
     ("`scripts/ci/", "`.gitlab-ci.yml`", "`ci_globs`")),
    ("`reviewer-ci` senza `rules-security` (decisione 11)", ("`reviewer-ci`",),
     ("`rules-security`",)),
    ("`dod` vuoto (decisione 9)", ("`dod`",), ()),
    ("R-CI-13: l'avvio a mano e il divieto di ogni segreto (minore p1), con il costo del Ruling",
     ("R-CI-13",), ("avvio a mano", "repository privato", "regola 17")),
)
# Il punto che nomina le regole con «scelta nostra» nella `Fonte:`, e i fatti che nessuna copia
# conferma e che stanno sotto una «scelta nostra» (decisione del controller).
OUR_CHOICES_TITLE = "scelta nostra"
OUR_CHOICES_FACTS = ("`container:`", "`services:`", "`when: manual`", "pipefail")
# Il punto su `.github/actions/**`: la scelta che cambia, il punto 5 della pagina approvata di
# `infra` (decisione 1).
INFRA_CHOICE = ("`infra`", "punto 5", "Hai deciso di tenere così")
# Le sovrapposizioni con lo stesso tema e un difetto diverso (verifica delle fonti, righe `no`):
# la pagina lo dice nella colonna della differenza.
DIFFERENT_DEFECT = ("R-CI-13", "R-CI-17")
# Nel loro punto di «Da decidere tu» la domanda non è «tenerla o toglierla» (decisione del
# controller): toglierle lascerebbe scoperto il loro difetto.
NOT_KEEP_OR_DROP = ("«tenerla o toglierla»", "toglierla lascerebbe")
# Il rinvio (decisione 16): cosa va su `main` e cosa resta sul ramo.
RINVIO_NEEDLES = ("`main`", "`c3-profilo-ci`", "`c3-parziale`", "i Task 1, 2 e 3", "0.4.0",
                  "deroga", "non vanno su `main`")
# I rifiuti di guard della decisione 7, nell'ordine: un elemento di elenco ciascuno.
GUARD_REFUSALS = (
    ("`permissions` di primo livello mancante", ("`permissions`", "primo livello")),
    ("`write-all`", ("`write-all`",)),
    ("`statuses` o `checks` in scrittura", ("`statuses`", "`checks`")),
    ("`pull_request_target`", ("`pull_request_target`",)),
    ("`workflow_run`", ("`workflow_run`",)),
    ("ancore, alias, tag e tabulazioni", ("ancore", "alias", "tag", "tabulazioni")),
)
GUARD_LIMIT = "guard non guarda le azioni, `.gitlab-ci.yml` né `scripts/ci/`"
# I comandi della CI che chiedono il permesso (decisione 19, rilievo I1 della revisione del Task 5):
# un elenco, non «ogni comando»; `glab` è fermato per intero. Un commento e il push restano fuori.
CI_COMMANDS_TITLE = "I comandi che muovono la CI chiedono il permesso"
EVERY_COMMAND = re.compile(r"\bogni comando\b(?! di `glab`)", re.I)
NOT_STOPPED = ("`gh pr comment`", "push")
# Una promessa più larga del codice su `gh api` (rilievo I2 della revisione del Task 6).
NOT_A_READ = re.compile(r"che non (sono|è) una lettura", re.I)
# Il `dod` dato come esempio (decisione 9).
DOD_EXAMPLE = ('commands = { actionlint = "actionlint" }', 'dod = ["actionlint"]')
# Le negazioni della decisione 4, da tenere in un blocco scritto a mano.
NEGATIONS = ("`!.github/workflows/tollgate-*.yml`", "`!.github/actions/tollgate-*/**`")
PIPE = re.compile(r"(?<!\\)\|")
# Il testo della proposta di ognuno dei ventiquattro punti, come nel Task 5: l'utente li ha
# approvati tutti il 2026-12-16 (copiato da `task-5-proposte.md`, che non sta nel repo).
PROPOSALS = (
    "aggiungerla. Se preferisci la scelta di prima, togli `.github/actions/**` dal blocco prima di copiarlo: le azioni tornano senza profilo.",
    "lasciare così. Il percorso lo vedi nella PR di `init` e lo togli se non è una pipeline vera.",
    "lasciare così. È una cartella che GitHub riserva ai workflow, e un file lì dentro che non lo è resta un caso raro.",
    "lasciarla a guard.",
    "lasciarli fuori per ora. Chi ne ha li aggiunge a mano a `[profiles.ci] paths` nel `tollgate.toml`, e si riprendono alla prossima revisione delle regole.",
    "lasciare così.",
    "lasciare così. Chi tiene lì delle migrazioni vere le sposta in una cartella di `database`.",
    "lasciare così; segue dal punto 1.",
    "lasciare così. Chi li vuole sotto deroga li aggiunge a `ci_globs` nel `tollgate.toml`.",
    "lasciare così.",
    "lasciarlo vuoto, come negli altri profili.",
    "chiedere sempre lo SHA, che è giusto in ogni caso. Se usi il lockfile dimmelo: si rilegge la pagina di GitHub e si aggiunge l'eccezione con la sua condizione.",
    "tenerla così.",
    "tenerla così, e in un repository privato lasciare spente le opzioni che mandano segreti o token in scrittura ai fork. Se la vuoi più larga, la prima cosa da togliere è l'avvio a mano; se la vuoi estesa a `pull_request` e a GitLab, dimmelo.",
    "tenerla. Con il solo `ci` acceso nessuno ha caricate le regole di `security`, e questa è la regola che ferma l'errore più comune dei workflow.",
    "tenerla.",
    "tenerla; senza, un workflow non avrebbe nessuna regola sui segreti in chiaro.",
    "tenerla nella tabella, con la dicitura «difetto diverso».",
    "tenerla.",
    "tenerla nella tabella, con la dicitura «difetto diverso».",
    "tenerla.",
    "tenerla, come in ogni area.",
    "tenere questa divisione. Puoi spostare ogni regola dicendomi il numero.",
    "tenerle tutte.",
)


def table(text: str) -> tuple[list[str], list[list[str]]]:
    r"""L'intestazione e le righe di dati delle tabelle di `text`. Come `table_rows` di
    `test_rules_base`, ma una barra scritta `\|` dentro una cella (`|| true`, `curl | bash`) non
    divide la cella e torna `|`."""
    rows = []
    for line in text.split("\n"):
        if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", line):
            cells = PIPE.split(line.strip())[1:-1]
            rows.append([c.strip().replace("\\|", "|") for c in cells])
    return (rows[0], rows[1:]) if rows else ([], [])


def table_rows(text: str) -> list[list[str]]:
    return table(text)[1]


def cases_named(text: str) -> set[str]:
    """I casi «K<N>» e «P<N>» nominati nel testo, con gli intervalli «K12-K15» espansi."""
    found = set(re.findall(r"\b[KP]\d+\b", text))
    for prefix, first, last in re.findall(r"\b([KP])(\d+)\s*[-–]\s*\1(\d+)\b", text):
        found.update(f"{prefix}{n}" for n in range(int(first), int(last) + 1))
    return found


class RulesCiPageTest(unittest.TestCase):
    """Il rapporto delle fonti e la pagina per l'utente (C3, Task 5), sul modello di
    `RulesSecurityPageTest`: «Da decidere tu», «Come rispondere» e il rinvio valgono finché la
    skill non ha `approved`; dopo l'approvazione (Task 6) «Da decidere tu» diventa «Cosa hai
    deciso». Si cercano gli id e i nomi, non le frasi; conteggi ed elenchi vengono dalla skill e
    dal frammento."""

    def skill_ids(self) -> list[str]:
        return [r[0] for r in ci_rules()]

    def skip_if_approved(self):
        if "approved" in frontmatter(skill_text()):
            self.skipTest("la skill è approvata: la pagina non è più una proposta")

    def page_text(self) -> str:
        return normal(PAGE.read_text(encoding="utf-8"))

    def rule_rows(self) -> list[dict[str, str]]:
        """Le righe della tabella delle regole (sezione «Le regole»), per nome di colonna."""
        header, rows = table(section(PAGE, "Le regole"))
        for column in ("N.", "In parole semplici", "Blocca?", "Si giudica su", "Da dove viene"):
            self.assertIn(column, header, "manca una colonna della tabella delle regole")
        found = [dict(zip(header, cells)) for cells in rows if ID.search(cells[0])]
        self.assertTrue(found, "la tabella delle regole è vuota")
        return found

    def test_sources_report_covers_every_rule(self):
        """Il rapporto ha le sue quattro sezioni. Per ogni voce di una `Fonte:` (tolte le parti
        nostre, con le voci unite da « e » prese come distinte) la tabella «Regole e fonti» ha
        una riga `ok` di quella regola la cui cella «Fonte» la contiene, e ogni riga `ok` ha come
        «Fonte» una voce di oggi della sua regola (i due versi, come per i pattern); ogni regola
        con «scelta nostra» nella `Fonte:` sta tra le parti dichiarate «scelta nostra»."""
        for title in REPORT_SECTIONS:
            with self.subTest(section=title):
                section(SOURCES, title)     # senza la sezione fallisce con il suo nome
        rows = table_rows(section(SOURCES, "Regole e fonti"))
        self.assertTrue(rows, "la tabella «Regole e fonti» è vuota")
        named = set()
        for cells in rows:
            self.assertIn(cells[-1], ("ok", "no"), "l'esito è `ok` o `no`, senza altro testo")
            named.update(ID.findall(cells[0]))
        self.assertEqual(named - set(self.skill_ids()), set())
        found_rules = ci_rules()
        self.assertTrue(found_rules, "nessuna regola R-CI-NN")
        for rid, _b, _t, source, _j in found_rules:
            found = voci(source)
            self.assertTrue(found, rid)
            for voce in found:
                with self.subTest(rule=rid, voce=voce[:50]):
                    self.assertTrue(
                        any(c[0] == rid and c[-1] == "ok" and voce in normal(c[1])
                            for c in rows),
                        "nessuna riga `ok` del rapporto per questa voce")
        today = {rid: voci(source) for rid, _b, _t, source, _j in found_rules}
        for cells in rows:
            if cells[-1] == "ok":
                with self.subTest(row=cells[0], source=cells[1][:50]):
                    self.assertTrue(normal(cells[1]) in today[cells[0]],
                                    "una riga `ok` non è una voce di oggi della regola")
        ours = section(SOURCES, "Parti dichiarate «scelta nostra»")
        for rid, _b, _t, source, _j in found_rules:
            if "scelta nostra" in source:
                with self.subTest(rule=rid):
                    self.assertTrue(rid in ours, "manca tra le parti dichiarate «scelta nostra»")

    def test_lockfile_exception_stays_in_one_sentence(self):
        """Minore s1 del giro 1 del Task 6: la frase si chiude a un punto seguito da uno spazio,
        qualunque cosa venga dopo (una maiuscola, un accento grave, una virgoletta, una cifra, una
        minuscola); non la chiudono il punto di `actions.lock` né quello di un'abbreviazione."""
        same = ("nel lockfile (v. sopra) vale come fissata",
                "nel lockfile (v. Sopra) vale come fissata",
                "il riferimento in `actions.lock` vale come fissato",
                "vale come fissata anche con il lockfile delle azioni")
        split = ("il lockfile esiste. Un'azione vale come fissata",
                 "Il progetto ha un lockfile. `uses:` con un tag vale come fissato",
                 "c'è il lockfile. 40 caratteri: così vale come fissata",
                 "c'è il lockfile. «Un'azione» vale come fissata",
                 "c'è il lockfile. \"Un'azione\" vale come fissata",
                 "c'è il lockfile. poi un'azione vale come fissata")
        for text in same:
            with self.subTest(text=text):
                self.assertTrue(LOCKFILE_EXCEPTION.search(text))
        for text in split:
            with self.subTest(text=text):
                self.assertFalse(LOCKFILE_EXCEPTION.search(text))

    def test_removed_sources_are_not_in_the_skill(self):
        """Il rapporto ha la sola riga `no` della prima verifica, quella del lockfile di R-CI-04,
        e la regola ha ancora una riga `ok`. Se R-CI-04 fa ancora valere il lockfile come
        fissaggio, lo fa con la condizione dell'adesione e la voce del lockfile ha di nuovo una
        riga `ok`; altrimenti la `Fonte:` non porta più la voce uscita."""
        found = {r[0]: r for r in ci_rules()}
        rows = table_rows(section(SOURCES, "Regole e fonti"))
        removed = [c for c in rows if c[-1] == "no"]
        rid, words = REMOVED_SOURCE
        self.assertEqual([c[0] for c in removed], [rid])
        self.assertTrue(rid in found, "R-CI-04 non è più nella skill")
        (cells,) = removed
        self.assertTrue(words in cells[1], "la riga `no` non è la voce del lockfile")
        self.assertTrue(any(c[0] == rid and c[-1] == "ok" for c in rows),
                        "la regola non ha più una fonte ok")
        _rid, _b, text, source, _j = found[rid]
        if LOCKFILE_EXCEPTION.search(text):
            self.assertTrue(LOCKFILE_CONDITION.search(text),
                            "il lockfile vale come fissaggio senza la condizione dell'adesione")
            self.assertTrue(any(c[0] == rid and c[-1] == "ok" and words in c[1] for c in rows),
                            "la voce del lockfile non ha una riga `ok` dopo la correzione")
        else:
            self.assertFalse(normal(cells[1]) in normal(source),
                             "la skill porta ancora la voce uscita")

    def test_path_patterns_verified(self):
        """Ogni pattern del frammento ha una riga `ok`, e nessuna riga `ok` è di un pattern che
        il frammento non ha più. Una riga `ok` in più verifica `allow_prefixes`, con i due
        prefissi del frammento."""
        rows = table_rows(section(SOURCES, "Pattern dei percorsi"))
        self.assertTrue(rows, "la tabella «Pattern dei percorsi» è vuota")
        ok, prefixes = set(), []
        for cells in rows:
            m = re.fullmatch(r"`(.+)`", cells[0])
            self.assertIsNotNone(m, cells[0])
            self.assertIn(cells[-1], ("ok", "no"))
            if m.group(1).startswith("allow_prefixes"):
                prefixes.append(cells)
            elif cells[-1] == "ok":
                ok.add(m.group(1))
        paths = set(fragment()["profile"]["paths"])
        self.assertTrue(paths)
        self.assertEqual(paths - ok, set())
        self.assertEqual(ok - paths, set(), "il rapporto verifica un pattern che non c'è più")
        self.assertEqual(len(prefixes), 1, "manca la riga di `allow_prefixes`")
        self.assertEqual(prefixes[0][-1], "ok")
        for prefix in fragment()["detect"]["allow_prefixes"]:
            with self.subTest(prefix=prefix):
                self.assertTrue(f'"{prefix}"' in prefixes[0][0], "manca un prefisso")

    def test_no_long_quotations(self):
        """La skill non porta citazioni tra «» di più di dodici parole. Nel rapporto e nella
        pagina ogni citazione tra «» sta su una riga e non supera trenta parole. La pagina non
        riporta nessuna citazione di più di dieci parole che il rapporto prende da una fonte di
        terzi (una riga la cui cella «Fonte» non è il progetto, il catalogo, la spec o il
        piano)."""
        for line in skill_text().split("\n"):
            for quoted in re.findall(r"«([^»]*)»", line):
                with self.subTest(file="SKILL.md", quoted=quoted[:40]):
                    self.assertLessEqual(len(quoted.split()), 12)
        for path in (SOURCES, PAGE):
            found = re.findall(r"«([^»]*)»", path.read_text(encoding="utf-8"))
            self.assertTrue(found, "nessuna citazione tra «»")
            for quoted in found:
                with self.subTest(file=path.name, quoted=quoted[:40]):
                    self.assertNotIn("\n", quoted)
                    self.assertLessEqual(len(quoted.split()), 30)
        third = []
        for title in ("Regole e fonti", "Pattern dei percorsi"):
            for cells in table_rows(section(SOURCES, title)):
                if len(cells) > 3 and not cells[1].startswith(OUR_SOURCES):
                    third.extend(q for q in re.findall(r"«([^»]*)»", "|".join(cells[2:-1]))
                                 if len(q.split()) > 10)
        self.assertTrue(third, "nessuna citazione lunga di terzi nel rapporto")
        page = self.page_text().lower()
        for quoted in third:
            with self.subTest(quoted=quoted[:40]):
                self.assertFalse(normal(quoted).lower() in page,
                                 "la pagina riporta una citazione di una fonte di terzi")

    def test_page_lists_every_rule(self):
        """La tabella di «Le regole» ha una riga per regola, nell'ordine, e la cella «N.» è
        «<numero> (R-CI-<numero>)». La riga della regola 3 dice che vale su tutto il workflow
        aggiunto o cambiato (minore m6 del Task 4)."""
        rows = self.rule_rows()
        ids = [ID.search(row["N."]).group(0) for row in rows]
        self.assertEqual(ids, self.skill_ids())
        for row in rows:
            with self.subTest(cell=row["N."]):
                m = re.fullmatch(r"(\d+) \(R-CI-(\d{2})\)", row["N."])
                self.assertIsNotNone(m)
                self.assertEqual(int(m.group(1)), int(m.group(2)))
        (third,) = [row for row in rows if "R-CI-03" in row["N."]]
        self.assertTrue("tutto il workflow" in third["In parole semplici"],
                        "la regola 3 non dice che vale su tutto il workflow")

    def test_page_blocca_matches_skill(self):
        blocca = {r[0]: r[1] for r in ci_rules()}
        self.assertTrue(blocca, "nessuna regola R-CI-NN")
        seen = {}
        for row in self.rule_rows():
            self.assertIn(row["Blocca?"].lower(), ("sì", "no"))
            seen[ID.search(row["N."]).group(0)] = row["Blocca?"].lower() == "sì"
        self.assertEqual(seen, blocca)

    def test_page_judged_on_matches_skill(self):
        words = {"diff": "il diff", "report": "il report", "nota": "la nota"}
        expected = {r[0]: words[r[4]] for r in ci_rules()}
        self.assertTrue(expected, "nessuna regola R-CI-NN")
        seen = {ID.search(row["N."]).group(0): row["Si giudica su"] for row in self.rule_rows()}
        self.assertEqual(seen, expected)

    def test_page_explains_what_changes(self):
        """Come si accende («Quando si accende»); nella sezione «Cosa cambia nei tuoi
        progetti»: L2 e lo specialista `final-security`; la deroga `ci` sui workflow e sulle
        azioni, con `/tollgate:approve waiver` e `ci_globs`; guard; `dod` vuoto con l'esempio di
        actionlint, `allow_no_tests` e `unverified-tests`; i file di tollgate fuori dalle
        proposte e le negazioni da tenere in un blocco scritto a mano; i comandi della CI che
        chiedono il permesso; gli agenti nello stesso ramo dopo l'approvazione; `init --update`
        e la versione 0.4.0. La pagina non dice che il gate elenca le azioni cambiate (D9)."""
        self.assertTrue(re.search(r"`/tollgate:init`[^.]*propone[^.]*\btu copi\b",
                                  normal(section(PAGE, "Quando si accende"))),
                        "manca «init propone, tu copi» in «Quando si accende»")
        text = normal(section(PAGE, "Cosa cambia nei tuoi progetti"))
        checks = (
            (r"lavoro[^.]*\bL2\b[^.]*spec[^.]*piano", "manca il passaggio a L2 con spec e piano"),
            (r"specialista finale[^.]*\bL2\b|\bL2\b[^.]*specialista finale",
             "manca lo specialista finale in L2"),
            (r"deroga[^.]*azion|azion[^.]*deroga", "manca la deroga `ci` sulle azioni"),
            (r"deroga[^.]*workflow|workflow[^.]*deroga", "manca la deroga `ci` sui workflow"),
            (r"\bguard\b", "manca guard"),
            (r"blocco[^.]*a mano|a mano[^.]*blocco", "manca il blocco scritto a mano"),
            (r"stesso ramo", "manca «gli agenti arrivano nello stesso ramo»"),
        )
        for pattern, message in checks:
            with self.subTest(pattern=pattern):
                self.assertTrue(re.search(pattern, text), message)
        needles = (
            "`min_level = \"L2\"`", "`level_below_minimum`", "`final-security`",
            "`/tollgate:finish`", "`/tollgate:approve waiver`", "`ci_globs`", "`dod`",
            *DOD_EXAMPLE, "actionlint", "`allow_no_tests`", "`unverified-tests`", *NEGATIONS,
            "`gh run rerun`", "`glab`", "`/tollgate:approve effect`", "`implementer-ci`",
            "`reviewer-ci`", "`/tollgate:init --update`", "0.4.0")
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertTrue(needle in text, "manca un testo atteso in «Cosa cambia»")
        self.assertIsNone(re.search(r"\bgate\b[^.]*\belenc\w*[^.]*\bazion",
                                    self.page_text()),
                          "la pagina dice che il gate elenca le azioni cambiate (D9)")

    def test_page_does_not_promise_more_than_guard(self):
        """La sezione «Cosa fa già guard» ha sei elementi di elenco, uno per rifiuto della
        decisione 7 e nel suo ordine; la pagina dice che guard non guarda le azioni,
        `.gitlab-ci.yml` né `scripts/ci/`."""
        raw = section(PAGE, "Cosa fa già guard")
        items = [normal(i) for i in re.split(r"^- ", raw, flags=re.M)[1:]]
        self.assertEqual(len(items), len(GUARD_REFUSALS), "gli elementi non sono sei")
        for item, (refusal, needles) in zip(items, GUARD_REFUSALS):
            with self.subTest(refusal=refusal):
                self.assertTrue(all(n in item for n in needles), "l'elemento non è il rifiuto")
        self.assertTrue(GUARD_LIMIT in self.page_text(), "manca che cosa guard non guarda")

    def test_page_ci_commands_do_not_promise_more_than_the_code(self):
        """La sezione sui comandi che muovono la CI non dice che tollgate ferma «ogni comando»
        (tranne `glab`, fermato per intero: decisione 19), e dice che un commento (`gh pr
        comment`) e il push possono far partire un workflow senza chiedere il permesso (rilievo I1
        della revisione del Task 5). Per `gh api` non promette di fermare ogni chiamata «che non
        è una lettura»: il codice riconosce solo alcune forme di scrittura (rilievo I2 della
        revisione del Task 6)."""
        text = normal(section(PAGE, CI_COMMANDS_TITLE))
        self.assertIsNone(EVERY_COMMAND.search(text),
                          "la sezione promette che tollgate ferma ogni comando")
        self.assertIsNone(NOT_A_READ.search(text),
                          "la sezione promette di fermare ogni chiamata di `gh api` in scrittura")
        for needle in NOT_STOPPED:
            with self.subTest(needle=needle):
                self.assertTrue(needle in text, "manca che cosa il permesso non copre")

    def test_page_lists_overlaps(self):
        """«Regole che si sovrappongono» ha una riga per ogni sovrapposizione della skill (righe
        «Si sovrappone a:», decisione 12): la regola di `ci`, l'id approvato e la differenza.
        Nessuna riga in più. Le righe di R-CI-13 e R-CI-17, e solo quelle, dicono che il difetto
        è diverso (verifica delle fonti, sovrapposizioni `no`)."""
        expected = {(rid, other) for rid, named in overlaps(skill_text()).items()
                    for other in named}
        self.assertTrue(expected, "la skill non ha righe «Si sovrappone a:»")
        rows = table_rows(section(PAGE, "Regole che si sovrappongono"))
        self.assertTrue(rows, "la tabella delle sovrapposizioni è vuota")
        seen = []
        for cells in rows:
            with self.subTest(row=cells[0][:30]):
                self.assertEqual(len(cells), 3, "la riga non ha tre colonne")
                ours, approved = ID.findall(cells[0]), APPROVED_ID.findall(cells[1])
                self.assertEqual(len(ours), 1, "la prima colonna ha una sola regola di ci")
                self.assertEqual(len(approved), 1, "la seconda colonna ha un solo id approvato")
                self.assertTrue(cells[2].strip(), "manca la differenza")
                self.assertEqual("difetto diverso" in cells[2], ours[0] in DIFFERENT_DEFECT,
                                 "«difetto diverso» solo, e sempre, per R-CI-13 e R-CI-17")
                seen.append((ours[0], approved[0]))
        self.assertEqual(len(seen), len(set(seen)), "una sovrapposizione ripetuta")
        self.assertEqual(set(seen), expected)

    def test_page_brings_the_open_choices_to_the_user(self):
        """Vale solo prima dell'approvazione: «Da decidere tu» nomina i casi della tabella delle
        precedenze, ogni punto aperto dello Step 3 e delle decisioni del controller, una domanda
        per ogni regola che si sovrappone (decisione 12), e ogni regola con «scelta nostra» nella
        `Fonte:` con i fatti che nessuna copia conferma."""
        self.skip_if_approved()
        self.check_choice_points(section(PAGE, "Da decidere tu"))

    def check_choice_points(self, raw: str):
        """I punti dello Step 3 e delle decisioni del controller, in «Da decidere tu» prima
        dell'approvazione e in «Cosa hai deciso» dopo."""
        part = normal(raw)
        missing = sorted(set(CHOICE_CASES) - cases_named(part), key=lambda s: int(s[1:]))
        with self.subTest(point="casi della tabella delle precedenze"):
            self.assertEqual(missing, [], "mancano dei casi della tabella tra i punti")
        points = choice_points(raw)
        self.assertTrue(points, "la sezione non ha punti «<n>. **…**»")
        for point, in_title, in_point in CHOICE_POINTS:
            with self.subTest(point=point):
                self.assertTrue(
                    any(all(w in title for w in in_title) and all(w in body for w in in_point)
                        for title, body in points),
                    f"manca il punto «{point}»")
        for rid in sorted(overlaps(skill_text())):
            with self.subTest(overlap=rid):
                self.assertTrue(any(rid in title for title, _body in points),
                                "manca la domanda sulla regola che si sovrappone")
        different = [(title, body) for title, body in points
                     if "stesso tema" in title and any(r in title for r in DIFFERENT_DEFECT)]
        self.assertEqual(len(different), len(DIFFERENT_DEFECT),
                         "mancano i punti «stesso tema» di R-CI-13 e R-CI-17")
        for title, body in different:
            with self.subTest(point=title[:30]):
                self.assertTrue(NOT_KEEP_OR_DROP[1] in body,
                                "il punto non dice che toglierla lascerebbe scoperto il difetto")
        self.assertTrue(any(NOT_KEEP_OR_DROP[0] in body for _title, body in different),
                        "manca «la domanda non è tenerla o toglierla»")
        ours = [r[0] for r in ci_rules() if "scelta nostra" in r[3]]
        self.assertTrue(ours, "nessuna regola con «scelta nostra»")
        bodies = [body for title, body in points if OUR_CHOICES_TITLE in title]
        self.assertEqual(len(bodies), 1, "manca il punto «I temi «scelta nostra»»")
        for needle in [*ours, *OUR_CHOICES_FACTS]:
            with self.subTest(needle=needle):
                self.assertTrue(needle in bodies[0], "manca nel punto «scelta nostra»")

    def test_page_names_the_infra_choice(self):
        """Vale solo prima dell'approvazione: in «Da decidere tu» il punto su
        `.github/actions/**` nomina il punto 5 della pagina approvata di `infra` («Hai deciso
        di tenere così»), che con l'approvazione cambia (decisione 1)."""
        self.skip_if_approved()
        self.check_infra_choice(section(PAGE, "Da decidere tu"))

    def check_infra_choice(self, raw: str):
        points = [body for title, body in choice_points(raw) if "`.github/actions/**`" in title]
        self.assertTrue(points, "manca il punto su `.github/actions/**`")
        for needle in INFRA_CHOICE:
            with self.subTest(needle=needle):
                self.assertTrue(any(needle in body for body in points),
                                "il punto non nomina la scelta della pagina di `infra`")

    def test_page_approval_date_matches_skill(self):
        approved = frontmatter(skill_text())["approved"]
        found = re.findall(r"^Approvata dall'utente il (\d{4}-\d{2}-\d{2})\.$",
                           PAGE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, [approved], "la data della pagina non è quella della skill")

    def test_approved_skill_leaves_no_pending_decisions(self):
        """Né la pagina né il rapporto rimandano a «Da decidere tu» o dicono che qualcosa va
        ancora confermato."""
        for path in (PAGE, SOURCES):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertFalse("Da decidere tu" in text, "resta un rimando a «Da decidere tu»")
                self.assertFalse(re.search(r"[Vv]a confermat[ao] dall'utente", text),
                                 "resta una conferma da avere")

    def test_approved_page_has_no_pending_sections(self):
        """Approvata, la pagina non ha più «Come rispondere» né «Rinvio», non chiede più di
        approvare o di decidere e non dice più che le regole sono una bozza."""
        text = PAGE.read_text(encoding="utf-8")
        self.assertFalse("\n## Come rispondere" in text, "resta la sezione «Come rispondere»")
        self.assertFalse("**Rinvio.**" in text, "resta il rinvio")
        self.assertFalse(re.search(r"[Ff]inché non (le )?approvi|[Dd]opo che avrai approvato", text),
                         "la pagina chiede ancora di approvare")
        self.assertFalse(re.search(r"devi decidere|[Ss]e hai poco tempo|se non dici altro",
                                   text), "la pagina chiede ancora di decidere")
        self.assertFalse(re.search(r"sono una bozza", text), "la pagina parla ancora di bozza")

    def test_page_records_the_choices(self):
        """«Cosa hai deciso» porta i ventiquattro punti: per ognuno il costo, la proposta (il testo
        del Task 5) e che l'utente l'ha approvata. Ci sono ancora tutti i punti dello Step 3 e la
        scelta della pagina di `infra`, e i numeri dell'introduzione e della sezione sono quelli
        dei punti."""
        raw = section(PAGE, "Cosa hai deciso")
        self.check_choice_points(raw)
        self.check_infra_choice(raw)
        items = re.split(r"^(?=\d+\. \*\*)", raw, flags=re.M)[1:]
        self.assertEqual(len(PROPOSALS), 24)
        self.assertEqual(len(items), len(PROPOSALS), "i punti non sono ventiquattro")
        for number, (item, proposal) in enumerate(zip(items, PROPOSALS), 1):
            with self.subTest(point=number):
                self.assertEqual(int(item.split(".", 1)[0]), number, "punti fuori ordine")
                self.assertTrue("Costo: " in item, "il punto non ha il suo «Costo:»")
                found = re.findall(r"^\s+Proposta: (.+)$", item, re.M)
                self.assertEqual(len(found), 1, "il punto non ha una sola proposta")
                self.assertEqual(normal(found[0]), proposal,
                                 "il testo della proposta non è quello approvato")
                self.assertEqual(len(re.findall(r"^\s+Hai approvato la proposta\.$", item,
                                                re.M)), 1,
                                 "il punto non dice che la proposta è stata approvata")
        part = normal(raw)
        self.assertTrue("Su ventiquattro punti" in part, "manca «Su ventiquattro punti»")
        self.assertTrue("tutti e ventiquattro" in part, "manca «tutti e ventiquattro»")
        intro = self.page_text().split("## Cosa sono", 1)[0]
        points = re.search(r"cosa hai deciso su (\w+) punti dubbi", intro)
        self.assertIsNotNone(points, "manca «cosa hai deciso su N punti dubbi»")
        self.assertEqual(as_number(points.group(1)), len(items))
        self.assertTrue("Le regole sono approvate e il profilo si può accendere." in intro,
                        "l'introduzione non dice che le regole sono approvate")

    def test_commands_page_says_approved(self):
        """`docs/uso/comandi.md`: la sezione di `/tollgate:rules-ci` dice che le regole sono
        approvate, con la data, nella forma delle altre sezioni `rules-*`."""
        text = (ROOT / "docs" / "uso" / "comandi.md").read_text(encoding="utf-8")
        part = text.split("\n### `/tollgate:rules-ci`\n", 1)[1].split("\n#", 1)[0]
        self.assertTrue(f"Le regole sono approvate dall'utente ({APPROVED}): `init` propone il "
                        "profilo `ci`" in normal(part), "manca la data dell'approvazione")
        self.assertFalse("bozza" in part, "la sezione parla ancora di bozza")

    def test_page_choices_count_matches_list(self):
        """Vale solo prima dell'approvazione: il numero scritto in «Su N punti» e quello
        dell'introduzione («su quali N punti») sono quelli dei punti, e ogni punto ha il suo
        costo e la sua proposta."""
        self.skip_if_approved()
        part = section(PAGE, "Da decidere tu")
        items = re.split(r"^(?=\d+\. \*\*)", part, flags=re.M)[1:]
        count = len(items)
        self.assertGreaterEqual(count, len(CHOICE_POINTS), "i punti dello Step 3 sono di più")
        words = {n: w for w, n in NUMBERS.items() if w != "uno"}
        if count not in words:
            self.fail(f"{count} punti: il dizionario dei numeri arriva a quaranta")
        self.assertTrue(f"Su {words[count]} punti" in normal(part), "manca «Su N punti»")
        for item in items:
            number = item.split(".", 1)[0]
            with self.subTest(point=number):
                self.assertTrue("Costo: " in item, "il punto non ha il suo «Costo:»")
                self.assertEqual(len(re.findall(r"^\s+Proposta: ", item, re.M)), 1,
                                 "il punto non ha la sua proposta")
        intro = self.page_text().split("## Cosa sono", 1)[0]
        points = re.search(r"su quali (\w+) punti\b", intro)
        self.assertIsNotNone(points, "manca «su quali N punti» nell'introduzione")
        self.assertEqual(as_number(points.group(1)), count)

    def test_page_counts_match_skill(self):
        """I numeri della pagina (in lettere o in cifre) per le regole e per quelle che
        bloccano sono quelli della skill: in «Cosa sono» e, prima dell'approvazione, nel punto
        di «Da decidere tu» che li porta all'utente."""
        found = ci_rules()
        self.assertTrue(found, "nessuna regola R-CI-NN")
        total, blocking = len(found), sum(1 for r in found if r[1])
        part = normal(section(PAGE, "Cosa sono"))
        m = re.search(r"\bSono (\w+) regole in più", part)
        self.assertIsNotNone(m, "manca «Sono N regole in più»")
        self.assertEqual(as_number(m.group(1)), total)
        m = re.search(r"\b(\w+) di queste bloccano", part)
        self.assertIsNotNone(m, "manca «N di queste bloccano»")
        self.assertEqual(as_number(m.group(1)), blocking)
        if "approved" in frontmatter(skill_text()):
            return
        choices = normal(section(PAGE, "Da decidere tu"))
        m = re.search(r"\b(\w+) regole, di cui (\w+) bloccano", choices)
        self.assertIsNotNone(m, "manca «N regole, di cui M bloccano» in «Da decidere tu»")
        self.assertEqual((as_number(m.group(1)), as_number(m.group(2))), (total, blocking))

    def test_page_explains_the_terms(self):
        text = PAGE.read_text(encoding="utf-8")
        for needle in TERMS:
            with self.subTest(needle=needle):
                self.assertTrue(needle in text, "manca un termine spiegato")

    def test_page_has_no_private_data(self):
        """Né percorsi della home, né il nome utente o l'host di chi lancia il test (come parola
        intera, se lunghi almeno 4 caratteri e non generici), né forme di token o di chiave, nella
        pagina e nel rapporto. Il valore non si stampa mai: le asserzioni guardano `is None`, non
        l'oggetto `Match`."""
        secrets = []
        try:
            secrets.append(getpass.getuser())
        except (OSError, KeyError):
            pass
        secrets.append(socket.gethostname())
        tokens = re.compile("sk-" + "ant|gh" + "p_|github" + "_pat_|gh" + "s_|eyJ[A-Za-z0-9_-]{10,}"
                            "|-----" + "BEGIN")
        for path in (PAGE, SOURCES):
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertFalse("/home/" in text, "un percorso della home compare nel testo")
                for secret in secrets:
                    if len(secret) >= 4 and secret.lower() not in GENERIC_NAMES:
                        self.assertTrue(
                            re.search(rf"\b{re.escape(secret)}\b", text, re.I) is None,
                            "il nome utente o l'host compare nel testo")
                self.assertTrue(tokens.search(text) is None,
                                "una forma di token o di chiave compare nel testo")

    def test_page_rinvio_says_what_stays_on_the_branch(self):
        """Prima dell'approvazione la pagina offre il rinvio (decisione 16): su `main` vanno
        solo i Task 1, 2 e 3 (con la versione 0.4.0 e la deroga sulle azioni), dal ramo
        `c3-parziale`; il resto resta sul ramo `c3-profilo-ci`."""
        self.skip_if_approved()
        part = section(PAGE, "Come rispondere")
        found = re.findall(r"^\*\*Rinvio\.\*\*[^\n]*", part, re.M)
        self.assertEqual(len(found), 1, "manca il paragrafo «**Rinvio.**» in «Come rispondere»")
        rinvio = normal(found[0])
        for needle in RINVIO_NEEDLES:
            with self.subTest(needle=needle):
                self.assertTrue(needle in rinvio, "manca un testo atteso nel rinvio")


if __name__ == "__main__":
    unittest.main()
