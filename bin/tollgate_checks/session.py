"""SessionStart (spec 7.2): legame, subagenti di sessioni morte, stato e checkpoint, e la riga
delle bacheche quando la coda verso GitHub chiede l'utente (C4a, decisione 22)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from tollgate_core import boards, boardtoken, ghqueue, sessions, subagents
from tollgate_core.paths import program_command
from tollgate_hooks.model import inject, record

from ._common import orphan_next, orphan_tg, status_lines

CHECK = {"api": 1, "events": ["session_start"], "component": None, "order": 10}
MAX_LINES, MAX_CHARS = 10, 1500
SOURCE_MAX = 32
# Le code ferme che l'utente deve sapere, con il rimedio (`{program}` è il programma del plugin). Un
# `rate_limit` passa da solo e `no_token` è la scelta di chi non usa le bacheche: nessuna riga.
_STOPPED = {
    "auth": ("coda ferma: token rifiutato", "{program} board token set"),
    "auth_agent": ("coda ferma: gh non autenticato", "gh auth login"),
    "unsafe_token": ("coda ferma: token non sicuro", "{program} board token status"),
}


def _source(v) -> str | None:
    """Da dove parte la sessione (`startup`, `resume`…): solo una stringa, tagliata."""
    return v[:SOURCE_MAX] if isinstance(v, str) else None


def decide(event, ctx):
    out = [record("expire_acts")]
    for row in subagents.running(ctx.db):
        if row["session"] and row["session"] != event.session and not sessions.alive(
                ctx.db, row["session"], now=ctx.now, stale_minutes=ctx.stale_minutes):
            out.append(record("subagent_interrupt", agent_id=row["id"]))
    work = ctx.work
    out.append(record("event", type="session_start", work=work["id"] if work is not None else None,
                      data={"source": _source(event.raw.get("source"))}))
    if work is not None and not ctx.bound:
        out.append(record("bind", work=work["id"]))
    board = _queue_line(ctx)
    if work is None:
        if board is not None:
            out.append(inject(board))
        n = orphan_tg(ctx, ctx.repo)
        if n is not None:
            why, command = orphan_next(ctx, ctx.repo, n)
            hint = " (DB perso?)" if command.startswith("/tollgate:adopt") else ""
            out.append(inject(f"tollgate: ramo tg/{n}-* {why}{hint}. Le scritture sono negate "
                              f"finché l'utente non lancia {command}."))
        return out
    cp_lines = []
    if work["worktree"]:
        cp = Path(work["worktree"]) / f"docs/superpowers/reviews/{work['issue']}/checkpoint.md"
        try:
            cp_lines = cp.read_text(encoding="utf-8").strip().splitlines()
        except OSError:
            pass
    # Una riga di stato in più (D1): il checkpoint le cede il posto e il totale resta nel budget.
    status = status_lines(ctx, work) + ([board] if board is not None else [])
    out.append(inject(compose(status, cp_lines)))
    return out


def queue_line(summary: dict, program: str, reported: dict | None = None) -> str | None:
    """La riga delle bacheche da `ghqueue.summary`, o `None` se la coda non chiede niente all'utente:
    le voci abbandonate, la coda ferma per il token o per `gh`, gli avvisi su Telegram abbandonati
    (C4b, decisione 24: mai quelli saltati, che vanno `done`) e le differenze da guardare dei lavori
    aperti (`boards.reported`, decisione 26: una per codice), in una riga sola con il rimedio della
    parte più grave (coda ferma, poi avvisi, poi `board status`)."""
    parts, remedy = [], f"{program} board status"
    n = summary["abandoned"]
    if n:
        parts.append("1 scritta abbandonata" if n == 1 else f"{n} scritte abbandonate")
    stopped = _STOPPED.get(summary["reason"]) if summary["state"] in ("blocked", "off") else None
    if stopped is not None:
        parts.append(stopped[0])
    notify = summary.get("notify") or {}
    failed = notify.get("abandoned", 0) if isinstance(notify, dict) else 0
    if failed:
        parts.append("1 avviso Telegram non mandato" if failed == 1
                     else f"{failed} avvisi Telegram non mandati")
    differences = sum(len(codes) for codes in (reported or {}).values())
    if differences:
        parts.append("1 differenza da guardare" if differences == 1
                     else f"{differences} differenze da guardare")
    if stopped is not None:
        remedy = stopped[1].format(program=program)
    elif failed:
        remedy = f"{program} board telegram status"
    return f"tollgate: bacheche: {', '.join(parts)}: {remedy}" if parts else None


def _queue_line(ctx) -> str | None:
    """Una riga accessoria: un suo errore (un blocco illeggibile in `meta`, che `board status`
    dice) non fa perdere legame, stato e checkpoint, e la riga manca. Un errore del DB sale come
    per ogni controllo."""
    try:
        summary = ghqueue.summary(ctx.db, now=ctx.now, token=boardtoken.status(ctx.state)[0])
        return queue_line(summary, program_command(ctx.plugin_bin), boards.reported(ctx.db))
    except sqlite3.Error:
        raise
    except Exception:
        return None


def compose(status: list[str], cp_lines: list[str]) -> str:
    """Stato e checkpoint entro il budget di SessionStart (6.3: ≤ 10 righe, ≤ 1.500 caratteri).
    Il checkpoint tiene le ultime righe, dove sta il prossimo passo: si scartano le prime."""
    room = MAX_LINES - len(status) - 1
    body = cp_lines[-room:] if room > 0 and cp_lines else []
    out = status + (["checkpoint:"] + body if body else [])
    while len("\n".join(out)) > MAX_CHARS and len(out) > len(status) + 1:
        out.pop(len(status) + 1)
    return "\n".join(out)
