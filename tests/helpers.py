import contextlib
import http.client  # noqa: F401
import json
import os
import shutil
import socket
import ssl  # noqa: F401
import subprocess
import tempfile
import urllib.request  # noqa: F401
from pathlib import Path
from unittest import mock

from tollgate_core.paths import SENTINEL, State

# `ssl`, `http.client` e `urllib.request` si importano qui, prima di ogni patch di `socket`: sotto
# `no_network()` il primo import di `urllib.request` definirebbe classi derivate da un
# `socket.socket` sostituito (con un finto che fosse una semplice funzione darebbe `TypeError`
# se `ssl` non fosse già caricato). Così derivano sempre dalla classe vera.

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin"

# Tutte le variabili da cui il controllo dei modelli legge una chiave (B3-bis, decisione 4).
MODEL_KEY_VARS = (
    "TOLLGATE_MODELS_ANTHROPIC_KEY", "ANTHROPIC_API_KEY",
    "TOLLGATE_MODELS_GEMINI_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY",
    "TOLLGATE_MODELS_OPENAI_KEY", "OPENAI_API_KEY",
    "TOLLGATE_MODELS_OPENROUTER_KEY", "OPENROUTER_API_KEY",
)


class _NoSocket(socket.socket):
    def __init__(self, *args, **kwargs):
        raise AssertionError("rete in un test")


def _no_connection(*args, **kwargs):
    raise AssertionError("rete in un test")


@contextlib.contextmanager
def no_network():
    """Per i test che toccano il controllo dei modelli: toglie da `os.environ` le variabili delle
    chiavi e fa fallire ogni socket nuovo, `socket.create_connection` e `socket.getaddrinfo`
    (nessuna query DNS). Vale solo nel processo del test (i processi figli non sono coperti)."""
    with mock.patch.dict(os.environ), \
            mock.patch.object(socket, "socket", _NoSocket), \
            mock.patch.object(socket, "create_connection", _no_connection), \
            mock.patch.object(socket, "getaddrinfo", _no_connection):
        for name in MODEL_KEY_VARS:
            os.environ.pop(name, None)
        yield


def board_token(test, *, mode: int = 0o600) -> Path:
    """Il token delle bacheche dei test (`PROVA-123`), solo in `TOLLGATE_BOARD_TOKEN_FILE`, in una cartella
    temporanea 0700: mai il file vero. `mode` diverso da 0600 dà un file non sicuro. Chiude tutto con
    `addCleanup`."""
    from tollgate_core import boardtoken
    conf = Path(tempfile.mkdtemp(prefix="tollgate-token-"))
    test.addCleanup(shutil.rmtree, conf, ignore_errors=True)
    token = conf / boardtoken.TOKEN_NAME
    token.write_text("PROVA-123\n")
    os.chmod(token, mode)
    patch = mock.patch.dict(os.environ, {boardtoken.TOKEN_ENV: str(token)})
    patch.start()
    test.addCleanup(patch.stop)
    return token


def bot_key() -> str:
    """La chiave del bot dei test, costruita a pezzi: mai una forma di chiave come letterale."""
    return "123456" + ":" + "A" * 34


TG_CHAT_ID = "424242"


def telegram_files(test) -> tuple[Path, Path]:
    """La chiave del bot (`bot_key()`) e la chat (`424242`) dei test, solo nelle variabili di test
    (`TOLLGATE_TG_BOT_FILE`, `TOLLGATE_TG_CHAT_FILE`), in una cartella temporanea 0700: mai i file
    veri. Dà i due percorsi; chiude tutto con `addCleanup`."""
    from tollgate_core import boardtoken
    conf = Path(tempfile.mkdtemp(prefix="tollgate-tg-"))
    test.addCleanup(shutil.rmtree, conf, ignore_errors=True)
    os.chmod(conf, 0o700)
    key, chat = conf / boardtoken.TG_BOT.name, conf / boardtoken.TG_CHAT.name
    for path, value in ((key, bot_key()), (chat, TG_CHAT_ID)):
        path.write_text(value + "\n")
        os.chmod(path, 0o600)
    patch = mock.patch.dict(os.environ, {boardtoken.TG_BOT.env: str(key),
                                         boardtoken.TG_CHAT.env: str(chat)})
    patch.start()
    test.addCleanup(patch.stop)
    return key, chat


def telegram_fake(test, **data) -> Path:
    """Il finto Telegram a file (`TOLLGATE_TG_FAKE`) con la chiave dei test e `data` (`fail`,
    `updates`); dà il file, il cui campo `calls` registra ogni chiamata."""
    tmp = Path(tempfile.mkdtemp(prefix="tollgate-tgfake-"))
    test.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    fake = tmp / "telegram.json"
    fake.write_text(json.dumps({"bot": bot_key(), **data}))
    patch = mock.patch.dict(os.environ, {"TOLLGATE_TG_FAKE": str(fake)})
    patch.start()
    test.addCleanup(patch.stop)
    return fake


def telegram_calls(fake: Path) -> list[dict]:
    return json.loads(fake.read_text()).get("calls", [])


class TempState:
    """Cartella di stato temporanea con la sentinella dei test (spec 3.1)."""

    def __init__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="tollgate-test-"))
        (self.dir / SENTINEL).write_text("")
        self.state = State(self.dir, True)

    def env(self):
        e = dict(os.environ)
        e["TOLLGATE_STATE"] = str(self.dir)
        return e

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def git(repo, *args):
    r = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=True)
    return r.stdout.strip()


def make_repo(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    return path


def make_origin_repo(root, files: dict, toml: str):
    """Origin nudo e checkout principale con tollgate.toml sul predefinito (repo attivo, 7.1)."""
    root = Path(root)
    origin = root / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True,
                   capture_output=True)
    main = make_repo(root / "main")
    (main / "tollgate.toml").write_text(toml)
    for rel, text in files.items():
        p = main / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(main, "add", "-A")
    git(main, "commit", "-qm", "base")
    git(main, "remote", "add", "origin", str(origin))
    git(main, "push", "-q", "-u", "origin", "main")
    git(main, "remote", "set-head", "origin", "main")
    git(main, "config", "tollgate.defaultBranch", "main")
    return main, origin, git(main, "rev-parse", "HEAD")
