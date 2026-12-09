"""Il notificatore degli avvisi Telegram (C4b, decisioni 23 e 29; Task 13), nel processo del test.

Le regole N2-N7 si provano su `ghdrain.notify_loop` con un orologio finto: `now_fn` dà l'ora finta e `sleep_fn` la
fa avanzare, senza sonni veri; `spawn` è sostituito. Telegram è solo il finto a file (`TOLLGATE_TG_FAKE`) o un
`opener` del test, sotto `no_network()`; la chiave del bot si costruisce a pezzi (`tests.helpers.bot_key`) e la chat
vale `424242`. Le attese nascono dagli hook veri (`run_hook` della domanda): la voce `notify` la mette il produttore.
L'avvio da un hook, il lucchetto e i processi veri sono in `tests/test_ghdrain.py`."""
import io
import json
import os
import sys
import unittest
from datetime import timedelta
from unittest import mock

from tests.helpers import (BIN, TG_CHAT_ID, board_token, bot_key, no_network, telegram_calls, telegram_fake,
                           telegram_files)
from tests.hookkit import Lab
from tests.test_check_stops import TUID, post as question_post, pre as question_pre
from tollgate_analysis import boardview, outbound
from tollgate_checks import session
from tollgate_core import board_cli, boards, boardtoken, clock, config, db, ghcli, ghdrain, ghqueue, phases
from tollgate_core.db import DbError

ORIGIN = "https://github.com/prova/flow.git"
REPO = "github.com/prova/flow"
CFG = config.load_config_text('schema_version = 1\n[gate]\nmode = "protected"\n')
TEXT = "tollgate: aspetta una tua decisione: https://github.com/prova/flow/issues/7"
TIMES_ENV = "TOLLGATE_NOTIFY_TIMES"


def github(lab) -> None:
    """Il banco su github.com (come `tests.test_boards.github`, senza importarne i banchi)."""
    from tests.helpers import git as run_git
    run_git(lab.main, "config", "--unset-all", f"url.{lab.origin}.insteadOf")
    run_git(lab.main, "config", "remote.origin.url", ORIGIN)
    lab.conn.execute("UPDATE work_items SET repo_key = ?", (REPO,))


class Opener:
    """Un `opener` del test, senza rete: alla prima chiamata esegue `effect` (se c'è); risponde con gli stati di
    `statuses`, uno per chiamata (l'ultimo resta)."""

    def __init__(self, *statuses, effect=None):
        self.statuses, self.effect, self.calls = list(statuses), effect, 0

    def open(self, request, timeout=None):
        self.calls += 1
        if self.effect is not None and self.calls == 1:
            self.effect()
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return _Reply(status)


class _Reply:
    def __init__(self, status):
        self.status = status
        self._body = io.BytesIO(json.dumps({"ok": status == 200, "result": {"message_id": 5}}).encode())

    def read(self, n=-1):
        return self._body.read(n)

    def close(self):
        pass


class NotifierCase(unittest.TestCase):
    def setUp(self):
        self.enterContext(no_network())
        board_token(self)
        self.key, self.chat = telegram_files(self)
        self.fake = telegram_fake(self)
        patch = mock.patch.dict(os.environ, {"GIT_ALLOW_PROTOCOL": "file"})
        patch.start()
        self.addCleanup(patch.stop)
        for name in (ghdrain.KICK_ENV, TIMES_ENV, "TOLLGATE_GH"):
            os.environ.pop(name, None)
        self.make()

    def make(self):
        """Un banco nuovo (lavoro 7 in esecuzione, sul repo di github.com) e l'orologio finto alla sua ora."""
        self.lab = Lab(origin_url=ORIGIN)
        self.addCleanup(self.lab.close)
        github(self.lab)
        self.fake.write_text(json.dumps({"bot": bot_key()}))     # il registro del finto Telegram, vuoto
        self.state = self.lab.ts.state
        self.clock = [self.lab.now]
        self.sleeps, self.spawned = [], []
        return self.lab

    def now(self):
        return self.clock[0]

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock[0] += timedelta(seconds=seconds)

    def loop(self, **kw):
        return ghdrain.notify_loop(self.state, now_fn=self.now, sleep_fn=self.sleep, spawn=self.spawned.append,
                                   **kw)

    def hook(self, payload, at=None):
        at = at or self.clock[0]
        return self.lab.hook(payload, now=at)

    def ask(self, tuid=TUID, at=None):
        """Una domanda all'utente (il `PreToolUse` di `AskUserQuestion`): un'attesa, con la `notify`."""
        r = self.hook(question_pre(self.lab, tool_use_id=tuid), at)
        self.assertEqual(r.exit, 0, r.stderr)
        return self.lab.conn.execute("SELECT max(seq) FROM events WHERE type = 'stop_asked'").fetchone()[0]

    def answer(self, tuid=TUID, at=None):
        self.hook(question_post(self.lab, tool_use_id=tuid), at)

    def row(self):
        return self.lab.conn.execute("SELECT * FROM gh_queue WHERE kind = 'notify'").fetchone()

    def rows(self):
        return self.lab.conn.execute("SELECT * FROM gh_queue WHERE kind = 'notify' ORDER BY id").fetchall()

    def sends(self):
        return [c for c in telegram_calls(self.fake) if c["method"] == "sendMessage"]

    def syncs(self):
        return [json.loads(r["data"]) for r in
                self.lab.conn.execute("SELECT data FROM events WHERE type = 'sync' ORDER BY seq")
                if json.loads(r["data"])["kind"] == "notify"]

    def errors_log(self) -> str:
        path = self.state.root / ghdrain.ERRORS_LOG
        return path.read_text() if path.exists() else ""

    def fail_next(self, *outcomes):
        data = json.loads(self.fake.read_text())
        data["fail"] = list(outcomes)
        self.fake.write_text(json.dumps(data))


def NR(sent=0, skipped=0, retried=0, abandoned=0, exit_reason="none"):
    return ghdrain.NotifyResult(sent, skipped, retried, abandoned, exit_reason)


class NotifyLoopTest(NotifierCase):
    def test_notify_loop_rules(self):
        # Dorme a passi di `poll` e manda alla scadenza, una volta.
        t = self.clock[0]
        asked = self.ask()
        row = self.row()
        self.assertEqual((json.loads(row["payload"]), row["state"], row["next_at"]),
                         ({"issue": 7, "reason": "decision", "episode": asked}, "pending",
                          clock.fmt(t + timedelta(seconds=120))))
        self.assertEqual(self.loop(), NR(sent=1))
        self.assertTrue(all(0 < s <= 5 for s in self.sleeps), self.sleeps)
        self.assertAlmostEqual(sum(self.sleeps), 120)
        [sent] = self.sends()
        self.assertEqual((sent["body"], sent["bot_ok"]), ({"chat_id": int(TG_CHAT_ID), "text": TEXT}, True))
        self.assertEqual((self.row()["state"], json.loads(self.row()["result"])),
                         ("done", {"sent": True, "message_id": 1}))
        self.assertEqual([s["outcome"] for s in self.syncs()], ["done"])
        self.assertTrue((self.state.root / ghdrain.NOTIFY_EXIT).exists())
        self.assertEqual(self.loop(), NR())
        self.assertEqual(len(self.sends()), 1)

        def skipped(reason, **kw):
            self.assertEqual(self.loop(), NR(skipped=1, **kw))
            self.assertEqual(self.sends(), [])
            self.assertEqual((self.row()["state"], json.loads(self.row()["result"])),
                             ("done", {"sent": False, "reason": reason}))
            last = self.syncs()[-1]
            self.assertEqual((last["outcome"], last["reason"]), ("skipped", reason))

        with self.subTest(case="turno tornato all'agente"):
            self.make()
            self.ask()
            self.answer(at=self.clock[0] + timedelta(seconds=30))
            skipped("ended")
        with self.subTest(case="lavoro chiuso con la domanda aperta"):
            self.make()
            self.ask()
            phases.set_phase(self.lab.conn, self.state, self.lab.work, "closed", "abandoned",
                             now=self.clock[0] + timedelta(seconds=30))
            skipped("ended")
        with self.subTest(case="oltre 1800 s dalla prima scadenza"):
            self.make()
            t = self.clock[0]
            self.ask()
            self.clock[0] = t + timedelta(seconds=120 + boards.NOTIFY_STALE_S + 1)
            skipped("stale")
        with self.subTest(case="stale anche dopo dei ritentativi"):
            self.make()
            t = self.clock[0]
            self.ask()
            self.fail_next(500, 500, 500)
            # 500 alla scadenza, a +60 e a +360: il quarto tentativo (+1800) è oltre `horizon` e il notificatore esce.
            self.assertEqual(self.loop(), NR(retried=3))
            self.assertEqual(len(self.sends()), 3)
            self.clock[0] = clock.parse(self.row()["next_at"])
            self.assertGreater(self.clock[0], t + timedelta(seconds=120 + boards.NOTIFY_STALE_S))
            self.fake.write_text(json.dumps({"bot": bot_key()}))
            skipped("stale")
        with self.subTest(case="senza chiave"):
            self.make()
            self.ask()
            with mock.patch.dict(os.environ):
                os.environ.pop(boardtoken.TG_BOT.env)
                skipped("no_telegram")
        with self.subTest(case="senza chat"):
            self.make()
            self.ask()
            self.chat.unlink()
            skipped("no_telegram")
            self.chat.write_text(TG_CHAT_ID + "\n")
            os.chmod(self.chat, 0o600)
        with self.subTest(case="payload illeggibile"):
            self.make()
            at = clock.fmt(self.clock[0])
            self.lab.conn.execute(
                "INSERT INTO gh_queue (kind, key, repo_key, issue, payload, state, next_at, created_at, updated_at) "
                "VALUES ('notify', 'notify|x', ?, 7, '{', 'pending', ?, ?, ?)", (REPO, at, at, at))
            self.assertEqual(self.loop(), NR(abandoned=1))
            self.assertEqual((self.row()["state"], self.sends()), ("abandoned", []))
            self.assertEqual(self.syncs()[-1]["outcome"], "abandoned")
        with self.subTest(case="nessuna voce entro horizon"):
            self.make()
            self.assertEqual(self.loop(), NR())
            self.assertEqual(self.sleeps, [])
            ghqueue.submit(self.lab.conn, self.state, CFG, "notify", REPO, 7,
                           {"issue": 7, "reason": "decision", "episode": 1}, work=self.lab.work, now=self.clock[0],
                           not_before=self.clock[0] + timedelta(seconds=601))
            self.assertEqual(self.loop(), NR())
            self.assertEqual((self.sleeps, self.sends(), self.row()["state"]), ([], [], "pending"))

    def test_notify_retry_same_process(self):
        self.ask()
        self.fail_next(500)
        self.assertEqual(self.loop(), NR(sent=1, retried=1))
        self.assertEqual(len(self.sends()), 2)
        self.assertAlmostEqual(sum(self.sleeps), 120 + ghqueue.RETRY_DELAYS_S[0])
        self.assertEqual([(s["outcome"], s["error_class"]) for s in self.syncs()],
                         [("retry", "transient"), ("done", None)])
        self.assertEqual(self.row()["state"], "done")

    def test_failed_after_replace_ignored(self):
        """N4 bis: un invio che fallisce dopo che la voce è stata sostituita da un episodio nuovo non sposta la voce
        nuova (`mark_failed` con il `rev` letto: `ignored`)."""
        first = self.ask()
        seen = []
        replaced_at = self.clock[0] + timedelta(seconds=120)

        def new_episode():
            seen.append(self.ask("toolu_02ALTRA", at=replaced_at))
        opener = Opener(500, 200, effect=new_episode)
        snapshots = []
        real_sleep = self.sleep

        def sleep(seconds):
            if opener.calls == 1 and not snapshots:
                row = self.row()
                snapshots.append((row["rev"], row["attempts"], row["error_class"], row["next_at"]))
            real_sleep(seconds)
        self.sleep = sleep
        result = self.loop(opener=opener)
        self.assertGreater(seen[0], first)
        self.assertEqual(snapshots, [(2, 0, None, clock.fmt(replaced_at + timedelta(seconds=120)))])
        # La voce nuova parte alla sua scadenza, con l'episodio nuovo.
        self.assertEqual(result, NR(sent=1))
        self.assertEqual(opener.calls, 2)
        self.assertEqual(json.loads(self.row()["payload"])["episode"], seen[0])
        self.assertEqual([s["outcome"] for s in self.syncs()], ["done"])
        self.assertEqual(ghqueue.mark_failed(self.lab.conn, self.row()["id"], "transient", now=self.clock[0],
                                             rev=self.row()["rev"] + 1), "ignored")

    def test_notifier_step_error_counts_transient(self):
        self.ask()
        real = boards.notify_skip
        calls = []

        def skip(conn, item, **kw):
            calls.append(item.id)
            if len(calls) == 1:
                raise DbError("guasto del DB")
            return real(conn, item, **kw)
        with mock.patch.object(boards, "notify_skip", skip):
            self.assertEqual(self.loop(), NR(sent=1, retried=1))
        self.assertIn("DbError: guasto del DB", self.errors_log())
        self.assertEqual(len(self.errors_log().splitlines()), 1)
        self.assertEqual([(s["outcome"], s["error_class"]) for s in self.syncs()],
                         [("retry", "transient"), ("done", None)])
        # Dopo l'errore il ciclo dorme `poll` (5 s), poi aspetta il ritentativo.
        self.assertEqual(self.sleeps[24], 5)
        # Se fallisce anche la registrazione del fallimento, dorme lo stesso: niente giri stretti.
        self.make()
        self.ask()
        failures = []

        def skip_twice(conn, item, **kw):
            failures.append(1)
            if len(failures) <= 2:
                raise DbError("guasto del DB")
            return real(conn, item, **kw)

        def mark_failed(*a, **kw):
            raise DbError("registro guasto")
        with mock.patch.object(boards, "notify_skip", skip_twice), \
                mock.patch.object(ghqueue, "mark_failed", mark_failed):
            self.assertEqual(self.loop(), NR(sent=1))
        self.assertEqual(self.sleeps[24:], [5, 5])
        self.assertEqual(len(self.sends()), 1)

    def test_sent_once_when_outcome_not_recorded(self):
        """I1 della revisione: dopo un invio riuscito, se l'esito non si scrive (`mark_done` e `mark_failed` che
        sollevano, come con il disco pieno), l'avviso non riparte: il notificatore ricorda (`id`, `rev`) mandato e
        riprova solo `mark_done`, poi esce dopo pochi passi falliti di fila."""
        self.ask()
        done_calls = []

        def broken_done(*a, **kw):
            done_calls.append(1)
            raise DbError("disco pieno")

        def broken_failed(*a, **kw):
            raise DbError("disco pieno")
        with mock.patch.object(ghqueue, "mark_done", broken_done), \
                mock.patch.object(ghqueue, "mark_failed", broken_failed):
            result = self.loop()
        self.assertEqual(len(self.sends()), 1)
        self.assertEqual((result.sent, result.exit_reason), (1, "errors"))
        self.assertEqual(len(done_calls), ghdrain.NOTIFY_MAX_FAILURES)
        self.assertEqual(self.row()["state"], "pending")
        self.assertLessEqual(len(self.errors_log().splitlines()), ghdrain.NOTIFY_MAX_FAILURES)
        # `mark_done` che fallisce due volte e poi riesce: un invio, la voce `done`, nessun tentativo contato.
        self.make()
        self.ask()
        real, failures = ghqueue.mark_done, []

        def flaky_done(*a, **kw):
            if len(failures) < 2:
                failures.append(1)
                raise DbError("disco pieno")
            return real(*a, **kw)
        with mock.patch.object(ghqueue, "mark_done", flaky_done):
            result = self.loop()
        self.assertEqual((len(self.sends()), result), (1, NR(sent=1)))
        row = self.row()
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("done", 0, None))
        self.assertEqual([s["outcome"] for s in self.syncs()], ["done"])

    def test_notifier_exits_when_steps_keep_failing(self):
        """I2 della revisione: con un passo che solleva sempre prima di conoscere la voce (il DB che non si apre) il
        notificatore esce dopo `NOTIFY_MAX_FAILURES` passi falliti di fila, con un registro limitato; K1 lo riavvia
        al prossimo hook."""
        self.ask()
        with mock.patch.object(db, "open_db", side_effect=DbError("DB che non si apre")):
            result = self.loop()
        self.assertEqual(result, NR(exit_reason="errors"))
        self.assertEqual(len(self.errors_log().splitlines()), ghdrain.NOTIFY_MAX_FAILURES)
        self.assertLess(sum(self.sleeps), boards.NOTIFY_TIMES.life)
        self.assertEqual(self.spawned, [])
        self.assertTrue((self.state.root / ghdrain.NOTIFY_EXIT).exists())
        # Un passo fallito seguito da uno riuscito azzera il conto: con il DB che torna l'avviso parte.
        self.make()
        self.ask()
        real, failures = db.open_db, []

        def flaky_open(*a, **kw):
            if len(failures) < ghdrain.NOTIFY_MAX_FAILURES - 1:
                failures.append(1)
                raise DbError("DB che non si apre")
            return real(*a, **kw)
        with mock.patch.object(db, "open_db", flaky_open):
            self.assertEqual(self.loop(), NR(sent=1))

    def test_life_checked_before_failing_step(self):
        """I2: il tetto `life` vale anche quando il passo solleva con la voce nota e la registrazione riesce (qui
        `notify_skip` che solleva sempre): al tetto esce e avvia il successore solo se legge una voce entro
        `horizon`."""
        os.environ[TIMES_ENV] = "1,1,600,10"
        self.ask()
        with mock.patch.object(boards, "notify_skip", side_effect=RuntimeError("guasto")):
            result = self.loop()
        self.assertEqual(result.exit_reason, "life")
        self.assertLessEqual(sum(self.sleeps), 10 + 1)
        self.assertEqual(len(self.spawned), 1)
        # Senza voci leggibili al tetto: nessun successore.
        self.make()
        self.ask()
        with mock.patch.object(boards, "notify_skip", side_effect=RuntimeError("guasto")), \
                mock.patch.object(ghdrain._Notifier, "upcoming", lambda self: False):
            result = self.loop()
        self.assertEqual((result.exit_reason, self.spawned), ("life", []))

    def test_stale_without_episode_event(self):
        """Senza l'evento dell'episodio (archiviato: qui un `seq` che non c'è) la voce vale `stale`, con il turno
        ancora dell'utente."""
        self.ask()
        ghqueue.submit(self.lab.conn, self.state, CFG, "notify", REPO, 7, {"issue": 7, "reason": "decision",
                                                                           "episode": 0},
                       work=self.lab.work, now=self.clock[0], not_before=self.clock[0])
        self.assertEqual(self.loop(), NR(skipped=1))
        self.assertEqual(json.loads(self.row()["result"]), {"sent": False, "reason": "stale"})
        self.assertEqual(self.sends(), [])

    def test_notifier_ignores_github_block(self):
        self.ask()
        ghqueue.set_block(self.lab.conn, "auth", until=None, strikes=1)
        self.assertEqual(self.loop(), NR(sent=1))
        self.assertEqual(ghqueue.block(self.lab.conn)["reason"], "auth")

    def test_notifier_exits_without_board_token(self):
        self.ask()
        os.environ.pop(boardtoken.TOKEN_ENV)
        self.assertEqual(self.loop(), NR(exit_reason="no_token"))
        self.assertEqual((self.row()["state"], self.sends()), ("pending", []))
        self.assertTrue((self.state.root / ghdrain.NOTIFY_EXIT).exists())

    def test_notifier_recheck_after_unlock(self):
        """N7: una voce arrivata mentre il notificatore lascia il lucchetto la manda lui, ripreso il lucchetto."""
        real = ghdrain._release_lock
        arrived = []

        def release(fd):
            real(fd)
            if not arrived:
                arrived.append(self.ask())
        with mock.patch.object(ghdrain, "_release_lock", release):
            self.assertEqual(self.loop(), NR(sent=1))
        self.assertEqual(len(arrived), 1)
        self.assertEqual(len(self.sends()), 1)

    def test_notifier_life_successor(self):
        """N7 al tetto `life`: con una voce entro `horizon` lascia il lucchetto, avvia un successore e esce."""
        os.environ[TIMES_ENV] = "8,1,10,5"
        self.ask()
        free = []

        def spawn(argv):
            self.spawned.append(argv)
            fd = ghdrain._take_lock(self.state, ghdrain.NOTIFY_LOCK)
            free.append(fd is not None)
            if fd is not None:
                ghdrain._release_lock(fd)
        result = ghdrain.notify_loop(self.state, now_fn=self.now, sleep_fn=self.sleep, spawn=spawn)
        self.assertEqual(result, NR(exit_reason="life"))
        self.assertEqual(self.spawned, [[sys.executable, "-B", str(BIN / "tollgate"), "board", "notify-wait"]])
        self.assertEqual(free, [True])
        self.assertEqual((self.row()["state"], self.sends()), ("pending", []))
        self.assertAlmostEqual(sum(self.sleeps), 5)

    def test_next_notify(self):
        """`next_notify`: la voce `telegram` `pending` con il `next_at` più vicino; una voce `github` ferma dello
        stesso lavoro non la trattiene (M4 della revisione del Task 9)."""
        conn, now = self.lab.conn, self.clock[0]
        self.assertIsNone(ghqueue.next_notify(conn))
        field = {"project": "flow · tollgate", "target": "issue", "issue": 7, "field": "Fase", "value": {"text": "x"}}
        ghqueue.submit(conn, self.state, CFG, "field_value", REPO, 7, field, work=None, now=now)
        ident = conn.execute("SELECT id FROM gh_queue WHERE kind = 'field_value'").fetchone()[0]
        ghqueue.mark_failed(conn, ident, "transient", now=now)
        late = ghqueue.submit(conn, self.state, CFG, "notify", REPO, 7, {"issue": 7, "reason": "user", "episode": 3},
                              work=None, now=now, not_before=now + timedelta(seconds=90))
        early = ghqueue.submit(conn, self.state, CFG, "notify", REPO, 8, {"issue": 8, "reason": "user",
                                                                          "episode": 4},
                               work=None, now=now, not_before=now + timedelta(seconds=30))
        self.assertEqual(ghqueue.next_notify(conn).key, early.key)
        conn.execute("UPDATE gh_queue SET state = 'done' WHERE key = ?", (early.key,))
        found = ghqueue.next_notify(conn)
        self.assertEqual((found.key, found.kind, found.payload["episode"]), (late.key, "notify", 3))
        # `due` (lo svuotatore) dà solo il canale `github`.
        self.assertEqual([i.kind for i in ghqueue.due(conn, now=now + timedelta(hours=1))], ["field_value"])

    def test_mark_failed_rev(self):
        self.ask()
        row = self.row()
        now = self.clock[0]
        self.assertEqual(ghqueue.mark_failed(self.lab.conn, row["id"], "transient", now=now, rev=row["rev"] + 1),
                         "ignored")
        after = self.row()
        self.assertEqual((after["attempts"], after["next_at"], after["error_class"]),
                         (0, row["next_at"], None))
        self.assertEqual(ghqueue.mark_failed(self.lab.conn, row["id"], "transient", now=now, rev=row["rev"]),
                         "retry")
        self.assertEqual(self.row()["attempts"], 1)


class NotifySafetyTest(NotifierCase):
    def test_notify_text_checked(self):
        self.assertEqual(boardview.notify_text("prova", "flow", 7, "decision"), TEXT)
        self.assertEqual(boardview.notify_text("prova", "flow", 12, "user"),
                         "tollgate: tocca a te: https://github.com/prova/flow/issues/12")
        forbidden = outbound.Forbidden(home="/home/casa", host="macchina", user="prova")
        self.assertEqual(outbound.check_text(boardview.notify_text("prova", "flow", 7, "user"), forbidden), [])
        self.assertEqual(outbound.check_text(TEXT + " " + bot_key(), forbidden), ["token"])
        self.assertEqual(outbound.check_text("tollgate: /home/casa/x", forbidden), ["home", "abs_path"])
        self.assertEqual(outbound.check_text("tollgate: da prova", forbidden), ["user"])
        self.assertEqual(outbound.check_text("tollgate: su macchina", forbidden), ["host"])
        # Un testo che il filtro rifiuta non parte: `rejected`, fino all'abbandono.
        self.ask()
        with mock.patch.object(boardview, "notify_text", lambda *a: "tollgate: vedi " + bot_key()):
            self.assertEqual(self.loop(), NR(retried=2, abandoned=1))
        self.assertEqual(self.sends(), [])
        self.assertEqual((self.row()["state"], self.row()["error_class"]), ("abandoned", "rejected"))

    def test_notifier_log_redacts_both_secrets(self):
        self.ask()
        calls = []
        real = boards.notify_skip

        def skip(conn, item, **kw):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError(f"guasto con {bot_key()} e la chat {TG_CHAT_ID}")
            return real(conn, item, **kw)
        with mock.patch.object(boards, "notify_skip", skip):
            self.assertEqual(self.loop(), NR(sent=1, retried=1))
        text = self.errors_log()
        self.assertTrue("RuntimeError: guasto con" in text, "manca la riga dell'errore nel registro")
        self.assertFalse(bot_key() in text, "la chiave del bot è nel registro degli errori")
        self.assertFalse(bot_key().split(":")[1] in text, "parte della chiave nel registro degli errori")
        self.assertFalse(TG_CHAT_ID in text.split(" ", 1)[1], "la chat è nel registro degli errori")
        self.assertTrue(ghcli.REDACTED in text, "il registro non è redatto")

    def test_telegram_failure_never_touches_github(self):
        log = self.state.root / "fakegh.jsonl"
        patch = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(BIN.parent / "tests" / "fakegh.py"),
                                             "TOLLGATE_FAKEGH_LOG": str(log)})
        patch.start()
        self.addCleanup(patch.stop)
        self.ask()
        github_items = self.lab.conn.execute("SELECT id, state, attempts FROM gh_queue WHERE kind <> 'notify' "
                                             "ORDER BY id").fetchall()
        self.assertTrue(github_items)
        self.fail_next("timeout", "network", 401, 429, 401, 401)
        result = self.loop()
        self.assertEqual((result.sent, result.abandoned), (0, 1))
        self.assertFalse(log.exists(), "il notificatore ha chiamato gh")
        self.assertIsNone(ghqueue.block(self.lab.conn))
        self.assertEqual([tuple(r) for r in self.lab.conn.execute(
            "SELECT id, state, attempts FROM gh_queue WHERE kind <> 'notify' ORDER BY id").fetchall()],
            [tuple(r) for r in github_items])

    def test_notify_skipped_not_abandoned(self):
        for n in range(3):
            tuid = f"toolu_0{n}DOMANDA"
            self.ask(tuid)
            self.answer(tuid, at=self.clock[0] + timedelta(seconds=10))
            self.assertEqual(self.loop(), NR(skipped=1))
        summary = ghqueue.summary(self.lab.conn, now=self.clock[0], token="present")
        self.assertEqual((summary["abandoned"], summary["notify"]), (0, {"pending": 0, "abandoned": 0}))
        self.assertIsNone(session.queue_line(summary, "prog"))
        out = io.StringIO()
        self.assertEqual(board_cli.retry(self.state, None, out=out), 0)
        self.assertEqual(self.loop(), NR())
        self.assertEqual(self.sends(), [])

    def test_abandoned_notify_of_closed_work_not_counted(self):
        """Minore 58 (O1 della revisione finale): un avviso abbandonato conta (in `summary` e nella riga d'avvio) solo
        finché il suo lavoro è aperto; alla chiusura del lavoro la riga sparisce."""
        self.ask()
        self.fail_next(401, 401, 401)
        self.assertEqual(self.loop().abandoned, 1)
        self.assertEqual(self.row()["state"], "abandoned")
        summary = ghqueue.summary(self.lab.conn, now=self.clock[0], token="present")
        self.assertEqual(summary["notify"], {"pending": 0, "abandoned": 1})        # controllo positivo
        self.assertIn("1 avviso Telegram non mandato", session.queue_line(summary, "prog"))
        phases.set_phase(self.lab.conn, self.state, self.lab.work, "closed", "abandoned",
                         now=self.clock[0] + timedelta(seconds=30))
        summary = ghqueue.summary(self.lab.conn, now=self.clock[0] + timedelta(days=30), token="present")
        self.assertEqual(summary["notify"], {"pending": 0, "abandoned": 0})
        self.assertIsNone(session.queue_line(summary, "prog"))

    def test_foreign_repo_queued_notify_not_sent(self):
        """F3 della revisione finale (decisione 18): la `notify` entra in coda con le scritture della scheda; lo
        svuotatore segna il repo come di un altro account; alla scadenza l'avviso non parte (`ended`), come non ne
        arrivano più dopo."""
        self.ask()
        self.assertEqual(self.row()["state"], "pending")
        ghqueue.set_foreign(self.lab.conn, REPO, now=self.clock[0])
        self.assertEqual(self.loop(), NR(skipped=1))
        self.assertEqual(self.sends(), [])
        self.assertEqual(json.loads(self.row()["result"]), {"sent": False, "reason": "ended"})

    def test_notify_replace_one_row_per_work(self):
        revs = []
        for n in range(10):
            tuid = f"toolu_{n:02d}DOMANDA"
            self.ask(tuid)
            revs.append(self.row()["rev"])
            self.answer(tuid, at=self.clock[0] + timedelta(seconds=5))
            self.clock[0] += timedelta(seconds=10)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(revs, list(range(1, 11)))


if __name__ == "__main__":
    unittest.main()
