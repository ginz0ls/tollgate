"""Sonda P5 (scan pre-flight C5): porta la versione a 0.3.0 su una COPIA, per vedere quali test fissano 0.2.0 come
versione corrente. Uso: python3 -B p5_version.py <radice della copia>."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
for rel, old, new in (("bin/tollgate_core/__init__.py", 'VERSION = "0.2.0"', 'VERSION = "0.3.0"'),
                      (".claude-plugin/plugin.json", '"version": "0.2.0"', '"version": "0.3.0"')):
    p = root / rel
    text = p.read_text()
    assert text.count(old) == 1, rel
    p.write_text(text.replace(old, new))
print("fatto")
