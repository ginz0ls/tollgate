"""Il token delle bacheche in un file protetto (C4a, decisioni 3 e 4).

Il file sta in `~/.config/tollgate/board-token` (cartella 0700, file 0600), un percorso fisso come
la cartella di stato: una variabile dell'ambiente del modello non lo sposta. In modo di test il
token sta solo in `TOLLGATE_BOARD_TOKEN_FILE`; senza la variabile, o se la variabile porta al
percorso vero, il token è assente e scriverlo o cancellarlo è rifiutato (`TokenPathError`): la
suite, che gira con la cartella personale vera, non tocca mai il token dell'utente.

`status` guarda solo `lstat`, mai il contenuto. `read` è l'unico punto che legge il valore e lo
consegna in un `ghcli.Secret`; nessun messaggio di questo modulo contiene il valore."""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

from . import paths
from .ghcli import Secret

TOKEN_ENV = "TOLLGATE_BOARD_TOKEN_FILE"
TOKEN_MAX_LEN = 255
TOKEN_NAME = "board-token"
# La cartella del token relativa alla cartella personale (la usano anche i controlli degli hook).
TOKEN_DIR_REL = Path(".config") / "tollgate"
# I temporanei di `write` (D19): un resto di una scrittura interrotta contiene il token, e con
# questo prefisso ha un nome che il wrapper degli hook e il controllo riconoscono.
TEMP_PREFIX = TOKEN_NAME + "."
CLASSIC_PREFIX = "ghp_"
FINE_GRAINED_PREFIX = "github_pat_"
_READ_MAX = 4 * TOKEN_MAX_LEN + 2


class TokenPathError(Exception):
    pass


def default_token_path() -> Path:
    return Path.home() / TOKEN_DIR_REL / TOKEN_NAME


def token_dir_forms() -> list[Path]:
    """La cartella vera del token: lessicale, con la cartella personale risolta e con la sola
    cartella di configurazione risolta (`~/.config` può essere un collegamento a dei dotfile).
    Mai `resolve()` né `lstat` sulla cartella del token o sul file (D15)."""
    home = Path(os.path.abspath(Path.home()))
    forms = [home / TOKEN_DIR_REL, home.resolve() / TOKEN_DIR_REL,
             (home / TOKEN_DIR_REL.parent).resolve() / TOKEN_DIR_REL.name]
    return list(dict.fromkeys(forms))


def _under(p: Path, dirs) -> bool:
    return any(p == d or d in p.parents for d in dirs)


def token_path(state) -> Path | None:
    """Il percorso del token: quello vero fuori dai test; in modo di test quello di
    `TOLLGATE_BOARD_TOKEN_FILE` (il file si chiama sempre `board-token`), o `None` se manca, ha un
    altro nome o porta al file vero o sotto la sua cartella."""
    if not state.test_mode:
        return default_token_path()
    raw = paths.test_env(state, TOKEN_ENV)
    if not raw:
        return None
    lexical = Path(os.path.abspath(raw))
    if lexical.name != TOKEN_NAME:
        return None
    if _under(lexical, [Path(os.path.abspath(default_token_path().parent))]):
        return None                     # il percorso vero, senza risolvere niente
    dirs = token_dir_forms()
    if _under(lexical, dirs) or _under(Path(raw).resolve(), dirs):
        return None
    return lexical


def _dir_problem(d: Path) -> str | None:
    try:
        st = os.lstat(d)
    except FileNotFoundError:
        return None
    except OSError:
        return "dir"
    if not stat.S_ISDIR(st.st_mode):
        return "dir"
    if st.st_uid != os.getuid():
        return "owner"
    if stat.S_IMODE(st.st_mode) & 0o022:
        return "dir_mode"
    return None


def _file_problem(st: os.stat_result) -> str | None:
    if stat.S_ISLNK(st.st_mode):
        return "symlink"
    if not stat.S_ISREG(st.st_mode):
        return "not_file"
    if st.st_uid != os.getuid():
        return "owner"
    if stat.S_IMODE(st.st_mode) & ~0o600:
        return "mode"
    return None


def _status_at(p: Path) -> tuple[str, str | None]:
    problem = _dir_problem(p.parent)
    if problem is not None:
        return "unsafe", problem
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return "absent", None
    except OSError:
        return "unsafe", "not_file"
    problem = _file_problem(st)
    return ("unsafe", problem) if problem is not None else ("present", None)


def status(state) -> tuple[str, str | None]:
    """`("present" | "absent" | "unsafe", motivo)`; il motivo è `symlink`, `not_file`, `owner`,
    `mode`, `dir`, `dir_mode`, e c'è solo per `unsafe`."""
    p = token_path(state)
    if p is None:
        return "absent", None
    return _status_at(p)


def read(state) -> Secret | None:
    """Il token in un `Secret`, o `None` se assente, non sicuro o con un contenuto che `set` non
    accetterebbe (vuoto, troppo lungo, con spazi o caratteri di controllo). Apre senza seguire i
    collegamenti e ricontrolla il descrittore: tra `status` e l'apertura il file può cambiare."""
    p = token_path(state)
    if p is None or status(state)[0] != "present":
        return None
    try:
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return None
    try:
        if _file_problem(os.fstat(fd)) is not None:
            return None
        data = os.read(fd, _READ_MAX)
    except OSError:
        return None
    finally:
        os.close(fd)
    if len(data) > TOKEN_MAX_LEN + 2:   # oltre il massimo (più un a capo): mai troncato
        return None
    try:
        value = data.decode("utf-8").strip()
    except UnicodeDecodeError:
        return None
    if check_value(value)[0] is not None or not value.isprintable():
        return None                     # vuoto, spazi, a capo interni, NUL, grana fine
    return Secret(value)


def check_value(value: str) -> tuple[str | None, str | None]:
    """`(rifiuto, avviso)`: rifiuto `empty`, `spaces`, `too_long`, `fine_grained`; avviso
    `not_classic` se il valore non comincia come un token classico."""
    if not value:
        return "empty", None
    if any(c.isspace() for c in value):
        return "spaces", None
    if len(value) > TOKEN_MAX_LEN:
        return "too_long", None
    if value.startswith(FINE_GRAINED_PREFIX):
        return "fine_grained", None
    return None, (None if value.startswith(CLASSIC_PREFIX) else "not_classic")


def _target(state) -> Path:
    p = token_path(state)
    if p is None:
        raise TokenPathError(f"in modo di test il token sta solo in {TOKEN_ENV}, fuori dal "
                             f"percorso vero")
    return p


def _remove_leftovers(d: Path) -> None:
    for left in d.glob(TEMP_PREFIX + "*"):
        try:
            os.unlink(left)
        except OSError:
            pass


def write(state, value: str) -> None:
    """Scrive il token: cartella 0700, file 0600 da un temporaneo dal nome unico nella stessa
    cartella (`mkstemp` apre con `O_EXCL`) e `os.replace`, che sostituisce un collegamento senza
    seguirlo. Se `replace` non avviene il temporaneo si cancella."""
    refusal, _ = check_value(value)
    if refusal is not None:
        raise ValueError(f"valore del token non valido ({refusal})")
    p = _target(state)
    d = p.parent
    d.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.mkdir(d, 0o700)
    except FileExistsError:
        pass
    problem = _dir_problem(d)
    if problem is not None:
        raise TokenPathError(f"cartella del token non sicura ({problem}): {d}")
    _remove_leftovers(d)
    fd, tmp = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(value)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.replace(tmp, p)
        except IsADirectoryError as e:
            raise TokenPathError(f"al posto del file del token c'è una cartella: {p}") from e
        tmp = None
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def remove(state) -> bool:
    """Cancella il file del token (e i resti delle scritture interrotte); `False` se non c'era."""
    p = _target(state)
    problem = _dir_problem(p.parent)
    if problem == "dir":        # un collegamento porterebbe la cancellazione altrove
        raise TokenPathError(f"cartella del token non sicura ({problem}): {p.parent}")
    if problem is None and p.parent.is_dir():
        _remove_leftovers(p.parent)
    try:
        os.unlink(p)
    except FileNotFoundError:
        return False
    except IsADirectoryError as e:
        raise TokenPathError(f"al posto del file del token c'è una cartella: {p}") from e
    return True
