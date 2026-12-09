"""`board token set|status|check|remove` (C4a, decisione 4), `board sync|drain|retry|status`
(Task 9, decisioni 14 e 17) e `board telegram set|chat|status|remove` (C4b, decisione 27: la chiave
del bot e la chat, nei loro file accanto al token; come il token, mai nel DB né in un'uscita).

I comandi del token non aprono il DB con `db.open_db`, che migra: `set` e `remove` tolgono il blocco
`auth` solo da un DB che c'è già, con una connessione che non migra (D16). `set` e `remove` vogliono
un terminale (il modello non ne ha uno). Parlano con GitHub solo `token check`, `sync` e `drain`
(`drain` è lo svuotatore staccato che avvia `ghdrain.kick`), con Telegram solo `telegram chat`.
Nessuna uscita contiene il valore del token, della chiave del bot o della chat."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
import unicodedata

from . import boards, boardtoken, clock, db, ghcli, ghdrain, ghqueries, ghqueue, paths, telegram

# Decisione 2 di C4b: con `project` senza `repo` GitHub non aggiunge un'issue di un repo privato né
# collega la bacheca al repo (C4b S6, S10). Chi prende il file prende l'accesso pieno a tutti i repo.
REQUIRED_SCOPES = ("project", "repo")
_SCOPES_TEXT = " e ".join(REQUIRED_SCOPES)
STATUS_LINES = {"present": "token delle bacheche: presente",
                "absent": "token delle bacheche: assente"}
_REFUSALS = {
    "empty": "token vuoto",
    "spaces": "il token contiene spazi",
    "too_long": f"il token supera {boardtoken.TOKEN_MAX_LEN} caratteri",
    "fine_grained": "è un token a grana fine: i Projects di un utente vogliono un token classico "
                    f"(Tokens (classic)) con gli scope {_SCOPES_TEXT}",
}
CONFIRM = ("sì",)               # decisione 4: solo `sì`


def _command(sub: str) -> str:
    return f"{paths.program_command(db.BIN_PATH)} board token {sub}"


def _board_command(sub: str) -> str:
    return f"{paths.program_command(db.BIN_PATH)} board {sub}"


def _clear_auth_block(state, out, err) -> None:
    """Toglie il blocco `auth` (token rifiutato) dopo `set` o `remove`, solo se il DB c'è già e con
    una connessione che non migra (D16): `open_db` porterebbe uno stato più vecchio allo schema di
    questo checkout. Il blocco sta in `meta`, che c'è dalla V1; un DB senza `meta` non è un errore.
    `auth_agent` resta: lo toglie solo un `board sync` riuscito."""
    if not state.db_path.is_file():
        return
    conn = sqlite3.connect(state.db_path, timeout=db.BUSY_TIMEOUT_MS / 1000, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout={db.BUSY_TIMEOUT_MS}")
        meta = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'meta'")
        if meta.fetchone() is None:
            return
        current = ghqueue.block(conn)
        if current is not None and current["reason"] == "auth":
            ghqueue.clear_block(conn)
            print("bacheche: coda di nuovo attiva", file=out)
    except (sqlite3.Error, db.DbError) as e:
        print(f"avviso: blocco della coda non tolto ({type(e).__name__}): lancia "
              f"{_board_command('sync')}", file=err)
    finally:
        conn.close()


def _no_tty(command: str) -> str:
    """`command` è il comando intero dopo il programma (`board token set`, D12)."""
    return (f"rifiuto: serve un terminale: lancia {paths.program_command(db.BIN_PATH)} {command} "
            f"in un terminale a parte. Token e chiavi non passano da una pipe, da un argomento né "
            f"dalla chat")


def _status_line(kind: str, reason: str | None) -> str:
    return STATUS_LINES.get(kind) or f"token delle bacheche: non sicuro ({reason})"


def token_set(state, *, stdin, ask, out, err) -> int:
    if not stdin.isatty():
        print(_no_tty("board token set"), file=err)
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
              f"classico (Tokens (classic)) con gli scope {_SCOPES_TEXT}", file=out)
    print("token delle bacheche salvato", file=out)
    _clear_auth_block(state, out, err)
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
    extra = [s for s in scopes if s not in REQUIRED_SCOPES]
    if extra:
        print(f"il token ha scope in più ({', '.join(extra)}): bastano {_SCOPES_TEXT}", file=out)
    missing = [s for s in REQUIRED_SCOPES if s not in scopes]
    if missing:
        print(f"rifiuto: {' e '.join(f'manca lo scope {s}' for s in missing)}: rifai il token "
              f"classico con gli scope {_SCOPES_TEXT} e salvalo con {_command('set')}", file=err)
        return 1
    return 0


def token_remove(state, *, stdin, ask, out, err=None) -> int:
    err = sys.stderr if err is None else err
    if not stdin.isatty():
        print(_no_tty("board token remove"), file=err)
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
        print(f"rifiuto: token non cancellato: {e}", file=err)
        return 1
    print("token delle bacheche cancellato" if removed
          else "token delle bacheche: assente, niente da cancellare", file=out)
    _clear_auth_block(state, out, err)
    return 0


_KEY_REFUSALS = {
    "empty": "chiave vuota",
    "too_long": f"la chiave supera {boardtoken.TOKEN_MAX_LEN} caratteri",
    "shape": "la chiave non ha la forma di una chiave di bot di Telegram (cifre, due punti, poi "
             "lettere, cifre, _ o -, come la dà @BotFather)",
}
TELEGRAM_ON = "avvisi Telegram: attivi"


def telegram_set(state, *, stdin, ask, out, err) -> int:
    """`board telegram set`: la chiave del bot da un terminale, senza eco (`getpass`)."""
    if not stdin.isatty():
        print(_no_tty("board telegram set"), file=err)
        return 1
    try:
        value = ask("chiave del bot di Telegram (non compare mentre la scrivi): ")
    except (EOFError, KeyboardInterrupt):
        print("\ninterrotto: chiave non salvata", file=err)
        return 1
    refusal, _ = boardtoken.check_bot_key(value)
    if refusal is not None:
        print(f"rifiuto: {_KEY_REFUSALS[refusal]}. Chiave non salvata", file=err)
        return 1
    try:
        boardtoken.write(state, value, boardtoken.TG_BOT)
    except (boardtoken.TokenPathError, OSError) as e:
        print(f"rifiuto: chiave non salvata: {e}", file=err)
        return 1
    print("chiave del bot salvata", file=out)
    return 0


# Il nome e l'ultimo messaggio della chat, sul terminale: al più tanti caratteri ciascuno.
CHAT_SHOWN_MAX = 80
CHAT_TEST_TEXT = "tollgate: avvisi attivi"


def _shown(value) -> str:
    """Un campo di Telegram da mostrare: senza caratteri di controllo né di formato (sequenze di
    escape del terminale, inversioni di direzione), spazi uniti, al più `CHAT_SHOWN_MAX`."""
    if not isinstance(value, str):
        return ""
    text = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in value)
    return " ".join(text.split())[:CHAT_SHOWN_MAX]


def telegram_chat(state, *, stdin, ask, out, err, opener=None) -> int:
    """`board telegram chat`: lega gli avvisi all'unica chat privata che ha scritto al bot
    (`getUpdates`). Mostra a chi sta per legarsi (nome, utente e ultimo messaggio, solo sul
    terminale, mai in un file o in un log), chiede `sì`, salva l'`id` senza stamparlo e manda
    `CHAT_TEST_TEXT`. `opener` solo per i test (decisione 28)."""
    if not stdin.isatty():
        print(_no_tty("board telegram chat"), file=err)
        return 1
    bot = boardtoken.read(state, boardtoken.TG_BOT)
    if bot is None:
        print(f"rifiuto: chiave del bot assente o non sicura ({_board_command('telegram status')}"
              f"): salvala con {_board_command('telegram set')} in un terminale", file=err)
        return 1
    try:
        chats = telegram.private_messages(
            telegram.call(state, bot, "getUpdates", {}, opener=opener))
    except telegram.TelegramError as e:
        print(f"rifiuto: chat non letta: {e}", file=err)
        return 1
    if not chats:
        print("rifiuto: nessuna chat privata con il bot: scrivi un messaggio al tuo bot e "
              "rilancia; se il bot lo usa anche un altro programma, crea un bot nuovo solo per "
              "tollgate", file=err)
        return 1
    if len(chats) > 1:
        print("rifiuto: al bot ha scritto anche qualcun altro: crea con @BotFather un bot nuovo "
              "solo per tollgate", file=err)
        return 1
    ((chat_id, message),) = chats.items()
    chat = message.get("chat", {})
    name = " ".join(x for x in (chat.get("first_name"), chat.get("last_name"))
                    if isinstance(x, str))
    print(f"chat: {_shown(name) or '(senza nome)'}", file=out)
    if isinstance(chat.get("username"), str):
        print(f"utente: {_shown('@' + chat['username'])}", file=out)
    print(f"ultimo messaggio: {_shown(message.get('text')) or '(senza testo)'}", file=out)
    try:
        answer = ask("legare gli avvisi di tollgate a questa chat? Scrivi sì per confermare: ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer.strip().lower() not in CONFIRM:
        print("annullato: chat non salvata", file=out)
        return 1
    try:
        boardtoken.write(state, str(chat_id), boardtoken.TG_CHAT)
    except (boardtoken.TokenPathError, OSError, ValueError) as e:
        print(f"rifiuto: chat non salvata: {e}", file=err)
        return 1
    print("chat salvata", file=out)
    try:
        telegram.send(state, bot, chat_id, CHAT_TEST_TEXT, opener=opener)
    except telegram.TelegramError as e:
        print(f"avviso: messaggio di prova non mandato: {e}; per riprovare "
              f"{_board_command('telegram chat')}", file=err)
        return 1
    print(f"messaggio di prova mandato: {CHAT_TEST_TEXT}", file=out)
    return 0


def telegram_status(state, *, out) -> int:
    """`board telegram status`: solo `lstat` dei due file (e del token delle bacheche), mai il
    contenuto; 0 solo se attivi. Senza il token delle bacheche nessun avviso parte (decisioni 19 e
    29): con chiave e chat a posto lo dice, con il rimedio."""
    key, key_reason = boardtoken.status(state, boardtoken.TG_BOT)
    chat, chat_reason = boardtoken.status(state, boardtoken.TG_CHAT)
    token = boardtoken.status(state)[0]
    if key == "unsafe" or chat == "unsafe":
        line = f"avvisi Telegram: non sicuri ({key_reason or chat_reason})"
    elif key == "absent":
        line = "avvisi Telegram: spenti (manca la chiave del bot)"
    elif chat == "absent":
        line = f"avvisi Telegram: spenti (manca la chat): {_board_command('telegram chat')}"
    elif token == "absent":
        line = ("avvisi Telegram: spenti (manca il token delle bacheche): "
                f"{_board_command('token set')}")
    elif token != "present":
        line = ("avvisi Telegram: spenti (token delle bacheche non sicuro): "
                f"{_board_command('token status')}")
    else:
        line = TELEGRAM_ON
    print(line, file=out)
    return 0 if line == TELEGRAM_ON else 1


def telegram_remove(state, *, stdin, ask, out, err) -> int:
    """`board telegram remove`: cancella la chiave del bot e la chat, con la conferma `sì`."""
    if not stdin.isatty():
        print(_no_tty("board telegram remove"), file=err)
        return 1
    try:
        answer = ask("cancellare la chiave del bot e la chat di Telegram? Scrivi sì per "
                     "confermare: ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer.strip().lower() not in CONFIRM:
        print("annullato: niente cancellato", file=out)
        return 1
    code, removed = 0, False
    for spec, done in ((boardtoken.TG_BOT, "chiave del bot cancellata"),
                       (boardtoken.TG_CHAT, "chat cancellata")):
        try:
            if boardtoken.remove(state, spec):
                print(done, file=out)
                removed = True
        except (boardtoken.TokenPathError, OSError) as e:
            print(f"rifiuto: file {spec.what} non cancellato: {e}", file=err)
            code = 1
    if not removed and code == 0:
        print("avvisi Telegram: chiave del bot e chat assenti, niente da cancellare", file=out)
    return code


_BLOCK_LINES = {
    "auth": lambda until: f"bacheche: coda ferma: token rifiutato: {_command('set')}",
    "auth_agent": lambda until: "bacheche: coda ferma: gh non autenticato: gh auth login",
    "rate_limit": lambda until: f"bacheche: limite di frequenza di GitHub, coda ferma fino a "
                                f"{until}",
}


_OFF_LINES = {
    "no_token": "bacheche: coda spenta: token delle bacheche assente",
    "unsafe_token": f"bacheche: coda spenta: token delle bacheche non sicuro: {_command('status')}",
}


def sync(state, *, out, err) -> int:
    """`board sync`: svuota adesso, con `force` (decisione 14), e dice come è andata in una riga."""
    kind, reason = boardtoken.status(state)
    if kind != "present":
        print(_status_line(kind, reason), file=err)
        return 1
    if boardtoken.read(state) is None:
        print("token delle bacheche: non leggibile", file=err)
        return 1
    result = ghdrain.drain(state, budget=ghdrain.SYNC_BUDGET_S, force=True)
    if result.locked:
        print("bacheche: svuotamento già in corso", file=out)
        return 0
    conn = db.open_db(state)
    try:
        waiting = ghqueue.summary(conn, now=clock.now(), token="present")["pending"]
    finally:
        conn.close()
    # Le voci rimaste in attesa (trattenute, dietro una voce ferma, fuori budget): tre zeri con
    # la coda piena non sono «tutto fatto».
    print(f"bacheche: {result.done} scritte, {result.retry} da riprovare, "
          f"{result.abandoned + result.skipped} abbandonate, {waiting} in attesa", file=out)
    if result.blocked is not None:
        print(_BLOCK_LINES[result.blocked](result.until), file=err)
        return 1
    return 0


def drain_cmd(state) -> int:
    """`board drain`: lo svuotatore staccato di `ghdrain.kick`, senza `force`. Stdout e stderr sono
    `/dev/null`: un errore inatteso va in `board-errors.log` (tipo e messaggio redatto)."""
    try:
        ghdrain.drain(state, budget=ghdrain.DRAIN_BUDGET_S, force=False)
    except Exception as e:
        ghdrain.log_error(state, e, (), clock.now())
        return 1
    return 0


def notify_wait_cmd(state, stamp: str | None = None) -> int:
    """`board notify-wait [--stamp <ora>]`: il notificatore staccato degli avvisi su Telegram (C4b,
    decisione 23), con l'ora vera e i sonni veri; `stamp` è l'ora d'avvio scritta da chi l'ha avviato
    (D13). Stdout e stderr sono `/dev/null`: un errore inatteso va in `board-errors.log`, redatto."""
    try:
        ghdrain.notify_loop(state, now_fn=clock.now, sleep_fn=time.sleep, stamp=stamp)
    except Exception as e:
        ghdrain.log_error(state, e, (), clock.now())
        return 1
    return 0


def retry(state, ident: int | None, *, out) -> int:
    """`board retry [--id N]`: rimette in attesa la voce abbandonata `N`, o tutte. Riapre anche le
    voci chiuse senza invio perché il repo era di un altro account (C4b, decisione 18): senza
    `--id` toglie il segno di ogni repo di altri e riapre tutte le sue; con `--id` solo quella
    voce. Il conto stampato le comprende."""
    conn = db.open_db(state)
    try:
        now = clock.now()
        count = ghqueue.retry(conn, ident, now=now)
        if ident is None:
            for repo in ghqueue.foreign(conn):
                count += ghqueue.reopen_foreign(conn, repo, now=now)
        elif count == 0:
            row = conn.execute("SELECT repo_key FROM gh_queue WHERE id = ?", (ident,)).fetchone()
            if row is not None:
                count = ghqueue.reopen_foreign(conn, row["repo_key"], now=now, ident=ident)
    finally:
        conn.close()
    if ident is not None and count == 0:
        print(f"bacheche: la voce {ident} non è abbandonata né chiusa per un repo di altri, o non "
              f"esiste", file=out)
        return 1
    what = "voce rimessa" if count == 1 else "voci rimesse"
    print(f"bacheche: {count} {what} in attesa", file=out)
    return 0


def _rejected_line(repo: str, entries: dict) -> str:
    n = len(entries)
    codes = sorted({c for e in entries.values() if isinstance(e, dict)
                    for c in (e.get("codes") if isinstance(e.get("codes"), list) else [])
                    if isinstance(c, str)})
    what = "scritta rifiutata" if n == 1 else "scritte rifiutate"
    return f"bacheche: {repo}: {n} {what} dal filtro ({', '.join(codes)})"


def _duplicate_lines(doubled: dict[str, tuple[int, int]]) -> list[str]:
    """I Project «tollgate» in più sono dell'account: una riga sola, con il conto più alto visto
    da una scheda del repo; le schede del repo in più, una riga per repo."""
    lines = []
    boards_more = max((found[0] for found in doubled.values()), default=0)
    if boards_more:
        lines.append(f"bacheche: {boards_more} Project «tollgate» in più (doppioni, da cancellare "
                     f"a mano: tollgate usa quello col numero più basso)")
    for repo, (_, cards_more) in doubled.items():
        if cards_more:
            what = "scheda" if cards_more == 1 else "schede"
            lines.append(f"bacheche: {repo}: {cards_more} {what} del repo in più sulla bacheca "
                         f"«tollgate» (doppioni, da cancellare a mano)")
    return lines


def status(state, *, as_json, out) -> int:
    """`board status [--json]`: lo stato della coda (`ghqueue.summary`, come la fotografia). Il
    testo dice anche, per repo, le scritte rifiutate dal filtro, i repo di altri account e i
    doppioni (C4b, decisioni 7, 13 e 18); `--json` resta uguale a `ghqueue.summary`."""
    conn = db.open_db(state)
    try:
        summary = ghqueue.summary(conn, now=clock.now(), token=boardtoken.status(state)[0])
        if not as_json:
            rejected, foreign, doubled = boards.refused(conn), ghqueue.foreign(conn), \
                boards.duplicates(conn)
    finally:
        conn.close()
    if as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True), file=out)
        return 0
    if summary["state"] == "blocked":
        head = _BLOCK_LINES[summary["reason"]](summary["until"])
    else:
        head = _OFF_LINES.get(summary["reason"], "bacheche: coda attiva")
    print(head, file=out)
    # Con la coda ferma o spenta non parte niente: «da mandare adesso» direbbe il falso.
    now_part = f" (da mandare adesso: {summary['due']})" if summary["state"] == "on" else ""
    print(f"voci in attesa: {summary['pending']}{now_part}", file=out)
    hint = f": per rimetterle in attesa {_board_command('retry')}" if summary["abandoned"] else ""
    print(f"voci abbandonate: {summary['abandoned']}{hint}", file=out)
    print(f"ultima scritta: {summary['last_done_at'] or 'nessuna'}", file=out)
    for repo, entries in rejected.items():
        if entries:
            print(_rejected_line(repo, entries), file=out)
    for repo in foreign:
        print(f"bacheche: {repo}: repo di un altro account, niente scritte: se adesso è tuo "
              f"{_board_command('retry')}", file=out)
    for line in _duplicate_lines(doubled):
        print(line, file=out)
    return 0
