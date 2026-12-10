"""Il client Telegram (C4b, decisione 28): solo `POST https://api.telegram.org/bot<chiave>/<metodo>`
con il corpo JSON, in HTTPS stretto come `tollgate_flow.modelsfetch` (nessun proxy, nessun
redirect).

La chiave sta nell'URL: nessun URL esce da qui. Ogni errore è un `TelegramError(error_class,
status)` con un testo fisso, sollevata fuori da ogni `except`, così nessuna eccezione originale
(che può contenere l'URL) resta in `__context__` o `__cause__`. Classi: 429, 5xx e rete
`transient`; ogni altro 4xx (409 compreso), un redirect e un rifiuto deciso senza chiamata
`rejected`. Un errore di un test (`AssertionError` di `tests.helpers.no_network`) sale com'è.

Chi risponde: un `opener` dato dal chiamante; altrimenti, in modo di test, solo il finto a file di
`TOLLGATE_TG_FAKE` (senza, rifiuto prima di ogni socket: un processo figlio non è coperto da
`no_network`); fuori dai test l'HTTPS vero. Gli hook importano `ghdrain`, che importa questo modulo:
`urllib.request` (e con lui `ssl` e `http.client`) si importa solo dentro le funzioni."""
from __future__ import annotations

import fcntl
import io
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from tollgate_analysis import boardview, outbound

from . import boardtoken, ghops, paths
from .ghcli import Secret

API_HOST = "api.telegram.org"
FAKE_ENV = "TOLLGATE_TG_FAKE"
# La risposta più grande che si legge; oltre, `transient`.
MAX_BYTES = 1024 * 1024
TIMEOUT_S = 10.0
# Il testo di un messaggio: da 1 a 4096 caratteri (pagina dei bot di Telegram).
TEXT_MAX = 4096
_CHUNK = 64 * 1024
# Il nome di un metodo: solo lettere, così non cambia il percorso né aggiunge una query.
_METHOD = re.compile(r"[A-Za-z]{1,64}")


class TelegramError(Exception):
    """Una chiamata non riuscita: `error_class` (`transient` o `rejected`), `status` HTTP (nullo
    senza risposta o per un rifiuto deciso prima di chiamare), `reason` uno dei testi fissi."""

    def __init__(self, error_class: str, status: int | None,
                 reason: str = "chiamata non riuscita"):
        http = f", HTTP {status}" if status is not None else ""
        super().__init__(f"Telegram: {reason} ({error_class}{http})")
        self.error_class = error_class
        self.status = status
        self.reason = reason


def _class(status: int) -> str:
    return "transient" if status == 429 or status >= 500 else "rejected"


def build_opener():
    """Solo `https`, nessun proxy dell'ambiente (`ProxyHandler({})`), nessun redirect (un 3xx è un
    rifiuto). `UnknownHandler` dà un `URLError` pulito per ogni altro schema."""
    import urllib.request

    class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            self._refuse(req, fp, code, msg, headers)

        def _refuse(self, req, fp, code, msg, headers):
            if fp is not None:
                fp.close()
            raise TelegramError("rejected", code, "redirect rifiutato")

        http_error_301 = http_error_302 = http_error_303 = _refuse
        http_error_307 = http_error_308 = _refuse

    opener = urllib.request.OpenerDirector()
    for handler in (urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(),
                    urllib.request.UnknownHandler(), urllib.request.HTTPDefaultErrorHandler(),
                    urllib.request.HTTPErrorProcessor(), _RefuseRedirect()):
        opener.add_handler(handler)
    return opener


# --- Il finto a file del modo di test ----------------------------------------------------------

class _FakeReply:
    def __init__(self, status: int, data):
        self.status = status
        self._buf = io.BytesIO(json.dumps(data).encode("utf-8"))

    def read(self, n=-1):
        return self._buf.read(n)

    def close(self):
        pass


class _Fake:
    """Il finto Telegram di `TOLLGATE_TG_FAKE`: un file JSON `{"bot", "updates", "fail"}` scritto
    dal test. Ogni chiamata si registra nello stesso file, in `calls`, come `{"method", "body",
    "bot_ok", "at"}` (`bot_ok`: la chiave dell'URL è `bot`, mai la chiave; `at`: secondi
    dall'epoca), sotto `flock`. `fail` è una lista consumata una voce per chiamata: un intero è la
    risposta HTTP con quello stato, `"timeout"` un tempo scaduto, `"network"` la rete assente,
    `null` niente. Poi: chiave diversa da `bot` → 401; `getUpdates` → `updates`; `sendMessage` →
    il messaggio; un altro metodo → 404."""

    def __init__(self, path: Path):
        self.path = path

    def open(self, request, timeout=None):
        from urllib.error import URLError
        from urllib.parse import urlsplit
        key, _, method = urlsplit(request.full_url).path[len("/bot"):].rpartition("/")
        body = json.loads(request.data.decode("utf-8"))
        with open(self.path, "r+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            data = json.load(f)
            bot_ok = key == data.get("bot")
            calls = data.setdefault("calls", [])
            calls.append({"method": method, "body": body, "bot_ok": bot_ok, "at": time.time()})
            fail = data.get("fail") or []
            outcome = fail.pop(0) if fail else None
            if "fail" in data:
                data["fail"] = fail
            f.seek(0)
            f.truncate()
            json.dump(data, f)
        if outcome == "timeout":
            raise TimeoutError("finto Telegram: tempo scaduto")
        if outcome == "network":
            raise URLError("finto Telegram: rete assente")
        if isinstance(outcome, int) and not isinstance(outcome, bool):
            return _FakeReply(outcome, {"ok": False, "error_code": outcome,
                                        "description": "finto"})
        if not bot_ok:
            return _FakeReply(401, {"ok": False, "error_code": 401, "description": "Unauthorized"})
        if method == "getUpdates":
            return _FakeReply(200, {"ok": True, "result": data.get("updates", [])})
        if method == "sendMessage":
            return _FakeReply(200, {"ok": True, "result": {
                "message_id": len(calls), "date": int(time.time()), "text": body.get("text"),
                "chat": {"id": body.get("chat_id"), "type": "private"}}})
        return _FakeReply(404, {"ok": False, "error_code": 404, "description": "Not Found"})


def _default_opener(state):
    if state.test_mode:
        fake = paths.test_env(state, FAKE_ENV)
        if not fake:
            return None
        return _Fake(Path(fake))
    return build_opener()


# --- Le chiamate -------------------------------------------------------------------------------

def _post(opener, request, timeout: float):
    """`(corpo, None)` o `(None, (classe, stato, testo))`: l'eccezione la solleva il chiamante,
    fuori da ogni `except`."""
    from http.client import HTTPException
    from urllib.error import HTTPError, URLError
    failure = None
    status = None
    body = bytearray()
    resp = None
    try:
        resp = opener.open(request, timeout=timeout)
        status = getattr(resp, "status", 200)
        if 300 <= status < 400:
            failure = ("rejected", status, "redirect rifiutato")
        elif not 200 <= status < 300:
            failure = (_class(status), status, "risposta di errore")
        else:
            while True:
                chunk = resp.read(min(_CHUNK, MAX_BYTES + 1 - len(body)))
                if not chunk:
                    break
                body += chunk
                if len(body) > MAX_BYTES:
                    failure = ("transient", status, "risposta troppo grande")
                    break
    except TelegramError as e:              # il redirect rifiutato dentro l'opener
        failure = (e.error_class, e.status, e.reason)
    except HTTPError as e:
        failure = (("rejected" if 300 <= e.code < 400 else _class(e.code)), e.code,
                   "redirect rifiutato" if 300 <= e.code < 400 else "risposta di errore")
        e.close()
    except URLError as e:
        failure = ("transient", None,
                   "tempo scaduto" if isinstance(e.reason, TimeoutError) else "nessuna risposta")
    except TimeoutError:
        failure = ("transient", None, "tempo scaduto")
    except (OSError, HTTPException, ValueError):
        failure = ("transient", None, "nessuna risposta")
    finally:
        close = getattr(resp, "close", None)
        if close is not None:
            close()
    return (None, failure) if failure is not None else (bytes(body), None)


def call(state, bot: Secret, method: str, body: dict, *, opener=None,
         timeout: float = TIMEOUT_S):
    """Il `result` della risposta di Telegram al metodo `method` con il corpo `body`; ogni errore
    è un `TelegramError`. Un metodo o una chiave che cambierebbero l'URL si rifiutano prima di
    chiamare; senza `opener`, in modo di test e senza il finto, prima ancora di importare la
    rete."""
    if not isinstance(method, str) or not _METHOD.fullmatch(method):
        raise TelegramError("rejected", None, "metodo non valido")
    key = bot.reveal()
    if boardtoken.check_bot_key(key)[0] is not None:
        raise TelegramError("rejected", None, "chiave del bot non valida")
    if opener is None:
        opener = _default_opener(state)
        if opener is None:
            raise TelegramError("rejected", None, "in modo di test risponde solo il finto Telegram")
    import urllib.request
    request = urllib.request.Request(
        f"https://{API_HOST}/bot{key}/{method}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST")
    raw, failure = _post(opener, request, timeout)
    if failure is not None:
        raise TelegramError(*failure)
    reply = failure = None
    try:
        reply = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        failure = ("transient", 200, "risposta non JSON")
    if failure is None and (not isinstance(reply, dict) or reply.get("ok") is not True
                            or "result" not in reply):
        failure = ("rejected", 200, "risposta di errore")
    if failure is not None:
        raise TelegramError(*failure)
    return reply["result"]


def _chat_id(chat) -> int | None:
    value = chat.reveal() if isinstance(chat, Secret) else chat
    if isinstance(value, str) and boardtoken.check_chat(value)[0] is None:
        value = int(value)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def send(state, bot: Secret, chat, text: str, **kw) -> dict:
    """`sendMessage` alla chat privata `chat` (un `Secret` letto dal file della chat, o l'`id`):
    il messaggio mandato. Il testo va solo nel corpo, mai nell'URL."""
    chat_id = _chat_id(chat)
    if chat_id is None:
        raise TelegramError("rejected", None, "chat non valida")
    if not isinstance(text, str) or not 1 <= len(text) <= TEXT_MAX:
        raise TelegramError("rejected", None, "testo vuoto o troppo lungo")
    result = call(state, bot, "sendMessage", {"chat_id": chat_id, "text": text}, **kw)
    if not isinstance(result, dict):
        raise TelegramError("rejected", 200, "risposta di errore")
    return result


def private_messages(updates) -> dict[int, dict]:
    """Dagli aggiornamenti di `getUpdates`: l'`id` di ogni chat privata (positivo), nell'ordine in
    cui compare, con il suo ultimo messaggio. Gruppi, canali, messaggi modificati e voci di forma
    inattesa non contano."""
    found: dict[int, dict] = {}
    for update in updates if isinstance(updates, list) else ():
        message = update.get("message") if isinstance(update, dict) else None
        chat = message.get("chat") if isinstance(message, dict) else None
        if not isinstance(chat, dict) or chat.get("type") != "private":
            continue
        ident = chat.get("id")
        if isinstance(ident, int) and not isinstance(ident, bool) and ident > 0:
            found[ident] = message
    return found


def private_chats(state, bot: Secret, **kw) -> list[int]:
    """Gli `id` delle chat private che hanno scritto al bot (`getUpdates`)."""
    return list(private_messages(call(state, bot, "getUpdates", {}, **kw)))


# --- L'avviso della coda (decisioni 23 e 29) ----------------------------------------------------

@dataclass(frozen=True)
class Bot:
    """Il client Telegram di un invio (`ghops.Clients.telegram`): la chiave e la chat lette dai file
    protetti, e l'`opener` (nullo: quello di `call`)."""
    key: Secret
    chat: Secret
    opener: object | None = None


def _run_notify(cl, target, payload: dict) -> dict:
    """Manda l'avviso: il testo di `boardview.notify_text` passa da `outbound.check_text` (un codice
    → `rejected`, senza chiamare). Dà `{"sent": true, "message_id"}`; ogni errore è un
    `TelegramError`."""
    text = boardview.notify_text(target.owner, target.name, payload["issue"], payload["reason"])
    if outbound.check_text(text, cl.forbidden):
        raise TelegramError("rejected", None, "testo rifiutato dal filtro")
    bot = cl.telegram
    message = send(cl.state, bot.key, bot.chat, text, opener=bot.opener, timeout=cl.timeout)
    ident = message.get("message_id")
    if not isinstance(ident, int) or isinstance(ident, bool):
        raise TelegramError("rejected", 200, "risposta di errore")
    return {"sent": True, "message_id": ident}


# Le operazioni del canale `telegram`: le chiama solo il notificatore (`ghdrain.notify_loop`).
OPS = {"notify": ghops.Op(_run_notify, "telegram", "safe", uses=("telegram",))}
