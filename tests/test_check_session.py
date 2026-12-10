import json
import sqlite3
import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from tests.hookkit import SESSION, T0, Lab, sample
from tests.helpers import board_token
from tollgate_checks import session
from tollgate_core import boardtoken, db, ghqueue, phases, sessions, subagents
from tollgate_core.paths import program_command

PROG = "python3 /plugin/bin/tollgate"


def start_payload(lab, session, cwd=None, source="startup"):
    return sample("SessionStart-none", session_id=session, cwd=str(cwd or lab.wt), source=source)


def context_of(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class SessionStartTest(unittest.TestCase):
    def test_binds_new_session_in_worktree(self):
        lab = Lab()
        try:
            r = lab.hook(start_payload(lab, "s-nuova"))
            self.assertEqual(r.exit, 0)
            self.assertIn("s-nuova", json.loads(phases.get_work(lab.conn, lab.work)["sessions"]))
            self.assertTrue((lab.ts.dir / "bound" / "s-nuova").is_file())
            ctx = context_of(r)
            self.assertIn("#7", ctx)
            self.assertIn("execution", ctx)
            self.assertLessEqual(len(ctx.splitlines()), 10)
            self.assertLessEqual(len(ctx), 1500)
        finally:
            lab.close()

    def test_session_start_recorded(self):
        def started(lab):
            return [(r["work"], json.loads(r["data"])) for r in lab.conn.execute(
                "SELECT work, data FROM events WHERE type = 'session_start' ORDER BY seq")]
        lab = Lab()
        try:
            lab.hook(start_payload(lab, SESSION, source="resume"))        # sessione legata
            lab.hook(start_payload(lab, "s-nuova"))                       # nuova, nel worktree
            self.assertEqual(started(lab), [(lab.work, {"source": "resume"}),
                                            (lab.work, {"source": "startup"})])
        finally:
            lab.close()
        lab = Lab(bind=False)
        try:
            lab.hook(start_payload(lab, "s-fuori", cwd=lab.main))
            self.assertEqual(started(lab), [(None, {"source": "startup"})])
        finally:
            lab.close()

    def test_session_start_source_is_a_trimmed_string_or_none(self):
        """Riga 20: `source` non stringa diventa nullo, una stringa lunga si taglia."""
        for given, saved in (("x" * 100, "x" * 32), (["resume"], None), (7, None)):
            with self.subTest(given=str(given)[:10]):
                lab = Lab()
                try:
                    payload = start_payload(lab, SESSION)
                    payload["source"] = given
                    lab.hook(payload)
                    row = lab.conn.execute(
                        "SELECT data FROM events WHERE type = 'session_start'").fetchone()
                    self.assertEqual(json.loads(row["data"]), {"source": saved})
                finally:
                    lab.close()

    def test_session_start_without_source(self):
        lab = Lab()
        try:
            payload = start_payload(lab, SESSION)
            payload.pop("source", None)
            lab.hook(payload)
            row = lab.conn.execute("SELECT data FROM events WHERE type = 'session_start'").fetchone()
            self.assertEqual(json.loads(row["data"]), {"source": None})
        finally:
            lab.close()

    def test_main_checkout_does_not_bind(self):
        lab = Lab(bind=False)
        try:
            lab.hook(start_payload(lab, "s-fuori", cwd=lab.main))
            self.assertNotIn("s-fuori", json.loads(phases.get_work(lab.conn,
                                                                   lab.work)["sessions"]))
        finally:
            lab.close()

    def test_interrupts_only_dead_sessions(self):
        lab = Lab()
        try:
            sessions.touch(lab.conn, "morta", now=T0 - timedelta(hours=2))
            sessions.touch(lab.conn, "viva", now=lab.now)
            for aid, sess in (("a-morto", "morta"), ("a-vivo", "viva")):
                subagents.start(lab.conn, agent_id=aid, type_="tollgate:implementer",
                                session=sess, work=lab.work, task=None, base_sha=lab.base,
                                fingerprint="f", now=T0)
            lab.hook(start_payload(lab, SESSION, source="resume"))
            self.assertEqual(subagents.get(lab.conn, "a-morto")["state"], "interrupted")
            self.assertEqual(subagents.get(lab.conn, "a-vivo")["state"], "running")
        finally:
            lab.close()

    def test_checkpoint_is_injected(self):
        lab = Lab()
        try:
            cp = lab.wt / "docs/superpowers/reviews/7/checkpoint.md"
            cp.parent.mkdir(parents=True)
            cp.write_text("Prossimo passo: task 3\n")
            r = lab.hook(start_payload(lab, SESSION, source="clear"))
            self.assertIn("Prossimo passo: task 3", context_of(r))
        finally:
            lab.close()

    def test_long_checkpoint_keeps_its_last_lines(self):
        lab = Lab()
        try:
            cp = lab.wt / "docs/superpowers/reviews/7/checkpoint.md"
            cp.parent.mkdir(parents=True)
            cp.write_text("\n".join(f"riga {i}" for i in range(1, 40))
                          + "\nProssimo passo: task 3 ULTIMO\n")
            r = lab.hook(start_payload(lab, SESSION, source="clear"))
            ctx = context_of(r)
            self.assertIn("Prossimo passo: task 3 ULTIMO", ctx)
            self.assertLessEqual(len(ctx.splitlines()), 10)
            self.assertLessEqual(len(ctx), 1500)
        finally:
            lab.close()

    def test_orphan_tg_branch_points_to_adopt(self):
        lab = Lab(work=False)
        try:
            r = lab.hook(start_payload(lab, "s1"))
            self.assertIn("/tollgate:adopt #7", context_of(r))
        finally:
            lab.close()


def summary(state="on", reason=None, abandoned=0, until=None):
    return {"state": state, "reason": reason, "until": until, "pending": 3, "due": 1, "abandoned": abandoned,
            "last_done_at": None}


def put(conn, issue, *, abandon=False):
    payload = {"title": "T", "body": "B", "slot": "s1"}
    key = ghqueue.item_key("issue", "github.com/o/r", issue, payload)
    ghqueue._enqueue(conn, "issue", "github.com/o/r", issue, payload, work=None, upsert="keep", key=key, now=T0)
    if abandon:
        ident = conn.execute("SELECT id FROM gh_queue WHERE key = ?", (key,)).fetchone()[0]
        ghqueue.abandon(conn, ident, now=T0)


def board_lines(ctx: str) -> list[str]:
    return [line for line in ctx.splitlines() if line.startswith("tollgate: bacheche:")]


class QueueLineTest(unittest.TestCase):
    """La riga delle bacheche all'avvio di sessione (C4a, decisione 22)."""

    def test_session_line_forms(self):
        cases = (
            (summary(abandoned=2), f"tollgate: bacheche: 2 scritte abbandonate: {PROG} board status"),
            (summary(abandoned=1), f"tollgate: bacheche: 1 scritta abbandonata: {PROG} board status"),
            (summary("blocked", "auth"), f"tollgate: bacheche: coda ferma: token rifiutato: {PROG} board token set"),
            (summary("blocked", "auth_agent"), "tollgate: bacheche: coda ferma: gh non autenticato: gh auth login"),
            (summary("off", "unsafe_token"),
             f"tollgate: bacheche: coda ferma: token non sicuro: {PROG} board token status"),
            (summary("blocked", "auth", abandoned=4),
             f"tollgate: bacheche: 4 scritte abbandonate, coda ferma: token rifiutato: {PROG} board token set"),
            (summary("blocked", "auth_agent", abandoned=2),
             "tollgate: bacheche: 2 scritte abbandonate, coda ferma: gh non autenticato: gh auth login"),
            (summary("off", "unsafe_token", abandoned=3),
             f"tollgate: bacheche: 3 scritte abbandonate, coda ferma: token non sicuro: {PROG} board token status"),
        )
        for given, line in cases:
            with self.subTest(line=line):
                self.assertEqual(session.queue_line(given, PROG), line)

    def test_session_line_notify_failures(self):
        """C4b, decisione 24: le `notify` abbandonate (un fallimento vero; le saltate vanno `done` e non contano), una
        riga sola con il rimedio della parte più grave."""
        def given(notify, **kw):
            return {**summary(**kw), "notify": {"pending": 5, "abandoned": notify}}
        cases = (
            (given(0), None),
            (given(1), f"tollgate: bacheche: 1 avviso Telegram non mandato: {PROG} board telegram status"),
            (given(3, abandoned=2),
             f"tollgate: bacheche: 2 scritte abbandonate, 3 avvisi Telegram non mandati: {PROG} board telegram status"),
            (given(2, state="blocked", reason="auth", abandoned=1),
             "tollgate: bacheche: 1 scritta abbandonata, coda ferma: token rifiutato, 2 avvisi Telegram non mandati: "
             f"{PROG} board token set"),
            (given(2, state="off", reason="no_token"),
             f"tollgate: bacheche: 2 avvisi Telegram non mandati: {PROG} board telegram status"),
        )
        for value, line in cases:
            with self.subTest(line=line):
                self.assertEqual(session.queue_line(value, PROG), line)
        # Una riga sola anche attraverso il hook: una voce `github` e una `notify` abbandonate, il blocco `auth`.
        board_token(self)
        lab = Lab()
        self.addCleanup(lab.close)
        put(lab.conn, 5, abandon=True)
        key = ghqueue.item_key("notify", "github.com/o/r", 5, {"issue": 5})
        # Il lavoro della voce è aperto: un avviso perso di un lavoro chiuso non conta (minore 58).
        ghqueue._enqueue(lab.conn, "notify", "github.com/o/r", 5, {"issue": 5, "reason": "user", "episode": 1},
                         work=lab.work, upsert="replace", key=key, now=T0)
        ident = lab.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (key,)).fetchone()[0]
        for _ in range(ghqueue.MAX_ATTEMPTS):
            ghqueue.mark_failed(lab.conn, ident, "transient", now=T0)
        ghqueue.set_block(lab.conn, "auth", until=None, strikes=1)
        r = lab.hook(sample("SessionStart-none", session_id=lab.session, cwd=str(lab.wt)))
        lines = board_lines(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("tollgate: bacheche: 1 scritta abbandonata, coda ferma: token rifiutato, "
                                            "1 avviso Telegram non mandato: "), lines[0])
        self.assertTrue(lines[0].endswith(" board token set"), lines[0])

    def test_session_line_for_differences(self):
        """C4b, decisione 26 (e la ruling della riga sola): le differenze da guardare dei lavori aperti sono una parte
        della stessa riga, con il rimedio `board status` se non ce n'è uno più grave."""
        cases = (
            (summary(), {}, None),
            (summary(), {4: ["issue_closed"]}, f"tollgate: bacheche: 1 differenza da guardare: {PROG} board status"),
            (summary(), {4: ["issue_closed", "duplicate_board"], 5: ["other_machine"]},
             f"tollgate: bacheche: 3 differenze da guardare: {PROG} board status"),
            (summary(abandoned=1), {4: ["issue_closed"]},
             f"tollgate: bacheche: 1 scritta abbandonata, 1 differenza da guardare: {PROG} board status"),
            ({**summary("blocked", "auth"), "notify": {"pending": 0, "abandoned": 2}}, {4: ["issue_closed"]},
             "tollgate: bacheche: coda ferma: token rifiutato, 2 avvisi Telegram non mandati, 1 differenza da "
             f"guardare: {PROG} board token set"),
            ({**summary(), "notify": {"pending": 0, "abandoned": 1}}, {4: ["status_moved"]},
             f"tollgate: bacheche: 1 avviso Telegram non mandato, 1 differenza da guardare: {PROG} board telegram "
             "status"),
        )
        for given, reported, line in cases:
            with self.subTest(line=line):
                self.assertEqual(session.queue_line(given, PROG, reported), line)
        self.assertIsNone(session.queue_line(summary(), PROG))
        # Attraverso il hook: le differenze di `board_reported` del lavoro aperto.
        board_token(self)
        lab = Lab()
        self.addCleanup(lab.close)
        lab.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                         ("board_reported", json.dumps({str(lab.work): ["issue_closed"]})))
        r = lab.hook(sample("SessionStart-none", session_id=lab.session, cwd=str(lab.wt)))
        lines = board_lines(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("tollgate: bacheche: 1 differenza da guardare: "), lines[0])
        self.assertTrue(lines[0].endswith(" board status"), lines[0])

    def test_no_line_when_clean(self):
        for given in (summary(), summary("off", "no_token")):
            with self.subTest(given=given):
                self.assertIsNone(session.queue_line(given, PROG))
        # Senza token le voci abbandonate si dicono lo stesso: basta `abandoned > 0` (decisione 22).
        self.assertEqual(session.queue_line(summary("off", "no_token", abandoned=1), PROG),
                         f"tollgate: bacheche: 1 scritta abbandonata: {PROG} board status")

    def test_no_line_for_rate_limit(self):
        self.assertIsNone(session.queue_line(summary("blocked", "rate_limit", until="2026-11-29T10:00:00.000000Z"),
                                             PROG))

    def test_no_line_through_hook_without_token(self):
        """Il caso comune: senza token (la variabile manca) la coda è spenta per `no_token`, e un blocco `auth`
        rimasto in `meta` non conta: nessuna riga."""
        lab = Lab()
        try:
            ghqueue.set_block(lab.conn, "auth", until=None, strikes=0)
            ctx = context_of(lab.hook(start_payload(lab, SESSION)))
            self.assertIn("#7", ctx)
            self.assertEqual(board_lines(ctx), [])
        finally:
            lab.close()

    def test_session_line_with_work(self):
        board_token(self)
        lab = Lab()
        try:
            ghqueue.set_block(lab.conn, "auth", until=None, strikes=0)
            ctx = context_of(lab.hook(start_payload(lab, SESSION)))
            command = program_command(lab.plugin_root / "bin" / "tollgate")
            self.assertEqual(board_lines(ctx),
                             [f"tollgate: bacheche: coda ferma: token rifiutato: {command} board token set"])
            self.assertIn("#7", ctx)
        finally:
            lab.close()

    def test_session_line_without_work(self):
        """Una sessione non legata dalla radice del repo: nessun lavoro, la riga c'è lo stesso (un'iniezione a sé)."""
        board_token(self)
        lab = Lab(bind=False)
        try:
            put(lab.conn, 12, abandon=True)
            put(lab.conn, 13, abandon=True)
            ctx = context_of(lab.hook(start_payload(lab, "s-fuori", cwd=lab.main)))
            command = program_command(lab.plugin_root / "bin" / "tollgate")
            self.assertEqual(board_lines(ctx), [f"tollgate: bacheche: 2 scritte abbandonate: {command} board status"])
            self.assertNotIn("#7", ctx)
        finally:
            lab.close()

    def test_unreadable_block_keeps_session_start(self):
        """Un blocco illeggibile in `meta` non fa perdere l'avvio: niente riga delle bacheche, il resto c'è."""
        board_token(self)
        lab = Lab()
        try:
            with db.tx(lab.conn):
                lab.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                                 (ghqueue.BLOCK_KEY, "non è JSON"))
            ctx = context_of(lab.hook(start_payload(lab, SESSION)))
            self.assertIn("#7", ctx)
            self.assertEqual(board_lines(ctx), [])
            self.assertNotIn("in errore", ctx)
        finally:
            lab.close()

    def test_unsafe_token_through_hook(self):
        """m15: un file del token davvero non sicuro (permessi 0644) dà la riga attraverso l'hook."""
        board_token(self, mode=0o644)
        lab = Lab()
        try:
            ctx = context_of(lab.hook(start_payload(lab, SESSION)))
            command = program_command(lab.plugin_root / "bin" / "tollgate")
            self.assertEqual(board_lines(ctx),
                             [f"tollgate: bacheche: coda ferma: token non sicuro: {command} board token status"])
            self.assertIn("#7", ctx)
        finally:
            lab.close()

    def test_unexpected_error_keeps_session_start(self):
        """m12: un errore inatteso nel calcolo della riga accessoria non fa cadere il controllo `session`."""
        board_token(self)
        lab = Lab()
        try:
            with mock.patch.object(boardtoken, "status", side_effect=RuntimeError("prova")):
                r = lab.hook(start_payload(lab, "s-nuova"))
            ctx = context_of(r)
            self.assertIn("#7", ctx)
            self.assertEqual(board_lines(ctx), [])
            self.assertNotIn("in errore", ctx)
            self.assertIn("s-nuova", json.loads(phases.get_work(lab.conn, lab.work)["sessions"]))
        finally:
            lab.close()

    def test_sqlite_error_is_not_swallowed(self):
        """m12: un errore del DB sale, come per ogni altro controllo (lo tratta il runner)."""
        ctx = SimpleNamespace(db=None, now=T0, state=None, plugin_bin=None)
        with mock.patch.object(boardtoken, "status", return_value=("present", None)), \
                mock.patch.object(ghqueue, "summary", side_effect=sqlite3.OperationalError("prova")):
            with self.assertRaises(sqlite3.OperationalError):
                session._queue_line(ctx)

    def test_line_within_budget(self):
        """Stato e checkpoint pieni (D1): attraverso `run_hook`, che rifà il budget, restano la riga delle
        bacheche e l'ultima riga del checkpoint, entro 10 righe e 1.500 caratteri."""
        board_token(self)
        lab = Lab()
        try:
            for n in range(3):
                phases.open_block(lab.conn, lab.ts.state, lab.work, "needs_you", f"motivo {n} " + "m" * 200, now=T0)
            from tollgate_core import tasks
            for n in (1, 2, 3):
                tasks.add_task(lab.conn, lab.work, n, source="plan", now=T0)
            for issue in range(20, 32):
                put(lab.conn, issue, abandon=True)
            ghqueue.set_block(lab.conn, "auth", until=None, strikes=0)
            cp = lab.wt / "docs/superpowers/reviews/7/checkpoint.md"
            cp.parent.mkdir(parents=True)
            cp.write_text("\n".join(f"riga {i} " + "c" * 400 for i in range(1, 40))
                          + "\nProssimo passo: task 3 ULTIMO\n")
            ctx = context_of(lab.hook(start_payload(lab, SESSION, source="clear")))
            command = program_command(lab.plugin_root / "bin" / "tollgate")
            self.assertEqual(board_lines(ctx), [f"tollgate: bacheche: 12 scritte abbandonate, coda ferma: token "
                                                f"rifiutato: {command} board token set"])
            self.assertEqual(ctx.splitlines()[-1], "Prossimo passo: task 3 ULTIMO")
            self.assertLessEqual(len(ctx.splitlines()), 10)
            self.assertLessEqual(len(ctx), 1500)
            self.assertNotIn("…", ctx)
        finally:
            lab.close()


if __name__ == "__main__":
    unittest.main()
