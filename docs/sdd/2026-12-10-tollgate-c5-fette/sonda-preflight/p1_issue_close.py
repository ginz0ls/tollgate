"""Sonda P1 (scan pre-flight C5): sposta `issue_close` da PROBE_REST (sonda C4) a ghqueries.REST su una COPIA.
Uso: python3 -B p1_issue_close.py <radice della copia>. Non tocca mai il worktree."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
q = root / "spikes/c4/queries.py"
line = '    "issue_close": ("PATCH", _REPO + "/issues/{number}"),\n'
text = q.read_text()
assert text.count(line) == 1
q.write_text(text.replace(line, ""))
g = root / "bin/tollgate_core/ghqueries.py"
text = g.read_text()
anchor = '    "issue_create": ("POST", _REPO + "/issues"),\n'
assert text.count(anchor) == 1
g.write_text(text.replace(anchor, anchor + line))
print("fatto")
