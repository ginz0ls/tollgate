"""`tollgate_core.ghqueue`: la coda delle scritture verso GitHub e il blocco in `meta` (C4a, decisioni 11-14). Il rischio
da chiudere: una sostituzione persa durante lo svuotamento, un lavoro che salta l'ordine, un'attesa sbagliata, il testo
d'un errore salvato nello stato."""
import json
import sqlite3
import unittest
from datetime import timedelta
from unittest import mock

from tests.helpers import TempState
from tollgate_analysis import outbound
from tollgate_analysis.outbound import KINDS
from tollgate_core import clock, db, events, ghqueue
from tollgate_hooks.context import ReadDb

T0 = clock.parse("2026-11-29T10:00:00.000000Z")
REPO = "github.com/prova/flow"


class QueueCase(unittest.TestCase):
    def setUp(self):
        self.t = TempState()
        self.addCleanup(self.t.cleanup)
        self.conn = db.open_db(self.t.state)
        self.addCleanup(self.conn.close)

    def put(self, kind, payload, *, issue=12, work=None, now=T0, repo=REPO):
        key = ghqueue.item_key(kind, repo, issue, payload)
        upsert = KINDS[kind].upsert
        outcome = ghqueue._enqueue(self.conn, kind, repo, issue, payload, work=work, upsert=upsert,
                                   key=key, now=now)
        return outcome, key

    def row(self, key):
        return self.conn.execute("SELECT * FROM gh_queue WHERE key = ?", (key,)).fetchone()

    def ident(self, key):
        return self.row(key)["id"]


class ItemKeyTest(unittest.TestCase):
    def test_item_key_uses_key_fields(self):
        self.assertEqual(ghqueue.item_key("project", REPO, None, {"title": "Bacheca"}),
                         f"project|{REPO}|0|Bacheca")
        self.assertEqual(ghqueue.item_key("field_value", REPO, 12,
                                          {"project": "B", "target": "issue", "issue": 13, "field": "Fase",
                                           "value": {"option": "x"}}),
                         f"field_value|{REPO}|12|B|issue|13|Fase")
        # Un campo assente vale la stringa vuota (`field_value.issue` con `target = "draft"`).
        self.assertEqual(ghqueue.item_key("field_value", REPO, 12,
                                          {"project": "B", "target": "draft", "field": "Fase"}),
                         f"field_value|{REPO}|12|B|draft||Fase")
        # I campi che non sono nella chiave non la cambiano.
        self.assertEqual(ghqueue.item_key("draft", REPO, 12, {"project": "B", "title": "uno"}),
                         ghqueue.item_key("draft", REPO, 12, {"project": "B", "title": "due"}))
        self.assertEqual(ghqueue.item_key("assignee", REPO, 12, {"issue": 12, "on": "yes"}),
                         ghqueue.item_key("assignee", REPO, 12, {"issue": 12, "on": "no"}))

    def test_item_key_separator_in_value_does_not_collide(self):
        a = ghqueue.item_key("field", REPO, None, {"project": "a|b", "name": "c"})
        b = ghqueue.item_key("field", REPO, None, {"project": "a", "name": "b|c"})
        self.assertNotEqual(a, b)

    def test_item_key_escapes_percent(self):
        self.assertEqual(ghqueue.item_key("project", REPO, None, {"title": "50% a|b"}),
                         f"project|{REPO}|0|50%25 a%7Cb")
        self.assertNotEqual(ghqueue.item_key("project", REPO, None, {"title": "a%7Cb"}),
                            ghqueue.item_key("project", REPO, None, {"title": "a|b"}))

    def test_item_key_unknown_kind(self):
        with self.assertRaises(ValueError):
            ghqueue.item_key("boh", REPO, None, {})


class EnqueueTest(QueueCase):
    def test_new_item_is_queued_pending_and_due_now(self):
        outcome, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, work=None)
        self.assertEqual(outcome, "queued")
        r = self.row(key)
        self.assertEqual((r["kind"], r["repo_key"], r["issue"], r["state"], r["rev"], r["attempts"]),
                         ("issue", REPO, 12, "pending", 1, 0))
        self.assertEqual(r["next_at"], clock.fmt(T0))
        self.assertEqual(json.loads(r["payload"]), {"title": "T", "body": "B", "slot": "s1"})

    def test_keep_ignores_existing(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        outcome, key2 = self.put("issue", {"title": "altro", "body": "altro", "slot": "s1"})
        self.assertEqual((outcome, key2), ("kept", key))
        self.assertEqual(json.loads(self.row(key)["payload"])["title"], "T")
        self.assertEqual(self.row(key)["rev"], 1)
        # Anche su una voce `done` (e `abandoned`): una creazione non si rifà da sola.
        self.assertTrue(ghqueue.mark_done(self.conn, self.ident(key), 1, {"number": 40}, now=T0))
        self.assertEqual(self.put("issue", {"title": "altro", "body": "x", "slot": "s1"})[0], "kept")
        self.assertEqual(self.row(key)["state"], "done")
        _, k2 = self.put("issue", {"title": "T", "body": "B", "slot": "s2"})
        self.assertTrue(ghqueue.abandon(self.conn, self.ident(k2), now=T0))
        self.assertEqual(self.put("issue", {"title": "altro", "body": "x", "slot": "s2"})[0], "kept")
        self.assertEqual(self.row(k2)["state"], "abandoned")

    def test_replace_bumps_rev(self):
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
        outcome, _ = self.put("draft", {"project": "B", "title": "due", "body": ""})
        self.assertEqual(outcome, "replaced")
        r = self.row(key)
        self.assertEqual((r["rev"], r["state"]), (2, "pending"))
        self.assertEqual(json.loads(r["payload"])["title"], "due")
        # Una voce `done` torna `pending` con `attempts == 0`.
        ghqueue.mark_failed(self.conn, r["id"], "transient", now=T0)
        self.assertTrue(ghqueue.mark_done(self.conn, r["id"], 2, {"id": "DI_1"}, now=T0))
        later = T0 + timedelta(hours=1)
        self.assertEqual(self.put("draft", {"project": "B", "title": "tre", "body": ""}, now=later)[0],
                         "replaced")
        r = self.row(key)
        self.assertEqual((r["rev"], r["state"], r["attempts"], r["error_class"]), (3, "pending", 0, None))
        self.assertEqual(r["next_at"], clock.fmt(later))
        # Lo stesso payload su una voce `pending` o `done`: `kept`, `rev` e stato invariati.
        self.assertEqual(self.put("draft", {"project": "B", "title": "tre", "body": ""})[0], "kept")
        self.assertEqual((self.row(key)["rev"], self.row(key)["state"]), (3, "pending"))
        self.assertTrue(ghqueue.mark_done(self.conn, r["id"], 3, {"id": "DI_1"}, now=T0))
        self.assertEqual(self.put("draft", {"project": "B", "title": "tre", "body": ""})[0], "kept")
        self.assertEqual((self.row(key)["rev"], self.row(key)["state"]), (3, "done"))

    def test_abandoned_stays_with_same_payload(self):
        # Un produttore che ripete a ogni hook un valore che GitHub rifiuta: l'abbandono tiene.
        payload = {"project": "B", "target": "issue", "issue": 12, "field": "Fase", "value": {"option": "x"}}
        _, key = self.put("field_value", payload)
        for name in ("rejected",) * 3:
            ghqueue.mark_failed(self.conn, self.ident(key), name, now=T0)
        self.assertEqual(self.row(key)["state"], "abandoned")
        for _ in range(3):
            self.assertEqual(self.put("field_value", payload, now=T0 + timedelta(hours=1))[0], "kept")
            self.assertEqual(ghqueue.due(self.conn, now=T0 + timedelta(days=1)), [])
        r = self.row(key)
        self.assertEqual((r["state"], r["rev"], r["attempts"]), ("abandoned", 1, 3))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 1)
        # Si riapre solo con un payload diverso, o con `retry`.
        self.assertEqual(self.put("field_value", {**payload, "value": {"option": "y"}})[0], "replaced")
        self.assertEqual((self.row(key)["state"], self.row(key)["rev"]), ("pending", 2))

    def test_replace_updates_work(self):
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""}, issue=None, work=None)
        insert = ("INSERT INTO work_items (repo_key, issue, level, phase, created, updated) "
                  "VALUES (?, 7, 'L1', 'plan', 'x', 'x')")
        work = self.conn.execute(insert, (REPO,)).lastrowid
        self.put("draft", {"project": "B", "title": "due", "body": ""}, issue=None, work=work)
        self.assertEqual(self.row(key)["work"], work)

    def test_replace_on_pending_resets_attempts_and_restarts(self):
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
        for _ in range(6):
            ghqueue.mark_failed(self.conn, self.ident(key), "transient", now=T0)
        self.assertGreater(self.row(key)["next_at"], clock.fmt(T0 + timedelta(hours=12)))
        later = T0 + timedelta(minutes=5)
        self.assertEqual(self.put("draft", {"project": "B", "title": "due", "body": ""}, now=later)[0],
                         "replaced")
        r = self.row(key)
        # Vale l'ultimo valore: riparte subito, senza l'attesa maturata dal payload vecchio; la classe `transient`
        # resta (F4, decisione 10: la prima attesa di una creazione riparte dalla sostituzione).
        self.assertEqual((r["attempts"], r["error_class"], r["next_at"]), (0, "transient", clock.fmt(later)))
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=later)], [key])
        # Il payload nuovo ha tutti i suoi tentativi: un 422 non lo abbandona subito.
        self.assertEqual(ghqueue.mark_failed(self.conn, r["id"], "rejected", now=T0), "retry")

    def test_replace_keeps_transient(self):
        # F4 (decisione 10): dopo un guasto passeggero la sostituzione tiene la classe, così la prima attesa di 60 s
        # di una creazione (`ghdrain._held_by_first_wait`) resta e riparte dall'ultima sostituzione; con un'altra
        # classe la sostituzione la azzera.
        for cls, kept in (("transient", "transient"), ("rejected", None), ("rate_limit", None), ("auth", None)):
            with self.subTest(error_class=cls):
                self.conn.execute("DELETE FROM gh_queue")
                _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
                ghqueue.mark_failed(self.conn, self.ident(key), cls, now=T0)
                later = T0 + timedelta(seconds=20)
                self.assertEqual(self.put("draft", {"project": "B", "title": "due", "body": ""}, now=later)[0],
                                 "replaced")
                r = self.row(key)
                self.assertEqual((r["state"], r["rev"], r["attempts"], r["error_class"], r["next_at"],
                                  r["updated_at"]), ("pending", 2, 0, kept, clock.fmt(later), clock.fmt(later)))
        # Anche su una voce abbandonata dopo un guasto passeggero.
        self.conn.execute("DELETE FROM gh_queue")
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
        for _ in range(ghqueue.MAX_ATTEMPTS):
            ghqueue.mark_failed(self.conn, self.ident(key), "transient", now=T0)
        self.assertEqual(self.row(key)["state"], "abandoned")
        self.put("draft", {"project": "B", "title": "due", "body": ""})
        self.assertEqual((self.row(key)["state"], self.row(key)["error_class"]), ("pending", "transient"))

    def test_peek(self):
        # La voce per chiave, in qualunque stato: payload (nullo se illeggibile), stato, ultima scrittura e
        # risultato di GitHub (l'ultimo, anche dopo una sostituzione). Solo `SELECT`.
        self.assertIsNone(ghqueue.peek(self.conn, "chiave-che-non-c-e"))
        _, key = self.put("assignee", {"issue": 12, "on": "yes"})
        self.assertEqual(ghqueue.peek(self.conn, key),
                         ghqueue.Peek({"issue": 12, "on": "yes"}, "pending", clock.fmt(T0), None))
        later = T0 + timedelta(minutes=1)
        self.assertTrue(ghqueue.mark_done(self.conn, self.ident(key), 1, {"number": 12, "assigned": True},
                                          now=later))
        done = ghqueue.Peek({"issue": 12, "on": "yes"}, "done", clock.fmt(later), {"number": 12, "assigned": True})
        self.assertEqual(ghqueue.peek(self.conn, key), done)
        self.assertEqual(ghqueue.peek(ReadDb(self.conn), key), done)
        self.put("assignee", {"issue": 12, "on": "no"}, now=later + timedelta(minutes=1))
        self.assertEqual(ghqueue.peek(self.conn, key),
                         ghqueue.Peek({"issue": 12, "on": "no"}, "pending",
                                      clock.fmt(later + timedelta(minutes=1)), {"number": 12, "assigned": True}))
        self.assertTrue(ghqueue.abandon(self.conn, self.ident(key), now=later))
        self.assertEqual(ghqueue.peek(self.conn, key).state, "abandoned")
        self.conn.execute("UPDATE gh_queue SET payload = '{guasto', result = '[1]' WHERE key = ?", (key,))
        broken = ghqueue.peek(self.conn, key)
        self.assertEqual((broken.payload, broken.result, broken.state), (None, None, "abandoned"))
        with self.assertRaises(AttributeError):
            broken.state = "done"

    def test_enqueue_rejects_unknown_upsert(self):
        with self.assertRaises(ValueError):
            ghqueue._enqueue(self.conn, "issue", REPO, 1, {}, work=None, upsert="boh", key="k", now=T0)

    def test_mark_done_with_stale_rev_stays_pending(self):
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
        (item,) = ghqueue.due(self.conn, now=T0)
        # Durante la chiamata arriva una sostituzione.
        self.assertEqual(self.put("draft", {"project": "B", "title": "due", "body": ""})[0], "replaced")
        self.assertFalse(ghqueue.mark_done(self.conn, item.id, item.rev, {"id": "DI_1"}, now=T0))
        r = self.row(key)
        self.assertEqual((r["state"], r["rev"]), ("pending", 2))
        self.assertIsNone(ghqueue.result(self.conn, key))
        (again,) = ghqueue.due(self.conn, now=T0)
        self.assertEqual((again.rev, again.payload["title"]), (2, "due"))
        self.assertTrue(ghqueue.mark_done(self.conn, again.id, again.rev, {"id": "DI_1"}, now=T0))
        self.assertEqual(self.row(key)["state"], "done")

    def test_assignee_last_request_wins(self):
        for on in ("no", "yes", "no"):
            self.put("assignee", {"issue": 12, "on": on})
        rows = self.conn.execute("SELECT payload, rev FROM gh_queue").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0]["payload"]), {"issue": 12, "on": "no"})
        self.assertEqual(rows[0]["rev"], 3)

    def test_result_only_when_done(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        self.assertIsNone(ghqueue.result(self.conn, key))
        self.assertIsNone(ghqueue.result(self.conn, "chiave-che-non-c-e"))
        res = {"number": 40, "id": 9040, "node_id": "I_9040"}
        self.assertTrue(ghqueue.mark_done(self.conn, self.ident(key), 1, res, now=T0))
        self.assertEqual(ghqueue.result(self.conn, key), res)
        self.assertEqual(ghqueue.result(ReadDb(self.conn), key), res)

    def test_queue_item_fields(self):
        _, key = self.put("comment", {"issue": 12, "body": "ciao", "slot": "s"}, work=None)
        (item,) = ghqueue.due(self.conn, now=T0)
        self.assertIsInstance(item, ghqueue.QueueItem)
        self.assertEqual((item.kind, item.key, item.repo_key, item.issue, item.work, item.rev, item.state,
                          item.attempts, item.next_at, item.error_class),
                         ("comment", key, REPO, 12, None, 1, "pending", 0, clock.fmt(T0), None))
        self.assertEqual(item.payload, {"issue": 12, "body": "ciao", "slot": "s"})
        with self.assertRaises(AttributeError):
            item.rev = 2


class FailureTest(QueueCase):
    def test_backoff_delays(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        for n, delay in enumerate((60, 300, 1800, 7200, 21600, 86400, 86400), start=1):
            now = T0 + timedelta(days=n)
            self.assertEqual(ghqueue.mark_failed(self.conn, ident, "transient", now=now), "retry")
            r = self.row(key)
            self.assertEqual((r["attempts"], r["state"], r["error_class"]), (n, "pending", "transient"))
            self.assertEqual(r["next_at"], clock.fmt(now + timedelta(seconds=delay)), n)
            self.assertEqual(r["updated_at"], clock.fmt(now))
        self.assertEqual(ghqueue.RETRY_DELAYS_S, (60, 300, 1800, 7200, 21600, 86400))

    def test_abandon_after_8(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        self.assertEqual(ghqueue.MAX_ATTEMPTS, 8)
        outcomes = [ghqueue.mark_failed(self.conn, ident, "transient", now=T0) for _ in range(8)]
        self.assertEqual(outcomes, ["retry"] * 7 + ["abandoned"])
        r = self.row(key)
        self.assertEqual((r["state"], r["attempts"], r["error_class"]), ("abandoned", 8, "transient"))
        self.assertEqual(ghqueue.due(self.conn, now=T0 + timedelta(days=30)), [])

    def test_rejected_abandons_after_3(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        self.assertEqual(ghqueue.MAX_REJECTED, 3)
        self.assertEqual(ghqueue.mark_failed(self.conn, ident, "transient", now=T0), "retry")
        self.assertEqual(ghqueue.mark_failed(self.conn, ident, "rejected", now=T0), "retry")
        # Al terzo tentativo, se l'ultimo è `rejected`.
        self.assertEqual(ghqueue.mark_failed(self.conn, ident, "rejected", now=T0), "abandoned")
        self.assertEqual(self.row(key)["state"], "abandoned")
        # Un terzo tentativo `transient` dopo due `rejected` non abbandona.
        _, key2 = self.put("issue", {"title": "T", "body": "B", "slot": "s2"})
        ident2 = self.ident(key2)
        for cls in ("rejected", "rejected"):
            ghqueue.mark_failed(self.conn, ident2, cls, now=T0)
        self.assertEqual(ghqueue.mark_failed(self.conn, ident2, "transient", now=T0), "retry")
        self.assertEqual(ghqueue.mark_failed(self.conn, ident2, "rejected", now=T0), "abandoned")

    def test_mark_failed_without_count(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        ghqueue.mark_failed(self.conn, ident, "transient", now=T0)
        before = self.row(key)
        later = T0 + timedelta(minutes=5)
        for cls in ("rate_limit", "auth", "transient"):
            self.assertEqual(ghqueue.mark_failed(self.conn, ident, cls, now=later, count=False), "retry")
            r = self.row(key)
            self.assertEqual((r["attempts"], r["next_at"], r["state"]),
                             (before["attempts"], before["next_at"], "pending"))
            self.assertEqual((r["error_class"], r["updated_at"]), (cls, clock.fmt(later)))
        # Mai un abbandono senza contare, anche oltre i tentativi.
        for _ in range(20):
            ghqueue.mark_failed(self.conn, ident, "rejected", now=later, count=False)
        self.assertEqual(self.row(key)["state"], "pending")

    def test_abandon(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        ghqueue.mark_failed(self.conn, ident, "transient", now=T0)
        later = T0 + timedelta(minutes=1)
        self.assertIs(ghqueue.abandon(self.conn, ident, now=later), True)
        r = self.row(key)
        self.assertEqual((r["state"], r["error_class"], r["updated_at"]), ("abandoned", None, clock.fmt(later)))
        self.assertEqual(ghqueue.due(self.conn, now=later, force=True), [])

    def test_abandon_with_stale_rev_keeps_new_payload(self):
        _, key = self.put("draft", {"project": "B", "title": "uno", "body": ""})
        (item,) = ghqueue.due(self.conn, now=T0)
        self.put("draft", {"project": "B", "title": "due", "body": ""})
        self.assertIs(ghqueue.abandon(self.conn, item.id, now=T0, rev=item.rev), False)
        r = self.row(key)
        self.assertEqual((r["state"], r["rev"]), ("pending", 2))
        self.assertIs(ghqueue.abandon(self.conn, item.id, now=T0, rev=2), True)
        self.assertEqual(self.row(key)["state"], "abandoned")

    def test_writes_only_on_pending(self):
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        ident = self.ident(key)
        res = {"number": 40, "id": 9040, "node_id": "I_9040"}
        for _ in range(7):
            ghqueue.mark_failed(self.conn, ident, "transient", now=T0)
        self.assertTrue(ghqueue.mark_done(self.conn, ident, 1, res, now=T0))
        before = tuple(self.row(key))
        later = T0 + timedelta(hours=1)
        self.assertEqual(ghqueue.mark_failed(self.conn, ident, "transient", now=later), "ignored")
        self.assertEqual(ghqueue.mark_failed(self.conn, ident, "auth", now=later, count=False), "ignored")
        self.assertIs(ghqueue.abandon(self.conn, ident, now=later), False)
        self.assertIs(ghqueue.mark_done(self.conn, ident, 1, {"number": 41}, now=later), False)
        self.assertEqual(tuple(self.row(key)), before)
        self.assertEqual(ghqueue.result(self.conn, key), res)
        self.assertEqual(ghqueue.retry(self.conn, None, now=later), 0)
        # Su una voce abbandonata, lo stesso.
        _, k2 = self.put("issue", {"title": "T", "body": "B", "slot": "s2"})
        ghqueue.abandon(self.conn, self.ident(k2), now=T0)
        before = tuple(self.row(k2))
        self.assertEqual(ghqueue.mark_failed(self.conn, self.ident(k2), "rejected", now=later), "ignored")
        self.assertIs(ghqueue.abandon(self.conn, self.ident(k2), now=later), False)
        self.assertIs(ghqueue.mark_done(self.conn, self.ident(k2), 1, res, now=later), False)
        self.assertEqual(tuple(self.row(k2)), before)

    def test_unknown_id(self):
        with self.assertRaises(ValueError):
            ghqueue.mark_failed(self.conn, 999, "transient", now=T0)
        with self.assertRaises(ValueError):
            ghqueue.abandon(self.conn, 999, now=T0)

    def test_retry_resets_abandoned(self):
        _, k1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        _, k2 = self.put("issue", {"title": "T", "body": "B", "slot": "s2"})
        _, k3 = self.put("issue", {"title": "T", "body": "B", "slot": "s3"})
        for _ in range(8):
            ghqueue.mark_failed(self.conn, self.ident(k1), "transient", now=T0)
        ghqueue.abandon(self.conn, self.ident(k2), now=T0)
        later = T0 + timedelta(days=3)
        self.assertEqual(ghqueue.retry(self.conn, self.ident(k1), now=later), 1)
        r = self.row(k1)
        self.assertEqual((r["state"], r["attempts"], r["error_class"], r["next_at"]),
                         ("pending", 0, None, clock.fmt(later)))
        self.assertEqual(self.row(k2)["state"], "abandoned")
        # Una voce non abbandonata non cambia.
        self.assertEqual(ghqueue.retry(self.conn, self.ident(k3), now=later), 0)
        self.assertEqual(ghqueue.retry(self.conn, None, now=later), 1)
        self.assertEqual(self.row(k2)["state"], "pending")
        self.assertEqual(ghqueue.retry(self.conn, None, now=later), 0)

    def test_foreign_mark_and_reopen(self):
        # C4b, decisione 18 (D5, D19): il segno del repo di altri e le voci chiuse senza invio per quel motivo.
        altro = "github.com/prova/altro"
        _, k1 = self.put("assignee", {"issue": 7, "on": "yes"})
        _, k2 = self.put("assignee", {"issue": 8, "on": "yes"}, issue=13)
        _, sent = self.put("assignee", {"issue": 9, "on": "yes"}, issue=14)
        _, other = self.put("assignee", {"issue": 7, "on": "yes"}, repo=altro)
        for key in (k1, k2, other):
            self.assertTrue(ghqueue.mark_done(self.conn, self.ident(key), 1, ghqueue.FOREIGN_RESULT, now=T0))
        self.assertTrue(ghqueue.mark_done(self.conn, self.ident(sent), 1, {"id": "x"}, now=T0))
        self.assertEqual(ghqueue.foreign(self.conn), [])
        ghqueue.set_foreign(self.conn, REPO, now=T0)
        ghqueue.set_foreign(self.conn, altro, now=T0)
        self.assertEqual(ghqueue.foreign(self.conn), sorted([REPO, altro]))
        later = T0 + timedelta(hours=1)
        # Con `ident` solo quella voce, e il segno resta.
        self.assertEqual(ghqueue.reopen_foreign(self.conn, REPO, now=later, ident=self.ident(k1)), 1)
        r = self.row(k1)
        self.assertEqual((r["state"], r["attempts"], r["error_class"], r["next_at"]),
                         ("pending", 0, None, clock.fmt(later)))
        self.assertEqual(self.row(k2)["state"], "done")
        self.assertIn(REPO, ghqueue.foreign(self.conn))
        # Senza `ident` tutte quelle del repo, e il segno si toglie; una voce mandata davvero resta chiusa.
        self.assertEqual(ghqueue.reopen_foreign(self.conn, REPO, now=later), 1)
        self.assertEqual([self.row(k)["state"] for k in (k1, k2, sent, other)], ["pending", "pending", "done", "done"])
        self.assertEqual(ghqueue.foreign(self.conn), [altro])
        self.assertEqual(ghqueue.reopen_foreign(self.conn, REPO, now=later), 0)

    def test_last_done_skips_foreign(self):
        # m4: «ultima scritta» è l'ora dell'ultima scritta riuscita: una voce chiusa senza invio non conta.
        _, sent = self.put("assignee", {"issue": 7, "on": "yes"})
        _, skipped = self.put("assignee", {"issue": 8, "on": "yes"}, issue=13)
        ghqueue.mark_done(self.conn, self.ident(sent), 1, {"id": "x"}, now=T0)
        ghqueue.mark_done(self.conn, self.ident(skipped), 1, ghqueue.FOREIGN_RESULT, now=T0 + timedelta(hours=1))
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present")["last_done_at"], clock.fmt(T0))

    def test_no_error_text_column(self):
        cols = {r[1]: r[2] for r in self.conn.execute("PRAGMA table_info(gh_queue)")}
        self.assertNotIn("error", cols)
        self.assertFalse([c for c in cols if c.startswith("error") and c != "error_class"])
        self.assertFalse([c for c in cols if any(w in c for w in ("message", "stderr", "detail", "reason"))])
        _, key = self.put("issue", {"title": "T", "body": "B", "slot": "s1"})
        with self.assertRaises(sqlite3.IntegrityError):
            ghqueue.mark_failed(self.conn, self.ident(key), "HTTP 500: errore con PROVA-123", now=T0)
        with self.assertRaises(sqlite3.IntegrityError):
            ghqueue.mark_failed(self.conn, self.ident(key), "boh", now=T0, count=False)
        r = self.row(key)
        self.assertEqual((r["attempts"], r["error_class"]), (0, None))


class DueTest(QueueCase):
    def test_due_orders_by_id(self):
        _, a = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        _, b = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=13)
        _, c = self.put("comment", {"issue": 12, "body": "x", "slot": "c"}, issue=12)
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0)], [a, b, c])
        # Una voce con l'attesa nel futuro non è scaduta.
        self.put("project", {"title": "Dopo"}, issue=None, now=T0 + timedelta(minutes=1))
        self.assertEqual(len(ghqueue.due(self.conn, now=T0)), 3)

    def test_group_order_blocks_behind_failure(self):
        _, a1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        _, a2 = self.put("comment", {"issue": 12, "body": "x", "slot": "c"}, issue=12)
        _, b1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=13)
        _, r1 = self.put("project", {"title": "Bacheca"}, issue=None)
        _, other = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12,
                            repo="github.com/prova/altro")
        ghqueue.mark_failed(self.conn, self.ident(a1), "transient", now=T0)
        keys = [i.key for i in ghqueue.due(self.conn, now=T0 + timedelta(seconds=30))]
        self.assertEqual(keys, [b1, r1, other])  # né a1 (non scaduta) né a2 (dietro a1)
        # Scaduta l'attesa, il gruppo riparte in ordine.
        keys = [i.key for i in ghqueue.due(self.conn, now=T0 + timedelta(seconds=60))]
        self.assertEqual(keys, [a1, a2, b1, r1, other])
        # Una voce chiusa o abbandonata non ferma il suo gruppo.
        ghqueue.abandon(self.conn, self.ident(a1), now=T0)
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0)], [a2, b1, r1, other])

    def test_repo_group_blocks_behind_failure(self):
        _, r1 = self.put("project", {"title": "Bacheca"}, issue=None)
        _, r2 = self.put("field", {"project": "Bacheca", "name": "Fase", "data_type": "TEXT"}, issue=None)
        _, a1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        ghqueue.mark_failed(self.conn, self.ident(r1), "transient", now=T0)
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0)], [a1])
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present")["due"], 1)

    def test_corrupt_payload_stops_only_its_group(self):
        _, a1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        _, a2 = self.put("comment", {"issue": 12, "body": "x", "slot": "c"}, issue=12)
        _, b1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=13)
        self.conn.execute("UPDATE gh_queue SET payload = '{guasto' WHERE key = ?", (a1,))
        # La voce guasta resta la testa ferma del suo gruppo; gli altri gruppi partono.
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0)], [b1])
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0, force=True)], [b1])
        s = ghqueue.summary(self.conn, now=T0, token="present")
        self.assertEqual((s["pending"], s["due"]), (3, 1))

    def test_broken_lists_unreadable_pending(self):
        keys = [self.put("comment", {"issue": 12, "body": "x", "slot": f"c{n}"}, issue=n)[1] for n in range(7)]
        for key, raw in zip(keys, ("{guasto", "[]", "5", "", '"testo"', "null")):
            self.conn.execute("UPDATE gh_queue SET payload = ? WHERE key = ?", (raw, key))
        self.conn.execute("UPDATE gh_queue SET payload = '{guasto', state = 'abandoned' WHERE key = ?", (keys[6],))
        _, ok = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=20)
        _, empty = self.put("issue", {"title": "T", "body": "B", "slot": "s2"}, issue=21)
        self.conn.execute("UPDATE gh_queue SET payload = '{}', rev = 4 WHERE key = ?", (empty,))
        expected = [(self.ident(k), self.row(k)["rev"]) for k in keys[:6]]
        self.assertEqual(ghqueue.broken(self.conn), expected)
        self.assertEqual(ghqueue.broken(ReadDb(self.conn)), expected)
        self.assertNotIn(self.ident(ok), [i for i, _ in ghqueue.broken(self.conn)])
        self.assertNotIn(self.ident(empty), [i for i, _ in ghqueue.broken(self.conn)])

    def test_force_ignores_next_at(self):
        _, a1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        _, a2 = self.put("comment", {"issue": 12, "body": "x", "slot": "c"}, issue=12)
        ghqueue.mark_failed(self.conn, self.ident(a1), "transient", now=T0)
        self.assertEqual(ghqueue.due(self.conn, now=T0), [])
        self.assertEqual([i.key for i in ghqueue.due(self.conn, now=T0, force=True)], [a1, a2])
        self.assertEqual(ghqueue.due(ReadDb(self.conn), now=T0), [])


class BlockAndSummaryTest(QueueCase):
    def test_block_roundtrip(self):
        self.assertEqual(ghqueue.BLOCK_KEY, "gh_block")
        self.assertIsNone(ghqueue.block(self.conn))
        until = T0 + timedelta(seconds=120)
        ghqueue.set_block(self.conn, "rate_limit", until=until, strikes=2)
        self.assertEqual(ghqueue.block(self.conn), {"reason": "rate_limit", "until": clock.fmt(until), "strikes": 2})
        raw = self.conn.execute("SELECT value FROM meta WHERE key = 'gh_block'").fetchone()[0]
        self.assertEqual(json.loads(raw)["strikes"], 2)
        ghqueue.set_block(self.conn, "auth_agent", until=None, strikes=0)
        self.assertEqual(ghqueue.block(ReadDb(self.conn)), {"reason": "auth_agent", "until": None, "strikes": 0})
        ghqueue.clear_block(self.conn)
        self.assertIsNone(ghqueue.block(self.conn))
        ghqueue.clear_block(self.conn)  # senza blocco non fa niente
        with self.assertRaises(ValueError):
            ghqueue.set_block(self.conn, "boh", until=None, strikes=1)
        # Un limite di frequenza ha sempre una scadenza: `block` rifiuterebbe di rileggerlo.
        with self.assertRaises(ValueError):
            ghqueue.set_block(self.conn, "rate_limit", until=None, strikes=1)
        self.assertIsNone(ghqueue.block(self.conn))

    def test_active_block(self):
        self.assertIsNone(ghqueue.active_block(self.conn, now=T0))
        until = T0 + timedelta(seconds=120)
        ghqueue.set_block(self.conn, "rate_limit", until=until, strikes=3)
        expected = {"reason": "rate_limit", "until": clock.fmt(until), "strikes": 3}
        self.assertEqual(ghqueue.active_block(ReadDb(self.conn), now=T0), expected)
        # Scaduto: non blocca più, ma resta in `meta` con i suoi `strikes`.
        self.assertIsNone(ghqueue.active_block(self.conn, now=until))
        self.assertEqual(ghqueue.block(self.conn), expected)
        ghqueue.set_block(self.conn, "auth", until=None, strikes=0)
        self.assertEqual(ghqueue.active_block(self.conn, now=T0 + timedelta(days=99))["reason"], "auth")

    def test_corrupt_block_is_dberror(self):
        bad = ["{guasto", "[]", '"testo"',
               '{"reason": "rate_limit", "until": "domani", "strikes": 1}',
               '{"reason": "rate_limit", "until": 12, "strikes": 1}',
               '{"reason": "rate_limit", "until": null, "strikes": 1}',
               '{"reason": "boh", "until": null, "strikes": 1}',
               '{"until": null, "strikes": 1}',
               '{"reason": "auth", "until": null, "strikes": "uno"}',
               '{"reason": "auth", "until": null}']
        for raw in bad:
            with self.subTest(raw=raw):
                self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('gh_block', ?)", (raw,))
                for call in (lambda: ghqueue.block(self.conn),
                             lambda: ghqueue.active_block(self.conn, now=T0),
                             lambda: ghqueue.summary(self.conn, now=T0, token="present")):
                    with self.assertRaisesRegex(db.DbError, "gh_block"):
                        call()

    def test_summary_counts(self):
        empty = {"state": "on", "reason": None, "until": None, "pending": 0, "due": 0, "abandoned": 0,
                 "last_done_at": None, "notify": {"pending": 0, "abandoned": 0}}
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present"), empty)
        _, a1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        self.put("comment", {"issue": 12, "body": "x", "slot": "c"}, issue=12)
        self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=13)
        _, d1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=14)
        _, d2 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=15)
        _, x1 = self.put("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=16)
        ghqueue.mark_failed(self.conn, self.ident(a1), "transient", now=T0)
        ghqueue.mark_done(self.conn, self.ident(d1), 1, {"number": 1}, now=T0 + timedelta(seconds=1))
        ghqueue.mark_done(self.conn, self.ident(d2), 1, {"number": 2}, now=T0 + timedelta(seconds=5))
        ghqueue.abandon(self.conn, self.ident(x1), now=T0)
        expected = {"state": "on", "reason": None, "until": None, "pending": 3, "due": 1, "abandoned": 1,
                    "last_done_at": clock.fmt(T0 + timedelta(seconds=5)), "notify": {"pending": 0, "abandoned": 0}}
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present"), expected)
        # Solo SELECT: la chiamano anche i controlli, con il DB in sola lettura.
        self.assertEqual(ghqueue.summary(ReadDb(self.conn), now=T0, token="present"), expected)
        # Senza token: spento, con i contatori.
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="absent"),
                         {**expected, "state": "off", "reason": "no_token"})
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="unsafe"),
                         {**expected, "state": "off", "reason": "unsafe_token"})
        with self.assertRaises(ValueError):
            ghqueue.summary(self.conn, now=T0, token="boh")

    def test_summary_reads_block(self):
        until = T0 + timedelta(seconds=120)
        ghqueue.set_block(self.conn, "rate_limit", until=until, strikes=1)
        s = ghqueue.summary(ReadDb(self.conn), now=T0, token="present")
        self.assertEqual((s["state"], s["reason"], s["until"]), ("blocked", "rate_limit", clock.fmt(until)))
        # Un `rate_limit` scaduto non blocca più.
        s = ghqueue.summary(self.conn, now=until, token="present")
        self.assertEqual((s["state"], s["reason"], s["until"]), ("on", None, None))
        for reason in ("auth", "auth_agent"):
            ghqueue.set_block(self.conn, reason, until=None, strikes=0)
            s = ghqueue.summary(self.conn, now=T0 + timedelta(days=30), token="present")
            self.assertEqual((s["state"], s["reason"], s["until"]), ("blocked", reason, None))
        # Senza token il blocco non interessa: `off` vince (D23).
        s = ghqueue.summary(self.conn, now=T0, token="absent")
        self.assertEqual((s["state"], s["reason"], s["until"]), ("off", "no_token", None))
        ghqueue.clear_block(self.conn)
        s = ghqueue.summary(self.conn, now=T0, token="present")
        self.assertEqual((s["state"], s["reason"], s["until"]), ("on", None, None))


# Due tipi di prova (C4b, decisioni 22 e 24): uno verso GitHub e uno sul canale `telegram`. Entrano in `KINDS` solo
# nel test che li chiede, e ne escono in `addCleanup`.
PROVA = outbound.Kind({"issue": "int", "n": "int"}, frozenset({"issue"}), ("issue",), "replace")
PROVA_TG = outbound.Kind({"issue": "int", "n": "int"}, frozenset({"issue"}), ("issue",), "replace",
                         channel="telegram")


class ChannelCase(QueueCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(KINDS, {"prova": PROVA, "prova_tg": PROVA_TG})
        patch.start()
        self.addCleanup(patch.stop)

    def hold(self, rules):
        patch = mock.patch.dict(ghqueue.HOLD_WHILE_PENDING, rules)
        patch.start()
        self.addCleanup(patch.stop)

    def keys(self, **kw):
        return [i.key for i in ghqueue.due(self.conn, now=kw.pop("now", T0), **kw)]


class ChannelTest(ChannelCase):
    def test_kind_channel(self):
        self.assertEqual(outbound.CHANNELS, ("github", "telegram"))
        # Sul canale `telegram` solo l'avviso (decisione 29) e il tipo di prova.
        self.assertEqual({name for name, k in KINDS.items() if k.channel != "github"}, {"notify", "prova_tg"})
        self.assertEqual(KINDS["notify"].channel, "telegram")
        self.assertEqual(PROVA_TG.channel, "telegram")
        with self.assertRaises(ValueError):
            outbound.Kind({"a": "int"}, frozenset({"a"}), ("a",), "keep", channel="posta")

    def test_channels_are_separate_groups(self):
        self.assertEqual(ghqueue.group_of("assignee", REPO, 12), (REPO, 12, "github"))
        self.assertEqual(ghqueue.group_of("prova_tg", REPO, 12), (REPO, 12, "telegram"))
        self.assertEqual(ghqueue.group_of("prova", REPO, None), (REPO, None, "github"))
        # Un avviso fermo (fallito, non scaduto) con l'`id` più basso non ferma le schede dello stesso lavoro, e
        # `due` (lo svuotatore verso GitHub) non lo dà mai, nemmeno sotto `force`.
        _, tg = self.put("prova_tg", {"issue": 12})
        _, gh = self.put("assignee", {"issue": 7, "on": "yes"})
        ghqueue.mark_failed(self.conn, self.ident(tg), "transient", now=T0)
        self.assertEqual(self.keys(), [gh])
        self.assertEqual(self.keys(force=True), [gh])
        self.assertEqual(self.keys(now=T0 + timedelta(days=1)), [gh])
        # Il contrario: una scheda ferma non trattiene l'avviso (che resta `pending`, tutto suo), e un avviso
        # in attesa non trattiene un tipo che aspetta un tipo elencato in O2: il gruppo è un altro.
        ghqueue.mark_failed(self.conn, self.ident(gh), "transient", now=T0)
        self.assertEqual(self.keys(), [])
        self.hold({"prova": ("prova_tg",)})
        _, held = self.put("prova", {"issue": 12})
        self.assertEqual(self.keys(now=T0 + timedelta(seconds=1)), [])          # dietro la scheda ferma
        _, free = self.put("prova", {"issue": 13}, issue=13)
        self.put("prova_tg", {"issue": 13}, issue=13)
        self.assertEqual(self.keys(), [free])
        self.assertEqual(self.row(held)["state"], "pending")

    def test_unknown_kind_counts_as_github(self):
        self.assertEqual(ghqueue.group_of("boh", REPO, 12), (REPO, 12, "github"))
        self.conn.execute(
            "INSERT INTO gh_queue (kind, key, repo_key, issue, payload, state, next_at, created_at, updated_at) "
            "VALUES ('boh', 'boh|x|12', ?, 12, '{}', 'pending', ?, ?, ?)", (REPO, *[clock.fmt(T0)] * 3))
        _, behind = self.put("assignee", {"issue": 7, "on": "yes"})
        _, other = self.put("prova_tg", {"issue": 12})
        # Ferma il gruppo verso GitHub del suo lavoro (decisione 11), non quello dell'avviso, e si conta con GitHub.
        self.assertEqual(self.keys(force=True), [])
        s = ghqueue.summary(self.conn, now=T0, token="present")
        self.assertEqual((s["pending"], s["due"], s["notify"]), (2, 0, {"pending": 1, "abandoned": 0}))
        self.assertEqual(self.row(other)["state"], "pending")
        self.conn.execute("UPDATE gh_queue SET state = 'abandoned' WHERE key = 'boh|x|12'")
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present")["abandoned"], 1)
        # `board retry` senza `--id` lo rimette: è del canale `github`.
        self.assertEqual(ghqueue.retry(self.conn, None, now=T0), 1)
        self.assertEqual(self.row("boh|x|12")["state"], "pending")
        self.assertEqual(self.row(behind)["state"], "pending")

    def test_hold_while_pending(self):
        self.hold({"prova": ("field_value",)})
        fv = {"project": "B", "target": "issue", "issue": 12, "field": "Status", "value": {"option": "x"}}
        _, held = self.put("prova", {"issue": 12})
        _, after = self.put("field_value", fv)
        _, other = self.put("prova", {"issue": 13}, issue=13)
        # La voce trattenuta non parte e non ferma il suo gruppo; quella di un altro lavoro parte.
        self.assertEqual(self.keys(), [after, other])
        self.assertEqual(self.keys(force=True), [after, other])
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present")["due"], 2)
        # Anche con la `field_value` ferma (fallita) dietro di lei: resta trattenuta, senza tentativi.
        ghqueue.mark_failed(self.conn, self.ident(after), "transient", now=T0)
        self.assertEqual(self.keys(), [other])
        r = self.row(held)
        self.assertEqual((r["state"], r["attempts"], r["error_class"]), ("pending", 0, None))
        # Chiusa la `field_value`, parte.
        ghqueue.mark_done(self.conn, self.ident(after), 1, {"id": "x"}, now=T0)
        self.assertEqual(self.keys(), [held, other])
        # Una voce non trattiene sé stessa: un tipo che aspetta i suoi simili aspetta solo le altre voci del gruppo
        # (qui ognuna è sola nel suo).
        self.hold({"prova": ("prova",)})
        self.assertEqual(self.keys(), [held, other])
        self.put("prova", {"issue": 99})          # due voci simili nel gruppo: si aspettano a vicenda
        self.assertEqual(self.keys(), [other])


def _hold_problems() -> list[str]:
    """I tipi di `HOLD_WHILE_PENDING` che si elencano da sé (decisione 9 di C5): un tipo che aspetta i suoi simili
    si ferma con un secondo simile nel gruppo, e i due si aspettano a vicenda per sempre."""
    return [kind for kind, waits in ghqueue.HOLD_WHILE_PENDING.items() if kind in waits]


class HoldGuardTest(ChannelCase):
    def test_hold_while_pending_no_kind_lists_itself(self):
        self.assertEqual(_hold_problems(), [])
        # C5 non aggiunge voci (decisione 9).
        self.assertEqual(ghqueue.HOLD_WHILE_PENDING, {"align": ("field_value",)})
        # La guardia scatta: un tipo di prova che si elenca, tolto in `addCleanup` da `hold`.
        self.hold({"prova": ("field_value", "prova")})
        self.assertEqual(_hold_problems(), ["prova"])


class ReopenTest(ChannelCase):
    def test_reopen(self):
        _, done = self.put("assignee", {"issue": 7, "on": "yes"})
        self.assertTrue(ghqueue.mark_done(self.conn, self.ident(done), 1, {"number": 7}, now=T0))
        # Una classe rimasta su una voce chiusa (D7): `reopen` la toglie, come `retry` e `reopen_foreign`.
        self.conn.execute("UPDATE gh_queue SET error_class = 'transient', attempts = 3 WHERE key = ?", (done,))
        later = T0 + timedelta(minutes=5)
        self.assertTrue(ghqueue.reopen(self.conn, done, now=later))
        r = self.row(done)
        self.assertEqual((r["state"], r["attempts"], r["rev"], r["next_at"], r["updated_at"], r["error_class"]),
                         ("pending", 0, 2, clock.fmt(later), clock.fmt(later), None))
        self.assertEqual(json.loads(r["payload"]), {"issue": 7, "on": "yes"})
        # Una voce già `pending` non cambia (né `rev` né attesa); una chiave che non c'è nemmeno.
        self.assertFalse(ghqueue.reopen(self.conn, done, now=later + timedelta(minutes=1)))
        self.assertEqual((self.row(done)["rev"], self.row(done)["next_at"]), (2, clock.fmt(later)))
        self.assertFalse(ghqueue.reopen(self.conn, "assignee|x|0|1", now=later))
        # Una voce abbandonata resta ferma, salvo `include_abandoned`.
        _, lost = self.put("prova", {"issue": 8}, issue=8)
        for _ in range(ghqueue.MAX_REJECTED):
            ghqueue.mark_failed(self.conn, self.ident(lost), "rejected", now=T0)
        self.assertEqual(self.row(lost)["state"], "abandoned")
        self.assertFalse(ghqueue.reopen(self.conn, lost, now=later))
        r = self.row(lost)
        self.assertEqual((r["state"], r["rev"], r["attempts"], r["error_class"]),
                         ("abandoned", 1, ghqueue.MAX_REJECTED, "rejected"))
        self.assertTrue(ghqueue.reopen(self.conn, lost, now=later, include_abandoned=True))
        r = self.row(lost)
        self.assertEqual((r["state"], r["rev"], r["attempts"], r["error_class"], r["next_at"]),
                         ("pending", 2, 0, None, clock.fmt(later)))
        # Una `rev` nuova: `mark_done` con quella di prima non chiude la voce riaperta.
        self.assertFalse(ghqueue.mark_done(self.conn, self.ident(lost), 1, {}, now=later))

    def test_prep_roundtrip(self):
        _, key = self.put("assignee", {"issue": 7, "on": "yes"})
        self.assertIsNone(ghqueue.prep(self.conn, key))
        ghqueue.set_prep(self.conn, key, {"was_present": False})
        self.assertEqual(ghqueue.prep(self.conn, key), {"was_present": False})
        self.assertEqual(self.conn.execute("SELECT count(*) FROM meta WHERE key = ?",
                                           (ghqueue.PREP_PREFIX + key,)).fetchone()[0], 1)
        self.assertEqual(ghqueue.PREP_PREFIX, "gh_prep:")
        # Solo `SELECT` per leggerlo.
        self.assertEqual(ghqueue.prep(ReadDb(self.conn), key), {"was_present": False})
        ghqueue.set_prep(self.conn, key, {"was_present": True})
        self.assertEqual(ghqueue.prep(self.conn, key), {"was_present": True})
        # Un «prima» illeggibile vale come assente: lo svuotatore lo rilegge.
        self.conn.execute("UPDATE meta SET value = '{guasto' WHERE key = ?", (ghqueue.PREP_PREFIX + key,))
        self.assertIsNone(ghqueue.prep(self.conn, key))
        ghqueue.clear_prep(self.conn, key)
        self.assertIsNone(ghqueue.prep(self.conn, key))
        ghqueue.clear_prep(self.conn, key)              # anche se non c'è
        with self.assertRaises(ValueError):
            ghqueue.set_prep(self.conn, key, ["non", "un", "oggetto"])

    def test_summary_and_retry_by_channel(self):
        self.assertEqual(ghqueue.summary_without_db(token="present")["notify"], {"pending": 0, "abandoned": 0})
        _, sent = self.put("assignee", {"issue": 7, "on": "yes"})
        ghqueue.mark_done(self.conn, self.ident(sent), 1, {"number": 7}, now=T0)
        _, waiting = self.put("prova_tg", {"issue": 12})
        # Tra gli avvisi abbandonati contano solo quelli di un lavoro aperto (minore 58 della revisione finale).
        insert = ("INSERT INTO work_items (repo_key, issue, level, phase, created, updated) "
                  "VALUES (?, ?, 'L1', ?, 'x', 'x')")
        open_work = self.conn.execute(insert, (REPO, 13, "plan")).lastrowid
        closed_work = self.conn.execute(insert, (REPO, 16, "closed")).lastrowid
        _, lost = self.put("prova_tg", {"issue": 13}, issue=13, work=open_work)
        _, gone = self.put("prova_tg", {"issue": 16}, issue=16, work=closed_work)
        _, mailed = self.put("prova_tg", {"issue": 14}, issue=14)
        ghqueue.abandon(self.conn, self.ident(lost), now=T0)
        ghqueue.abandon(self.conn, self.ident(gone), now=T0)
        # Un avviso mandato dopo l'ultima scritta su GitHub non è «l'ultima scritta».
        ghqueue.mark_done(self.conn, self.ident(mailed), 1, {"sent": True}, now=T0 + timedelta(hours=1))
        s = ghqueue.summary(self.conn, now=T0, token="present")
        self.assertEqual((s["pending"], s["due"], s["abandoned"], s["last_done_at"], s["notify"]),
                         (0, 0, 0, clock.fmt(T0), {"pending": 1, "abandoned": 1}))
        self.assertEqual(ghqueue.summary(ReadDb(self.conn), now=T0, token="absent")["notify"],
                         {"pending": 1, "abandoned": 1})
        # `retry` senza `--id` rimette solo le voci `github`; con `--id` qualunque voce.
        _, gh_lost = self.put("assignee", {"issue": 8, "on": "yes"}, issue=15)
        ghqueue.abandon(self.conn, self.ident(gh_lost), now=T0)
        self.assertEqual(ghqueue.retry(self.conn, None, now=T0), 1)
        self.assertEqual((self.row(gh_lost)["state"], self.row(lost)["state"]), ("pending", "abandoned"))
        self.assertEqual(ghqueue.retry(self.conn, self.ident(lost), now=T0), 1)
        self.assertEqual(self.row(lost)["state"], "pending")
        self.assertEqual(ghqueue.summary(self.conn, now=T0, token="present")["notify"],
                         {"pending": 2, "abandoned": 0})

    def test_broken_by_channel(self):
        _, gh = self.put("assignee", {"issue": 7, "on": "yes"})
        _, tg = self.put("prova_tg", {"issue": 12}, issue=13)
        self.conn.execute("UPDATE gh_queue SET payload = '{guasto'")
        self.assertEqual(ghqueue.broken(self.conn), [(self.ident(gh), 1)])
        self.assertEqual(ghqueue.broken(self.conn, "github"), [(self.ident(gh), 1)])
        self.assertEqual(ghqueue.broken(self.conn, "telegram"), [(self.ident(tg), 1)])


class SyncEventTest(QueueCase):
    def test_sync_event_type_registered(self):
        self.assertIn("sync", events.EVENT_TYPES)
        seq = events.record_event(self.conn, "sync", {"item": 1, "kind": "issue", "outcome": "done",
                                                      "attempts": 0, "error_class": None}, now=T0, host="h")
        (e,) = events.export_events(self.conn, seq - 1)
        self.assertEqual((e["type"], e["v"], e["data"]["outcome"]), ("sync", 1, "done"))


if __name__ == "__main__":
    unittest.main()
