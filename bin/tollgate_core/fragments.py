"""Frammenti di profilo (`templates/profiles/<area>.toml`): il profilo verticale di un'area
senza le regole, che `init` completa con quelle estratte dalla skill (B3, decisioni 2-5)."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from tollgate_analysis import research
from tollgate_core import config

FRAGMENTS_DIR = ("templates", "profiles")
RESERVED = ("base", "active")
_AREA = re.compile(r"[a-z0-9-]+")
# Le cinque forme di pattern di un frammento (B4, decisione 2; B6, decisione 2; C3, decisione 2):
# una regex per forma.
# Un segmento letterale di cartella (niente `*?[]!\`, né `.` o `..`); `_SEGMENT` lo cattura.
_PLAIN_SEGMENT = r"(?!\.{1,2}/)[^/*?\[\]!\\]+"
_SEGMENT = "(" + _PLAIN_SEGMENT + ")"
_FOLDER = re.compile(r"\*\*/" + _SEGMENT + r"/\*\*")
_ROOT_FOLDER = re.compile(_SEGMENT + r"/\*\*")
# Cartella alla radice con più livelli: almeno due segmenti come `_SEGMENT`; `name` è il tratto intero.
_ROOT_PATH = re.compile("(" + _PLAIN_SEGMENT + "(?:/" + _PLAIN_SEGMENT + r")+)/\*\*")
# Nome di file: tratto letterale ASCII di almeno 2 caratteri con una lettera, al più un `*` finale.
_NAME = re.compile(r"\*\*/(?=[A-Za-z0-9._-]*[A-Za-z])(?=[A-Za-z0-9._-]{2})([A-Za-z0-9._-]+\*?)")
# Estensione: `**/*.<estensione>`, di sole lettere e cifre ASCII (maiuscole e minuscole contano).
_EXT = re.compile(r"\*\*/\*\.([A-Za-z0-9]+)")
# Un prefisso di `[detect] exclude`: una o più cartelle letterali, con `/` finale.
_EXCLUDE = re.compile(r"(?:" + _SEGMENT + r"/)+")
_FORBIDDEN_KEYS = ("rules", "blocking_rules")
# I prefissi di `init.EXCLUDED_PREFIXES` che un frammento può ammettere con `[detect]
# allow_prefixes` (C3, decisione 3); `.claude/`, la copia di tollgate e la proposta mai.
ALLOWABLE_PREFIXES = (".github/workflows/", ".github/actions/")


class FragmentError(ValueError):
    """Frammento illeggibile o non valido; il messaggio nomina il file."""


@dataclass(frozen=True)
class Pattern:
    kind: str  # "folder" | "root_folder" | "root_path" | "name" | "ext" (`**/*.<estensione>`)
    name: str


def parse_pattern(pattern: str) -> Pattern | None:
    """La forma di un pattern di frammento, o `None` se non è una delle cinque ammesse:
    `**/<cartella>/**`, `<cartella>/**`, `<cartella>/<cartella>[/…]/**` (`root_path`),
    `**/<nome-file>` e `**/*.<estensione>`."""
    for kind, regex in (("folder", _FOLDER), ("root_folder", _ROOT_FOLDER),
                        ("root_path", _ROOT_PATH), ("name", _NAME), ("ext", _EXT)):
        if m := regex.fullmatch(pattern):
            return Pattern(kind, m.group(1))
    return None


@dataclass(frozen=True)
class Fragment:
    area: str
    profile: dict
    detect: tuple[str, ...]
    skill_path: Path
    source: Path
    patterns: tuple[Pattern, ...]
    exclude: tuple[str, ...] = ()
    keep_paths: bool = False
    allow_prefixes: tuple[str, ...] = ()


def _parse(path: Path, plugin_root: Path) -> Fragment:
    area = path.stem
    name = path.name
    if not _AREA.fullmatch(area):
        raise FragmentError(f"{name}: nome d'area non valido (ammesso [a-z0-9-]+)")
    if area in RESERVED:
        raise FragmentError(f"{name}: «{area}» è un nome riservato")
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise FragmentError(f"{name}: illeggibile: {e}") from e
    unknown = sorted(set(raw) - {"profile", "detect"})
    if unknown:
        raise FragmentError(f"{name}: sezione sconosciuta: {', '.join(unknown)}")
    profile = raw.get("profile", {})
    detect = raw.get("detect", {})
    if not isinstance(profile, dict) or not isinstance(detect, dict):
        raise FragmentError(f"{name}: [profile] e [detect] devono essere tabelle")
    for key in profile:
        if key in _FORBIDDEN_KEYS:
            raise FragmentError(f"{name}: [profile] non ha «{key}»: le calcola init dalla skill")
        if key not in config.PROFILE_DEFAULTS:
            raise FragmentError(f"{name}: chiave sconosciuta in [profile]: {key}")
        if key != "paths":  # `paths` ha il suo controllo, più stretto, qui sotto
            try:
                config._set_key({}, key, profile[key], config.PROFILE_DEFAULTS[key],
                                key, f"profiles.*.{key}")
            except config.ConfigError as e:
                raise FragmentError(f"{name}: [profile] {e}") from e
    paths = profile.get("paths", [])
    parsed = [parse_pattern(p) if isinstance(p, str) else None
              for p in (paths if isinstance(paths, list) else [None])]
    if not isinstance(paths, list) or None in parsed:
        raise FragmentError(f"{name}: i pattern di paths devono avere la forma **/<cartella>/**, "
                            "<cartella>/**, <cartella>/<cartella>/**, **/<nome-file> o "
                            "**/*.<estensione>")
    extra = sorted(set(detect) - {"content", "exclude", "keep_paths", "allow_prefixes"})
    if extra:
        raise FragmentError(f"{name}: chiave sconosciuta in [detect]: {', '.join(extra)}")
    content = detect.get("content", [])
    if not isinstance(content, list) or not all(isinstance(c, str) and c for c in content):
        raise FragmentError(f"{name}: [detect] content deve essere una lista di stringhe")
    exclude = detect.get("exclude", [])
    if not isinstance(exclude, list) or not all(
            isinstance(e, str) and _EXCLUDE.fullmatch(e) for e in exclude):
        raise FragmentError(f"{name}: [detect] exclude deve essere una lista di cartelle "
                            f"letterali con la barra finale (per esempio \"supabase/\")")
    keep_paths = detect.get("keep_paths", False)
    if not isinstance(keep_paths, bool):  # `1 == True` in Python: si controlla il tipo
        raise FragmentError(f"{name}: [detect] keep_paths deve essere true o false")
    allow = detect.get("allow_prefixes", [])
    if not isinstance(allow, list) or not all(
            isinstance(a, str) and a in ALLOWABLE_PREFIXES for a in allow):
        raise FragmentError(f"{name}: [detect] allow_prefixes deve essere una lista di prefissi "
                            f"tra {', '.join(ALLOWABLE_PREFIXES)}")
    if not paths:
        raise FragmentError(f"{name}: [profile] paths è obbligatorio e non vuoto "
                            f"(senza, il profilo si accenderebbe su ogni file)")
    skill = plugin_root / "skills" / f"rules-{area}" / "SKILL.md"
    return Fragment(area, profile, tuple(content), skill, path, tuple(parsed),
                    tuple(exclude), keep_paths, tuple(allow))


def load(plugin_root) -> list[Fragment]:
    """I frammenti del plugin, ordinati per area; cartella assente: nessun frammento."""
    root = Path(plugin_root)
    directory = root.joinpath(*FRAGMENTS_DIR)
    if not directory.is_dir():
        return []
    return [_parse(p, root) for p in sorted(directory.glob("*.toml")) if p.is_file()]


def _skill_text(fragment: Fragment) -> str | None:
    try:
        return fragment.skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def load_approved(plugin_root) -> list[Fragment]:
    """I frammenti di `load` la cui skill è approvata, nello stesso ordine."""
    return [f for f in load(plugin_root) if approved(f)]


def approved(fragment: Fragment) -> bool:
    """Vero se la skill dell'area ha `approved` (decisione 4); skill assente: falso."""
    return research.enforced(_skill_text(fragment))


def rules(fragment: Fragment) -> tuple[list[str], list[str]]:
    """`(rules, blocking_rules)` ordinate, dalle righe `R-<AREA>-NN` della skill.
    Con la skill illeggibile solleva `FragmentError` col nome del file."""
    text = _skill_text(fragment)
    if text is None:
        raise FragmentError(f"{fragment.skill_path.parent.name}/{fragment.skill_path.name}: "
                            f"skill illeggibile, regole non calcolabili")
    known, blocking = research.area_rules(text, fragment.area)
    return sorted(known), sorted(blocking)
