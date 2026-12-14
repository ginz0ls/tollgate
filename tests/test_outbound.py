"""`tollgate_analysis.outbound`: i tipi di voce della coda verso GitHub e il filtro di ciò che esce (C4a, decisioni
12, 19 e 20). Il rischio da chiudere: un tipo della coda senza un'operazione che lo esegua (o il contrario), una
sostituzione dichiarata male; un percorso, la home, il nome della macchina o dell'utente, un token o un link di terzi
che passano il filtro; un link a un'issue o una rotta come `/api/v1` rifiutati per sbaglio; `defuse` applicato due
volte; un problema che porta il valore rifiutato. I nomi della macchina e dell'utente sono finti."""
import json
import unittest

from tests.test_outbound_canaries import canary_state
from tollgate_analysis import boardview, outbound, prbody
from tollgate_core import ghcli, ghops, ghqueue, telegram

UPSERT = {"project": "keep", "field": "keep", "item": "keep", "draft": "replace",
          "field_value": "replace", "assignee": "replace", "issue": "keep", "sub_issue": "keep",
          "blocked_by": "keep", "comment": "keep", "repo_card": "replace", "notify": "replace",
          "align": "replace", "parent_close": "keep"}
KEY_FIELDS = {"project": ("title",), "field": ("project", "name"), "item": ("project", "issue"),
              "draft": ("project",), "field_value": ("project", "target", "issue", "field"),
              "assignee": ("issue",), "issue": ("slot",), "sub_issue": ("parent", "child"),
              "blocked_by": ("issue", "blocking"), "comment": ("issue", "slot"), "repo_card": ("main",),
              "notify": ("issue",), "align": ("issue",), "parent_close": ("issue", "child")}
# `repo_card.phase`: un'etichetta di `boardview.PHASE_LABELS` o vuota (nessun lavoro aperto), un elenco chiuso.
PHASE_ENUM = "enum:" + "|".join(("", *boardview.PHASE_LABELS.values()))
FIELDS = {
    "project": {"title": "title"},
    "field": {"project": "title", "name": "title",
              "data_type": "enum:TEXT|NUMBER|DATE|SINGLE_SELECT", "options": "titles"},
    "item": {"project": "title", "issue": "int"},
    "draft": {"project": "title", "title": "title", "body": "text"},
    "field_value": {"project": "title", "target": "enum:issue|draft", "issue": "int",
                    "field": "title", "value": "value"},
    # `episode` (D5 di C4b-2): l'episodio d'attesa che ha messo la voce (decisione 21), facoltativo.
    "assignee": {"issue": "int", "on": "enum:yes|no", "episode": "int"},
    "issue": {"title": "title", "body": "text", "slot": "title"},
    "sub_issue": {"parent": "int", "child": "int"},
    "blocked_by": {"issue": "int", "blocking": "int"},
    "comment": {"issue": "int", "body": "text", "slot": "title"},
    "repo_card": {"main": "title", "repo": "title", "phase": PHASE_ENUM, "last": "stamp", "tick": "int"},
    # C4b, decisione 29: l'avviso su Telegram.
    "notify": {"issue": "int", "reason": "enum:decision|user", "episode": "int"},
    # C4b, decisione 26: l'allineamento di un lavoro; `status` è una colonna, `machine` l'id opaco della macchina.
    "align": {"project": "title", "issue": "int", "status": "enum:" + "|".join(boardview.COLUMNS),
              "machine": "machine", "tick": "int"},
    # C5, decisione 8: la chiusura della madre N dopo il merge della fetta `child`, quando le `n` fette sono chiuse.
    "parent_close": {"issue": "int", "child": "int", "n": "int"},
}


class KindsTest(unittest.TestCase):
    def test_limits(self):
        self.assertEqual((outbound.TITLE_MAX, outbound.TEXT_MAX), (256, 2000))

    def test_kinds_match_ops(self):
        # `ghops` lo importa il test: il modulo puro non importa niente di tollgate fuori dal suo pacchetto.
        self.assertEqual(set(outbound.KINDS), set(ghops.OPS) | set(telegram.OPS))
        self.assertFalse(set(ghops.OPS) & set(telegram.OPS))
        self.assertEqual({k for k, v in outbound.KINDS.items() if v.channel == "telegram"}, set(telegram.OPS))
        self.assertEqual({k: v.upsert for k, v in outbound.KINDS.items()}, UPSERT)
        self.assertEqual(ghops.OPS["repo_card"], ghops.Op(ghops.OPS["repo_card"].run, "board", "check_first",
                                                           ("board", "agent")))

    def test_repo_card_phase_is_closed_list(self):
        for phase in ("", "esecuzione", "PR aperta", "approvazione del piano"):
            with self.subTest(phase=phase):
                self.assertEqual(outbound.check("repo_card", {**GOOD["repo_card"], "phase": phase}, F), [])
        for phase in ("Esecuzione", "esecuzione ", "una fase qualunque", "|"):
            with self.subTest(phase=phase):
                self.assertEqual(outbound.check("repo_card", {**GOOD["repo_card"], "phase": phase}, F),
                                 [outbound.Problem("phase", "type")])

    def test_fields_required_and_key_fields(self):
        for name, kind in outbound.KINDS.items():
            with self.subTest(kind=name):
                self.assertIsInstance(kind, outbound.Kind)
                self.assertEqual(kind.fields, FIELDS[name])
                self.assertEqual(kind.key_fields, KEY_FIELDS[name])
                self.assertTrue(set(kind.key_fields) <= set(kind.fields))
                optional = {"field": {"options"}, "field_value": {"issue"},
                            "assignee": {"episode"}, "align": {"project", "status", "machine"}}.get(name, set())
                self.assertEqual(kind.channel, "telegram" if name == "notify" else "github")
                self.assertIsInstance(kind.required, frozenset)
                self.assertEqual(kind.required, frozenset(kind.fields) - optional)

    def test_kind_is_frozen(self):
        with self.assertRaises(AttributeError):
            outbound.KINDS["project"].upsert = "replace"
        with self.assertRaises(TypeError):
            outbound.KINDS["project"].fields["altro"] = "text"
        kind = outbound.Kind({"a": "int"}, frozenset({"a"}), ("a",), "keep")
        with self.assertRaises(TypeError):
            kind.fields["b"] = "int"


# Nomi finti: mai quelli della macchina vera.
F = outbound.Forbidden(home="/data/finta-casa", host="macchina-finta", user="utente-finto")
TOKEN_SHAPE = "gh" + "p_" + "A" * 36
GOOD = {
    "project": {"title": "Bacheca"},
    "field": {"project": "Bacheca", "name": "Fase", "data_type": "SINGLE_SELECT", "options": ["a", "b"]},
    "item": {"project": "Bacheca", "issue": 3},
    "draft": {"project": "Bacheca", "title": "Bozza", "body": "Testo\n\tcon a capo"},
    "field_value": {"project": "Bacheca", "target": "issue", "issue": 3, "field": "Fase", "value": {"option": "a"}},
    "assignee": {"issue": 0, "on": "yes"},
    "issue": {"title": "T", "body": "B", "slot": "s1"},
    "sub_issue": {"parent": 1, "child": 2},
    "blocked_by": {"issue": 1, "blocking": 2},
    "comment": {"issue": 3, "body": "x", "slot": "c1"},
    "repo_card": {"main": "tollgate", "repo": "flow", "phase": "esecuzione", "last": "2026-11-30 14:00", "tick": 9},
    "align": {"project": "flow · tollgate", "issue": 3, "status": "In corso", "machine": "0a1b2c3d", "tick": 9},
    "parent_close": {"issue": 3, "child": 5, "n": 3},
}
# Un valore cattivo per ogni forma di ogni tipo di campo (`ghops` controlla solo la presenza: il filtro è l'unica
# difesa sui tipi).
BAD = {
    "int": [-1, True, False, "13", 1.5, None, [1]],
    "title": ["x" * 257, 5, None, ["a"], "a\nb", "a\rb"],
    "titles": ["a", [5], ["x" * 257], ["a\nb"], ["a"] * 51, None, {"a": "b"}],
    "text": ["x" * 2001, 5, None, ["a"]],
    "enum": ["boh", 1, None, "single_select"],
    # L'id della macchina (C4b, decisione 25): otto cifre esadecimali minuscole, niente altro.
    "machine": ["0A1B2C3D", "0a1b2c3", "0a1b2c3d4", "zzzzzzzz", " 0a1b2c3", "0a1b2c3\n", 12345678, None, ["0a1b2c3d"]],
    "stamp": ["2026-11-30", "2026-11-30 14:00:00", "2026-11-30T14:00", "2026-11-30 25:00", "2026-02-30 10:00",
              "2026-11-30 9:05", " 2026-11-30 14:00", 202611301400, None, ["2026-11-30 14:00"]],
    "value": [{"text": "a", "number": 1}, {"date": "25/11/2026"}, {"date": "2026-02-30"}, {"date": "2026-1-5"},
              {"number": True}, {"number": float("nan")}, {"number": float("inf")}, {"number": "1"},
              {"boh": "a"}, {}, "a", ["a"], {"option": "a\nb"}, {"text": "x" * 2001}, None],
}
GOOD_VALUES = [{"text": "a"}, {"number": 1.5}, {"number": -3}, {"date": "2026-11-25"}, {"option": "Fatto"}]


def codes(kind, payload, forbidden=F):
    return [p.code for p in outbound.check(kind, payload, forbidden)]


def title(text, forbidden=F):
    return codes("project", {"title": text}, forbidden)


class FieldsTest(unittest.TestCase):
    def test_field_types(self):
        for kind, payload in GOOD.items():
            with self.subTest(kind=kind):
                self.assertEqual(outbound.check(kind, payload, F), [])
                for name, typ in outbound.KINDS[kind].fields.items():
                    for bad in BAD[typ.split(":")[0]]:
                        with self.subTest(field=name, bad=repr(bad)[:40]):
                            self.assertIn(outbound.Problem(name, "type"),
                                          outbound.check(kind, {**payload, name: bad}, F))
        for good in GOOD_VALUES:
            with self.subTest(value=good):
                self.assertEqual(outbound.check("field_value", {**GOOD["field_value"], "value": good}, F), [])
        self.assertEqual(outbound.check("field", {**GOOD["field"], "options": ["a"] * 50}, F), [])
        self.assertEqual(outbound.check("project", {"title": "x" * 256}, F), [])
        self.assertEqual(outbound.check("draft", {**GOOD["draft"], "body": "x" * 2000}, F), [])
        self.assertEqual(outbound.check("field", {**GOOD["field"], "data_type": "DATE"}, F), [])
        self.assertEqual(outbound.check("field", {k: v for k, v in GOOD["field"].items() if k != "options"}, F), [])
        self.assertEqual(outbound.check("project", {"title": "e\tpoi"}, F), [])
        # Tetto alla lunghezza grezza: gli spazi invisibili non contano, ma non oltre il doppio del massimo.
        zw = prbody.ZWSP
        self.assertEqual(outbound.check("draft", {**GOOD["draft"], "body": "x" * 2000 + zw * 2000}, F), [])
        self.assertEqual(outbound.check("draft", {**GOOD["draft"], "body": "x" * 2000 + zw * 2001}, F),
                         [outbound.Problem("body", "type")])
        self.assertEqual(outbound.check("project", {"title": "x" * 10 + zw * 503}, F),
                         [outbound.Problem("title", "type")])
        self.assertEqual(outbound.check("field_value", {**GOOD["field_value"], "value": {"text": zw * 4001}}, F),
                         [outbound.Problem("value", "type")])

    def test_unknown_field_rejected(self):
        self.assertEqual(outbound.check("project", {"title": "T", "x": 1}, F), [outbound.Problem("x", "field")])
        self.assertEqual(outbound.check("project", [1], F), [outbound.Problem("payload", "type")])
        with self.assertRaises(ValueError):
            outbound.check("boh", {}, F)
        with self.assertRaises(ValueError):
            outbound.normalize("boh", {})

    def test_required_fields(self):
        for kind, payload in GOOD.items():
            for name in outbound.KINDS[kind].required:
                with self.subTest(kind=kind, field=name):
                    rest = {k: v for k, v in payload.items() if k != name}
                    self.assertEqual(outbound.check(kind, rest, F), [outbound.Problem(name, "missing")])
        fv = {k: v for k, v in GOOD["field_value"].items() if k != "issue"}
        self.assertEqual(outbound.check("field_value", fv, F), [outbound.Problem("issue", "missing")])
        self.assertEqual(outbound.check("field_value", {**fv, "target": "draft"}, F), [])


class StringsTest(unittest.TestCase):
    def test_forbidden_strings(self):
        cases = [
            ("copia in /tmp/a/b", "abs_path"), ("/home/x", "abs_path"), ("vedi /Users/x/y", "abs_path"),
            ("/tmp", "abs_path"), ("/etc/passwd", "abs_path"), ("in /proc/1/x", "abs_path"),
            ("~/x", "abs_path"), ("~root/x", "abs_path"), ("C:\\x", "abs_path"), ("d:/lavoro", "abs_path"),
            ("`/tmp/x`", "abs_path"), ("--dir=/home/altro/x", "abs_path"), ("(/var/log)", "abs_path"),
            ('"/opt/x"', "abs_path"), ("a,/srv/x", "abs_path"), ("|/mnt/x|", "abs_path"), ("*/tmp/x*", "abs_path"),
            ("file:///etc/x", "url"), ("ssh://h/x", "url"), ("https://example.com/x", "url"),
            ("[testo](https://example.com)", "url"), ("<http://x.org>", "url"), ("www.example.com/x", "url"),
            ("https://github.com.evil.org/o/r", "url"), ("https://www.github.com/o/r", "url"),
            ("HTTPS://GITHUB.COM/o/r", "url"), ("https://github.com", "url"), ("xhttps://github.com/o/r", "url"),
            ("/data/finta-casa/progetto", "home"), ("in /DATA/FINTA-CASA", "home"), ("casa:/data/finta-casa", "home"),
            ("pronto su macchina-finta", "host"), ("MACCHINA-FINTA.local", "host"), ("x_macchina-finta", "host"),
            ("scritto da utente-finto", "user"), ("Utente-Finto:", "user"),
            ("https://github.com/o/r/blob/main/utente-finto", "user"),
            ("https://example.com/utente-finto", "user"),
            (TOKEN_SHAPE, "token"), ("chiave=" + TOKEN_SHAPE, "token"), ("x" + TOKEN_SHAPE, "token"),
            ("gh" + "o_" + "b" * 20, "token"), ("github" + "_pat_" + "C" * 30, "token"),
            ("a\x07b", "control"), ("a\x00", "control"), ("a\x1b[31m", "control"),
            # Link senza schema: prendono lo schema della pagina (giro 1, I2).
            ("[x](//evil.example/x)", "url"), ("<a href=//evil.example/x>x</a>", "url"), ("//evil.example/x", "url"),
            ("https&#58;//evil.example/x", "url"), ("//1.2.3.4/x", "url"),
            # Virgolette tipografiche, maiuscole delle radici, percorsi di rete (giro 1, m1).
            ("«/tmp/x»", "abs_path"), ("“/tmp/x”", "abs_path"), ("‘~/x’", "abs_path"), ("/TMP/x", "abs_path"),
            ("/users/x", "abs_path"), ("\\\\server\\share", "abs_path"), ("«https://example.com/x»", "url"),
            # Caratteri di formato tolti prima del confronto (giro 1, m2).
            ("\ufeff/tmp/x", "abs_path"), ("\u2060/tmp/x", "abs_path"), ("utente\u200c-finto", "user"),
            (TOKEN_SHAPE[:8] + "\u200c" + TOKEN_SHAPE[8:], "token"), ("macchina\u00ad-finta", "host"),
            # Esenzione solo per proprietario e repo con i caratteri di GitHub (giro 1, m6).
            ("https://github.com/utente-finto:22", "user"), ("https://github.com/#utente-finto", "user"),
            ("https://github.com/utente-finto.macchina-finta/r", "host"),
        ]
        for text, code in cases:
            with self.subTest(text=text):
                self.assertIn(code, title(text))
        self.assertEqual(title("/data/finta-casa/progetto"), ["home"])
        self.assertEqual(title("vedi macchina-finta"), ["host"])
        self.assertEqual(title("vedi utente-finto"), ["user"])
        self.assertEqual(title("a\x07b"), ["control"])
        # Come parola: dentro una parola più lunga non conta.
        self.assertEqual(title("xmacchina-fintax utente-fintoni"), [])
        # Un nome di due caratteri non conta (`NAME_MIN`).
        self.assertEqual(outbound.NAME_MIN, 3)
        short = outbound.Forbidden(home="/data/finta-casa", host="ab", user="cd")
        self.assertEqual(title("ab cd ab.cd", short), [])
        self.assertEqual(title("abc", outbound.Forbidden("/data/finta-casa", "abc", "")), ["host"])
        # Il nome corto della macchina (prima del primo punto) conta anche quando è un nome completo.
        fqdn = outbound.Forbidden(home="/data/finta-casa", host="scatola-finta.lan.esempio", user="")
        self.assertEqual(title("su scatola-finta", fqdn), ["host"])
        # Senza nome utente (D17) o con una home vuota o radice la regola non scatta.
        empty = outbound.Forbidden(home="/", host="", user="")
        self.assertEqual(title("/data/x e b", empty), [])
        self.assertEqual(outbound.Forbidden("", "", "").home, "")
        # Gli spazi invisibili di `defuse` non nascondono niente.
        self.assertIn("token", title(TOKEN_SHAPE[:6] + prbody.ZWSP + TOKEN_SHAPE[6:]))
        self.assertIn("control", codes("draft", {**GOOD["draft"], "body": "riga\x07"}))
        self.assertEqual(codes("draft", {**GOOD["draft"], "body": "a\n\tb"}), [])
        # `\r\n` resta `control`: il produttore normalizza gli a capo prima di `submit`.
        self.assertEqual(codes("draft", {**GOOD["draft"], "body": "riga\r\naltra"}), ["control"])
        # Un nome con un separatore dentro (apostrofo, spazio) si cerca nel testo intero (giro 1, m5).
        quoted = outbound.Forbidden(home="", host="", user="d'arco")
        self.assertEqual(title("scritto da D'Arco ieri", quoted), ["user"])
        self.assertEqual(title("scritto da d'arcobaleno", quoted), [])
        self.assertEqual(title("https://github.com/d/r e d'arco", quoted), ["user"])
        # Ogni stringa, a ogni profondità: opzioni, valori, slot.
        self.assertIn(outbound.Problem("options", "abs_path"),
                      outbound.check("field", {**GOOD["field"], "options": ["a", "/tmp/x"]}, F))
        self.assertIn(outbound.Problem("value", "user"),
                      outbound.check("field_value", {**GOOD["field_value"], "value": {"text": "utente-finto"}}, F))
        self.assertIn(outbound.Problem("slot", "url"),
                      outbound.check("issue", {**GOOD["issue"], "slot": "ssh://x/y"}, F))
        # La forma dei token è la stessa che `ghcli.redact` toglie dai messaggi.
        self.assertEqual(outbound._TOKEN_SHAPE.pattern, ghcli._TOKEN_SHAPE.pattern)

    def test_token_shapes_equal(self):
        """C4b, decisione 29: le due forme sono uguali e comprendono la chiave del bot."""
        self.assertEqual(outbound._TOKEN_SHAPE.pattern, ghcli._TOKEN_SHAPE.pattern)
        key = "123456" + ":" + "A" * 34
        self.assertEqual(title("chiave " + key), ["token"])
        self.assertEqual(title("ore 12:30, issue 123456: fatto"), [])
        self.assertEqual(ghcli.redact(key), ghcli.REDACTED)

    def test_links_and_routes_pass(self):
        for text in ("https://github.com/utente-finto/r/issues/3", "https://github.com/utente-finto/r/pull/4",
                     "https://github.com/o/macchina-finta/pull/4", "vedi https://github.com/o/r/issues/3.",
                     "https://github.com/o/r#readme", "https://github.com/o/r/blob/main/a/b.py",
                     "e/o", "correggi /api/v1/users", "~5 minuti", "a=b", "/data/lavoro/x", "a/tmp/x",
                     "/homepage", "/tmpx/y", "github.com/o/r", "50% fatto", "ok: 3/5", "#12 e #13",
                     "./tmp/x", "/", "~", "--dir=src/x", "Fase: revisione", "// nota", "a // b", "e//o",
                     "«https://github.com/o/r/issues/3»", "https://github.com/o/r/issues/3!",
                     "(https://github.com/o/r/pull/4).", "vedi https://github.com/o/r/issues/3, poi",
                     "“https://github.com/utente-finto/r”", "fatto 👩\u200d💻", "\\n", "\\ x"):
            with self.subTest(text=text):
                self.assertEqual(title(text), [])
        # Limite dichiarato (decisione 19): attaccato a un `:` un percorso passa.
        self.assertEqual(title("casa:/tmp/a"), [])

    def test_notify_link_carries_account_and_repo(self):
        """F1 della revisione finale: nell'avviso su Telegram il nome dell'account e del repo passano sempre, dentro il
        link, anche quando contengono il nome utente o il nome del computer (scelta dell'utente del 30/11/2026); fuori
        dal link gli stessi nomi si fermano."""
        forbidden = outbound.Forbidden(home="/home/casa-finta", host="pc-finto", user="utente-finto")
        for owner, repo in (("prova", "utente-finto"), ("prova", "utente-finto-app"), ("utente-finto", "flow"),
                            ("prova", "pc-finto")):
            with self.subTest(owner=owner, repo=repo):
                text = boardview.notify_text(owner, repo, 7, "decision")
                self.assertIn(f"https://github.com/{owner}/{repo}/issues/7", text)
                self.assertEqual(outbound.check_text(text, forbidden), [])
        self.assertEqual(outbound.check_text("tollgate: utente-finto/flow", forbidden), ["user"])
        self.assertEqual(outbound.check_text("tollgate: su pc-finto", forbidden), ["host"])

    def test_host_key_anywhere(self):
        self.assertIn(outbound.Problem("value", "host"),
                      outbound.check("field_value", {**GOOD["field_value"], "value": {"host": "x"}}, F))
        self.assertIn(outbound.Problem("host", "host"), outbound.check("project", {"title": "T", "host": "x"}, F))
        self.assertIn(outbound.Problem("options", "host"),
                      outbound.check("field", {**GOOD["field"], "options": [{"a": [{"host": 1}]}]}, F))

    def test_normalize_defuses(self):
        payload = {"project": "@team", "title": "@alice guarda", "body": "<!-- x --> e @bob"}
        out = outbound.normalize("draft", payload)
        self.assertEqual(out["title"], "@" + prbody.ZWSP + "alice guarda")
        self.assertEqual(out["project"], "@" + prbody.ZWSP + "team")
        self.assertNotIn("<!--", out["body"])
        self.assertNotIn("-->", out["body"])
        self.assertEqual(out["body"], prbody.defuse(payload["body"]))
        self.assertEqual(payload["title"], "@alice guarda")      # il payload del produttore non cambia
        self.assertEqual(outbound.normalize("field", {**GOOD["field"], "options": ["@a", 5]})["options"],
                         ["@" + prbody.ZWSP + "a", 5])
        # I tipi sbagliati restano come sono: li rifiuta `check`.
        self.assertEqual(outbound.normalize("project", {"title": 5, "x": "@a"}), {"title": 5, "x": "@a"})
        self.assertEqual(outbound.normalize("field_value", GOOD["field_value"]), GOOD["field_value"])
        self.assertEqual(outbound.check("draft", out, F), [])

    def test_submit_normalizes_once(self):
        cs = canary_state(self)
        text = ("@a " * 20 + "x" * 2000)[:1990]
        self.assertEqual((len(text), text.count("@")), (1990, 20))
        payload = {"project": "Bacheca", "title": "@alice", "body": text}
        result = ghqueue.submit(cs.conn, cs.state, cs.cfg, "draft", cs.repo_key, 12, payload, work=cs.work, now=cs.now)
        self.assertEqual(result.outcome, "queued")
        row = cs.conn.execute("SELECT payload FROM gh_queue WHERE key = ?", (result.key,)).fetchone()
        stored = json.loads(row["payload"])
        self.assertEqual(stored, outbound.normalize("draft", payload))
        self.assertNotEqual(stored, outbound.normalize("draft", outbound.normalize("draft", payload)))
        self.assertEqual(stored["title"].count(prbody.ZWSP), 1)
        self.assertEqual(outbound.check("draft", stored, ghqueue.forbidden_now()), [])
        self.assertEqual(result.key, ghqueue.item_key("draft", cs.repo_key, 12, stored))
        # La stessa richiesta dà la stessa chiave e lo stesso JSON: niente da fare.
        again = ghqueue.submit(cs.conn, cs.state, cs.cfg, "draft", cs.repo_key, 12, payload, work=cs.work, now=cs.now)
        self.assertEqual((again.outcome, again.key), ("kept", result.key))

    def test_repo_slug(self):
        self.assertEqual(outbound.repo_slug("github.com/o/r"), ("o", "r"))
        self.assertEqual(outbound.repo_slug("github.com/prova-1/flow.js_x"), ("prova-1", "flow.js_x"))
        for key in ("/tmp/x/remote", "gitlab.com/o/r", "github.com/o", "github.com/o/r/x", "github.com//r",
                    "github.com/O/r", "github.com/o/.", "github.com/o/..", "github.com/-o/r", "github.com/o r/x",
                    "www.github.com/o/r", "github.com/o/r\n", "", "x/github.com/o/r"):
            with self.subTest(key=key):
                self.assertIsNone(outbound.repo_slug(key))

    def test_problems_never_carry_values(self):
        hostile = ["/tmp/segreto-1", "/data/finta-casa/segreto-2", "macchina-finta", "utente-finto", TOKEN_SHAPE,
                   "https://example.com/segreto-3", "segreto\x07-4"]
        payloads = [("project", {"title": h}) for h in hostile]
        payloads += [("field", {**GOOD["field"], "options": hostile}),
                     ("field_value", {**GOOD["field_value"], "value": {"text": hostile[0], "host": hostile[1]}}),
                     ("project", {"title": "T", hostile[0]: hostile[1], "utente-finto": 1, "host": hostile[4]}),
                     ("issue", {"title": hostile, "body": {"a": hostile[3]}, "slot": 7})]
        for kind, payload in payloads:
            with self.subTest(kind=kind, payload=sorted(payload)[:2]):
                problems = outbound.check(kind, payload, F)
                self.assertTrue(problems)
                for p in problems:
                    self.assertIsInstance(p, outbound.Problem)
                    self.assertIn(p.code, outbound.CODES)
                    self.assertTrue(p.field in outbound.KINDS[kind].fields or p.field in ("?", "host", "payload"),
                                    "campo del problema fuori elenco")
                shown = repr(problems)
                self.assertFalse([h for h in hostile if h in shown or h.lower() in shown.lower()],
                                 "un problema porta il valore rifiutato")
        # Un campo non dichiarato con un nome delicato si mostra come «?».
        self.assertIn(outbound.Problem("?", "field"), outbound.check("project", {"title": "T", "/tmp/x": 1}, F))
        self.assertIn(outbound.Problem("?", "field"), outbound.check("project", {"title": "T", "utente_finto": 1},
                                                                     outbound.Forbidden("", "", "utente_finto")))


class AlignKindTest(unittest.TestCase):
    def test_align_kind(self):
        """C4b, decisione 26: `align` porta solo numeri, una colonna, il titolo della bacheca e l'id opaco della
        macchina; senza bacheca (un lavoro senza scheda) bastano issue e `tick`."""
        self.assertEqual(outbound.check("align", {"issue": 3, "tick": 0}, F), [])
        for column in boardview.COLUMNS:
            with self.subTest(column=column):
                self.assertEqual(outbound.check("align", {**GOOD["align"], "status": column}, F), [])
        self.assertTrue(outbound._type_ok("machine", "0123abcd"))
        self.assertEqual(outbound.check("align", {**GOOD["align"], "machine": "macchina-finta"}, F),
                         [outbound.Problem("machine", "type"), outbound.Problem("machine", "host")])
        self.assertEqual(outbound.KINDS["align"].channel, "github")


class ParentCloseKindTest(unittest.TestCase):
    def test_parent_close_kind(self):
        """C5, decisione 8: `parent_close` porta solo numeri, tutti obbligatori; la chiave è la madre con la fetta
        unita, e una seconda richiesta uguale non rifà niente (`keep`)."""
        kind = outbound.KINDS["parent_close"]
        self.assertEqual((kind.key_fields, kind.upsert, kind.channel), (("issue", "child"), "keep", "github"))
        self.assertEqual(kind.required, frozenset({"issue", "child", "n"}))
        self.assertEqual(outbound.check("parent_close", GOOD["parent_close"], F), [])
        for name in ("issue", "child", "n"):
            with self.subTest(field=name):
                self.assertEqual(outbound.check("parent_close", {**GOOD["parent_close"], name: "7"}, F),
                                 [outbound.Problem(name, "type")])
        self.assertEqual(ghqueue.item_key("parent_close", "github.com/prova/flow", 5, GOOD["parent_close"]),
                         ghqueue.item_key("parent_close", "github.com/prova/flow", 5,
                                          {**GOOD["parent_close"], "n": 4}))
        self.assertNotEqual(ghqueue.item_key("parent_close", "github.com/prova/flow", 5, GOOD["parent_close"]),
                            ghqueue.item_key("parent_close", "github.com/prova/flow", 5,
                                             {**GOOD["parent_close"], "child": 6}))


class StampTest(unittest.TestCase):
    def test_stamp_type(self):
        # `stamp` (C4b, decisione 6): `AAAA-MM-GG HH:MM`, ora UTC, data e ora valide. Nessun `Kind` lo usa ancora: si
        # prova dal controllo del tipo.
        for good in ("2026-11-30 14:05", "2026-02-28 00:00", "2024-02-29 23:59"):
            with self.subTest(good=good):
                self.assertTrue(outbound._type_ok("stamp", good))
        for bad in ("2026-11-30T14:05", "2026-11-30 14:05:09", "2026-11-30 14:5", "2026-11-30 24:00",
                    "2026-11-30 14:60", "2026-02-30 10:00", "2025-02-29 10:00", "2026-13-01 10:00",
                    "2026-11-30", " 2026-11-30 14:05", "2026-11-30 14:05\n", "２０２６-11-30 14:05", "",
                    None, 5, ["2026-11-30 14:05"]):
            with self.subTest(bad=repr(bad)):
                self.assertFalse(outbound._type_ok("stamp", bad))


if __name__ == "__main__":
    unittest.main()
