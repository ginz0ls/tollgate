"""La skill `rules-ci` (C3, Task 4): la bozza delle regole del profilo `ci`, ognuna con la sua
fonte, e il frammento `templates/profiles/ci.toml`. `rules()` è quella di `test_rules_ai`."""
import getpass
import re
import socket
import tomllib
import unittest

from tests.helpers import ROOT, git
from tests.test_rules_ai import JUDGED, frontmatter, rules
from tollgate_analysis import research
from tollgate_core import fragments

SKILL = ROOT / "skills" / "rules-ci" / "SKILL.md"
FRAGMENT = ROOT / "templates" / "profiles" / "ci.toml"
AREA = "ci"
# La forma delle `description` delle altre skill di area.
DESCRIPTION_END = "le caricano in automatico gli agenti dell'area ci, non serve invocarla."
RULE_LINE = re.compile(r"^R-CI-\d{2}( \[blocca\])? \S")
RULE_ID = re.compile(r"^(R-CI-\d{2})( \[blocca\])? \S")
ANY_ID = re.compile(r"R-[A-Z]+-\d{2}")
OVERLAP = "Si sovrappone a:"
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
# Il nome nudo dopo un verbo che chiede di lanciarlo; «non lancia actionlint» è un divieto.
RUN_REQUEST = re.compile(r"(?<!\bnon )\b(lancia|lanciare|esegui|eseguire|fai partire)\s+`?("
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


def section(text: str, title: str) -> str:
    head = f"\n## {title}\n"
    return text.split(head, 1)[1].split("\n## ", 1)[0] if head in text else ""


def fragment() -> dict:
    return tomllib.loads(FRAGMENT.read_text(encoding="utf-8"))


class RulesCiTest(unittest.TestCase):
    def test_frontmatter(self):
        """Bozza: nessun `approved` (si scrive solo nel Task 6, con la data dell'OK
        dell'utente), quindi `init` non propone ancora il profilo."""
        text = skill_text()
        fm = frontmatter(text)
        self.assertEqual(fm["name"], "rules-ci")
        self.assertTrue(fm["description"].startswith("Regole di tollgate per "))
        self.assertTrue(fm["description"].endswith(DESCRIPTION_END))
        self.assertEqual(fm["version"], "1")
        self.assertNotIn("approved", fm)
        self.assertEqual(list(fm), ["name", "description", "version"])
        self.assertFalse(research.enforced(text))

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
        informarsi = section(skill_text(), "Dove informarsi")
        self.assertTrue(informarsi, "manca la sezione «## Dove informarsi»")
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
        quei programmi nella skill, né il loro nome dopo «lancia», «esegui», «fai partire»."""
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


if __name__ == "__main__":
    unittest.main()
