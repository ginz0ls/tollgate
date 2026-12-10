"""`tollgate_analysis.boardview`: le regole pure delle bacheche (C4b, decisioni 4, 5, 6 e 9). Il rischio da chiudere:
un lavoro chiuso che resta in «Aspetta te», un veto degli effetti superato che tiene ancora la scheda ferma, un
episodio d'attesa sbagliato, i colori delle colonne di GitHub persi, un'etichetta che lascia passare un valore
libero verso GitHub, una data in una forma diversa da quella che il tipo `stamp` accetta."""
import unittest

from tollgate_analysis import boardview, level, outbound, turn, worksize
from tollgate_analysis.boardview import WaitItem
from tollgate_core import phases

TURNS = ("user", "agent", "decision")


def item(kind="block", seq=5, superseded=False, ident="1"):
    return WaitItem(kind, ident, seq, superseded)


class ColumnsTest(unittest.TestCase):
    def test_column_mapping(self):
        self.assertEqual(boardview.COLUMNS, ("Da fare", "In corso", "In revisione", "Aspetta te", "Fatto"))
        for phase in phases.PHASES:
            for who in TURNS:
                with self.subTest(phase=phase, turn=who):
                    if phase == "closed":
                        wanted = "Fatto"
                    elif who in ("user", "decision"):
                        wanted = "Aspetta te"
                    elif phase == "review":
                        wanted = "In revisione"
                    else:
                        wanted = "In corso"
                    self.assertEqual(boardview.column(phase, who), wanted)
        self.assertEqual(boardview.column("closed", "decision"), "Fatto")
        # «Da fare» resta per le schede a mano: nessuna fase ci porta.
        self.assertNotIn("Da fare", {boardview.column(p, t) for p in phases.PHASES for t in TURNS})

    def test_effective_turn_closed(self):
        for who in TURNS:
            with self.subTest(turn=who):
                self.assertEqual(boardview.effective_turn("closed", who), "agent")
        for phase in phases.PHASES:
            if phase == "closed":
                continue
            for who in TURNS:
                with self.subTest(phase=phase, turn=who):
                    self.assertEqual(boardview.effective_turn(phase, who), who)

    def test_shown_turn_effects(self):
        self.assertEqual(boardview.WAIT_KINDS, ("block", "question", "effect_veto"))
        veto = item("effect_veto", seq=9)
        passed = item("effect_veto", seq=9, superseded=True)
        self.assertEqual(boardview.shown_turn("execution", [veto]), "decision")
        self.assertEqual(boardview.shown_turn("execution", [passed]), "agent")
        self.assertEqual(boardview.shown_turn("execution", []), "agent")
        self.assertEqual(boardview.shown_turn("execution", [passed, item("question", seq=3)]), "decision")
        # Un veto superato non nasconde il turno dell'utente nelle sue fasi.
        self.assertEqual(boardview.shown_turn("pr_open", [passed]), "user")
        self.assertEqual(boardview.shown_turn("approval", []), "user")
        self.assertEqual(boardview.shown_turn("blocked", [item("block")]), "decision")
        # Un lavoro chiuso è sempre `agent`, anche con una domanda o un veto ancora aperti.
        for items in ([], [veto], [item("question")], [item("block"), veto]):
            with self.subTest(items=items):
                self.assertEqual(boardview.shown_turn("closed", items), "agent")
        self.assertEqual(boardview.column("execution", boardview.shown_turn("execution", [veto])), "Aspetta te")
        self.assertEqual(boardview.column("closed", boardview.shown_turn("closed", [veto])), "Fatto")
        # La regola è quella del nucleo, sulle sole cose che contano.
        for phase in phases.PHASES:
            for items in ([], [veto], [passed]):
                with self.subTest(phase=phase, items=items):
                    live = [i for i in items if not i.superseded]
                    self.assertEqual(boardview.shown_turn(phase, items), boardview.effective_turn(
                        phase, turn.waiting_on(turn.TurnFacts(phase, live))))

    def test_wait_item_is_frozen(self):
        with self.assertRaises(AttributeError):
            item().superseded = True
        self.assertEqual(item("question", 4, False, "toolu_1"),
                         WaitItem(kind="question", ident="toolu_1", seq=4, superseded=False))

    def test_wait_episode(self):
        items = [item("block", 4), item("question", 11), item("effect_veto", 30, superseded=True),
                 item("effect_veto", 7)]
        self.assertEqual(boardview.wait_episode("execution", items, 2), 11)
        self.assertEqual(boardview.wait_episode("pr_open", items, 50), 11)
        # In una fase dell'utente, senza cose che contano, l'episodio è il cambio di fase.
        self.assertEqual(boardview.wait_episode("pr_open", [], 42), 42)
        self.assertEqual(boardview.wait_episode("approval", [item("effect_veto", 60, superseded=True)], 42), 42)
        # Nessuna attesa: niente episodio.
        self.assertIsNone(boardview.wait_episode("execution", [], 42))
        self.assertIsNone(boardview.wait_episode("review", [item("effect_veto", 9, superseded=True)], 42))
        self.assertIsNone(boardview.wait_episode("closed", [item("question", 9)], 42))
        self.assertIsNone(boardview.wait_episode("closed", [], 42))
        # Senza l'evento che l'ha aperta (archiviato) il `seq` vale 0, ed è comunque un episodio.
        self.assertEqual(boardview.wait_episode("execution", [item("block", 0)], 0), 0)
        self.assertEqual(boardview.wait_episode("approval", [], 0), 0)

    def test_column_options_keep_probe_colors(self):
        options = boardview.COLUMN_OPTIONS
        self.assertEqual(tuple(o.name for o in options), boardview.COLUMNS)
        by_name = {o.name: o for o in options}
        # C4b S1: i colori delle tre opzioni che GitHub crea; le due nuove BLUE e RED (decisione 5).
        self.assertEqual({n: (o.color, o.aliases) for n, o in by_name.items()}, {
            "Da fare": ("GREEN", ("Todo",)),
            "In corso": ("YELLOW", ("In Progress",)),
            "In revisione": ("BLUE", ()),
            "Aspetta te": ("RED", ()),
            "Fatto": ("PURPLE", ("Done",)),
        })
        colors = {"GRAY", "BLUE", "GREEN", "YELLOW", "ORANGE", "RED", "PINK", "PURPLE"}
        for option in options:
            with self.subTest(option=option.name):
                self.assertIsInstance(option, boardview.ColumnOption)
                self.assertIn(option.color, colors)
                self.assertTrue(option.description.strip())
                self.assertIsInstance(option.aliases, tuple)
                self.assertEqual(outbound.check("project", {"title": option.description}, F), [])
        names = [n for o in options for n in (o.name, *o.aliases)]
        self.assertEqual(len(names), len(set(names)))
        with self.assertRaises(AttributeError):
            options[0].color = "RED"
        self.assertEqual(boardview.STATUS_FIELD, "Status")


F = outbound.Forbidden(home="/data/finta-casa", host="macchina-finta", user="utente-finto")


class FieldsTest(unittest.TestCase):
    def test_project_title(self):
        self.assertEqual(boardview.MAIN_TITLE, "tollgate")
        self.assertEqual(boardview.project_title("flow"), "flow · tollgate")
        self.assertNotEqual(boardview.project_title("tollgate"), boardview.MAIN_TITLE)

    def test_status_not_in_work_fields(self):
        self.assertNotIn(boardview.STATUS_FIELD, boardview.WORK_FIELDS)
        # C4b, decisione 25: `Macchina` entra nella parte 2, ultimo dei campi del lavoro.
        self.assertEqual(boardview.MACHINE_FIELD, "Macchina")
        self.assertEqual(dict(boardview.WORK_FIELDS), {
            "Fase": "TEXT", "A chi tocca": "TEXT", "Livello": "TEXT", "Taglia": "TEXT", "Task": "TEXT",
            "Revisione": "TEXT", "Blocchi": "NUMBER", "Token (migliaia)": "NUMBER", "PR": "TEXT",
            "Ultima attività": "TEXT", "Macchina": "TEXT"})
        self.assertNotIn(boardview.MACHINE_FIELD, boardview.SOFT_FIELDS)
        self.assertEqual(dict(boardview.MAIN_FIELDS), {
            "Issue chiuse": "TEXT", "Fette": "TEXT", "Fase": "TEXT", "Aspettano te": "NUMBER",
            "Ultima attività": "TEXT", "CI": "TEXT"})
        self.assertEqual(boardview.SOFT_FIELDS, frozenset({"Token (migliaia)", "Ultima attività"}))
        self.assertTrue(boardview.SOFT_FIELDS <= set(boardview.WORK_FIELDS))
        # I tipi sono quelli che la voce `field` accetta.
        allowed = outbound.KINDS["field"].fields["data_type"][len("enum:"):].split("|")
        for fields in (boardview.WORK_FIELDS, boardview.MAIN_FIELDS):
            for name, typ in fields.items():
                with self.subTest(field=name):
                    self.assertIn(typ, allowed)
                    self.assertEqual(outbound.check("field", {"project": "P", "name": name, "data_type": typ},
                                                    F), [])
        with self.assertRaises(TypeError):
            boardview.WORK_FIELDS["Status"] = "TEXT"
        with self.assertRaises(TypeError):
            boardview.MAIN_FIELDS["Macchina"] = "TEXT"


class DifferenceCodesTest(unittest.TestCase):
    def test_difference_codes(self):
        """C4b, decisione 26: un elenco chiuso di codici, le tre che si sistemano tra quelli, senza doppioni."""
        self.assertEqual(boardview.DIFFERENCE_CODES, ("card_missing", "status_moved", "board_missing",
                                                      "issue_closed", "other_machine", "duplicate_board"))
        self.assertEqual(boardview.FIXED_DIFFERENCES, ("card_missing", "status_moved", "board_missing"))
        self.assertTrue(set(boardview.FIXED_DIFFERENCES) <= set(boardview.DIFFERENCE_CODES))
        for code in boardview.DIFFERENCE_CODES:
            with self.subTest(code=code):
                self.assertRegex(code, r"[a-z_]+")


class LabelsTest(unittest.TestCase):
    def test_ratio_and_ci(self):
        self.assertEqual(boardview.ratio(12, 30), "12/30 (40%)")
        self.assertEqual(boardview.ratio(0, 0), "—")
        self.assertEqual(boardview.ratio(30, 30), "30/30 (100%)")
        self.assertEqual(boardview.ratio(0, 4), "0/4 (0%)")
        # Per difetto: 99,9% non si mostra come 100%.
        self.assertEqual(boardview.ratio(999, 1000), "999/1000 (99%)")
        self.assertEqual(boardview.ci_label("SUCCESS"), "verde")
        for state in ("FAILURE", "ERROR"):
            self.assertEqual(boardview.ci_label(state), "rossa")
        for state in ("PENDING", "EXPECTED"):
            self.assertEqual(boardview.ci_label(state), "in corso")
        self.assertEqual(boardview.ci_label(None), "nessuna")

    def test_minute(self):
        self.assertEqual(boardview.minute("2026-11-30T14:05:09.000001Z"), "2026-11-30 14:05")
        self.assertEqual(boardview.minute("2026-11-30T14:05:59Z"), "2026-11-30 14:05")
        # Ora UTC: un fuso diverso si riporta a UTC; un'ora senza fuso è già UTC.
        self.assertEqual(boardview.minute("2026-12-01T01:30:00+02:00"), "2026-11-30 23:30")
        self.assertEqual(boardview.minute("2026-11-30T14:05:09"), "2026-11-30 14:05")
        for at in ("2026-11-30T14:05:09.000001Z", "2026-12-31T23:59:59Z", "2026-02-28T00:00:00Z"):
            with self.subTest(at=at):
                self.assertTrue(outbound._type_ok("stamp", boardview.minute(at)))
        for bad in ("", "ieri", "2026-13-01T00:00:00Z", None, 5):
            with self.subTest(bad=bad):
                with self.assertRaises((ValueError, TypeError)):
                    boardview.minute(bad)

    def test_review_label(self):
        self.assertEqual(boardview.review_label(None), "—")
        self.assertEqual(boardview.review_label(("ok", 0)), "ok")
        self.assertEqual(boardview.review_label(("needs_fix", 3)), "da correggere (3 rilievi)")
        self.assertEqual(boardview.review_label(("needs_fix", 1)), "da correggere (1 rilievo)")
        self.assertEqual(boardview.review_label(("needs_you", 2)), "aspetta te")

    def test_pr_label(self):
        self.assertEqual(boardview.pr_label(None, "execution", None), "—")
        self.assertEqual(boardview.pr_label(12, "pr_open", None), "#12 aperta")
        self.assertEqual(boardview.pr_label(12, "closed", "merged"), "#12 unita")
        self.assertEqual(boardview.pr_label(12, "closed", "closed_unmerged"), "#12 chiusa")
        self.assertEqual(boardview.pr_label(12, "closed", "abandoned"), "#12 chiusa")
        self.assertEqual(boardview.pr_label(12, "blocked", None), "#12 aperta")

    def test_labels_are_closed_sets(self):
        # Le chiavi sono i valori del nucleo, né uno di più né uno di meno.
        self.assertEqual(boardview.PHASE_LABELS, {
            "spec_audit": "spec", "plan": "piano", "approval": "approvazione del piano", "execution": "esecuzione",
            "review": "revisione", "pr_open": "PR aperta", "closed": "chiuso", "blocked": "bloccato"})
        self.assertEqual(set(boardview.PHASE_LABELS), set(phases.PHASES))
        self.assertEqual(dict(boardview.LEVEL_LABELS), {"L0": "L0", "L1": "L1", "L2": "L2"})
        self.assertEqual(tuple(boardview.LEVEL_LABELS), level.LEVELS)
        self.assertEqual(dict(boardview.SIZE_LABELS), {"small": "piccolo", "medium": "medio", "large": "grande"})
        self.assertEqual(dict(boardview.SIZE_LABELS), worksize.LABELS)
        self.assertEqual(dict(boardview.TURN_LABELS), {"user": "te", "agent": "agente",
                                                      "decision": "una tua decisione"})
        for labels in (boardview.PHASE_LABELS, boardview.LEVEL_LABELS, boardview.SIZE_LABELS,
                       boardview.TURN_LABELS):
            with self.assertRaises(TypeError):
                labels["nuova"] = "x"
        # Un valore che non si conosce non esce mai: le funzioni danno solo le loro forme.
        free = "/home/qualcuno/segreto"
        tricky = (free, "", None, -1, True, 1.5, "SUCCESS ", "success", ["SUCCESS"], ("ok",), {"a": 1})
        ci = {"verde", "rossa", "in corso", "nessuna"}
        reviews = {"—", "ok", "aspetta te"}
        for value in tricky:
            with self.subTest(value=repr(value)):
                self.assertIn(boardview.ci_label(value), ci)
                self.assertIn(boardview.review_label(value), reviews)
                self.assertIn(boardview.review_label((value, 2)), reviews)
                self.assertIn(boardview.review_label(("needs_fix", value)), {"da correggere"})
                self.assertEqual(boardview.pr_label(value, "pr_open", None), "—")
                self.assertIn(boardview.pr_label(7, value, value), {"#7 aperta", "#7 chiusa", "#7 unita"})
                self.assertEqual(boardview.pr_label(7, "closed", value), "#7 chiusa")
                self.assertEqual(boardview.ratio(value, 4), "—")
                self.assertEqual(boardview.ratio(2, value), "—")
                self.assertNotIn(free, boardview.column(value, value))
                self.assertIn(boardview.column(value, value), boardview.COLUMNS)
        self.assertEqual(boardview.ratio(5, 4), "—")
        self.assertEqual(boardview.review_label(("needs_fix", -2)), "da correggere")


if __name__ == "__main__":
    unittest.main()
