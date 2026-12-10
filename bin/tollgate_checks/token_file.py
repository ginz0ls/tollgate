"""PreToolUse Read, Grep e Bash: il modello non legge il file del token delle bacheche
chiamandolo per nome (C4a, decisione 10 (b)), né i file della chiave del bot e della chat di
Telegram (C4b, decisione 27).

Ferma solo le letture che nominano i file o la loro cartella: un `Read` o un `Grep` il cui
percorso, unito alla cartella corrente, in una delle sue forme (`path_forms`) è la cartella del
token o sta dentro, o finisce con il nome di un file di Telegram (anche fuori dalla cartella: il
percorso di test e una copia altrove, D11); un comando Bash in cui una parola del testo grezzo, dopo
l'espansione di `~` e `$HOME` e la compressione di `/./` e `//`, nomina i componenti della
cartella o il nome di un file.
Tutto il resto passa (cartelle madri, glob, `..` attraverso un'altra cartella, collegamenti fatti
a parte, comandi offuscati, programmi scritti dal modello): la difesa vera è una sola, i permessi
0600. Il token ha gli scope `project` e `repo` (decisione 2 di C4b): chi prende il file prende
l'accesso pieno a tutti i repo."""
from __future__ import annotations

import os
import re
from pathlib import Path

from tollgate_core import boardtoken
from tollgate_core.paths import program_command
from tollgate_hooks.model import deny

from ._common import _inside, path_forms

CHECK = {"api": 1, "events": ["pre_read", "pre_bash"], "component": None, "order": 5}
# I nomi dei due file di Telegram, con i resti delle scritture interrotte (`<nome>.<suffisso>`).
TELEGRAM_MENTION = r"(?:^|/)tollgate-telegram-(?:key|chat)(?:\.[^/]*)?$"
TOKEN_MENTION = r"(?:^|/)\.config/tollgate(?:/|$)|(?:^|/)board-token$|" + TELEGRAM_MENTION
_MENTION = re.compile(TOKEN_MENTION)
_TELEGRAM = re.compile(TELEGRAM_MENTION)
# Il testo grezzo si divide su spazi, virgolette (anche il backtick) e `<>|;&()`: così contano le
# redirezioni e i comandi che `bash.parse` non sa leggere.
_SPLIT = re.compile(r"[\s'\"`<>|;&()]+")


def _token_dirs() -> list[Path]:
    """La cartella del token: lessicale, con la cartella personale risolta e con la sola cartella
    di configurazione risolta (`~/.config` può essere un collegamento); mai risolta lei stessa."""
    return boardtoken.token_dir_forms()


def _expand(word: str, home: str) -> str:
    if word == "~" or word.startswith("~/"):
        word = home + word[1:]
    word = word.replace("${HOME}", home).replace("$HOME", home)
    while "/./" in word or "//" in word:
        word = word.replace("/./", "/").replace("//", "/")
    return word


def _words(command: str) -> list[str]:
    home = str(Path.home())
    return [_expand(w, home) for w in _SPLIT.split(command) if w]


def names_token(command: str) -> bool:
    """Una parola del comando nomina la cartella del token o il nome di uno dei suoi file."""
    return any(_MENTION.search(w) for w in _words(command))


def _names_telegram(command: str) -> bool:
    return any(_TELEGRAM.search(w) for w in _words(command))


def _read_target(event) -> Path:
    key = "file_path" if event.tool_name == "Read" else "path"
    raw = event.tool_input.get(key)
    if not isinstance(raw, str) or not raw:
        return Path(event.cwd)          # un Grep senza `path` cerca nella cartella corrente
    if raw == "~" or raw.startswith("~/"):
        raw = os.path.expanduser(raw)
    return Path(os.path.join(event.cwd, raw))


def reads_token_dir(event) -> bool:
    dirs = _token_dirs()
    return any(_inside(f, d) for f in path_forms(_read_target(event)) for d in dirs)


def _reads_telegram(event) -> bool:
    """Il percorso, in una delle sue forme, finisce con il nome di un file di Telegram."""
    return any(_TELEGRAM.search(str(f)) for f in path_forms(_read_target(event)))


def _deny(ctx):
    return deny("lettura negata: nomina il file del token delle bacheche o la sua cartella, che "
                "il modello non legge. Il token lo gestisce l'utente da un "
                f"terminale; per sapere se c'è: {program_command(ctx.plugin_bin)} board token "
                "status. Se il comando non riguarda il token, riformulalo senza nominarlo.",
                rule="token_file")


def _deny_telegram(ctx):
    return deny("lettura negata: nomina il file della chiave del bot di Telegram o della chat, "
                "che il modello non legge. Li gestisce l'utente da un terminale; per sapere se "
                f"ci sono: {program_command(ctx.plugin_bin)} board telegram status. Se il comando "
                "non riguarda Telegram, riformulalo senza nominarli.", rule="token_file")


def decide(event, ctx):
    if event.kind == "pre_read":
        if _reads_telegram(event):
            return [_deny_telegram(ctx)]
        return [_deny(ctx)] if reads_token_dir(event) else []
    command = event.tool_input.get("command")
    if isinstance(command, str) and names_token(command):
        return [_deny_telegram(ctx) if _names_telegram(command) else _deny(ctx)]
    return []
