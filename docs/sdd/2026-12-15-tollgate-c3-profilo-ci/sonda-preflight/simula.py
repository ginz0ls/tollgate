#!/usr/bin/env python3
"""Simula sulla COPIA `git archive` (mai sul repo) le decisioni 2, 3 e 4 del piano di C3, alla
lettera dei Task 1 e 2: forma `root_path`, `[detect] allow_prefixes`, `_excluded`, il filtro dei
candidati, i file di tollgate mai proposti, `_tollgate_negations` nella proposta e in `_drift`.
Il runtime (`profiles`, `globs`) non si tocca.

Uso: python3 -B simula.py <copia sotto /tmp/tollgate-scan-…> [--frammento] [--skill]
  --frammento  copia anche il frammento candidato `ci.toml` in templates/profiles/
  --skill      scrive anche una `skills/rules-ci/SKILL.md` finta approvata
"""
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def edit(path: Path, pairs):
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, f"{path.name}: «{old.strip()[:70]}» trovato {text.count(old)} volte"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def fragments_py(copy: Path):
    edit(copy / "bin/tollgate_core/fragments.py", [
        ('_ROOT_FOLDER = re.compile(_SEGMENT + r"/\\*\\*")\n',
         '_ROOT_FOLDER = re.compile(_SEGMENT + r"/\\*\\*")\n'
         '# Decisione 2 di C3: almeno due segmenti letterali alla radice, senza gruppo per segmento.\n'
         '_SEG = r"(?!\\.{1,2}/)[^/*?\\[\\]!\\\\]+"\n'
         '_ROOT_PATH = re.compile(r"((?:" + _SEG + r"/)+" + _SEG + r")/\\*\\*")\n'
         'ALLOWABLE_PREFIXES = (".github/workflows/", ".github/actions/")\n'),
        ('(("folder", _FOLDER), ("root_folder", _ROOT_FOLDER), ("name", _NAME),',
         '(("folder", _FOLDER), ("root_folder", _ROOT_FOLDER),\n'
         '                        ("root_path", _ROOT_PATH), ("name", _NAME),'),
        ('    keep_paths: bool = False\n\n\ndef _parse',
         '    keep_paths: bool = False\n    allow_prefixes: tuple[str, ...] = ()\n\n\ndef _parse'),
        ('{"content", "exclude", "keep_paths"}', '{"content", "exclude", "keep_paths", "allow_prefixes"}'),
        ('    if not paths:\n        raise FragmentError(f"{name}: [profile] paths è obbligatorio',
         '    allow = detect.get("allow_prefixes", [])\n'
         '    if not isinstance(allow, list) or not all(\n'
         '            isinstance(a, str) and a in ALLOWABLE_PREFIXES for a in allow):\n'
         '        raise FragmentError(f"{name}: [detect] allow_prefixes ammette solo "\n'
         '                            f"{\', \'.join(ALLOWABLE_PREFIXES)}")\n'
         '    if not paths:\n        raise FragmentError(f"{name}: [profile] paths è obbligatorio'),
        ('                    tuple(exclude), keep_paths)',
         '                    tuple(exclude), keep_paths, tuple(allow))'),
    ])


def init_py(copy: Path):
    edit(copy / "bin/tollgate_flow/init.py", [
        ('from tollgate_analysis import globs, prbody, profiles as route, tomlout, workflows',
         'from tollgate_analysis import globs, prbody, profiles as route, protected, tomlout, workflows'),
        # _excluded, _tollgate_negations e _match
        ('def _match(path: str, patterns, exclude=()) -> tuple[str, str] | None:',
         'def _excluded(allow=()) -> tuple[str, ...]:\n'
         '    """Decisione 3 di C3: i prefissi scartati meno quelli che il frammento ammette."""\n'
         '    return tuple(p for p in EXCLUDED_PREFIXES if p not in allow)\n\n\n'
         'def _tollgate_negations(paths) -> list[str]:\n'
         '    """Decisione 4 di C3: `!<pattern>` per ogni voce di `TOLLGATE_FILES` il cui\n'
         '    rappresentante è coperto da `paths` (con le negazioni già presenti applicate)."""\n'
         '    out = []\n'
         '    for t in protected.TOLLGATE_FILES:\n'
         '        if globs.match_any(paths, t.lstrip("/").replace("*", "x")):\n'
         '            out.append("!" + t)\n'
         '    return out\n\n\n'
         'def _match(path: str, patterns, exclude=(), allow=()) -> tuple[str, str] | None:'),
        ('    if path.startswith(EXCLUDED_PREFIXES) or path.startswith(tuple(exclude)):\n        return None\n    parts = path.split("/")\n    name = parts[-1]\n    doc = _is_doc(name)\n    if not doc:\n',
         '    if protected.is_tollgate_file(path):\n        return None\n'
         '    if path.startswith(_excluded(allow)) or path.startswith(tuple(exclude)):\n        return None\n    parts = path.split("/")\n    name = parts[-1]\n    doc = _is_doc(name)\n    if not doc:\n'
         '        for p in patterns:\n'
         '            if p.kind == "root_path" and path.startswith(p.name + "/"):\n'
         '                return "dir", p.name\n'),
        ('def concrete_for(path: str, patterns, exclude=()) -> str | None:',
         'def concrete_for(path: str, patterns, exclude=(), allow=()) -> str | None:'),
        ('    found = _match(path, patterns, exclude)\n', '    found = _match(path, patterns, exclude, allow)\n'),
        ('def _concrete_paths(patterns, files, exclude=()) -> list[str]:',
         'def _concrete_paths(patterns, files, exclude=(), allow=()) -> list[str]:'),
        ('    found = {m for f in files if (m := _match(f, patterns, exclude))}',
         '    found = {m for f in files if (m := _match(f, patterns, exclude, allow))}'),
        ('def _is_detectable(path: str, size: int | None, exclude=()) -> bool:',
         'def _is_detectable(path: str, size: int | None, exclude=(), allow=()) -> bool:'),
        ('            or path.startswith(EXCLUDED_PREFIXES) or path.startswith(tuple(exclude)):\n        return False\n    parts',
         '            or path.startswith(_excluded(allow)) or path.startswith(tuple(exclude)):\n        return False\n    parts'),
        ('                                      if _is_detectable(f, sizes.get(f), fragment.exclude))',
         '                                      if _is_detectable(f, sizes.get(f), fragment.exclude,\n'
         '                                                        fragment.allow_prefixes))'),
        # _drift: allow a _concrete_paths, negazioni in coda
        ('        proposed = sorted({*_concrete_paths(fragment.patterns, uncovered, fragment.exclude),',
         '        proposed = sorted({*_concrete_paths(fragment.patterns, uncovered, fragment.exclude,\n'
         '                                            fragment.allow_prefixes),'),
        ('            out.append(f"{head} paths: aggiungi {_toml_item(pattern)} ({count} file)")\n',
         '            out.append(f"{head} paths: aggiungi {_toml_item(pattern)} ({count} file)")\n'
         '        for negation in _tollgate_negations([*paths, *proposed]):\n'
         '            out.append(f"{head} paths: aggiungi in coda a paths: {_toml_item(negation)}")\n'),
        # profile_blocks: filtro dei candidati
        ('    candidates = sorted(f for f in files if not f.startswith(EXCLUDED_PREFIXES))\n',
         '    approved = fragments.load_approved(plugin_root)\n'
         '    never = _excluded(tuple({p for fr in approved for p in fr.allow_prefixes}))\n'
         '    all_candidates = sorted(f for f in files if not f.startswith(never)\n'
         '                            and not protected.is_tollgate_file(f))\n'),
        ('    for fragment in fragments.load_approved(plugin_root):\n        area = fragment.area\n        skip = EXCLUDED_PREFIXES + fragment.exclude\n',
         '    for fragment in approved:\n        area = fragment.area\n'
         '        allow = fragment.allow_prefixes\n'
         '        candidates = [f for f in all_candidates if not f.startswith(_excluded(allow))]\n'
         '        skip = _excluded(allow) + fragment.exclude\n'),
        ('                    if concrete_for(f, fragment.patterns, fragment.exclude)\n',
         '                    if concrete_for(f, fragment.patterns, fragment.exclude, allow)\n'),
        ('        concrete = _concrete_paths(fragment.patterns, lighting, fragment.exclude)\n'
         '        paths = sorted({*concrete, *(globs.escape(f) for f in found\n'
         '                                     if not globs.match_any(concrete, f))})\n',
         '        concrete = _concrete_paths(fragment.patterns, lighting, fragment.exclude, allow)\n'
         '        paths = sorted({*concrete, *(globs.escape(f) for f in found\n'
         '                                     if not globs.match_any(concrete, f))})\n'
         '        paths += _tollgate_negations(paths)\n'),
    ])


def main():
    copy = Path(sys.argv[1]).resolve()
    assert str(copy).startswith("/tmp/tollgate-scan-"), "solo su una copia sotto /tmp/tollgate-scan-…"
    fragments_py(copy)
    init_py(copy)
    print("simulate: decisioni 2, 3, 4 (fragments.py, init.py)")
    if "--frammento" in sys.argv:
        shutil.copy(HERE / "ci.toml", copy / "templates/profiles/ci.toml")
        print("aggiunto: templates/profiles/ci.toml (candidato)")
    if "--skill" in sys.argv:
        d = copy / "skills/rules-ci"
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(
            "---\nname: rules-ci\ndescription: finta della sonda pre-flight di C3\nversion: 1\n"
            "approved: 2026-12-15\n---\n# Regole ci (finta della sonda)\n\n"
            "R-CI-01 [blocca] x\nR-CI-02 y\n", encoding="utf-8")
        print("aggiunta: skills/rules-ci/SKILL.md (finta, approvata)")


if __name__ == "__main__":
    main()
