"""Sonda P2 (scan pre-flight C5): mette `_own_repo(cl, t)` all'inizio di `_run_issue`, `_run_sub_issue`,
`_run_blocked_by` e `_run_field_value` su una COPIA, per vedere quali test esistenti cambiano (Task 4).
Uso: python3 -B p2_own_repo.py <radice della copia>."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
p = root / "bin/tollgate_core/ghops.py"
text = p.read_text()
for name in ("_run_issue", "_run_sub_issue", "_run_blocked_by", "_run_field_value"):
    head = f"def {name}(cl, t, p):\n"
    assert text.count(head) == 1, name
    text = text.replace(head, head + "    _own_repo(cl, t)\n")
p.write_text(text)
print("fatto")
