#!/usr/bin/env python3
"""Sonda pre-flight di C3: simula il Task 3 (decisioni 8, 13, 19) su una copia `git archive`.

Uso: simula3.py <copia>   (la copia deve stare sotto /tmp/tollgate-scan-)
Cambia, con sostituzioni esatte: `config.py` (`ci_globs`), `__init__.py` e `plugin.json`
(versione 0.4.0), `bash.py` (`_GH_WRITE`, `_DEFAULT_EFFECTS`, alternativa di gh in `_TEXT_EFFECTS`).
"""
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
if not str(root).startswith("/tmp/tollgate-scan-"):
    sys.exit("rifiuto: la copia non sta sotto /tmp/tollgate-scan-")


def sub(rel, old, new):
    p = root / rel
    text = p.read_text(encoding="utf-8")
    if text.count(old) != 1:
        sys.exit(f"{rel}: il testo da sostituire compare {text.count(old)} volte: {old[:60]!r}")
    p.write_text(text.replace(old, new), encoding="utf-8")


sub("bin/tollgate_core/config.py", '"ci_globs": [".github/workflows/**"],',
    '"ci_globs": [".github/workflows/**", ".github/actions/**"],')
sub("bin/tollgate_core/__init__.py", 'VERSION = "0.3.0"', 'VERSION = "0.4.0"')
sub(".claude-plugin/plugin.json", '"version": "0.3.0"', '"version": "0.4.0"')
B = "bin/tollgate_analysis/bash.py"
sub(B, '             ("issue", "create")}',
    '             ("issue", "create"), ("run", "rerun"), ("run", "cancel"), ("run", "delete"),\n'
    '             ("workflow", "enable"), ("workflow", "disable"), ("variable", "set"),\n'
    '             ("variable", "delete"), ("cache", "delete")}')
sub(B, '_DEFAULT_EFFECTS = [("ssh",), ("scp",),', '_DEFAULT_EFFECTS = [("glab",), ("ssh",), ("scp",),')
sub(B, 'r"workflow\\s+run|issue\\s+(?:edit|close|create)|release|secret|project)" + _E),',
    'r"workflow\\s+(?:run|enable|disable)|issue\\s+(?:edit|close|create)|release|secret|project|"\n'
    '                r"run\\s+(?:rerun|cancel|delete)|variable\\s+(?:set|delete)|cache\\s+delete)" + _E),')
print("simulazione del Task 3 applicata a", root)
