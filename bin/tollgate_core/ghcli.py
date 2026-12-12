"""`gh` senza stato (spec 3.1), per il flusso e per il gate. Nei test `TOLLGATE_GH` indica il
finto `tests/fakegh.py`.

Nessun testo non fidato entra mai in un argomento: si passano solo numeri, SHA e prefissi
costruiti da numeri.

Le letture di `gh api` ritentano sugli errori transitori del server (`RETRY_DELAYS_S`): nella
prova P4 `commits/<sha>/pulls` ha risposto a volte 500 a corpo vuoto. Le scritture no.

Per le bacheche (C4a, decisioni 7-9): un token dato come `Secret` va solo nell'ambiente del figlio
(`GH_TOKEN`, tolto ciò che `TOKEN_ENV_DROP` elenca) e `call` fissa `--hostname github.com` (anche senza
token con `pin_host`, per le chiamate dell'agente fatte dalle bacheche); ogni
messaggio d'errore passa da `redact`. `call` fa una sola prova e dà una `Reply` con la classe
dell'errore (`classify`); `graphql` e `rest` passano il corpo solo in un file `--input`."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from . import paths

GH_ENV = "TOLLGATE_GH"
# Nei test, le attese dei ritentativi separate da virgole (es. "0,0"): i sottoprocessi non dormono.
RETRY_DELAYS_ENV = "TOLLGATE_GH_RETRY_DELAYS"
GH_TIMEOUT_S = 60
# Attese tra un tentativo e il successivo di una lettura (3 tentativi in tutto).
RETRY_DELAYS_S = (2, 4)
REQUIRED_CONTEXTS = ("tollgate/guard", "tollgate/verdict")
SENTINEL_TITLE = "tollgate: merge non verificato"
# Il bot di GitHub Actions: `user.login` dell'API REST (con `user.type == "Bot"`) e
# `author.login` di `gh pr view --json comments` (GraphQL, senza `[bot]`), osservati in V1.
BOT_LOGINS = ("github-actions[bot]", "github-actions")
# Per gli stati di commit (REST) il solo login legittimo è questo (V6): `github-actions` senza
# `[bot]` è un nome utente qualunque.
STATUS_BOT = "github-actions[bot]"

_STATUS_LINE = re.compile(r"HTTP/\S+\s+(\d{3})\b")
_HEADERS_END = re.compile(r"\r?\n\r?\n")
# Un 5xx nello stderr di gh; con `--paginate` gh 2.46 riporta un 500 a corpo vuoto così.
_TRANSIENT = re.compile(r"HTTP 5\d\d\b|unexpected end of JSON input")
# Argomenti che fanno di `gh api` una scrittura: `--method`, o i campi e `--input`, con cui gh
# passa a POST anche senza `--method` (anche nelle forme `-fk=v`, `--field=k=v`, `--input=f`).
_WRITE_FLAGS = ("--method", "-X", "-f", "-F", "--field", "--raw-field", "--input")

# Con un token dato, l'ambiente ereditato perde queste variabili (decisione 7): nessun altro token,
# nessun altro host, nessun registro del traffico HTTP (`GH_DEBUG` ne scriverebbe le intestazioni).
TOKEN_ENV_DROP = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
                  "GH_HOST", "GH_DEBUG", "DEBUG")
TOKEN_HOST = "github.com"
REDACTED = "[token]"
# Le forme dei token di GitHub (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`): almeno 16
# caratteri dopo il prefisso, così le parole corte restano leggibili. Nessun confine a sinistra: una
# forma attaccata a ciò che la precede (`%20` di un URL, una lettera) si redige lo stesso. Con la
# stessa regola la forma di una chiave del bot di Telegram (C4b, decisione 29: `<cifre>:<resto>`,
# almeno 5 cifre e 30 caratteri dopo i due punti), che starebbe nell'URL `.../bot<chiave>/...`.
_TOKEN_SHAPE = re.compile(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{16,}|\d{5,}:[A-Za-z0-9_-]{30,}")

# Classi d'errore di `call` (decisione 8). `rejected` solo da una lista chiusa; il resto è
# `transient`. `NOT_FOUND` è il `type` che la sonda ha visto a HTTP 200 per un id inesistente o del
# tipo sbagliato (S7, S9); `VALIDATION` quello di un input non valido (C4b S15, decisione 3 di C4b:
# un `VALIDATION` passeggero abbandona la voce, e `board retry` la rimette).
# `AUTH_GRAPHQL_TYPES` è provvisorio, dalle pagine: S4 non era osservabile (rapporto della sonda).
ERROR_CLASSES = ("transient", "rate_limit", "auth", "rejected")
REJECTED_STATUS = (400, 404, 410, 422)
REJECTED_GRAPHQL_TYPES = frozenset({"NOT_FOUND", "VALIDATION"})
AUTH_GRAPHQL_TYPES = frozenset({"INSUFFICIENT_SCOPES"})
RATE_LIMIT_MIN_S = 60
_SECONDARY_LIMIT = "secondary rate limit"
_HEADER_LINE = re.compile(r"\r?\n")

_sleep = time.sleep      # sostituito nei test, che così non dormono


class GhError(Exception):
    pass


class Secret:
    """Un token: `repr` e `str` non lo mostrano; `reveal()` solo per l'ambiente del figlio."""
    __slots__ = ("_value",)

    def __init__(self, value: str):
        if not value:       # vuoto, `gh` userebbe le credenziali dell'agente
            raise ValueError("Secret: il token è vuoto")
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "Secret(***)"

    __str__ = __repr__


def redact(text: str, secrets: tuple[Secret, ...] = ()) -> str:
    """`text` con `[token]` al posto dei valori di `secrets` e di ogni forma di token di GitHub o di
    chiave del bot di Telegram."""
    for value in sorted((s.reveal() for s in secrets), key=len, reverse=True):
        if value:
            text = text.replace(value, REDACTED)
    return _TOKEN_SHAPE.sub(REDACTED, text)


@dataclass(frozen=True)
class Reply:
    """La risposta di `call`: `status` dalla riga di stato (nullo senza), `headers` con i nomi in
    minuscolo, `data` il corpo JSON, `errors` quelli GraphQL del corpo, `error_class` da
    `classify` (nulla se è andata bene), `retry_after_s` solo per `rate_limit`."""
    status: int | None
    headers: dict[str, str]
    data: object
    errors: list
    error_class: str | None
    retry_after_s: int | None


@dataclass(frozen=True)
class ApiResult:
    """`status` è il codice HTTP (solo con `include=True`), `data` il corpo JSON decodificato
    (con `paginate`, la lista dei valori), `stderr` l'errore di `gh`."""
    status: int | None
    data: object
    stderr: str


def gh_cmd(state: paths.State) -> list[str]:
    override = paths.test_env(state, GH_ENV)
    return [override] if override else ["gh"]


def run(state, repo, args, *, token: Secret | None = None,
        timeout: float = GH_TIMEOUT_S) -> subprocess.CompletedProcess:
    """Senza `token` il figlio eredita l'ambiente com'è (il gate su Actions usa il suo
    `GH_TOKEN`); con `token` perde `TOKEN_ENV_DROP` e riceve il token come `GH_TOKEN`."""
    env = {**os.environ, "GH_PROMPT_DISABLED": "1", "NO_COLOR": "1"}
    if token is not None:
        for name in TOKEN_ENV_DROP:
            env.pop(name, None)
        env["GH_TOKEN"] = token.reveal()
    try:
        return subprocess.run([*gh_cmd(state), *args], cwd=str(repo), capture_output=True,
                              text=True, timeout=timeout, env=env,
                              stdin=subprocess.DEVNULL)
    except FileNotFoundError as e:
        raise GhError("gh non è installato") from e
    except subprocess.TimeoutExpired as e:
        raise GhError(f"gh {' '.join(args[:2])}: timeout dopo {timeout} s") from e


def _transient(r, include: bool) -> bool:
    """Un errore del server che la richiesta dopo può non avere: 5xx, anche a corpo vuoto."""
    if r.returncode == 0:
        return False
    if _TRANSIENT.search(r.stderr):
        return True
    split = _split_include(r.stdout) if include else None
    return split is not None and split[0] >= 500


def _retry_delays(state) -> tuple[float, ...]:
    override = paths.test_env(state, RETRY_DELAYS_ENV)
    if not override:
        return RETRY_DELAYS_S
    try:
        delays = tuple(float(x) for x in override.split(","))
    except ValueError:
        delays = (-1.0,)
    if not all(math.isfinite(d) and d >= 0 for d in delays):
        raise GhError(f"{RETRY_DELAYS_ENV}: valore non valido ({override!r}): servono attese in "
                      "secondi, non negative, separate da virgole")
    return delays


def _run_retrying(state, repo, args, *, idempotent: bool = False) -> subprocess.CompletedProcess:
    """`run`; una lettura di `gh api` (senza `--method`, `-X`, campi né `--input`), o una scrittura
    che il chiamante dichiara `idempotent`, ritenta sugli errori transitori del server, con le
    attese di `RETRY_DELAYS_S`. Il resto (`pr create`, POST, PATCH...) non è idempotente e non si
    ritenta; nemmeno il timeout. Dopo l'ultimo tentativo `r` è l'ultima risposta, che il chiamante
    tratta come sempre."""
    read = idempotent or (args[:1] == ["api"] and not any(a.startswith(_WRITE_FLAGS)
                                                          for a in args))
    include = "--include" in args
    for delay in (*_retry_delays(state), None):
        r = run(state, repo, args)
        if delay is None or not read or not _transient(r, include):
            return r
        _sleep(delay)


def _failed(args, r) -> GhError:
    detail = redact(r.stderr.strip()) or f"uscita {r.returncode}"
    return GhError(f"gh {' '.join(args[:2])}: {detail}")


def run_json(state, repo, args):
    r = _run_retrying(state, repo, args)
    if r.returncode != 0:
        raise _failed(args, r)
    try:
        return json.loads(r.stdout)
    except ValueError as e:
        raise GhError(f"gh {' '.join(args[:2])}: risposta non JSON") from e


def decode_json_values(text: str) -> list[dict]:
    """I valori JSON dell'uscita in sequenza (G5: niente `--slurp`), uno per riga o su più righe,
    separati da spazi. Un testo non JSON o un valore che non è un oggetto è un errore."""
    decoder, values, i = json.JSONDecoder(), [], 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            return values
        try:
            value, i = decoder.raw_decode(text, i)
        except ValueError as e:
            raise GhError("risposta non JSON") from e
        if not isinstance(value, dict):
            raise GhError("risposta inattesa: un valore JSON che non è un oggetto")
        values.append(value)


def run_json_lines(state, repo, args) -> list[dict]:
    """Per `--paginate --jq`: un oggetto JSON per elemento. Uscita non zero → `GhError`."""
    r = _run_retrying(state, repo, args)
    if r.returncode != 0:
        raise _failed(args, r)
    try:
        return decode_json_values(r.stdout)
    except GhError as e:
        raise GhError(f"gh {' '.join(args[:2])}: {e}") from e


def _split_response(stdout: str) -> tuple[int, dict[str, str], str] | None:
    """`(codice, intestazioni, corpo)` dell'uscita di `gh api --include`: riga di stato,
    intestazioni, riga vuota, corpo (V2). I nomi delle intestazioni in minuscolo; una ripetuta
    si unisce con `, `. `None` se la prima riga non è una riga di stato."""
    first, _, rest = stdout.partition("\n")
    m = _STATUS_LINE.match(first)
    if m is None:
        return None
    end = _HEADERS_END.search(rest)
    # senza riga vuota dopo le intestazioni non c'è corpo (intestazioni terminate da `\r\n`)
    head, body = (rest[:end.start()], rest[end.end():]) if end else (rest, "")
    headers: dict[str, str] = {}
    for line in _HEADER_LINE.split(head):
        name, sep, value = line.partition(":")
        if sep and name.strip():
            key = name.strip().lower()
            value = value.strip()
            headers[key] = f"{headers[key]}, {value}" if key in headers else value
    return int(m.group(1)), headers, body


def _split_include(stdout: str) -> tuple[int, str] | None:
    """`(codice, corpo)` di `_split_response`."""
    split = _split_response(stdout)
    return None if split is None else (split[0], split[2])


def api(state, cwd, path: str, *, method: str = "GET", fields: dict[str, str] | None = None,
        file_fields: dict[str, object] | None = None, input_file=None, include: bool = False,
        paginate: bool = False, jq: str | None = None, retry: bool = False) -> ApiResult:
    """`gh api`. Con `include=True` il codice HTTP si legge dalla riga di stato e un 403 o 404 è un
    risultato (`status`, `data` col corpo JSON se c'è), non un errore; senza, l'uscita non zero è
    un `GhError`. `file_fields` passa il contenuto di un file come campo (`-F chiave=@file`): il
    testo non fidato non entra mai negli argomenti. `paginate` vuole `jq` (G5: gli array delle
    pagine non si concatenano) e `data` è la lista dei valori che il filtro stampa, uno per riga.
    Una GET ritenta sui 5xx transitori (`_run_retrying`); una scrittura solo con `retry=True`, che
    il chiamante dichiara quando ripeterla non cambia l'esito."""
    if paginate and jq is None:
        raise ValueError("api --paginate richiede jq")
    if paginate and include:
        raise ValueError("api --paginate non si combina con --include")
    args = ["api"]
    if method != "GET":
        args += ["--method", method]
    if include:
        args.append("--include")
    if paginate:
        args.append("--paginate")
    if jq is not None:
        args += ["--jq", jq]
    for key, value in (fields or {}).items():
        args += ["-f", f"{key}={value}"]
    for key, value in (file_fields or {}).items():
        args += ["-F", f"{key}=@{value}"]
    if input_file is not None:
        args += ["--input", str(input_file)]
    args.append(path)
    r = _run_retrying(state, cwd, args, idempotent=retry)
    status, text = None, r.stdout
    if include:
        split = _split_include(r.stdout)
        if split is None:
            raise _failed(args, r) if r.returncode != 0 else GhError(
                f"gh {' '.join(args[:2])}: risposta senza riga di stato")
        status, text = split
    elif r.returncode != 0:
        raise _failed(args, r)
    if paginate:
        try:
            return ApiResult(status, decode_json_values(text), redact(r.stderr))
        except GhError as e:
            raise GhError(f"gh {' '.join(args[:2])}: {e}") from e
    try:
        data = json.loads(text) if text.strip() else None
    except ValueError as e:
        if r.returncode == 0:
            raise GhError(f"gh {' '.join(args[:2])}: risposta non JSON") from e
        data = None
    return ApiResult(status, data, redact(r.stderr))


def _scopes(value: str) -> set[str]:
    return {s.strip() for s in value.split(",") if s.strip()}


def _error_text(errors: list) -> list[str]:
    return [str(e.get("message", "")) for e in errors if isinstance(e, dict)]


def _error_types(errors: list) -> list[str | None]:
    """Il `type` di ogni errore; `None` dove manca o non è un testo (forma sconosciuta)."""
    return [e.get("type") if isinstance(e, dict) and isinstance(e.get("type"), str) else None
            for e in errors]


def classify(returncode: int, status: int | None, headers: dict, stderr: str,
             errors: list) -> str | None:
    """La classe d'errore di una risposta (decisione 8), `None` se è andata bene. `headers` ha i
    nomi in minuscolo. Ordine: riuscita, limite, autorizzazione, rifiuto (lista chiusa), il resto
    è `transient` (5xx, nessuno stato HTTP, forme sconosciute)."""
    if returncode == 0 and status is not None and status < 400 and not errors:
        return None
    exhausted = headers.get("x-ratelimit-remaining", "").strip() == "0"
    secondary = any(_SECONDARY_LIMIT in m.lower() for m in (stderr, *_error_text(errors)))
    graphql_exhausted = errors and exhausted and status is not None and status < 400
    if (status == 429 or (status == 403 and ("retry-after" in headers or exhausted))
            or graphql_exhausted or secondary):
        return "rate_limit"
    accepted = _scopes(headers.get("x-accepted-oauth-scopes", ""))
    scope_missing = (status == 403 and accepted and "x-oauth-scopes" in headers
                     and not accepted & _scopes(headers["x-oauth-scopes"]))
    if (status == 401 or returncode == 4 or scope_missing
            or any(t in AUTH_GRAPHQL_TYPES for t in _error_types(errors))):
        return "auth"
    if status in REJECTED_STATUS or (
            errors and all(t in REJECTED_GRAPHQL_TYPES for t in _error_types(errors))):
        return "rejected"
    return "transient"


def _retry_after(headers: dict) -> int:
    """`retry-after`, altrimenti il reset meno l'ora solo se il limite è esaurito, altrimenti 60;
    mai sotto `RATE_LIMIT_MIN_S`."""
    wait = None
    try:
        wait = math.ceil(float(headers["retry-after"]))
    except (KeyError, ValueError, OverflowError):
        if headers.get("x-ratelimit-remaining", "").strip() == "0":
            try:
                wait = math.ceil(float(headers["x-ratelimit-reset"]) - time.time())
            except (KeyError, ValueError, OverflowError):
                wait = None
    return max(wait if wait is not None else RATE_LIMIT_MIN_S, RATE_LIMIT_MIN_S)


def call(state, args, *, token: Secret | None = None, pin_host: bool = False,
         timeout: float = GH_TIMEOUT_S) -> Reply:
    """Una sola prova di `gh api` (gli argomenti cominciano con `api`), sempre con `--include`,
    con la cartella di stato come `cwd`. Non solleva per un errore HTTP né per un `gh` assente o
    lento: la risposta ha la classe dell'errore. Con `token`, o senza e con `pin_host`,
    `--hostname github.com` subito dopo `api`, così la chiamata non va a un altro host (`GH_HOST`);
    senza token l'ambiente ereditato resta com'è. `errors` si prende solo da una chiamata GraphQL
    (l'ultimo argomento è `graphql`): nel corpo di una REST riuscita è un dato qualunque."""
    args = list(args)
    if args[:1] != ["api"]:
        raise ValueError("call vuole gli argomenti di gh api, con api in testa")
    pinned = token is not None or pin_host
    argv = ["api", *(["--hostname", TOKEN_HOST] if pinned else []), *args[1:]]
    if "--include" not in argv:
        argv.insert(3 if pinned else 1, "--include")
    try:
        r = run(state, state.root, argv, token=token, timeout=timeout)
    except (GhError, OSError):          # gh assente, non eseguibile o oltre il timeout
        return Reply(None, {}, None, [], "transient", None)
    split = _split_response(r.stdout)
    status, headers, text = split if split is not None else (None, {}, "")
    unreadable = False
    try:
        data = json.loads(text) if text.strip() else None
    except ValueError:
        data, unreadable = None, True
    errors = data.get("errors") if isinstance(data, dict) and argv[-1] == "graphql" else None
    errors = errors if isinstance(errors, list) else []
    error_class = classify(r.returncode, status, headers, r.stderr, errors)
    if error_class is None and unreadable:
        error_class = "transient"           # un corpo che non è JSON è una forma sconosciuta
    retry = _retry_after(headers) if error_class == "rate_limit" else None
    return Reply(status, headers, data, errors, error_class, retry)


def _call_with_input(state, args: list[str], body: object, *, token: Secret | None,
                     pin_host: bool, tmpdir: Path, timeout: float) -> Reply:
    """`call` con `body` in un file `--input` (0600, in `tmpdir` 0700), messo prima dell'ultimo
    argomento e cancellato dopo la chiamata, comunque vada."""
    tmpdir = Path(tmpdir)
    tmpdir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(tmpdir, 0o700)
    fd, name = tempfile.mkstemp(prefix="gh-input-", suffix=".json", dir=tmpdir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(body, f)
        return call(state, [*args[:-1], "--input", name, args[-1]], token=token,
                    pin_host=pin_host, timeout=timeout)
    finally:
        Path(name).unlink(missing_ok=True)


def graphql(state, query: str, variables: dict, *, token: Secret | None = None,
            pin_host: bool = False, tmpdir: Path, timeout: float) -> Reply:
    """Una chiamata GraphQL: documento e variabili solo nel file `--input` (decisione 9)."""
    return _call_with_input(state, ["api", "--method", "POST", "--include", "graphql"],
                            {"query": query, "variables": variables}, token=token,
                            pin_host=pin_host, tmpdir=tmpdir, timeout=timeout)


def rest(state, method: str, path: str, *, body: dict | None = None,
         token: Secret | None = None, pin_host: bool = False, tmpdir: Path,
         timeout: float) -> Reply:
    """Una chiamata REST: il corpo, se c'è, solo nel file `--input`; con `GET` niente
    `--method` e niente corpo (con `--input` gh passerebbe a POST)."""
    if method == "GET" and body is not None:
        raise ValueError("rest GET non ha corpo")
    args = ["api", *(["--method", method] if method != "GET" else []), "--include", path]
    if body is None:
        return call(state, args, token=token, pin_host=pin_host, timeout=timeout)
    return _call_with_input(state, args, body, token=token, pin_host=pin_host, tmpdir=tmpdir,
                            timeout=timeout)
