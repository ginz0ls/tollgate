"""Il client Telegram (C4b, decisione 28): HTTPS stretto verso un host fisso, corpo JSON, errori a
testo fisso senza URL né chiave, e il finto a file del modo di test. Tutto sotto `no_network()`."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
import unittest
import urllib.request
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from tests.helpers import BIN, TempState, no_network
from tollgate_core import telegram
from tollgate_core.ghcli import Secret
from tollgate_core.paths import State


def bot_key() -> str:
    """La chiave del bot dei test, costruita a pezzi: mai una forma di chiave come letterale."""
    return "123456" + ":" + "A" * 34


CHAT = 424242


class FakeResponse:
    def __init__(self, body=None, status=200, raw=None):
        self._buf = io.BytesIO(raw if raw is not None else json.dumps(body).encode())
        self.status = status
        self.closed = False

    def read(self, n=-1):
        return self._buf.read(n)

    def close(self):
        self.closed = True


class FakeOpener:
    """`open(request, timeout)` registra la richiesta e restituisce o solleva il prossimo esito."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.requests = []
        self.timeouts = []

    def open(self, request, timeout=None):
        self.requests.append(request)
        self.timeouts.append(timeout)
        out = self.outcomes.pop(0)
        if isinstance(out, BaseException):
            raise out
        return out


def ok(result):
    return FakeResponse({"ok": True, "result": result})


def private_update(uid, chat_id=CHAT, text="ciao", **chat):
    return {"update_id": uid, "message": {"message_id": uid, "date": 1, "text": text,
                                          "chat": {"id": chat_id, "type": "private", **chat}}}


class TelegramCase(unittest.TestCase):
    def setUp(self):
        self.enterContext(no_network())
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-test-tg-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fake = self.tmp / "telegram.json"
        self.bot = Secret(bot_key())
        os.environ.pop(telegram.FAKE_ENV, None)

    def use_fake(self, **data):
        self.fake.write_text(json.dumps({"bot": bot_key(), **data}))
        os.environ[telegram.FAKE_ENV] = str(self.fake)

    def fake_calls(self):
        return json.loads(self.fake.read_text()).get("calls", [])

    def assert_clean(self, error, text=""):
        """Né la chiave, né l'URL, né il testo mandato in un errore, nella sua catena o nel suo
        traceback; nessuna eccezione concatenata."""
        key = bot_key()
        shown = "\n".join([str(error), repr(error), repr(error.args),
                           "".join(traceback.format_exception(error))])
        self.assertFalse(key in shown, "la chiave è in un errore")
        self.assertFalse(key.split(":")[1] in shown, "parte della chiave in un errore")
        self.assertFalse(telegram.API_HOST in shown, "l'URL è in un errore")
        self.assertFalse("/bot" in shown, "l'URL è in un errore")
        if text:
            self.assertFalse(text in shown, "il testo mandato è in un errore")
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)


class ClientTest(TelegramCase):
    def test_send_posts_json(self):
        opener = FakeOpener(ok({"message_id": 7}))
        result = telegram.send(self.state, self.bot, Secret(str(CHAT)), "tollgate: prova",
                               opener=opener)
        self.assertEqual(result, {"message_id": 7})
        (req,) = opener.requests
        self.assertEqual(req.get_method(), "POST")
        self.assertTrue(req.full_url == f"https://{telegram.API_HOST}/bot{bot_key()}/sendMessage",
                        "URL diverso da quello atteso")
        self.assertEqual({k.lower(): v for k, v in req.header_items()}["content-type"],
                         "application/json")
        self.assertEqual(json.loads(req.data.decode("utf-8")),
                         {"chat_id": CHAT, "text": "tollgate: prova"})
        self.assertEqual(opener.timeouts, [telegram.TIMEOUT_S])
        # l'id della chat anche come intero, e dal finto a file con il registro
        self.use_fake()
        result = telegram.send(self.state, self.bot, CHAT, "tollgate: prova")
        self.assertEqual(result["chat"]["id"], CHAT)
        self.assertIsInstance(result["message_id"], int)
        (logged,) = self.fake_calls()
        self.assertEqual({k: logged[k] for k in ("method", "body", "bot_ok")},
                         {"method": "sendMessage", "bot_ok": True,
                          "body": {"chat_id": CHAT, "text": "tollgate: prova"}})
        self.assertIsInstance(logged["at"], float)
        # una chiave diversa da quella del finto: 401, e il registro lo dice senza la chiave
        other = Secret("654321" + ":" + "B" * 34)
        with self.assertRaises(telegram.TelegramError) as cm:
            telegram.send(self.state, other, CHAT, "tollgate: prova")
        self.assertEqual((cm.exception.error_class, cm.exception.status), ("rejected", 401))
        self.assertFalse(self.fake_calls()[-1]["bot_ok"])
        self.assertFalse("B" * 34 in self.fake.read_text(), "chiave nel registro del finto")
        # testo vuoto o oltre il limite di Telegram: rifiuto senza chiamata
        for text in ("", "x" * 4097):
            with self.subTest(size=len(text)):
                opener = FakeOpener()
                with self.assertRaises(telegram.TelegramError) as cm:
                    telegram.send(self.state, self.bot, CHAT, text, opener=opener)
                self.assertEqual((cm.exception.error_class, cm.exception.status),
                                 ("rejected", None))
                self.assertEqual(opener.requests, [])

    def test_body_never_in_url(self):
        text = "tollgate: a?b=c&d#e/f g %2F ñ"
        opener = FakeOpener(ok({"message_id": 1}))
        telegram.send(self.state, self.bot, CHAT, text, opener=opener)
        (req,) = opener.requests
        parts = urlsplit(req.full_url)
        self.assertEqual((parts.query, parts.fragment), ("", ""))
        for piece in ("a?b", "c&d", "#e", "f g", "%2F", "ñ", str(CHAT)):
            self.assertFalse(piece in req.full_url, "un pezzo del testo o la chat è nell'URL")
        self.assertEqual(json.loads(req.data.decode("utf-8"))["text"], text)

    def test_lone_surrogate_text(self):
        """Minore M3 del Task 12: un surrogato isolato nel testo non solleva `UnicodeEncodeError` fuori da
        `TelegramError` (il corpo è JSON in ASCII, con le sequenze `\\u`)."""
        text = "tollgate: a\ud800b"
        opener = FakeOpener(ok({"message_id": 1}))
        telegram.send(self.state, self.bot, CHAT, text, opener=opener)
        (req,) = opener.requests
        self.assertTrue(req.data.isascii())
        self.assertEqual(json.loads(req.data.decode("ascii"))["text"], text)

    def test_errors_never_contain_url_or_key(self):
        url = f"https://{telegram.API_HOST}/bot{bot_key()}/sendMessage"

        def http(code):
            return HTTPError(url, code, f"errore per {url}", {}, io.BytesIO(url.encode()))

        cases = [http(c) for c in (400, 401, 403, 404, 409, 429, 500)] + [
            TimeoutError(f"lento: {url}"), URLError(f"niente dns per {url}"),
            URLError(TimeoutError(url)), ConnectionResetError(url),
            FakeResponse(raw=f"<html>{url}</html>".encode()),
            FakeResponse(raw=b"x" * (telegram.MAX_BYTES + 1)),
            FakeResponse({"ok": False, "description": url}),
            FakeResponse({"ok": False, "description": url}, status=400),
        ]
        text = "tollgate: testo che non esce"
        for outcome in cases:
            with self.subTest(outcome=type(outcome).__name__,
                              code=getattr(outcome, "code", getattr(outcome, "status", None))):
                with self.assertRaises(telegram.TelegramError) as cm:
                    telegram.send(self.state, self.bot, CHAT, text, opener=FakeOpener(outcome))
                self.assert_clean(cm.exception, text)
        # anche gli errori decisi senza chiamata e quelli del finto a file
        os.environ[telegram.FAKE_ENV] = str(self.tmp / "manca.json")
        for call in (lambda: telegram.send(self.state, self.bot, CHAT, text),
                     lambda: telegram.call(self.state, self.bot, "send/" + bot_key(), {}),
                     lambda: telegram.send(self.state, Secret(bot_key() + "/x"), CHAT, text)):
            with self.assertRaises(telegram.TelegramError) as cm:
                call()
            self.assert_clean(cm.exception, text)

    def test_error_has_no_context(self):
        def boom(*a, **kw):
            raise URLError(f"https://{telegram.API_HOST}/bot{bot_key()}/getUpdates")

        opener = FakeOpener()
        opener.open = boom
        with self.assertRaises(telegram.TelegramError) as cm:
            telegram.call(self.state, self.bot, "getUpdates", {}, opener=opener)
        self.assertIsNone(cm.exception.__context__)
        self.assertIsNone(cm.exception.__cause__)
        self.assertFalse(cm.exception.__suppress_context__)
        self.assert_clean(cm.exception)
        # un errore di prova (`no_network`) sale così com'è, mai un `TelegramError`
        opener.open = lambda *a, **kw: (_ for _ in ()).throw(AssertionError("rete in un test"))
        with self.assertRaises(AssertionError):
            telegram.call(self.state, self.bot, "getUpdates", {}, opener=opener)

    def test_error_classes(self):
        def http(code):
            return HTTPError("https://x.invalid/", code, "x", {}, None)

        cases = [(http(400), "rejected", 400), (http(401), "rejected", 401),
                 (http(403), "rejected", 403), (http(404), "rejected", 404),
                 (http(409), "rejected", 409), (http(429), "transient", 429),
                 (http(500), "transient", 500), (http(502), "transient", 502),
                 (http(302), "rejected", 302), (FakeResponse({}, status=301), "rejected", 301),
                 (FakeResponse({"ok": False}, status=429), "transient", 429),
                 (TimeoutError(), "transient", None), (URLError("x"), "transient", None),
                 (OSError("x"), "transient", None),
                 (FakeResponse(raw=b"{rotto"), "transient", 200),
                 (FakeResponse(raw=b"x" * (telegram.MAX_BYTES + 1)), "transient", 200),
                 (FakeResponse({"ok": False}), "rejected", 200),
                 (FakeResponse({"ok": True}), "rejected", 200),
                 (FakeResponse([1, 2]), "rejected", 200)]
        for outcome, error_class, status in cases:
            with self.subTest(outcome=type(outcome).__name__, status=status):
                with self.assertRaises(telegram.TelegramError) as cm:
                    telegram.call(self.state, self.bot, "getUpdates", {},
                                  opener=FakeOpener(outcome))
                self.assertEqual((cm.exception.error_class, cm.exception.status),
                                 (error_class, status))
        # la risposta si chiude sempre, anche quando è troppo grande
        big = FakeResponse(raw=b"x" * (telegram.MAX_BYTES + 1))
        with self.assertRaises(telegram.TelegramError):
            telegram.call(self.state, self.bot, "getUpdates", {}, opener=FakeOpener(big))
        self.assertTrue(big.closed)
        # risposta al limite: va bene
        body = json.dumps({"ok": True, "result": "x"}).encode()
        exact = FakeResponse(raw=body + b" " * (telegram.MAX_BYTES - len(body)))
        self.assertEqual(telegram.call(self.state, self.bot, "getUpdates", {},
                                       opener=FakeOpener(exact)), "x")
        self.assertTrue(exact.closed)
        # il finto a file: gli esiti di `fail` in ordine, poi la risposta
        self.use_fake(fail=[500, 429, "timeout", "network", 400])
        for error_class, status in (("transient", 500), ("transient", 429),
                                    ("transient", None), ("transient", None),
                                    ("rejected", 400)):
            with self.assertRaises(telegram.TelegramError) as cm:
                telegram.send(self.state, self.bot, CHAT, "tollgate: prova")
            self.assertEqual((cm.exception.error_class, cm.exception.status),
                             (error_class, status))
        self.assertIn("message_id", telegram.send(self.state, self.bot, CHAT, "tollgate: prova"))
        self.assertEqual(len(self.fake_calls()), 6)
        self.assertEqual(json.loads(self.fake.read_text())["fail"], [])

    def test_opener_wins_over_fake(self):
        self.use_fake()
        opener = FakeOpener(ok({"message_id": 99}))
        self.assertEqual(telegram.send(self.state, self.bot, CHAT, "tollgate: prova",
                                       opener=opener), {"message_id": 99})
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(self.fake_calls(), [])

    def test_opener_refuses_redirect_and_proxy(self):
        with mock.patch.dict(os.environ, {"https_proxy": "http://proxy.invalid:3128",
                                          "HTTPS_PROXY": "http://proxy.invalid:3128",
                                          "all_proxy": "http://proxy.invalid:3128"}):
            opener = telegram.build_opener()
        self.assertIsInstance(opener, urllib.request.OpenerDirector)
        for scheme in ("http", "file", "ftp", "data"):
            with self.subTest(scheme=scheme):
                self.assertNotIn(scheme, opener.handle_open)
        self.assertEqual([type(h) for h in opener.handle_open["https"]],
                         [urllib.request.HTTPSHandler])
        self.assertFalse(any(hasattr(h, "proxy_open") for h in opener.handlers))
        self.assertFalse(any(isinstance(h, urllib.request.ProxyHandler) and h.proxies
                             for h in opener.handlers))
        redirect = [h for h in opener.handlers
                    if isinstance(h, urllib.request.HTTPRedirectHandler)]
        self.assertEqual(len(redirect), 1)
        req = urllib.request.Request(f"https://{telegram.API_HOST}/x")
        for code in (301, 302, 303, 307, 308):
            with self.subTest(code=code):
                fp = FakeResponse({})
                with self.assertRaises(telegram.TelegramError) as cm:
                    getattr(redirect[0], f"http_error_{code}")(req, fp, code, "x", {})
                self.assertEqual((cm.exception.error_class, cm.exception.status),
                                 ("rejected", code))
                self.assertTrue(fp.closed)
                with self.assertRaises(telegram.TelegramError):
                    redirect[0].redirect_request(req, None, code, "x", {}, "https://a.invalid/")
        for url in ("http://api.example.invalid/", "file:///etc/hostname"):
            with self.subTest(url=url), self.assertRaises(URLError):
                opener.open(url, timeout=1)
        # un redirect visto da `call` (dentro l'opener) diventa un rifiuto pulito
        raiser = FakeOpener(telegram.TelegramError("rejected", 302))
        with self.assertRaises(telegram.TelegramError) as cm:
            telegram.call(self.state, self.bot, "getUpdates", {}, opener=raiser)
        self.assertEqual((cm.exception.error_class, cm.exception.status), ("rejected", 302))
        self.assertIsNone(cm.exception.__context__)

    def test_test_mode_never_reaches_network(self):
        # nel processo del test: senza il finto, rifiuto prima di costruire l'opener
        with mock.patch.object(telegram, "build_opener",
                               side_effect=AssertionError("opener vero in modo di test")):
            for call in (lambda: telegram.send(self.state, self.bot, CHAT, "tollgate: prova"),
                         lambda: telegram.private_chats(self.state, self.bot)):
                with self.assertRaises(telegram.TelegramError) as cm:
                    call()
                self.assertEqual((cm.exception.error_class, cm.exception.status),
                                 ("rejected", None))
                self.assert_clean(cm.exception)
            # una variabile vuota vale come assente
            os.environ[telegram.FAKE_ENV] = ""
            with self.assertRaises(telegram.TelegramError):
                telegram.send(self.state, self.bot, CHAT, "tollgate: prova")
        # in un processo figlio (che `no_network` non copre): il modo di test rifiuta prima di
        # aprire un socket, e la variabile del finto senza la sentinella non conta
        code = (
            "import socket, sys\n"
            f"sys.path.insert(0, {str(BIN)!r})\n"
            "def refuse(*a, **kw):\n"
            "    print('SOCKET'); sys.exit(3)\n"
            "socket.socket = socket.create_connection = socket.getaddrinfo = refuse\n"
            "from tollgate_core import paths, telegram\n"
            "from tollgate_core.ghcli import Secret\n"
            "state = paths.resolve_state()\n"
            "key = Secret('123456' + ':' + 'A' * 34)\n"
            "try:\n"
            "    telegram.send(state, key, 424242, 'tollgate: prova')\n"
            "except telegram.TelegramError as e:\n"
            "    print(state.test_mode, e.error_class, e.status,\n"
            "          'urllib.request' in sys.modules)\n")
        env = {k: v for k, v in os.environ.items() if k != telegram.FAKE_ENV}
        env.update(TOLLGATE_STATE=str(self.ts.dir), HOME=str(self.tmp))
        r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True,
                           env=env, stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual((r.returncode, r.stdout), (0, "True rejected None False\n"),
                         r.stderr[-2000:])
        self.assertFalse(bot_key() in r.stdout + r.stderr, "chiave nell'uscita del figlio")

    def test_host_fixed(self):
        opener = FakeOpener(ok([]), ok({"message_id": 1}))
        telegram.call(self.state, self.bot, "getUpdates", {}, opener=opener)
        telegram.send(self.state, self.bot, CHAT, "tollgate: prova", opener=opener)
        for req in opener.requests:
            parts = urlsplit(req.full_url)
            self.assertEqual((parts.scheme, parts.hostname, parts.port, parts.username),
                             ("https", telegram.API_HOST, None, None))
            self.assertEqual(req.host, telegram.API_HOST)
        self.assertEqual(telegram.API_HOST, "api.telegram.org")
        # un metodo o una chiave che cambierebbero il percorso, l'host o la query: rifiuto senza
        # nessuna chiamata
        bad_methods = ("", "send/Message", "../x", "a?b", "a#b", "send Message", "a@b", "a.b",
                       "sendMessage\n")
        bad_keys = (bot_key() + "/x", bot_key() + "?x", bot_key() + "#x",
                    "x@evil.invalid:" + "A" * 34, "12:" + "A" * 34, bot_key().replace(":", ""))
        for method in bad_methods:
            with self.subTest(method=method):
                opener = FakeOpener()
                with self.assertRaises(telegram.TelegramError) as cm:
                    telegram.call(self.state, self.bot, method, {}, opener=opener)
                self.assertEqual((cm.exception.error_class, cm.exception.status),
                                 ("rejected", None))
                self.assertEqual(opener.requests, [])
        for n, key in enumerate(bad_keys):
            with self.subTest(key=n):
                opener = FakeOpener()
                with self.assertRaises(telegram.TelegramError) as cm:
                    telegram.call(self.state, Secret(key), "getUpdates", {}, opener=opener)
                self.assertEqual(cm.exception.error_class, "rejected")
                self.assertEqual(opener.requests, [])
        # fuori dal modo di test l'opener vero, costruito a ogni chiamata
        real = State(self.tmp / "stato", False)
        built = FakeOpener(ok({"message_id": 3}))
        with mock.patch.object(telegram, "build_opener", return_value=built) as factory:
            telegram.send(real, self.bot, CHAT, "tollgate: prova")
        self.assertEqual(factory.call_count, 1)
        self.assertEqual(urlsplit(built.requests[0].full_url).hostname, telegram.API_HOST)

    def test_private_chats(self):
        updates = [
            private_update(1, text="primo", first_name="Ada"),
            {"update_id": 2, "message": {"message_id": 2, "chat": {"id": -100123, "type": "group"},
                                         "text": "gruppo"}},
            {"update_id": 3, "channel_post": {"message_id": 3,
                                              "chat": {"id": -100456, "type": "channel"}}},
            {"update_id": 4, "edited_message": {"message_id": 1,
                                                "chat": {"id": 777, "type": "private"}}},
            private_update(5, text="secondo", first_name="Ada"),
            {"update_id": 6, "message": {"chat": {"id": True, "type": "private"}}},
            {"update_id": 7, "message": {"chat": {"id": "5", "type": "private"}}},
            {"update_id": 8, "message": "rotto"}, "rotto", {"update_id": 9},
            private_update(10, chat_id=-5),
            private_update(11, chat_id=31337, text="terzo"),
        ]
        opener = FakeOpener(ok(updates))
        self.assertEqual(telegram.private_chats(self.state, self.bot, opener=opener), [CHAT, 31337])
        self.assertEqual(opener.requests[0].full_url.rsplit("/", 1)[1], "getUpdates")
        last = telegram.private_messages(updates)
        self.assertEqual(list(last), [CHAT, 31337])
        self.assertEqual(last[CHAT]["text"], "secondo")
        for result in ([], {}, None, "x"):
            with self.subTest(result=result):
                self.assertEqual(telegram.private_chats(self.state, self.bot,
                                                        opener=FakeOpener(ok(result))), [])
        # dal finto a file
        self.use_fake(updates=[private_update(1)])
        self.assertEqual(telegram.private_chats(self.state, self.bot), [CHAT])
        self.assertEqual([c["method"] for c in self.fake_calls()], ["getUpdates"])


if __name__ == "__main__":
    unittest.main()
