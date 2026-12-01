"""PreToolUse Read, Grep e Bash: il modello non legge il file del token delle bacheche
chiamandolo per nome (C4a, decisione 10 (b)).

Ferma solo le letture che nominano il file o la sua cartella: un `Read` o un `Grep` il cui
percorso, unito alla cartella corrente, in una delle sue forme (`path_forms`) è la cartella del
token o sta dentro; un comando Bash in cui una parola del testo grezzo, dopo l'espansione di `~` e
`$HOME` e la compressione di `/./` e `//`, nomina i componenti della cartella o il nome del file.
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
TOKEN_MENTION = r"(?:^|/)\.config/tollgate(?:/|$)|(?:^|/)board-token$"
_MENTION = re.compile(TOKEN_MENTION)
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


def names_token(command: str) -> bool:
    """Una parola del comando nomina la cartella del token o il nome del suo file."""
    home = str(Path.home())
    return any(_MENTION.search(_expand(w, home)) for w in _SPLIT.split(command) if w)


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


def _deny(ctx):
    return deny("lettura negata: nomina il file del token delle bacheche o la sua cartella, che "
                "il modello non legge. Il token lo gestisce l'utente da un "
                f"terminale; per sapere se c'è: {program_command(ctx.plugin_bin)} board token "
                "status. Se il comando non riguarda il token, riformulalo senza nominarlo.",
                rule="token_file")


def decide(event, ctx):
    if event.kind == "pre_read":
        return [_deny(ctx)] if reads_token_dir(event) else []
    command = event.tool_input.get("command")
    if isinstance(command, str) and names_token(command):
        return [_deny(ctx)]
    return []
