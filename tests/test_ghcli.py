import json
import os
import shutil
import stat
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import TempState
from tests.test_gh import FakeGhCase
from tollgate_core import ghcli, paths
from tollgate_flow import gh


class ApiIncludeTest(FakeGhCase):
    def api(self, *args, **kw):
        return ghcli.api(self.state, self.tmp, *args, **kw)

    def test_api_include_status_parsed(self):
        self.set(api_status={
            "repos/o/r/branches/main/protection": {
                "status": 403, "message": "Upgrade to GitHub Pro or make this repository public",
                "body": {"message": "Upgrade to GitHub Pro or make this repository public"}},
            "repos/o/r/branches/dev/protection": {
                "status": 404, "message": "Branch not protected",
                "body": {"message": "Branch not protected", "status": "404"}}})
        got = self.api("repos/o/r/branches/main/protection", include=True)
        self.assertEqual(got.status, 403)
        self.assertEqual(got.data["message"], "Upgrade to GitHub Pro or make this repository public")
        self.assertIn("HTTP 403", got.stderr)
        got = self.api("repos/o/r/branches/dev/protection", include=True)
        self.assertEqual((got.status, got.data["message"]), (404, "Branch not protected"))
        self.assertEqual(self.calls()[0], ["api", "--include", "repos/o/r/branches/main/protection"])

    def test_api_include_success_and_empty_body(self):
        self.set(api_status={"p/ok": {"status": 200, "body": {"enabled": True}},
                             "p/none": {"status": 404}})
        got = self.api("p/ok", include=True)
        self.assertEqual((got.status, got.data), (200, {"enabled": True}))
        got = self.api("p/none", include=True)
        self.assertEqual((got.status, got.data), (404, None))

    def test_api_include_accepts_lf_only_separator(self):
        fake = self.tmp / "gh-lf"
        fake.write_text("#!/bin/sh\nprintf 'HTTP/1.1 200 OK\\nX: y\\n\\n{\"a\": 1}'\n")
        fake.chmod(0o755)
        with mock.patch.dict(os.environ, {"TOLLGATE_GH": str(fake)}):
            got = self.api("x", include=True)
        self.assertEqual((got.status, got.data), (200, {"a": 1}))

    def test_without_include_an_error_raises(self):
        self.set(api_status={"p/x": {"status": 404, "message": "Not Found",
                                     "body": {"message": "Not Found"}}})
        with self.assertRaises(ghcli.GhError):
            self.api("p/x")

    def test_include_without_status_line_raises(self):
        self.set()
        with self.assertRaises(ghcli.GhError):
            self.api("repos/o/r/issues/5", include=True)    # il finto non sa rispondere: uscita 1

    def test_plain_get_returns_decoded_body(self):
        self.set(issues={"5": {"number": 5, "title": "t"}})
        got = self.api("repos/o/r/issues/5")
        self.assertEqual((got.status, got.data["number"]), (None, 5))

    def test_paginate_requires_jq(self):
        with self.assertRaises(ValueError):
            self.api("repos/o/r/issues/5/comments", paginate=True)
        with self.assertRaises(ValueError):
            self.api("p", paginate=True, jq=".[]", include=True)

    def test_paginate_with_jq_gives_list_of_values(self):
        self.set(prs=[self.pr(5, comments=[{"id": 1, "body": "a", "author": {"login": "github-actions"}},
                                           {"id": 2, "body": "b", "author": {"login": "mario"}}])])
        got = self.api("repos/o/r/issues/5/comments", paginate=True, jq=".[]")
        self.assertEqual([c["user"]["login"] for c in got.data], ["github-actions[bot]", "mario"])
        self.assertEqual(got.data[0]["user"]["type"], "Bot")
        self.assertEqual(self.calls()[0][:4], ["api", "--paginate", "--jq", ".[]"])

    def test_method_fields_and_input_go_as_arguments(self):
        self.set(api_status={"p/x": {"status": 200, "body": {}}})
        self.api("p/x", method="POST", fields={"state": "success"}, input_file=self.tmp / "in.json")
        self.assertEqual(self.calls()[0], ["api", "--method", "POST", "-f", "state=success",
                                           "--input", str(self.tmp / "in.json"), "p/x"])

    def test_file_fields_go_as_body_from_file(self):
        self.set(api_status={"p/x": {"status": 200, "body": {}}})
        self.api("p/x", method="POST", file_fields={"body": self.tmp / "b.md"})
        self.assertEqual(self.calls()[0], ["api", "--method", "POST", "-F",
                                           f"body=@{self.tmp / 'b.md'}", "p/x"])

    def test_bot_logins_cover_rest_and_graphql(self):
        self.assertEqual(ghcli.BOT_LOGINS, ("github-actions[bot]", "github-actions"))
        self.set(prs=[self.pr(5, comments=[{"body": "x", "author": {"login": "github-actions"}}])])
        graphql = gh.pr_comments(self.state, self.tmp, 5)[0]["author"]["login"]
        rest = self.api("repos/o/r/issues/5/comments", paginate=True, jq=".[]").data[0]["user"]["login"]
        self.assertTrue({graphql, rest} <= set(ghcli.BOT_LOGINS))


def _done(rc=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(["gh"], rc, stdout, stderr)


EMPTY_500 = _done(1, stderr="unexpected end of JSON input\n")       # 500 a corpo vuoto, --paginate
HTTP_500 = _done(1, stderr="gh: Server Error (HTTP 500)\n")


class RetryTest(unittest.TestCase):
    """Le letture di `gh api` ritentano sui 5xx transitori; le scritture e i 4xx no."""

    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop(ghcli.RETRY_DELAYS_ENV, None)
        self.sleeps = []
        patch = mock.patch.object(ghcli, "_sleep", self.sleeps.append)
        patch.start()
        self.addCleanup(patch.stop)

    def answers(self, *results):
        patch = mock.patch.object(ghcli, "run", side_effect=list(results))
        run = patch.start()
        self.addCleanup(patch.stop)
        return run

    def test_get_500_then_ok(self):
        run = self.answers(HTTP_500, _done(stdout='{"a": 1}'))
        self.assertEqual(ghcli.api(self.state, ".", "p/x").data, {"a": 1})
        self.assertEqual((run.call_count, self.sleeps), (2, [2]))

    def test_paginate_empty_body_then_ok(self):
        run = self.answers(EMPTY_500, _done(stdout='{"n":1}\n{"n":2}\n'))
        got = ghcli.api(self.state, ".", "p/x", paginate=True, jq=".[]")
        self.assertEqual(got.data, [{"n": 1}, {"n": 2}])
        self.assertEqual(run.call_count, 2)

    def test_always_500_gives_todays_error(self):
        run = self.answers(HTTP_500, HTTP_500, HTTP_500)
        with self.assertRaises(ghcli.GhError) as e:
            ghcli.api(self.state, ".", "p/x")
        self.assertEqual(str(e.exception), "gh api p/x: gh: Server Error (HTTP 500)")
        self.assertEqual((run.call_count, self.sleeps), (3, [2, 4]))
        self.assertEqual(ghcli.RETRY_DELAYS_S, (2, 4))

    def test_writes_are_not_retried(self):
        for method in ("POST", "PATCH", "PUT", "DELETE"):
            with self.subTest(method=method):
                run = self.answers(HTTP_500, _done(stdout="{}"))
                with self.assertRaises(ghcli.GhError):
                    ghcli.api(self.state, ".", "p/x", method=method)
                self.assertEqual(run.call_count, 1)
        self.assertEqual(self.sleeps, [])

    def test_include_4xx_is_a_result_and_5xx_is_retried(self):
        def status(code):
            return _done(1, f"HTTP/2.0 {code} X\nA: b\r\n\r\n{{\"message\": \"m\"}}",
                         f"gh: m (HTTP {code})\n")
        for code in (403, 404):
            with self.subTest(code=code):
                run = self.answers(status(code), status(200))
                got = ghcli.api(self.state, ".", "p/x", include=True)
                self.assertEqual((got.status, got.data, run.call_count), (code, {"message": "m"}, 1))
        self.assertEqual(self.sleeps, [])
        # una riga di stato 502 ritenta anche se lo stderr non dice HTTP 5xx
        run = self.answers(_done(1, "HTTP/2.0 502 Bad Gateway\nA: b\r\n\r\n", "gh: boom\n"),
                           status(404))
        self.assertEqual(ghcli.api(self.state, ".", "p/x", include=True).status, 404)
        self.assertEqual((run.call_count, self.sleeps), (2, [2]))

    def test_4xx_without_include_is_not_retried(self):
        for code in (404, 422):
            with self.subTest(code=code):
                run = self.answers(_done(1, stderr=f"gh: m (HTTP {code})\n"), _done(stdout="{}"))
                with self.assertRaises(ghcli.GhError):
                    ghcli.api(self.state, ".", "p/x")
                self.assertEqual(run.call_count, 1)
        self.assertEqual(self.sleeps, [])

    def test_timeout_is_not_retried(self):
        run = self.answers(ghcli.GhError("gh api p/x: timeout dopo 60 s"), _done(stdout="{}"))
        with self.assertRaises(ghcli.GhError):
            ghcli.api(self.state, ".", "p/x")
        self.assertEqual((run.call_count, self.sleeps), (1, []))

    def test_run_json_lines_retries_api_reads_only(self):
        run = self.answers(EMPTY_500, _done(stdout='{"n":1}\n'))
        self.assertEqual(ghcli.run_json_lines(self.state, ".", ["api", "--paginate", "--jq", ".[]", "p"]),
                         [{"n": 1}])
        self.assertEqual(run.call_count, 2)
        for args in (["api", "--method", "POST", "p"], ["api", "-X", "POST", "p"],
                     ["api", "--method=POST", "p"], ["pr", "list", "--json", "number"]):
            with self.subTest(args=args):
                run = self.answers(HTTP_500, _done(stdout='{"n":1}\n'))
                with self.assertRaises(ghcli.GhError):
                    ghcli.run_json_lines(self.state, ".", args)
                self.assertEqual(run.call_count, 1)

    def test_run_json_retries_api_reads_only(self):
        run = self.answers(HTTP_500, _done(stdout='{"a": 1}'))
        self.assertEqual(ghcli.run_json(self.state, ".", ["api", "p"]), {"a": 1})
        self.assertEqual(run.call_count, 2)
        run = self.answers(HTTP_500, _done(stdout="[]"))
        with self.assertRaises(ghcli.GhError):
            ghcli.run_json(self.state, ".", ["pr", "create", "--title", "t"])
        self.assertEqual(run.call_count, 1)

    def test_api_field_arguments_make_a_write(self):
        """gh passa a POST con `-f`/`-F`/`--field`/`--raw-field`/`--input` anche senza `--method`."""
        for extra in (["-f", "x=y"], ["-F", "x=@f"], ["-fx=y"], ["--field", "x=y"],
                      ["--field=x=y"], ["--raw-field", "x=y"], ["--raw-field=x=y"],
                      ["--input", "in.json"], ["--input=in.json"]):
            with self.subTest(extra=extra):
                run = self.answers(HTTP_500, _done(stdout='{"n":1}\n'))
                with self.assertRaises(ghcli.GhError):
                    ghcli.run_json(self.state, ".", ["api", *extra, "p"])
                self.assertEqual(run.call_count, 1)
        for kw in ({"fields": {"x": "y"}}, {"file_fields": {"x": "f"}}, {"input_file": "in.json"}):
            with self.subTest(kw=kw):
                run = self.answers(HTTP_500, _done(stdout="{}"))
                with self.assertRaises(ghcli.GhError):
                    ghcli.api(self.state, ".", "p/x", **kw)
                self.assertEqual(run.call_count, 1)
        self.assertEqual(self.sleeps, [])

    def test_delays_from_test_env_only_in_test_mode(self):
        os.environ[ghcli.RETRY_DELAYS_ENV] = "0,0.5"
        self.answers(HTTP_500, HTTP_500, HTTP_500)
        with self.assertRaises(ghcli.GhError):
            ghcli.api(self.state, ".", "p/x")
        self.assertEqual(self.sleeps, [0, 0.5])
        self.sleeps.clear()
        real = paths.State(self.ts.dir, False)          # fuori dai test la variabile non conta
        self.answers(HTTP_500, HTTP_500, HTTP_500)
        with self.assertRaises(ghcli.GhError):
            ghcli.api(real, ".", "p/x")
        self.assertEqual(self.sleeps, [2, 4])
        self.assertIn(ghcli.RETRY_DELAYS_ENV, paths.TEST_ENVS)

    def test_bad_retry_delays_is_config_error(self):
        # il valore viene dall'ambiente di prova: un testo malformato è un errore con il nome
        # della variabile, mai un `ValueError` nudo; `gh` non parte
        for value in ("abc", "1,,2", "0,x", "-1", "nan", "inf", "1;2"):
            with self.subTest(value=value):
                os.environ[ghcli.RETRY_DELAYS_ENV] = value
                run = self.answers(_done(stdout="{}"))
                with self.assertRaises(ghcli.GhError) as e:
                    ghcli.api(self.state, ".", "p/x")
                self.assertIn(ghcli.RETRY_DELAYS_ENV, str(e.exception))
                self.assertEqual((run.call_count, self.sleeps), (0, []))

    def test_paginate_non_object_values(self):
        for out in ("1\n2\n", '"testo"\n', "[1]\n", "null\n", '{"n":1}\n5\n'):
            with self.subTest(out=out):
                self.answers(_done(stdout=out))
                with self.assertRaises(ghcli.GhError) as e:
                    ghcli.api(self.state, ".", "p/x", paginate=True, jq=".[]")
                self.assertIn("non è un oggetto", str(e.exception))
                self.assertTrue(str(e.exception).startswith("gh api --paginate:"),
                                str(e.exception))

    def test_write_declared_idempotent_is_retried(self):
        run = self.answers(EMPTY_500, _done(stdout='{"a": 1}'))
        got = ghcli.api(self.state, ".", "p/x", method="POST", input_file="in.json", retry=True)
        self.assertEqual((got.data, run.call_count, self.sleeps), ({"a": 1}, 2, [2]))
        self.sleeps.clear()
        run = self.answers(HTTP_500, HTTP_500, HTTP_500)
        with self.assertRaises(ghcli.GhError) as e:
            ghcli.api(self.state, ".", "p/x", method="PATCH", retry=True)
        self.assertEqual(str(e.exception), "gh api --method: gh: Server Error (HTTP 500)")
        self.assertEqual((run.call_count, self.sleeps), (3, [2, 4]))
        self.sleeps.clear()
        run = self.answers(HTTP_500, _done(stdout="{}"))       # di default una scrittura no
        with self.assertRaises(ghcli.GhError):
            ghcli.api(self.state, ".", "p/x", method="POST")
        self.assertEqual((run.call_count, self.sleeps), (1, []))

    def test_retry_true_keeps_4xx_final(self):
        run = self.answers(_done(1, stderr="gh: m (HTTP 422)\n"), _done(stdout="{}"))
        with self.assertRaises(ghcli.GhError):
            ghcli.api(self.state, ".", "p/x", method="POST", retry=True)
        self.assertEqual((run.call_count, self.sleeps), (1, []))


class FakeGhFlakyTest(FakeGhCase):
    """`api_flaky` del gh finto: risponde prima con gli errori elencati, poi normalmente."""

    def test_flaky_path_fails_then_answers(self):
        sha = "a" * 40
        self.set(commit_pulls={sha: [{"number": 1}]},
                 api_flaky={f"repos/o/r/commits/{sha}/pulls": ["unexpected end of JSON input"]})
        with mock.patch.object(ghcli, "_sleep") as sleep:
            got = ghcli.api(self.state, self.tmp, f"repos/o/r/commits/{sha}/pulls?per_page=100",
                            paginate=True, jq=".[]")
        self.assertEqual(got.data, [{"number": 1}])
        self.assertEqual(len(self.calls()), 2)
        sleep.assert_called_once_with(2)
        self.assertEqual(self.read()["api_flaky"], {f"repos/o/r/commits/{sha}/pulls": []})


ENVGH = Path(__file__).resolve().parent / "envgh.py"
TOKEN = "PROVA-123"


def _shape_ghp():
    return "gh" + "p_" + "A" * 36           # forma di un token classico, costruita a pezzi


def _shape_pat():
    return "github" + "_pat_" + "B" * 40     # forma di un token a grana fine


def _http(status, headers=None, body=None, reason="X"):
    """L'uscita di `gh api --include` come la stampa gh (V2): riga di stato, intestazioni
    terminate da `\\r\\n`, riga vuota, corpo JSON. gh vero stampa sempre qualche intestazione."""
    headers = {"Content-Type": "application/json; charset=utf-8"} if headers is None else headers
    lines = "".join(f"{k}: {v}\r\n" for k, v in headers.items())
    text = "" if body is None else json.dumps(body)
    return f"HTTP/2.0 {status} {reason}\n{lines}\r\n{text}"


class EnvGhCase(unittest.TestCase):
    """`tests/envgh.py` al posto di `gh`: registra argomenti, nomi delle variabili e, per
    `GH_TOKEN`, solo l'esito del confronto con il token dei test."""

    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-envgh-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.spec = self.tmp / "spec.json"
        self.log = self.tmp / "log"
        env = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(ENVGH),
                                           "TOLLGATE_ENVGH_SPEC": str(self.spec)})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        self.answer()

    def answer(self, rc=0, stdout=None, stderr="", sleep=0):
        stdout = _http(200, body={}) if stdout is None else stdout
        self.spec.write_text(json.dumps({"log": str(self.log), "rc": rc, "stdout": stdout,
                                         "stderr": stderr, "sleep": sleep}))

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(x) for x in self.log.read_text().splitlines()]

    @property
    def tmpdir(self):
        return self.ts.dir / "tmp"

    def assertNoTokenInArgv(self, call):
        self.assertFalse(any(TOKEN in a for a in call["argv"]), "un argomento contiene il token")


class SecretTest(unittest.TestCase):
    def test_secret_repr_hides_value(self):
        s = ghcli.Secret(TOKEN)
        for text in (repr(s), str(s), f"{s}", repr([s]), "%s" % (s,)):
            self.assertEqual(text.replace("[", "").replace("]", ""), "Secret(***)")
            self.assertFalse(TOKEN in text, "il valore del segreto è nel testo")
        self.assertTrue(s.reveal() == TOKEN, "reveal non dà il valore")
        self.assertFalse(hasattr(s, "__dict__"), "Secret ha un __dict__")

    def test_redact_secret_and_token_shapes(self):
        text = "x " + TOKEN + " y " + _shape_ghp() + " " + _shape_pat()
        got = ghcli.redact(text, (ghcli.Secret(TOKEN),))
        for value in (TOKEN, _shape_ghp(), _shape_pat()):
            self.assertFalse(value in got, "un valore non è redatto")
        self.assertEqual(got.count("[token]"), 3)
        self.assertEqual(ghcli.redact("gh: Not Found (HTTP 404)"), "gh: Not Found (HTTP 404)")
        for prefix in ("gh" + "o_", "gh" + "u_", "gh" + "s_", "gh" + "r_"):
            with self.subTest(prefix=prefix):
                self.assertEqual(ghcli.redact("a " + prefix + "C" * 36 + "."), "a [token].")

    def test_redact_has_no_left_boundary(self):
        # una forma di token attaccata a ciò che la precede (`%20` di un URL, una lettera) si redige lo stesso
        for before in ("%20", "x", "_", "9"):
            with self.subTest(before=before):
                got = ghcli.redact("a " + before + _shape_ghp() + " b")
                self.assertFalse(_shape_ghp() in got, "la forma non è redatta")
                self.assertEqual(got, "a " + before + "[token] b")
        self.assertEqual(ghcli.redact("x" + "gh" + "p_" + "C" * 15), "x" + "gh" + "p_" + "C" * 15)   # il minimo di 16

    def test_redact_telegram_shape(self):
        """C4b, decisione 29: la forma di una chiave del bot si redige come un token."""
        key = "123456" + ":" + "A" * 34
        for text, want in (("x " + key + " y", "x [token] y"),
                           ("bot" + key + "/sendMessage", "bot[token]/sendMessage"),
                           ("12345" + ":" + "b-_9" * 8, "[token]"),
                           ("a" + key, "a[token]")):
            with self.subTest(size=len(text)):
                got = ghcli.redact(text)
                self.assertFalse(key in got, "la chiave non è redatta")
                self.assertEqual(got, want)
        for text in ("1234" + ":" + "A" * 34, "123456" + ":" + "A" * 29, "ore 12:30:45",
                     "issue 123456: titolo"):
            with self.subTest(keep=text[:12]):
                self.assertEqual(ghcli.redact(text), text)

    def test_empty_secret_is_refused(self):
        # un token vuoto farebbe usare a `gh` le credenziali dell'agente
        with self.assertRaises(ValueError):
            ghcli.Secret("")


class ChildEnvTest(EnvGhCase):
    def test_token_only_in_child_env(self):
        os.environ["GH_TOKEN"] = "altro"
        os.environ["GITHUB_TOKEN"] = "altro"
        ghcli.run(self.state, self.tmp, ["api", "user"], token=ghcli.Secret(TOKEN))
        call = self.calls()[0]
        self.assertEqual(call["gh_token"], "match")
        self.assertNotIn("GITHUB_TOKEN", call["env"])
        self.assertNoTokenInArgv(call)

    def test_token_drops_gh_host_and_debug(self):
        names = ("GH_HOST", "GH_DEBUG", "DEBUG", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN")
        for name in names:
            os.environ[name] = "1"
        self.assertEqual(ghcli.TOKEN_ENV_DROP, ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN",
                                                "GITHUB_ENTERPRISE_TOKEN", "GH_HOST", "GH_DEBUG",
                                                "DEBUG"))
        ghcli.run(self.state, self.tmp, ["api", "user"], token=ghcli.Secret(TOKEN))
        call = self.calls()[0]
        self.assertEqual([n for n in names if n in call["env"]], [])
        self.assertIn("GH_PROMPT_DISABLED", call["env"])

    def test_no_token_keeps_environment(self):
        os.environ["GH_TOKEN"] = TOKEN       # quello dell'utente, qui con il valore dei test
        os.environ["GH_HOST"] = "github.com"
        ghcli.run(self.state, self.tmp, ["api", "user"])
        call = self.calls()[0]
        self.assertEqual(call["gh_token"], "match")
        self.assertIn("GH_HOST", call["env"])
        os.environ.pop("GH_TOKEN")
        ghcli.run(self.state, self.tmp, ["api", "user"])
        self.assertEqual(self.calls()[1]["gh_token"], "absent")

    def test_token_call_pins_hostname(self):
        secret = ghcli.Secret(TOKEN)
        ghcli.call(self.state, ["api", "user"], token=secret)
        ghcli.graphql(self.state, "query { viewer { login } }", {}, token=secret,
                      tmpdir=self.tmpdir, timeout=5)
        ghcli.rest(self.state, "GET", "repos/o/r", token=secret, tmpdir=self.tmpdir, timeout=5)
        ghcli.call(self.state, ["api", "user"])
        ghcli.graphql(self.state, "query { viewer { login } }", {}, tmpdir=self.tmpdir, timeout=5)
        ghcli.rest(self.state, "GET", "repos/o/r", tmpdir=self.tmpdir, timeout=5)
        calls = self.calls()
        for call in calls[:3]:
            self.assertEqual(call["argv"][:3], ["api", "--hostname", "github.com"])
            self.assertEqual(call["gh_token"], "match")
            self.assertNoTokenInArgv(call)
        for call in calls[3:]:
            self.assertNotIn("--hostname", call["argv"])
        self.assertEqual(calls[0]["argv"], ["api", "--hostname", "github.com", "--include", "user"])
        self.assertEqual(calls[3]["argv"], ["api", "--include", "user"])
        with self.assertRaises(ValueError):
            ghcli.call(self.state, ["pr", "list"])

    def test_pin_host_without_token(self):
        # F2: le chiamate del client `agent` fatte da `ghops` fissano github.com anche senza token; l'ambiente
        # ereditato resta com'è (niente `GH_TOKEN` messo da `ghcli`).
        ghcli.graphql(self.state, "query { viewer { login } }", {}, pin_host=True, tmpdir=self.tmpdir, timeout=5)
        ghcli.rest(self.state, "GET", "repos/o/r", pin_host=True, tmpdir=self.tmpdir, timeout=5)
        ghcli.rest(self.state, "POST", "repos/o/r/issues", body={"title": "T"}, pin_host=True,
                   tmpdir=self.tmpdir, timeout=5)
        calls = self.calls()
        self.assertEqual(len(calls), 3)
        for call in calls:
            self.assertEqual(call["argv"][:3], ["api", "--hostname", "github.com"])
            self.assertIn("--include", call["argv"])
            self.assertNotEqual(call["gh_token"], "match")
        self.assertEqual(calls[1]["argv"], ["api", "--hostname", "github.com", "--include", "repos/o/r"])

    def test_call_cwd_is_state_root_and_headers_lowercase(self):
        self.answer(stdout=_http(200, {"X-OAuth-Scopes": "repo, project",
                                       "X-Ratelimit-Remaining": "4999"}, {"login": "u"}))
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual(Path(self.calls()[0]["cwd"]).resolve(), self.ts.dir.resolve())
        self.assertEqual(got.headers, {"x-oauth-scopes": "repo, project",
                                       "x-ratelimit-remaining": "4999"})
        self.assertEqual((got.status, got.data, got.errors, got.error_class, got.retry_after_s),
                         (200, {"login": "u"}, [], None, None))


class RedactedMessagesTest(EnvGhCase):
    def test_failed_message_is_redacted(self):
        self.answer(rc=1, stdout="", stderr="gh: Bad credentials " + _shape_ghp() + " (HTTP 401)\n")
        attempts = (lambda: ghcli.run_json(self.state, self.tmp, ["api", "user"]),
                    lambda: ghcli.run_json_lines(self.state, self.tmp, ["api", "--paginate",
                                                                        "--jq", ".[]", "user"]),
                    lambda: ghcli.api(self.state, self.tmp, "user"),
                    lambda: ghcli.api(self.state, self.tmp, "user", include=True))
        for i, attempt in enumerate(attempts):
            with self.subTest(i=i):
                with self.assertRaises(ghcli.GhError) as e:
                    attempt()
                self.assertFalse(_shape_ghp() in str(e.exception), "il messaggio non è redatto")
                self.assertIn("[token]", str(e.exception))

    def test_api_stderr_is_redacted(self):
        self.answer(rc=1, stdout=_http(403, body={"message": "m"}),
                    stderr="gh: m " + _shape_pat() + " (HTTP 403)\n")
        got = ghcli.api(self.state, self.tmp, "user", include=True)
        self.assertEqual(got.status, 403)
        self.assertFalse(_shape_pat() in got.stderr, "ApiResult.stderr non è redatto")
        self.assertEqual(got.stderr, "gh: m [token] (HTTP 403)\n")


class ClassifyTest(unittest.TestCase):
    def test_classify_table(self):
        sec = "You have exceeded a secondary rate limit"
        table = [
            ((0, 200, {}, "", []), None),
            ((1, 401, {}, "", []), "auth"),
            ((4, None, {}, "", []), "auth"),
            ((1, 403, {"retry-after": "30"}, "", []), "rate_limit"),
            ((1, 429, {"x-ratelimit-remaining": "0"}, "", []), "rate_limit"),
            ((1, 429, {}, "", []), "rate_limit"),
            ((0, 200, {"x-ratelimit-remaining": "0"}, "", [{"message": "x"}]), "rate_limit"),
            ((1, 422, {"x-ratelimit-remaining": "0"}, "", [{"message": "x"}]), "rejected"),
            ((1, 404, {"x-ratelimit-remaining": "0"}, "", [{"message": "x"}]), "rejected"),
            ((1, 200, {}, "", [{"type": "NOT_FOUND", "message": "m"}]), "rejected"),
            ((1, 200, {}, "", [{"type": "NOT_FOUND"}, {"type": "NOT_FOUND"}]), "rejected"),
            ((1, 200, {}, "", [{"type": "NOT_FOUND"}, {"message": "senza type"}]), "transient"),
            ((1, 200, {}, "", [{"type": "NOT_FOUND"}, {"type": "INSUFFICIENT_SCOPES"}]), "auth"),
            ((1, 403, {}, "", [{"message": sec}]), "rate_limit"),
            ((1, 403, {}, "gh: " + sec + " (HTTP 403)", []), "rate_limit"),
            ((1, 403, {"x-accepted-oauth-scopes": "project", "x-oauth-scopes": "repo"}, "", []),
             "auth"),
            ((1, 403, {"x-accepted-oauth-scopes": "repo"}, "", []), "transient"),
            ((1, 403, {"x-accepted-oauth-scopes": "", "x-oauth-scopes": "repo"}, "", []),
             "transient"),
            ((1, 200, {}, "", [{"type": "INSUFFICIENT_SCOPES", "message": "m"}]), "auth"),
            ((1, 502, {}, "", []), "transient"),
            ((1, None, {}, "unexpected end of JSON input", []), "transient"),
            ((1, None, {}, "error connecting to api.github.com", []), "transient"),
            ((1, None, {}, "qualunque altra cosa", []), "transient"),
            ((1, 403, {}, "", []), "transient"),
            ((1, 418, {}, "", []), "transient"),
            ((1, 422, {}, "", []), "rejected"),
            ((1, 404, {}, "", []), "rejected"),
            ((1, 410, {}, "", []), "rejected"),
            ((1, 400, {}, "", []), "rejected"),
            ((0, None, {}, "", []), "transient"),
            ((1, 200, {}, "", [{"type": {"x": 1}}, "testo"]), "transient"),
        ]
        for args, want in table:
            with self.subTest(args=args):
                self.assertEqual(ghcli.classify(*args), want)
        self.assertNotEqual(ghcli.classify(1, 403, {"x-accepted-oauth-scopes": "repo, project",
                                                    "x-oauth-scopes": "project"}, "", []), "auth")
        self.assertEqual(ghcli.ERROR_CLASSES, ("transient", "rate_limit", "auth", "rejected"))
        self.assertEqual(ghcli.REJECTED_STATUS, (400, 404, 410, 422))
        self.assertEqual(ghcli.REJECTED_GRAPHQL_TYPES, frozenset({"NOT_FOUND", "VALIDATION"}))
        self.assertEqual(ghcli.AUTH_GRAPHQL_TYPES, frozenset({"INSUFFICIENT_SCOPES"}))
        self.assertEqual(ghcli.RATE_LIMIT_MIN_S, 60)

    def test_classify_validation_rejected(self):
        """C4b S15, decisione 3: un input non valido dà `VALIDATION` a HTTP 200, ed è un rifiuto."""
        validation = {"type": "VALIDATION", "message": "Did not receive a single select option Id"}
        table = [
            ((1, 200, {}, "", [validation]), "rejected"),
            ((1, 200, {}, "", [validation, {"type": "NOT_FOUND"}]), "rejected"),
            ((1, 200, {}, "", [validation, {"message": "senza type"}]), "transient"),
            ((1, 200, {}, "", [validation, {"type": "INSUFFICIENT_SCOPES"}]), "auth"),
            ((0, 200, {"x-ratelimit-remaining": "0"}, "", [validation]), "rate_limit"),
        ]
        for args, want in table:
            with self.subTest(args=args):
                self.assertEqual(ghcli.classify(*args), want)


class CallTest(EnvGhCase):
    def test_retry_after_min_60(self):
        self.answer(rc=1, stdout=_http(403, {"Retry-After": "5"}, {"message": "m"}))
        self.assertEqual(ghcli.call(self.state, ["api", "user"]).retry_after_s, 60)
        self.answer(rc=1, stdout=_http(403, {"Retry-After": "120"}, {"message": "m"}))
        self.assertEqual(ghcli.call(self.state, ["api", "user"]).retry_after_s, 120)
        reset = str(int(time.time()) + 300)
        self.answer(rc=1, stdout=_http(403, {"X-RateLimit-Remaining": "0",
                                             "X-RateLimit-Reset": reset}, {"message": "m"}))
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual(got.error_class, "rate_limit")
        self.assertTrue(295 <= got.retry_after_s <= 300, got.retry_after_s)
        self.answer(rc=1, stdout=_http(429, {"X-RateLimit-Remaining": "5",
                                             "X-RateLimit-Reset": reset}, {"message": "m"}))
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual((got.error_class, got.retry_after_s), ("rate_limit", 60))

    def test_call_accepts_a_tuple(self):
        got = ghcli.call(self.state, ("api", "user"))
        self.assertEqual((got.status, got.error_class), (200, None))
        self.assertEqual(self.calls()[0]["argv"], ["api", "--include", "user"])

    def test_call_single_attempt(self):
        os.environ[ghcli.RETRY_DELAYS_ENV] = "0,0"
        self.answer(rc=1, stdout=_http(500, reason="Internal Server Error"),
                    stderr="unexpected end of JSON input\n")
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual((got.status, got.data, got.error_class), (500, None, "transient"))

    def test_call_timeout_is_transient(self):
        self.answer(sleep=5)
        got = ghcli.call(self.state, ["api", "user"], timeout=0.5)
        self.assertEqual((got.status, got.error_class), (None, "transient"))
        with self.assertRaises(ghcli.GhError) as e:
            ghcli.run(self.state, self.tmp, ["api", "user"], timeout=0.5)
        self.assertIn("0.5 s", str(e.exception))
        self.assertNotIn(f"{ghcli.GH_TIMEOUT_S} s", str(e.exception))

    def test_call_without_gh_is_transient(self):
        os.environ["TOLLGATE_GH"] = str(self.tmp / "nessun-gh")
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual((got.status, got.error_class), (None, "transient"))
        (self.tmp / "nessun-gh").write_text("#!/bin/sh\n")     # c'è ma non è eseguibile
        got = ghcli.call(self.state, ["api", "user"])
        self.assertEqual((got.status, got.error_class), (None, "transient"))

    def test_graphql_uses_input_file(self):
        query = "query Q($t: String!) { x }"
        ghcli.graphql(self.state, query, {"t": "titolo; rm -rf /"}, token=None,
                      tmpdir=self.tmpdir, timeout=5)
        call = self.calls()[0]
        argv = call["argv"]
        self.assertEqual(len(argv), 7)
        self.assertEqual(argv[:5] + argv[6:], ["api", "--method", "POST", "--include", "--input",
                                               "graphql"])
        self.assertEqual(Path(argv[5]).parent, self.tmpdir)
        self.assertFalse(any("titolo" in a for a in argv))
        self.assertEqual(json.loads(call["input"]),
                         {"query": query, "variables": {"t": "titolo; rm -rf /"}})
        self.assertEqual(call["input_mode"], 0o600)
        self.assertFalse(Path(argv[5]).exists())
        self.assertEqual(stat.S_IMODE(self.tmpdir.stat().st_mode), 0o700)

    def test_input_file_removed_on_failure(self):
        self.answer(sleep=5)
        ghcli.graphql(self.state, "query { x }", {}, tmpdir=self.tmpdir, timeout=0.5)
        self.assertEqual(list(self.tmpdir.iterdir()), [])

    def test_graphql_errors_parsed(self):
        self.answer(rc=1, stdout=_http(200, body={"data": None,
                                                  "errors": [{"type": "X", "message": "m"}]}),
                    stderr="gh: m\n")
        got = ghcli.graphql(self.state, "query { x }", {}, tmpdir=self.tmpdir, timeout=5)
        self.assertEqual(got.errors, [{"type": "X", "message": "m"}])
        self.assertEqual((got.status, got.error_class), (200, "transient"))

    def test_rest_errors_key_is_not_a_failure(self):
        # C5, D3: `errors` è la chiave degli errori di GraphQL; in un corpo REST riuscito è un dato qualunque.
        body = {"id": 1, "errors": [{"type": "X", "message": "m"}]}
        self.answer(stdout=_http(200, body=body))
        got = ghcli.rest(self.state, "GET", "repos/o/r", tmpdir=self.tmpdir, timeout=5)
        self.assertEqual((got.status, got.data, got.errors, got.error_class), (200, body, [], None))
        self.answer(stdout=_http(201, body=body))
        got = ghcli.rest(self.state, "PATCH", "repos/o/r/issues/7", body={"state": "closed"},
                         tmpdir=self.tmpdir, timeout=5)
        self.assertEqual((got.status, got.errors, got.error_class), (201, [], None))
        got = ghcli.call(self.state, ["api", "repos/o/r"])
        self.assertEqual((got.errors, got.error_class), ([], None))
        # GraphQL con `errors` a HTTP 200 resta un errore.
        self.answer(stdout=_http(200, body={"data": {"x": 1}, "errors": [{"type": "X", "message": "m"}]}))
        got = ghcli.graphql(self.state, "query { x }", {}, tmpdir=self.tmpdir, timeout=5)
        self.assertEqual((got.status, got.errors, got.error_class),
                         (200, [{"type": "X", "message": "m"}], "transient"))

    def test_rest_body_in_input(self):
        ghcli.rest(self.state, "POST", "repos/o/r/issues", body={"title": "t"},
                   tmpdir=self.tmpdir, timeout=5)
        call = self.calls()[0]
        argv = call["argv"]
        self.assertEqual(argv[:5] + argv[6:], ["api", "--method", "POST", "--include", "--input",
                                               "repos/o/r/issues"])
        self.assertEqual(json.loads(call["input"]), {"title": "t"})
        self.assertFalse(Path(argv[5]).exists())

    def test_rest_get_has_no_method(self):
        ghcli.rest(self.state, "GET", "repos/o/r", tmpdir=self.tmpdir, timeout=5)
        self.assertEqual(self.calls()[0]["argv"], ["api", "--include", "repos/o/r"])
        with self.assertRaises(ValueError):    # con `--input` gh passerebbe a POST
            ghcli.rest(self.state, "GET", "repos/o/r", body={}, tmpdir=self.tmpdir, timeout=5)


class ReexportTest(unittest.TestCase):
    def test_flow_gh_reexports(self):
        self.assertIs(gh.GhError, ghcli.GhError)
        for name in ("GH_ENV", "GH_TIMEOUT_S", "REQUIRED_CONTEXTS", "SENTINEL_TITLE", "gh_cmd",
                     "run_json", "run_json_lines", "decode_json_values"):
            with self.subTest(name=name):
                self.assertIs(getattr(gh, name), getattr(ghcli, name))
        self.assertIs(gh._run, ghcli.run)

    def test_decode_json_values_unchanged(self):
        self.assertEqual(ghcli.decode_json_values('{"a":1}\n{"b":2}'), [{"a": 1}, {"b": 2}])
        with self.assertRaises(ghcli.GhError):
            ghcli.decode_json_values("[1]")


if __name__ == "__main__":
    unittest.main()
