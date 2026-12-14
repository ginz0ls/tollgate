"""La fotografia per il gestionale (C1, Task 8, decisione 8)."""
import builtins
import io
import json
import os
import socket
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from tests.helpers import TempState, board_token
from tollgate_analysis import boardview
from tollgate_analysis.specdoc import SliceEntry
from tollgate_core import (boards, boardtoken, cli, config, db, effects, events, ghqueue, phases, slicing, snapshot,
                           tasks)

T0 = datetime(2026, 11, 21, 10, 0, tzinfo=timezone.utc)
T1 = datetime(2026, 11, 21, 11, 0, tzinfo=timezone.utc)
HOST = "macchina-prova"
KEYS = {"repo_key", "issue", "level", "level_cap", "size", "size_by", "slices", "phase",
        "phase_before_block", "branch", "pr_number", "tasks", "turn", "waiting_user", "waiting",
        "cost", "created", "updated", "last_event_at", "slice_of", "depends_on"}
QUEUE_KEYS = {"state", "reason", "until", "pending", "due", "abandoned", "last_done_at", "notify"}
EMPTY_COUNTS = {"until": None, "pending": 0, "due": 0, "abandoned": 0, "last_done_at": None,
                "notify": {"pending": 0, "abandoned": 0}}


def all_keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from all_keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from all_keys(v)


class SnapshotBase(unittest.TestCase):
    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.conn = db.open_db(self.ts.state)
        self.addCleanup(self.conn.close)
        self.w = phases.create_work(self.conn, repo_key="github.com/o/r", issue=7, level="L1",
                                    now=T0, branch="tg/7-prova")

    def ev(self, type_, data=None, *, session="A", work=True):
        return events.record_event(self.conn, type_, data or {}, now=T1, session=session,
                                   work=self.w if work else None)

    def cost(self, agent, task, tokens):
        self.ev("cost", {"agent": agent, "type": "implementer", "task": task, "tokens": tokens,
                         "by_model": {}, "usd": None, "source": "transcript"})

    def ask(self, tool_use_id, session):
        return self.ev("stop_asked", {"tool_use_id": tool_use_id,
                                      "questions": [{"header": "h", "question": "d?",
                                                     "options": []}]}, session=session)

    def build(self):
        return snapshot.build(self.conn, now=T1, host=HOST, token="absent")

    def work_item(self):
        (item,) = self.build()["works"]
        return item


class SnapshotShapeTest(SnapshotBase):
    def test_snapshot_shape(self):
        tasks.add_task(self.conn, self.w, 1, source="plan", now=T0)
        tasks.add_task(self.conn, self.w, 2, source="plan", now=T0)
        self.cost("a1", 1, 100)
        self.cost("a2", 2, 40)
        self.cost("a1", 1, 250)
        snap = self.build()
        self.assertEqual((snap["v"], snap["host"]), (snapshot.SNAPSHOT_VERSION, HOST))
        self.assertEqual(snapshot.SNAPSHOT_VERSION, 1)
        self.assertEqual(set(snap), {"v", "at", "host", "works", "queue"})
        (item,) = snap["works"]
        self.assertEqual(set(item), KEYS)
        self.assertEqual(item["cost"]["tokens"], 290)
        self.assertEqual(item["cost"]["by_task"], {1: 250, 2: 40})
        self.assertEqual(item["tasks"], {"pending": 2})
        self.assertEqual((item["repo_key"], item["issue"], item["phase"], item["branch"]),
                         ("github.com/o/r", 7, "plan", "tg/7-prova"))
        self.assertEqual((item["turn"], item["waiting"], item["waiting_user"]),
                         ("agent", [], 0))
        self.assertEqual(item["last_event_at"], events.export_events(self.conn, 0)[-1]["at"])
        self.assertEqual((item["slice_of"], item["depends_on"]), (None, []))
        json.dumps(snap, sort_keys=True)

    def test_cost_last_per_agent(self):
        self.cost("a1", 1, 100)
        self.cost("a1", 1, 250)
        self.cost("a2", 1, 50)
        self.assertEqual(self.work_item()["cost"]["tokens"], 300)

    def test_cost_without_task_counts_only_in_total(self):
        self.cost("a1", None, 70)
        self.assertEqual(self.work_item()["cost"], {"tokens": 70, "by_task": {}})

    def test_no_cost(self):
        self.assertEqual(self.work_item()["cost"], {"tokens": 0, "by_task": {}})

    def test_snapshot_skips_closed(self):
        phases.create_work(self.conn, repo_key="github.com/o/r", issue=8, level="L1", now=T0)
        self.conn.execute("UPDATE work_items SET phase = 'closed' WHERE id = ?", (self.w,))
        self.conn.commit()
        self.assertEqual([i["issue"] for i in self.build()["works"]], [8])

    def test_snapshot_pre_c1_work(self):
        self.conn.execute("UPDATE work_items SET size = NULL, size_by = NULL, slices = NULL "
                          "WHERE id = ?", (self.w,))
        self.conn.commit()
        item = self.work_item()
        self.assertEqual((item["size"], item["size_by"], item["slices"]), (None, None, None))

    def test_snapshot_has_no_free_text(self):
        phases.open_block(self.conn, self.ts.state, self.w, "needs_you", "segreto-di-prova",
                          now=T1)
        self.ev("ruling", {"what": "segreto-di-prova", "why": "x", "cost": "y"})
        self.ask("t1", "A")
        snap = self.build()
        text = json.dumps(snap, ensure_ascii=False)
        self.assertNotIn("segreto-di-prova", text)
        found = set(all_keys(snap["works"])) & {"reason", "what", "question", "worktree"}
        self.assertTrue(not found, f"chiavi di testo libero nella fotografia: {sorted(found)}")
        # `queue.reason` (decisione 21) è un valore di un elenco chiuso, non testo libero.
        self.assertEqual(set(snap) - {"works"}, {"v", "at", "host", "queue"})
        self.assertEqual(set(snap["queue"]), QUEUE_KEYS)
        self.assertIn(snap["queue"]["reason"],
                      (None, "no_token", "unsafe_token", "auth", "auth_agent", "rate_limit"))


class WaitingItemsTest(SnapshotBase):
    def items(self):
        return snapshot.waiting_items(self.conn, self.w)

    def test_waiting_items(self):
        self.ask("tA", "A")
        self.ev("stop_answered", {"tool_use_id": "tA", "answers": {}, "source": "tool_response"},
                session="A")
        block = phases.open_block(self.conn, self.ts.state, self.w, "needs_you", "r", now=T1)
        effects.request(self.conn, key="k" * 64, command="git push", work=self.w, sha=None,
                        now=T1)
        self.conn.execute("INSERT INTO intents (work, action, idempotency_key, data, state, at) "
                          "VALUES (?, 'pr', 'pr:1', '{}', 'requested', 'x')", (self.w,))
        self.conn.commit()
        self.ev("subagent_stop", {"id": "x"}, session="B")
        self.ask("tB", "B")
        self.assertEqual(self.items(), [{"kind": "block", "id": block},
                                        {"kind": "effect", "id": effects.effect_id("k" * 64)},
                                        {"kind": "question", "id": "tB"}])
        item = self.work_item()
        self.assertEqual((item["turn"], item["waiting_user"]), ("decision", 3))
        self.assertEqual(item["waiting"], self.items())

    def test_closed_block_and_executed_effect_do_not_wait(self):
        phases.open_block(self.conn, self.ts.state, self.w, "needs_you", "r", now=T1)
        self.conn.execute("UPDATE blocks SET closed = 'x'")
        effects.request(self.conn, key="k" * 64, command="c", work=self.w, sha=None, now=T1)
        effects.mark_executed(self.conn, key="k" * 64, act_id="a", now=T1)
        self.assertEqual(self.items(), [])

    def test_answers_are_scanned_once_per_snapshot(self):
        """Riga 27: le `stop_answered` si rileggono una volta sola, non una per lavoro."""
        phases.create_work(self.conn, repo_key="github.com/o/r", issue=8, level="L1", now=T0,
                           branch="tg/8-prova")
        self.ask("t1", "A")
        scans = []
        self.conn.set_trace_callback(
            lambda sql: scans.append(sql) if "type = 'stop_answered'" in sql else None)
        try:
            items = self.build()["works"]
        finally:
            self.conn.set_trace_callback(None)
        self.assertEqual(len(items), 2)
        self.assertEqual(len(scans), 1, scans)

    def test_unanswered_question_expires(self):
        cases = {
            "act": (lambda: self.ev("act", {"type": "approve"}, session="U"), []),
            "session_start of another session": (
                lambda: self.ev("session_start", {"source": "startup"}, session="Z"), []),
            "second question": (lambda: self.ask("t2", "A"), [{"kind": "question", "id": "t2"}]),
            "only subagent_stop and cost": (
                lambda: (self.ev("subagent_stop", {"id": "x"}, session="B"),
                         self.cost("a1", 1, 5)), [{"kind": "question", "id": "t1"}]),
        }
        for name, (after, expected) in cases.items():
            with self.subTest(name):
                self.conn.execute("DELETE FROM events")
                self.conn.commit()
                self.ask("t1", "A")
                after()
                self.assertEqual(self.items(), expected)

    def test_act_of_another_work_does_not_close(self):
        other = phases.create_work(self.conn, repo_key="github.com/o/r", issue=9, level="L1",
                                   now=T0)
        self.ask("t1", "A")
        events.record_event(self.conn, "act", {}, now=T1, session="U", work=other)
        self.assertEqual(self.items(), [{"kind": "question", "id": "t1"}])

    def test_question_without_tool_use_id_never_waits(self):
        self.ev("stop_asked", {"tool_use_id": None, "questions": []})
        self.assertEqual(self.items(), [])

    def test_pr_open_counts_user(self):
        self.conn.execute("UPDATE work_items SET phase = 'pr_open' WHERE id = ?", (self.w,))
        self.conn.commit()
        item = self.work_item()
        self.assertEqual((item["turn"], item["waiting_user"], item["waiting"]), ("user", 1, []))


class QueueSnapshotTest(SnapshotBase):
    """Il campo `queue` (C4a, decisione 21): lo stato della coda da `ghqueue.summary`, senza cambiare `v`."""

    def put(self, issue, *, abandon=False):
        payload = {"title": "T", "body": "B", "slot": "s1"}
        key = ghqueue.item_key("issue", "github.com/o/r", issue, payload)
        ghqueue._enqueue(self.conn, "issue", "github.com/o/r", issue, payload, work=None, upsert="keep", key=key,
                         now=T0)
        if abandon:
            ident = self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (key,)).fetchone()[0]
            ghqueue.abandon(self.conn, ident, now=T0)

    def test_snapshot_has_queue(self):
        self.put(12)
        self.put(13, abandon=True)
        snap = snapshot.build(self.conn, now=T1, host=HOST, token="present")
        self.assertEqual(set(snap), {"v", "at", "host", "works", "queue"})
        self.assertEqual(snapshot.SNAPSHOT_VERSION, 1)
        self.assertEqual(snap["v"], 1)
        self.assertEqual(set(snap["queue"]), QUEUE_KEYS)
        self.assertEqual(snap["queue"], ghqueue.summary(self.conn, now=T1, token="present"))
        self.assertEqual({k: snap["queue"][k] for k in ("state", "reason", "pending", "due", "abandoned")},
                         {"state": "on", "reason": None, "pending": 1, "due": 1, "abandoned": 1})
        json.dumps(snap, sort_keys=True)

    def test_queue_off_no_token(self):
        self.put(12)
        queue = self.build()["queue"]
        self.assertEqual((queue["state"], queue["reason"], queue["pending"]), ("off", "no_token", 1))
        queue = snapshot.build(self.conn, now=T1, host=HOST, token="unsafe")["queue"]
        self.assertEqual((queue["state"], queue["reason"]), ("off", "unsafe_token"))

    def test_unreadable_block_keeps_snapshot(self):
        """m13: un blocco illeggibile in `meta` non fa cadere la fotografia dei lavori: `queue` ha lo stato
        dal solo token (contatori a 0)."""
        with db.tx(self.conn):
            self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                              (ghqueue.BLOCK_KEY, "non è JSON"))
        snap = snapshot.build(self.conn, now=T1, host=HOST, token="present")
        self.assertEqual(len(snap["works"]), 1)
        self.assertEqual(snap["queue"], ghqueue.summary_without_db(token="present"))

    def test_queue_blocked_auth(self):
        for reason in ("auth", "auth_agent"):
            with self.subTest(reason=reason):
                ghqueue.set_block(self.conn, reason, until=None, strikes=0)
                queue = snapshot.build(self.conn, now=T1, host=HOST, token="present")["queue"]
                self.assertEqual((queue["state"], queue["reason"], queue["until"]), ("blocked", reason, None))


class SliceSnapshotTest(SnapshotBase):
    """Decisione 15: `slice_of` e `depends_on` per lavoro, solo numeri; un `meta` illeggibile non rompe niente."""
    CANARY = "titolo-canarino-della-fetta"
    CFG = config.load_config_text('schema_version = 1\n[gate]\nmode = "detect"\n')

    def work(self, issue):
        return phases.create_work(self.conn, repo_key="github.com/o/r", issue=issue, level="L2", now=T0)

    def items(self):
        return {item["issue"]: item for item in self.build()["works"]}

    def set_meta(self, key, text):
        with db.tx(self.conn):
            self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, text))

    def test_snapshot_slice_fields(self):
        board_token(self)
        ents = [SliceEntry(1, self.CANARY + "-1", None), SliceEntry(2, self.CANARY + "-2", None),
                SliceEntry(3, self.CANARY + "-3", (2,))]
        result = slicing.plan_slices(self.conn, self.ts.state, self.CFG, phases.get_work(self.conn, self.w),
                                     spec_path="docs/spec.md", entries=ents, now=T0, session="sessione-prova")
        self.assertEqual(result.outcome, "queued")
        later = self.work(13)
        slicing.record_slice_of(self.conn, later, mother=7, k=3, n=3, deps=(2, 1))
        unknown = self.work(14)
        slicing.record_slice_of(self.conn, unknown, mother=None, k=None, n=None, deps=())
        self.work(15)
        items = self.items()
        self.assertEqual((items[7]["slice_of"], items[7]["depends_on"]),
                         ({"mother": 7, "k": 1, "n": 3, "plan": {"1": [], "2": [1], "3": [1, 2]}}, []))
        self.assertEqual((items[13]["slice_of"], items[13]["depends_on"]), ({"mother": 7, "k": 3, "n": 3}, [1, 2]))
        self.assertEqual((items[14]["slice_of"], items[14]["depends_on"]),
                         ({"mother": None, "k": None, "n": None}, []))
        self.assertEqual((items[15]["slice_of"], items[15]["depends_on"]), (None, []))
        # Solo numeri: il titolo della fetta resta nella coda, mai nella fotografia.
        self.assertIn(self.CANARY, " ".join(r["payload"] for r in self.conn.execute("SELECT payload FROM gh_queue")))
        self.assertNotIn(self.CANARY, json.dumps(self.build(), ensure_ascii=False))
        # Il riassunto delle bacheche (C4b) è lo stesso.
        self.assertEqual(snapshot.work_summary(self.conn, phases.get_work(self.conn, later))["depends_on"], [1, 2])

    def test_snapshot_bad_slice_meta_does_not_break(self):
        later = self.work(13)
        # L'ultimo è annidato a fondo (minore 41 della revisione finale): `RecursionError` in `json.loads`.
        for bad in ("{rotto", "[]", json.dumps({"v": 1, "n": "tre"}), json.dumps({"v": 2}), "[" * 200000):
            with self.subTest(bad=bad[:20]):
                self.set_meta(f"{slicing.PLAN_PREFIX}{self.w}", bad)
                self.set_meta(f"{slicing.OF_PREFIX}{later}", bad)
                items = self.items()
                for issue in (7, 13):
                    self.assertEqual((items[issue]["slice_of"], items[issue]["depends_on"]), (None, []))
                for work in (self.w, later):
                    row = phases.get_work(self.conn, work)
                    self.assertEqual(snapshot.work_summary(self.conn, row)["slice_of"], None)
                    self.assertIn(boardview.STATUS_FIELD, boards._values(self.conn, row, []))

    def test_snapshot_version_unchanged(self):
        slicing.record_slice_of(self.conn, self.w, mother=3, k=2, n=2, deps=(1,))
        snap = self.build()
        self.assertEqual((snapshot.SNAPSHOT_VERSION, snap["v"]), (1, 1))
        self.assertEqual(set(snap), {"v", "at", "host", "works", "queue"})
        (item,) = snap["works"]
        self.assertEqual(set(item), KEYS)
        self.assertEqual((item["slice_of"], item["depends_on"]), ({"mother": 3, "k": 2, "n": 2}, [1]))


class CliSnapshotTest(unittest.TestCase):
    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)

    def run_cli(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"TOLLGATE_STATE": str(self.ts.dir)}), \
                mock.patch.object(socket, "gethostname", return_value=HOST), \
                redirect_stdout(out):
            code = cli.main(["snapshot"])
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())

    def test_cli_snapshot_without_db(self):
        snap = self.run_cli()
        self.assertEqual((snap["v"], snap["host"], snap["works"]), (1, HOST, []))
        self.assertIn("at", snap)
        self.assertEqual(snap["queue"], {"state": "off", "reason": "no_token", **EMPTY_COUNTS})
        self.assertFalse(self.ts.state.db_path.exists())

    def test_snapshot_without_db_has_queue(self):
        """Senza DB la coda viene dal solo token: contatori a 0, nessun DB creato (D10)."""
        board_token(self)
        snap = self.run_cli()
        self.assertEqual(set(snap), {"v", "at", "host", "works", "queue"})
        self.assertEqual(snap["queue"], {"state": "on", "reason": None, **EMPTY_COUNTS})
        self.assertEqual(snap["queue"], ghqueue.summary_without_db(token="present"))
        self.assertFalse(self.ts.state.db_path.exists())

    def test_cli_snapshot_with_db_reads_token_state(self):
        db.open_db(self.ts.state).close()
        self.assertEqual(self.run_cli()["queue"]["state"], "off")
        board_token(self)
        self.assertEqual(self.run_cli()["queue"], {"state": "on", "reason": None, **EMPTY_COUNTS})

    def test_snapshot_does_not_open_token(self):
        """La fotografia guarda il file del token solo con `boardtoken.status` (`lstat`): mai un `open` del suo
        percorso, con e senza DB. Lo stato `on` prova che il token è stato guardato."""
        token = str(board_token(self))
        opened = []

        def spy(real):
            def wrapper(file, *args, **kwargs):
                if isinstance(file, (str, bytes, os.PathLike)):
                    opened.append(os.fsdecode(file))
                return real(file, *args, **kwargs)
            return wrapper

        for with_db in (False, True):
            with self.subTest(with_db=with_db):
                if with_db:
                    db.open_db(self.ts.state).close()
                opened.clear()
                with mock.patch.object(builtins, "open", spy(builtins.open)), \
                        mock.patch.object(io, "open", spy(io.open)), \
                        mock.patch.object(os, "open", spy(os.open)):
                    snap = self.run_cli()
                self.assertEqual(snap["queue"]["state"], "on")
                self.assertTrue(self.ts.state.db_path.exists() is with_db, "DB inatteso")
                self.assertFalse(any(os.path.abspath(p) == token for p in opened), "file del token aperto")
                self.assertFalse(any(Path(p).name == boardtoken.TOKEN_NAME for p in opened),
                                 "file del token aperto")


if __name__ == "__main__":
    unittest.main()
