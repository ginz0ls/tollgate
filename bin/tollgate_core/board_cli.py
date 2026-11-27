"""`board token set|status|check|remove` (C4a, decisione 4): li lancia l'utente da un terminale.

Nessun comando apre il DB di tollgate. `set` e `remove` vogliono un terminale (il modello non ne
ha uno); `check` è l'unico che parla con GitHub. Nessuna uscita contiene il valore del token."""
from __future__ import annotations

import os

from . import boardtoken, db, ghcli, ghqueries, paths

STATUS_LINES = {"present": "token delle bacheche: presente",
                "absent": "token delle bacheche: assente"}
_REFUSALS = {
    "empty": "token vuoto",
    "spaces": "il token contiene spazi",
    "too_long": f"il token supera {boardtoken.TOKEN_MAX_LEN} caratteri",
    "fine_grained": "è un token a grana fine: i Projects di un utente vogliono un token classico "
                    "(Tokens (classic)) con il solo scope project",
}
CONFIRM = ("sì", "si")


def _command(sub: str) -> str:
    return f"{paths.program_command(db.BIN_PATH)} board token {sub}"


def _no_tty(sub: str) -> str:
    return (f"rifiuto: serve un terminale: lancia {_command(sub)} in un terminale a parte. Il "
            f"token non passa da una pipe, da un argomento né dalla chat")


def _status_line(kind: str, reason: str | None) -> str:
    return STATUS_LINES.get(kind) or f"token delle bacheche: non sicuro ({reason})"


def token_set(state, *, stdin, ask, out, err) -> int:
    if not stdin.isatty():
        print(_no_tty("set"), file=err)
        return 1
    try:
        value = ask("token delle bacheche (non compare mentre lo scrivi): ")
    except (EOFError, KeyboardInterrupt):
        print("\ninterrotto: token non salvato", file=err)
        return 1
    refusal, warning = boardtoken.check_value(value)
    if refusal is not None:
        print(f"rifiuto: {_REFUSALS[refusal]}. Token non salvato", file=err)
        return 1
    try:
        boardtoken.write(state, value)
    except (boardtoken.TokenPathError, OSError) as e:
        print(f"rifiuto: token non salvato: {e}", file=err)
        return 1
    if warning == "not_classic":
        print(f"avviso: il token non comincia con {boardtoken.CLASSIC_PREFIX}: serve un token "
              f"classico (Tokens (classic)) con il solo scope project", file=out)
    print("token delle bacheche salvato", file=out)
    return 0


def token_status(state, *, out) -> int:
    kind, reason = boardtoken.status(state)
    print(_status_line(kind, reason), file=out)
    return 0 if kind == "present" else 1


def token_check(state, *, out, err) -> int:
    secret = boardtoken.read(state)
    if secret is None:
        kind, reason = boardtoken.status(state)
        line = _status_line(kind, reason) if kind != "present" else \
            "token delle bacheche: illeggibile o vuoto"
        print(f"rifiuto: {line}. Per impostarlo: {_command('set')} in un terminale", file=err)
        return 1
    # `call` gira con la cartella di stato come cwd: senza, gh risulterebbe «non installato».
    paths.ensure_dirs(state)
    tmp = state.root / "tmp"
    tmp.mkdir(mode=0o700, exist_ok=True)
    os.chmod(tmp, 0o700)
    method, path = ghqueries.REST["rate_limit"]
    reply = ghcli.rest(state, method, path, token=secret, tmpdir=tmp, timeout=ghcli.GH_TIMEOUT_S)
    if reply.error_class is not None:
        http = f", HTTP {reply.status}" if reply.status is not None else ""
        hint = (f": token rifiutato o scaduto, rifallo e salvalo con {_command('set')}"
                if reply.error_class == "auth" else "")
        print(f"rifiuto: controllo del token non riuscito ({reply.error_class}{http}){hint}",
              file=err)
        return 1
    scopes = [s.strip() for s in reply.headers.get("x-oauth-scopes", "").split(",") if s.strip()]
    print(f"scope del token: {', '.join(scopes) if scopes else 'nessuno'}", file=out)
    extra = [s for s in scopes if s != "project"]
    if extra:
        print(f"il token ha scope in più ({', '.join(extra)}): basta project", file=out)
    if "project" not in scopes:
        print(f"rifiuto: manca lo scope project: rifai il token classico con il solo scope "
              f"project e salvalo con {_command('set')}", file=err)
        return 1
    return 0


def token_remove(state, *, stdin, ask, out) -> int:
    if not stdin.isatty():
        print(_no_tty("remove"), file=out)
        return 1
    try:
        answer = ask("cancellare il token delle bacheche? Scrivi sì per confermare: ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer.strip().lower() not in CONFIRM:
        print("annullato: token non cancellato", file=out)
        return 1
    try:
        removed = boardtoken.remove(state)
    except (boardtoken.TokenPathError, OSError) as e:
        print(f"rifiuto: token non cancellato: {e}", file=out)
        return 1
    print("token delle bacheche cancellato" if removed
          else "token delle bacheche: assente, niente da cancellare", file=out)
    return 0
